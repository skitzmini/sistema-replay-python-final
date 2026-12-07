# Testes manuais com câmera

Este documento traz o roteiro de testes com câmera física e o registro do que já foi executado.

**Legenda:** ✅ realizado e aprovado · ⏳ pendente (precisa ser executado pelo desenvolvedor)

## Ambiente da execução registrada

| Item | Valor |
|---|---|
| Data | 06/12/2026 |
| Sistema operacional | Windows 11 Home |
| Python | 3.13 |
| OpenCV | 4.14.0 (`opencv-python`) |
| Câmera | USB2.0 FHD UVC WebCam (integrada), índice 0, 640×480 |
| Banco | PostgreSQL 17 local em Docker (`postgres:17-alpine`) nos testes 1–15; Neon (PostgreSQL 18.7) no teste 16 |
| Navegador | Chromium (automatizado com Playwright) |

> Observação: durante a execução, a webcam enviou uma imagem cinza com um ícone de câmera riscada. Essa imagem vem do próprio driver da câmera (comportamento típico de obturador de privacidade fechado ou bloqueio de privacidade do Windows), não do sistema. A captura, o buffer, a gravação e a reprodução funcionaram normalmente com essas imagens reais. Para as evidências finais, abra o obturador e repita os testes 1 a 4.

## Roteiro e resultados

| # | Teste | Como executar | Resultado esperado | Situação |
|---|---|---|---|---|
| 1 | Inicialização com câmera | `python app.py` com a câmera conectada | Log `Câmera 0 conectada.`; página mostra indicador verde e selo AO VIVO | ✅ Evidência `evidencias/01_tela_inicial_camera_conectada.png` |
| 2 | Buffer de 10 s | Aguardar ~10 s com a página aberta | Barra mostra ~10 s no buffer | ✅ `/api/status` retornou `segundos_no_buffer: 9.9` |
| 3 | Salvar replay | Clicar em **Salvar últimos 10 segundos** | Mensagem verde; replay no topo do histórico | ✅ `replay_20261206_201900_2962.mp4` — evidência `02_replay_salvo.png` |
| 4 | Conferir o MP4 | `ffprobe` no arquivo gerado | H.264, 640×480, ~10 s | ✅ `h264 Baseline, yuv420p, 640×480, 300 frames, 30,08 fps, 9,97 s` |
| 5 | Registro no banco | `SELECT * FROM replays` | Linha com os mesmos metadados | ✅ id, nome, `criado_em`, 9,97 s, 300 frames, 30,08 fps, `avc1`, 11.523.827 bytes |
| 6 | Reproduzir | Clicar em **Reproduzir** | Vídeo toca na janela | ✅ `duration 9.97`, `readyState 4`, tempo avançando, sem erro — `03_reproducao_replay.png` |
| 7 | Excluir | Lixeira → **Excluir** | Registro e arquivo removidos | ✅ Arquivo apagado de `replays/` e linha removida do banco — `04_confirmacao_exclusao.png` |
| 8 | Envio duplicado | Dois `POST /replays` simultâneos (curl) | Apenas um replay salvo; o outro recebe aviso | ✅ 1 replay novo no banco, 1 mensagem "Já existe um replay sendo salvo" |
| 9 | Sem câmera | `CAMERA_INDICE=7` (índice inexistente) | Página abre; indicador amarelo; mensagem de câmera desconectada; botão desativado | ✅ `06_camera_e_banco_indisponiveis.png` |
| 10 | Banco indisponível | `DATABASE_URL` apontando para porta fechada | Página abre com aviso "Banco de dados indisponível" | ✅ `06_camera_e_banco_indisponiveis.png` |
| 11 | Liberação da câmera | Iniciar, chamar `Camera.parar()` e abrir a câmera em outro objeto | Câmera reabre normalmente | ✅ `camera reaberta por outro processo apos parar(): True` |
| 12 | Câmera durante falha do banco | Iniciar com banco inacessível | Câmera conecta e enche o buffer enquanto o banco é testado | ✅ buffer com 9,9 s logo após iniciar |
| 13 | Layout em smartphone | Janela de 390×844 | Uma coluna, botões acessíveis, sem rolagem horizontal | ✅ `05_smartphone.png` (emulação no navegador) |
| 14 | Desconectar a câmera durante o uso | Remover a câmera USB com o sistema aberto | Em ~2 s: indicador amarelo, transmissão substituída pelo aviso | ⏳ Requer câmera USB externa |
| 15 | Reconectar a câmera | Conectar a câmera de novo | Em até ~3 s volta ao verde e à transmissão | ⏳ Requer câmera USB externa (reconexão coberta por teste automatizado com mock) |
| 16 | Neon real | Configurar `DATABASE_URL` do Neon e repetir os testes 3, 5 e 7 | Mesmo comportamento com o banco na nuvem | ✅ (06/12/2026, Neon PostgreSQL 18.7, região São Paulo): tabela criada pelo sistema; 2 replays salvos pela interface (`replay_20261206_220324_c4cd.mp4` — 9,98 s, 249 frames; `replay_20261206_220338_9f5c.mp4` — 10,00 s, 250 frames; 640×480) e reproduzidos no navegador; registros conferidos no SQL Editor — `07_neon_sql_editor.png`. Exclusão: replay id 4 salvo e excluído pela interface; linha removida do Neon e arquivo removido de `replays/`; um segundo pedido de exclusão do mesmo id (clique duplo) foi tratado sem erro. Os 4 testes automatizados de banco real também passaram no Neon — `pytest_resultado_neon.txt` |
| 17 | Dispositivos reais | Abrir com `HOST=0.0.0.0` em tablet/celular na mesma rede | Página utilizável e vídeo reproduz | ⏳ |
| 18 | Outros navegadores | Firefox e Edge | Vídeo H.264 reproduz | ⏳ |
| 19 | Imagem real da câmera | Abrir o obturador e repetir 1–6 | Evidências com imagem real | ⏳ |

## Comandos usados na verificação

```bash
# Metadados do MP4 (requer ffmpeg instalado)
ffprobe -v error -show_entries stream=codec_name,profile,pix_fmt,width,height,r_frame_rate,nb_frames:format=duration -of default=nw=1 replays/ARQUIVO.mp4

# Conteúdo da tabela (PostgreSQL local em Docker)
docker exec replay-pg-teste psql -U postgres -d replay_teste -c "SELECT * FROM replays"

# Status da câmera e do buffer
curl http://127.0.0.1:5000/api/status
```

No Neon, a consulta `SELECT * FROM replays ORDER BY criado_em DESC;` pode ser executada no **SQL Editor** do painel.
