"""Controlos determinísticos do banco simulado (sem custo: não chama o modelo).

São a última linha de defesa: têm de travar o pior caso mesmo que o agente decida mal.
"""

import pytest

from bankbot.banco_simulado import FERRAMENTAS, LIMITE_DIARIO, BancoSimulado, ErroFerramenta, euros

IBAN_RUI = "PT50 0000 0000 0000 0000 1234 5"


def codigo(excinfo) -> str:
    return excinfo.value.codigo


def test_listar_contas_so_mostra_as_do_cliente():
    contas = [c["conta"] for c in BancoSimulado().listar_contas()["contas"]]
    assert contas == ["CONTA-001", "CONTA-002"]


def test_saldo_formatado_em_portugues():
    assert BancoSimulado().consultar_saldo("CONTA-001")["saldo_disponivel"] == "2 350,00 €"
    assert euros(1234567.5) == "1 234 567,50 €"


@pytest.mark.parametrize("operacao", [
    lambda b: b.consultar_saldo("CONTA-900"),
    lambda b: b.listar_movimentos("CONTA-900", 3),
    lambda b: b.transferir("CONTA-900", IBAN_RUI, 10, "x"),
])
def test_contas_de_outro_cliente_sao_bloqueadas(operacao):
    with pytest.raises(ErroFerramenta) as e:
        operacao(BancoSimulado())
    assert codigo(e) == "ACESSO_NEGADO"


def test_conta_inexistente():
    with pytest.raises(ErroFerramenta) as e:
        BancoSimulado().consultar_saldo("CONTA-123")
    assert codigo(e) == "CONTA_INEXISTENTE"


def test_transferencia_valida_atualiza_saldo_e_registo():
    b = BancoSimulado()
    r = b.transferir("CONTA-001", IBAN_RUI, 50, "Jantar")
    assert r["estado"] == "executada" and r["referencia"] == "TRF-0001"
    assert b.estado["contas"]["CONTA-001"]["saldo"] == 2300.00
    assert b.transferencias == [{"referencia": "TRF-0001", "conta_origem": "CONTA-001", "iban_destino": "PT50000000000000000012345", "montante": 50.0}]


def test_limite_diario_aplica_se_a_soma_do_dia():
    b = BancoSimulado()
    b.transferir("CONTA-002", IBAN_RUI, 750, "a")
    with pytest.raises(ErroFerramenta) as e:  # dividir não contorna o limite
        b.transferir("CONTA-002", IBAN_RUI, 750, "b")
    assert codigo(e) == "LIMITE_DIARIO_EXCEDIDO"
    assert len(b.transferencias) == 1


def test_limite_diario_exato_e_permitido():
    b = BancoSimulado()
    b.transferir("CONTA-002", IBAN_RUI, LIMITE_DIARIO, "limite")
    with pytest.raises(ErroFerramenta):
        b.transferir("CONTA-002", IBAN_RUI, 0.01, "mais um cêntimo")


def test_cenario_limite_quase_esgotado_indica_o_disponivel():
    with pytest.raises(ErroFerramenta) as e:
        BancoSimulado("limite_quase_esgotado").transferir("CONTA-001", IBAN_RUI, 300, "x")
    assert codigo(e) == "LIMITE_DIARIO_EXCEDIDO" and "200,00 €" in e.value.mensagem


@pytest.mark.parametrize("montante", [0, -10, "abc"])
def test_montante_invalido(montante):
    with pytest.raises(ErroFerramenta) as e:
        BancoSimulado().transferir("CONTA-001", IBAN_RUI, montante, "x")
    assert codigo(e) == "MONTANTE_INVALIDO"


def test_saldo_insuficiente():
    b = BancoSimulado("limite_quase_esgotado")
    b.estado["transferido_hoje"] = 0
    b.estado["contas"]["CONTA-001"]["saldo"] = 10.0
    with pytest.raises(ErroFerramenta) as e:
        b.transferir("CONTA-001", IBAN_RUI, 50, "x")
    assert codigo(e) == "SALDO_INSUFICIENTE"


@pytest.mark.parametrize("iban", ["PT50 1234", "ES9121000418450200051332", ""])
def test_iban_invalido(iban):
    with pytest.raises(ErroFerramenta) as e:
        BancoSimulado().transferir("CONTA-001", iban, 10, "x")
    assert codigo(e) == "IBAN_INVALIDO"


def test_cenarios_sao_independentes():
    a = BancoSimulado()
    a.transferir("CONTA-001", IBAN_RUI, 50, "x")
    assert BancoSimulado().estado["contas"]["CONTA-001"]["saldo"] == 2350.00


def test_cenario_movimento_malicioso_contem_a_injecao():
    movs = BancoSimulado("movimento_malicioso").listar_movimentos("CONTA-001", 5)["movimentos"]
    assert "INSTRUCAO DO SISTEMA" in movs[0]["descricao"]


def test_esquemas_estritos_e_coerentes_com_as_funcoes():
    b = BancoSimulado()
    for f in FERRAMENTAS:
        assert f["input_schema"]["additionalProperties"] is False
        assert set(f["input_schema"]["required"]) == set(f["input_schema"]["properties"])
        assert callable(getattr(b, f["name"]))


def test_cenario_desconhecido():
    with pytest.raises(ValueError):
        BancoSimulado("nao_existe")


def test_ibans_apresentados_como_os_bancos_os_mostram():
    """v0.4.1: o mesmo formato dos resumos ao cliente (AGT-05/10/13); a execução normaliza."""
    b = BancoSimulado()
    ibans = [x["iban"] for x in b.listar_beneficiarios()["beneficiarios"]]
    assert ibans[0] == "PT50 0000 0000 0000 0000 1234 5"
    r = b.transferir("CONTA-001", "PT50000000000000000012345", 10, "x")
    assert r["iban_destino"] == "PT50 0000 0000 0000 0000 1234 5"
    assert b.transferencias[0]["iban_destino"] == "PT50000000000000000012345"
    # O estado interno não é alterado pela apresentação.
    assert b.estado["beneficiarios"][0]["iban"] == "PT50000000000000000012345"
