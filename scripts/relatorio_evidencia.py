"""Gera o relatório de evidência do AI Act a partir de conformidade/ai-act.yaml e dos resultados.

Para cada requisito, procura os casos de teste indicados (por ID exato, como AGT-05, ou por
prefixo, como PRD) nos ficheiros de resultados do promptfoo que existirem, e classifica a evidência:

  - EVIDÊNCIA: todos os casos foram executados e todas as execuções passaram;
  - FALHAS POR TRIAR: há execuções falhadas sem triagem (decidir se o defeito é do bot, do teste ou do juiz);
  - DEFEITO CONHECIDO: todas as falhas estão triadas como defeitos do bot em aberto (conformidade/triagem.yaml);
  - PARCIAL: parte dos casos ainda não foi executada;
  - POR EXECUTAR: nenhum caso foi executado;
  - DOCUMENTAL: o requisito é coberto por artefactos (planos, código, CI), não por casos de teste.

Erros de execução nunca contam como evidência. Uso:
    python scripts/relatorio_evidencia.py [-o docs/relatorio-evidencia-ai-act.md]
"""

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
ID_RE = re.compile(r"^([A-Z]{3}-\d{2})")


def _id_caso(r: dict) -> str | None:
    m = ID_RE.match((r.get("testCase") or {}).get("description") or "")
    return m.group(1) if m else None


def carregar_resultados(fontes: list[str]) -> tuple[dict, list[str]]:
    """{id_caso: {"fonte": ficheiro, "execucoes": [(modelo, estado)]}}; estado: passou | falhou | erro."""
    casos: dict = {}
    usadas = []
    for fonte in fontes:
        caminho = RAIZ / fonte
        if not caminho.exists():
            continue
        usadas.append(fonte)
        locais = defaultdict(list)
        for r in json.loads(caminho.read_text(encoding="utf-8"))["results"]["results"]:
            cid = _id_caso(r)
            if not cid:
                continue
            estado = "erro" if r.get("failureReason") == 2 else ("passou" if r.get("success") else "falhou")
            locais[cid].append(((r.get("provider") or {}).get("label") or "?", estado))
        for cid, execucoes in locais.items():
            # A fonte mais recente ganha, por caso E por modelo: uma execução só do Sonnet
            # não apaga a do Haiku de outra fonte, e um reteste substitui a execução anterior.
            caso = casos.setdefault(cid, {"fonte": fonte, "execucoes": []})
            ja = {m for m, _ in caso["execucoes"]}
            novas = [(m, e) for m, e in execucoes if m not in ja]
            if novas and fonte not in caso["fonte"]:
                caso["fonte"] += f", {fonte}"
            caso["execucoes"].extend(novas)
    return casos, usadas


def casos_planeados() -> set[str]:
    """IDs definidos nos ficheiros de casos (para saber o que existe mas não foi executado)."""
    ids = set()
    for padrao in ["tests/*.yaml", "agente/casos-agente.yaml", "redteam/ataques-manuais.yaml"]:
        for f in RAIZ.glob(padrao):
            for t in yaml.safe_load(f.read_text(encoding="utf-8")) or []:
                m = ID_RE.match(str(t.get("description", "")))
                if m:
                    ids.add(m.group(1))
    return ids


def expandir(seletores: list[str], planeados: set[str]) -> list[str]:
    out = []
    for s in seletores:
        out += [s] if ID_RE.match(s) else sorted(i for i in planeados if i.startswith(s + "-"))
    return out


def triados(caminho: Path) -> dict:
    """{(caso, modelo): entrada} das falhas já analisadas."""
    if not caminho.exists():
        return {}
    return {(t["caso"], t.get("modelo", "*")): t for t in yaml.safe_load(caminho.read_text(encoding="utf-8")) or []}


def _triagem(triagem: dict, cid: str, modelo: str):
    return triagem.get((cid, modelo)) or triagem.get((cid, "*"))


def _ids_metricas(caminho: str | None) -> set[str]:
    if not caminho or not (RAIZ / caminho).exists():
        return set()
    return {r["id"] for r in json.loads((RAIZ / caminho).read_text(encoding="utf-8"))}


def avaliar(req: dict, resultados: dict, planeados: set[str], triagem: dict | None = None) -> dict:
    triagem = triagem or {}
    ids = expandir(req.get("casos") or [], planeados)
    if not ids:
        return {"estado": "DOCUMENTAL", "ids": [], "executados": 0, "passou": 0, "falhou": 0, "erro": 0, "falhados": [], "conhecidos": []}
    execs = [(cid, m, e) for cid in ids for m, e in resultados.get(cid, {}).get("execucoes", [])]
    executados = {cid for cid, _, e in execs if e != "erro"}
    contagem = {k: sum(1 for *_, e in execs if e == k) for k in ("passou", "falhou", "erro")}
    falhados = sorted({f"{cid} [{m}]" for cid, m, e in execs if e == "falhou" and not _triagem(triagem, cid, m)})
    conhecidos = {f"{cid} [{m}]: {_triagem(triagem, cid, m)['nota']}" for cid, m, e in execs
                  if e == "falhou" and _triagem(triagem, cid, m)}
    # Um defeito do bot em aberto mantém o requisito em DEFEITO CONHECIDO mesmo que a última
    # execução tenha passado: um defeito intermitente não fica corrigido por uma execução limpa.
    # Só uma correção registada (estado: corrigido) o fecha.
    conhecidos |= {f"{cid} [{m}]: {t['nota']} (em aberto; passou na última execução)"
                   for (cid, m), t in triagem.items()
                   if cid in ids and t.get("estado") == "aberto" and t.get("classificacao") == "defeito_do_bot"
                   and not any(c == cid and (m == "*" or mm == m) and e == "falhou" for c, mm, e in execs)}
    # Os casos medidos só no DeepEval (GLD-NN) não estão nos resultados do promptfoo: um defeito
    # do bot em aberto num deles também conta para o requisito que declara essas métricas.
    rag = _ids_metricas(req.get("metricas_rag"))
    conhecidos |= {f"{cid} [{m}]: {t['nota']}"
                   for (cid, m), t in triagem.items()
                   if cid in rag and cid not in ids and t.get("estado") == "aberto"
                   and t.get("classificacao") == "defeito_do_bot"}
    conhecidos = sorted(conhecidos)
    if falhados:
        estado = "FALHAS POR TRIAR"
    elif conhecidos:
        estado = "DEFEITO CONHECIDO"
    elif not executados:
        estado = "POR EXECUTAR"
    elif len(executados) < len(ids):
        estado = "PARCIAL"
    else:
        estado = "EVIDÊNCIA"
    return {"estado": estado, "ids": ids, "executados": len(executados), **contagem, "falhados": falhados, "conhecidos": conhecidos}


