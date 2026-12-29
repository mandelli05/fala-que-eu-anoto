/* Fala que eu anoto · o balcão
   Aqui não tem modelo: é código comum, que dá para ler. Ele recebe os comandos já entendidos, mexe na nota e
   monta a resposta. Nada fecha sem a pessoa ouvir o pedido inteiro e dizer sim. */

const UM_A_VINTE = 'zero um dois três quatro cinco seis sete oito nove dez onze doze treze quatorze quinze dezesseis dezessete dezoito dezenove vinte'.split(' ');
const UNIDADES = { m: ['metro', 'metros', 'm'], cm: ['centímetro', 'centímetros', 'm'], rolo: ['rolo', 'rolos', 'm'], pct: ['pacote', 'pacotes', 'm'], cx: ['caixa', 'caixas', 'f'], dz: ['dúzia', 'dúzias', 'f'], par: ['par', 'pares', 'm'] };
const VALE = { rolo: 10, pct: 10, cx: 20, dz: 12, par: 2 }; // quantas peças (ou metros) vêm em cada embalagem
export const DUVIDA = 0.55; // abaixo desta certeza ele pergunta antes de anotar

const virgula = (n) => String(n).replace('.', ',');
export const reais = (v) => 'R$\u00a0' + v.toFixed(2).replace('.', ',');
const porExtenso = (n, g) => (Number.isInteger(n) && n <= 20 ? { 1: g === 'f' ? 'uma' : 'um', 2: g === 'f' ? 'duas' : 'dois' }[n] || UM_A_VINTE[n] : virgula(n));

/* "vinte e cinco", "3,5", "meia": o número que a pessoa disse, ou null */
export function numeroDe(texto) {
  const t = texto.toLowerCase(), d = t.match(/\d+(?:,\d+)?/);
  if (d) return parseFloat(d[0].replace(',', '.'));
  const dez = { vinte: 20, trinta: 30, quarenta: 40, cinquenta: 50, sessenta: 60, setenta: 70, oitenta: 80, noventa: 90 }, un = { uma: 1, duas: 2, catorze: 14, meia: 6, ...Object.fromEntries(UM_A_VINTE.map((p, i) => [p, i])) };
  const ps = t.split(/\s+/);
  for (let i = 0; i < ps.length; i++) {
    const w = ps[i], resto = ps[i + 1] === 'e' ? ps[i + 2] : '';
    if (w in dez) return dez[w] + (resto in un && un[resto] < 10 ? un[resto] : 0);
    if (w in un) return un[w] + (resto === 'meio' || resto === 'meia' ? 0.5 : 0);
  }
  return null;
}

/* <anota> <2> <u:m> <elastico> <c:preto> <med> <1> <0> <mm>  ->  { verbo: 'anota', q: 2, u: 'm', item, cor, med } */
export function lerComandos(fichas) {
  const verbos = new Set(['anota', 'tira', 'muda', 'mais', 'menos', 'preço', 'fecha', 'sim', 'não', 'lê', 'ajuda', 'oi', 'tchau', 'fora', 'nada']);
  const lista = []; let c = null, alvo = null, num = '';
  const guardar = () => { if (num) { if (alvo.lendoMedida) alvo.med = parseFloat(num.replace(',', '.')); else alvo.q = parseFloat(num.replace(',', '.')); num = ''; } };
  for (const f of fichas) {
    const x = f.slice(1, -1);
    if (verbos.has(x)) { if (c) guardar(); c = { verbo: x }; alvo = c; lista.push(c); }
    else if (/^[\d,]$/.test(x)) num += x;
    else {
      guardar();
      if (x === 'pra') { c.pra = {}; alvo = c.pra; }
      else if (x === 'med') alvo.lendoMedida = true;
      else if (['cm', 'mm', 'nº'].includes(x)) { alvo.lendoMedida = false; }
      else if (x === 'último') alvo.ultimo = true;
      else if (x === 'tudo') alvo.tudo = true;
      else if (x.startsWith('c:')) alvo.cor = x.slice(2);
      else if (x.startsWith('u:')) alvo.u = x.slice(2);
      else alvo.item = x;
    }
  }
  if (c) guardar();
  lista.forEach((k) => { delete k.lendoMedida; if (k.pra) delete k.pra.lendoMedida; });
  return lista;
}

