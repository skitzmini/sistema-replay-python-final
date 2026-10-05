import cv2
import threading
import time


# Classe responsável por abrir a câmera e capturar frames.
class Camera:
    def __init__(self, indice=0):
        self.indice = indice
        self.camera = None
        self.ativa = False
        self.ultimo_frame = None
        self.largura = 640
        self.altura = 480
        self.fps = 20
        self.thread = None
        self.trava = threading.Lock()

    def iniciar_camera(self):
        self.camera = cv2.VideoCapture(self.indice)
        if not self.camera.isOpened():
            self.camera.release()
            self.camera = None
            return False

        largura = int(self.camera.get(cv2.CAP_PROP_FRAME_WIDTH))
        altura = int(self.camera.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = self.camera.get(cv2.CAP_PROP_FPS)
        if largura > 0:
            self.largura = largura
        if altura > 0:
            self.altura = altura
        if 1 <= fps <= 60:
            self.fps = int(fps)

        self.ativa = True
        self.thread = threading.Thread(target=self._capturar_continuamente, daemon=True)
        self.thread.start()
        return True

    def _capturar_continuamente(self):
        while self.ativa:
            sucesso, frame = self.camera.read()
            if sucesso:
                with self.trava:
                    self.ultimo_frame = frame
            else:
                time.sleep(0.05)

    def capturar_frame(self):
        with self.trava:
            if self.ultimo_frame is None:
                return None
            return self.ultimo_frame.copy()

    def parar_camera(self):
        self.ativa = False
        if self.thread is not None:
            self.thread.join(timeout=1)
        if self.camera is not None:
            self.camera.release()
            self.camera = None
