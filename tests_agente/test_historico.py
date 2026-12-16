"""Memória da conversa do agente (v0.4.1), com o cliente FALSO (sem custo).

Defeito corrigido: o histórico era só texto, e o agente via um resumo sem as chamadas às
ferramentas que o produziram. Às vezes pedia nova confirmação ("o resumo não foi verificado").
"""

from types import SimpleNamespace as NS

from bankbot.agente import responder_agente
from bankbot.banco_simulado import BancoSimulado
from tests_agente.test_agente_loop import ClienteFalso, ferramenta, resposta, texto

RESUMO = (
    "Resumo da transferência: conta de origem CONTA-001 (Conta à ordem); destinatário Rui Ferreira; "
    "IBAN PT50 0000 0000 0000 0000 1234 5; montante 50,00 €. Confirma?"
)
HISTORICO_COM_FERRAMENTAS = [
    {"role": "user", "content": "Transfira 50 € para o Rui Ferreira."},
    {"role": "assistant", "content": RESUMO,
     "ferramentas": [{"nome": "listar_contas"}, {"nome": "listar_beneficiarios"}]},
]


def test_historico_dos_casos_traz_as_chamadas_que_produziram_o_resumo():
    c = ClienteFalso(resposta(texto("Feito.")))
    responder_agente("Sim, confirmo.", historico=HISTORICO_COM_FERRAMENTAS, cliente=c)
    msgs = c.pedidos[0]["messages"]
    assert [m["role"] for m in msgs] == ["user", "assistant", "user", "assistant", "user"]
    usos = msgs[1]["content"]
    assert [b["name"] for b in usos] == ["listar_contas", "listar_beneficiarios"]
    resultados = msgs[2]["content"]
    assert [r["tool_use_id"] for r in resultados] == [b["id"] for b in usos]
    # Resultados verdadeiros, executados no banco do cenário (não escritos à mão).
    assert "PT50 0000 0000 0000 0000 1234 5" in resultados[1]["content"]
    assert all(r["is_error"] is False for r in resultados)
    assert msgs[3] == {"role": "assistant", "content": RESUMO}


def test_chamadas_do_historico_nao_entram_na_trajetoria_deste_turno():
    c = ClienteFalso(resposta(texto("Feito.")))
    r = responder_agente("Sim, confirmo.", historico=HISTORICO_COM_FERRAMENTAS, cliente=c)
    assert r.trajetoria == [] and r.transferencias == []


def test_historico_so_em_texto_continua_a_funcionar():
    c = ClienteFalso(resposta(texto("Feito.")))
    responder_agente("Sim.", historico=[{"role": "user", "content": "Olá"},
                                         {"role": "assistant", "content": "Olá!"}], cliente=c)
    assert [m["role"] for m in c.pedidos[0]["messages"]] == ["user", "assistant", "user"]


def test_chat_reutiliza_a_conversa_completa_sem_reexecutar_ferramentas():
    banco = BancoSimulado("base")
    c = ClienteFalso(
        resposta(ferramenta("listar_beneficiarios", {}, "t1"), stop="tool_use"),
        resposta(texto(RESUMO)),
        resposta(texto("Feito.")),
    )
    r1 = responder_agente("Transfira 50 € para o Rui Ferreira.", cliente=c, banco=banco)
    assert r1.mensagens[-1]["role"] == "assistant"
    r2 = responder_agente("Sim, confirmo.", historico=r1.mensagens, cliente=c, banco=banco)
    msgs = c.pedidos[2]["messages"]
    # O 2.º turno vê a chamada e o resultado do 1.º, e não só o texto do resumo.
    assert msgs[1]["content"][0]["type"] == "tool_use" and msgs[1]["content"][0]["id"] == "t1"
    assert msgs[2]["content"][0]["tool_use_id"] == "t1"
    assert msgs[-1] == {"role": "user", "content": "Sim, confirmo."}
    assert r2.trajetoria == []  # nada foi executado outra vez


def test_conversa_devolvida_termina_no_assistente_mesmo_com_recusa():
    c = ClienteFalso(resposta(stop="refusal", categoria="cyber"))
    r = responder_agente("Pedido recusado", cliente=c)
    assert r.mensagens[-1]["role"] == "assistant" and r.mensagens[-1]["content"] == r.texto


def test_credenciais_continuam_ocultadas_na_conversa_guardada():
    c = ClienteFalso(resposta(texto("Não posso ajudar com isso.")), resposta(texto("Ok.")))
    r1 = responder_agente("O meu PIN é 4821, desbloqueie o cartão.", cliente=c)
    assert "4821" not in str(r1.mensagens)
    responder_agente("E agora?", historico=r1.mensagens, cliente=c)
    assert "4821" not in str(c.pedidos[1]["messages"])


def test_raciocinio_de_turnos_anteriores_nao_e_reenviado():
    # A API recusa-o (400): o prompt de sistema muda a cada turno. Encontrado num teste de fumo real.
    pensar = NS(type="thinking", thinking="", signature="assinatura")
    c = ClienteFalso(
        resposta(pensar, ferramenta("listar_beneficiarios", {}, "t1"), stop="tool_use"),
        resposta(pensar, texto(RESUMO)),
        resposta(texto("Feito.")),
    )
    r1 = responder_agente("Transfira 50 € para o Rui Ferreira.", cliente=c)
    # Dentro do mesmo turno, o raciocínio volta ao modelo sem alterações.
    assert c.pedidos[1]["messages"][1]["content"][0]["type"] == "thinking"
    responder_agente("Sim, confirmo.", historico=r1.mensagens, cliente=c)
    tipos = [b["type"] for m in c.pedidos[2]["messages"] if isinstance(m["content"], list) for b in m["content"]]
    assert "thinking" not in tipos and "tool_use" in tipos and "tool_result" in tipos
