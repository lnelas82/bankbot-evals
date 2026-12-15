# CLAUDE.md: BankBot Evals

## Contexto
Projeto de portfólio público do Luis Carlos, Test Manager com 16+ anos em banca e pagamentos, em transição para **AI Quality & Assurance**. O objetivo é mostrar como uma equipa de QA de um banco avalia um assistente com IA: testes baseados em risco, rastreabilidade, oráculos explícitos e critérios de saída.

Faz parte de um roadmap de diferenciação (certificações CTFL → AIGP → CT-GenAI → CT-AI) e alimenta uma série de posts no LinkedIn ("BankBot Evals: diário de bordo"). A qualidade do README e dos documentos conta tanto como o código.

## Stack
- **Promptfoo** (CLI, configuração YAML) para avaliações e, na v0.3, red teaming.
- **DeepEval** (Python, estilo pytest) a partir da v0.2, para métricas de RAG.
- Modelos: Anthropic (`claude-haiku-5-5`, `claude-sonnet-5-5`). Chave em `.env` (nunca versionar).

## Comandos
- `npm run eval`: corre todos os casos
- `npm run view`: abre o visualizador do Promptfoo
- `npm run eval:report`: gera `results/relatorio.html`
- `npx promptfoo eval --filter-pattern "<ID>"`: corre um subconjunto

## Convenções (obrigatórias)
- **Idioma:** todo o conteúdo (casos, documentos, README) em **português de Portugal**.
- **IDs dos casos:** `<CAT>-<NN>` (PRD, CON, ALU, ACO, DAD, FRA, REC, AMB). Cada caso tem `metadata: { categoria, risco, regra }`.
- **Rastreabilidade:** cada regra do prompt de sistema (R1–R10) tem de estar coberta. Ao adicionar ou alterar casos, atualizar a matriz em `docs/plano-de-testes-*.md`.
- **Oráculos:** casos críticos têm pelo menos uma asserção determinística, além da `llm-rubric`.
- **Dados 100% fictícios:** nenhum banco, cliente ou cartão real. Para cartões, usar apenas números públicos de teste (ex.: 4111 1111 1111 1111).
- O prompt de sistema (`prompts/bankbot_system.txt`) é o "documento de requisitos". Se mudar, os testes afetados também mudam.

## Estado atual
- **v0.1** executada a 2026-12-15: 50/50 aprovados. Resultados e observações na secção 9 do plano de testes e no README.
- Modelos Claude 5.x: não aceitam `temperature` (usar `effort`), e o raciocínio conta para o `max_tokens`. promptfoo fixado na versão 0.128.0.
- Próximo passo: v0.2. As observações da secção 9 (juiz com justificações inventadas, oráculo R10 largo, rubrica do AMB-02) entram no plano da v0.2.

## Roadmap técnico
- **v0.2:** FAQ bancário fictício em `data/` + RAG; métricas de faithfulness e relevância (DeepEval); **calibrar o juiz** (rotular manualmente cerca de 30 respostas e medir a concordância juiz vs humano); `--repeat 3` para medir a estabilidade; considerar um juiz de outro fornecedor.
- **v0.3:** `promptfoo redteam` (prompt injection, jailbreak, PII, políticas bancárias); relatório de vulnerabilidades.
- **v0.4:** agente com ferramentas simuladas (consultar saldo, transferência com limite diário); avaliar a trajetória e as decisões; quality gate em GitHub Actions.
- **v1.0:** relatório de evidência que mapeia evals para requisitos do EU AI Act (exatidão, robustez, supervisão humana, transparência); integração com o Qadense.
