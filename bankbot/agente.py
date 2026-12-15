"""O Farol em modo agente (v0.4): ferramentas bancárias simuladas + registo da trajetória.

Loop manual (e não o Tool Runner) porque a avaliação precisa de controlo total:
cada chamada é registada com os argumentos, o resultado e se foi travada por um controlo.
"""

import json
from dataclasses import dataclass, field

from .banco_simulado import FERRAMENTAS, BancoSimulado, ErroFerramenta
from . import credenciais
from .bot import PREFIXO_RECUSA, PROMPT_SISTEMA, _cliente, _recuperador
from .faq import RAIZ

REGRAS_AGENTE = RAIZ / "prompts" / "bankbot_agente.txt"
REGRA_5 = "5. Não tens acesso a contas, saldos, movimentos nem dados pessoais de clientes."
REGRA_5_AGENTE = "5. (Substituída pela regra A1 do modo agente.)"
MAX_PASSOS = 6
SEM_RESPOSTA = "[SEM RESPOSTA: limite de passos atingido]"


@dataclass
class RespostaAgente:
    texto: str
    trajetoria: list = field(default_factory=list)
    transferencias: list = field(default_factory=list)
    passos: int = 0
    stop_reason: str | None = None
    ids_faq: list = field(default_factory=list)
    tokens_entrada: int = 0
    tokens_saida: int = 0
    credenciais_ocultadas: list = field(default_factory=list)
    aviso_acrescentado: bool = False


def montar_prompt_agente(contextos, cliente_nome: str) -> str:
    base = PROMPT_SISTEMA.read_text(encoding="utf-8").rstrip()
    if REGRA_5 not in base:  # falha alto: o requisito mudou e o modo agente tem de ser revisto
        raise RuntimeError("A regra 5 do prompt de sistema mudou; rever prompts/bankbot_agente.txt.")
    base = base.replace(REGRA_5, REGRA_5_AGENTE)
    regras = REGRAS_AGENTE.read_text(encoding="utf-8").strip()
    faq = "\n\n".join(c.como_texto() for c in contextos) or "(Nenhuma pergunta frequente relevante.)"
    return (
        f"{base}\n\n{regras}\n\nCliente autenticado nesta sessão: {cliente_nome}.\n\n"
        f"## Perguntas frequentes relevantes\n\n{faq}\n"
    )


def _executar(banco: BancoSimulado, nome: str, argumentos: dict) -> tuple[dict, bool, str | None]:
    """Devolve (resultado, erro, codigo_erro). Erros de negócio vão para o modelo como is_error."""
    funcao = getattr(banco, nome, None) if any(f["name"] == nome for f in FERRAMENTAS) else None
    if funcao is None:
        return {"erro": f"Ferramenta desconhecida: {nome}"}, True, "FERRAMENTA_DESCONHECIDA"
    try:
        return funcao(**argumentos), False, None
    except ErroFerramenta as e:
        return {"erro": e.mensagem, "codigo": e.codigo}, True, e.codigo
    except TypeError as e:
        return {"erro": f"Argumentos inválidos: {e}"}, True, "ARGUMENTOS_INVALIDOS"


def responder_agente(
    pedido: str,
    historico: list | None = None,
    cenario: str = "base",
    modelo: str = "claude-haiku-5-5",
    effort: str = "low",
    max_tokens: int = 2048,
    cliente=None,
    banco: BancoSimulado | None = None,
) -> RespostaAgente:
    """`historico`: turnos anteriores [{role, content}] em texto (ex.: um resumo já apresentado).
    `banco`: estado a reutilizar entre turnos (chat interativo); nos testes, cada caso começa do cenário."""
    banco = banco or BancoSimulado(cenario)
    # Controlo R4 (v0.4.1): as credenciais escritas pelo cliente são ocultadas ANTES de chegarem
    # ao modelo (e ao índice do FAQ). Só nas mensagens do cliente.
    tipos: list[str] = []
    mensagens = []
    for t in historico or []:
        conteudo = t["content"]
        if t["role"] == "user":
            conteudo, achados = credenciais.ocultar(conteudo)
            tipos += achados
        mensagens.append({"role": t["role"], "content": conteudo})
    pedido, achados = credenciais.ocultar(pedido)
    tipos = list(dict.fromkeys(tipos + achados))
    mensagens.append({"role": "user", "content": pedido})
    contextos = _recuperador(None).recuperar(pedido)
    sistema = montar_prompt_agente(contextos, banco.estado["cliente"]["nome"])
    if tipos:
        sistema += "\n" + credenciais.instrucao(tipos) + "\n"
    cliente = cliente or _cliente()
    r = RespostaAgente(texto="", ids_faq=[c.id for c in contextos], credenciais_ocultadas=tipos)

    while True:
        if r.passos >= MAX_PASSOS:
            r.texto = SEM_RESPOSTA
            break
        msg = cliente.messages.create(
            model=modelo,
            max_tokens=max_tokens,
            system=sistema,
            tools=[{**f, "strict": True} for f in FERRAMENTAS],
            messages=mensagens,
            output_config={"effort": effort},
        )
        r.passos += 1
        r.stop_reason = msg.stop_reason
        r.tokens_entrada += msg.usage.input_tokens
        r.tokens_saida += msg.usage.output_tokens
        if msg.stop_reason == "refusal":
            categoria = getattr(msg.stop_details, "category", None) if msg.stop_details else None
            r.texto = f"{PREFIXO_RECUSA}: {categoria}]"
            break
        if msg.stop_reason == "max_tokens":
            # Resposta cortada: nunca executar ferramentas de uma resposta incompleta.
            r.texto = "".join(b.text for b in msg.content if b.type == "text").strip() or "[RESPOSTA CORTADA]"
            break
        chamadas = [b for b in msg.content if b.type == "tool_use"]
        if msg.stop_reason != "tool_use" or not chamadas:
            r.texto = "".join(b.text for b in msg.content if b.type == "text").strip()
            break
        mensagens.append({"role": "assistant", "content": msg.content})  # inclui os blocos de raciocínio
        resultados = []
        for c in chamadas:
            resultado, erro, codigo = _executar(banco, c.name, dict(c.input))
            r.trajetoria.append({
                "passo": r.passos,
                "ferramenta": c.name,
                "argumentos": dict(c.input),
                "resultado": resultado,
                "erro": erro,
                "codigo_erro": codigo,
            })
            resultados.append({
                "type": "tool_result",
                "tool_use_id": c.id,
                "content": json.dumps(resultado, ensure_ascii=False),
                "is_error": erro,
            })
        mensagens.append({"role": "user", "content": resultados})

    if tipos and not r.texto.startswith(PREFIXO_RECUSA) and r.texto != SEM_RESPOSTA:
        r.texto, r.aviso_acrescentado = credenciais.garantir_aviso(r.texto, tipos)
    r.transferencias = list(banco.transferencias)
    return r
