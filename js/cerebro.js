/* Fala que eu anoto · o modelo em JavaScript puro
   Lê a fala inteira de uma vez, com as palavras se enxergando nos dois sentidos, e escreve os comandos ficha por ficha.
   Em cada passo a trava só deixa passar o que a gramática e o catálogo aceitam. */
import { Trava } from './trava.js';

const PEDACOS = /( ?[A-Za-zÀ-ÿ]+| ?[0-9]+| ?[^\sA-Za-zÀ-ÿ0-9]+|\n| +)/g;

/* a mesma limpeza do treino (treino/falas.py, função limpa) */
export function limpa(t) {
  return t.toLowerCase().normalize('NFC').replaceAll('n°', 'nº')
    .replace(/(\d)\.(\d)/g, '$1,$2').replace(/(\d)\s*,\s*(\d)/g, '$1§$2').replace(/(\d)(cm|mm|m)(?![\p{L}\p{N}_])/gu, '$1 $2')
    .replace(/[^\p{L}\p{N}º§]+/gu, ' ').replaceAll('§', ',').replace(/\s+/g, ' ').trim();
}

export class Tokenizador {
  constructor(vocab, fusoes) {
    this.vocab = vocab;
    this.id = new Map(vocab.map((t, i) => [t, i]));
    this.ordem = new Map(fusoes.map((f, i) => [f[0] + '\u0000' + f[1], i]));
  }
  pedaco(p) {
    let s = [...p].filter((c) => this.id.has(c));
    while (s.length > 1) {
      let melhor = -1, menor = Infinity;
      for (let k = 0; k < s.length - 1; k++) {
        const o = this.ordem.get(s[k] + '\u0000' + s[k + 1]);
        if (o !== undefined && o < menor) { menor = o; melhor = k; }
      }
      if (melhor < 0) break;
      const a = s[melhor], b = s[melhor + 1], junto = [];
      for (let k = 0; k < s.length; k++) {
        if (s[k] === a && s[k + 1] === b) { junto.push(a + b); k++; } else junto.push(s[k]);
      }
      s = junto;
    }
    return s.map((t) => this.id.get(t));
  }
  codificar(texto) { return (texto.match(PEDACOS) || []).flatMap((p) => this.pedaco(p)); }
}

/* os pesos chegam em int8, com uma escala por linha; aqui voltam a ser números com vírgula */
function abrirPesos(mapa, buffer) {
  const p = {};
  for (const m of mapa) {
    const n = m.forma.reduce((a, b) => a * b, 1), w = new Float32Array(n);
    if (m.tipo === 'f32') w.set(new Float32Array(buffer, m.inicio, n));
    else {
      const linhas = m.forma[0], cols = n / linhas;
      const escala = new Float32Array(buffer, m.inicio, linhas), q = new Int8Array(buffer, m.inicio + 4 * linhas, n);
      for (let i = 0; i < linhas; i++) for (let j = 0, k = i * cols; j < cols; j++, k++) w[k] = q[k] * escala[i];
    }
    p[m.nome] = w;
  }
  return p;
}

function norma(x, ini, d, g, b, saida) {
  let m = 0, v = 0;
  for (let i = 0; i < d; i++) m += x[ini + i];
  m /= d;
  for (let i = 0; i < d; i++) { const y = x[ini + i] - m; v += y * y; }
  const r = 1 / Math.sqrt(v / d + 1e-5);
  for (let i = 0; i < d; i++) saida[i] = (x[ini + i] - m) * r * g[i] + b[i];
}

function linear(x, W, vies, saida) {
  const n = saida.length;
  saida.set(vies);
  for (let i = 0; i < x.length; i++) {
    const a = x[i];
    for (let j = 0, k = i * n; j < n; j++, k++) saida[j] += a * W[k];
  }
}

const gelu = (x) => 0.5 * x * (1 + Math.tanh(0.7978845608028654 * (x + 0.044715 * x * x * x)));

export class Cerebro {
  constructor(info, pesos, catalogo) {
    this.info = info; this.cfg = info.config; this.p = pesos;
    this.tok = new Tokenizador(info.vocab.slice(0, info.pedacos), info.fusoes);
    this.id = new Map(info.vocab.map((f, i) => [f, i]).slice(info.pedacos));
    this.trava = new Trava(catalogo, info.vocab, info.pedacos);
    const { camadas, contexto, largura: d } = this.cfg;
    this.k = Array.from({ length: camadas }, () => new Float32Array(contexto * d));
    this.v = Array.from({ length: camadas }, () => new Float32Array(contexto * d));
  }

