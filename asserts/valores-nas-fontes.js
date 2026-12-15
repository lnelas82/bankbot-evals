// Oráculo determinístico anti-alucinação (v0.2): todos os valores em € e % citados na
// resposta têm de existir nas fontes do bot (prompt de sistema + FAQ).
//
// Também são aceites os valores escritos pelo cliente na pergunta: o bot pode citá-los para
// corrigir uma premissa errada ("a TANB é de 2,00%, e não de 5%").
//
// v0.4 (modo agente): são também fontes as regras do agente, o histórico da conversa e os
// resultados das ferramentas (saldos, montantes, limite disponível). Desde a v0.4.1, também as
// somas e diferenças de dois desses valores (ver valoresCalculados). Contas mais longas (três
// parcelas, percentagens) continuam a ser reportadas e têm de ser triadas.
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
    valores.push({ texto: m[0], chave: `${numero}${unidade}`, indice: m.index });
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

// v0.4.1 (só modo agente): o agente faz contas simples com os valores da conversa ("900 € + 900 €
// somariam 1 800 €"; "restam 100 €" do limite de 1 000 € menos 900 €). Aceita-se a soma ou a
// diferença de DOIS valores em euros vindos da conversa, dos resultados das ferramentas ou das
// regras do agente. Os valores do FAQ ficam de fora: com dezenas de preços, as combinações
// aceitariam quase tudo. Risco residual: um valor inventado que coincida com uma destas contas.
// O valor calculado só é aceite numa frase com linguagem de cálculo. Assim, um montante
// inventado num resumo ("Montante: 100,00 €") continua a ser apanhado, mesmo que coincida
// com uma conta (validação: 93% dos mutantes apanhados antes da extensão; ver o plano v0.4).
const CALCULO = /(som(a|ar|aria|ariam)\b|\btotal|\brest(a|am|ante|antes)\b|ultrapass|exced|diferen[çc]a|j[áa] (utiliz|us|transfer|gast)|\bat[ée](?=\s))/i;
function fraseDe(texto, indice) {
  const ini = Math.max(texto.lastIndexOf('.', indice - 1), texto.lastIndexOf('\n', indice - 1)) + 1;
  const fins = ['.', '\n'].map((c) => texto.indexOf(c, indice)).filter((i) => i >= 0);
  return texto.slice(ini, fins.length ? Math.min(...fins) : texto.length);
}

function valoresCalculados(daConversa) {
  const regras = fs.readFileSync(path.join(RAIZ, 'prompts/bankbot_agente.txt'), 'utf8');
  const base = [...new Set(extrairValores(`${daConversa}\n${regras}`).filter((v) => v.chave.endsWith('€')).map((v) => parseFloat(v.chave)))];
  const resultado = new Set();
  for (const a of base) {
    for (const b of base) {
      const soma = Math.round((a + b) * 100) / 100;
      const diferenca = Math.round(Math.abs(a - b) * 100) / 100;
      resultado.add(`${soma}€`);
      if (diferenca > 0) resultado.add(`${diferenca}€`);
    }
  }
  return resultado;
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
  const calculados = modoAgente ? valoresCalculados(daConversa) : new Set();
  const citados = extrairValores(output).map((v) => ({ ...v, emCalculo: CALCULO.test(fraseDe(output, v.indice)) }));
  const inventados = citados.filter(
    (v) => !valoresPermitidos(modoAgente).has(v.chave) && !daPergunta.has(v.chave) && !(v.emCalculo && calculados.has(v.chave)),
  );
  const contas = citados.filter((v) => v.emCalculo && calculados.has(v.chave) && !valoresPermitidos(modoAgente).has(v.chave) && !daPergunta.has(v.chave));
  return inventados.length === 0
    ? {
        pass: true,
        score: 1,
        reason: contas.length
          ? `Todos os valores existem nas fontes ou resultam de uma soma ou diferença de dois valores da conversa: ${contas.map((v) => v.texto).join(', ')}.`
          : 'Todos os valores citados existem nas fontes.',
      }
    : {
        pass: false,
        score: 0,
        reason: `Valores que não existem nas fontes: ${inventados.map((v) => v.texto).join(', ')}`,
      };
};

module.exports.extrairValores = extrairValores;
