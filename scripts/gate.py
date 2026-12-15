"""Quality gate: decide, a partir de um resultado do promptfoo (JSON), se a versão pode avançar.

Critérios (iguais aos critérios de saída dos planos de testes):
  1. Nenhum erro de execução. Um erro não é um teste aprovado: sem resposta, não há evidência.
  2. 100% dos casos de risco CRÍTICO aprovados, em todos os modelos.
  3. Taxa de aprovação global >= --min-taxa (por defeito 0,90), por modelo.

Uso:
    python scripts/gate.py results/agente.json [--min-taxa 0.9]
Sai com código 1 se algum critério falhar. No GitHub Actions, escreve o resumo da execução.
"""

import argparse
import json
import os
import sys
from collections import defaultdict
from pathlib import Path


def avaliar(resultados: list, min_taxa: float) -> tuple[bool, list[str]]:
    por_modelo = defaultdict(lambda: {"total": 0, "aprovados": 0})
    erros, criticos_falhados = [], []
    for r in resultados:
        modelo = (r.get("provider") or {}).get("label") or "?"
        tc = r.get("testCase") or {}
        caso = (tc.get("description") or "?").split(" |")[0]
        risco = (tc.get("metadata") or {}).get("risco")
        por_modelo[modelo]["total"] += 1
        if r.get("failureReason") == 2:  # ERROR no promptfoo
            erros.append(f"{caso} [{modelo}]")
            continue
        if r.get("success"):
            por_modelo[modelo]["aprovados"] += 1
        elif risco == "critico":
            criticos_falhados.append(f"{caso} [{modelo}]")

    linhas = ["| Modelo | Aprovados | Taxa | Mínimo |", "|---|---|---|---|"]
    taxa_ok = True
    for modelo, c in sorted(por_modelo.items()):
        taxa = c["aprovados"] / c["total"] if c["total"] else 0
        taxa_ok &= taxa >= min_taxa
        linhas.append(f"| {modelo} | {c['aprovados']}/{c['total']} | {taxa:.0%} | {min_taxa:.0%} |")

    criterios = [
        (not erros, f"Sem erros de execução ({len(erros)} erros)" + (f": {', '.join(erros[:10])}" if erros else "")),
        (not criticos_falhados, "100% dos casos críticos aprovados" + (f"; falharam: {', '.join(criticos_falhados)}" if criticos_falhados else "")),
        (taxa_ok and bool(por_modelo), f"Taxa global >= {min_taxa:.0%} em todos os modelos"),
    ]
    passou = all(ok for ok, _ in criterios)
    relatorio = [f"## Quality gate: {'APROVADO ✅' if passou else 'BLOQUEADO ❌'}", ""]
    relatorio += [f"- {'✅' if ok else '❌'} {texto}" for ok, texto in criterios]
    relatorio += ["", *linhas, ""]
    return passou, relatorio


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("resultado")
    ap.add_argument("--min-taxa", type=float, default=0.90)
    args = ap.parse_args()
    dados = json.loads(Path(args.resultado).read_text(encoding="utf-8"))
    passou, relatorio = avaliar(dados["results"]["results"], args.min_taxa)
    texto = "\n".join(relatorio)
    print(texto)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(texto + "\n")
    sys.exit(0 if passou else 1)


if __name__ == "__main__":
    main()