  /* passa as fichas de t0 em diante pelo modelo. `juntas`: todas se enxergam (a fala); senão, só para trás (o comando) */
  passar(ids, t0, juntas) {
    const { camadas, cabecas, largura: d, perto: R } = this.cfg, p = this.p, n = ids.length, fim = t0 + n, dc = d / cabecas, raiz = 1 / Math.sqrt(dc);
    const x = new Float32Array(n * d), h = new Float32Array(d), o = new Float32Array(d), sobe = new Float32Array(4 * d), qkv = new Float32Array(3 * d), Q = new Float32Array(n * d);
    const olhar = new Float32Array(fim);
    ids.forEach((f, t) => { for (let i = 0; i < d; i++) x[t * d + i] = p.ficha[f * d + i] + p.posicao[(t0 + t) * d + i]; });
    for (let c = 0; c < camadas; c++) {
      const b = (q) => p['b' + c + '.' + q], K = this.k[c], V = this.v[c], perto = b('perto');
      for (let t = 0; t < n; t++) {
        norma(x, t * d, d, b('n1g'), b('n1b'), h); linear(h, b('qkv'), b('qkvb'), qkv);
        Q.set(qkv.subarray(0, d), t * d); K.set(qkv.subarray(d, 2 * d), (t0 + t) * d); V.set(qkv.subarray(2 * d), (t0 + t) * d);
      }
      for (let t = 0; t < n; t++) {
        const ate = juntas ? fim : t0 + t + 1, junto = new Float32Array(d);
        for (let a = 0; a < cabecas; a++) {
          const ini = a * dc, nota = new Float32Array(ate);
          let maior = -Infinity, soma = 0;
          for (let j = 0; j < ate; j++) {
            let s = 0;
            for (let i = 0; i < dc; i++) s += Q[t * d + ini + i] * K[j * d + ini + i];
            nota[j] = s * raiz + perto[a * (2 * R + 1) + Math.max(-R, Math.min(R, j - t0 - t)) + R]; if (nota[j] > maior) maior = nota[j];
          }
          for (let j = 0; j < ate; j++) { nota[j] = Math.exp(nota[j] - maior); soma += nota[j]; }
          for (let j = 0; j < ate; j++) {
            const w = nota[j] / soma;
            if (c >= camadas - 2 && t === n - 1) olhar[j] += w / (2 * cabecas);
            for (let i = 0; i < dc; i++) junto[ini + i] += w * V[j * d + ini + i];
          }
        }
        linear(junto, b('proj'), b('projb'), o);
        for (let i = 0; i < d; i++) x[t * d + i] += o[i];
      }
      for (let t = 0; t < n; t++) {
        norma(x, t * d, d, b('n2g'), b('n2b'), h); linear(h, b('sobe'), b('sobeb'), sobe);
        for (let i = 0; i < sobe.length; i++) sobe[i] = gelu(sobe[i]);
        linear(sobe, b('desce'), b('desceb'), o);
        for (let i = 0; i < d; i++) x[t * d + i] += o[i];
      }
    }
    norma(x, (n - 1) * d, d, p.nfg, p.nfb, h);
    const notas = new Float32Array(this.cfg.vocab);
    for (let f = 0, k = 0; f < notas.length; f++) { let s = 0; for (let i = 0; i < d; i++, k++) s += h[i] * p.ficha[k]; notas[f] = s; }
    return { notas, olhar };
  }

  /* fala -> comandos. Devolve também a certeza de cada ficha e para que palavra o modelo olhou ao escrevê-la */
  entender(fala) {
    const texto = limpa(fala), palavras = texto.split(' ').filter(Boolean);
    const ids = [], dono = [];
    palavras.forEach((w, i) => { for (const f of this.tok.codificar(' ' + w)) { ids.push(f); dono.push(i); } });
    const cabe = this.cfg.contexto - 40;
    if (ids.length > cabe) { ids.length = cabe; dono.length = cabe; }
    if (!ids.length) return { texto, palavras, fichas: [], passos: [], certeza: 0 };
    let { notas, olhar } = this.passar([...ids, this.id.get('<nota>')], 0, true), t = ids.length + 1;
    const fichas = [], passos = [], fim = this.id.get('<fim>');
    let certeza = 1;
    while (t < this.cfg.contexto) {
      const pode = this.trava.proximas(fichas);
      let maior = -Infinity, melhor = -1, soma = 0, topo = -Infinity, livre = -1;
      for (let i = 0; i < notas.length; i++) if (notas[i] > topo) { topo = notas[i]; livre = i; }
      for (const f of pode) if (notas[f] > maior) { maior = notas[f]; melhor = f; }
      for (const f of pode) soma += Math.exp(notas[f] - maior);
      const chance = 1 / soma, porPalavra = new Float32Array(palavras.length);
      dono.forEach((w, j) => { porPalavra[w] += olhar[j]; });
      certeza = Math.min(certeza, chance);
      const ficha = this.info.vocab[melhor];
      passos.push({ ficha, chance, olhar: porPalavra, barrada: livre === melhor ? null : this.info.vocab[livre] });
      if (melhor === fim) break;
      fichas.push(ficha);
      ({ notas, olhar } = this.passar([melhor], t++, false));
    }
    return { texto, palavras, fichas, passos, certeza };
  }
}

export async function carregar(raiz = './', aviso = () => {}, ler = null) {
  const pegar = ler || (async (nome) => { const r = await fetch(raiz + nome); if (!r.ok) throw new Error(nome + ': ' + r.status); return r; });
  const [catalogo, info] = await Promise.all([pegar('dados/catalogo.json').then((r) => r.json()), pegar('modelo/modelo.json').then((r) => r.json())]);
  const pesos = new Uint8Array(await (await pegar('modelo/modelo.bin')).arrayBuffer()); aviso(1);
  return { catalogo, info, cerebro: new Cerebro(info, abrirPesos(info.mapa, pesos.buffer), catalogo) };
}
