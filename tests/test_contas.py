"""Testes de criar conta, entrar e sair (regras de negócio e rotas)."""

import pytest

from conftest import RepositorioUsuariosFalso
from sistema_replay.contas import ErroConta, ServicoContas


@pytest.fixture
def servico():
    return ServicoContas(RepositorioUsuariosFalso())


# ---------- Regras de negócio ----------

def test_criar_conta_guarda_hash_e_nao_a_senha(servico):
    usuario = servico.criar_conta("  Ana@Exemplo.com ", "segredo1", "segredo1")
    assert usuario.email == "ana@exemplo.com"
    assert usuario.senha_hash != "segredo1" and "segredo1" not in usuario.senha_hash


@pytest.mark.parametrize("email", ["", "ana", "ana@", "ana@exemplo", "a b@exemplo.com"])
def test_email_invalido_e_recusado(servico, email):
    with pytest.raises(ErroConta, match="e-mail válido"):
        servico.criar_conta(email, "segredo1", "segredo1")


def test_senha_curta_e_recusada(servico):
    with pytest.raises(ErroConta, match="pelo menos 6"):
        servico.criar_conta("ana@exemplo.com", "12345", "12345")


def test_confirmacao_diferente_e_recusada(servico):
    with pytest.raises(ErroConta, match="confirmação"):
        servico.criar_conta("ana@exemplo.com", "segredo1", "segredo2")


def test_email_repetido_e_recusado_sem_diferenciar_maiusculas(servico):
    servico.criar_conta("ana@exemplo.com", "segredo1", "segredo1")
    with pytest.raises(ErroConta, match="Já existe"):
        servico.criar_conta("ANA@exemplo.com", "outra123", "outra123")


def test_autenticar_com_dados_corretos(servico):
    criado = servico.criar_conta("ana@exemplo.com", "segredo1", "segredo1")
    assert servico.autenticar("Ana@Exemplo.com", "segredo1") == criado


@pytest.mark.parametrize("email, senha", [("ana@exemplo.com", "errada"), ("nao@existe.com", "segredo1")])
def test_autenticar_com_dados_errados_tem_a_mesma_mensagem(servico, email, senha):
    servico.criar_conta("ana@exemplo.com", "segredo1", "segredo1")
    with pytest.raises(ErroConta, match="E-mail ou senha incorretos"):
        servico.autenticar(email, senha)


# ---------- Rotas ----------

def test_topo_mostra_entrar_e_criar_conta_sem_login(cliente):
    html = cliente.get("/").get_data(as_text=True)
    assert 'href="/entrar"' in html and 'href="/criar-conta"' in html
    assert "Sair" not in html


def test_paginas_de_conta_abrem(cliente):
    criar = cliente.get("/criar-conta").get_data(as_text=True)
    assert 'name="email"' in criar and 'name="senha"' in criar and 'name="confirmacao"' in criar

    entrar = cliente.get("/entrar").get_data(as_text=True)
    assert 'name="email"' in entrar and 'name="senha"' in entrar
    assert 'name="confirmacao"' not in entrar


def test_criar_conta_pela_rota_entra_automaticamente(cliente, csrf, repositorio_usuarios):
    resposta = cliente.post("/criar-conta", data={
        "csrf_token": csrf, "email": "ana@exemplo.com", "senha": "segredo1", "confirmacao": "segredo1",
    }, follow_redirects=True)
    html = resposta.get_data(as_text=True)

    assert "Conta criada" in html
    assert "ana@exemplo.com" in html and "Sair" in html
    assert "ana@exemplo.com" in repositorio_usuarios.usuarios


def test_erro_ao_criar_conta_mantem_o_email_digitado(cliente, csrf, repositorio_usuarios):
    resposta = cliente.post("/criar-conta", data={
        "csrf_token": csrf, "email": "ana@exemplo.com", "senha": "segredo1", "confirmacao": "outra",
    })
    html = resposta.get_data(as_text=True)
    assert "confirmação de senha não confere" in html
    assert 'value="ana@exemplo.com"' in html
    assert repositorio_usuarios.usuarios == {}


def test_entrar_e_sair(cliente, csrf, componentes):
    componentes["servico_contas"].criar_conta("ana@exemplo.com", "segredo1", "segredo1")

    errado = cliente.post("/entrar", data={"csrf_token": csrf, "email": "ana@exemplo.com", "senha": "x"})
    assert "E-mail ou senha incorretos" in errado.get_data(as_text=True)

    certo = cliente.post("/entrar", data={"csrf_token": csrf, "email": "ana@exemplo.com", "senha": "segredo1"},
                         follow_redirects=True)
    assert "Você entrou como ana@exemplo.com" in certo.get_data(as_text=True)
    with cliente.session_transaction() as sessao:
        assert sessao["usuario_email"] == "ana@exemplo.com"

    novo_csrf = _csrf_atual(cliente)
    saida = cliente.post("/sair", data={"csrf_token": novo_csrf}, follow_redirects=True)
    assert "Você saiu da sua conta" in saida.get_data(as_text=True)
    with cliente.session_transaction() as sessao:
        assert "usuario_email" not in sessao


def test_formularios_de_conta_exigem_csrf(cliente, repositorio_usuarios):
    dados = {"email": "ana@exemplo.com", "senha": "segredo1", "confirmacao": "segredo1"}
    assert cliente.post("/criar-conta", data=dados).status_code == 400
    assert cliente.post("/entrar", data=dados).status_code == 400
    assert cliente.post("/sair").status_code == 400
    assert repositorio_usuarios.usuarios == {}


def test_banco_fora_do_ar_mostra_erro_ao_criar_conta(cliente, csrf, repositorio_usuarios):
    repositorio_usuarios.falhar = True
    resposta = cliente.post("/criar-conta", data={
        "csrf_token": csrf, "email": "ana@exemplo.com", "senha": "segredo1", "confirmacao": "segredo1",
    })
    assert "Não foi possível se comunicar com o banco de dados" in resposta.get_data(as_text=True)


def _csrf_atual(cliente):
    """Depois do login a sessão é renovada; abre a página para gerar um novo token CSRF."""
    cliente.get("/")
    with cliente.session_transaction() as sessao:
        return sessao["csrf_token"]
