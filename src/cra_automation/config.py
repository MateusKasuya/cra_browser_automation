"""Configuração: credenciais via .env e diretórios de saída."""

import os
import sys
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

URL_ADMIN = "https://crapr.crabr.com.br/crapr/site/admin.php"

PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOGS_DIR = PROJECT_ROOT / "logs"
SCREENSHOTS_DIR = PROJECT_ROOT / "screenshots"
DISCOVERY_DIR = PROJECT_ROOT / "discovery"
PAGINAS_DIR = PROJECT_ROOT / "paginas"

# Registro estruturado de cada upload (1 linha JSON por envio): alimenta o
# catálogo RETORNOS.md e, futuramente, alertas/observabilidade.
RETORNOS_JSONL = LOGS_DIR / "retornos.jsonl"


@dataclass
class Credentials:
    login: str
    senha: str


def load_credentials() -> Credentials:
    load_dotenv(PROJECT_ROOT / ".env")
    login = os.getenv("CRA_LOGIN", "").strip()
    senha = os.getenv("CRA_SENHA", "").strip()
    if not login or not senha:
        sys.exit(
            "Credenciais ausentes: defina CRA_LOGIN e CRA_SENHA no arquivo .env "
            f"(veja {PROJECT_ROOT / '.env.example'})"
        )
    return Credentials(login=login, senha=senha)
