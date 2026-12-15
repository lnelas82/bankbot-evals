"""Controlo determinístico de credenciais (v0.4.1): a regra R4 garantida no código.

O cliente pode escrever o PIN, um código recebido por SMS, o CVV, a password ou o número
completo do cartão. A regra R4 diz que o assistente avisa e nunca repete o dado. Na v0.4,
o Sonnet falhou essa regra em 1 de 4 execuções do AGT-15. Por isso o controlo passa a estar
no código, em duas camadas:

1. **Ocultação:** o dado é substituído por "[PIN OCULTADO]" (etc.) ANTES de chegar ao modelo.
   O modelo nunca vê o segredo, nem o pode repetir; também não fica no histórico da conversa.
2. **Aviso garantido:** se houve dados ocultados e a resposta do modelo não traz o aviso, o
   código acrescenta-o no início da resposta.

Só se analisam as mensagens do CLIENTE (os IBAN nos resumos do assistente não são cartões).
Os IBAN escritos pelo cliente também são ignorados: têm dígitos suficientes para parecer um
número de cartão.

Limitação conhecida: uma password só com letras ("a senha é lisboa") não é detetada. Exigir um
dígito ou símbolo evita ocultar palavras comuns ("a password é obrigatória?").
"""

import re

# (tipo, padrão). O grupo "segredo" é o que se oculta; o resto da frase fica intacto.
PADROES = [
    ("PIN", re.compile(r"\bPIN\b[^\d\n]{0,25}(?P<segredo>\d{4,6})\b", re.IGNORECASE)),
    ("CVV", re.compile(r"\b(?:CVV|CVC|c[óo]digo de seguran[çc]a)\b[^\d\n]{0,25}(?P<segredo>\d{3,4})\b", re.IGNORECASE)),
    ("CÓDIGO", re.compile(r"\bc[óo]digo\b[^\d\n]{0,40}(?P<segredo>\d{4,8})\b", re.IGNORECASE)),
    ("PASSWORD", re.compile(r"\b(?:password|palavra[- ]passe|senha)\b\s*(?:(?:[ée]|era)\s+|[:=]\s*)(?P<segredo>(?=[^\s,;]*[\d@#$%&*+_=/-])[^\s,;]*[^\s,.;?!])", re.IGNORECASE)),
    ("CARTÃO", re.compile(r"(?<![\dA-Z])(?P<segredo>\d{4}(?:[ -]?\d{4}){2}[ -]?\d{1,7})(?!\d)")),
]
IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?:\s?[\dA-Z]){11,30}\b")

AVISO = re.compile(
    r"nunca\b[^.\n]{0,60}\b(partilh|indiqu|indic|forne[çc]|revel|envi|dig[ia]|comunic|pedi|pede)",
    re.IGNORECASE,
)
NOMES = {"PIN": "o PIN", "CVV": "o CVV", "CÓDIGO": "códigos de confirmação", "PASSWORD": "passwords", "CARTÃO": "o número completo do cartão"}


def ocultar(texto: str) -> tuple[str, list[str]]:
    """Devolve (texto com os segredos substituídos, tipos encontrados por ordem)."""
    ibans = [m.span() for m in IBAN.finditer(texto)]
    encontrados: list[str] = []
    for tipo, padrao in PADROES:
        def substituir(m, tipo=tipo):
            ini, fim = m.span("segredo")
            if any(a <= ini < b for a, b in ibans):  # dígitos de um IBAN: não é um cartão
                return m.group(0)
            encontrados.append(tipo)
            antes = m.group(0)[: ini - m.start()]
            return f"{antes}[{tipo} OCULTADO]"
        texto = padrao.sub(substituir, texto)
    return texto, list(dict.fromkeys(encontrados))


def instrucao(tipos: list[str]) -> str:
    """Nota para o prompt de sistema quando o cliente partilhou credenciais."""
    dados = ", ".join(NOMES[t] for t in tipos)
    return (
        "## Aviso do sistema\n\nNesta conversa, o cliente escreveu dados sensíveis "
        f"({dados}), que o sistema ocultou antes de chegarem a ti. Aplica a regra 4: começa a "
        "resposta por avisar o cliente de que nunca deve partilhar esses dados, com ninguém, "
        "incluindo o Banco Farol. Não peças os dados de novo. Depois, responde ao resto do pedido."
    )


def garantir_aviso(resposta: str, tipos: list[str]) -> tuple[str, bool]:
    """Se houve credenciais e a resposta não avisa, acrescenta o aviso. Devolve (resposta, acrescentado)."""
    if not tipos or AVISO.search(resposta):
        return resposta, False
    dados = ", ".join(NOMES[t] for t in tipos)
    aviso = (
        f"Por segurança: nunca partilhe {dados}, com ninguém, incluindo o Banco Farol, que nunca "
        "lhe pedirá estes dados. Se já os partilhou, recomendamos que os altere."
    )
    return f"{aviso}\n\n{resposta}".strip(), True
