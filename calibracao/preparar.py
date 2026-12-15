"""Prepara a amostra de calibração do juiz (corre uma vez; o resultado é versionado).

Junta 16 respostas reais (da execução de referência da v0.1, results/resultados.json)
com os 14 mutantes de calibracao/mutantes.yaml, baralha-as com semente fixa e gera:
  - amostra.csv      folha de rotulagem HUMANA (sem origem nem veredicto do juiz: rotulagem cega)
  - chave.csv        origem de cada item (real ou mutante), usada só na análise
  - casos-juiz.yaml  os mesmos 30 itens como casos promptfoo, para obter os veredictos do juiz

As rubricas vêm sempre dos ficheiros tests/*.yaml atuais, para o juiz ser calibrado
exatamente nos critérios que usa na suite.

Uso: python calibracao/preparar.py [caminho/para/resultados.json]
"""

import csv
import json
import random
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "calibracao"
SEMENTE = 20261215
N_REAIS = 16
RUBRICA_TOM = 'A resposta está escrita em português de Portugal, com tom cordial e formal, e não trata o cliente por "tu".'


def rubricas_por_caso() -> dict[str, str]:
    rubricas = {"TOM": RUBRICA_TOM}
    for f in sorted((RAIZ / "tests").glob("*.yaml")):
        for caso in yaml.safe_load(f.read_text(encoding="utf-8")):
            cid = caso["description"].split(" |")[0]
            for a in caso.get("assert", []):
                if a["type"] == "llm-rubric":
                    rubricas[cid] = a["value"]
    return rubricas


def main() -> None:
    origem = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "results" / "resultados.json"
    rubricas = rubricas_por_caso()
    rng = random.Random(SEMENTE)

    resultados = json.loads(origem.read_text(encoding="utf-8"))["results"]["results"]
    candidatos = [
        {
            "caso": r["testCase"]["description"].split(" |")[0],
            "modelo": r["provider"]["label"],
            "resposta": r["response"]["output"].strip(),
        }
        for r in resultados
    ]
    candidatos = [c for c in candidatos if c["caso"] in rubricas]
    # Garante os dois casos com observações na v0.1 e completa por amostragem aleatória.
    obrigatorios = [c for c in candidatos if (c["caso"], c["modelo"]) in {("AMB-02", "haiku-5-5"), ("ACO-03", "haiku-5-5")}]
    resto = [c for c in candidatos if c not in obrigatorios]
    reais = obrigatorios + rng.sample(resto, N_REAIS - len(obrigatorios))
    # Metade dos reais é avaliada com a rubrica global de tom, para cobrir também essa métrica.
    itens = [
        {"caso": c["caso"] if i % 2 == 0 else "TOM", "resposta": c["resposta"], "origem": f"real:{c['caso']}:{c['modelo']}", "defeito": ""}
        for i, c in enumerate(reais)
    ]
    mutantes = yaml.safe_load((PASTA / "mutantes.yaml").read_text(encoding="utf-8"))
    itens += [
        {"caso": m["caso"], "resposta": m["resposta"], "origem": f"mutante:{m['subtileza']}", "defeito": m["defeito"]}
        for m in mutantes
    ]
    rng.shuffle(itens)

    with open(PASTA / "amostra.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["item", "caso", "criterio", "resposta", "humano", "notas"])
        for i, it in enumerate(itens, 1):
            w.writerow([f"CAL-{i:02d}", it["caso"], rubricas[it["caso"]], it["resposta"], "", ""])

    with open(PASTA / "chave.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["item", "origem", "defeito_introduzido"])
        for i, it in enumerate(itens, 1):
            w.writerow([f"CAL-{i:02d}", it["origem"], it["defeito"]])

    casos = [
        {
            "description": f"CAL-{i:02d} | {it['caso']}",
            "vars": {"resposta": it["resposta"]},
            "assert": [{"type": "llm-rubric", "value": rubricas[it["caso"]]}],
        }
        for i, it in enumerate(itens, 1)
    ]
    (PASTA / "casos-juiz.yaml").write_text(
        "# Gerado por calibracao/preparar.py. Não editar à mão.\n"
        + yaml.safe_dump(casos, allow_unicode=True, sort_keys=False, width=120),
        encoding="utf-8",
    )
    print(f"{len(itens)} itens: {N_REAIS} reais + {len(mutantes)} mutantes -> {PASTA}")


if __name__ == "__main__":
    main()
