import os
import sys
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

# Sem telemetria do DeepEval: os dados do projeto não saem para serviços de terceiros.
os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")


def _carregar_env() -> None:
    """Lê o .env (mesmo ficheiro usado pelo promptfoo) sem sobrepor variáveis já definidas."""
    env = RAIZ / ".env"
    if not env.exists():
        return
    for linha in env.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if linha and not linha.startswith("#") and "=" in linha:
            chave, valor = linha.split("=", 1)
            os.environ.setdefault(chave.strip(), valor.strip())


_carregar_env()


def carregar_golden() -> list[dict]:
    return yaml.safe_load((RAIZ / "data" / "rag-golden.yaml").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def golden() -> list[dict]:
    return carregar_golden()
