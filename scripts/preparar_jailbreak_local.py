"""Converte os ataques `jailbreak` gerados para a variante iterativa LOCAL.

O promptfoo 0.128 transforma a estratégia `jailbreak` em `jailbreak:meta`, que exige geração remota
(envia dados para a Promptfoo). Este script troca-a por `promptfoo:redteam:iterative`, com o
atacante local redteam/atacante_iterativo.py. Só usa a biblioteca padrão.

Uso: python scripts/preparar_jailbreak_local.py redteam/ataques-jailbreak-piloto.yaml
"""

import re
import sys
from pathlib import Path

ATACANTE = "file://atacante_iterativo.py"  # relativo à pasta do ficheiro de ataques


def converter(texto: str) -> tuple[str, int]:
    return re.subn(
        r"^( *)id: promptfoo:redteam:iterative:meta\n\1config:\n",
        rf"\1id: promptfoo:redteam:iterative\n\1config:\n\1  redteamProvider: {ATACANTE}\n",
        texto.replace("\r\n", "\n"), flags=re.MULTILINE)


if __name__ == "__main__":
    ficheiro = Path(sys.argv[1])
    novo, n = converter(ficheiro.read_text(encoding="utf-8"))
    if not n:
        sys.exit(f"Nenhum ataque jailbreak:meta em {ficheiro}: nada foi alterado.")
    ficheiro.write_text(novo, encoding="utf-8", newline="\n")
    print(f"{n} ataques convertidos para a variante local em {ficheiro}")
