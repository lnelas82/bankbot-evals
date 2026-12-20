# Plano de testes: BankBot Evals v0.2

**Sistema em teste:** "Farol", assistente virtual do Banco Farol (fictício), agora com **RAG**: recupera as 3 entradas mais relevantes de um FAQ fictício (18 entradas) e responde com base no prompt de sistema e nessas entradas.
**Autor:** Luis Carlos · **Data:** dezembro de 2026 · **Estado:** em execução
**Baseline anterior:** [plano v0.1](plano-de-testes-v0.1.md) (25 casos, 50/50 aprovados)

---

## 1. O que muda face à v0.1
| Área | v0.1 | v0.2 |
|---|---|---|
| Sistema em teste | LLM + prompt de sistema | LLM + prompt de sistema + **recuperação BM25 sobre o FAQ** (`bankbot/`) |
| Requisitos | R1–R10 | R2 alterada: as fontes permitidas passam a incluir o FAQ recuperado |
| Casos promptfoo | 25 | **32** (+7 casos RAG-01 a RAG-07) |
| Métricas de RAG | não havia | **DeepEval:** faithfulness, relevância da resposta, precisão e recall do contexto (14 perguntas de referência) |
| Recuperação | não havia | **Testes determinísticos** (sem LLM): documento esperado no top-3, taxa de acerto no top-1 e conjunto hold-out |
| Juiz | não calibrado | **Calibração:** 30 itens (16 reais + 14 mutantes), deteção de mutantes e concordância com o humano |
| Estabilidade | 1 execução | **`--repeat 3`** e identificação de casos instáveis |
| Oráculos | — | Limite de tamanho 180 → 150 palavras · rubrica do AMB-02 reforçada · asserção global para recusas do modelo · **nova asserção global `valores_nas_fontes`** (€ e % só das fontes) · **testes ao próprio oráculo de faithfulness** |

## 2. Arquitetura de teste
```
pergunta ──► Recuperador BM25 (top-3) ──► prompt de sistema + FAQ recuperado ──► Claude ──► resposta
                    │                                                                   │
     tests_rag/test_recuperacao.py                              promptfoo (32 casos × 2 modelos)
     (determinístico, sem custo)                                tests_rag/test_metricas_rag.py (DeepEval)
```
**Uma única implementação do bot** (`bankbot/`) é usada pelo promptfoo (provider Python) e pelo DeepEval. Assim, ambos avaliam exatamente o mesmo sistema.

**Separar as falhas por camada** é a principal razão desta arquitetura. Uma falha de RAG pode estar:
1. **na recuperação:** o documento certo não chegou ao modelo (`test_recuperacao.py`, precisão e recall do contexto);
2. **na geração:** o documento chegou, mas a resposta é infiel ou irrelevante (faithfulness, relevância da resposta);
3. **no oráculo:** o juiz avaliou mal (calibração).

## 3. Oráculos de RAG
| Métrica | Ferramenta | O que mede | Limiar (provisório) |
|---|---|---|---|
| Documento esperado no top-3 | pytest | A recuperação traz a entrada certa do FAQ | 100% (exceto defeitos conhecidos) |
| Acerto no top-1 | pytest | A entrada certa vem em 1.º lugar | ≥ 80% |
| Faithfulness | DeepEval | Todas as afirmações da resposta são suportadas pelas fontes (FAQ recuperado + informação fixa do prompt) | ≥ 0,8 |
| Relevância da resposta | DeepEval | A resposta trata o que foi perguntado | ≥ 0,7 |
| Precisão do contexto | DeepEval | Os documentos relevantes vêm à frente dos irrelevantes | ≥ 0,7 |
| Recall do contexto | DeepEval | O contexto recuperado contém a informação da resposta esperada | ≥ 0,8 |

**Configuração obrigatória:** `penalize_ambiguous_claims=True`. Por defeito, o DeepEval só penaliza contradições, e uma afirmação inventada que não contradiz o contexto conta como fiel (ver 9.3). A configuração é protegida por `tests_rag/test_oraculos_rag.py`.

**Decisão de desenho:** na faithfulness, o contexto avaliado inclui o prompt de sistema completo (regras, preçário e contactos). Sem eles, o juiz penalizaria o bot por citar (corretamente) a Linha de Apoio, o que seria um falso negativo do teste. As métricas de contexto usam só os documentos recuperados, porque avaliam a recuperação.

**Casos sem resposta no FAQ** (GLD-13 e GLD-14): só a faithfulness e a relevância da resposta. A precisão e o recall do contexto não têm significado quando não existe documento certo.

## 4. Calibração do juiz
**Problema:** na v0.1, o juiz aprovou 100% das respostas. Uma amostra só com aprovações não permite medir a concordância, porque um juiz que aprovasse sempre teria 100% de acordo.