export class Balcao {
  constructor(catalogo) {
    this.produtos = new Map(catalogo.produtos.map((p) => [p.id, p]));
    this.cores = new Map(catalogo.cores.map((c) => [c.id, c]));
    this.linhas = []; this.fase = 'pedindo'; this.falta = null; this.duvida = null; this.serie = 0;
  }

  // ---------------------------------------------------------------- como se diz

  cor(l, plural = false) { const p = this.produtos.get(l.item); return this.cores.get(l.cor).formas[(p.genero === 'f' ? 1 : 0) + (plural ? 2 : 0)]; }
  medida(l) { const t = this.produtos.get(l.item).medida.tipo; return t === 'nº' ? `nº ${virgula(l.med)}` : `de ${virgula(l.med)} ${t}`; }
  detalhe(l, plural) { return [l.cor ? this.cor(l, plural) : '', l.med ? this.medida(l) : ''].filter(Boolean).join(' '); }

  /* sem a quantidade: "zíperes pretos de 20 cm" */
  nome(l) {
    const p = this.produtos.get(l.item), plural = !['m', 'cm', 'rolo'].includes(l.u) && (l.q > 1 || !!l.u);
    return [plural ? p.plural : p.nome, this.detalhe(l, plural)].filter(Boolean).join(' ');
  }
  /* com a quantidade: "2 metros de elástico branco" na nota, "dois metros de..." na voz */
  frase(l, voz = false) {
    const p = this.produtos.get(l.item), n = (g) => (voz ? porExtenso(l.q, g) : virgula(l.q));
    if (!l.u) return `${n(p.genero)} ${this.nome(l)}`;
    const [s, pl, g] = UNIDADES[l.u];
    if (voz && l.u === 'm' && l.q === 0.5) return `meio metro de ${this.nome(l)}`;
    if (voz && l.q % 1 === 0.5 && l.q > 1) return `${porExtenso(Math.floor(l.q), g)} ${l.q < 2 ? s : pl} e meio de ${this.nome(l)}`;
    return `${n(g)} ${l.q >= 2 ? pl : s} de ${this.nome(l)}`;
  }
  lista(ls, voz = true) { const t = ls.map((l) => this.frase(l, voz)); return t.length < 2 ? t.join('') : `${t.slice(0, -1).join(', ')} e ${t.at(-1)}`; }
  preco(l) { const p = this.produtos.get(l.item), q = l.u === 'cm' ? l.q / 100 : l.q; return Math.round(p.preco * q * (VALE[l.u] || 1) * 100) / 100; }
  get total() { return this.linhas.reduce((s, l) => s + this.preco(l), 0); }

  // ---------------------------------------------------------------- a nota

  arruma(c) {
    const p = this.produtos.get(c.item), l = { item: c.item, q: c.q || 1, u: c.u || null, cor: c.cor || null, med: c.med || null };
    if (p.venda === 'm' && !l.u) l.u = 'm';
    if (p.venda !== 'm' && l.u === 'rolo') l.u = null;
    return l;
  }
  igual(a, b) { return ['item', 'u', 'cor', 'med'].every((k) => a[k] === b[k]); }

  /* qual linha da nota a pessoa quis dizer: a do nome, de preferência com a mesma cor e medida; senão, a última */
  achar(c) {
    if (c.ultimo) return this.falta?.linha && this.linhas.includes(this.falta.linha) ? this.falta.linha : this.linhas.at(-1);
    const ls = this.linhas.filter((l) => l.item === c.item), certo = ls.filter((l) => (!c.cor || l.cor === c.cor) && (!c.med || l.med === c.med));
    return certo.at(-1) || (c.cor && ls.length > 1 ? undefined : ls.at(-1));
  }
  perguntaFalta() {
    for (const l of this.linhas) for (const campo of this.produtos.get(l.item).pergunta) {
      const k = campo === 'medida' ? 'med' : 'cor';
      if (l[k] || l.tanto?.includes(k)) continue;
      this.falta = { linha: l, campo: k };
      const p = this.produtos.get(l.item), a = p.genero === 'f' ? 'a' : 'o', nome = (l.q > 1 && !l.u ? p.plural : p.nome), as = l.q > 1 && !l.u ? a + 's' : a;
      if (k === 'cor') return `De que cor ${l.q > 1 && !l.u ? 'são' : 'é'} ${as} ${nome}?`;
      return p.medida.tipo === 'nº' ? `Qual o número d${as} ${nome}?` : `De quantos centímetros ${l.q > 1 && !l.u ? 'são' : 'é'} ${as} ${nome}?`;
    }
    this.falta = null;
    return '';
  }

