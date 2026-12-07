import pytest

import config as modulo_config
from config import PASTA_PROJETO, Config


@pytest.fixture(autouse=True)
def ambiente_limpo(monkeypatch):
    monkeypatch.setattr(modulo_config, "load_dotenv", lambda *a, **k: None)  # ignora o .env local
    for nome in ("DATABASE_URL", "SECRET_KEY", "CAMERA_INDICE", "CAMERA_LARGURA", "CAMERA_ALTURA",
                 "DURACAO_REPLAY", "PASTA_REPLAYS", "HOST", "PORTA", "MODO_DEMONSTRACAO", "FUSO_HORARIO"):
        monkeypatch.delenv(nome, raising=False)


def test_valores_padrao():
    config = Config.do_ambiente()
    assert config.database_url is None
    assert config.duracao_replay == 10
    assert config.camera_indice == 0
    assert config.pasta_replays == (PASTA_PROJETO / "replays").resolve()
    assert len(config.secret_key) == 64


def test_le_variaveis_de_ambiente(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:s@host/db")
    monkeypatch.setenv("DURACAO_REPLAY", "15")
    monkeypatch.setenv("CAMERA_INDICE", "1")
    monkeypatch.setenv("PASTA_REPLAYS", str(tmp_path))
    config = Config.do_ambiente()
    assert config.database_url == "postgresql://u:s@host/db"
    assert config.duracao_replay == 15.0
    assert config.camera_indice == 1
    assert config.pasta_replays == tmp_path.resolve()


def test_modo_demonstracao_desliga_a_camera(monkeypatch):
    normal = Config.do_ambiente()
    assert normal.modo_demonstracao is False and normal.iniciar_camera is True

    monkeypatch.setenv("MODO_DEMONSTRACAO", "true")
    demo = Config.do_ambiente()
    assert demo.modo_demonstracao is True and demo.iniciar_camera is False


def test_modo_demonstracao_invalido_e_recusado(monkeypatch):
    monkeypatch.setenv("MODO_DEMONSTRACAO", "talvez")
    with pytest.raises(ValueError, match="MODO_DEMONSTRACAO"):
        Config.do_ambiente()


def test_fuso_horario(monkeypatch):
    assert Config.do_ambiente().fuso_horario is None
    monkeypatch.setenv("FUSO_HORARIO", "America/Sao_Paulo")
    assert Config.do_ambiente().fuso_horario == "America/Sao_Paulo"
    monkeypatch.setenv("FUSO_HORARIO", "Lugar/Inexistente")
    with pytest.raises(ValueError, match="FUSO_HORARIO"):
        Config.do_ambiente()


@pytest.mark.parametrize("valor", ["abc", "0", "999"])
def test_duracao_invalida_e_recusada(monkeypatch, valor):
    monkeypatch.setenv("DURACAO_REPLAY", valor)
    with pytest.raises(ValueError, match="DURACAO_REPLAY"):
        Config.do_ambiente()