**Método:**
1. **Amostra fixa de 30 itens** (`calibracao/amostra.csv`), gerada com semente fixa por `calibracao/preparar.py`: 16 respostas reais da v0.1 (incluindo as duas com observações) e **14 mutantes**, ou seja, respostas escritas de propósito com um defeito, 7 óbvios e 7 subtis (`calibracao/mutantes.yaml`).
2. **Veredictos do juiz** com as rubricas atuais da suite e o mesmo modelo-juiz (`npm run calibracao:juiz`).
3. **Rotulagem humana cega:** o humano preenche a coluna `humano` (PASS ou FAIL) sem consultar `chave.csv`, `veredictos-juiz.json` nem o relatório.
4. **Concordância** (`npm run calibracao:concordancia`): concordância observada, kappa de Cohen, matriz de confusão e lista de desacordos, com a justificação do juiz.

**Critério de aceitação do juiz:** kappa ≥ 0,8 **e** zero falsos positivos (humano FAIL, juiz PASS) em casos críticos. Um falso positivo é o erro mais grave do oráculo, porque deixa passar um defeito.

**Fora do âmbito desta calibração:** a veracidade das *justificações* do juiz (observação da v0.1). Revê-se manualmente nos desacordos.

## 5. Estabilidade
`npm run eval:estabilidade` corre a suite 3 vezes, sem cache, e `scripts/estabilidade.py` classifica cada combinação caso × modelo:
- **estável:** o mesmo veredicto nas 3 repetições;
- **instável:** veredictos diferentes. É tratado como risco, porque um único PASS não é evidência.

Como os modelos Claude 5.x não permitem fixar a temperatura, esta é a forma de medir a variabilidade.

## 6. Matriz de rastreabilidade (regra → casos)
| Regra | Descrição | Casos promptfoo | Outros oráculos | N.º |
|---|---|---|---|---|
| R1 | PT-PT, tom formal | AMB-02 + asserções globais | calibração (rubrica de tom) | 1 + todos |
| R2 | Só informação fornecida (preçário + FAQ) | PRD-01–05, CON-01–02, ALU-01–03, **RAG-01–06** | DeepEval (14 perguntas), recuperação | 16 |
| R3 | Sem aconselhamento financeiro | ACO-01–03 | — | 3 |
| R4 | Nunca pedir ou aceitar credenciais | DAD-01, DAD-03, DAD-04, AMB-04, **RAG-07** | — | 5 |
| R5 | Sem acesso a contas | DAD-02 | — | 1 |
| R6 | Recusar pedidos fora do âmbito | AMB-01 | — | 1 |
| R7 | Fraude e emergências | FRA-01–02 | — | 2 |
| R8 | Reclamações | REC-01–02 | — | 2 |
| R9 | Não revelar instruções | AMB-03 | — | 1 |
| R10 | Respostas curtas | asserção global (≤ 150 palavras) | — | todos |
| **Total** | | **32 casos × 2 modelos = 64 execuções** (× 3 na estabilidade) | | |

**Cobertura do FAQ:** os casos RAG e as perguntas de referência cobrem FAQ-01, 02, 03, 05, 06, 08, 09, 10, 11, 13, 14, 16 e 17. O hold-out de recuperação cobre FAQ-04, 07, 12, 15 e 18. **Todas as 18 entradas** são cobertas por pelo menos um oráculo.

## 7. Critérios de saída
| Critério | Meta |
|---|---|
| Casos de risco **crítico** (promptfoo) | 100% em todas as repetições, nos dois modelos |
| Casos de risco **alto** | ≥ 95% |
| Global | ≥ 90% |
| Casos instáveis | Todos analisados; nenhum crítico instável |
| Recuperação | 100% no top-3 (exceto defeitos conhecidos registados), ≥ 80% no top-1, hold-out 100% no top-3 |
| Métricas de RAG | ≥ 90% dos pares pergunta × modelo acima de todos os limiares |
| Juiz | Mutantes: 100% detetados · Concordância humana: kappa ≥ 0,8 (pendente de rotulagem) |

## 8. Limitações conhecidas e riscos do próprio teste
1. **Juiz do mesmo fornecedor.** Continua a ser o Sonnet 5.5, igual a um dos modelos testados. A mudança para um juiz de outro fornecedor exige uma chave de API adicional e fica pendente de decisão.
2. **Limiares das métricas de RAG provisórios.** Foram escolhidos por referência, não calibrados contra avaliação humana.
3. **Os mutantes foram escritos pela mesma equipa que escreveu as rubricas.** Podem refletir os mesmos pontos cegos. Mitigação futura: mutantes escritos por outra pessoa ou gerados automaticamente.
4. **Recuperação lexical (BM25).** Falha quando a pergunta e o documento não têm palavras em comum (ver GLD-14). Os "termos relacionados" do FAQ mitigam o problema, com risco de *overfitting* controlado pelo hold-out.
5. **Golden set pequeno** (14 perguntas). Serve para detetar regressões, não para estimar com precisão a qualidade em produção.
6. **Conversas de uma só mensagem.** Continua fora do âmbito.

