"""Configurações da aplicação, lidas de variáveis de ambiente (arquivo .env)."""

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv

PASTA_PROJETO = Path(__file__).resolve().parent


def _ler_numero(nome, tipo, padrao, minimo, maximo):
    """Lê uma variável numérica do ambiente e valida o intervalo permitido."""
    valor = os.getenv(nome)
    if valor is None or valor.strip() == "":
        return padrao
    try:
        numero = tipo(valor)
    except ValueError:
        raise ValueError(f"{nome} deve ser um número; valor recebido: {valor!r}") from None
    if not minimo <= numero <= maximo:
        raise ValueError(f"{nome} deve estar entre {minimo} e {maximo}; valor recebido: {numero}")
    return numero


def _ler_booleano(nome, padrao):
    """Lê uma variável sim/não do ambiente (true/false, 1/0, sim/nao)."""
    valor = os.getenv(nome)
    if valor is None or valor.strip() == "":
        return padrao
    valor = valor.strip().lower()
    if valor in ("1", "true", "sim", "s", "yes"):
        return True
    if valor in ("0", "false", "nao", "não", "n", "no"):
        return False
    raise ValueError(f"{nome} deve ser true ou false; valor recebido: {valor!r}")


@dataclass
class Config:
    database_url: str | None = None
    secret_key: str = field(default_factory=lambda: secrets.token_hex(32))
    camera_indice: int = 0
    camera_largura: int = 640
    camera_altura: int = 480
    duracao_replay: float = 10.0
    pasta_replays: Path = PASTA_PROJETO / "replays"
    iniciar_camera: bool = True
    # Versão online (Vercel): sem câmera e com os replays somente leitura.
    modo_demonstracao: bool = False
    # Fuso usado para mostrar data e horário (ex.: America/Sao_Paulo). Vazio = fuso do computador.
    fuso_horario: str | None = None
    host: str = "127.0.0.1"
    porta: int = 5000

    @classmethod
    def do_ambiente(cls):
        """Cria a configuração a partir do arquivo .env e das variáveis do sistema."""
        load_dotenv(PASTA_PROJETO / ".env")
        padrao = cls()

        pasta = Path(os.getenv("PASTA_REPLAYS") or padrao.pasta_replays)
        if not pasta.is_absolute():
            pasta = PASTA_PROJETO / pasta

        modo_demonstracao = _ler_booleano("MODO_DEMONSTRACAO", padrao.modo_demonstracao)
        fuso = os.getenv("FUSO_HORARIO") or None
        if fuso:
            try:
                ZoneInfo(fuso)
            except (ZoneInfoNotFoundError, ValueError):
                raise ValueError(f"FUSO_HORARIO inválido: {fuso!r} (exemplo: America/Sao_Paulo)") from None

        return cls(
            database_url=os.getenv("DATABASE_URL") or None,
            secret_key=os.getenv("SECRET_KEY") or padrao.secret_key,
            camera_indice=_ler_numero("CAMERA_INDICE", int, padrao.camera_indice, 0, 10),
            camera_largura=_ler_numero("CAMERA_LARGURA", int, padrao.camera_largura, 160, 3840),
            camera_altura=_ler_numero("CAMERA_ALTURA", int, padrao.camera_altura, 120, 2160),
            duracao_replay=_ler_numero("DURACAO_REPLAY", float, padrao.duracao_replay, 1, 60),
            pasta_replays=pasta.resolve(),
            iniciar_camera=not modo_demonstracao,
            modo_demonstracao=modo_demonstracao,
            fuso_horario=fuso,
            host=os.getenv("HOST") or padrao.host,
            porta=_ler_numero("PORTA", int, padrao.porta, 1, 65535),
        )
