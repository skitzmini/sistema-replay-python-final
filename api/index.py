"""Ponto de entrada da versão online (Vercel).

Na Vercel não há câmera e o banco Neon é o mesmo do sistema local, por isso a versão online
roda em modo demonstração: câmera desligada e replays somente leitura. DATABASE_URL e
SECRET_KEY vêm das variáveis de ambiente do projeto na Vercel.
Para o sistema completo, com câmera, rode localmente: python app.py
"""

import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

os.environ.setdefault("MODO_DEMONSTRACAO", "true")
os.environ.setdefault("FUSO_HORARIO", "America/Sao_Paulo")  # os servidores usam UTC
os.environ.setdefault("PASTA_REPLAYS", "/tmp/replays")     # único lugar gravável na Vercel

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

from app import criar_app  # noqa: E402

app = criar_app()
