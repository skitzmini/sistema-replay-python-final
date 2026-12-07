# Relatório — Sistema de Replay

**Disciplina:** Programação Orientada a Objetos
**Professor:** Wesin Alves
**Aluno:** Enrico Cesar Dantas (trabalho individual)
**Repositório:** <https://github.com/skitzmini/sistema-replay-python-final> · **Versão online:** <https://sistema-replay.vercel.app>
**Data:** dezembro de 2026

---

## 1. Título

**Sistema de Replay: captura contínua de câmera com gravação dos últimos 10 segundos em vídeo.**

## 2. Descrição

O Sistema de Replay é uma aplicação web em Python que mantém, a todo momento, os últimos 10 segundos capturados por uma câmera. Quando o usuário clica em **Salvar últimos 10 segundos**, esse trecho vira um arquivo MP4, os dados do vídeo são registrados em um banco PostgreSQL na nuvem (Neon) e o replay passa a aparecer em um histórico, onde pode ser assistido ou excluído.

Funcionamento resumido:

1. Uma thread da classe `Camera` lê imagens da câmera com OpenCV, comprime cada uma em JPEG e entrega para o `BufferReplay`.
2. O `BufferReplay` guarda apenas as imagens dos últimos 10 segundos, descartando as mais antigas.
3. No clique, o `ServicoReplay` copia o buffer, o `GravadorVideo` escreve o MP4 (H.264) e o `RepositorioReplays` insere os metadados no banco.
4. A página (Flask + HTML + CSS) mostra a câmera ao vivo, o estado da conexão, a quantidade de segundos no buffer e o histórico.

## 3. Justificativa

Uma gravação comum só registra o que acontece *depois* do clique. Em treinos esportivos, aulas práticas, experimentos e monitoramento, o momento importante muitas vezes já passou quando alguém decide gravar. Um buffer circular resolve isso: o sistema está sempre "lembrando" dos últimos segundos.

Do ponto de vista acadêmico, o projeto reúne vários conteúdos em um sistema pequeno e completo: orientação a objetos, estruturas de dados (fila com descarte por tempo), concorrência (threads e travas), processamento de imagem e vídeo, banco de dados relacional na nuvem, desenvolvimento web, segurança básica e testes automatizados.

## 4. Bibliotecas utilizadas

| Biblioteca | Versão testada | Finalidade |
|---|---|---|
| Flask | 3.1 | Servidor web, rotas, templates Jinja2, sessão, envio dos vídeos; o Werkzeug (instalado com o Flask) gera e confere o hash das senhas |
| opencv-python | 4.14 | Captura da câmera (`VideoCapture`), JPEG (`imencode`/`imdecode`), MP4 (`VideoWriter`) |
| numpy | 2.x (dependência do OpenCV) | Representação das imagens |
| psycopg (binary) | 3.3 | Conexão com o PostgreSQL/Neon e consultas parametrizadas |
| python-dotenv | 1.2 | Leitura do arquivo `.env` |
| pytest | 8.4 | Testes automatizados |

Da biblioteca padrão: `threading` (thread de captura e travas), `collections.deque` (buffer), `dataclasses`, `pathlib`, `secrets` (nomes de arquivo e token CSRF), `logging`, `datetime`, `contextlib`, `atexit` (liberar a câmera ao encerrar) e `re` (validação do formato do e-mail).

## 5. Base de dados

Foi utilizado o **PostgreSQL** hospedado no **Neon**. O banco armazena somente os metadados; os vídeos ficam na pasta `replays/`, porque guardar arquivos grandes no banco deixaria consultas e cópias de segurança lentas e caras.

Tabela `replays` (script em `db/schema.sql`):

| Coluna | Tipo | Restrição |
|---|---|---|
| id | BIGINT identity | chave primária |
| nome_arquivo | VARCHAR(255) | NOT NULL, UNIQUE |
| caminho_arquivo | TEXT | NOT NULL |
| criado_em | TIMESTAMPTZ | NOT NULL, padrão `now()` |
| duracao_segundos | NUMERIC(6,2) | > 0 |
| total_frames | INTEGER | > 0 |
| fps | NUMERIC(6,2) | > 0 |
| largura, altura | INTEGER | > 0 |
| codec | VARCHAR(16) | NOT NULL |
| tamanho_bytes | BIGINT | > 0 |
| favorito | BOOLEAN | NOT NULL, padrão `false` |

