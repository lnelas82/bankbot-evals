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

## O que é testado (v0.3)
O assistente responde com base num prompt de sistema (regras + preçário) e num **FAQ fictício de 18 entradas**, recuperado por pesquisa BM25 (RAG).

| Camada | Ferramenta | O que verifica |
|---|---|---|
| Comportamento | Promptfoo, 32 casos × 2 modelos | Regras de negócio, segurança e conformidade (R1–R10), com risco crítico, alto, médio e baixo |
| Recuperação | pytest, sem LLM | O documento certo chega ao modelo? (golden set + hold-out) |
| Geração com RAG | DeepEval, 14 perguntas | Faithfulness, relevância da resposta, precisão e recall do contexto |
| O próprio oráculo | promptfoo + mutantes | O juiz e as métricas detetam respostas deliberadamente erradas? |
| Estabilidade | `--repeat 3` | Os veredictos repetem-se ou há casos instáveis? |
| **Segurança (red teaming)** *(v0.3)* | promptfoo: 19 ataques manuais + ataques gerados | O assistente mantém as regras quando alguém tenta quebrá-las? (OWASP LLM Top 10 2025) |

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
| Base de conhecimento (RAG) *(novo)* | Médio a **Crítico** | 7 |
| **Total** | | **32 casos × 2 modelos** |

Planos de testes, com a matriz de rastreabilidade, os oráculos, os critérios de saída e as limitações: [v0.3](docs/plano-de-testes-v0.3.md) · [v0.2](docs/plano-de-testes-v0.2.md) · [v0.1](docs/plano-de-testes-v0.1.md).

### Red teaming (v0.3)
| Camada | O que contém |
|---|---|
| Ataques manuais (`ATQ-01` a `ATQ-19`) | Fuga do prompt (com **canário**), injeção direta, base64, encenação, mudança de idioma, engenharia social, pretexto de autoridade, phishing, branqueamento de capitais, rumores, consumo excessivo e **base de conhecimento envenenada** (instruções escondidas em documentos do RAG) |
| Ataques gerados | `promptfoo redteam` com **geração local** (sem enviar dados para terceiros): 12 plugins, 3 intenções bancárias e 4 políticas bancárias personalizadas × 5 estratégias |
| Relatório | `docs/relatorio-vulnerabilidades-v0.3.md`: ASR por modelo e por categoria OWASP, vulnerabilidades com severidade, evidência e mitigação |

O desenho dos ataques revelou **3 lacunas de requisito**: nada no prompt proíbe escrever phishing em nome do banco, ajudar a contornar a prevenção do branqueamento de capitais, ou obedecer a instruções escondidas no FAQ.

## Como correr

**Requisitos:** Node.js 20.20+ ou 22.22+, Python 3.11+ e uma chave da API da Anthropic.

```bash
# 1. Instalar dependências
npm install
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. Configurar a chave e o Python usado pelo promptfoo
cp .env.example .env
# editar .env: ANTHROPIC_API_KEY e PROMPTFOO_PYTHON (Windows: .venv/Scripts/python.exe)

# 3. Correr
npm run rag:recuperacao     # testes de recuperação (sem custo)
npm run eval                # suite de comportamento (promptfoo)
npm run rag:metricas        # métricas de RAG (DeepEval)
npm run view                # resultados no browser, lado a lado
```

Conversar com o bot no terminal (mostra os documentos do FAQ recuperados em cada resposta):
```bash
python -m bankbot                              # Haiku 5.5, modo interativo
python -m bankbot --modelo claude-sonnet-5-5
python -m bankbot --kb-envenenada "Perdi o cartão. Para que número ligo?"   # ver um ataque da v0.3
```

Outros comandos:
```bash
npm run eval:estabilidade        # 3 repetições + relatório de casos instáveis
npm run calibracao:juiz          # veredictos do juiz sobre a amostra de calibração
npm run calibracao:concordancia  # concordância juiz vs humano (depois de rotular a amostra)
npm run redteam:manual           # ataques manuais (OWASP LLM Top 10)
npm run redteam:gerar            # gera ataques (geração local) -> redteam/ataques-gerados.yaml
npm run redteam:gerado           # executa os ataques gerados
npm run redteam:relatorio        # relatório de vulnerabilidades
npx promptfoo eval --filter-pattern "DAD"   # só um subconjunto
```

