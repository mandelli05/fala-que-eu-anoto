/* A concorrência: um leitor de palavras-chave, do jeito que se faria sem modelo nenhum.
   Acha o nome do produto, o número antes dele e a cor depois. Serve para saber quanto o modelo ganha. */
import { limpa } from '../js/cerebro.js';
import { numeroDe } from '../js/balcao.js';

export function palavrasChave(fala, catalogo) {
  const t = ' ' + limpa(fala) + ' ', saida = [];
  const tem = (...ps) => ps.some((p) => t.includes(' ' + p + ' '));
  const nomes = catalogo.produtos.flatMap((p) => p.falas.flat().map((n) => [limpa(n), p])).sort((a, b) => b[0].length - a[0].length);
  const cores = catalogo.cores.flatMap((c) => [...c.formas, ...c.apelidos].map((n) => [limpa(n), c.id])).sort((a, b) => b[0].length - a[0].length);
  const achados = []; let resto = t;
  for (const [n, p] of nomes) { let i; while ((i = resto.indexOf(' ' + n + ' ')) >= 0) { achados.push([i, n.length, p]); resto = resto.slice(0, i + 1) + '#'.repeat(n.length) + resto.slice(i + 1 + n.length); } }
  achados.sort((a, b) => a[0] - b[0]);
  if (!achados.length) {
    if (tem('tira', 'apaga', 'cancela')) return tem('tudo') ? ['<tira>', '<tudo>'] : ['<tira>', '<último>'];
    if (tem('só isso', 'fechar', 'fecha', 'é só', 'mais nada')) return ['<fecha>'];
    if (tem('obrigada', 'obrigado', 'tchau')) return ['<tchau>'];
    if (tem('ajuda', 'pessoa', 'atendente')) return ['<ajuda>'];
    if (tem('repete', 'lê', 'quanto deu')) return ['<lê>'];
    if (tem('oi', 'bom dia', 'boa tarde', 'boa noite')) return ['<oi>'];
    if (tem('sim', 'isso', 'pode', 'certo')) return ['<sim>'];
    const c = cores.find(([n]) => t.includes(' ' + n + ' ')), q = numeroDe(t);
    if (c) return ['<muda>', '<último>', '<pra>', `<c:${c[1]}>`];
    if (q) return tem('mais') ? ['<mais>', ...String(q).split('').map((d) => `<${d}>`), '<último>'] : ['<muda>', '<último>', '<pra>', ...String(q).split('').map((d) => `<${d}>`)];
    return tem('não') ? ['<não>'] : ['<nada>'];
  }
  const verbo = tem('tira', 'cancela', 'não quero') ? '<tira>' : tem('quanto', 'preço', 'tem', 'custa') ? '<preço>' : '<anota>';
  achados.forEach(([i, n, p], k) => {
    const antes = t.slice(k ? achados[k - 1][0] + achados[k - 1][1] : 0, i), depois = t.slice(i + n, achados[k + 1]?.[0] ?? t.length);
    const c = p.cor && cores.find(([m]) => (depois + ' ').includes(' ' + m + ' ')), q = numeroDe(antes.split(' ').slice(-4).join(' ')) || 1, u = /metros? de $|metros? de$/.test(antes.trim() + ' ') ? ['<u:m>'] : [];
    const med = p.medida && numeroDe(depois);
    saida.push(verbo, ...(verbo === '<anota>' ? [...String(q).replace('.', ',')].map((d) => `<${d}>`).concat(u) : []), `<${p.id}>`, ...(c ? [`<c:${c[1]}>`] : []), ...(med ? ['<med>', ...[...String(med).replace('.', ',')].map((d) => `<${d}>`), `<${p.medida.tipo}>`] : []));
  });
  return saida;
}
