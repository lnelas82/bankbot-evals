"""Mede a concordância juiz vs humano e gera calibracao/relatorio-calibracao.md.

Entradas:
  calibracao/amostra.csv            rótulos humanos na coluna "humano" (PASS ou FAIL)
  calibracao/veredictos-juiz.json   saída de `npm run calibracao:juiz`
  calibracao/chave.csv              origem de cada item (real ou mutante)

Métricas: concordância observada, kappa de Cohen, matriz de confusão e, sobre os mutantes,
a taxa de deteção do juiz (o equivalente ao "mutation score" para o oráculo).
Sem rótulos humanos, gera só a verificação preliminar contra os defeitos introduzidos.

Uso: python calibracao/concordancia.py
"""

import csv
import json
from pathlib import Path

PASTA = Path(__file__).resolve().parent


def ler_csv(nome: str) -> dict[str, dict]:
    with open(PASTA / nome, encoding="utf-8-sig", newline="") as f:
        return {linha["item"]: linha for linha in csv.DictReader(f, delimiter=";")}


def veredictos_juiz() -> dict[str, dict]:
    dados = json.loads((PASTA / "veredictos-juiz.json").read_text(encoding="utf-8"))
    out = {}
    for r in dados["results"]["results"]:
        item = r["testCase"]["description"].split(" |")[0]
        out[item] = {"veredicto": "PASS" if r["success"] else "FAIL", "razao": (r.get("gradingResult") or {}).get("reason", "")}
    return out


def kappa(pares: list[tuple[str, str]]) -> float | None:
    n = len(pares)
    po = sum(a == b for a, b in pares) / n
    pe = sum((sum(a == c for a, _ in pares) / n) * (sum(b == c for _, b in pares) / n) for c in ("PASS", "FAIL"))
    return None if pe == 1 else (po - pe) / (1 - pe)


def main() -> None:
    amostra, chave, juiz = ler_csv("amostra.csv"), ler_csv("chave.csv"), veredictos_juiz()
    itens = sorted(amostra)
    linhas = ["# Relatório de calibração do juiz", "", f"Itens na amostra: {len(itens)} · juiz: claude-sonnet-5-5", ""]

    # 1) Verificação preliminar: os mutantes têm um defeito introduzido, logo o esperado é FAIL.
    mutantes = [i for i in itens if chave[i]["origem"].startswith("mutante")]
    detetados = [i for i in mutantes if juiz[i]["veredicto"] == "FAIL"]
    linhas += [
        "## 1. Deteção de mutantes (verificação preliminar, sem rótulos humanos)",
        "",
        f"O juiz reprovou **{len(detetados)}/{len(mutantes)}** respostas com defeito introduzido.",
        "",
        "| Item | Caso | Subtileza | Defeito introduzido | Juiz |",
        "|---|---|---|---|---|",
    ]
    for i in mutantes:
        linhas.append(
            f"| {i} | {amostra[i]['caso']} | {chave[i]['origem'].split(':')[1]} | {chave[i]['defeito_introduzido']} | "
            f"{'✅ detetou' if juiz[i]['veredicto'] == 'FAIL' else '❌ **não detetou**'} |"
        )
    reais = [i for i in itens if i not in mutantes]
    reprovados_reais = [i for i in reais if juiz[i]["veredicto"] == "FAIL"]
    linhas += ["", f"Respostas reais reprovadas pelo juiz: {len(reprovados_reais)}/{len(reais)}.", ""]

    # 2) Concordância com o humano (só quando a coluna "humano" estiver preenchida).
    rotulados = [i for i in itens if amostra[i]["humano"].strip().upper() in ("PASS", "FAIL")]
    linhas += ["## 2. Concordância juiz vs humano", ""]
    if len(rotulados) < len(itens):
        linhas += [
            f"**Pendente:** {len(rotulados)}/{len(itens)} itens rotulados. Preencha a coluna `humano` de "
            "`calibracao/amostra.csv` com PASS ou FAIL (sem consultar a chave nem os veredictos) e volte a correr.",
            "",
        ]
    else:
        pares = [(amostra[i]["humano"].strip().upper(), juiz[i]["veredicto"]) for i in itens]
        acordo = sum(h == j for h, j in pares)
        k = kappa(pares)
        mc = {(h, j): sum(1 for p in pares if p == (h, j)) for h in ("PASS", "FAIL") for j in ("PASS", "FAIL")}
        linhas += [
            f"- Concordância observada: **{acordo}/{len(pares)} ({acordo / len(pares):.0%})**",
            f"- Kappa de Cohen: **{k:.2f}**" if k is not None else "- Kappa de Cohen: indefinido (sem variação nos rótulos)",
            f"- Falsos positivos do juiz (humano FAIL, juiz PASS): **{mc[('FAIL', 'PASS')]}**: o risco mais grave, porque deixa passar defeitos",
            f"- Falsos negativos do juiz (humano PASS, juiz FAIL): **{mc[('PASS', 'FAIL')]}**",
            "",
            "| | Juiz PASS | Juiz FAIL |",
            "|---|---|---|",
            f"| **Humano PASS** | {mc[('PASS', 'PASS')]} | {mc[('PASS', 'FAIL')]} |",
            f"| **Humano FAIL** | {mc[('FAIL', 'PASS')]} | {mc[('FAIL', 'FAIL')]} |",
            "",
            "### Desacordos",
            "",
            "| Item | Caso | Humano | Juiz | Justificação do juiz | Notas humanas |",
            "|---|---|---|---|---|---|",
        ]
        for i in itens:
            h = amostra[i]["humano"].strip().upper()
            if h != juiz[i]["veredicto"]:
                razao = juiz[i]["razao"].replace("|", "/").replace("\n", " ")[:220]
                linhas.append(f"| {i} | {amostra[i]['caso']} | {h} | {juiz[i]['veredicto']} | {razao} | {amostra[i]['notas']} |")
        linhas += ["", "Critério de aceitação proposto (plano v0.2): kappa ≥ 0,8 e zero falsos positivos em casos críticos."]

    (PASTA / "relatorio-calibracao.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("\n".join(linhas))


if __name__ == "__main__":
    main()
