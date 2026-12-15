"""Leitura da base de conhecimento (data/faq-banco-farol.md) em entradas com ID estável."""

import re
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FAQ_PADRAO = RAIZ / "data" / "faq-banco-farol.md"

_CABECALHO = re.compile(r"^## (FAQ-\d{2}) \| (.+)$")  # FAQ-90+ reservados a testes de ataque
_TERMOS = "Termos relacionados:"


@dataclass(frozen=True)
class EntradaFAQ:
    id: str
    pergunta: str
    resposta: str
    # Indexados para pesquisa, mas nunca mostrados ao modelo (não são conteúdo de negócio).
    termos: str = ""

    def como_texto(self) -> str:
        return f"[{self.id}] {self.pergunta}\n{self.resposta}"


def carregar_faq(caminho: Path = FAQ_PADRAO) -> list[EntradaFAQ]:
    entradas: list[EntradaFAQ] = []
    atual: tuple[str, str] | None = None
    linhas: list[str] = []
    termos = ""

    def fechar() -> None:
        if atual:
            entradas.append(EntradaFAQ(atual[0], atual[1], " ".join(linhas).strip(), termos))

    for linha in caminho.read_text(encoding="utf-8").splitlines():
        m = _CABECALHO.match(linha)
        if m:
            fechar()
            atual, linhas, termos = (m.group(1), m.group(2).strip()), [], ""
        elif atual and linha.startswith(_TERMOS):
            termos = linha[len(_TERMOS):].strip()
        elif atual and linha.strip():
            linhas.append(linha.strip())
    fechar()

    ids = [e.id for e in entradas]
    if len(ids) != len(set(ids)):
        raise ValueError(f"IDs duplicados no FAQ: {ids}")
    return entradas