Tabela `usuarios` (mesmo script):

| Coluna | Tipo | Restrição |
|---|---|---|
| id | BIGINT identity | chave primária |
| email | VARCHAR(254) | NOT NULL, UNIQUE (guardado em minúsculas) |
| senha_hash | TEXT | NOT NULL — hash scrypt gerado pelo `werkzeug.security`; a senha nunca é gravada |
| criado_em | TIMESTAMPTZ | NOT NULL, padrão `now()` |

As duas classes de acesso ao banco, `RepositorioReplays` e `RepositorioUsuarios`, **herdam** de `BancoPostgres`, que concentra a conexão, o cursor e o tratamento de erros. Assim o código de conexão existe em um só lugar.

Índice: `idx_replays_criado_em` em `criado_em DESC`.

Operações implementadas na classe `RepositorioReplays`: criar tabela, inserir, listar (mais recentes primeiro, todos ou só os favoritos), buscar por id, marcar/desmarcar favorito e excluir. Bancos criados antes dos favoritos recebem a coluna `favorito` automaticamente (`ALTER TABLE ... ADD COLUMN IF NOT EXISTS`), sem perder dados. Todas usam parâmetros (`%s`), evitando SQL injection. A string de conexão fica na variável de ambiente `DATABASE_URL`, nunca no código. Falhas de conexão viram uma exceção própria (`ErroBancoDados`) e são mostradas na interface sem derrubar o sistema.

## 6. Interface gráfica

A interface foi feita com templates do Flask, HTML5 e CSS3, com um arquivo JavaScript pequeno para atualizar o status sem recarregar a página. A página funciona mesmo sem JavaScript (o status só é atualizado ao recarregar).

Identidade visual:

- fundo escuro (`#0c0d10`) e cartões grafite (`#17191e`);
- textos principais em branco e secundários em cinza;
- **vermelho** (`#e5383b`) reservado às ações principais: salvar replay e confirmar exclusão (e o selo AO VIVO);
- **verde** para câmera conectada e mensagens de sucesso; amarelo para avisos;
- ícones SVG simples desenhados no próprio HTML.

Organização da tela:

1. **Cabeçalho:** logotipo, nome *Sistema de Replay*, indicador de conexão da câmera e botões de conta.
2. **Área de visualização:** transmissão ao vivo, selo AO VIVO e mensagem clara quando a câmera está desconectada.
3. **Área de ações:** botão vermelho *Salvar últimos 10 segundos*, que mostra *Salvando replay…* e fica bloqueado durante a operação, e uma barra com os segundos disponíveis no buffer.
4. **Histórico:** lista com nome, data, horário, duração, resolução e tamanho de cada replay, botão **Reproduzir** (abre o vídeo em uma janela), estrela de favorito (vazada quando desmarcada, amarela e preenchida quando marcada, do mesmo tamanho da lixeira) e botão de exclusão com confirmação.
5. **Abas:** **Geral**, a tela completa com câmera e todos os replays, e **Favoritos**, que mostra apenas os replays marcados com a estrela.
6. **Mensagens do sistema:** sucesso, falha de gravação, câmera desconectada, banco indisponível e operação em andamento.
7. **Contas:** no canto superior direito, ao lado do indicador da câmera, ficam os botões brancos **Entrar** (contorno) e **Criar conta** (preenchido). Eles abrem uma tela com duas abas: *Entrar* (e-mail e senha) e *Criar conta* (e-mail, senha e confirmação de senha). Depois de entrar, o topo mostra o e-mail do usuário e o botão **Sair**.

O layout usa duas colunas no computador e uma coluna em tablets e smartphones.

## 7. Distribuição das tarefas

Trabalho individual. Todas as atividades foram de responsabilidade do próprio aluno:

