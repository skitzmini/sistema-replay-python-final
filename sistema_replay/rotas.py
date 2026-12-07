"""Rotas HTTP da aplicação (Flask Blueprint)."""

import secrets
import time

from flask import (Blueprint, Response, abort, flash, jsonify, redirect, render_template,
                   request, send_from_directory, session, url_for)

from sistema_replay.repositorio import ErroBancoDados
from sistema_replay.servico import ErroReplay, OperacaoEmAndamento


def token_csrf():
    """Token guardado na sessão e enviado em cada formulário para evitar CSRF."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


ROTAS_QUE_ALTERAM_REPLAYS = {"replay.salvar", "replay.favoritar", "replay.excluir"}


def criar_blueprint(servico, camera, somente_leitura=False):
    """`somente_leitura=True` (versão online) impede salvar, favoritar e excluir replays."""
    bp = Blueprint("replay", __name__)

    @bp.before_request
    def bloquear_alteracoes():
        if somente_leitura and request.endpoint in ROTAS_QUE_ALTERAM_REPLAYS:
            flash("Na versão online os replays são somente leitura. Rode o sistema no computador "
                  "para salvar, favoritar ou excluir.", "aviso")
            return redirect(url_for(".inicio"))

    @bp.before_app_request
    def verificar_csrf():
        if request.method == "POST":
            enviado = request.form.get("csrf_token", "")
            esperado = session.get("csrf_token", "")
            if not esperado or not secrets.compare_digest(enviado, esperado):
                abort(400, "Formulário expirado. Recarregue a página e tente novamente.")

    def ler_aba(valor):
        """Duas abas: "geral" (tela inicial completa) e "favoritos" (só os replays com estrela)."""
        return "favoritos" if valor == "favoritos" else "geral"

    def voltar(aba, replay_id=None):
        """Redireciona para a aba de onde o formulário veio, perto do replay clicado."""
        return redirect(url_for(".inicio", aba="favoritos" if aba == "favoritos" else None,
                                _anchor=f"replay-{replay_id}" if replay_id else None))

    @bp.get("/")
    def inicio():
        aba = ler_aba(request.args.get("aba"))
        replays, erro_banco = [], None
        try:
            replays = servico.listar(somente_favoritos=(aba == "favoritos"))
        except ErroBancoDados as erro:
            erro_banco = str(erro)
        return render_template(
            "index.html",
            aba=aba,
            replays=replays,
            erro_banco=erro_banco,
            camera_conectada=camera.conectada,
            duracao=servico.duracao,
        )

    @bp.post("/replays")
    def salvar():
        try:
            replay = servico.salvar_ultimos_segundos()
            flash(f"Replay salvo: {replay.nome_arquivo} ({replay.duracao_formatada}).", "sucesso")
        except OperacaoEmAndamento as erro:
            flash(str(erro), "aviso")
        except ErroReplay as erro:
            flash(str(erro), "erro")
        return redirect(url_for(".inicio"))

    @bp.post("/replays/<int:replay_id>/favorito")
    def favoritar(replay_id):
        try:
            servico.alternar_favorito(replay_id)
        except (ErroReplay, ErroBancoDados) as erro:
            flash(str(erro), "erro")
        # A âncora volta a página para o replay clicado em vez do topo.
        return voltar(request.form.get("aba"), replay_id)

    @bp.post("/replays/<int:replay_id>/excluir")
    def excluir(replay_id):
        try:
            replay = servico.excluir(replay_id)
            flash(f"Replay {replay.nome_arquivo} excluído.", "sucesso")
        except (ErroReplay, ErroBancoDados) as erro:
            flash(str(erro), "erro")
        return voltar(request.form.get("aba"))

    @bp.get("/videos/<nome>")
    def video(nome):
        # send_from_directory recusa caminhos fora da pasta (ex.: "../app.py").
        return send_from_directory(servico.gravador.pasta, nome, mimetype="video/mp4")

    @bp.get("/video-feed")
    def video_feed():
        def gerar_imagens():
            ultimo, ultima_imagem = None, time.monotonic()
            # Sem imagens por 5 s o fluxo termina; a página reabre quando a câmera voltar.
            while time.monotonic() - ultima_imagem < 5:
                jpeg = camera.obter_jpeg()
                if jpeg is not None and jpeg is not ultimo:
                    ultimo, ultima_imagem = jpeg, time.monotonic()
                    yield b"--quadro\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n"
                time.sleep(0.03)

        return Response(gerar_imagens(), mimetype="multipart/x-mixed-replace; boundary=quadro")

    @bp.get("/api/status")
    def status():
        return jsonify(
            camera_conectada=camera.conectada,
            segundos_no_buffer=round(servico.segundos_disponiveis(), 1),
            duracao_replay=servico.duracao,
            salvando=servico.salvando,
        )

    return bp
