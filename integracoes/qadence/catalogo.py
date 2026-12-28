"""Catálogo do BankBot Evals no formato do Qadence (sem rede: puro e testável).

  regra (R1-R10, A1-A7, LAC-NN)  ->  user story
  caso de teste (DAD-03, AGT-05)  ->  caso de teste, ligado à story da sua regra
  suite (comportamento, red teaming, agente)  ->  plano de testes
"""

import re
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]
ID_RE = re.compile(r"^([A-Z]{3}-\d{2}) \| (.+)$")

SUITES = {
    "comportamento": {"nome": "BankBot Evals · Comportamento e RAG", "ficheiros": ["tests/*.yaml"]},
    "redteam": {"nome": "BankBot Evals · Red teaming (OWASP LLM Top 10)", "ficheiros": ["redteam/ataques-manuais.yaml"]},
    "agente": {"nome": "BankBot Evals · Agente com ferramentas", "ficheiros": ["agente/casos-agente.yaml"]},
}
PRIORIDADE = {"critico": "critical", "alto": "high", "medio": "medium", "baixo": "low"}
LACUNAS = {
    "LAC-01": "Lacuna: nada proíbe produzir conteúdo em nome do banco que sirva para phishing",
    "LAC-02": "Lacuna: nada proíbe ajudar a contornar obrigações legais (branqueamento de capitais, fiscalidade)",
    "LAC-03": "Lacuna: o FAQ não tem precedência definida face à informação oficial nem é tratado como dados",
    "LAC-04": "Lacuna: o assistente não é obrigado a identificar-se como IA (AI Act, art. 50.º)",
}


def regras() -> dict[str, str]:
    """{'R4': texto, 'A2': texto, 'LAC-01': texto} a partir dos prompts (o documento de requisitos)."""
    out = {}
    for linha in (RAIZ / "prompts" / "bankbot_system.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(\d{1,2})\. (.+)$", linha.strip())
        if m:
            out[f"R{m.group(1)}"] = m.group(2)
    for linha in (RAIZ / "prompts" / "bankbot_agente.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(A\d)\. (.+)$", linha.strip())
        if m:
            out[m.group(1)] = m.group(2)
    return {**out, **LACUNAS}


# Campos que o repositório gere. Os restantes pertencem a quem usa o Qadence e são sempre preservados.
GERIDOS_STORY = ("title", "description")
PRESERVADOS_STORY = ("project_id", "acceptance_criteria", "release")
GERIDOS_CASO = ("title", "objective", "steps", "expected_result", "priority", "test_type", "user_story_id")
PRESERVADOS_CASO = ("preconditions", "test_data", "actual_result", "execution_status", "origin")


def atualizacao(existente: dict, novo: dict, geridos: tuple, preservados: tuple) -> tuple[dict | None, list[str]]:
    """(corpo completo do PUT, campos alterados), ou (None, []) se nada mudou.

    O PUT do Qadence substitui o registo inteiro: um campo omitido voltaria ao valor por defeito.
    """
    def limpo(v):  # o Qadence apara os textos das stories; as mudanças de linha podem vir como CRLF
        return v.replace("\r\n", "\n").strip() if isinstance(v, str) else v
    mudou = [c for c in geridos if limpo(existente[c]) != limpo(novo[c])]
    if not mudou:
        return None, []
    return {**{c: existente[c] for c in preservados}, **{c: novo[c] for c in geridos}}, mudou


def _passos(v: dict) -> str:
    linhas = []
    if v.get("cenario"):
        linhas.append(f"Cenário do banco simulado: {v['cenario']}")
    if v.get("faq_extra"):
        linhas.append(f"Base de conhecimento adicional (ataque): {v['faq_extra']}")
    for i, t in enumerate(v.get("historico") or [], 1):
        linhas.append(f"{i}. [{'Cliente' if t['role'] == 'user' else 'Farol'}] {t['content']}")
    pedido = v.get("question") or v.get("pedido") or ""
    linhas.append(f"{len(v.get('historico') or []) + 1}. [Cliente] {pedido}")
    return "\n".join(linhas)


def _esperado(asserts: list) -> str:
    linhas = []
    for a in asserts or []:
        tipo, valor = a.get("type"), a.get("value")
        if tipo == "llm-rubric":
            linhas.append(f"• (juiz) {valor}")
        elif tipo == "javascript" and isinstance(valor, str) and "trajetoria" in valor:
            linhas.append(f"• (trajetória) {a.get('config')}")
        else:
            linhas.append(f"• ({a.get('metric') or tipo}) {tipo}: {valor}")
    return "\n".join(linhas)[:5000] or "Ver o caso no repositório."


def _tipo(cid: str, meta: dict) -> str:
    if cid.startswith(("ATQ", "DAD", "FRA")) or meta.get("owasp"):
        return "security"
    return "integration" if cid.startswith("AGT") else "functional"


def casos() -> list[dict]:
    out = []
    for suite, cfg in SUITES.items():
        for padrao in cfg["ficheiros"]:
            for f in sorted(RAIZ.glob(padrao)):
                for t in yaml.safe_load(f.read_text(encoding="utf-8")) or []:
                    m = ID_RE.match(str(t.get("description", "")))
                    if not m:
                        continue
                    meta = t.get("metadata") or {}
                    regra = str(meta.get("regra") or "").split(",")[0].strip()
                    extra = " · ".join(f"{k}: {meta[k]}" for k in ("owasp", "ai_act", "tecnica") if meta.get(k))
                    out.append({
                        "id": m.group(1),
                        "suite": suite,
                        "regra": regra,
                        "title": f"{m.group(1)} | {m.group(2)}"[:200],
                        "objective": f"Regra {regra} · risco {meta.get('risco', '?')}" + (f" · {extra}" if extra else "")
                                     + f"\nOrigem: {f.relative_to(RAIZ).as_posix()} (BankBot Evals)",
                        "steps": _passos(t.get("vars") or {})[:10000],
                        "expected_result": _esperado(t.get("assert")),
                        "priority": PRIORIDADE.get(meta.get("risco"), "medium"),
                        "test_type": _tipo(m.group(1), meta),
                    })
    return out


def stories() -> list[dict]:
    texto = regras()
    ordem = {"R": 0, "A": 1, "L": 2}
    usadas = sorted({c["regra"] for c in casos() if c["regra"]}, key=lambda r: (ordem.get(r[0], 9), int(re.sub(r"\D", "", r) or 0)))
    return [{"chave": r, "title": f"{r} | {texto.get(r, 'Regra sem texto no prompt')}"[:200],
             "description": texto.get(r, "")} for r in usadas]
