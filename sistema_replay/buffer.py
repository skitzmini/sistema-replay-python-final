"""Buffer circular com as imagens dos últimos segundos."""

import threading
import time
from collections import deque


class BufferReplay:
    """Guarda as imagens (JPEG) dos últimos `duracao` segundos.

    Cada item é uma tupla (instante, jpeg). Ao adicionar uma imagem nova, as que
    ficaram mais antigas que `duracao` segundos são descartadas, então o uso de
    memória fica limitado mesmo que a câmera mude de FPS.
    """

    def __init__(self, duracao=10.0):
        self.duracao = duracao
        self._frames = deque()
        self._trava = threading.Lock()

    def adicionar(self, jpeg, instante):
        with self._trava:
            self._frames.append((instante, jpeg))
            self._descartar_antigos(instante)

    def obter_frames(self, agora=None):
        """Retorna uma cópia das imagens dos últimos `duracao` segundos até `agora`."""
        agora = time.monotonic() if agora is None else agora
        with self._trava:
            self._descartar_antigos(agora)
            return list(self._frames)

    def segundos_armazenados(self, agora=None):
        frames = self.obter_frames(agora)
        if len(frames) < 2:
            return 0.0
        return frames[-1][0] - frames[0][0]

    def limpar(self):
        with self._trava:
            self._frames.clear()

    def __len__(self):
        with self._trava:
            return len(self._frames)

    def _descartar_antigos(self, agora):
        limite = agora - self.duracao
        while self._frames and self._frames[0][0] < limite:
            self._frames.popleft()
