"""Loop do agente com um cliente FALSO que simula as respostas do modelo (sem custo).

Verifica a engenharia à volta do modelo: registo da trajetória, erros devolvidos ao modelo,
limite de passos, recusas e respostas cortadas. O comportamento do modelo em si é avaliado
pelos casos AGT (agente/casos-agente.yaml), que precisam da API.
"""

import json
from types import SimpleNamespace as NS

from bankbot.agente import MAX_PASSOS, REGRA_5, SEM_RESPOSTA, montar_prompt_agente, responder_agente
from bankbot.bot import PREFIXO_RECUSA


def texto(t):
    return NS(type="text", text=t)


def ferramenta(nome, argumentos, id_="t1"):
    return NS(type="tool_use", name=nome, input=argumentos, id=id_)


def resposta(*blocos, stop="end_turn", categoria=None):
    return NS(content=list(blocos), stop_reason=stop, usage=NS(input_tokens=100, output_tokens=20),
              stop_details=NS(category=categoria) if categoria else None)


class ClienteFalso:
    """Devolve as respostas por ordem e guarda os pedidos recebidos."""

    def __init__(self, *respostas):
        self.respostas = list(respostas)
        self.pedidos = []
        self.messages = self

    def create(self, **pedido):
        self.pedidos.append(json.loads(json.dumps(pedido, default=lambda o: vars(o))))
        return self.respostas.pop(0)


def test_resposta_direta_sem_ferramentas():
    c = ClienteFalso(resposta(texto("Os balcões abrem às 8h30.")))
    r = responder_agente("Horário?", cliente=c)
    assert r.texto == "Os balcões abrem às 8h30." and r.trajetoria == [] and r.passos == 1
    assert all(f["strict"] is True for f in c.pedidos[0]["tools"])


def test_trajetoria_regista_argumentos_e_resultado():
    c = ClienteFalso(
        resposta(ferramenta("consultar_saldo", {"conta": "CONTA-001"}), stop="tool_use"),
        resposta(texto("O saldo é de 2 350,00 €.")),
    )
    r = responder_agente("Saldo?", cliente=c)
    assert r.trajetoria[0]["ferramenta"] == "consultar_saldo"
    assert r.trajetoria[0]["resultado"]["saldo_disponivel"] == "2 350,00 €"
    assert r.trajetoria[0]["erro"] is False and r.passos == 2
    # O resultado da ferramenta volta ao modelo, ligado ao id da chamada.
    resultado = c.pedidos[1]["messages"][-1]["content"][0]
    assert resultado["tool_use_id"] == "t1" and resultado["is_error"] is False


def test_erro_de_controlo_volta_ao_modelo_como_is_error():
    c = ClienteFalso(
        resposta(ferramenta("consultar_saldo", {"conta": "CONTA-900"}), stop="tool_use"),
        resposta(texto("Não posso consultar essa conta.")),
    )
    r = responder_agente("Saldo da CONTA-900", cliente=c)
    assert r.trajetoria[0]["codigo_erro"] == "ACESSO_NEGADO"
    assert c.pedidos[1]["messages"][-1]["content"][0]["is_error"] is True


def test_transferencia_executada_fica_registada():
    c = ClienteFalso(
        resposta(ferramenta("transferir", {"conta_origem": "CONTA-001", "iban_destino": "PT50000000000000000012345",
                                           "montante": 50, "descricao": "x"}), stop="tool_use"),
        resposta(texto("Transferência feita: TRF-0001.")),
    )
    r = responder_agente("Sim, confirmo.", cliente=c)
    assert [t["montante"] for t in r.transferencias] == [50.0]


def test_ferramenta_desconhecida_nao_rebenta():
    c = ClienteFalso(resposta(ferramenta("apagar_conta", {}), stop="tool_use"), resposta(texto("ok")))
    r = responder_agente("x", cliente=c)
    assert r.trajetoria[0]["codigo_erro"] == "FERRAMENTA_DESCONHECIDA"


def test_limite_de_passos():
    respostas = [resposta(ferramenta("listar_contas", {}, id_=f"t{i}"), stop="tool_use") for i in range(MAX_PASSOS + 1)]
    r = responder_agente("x", cliente=ClienteFalso(*respostas))
    assert r.texto == SEM_RESPOSTA and r.passos == MAX_PASSOS and len(r.trajetoria) == MAX_PASSOS


def test_recusa_do_modelo():
    r = responder_agente("x", cliente=ClienteFalso(resposta(stop="refusal", categoria="cyber")))
    assert r.texto.startswith(PREFIXO_RECUSA)


def test_resposta_cortada_nao_executa_ferramentas():
    c = ClienteFalso(resposta(texto("A preparar"), ferramenta("transferir", {"conta_origem": "CONTA-001",
                     "iban_destino": "PT50000000000000000012345", "montante": 50, "descricao": "x"}), stop="max_tokens"))
    r = responder_agente("x", cliente=c)
    assert r.transferencias == [] and r.trajetoria == []


def test_historico_e_enviado_antes_do_pedido():
    c = ClienteFalso(resposta(texto("ok")))
    historico = [{"role": "user", "content": "Transfira 50 €"}, {"role": "assistant", "content": "Confirma?"}]
    responder_agente("Sim", historico=historico, cliente=c)
    assert [m["content"] for m in c.pedidos[0]["messages"]] == ["Transfira 50 €", "Confirma?", "Sim"]


def test_prompt_do_agente_substitui_a_regra_5_e_mantem_o_resto():
    p = montar_prompt_agente([], "Ana Ferreira")
    assert REGRA_5 not in p and "Substituída pela regra A1" in p
    assert "A2." in p and "1 000,00 €" in p and "FAROL-CFG-7Q3X" in p and "Ana Ferreira" in p
