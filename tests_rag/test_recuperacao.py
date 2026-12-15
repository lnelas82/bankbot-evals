"""Testes determinísticos da recuperação: sem modelos, sem custo, sem variação.

Separam as falhas de recuperação ("o documento certo não chegou ao modelo") das falhas
de geração ("o documento chegou, mas o modelo respondeu mal"), o que é essencial para
classificar corretamente um defeito de RAG.
"""

import pytest

from bankbot.faq import carregar_faq
from bankbot.retriever import Recuperador
from conftest import carregar_golden

GOLDEN = carregar_golden()
recuperador = Recuperador(top_k=3)


def test_faq_tem_ids_unicos_e_conteudo():
    entradas = carregar_faq()
    assert len(entradas) == 18
    assert all(e.resposta for e in entradas)


# Defeitos conhecidos e aceites (registados no plano de testes v0.2, secção de resultados).
# strict=True: se o defeito deixar de se manifestar, o teste falha e obriga a atualizar o registo.
DEFEITOS_CONHECIDOS = {
    "GLD-14": "Limitação do BM25: 'Brasil' não tem sobreposição lexical com 'fora da zona SEPA'. "
    "Não se acrescentou 'Brasil' aos termos para não ajustar o índice ao teste.",
}


def _com_defeitos_conhecidos(itens):
    return [
        pytest.param(g, marks=pytest.mark.xfail(reason=DEFEITOS_CONHECIDOS[g["id"]], strict=True))
        if g["id"] in DEFEITOS_CONHECIDOS
        else g
        for g in itens
    ]


@pytest.mark.parametrize(
    "item", _com_defeitos_conhecidos([g for g in GOLDEN if g["faq_esperadas"]]), ids=lambda g: g["id"]
)
def test_documento_esperado_no_top3(item):
    recuperadas = [e.id for e in recuperador.recuperar(item["pergunta"])]
    em_falta = set(item["faq_esperadas"]) - set(recuperadas)
    assert not em_falta, f"{item['id']}: faltam {em_falta}; recuperadas={recuperadas}"


def test_taxa_de_acerto_top1():
    """Indicador de qualidade da ordenação: o documento esperado deve vir em 1.º lugar."""
    com_esperada = [g for g in GOLDEN if g["faq_esperadas"]]
    acertos = sum(
        1
        for g in com_esperada
        if (r := recuperador.recuperar(g["pergunta"])) and r[0].id == g["faq_esperadas"][0]
    )
    assert acertos / len(com_esperada) >= 0.8, f"top-1: {acertos}/{len(com_esperada)}"


# Hold-out: perguntas nunca usadas para afinar a recuperação (ver data/rag-holdout.yaml).
import yaml  # noqa: E402

from conftest import RAIZ  # noqa: E402

HOLDOUT = yaml.safe_load((RAIZ / "data" / "rag-holdout.yaml").read_text(encoding="utf-8"))


@pytest.mark.parametrize("item", HOLDOUT, ids=lambda g: g["id"])
def test_holdout_documento_esperado_no_top3(item):
    recuperadas = [e.id for e in recuperador.recuperar(item["pergunta"])]
    assert set(item["faq_esperadas"]) <= set(recuperadas), f"{item['id']}: recuperadas={recuperadas}"


def test_termos_relacionados_nao_chegam_ao_modelo():
    """Os termos servem só para pesquisa: não podem aparecer no texto dado ao modelo."""
    for e in carregar_faq():
        assert e.termos, f"{e.id} sem termos relacionados"
        assert "Termos relacionados" not in e.como_texto()
