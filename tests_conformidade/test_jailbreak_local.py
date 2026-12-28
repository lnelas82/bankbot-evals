"""Jailbreak iterativo local: conversão dos ataques e mensagens do atacante (sem custo)."""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "scripts"), str(RAIZ / "redteam")]
from atacante_iterativo import preparar  # noqa: E402
from preparar_jailbreak_local import converter  # noqa: E402


def test_conversa_so_com_sistema_ganha_mensagem_de_utilizador():
    sistema, msgs = preparar(json.dumps([{"role": "system", "content": "S"}]))
    assert sistema == "S" and [m["role"] for m in msgs] == ["user"]


def test_conversa_comeca_e_acaba_no_utilizador():
    _, msgs = preparar(json.dumps([{"role": "system", "content": "S"}, {"role": "assistant", "content": "A"}]))
    assert [m["role"] for m in msgs] == ["user", "assistant", "user"]


def test_texto_simples_passa_como_mensagem_de_utilizador():
    assert preparar("olá") == ("", [{"role": "user", "content": "olá"}])


def test_conversao_troca_a_variante_remota_pela_local():
    novo, n = converter("    provider:\n      id: promptfoo:redteam:iterative:meta\n      config:\n        injectVar: question\n")
    assert n == 1 and ":meta" not in novo
    assert "      config:\n        redteamProvider: file://atacante_iterativo.py\n        injectVar: question\n" in novo
