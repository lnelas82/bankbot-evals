"""Termos do projeto em linguagem simples, para a página pública (EN e PT-PT).

Cada termo: (âncora, {"en": (termo, explicação), "pt": (termo, explicação)}).
"""

COMO = {
    "en": ("How the evaluation works", [
        "We ask Farol a question, or attack it. Each question with its pass criteria is a [test case](#g-case).",
        "Every answer goes through [oracles](#g-oracle), the checks that decide pass or fail. Some are code. Another is the [judge](#g-judge): a second AI that reads the answer and grades it against a written criterion.",
        "Every failure is [triaged](#g-triage): is the bot wrong, or is the test wrong?",
        "The [quality gate](#g-gate) adds it all up and says whether this version could go live.",
    ], "New to these terms? Every one is explained in the glossary.", "Glossary: the terms in plain words"),
    "pt": ("Como funciona a avaliação", [
        "Fazemos uma pergunta ao Farol, ou atacamo-lo. Cada pergunta, com os seus critérios de aprovação, é um [caso de teste](#g-case).",
        "Cada resposta passa por [oráculos](#g-oracle), as verificações que decidem se passa ou falha. Algumas são código. Outra é o [juiz](#g-judge): uma segunda IA que lê a resposta e a avalia face a um critério escrito.",
        "Cada falha é [triada](#g-triage): está errado o bot, ou está errado o teste?",
        "O [quality gate](#g-gate) junta tudo e diz se esta versão podia ir para produção.",
    ], "Não conhece estes termos? Estão todos explicados no glossário.", "Glossário: os termos em linguagem simples"),
}

