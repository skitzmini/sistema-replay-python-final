"""Testes do acesso ao PostgreSQL.

Os testes marcados com `banco_real` só rodam quando TEST_DATABASE_URL aponta para um
PostgreSQL de testes (pode ser um branch do Neon ou um PostgreSQL local). ATENÇÃO:
eles apagam as tabelas `replays` e `usuarios` desse banco.
"""

import os
from datetime import datetime, timezone

import psycopg
import pytest

from sistema_replay import repositorio as modulo_repositorio
from sistema_replay.modelos import Replay
from sistema_replay.repositorio import ErroBancoDados, RepositorioReplays, RepositorioUsuarios


def criar_replay(nome="replay_teste.mp4", minuto=0):
    return Replay(
        nome_arquivo=nome,
        caminho_arquivo=f"/tmp/{nome}",
        criado_em=datetime(2026, 12, 6, 20, minuto, tzinfo=timezone.utc),
        duracao_segundos=10.03,
        total_frames=301,
        fps=30.0,
        largura=640,
        altura=480,
        codec="avc1",
        tamanho_bytes=1_234_567,
    )


def test_sem_url_informa_que_banco_nao_esta_configurado():
    repositorio = RepositorioReplays(None)
    assert not repositorio.configurado
    with pytest.raises(ErroBancoDados, match="DATABASE_URL"):
        repositorio.listar()


def test_falha_de_conexao_vira_erro_amigavel(monkeypatch):
    def conectar_falhando(*args, **kwargs):
        raise psycopg.OperationalError("connection refused")

    monkeypatch.setattr(modulo_repositorio.psycopg, "connect", conectar_falhando)
    with pytest.raises(ErroBancoDados, match="comunicar"):
        RepositorioReplays("postgresql://usuario@host/banco").listar()


def test_consultas_sao_parametrizadas(monkeypatch):
    executados = []

    class CursorFalso:
        rowcount = 1

        def execute(self, sql, parametros=None):
            executados.append((sql, parametros))

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    class ConexaoFalsa(CursorFalso):
        def cursor(self):
            return CursorFalso()

    monkeypatch.setattr(modulo_repositorio.psycopg, "connect", lambda *a, **k: ConexaoFalsa())
    malicioso = "1; DROP TABLE replays; --"
    RepositorioReplays("postgresql://x").excluir(malicioso)

    sql, parametros = executados[0]
    assert malicioso not in sql
    assert parametros == (malicioso,)


def test_conversao_de_linha_para_replay():
    linha = vars(criar_replay()) | {"id": 7}
    from decimal import Decimal
    linha["duracao_segundos"] = Decimal("10.03")
    linha["fps"] = Decimal("30.00")
    replay = modulo_repositorio._para_replay(linha)
    assert replay.id == 7
    assert isinstance(replay.duracao_segundos, float) and replay.duracao_segundos == 10.03


@pytest.fixture
def repositorio_real():
    url = os.environ["TEST_DATABASE_URL"]
    with psycopg.connect(url) as conexao:
        conexao.execute("DROP TABLE IF EXISTS replays")
    repositorio = RepositorioReplays(url)
    repositorio.criar_tabela()
    return repositorio


@pytest.mark.banco_real
def test_crud_completo_no_postgresql(repositorio_real):
    primeiro = repositorio_real.inserir(criar_replay("a.mp4", minuto=1))
    segundo = repositorio_real.inserir(criar_replay("b.mp4", minuto=2))

    assert primeiro.id is not None and segundo.id > primeiro.id
    assert primeiro.criado_em == datetime(2026, 12, 6, 20, 1, tzinfo=timezone.utc)
    assert primeiro.duracao_segundos == 10.03

    assert [r.nome_arquivo for r in repositorio_real.listar()] == ["b.mp4", "a.mp4"]
    assert repositorio_real.buscar(primeiro.id) == primeiro
    assert repositorio_real.excluir(primeiro.id) is True
    assert repositorio_real.excluir(primeiro.id) is False
    assert repositorio_real.buscar(primeiro.id) is None


@pytest.mark.banco_real
def test_favorito_no_postgresql(repositorio_real):
    replay = repositorio_real.inserir(criar_replay("fav.mp4"))
    assert replay.favorito is False

    outro = repositorio_real.inserir(criar_replay("comum.mp4", minuto=1))

    assert repositorio_real.definir_favorito(replay.id, True) is True
    assert repositorio_real.buscar(replay.id).favorito is True
    assert [r.id for r in repositorio_real.listar(somente_favoritos=True)] == [replay.id]
    assert {r.id for r in repositorio_real.listar()} == {replay.id, outro.id}
    assert repositorio_real.definir_favorito(replay.id, False) is True
    assert repositorio_real.buscar(replay.id).favorito is False
    assert repositorio_real.definir_favorito(999_999, True) is False


@pytest.mark.banco_real
def test_tabela_antiga_ganha_coluna_favorito(repositorio_real):
    url = os.environ["TEST_DATABASE_URL"]
    repositorio_real.inserir(criar_replay("antigo.mp4"))
    with psycopg.connect(url) as conexao:
        conexao.execute("ALTER TABLE replays DROP COLUMN favorito")  # simula a tabela antiga

    repositorio_real.criar_tabela()

    [replay] = repositorio_real.listar()
    assert replay.nome_arquivo == "antigo.mp4" and replay.favorito is False


@pytest.fixture
def usuarios_real():
    url = os.environ["TEST_DATABASE_URL"]
    with psycopg.connect(url) as conexao:
        conexao.execute("DROP TABLE IF EXISTS usuarios")
    repositorio = RepositorioUsuarios(url)
    repositorio.criar_tabela()
    return repositorio


@pytest.mark.banco_real
def test_usuarios_no_postgresql(usuarios_real):
    criado = usuarios_real.inserir("ana@exemplo.com", "hash-da-senha")
    assert criado.id is not None and criado.criado_em is not None
    assert usuarios_real.buscar_por_email("ana@exemplo.com") == criado
    assert usuarios_real.buscar_por_email("nao@existe.com") is None
    with pytest.raises(ErroBancoDados):
        usuarios_real.inserir("ana@exemplo.com", "outro-hash")  # e-mail é UNIQUE


@pytest.mark.banco_real
def test_criar_tabela_pode_rodar_duas_vezes(repositorio_real):
    repositorio_real.criar_tabela()


@pytest.mark.banco_real
def test_nome_de_arquivo_duplicado_e_recusado(repositorio_real):
    repositorio_real.inserir(criar_replay("igual.mp4"))
    with pytest.raises(ErroBancoDados):
        repositorio_real.inserir(criar_replay("igual.mp4"))


@pytest.mark.banco_real
def test_restricoes_impedem_dados_invalidos(repositorio_real):
    invalido = criar_replay("invalido.mp4")
    invalido.duracao_segundos = -1
    with pytest.raises(ErroBancoDados):
        repositorio_real.inserir(invalido)
