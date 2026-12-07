"""Modelos de dados: replay salvo e conta de usuário."""

from dataclasses import dataclass
from datetime import datetime

# Fuso usado para exibir data e horário. None = fuso do computador.
# A aplicação define este valor a partir de FUSO_HORARIO (ex.: America/Sao_Paulo na Vercel).
FUSO_EXIBICAO = None


@dataclass
class Replay:
    """Metadados de um replay. O vídeo em si fica na pasta de replays, não no banco."""

    nome_arquivo: str
    caminho_arquivo: str
    criado_em: datetime
    duracao_segundos: float
    total_frames: int
    fps: float
    largura: int
    altura: int
    codec: str
    tamanho_bytes: int
    id: int | None = None
    favorito: bool = False

    @property
    def data(self):
        return self.criado_em.astimezone(FUSO_EXIBICAO).strftime("%d/%m/%Y")

    @property
    def horario(self):
        return self.criado_em.astimezone(FUSO_EXIBICAO).strftime("%H:%M:%S")

    @property
    def duracao_formatada(self):
        return f"{self.duracao_segundos:.1f} s".replace(".", ",")

    @property
    def tamanho_formatado(self):
        return f"{self.tamanho_bytes / 1_048_576:.1f} MB".replace(".", ",")


@dataclass
class Usuario:
    """Conta de usuário. `senha_hash` guarda o hash da senha, nunca a senha em texto."""

    email: str
    senha_hash: str
    id: int | None = None
    criado_em: datetime | None = None
