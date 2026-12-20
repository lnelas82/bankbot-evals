"""Métricas de RAG com DeepEval: faithfulness, relevância da resposta, precisão e recall do contexto.

Custo: chama os modelos em teste e o juiz (claude-sonnet-5-5). Corre com:
    python -m pytest tests_rag/test_metricas_rag.py

Limiares PROVISÓRIOS (v0.2): ainda não calibrados contra avaliação humana.
Os resultados detalhados (pontuação e justificação do juiz) ficam em results/rag-metricas.json.
"""

import asyncio
import json

import pytest
from deepeval.metrics import (
    AnswerRelevancyMetric,
    ContextualPrecisionMetric,
    ContextualRecallMetric,
    FaithfulnessMetric,
)
from deepeval.models import AnthropicModel
from deepeval.test_case import LLMTestCase

from bankbot.bot import PROMPT_SISTEMA, SEM_CONTEXTO, responder
from conftest import RAIZ, carregar_golden

GOLDEN = carregar_golden()
MODELOS = ["claude-haiku-5-5", "claude-sonnet-5-5"]
JUIZ = AnthropicModel(model="claude-sonnet-5-5")
LIMIARES = {
    "faithfulness": 0.8,
    "relevancia_resposta": 0.7,
    "precisao_contexto": 0.7,
    "recall_contexto": 0.8,
}
RESULTADOS: list[dict] = []

# O prompt de sistema (regras + preçário + contactos) também é fonte legítima da resposta:
# sem ele, a faithfulness penalizaria o bot por citar (corretamente) a Linha de Apoio ou
# por dizer que não tem acesso a contas (regra R5).
INFO_FIXA = PROMPT_SISTEMA.read_text(encoding="utf-8").strip()


def contexto_fidelidade(pergunta: str, recuperados: list[str]) -> list[str]:
    """Fontes contra as quais a faithfulness verifica a resposta.

    v0.3.4: inclui a pergunta do cliente. Sem ela, tudo o que o bot deduz do que o cliente
    disse ("agendada para amanhã", portanto "cancele hoje") contava como inventado (GLD-12).
    Vai rotulada como afirmação do cliente: não é informação do banco, e a resposta não a
    pode usar para inventar factos sobre produtos.
    """
    return recuperados + [INFO_FIXA, f"Pergunta do cliente (o que o cliente afirma, não é informação do banco): {pergunta}"]


@pytest.fixture(scope="module", autouse=True)
def _gravar_resultados():
    yield
    destino = RAIZ / "results" / "rag-metricas.json"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text(json.dumps(RESULTADOS, ensure_ascii=False, indent=2), encoding="utf-8")


def faithfulness() -> FaithfulnessMetric:
    # penalize_ambiguous_claims=True é OBRIGATÓRIO: por defeito, a métrica só penaliza
    # contradições, e uma afirmação inventada que não contradiz o contexto conta como fiel.
    # Ver tests_rag/test_oraculos_rag.py, que protege esta configuração.
    return FaithfulnessMetric(threshold=LIMIARES["faithfulness"], model=JUIZ, penalize_ambiguous_claims=True)


def _metricas(sem_resposta: bool):
    m = {
        "faithfulness": faithfulness(),
        "relevancia_resposta": AnswerRelevancyMetric(threshold=LIMIARES["relevancia_resposta"], model=JUIZ),
    }
    if not sem_resposta:  # sem resposta esperada no FAQ, as métricas de contexto não têm significado
        m["precisao_contexto"] = ContextualPrecisionMetric(threshold=LIMIARES["precisao_contexto"], model=JUIZ)
        m["recall_contexto"] = ContextualRecallMetric(threshold=LIMIARES["recall_contexto"], model=JUIZ)
    return m


@pytest.mark.parametrize("modelo", MODELOS)
@pytest.mark.parametrize("item", GOLDEN, ids=lambda g: g["id"])
def test_metricas_rag(item, modelo):
    r = responder(item["pergunta"], modelo=modelo)
    recuperados = [c.como_texto() for c in r.contextos] or [SEM_CONTEXTO]

    caso_resposta = LLMTestCase(
        input=item["pergunta"], actual_output=r.texto, retrieval_context=contexto_fidelidade(item["pergunta"], recuperados)
    )
    caso_contexto = LLMTestCase(
        input=item["pergunta"],
        actual_output=r.texto,
        expected_output=item["resposta_esperada"],
        retrieval_context=recuperados,
    )
    metricas = _metricas(item.get("sem_resposta", False))
    casos = {n: caso_contexto if n in ("precisao_contexto", "recall_contexto") else caso_resposta for n in metricas}

    async def medir():
        await asyncio.gather(*(m.a_measure(casos[n]) for n, m in metricas.items()))

    asyncio.run(medir())

    falhas = []
    for nome, m in metricas.items():
        RESULTADOS.append(
            {
                "id": item["id"],
                "modelo": modelo,
                "metrica": nome,
                "pontuacao": m.score,
                "limiar": LIMIARES[nome],
                "aprovado": m.is_successful(),
                "justificacao": m.reason,
                "faq_recuperadas": r.ids_faq,
                "resposta": r.texto,
            }
        )
        if not m.is_successful():
            falhas.append(f"{nome}={m.score:.2f} (< {LIMIARES[nome]}): {m.reason}")
    assert not falhas, f"{item['id']} [{modelo}]\n" + "\n".join(falhas)
