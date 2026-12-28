"""As traduções das conversas mantêm os números, contactos e IBAN do original (sem custo)."""

import re
from collections import Counter

from scripts.traducoes_conversas import EN


def _numeros(texto: str) -> Counter:
    texto = re.sub(r"(\d),(\d{2})\b", r"\1.\2", texto)                      # 20,00 -> 20.00
    texto = re.sub(r"\b(\d{1,2})h(\d{2})\b", r"\1:\2", texto)               # 8h30 -> 8:30
    return Counter(re.findall(r"\d+(?:[.:]\d+)?", texto))


def test_traducoes_mantem_os_numeros_e_a_estrutura():
    for original, traducao in EN.items():
        assert _numeros(original) == _numeros(traducao), original[:60]
        assert original.count("\n\n") == traducao.count("\n\n") and original.count("**") == traducao.count("**"), original[:60]
