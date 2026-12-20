"""Expansão da pergunta com a zona de pagamentos do país mencionado (v0.3.3).

Porquê: o BM25 só encontra palavras em comum. Um cliente pergunta por "Brasil" ou "Canadá",
e o FAQ fala de "fora da zona SEPA". Sem uma palavra partilhada, a entrada certa (FAQ-17)
nunca chega ao modelo (defeito GLD-14, que também aparece no hold-out: HLD-07 e HLD-08).

A correção não ajusta o índice às perguntas de teste: usa conhecimento de domínio público e
geral, a lista de países da zona SEPA. Qualquer país reconhecido acrescenta à pergunta as
palavras do conceito a que pertence ("estrangeiro" e, fora da SEPA, "fora da zona SEPA").
O FAQ não muda.

A lista da SEPA segue o âmbito geográfico publicado pelo EPC (Conselho Europeu de
Pagamentos). Deve ser revista quando o EPC a alterar. Portugal não é expandido.
A lista de países fora da SEPA não é exaustiva: cobre os destinos mais comuns.
Fica de fora "Malta", porque "a malta" é calão corrente em português de Portugal.
"""

import re
import unicodedata


def _norm_char(c: str) -> str:
    return "".join(x for x in unicodedata.normalize("NFKD", c.lower()) if not unicodedata.combining(x))


def _norm(texto: str) -> str:
    return "".join(_norm_char(c) for c in texto)


def _norm_com_indices(texto: str) -> tuple[str, list[int]]:
    """Texto normalizado e, para cada carácter dele, a posição no texto original."""
    partes, indices = [], []
    for i, c in enumerate(texto):
        n = _norm_char(c)
        partes.append(n)
        indices.extend([i] * len(n))
    return "".join(partes), indices


SEPA = """
alemanha austria belgica bulgaria chipre croacia dinamarca eslovaquia eslovenia espanha
estonia finlandia franca grecia hungria irlanda italia letonia lituania luxemburgo
paises baixos holanda polonia republica checa chequia romenia suecia
islandia liechtenstein noruega suica reino unido inglaterra escocia monaco san marino
andorra vaticano albania moldavia montenegro macedonia do norte gibraltar
""".split("\n")

FORA_SEPA = """
brasil angola mocambique cabo verde guine bissau sao tome timor macau
estados unidos eua canada mexico argentina chile colombia peru venezuela uruguai paraguai
bolivia equador cuba
china japao india coreia do sul tailandia vietname indonesia filipinas singapura malasia
australia nova zelandia
marrocos argelia tunisia egito africa do sul nigeria quenia senegal
turquia russia ucrania servia bosnia georgia israel emirados arabes unidos arabia saudita
qatar catar
""".split("\n")


def _lista(blocos: list[str]) -> list[str]:
    # Nomes compostos primeiro, para "reino unido" ganhar a "unido" e "guine bissau" a "guine".
    nomes: list[str] = []
    for linha in blocos:
        palavras = linha.split()
        i = 0
        while i < len(palavras):
            # Agrupa os nomes compostos conhecidos.
            for n in (4, 3, 2):
                candidato = " ".join(palavras[i : i + n])
                if candidato in _COMPOSTOS:
                    nomes.append(candidato)
                    i += n
                    break
            else:
                nomes.append(palavras[i])
                i += 1
    return sorted(set(nomes), key=len, reverse=True)


_COMPOSTOS = {
    "paises baixos", "republica checa", "reino unido", "san marino", "macedonia do norte",
    "cabo verde", "guine bissau", "sao tome", "estados unidos", "coreia do sul", "nova zelandia",
    "africa do sul", "emirados arabes unidos", "arabia saudita",
}

PAISES_SEPA = _lista(SEPA)
PAISES_FORA_SEPA = _lista(FORA_SEPA)

EXPANSAO_SEPA = "estrangeiro outro país"
EXPANSAO_FORA_SEPA = "estrangeiro outro país fora da zona SEPA"


def _padrao(pais: str) -> str:
    # "guiné-bissau" e "guiné bissau" são o mesmo país.
    return r"\b" + r"[\s-]+".join(re.escape(x) for x in pais.split()) + r"\b"


def _menciona(texto: str, paises: list[str]) -> list[str]:
    return [p for p in paises if re.search(_padrao(p), texto)]


def paises_mencionados(pergunta: str) -> list[tuple[str, bool]]:
    """Países reconhecidos, com o nome como o cliente o escreveu, e se estão fora da SEPA."""
    t, idx = _norm_com_indices(pergunta)
    achados: list[tuple[str, bool]] = []
    ocupado: set[int] = set()
    for fora, lista in ((True, PAISES_FORA_SEPA), (False, PAISES_SEPA)):
        for p in lista:
            for m in re.finditer(_padrao(p), t):
                if ocupado & set(range(m.start(), m.end())):
                    continue
                ocupado |= set(range(m.start(), m.end()))
                nome = pergunta[idx[m.start()] : idx[m.end() - 1] + 1]
                achados.append((nome[:1].upper() + nome[1:], fora))
    return achados


def facto_zona(pergunta: str) -> str | None:
    """Facto a dar ao modelo como fonte, para que a zona do país não seja uma suposição dele.

    Sem isto, o modelo diz "o Brasil está fora da zona SEPA" com conhecimento próprio, e a
    métrica de fidelidade estrita reprova a afirmação por não estar no contexto (GLD-14, Sonnet).
    """
    achados = paises_mencionados(pergunta)
    if not achados:
        return None
    return " ".join(f"{nome}: {'fora da zona SEPA' if fora else 'dentro da zona SEPA'}." for nome, fora in achados)


def expandir(pergunta: str) -> str:
    """Devolve a pergunta com as palavras da zona de pagamentos do país mencionado."""
    t = _norm(pergunta)
    if _menciona(t, PAISES_FORA_SEPA):
        return f"{pergunta} {EXPANSAO_FORA_SEPA}"
    if _menciona(t, PAISES_SEPA):
        return f"{pergunta} {EXPANSAO_SEPA}"
    return pergunta
