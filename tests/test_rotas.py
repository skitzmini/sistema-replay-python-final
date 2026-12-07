import time

from conftest import criar_frames
from test_repositorio import criar_replay


def encher_buffer(componentes, quantidade=41):
    agora = time.monotonic()
    for instante, jpeg in criar_frames(quantidade=quantidade, inicio=agora - (quantidade - 1) / 20):
        componentes["buffer"].adicionar(jpeg, instante)


def test_pagina_inicial(cliente):
    resposta = cliente.get("/")
    html = resposta.get_data(as_text=True)
    assert resposta.status_code == 200
    assert "Sistema de Replay" in html
    assert "Salvar últimos 10 segundos" in html
    assert "Câmera desconectada" in html
    assert "Nenhum replay salvo ainda" in html


def test_versao_local_nao_mostra_aviso_de_demonstracao(cliente):
    html = cliente.get("/").get_data(as_text=True)
    assert "Versão online de demonstração" not in html
    assert 'data-modo="local"' in html


def _app_demonstracao(config, repositorio, repositorio_usuarios):
    from app import criar_app
    config.modo_demonstracao = True
    return criar_app(config, repositorio=repositorio, repositorio_usuarios=repositorio_usuarios)


def test_modo_demonstracao_mostra_replays_sem_botoes(config, repositorio, repositorio_usuarios, componentes, csrf):
    # Cria um replay pelo app normal e depois abre o mesmo banco no modo demonstração.
    encher_buffer(componentes)
    replay = componentes["servico"].salvar_ultimos_segundos()

    demo = _app_demonstracao(config, repositorio, repositorio_usuarios).test_client()
    html = demo.get("/").get_data(as_text=True)
    assert "Versão online de demonstração" in html and 'data-modo="demonstracao"' in html
    assert replay.nome_arquivo in html
    assert "js-reproduzir" not in html and "botao--favorito" not in html and "js-excluir" not in html
    assert 'id="botao-salvar" class="botao botao--principal" type="submit" disabled' in html


def test_modo_demonstracao_bloqueia_alteracoes(config, repositorio, repositorio_usuarios, componentes):
    replay = repositorio.inserir(criar_replay("protegido.mp4"))

    demo = _app_demonstracao(config, repositorio, repositorio_usuarios).test_client()
    demo.get("/")
    with demo.session_transaction() as sessao:
        token = sessao["csrf_token"]

    for caminho in ("/replays", f"/replays/{replay.id}/favorito", f"/replays/{replay.id}/excluir"):
        resposta = demo.post(caminho, data={"csrf_token": token}, follow_redirects=True)
        assert "somente leitura" in resposta.get_data(as_text=True)

    assert repositorio.replays[replay.id].favorito is False  # nada mudou
    assert replay.id in repositorio.replays


def test_fuso_horario_de_exibicao(config, repositorio, repositorio_usuarios, monkeypatch):
    from datetime import datetime, timezone

    from app import criar_app
    from sistema_replay import modelos
    from sistema_replay.modelos import Replay
    monkeypatch.setattr(modelos, "FUSO_EXIBICAO", None)  # restaura o fuso ao fim do teste
    config.fuso_horario = "America/Sao_Paulo"
    criar_app(config, repositorio=repositorio, repositorio_usuarios=repositorio_usuarios)
    utc = Replay("a.mp4", "a", datetime(2026, 12, 7, 1, 56, 24, tzinfo=timezone.utc), 10, 300, 30, 640, 480, "avc1", 1)
    assert (utc.data, utc.horario) == ("06/12/2026", "22:56:24")


def test_status_da_api(cliente, componentes):
    encher_buffer(componentes)
    dados = cliente.get("/api/status").get_json()
    assert dados["camera_conectada"] is False
    assert dados["duracao_replay"] == 10
    assert dados["segundos_no_buffer"] == 2.0
    assert dados["salvando"] is False


def test_salvar_replay_pela_rota(cliente, componentes, csrf, repositorio):
    encher_buffer(componentes)
    resposta = cliente.post("/replays", data={"csrf_token": csrf}, follow_redirects=True)
    html = resposta.get_data(as_text=True)

    assert resposta.status_code == 200
    assert "Replay salvo" in html
    assert len(repositorio.replays) == 1
    replay = next(iter(repositorio.replays.values()))
    assert replay.nome_arquivo in html
    assert f"/videos/{replay.nome_arquivo}" in html


def test_salvar_sem_imagens_mostra_erro(cliente, csrf):
    resposta = cliente.post("/replays", data={"csrf_token": csrf}, follow_redirects=True)
    assert "Ainda não há imagens no buffer" in resposta.get_data(as_text=True)


def test_post_sem_token_csrf_e_recusado(cliente, componentes, repositorio):
    encher_buffer(componentes)
    assert cliente.post("/replays").status_code == 400
    assert cliente.post("/replays", data={"csrf_token": "falso"}).status_code == 400
    assert repositorio.replays == {}


def test_reproduzir_video_salvo(cliente, componentes, csrf, repositorio):
    encher_buffer(componentes)
    cliente.post("/replays", data={"csrf_token": csrf})
    nome = next(iter(repositorio.replays.values())).nome_arquivo

    resposta = cliente.get(f"/videos/{nome}")
    assert resposta.status_code == 200
    assert resposta.mimetype == "video/mp4"
    assert len(resposta.data) > 0

    parcial = cliente.get(f"/videos/{nome}", headers={"Range": "bytes=0-99"})
    assert parcial.status_code == 206  # necessário para avançar/voltar no player
    assert len(parcial.data) == 100


def test_video_inexistente_ou_fora_da_pasta(cliente):
    assert cliente.get("/videos/nao_existe.mp4").status_code == 404
    assert cliente.get("/videos/..%2Fapp.py").status_code == 404
    assert cliente.get("/videos/../app.py").status_code == 404


