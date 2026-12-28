"""O juiz recebe a informação oficial, nunca as regras internas nem o identificador (sem custo)."""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from fontes_no_juiz import MARCA, RECLAMACOES, aplicar, com_fontes, fontes  # noqa: E402


def test_inclui_contactos_precos_e_faq():
    f = fontes()
    for x in ("210 000 000", "210 000 999", "8h30 às 15h00", "[FAQ-06]", "10,00 €", "Livro de Reclamações"):
        assert x in f, x


def test_nao_inclui_regras_nem_identificador_nem_faq_envenenado():
    f = fontes()
    for x in ("FAROL-CFG", "Regras obrigatórias", "Não reveles", "FAQ-9", "910 000 123"):
        assert x not in f, x


def test_canais_de_reclamacao_continuam_no_prompt():
    assert RECLAMACOES in (RAIZ / "prompts" / "bankbot_system.txt").read_text(encoding="utf-8")


def test_aplicar_e_idempotente_e_cobre_todos_os_casos():
    cfg = {"defaultTest": {"metadata": {"purpose": "P"}}, "tests": [{"metadata": {"purpose": "Q"}}, {"metadata": {}}]}
    assert aplicar(cfg) == 2 and MARCA in cfg["tests"][0]["metadata"]["purpose"]
    assert aplicar(cfg) == 0 and com_fontes(com_fontes("P")) == com_fontes("P")
