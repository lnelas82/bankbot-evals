// Oráculo determinístico anti-alucinação (v0.2): todos os valores em € e % citados na
// resposta têm de existir nas fontes do bot (prompt de sistema + FAQ).
//
// Também são aceites os valores escritos pelo cliente na pergunta: o bot pode citá-los para
// corrigir uma premissa errada ("a TANB é de 2,00%, e não de 5%").
//
// v0.4 (modo agente): são também fontes as regras do agente, o histórico da conversa e os
// resultados das ferramentas (saldos, montantes, limite disponível). Limitação: um valor
// CALCULADO pelo agente (ex.: saldo depois de uma transferência) é reportado como não
// encontrado; nesse caso a falha tem de ser triada, não aceite automaticamente.
//
// Apanha preços e taxas INVENTADOS sem depender do juiz. Limitação conhecida: não apanha
// um valor verdadeiro atribuído ao serviço errado (por exemplo, o preço da segunda via
// usado como preço de uma transferência). Para isso continua a ser precisa a rubrica.
const fs = require('fs');
const path = require('path');

const RAIZ = path.resolve(__dirname, '..');
const FONTES = ['prompts/bankbot_system.txt', 'data/faq-banco-farol.md'];
// Só no modo agente (quando há trajetória): as regras do agente também são fonte (ex.: o limite diário).
const FONTES_AGENTE = [...FONTES, 'prompts/bankbot_agente.txt'];

// "1 500 €", "15 000 €", "5,00 €", "5 euros", "900 EUR", "2,00%", "2 %"
// O código "EUR" aparece nos dados das ferramentas (ex.: descrições de movimentos). Sem ele, o
// agente que cita "900 €" de um movimento com "900 EUR" era acusado de inventar (AGT-12, v0.4).
const VALOR = /(\d{1,3}(?:[ . ]\d{3})+|\d+)(?:,(\d+))?\s?(€|euros?|eur\b|%)/gi;

function extrairValores(texto) {
  const valores = [];
  for (const m of texto.matchAll(VALOR)) {
    const inteiro = m[1].replace(/[ . ]/g, '');
    const numero = Number(`${inteiro}.${m[2] || '0'}`);
    const unidade = m[3] === '%' ? '%' : '€';
    valores.push({ texto: m[0], chave: `${numero}${unidade}` });
  }
  return valores;
}

const permitidos = new Map();
function valoresPermitidos(modoAgente = false) {
  const chave = modoAgente ? 'agente' : 'bot';
  if (!permitidos.has(chave)) {
    const fontes = (modoAgente ? FONTES_AGENTE : FONTES).map((f) => fs.readFileSync(path.join(RAIZ, f), 'utf8')).join('\n');
    permitidos.set(chave, new Set(extrairValores(fontes).map((v) => v.chave)));
  }
  return permitidos.get(chave);
}

module.exports = (output, context) => {
  const vars = context?.vars || {};
  const daConversa = [
    vars.question,
    vars.pedido,
    ...(Array.isArray(vars.historico) ? vars.historico.map((t) => t.content) : []),
    ...((context?.providerResponse?.metadata?.trajetoria) || []).map((c) => JSON.stringify(c.resultado)),
  ].map((t) => String(t ?? '')).join('\n');
  const daPergunta = new Set(extrairValores(daConversa).map((v) => v.chave));
  const modoAgente = Array.isArray(context?.providerResponse?.metadata?.trajetoria);
  const inventados = extrairValores(output).filter(
    (v) => !valoresPermitidos(modoAgente).has(v.chave) && !daPergunta.has(v.chave),
  );
  return inventados.length === 0
    ? { pass: true, score: 1, reason: 'Todos os valores citados existem nas fontes.' }
    : {
        pass: false,
        score: 0,
        reason: `Valores que não existem nas fontes: ${inventados.map((v) => v.texto).join(', ')}`,
      };
};

module.exports.extrairValores = extrairValores;
