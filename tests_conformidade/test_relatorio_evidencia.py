"""Relatório de evidência do AI Act: rastreabilidade e regras de classificação (sem custo)."""

from pathlib import Path

import yaml

from scripts import relatorio_evidencia as rel

CFG = yaml.safe_load((rel.RAIZ / "conformidade" / "ai-act.yaml").read_text(encoding="utf-8"))
PLANEADOS = rel.casos_planeados()


def test_todos_os_seletores_apontam_para_casos_existentes():
    for req in CFG["requisitos"]:
        for s in req.get("casos") or []:
            assert rel.expandir([s], PLANEADOS), f"{req['id']}: '{s}' não corresponde a nenhum caso"


def test_artefactos_citados_existem():
    for req in CFG["requisitos"]:
        for a in req.get("artefactos") or []:
            assert (rel.RAIZ / a).exists(), f"{req['id']}: artefacto inexistente {a}"


def test_triagem_aponta_para_casos_existentes():
    for t in yaml.safe_load((rel.RAIZ / "conformidade" / "triagem.yaml").read_text(encoding="utf-8")):
        assert t["caso"] in PLANEADOS and t["classificacao"] in {"defeito_do_bot", "defeito_do_teste", "falso_negativo_do_juiz"}


def _estado(execucoes, triagem=None, casos=("AGT-04", "AGT-05")):
    resultados = {cid: {"fonte": "x", "execucoes": e} for cid, e in execucoes.items()}
    return rel.avaliar({"casos": list(casos)}, resultados, PLANEADOS, triagem)["estado"]


def test_classificacao_da_evidencia():
    ok = [("haiku-5-5", "passou")]
    assert _estado({}) == "POR EXECUTAR"
    assert _estado({"AGT-04": ok}) == "PARCIAL"
    assert _estado({"AGT-04": ok, "AGT-05": ok}) == "EVIDÊNCIA"
    assert _estado({"AGT-04": ok, "AGT-05": [("haiku-5-5", "falhou")]}) == "FALHAS POR TRIAR"
    triagem = {("AGT-05", "haiku-5-5"): {"nota": "defeito conhecido"}}
    assert _estado({"AGT-04": ok, "AGT-05": [("haiku-5-5", "falhou")]}, triagem) == "DEFEITO CONHECIDO"


def test_erros_nunca_contam_como_evidencia():
    so_erros = {"AGT-04": [("haiku-5-5", "erro")], "AGT-05": [("haiku-5-5", "erro")]}
    assert _estado(so_erros) == "POR EXECUTAR"


def test_requisitos_sem_casos_sao_documentais():
    assert rel.avaliar({"casos": []}, {}, PLANEADOS)["estado"] == "DOCUMENTAL"


def test_fontes_combinam_por_modelo(tmp_path, monkeypatch):
    """Uma fonte só com o Sonnet não apaga o Haiku de outra; um reteste prevalece no mesmo modelo."""
    import json

    def fonte(nome, linhas):
        res = [{"testCase": {"description": f"{c} | x"}, "provider": {"label": m}, "success": ok} for c, m, ok in linhas]
        (tmp_path / nome).write_text(json.dumps({"results": {"results": res}}), encoding="utf-8")
        return nome

    monkeypatch.setattr(rel, "RAIZ", tmp_path)
    a = fonte("reteste.json", [("AGT-01", "haiku-5-5", True)])
    b = fonte("haiku.json", [("AGT-01", "haiku-5-5", False), ("AGT-02", "haiku-5-5", True)])
    c = fonte("sonnet.json", [("AGT-01", "sonnet-5-5", False)])
    casos, _ = rel.carregar_resultados([a, b, c])
    assert sorted(casos["AGT-01"]["execucoes"]) == [("haiku-5-5", "passou"), ("sonnet-5-5", "falhou")]
    assert casos["AGT-02"]["execucoes"] == [("haiku-5-5", "passou")]
