import os
import sys
from dataclasses import replace
from pathlib import Path

import cv2
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import criar_app  # noqa: E402
from config import Config  # noqa: E402
from sistema_replay.modelos import Usuario  # noqa: E402
from sistema_replay.repositorio import ErroBancoDados  # noqa: E402


def criar_jpeg(cor=0, largura=320, altura=240):
    imagem = np.full((altura, largura, 3), cor, dtype=np.uint8)
    return cv2.imencode(".jpg", imagem)[1].tobytes()


def criar_frames(quantidade=40, fps=20.0, inicio=100.0, **kwargs):
    """Lista de (instante, jpeg) simulando `quantidade` imagens a `fps` por segundo."""
    return [(inicio + i / fps, criar_jpeg(cor=i % 255, **kwargs)) for i in range(quantidade)]


class RepositorioFalso:
    """Substitui o banco nos testes: guarda os replays em memória."""

    def __init__(self):
        self.replays = {}
        self.proximo_id = 1
        self.falhar = False
        self.configurado = False

    def _verificar(self):
        if self.falhar:
            raise ErroBancoDados("Não foi possível se comunicar com o banco de dados.")

    def inserir(self, replay):
        self._verificar()
        salvo = replace(replay, id=self.proximo_id)
        self.replays[salvo.id] = salvo
        self.proximo_id += 1
        return salvo

    def listar(self, limite=100, somente_favoritos=False):
        self._verificar()
        replays = [r for r in self.replays.values() if r.favorito or not somente_favoritos]
        return sorted(replays, key=lambda r: r.criado_em, reverse=True)[:limite]

    def buscar(self, replay_id):
        self._verificar()
        return self.replays.get(replay_id)

    def definir_favorito(self, replay_id, favorito):
        self._verificar()
        if replay_id not in self.replays:
            return False
        self.replays[replay_id] = replace(self.replays[replay_id], favorito=bool(favorito))
        return True

    def excluir(self, replay_id):
        self._verificar()
        return self.replays.pop(replay_id, None) is not None


class RepositorioUsuariosFalso:
    """Substitui a tabela de usuários nos testes."""

    def __init__(self):
        self.usuarios = {}
        self.falhar = False

    def inserir(self, email, senha_hash):
        if self.falhar:
            raise ErroBancoDados("Não foi possível se comunicar com o banco de dados.")
        usuario = Usuario(email=email, senha_hash=senha_hash, id=len(self.usuarios) + 1)
        self.usuarios[email] = usuario
        return usuario

    def buscar_por_email(self, email):
        if self.falhar:
            raise ErroBancoDados("Não foi possível se comunicar com o banco de dados.")
        return self.usuarios.get(email)


@pytest.fixture
def repositorio():
    return RepositorioFalso()


@pytest.fixture
def repositorio_usuarios():
    return RepositorioUsuariosFalso()


@pytest.fixture
def config(tmp_path):
    return Config(secret_key="teste", pasta_replays=tmp_path / "replays", iniciar_camera=False)


@pytest.fixture
def app(config, repositorio, repositorio_usuarios):
    app = criar_app(config, repositorio=repositorio, repositorio_usuarios=repositorio_usuarios)
    app.config["TESTING"] = True
    return app


@pytest.fixture
def componentes(app):
    return app.extensions["sistema_replay"]


@pytest.fixture
def cliente(app):
    return app.test_client()


@pytest.fixture
def csrf(cliente):
    """Abre a página para gerar o token CSRF da sessão e o retorna."""
    cliente.get("/")
    with cliente.session_transaction() as sessao:
        return sessao["csrf_token"]


def pytest_collection_modifyitems(config, items):
    if not os.getenv("TEST_DATABASE_URL"):
        pular = pytest.mark.skip(reason="defina TEST_DATABASE_URL para testar com PostgreSQL real")
        for item in items:
            if "banco_real" in item.keywords:
                item.add_marker(pular)


def pytest_configure(config):
    config.addinivalue_line("markers", "banco_real: teste que usa um PostgreSQL real (TEST_DATABASE_URL)")