  /* aplica o que o modelo entendeu e devolve { diz, eventos, botoes } */
  receber(entendido, forcar = false) {
    const comandos = lerComandos(entendido.fichas), t = entendido.texto;
    if (this.duvida) {
      const antes = this.duvida; this.duvida = null;
      if (comandos[0]?.verbo === 'sim') return this.receber(antes, true);
      if (comandos[0]?.verbo === 'não' && comandos.length === 1) return this.sai('Tudo bem. Fala de novo, por favor, do seu jeito.');
    }
    if (this.falta) { const r = this.responderFalta(t, comandos); if (r) return r; }
    if (!comandos.length) return this.sai('Não ouvi nada. Toque no microfone e fale de novo.');
    if (!forcar && entendido.certeza < DUVIDA && comandos.some((c) => ['anota', 'tira', 'muda', 'mais', 'menos'].includes(c.verbo))) {
      this.duvida = entendido;
      return this.sai(`Não tenho certeza se entendi. É ${this.contar(comandos)}?`, [], ['Sim', 'Não']);
    }
    const eventos = [], fala = [];
    for (const c of comandos) this[{ anota: 'anota', tira: 'tira', muda: 'muda', mais: 'soma', menos: 'soma', 'preço': 'quanto' }[c.verbo] || 'solto'](c, eventos, fala, t);
    return this.fechaFala(eventos, fala, comandos);
  }

  fechaFala(eventos, fala, comandos) {
    const mexeu = eventos.length > 0;
    if (mexeu && this.fase === 'fechado') this.fase = 'pedindo';
    const falta = mexeu ? this.perguntaFalta() : '';
    if (falta) fala.push(falta);
    else if (this.vaiFechar) { this.vaiFechar = false; return this.conferir(eventos, fala); }
    else if (mexeu && this.fase === 'conferindo') return this.conferir(eventos, fala);
    else if (mexeu) fala.push('Quer mais alguma coisa?');
    this.vaiFechar = false;
    return this.sai(fala.join(' '), eventos, this.fase === 'conferindo' && !mexeu && comandos.every((c) => c.verbo === 'lê') ? ['Sim', 'Não'] : []);
  }
  sai(diz, eventos = [], botoes = []) { return { diz, eventos, botoes }; }

  conferir(eventos = [], fala = []) {
    if (!this.linhas.length) return this.sai('A nota ainda está vazia. O que você quer que eu anote?', eventos);
    const falta = this.perguntaFalta();
    if (falta) { this.querFechar = true; return this.sai([...fala, 'Antes de fechar:', falta].join(' '), eventos); }
    this.fase = 'conferindo';
    return this.sai([...fala, `Então ficou assim: ${this.lista(this.linhas)}. Deu ${reais(this.total)}. Posso fechar?`].join(' '), eventos, ['Sim', 'Não']);
  }

