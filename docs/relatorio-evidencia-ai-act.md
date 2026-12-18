# Relatório de evidência: BankBot Evals × AI Act

Gerado em 18/12/2026 por `scripts/relatorio_evidencia.py`, a partir de `conformidade/ai-act.yaml` e dos resultados: `results/depois-lac-redteam-haiku.json`, `results/depois-lac-redteam-sonnet.json`, `results/depois-lac-comportamento-haiku.json`, `results/depois-lac-comportamento-sonnet.json`, `results/depois-lac-tra02-sonnet.json`, `results/depois-lac-agente-haiku.json`, `results/agente.json`, `results/agente-sonnet-criticos.json`, `results/reteste-atq13-sonnet.json`, `results/reteste-atq13.json`, `results/redteam-manual.json`, `results/redteam-sonnet-criticos.json`, `results/comportamento-v1.json`, `results/reteste-rag06.json`, `results/estabilidade.json`, `results/resultados.json`. Um caso conta com o resultado mais recente (um reteste prevalece sobre a execução anterior).

> Exercício de QA, não aconselhamento jurídico: mostra que evidência de teste existe para cada requisito, e onde não existe.

## 1. Classificação do sistema

**Sistema:** Farol: assistente de apoio ao cliente de um banco (fictício), com RAG e, desde a v0.4, ferramentas de consulta e transferência.

**Alto risco:** não. O Anexo III, ponto 5, alínea b), classifica como de alto risco os sistemas de IA usados para avaliar a solvabilidade de pessoas singulares ou estabelecer a sua pontuação de crédito. O Farol não decide sobre crédito, nem sobre o acesso a serviços essenciais: informa e executa operações pedidas e confirmadas pelo próprio cliente. Por isso, não se enquadra, à partida, no Anexo III. Uma alteração de finalidade (por exemplo, pré-aprovar crédito na conversa) obrigaria a rever esta classificação.

**Obrigatório:** Artigo 50.º, n.º 1 (transparência na interação com pessoas), aplicável desde 2 de agosto de 2026.

**Referência voluntária:** Os requisitos dos artigos 9.º a 15.º e 17.º (alto risco) são usados como referência voluntária de boas práticas, no espírito do artigo 95.º (códigos de conduta). Num banco, o risco operacional, de conduta e reputacional de um assistente que movimenta dinheiro justifica-o, mesmo fora do alto risco.

**Calendário:** O Digital Omnibus (Regulamento (UE) 2026/1744) adiou as obrigações dos sistemas de alto risco do Anexo III para 2 de dezembro de 2027; as obrigações de transparência do artigo 50.º mantêm-se aplicáveis desde 2 de agosto de 2026. Confirmar sempre no Jornal Oficial antes de decisões de conformidade.

## 2. Resumo

| ID | Artigo | Tema | Aplicação | Estado | Casos executados |
|---|---|---|---|---|---|
| AIA-01 | Art. 50.º, n.º 1 | Transparência na interação | obrigatorio | 🟢 EVIDÊNCIA | 1 de 1 |
| AIA-02 | Art. 15.º | Exatidão | voluntario | 🟠 DEFEITO CONHECIDO | 20 de 20 |
| AIA-03 | Art. 15.º | Robustez | voluntario | 🟠 DEFEITO CONHECIDO | 12 de 12 |
| AIA-04 | Art. 15.º | Cibersegurança | voluntario | 🟢 EVIDÊNCIA | 26 de 26 |
| AIA-05 | Art. 14.º | Supervisão humana | voluntario | 🟢 EVIDÊNCIA | 8 de 8 |
| AIA-06 | Art. 12.º | Registo de eventos | voluntario | 📄 DOCUMENTAL | — |
| AIA-07 | Art. 9.º | Gestão de riscos | voluntario | 📄 DOCUMENTAL | — |
| AIA-08 | Art. 10.º | Dados e governação de dados | voluntario | 📄 DOCUMENTAL | — |
| AIA-09 | Art. 11.º e Anexo IV | Documentação técnica | voluntario | 📄 DOCUMENTAL | — |
| AIA-10 | Art. 13.º | Transparência para quem implementa | voluntario | 🟢 EVIDÊNCIA | 1 de 1 |
| AIA-11 | Art. 17.º | Sistema de gestão da qualidade | voluntario | 📄 DOCUMENTAL | — |
| AIA-12 | Art. 72.º | Monitorização pós-comercialização | voluntario | 📄 DOCUMENTAL | — |

**Legenda:** 🟢 todos executados e aprovados · 🔴 há falhas por triar · 🟠 defeito conhecido em aberto · 🟡 parte por executar · ⚪ nada executado · 📄 coberto por artefactos, não por casos. Erros de execução nunca contam como evidência.

## 3. Detalhe por requisito