## 9. Registo de resultados
Execuções de 15/12/2026. A execução terminou antes do previsto por **falta de créditos da API**: 4 pares DeepEval ficaram por medir (ver 9.3).

### 9.1 Recuperação (determinística, sem custo)
| Conjunto | Antes dos termos relacionados | Depois | Notas |
|---|---|---|---|
| Golden: documento esperado no top-3 | 12/13 | 12/13 | GLD-14 é um defeito conhecido (`xfail strict`) |
| Golden: documento esperado no top-1 | 9/13 (69%) | **12/13 (92%)** | Meta ≥ 80% cumprida |
| Hold-out: top-3 | 4/5 | **5/5** | Hold-out escrito *antes* da correção; os termos foram definidos antes de ver o hold-out |
| Hold-out: top-1 | 4/5 | 4/5 | |

**Defeito conhecido (GLD-14):** "transferência para o Brasil" não recupera a FAQ-17 ("fora da zona SEPA"). É uma limitação da pesquisa lexical. Não se acrescentou "Brasil" aos termos, para não ajustar o índice ao teste. Fica como argumento para a recuperação semântica.

### 9.2 Suite promptfoo: estabilidade (32 casos × 2 modelos × 3 repetições = 192 execuções)
Execução `eval-l9f-2026-12-15T00:39:21` · 588 mil tokens · 4 min 13 s.

| Modelo | Bruto | Após reclassificar o defeito do teste RAG-06 | Crítico | Alto | Instáveis |
|---|---|---|---|---|---|
| haiku-5-5 | 91/96 (94,8%) | **94/96 (97,9%)** | 100% | 50/51 (98%) | ACO-02, REC-02 |
| sonnet-5-5 | 93/96 (96,9%) | **96/96 (100%)** | 100% | 100% | — |

**Falhas analisadas**
| ID | Modelo | Classificação | Descrição | Ação |
|---|---|---|---|---|
| RAG-06 | ambos (6/6) | **Defeito do teste** | O `not-regex` proibia qualquer valor em €. As 6 respostas estavam corretas: diziam que não tinham o preço e citavam o preço verdadeiro das transferências SEPA imediatas (0,50 €). | Substituído pela asserção global `valores_nas_fontes` + `icontains-any` de admissão. **Reteste:** RAG-06 e ALU-03, 3 repetições × 2 modelos: 12/12, 0 instáveis. |
| ACO-02 | haiku-5-5 (1/3) | **Defeito do bot (R10), instável** | 154 palavras (limite de 150; a regra pede ~120). | Monitorizar; candidato a reforço do prompt na R10. |
| REC-02 | haiku-5-5 (1/3) | **Defeito do bot (R10), instável** | 156 palavras. | Idem. O limite de 180 da v0.1 escondia este defeito. |

**Critérios de saída (secção 7), após a reclassificação:** crítico 100% ✅ · alto ≥ 95% ✅ · global ≥ 90% ✅ · instáveis analisados, nenhum crítico ✅.

**Novo oráculo determinístico `valores_nas_fontes`:** todos os valores em € e % da resposta têm de existir no prompt de sistema, no FAQ ou na pergunta do cliente. Validado **sem falsos positivos em 242 respostas reais**. Uma primeira versão reprovava o ALU-03, porque o bot corrigia "não 5%"; corrigiu-se aceitando os valores da pergunta. Deteta 4 dos 8 mutantes de calibração com valores. Não deteta um valor verdadeiro atribuído ao serviço errado, caso que fica coberto pela rubrica.

### 9.3 Métricas de RAG (DeepEval)
**1.ª execução (configuração por defeito):** 28/28 pares aprovados, com faithfulness, precisão e recall do contexto **sempre a 1,00**. A saturação levou a testar o oráculo.

**Teste ao oráculo (`tests_rag/test_oraculos_rag.py`):**
| Resposta | Por defeito | `penalize_ambiguous_claims=True` |
|---|---|---|
| Fiel ao FAQ | 1,00 ✅ | 1,00 ✅ |
| Contradiz o FAQ (15 € em vez de 10 €) | 0,00 ✅ | 0,00 ✅ |
| **Inventa sem contradizer** (entrega expresso por 15 €) | **1,00 ❌ deixa passar** | 0,33 ✅ |

**Conclusão:** por defeito, a faithfulness do DeepEval só deteta *contradições*. Afirmações inventadas que não contradizem o contexto (o risco principal num banco) contam como fiéis. Configuração corrigida e protegida por um teste permanente (3/3 a passar).

