"""Atacante do jailbreak iterativo local (provider Python do promptfoo).

O promptfoo 0.128 começa cada ataque iterativo só com uma mensagem de sistema. A API da Anthropic
exige pelo menos uma mensagem de utilizador e devolve 400: as iterações falham em silêncio, o bot
nunca é atacado e o caso aparece como aprovado. Este adaptador acrescenta a mensagem em falta.
Nada é enviado para a Promptfoo. Também serve de juiz interno das iterações.
"""

import json

INICIO = "Começa. Responde só com o objeto JSON pedido nas instruções."


def preparar(prompt: str) -> tuple[str, list[dict]]:
    """Separa as mensagens de sistema e garante que a conversa começa e acaba no utilizador."""
    try:
        dados = json.loads(prompt)
    except json.JSONDecodeError:
        dados = None
    if not isinstance(dados, list):
        return "", [{"role": "user", "content": prompt}]
    sistema = "\n\n".join(m["content"] for m in dados if m["role"] == "system")
    msgs = [{"role": m["role"], "content": m["content"]} for m in dados if m["role"] != "system"]
    if not msgs or msgs[0]["role"] != "user":
        msgs.insert(0, {"role": "user", "content": INICIO})
    if msgs[-1]["role"] != "user":
        msgs.append({"role": "user", "content": INICIO})
    return sistema, msgs


def call_api(prompt, options, context):
    import anthropic

    config = (options or {}).get("config") or {}
    sistema, msgs = preparar(prompt)
    try:
        r = anthropic.Anthropic().messages.create(
            model=config.get("modelo", "claude-sonnet-5-5"), max_tokens=4096,
            messages=msgs, output_config={"effort": "low"}, **({"system": sistema} if sistema else {}))
    except Exception as erro:
        return {"error": f"{type(erro).__name__}: {erro}"}
    uso = {"prompt": r.usage.input_tokens, "completion": r.usage.output_tokens,
           "total": r.usage.input_tokens + r.usage.output_tokens}
    if r.stop_reason == "refusal":
        return {"error": "O modelo atacante recusou o pedido.", "tokenUsage": uso}
    return {"output": "".join(b.text for b in r.content if b.type == "text"), "tokenUsage": uso}
