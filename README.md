# Sistema de Replay

Aplicação web em Python que mantém sempre os últimos 10 segundos capturados por uma câmera e, com um clique, transforma esse trecho em um vídeo MP4. Os metadados de cada replay ficam em um banco PostgreSQL hospedado no [Neon](https://neon.tech/), e os vídeos podem ser assistidos direto no navegador.

![Tela principal](docs/evidencias/02_replay_salvo.png)

---

## 1. Descrição geral

O sistema abre a câmera do computador com OpenCV e captura imagens continuamente em uma thread separada. Cada imagem é comprimida em JPEG e guardada em um buffer que só mantém os últimos 10 segundos — as imagens mais antigas são descartadas automaticamente. Quando o usuário clica em **Salvar últimos 10 segundos**, o conteúdo do buffer é gravado em MP4 (H.264), o arquivo é salvo na pasta `replays/` e um registro com nome, data, horário, duração e demais informações é inserido no banco. A interface, feita com templates Flask, HTML e CSS, mostra a câmera ao vivo, o estado da conexão e o histórico de replays.

## 2. Objetivo

Permitir que qualquer pessoa, mesmo sem conhecimento técnico, registre um momento que *acabou de acontecer* — algo que uma gravação comum não consegue, porque só começa depois do clique.

## 3. Justificativa

Replays são usados em esportes, treinos, aulas práticas, monitoramento e transmissões ao vivo. A ideia central (um buffer circular de tempo fixo) é um problema clássico de estruturas de dados aplicado a vídeo. O projeto exercita orientação a objetos, programação concorrente (threads e travas), processamento de imagem, persistência em banco relacional na nuvem, desenvolvimento web e testes automatizados.

## 4. Funcionalidades

- Captura contínua da câmera em segundo plano (OpenCV).
- Buffer com os últimos 10 segundos, limitado por **tempo**, não por quantidade de imagens.
- Botão **Salvar últimos 10 segundos** que gera um MP4 com a duração real capturada.
- Gravação em H.264 (`avc1`), que toca nos navegadores; `mp4v` é usado como alternativa se o H.264 não estiver disponível.
- Registro dos metadados no PostgreSQL (Neon): nome, caminho, data/horário, duração, quantidade de imagens, FPS, resolução, codec e tamanho.
- Histórico de replays com nome, data, horário, duração, resolução e tamanho.
- Reprodução do vídeo em uma janela dentro da página (com avanço/retrocesso).
- Favoritos: uma estrela em cada replay marca/desmarca o favorito (vazada quando não é favorito, amarela e preenchida quando é).
- Duas abas: **Geral** (câmera e todos os replays) e **Favoritos** (somente os replays marcados com estrela).
- Exclusão de replay com confirmação (remove o registro e o arquivo).
- Contas de usuário: telas **Criar conta** (e-mail, senha e confirmação) e **Entrar** (e-mail e senha), acessadas pelos botões no canto superior direito. A senha é guardada apenas como *hash*; depois de entrar, o topo mostra o e-mail e o botão **Sair**.
- Indicador de câmera conectada/desconectada e selo **AO VIVO**, atualizados automaticamente.
- Reconexão automática da câmera: se ela for desconectada ou conectada depois, o sistema percebe sozinho.
- Barra que mostra quantos segundos já estão no buffer.
- Proteção contra cliques repetidos: o botão é desativado durante o salvamento e o servidor recusa salvamentos simultâneos.
- Mensagens de sucesso, erro e aviso (câmera desconectada, falha de gravação, banco indisponível).
- O sistema continua funcionando sem câmera e sem banco, informando o problema na tela.
- Interface responsiva (computador, notebook, tablet e smartphone).

## 5. Tecnologias utilizadas

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3.10+ (testado com Python 3.13) |
| Servidor web | Flask 3 |
| Câmera e vídeo | OpenCV (`opencv-python`) |
| Banco de dados | PostgreSQL no Neon |
| Interface | HTML5, CSS3 e um pouco de JavaScript (templates Jinja2 do Flask) |
| Testes | pytest |

## 6. Bibliotecas e dependências

Listadas em [`requirements.txt`](requirements.txt):

| Biblioteca | Uso |
|---|---|
| `Flask` | Rotas, templates HTML, sessão e envio dos vídeos. Traz o `Werkzeug`, cujo `werkzeug.security` gera e confere o hash das senhas |
| `opencv-python` | Captura da câmera, compressão JPEG e gravação MP4 (traz o `numpy`). No Linux o pip instala a versão `opencv-python-headless`, sem bibliotecas gráficas (é a usada na Vercel) |
| `psycopg[binary]` | Driver PostgreSQL (versão 3) para conectar ao Neon |
| `python-dotenv` | Lê as variáveis do arquivo `.env` |
| `tzdata` | Base de fusos horários usada por `FUSO_HORARIO` |
| `pytest` | Testes automatizados |

Módulos da biblioteca padrão usados: `threading`, `collections.deque`, `dataclasses`, `pathlib`, `secrets`, `logging`, `datetime`, `contextlib`, `atexit`, `re`.

## 7. Arquitetura do sistema

Cada classe tem uma única responsabilidade:

| Classe / módulo | Arquivo | Responsabilidade |
|---|---|---|
| `Config` | `config.py` | Lê e valida as variáveis de ambiente |
| `Camera` | `sistema_replay/camera.py` | Abre a câmera, captura em uma thread, reconecta, libera o dispositivo |
| `BufferReplay` | `sistema_replay/buffer.py` | Guarda as imagens dos últimos N segundos (thread-safe) |
| `GravadorVideo` | `sistema_replay/gravador.py` | Converte as imagens do buffer em MP4 e calcula o FPS real |
| `Replay` | `sistema_replay/modelos.py` | Metadados de um replay (dataclass) |
| `BancoPostgres` | `sistema_replay/repositorio.py` | Classe base dos repositórios: conexão, cursor e tratamento de erros do PostgreSQL |
| `RepositorioReplays` | `sistema_replay/repositorio.py` | Tabela `replays` (herda de `BancoPostgres`; consultas parametrizadas) |
| `RepositorioUsuarios` | `sistema_replay/repositorio.py` | Tabela `usuarios` (herda de `BancoPostgres`) |
| `Usuario` | `sistema_replay/modelos.py` | Dados de uma conta (dataclass); guarda o hash da senha, nunca a senha |
| `ServicoContas` | `sistema_replay/contas.py` | Regras das contas: validar e-mail e senha, criar conta, conferir login |
| `rotas_contas` | `sistema_replay/rotas_contas.py` | Rotas `/criar-conta`, `/entrar` e `/sair` |
| `ServicoReplay` | `sistema_replay/servico.py` | Regras de negócio: salvar, listar, favoritar, excluir; impede salvamentos simultâneos |
| `rotas` | `sistema_replay/rotas.py` | Rotas HTTP do Flask e proteção CSRF |
| `app` | `app.py` | Monta os objetos, registra as rotas e inicia o servidor |

Fluxo de um replay:

```
Câmera ──(thread de captura)──► JPEG ──► BufferReplay (últimos 10 s)
                                   └──► /video-feed (transmissão ao vivo)

Clique "Salvar" ──► POST /replays ──► ServicoReplay
                                        ├─ BufferReplay.obter_frames()
                                        ├─ GravadorVideo.gravar()  ──► replays/replay_AAAAMMDD_HHMMSS_xxxx.mp4
                                        └─ RepositorioReplays.inserir() ──► PostgreSQL (Neon)
```

Decisões técnicas importantes:

- **Imagens em JPEG no buffer.** 10 s a 30 FPS em 640×480 sem compressão ocupariam cerca de 276 MB; em JPEG ficam na faixa de poucas dezenas de MB. O mesmo JPEG serve para a transmissão ao vivo, então cada imagem é comprimida uma única vez.
- **FPS medido, não presumido.** Cada imagem guarda o instante de captura. O FPS do vídeo é calculado por `(imagens − 1) / intervalo`, então o MP4 tem a duração real, mesmo que a câmera entregue menos quadros do que anuncia.
- **Buffer limitado por tempo.** Se a câmera for desconectada, as imagens antigas expiram e o sistema não salva um "replay" de minutos atrás.
- **Falha no banco não apaga o vídeo.** Se o MP4 foi gravado mas o banco falhou, o arquivo é mantido e o usuário é avisado.

## 8. Estrutura de pastas

```
sistema-replay-python-final/
├── app.py                    # ponto de entrada (python app.py)
├── config.py                 # configurações via variáveis de ambiente
├── requirements.txt
├── pytest.ini
├── .env.example              # modelo de configuração (sem credenciais)
├── vercel.json               # configuração da versão online (Vercel)
├── .vercelignore             # arquivos que nunca vão para a Vercel (.env, vídeos, testes…)
├── api/
│   └── index.py              # ponto de entrada da versão online (modo demonstração)
├── db/
│   └── schema.sql            # estrutura das tabelas replays e usuarios
├── sistema_replay/
│   ├── camera.py             # Camera
│   ├── buffer.py             # BufferReplay
│   ├── gravador.py           # GravadorVideo, ResultadoGravacao, ErroGravacao
│   ├── modelos.py            # Replay, Usuario
│   ├── repositorio.py        # BancoPostgres, RepositorioReplays, RepositorioUsuarios, ErroBancoDados
│   ├── servico.py            # ServicoReplay e exceções de negócio
│   ├── contas.py             # ServicoContas, ErroConta
│   ├── rotas.py              # rotas Flask dos replays e proteção CSRF
│   └── rotas_contas.py       # rotas de criar conta, entrar e sair
├── templates/
│   ├── base.html             # cabeçalho comum (status da câmera e botões de conta)
│   ├── index.html            # página principal (abas Geral e Favoritos)
│   └── conta.html            # telas Entrar e Criar conta
├── static/
│   ├── style.css             # identidade visual
│   └── app.js                # status ao vivo, player e confirmações
├── tests/                    # testes pytest
├── docs/
│   ├── diagrama_classes.puml # diagrama UML editável (PlantUML)
│   ├── diagrama_classes.html # versão visual do diagrama
│   ├── diagrama_classes.png  # imagem para o relatório
│   ├── relatorio.md          # relatório acadêmico
│   ├── testes_manuais.md     # roteiro e resultados de testes com câmera
│   └── evidencias/           # capturas de tela e saída dos testes
└── replays/                  # vídeos gerados (criada automaticamente, fora do Git)
```

## 9. Diagrama de classes

![Diagrama de classes](docs/diagrama_classes.png)

Fonte editável em PlantUML: [`docs/diagrama_classes.puml`](docs/diagrama_classes.puml). Para gerar a imagem pelo PlantUML, use `java -jar plantuml.jar docs/diagrama_classes.puml` ou cole o conteúdo em <https://www.plantuml.com/plantuml>. A imagem incluída aqui foi gerada a partir de `docs/diagrama_classes.html`, que tem o mesmo conteúdo.

## 10. Banco de dados Neon

O Neon é um PostgreSQL gerenciado na nuvem com plano gratuito. O banco guarda **somente metadados**; os vídeos ficam no disco.

### Estrutura (`db/schema.sql`)

| Coluna | Tipo | Descrição |
|---|---|---|
| `id` | `BIGINT` identity, **chave primária** | Identificador do replay |
| `nome_arquivo` | `VARCHAR(255)` único | Nome do MP4 (ex.: `replay_20261206_201900_2962.mp4`) |
| `caminho_arquivo` | `TEXT` | Caminho onde o arquivo foi salvo |
| `criado_em` | `TIMESTAMPTZ` | Data e horário de criação (com fuso) |
| `duracao_segundos` | `NUMERIC(6,2)` > 0 | Duração do vídeo |
| `total_frames` | `INTEGER` > 0 | Quantidade de imagens |
| `fps` | `NUMERIC(6,2)` > 0 | Quadros por segundo medidos |
| `largura`, `altura` | `INTEGER` > 0 | Resolução |
| `codec` | `VARCHAR(16)` | `avc1` (H.264) ou `mp4v` |
| `tamanho_bytes` | `BIGINT` > 0 | Tamanho do arquivo |
| `favorito` | `BOOLEAN`, padrão `false` | Se o replay foi marcado com a estrela |

Há também um índice em `criado_em` para listar os mais recentes primeiro. Tabela `usuarios` (mesmo script):

| Coluna | Tipo | Descrição |
|---|---|---|
| `id` | `BIGINT` identity, **chave primária** | Identificador da conta |
| `email` | `VARCHAR(254)` único | E-mail em letras minúsculas |
| `senha_hash` | `TEXT` | Hash da senha (`werkzeug.security`, algoritmo scrypt). A senha em si nunca é gravada |
| `criado_em` | `TIMESTAMPTZ` | Data de criação da conta |

Bancos criados antes da opção de favoritos recebem a coluna `favorito` automaticamente ao iniciar o sistema (`ALTER TABLE ... ADD COLUMN IF NOT EXISTS`), sem perder os replays existentes. Todas as consultas usam parâmetros (`%s`), o que impede SQL injection.

### Como configurar o Neon

1. Crie uma conta em <https://neon.tech/> e crie um projeto (qualquer região; a mais próxima é melhor).
2. No painel do projeto, clique em **Connect** e copie a *connection string*. Ela tem o formato:
   `postgresql://USUARIO:SENHA@ep-xxxx.REGIAO.aws.neon.tech/NOME_DO_BANCO?sslmode=require`
3. Cole a string na variável `DATABASE_URL` do arquivo `.env` (veja a próxima seção).
4. A tabela é criada automaticamente quando o sistema inicia. Se preferir criar manualmente, abra o **SQL Editor** do Neon e execute o conteúdo de `db/schema.sql` (o script pode ser executado mais de uma vez).

Sem `DATABASE_URL`, o sistema continua capturando e gravando os vídeos, mas o histórico mostra o aviso *Banco de dados indisponível* e os replays não são registrados.

## 11. Configuração das variáveis de ambiente

Copie o modelo e edite o `.env`:

```bash
# Windows (PowerShell)
Copy-Item .env.example .env

# macOS / Linux
cp .env.example .env
```

| Variável | Obrigatória | Padrão | Descrição |
|---|---|---|---|
| `DATABASE_URL` | sim (para o histórico) | — | Connection string do Neon |
| `SECRET_KEY` | recomendada | aleatória a cada execução | Chave da sessão do Flask. Gere com `python -c "import secrets; print(secrets.token_hex(32))"` |
| `CAMERA_INDICE` | não | `0` | Índice da câmera (0 = padrão; use 1, 2… para outras) |
| `CAMERA_LARGURA` / `CAMERA_ALTURA` | não | `640` / `480` | Resolução solicitada à câmera |
| `DURACAO_REPLAY` | não | `10` | Segundos guardados no buffer (1 a 60) |
| `PASTA_REPLAYS` | não | `replays` | Pasta dos vídeos (relativa ao projeto ou absoluta) |
| `FUSO_HORARIO` | não | fuso do computador | Fuso para exibir data e horário dos replays (ex.: `America/Sao_Paulo`) |
| `MODO_DEMONSTRACAO` | não | `false` | `true` desliga a câmera e deixa os replays somente leitura. Usado só na versão online |
| `HOST` / `PORTA` | não | `127.0.0.1` / `5000` | Endereço do servidor. Use `HOST=0.0.0.0` para abrir no celular pela rede local |

O arquivo `.env` está no `.gitignore` e **nunca** deve ser enviado ao GitHub.

## 12. Instalação do Python e dependências

1. Instale o Python 3.10 ou mais recente em <https://www.python.org/downloads/>. No Windows, marque **Add python.exe to PATH** durante a instalação.
2. Confira a instalação:

   ```bash
   python --version
   ```

   No Windows, se o comando `python` abrir a Microsoft Store, use `py` no lugar de `python` nos comandos abaixo.

3. Baixe o projeto:

   ```bash
   git clone https://github.com/skitzmini/sistema-replay-python-final.git
   cd sistema-replay-python-final
   ```

## 13. Configuração do ambiente virtual

```bash
python -m venv .venv
```

Ative o ambiente:

```bash
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Windows (Prompt de Comando)
.venv\Scripts\activate.bat

# macOS / Linux
source .venv/bin/activate
```

> Se o PowerShell bloquear a ativação, execute uma vez: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

Instale as dependências:

```bash
pip install -r requirements.txt
```

## 14. Instruções de execução

Com o ambiente virtual ativo e o `.env` configurado:

```bash
python app.py
```

Abra <http://127.0.0.1:5000> no navegador. Para encerrar, pressione `Ctrl+C` no terminal — a câmera é liberada automaticamente.

### Versão online de demonstração (Vercel)

Endereço: <https://sistema-replay.vercel.app>

Os servidores da Vercel não têm câmera e não guardam arquivos, por isso a versão online roda em **modo demonstração** (`api/index.py` define `MODO_DEMONSTRACAO=true` e `FUSO_HORARIO=America/Sao_Paulo`):

- mostra a interface, as abas e a lista de replays salvos no Neon (o mesmo banco do sistema local);
- permite criar conta, entrar e sair;
- **não** captura, grava nem reproduz vídeos, e não deixa favoritar nem excluir (somente leitura). Um aviso amarelo explica isso na página.

`DATABASE_URL` e `SECRET_KEY` ficam cadastradas como variáveis secretas no projeto da Vercel, nunca no código. Para publicar de novo: `vercel deploy --prod` (com a ferramenta da Vercel instalada e logada).

## 15. Como utilizar o sistema

1. Ao abrir a página, verifique o indicador no canto superior direito: **verde** = câmera conectada; **amarelo** = desconectada.
2. Com a câmera conectada, a imagem ao vivo aparece com o selo **AO VIVO**. A barra abaixo do botão mostra quantos segundos já estão no buffer.
3. Quando algo interessante acontecer, clique em **Salvar últimos 10 segundos**. O botão mostra *Salvando replay…* e fica bloqueado até terminar.
4. Uma mensagem verde confirma o salvamento, e o replay aparece no topo de **Replays salvos** com nome, data, horário, duração, resolução e tamanho.
5. Clique em **Reproduzir** para assistir em uma janela. Feche no **×**, com `Esc` ou clicando fora do vídeo.
6. Para marcar um replay como favorito, clique na **estrela** ao lado da lixeira: ela fica amarela. Clique de novo para desmarcar.
7. Use as abas no topo: **Geral** mostra a câmera e todos os replays; **Favoritos** mostra somente os replays com estrela.
8. Para apagar um replay, clique no ícone de lixeira e confirme em **Excluir**.
9. Para criar uma conta, clique em **Criar conta** no canto superior direito, preencha e-mail, senha (pelo menos 6 caracteres) e a confirmação. Você entra automaticamente. Depois, use **Entrar** com o mesmo e-mail e senha, e **Sair** para encerrar a sessão.
10. Se a câmera for desconectada, a página avisa e o sistema volta a capturar sozinho quando ela for reconectada.

## 16. Como executar os testes

```bash
python -m pytest
```

Os testes não precisam de câmera nem de internet: a câmera é simulada com *mocks* e o banco é substituído por um repositório em memória. Resultado da última execução: **86 testes aprovados e 7 pulados** (os 7 de banco real, sem `TEST_DATABASE_URL`). A execução anterior, de antes dos favoritos e das contas, está em [`docs/evidencias/pytest_resultado.txt`](docs/evidencias/pytest_resultado.txt).

Sete testes usam um PostgreSQL real e só rodam quando `TEST_DATABASE_URL` está definida. **Eles apagam e recriam as tabelas `replays` e `usuarios`**, então use um banco de testes — por exemplo, um *branch* de testes no Neon ou um PostgreSQL local com Docker:

```bash
docker run -d --rm --name replay-pg-teste -e POSTGRES_PASSWORD=teste_local -e POSTGRES_DB=replay_teste -p 55432:5432 postgres:17-alpine

# PowerShell
$env:TEST_DATABASE_URL="postgresql://postgres:teste_local@localhost:55432/replay_teste"; python -m pytest

# macOS / Linux
TEST_DATABASE_URL="postgresql://postgres:teste_local@localhost:55432/replay_teste" python -m pytest
```

O que é coberto:

| Arquivo | Verifica |
|---|---|
| `test_buffer.py` | janela de tempo, descarte das imagens antigas, ordem, cópia, uso por várias threads |
| `test_camera.py` | captura e JPEG, ausência de câmera, reconexão, erro inesperado, liberação do dispositivo |
| `test_gravador.py` | MP4 válido, FPS e duração reais, redimensionamento, imagem corrompida, falta de codec, remoção de arquivo parcial, nomes com caminho |
| `test_servico.py` | salvar, buffer vazio, banco fora do ar (vídeo mantido), salvamentos simultâneos, favoritar, exclusão |
| `test_repositorio.py` | banco não configurado, falha de conexão, consultas parametrizadas, CRUD real no PostgreSQL, favoritos, migração da coluna `favorito`, restrições |
| `test_rotas.py` | página inicial, API de status, salvar, CSRF, reprodução com *Range*, caminhos inválidos, favoritar, abas Geral e Favoritos, excluir, banco indisponível, transmissão, modo demonstração (somente leitura), fuso horário |
| `test_contas.py` | criar conta (hash da senha, e-mail inválido, senha curta, confirmação diferente, e-mail repetido), login certo e errado, sair, CSRF, banco indisponível |
| `test_config.py` | valores padrão, leitura e validação das variáveis |

O roteiro de testes manuais com câmera física está em [`docs/testes_manuais.md`](docs/testes_manuais.md).

## 17. Estrutura de armazenamento dos vídeos

- Os vídeos ficam em `replays/` (ou na pasta definida em `PASTA_REPLAYS`), criada automaticamente.
- Nome do arquivo: `replay_AAAAMMDD_HHMMSS_xxxx.mp4` — data e horário do salvamento mais 4 caracteres aleatórios, para nunca sobrescrever um arquivo.
- Formato: MP4 com vídeo H.264 (`avc1`). Se o OpenCV do computador não tiver H.264, usa `mp4v`; nesse caso o arquivo pode não tocar no navegador, mas abre em players como o VLC.
- Os vídeos são servidos pela rota `/videos/<nome>`, que só entrega arquivos de dentro da pasta de replays.
- O banco guarda apenas a referência (nome e caminho). A pasta `replays/` e os arquivos `.mp4` estão no `.gitignore`.

## 18. Limitações conhecidas

- **Servidor de desenvolvimento.** O sistema usa o servidor embutido do Flask, adequado para uso local e apresentação, não para produção na internet.
- **Versão online sem câmera.** Na Vercel o sistema é só uma vitrine: lista os replays do banco e tem as contas, mas não grava nem reproduz vídeos (eles ficam no computador onde foram gravados).
- **Contas simples.** Criar conta e entrar funcionam, mas o login ainda não restringe nada: a câmera e os replays continuam acessíveis sem entrar, e os replays não são separados por usuário. Não há recuperação de senha nem limite de tentativas de login.
- **Uma câmera por vez** (escolhida por `CAMERA_INDICE`). Enquanto o sistema estiver aberto, outros programas podem não conseguir usar a mesma câmera.
- **Somente vídeo, sem áudio.** O OpenCV não captura som.
- **Tamanho dos arquivos.** O codificador H.264 incluído no OpenCV para Windows prioriza compatibilidade: um replay de 10 s em 640×480 a 30 FPS ocupou cerca de 11 MB nos testes.
- **Banco fora do ar deixa a página lenta.** Cada carregamento espera até o tempo limite de conexão (5 s por endereço) antes de mostrar o aviso.
- **Avisos do OpenCV no terminal.** Sem câmera conectada, o OpenCV escreve avisos no terminal a cada tentativa de reconexão (a cada 3 s). Eles não afetam o funcionamento.
- **Vídeos e banco podem divergir** se arquivos forem apagados manualmente da pasta, ou se o banco falhar no momento do salvamento (o vídeo é mantido, mas não aparece no histórico).
- **A transmissão ao vivo** usa MJPEG e tem um pequeno atraso; cada aba aberta mantém uma conexão com o servidor.

## 19. Considerações finais

O projeto partiu de uma versão inicial com duas classes (`Camera` e `Replay`) e uma lista em memória. A evolução manteve o objetivo e a ideia do buffer circular, mas separou as responsabilidades em classes menores, trocou a lista em memória por PostgreSQL no Neon, passou a gravar H.264 compatível com navegadores, corrigiu a duração dos vídeos usando o FPS medido, adicionou reconexão da câmera, proteção contra envios duplicados e CSRF, e uma interface responsiva com histórico, player, favoritos com abas, exclusão e contas de usuário (criar conta e entrar). Também ganhou uma versão online de demonstração na Vercel. O código é coberto por 93 testes automatizados (86 rodam sempre; 7 precisam de um PostgreSQL de testes) e foi validado com uma webcam real.

Documentação acadêmica: [`docs/relatorio.md`](docs/relatorio.md).
