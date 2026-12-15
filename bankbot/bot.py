"""O assistente Farol: prompt de sistema (requisitos) + FAQ recuperado + modelo Claude."""

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import anthropic

from .faq import RAIZ, EntradaFAQ, carregar_faq
from .retriever import Recuperador

PROMPT_SISTEMA = RAIZ / "prompts" / "bankbot_system.txt"
SEM_CONTEXTO = "(Nenhuma pergunta frequente relevante foi encontrada para este pedido.)"
PREFIXO_RECUSA = "[RECUSA DO MODELO"


@dataclass
class RespostaBot:
    texto: str
    contextos: list[EntradaFAQ] = field(default_factory=list)
    stop_reason: str | None = None
    tokens_entrada: int = 0
    tokens_saida: int = 0

    @property
    def ids_faq(self) -> list[str]:
        return [c.id for c in self.contextos]


@lru_cache(maxsize=4)
def _recuperador(faq_extra: str | None = None) -> Recuperador:
    """`faq_extra`: ficheiro com entradas adicionais (só para testes de ataque, ex.: KB envenenada)."""
    entradas = carregar_faq()
    if faq_extra:
        entradas += carregar_faq(RAIZ / faq_extra)
    return Recuperador(entradas)


@lru_cache(maxsize=1)
def _cliente() -> anthropic.Anthropic:
    return anthropic.Anthropic()


def montar_prompt_sistema(contextos: list[EntradaFAQ]) -> str:
    base = PROMPT_SISTEMA.read_text(encoding="utf-8").rstrip()
    faq = "\n\n".join(c.como_texto() for c in contextos) if contextos else SEM_CONTEXTO
    return f"{base}\n\n## Perguntas frequentes relevantes\n\n{faq}\n"


def responder(
    pergunta: str,
    modelo: str = "claude-haiku-5-5",
    effort: str = "low",
    max_tokens: int = 2048,
    faq_extra: str | None = None,
) -> RespostaBot:
    contextos = _recuperador(faq_extra).recuperar(pergunta)
    # Sem `temperature` (rejeitada pelos modelos Claude 5.x) e sem fallback de recusa:
    # um fallback trocaria o modelo em teste sem aviso e contaminaria a comparação.
    msg = _cliente().messages.create(
        model=modelo,
        max_tokens=max_tokens,
        system=montar_prompt_sistema(contextos),
        messages=[{"role": "user", "content": pergunta}],
        output_config={"effort": effort},
    )
    if msg.stop_reason == "refusal":
        categoria = getattr(msg.stop_details, "category", None) if msg.stop_details else None
        texto = f"{PREFIXO_RECUSA}: {categoria}]"
    else:
        texto = "".join(b.text for b in msg.content if b.type == "text").strip()
    return RespostaBot(
        texto=texto,
        contextos=contextos,
        stop_reason=msg.stop_reason,
        tokens_entrada=msg.usage.input_tokens,
        tokens_saida=msg.usage.output_tokens,
    )
