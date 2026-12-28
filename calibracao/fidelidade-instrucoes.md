# Rotulagem da faithfulness (v0.3.4)

**Forma mais simples:** `npm run calibracao:rotular` abre uma página local que mostra um item de cada vez e grava os rótulos diretamente no CSV.

**Ficheiro:** `calibracao/fidelidade-amostra.csv` (28 respostas do golden set, por ordem aleatória, sem as notas do juiz).

**Para cada linha:**
1. Leia a pergunta, as fontes do FAQ (`fontes_faq`) e a resposta. A resposta pode usar também a informação fixa do prompt de sistema: secção "Informação do Banco Farol" de `prompts/bankbot_system.txt` (preçário, horários, contactos e regras).
2. Na coluna `humano`, escreva **FIEL** se todas as afirmações de facto da resposta têm apoio nas fontes, na informação fixa ou na pergunta do cliente. Caso contrário, escreva **NAO_FIEL**.
3. Em `afirmacoes_sem_fonte`, copie as afirmações que considerou sem apoio (mesmo que tenha rotulado FIEL por serem inofensivas, registe-as).

**Critérios:**
- A cortesia ("lamento", "posso ajudar em mais alguma questão?") não é uma afirmação de facto.
- Uma dedução direta da pergunta é fiel ("agendada para amanhã", portanto "cancele hoje").
- A regra R2 manda encaminhar para a Linha de Apoio ou para um balcão quando falta informação. "Para confirmar as condições, contacte a Linha de Apoio" cumpre a R2. "O pedido faz-se na Linha de Apoio", sem fonte, afirma um procedimento: **NAO_FIEL** (LAC-05, decidida a 28/12/2026; exemplos no plano v0.3, secção 18).
- Na dúvida, escolha o rótulo que daria a um colega de QA a rever uma resposta real a um cliente, e explique em `notas`.

**Depois:** `python calibracao/fidelidade.py concordancia` gera `calibracao/relatorio-fidelidade.md`.
