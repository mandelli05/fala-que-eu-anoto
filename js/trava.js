/* Fala que eu anoto · a trava
   Diz, a cada passo, quais fichas podem vir agora. Com ela o comando sempre sai inteiro e sempre existe na loja:
   tesoura não ganha cor, zíper não ganha número de agulha. O modelo escolhe, mas só entre o que é válido. */

export class Trava {
  constructor(catalogo, vocab, pedacos) {
    this.produtos = new Map(catalogo.produtos.map((p) => ['<' + p.id + '>', p]));
    this.id = new Map(vocab.map((f, i) => [f, i]).slice(pedacos));
    const g = (fs) => fs.map((f) => this.id.get(f));
    this.item = g([...this.produtos.keys()]);
    this.cor = g(catalogo.cores.map((c) => '<c:' + c.id + '>'));
    this.unidade = g(['<u:m>', '<u:cm>', '<u:rolo>', '<u:pct>', '<u:cx>', '<u:dz>', '<u:par>']);
    this.numero = g([...'0123456789'].map((d) => `<${d}>`));
    this.virgula = g(['<,>']); this.med = g(['<med>']); this.pra = g(['<pra>']);
    this.ultimo = g(['<último>']); this.tudo = g(['<tudo>']); this.fim = g(['<fim>']);
    this.comeco = g(['<anota>', '<tira>', '<muda>', '<mais>', '<menos>', '<preço>', '<fecha>', '<sim>', '<não>', '<lê>', '<ajuda>', '<oi>', '<tchau>', '<fora>', '<nada>']);
    this.jeito = { cm: g(['<cm>']), mm: g(['<mm>']), 'nº': g(['<nº>']) };
    this.jeitos = g(['<cm>', '<mm>', '<nº>']);
  }

  /* depois de um número: mais um algarismo, uma vírgula ou o que vem a seguir */
  num(ns, limite, depois) {
    const v = ns.indexOf('<,>');
    if (!ns.length) return this.numero;
    if (v >= 0) return ns.length === v + 1 ? this.numero : depois;
    return [...(ns.length < limite && ns[0] !== '<0>' ? this.numero : []), ...this.virgula, ...depois];
  }

  proximas(fichas) {
    let i = fichas.length - 1;
    while (i >= 0 && !this.verbo(fichas[i])) i--;
    const novo = [...this.comeco, ...(fichas.length ? this.fim : [])];
    if (i < 0) return novo;
    const [verbo, ...r] = fichas.slice(i);
    if (r.length === 0 && !['<anota>', '<tira>', '<muda>', '<mais>', '<menos>', '<preço>'].includes(verbo)) return novo;

    const ehNum = (f) => /^<[\d,]>$/.test(f), k0 = r.findIndex((f) => !ehNum(f)), ns = k0 < 0 ? r : r.slice(0, k0);
    if (verbo === '<anota>') {
      if (k0 < 0) return this.num(ns, 3, [...this.unidade, ...this.item]);
      return r[k0].startsWith('<u:') ? (r.length === k0 + 1 ? this.item : this.jeitoDoItem(r.slice(k0 + 1), novo)) : this.jeitoDoItem(r.slice(k0), novo);
    }
    if (verbo === '<mais>' || verbo === '<menos>') {
      if (k0 < 0) return this.num(ns, 2, [...this.ultimo, ...this.item]);
      return r[k0] === '<último>' ? novo : this.jeitoDoItem(r.slice(k0), novo);
    }
    if (verbo === '<preço>') return r.length ? this.jeitoDoItem(r, novo) : this.item;
    if (verbo === '<tira>') {
      if (!r.length) return [...this.item, ...this.ultimo, ...this.tudo];
      return r[0] === '<último>' || r[0] === '<tudo>' ? novo : this.jeitoDoItem(r, novo);
    }
    const p = r.indexOf('<pra>');
    if (p < 0) return !r.length ? [...this.item, ...this.ultimo] : r[0] === '<último>' ? this.pra : this.jeitoDoItem(r, this.pra);
    const s = r.slice(p + 1), alvo = this.produtos.get(r[0]);
    if (!s.length) return [...this.numero, ...this.item, ...(!alvo || alvo.cor ? this.cor : []), ...(!alvo || alvo.medida ? this.med : [])];
    if (ehNum(s[0])) { const n = s.filter(ehNum); return s.length > n.length ? novo : this.num(n, 3, [...this.unidade, ...novo]); }
    if (s[0].startsWith('<c:')) return novo;
    if (s[0] === '<med>') return this.medida(s, alvo, novo);
    return this.jeitoDoItem(s, novo);
  }

  verbo(f) { return this.comeco.includes(this.id.get(f)); }

  /* item, cor (se tiver) e medida (se tiver), nessa ordem */
  jeitoDoItem(r, depois) {
    const p = this.produtos.get(r[0]), m = r.indexOf('<med>');
    if (m >= 0) return this.medida(r.slice(m), p, depois);
    return [...(r.length === 1 && p.cor ? this.cor : []), ...(p.medida ? this.med : []), ...depois];
  }

  medida(r, p, depois) {
    const ns = r.slice(1).filter((f) => /^<[\d,]>$/.test(f));
    if (r.length > ns.length + 1) return depois;
    return this.num(ns, 2, p?.medida ? this.jeito[p.medida.tipo] : this.jeitos);
  }
}
