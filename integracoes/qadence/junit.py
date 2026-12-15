"""Resultados do promptfoo (JSON) -> JUnit XML com as chaves TC-<id> do Qadence.

Um ficheiro por (plano, modelo): o Qadence cria uma execução automática por envio, e assim cada
modelo tem a sua execução, comparável lado a lado.

Erros de execução vão como <skipped>, o que no Qadence fica "not run": um erro nunca é um teste aprovado,
e também não é uma falha do bot.
"""

import re
import xml.etree.ElementTree as ET
from collections import defaultdict

ID_RE = re.compile(r"^([A-Z]{3}-\d{2})")


def _motivo(r: dict) -> str:
    g = r.get("gradingResult") or {}
    falhas = [c.get("reason", "") for c in g.get("componentResults") or [] if not c.get("pass")]
    return " | ".join(f for f in falhas if f)[:2000] or (g.get("reason") or "")[:2000]


def agrupar(resultados: list, mapeamento: dict) -> tuple[dict, list[str]]:
    """{(plano, modelo): [resultado...]} e a lista de casos sem correspondência no Qadence."""
    grupos, sem_mapa = defaultdict(list), set()
    for r in resultados:
        m = ID_RE.match((r.get("testCase") or {}).get("description") or "")
        if not m:
            continue
        info = mapeamento["casos"].get(m.group(1))
        if not info:
            sem_mapa.add(m.group(1))
            continue
        grupos[(info["plano"], (r.get("provider") or {}).get("label") or "modelo")].append((m.group(1), info["tc"], r))
    return grupos, sorted(sem_mapa)


def para_junit(itens: list, modelo: str) -> bytes:
    suite = ET.Element("testsuite", name=f"bankbot-evals · {modelo}", tests=str(len(itens)))
    falhas = erros = 0
    for cid, tc, r in itens:
        desc = (r.get("testCase") or {}).get("description") or cid
        caso = ET.SubElement(suite, "testcase", classname=f"bankbot.{modelo}", name=f"TC-{tc} {desc}",
                             time=f"{(r.get('latencyMs') or 0) / 1000:.2f}")
        if r.get("failureReason") == 2:
            erros += 1
            ET.SubElement(caso, "skipped", message=f"ERRO DE EXECUÇÃO (sem evidência): {str(r.get('error') or '')[:300]}")
        elif not r.get("success"):
            falhas += 1
            motivo = _motivo(r)
            ET.SubElement(caso, "failure", message=motivo[:500]).text = motivo
    suite.set("failures", str(falhas))
    suite.set("skipped", str(erros))
    return ET.tostring(suite, encoding="utf-8", xml_declaration=True)