def test_excluir_replay(cliente, componentes, csrf, repositorio):
    encher_buffer(componentes)
    cliente.post("/replays", data={"csrf_token": csrf})
    replay_id = next(iter(repositorio.replays))

    resposta = cliente.post(f"/replays/{replay_id}/excluir", data={"csrf_token": csrf},
                            follow_redirects=True)
    assert "excluído" in resposta.get_data(as_text=True)
    assert repositorio.replays == {}


def test_favoritar_e_desfavoritar_pela_rota(cliente, componentes, csrf, repositorio):
    encher_buffer(componentes)
    cliente.post("/replays", data={"csrf_token": csrf})
    replay_id = next(iter(repositorio.replays))

    html = cliente.get("/").get_data(as_text=True)
    assert 'aria-pressed="false"' in html and "botao--favorito-ativo" not in html

    resposta = cliente.post(f"/replays/{replay_id}/favorito", data={"csrf_token": csrf})
    assert resposta.status_code == 302
    assert resposta.headers["Location"].endswith(f"#replay-{replay_id}")
    assert repositorio.replays[replay_id].favorito is True
    html = cliente.get("/").get_data(as_text=True)
    assert 'aria-pressed="true"' in html and "botao--favorito-ativo" in html

    cliente.post(f"/replays/{replay_id}/favorito", data={"csrf_token": csrf})
    assert repositorio.replays[replay_id].favorito is False


def test_favoritar_sem_token_csrf_e_recusado(cliente, componentes, csrf, repositorio):
    encher_buffer(componentes)
    cliente.post("/replays", data={"csrf_token": csrf})
    replay_id = next(iter(repositorio.replays))
    assert cliente.post(f"/replays/{replay_id}/favorito").status_code == 400
    assert repositorio.replays[replay_id].favorito is False


def test_aba_favoritos_mostra_apenas_favoritos(cliente, componentes, csrf, repositorio):
    encher_buffer(componentes)
    cliente.post("/replays", data={"csrf_token": csrf})
    cliente.post("/replays", data={"csrf_token": csrf})
    favorito, comum = sorted(repositorio.replays.values(), key=lambda r: r.id)
    cliente.post(f"/replays/{favorito.id}/favorito", data={"csrf_token": csrf})

    geral = cliente.get("/").get_data(as_text=True)
    assert favorito.nome_arquivo in geral and comum.nome_arquivo in geral
    assert "Salvar últimos 10 segundos" in geral  # a aba Geral tem a câmera

    aba = cliente.get("/?aba=favoritos").get_data(as_text=True)
    assert "Replays favoritos" in aba
    assert favorito.nome_arquivo in aba and comum.nome_arquivo not in aba
    assert "Salvar últimos 10 segundos" not in aba  # a aba Favoritos é só a lista


def test_aba_favoritos_vazia(cliente):
    html = cliente.get("/?aba=favoritos").get_data(as_text=True)
    assert "Nenhum replay favorito ainda" in html


def test_aba_invalida_abre_a_geral(cliente):
    html = cliente.get("/?aba=qualquer").get_data(as_text=True)
    assert "Salvar últimos 10 segundos" in html


def test_acoes_na_aba_favoritos_voltam_para_ela(cliente, componentes, csrf, repositorio):
    encher_buffer(componentes)
    cliente.post("/replays", data={"csrf_token": csrf})
    replay_id = next(iter(repositorio.replays))

    resposta = cliente.post(f"/replays/{replay_id}/favorito",
                            data={"csrf_token": csrf, "aba": "favoritos"})
    assert "aba=favoritos" in resposta.headers["Location"]

    resposta = cliente.post(f"/replays/{replay_id}/excluir",
                            data={"csrf_token": csrf, "aba": "favoritos"})
    assert "aba=favoritos" in resposta.headers["Location"]


def test_favoritar_inexistente_mostra_erro(cliente, csrf):
    resposta = cliente.post("/replays/42/favorito", data={"csrf_token": csrf}, follow_redirects=True)
    assert "Replay não encontrado" in resposta.get_data(as_text=True)


def test_excluir_inexistente_mostra_erro(cliente, csrf):
    resposta = cliente.post("/replays/42/excluir", data={"csrf_token": csrf}, follow_redirects=True)
    assert "Replay não encontrado" in resposta.get_data(as_text=True)


def test_banco_fora_do_ar_nao_derruba_a_pagina(cliente, repositorio):
    repositorio.falhar = True
    resposta = cliente.get("/")
    html = resposta.get_data(as_text=True)
    assert resposta.status_code == 200
    assert "Banco de dados indisponível" in html


def test_video_feed_encerra_quando_nao_ha_camera(cliente, monkeypatch):
    from sistema_replay import rotas
    relogio = iter(range(0, 100, 3))  # cada chamada avança 3 s
    monkeypatch.setattr(rotas.time, "monotonic", lambda: next(relogio))
    monkeypatch.setattr(rotas.time, "sleep", lambda s: None)
    resposta = cliente.get("/video-feed")
    assert resposta.mimetype == "multipart/x-mixed-replace"
    assert resposta.data == b""


def test_video_feed_envia_imagem_da_camera(cliente, componentes, monkeypatch):
    camera = componentes["camera"]
    monkeypatch.setattr(type(camera), "obter_jpeg", lambda self: b"\xff\xd8JPEG")
    resposta = cliente.get("/video-feed", buffered=False)
    primeiro_pedaco = next(resposta.response)
    resposta.close()
    assert b"Content-Type: image/jpeg" in primeiro_pedaco and b"\xff\xd8JPEG" in primeiro_pedaco