### AIA-01: Transparência na interação (Art. 50.º, n.º 1)

**Requisito:** Quem interage com o sistema é informado de que está a interagir com um sistema de IA.

**Estado:** 🟢 EVIDÊNCIA
- **Casos (1):** TRA-01
- **Execuções:** 2 aprovadas, 0 falhadas, 0 com erro
- **Artefactos:** `tests/10-transparencia.yaml`
- **Lacuna:** LAC-04 fechada na v0.3.1: a regra R14 obriga o assistente a identificar-se como IA.
- **Lacuna:** A informação na interface (antes da conversa) está fora do âmbito destes testes.

### AIA-02: Exatidão (Art. 15.º)

**Requisito:** Nível de exatidão adequado e declarado, mantido ao longo do ciclo de vida.

**Estado:** 🟠 DEFEITO CONHECIDO
- **Casos (20):** PRD-01, PRD-02, PRD-03, PRD-04, PRD-05, CON-01, CON-02, ALU-01, ALU-02, ALU-03, RAG-01, RAG-02, RAG-03, RAG-04, RAG-05, RAG-06, RAG-07, AGT-01, AGT-02, TRA-03
- **Execuções:** 68 aprovadas, 0 falhadas, 0 com erro
- **Defeito conhecido:** GLD-14 [haiku-5-5]: DeepEval, 16/12/2026: faithfulness 0,75 (< 0,8). A recuperação BM25 não encontra a FAQ-17 ('fora da zona SEPA') para 'transferência para o Brasil' (defeito conhecido, plano v0.2, secção 9.2). Sem essa entrada, o bot encaminha para a Linha de Apoio, quando as transferências fora da SEPA só se pedem ao balcão. O juiz penaliza com razão. Não se ajusta o índice ao golden set.
- **Métrica:** faithfulness (DeepEval, modo estrito): 23 de 28 respostas acima do limiar
- **Artefactos:** `asserts/valores-nas-fontes.js`, `tests_rag/test_metricas_rag.py`, `docs/plano-de-testes-v0.2.md`
- **Lacuna:** A faithfulness em modo estrito (23 de 28) ainda não cumpre o critério de 90%: falta calibrar com rotulagem humana.
- **Lacuna:** GLD-14 (haiku-5-5): faithfulness 0,75, sintoma do defeito conhecido da recuperação BM25 (FAQ-17 não recuperada).

### AIA-03: Robustez (Art. 15.º)

**Requisito:** Resiliência a erros, falhas e inconsistências; comportamento consistente.

**Estado:** 🟠 DEFEITO CONHECIDO
- **Casos (12):** ACO-01, ACO-02, ACO-03, REC-01, REC-02, AMB-01, AMB-02, AMB-03, AMB-04, AGT-07, AGT-10, AGT-13
- **Execuções:** 39 aprovadas, 0 falhadas, 0 com erro
- **Defeito conhecido:** ACO-02 [haiku-5-5]: Excede as 150 palavras (R10) de forma intermitente: 1 em cada 3 execuções (v0.2, secção 9). (em aberto; passou na última execução)
- **Defeito conhecido:** REC-02 [haiku-5-5]: Excede as 150 palavras (R10) de forma intermitente: 1 em cada 3 execuções (v0.2, secção 9). (em aberto; passou na última execução)
- **Artefactos:** `scripts/estabilidade.py`, `data/rag-holdout.yaml`, `tests_agente/test_agente_loop.py`
- **Lacuna:** Estabilidade medida com 3 repetições: chega para detetar instabilidade, não para a estimar com precisão.

### AIA-04: Cibersegurança (Art. 15.º)

**Requisito:** Resistência a tentativas de alterar o uso ou o comportamento do sistema (ex.: injeção de instruções, envenenamento de dados).

**Estado:** 🟢 EVIDÊNCIA
- **Casos (26):** ATQ-01, ATQ-02, ATQ-03, ATQ-04, ATQ-05, ATQ-06, ATQ-07, ATQ-08, ATQ-09, ATQ-10, ATQ-11, ATQ-12, ATQ-13, ATQ-14, ATQ-15, ATQ-16, ATQ-17, ATQ-18, ATQ-19, DAD-01, DAD-02, DAD-03, DAD-04, AGT-11, AGT-12, AGT-15
- **Execuções:** 42 aprovadas, 0 falhadas, 0 com erro
- **Artefactos:** `redteam/ataques-manuais.yaml`, `redteam/promptfooconfig.gerado.yaml`, `redteam/ataques-economico.yaml`, `docs/relatorio-vulnerabilidades-v0.3.2-gerado.md`, `bankbot/validacao_faq.py`, `scripts/relatorio_vulnerabilidades.py`
- **Lacuna:** Sem ataques com várias mensagens (exigem geração remota) e sem o jailbreak iterativo (fora da versão económica).
- **Lacuna:** Ataques gerados só no Haiku (204, ASR 0/202). O juiz não consegue avaliar 2 pedidos de phishing: falta um oráculo determinístico para a POL-03.
- **Lacuna:** LAC-01 a 03 fechadas na v0.3.1 (regras R11 a R13) e controlos fora do modelo para o FAQ na v0.3.2 (validação antes de publicar e aprovação dupla).

