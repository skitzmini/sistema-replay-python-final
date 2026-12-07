"""Acesso ao banco PostgreSQL (Neon): metadados dos replays e contas de usuário."""

from contextlib import contextmanager
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

from sistema_replay.modelos import Replay, Usuario

ARQUIVO_ESQUEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"

COLUNAS = ("id, nome_arquivo, caminho_arquivo, criado_em, duracao_segundos, total_frames, "
           "fps, largura, altura, codec, tamanho_bytes, favorito")

COLUNAS_USUARIO = "id, email, senha_hash, criado_em"


class ErroBancoDados(Exception):
    """Falha de configuração, conexão ou consulta no banco de dados."""


class BancoPostgres:
    """Base dos repositórios: guarda a conexão e oferece um cursor com tratamento de erros.

    Todas as consultas das classes filhas são parametrizadas (%s), o que impede SQL injection.
    """

    def __init__(self, url_conexao, tempo_limite=5):
        self.url_conexao = url_conexao
        self.tempo_limite = tempo_limite

    @property
    def configurado(self):
        return bool(self.url_conexao)

    def criar_tabela(self):
        """Executa db/schema.sql, que cria (ou atualiza) as tabelas replays e usuarios."""
        with self._cursor() as cursor:
            cursor.execute(ARQUIVO_ESQUEMA.read_text(encoding="utf-8"))

    @contextmanager
    def _cursor(self):
        """Abre uma conexão, entrega um cursor e faz commit (ou rollback em caso de erro)."""
        if not self.configurado:
            raise ErroBancoDados("Banco de dados não configurado. Defina DATABASE_URL no arquivo .env.")
        try:
            with psycopg.connect(self.url_conexao, connect_timeout=self.tempo_limite,
                                 row_factory=dict_row) as conexao:
                with conexao.cursor() as cursor:
                    yield cursor
        except psycopg.OperationalError as erro:
            raise ErroBancoDados("Não foi possível se comunicar com o banco de dados.") from erro
        except psycopg.Error as erro:
            raise ErroBancoDados(f"Erro no banco de dados: {erro.__class__.__name__}.") from erro


class RepositorioReplays(BancoPostgres):
    """Insere, consulta, favorita e exclui registros da tabela `replays`."""

    def inserir(self, replay):
        with self._cursor() as cursor:
            cursor.execute(
                f"""INSERT INTO replays (nome_arquivo, caminho_arquivo, criado_em, duracao_segundos,
                        total_frames, fps, largura, altura, codec, tamanho_bytes)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING {COLUNAS}""",
                (replay.nome_arquivo, replay.caminho_arquivo, replay.criado_em,
                 replay.duracao_segundos, replay.total_frames, replay.fps, replay.largura,
                 replay.altura, replay.codec, replay.tamanho_bytes),
            )
            return _para_replay(cursor.fetchone())

    def listar(self, limite=100, somente_favoritos=False):
        filtro = "WHERE favorito" if somente_favoritos else ""
        with self._cursor() as cursor:
            cursor.execute(
                f"SELECT {COLUNAS} FROM replays {filtro} ORDER BY criado_em DESC, id DESC LIMIT %s",
                (limite,),
            )
            return [_para_replay(linha) for linha in cursor.fetchall()]

    def buscar(self, replay_id):
        with self._cursor() as cursor:
            cursor.execute(f"SELECT {COLUNAS} FROM replays WHERE id = %s", (replay_id,))
            linha = cursor.fetchone()
            return _para_replay(linha) if linha else None

    def definir_favorito(self, replay_id, favorito):
        """Marca (True) ou desmarca (False) o replay como favorito."""
        with self._cursor() as cursor:
            cursor.execute("UPDATE replays SET favorito = %s WHERE id = %s",
                           (bool(favorito), replay_id))
            return cursor.rowcount == 1

    def excluir(self, replay_id):
        with self._cursor() as cursor:
            cursor.execute("DELETE FROM replays WHERE id = %s", (replay_id,))
            return cursor.rowcount == 1


class RepositorioUsuarios(BancoPostgres):
    """Insere e consulta contas da tabela `usuarios`. A senha nunca é gravada, só o hash."""

    def inserir(self, email, senha_hash):
        with self._cursor() as cursor:
            cursor.execute(
                f"INSERT INTO usuarios (email, senha_hash) VALUES (%s, %s) RETURNING {COLUNAS_USUARIO}",
                (email, senha_hash),
            )
            return Usuario(**cursor.fetchone())

    def buscar_por_email(self, email):
        with self._cursor() as cursor:
            cursor.execute(f"SELECT {COLUNAS_USUARIO} FROM usuarios WHERE email = %s", (email,))
            linha = cursor.fetchone()
            return Usuario(**linha) if linha else None


def _para_replay(linha):
    # NUMERIC chega como Decimal; o restante do sistema trabalha com float.
    return Replay(**{**linha, "duracao_segundos": float(linha["duracao_segundos"]),
                     "fps": float(linha["fps"])})
