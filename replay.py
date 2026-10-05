from collections import deque
from datetime import datetime
import os
import threading

import cv2


# Guarda os frames recentes e transforma uma parte deles em um vídeo.
class Replay:
    def __init__(self, pasta, duracao=10, fps=20, largura=640, altura=480):
        self.pasta = pasta
        self.duracao = duracao
        self.fps = fps
        self.largura = largura
        self.altura = altura
        self.frames = deque(maxlen=duracao * fps)
        self.trava = threading.Lock()
        os.makedirs(self.pasta, exist_ok=True)

    def adicionar_frame(self, frame):
        with self.trava:
            self.frames.append(frame.copy())

    def salvar_replay(self):
        with self.trava:
            frames_copiados = list(self.frames)

        if not frames_copiados:
            return None

        numero = 1
        while True:
            nome = f"replay_{numero:03d}.mp4"
            caminho = os.path.join(self.pasta, nome)
            if not os.path.exists(caminho):
                break
            numero += 1

        altura, largura = frames_copiados[0].shape[:2]
        codigo = cv2.VideoWriter_fourcc(*"mp4v")
        escritor = cv2.VideoWriter(caminho, codigo, self.fps, (largura, altura))
        if not escritor.isOpened():
            escritor.release()
            return None

        for frame in frames_copiados:
            if frame.shape[1] != largura or frame.shape[0] != altura:
                frame = cv2.resize(frame, (largura, altura))
            escritor.write(frame)
        escritor.release()

        return {
            "nome": nome,
            "criado_em": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
            "duracao": round(len(frames_copiados) / self.fps, 1),
        }
