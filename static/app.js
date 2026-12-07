// Comportamentos da página: status da câmera, prevenção de envio duplo,
// player de vídeo e confirmação de exclusão (nas abas Geral e Favoritos). Sem JavaScript a página continua funcionando.

const INTERVALO_STATUS_MS = 1500;

const statusCamera = document.getElementById("status-camera");
const statusTexto = document.getElementById("status-camera-texto");
const seloAoVivo = document.getElementById("selo-ao-vivo");
const transmissao = document.getElementById("transmissao");
const telaDesconectada = document.getElementById("tela-desconectada");
const formSalvar = document.getElementById("form-salvar");
const botaoSalvar = document.getElementById("botao-salvar");
const bufferProgresso = document.getElementById("buffer-progresso");
const bufferTexto = document.getElementById("buffer-texto");

// A área da câmera só existe na aba Geral; na aba Favoritos só o indicador do topo é atualizado.
const temCamera = transmissao !== null;

let enviando = false;

function mostrarCamera(conectada) {
    statusCamera.classList.toggle("status--ok", conectada);
    statusCamera.classList.toggle("status--off", !conectada);
    statusTexto.textContent = conectada ? "Câmera conectada" : "Câmera desconectada";
    if (!temCamera) return;
    seloAoVivo.hidden = !conectada;
    telaDesconectada.hidden = conectada;
    transmissao.hidden = !conectada;

    if (conectada && !transmissao.getAttribute("src")) {
        transmissao.src = `${transmissao.dataset.src}?t=${Date.now()}`;
    } else if (!conectada && transmissao.getAttribute("src")) {
        transmissao.removeAttribute("src"); // fecha a conexão do fluxo MJPEG
    }
}

function mostrarBuffer(segundos, duracao) {
    const percentual = Math.min(100, (segundos / duracao) * 100);
    bufferProgresso.style.width = `${percentual}%`;
    bufferTexto.textContent = `${segundos.toFixed(1).replace(".", ",")} s de ${duracao} s no buffer`;
}

async function atualizarStatus() {
    try {
        const resposta = await fetch("/api/status", { cache: "no-store" });
        if (!resposta.ok) throw new Error(resposta.statusText);
        const status = await resposta.json();
        mostrarCamera(status.camera_conectada);
        if (!temCamera) return;
        mostrarBuffer(status.segundos_no_buffer, status.duracao_replay);
        if (!enviando) botaoSalvar.disabled = status.salvando || status.segundos_no_buffer <= 0;
    } catch {
        statusTexto.textContent = "Servidor sem resposta";
        statusCamera.classList.remove("status--ok");
        statusCamera.classList.add("status--off");
    }
}

if (temCamera) {
    // Se o fluxo MJPEG cair (ex.: câmera desconectada), libera a imagem para reabrir depois.
    transmissao.addEventListener("error", () => transmissao.removeAttribute("src"));

    formSalvar.addEventListener("submit", (evento) => {
        if (enviando) {
            evento.preventDefault();
            return;
        }
        enviando = true;
        botaoSalvar.disabled = true;
        botaoSalvar.classList.add("carregando");
        botaoSalvar.querySelector("span").textContent = "Salvando replay…";
    });
}

// Player em janela (dialog nativo). Sem JS, o link abre o vídeo em nova aba.
const player = document.getElementById("player");
const playerVideo = document.getElementById("player-video");
const playerTitulo = document.getElementById("player-titulo");

document.querySelectorAll(".js-reproduzir").forEach((link) => {
    link.addEventListener("click", (evento) => {
        evento.preventDefault();
        playerTitulo.textContent = link.dataset.titulo;
        playerVideo.src = link.href;
        player.showModal();
        playerVideo.play().catch(() => {});
    });
});

player.addEventListener("close", () => {
    playerVideo.pause();
    playerVideo.removeAttribute("src");
    playerVideo.load();
});

// Confirmação antes de excluir.
const confirmacao = document.getElementById("confirmacao");
const confirmacaoNome = document.getElementById("confirmacao-nome");
let formParaExcluir = null;

document.querySelectorAll(".js-excluir").forEach((form) => {
    form.addEventListener("submit", (evento) => {
        evento.preventDefault();
        formParaExcluir = form;
        confirmacaoNome.textContent = form.dataset.nome;
        confirmacao.showModal();
    });
});

document.getElementById("confirmacao-ok").addEventListener("click", () => {
    if (formParaExcluir) formParaExcluir.submit(); // submit() não dispara o evento de novo
});

document.querySelectorAll(".js-fechar").forEach((botao) => {
    botao.addEventListener("click", () => botao.closest("dialog").close());
});

// Fechar ao clicar fora do conteúdo do diálogo.
document.querySelectorAll("dialog").forEach((dialogo) => {
    dialogo.addEventListener("click", (evento) => {
        if (evento.target === dialogo) dialogo.close();
    });
});

// Na versão online (modo demonstração) não há câmera, então não há status para acompanhar.
if (document.body.dataset.modo !== "demonstracao") {
    atualizarStatus();
    setInterval(atualizarStatus, INTERVALO_STATUS_MS);
}
