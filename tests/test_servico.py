import threading
import time

import pytest

from conftest import RepositorioFalso, criar_frames
from sistema_replay.buffer import BufferReplay
from sistema_replay.gravador import GravadorVideo
from sistema_replay.servico import ErroReplay, OperacaoEmAndamento, ReplayNaoEncontrado, ServicoReplay


def encher_buffer(buffer, quantidade=41, fps=20.0):
    agora = time.monotonic()
    inicio = agora - (quantidade - 1) / fps
    for instante, jpeg in criar_frames(quantidade=quantidade, fps=fps, inicio=inicio):
        buffer.adicionar(jpeg, instante)


@pytest.fixture
def servico(tmp_path):
    return ServicoReplay(BufferReplay(10), GravadorVideo(tmp_path), RepositorioFalso())


def test_salvar_grava_video_e_registra_no_banco(servico, tmp_path):
    encher_buffer(servico.buffer)

    replay = servico.salvar_ultimos_segundos()

    assert replay.id == 1
    assert replay.nome_arquivo.startswith("replay_") and replay.nome_arquivo.endswith(".mp4")
    assert (tmp_path / replay.nome_arquivo).exists()
    assert replay.duracao_segundos == pytest.approx(2.05, abs=0.05)
    assert replay.total_frames == 41
    assert servico.listar() == [replay]


def test_salvar_com_buffer_vazio_informa_erro(servico, tmp_path):
    with pytest.raises(ErroReplay, match="câmera"):
        servico.salvar_ultimos_segundos()
    assert list(tmp_path.iterdir()) == []


def test_falha_no_banco_mantem_o_video_no_disco(servico, tmp_path):
    encher_buffer(servico.buffer)
    servico.repositorio.falhar = True

    with pytest.raises(ErroReplay, match="não foi registrado"):
        servico.salvar_ultimos_segundos()

    assert len(list(tmp_path.glob("*.mp4"))) == 1
    assert not servico.salvando  # a trava foi liberada


def test_impede_salvamentos_simultaneos(servico):
    encher_buffer(servico.buffer)
    liberar = threading.Event()
    gravar_original = servico.gravador.gravar

    def gravar_lento(*args):
        liberar.wait(2)
        return gravar_original(*args)

    servico.gravador.gravar = gravar_lento
    primeira = threading.Thread(target=servico.salvar_ultimos_segundos)
    primeira.start()
    try:
        assert _esperar(lambda: servico.salvando)
        with pytest.raises(OperacaoEmAndamento):
            servico.salvar_ultimos_segundos()
    finally:
        liberar.set()
        primeira.join()
    assert len(servico.listar()) == 1


def test_excluir_remove_registro_e_arquivo(servico, tmp_path):
    encher_buffer(servico.buffer)
    replay = servico.salvar_ultimos_segundos()

    servico.excluir(replay.id)

    assert servico.listar() == []
    assert not (tmp_path / replay.nome_arquivo).exists()


def test_excluir_funciona_mesmo_sem_o_arquivo(servico, tmp_path):
    encher_buffer(servico.buffer)
    replay = servico.salvar_ultimos_segundos()
    (tmp_path / replay.nome_arquivo).unlink()
    servico.excluir(replay.id)
    assert servico.listar() == []


def test_alternar_favorito_marca_e_desmarca(servico):
    encher_buffer(servico.buffer)
    replay = servico.salvar_ultimos_segundos()
    assert replay.favorito is False

    assert servico.alternar_favorito(replay.id).favorito is True
    assert servico.listar()[0].favorito is True

    assert servico.alternar_favorito(replay.id).favorito is False
    assert servico.listar()[0].favorito is False


def test_favoritar_inexistente(servico):
    with pytest.raises(ReplayNaoEncontrado):
        servico.alternar_favorito(999)


def test_excluir_inexistente(servico):
    with pytest.raises(ReplayNaoEncontrado):
        servico.excluir(999)


def _esperar(condicao, limite=2.0):
    fim = time.monotonic() + limite
    while time.monotonic() < fim:
        if condicao():
            return True
        time.sleep(0.01)
    return False
