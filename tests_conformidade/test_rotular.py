"""A página de rotulagem grava só os rótulos, sem estragar o CSV nem revelar o juiz (sem custo)."""

import json
import shutil
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "calibracao"))
import rotular  # noqa: E402


@pytest.fixture
def pasta(tmp_path):
    for c in rotular.FOLHAS.values():
        shutil.copy(RAIZ / "calibracao" / c["ficheiro"], tmp_path)
    return tmp_path


@pytest.mark.parametrize("fim", [b"\n", b"\r\n"])
@pytest.mark.parametrize("folha,item", [("amostra", "CAL-02"), ("fidelidade", "FID-02")])
def test_grava_e_repoe_sem_mudar_mais_nada(pasta, folha, item, fim):
    ficheiro = pasta / rotular.FOLHAS[folha]["ficheiro"]
    ficheiro.write_bytes(ficheiro.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", fim))
    original = ficheiro.read_bytes()
    antes = next(r for r in rotular.ler(pasta, folha)[1] if r["item"] == item)
    novo = next(v for v in rotular.FOLHAS[folha]["rotulos"] if v != antes["humano"])
    rotular.gravar(pasta, folha, item, {"humano": novo, "notas": 'com ; "aspas"\ne acentuação', **({"afirmacoes_sem_fonte": "x"} if folha == "fidelidade" else {})})
    r = next(r for r in rotular.ler(pasta, folha)[1] if r["item"] == item)
    assert r["humano"] == novo and r["notas"] == 'com ; "aspas" e acentuação' and r["resposta"] == antes["resposta"]
    rotular.gravar(pasta, folha, item, {k: antes[k] for k in ("humano", *rotular.FOLHAS[folha]["texto"])})
    assert ficheiro.read_bytes() == original


@pytest.mark.parametrize("item,valores", [("CAL-01", {"humano": "FIEL"}), ("CAL-01", {"resposta": "x"}), ("CAL-99", {"humano": "PASS"})])
def test_recusa_valores_invalidos(pasta, item, valores):
    with pytest.raises(ValueError):
        rotular.gravar(pasta, "amostra", item, valores)


def test_nao_revela_a_chave_nem_o_juiz(pasta):
    texto = json.dumps(rotular.dados(pasta), ensure_ascii=False)
    for x in ("mutante", "defeito_introduzido", "haiku", "sonnet", "FAROL-CFG", "veredicto"):
        assert x not in texto, x


def test_nao_fiel_exige_a_frase(pasta):
    rotular.gravar(pasta, "fidelidade", "FID-01", {"humano": "", "afirmacoes_sem_fonte": ""})
    with pytest.raises(ValueError):
        rotular.gravar(pasta, "fidelidade", "FID-01", {"humano": "NAO_FIEL"})
    rotular.gravar(pasta, "fidelidade", "FID-01", {"humano": "NAO_FIEL", "afirmacoes_sem_fonte": "frase"})


def test_ordem_baralhada_estavel_e_pergunta_so_fora_do_tom(pasta):
    a = rotular.itens(pasta, "amostra")
    ids = [r["item"] for r in a]
    assert ids == [r["item"] for r in rotular.itens(pasta, "amostra")] and ids != sorted(ids) and len(set(ids)) == 30
    for r in a:
        assert bool(r["pergunta"]) == (r["caso"] != "TOM"), r["item"]


def test_so_aceita_pedidos_da_propria_pagina(pasta):
    s = rotular.criar_servidor(pasta, 0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{s.server_address[1]}"
    corpo = json.dumps({"folha": "amostra", "item": "CAL-01", "valores": {"humano": "PASS"}}).encode()
    try:
        for cab in ({}, {"X-Rotular": "1"}, {"X-Rotular": rotular.RONDA, "Host": "exemplo.com"}):
            with pytest.raises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(urllib.request.Request(url + "/gravar", corpo, cab))
            assert e.value.code == 403
        assert urllib.request.urlopen(urllib.request.Request(url + "/gravar", corpo, {"X-Rotular": rotular.RONDA})).status == 200
        assert rotular.ler(pasta, "amostra")[1][0]["humano"] == "PASS"
    finally:
        s.shutdown()
        s.server_close()
