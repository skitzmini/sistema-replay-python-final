"""Regras de negócio: salvar, listar, favoritar e excluir replays."""

import logging
import secrets
import threading
from datetime import datetime
from pathlib import Path

from sistema_replay.gravador import ErroGravacao
from sistema_replay.modelos import Replay
from sistema_replay.repositorio import ErroBancoDados

log = logging.getLogger(__name__)


class ErroReplay(Exception):
    """Erro com mensagem pronta para ser exibida ao usuário."""


class OperacaoEmAndamento(ErroReplay):
    pass


class ReplayNaoEncontrado(ErroReplay):
    pass


class ServicoReplay:
    """Coordena o buffer, o gravador de vídeo e o repositório do banco."""

    def __init__(self, buffer, gravador, repositorio):
        self.buffer = buffer
        self.gravador = gravador
        self.repositorio = repositorio
        self._trava = threading.Lock()

    @property
    def duracao(self):
        return self.buffer.duracao

    @property
    def salvando(self):
        return self._trava.locked()

    def segundos_disponiveis(self):
        return self.buffer.segundos_armazenados()

    def salvar_ultimos_segundos(self):
        """Grava o conteúdo atual do buffer em MP4 e registra o replay no banco."""
        # Impede dois salvamentos simultâneos (ex.: cliques repetidos no botão).
        if not self._trava.acquire(blocking=False):
            raise OperacaoEmAndamento("Já existe um replay sendo salvo. Aguarde a conclusão.")
        try:
            frames = self.buffer.obter_frames()
            if len(frames) < 2:
                raise ErroReplay("Ainda não há imagens no buffer. Verifique se a câmera está conectada.")

            criado_em = datetime.now().astimezone()
            nome = f"replay_{criado_em:%Y%m%d_%H%M%S}_{secrets.token_hex(2)}.mp4"
            try:
                resultado = self.gravador.gravar(frames, nome)
            except ErroGravacao as erro:
                log.error("Falha ao gravar %s: %s", nome, erro)
                raise ErroReplay(f"Erro ao gravar o vídeo: {erro}") from erro

            replay = Replay(
                nome_arquivo=nome,
                caminho_arquivo=str(resultado.caminho),
                criado_em=criado_em,
                duracao_segundos=resultado.duracao,
                total_frames=resultado.total_frames,
                fps=resultado.fps,
                largura=resultado.largura,
                altura=resultado.altura,
                codec=resultado.codec,
                tamanho_bytes=resultado.tamanho_bytes,
            )
            try:
                return self.repositorio.inserir(replay)
            except ErroBancoDados as erro:
                # O vídeo é mantido no disco para não perder a gravação.
                log.error("Vídeo %s gravado, mas não registrado no banco: %s", nome, erro)
                raise ErroReplay(f"O vídeo {nome} foi gravado na pasta de replays, mas não foi "
                                 f"registrado no banco de dados. {erro}") from erro
        finally:
            self._trava.release()

    def listar(self, somente_favoritos=False):
        return self.repositorio.listar(somente_favoritos=somente_favoritos)

    def alternar_favorito(self, replay_id):
        """Marca o replay como favorito ou, se já for, desmarca. Retorna o replay atualizado."""
        replay = self.repositorio.buscar(replay_id)
        if replay is None:
            raise ReplayNaoEncontrado("Replay não encontrado. Ele pode ter sido excluído.")
        replay.favorito = not replay.favorito
        self.repositorio.definir_favorito(replay_id, replay.favorito)
        return replay

    def excluir(self, replay_id):
        """Remove o registro do banco e o arquivo de vídeo correspondente."""
        replay = self.repositorio.buscar(replay_id)
        if replay is None:
            raise ReplayNaoEncontrado("Replay não encontrado. Ele pode já ter sido excluído.")
        self.repositorio.excluir(replay_id)
        try:
            (self.gravador.pasta / Path(replay.nome_arquivo).name).unlink(missing_ok=True)
        except OSError as erro:
            log.warning("Registro %s excluído, mas o arquivo não pôde ser removido: %s", replay_id, erro)
        return replay