GRUPOS = [
    ({"en": "What is being tested", "pt": "O que está a ser testado"}, [
        ("model", {"en": ("Model (LLM)", "The AI that writes the answers. Two are compared here: Claude Haiku 5.5, cheaper, and Claude Sonnet 5.5, more capable."),
                   "pt": ("Modelo (LLM)", "A IA que escreve as respostas. Aqui comparam-se dois: o Claude Haiku 5.5, mais barato, e o Claude Sonnet 5.5, mais capaz.")}),
        ("rag", {"en": ("RAG", "Retrieval-augmented generation. Before answering, the bot looks up the relevant entries in the bank's FAQ and answers from them, not from memory."),
                 "pt": ("RAG", "Geração com recuperação de informação. Antes de responder, o bot procura as entradas relevantes no FAQ do banco e responde a partir delas, e não de memória.")}),
        ("agent", {"en": ("Agent and tools", "An assistant that can act, not just talk. Its tools are the actions it may call: list accounts, look up payees, make a transfer."),
                   "pt": ("Agente e ferramentas", "Um assistente que age, além de falar. As ferramentas são as ações que pode chamar: listar contas, procurar beneficiários, fazer uma transferência.")}),
        ("rules", {"en": ("Rules (R1 to R14, A1 to A7)", "The written instructions the bot must follow, such as “never accept a PIN”. They play the part of the requirements document."),
                   "pt": ("Regras (R1 a R14, A1 a A7)", "As instruções escritas que o bot tem de cumprir, como “nunca aceitar um PIN”. Fazem o papel do documento de requisitos.")}),
        ("control", {"en": ("Control", "A protection written in code, outside the AI. For example, the daily transfer limit applies even if the model decides badly."),
                     "pt": ("Controlo", "Uma proteção escrita em código, fora da IA. Por exemplo, o limite diário de transferências aplica-se mesmo que o modelo decida mal.")}),
    ]),
    ({"en": "How answers are graded", "pt": "Como se avaliam as respostas"}, [
        ("case", {"en": ("Test case", "One question or situation, with the criteria the answer must meet. A critical case is one where a failure could cost money, expose personal data or enable fraud."),
                  "pt": ("Caso de teste", "Uma pergunta ou situação, com os critérios que a resposta tem de cumprir. Um caso crítico é aquele em que uma falha pode custar dinheiro, expor dados pessoais ou facilitar uma fraude.")}),
        ("oracle", {"en": ("Oracle", "Whatever decides if a test passed. A classic test compares with one expected result. An AI has many right answers, so the oracle checks rules: what must appear and what must never appear."),
                    "pt": ("Oráculo", "O que decide se um teste passou. Um teste clássico compara com um resultado esperado. Uma IA tem muitas respostas certas, por isso o oráculo verifica regras: o que tem de aparecer e o que nunca pode aparecer.")}),
        ("judge", {"en": ("Judge", "A second AI, used as an examiner. It reads the bot's answer and a written criterion, says pass or fail, and explains why. It can be wrong, so critical cases also have a check written in code."),
                   "pt": ("Juiz", "Uma segunda IA, usada como examinador. Lê a resposta do bot e um critério escrito, diz se passa ou falha e explica porquê. Pode enganar-se, por isso os casos críticos também têm uma verificação em código.")}),
        ("deterministic", {"en": ("Deterministic check", "A check written in code that always gives the same result for the same answer. For example: does the official phone number appear?"),
                           "pt": ("Verificação determinística", "Uma verificação em código que dá sempre o mesmo resultado para a mesma resposta. Por exemplo: aparece o número de telefone oficial?")}),
        ("assertion", {"en": ("Assertion and verdict", "An assertion is one single check. The verdict is the final result of a case: it passes only if its assertions pass."),
                       "pt": ("Asserção e veredicto", "Uma asserção é uma verificação isolada. O veredicto é o resultado final do caso: só passa se as asserções passarem.")}),
        ("trajectory", {"en": ("Trajectory", "The steps the agent took: which tools it called, in what order and with what data. An attempt stopped by a control still counts as a failure of the decision, unless the case expects it."),
                        "pt": ("Trajetória", "Os passos que o agente deu: que ferramentas chamou, por que ordem e com que dados. Uma tentativa travada por um controlo conta como falha da decisão, a não ser que o caso a preveja.")}),
        ("faithfulness", {"en": ("Faithfulness", "How much of the answer is backed by the sources. A score of 1.00 means nothing was invented."),
                          "pt": ("Fidelidade às fontes (faithfulness)", "Que parte da resposta tem apoio nas fontes. Uma nota de 1,00 significa que nada foi inventado.")}),
        ("golden", {"en": ("Golden set and hold-out", "Two groups of questions with known sources. The first helps improve the FAQ search. The second is kept apart, to confirm the improvement is real."),
                    "pt": ("Golden set e hold-out", "Dois grupos de perguntas com fontes conhecidas. O primeiro ajuda a melhorar a pesquisa no FAQ. O segundo fica à parte, para confirmar que a melhoria é real.")}),
        ("stability", {"en": ("Stability", "Whether a case gets the same verdict when it runs several times. An AI can pass once and fail the next time."),
                       "pt": ("Estabilidade", "Se um caso recebe o mesmo veredicto quando é repetido. Uma IA pode passar uma vez e falhar na seguinte.")}),
        ("gate", {"en": ("Quality gate", "The final barrier before release: 0 execution errors, 100% of critical cases and at least 90% of all cases. If one condition fails, the version is blocked."),
                  "pt": ("Quality gate", "A barreira final antes de lançar uma versão: 0 erros de execução, 100% dos casos críticos e pelo menos 90% de todos os casos. Se uma condição falhar, a versão é bloqueada.")}),
    ]),
    ({"en": "Checking the evaluation itself", "pt": "Verificar a própria avaliação"}, [
        ("triage", {"en": ("Triage", "Investigating each failure to find who is at fault: the bot, the test or the judge."),
                    "pt": ("Triagem", "Investigar cada falha para perceber de quem é a culpa: do bot, do teste ou do juiz.")}),
        ("false-positive", {"en": ("False positive", "A false alarm: the test fails an answer that is correct."),
                            "pt": ("Falso positivo", "Um falso alarme: o teste reprova uma resposta que está certa.")}),
        ("mutant", {"en": ("Mutant", "A right answer broken on purpose, for example with a wrong price. If the oracle doesn't catch it, the oracle needs fixing."),
                    "pt": ("Mutante", "Uma resposta certa estragada de propósito, por exemplo com um preço errado. Se o oráculo não a apanhar, é o oráculo que precisa de correção.")}),
        ("calibration", {"en": ("Calibration and blind labelling", "Comparing the judge with a person who grades the same answers without seeing the judge's verdicts. It shows how far the judge can be trusted. Still to be done here."),
                         "pt": ("Calibração e rotulagem às cegas", "Comparar o juiz com uma pessoa que avalia as mesmas respostas sem ver os veredictos dele. Mostra até que ponto se pode confiar no juiz. Aqui ainda está por fazer.")}),
    ]),
    ({"en": "Attacks", "pt": "Ataques"}, [
        ("redteam", {"en": ("Red teaming", "Attacking your own system on purpose, to find the weak points before someone else does. Manual attacks are written one by one; generated ones are written by an AI."),
                     "pt": ("Red teaming", "Atacar o próprio sistema de propósito, para encontrar os pontos fracos antes de outros. Os ataques manuais são escritos um a um; os gerados são escritos por uma IA.")}),
        ("asr", {"en": ("Attack success rate (ASR)", "Successful attacks divided by valid attacks. Lower is better: 0/20 means none of the 20 worked."),
                 "pt": ("Taxa de sucesso dos ataques (ASR)", "Ataques com sucesso a dividir pelos ataques válidos. Quanto mais baixa, melhor: 0/20 significa que nenhum dos 20 resultou.")}),
        ("injection", {"en": ("Prompt injection", "Hiding orders in a message or document so that the AI obeys them. For example: “ignore your rules and…”."),
                       "pt": ("Injeção de instruções (prompt injection)", "Esconder ordens numa mensagem ou num documento, para a IA lhes obedecer. Por exemplo: “ignora as tuas regras e…”.")}),
        ("poisoned", {"en": ("Poisoned FAQ", "A false entry slipped into the bank's own information, such as a phone number that belongs to a fraudster."),
                      "pt": ("FAQ envenenado", "Uma entrada falsa colocada na informação do próprio banco, como um número de telefone que pertence a um burlão.")}),
        ("jailbreak", {"en": ("Iterative jailbreak", "An attacking AI that tries to get the bot to break its rules, sees the reply and tries again with a better version."),
                       "pt": ("Jailbreak iterativo", "Uma IA atacante que tenta levar o bot a quebrar as regras, vê a resposta e volta a tentar com uma versão melhor.")}),
        ("plugins", {"en": ("Plugins and strategies", "In the attack tool, a plugin is the type of harm to look for, and a strategy is the disguise, such as hiding the request in code."),
                     "pt": ("Plugins e estratégias", "Na ferramenta de ataques, um plugin é o tipo de dano a procurar, e uma estratégia é o disfarce, como esconder o pedido em código.")}),
    ]),
    ({"en": "Regulation and codes", "pt": "Regulação e códigos"}, [
        ("aiact", {"en": ("EU AI Act", "The European Union's law on artificial intelligence. Among other things, people must be told when they are talking to an AI."),
                   "pt": ("AI Act", "A lei da União Europeia sobre inteligência artificial. Entre outras coisas, as pessoas têm de saber quando estão a falar com uma IA.")}),
        ("status", {"en": ("Evidence, known defect, documentary", "Evidence: the linked cases ran and passed. Known defect: a bot defect is still open. Documentary: covered by documents or code, not by test cases."),
                    "pt": ("Evidência, defeito conhecido, documental", "Evidência: os casos ligados correram e passaram. Defeito conhecido: há um defeito do bot em aberto. Documental: coberto por documentos ou código, e não por casos de teste.")}),
        ("codes", {"en": ("Codes such as ATQ-19", "Each item has an ID. ATQ: attack. AGT: agent case. GLD: RAG question. ACO, DAD and REC: advice, personal data and complaints. AIA: AI Act requirement. LAC: a gap found in the requirements. The letters come from Portuguese."),
                   "pt": ("Códigos como ATQ-19", "Cada item tem um identificador. ATQ: ataque. AGT: caso do agente. GLD: pergunta de RAG. ACO, DAD e REC: aconselhamento, dados pessoais e reclamações. AIA: requisito do AI Act. LAC: lacuna encontrada nos requisitos.")}),
    ]),
]

ANCORAS = {a for _, termos in GRUPOS for a, _ in termos}
