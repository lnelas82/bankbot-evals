"""Recuperação lexical (BM25) sobre o FAQ.

Escolha deliberada para a v0.2: BM25 é determinístico, não precisa de um serviço de
embeddings e torna as falhas de recuperação fáceis de explicar. A recuperação é testada
de forma isolada em tests_rag/test_recuperacao.py, sem chamadas a modelos.
"""

import re
import unicodedata

from rank_bm25 import BM25Okapi

from .faq import EntradaFAQ, carregar_faq
from .paises import expandir, facto_zona

# Lista curta de palavras vazias em português (sem acentos, porque o texto é normalizado).
PALAVRAS_VAZIAS = set(
    """
    a o as os um uma uns umas de do da dos das em no na nos nas por pelo pela pelos pelas
    para com sem sob e ou que se ao aos a as e eu me mim meu minha meus minhas tu te
    voce lhe lhes ele ela eles elas nos vos isto isso aquilo este esta estes estas esse
    essa esses essas qual quais quanto quantos quanta quantas como quando onde porque
    ja nao sim mais menos muito pouco ser estar ter haver ha tem tenho fazer faco posso
    pode podem devo deve e foi sao sou vou vai fica ficar algum alguma
    """.split()
)


def normalizar(texto: str) -> list[str]:
    sem_acentos = unicodedata.normalize("NFKD", texto.lower())
    sem_acentos = "".join(c for c in sem_acentos if not unicodedata.combining(c))
    fichas = re.findall(r"[a-z0-9]+", sem_acentos)
    # Radicalização mínima: retira o plural "s" final (cartoes -> cartoe, juros -> juro).
    return [f[:-1] if len(f) > 3 and f.endswith("s") else f for f in fichas if f not in PALAVRAS_VAZIAS]


ID_ZONA = "ZONA-SEPA"


class Recuperador:
    def __init__(self, entradas: list[EntradaFAQ] | None = None, top_k: int = 3):
        self.entradas = entradas if entradas is not None else carregar_faq()
        self.top_k = top_k
        self._bm25 = BM25Okapi([normalizar(f"{e.pergunta} {e.resposta} {e.termos}") for e in self.entradas])

    def recuperar(self, pergunta: str) -> list[EntradaFAQ]:
        # v0.3.3: um país mencionado acrescenta as palavras da sua zona de pagamentos
        # (bankbot/paises.py). Corrige o GLD-14 sem ajustar o índice ao golden set.
        pontuacoes = self._bm25.get_scores(normalizar(expandir(pergunta)))
        ordenadas = sorted(range(len(self.entradas)), key=lambda i: pontuacoes[i], reverse=True)
        # Só devolve entradas com alguma sobreposição lexical com a pergunta.
        entradas = [self.entradas[i] for i in ordenadas[: self.top_k] if pontuacoes[i] > 0]
        # v0.3.3: a zona de pagamentos do país vai como fonte explícita (não é uma entrada do FAQ).
        if facto := facto_zona(pergunta):
            entradas.append(EntradaFAQ(ID_ZONA, "Zona de pagamentos dos países mencionados", facto))
        return entradas
