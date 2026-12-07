import threading
import time

import numpy as np

from sistema_replay import camera as modulo_camera
from sistema_replay.camera import Camera


class CapturaFalsa:
    """Imita cv2.VideoCapture sem precisar de uma câmera física."""

    instancias = []

    def __init__(self, indice, aberta=True, falhar_leituras=False):
        self.indice = indice
        self.aberta = aberta
        self.falhar_leituras = falhar_leituras
        self.liberada = False
        self.leituras = 0
        CapturaFalsa.instancias.append(self)

    def isOpened(self):
        return self.aberta

    def set(self, propriedade, valor):
        return True

    def read(self):
        time.sleep(0.005)
        self.leituras += 1
        if self.falhar_leituras:
            return False, None
        return True, np.zeros((48, 64, 3), dtype=np.uint8)

    def release(self):
        self.liberada = True


def esperar(condicao, limite=2.0):
    fim = time.monotonic() + limite
    while time.monotonic() < fim:
        if condicao():
            return True
        time.sleep(0.01)
    return False


def test_camera_captura_e_entrega_jpeg(monkeypatch):
    CapturaFalsa.instancias = []
    monkeypatch.setattr(modulo_camera.cv2, "VideoCapture", CapturaFalsa)
    recebidos = []
    camera = Camera(ao_receber_frame=lambda jpeg, instante: recebidos.append((instante, jpeg)))

    assert not camera.conectada
    camera.iniciar()
    try:
        assert esperar(lambda: len(recebidos) >= 5)
        assert camera.conectada
        jpeg = camera.obter_jpeg()
        assert jpeg.startswith(b"\xff\xd8")  # assinatura de arquivo JPEG
        instantes = [instante for instante, _ in recebidos]
        assert instantes == sorted(instantes)
    finally:
        camera.parar()
    assert CapturaFalsa.instancias[0].liberada


def test_sem_camera_o_sistema_continua_e_tenta_de_novo(monkeypatch):
    CapturaFalsa.instancias = []
    monkeypatch.setattr(modulo_camera.cv2, "VideoCapture",
                        lambda indice: CapturaFalsa(indice, aberta=False))
    camera = Camera(intervalo_reconexao=0.05)
    camera.iniciar()
    try:
        assert esperar(lambda: len(CapturaFalsa.instancias) >= 3)
        assert not camera.conectada
        assert camera.obter_jpeg() is None
        assert all(captura.liberada for captura in CapturaFalsa.instancias)
    finally:
        camera.parar()


def test_reconecta_quando_a_camera_para_de_responder(monkeypatch):
    CapturaFalsa.instancias = []

    def fabricar(indice):
        # A primeira câmera falha em todas as leituras; a segunda funciona.
        return CapturaFalsa(indice, falhar_leituras=not CapturaFalsa.instancias)

    monkeypatch.setattr(modulo_camera.cv2, "VideoCapture", fabricar)
    monkeypatch.setattr(Camera, "FALHAS_PARA_RECONECTAR", 3)
    camera = Camera(intervalo_reconexao=0.05)
    camera.iniciar()
    try:
        assert esperar(lambda: camera.conectada)
        assert CapturaFalsa.instancias[0].liberada
        assert len(CapturaFalsa.instancias) >= 2
    finally:
        camera.parar()


def test_considera_desconectada_sem_imagens_recentes(monkeypatch):
    camera = Camera()
    camera._instante_ultimo_frame = time.monotonic() - Camera.TEMPO_SEM_IMAGEM - 1
    camera._ultimo_jpeg = b"antigo"
    assert not camera.conectada
    assert camera.obter_jpeg() is None


def test_parar_pode_ser_chamado_sem_iniciar_e_duas_vezes():
    camera = Camera()
    camera.parar()
    camera.parar()


def test_erro_inesperado_nao_derruba_a_thread(monkeypatch):
    chamadas = []

    def instavel(indice):
        chamadas.append(indice)
        if len(chamadas) == 1:
            raise RuntimeError("driver travou")
        return CapturaFalsa(indice)

    monkeypatch.setattr(modulo_camera.cv2, "VideoCapture", instavel)
    camera = Camera(intervalo_reconexao=0.05)
    camera.iniciar()
    try:
        assert esperar(lambda: camera.conectada)
        assert isinstance(camera._thread, threading.Thread) and camera._thread.is_alive()
    finally:
        camera.parar()
