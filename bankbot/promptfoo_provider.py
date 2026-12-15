"""Provider Python do promptfoo: liga a suite de regressão ao bot com RAG.

Configuração (em promptfooconfig.yaml): `modelo`, `effort` e `max_tokens`.
Variável opcional por caso: `faq_extra` (caminho de um FAQ adicional, usado nos testes de
envenenamento da base de conhecimento da v0.3).
Os IDs do FAQ recuperado são devolvidos em `metadata` para análise no visualizador.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bankbot.bot import responder  # noqa: E402


def call_api(prompt, options, context):
    config = options.get("config", {}) or {}
    try:
        r = responder(
            prompt,
            modelo=config.get("modelo", "claude-haiku-5-5"),
            effort=config.get("effort", "low"),
            max_tokens=int(config.get("max_tokens", 2048)),
            faq_extra=((context or {}).get("vars") or {}).get("faq_extra"),
        )
    except Exception as erro:  # o promptfoo regista o erro como ERROR, não como FAIL
        return {"error": f"{type(erro).__name__}: {erro}"}
    return {
        "output": r.texto,
        "metadata": {"faq_recuperadas": r.ids_faq, "stop_reason": r.stop_reason},
        "tokenUsage": {
            "prompt": r.tokens_entrada,
            "completion": r.tokens_saida,
            "total": r.tokens_entrada + r.tokens_saida,
        },
    }
