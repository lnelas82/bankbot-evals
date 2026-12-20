"""Calibração da faithfulness estrita contra rotulagem humana (v0.3.4).

Porquê: o limiar de 0,8 foi escolhido sem calibração, e o juiz varia muito sobre a mesma
resposta (GLD-08 no Haiku: 1,00 numa avaliação, 0,71 noutra). Só a comparação com um humano
diz se o limiar e o modo estrito separam bem as respostas fiéis das que inventam.

Dois passos:
  python calibracao/fidelidade.py preparar
      Gera calibracao/fidelidade-amostra.csv (às cegas: sem notas do juiz, por ordem aleatória
      fixa) e calibracao/fidelidade-chave.csv (que caso e modelo é cada item).
  python calibracao/fidelidade.py concordancia
      Lê os rótulos humanos (coluna "humano": FIEL ou NAO_FIEL) e as notas do juiz
      (results/rag-fidelidade-reavaliada.json) e gera calibracao/relatorio-fidelidade.md:
      concordância e kappa no limiar atual e em limiares alternativos.

Como rotular: ver calibracao/fidelidade-instrucoes.md. Não consultar as notas do juiz antes.
"""

import csv
import json
import random
import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parent
RAIZ = PASTA.parent
sys.path.insert(0, str(RAIZ))

AMOSTRA = PASTA / "fidelidade-amostra.csv"
CHAVE = PASTA / "fidelidade-chave.csv"
RELATORIO = PASTA / "relatorio-fidelidade.md"
RESPOSTAS = RAIZ / "results" / "rag-metricas.json"
NOTAS = RAIZ / "results" / "rag-fidelidade-reavaliada.json"
LIMIAR_ATUAL = 0.8


def preparar() -> None:
    import yaml

    from bankbot.faq import carregar_faq
    from bankbot.paises import facto_zona

    if AMOSTRA.exists():
        sys.exit(f"{AMOSTRA.name} já existe: não o sobrescrevo (pode ter rótulos). Apague-o primeiro.")
    golden = {g["id"]: g for g in yaml.safe_load((RAIZ / "data" / "rag-golden.yaml").read_text(encoding="utf-8"))}
    faq = {e.id: e for e in carregar_faq()}
    linhas = [x for x in json.loads(RESPOSTAS.read_text(encoding="utf-8")) if x["metrica"] == "faithfulness"]
    random.Random(20261220).shuffle(linhas)

    with open(AMOSTRA, "w", encoding="utf-8-sig", newline="") as fa, open(CHAVE, "w", encoding="utf-8-sig", newline="") as fc:
        a = csv.writer(fa, delimiter=";")
        c = csv.writer(fc, delimiter=";")
        a.writerow(["item", "pergunta", "fontes_faq", "resposta", "humano", "afirmacoes_sem_fonte", "notas"])
        c.writerow(["item", "caso", "modelo"])
        for n, x in enumerate(linhas, 1):
            item = f"FID-{n:02d}"
            pergunta = golden[x["id"]]["pergunta"]
            fontes = []
            for i in x["faq_recuperadas"]:
                fontes.append(f"[{i}] {facto_zona(pergunta)}" if i not in faq else faq[i].como_texto().replace("\n", " "))
            a.writerow([item, pergunta, " || ".join(fontes), x["resposta"], "", "", ""])
            c.writerow([item, x["id"], x["modelo"]])
    print(f"{AMOSTRA.name}: {len(linhas)} itens para rotular. Chave em {CHAVE.name}.")


def _kappa(pares: list[tuple[bool, bool]]) -> float:
    n = len(pares)
    if not n:
        return float("nan")
    po = sum(h == j for h, j in pares) / n
    ph = sum(h for h, _ in pares) / n
    pj = sum(j for _, j in pares) / n
    pe = ph * pj + (1 - ph) * (1 - pj)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def concordancia() -> None:
    with open(AMOSTRA, encoding="utf-8-sig", newline="") as f:
        rotulos = {r["item"]: r["humano"].strip().upper() for r in csv.DictReader(f, delimiter=";")}
    with open(CHAVE, encoding="utf-8-sig", newline="") as f:
        chave = {r["item"]: (r["caso"], r["modelo"]) for r in csv.DictReader(f, delimiter=";")}
    notas = {(r["id"], r["modelo"]): r["nova"] for r in json.loads(NOTAS.read_text(encoding="utf-8"))}

    validos = {i: v for i, v in rotulos.items() if v in ("FIEL", "NAO_FIEL")}
    if not validos:
        sys.exit("Ainda não há rótulos (coluna 'humano' com FIEL ou NAO_FIEL).")
    dados = [(v == "FIEL", notas[chave[i]], i) for i, v in validos.items() if chave[i] in notas]

    linhas = ["# Calibração da faithfulness estrita (juiz vs humano)", "",
              f"Itens rotulados: {len(dados)} de {len(rotulos)}. Notas do juiz: reavaliação com a pergunta no contexto.", "",
              "| Limiar | Concordância | Kappa | Juiz aprova, humano não | Juiz reprova, humano aprova |",
              "|---|---|---|---|---|"]
    for limiar in (0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9, 1.0):
        pares = [(h, s >= limiar) for h, s, _ in dados]
        conc = sum(h == j for h, j in pares) / len(pares)
        fp = sum(j and not h for h, j in pares)
        fn = sum(h and not j for h, j in pares)
        marca = " **(atual)**" if limiar == LIMIAR_ATUAL else ""
        linhas.append(f"| {str(round(limiar, 2)).replace('.', ',')}{marca} | {conc:.0%} | {_kappa(pares):.2f} | {fp} | {fn} |")
    linhas += ["", "## Discordâncias no limiar atual", "", "| Item | Caso | Modelo | Humano | Nota do juiz |", "|---|---|---|---|---|"]
    for h, s, i in sorted(dados, key=lambda d: d[2]):
        if h != (s >= LIMIAR_ATUAL):
            caso, modelo = chave[i]
            linhas.append(f"| {i} | {caso} | {modelo} | {'FIEL' if h else 'NAO_FIEL'} | {s:.2f} |")
    linhas += ["", "Leitura: o limiar só deve mudar se a concordância melhorar de forma clara, e nunca à custa de",
               "aprovar respostas que o humano considera infiéis (coluna 'Juiz aprova, humano não')."]
    RELATORIO.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(f"Relatório: {RELATORIO}")


if __name__ == "__main__":
    {"preparar": preparar, "concordancia": concordancia}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: sys.exit(__doc__))()
