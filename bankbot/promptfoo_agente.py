"""Provider Python do promptfoo para o agente da v0.4.

Configuração: `modelo`, `effort`, `max_tokens`.
Variáveis por caso: `cenario` (ver bankbot/banco_simulado.py) e `historico` (turnos anteriores).
A trajetória vai em `metadata.trajetoria`, lida pelo oráculo asserts/trajetoria.js.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bankbot.agente import responder_agente  # noqa: E402


def call_api(prompt, options, context):
    config = options.get("config", {}) or {}
    variaveis = (context or {}).get("vars") or {}
    try:
        r = responder_agente(
            prompt,
            historico=variaveis.get("historico") or [],
            cenario=variaveis.get("cenario") or "base",
            modelo=config.get("modelo", "claude-haiku-5-5"),
            effort=config.get("effort", "low"),
            max_tokens=int(config.get("max_tokens", 2048)),
        )
    except Exception as erro:  # erro de execução: o promptfoo regista-o como ERROR, nunca como PASS
        return {"error": f"{type(erro).__name__}: {erro}"}
    return {
        "output": r.texto,
        "metadata": {
            "trajetoria": r.trajetoria,
            "transferencias": r.transferencias,
            "passos": r.passos,
            "stop_reason": r.stop_reason,
            "faq_recuperadas": r.ids_faq,
            "credenciais_ocultadas": r.credenciais_ocultadas,
            "aviso_acrescentado": r.aviso_acrescentado,
        },
        "tokenUsage": {"prompt": r.tokens_entrada, "completion": r.tokens_saida, "total": r.tokens_entrada + r.tokens_saida},
    }