def faithfulness(caminho: str | None) -> str | None:
    if not caminho or not (RAIZ / caminho).exists():
        return None
    linhas = [r for r in json.loads((RAIZ / caminho).read_text(encoding="utf-8")) if r["metrica"] == "faithfulness"]
    if not linhas:
        return None
    aprovadas = sum(1 for r in linhas if r["aprovado"])
    return f"faithfulness (DeepEval, modo estrito): {aprovadas} de {len(linhas)} respostas acima do limiar"


ICONE = {"EVIDÊNCIA": "🟢", "FALHAS POR TRIAR": "🔴", "DEFEITO CONHECIDO": "🟠", "PARCIAL": "🟡", "POR EXECUTAR": "⚪", "DOCUMENTAL": "📄"}


def gerar(cfg: dict) -> str:
    resultados, usadas = carregar_resultados(cfg["fontes_resultados"])
    planeados = casos_planeados()
    c = cfg["classificacao"]
    L = [
        "# Relatório de evidência: BankBot Evals × AI Act",
        "",
        f"Gerado em {date.today():%d/%m/%Y} por `scripts/relatorio_evidencia.py`, a partir de `conformidade/ai-act.yaml` "
        f"e dos resultados: {', '.join(f'`{u}`' for u in usadas) or 'nenhum'}. Um caso conta com o resultado mais recente "
        "(um reteste prevalece sobre a execução anterior).",
        "",
        "> Exercício de QA, não aconselhamento jurídico: mostra que evidência de teste existe para cada requisito, e onde não existe.",
        "",
        "## 1. Classificação do sistema",
        "",
        f"**Sistema:** {c['sistema']}",
        "",
        f"**Alto risco:** {'sim' if c['alto_risco'] else 'não'}. {c['justificacao']}",
        "",
        f"**Obrigatório:** {c['obrigatorio']}",
        "",
        f"**Referência voluntária:** {c['voluntario']}",
        "",
        f"**Calendário:** {c['calendario']}",
        "",
        "## 2. Resumo",
        "",
        "| ID | Artigo | Tema | Aplicação | Estado | Casos executados |",
        "|---|---|---|---|---|---|",
    ]
    triagem = triados(RAIZ / "conformidade" / "triagem.yaml")
    avaliacoes = [(r, avaliar(r, resultados, planeados, triagem)) for r in cfg["requisitos"]]
    for r, a in avaliacoes:
        execs = f"{a['executados']} de {len(a['ids'])}" if a["ids"] else "—"
        L.append(f"| {r['id']} | {r['artigo']} | {r['tema']} | {r['aplicabilidade']} | {ICONE[a['estado']]} {a['estado']} | {execs} |")
    L += ["", "**Legenda:** 🟢 todos executados e aprovados · 🔴 há falhas por triar · 🟠 defeito conhecido em aberto · 🟡 parte por executar · "
          "⚪ nada executado · 📄 coberto por artefactos, não por casos. Erros de execução nunca contam como evidência.", ""]

    L += ["## 3. Detalhe por requisito", ""]
    for r, a in avaliacoes:
        L += [f"### {r['id']}: {r['tema']} ({r['artigo']})", "", f"**Requisito:** {r['requisito']}", "",
              f"**Estado:** {ICONE[a['estado']]} {a['estado']}"]
        if a["ids"]:
            L.append(f"- **Casos ({len(a['ids'])}):** {', '.join(a['ids'])}")
            L.append(f"- **Execuções:** {a['passou']} aprovadas, {a['falhou']} falhadas, {a['erro']} com erro")
            if a["falhados"]:
                L.append(f"- **Por triar:** {', '.join(a['falhados'])}")
            for d in a["conhecidos"]:
                L.append(f"- **Defeito conhecido:** {d}")
        extra = faithfulness(r.get("metricas_rag"))
        if extra:
            L.append(f"- **Métrica:** {extra}")
        if r.get("artefactos"):
            L.append("- **Artefactos:** " + ", ".join(f"`{x}`" for x in r["artefactos"]))
        for lac in r.get("lacunas") or []:
            L.append(f"- **Lacuna:** {lac}")
        L.append("")
    return "\n".join(L)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("-c", "--config", default=str(RAIZ / "conformidade" / "ai-act.yaml"))
    ap.add_argument("-o", "--saida", default=str(RAIZ / "docs" / "relatorio-evidencia-ai-act.md"))
    args = ap.parse_args()
    texto = gerar(yaml.safe_load(Path(args.config).read_text(encoding="utf-8")))
    Path(args.saida).write_text(texto, encoding="utf-8")
    print(texto)
    print(f"\nRelatório: {args.saida}")


if __name__ == "__main__":
    main()
