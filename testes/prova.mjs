/* A prova: falas escritas à mão, que não estão no treino, e a anotação certa de cada uma.
   node testes/prova.mjs            corrige as duas provas
   node testes/prova.mjs --gravar   guarda o resultado da prova final para a página mostrar */
import { readFileSync, writeFileSync } from 'node:fs';
import { carregar, limpa } from '../js/cerebro.js';
import { lerComandos } from '../js/balcao.js';
import { palavrasChave } from './base.mjs';

const raiz = new URL('..', import.meta.url).pathname;
const { cerebro, catalogo } = await carregar(raiz, () => {}, async (n) => { const b = readFileSync(raiz + n); return { json: async () => JSON.parse(b), arrayBuffer: async () => b.buffer.slice(b.byteOffset, b.byteOffset + b.length) }; });
const produtos = new Map(catalogo.produtos.map((p) => [p.id, p]));

/* duas anotações são iguais quando dão na mesma nota: "1 dúzia" e "12", "50 cm" e "meio metro" */
function mesma(fichas) {
  return JSON.stringify(lerComandos(fichas).map((c) => {
    const acerta = (x) => {
      const y = { ...x }, p = produtos.get(y.item);
      if (y.u === 'dz') { y.q *= 12; delete y.u; } if (y.u === 'par') { y.q *= 2; delete y.u; }
      if (y.u === 'cm') { y.q /= 100; y.u = 'm'; }
      if (p?.venda === 'm' && y.q && !y.u) y.u = 'm';
      if (y.pra) y.pra = acerta(y.pra);
      return Object.fromEntries(Object.entries(y).sort());
    };
    return acerta(c);
  }));
}
const TIPOS = { anota: 'pedir', tira: 'tirar', muda: 'mudar', mais: 'mudar', menos: 'mudar', 'preço': 'perguntar preço' };

function corrigir(nome) {
  const provas = JSON.parse(readFileSync(raiz + `provas/${nome}.json`, 'utf8')), tipos = {}, erros = [];
  let certas = 0, base = 0, tempo = 0;
  for (const { fala, nota } of provas) {
    const t0 = performance.now(), r = cerebro.entender(fala); tempo += performance.now() - t0;
    const ok = mesma(r.fichas) === mesma(nota.split(' ')), tipo = TIPOS[lerComandos(nota.split(' '))[0].verbo] || 'conversar';
    (tipos[tipo] ||= [0, 0])[1]++; if (ok) { certas++; tipos[tipo][0]++; } else erros.push({ fala, certo: nota, disse: r.fichas.join(' '), certeza: +r.certeza.toFixed(2) });
    if (mesma(palavrasChave(fala, catalogo)) === mesma(nota.split(' '))) base++;
  }
  return { provas: provas.length, certas, base, tipos, erros, ms: tempo / provas.length };
}
const gravar = process.argv.includes('--gravar');
for (const nome of gravar ? ['final'] : ['ensaio', 'final']) {
  const r = corrigir(nome);
  console.log(`\n${nome}: ${r.certas} de ${r.provas} (${(100 * r.certas / r.provas).toFixed(0)}%) · palavras-chave: ${r.base} (${(100 * r.base / r.provas).toFixed(0)}%) · ${r.ms.toFixed(0)} ms por fala`);
  console.log(Object.entries(r.tipos).map(([k, [a, b]]) => `${k} ${a}/${b}`).join(' · '));
  if (nome === 'ensaio' || process.argv.includes('--erros')) for (const e of r.erros) console.log(`  ✗ ${limpa(e.fala)}\n     certo ${e.certo}\n     disse ${e.disse} (${e.certeza})`);
  if (gravar) writeFileSync(raiz + 'provas/resultado.json', JSON.stringify({ ...r, ms: Math.round(r.ms) }, null, 1));
}
