"""Ponto de entrada do Sistema de Replay.

Monta os objetos do sistema, registra as rotas e inicia o servidor Flask.
Execute com:  python app.py
"""

import atexit
import logging
from zoneinfo import ZoneInfo

from flask import Flask

from config import Config
from sistema_replay import modelos
from sistema_replay.buffer import BufferReplay
from sistema_replay.camera import Camera
from sistema_replay.contas import ServicoContas
from sistema_replay.gravador import GravadorVideo
from sistema_replay.repositorio import ErroBancoDados, RepositorioReplays, RepositorioUsuarios
from sistema_replay.rotas import criar_blueprint, token_csrf
from sistema_replay.rotas_contas import criar_blueprint_contas
from sistema_replay.servico import ServicoReplay

log = logging.getLogger(__name__)


def criar_app(config=None, repositorio=None, repositorio_usuarios=None):
    """Cria a aplicação. Os repositórios podem ser substituídos nos testes."""
    config = config or Config.do_ambiente()

    app = Flask(__name__)
    app.secret_key = config.secret_key
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.jinja_env.globals["csrf_token"] = token_csrf
    app.jinja_env.globals["duracao"] = config.duracao_replay
    app.jinja_env.globals["modo_demonstracao"] = config.modo_demonstracao
    modelos.FUSO_EXIBICAO = ZoneInfo(config.fuso_horario) if config.fuso_horario else None

    buffer = BufferReplay(config.duracao_replay)
    camera = Camera(config.camera_indice, config.camera_largura, config.camera_altura,
                    ao_receber_frame=buffer.adicionar)
    repositorio = repositorio or RepositorioReplays(config.database_url)
    servico = ServicoReplay(buffer, GravadorVideo(config.pasta_replays), repositorio)
    servico_contas = ServicoContas(repositorio_usuarios or RepositorioUsuarios(config.database_url))

    app.register_blueprint(criar_blueprint(servico, camera, somente_leitura=config.modo_demonstracao))
    app.register_blueprint(criar_blueprint_contas(servico_contas))
    app.extensions["sistema_replay"] = {"camera": camera, "buffer": buffer, "servico": servico,
                                        "servico_contas": servico_contas}

    if config.iniciar_camera:
        camera.iniciar()
        atexit.register(camera.parar)  # libera a câmera ao encerrar o programa

    if repositorio.configurado:
        try:
            repositorio.criar_tabela()
        except ErroBancoDados as erro:
            log.error("Não foi possível preparar as tabelas do banco: %s", erro)
    else:
        log.warning("DATABASE_URL não definida: o histórico de replays ficará indisponível.")

    return app


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    configuracao = Config.do_ambiente()
    aplicacao = criar_app(configuracao)
    print(f"Sistema de Replay em http://{configuracao.host}:{configuracao.porta}  (Ctrl+C para sair)")
    aplicacao.run(host=configuracao.host, port=configuracao.porta, threaded=True,
                  debug=False, use_reloader=False)
