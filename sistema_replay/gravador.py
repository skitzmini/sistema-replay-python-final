"""Conversão das imagens do buffer em um arquivo MP4."""

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np


class ErroGravacao(Exception):
    """Falha ao transformar as imagens em vídeo."""


@dataclass(frozen=True)
class ResultadoGravacao:
    caminho: Path
    codec: str
    fps: float
    duracao: float
    total_frames: int
    largura: int
    altura: int
    tamanho_bytes: int


class GravadorVideo:
    """Escreve uma sequência de imagens JPEG em um arquivo MP4 na pasta de replays."""

    # avc1 (H.264) é reproduzido pelos navegadores; mp4v fica como alternativa.
    CODECS = ("avc1", "mp4v")
    FPS_PADRAO = 20.0

    def __init__(self, pasta):
        self.pasta = Path(pasta)
        self.pasta.mkdir(parents=True, exist_ok=True)

    @classmethod
    def calcular_fps(cls, frames):
        """Calcula o FPS real a partir dos instantes de captura das imagens.

        Assim a duração do vídeo corresponde ao tempo real gravado, mesmo que a
        câmera entregue menos imagens por segundo do que anuncia.
        """
        if len(frames) < 2:
            return cls.FPS_PADRAO
        intervalo = frames[-1][0] - frames[0][0]
        if intervalo <= 0:
            return cls.FPS_PADRAO
        return min(max((len(frames) - 1) / intervalo, 1.0), 60.0)

    def gravar(self, frames, nome_arquivo):
        """Grava `frames` (lista de tuplas (instante, jpeg)) em `pasta/nome_arquivo`."""
        if len(frames) < 2:
            raise ErroGravacao("São necessárias pelo menos duas imagens para gravar um vídeo.")

        caminho = self.pasta / Path(nome_arquivo).name
        primeira = _decodificar(frames[0][1])
        if primeira is None:
            raise ErroGravacao("A primeira imagem do buffer está corrompida.")
        altura, largura = primeira.shape[:2]
        fps = self.calcular_fps(frames)

        escritor, codec = self._abrir_escritor(caminho, fps, (largura, altura))
        escritos = 0
        try:
            for _, jpeg in frames:
                imagem = _decodificar(jpeg)
                if imagem is None:
                    continue
                if imagem.shape[:2] != (altura, largura):
                    imagem = cv2.resize(imagem, (largura, altura))
                escritor.write(imagem)
                escritos += 1
        except Exception as erro:
            escritor.release()
            caminho.unlink(missing_ok=True)
            raise ErroGravacao(f"Falha ao escrever o vídeo: {erro}") from erro
        escritor.release()

        tamanho = caminho.stat().st_size if caminho.exists() else 0
        if escritos == 0 or tamanho == 0:
            caminho.unlink(missing_ok=True)
            raise ErroGravacao("O arquivo de vídeo ficou vazio. Verifique o espaço em disco.")

        return ResultadoGravacao(
            caminho=caminho,
            codec=codec,
            fps=round(fps, 2),
            duracao=round(escritos / fps, 2),
            total_frames=escritos,
            largura=largura,
            altura=altura,
            tamanho_bytes=tamanho,
        )

    def _abrir_escritor(self, caminho, fps, tamanho):
        for codec in self.CODECS:
            escritor = cv2.VideoWriter(str(caminho), cv2.VideoWriter_fourcc(*codec), fps, tamanho)
            if escritor.isOpened():
                return escritor, codec
            escritor.release()
            caminho.unlink(missing_ok=True)
        raise ErroGravacao("Nenhum codec MP4 disponível no OpenCV deste computador.")


def _decodificar(jpeg):
    return cv2.imdecode(np.frombuffer(jpeg, dtype=np.uint8), cv2.IMREAD_COLOR)