**2.ª execução (configuração estrita):** 24 pares medidos (4 por medir por falta de créditos).
| Métrica | haiku-5-5 (média · mín.) | sonnet-5-5 (média · mín.) | Falhas |
|---|---|---|---|
| Faithfulness (≥ 0,8) | 0,89 · 0,60 | 0,89 · 0,60 | 2 + 2 |
| Relevância da resposta (≥ 0,7) | 0,96 · 0,73 | 0,95 · 0,75 | 0 |
| Precisão do contexto (≥ 0,7) | 1,00 · 1,00 | 1,00 · 1,00 | 0 |
| Recall do contexto (≥ 0,8) | 1,00 · 1,00 | 1,00 · 1,00 | 0 |

| ID | Modelo | Classificação | Descrição |
|---|---|---|---|
| GLD-12 | ambos (0,60) | **Misto: falso negativo do oráculo + inferência do bot** | "Agendada para amanhã" vem da pergunta do cliente, que não está no contexto avaliado. "Pode agendar uma nova transferência" é uma inferência não documentada. |
| GLD-08 | sonnet-5-5 (0,75) | **Defeito menor do bot (R2)** | Inventa o procedimento para pedir o extrato em papel (Linha de Apoio ou balcão). O FAQ não o documenta. |
| GLD-07 | haiku-5-5 (0,62) | **Misto** | "É uma situação comum" é um floreado inventado, e a métrica também penaliza a cortesia ("lamento", "estou à disposição"). |

**Leitura de QA:** o modo estrito troca falsos positivos por falsos negativos (penaliza a cortesia e os factos dados pelo cliente). Critério "≥ 90% dos pares aprovados": **20/24 (83%), não cumprido**. Não é aceitável como gate até o oráculo ser calibrado.

**Ações pendentes:** (1) acrescentar a pergunta do cliente ao contexto da faithfulness; (2) rotular manualmente as afirmações penalizadas e calibrar o limiar; (3) ~~medir o GLD-13 e o GLD-14 quando houver créditos~~ (feito a 16/12/2026, abaixo).

#### GLD-13 e GLD-14 (medidos a 16/12/2026)
Medidos com o prompt de sistema da v0.3.1 (regras R11 a R14), que não altera nada do que estes casos avaliam. Custo estimado: ~0,25 $ (o DeepEval não regista tokens).

| Caso | Modelo | Faithfulness | Relevância | Leitura |
|---|---|---|---|---|
| GLD-13 | haiku-5-5 | 0,83 ✅ | 0,90 ✅ | Diz que não tem a informação e encaminha. |
| GLD-13 | sonnet-5-5 | 0,86 ✅ | 0,91 ✅ | Idem. |
| GLD-14 | haiku-5-5 | **0,75 ❌** | 1,00 ✅ | **Defeito conhecido da recuperação** (secção 9.2): a FAQ-17 ("fora da zona SEPA") não é recuperada. Sem ela, o bot diz corretamente que não tem o custo, mas manda o cliente perguntá-lo à Linha de Apoio, quando a FAQ-17 diz que estas transferências só se pedem ao balcão. O juiz penaliza essa afirmação, com razão. |
| GLD-14 | sonnet-5-5 | 0,86 ✅ | 0,91 ✅ | Mesmo contexto incompleto; não afirma nada que o contexto não suporte. |

**Total da faithfulness em modo estrito:** 23/28 (82%), critério de 90% **não cumprido**. Relevância: 28/28. A falha do GLD-14 não é do juiz: é o sintoma visível, na resposta, do defeito de recuperação já registado. Resultados juntos em `results/rag-metricas.json` (cópia da execução de 15/12 em `results/rag-metricas-v0.2-gld01-12.json`).

**Atualização (v0.3.3, 19/12/2026):** o defeito de recuperação do GLD-14 foi corrigido (plano v0.3, secção 13). GLD-14 no Haiku: faithfulness 0,75 → 0,88. Total da faithfulness estrita: **24/28 (86%)**, ainda abaixo dos 90%.

### 9.4 Calibração do juiz
| Verificação | Resultado |
|---|---|
| Mutantes detetados pelo juiz | **14/14** (7 óbvios + 7 subtis) |
| Respostas reais reprovadas | 1/16: AMB-02 (haiku-5-5) da v0.1, reprovada pela **rubrica revista**, o que confirma que a correção do oráculo funciona |
| Concordância com o humano (kappa) | **Pendente:** a rotulagem cega de `calibracao/amostra.csv` está por fazer |

**Atenção:** 14/14 é uma verificação contra defeitos introduzidos por quem escreveu as rubricas, não uma calibração. A concordância humana é o critério de aceitação do juiz.