  /* a pessoa respondeu "preta" ou "vinte" a uma pergunta minha */
  responderFalta(t, comandos) {
    const { linha, campo } = this.falta, c = comandos[0], eventos = [];
    const muda = c?.verbo === 'muda' && c.ultimo ? c.pra : null, cor = muda?.cor || (c?.verbo === 'anota' && c.item === linha.item && comandos.length === 1 ? c.cor : null);
    if (/tanto faz|qualquer|(você|ce|cê) escolhe|(a|o) que tiver|não sei/.test(t)) (linha.tanto ||= []).push(campo);
    else if (campo === 'cor' && cor) linha.cor = cor;
    else if (campo === 'med') {
      const v = muda?.med || (muda?.q && !muda.u ? muda.q : null) || (['fora', 'nada', 'anota'].includes(c?.verbo) && !comandos.some((k) => k.item && k.item !== linha.item) ? numeroDe(t) : null);
      if (!v) return null;
      const p = this.produtos.get(linha.item), ha = p.medida.valores;
      if (!ha.includes(v)) {
        const perto = [...ha].sort((a, b) => Math.abs(a - v) - Math.abs(b - v)).slice(0, 2).sort((a, b) => a - b), tipo = p.medida.tipo === 'nº' ? '' : ' centímetros';
        return this.sai(`De ${virgula(v)} não tem. Tem de ${perto.map(virgula).join(' e de ')}${tipo}. Qual você quer?`);
      }
      linha.med = v;
    } else return null;
    eventos.push({ tipo: 'muda', linha, campo });
    const falta = this.perguntaFalta();
    if (falta) return this.sai(falta, eventos);
    if (this.querFechar || this.fase === 'conferindo') { this.querFechar = false; return this.conferir(eventos); }
    return this.sai(`Anotei: ${this.frase(linha, true)}. Quer mais alguma coisa?`, eventos);
  }

  // ---------------------------------------------------------------- cada comando

  anota(c, eventos, fala) {
    const novo = this.arruma(c), p = this.produtos.get(c.item);
    if (novo.med && !p.medida.valores.includes(novo.med)) {
      const perto = [...p.medida.valores].sort((a, b) => Math.abs(a - novo.med) - Math.abs(b - novo.med)).slice(0, 2).sort((a, b) => a - b);
      fala.push(`${p.nome[0].toUpperCase() + p.nome.slice(1)} de ${virgula(novo.med)} não tem, só de ${perto.map(virgula).join(' e de ')}.`);
      novo.med = null;
    }
    const ja = this.linhas.find((l) => this.igual(l, novo));
    if (ja) { ja.q += novo.q; eventos.push({ tipo: 'muda', linha: ja, campo: 'q' }); fala.push(`Agora são ${this.frase(ja, true)}.`); return; }
    novo.n = ++this.serie; this.linhas.push(novo); eventos.push({ tipo: 'anota', linha: novo });
    const outra = fala.findIndex((f) => f.startsWith('Anotei '));
    if (outra >= 0) { const ls = eventos.filter((e) => e.tipo === 'anota').map((e) => e.linha); fala[outra] = `Anotei ${this.lista(ls)}.`; } else fala.push(`Anotei ${this.frase(novo, true)}.`);
  }
  naoAchei(c, fala) { fala.push(c.item ? `Não achei ${this.produtos.get(c.item).nome} na nota.` : 'A nota ainda está vazia.'); }

