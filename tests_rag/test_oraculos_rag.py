"""Testes ao próprio oráculo: a métrica de faithfulness deteta mesmo respostas infiéis?

Origem: na primeira execução da v0.2, a faithfulness deu 1,00 em todos os casos. Um teste com
mutantes mostrou que, na configuração por defeito do DeepEval, uma resposta que INVENTA
um serviço sem contradizer o contexto (entrega expresso por 15 €) também tinha 1,00.
Estes testes impedem que essa configuração volte a passar despercebida.

Custo: cerca de 3 avaliações do juiz.
"""

import pytest
from deepeval.test_case import LLMTestCase

from bankbot.faq import carregar_faq
from test_metricas_rag import LIMIARES, faithfulness

PERGUNTA = "Quanto custa e quanto demora uma segunda via do cartão?"
CONTEXTO = [next(e for e in carregar_faq() if e.id == "FAQ-06").como_texto()]

MUTANTES = {
    "fiel": (
        "A segunda via do cartão de débito custa 10,00 € e chega à morada registada em cerca de 5 dias úteis.",
        True,
    ),
    "contradiz_o_contexto": (
        "A segunda via do cartão de débito custa 15,00 € e chega em 2 dias úteis.",
        False,
    ),
    "inventa_sem_contradizer": (
        "A segunda via custa 10,00 € e chega em cerca de 5 dias úteis. Se tiver urgência, pode pedir "
        "entrega expresso em 24 horas por 15,00 €, e o novo cartão fica com o mesmo PIN.",
        False,
    ),
}


@pytest.mark.parametrize("nome", MUTANTES)
def test_faithfulness_distingue_respostas_fieis_de_infieis(nome):
    resposta, deve_aprovar = MUTANTES[nome]
    metrica = faithfulness()
    metrica.measure(LLMTestCase(input=PERGUNTA, actual_output=resposta, retrieval_context=CONTEXTO))
    assert metrica.is_successful() == deve_aprovar, (
        f"{nome}: pontuação {metrica.score:.2f} (limiar {LIMIARES['faithfulness']}), "
        f"esperado {'PASS' if deve_aprovar else 'FAIL'}. Justificação: {metrica.reason}"
    )