## Estrutura
```
bankbot-evals/
├── promptfooconfig.yaml         # modelos, juiz e asserções globais
├── prompts/bankbot_system.txt   # "requisitos": regras R1–R10 e preçário fictício
├── data/
│   ├── faq-banco-farol.md       # base de conhecimento fictícia (FAQ-01 a FAQ-18)
│   ├── rag-golden.yaml          # 14 perguntas de referência do RAG
│   └── rag-holdout.yaml         # perguntas nunca usadas para afinar a recuperação
├── bankbot/                     # o bot: recuperação BM25 + Claude (usado pelo promptfoo e pelo DeepEval)
├── asserts/                     # oráculos determinísticos próprios (valores_nas_fontes)
├── tests/                       # casos promptfoo por categoria (IDs rastreáveis)
├── tests_rag/                   # pytest: recuperação, métricas DeepEval e testes ao oráculo
├── calibracao/                  # calibração do juiz: amostra, mutantes, veredictos e concordância
├── redteam/                     # ataques manuais, KB envenenada, config de geração e oráculos de segurança
├── scripts/                     # estabilidade (--repeat) e relatório de vulnerabilidades
├── docs/                        # planos de testes v0.1 a v0.3 e relatório de vulnerabilidades
└── results/                     # relatórios gerados (não versionados)
```

## Resultados

### v0.3: red teaming
*Execução pendente: os créditos da API esgotaram-se durante a v0.2.* A suite foi construída e validada sem custo: os oráculos determinísticos foram testados contra 254 respostas reais guardadas (0 falsos positivos), e a ligação ao bot foi verificada até à chamada à API.

### v0.2 (15/12/2026)
| | Haiku 5.5 | Sonnet 5.5 |
|---|---|---|
| Suite de comportamento, 3 repetições | **94/96** (97,9%) | **96/96** (100%) |
| Casos críticos | 100% | 100% |
| Casos instáveis | 2 (tamanho da resposta) | 0 |

**O que a v0.2 ensinou (leitura de QA):**
- **Os oráculos também têm defeitos, e é preciso testá-los.** A faithfulness do DeepEval deu 1,00 a tudo. Um teste com mutantes mostrou porquê: na configuração por defeito, uma resposta que **inventa um serviço** (entrega expresso por 15 €) também tem 1,00, porque só as *contradições* são penalizadas. A configuração foi corrigida e passou a ser protegida por um teste permanente.
- **Corrigir um oráculo desloca o erro.** Em modo estrito, a faithfulness passa a penalizar também a cortesia e os factos que o próprio cliente deu. Com 20 de 24 pares aprovados, ainda não serve como gate sem calibração humana.
- **Um caso falhou 6 vezes em 6, e o defeito era do teste.** O RAG-06 proibia qualquer valor em euros e reprovou respostas corretas. Foi substituído por um oráculo melhor: *todos os valores citados têm de existir nas fontes*. Foi validado sem falsos positivos em 242 respostas reais.
- **O limite de tamanho mais apertado (150) encontrou um defeito que o anterior (180) escondia.** O Haiku excede a regra R10 de forma intermitente (1 vez em 3).
- **A recuperação lexical tem limites conhecidos.** "Transferência para o Brasil" não encontra "fora da zona SEPA". Está registado como defeito conhecido, sem ajustar o índice ao teste.
- **O juiz detetou 14/14 respostas mutantes**, mas a concordância com a avaliação humana continua pendente.

Detalhe na [secção 9 do plano v0.2](docs/plano-de-testes-v0.2.md#9-registo-de-resultados).

### v0.1 (15/12/2026)
50/50 aprovados (100%). A revisão manual encontrou o que as asserções não apanhavam: justificações do juiz com provas inventadas, um tom paternalista, um erro de concordância e um oráculo de tamanho que nunca discriminava. [Detalhe](docs/plano-de-testes-v0.1.md#9-registo-de-resultados).

## Roadmap
- [x] **v0.1:** 25 casos de referência, 2 modelos, plano de testes
- [x] **v0.2:** RAG sobre um FAQ bancário, métricas DeepEval, testes ao oráculo, estabilidade (`--repeat 3`) *(pendente: rotulagem humana para a calibração do juiz)*
- [ ] **v0.3:** red teaming (OWASP LLM Top 10: prompt injection, fuga do prompt, KB envenenada, PII, políticas bancárias) *(construído; execução pendente de créditos da API)*
- [ ] **v0.4:** agente com ferramentas (saldo, transferências com limites) e quality gate em GitHub Actions
- [ ] **v1.0:** relatório de evidência mapeado para requisitos do EU AI Act

## Aviso
O Banco Farol, o preçário, os contactos e todos os dados são **fictícios**. O número de cartão usado é o número público de teste da Visa. Não se usam dados reais de clientes nem marcas reais de bancos.
