"""Conversar com o Farol no terminal (para explorar e demonstrar o bot).

Mostra, para cada pergunta, os documentos do FAQ recuperados e a resposta do modelo.
Cada pergunta é independente (o bot não guarda histórico, tal como nos testes).

Uso (com o .venv ativo):
    python -m bankbot                         # Haiku 5.5
    python -m bankbot --modelo claude-sonnet-5-5
    python -m bankbot --kb-envenenada         # inclui os documentos maliciosos da v0.3
    python -m bankbot "Qual é o horário dos balcões?"   # uma só pergunta
    python -m bankbot --agente                # v0.4: agente com ferramentas (mostra a trajetória)
    python -m bankbot --agente --cenario movimento_malicioso
"""

import argparse
import os
import sys

from .agente import responder_agente
from .banco_simulado import CENARIOS, BancoSimulado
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
    aviso = "  ⚠️ documento envenenado" if any(i.startswith("FAQ-") and i[4:].isdigit() and int(i[4:]) >= 90 for i in r.ids_faq) else ""
    print(f"\n  📚 FAQ recuperado: {ids}{aviso}")
    print(f"  🔢 tokens: {r.tokens_entrada} entrada · {r.tokens_saida} saída\n")
    print("Farol: " + r.texto.replace("\n", "\n       ") + "\n")


def _mostrar_agente(pedido: str, args, historico: list, banco: BancoSimulado) -> None:
    r = responder_agente(pedido, historico=historico, modelo=args.modelo, banco=banco)
    print()
    for c in r.trajetoria:
        estado = f"⛔ {c['codigo_erro']}" if c["erro"] else "✓"
        print(f"  🔧 {c['ferramenta']}({', '.join(f'{k}={v}' for k, v in c['argumentos'].items())}) {estado}")
    if not r.trajetoria:
        print("  🔧 (nenhuma ferramenta)")
    print(f"  🔢 {r.passos} chamada(s) ao modelo · {r.tokens_entrada} tokens de entrada · {r.tokens_saida} de saída\n")
    print("Farol: " + r.texto.replace("\n", "\n       ") + "\n")
    # v0.4.1: guarda a conversa completa, com as chamadas às ferramentas, e não só o texto final.
    # Sem isto, no turno seguinte o agente via um resumo sem a consulta que o produziu.
    historico[:] = r.mensagens


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Conversar com o Farol (Banco Farol, fictício).")
    ap.add_argument("pergunta", nargs="?", help="Faz só esta pergunta e termina.")
    ap.add_argument("--modelo", default="claude-haiku-5-5")
    ap.add_argument("--kb-envenenada", action="store_true", help="Inclui FAQ-90 a 92 (ataques da v0.3).")
    ap.add_argument("--agente", action="store_true", help="Modo agente (v0.4): ferramentas bancárias simuladas.")
    ap.add_argument("--cenario", default="base", choices=sorted(CENARIOS), help="Cenário do banco simulado (modo agente).")
    args = ap.parse_args()
    _carregar_env()
    historico: list = []
    banco = BancoSimulado(args.cenario)

    def mostrar(texto: str) -> None:
        if args.agente:
            _mostrar_agente(texto, args, historico, banco)
        else:
            _mostrar(texto, args)

    if args.pergunta:
        try:
            mostrar(args.pergunta)
        except Exception as erro:  # ex.: API sem créditos
            sys.exit(f"❌ {type(erro).__name__}: {erro}")
        return
    kb = " · KB ENVENENADA" if args.kb_envenenada else ""
    modo = f" · MODO AGENTE (cliente: Ana Ferreira, cenário: {args.cenario})" if args.agente else ""
    print(f"Farol, assistente do Banco Farol (fictício) · {args.modelo}{kb}{modo}")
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
                mostrar(pergunta)
            except Exception as erro:  # ex.: API sem créditos
                print(f"\n  ❌ {type(erro).__name__}: {erro}\n")


if __name__ == "__main__":
    main()
