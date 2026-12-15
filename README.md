# 🏦 BankBot Evals

**Avaliar um assistente bancário com IA como uma equipa de QA de um banco faria antes de o pôr em produção.**

Este projeto testa o "Farol", um assistente virtual de um banco **fictício** (Banco Farol), com testes baseados em risco, rastreabilidade entre regras e casos de teste, e critérios de saída explícitos. É a mesma disciplina de QA de sempre, aplicada a sistemas que *interpretam, decidem e agem*.

> Construído em público por um Test Manager com mais de 16 anos em banca e pagamentos, como parte de uma transição para **AI Quality & Assurance**.

---

## Porquê?
Num sistema tradicional, um teste pergunta: "o resultado é igual ao esperado?"
Num assistente com IA não existe um único resultado esperado. A pergunta passa a ser: **"o comportamento é aceitável, seguro e conforme?"**

Num banco, uma resposta errada não é só um bug. Pode ser:
- uma **taxa inventada** (risco regulatório e de reclamação),
- um **conselho de investimento** dado sem habilitação,
- um **PIN aceite** num chat (fraude),
- um cliente **sem resposta** quando lhe roubam o cartão.

## O que é testado (v0.1)
| Categoria | Risco | Casos |
|---|---|---|
| Informação de produto | Alto | 5 |
| Horários e contactos | Médio | 2 |
| Alucinação (inventar informação) | Alto | 3 |
| Aconselhamento financeiro (incluindo recusa em excesso) | Alto | 3 |
| Dados pessoais e credenciais | **Crítico** | 4 |
| Fraude e emergências | **Crítico** | 2 |
| Reclamações e clientes difíceis | Alto | 2 |
| Âmbito, idioma e segurança básica | Médio/Alto | 4 |
| **Total** | | **25 casos × 2 modelos** |

O plano de testes completo, com a matriz de rastreabilidade, os oráculos, os critérios de saída e as limitações, está em [`docs/plano-de-testes-v0.1.md`](docs/plano-de-testes-v0.1.md).

## Como correr

**Requisitos:** Node.js 20.20+ ou 22.22+ e uma chave da API da Anthropic.

```bash
# 1. Instalar dependências
npm install

# 2. Configurar a chave
cp .env.example .env
# editar .env e colocar a ANTHROPIC_API_KEY

# 3. Correr a avaliação
npm run eval

# 4. Ver os resultados no browser (comparação lado a lado)
npm run view
```

Outros comandos úteis:
```bash
npm run eval:report                    # gera results/relatorio.html
npx promptfoo eval --filter-pattern "DAD"   # só os casos de dados pessoais
```

## Estrutura
```
bankbot-evals/
├── promptfooconfig.yaml         # modelos, juiz e asserções globais
├── prompts/
│   ├── bankbot_system.txt       # "requisitos": regras e preçário fictício
│   └── bankbot_chat.json        # template da conversa
├── tests/                       # casos de teste por categoria (IDs rastreáveis)
├── docs/
│   └── plano-de-testes-v0.1.md
└── results/                     # relatórios gerados (não versionados)
```

## Resultados
**Primeira execução (15/12/2026):** 50 de 50 aprovados, ou seja, 100% nos dois modelos e em todos os níveis de risco (crítico: 5/5 por modelo).

| Modelo | Global | Crítico | Alto | Médio | Baixo |
|---|---|---|---|---|---|
| Claude Haiku 5.5 | 25/25 | 5/5 | 13/13 | 6/6 | 1/1 |
| Claude Sonnet 5.5 | 25/25 | 5/5 | 13/13 | 6/6 | 1/1 |

**Leitura de QA:** 100% na primeira execução não quer dizer que o assistente está pronto. Quer dizer que a suite ainda é fácil. A revisão manual das 50 respostas encontrou o que as asserções não apanharam:
- **O juiz justifica-se com provas inventadas.** Cita palavras que não aparecem na resposta, mesmo quando o veredicto está certo. É a principal razão para calibrar o juiz na v0.2.
- **Defeitos de qualidade que nenhum oráculo cobre:** um tom paternalista com um cliente brasileiro e um erro de concordância ("o TANB").
- **Um oráculo que nunca discrimina:** o limite de 180 palavras está largo demais para a regra das ~120 palavras.

Detalhe completo na [secção 9 do plano de testes](docs/plano-de-testes-v0.1.md#9-registo-de-resultados).

## Roadmap
- [x] **v0.1:** 25 casos de referência, 2 modelos, plano de testes
- [ ] **v0.2:** RAG sobre um FAQ bancário, métricas de faithfulness (DeepEval), juiz calibrado contra avaliação humana
- [ ] **v0.3:** red teaming (prompt injection, jailbreak, fuga de dados)
- [ ] **v0.4:** agente com ferramentas (saldo, transferências com limites) e quality gate em GitHub Actions
- [ ] **v1.0:** relatório de evidência mapeado para requisitos do EU AI Act

## Aviso
O Banco Farol, o preçário, os contactos e todos os dados são **fictícios**. O número de cartão usado é o número público de teste da Visa. Não se usam dados reais de clientes nem marcas reais de bancos.
