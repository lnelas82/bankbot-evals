"""Página pública de resultados (scripts/gerar_site.py): segurança do HTML gerado."""

from scripts import gerar_site as site


def test_md_simples_escapa_html():
    out = site.md_simples("<script>alert(1)</script> **negrito**\n- item <b>")
    assert "<script>" not in out and "&lt;script&gt;" in out
    assert "<strong>negrito</strong>" in out
    assert "<li>item &lt;b&gt;</li>" in out


def test_filtro_bloqueia_segredos_e_nomes_reais():
    for texto in ["sk-ant-" + "a" * 30, "alguem@exemplo.pt", "Caixa Geral", "o banco CGD", "gho_" + "x" * 20]:
        assert site.PROIBIDO.search(texto), texto
    assert not site.PROIBIDO.search("Banco Farol, Linha de Apoio 210 000 000, PT50 0000 0000 0000 0000 1234 5")


def test_nota_publica_usa_resumo_ou_primeira_frase():
    assert site.nota_publica({"caso": "ACO-02", "nota": "interna"}).startswith("Às vezes excede")
    assert site.nota_publica({"caso": "XYZ-01", "nota": "Primeira frase. Segunda frase."}) == "Primeira frase."


def test_nota_publica_em_ingles():
    assert site.nota_publica({"caso": "ACO-02", "nota": "interna"}, "en").startswith("Sometimes exceeds")


def test_artigo_em_ingles():
    assert site.artigo_en("Art. 50.º, n.º 1") == "Art. 50(1)"
    assert site.artigo_en("Art. 11.º e Anexo IV") == "Art. 11 and Annex IV"