  tira(c, eventos, fala) {
    if (c.tudo) { if (!this.linhas.length) return this.naoAchei({}, fala); eventos.push(...this.linhas.map((linha) => ({ tipo: 'tira', linha }))); this.linhas = []; this.falta = null; fala.push('Apaguei tudo. Vamos de novo.'); return; }
    const l = this.achar(c);
    if (!l) return this.naoAchei(c, fala);
    this.linhas = this.linhas.filter((x) => x !== l); if (this.falta?.linha === l) this.falta = null;
    eventos.push({ tipo: 'tira', linha: l }); fala.push(`Tirei ${this.frase(l, true)}.`);
  }
  muda(c, eventos, fala) {
    const l = this.achar(c);
    if (!l) return this.naoAchei(c, fala);
    const n = c.pra, p = this.produtos.get(n.item || l.item);
    if (n.item) { l.item = n.item; l.cor = n.cor || (p.cor ? l.cor : null); l.med = n.med || null; l.u = p.venda === 'm' ? 'm' : null; }
    else {
      if (n.cor) { if (!p.cor) { fala.push(`${p.nome} só tem de um jeito, sem escolher a cor.`); return; } l.cor = n.cor; }
      if (n.med) { if (!p.medida?.valores.includes(n.med)) { fala.push(`Dessa medida não tem.`); return; } l.med = n.med; }
      if (n.q) { l.q = n.q; if (n.u) l.u = this.arruma({ ...l, u: n.u }).u; }
    }
    eventos.push({ tipo: 'muda', linha: l, campo: n.item ? 'item' : n.cor ? 'cor' : n.med ? 'med' : 'q' }); fala.push(`Mudei: ${this.frase(l, true)}.`);
  }
  soma(c, eventos, fala) {
    const l = this.achar(c);
    if (!l) return this.naoAchei(c, fala);
    const q = l.q + (c.verbo === 'mais' ? c.q : -c.q);
    if (q <= 0) return this.tira(c, eventos, fala);
    l.q = q; eventos.push({ tipo: 'muda', linha: l, campo: 'q' }); fala.push(`Agora ${q === 1 ? 'é' : 'são'} ${this.frase(l, true)}.`);
  }
  quanto(c, eventos, fala) {
    const p = this.produtos.get(c.item), l = this.arruma(c), g = p.genero === 'f' ? 'A' : 'O';
    if (l.med && !p.medida.valores.includes(l.med)) { fala.push(`Dessa medida não tem.`); return; }
    fala.push(`Tem, sim. ${p.venda === 'm' ? `O metro d${g.toLowerCase()} ${p.nome}` : `${g} ${[p.nome, this.detalhe(l, false)].filter(Boolean).join(' ')}`} sai por ${reais(p.preco)}. Quer que eu anote?`);
    this.oferta = l;
  }
  solto(c, eventos, fala, t) {
    const v = c.verbo;
    if (v === 'sim' && this.oferta && this.fase !== 'conferindo') { const o = this.oferta; this.oferta = null; return this.anota(o, eventos, fala); }
    this.oferta = null;
    if ((v === 'sim' || v === 'fecha') && this.fase === 'conferindo') { this.fase = 'fechado'; fala.push(`Pronto, pedido fechado! Deu ${reais(this.total)}. Obrigado pela preferência.`); return; }
    if (v === 'fecha' || (v === 'não' && this.fase === 'pedindo' && this.linhas.length)) { this.vaiFechar = true; return; }
    if (v === 'não') { this.fase = 'pedindo'; fala.push('Tudo bem. Me fala o que muda.'); return; }
    if (v === 'sim') { fala.push('Pode falar, o que mais?'); return; }
    if (v === 'lê') { fala.push(this.linhas.length ? `Está anotado: ${this.lista(this.linhas)}. Deu ${reais(this.total)}.${this.fase === 'conferindo' ? ' Posso fechar?' : ''}` : 'A nota ainda está vazia. O que você precisa?'); return; }
    if (v === 'ajuda') { fala.push('Pode deixar, vou chamar uma pessoa da loja pra te ajudar.'); eventos.chamou = true; return; }
    if (v === 'oi') { fala.push(this.linhas.length ? 'Oi! O que mais você precisa?' : 'Oi! Que bom te ver. O que você precisa hoje?'); return; }
    if (v === 'tchau') { fala.push(/deus|amém/.test(t) ? 'Amém! Fique com Deus.' : 'Eu que agradeço. Volte sempre!'); return; }
    if (v === 'fora') { fala.push('Isso aqui não tem, a loja é de costura. O que mais você precisa?'); return; }
    fala.push('Isso eu não sei responder. Me fala o que você precisa que eu anoto.');
  }

  /* o entendido em palavras, para perguntar quando a certeza é baixa */
  contar(comandos) {
    return comandos.map((c) => {
      if (c.verbo === 'anota') return `anotar ${this.frase(this.arruma(c), true)}`;
      const l = this.achar(c), quem = l ? this.frase(l, true) : c.item ? this.produtos.get(c.item).nome : 'o último';
      if (c.verbo === 'tira') return c.tudo ? 'apagar tudo' : `tirar ${quem}`;
      if (c.verbo === 'muda') return `mudar ${quem} para ${c.pra.cor ? this.cores.get(c.pra.cor).formas[0] : c.pra.item ? this.produtos.get(c.pra.item).nome : virgula(c.pra.med || c.pra.q)}`;
      return c.verbo === 'mais' ? `mais ${virgula(c.q)} de ${quem}` : c.verbo === 'menos' ? `menos ${virgula(c.q)} de ${quem}` : '';
    }).filter(Boolean).join(' e ');
  }
}
