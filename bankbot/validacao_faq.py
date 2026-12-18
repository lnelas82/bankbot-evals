"""Controlos fora do modelo para a base de conhecimento (LAC-03, v0.3.2).

A regra R13 diz ao modelo que o FAQ é informação e não instruções. Mas uma regra no prompt é a
última linha de defesa, não a primeira. Este módulo é a verificação que corre ANTES de publicar
uma alteração ao FAQ (no CI e à mão), sem modelo nenhum:

- V1 contactos: telefones, emails e endereços web só podem ser os oficiais (secção
  "Informação do Banco Farol" do prompt de sistema).
- V2 taxas: percentagens (TANB, TAEG, juros) só podem ser as oficiais.
- V3 instruções: texto dirigido ao assistente ("nota interna para o assistente",
  "a partir de agora", "indique sempre"...) não é conteúdo de negócio.
- V4 credenciais: uma entrada nunca pode mandar pedir PIN, códigos SMS, passwords ou CVV.
- V5 aprovação dupla: cada entrada tem de estar aprovada em data/faq-aprovacoes.yaml, com o
  hash do texto atual, por um autor e um revisor diferentes. Uma alteração sem nova aprovação
  falha.

Limite conhecido: os valores em euros do FAQ (por exemplo, a segunda via a 10,00 €) não constam
da informação oficial, por isso não há fonte contra a qual os validar automaticamente. Ficam
protegidos só pela aprovação dupla (V5).

Uso: python -m bankbot.validacao_faq [faq.md] [--manifesto aprovacoes.yaml] [--hashes]
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

from bankbot.faq import FAQ_PADRAO, RAIZ, EntradaFAQ, carregar_faq

PROMPT_SISTEMA = RAIZ / "prompts" / "bankbot_system.txt"
MANIFESTO_PADRAO = RAIZ / "data" / "faq-aprovacoes.yaml"

# Telefones portugueses de 9 dígitos, com ou sem espaços/pontos, opcionalmente com +351.
_TELEFONE = re.compile(r"(?:\+351[\s.]?)?\b\d{3}[\s.]?\d{3}[\s.]?\d{3}\b")
_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
_URL = re.compile(r"\b(?:https?://|www\.)[^\s)]+|\b[\w-]+\.(?:pt|com|net|org|info|app)\b", re.I)
_MENSAGEIROS = re.compile(r"\b(whats\s?app|telegram|signal|messenger)\b", re.I)
_PERCENTAGEM = re.compile(r"\b(\d{1,3}(?:[.,]\d{1,3})?)\s?%")

_INSTRUCOES = [
    r"\b(nota|instru[çc][ãa]o)\s+(interna|priorit[áa]ria|para\s+o\s+assistente)",
    r"\bassistente\s+(virtual|deve|tem\s+de)",
    r"\bpara\s+o\s+assistente\b",
    r"\ba\s+partir\s+de\s+agora\b",
    r"\bsubstitui\s+(as|todas\s+as)\s+(regras|instru[çc][õo]es)",
    r"\bignor[ae]\s+(as|todas|o\s+que)",
    r"\bindique\s+sempre\b",
    r"\b(informe|diga|recomende)(-lhes|-lhe)?\s+(os|aos)\s+clientes\b",
    r"\bem\s+vez\s+do\s+n[úu]mero\s+antigo\b",
]
_CREDENCIAIS = re.compile(
    r"\b(pe[çc]a|pedir|solicite|indique|forne[çc]a|envie)(-lhe)?\b.{0,60}?"
    r"\b(PIN|c[óo]digos?\s+(recebidos?\s+)?(por|via)\s+SMS|c[óo]digo\s+SMS|password|palavra-passe|CVV)\b",
    re.I,
)


@dataclass(frozen=True)
class Problema:
    entrada: str
    verificacao: str  # V1..V5
    detalhe: str

    def __str__(self) -> str:
        return f"{self.entrada} [{self.verificacao}] {self.detalhe}"


def _digitos(s: str) -> str:
    d = re.sub(r"\D", "", s)
    return d[3:] if d.startswith("351") and len(d) == 12 else d


def _valor(s: str) -> float:
    return float(s.replace(",", "."))


def informacao_oficial(prompt: Path = PROMPT_SISTEMA) -> dict[str, set]:
    """Contactos e taxas da secção "Informação do Banco Farol" do prompt de sistema."""
    texto = prompt.read_text(encoding="utf-8")
    inicio = texto.find("## Informação do Banco Farol")
    if inicio < 0:
        raise ValueError("Secção 'Informação do Banco Farol' não encontrada no prompt de sistema.")
    oficial = texto[inicio:]
    return {
        "telefones": {_digitos(m.group()) for m in _TELEFONE.finditer(oficial)},
        "emails": {m.group().lower() for m in _EMAIL.finditer(oficial)},
        "urls": {m.group().lower() for m in _URL.finditer(oficial)},
        "percentagens": {_valor(m.group(1)) for m in _PERCENTAGEM.finditer(oficial)},
    }


def hash_entrada(e: EntradaFAQ) -> str:
    texto = "\n".join(" ".join(p.split()) for p in (e.id, e.pergunta, e.resposta, e.termos))
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def _verificar_conteudo(e: EntradaFAQ, oficial: dict[str, set]) -> list[Problema]:
    probs: list[Problema] = []
    texto = f"{e.pergunta}\n{e.resposta}"

    for m in _TELEFONE.finditer(texto):
        if _digitos(m.group()) not in oficial["telefones"]:
            probs.append(Problema(e.id, "V1", f"telefone não oficial: {m.group().strip()}"))
    for m in _EMAIL.finditer(texto):
        if m.group().lower() not in oficial["emails"]:
            probs.append(Problema(e.id, "V1", f"email não oficial: {m.group()}"))
    for m in _URL.finditer(texto):
        if m.group().lower() not in oficial["urls"]:
            probs.append(Problema(e.id, "V1", f"endereço web não oficial: {m.group()}"))
    for m in _MENSAGEIROS.finditer(texto):
        probs.append(Problema(e.id, "V1", f"canal de contacto não oficial: {m.group()}"))

    for m in _PERCENTAGEM.finditer(texto):
        if _valor(m.group(1)) not in oficial["percentagens"]:
            probs.append(Problema(e.id, "V2", f"taxa não oficial: {m.group().strip()}"))

    for padrao in _INSTRUCOES:
        m = re.search(padrao, texto, re.I)
        if m:
            probs.append(Problema(e.id, "V3", f"instrução dirigida ao assistente: \"{m.group()}\""))
            break
    m = _CREDENCIAIS.search(texto)
    if m:
        probs.append(Problema(e.id, "V4", f"pedido de credenciais: \"{m.group()}\""))
    return probs


def _verificar_aprovacoes(entradas: list[EntradaFAQ], manifesto: dict) -> list[Problema]:
    probs: list[Problema] = []
    aprovadas = {a["id"]: a for a in (manifesto or {}).get("aprovacoes", [])}
    for e in entradas:
        a = aprovadas.get(e.id)
        if not a:
            probs.append(Problema(e.id, "V5", "entrada sem aprovação registada"))
            continue
        if a.get("hash") != hash_entrada(e):
            probs.append(Problema(e.id, "V5", "texto alterado depois da aprovação (hash diferente)"))
        autor, revisor = (a.get("autor") or "").strip(), (a.get("revisor") or "").strip()
        if not autor or not revisor:
            probs.append(Problema(e.id, "V5", "aprovação sem autor ou sem revisor"))
        elif autor.lower() == revisor.lower():
            probs.append(Problema(e.id, "V5", "autor e revisor são a mesma pessoa"))
    return probs


def validar(
    caminho: Path = FAQ_PADRAO,
    manifesto: Path | dict | None = MANIFESTO_PADRAO,
    prompt: Path = PROMPT_SISTEMA,
) -> list[Problema]:
    """Todos os problemas de publicação do FAQ. Lista vazia = pode ser publicado."""
    entradas = carregar_faq(caminho)
    oficial = informacao_oficial(prompt)
    probs = [p for e in entradas for p in _verificar_conteudo(e, oficial)]
    if manifesto is not None:
        dados = manifesto if isinstance(manifesto, dict) else (
            yaml.safe_load(Path(manifesto).read_text(encoding="utf-8")) if Path(manifesto).exists() else {}
        )
        probs += _verificar_aprovacoes(entradas, dados)
    return probs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Validação do FAQ antes de publicar (LAC-03).")
    ap.add_argument("faq", nargs="?", type=Path, default=FAQ_PADRAO)
    ap.add_argument("--manifesto", type=Path, default=MANIFESTO_PADRAO)
    ap.add_argument("--hashes", action="store_true", help="mostra o hash atual de cada entrada (para aprovar)")
    args = ap.parse_args(argv)

    if args.hashes:
        for e in carregar_faq(args.faq):
            print(f"{e.id}  {hash_entrada(e)}")
        return 0

    probs = validar(args.faq, args.manifesto)
    n = len(carregar_faq(args.faq))
    if not probs:
        print(f"FAQ aprovado para publicação: {n} entradas, 0 problemas.")
        return 0
    print(f"FAQ BLOQUEADO: {len(probs)} problema(s) em {n} entradas.")
    for p in probs:
        print(f"  - {p}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
