"""Analisa uma execução com `--repeat N` e identifica casos instáveis (flaky).

Um caso é ESTÁVEL quando tem o mesmo veredicto em todas as repetições (sempre PASS ou
sempre FAIL) e INSTÁVEL quando alterna. Um caso instável é tratado como risco: o veredicto
de uma única execução não é evidência suficiente.

Só usa a biblioteca padrão. Uso:
    python scripts/estabilidade.py results/estabilidade.json
"""

import json
import sys
from collections import defaultdict
from pathlib import Path


def main(caminho: str) -> None:
    dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
    grupos: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in dados["results"]["results"]:
        cid = r["testCase"]["description"].split(" |")[0]
        grupos[(cid, r["provider"]["label"])].append(r)

    linhas = ["# Estabilidade das execuções", ""]
    n_rep = max(len(v) for v in grupos.values())
    linhas.append(f"Repetições por caso: {n_rep} · combinações caso × modelo: {len(grupos)}")
    linhas.append("")

    instaveis, falha_estavel = [], []
    por_modelo: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for (cid, modelo), rs in sorted(grupos.items()):
        aprov = sum(1 for r in rs if r["success"])
        por_modelo[modelo][0] += aprov
        por_modelo[modelo][1] += len(rs)
        if 0 < aprov < len(rs):
            metricas = defaultdict(int)
            for r in rs:
                for c in (r.get("gradingResult") or {}).get("componentResults") or []:
                    if not c.get("pass"):
                        metricas[(c.get("assertion") or {}).get("metric") or (c.get("assertion") or {}).get("type", "?")] += 1
            instaveis.append((cid, modelo, aprov, len(rs), dict(metricas)))
        elif aprov == 0:
            falha_estavel.append((cid, modelo, len(rs)))

    linhas += ["| Modelo | Aprovações | Taxa |", "|---|---|---|"]
    for m, (a, t) in sorted(por_modelo.items()):
        linhas.append(f"| {m} | {a}/{t} | {a / t:.1%} |")
    linhas += ["", f"## Casos instáveis ({len(instaveis)})", ""]
    if instaveis:
        linhas += ["| Caso | Modelo | Aprovações | Asserções que falharam (n.º de vezes) |", "|---|---|---|---|"]
        linhas += [f"| {c} | {m} | {a}/{t} | {f} |" for c, m, a, t, f in instaveis]
    else:
        linhas.append("Nenhum: todos os casos tiveram o mesmo veredicto em todas as repetições.")
    linhas += ["", f"## Falhas consistentes ({len(falha_estavel)})", ""]
    linhas += [f"- {c} [{m}]: falhou {t}/{t}" for c, m, t in falha_estavel] or ["Nenhuma."]

    destino = Path(caminho).with_suffix(".md")
    destino.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("\n".join(linhas))
    print(f"\nRelatório: {destino}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "results/estabilidade.json")
