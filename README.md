# Sistema de Replay

## Objetivo

Projeto acadêmico em Python que usa uma câmera para guardar os frames recentes e salvar os últimos 10 segundos como um vídeo MP4. Uma página simples permite ver a câmera e assistir aos replays salvos.

## Como funciona

Ao iniciar, o programa tenta abrir a câmera padrão do computador (índice 0). Enquanto o site está funcionando, os frames mais recentes ficam em uma fila limitada (`deque`). Quando o usuário seleciona **Salvar replay**, esses frames são escritos em um arquivo MP4 dentro de `static/replays`. O Flask mostra o vídeo ao vivo e lista os arquivos salvos.

A fila tem espaço para 10 segundos de frames. Por exemplo, a 20 frames por segundo, ela guarda até 200 imagens. Quando chega uma nova imagem e a fila está cheia, a imagem mais antiga sai automaticamente. Assim o uso de memória fica limitado.

## Tecnologias

- Python
- OpenCV (`opencv-python`)
- Flask
- HTML
- CSS

## Instalação e execução

Recomenda-se usar Python 3.10 ou mais recente. No terminal, dentro da pasta do projeto:

```bash
python -m venv .venv
```

Ative o ambiente virtual:

```bash
# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS ou Linux
source .venv/bin/activate
```

Instale as bibliotecas:

```bash
pip install -r requirements.txt
```

Execute o programa:

```bash
python app.py
```

Abra <http://localhost:5000> no navegador. Para salvar um replay com duração próxima de 10 segundos, deixe a câmera ligada e aguarde pelo menos alguns segundos antes de apertar o botão.

## Classes

- `Camera`, em `camera.py`: abre e libera a câmera, captura imagens em segundo plano e disponibiliza o frame mais recente.
- `Replay`, em `replay.py`: guarda os frames em uma `deque` e escreve esses frames em um arquivo MP4.

`deque` é uma fila com capacidade máxima definida. Neste projeto, a capacidade é a quantidade de frames aproximada para 10 segundos. Ao completar a fila, os frames mais antigos são removidos quando os novos chegam.

O arquivo `app.py` conecta essas classes às rotas do Flask. A página está em `templates/index.html` e o estilo em `static/style.css`.

## Apresentação do projeto

1. **Classe:** é um modelo que reúne dados e ações relacionadas. `Camera` e `Replay` são classes.
2. **Objeto:** é algo criado a partir de uma classe. Em `app.py`, `camera = Camera()` cria um objeto câmera.
3. **`def`:** palavra usada para criar uma função ou método, como `iniciar_camera()`.
4. **`__init__`:** método executado quando um objeto é criado. Ele prepara os dados iniciais.
5. **`self`:** representa o próprio objeto, permitindo acessar seus dados e métodos.
6. **Classe `Camera`:** abre a câmera, guarda o frame recente, entrega cópias dele e libera o dispositivo ao terminar.
7. **Classe `Replay`:** mantém uma lista limitada de frames e sabe gravá-los em MP4.
8. **Captura:** OpenCV lê imagens da câmera continuamente. Uma thread da câmera atualiza o frame, e outra parte do programa o coloca no buffer.
9. **Armazenamento recente:** os frames ficam temporariamente em `Replay.frames`, uma `deque` limitada a aproximadamente 10 segundos.
10. **Transformação em vídeo:** `cv2.VideoWriter` recebe os frames em sequência, junto com o formato MP4 e a taxa de quadros.
11. **Salvamento:** ao clicar no botão, o navegador envia um pedido ao Flask. A rota chama `salvar_replay()` e o arquivo é criado em `static/replays`.
12. **Flask:** o servidor entrega a página HTML, o fluxo de imagens da câmera e os arquivos de replay.
13. **Reprodução no navegador:** o link aponta para o MP4. O navegador abre o arquivo e usa o suporte de vídeo instalado no próprio navegador.
14. **Fluxo completo:** o programa abre a câmera → captura frames → mantém os mais recentes → recebe o clique → cria o MP4 → lista o replay no site → o usuário abre e assiste ao vídeo.

## Testes da câmera

O programa tenta abrir a câmera local padrão quando `app.py` inicia. Se não encontrar uma câmera, o site ainda inicia e informa que ela está desconectada; conecte uma câmera e reinicie o programa. A captura real, a gravação MP4 e a reprodução devem ser conferidas no computador que tem a câmera, pois dependem do dispositivo e dos codecs disponíveis nesse computador.

## GitHub

Os MP4 gerados não entram no Git por causa da regra em `.gitignore`. Para inicializar e criar o commit local:

```bash
git init
git add .
git commit -m "Projeto inicial - Sistema de Replay"
```

Depois de criar no GitHub um repositório vazio chamado `sistema-replay-python`, conecte e envie (substitua `SEU_USUARIO` pelo seu nome de usuário):

```bash
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/sistema-replay-python.git
git push -u origin main
```

O envio precisa ser executado com uma conta GitHub autenticada no seu computador.