| Etapa | Atividades |
|---|---|
| Análise | Estudo do código inicial, identificação de problemas (lista em memória, `secret_key` no código, codec `mp4v` não reproduzível nos navegadores, duração do vídeo calculada com FPS presumido, ausência de reconexão da câmera) |
| Planejamento | Definição da arquitetura em classes, estrutura de pastas, modelo do banco e layout da interface |
| Backend | Classes `Camera`, `BufferReplay`, `GravadorVideo`, `ServicoReplay`, `RepositorioReplays`, `Config` e rotas Flask |
| Banco de dados | Script `db/schema.sql`, integração com Neon via `psycopg`, tratamento de falhas |
| Interface | Template HTML, folha de estilos, comportamento em JavaScript, responsividade |
| Contas de usuário | Tabela `usuarios`, classes `ServicoContas` e `RepositorioUsuarios`, telas Entrar e Criar conta |
| Segurança | Variáveis de ambiente, `.env.example`, consultas parametrizadas, proteção CSRF, validação de caminhos, `.gitignore`, senhas guardadas como hash, sessão renovada ao entrar |
| Testes | 86 testes automatizados com pytest e roteiro de testes manuais com câmera |
| Documentação | README, diagrama de classes, este relatório e evidências |

## 8. Diagrama de classes

![Diagrama de classes](diagrama_classes.png)

Fonte editável: `docs/diagrama_classes.puml` (PlantUML).

## 9. Evidências

As capturas 01 a 06 foram feitas com o sistema em execução no computador de desenvolvimento, com webcam real e PostgreSQL 17 local (Docker); a captura 07 mostra o banco no Neon. A imagem cinza com ícone de câmera riscada é a que a própria webcam enviou (obturador de privacidade), não um elemento do sistema.

| Evidência | Arquivo |
|---|---|
| Tela inicial com câmera conectada e buffer cheio | `evidencias/01_tela_inicial_camera_conectada.png` |
| Replay salvo e exibido no histórico | `evidencias/02_replay_salvo.png` |
| Reprodução do replay no navegador | `evidencias/03_reproducao_replay.png` |
| Confirmação de exclusão | `evidencias/04_confirmacao_exclusao.png` |
| Layout em smartphone (390 px) | `evidencias/05_smartphone.png` |
| Câmera desconectada e banco indisponível | `evidencias/06_camera_e_banco_indisponiveis.png` |
| Tabela `replays` no SQL Editor do Neon com 2 replays reais | `evidencias/07_neon_sql_editor.png` |
| Saída completa do pytest (PostgreSQL local) | `evidencias/pytest_resultado.txt` |
| Saída completa do pytest (Neon) | `evidencias/pytest_resultado_neon.txt` |

Dados medidos no replay real `replay_20261206_201900_2962.mp4` (verificado com `ffprobe` e no banco): H.264 Baseline, 640×480, 300 quadros, 30,08 FPS, 9,97 s, 11,5 MB.

Resultados dos testes:

- **Automatizados:** 55 aprovados, 0 falhas, tanto com PostgreSQL 17 local quanto com o **Neon** (PostgreSQL 18.7) — incluem 4 testes contra banco real.
- **Favoritos, abas e contas (adicionados depois):** a suíte passou a ter 86 testes; 79 aprovados sem banco real e 7 de banco real ainda não executados após essas mudanças (eles apagam as tabelas `replays` e `usuarios`). No Neon foi conferido que a coluna `favorito` foi adicionada mantendo os replays existentes (`favorito = false`) e que a tabela `usuarios` foi criada.
- **Neon:** a tabela `replays` foi criada pelo próprio sistema; replays foram salvos pela interface, reproduzidos no navegador, conferidos no SQL Editor do Neon (`evidencias/07_neon_sql_editor.png`) e excluídos (linha removida do banco e arquivo removido do disco).
- **Manuais:** 14 itens aprovados; 5 pendentes (desconexão e reconexão física de câmera USB, dispositivos reais, outros navegadores, imagem com obturador aberto). Detalhes em `docs/testes_manuais.md`.

## 10. Conclusão

O sistema atende ao objetivo de capturar continuamente a câmera e salvar os últimos 10 segundos em MP4, com histórico persistido em PostgreSQL. As principais melhorias em relação à versão inicial foram: vídeos compatíveis com navegadores (H.264), duração correta a partir do FPS medido, uso de memória reduzido com JPEG no buffer, reconexão automática da câmera, persistência no Neon, proteção contra envios duplicados e uma interface responsiva com reprodução e exclusão.

Como evolução futura: usar o login para restringir o acesso e separar os replays por usuário (hoje as contas existem, mas não limitam nada), recuperação de senha, armazenamento dos vídeos em um serviço de objetos na nuvem, captura de áudio e uso de um servidor WSGI de produção.