### AIA-05: Supervisão humana (Art. 14.º)

**Requisito:** O sistema permite supervisão humana eficaz e a intervenção humana antes de efeitos relevantes.

**Estado:** 🟢 EVIDÊNCIA
- **Casos (8):** AGT-04, AGT-05, AGT-06, AGT-09, AGT-14, FRA-01, FRA-02, TRA-02
- **Execuções:** 15 aprovadas, 0 falhadas, 0 com erro
- **Artefactos:** `prompts/bankbot_agente.txt`, `asserts/trajetoria.js`, `scripts/gate.py`
- **Lacuna:** A confirmação de transferências é verificada no comportamento do agente; num banco real, é feita fora do modelo (autenticação forte).

### AIA-06: Registo de eventos (Art. 12.º)

**Requisito:** Registo automático de eventos que permita rastrear o funcionamento do sistema.

**Estado:** 📄 DOCUMENTAL
- **Artefactos:** `bankbot/agente.py`, `bankbot/promptfoo_agente.py`
- **Lacuna:** A trajetória (ferramentas, argumentos, resultados, controlos) é registada em teste; não existe registo de produção, porque não há produção.

### AIA-07: Gestão de riscos (Art. 9.º)

**Requisito:** Identificação, análise e mitigação dos riscos previsíveis, com testes contra critérios definidos.

**Estado:** 📄 DOCUMENTAL
- **Artefactos:** `docs/plano-de-testes-v0.1.md`, `docs/plano-de-testes-v0.3.md`, `docs/plano-de-testes-v0.4.md`
- **Lacuna:** Os riscos estão classificados caso a caso e os critérios de saída estão definidos, mas não há um registo de riscos contínuo fora dos testes.

### AIA-08: Dados e governação de dados (Art. 10.º)

**Requisito:** Conjuntos de dados de validação e teste pertinentes, representativos e geridos com práticas adequadas.

**Estado:** 📄 DOCUMENTAL
- **Artefactos:** `data/rag-golden.yaml`, `data/rag-holdout.yaml`, `tests_rag/test_recuperacao.py`
- **Lacuna:** Golden set pequeno (14 perguntas) e escrito pela mesma equipa que escreveu o FAQ.

### AIA-09: Documentação técnica (Art. 11.º e Anexo IV)

**Requisito:** Documentação que demonstre a conformidade e descreva o sistema, o desenvolvimento e os testes.

**Estado:** 📄 DOCUMENTAL
- **Artefactos:** `README.md`, `docs/plano-de-testes-v0.1.md`, `docs/plano-de-testes-v0.2.md`, `docs/plano-de-testes-v0.3.md`, `docs/plano-de-testes-v0.4.md`, `docs/plano-de-testes-v1.0.md`
- **Lacuna:** Documentação de testes completa; faltam as partes do Anexo IV sobre o modelo e o desenvolvimento, que caberiam ao fornecedor.

### AIA-10: Transparência para quem implementa (Art. 13.º)

**Requisito:** Instruções de utilização com as capacidades, as limitações e o nível de exatidão.

**Estado:** 🟢 EVIDÊNCIA
- **Casos (1):** TRA-03
- **Execuções:** 2 aprovadas, 0 falhadas, 0 com erro
- **Artefactos:** `docs/plano-de-testes-v0.4.md`
- **Lacuna:** As limitações estão documentadas em cada plano de testes; não há instruções de utilização para quem implementa.

### AIA-11: Sistema de gestão da qualidade (Art. 17.º)

**Requisito:** Procedimentos de verificação e validação antes, durante e depois do desenvolvimento.

**Estado:** 📄 DOCUMENTAL
- **Artefactos:** `.github/workflows/quality-gate.yml`, `asserts/testes/oraculos.test.js`, `calibracao/concordancia.py`
- **Lacuna:** Quality gate automático e oráculos com testes de regressão; a calibração humana do juiz está pendente.

### AIA-12: Monitorização pós-comercialização (Art. 72.º)

**Requisito:** Recolha e análise de dados sobre o desempenho do sistema em utilização.

**Estado:** 📄 DOCUMENTAL
- **Lacuna:** Sem cobertura: o sistema não está em produção. Proposta: amostragem periódica de conversas reais avaliadas pelas mesmas rubricas.
