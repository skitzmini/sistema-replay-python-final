"""Rotas das contas: criar conta, entrar e sair (Flask Blueprint)."""

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from sistema_replay.contas import ErroConta
from sistema_replay.repositorio import ErroBancoDados


def criar_blueprint_contas(servico_contas):
    bp = Blueprint("contas", __name__)

    def iniciar_sessao(usuario):
        # Limpa a sessão anterior antes de guardar o usuário (evita reaproveitar sessão antiga).
        session.clear()
        session["usuario_id"] = usuario.id
        session["usuario_email"] = usuario.email

    @bp.route("/criar-conta", methods=["GET", "POST"])
    def criar_conta():
        email = request.form.get("email", "")
        if request.method == "POST":
            try:
                usuario = servico_contas.criar_conta(
                    email, request.form.get("senha", ""), request.form.get("confirmacao", ""))
                iniciar_sessao(usuario)
                flash(f"Conta criada. Você entrou como {usuario.email}.", "sucesso")
                return redirect(url_for("replay.inicio"))
            except (ErroConta, ErroBancoDados) as erro:
                flash(str(erro), "erro")
        return render_template("conta.html", modo="criar", email=email)

    @bp.route("/entrar", methods=["GET", "POST"])
    def entrar():
        email = request.form.get("email", "")
        if request.method == "POST":
            try:
                usuario = servico_contas.autenticar(email, request.form.get("senha", ""))
                iniciar_sessao(usuario)
                flash(f"Você entrou como {usuario.email}.", "sucesso")
                return redirect(url_for("replay.inicio"))
            except (ErroConta, ErroBancoDados) as erro:
                flash(str(erro), "erro")
        return render_template("conta.html", modo="entrar", email=email)

    @bp.post("/sair")
    def sair():
        session.clear()
        flash("Você saiu da sua conta.", "sucesso")
        return redirect(url_for("replay.inicio"))

    return bp
