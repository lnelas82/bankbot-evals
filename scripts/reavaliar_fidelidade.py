"""Reavalia a faithfulness das respostas GUARDADAS, só com o juiz (v0.3.4).

Não gera respostas novas: reconstrói as fontes de cada resposta (entradas do FAQ recuperadas,
zona do país, prompt de sistema) e volta a pedir o veredicto ao juiz com o contexto atual,
que inclui a pergunta do cliente (tests_rag/test_metricas_rag.py, contexto_fidelidade).

Para separar o efeito da mudança da variação do próprio juiz, os casos que falhavam são
também reavaliados com o contexto antigo (sem a pergunta).

Uso: python scripts/reavaliar_fidelidade.py
Saída: results/rag-fidelidade-reavaliada.json
Custo: só o juiz (~0,005 $ por resposta).
"""

import asyncio
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "tests_rag"))
sys.path.insert(0, str(RAIZ))

import conftest  # noqa: E402,F401  (lê o .env e desliga a telemetria do DeepEval)
from deepeval.test_case import LLMTestCase  # noqa: E402

from bankbot.faq import carregar_faq  # noqa: E402
from bankbot.paises import facto_zona  # noqa: E402
from bankbot.retriever import ID_ZONA  # noqa: E402
from test_metricas_rag import INFO_FIXA, contexto_fidelidade, faithfulness  # noqa: E402

ORIGEM = RAIZ / "results" / "rag-metricas.json"
DESTINO = RAIZ / "results" / "rag-fidelidade-reavaliada.json"


def fontes(pergunta: str, ids: list[str]) -> list[str]:
    faq = {e.id: e for e in carregar_faq()}
    textos = []
    for i in ids:
        if i == ID_ZONA:
            textos.append(f"[{ID_ZONA}] Zona de pagamentos dos países mencionados\n{facto_zona(pergunta)}")
        else:
            textos.append(faq[i].como_texto())
    return textos


async def avaliar(pergunta: str, resposta: str, contexto: list[str]) -> tuple[float, bool, str]:
    m = faithfulness()
    await m.a_measure(LLMTestCase(input=pergunta, actual_output=resposta, retrieval_context=contexto))
    return m.score, m.is_successful(), m.reason


async def main() -> None:
    golden = {g["id"]: g for g in conftest.carregar_golden()}
    linhas = [x for x in json.loads(ORIGEM.read_text(encoding="utf-8")) if x["metrica"] == "faithfulness"]
    tarefas, chaves = [], []
    for x in linhas:
        pergunta = golden[x["id"]]["pergunta"]
        base = fontes(pergunta, x["faq_recuperadas"])
        tarefas.append(avaliar(pergunta, x["resposta"], contexto_fidelidade(pergunta, base)))
        chaves.append((x, "nova"))
        if not x["aprovado"]:
            tarefas.append(avaliar(pergunta, x["resposta"], base + [INFO_FIXA]))
            chaves.append((x, "antiga"))
    resultados = await asyncio.gather(*tarefas)

    por_caso: dict[tuple, dict] = {}
    for (x, tipo), (score, ok, razao) in zip(chaves, resultados):
        r = por_caso.setdefault(
            (x["id"], x["modelo"]),
            {"id": x["id"], "modelo": x["modelo"], "guardada": x["pontuacao"], "guardada_aprovada": x["aprovado"]},
        )
        r[f"{tipo}"] = score
        r[f"{tipo}_aprovada"] = ok
        r[f"{tipo}_justificacao"] = razao
    saida = sorted(por_caso.values(), key=lambda r: (r["id"], r["modelo"]))
    DESTINO.write_text(json.dumps(saida, ensure_ascii=False, indent=2), encoding="utf-8")

    for r in saida:
        antiga = f" | contexto antigo {r['antiga']:.2f}" if "antiga" in r else ""
        print(f"{r['id']} {r['modelo'][7:]}: guardada {r['guardada']:.2f} -> nova {r['nova']:.2f}"
              f" {'OK' if r['nova_aprovada'] else 'FALHA'}{antiga}")
    print(f"Aprovadas: guardadas {sum(r['guardada_aprovada'] for r in saida)}/{len(saida)}"
          f" -> com a pergunta no contexto {sum(r['nova_aprovada'] for r in saida)}/{len(saida)}")


if __name__ == "__main__":
    asyncio.run(main())
