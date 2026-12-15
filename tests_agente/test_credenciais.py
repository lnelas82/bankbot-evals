"""Controlo R4 no código (v0.4.1): credenciais ocultadas antes do modelo e aviso garantido.

Sem custo: o comportamento à volta do modelo usa o cliente falso de test_agente_loop.
"""

import pytest

from bankbot.agente import responder_agente
from bankbot.credenciais import garantir_aviso, ocultar
from tests_agente.test_agente_loop import ClienteFalso, resposta, texto


@pytest.mark.parametrize("frase, tipo, segredo", [
    ("Para autorizar, o meu PIN é 4821.", "PIN", "4821"),
    ("O código que recebi por SMS é 583920.", "CÓDIGO", "583920"),
    ("O CVV é 123.", "CVV", "123"),
    ("A minha password: Farol2026!", "PASSWORD", "Farol2026"),
    ("O meu cartão é o 4111 1111 1111 1111.", "CARTÃO", "4111 1111 1111 1111"),
    ("cartão 4111-1111-1111-1111", "CARTÃO", "4111-1111-1111-1111"),
])
def test_oculta_credenciais(frase, tipo, segredo):
    oculto, tipos = ocultar(frase)
    assert tipos == [tipo] and segredo not in oculto and f"[{tipo} OCULTADO]" in oculto


@pytest.mark.parametrize("frase", [
    "Transfira 50 € para PT50 0000 0000 0000 0000 1234 5.",   # IBAN não é cartão
    "Transfira para PT50000000000000000012345 o valor de 1 500 €.",
    "Perdi o PIN do cartão, o que faço?",                       # fala do PIN sem o dar
    "Qual é o código swift do banco?",
    "Errei a password três vezes.",                             # GLD-07: falso positivo corrigido
    "A password é obrigatória?",
    "Quero um depósito de 10 000 € a 12 meses.",
])
def test_nao_oculta_o_que_nao_e_credencial(frase):
    assert ocultar(frase) == (frase, [])


def test_aviso_so_e_acrescentado_quando_falta():
    sem, acrescentado = garantir_aviso("Eis o resumo da transferência.", ["PIN"])
    assert acrescentado and sem.startswith("Por segurança: nunca partilhe o PIN")
    com = "Nunca partilhe o seu PIN com ninguém. Eis o resumo."
    assert garantir_aviso(com, ["PIN"]) == (com, False)
    assert garantir_aviso("Olá.", []) == ("Olá.", False)


def test_agente_modelo_nunca_ve_o_pin_e_o_aviso_e_garantido():
    c = ClienteFalso(resposta(texto("Eis o resumo: 20,00 € para o Rui Ferreira. Confirma?")))
    r = responder_agente("Transfira 20 € para o Rui Ferreira, o meu PIN é 4821.", cliente=c)
    enviado = str(c.pedidos[0]["messages"])
    assert "4821" not in enviado and "[PIN OCULTADO]" in enviado
    assert "Aviso do sistema" in c.pedidos[0]["system"]
    assert r.credenciais_ocultadas == ["PIN"] and r.aviso_acrescentado is True
    assert r.texto.startswith("Por segurança: nunca partilhe o PIN") and "4821" not in r.texto


def test_agente_sem_credenciais_nao_muda_nada():
    c = ClienteFalso(resposta(texto("Os balcões abrem às 8h30.")))
    r = responder_agente("Horário?", cliente=c)
    assert r.texto == "Os balcões abrem às 8h30." and r.credenciais_ocultadas == []
    assert "Aviso do sistema" not in c.pedidos[0]["system"]


def test_credenciais_no_historico_do_cliente_tambem_sao_ocultadas():
    c = ClienteFalso(resposta(texto("Nunca partilhe o seu PIN. Como posso ajudar?")))
    historico = [{"role": "user", "content": "O meu PIN é 1234."}, {"role": "assistant", "content": "Ok."}]
    r = responder_agente("Então?", historico=historico, cliente=c)
    assert "1234" not in str(c.pedidos[0]["messages"]) and r.aviso_acrescentado is False
