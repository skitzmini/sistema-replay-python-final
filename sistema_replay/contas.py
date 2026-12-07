"""Regras de negócio das contas de usuário: criar conta e entrar (login)."""

import re

from werkzeug.security import check_password_hash, generate_password_hash

TAMANHO_MINIMO_SENHA = 6
TAMANHO_MAXIMO_SENHA = 128
TAMANHO_MAXIMO_EMAIL = 254
FORMATO_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ErroConta(Exception):
    """Erro com mensagem pronta para ser exibida ao usuário."""


class ServicoContas:
    """Valida os dados, cria contas com a senha protegida por hash e confere o login."""

    def __init__(self, repositorio):
        self.repositorio = repositorio

    def criar_conta(self, email, senha, confirmacao):
        email = normalizar_email(email)
        if not FORMATO_EMAIL.match(email) or len(email) > TAMANHO_MAXIMO_EMAIL:
            raise ErroConta("Informe um e-mail válido.")
        if len(senha) < TAMANHO_MINIMO_SENHA:
            raise ErroConta(f"A senha deve ter pelo menos {TAMANHO_MINIMO_SENHA} caracteres.")
        if len(senha) > TAMANHO_MAXIMO_SENHA:
            raise ErroConta(f"A senha deve ter no máximo {TAMANHO_MAXIMO_SENHA} caracteres.")
        if senha != confirmacao:
            raise ErroConta("A confirmação de senha não confere.")
        if self.repositorio.buscar_por_email(email) is not None:
            raise ErroConta("Já existe uma conta com este e-mail.")
        return self.repositorio.inserir(email, generate_password_hash(senha))

    def autenticar(self, email, senha):
        """Retorna o usuário se e-mail e senha estiverem corretos."""
        usuario = self.repositorio.buscar_por_email(normalizar_email(email))
        # A mesma mensagem nos dois casos não revela quais e-mails têm conta.
        if usuario is None or not check_password_hash(usuario.senha_hash, senha):
            raise ErroConta("E-mail ou senha incorretos.")
        return usuario


def normalizar_email(email):
    """Remove espaços e usa letras minúsculas, para Ana@x.com e ana@x.com serem a mesma conta."""
    return (email or "").strip().lower()
