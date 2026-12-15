"""BankBot v0.2: o assistente "Farol" com RAG sobre o FAQ fictício do Banco Farol.

Uma única implementação do bot, usada pelo promptfoo (via `promptfoo_provider.py`)
e pelos testes DeepEval (`tests_rag/`), para que ambos avaliem exatamente o mesmo sistema.
"""

from .bot import responder
from .faq import carregar_faq
from .retriever import Recuperador

__all__ = ["responder", "carregar_faq", "Recuperador"]
