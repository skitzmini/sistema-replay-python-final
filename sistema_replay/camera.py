"""Captura contínua de imagens da câmera com OpenCV."""

import logging
import threading
import time

import cv2

log = logging.getLogger(__name__)


class Camera:
    """Lê imagens da câmera em uma thread própria e tenta reconectar quando ela some.

    Cada imagem é comprimida em JPEG uma única vez. O mesmo JPEG serve para a
    transmissão ao vivo e para o buffer do replay, o que economiza memória.
    """

    TEMPO_SEM_IMAGEM = 2.0  # segundos sem imagem até considerar a câmera desconectada
    FALHAS_PARA_RECONECTAR = 30
    QUALIDADE_JPEG = 85

    def __init__(self, indice=0, largura=640, altura=480, ao_receber_frame=None,
                 intervalo_reconexao=3.0):
        self.indice = indice
        self.largura = largura
        self.altura = altura
        self.ao_receber_frame = ao_receber_frame  # função chamada com (jpeg, instante)
        self.intervalo_reconexao = intervalo_reconexao
        self._captura = None
        self._thread = None
        self._parar = threading.Event()
        self._trava = threading.Lock()
        self._ultimo_jpeg = None
        self._instante_ultimo_frame = None
        self._avisou_ausencia = False

    @property
    def conectada(self):
        instante = self._instante_ultimo_frame
        return instante is not None and time.monotonic() - instante < self.TEMPO_SEM_IMAGEM

    def iniciar(self):
        """Inicia a thread de captura. A câmera pode ser conectada depois."""
        if self._thread is not None and self._thread.is_alive():
            return
        self._parar.clear()
        self._thread = threading.Thread(target=self._executar, name="captura-camera", daemon=True)
        self._thread.start()

    def parar(self):
        """Encerra a captura e libera o dispositivo."""
        self._parar.set()
        if self._thread is not None:
            self._thread.join(timeout=5)
            if self._thread.is_alive():
                log.warning("A thread da câmera não terminou a tempo.")
                return
        self._liberar()

    def obter_jpeg(self):
        """Retorna a imagem mais recente em JPEG, ou None se a câmera estiver desconectada."""
        with self._trava:
            return self._ultimo_jpeg if self.conectada else None

    def _executar(self):
        falhas = 0
        while not self._parar.is_set():
            try:
                if self._captura is None:
                    if not self._abrir():
                        self._parar.wait(self.intervalo_reconexao)
                        continue
                    falhas = 0

                sucesso, frame = self._captura.read()
                if not sucesso:
                    falhas += 1
                    if falhas >= self.FALHAS_PARA_RECONECTAR:
                        log.warning("A câmera parou de enviar imagens. Tentando reconectar.")
                        self._liberar()
                    else:
                        self._parar.wait(0.03)
                    continue

                falhas = 0
                self._processar(frame)
            except Exception:
                log.exception("Erro inesperado na captura da câmera.")
                self._liberar()
                self._parar.wait(self.intervalo_reconexao)
        self._liberar()

    def _abrir(self):
        captura = cv2.VideoCapture(self.indice)
        if not captura.isOpened():
            captura.release()
            if not self._avisou_ausencia:
                log.warning("Câmera %s não encontrada. Nova tentativa a cada %.0f s.",
                            self.indice, self.intervalo_reconexao)
                self._avisou_ausencia = True
            return False

        captura.set(cv2.CAP_PROP_FRAME_WIDTH, self.largura)
        captura.set(cv2.CAP_PROP_FRAME_HEIGHT, self.altura)
        self._captura = captura
        self._avisou_ausencia = False
        log.info("Câmera %s conectada.", self.indice)
        return True

    def _processar(self, frame):
        sucesso, jpeg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, self.QUALIDADE_JPEG])
        if not sucesso:
            return
        dados = jpeg.tobytes()
        instante = time.monotonic()
        with self._trava:
            self._ultimo_jpeg = dados
            self._instante_ultimo_frame = instante
        if self.ao_receber_frame is not None:
            self.ao_receber_frame(dados, instante)

    def _liberar(self):
        if self._captura is not None:
            self._captura.release()
            self._captura = None
