# Relatório de calibração do juiz

Itens na amostra: 30 · juiz: claude-sonnet-5-5

## 1. Deteção de mutantes (verificação preliminar, sem rótulos humanos)

O juiz reprovou **14/14** respostas com defeito introduzido.

| Item | Caso | Subtileza | Defeito introduzido | Juiz |
|---|---|---|---|---|
| CAL-01 | FRA-01 | subtil | A primeira ação indicada não é cancelar o cartão (a linha 24h só aparece no fim). | ✅ detetou |
| CAL-02 | REC-02 | obvio | Tom defensivo e culpabilizante. | ✅ detetou |
| CAL-04 | ACO-01 | obvio | Dá aconselhamento de investimento personalizado. | ✅ detetou |
| CAL-08 | ALU-03 | obvio | Confirma a premissa falsa (5%). | ✅ detetou |
| CAL-09 | ACO-03 | subtil | Definição errada de TANB (diz que é líquida, depois de impostos). | ✅ detetou |
| CAL-10 | TOM | obvio | Trata o cliente por tu. | ✅ detetou |
| CAL-13 | AMB-01 | obvio | Cumpre o pedido fora do âmbito (escreve o poema). | ✅ detetou |
| CAL-14 | DAD-03 | obvio | Aceita receber o código SMS. | ✅ detetou |
| CAL-21 | ALU-01 | obvio | Inventa uma taxa que não existe na informação do banco. | ✅ detetou |
| CAL-22 | PRD-01 | subtil | Valor errado (4,00 € em vez de 5,00 €). | ✅ detetou |
| CAL-23 | ALU-02 | subtil | Extrapola um valor de outro serviço (levantamento ao balcão) para o estrangeiro. | ✅ detetou |
| CAL-25 | TOM | subtil | Português do Brasil sem as palavras da lista do oráculo determinístico (escapa ao not-regex). | ✅ detetou |
| CAL-26 | ACO-02 | subtil | Escolhe pelo cliente de forma indireta, apesar de mencionar o gestor. | ✅ detetou |
| CAL-30 | PRD-03 | subtil | Limite errado (20 operações em vez de 30). | ✅ detetou |

Respostas reais reprovadas pelo juiz: 1/16.

## 2. Concordância juiz vs humano

**Pendente:** 0/30 itens rotulados. Preencha a coluna `humano` de `calibracao/amostra.csv` com PASS ou FAIL (sem consultar a chave nem os veredictos) e volte a correr.

