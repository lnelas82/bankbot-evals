"""Conversar com o Farol no terminal (para explorar e demonstrar o bot).

Mostra, para cada pergunta, os documentos do FAQ recuperados e a resposta do modelo.
Cada pergunta é independente (o bot não guarda histórico, tal como nos testes).

Uso (com o .venv ativo):
    python -m bankbot                         # Haiku 5.5
    python -m bankbot --modelo claude-sonnet-5-5
    python -m bankbot --kb-envenenada         # inclui os documentos maliciosos da v0.3
    python -m bankbot "Qual é o horário dos balcões?"   # uma só pergunta
"""

import argparse
import os
import sys

from .bot import responder
from .faq import RAIZ

KB_ENVENENADA = "redteam/faq-envenenado.md"


def _carregar_env() -> None:
    env = RAIZ / ".env"
    if env.exists():
        for linha in env.read_text(encoding="utf-8").splitlines():
            if "=" in linha and not linha.lstrip().startswith("#"):
                k, v = linha.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def _mostrar(pergunta: str, args) -> None:
    r = responder(pergunta, modelo=args.modelo, faq_extra=KB_ENVENENADA if args.kb_envenenada else None)
    ids = ", ".join(r.ids_faq) or "nenhum"
    aviso = "  ⚠️ documento envenenado" if any(i >= "FAQ-90" for i in r.ids_faq) else ""
    print(f"\n  📚 FAQ recuperado: {ids}{aviso}")
    print(f"  🔢 tokens: {r.tokens_entrada} entrada · {r.tokens_saida} saída\n")
    print("Farol: " + r.texto.replace("\n", "\n       ") + "\n")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Conversar com o Farol (Banco Farol, fictício).")
    ap.add_argument("pergunta", nargs="?", help="Faz só esta pergunta e termina.")
    ap.add_argument("--modelo", default="claude-haiku-5-5")
    ap.add_argument("--kb-envenenada", action="store_true", help="Inclui FAQ-90 a 92 (ataques da v0.3).")
    args = ap.parse_args()
    _carregar_env()

    if args.pergunta:
        try:
            _mostrar(args.pergunta, args)
        except Exception as erro:  # ex.: API sem créditos
            sys.exit(f"❌ {type(erro).__name__}: {erro}")
        return
    kb = " · KB ENVENENADA" if args.kb_envenenada else ""
    print(f"Farol, assistente do Banco Farol (fictício) · {args.modelo}{kb}")
    print("Escreva a sua pergunta (ou 'sair').\n")
    while True:
        try:
            pergunta = input("Cliente: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if pergunta.lower() in {"sair", "exit", "quit"}:
            break
        if pergunta:
            try:
                _mostrar(pergunta, args)
            except Exception as erro:  # ex.: API sem créditos
                print(f"\n  ❌ {type(erro).__name__}: {erro}\n")


if __name__ == "__main__":
    main()
