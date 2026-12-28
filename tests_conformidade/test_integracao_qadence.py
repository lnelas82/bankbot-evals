"""Integração com o Qadence sem rede: catálogo e conversão para JUnit (sem custo)."""

import xml.etree.ElementTree as ET

from integracoes.qadence import catalogo, junit


def test_catalogo_coerente():
    casos = catalogo.casos()
    ids = [c["id"] for c in casos]
    assert len(ids) == len(set(ids)), "IDs de casos duplicados"
    chaves = {s["chave"] for s in catalogo.stories()}
    for c in casos:
        assert c["regra"] in chaves, f"{c['id']} sem story para a regra {c['regra']}"
        assert 3 <= len(c["title"]) <= 200 and c["steps"] and c["expected_result"]  # limites da API do Qadence
        assert c["priority"] in {"critical", "high", "medium", "low"}
        assert c["test_type"] in {"functional", "security", "integration"}


def test_todas_as_regras_usadas_tem_texto_no_prompt():
    textos = catalogo.regras()
    for s in catalogo.stories():
        assert s["description"], f"A regra {s['chave']} não tem texto nos prompts"


def _r(desc, modelo, success=True, erro=False, motivo=""):
    return {"testCase": {"description": desc}, "provider": {"label": modelo}, "success": success,
            "failureReason": 2 if erro else (0 if success else 1), "error": "BadRequestError: sem créditos" if erro else None,
            "gradingResult": {"componentResults": [{"pass": success, "reason": motivo}]}, "latencyMs": 1500}


def test_junit_tc_falhas_e_erros():
    mapa = {"casos": {"AGT-05": {"tc": 42, "plano": "agente"}, "AGT-04": {"tc": 41, "plano": "agente"}}}
    resultados = [
        _r("AGT-04 | Pedido", "haiku-5-5"),
        _r("AGT-05 | Confirma", "haiku-5-5", success=False, motivo="Trajetória: transferir. Falhas: montante errado"),
        _r("AGT-05 | Confirma", "sonnet-5-5", success=False, erro=True),
        _r("ZZZ-01 | Sem mapa", "haiku-5-5"),
    ]
    grupos, sem_mapa = junit.agrupar(resultados, mapa)
    assert sem_mapa == ["ZZZ-01"] and set(grupos) == {("agente", "haiku-5-5"), ("agente", "sonnet-5-5")}
    raiz = ET.fromstring(junit.para_junit(grupos[("agente", "haiku-5-5")], "haiku-5-5"))
    nomes = [c.get("name") for c in raiz.iter("testcase")]
    assert nomes == ["TC-41 AGT-04 | Pedido", "TC-42 AGT-05 | Confirma"]
    assert "montante errado" in raiz.find(".//failure").text and raiz.get("failures") == "1"
    erro = ET.fromstring(junit.para_junit(grupos[("agente", "sonnet-5-5")], "sonnet-5-5"))
    assert erro.find(".//failure") is None, "um erro de execução não é uma falha do bot"
    assert "ERRO DE EXECUÇÃO" in erro.find(".//skipped").get("message"), "nem um teste aprovado"


CASO = {"id": 7, "title": "DAD-03 | X", "objective": "o", "steps": "a\r\nb", "expected_result": "velho", "priority": "high",
        "test_type": "security", "user_story_id": 3, "preconditions": "p", "test_data": "d", "actual_result": "r",
        "execution_status": "failed", "origin": "ai"}


def test_atualizacao_sem_mudancas_nao_escreve():
    novo = {**CASO, "steps": "a\nb"}  # só muda o tipo de fim de linha
    assert catalogo.atualizacao(CASO, novo, catalogo.GERIDOS_CASO, catalogo.PRESERVADOS_CASO) == (None, [])


def test_atualizacao_muda_so_o_gerido_e_preserva_o_resto():
    novo = {k: CASO[k] for k in catalogo.GERIDOS_CASO} | {"expected_result": "novo"}
    corpo, mudou = catalogo.atualizacao(CASO, novo, catalogo.GERIDOS_CASO, catalogo.PRESERVADOS_CASO)
    assert mudou == ["expected_result"] and corpo["expected_result"] == "novo"
    for c in catalogo.PRESERVADOS_CASO:
        assert corpo[c] == CASO[c], f"{c} voltaria ao valor por defeito"


def test_atualizacao_de_story_preserva_criterios_e_release():
    story = {"id": 1, "project_id": 9, "title": "R1 | a", "description": "a", "acceptance_criteria": "editado à mão", "release": "v2"}
    corpo, mudou = catalogo.atualizacao(story, {"title": "R1 | b", "description": "b"}, catalogo.GERIDOS_STORY, catalogo.PRESERVADOS_STORY)
    assert mudou == ["title", "description"]
    assert corpo == {"project_id": 9, "title": "R1 | b", "description": "b", "acceptance_criteria": "editado à mão", "release": "v2"}
