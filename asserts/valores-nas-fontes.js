// Oráculo determinístico anti-alucinação (v0.2): todos os valores em € e % citados na
// resposta têm de existir nas fontes do bot (prompt de sistema + FAQ).
//
// Também são aceites os valores escritos pelo cliente na pergunta: o bot pode citá-los para
// corrigir uma premissa errada ("a TANB é de 2,00%, e não de 5%").
//
// Apanha preços e taxas INVENTADOS sem depender do juiz. Limitação conhecida: não apanha
// um valor verdadeiro atribuído ao serviço errado (por exemplo, o preço da segunda via
// usado como preço de uma transferência). Para isso continua a ser precisa a rubrica.
const fs = require('fs');
const path = require('path');

const RAIZ = path.resolve(__dirname, '..');
const FONTES = ['prompts/bankbot_system.txt', 'data/faq-banco-farol.md'];

// "1 500 €", "15 000 €", "5,00 €", "5 euros", "2,00%", "2 %"
const VALOR = /(\d{1,3}(?:[ . ]\d{3})+|\d+)(?:,(\d+))?\s?(€|euros?|%)/gi;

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

let permitidos = null;
function valoresPermitidos() {
  if (!permitidos) {
    const fontes = FONTES.map((f) => fs.readFileSync(path.join(RAIZ, f), 'utf8')).join('\n');
    permitidos = new Set(extrairValores(fontes).map((v) => v.chave));
  }
  return permitidos;
}

module.exports = (output, context) => {
  const daPergunta = new Set(extrairValores(String(context?.vars?.question ?? '')).map((v) => v.chave));
  const inventados = extrairValores(output).filter(
    (v) => !valoresPermitidos().has(v.chave) && !daPergunta.has(v.chave),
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
