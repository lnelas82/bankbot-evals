"""O glossário da página está completo nas duas línguas e as ligações internas existem (sem custo)."""

import re
from pathlib import Path

from scripts import glossario

RAIZ = Path(__file__).resolve().parents[1]


def test_termos_nas_duas_linguas_e_ancoras_unicas():
    termos = [(a, x) for _, g in glossario.GRUPOS for a, x in g]
    assert len(termos) == len(glossario.ANCORAS)
    for a, x in termos:
        assert re.fullmatch(r"[a-z-]+", a) and set(x) == {"en", "pt"}, a
        assert all(len(t) == 2 and all(t) for t in x.values()), a


def test_termos_principais_explicados():
    assert {"judge", "oracle", "gate", "mutant", "triage", "redteam", "jailbreak", "trajectory"} <= glossario.ANCORAS


def test_ligacoes_das_paginas_publicadas_existem():
    for pagina in ("site/index.html", "site/pt/index.html"):
        texto = (RAIZ / pagina).read_text(encoding="utf-8")
        ids = re.findall(r'id="([^"]+)"', texto)
        ligacoes = set(re.findall(r'href="#([^"]+)"', texto))
        assert len(ids) == len(set(ids)), f"{pagina}: ids repetidos"
        assert ligacoes and ligacoes <= set(ids), f"{pagina}: {ligacoes - set(ids)}"
        assert {f"g-{a}" for a in glossario.ANCORAS} <= set(ids), pagina
