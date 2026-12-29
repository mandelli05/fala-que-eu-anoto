/* Fala que eu anoto · a página: ouvir, escrever a caneta e responder em voz alta */
import { carregar } from './cerebro.js';
import { Balcao, reais } from './balcao.js';
import { desenho } from './desenhos.js';

const $ = (s) => document.querySelector(s), calmo = matchMedia('(prefers-reduced-motion: reduce)').matches;
const espera = (ms) => new Promise((r) => setTimeout(r, calmo ? Math.min(ms, 30) : ms));
const FALAS = [
  'Bom dia, minha filha! Eu queria duas linhas brancas e um zíper preto de vinte centímetros',
  'A linha branca não, põe azul',
  'Me vê também três metros de elástico, não, minto, quatro metros',
  'Quanto custa a tesoura?',
  'É só isso mesmo, meu filho',
];
let cerebro, balcao, ocupado = false, comVoz = true, nota = 127;

// ------------------------------------------------------------------ a voz que responde

const sintese = window.speechSynthesis;
let vozes = [];
const pegarVozes = () => { vozes = sintese?.getVoices().filter((v) => /^pt[-_]BR/i.test(v.lang)) || []; };
pegarVozes(); sintese?.addEventListener?.('voiceschanged', pegarVozes);
function falar(t) {
  if (!sintese || !comVoz) return;
  sintese.cancel();
  const u = new SpeechSynthesisUtterance(t.replace(/nº /g, 'número ').replace(/(\d) cm/g, '$1 centímetros').replace(/(\d) mm/g, '$1 milímetros'));
  u.lang = 'pt-BR'; u.rate = 0.95; u.voice = vozes.find((v) => /luciana|francisca|google/i.test(v.name)) || vozes[0] || null;
  sintese.speak(u);
}
$('#voz').addEventListener('click', (e) => {
  comVoz = !comVoz; e.currentTarget.setAttribute('aria-pressed', comVoz); e.currentTarget.lastChild.textContent = comVoz ? 'Voz ligada' : 'Voz desligada';
  if (comVoz) falar($('#diz').textContent); else sintese?.cancel();
});

function dizer(t, botoes = []) {
  const d = $('#diz'); d.textContent = t; d.classList.remove('ouvindo'); d.classList.toggle('longa', t.length > 74);
  const r = $('#resposta'); r.hidden = !botoes.length;
  r.replaceChildren(...botoes.map((b) => Object.assign(document.createElement('button'), { type: 'button', textContent: b, onclick: () => ouviu(b) })));
  falar(t);
}

// ------------------------------------------------------------------ a caneta

function partes(l) {
  const p = balcao.produtos.get(l.item), plural = !['m', 'cm', 'rolo'].includes(l.u) && (l.q > 1 || !!l.u);
  const quanto = balcao.frase({ ...l, cor: null, med: null }).replace(plural ? p.plural : p.nome, '').trim();
  return { q: quanto, item: plural ? p.plural : p.nome, cor: l.cor ? balcao.cor(l, plural) : '', med: l.med ? balcao.medida(l) : '' };
}
/* escreve da esquerda para a direita com a caneta por cima */
async function caneta(alvo, ms) {
  const c = $('#caneta'), folha = $('.folha');
  if (calmo || !alvo.animate) return;
  const a = alvo.getBoundingClientRect(), f = folha.getBoundingClientRect(), r = document.createRange(); r.selectNodeContents(alvo);
  const linhas = []; for (const q of r.getClientRects()) { const u = linhas.at(-1); if (u && Math.abs(u.bottom - q.bottom) < 12) { u.right = Math.max(u.right, q.right); u.left = Math.min(u.left, q.left); } else linhas.push({ left: q.left, right: q.right, top: q.top, bottom: q.bottom }); }
  if (!linhas.length) return;
  const soma = linhas.reduce((s, q) => s + q.right - q.left, 0), passos = []; let feito = 0;
  alvo.style.clipPath = 'inset(0 100% 100% 0)';
  const n = Math.max(8, Math.round(ms / 45));
  for (let i = 0; i <= n; i++) passos.push(i / n);
  const t0 = performance.now();
  await new Promise((fim) => {
    const quadro = (agora) => {
      const k = Math.min(1, (agora - t0) / ms), ate = k * soma; feito = 0; let q = linhas[0], x = q.left;
      for (const l of linhas) { const w = l.right - l.left; q = l; if (ate <= feito + w) { x = l.left + ate - feito; break; } feito += w; x = l.right; }
      const pt = (vx, vy) => `${vx - a.left}px ${vy - a.top}px`, topo = Math.min(q.top, a.top) - 6;
      alvo.style.clipPath = `polygon(${pt(a.left - 4, topo)},${pt(q === linhas[0] ? x : a.right + 8, topo)},${pt(q === linhas[0] ? x : a.right + 8, q.top + 4)},${pt(x, q.top + 4)},${pt(x, q.bottom + 8)},${pt(a.left - 4, q.bottom + 8)})`;
      c.style.opacity = 1; c.style.transform = `translate(${x - f.left - 3}px,${(q.top + q.bottom) / 2 - f.top - 104 + Math.sin(k * ms / 34) * 5}px)`;
      if (k < 1) requestAnimationFrame(quadro); else { alvo.style.clipPath = ''; fim(); }
    };
    requestAnimationFrame(quadro);
  });
}
const guardarCaneta = () => { $('#caneta').style.opacity = 0; };

function porLinha(l) {
  const li = document.createElement('li'); li.dataset.n = l.n;
  li.innerHTML = '<span class="figura"></span><span class="escrito"></span><span class="preco"></span>';
  return li;
}
function escreve(li, l, antes) {
  const p = balcao.produtos.get(l.item), agora = partes(l), e = li.querySelector('.escrito'), nos = [];
  for (const k of ['q', 'item', 'cor', 'med']) {
    if (antes && antes[k] !== agora[k] && antes[k]) nos.push(Object.assign(document.createElement('s'), { textContent: antes[k] }), ' ');
    if (agora[k]) nos.push(Object.assign(document.createElement('span'), { textContent: agora[k], className: antes && antes[k] !== agora[k] ? 'novo' : '' }), ' ');
  }
  e.replaceChildren(...nos); l.partes = agora;
  li.querySelector('.figura').innerHTML = desenho(p.desenho, l.cor ? balcao.cores.get(l.cor).hex : '#ffffff');
  li.querySelector('.preco').textContent = reais(balcao.preco(l)).slice(3);
}
async function mexerNaNota(eventos) {
  const ol = $('#linhas'), fila = new Map();
  for (const e of eventos) fila.set(e.linha, e); // várias mudanças na mesma linha viram uma escrita só
  for (const [l, e] of fila) {
    let li = ol.querySelector(`[data-n="${l.n}"]`);
    $('#vazia').hidden = true;
    if (e.tipo === 'tira') { if (li) { li.classList.add('fora'); await espera(420); li.remove(); } }
    else if (!li) { li = porLinha(l); ol.append(li); escreve(li, l); li.scrollIntoView?.({ block: 'nearest', behavior: calmo ? 'auto' : 'smooth' }); await caneta(li.querySelector('.escrito'), 260 + 26 * li.querySelector('.escrito').textContent.length); }
    else { escreve(li, l, l.partes); const novo = li.querySelector('.novo'); if (novo) await caneta(novo, 200 + 34 * novo.textContent.length); }
    $('#total').textContent = reais(balcao.total);
  }
  guardarCaneta();
  $('#vazia').hidden = balcao.linhas.length > 0; $('#total').textContent = reais(balcao.total);
}

// ------------------------------------------------------------------ uma fala, do começo ao fim

async function ouviu(texto) {
  texto = texto.trim();
  if (!texto || ocupado || !cerebro) return;
  ocupado = true; sintese?.cancel(); $('#resposta').hidden = true;
  if (balcao.fase === 'fechado') novaNota();
  $('#ouviu').hidden = false; $('#ouviu').textContent = `Você disse: “${texto}”`;
  await espera(30);
  const e = cerebro.entender(texto), r = balcao.receber(e);
  porDentro(e);
  dizer(r.diz, r.botoes);
  await mexerNaNota(r.eventos);
  if (balcao.fase === 'fechado') $('#carimbo').hidden = false;
  ocupado = false; $('#dica').textContent = DICA;
}
function novaNota() {
  balcao = new Balcao(cerebro.catalogo); nota++; $('#serie').textContent = 'nº ' + String(nota).padStart(4, '0');
  $('#linhas').replaceChildren(); $('#vazia').hidden = false; $('#carimbo').hidden = true; $('#total').textContent = reais(0);
}

// ------------------------------------------------------------------ o microfone

const Ouvido = window.SpeechRecognition || window.webkitSpeechRecognition, DICA = Ouvido ? 'Toque e fale' : 'Escreva o seu pedido';
let ouvindo = null;
function ouvir() {
  if (ouvindo) { ouvindo.stop(); return; }
  if (ocupado) return;
  if (!Ouvido) { $('#campo').focus(); return; }
  if (sintese) { sintese.cancel(); sintese.speak(new SpeechSynthesisUtterance('')); } // no iPhone, a voz só fala se for acordada por um toque
  const o = new Ouvido(); o.lang = 'pt-BR'; o.interimResults = true; o.maxAlternatives = 1;
  let ouvido = '', erro = '';
  o.onresult = (e) => { ouvido = [...e.results].map((x) => x[0].transcript).join(' '); const d = $('#diz'); d.textContent = ouvido; d.classList.add('ouvindo'); d.classList.toggle('longa', ouvido.length > 74); };
  o.onerror = (e) => { erro = e.error; };
  o.onend = () => {
    ouvindo = null; $('#microfone').classList.remove('ouvindo'); $('#microfone').setAttribute('aria-label', 'Falar'); $('#dica').textContent = DICA;
    if (ouvido) return ouviu(ouvido);
    dizer(erro === 'not-allowed' || erro === 'service-not-allowed' ? 'O navegador não deixou eu usar o microfone. Libere nas permissões do site ou escreva aqui embaixo.' : 'Não ouvi nada. Toque no microfone e fale de novo.');
  };
  try { o.start(); } catch { return; }
  ouvindo = o; $('#microfone').classList.add('ouvindo'); $('#microfone').setAttribute('aria-label', 'Parar de ouvir'); $('#dica').textContent = 'Pode falar, estou ouvindo'; $('#resposta').hidden = true;
}
$('#microfone').setAttribute('aria-label', 'Falar'); $('#microfone').addEventListener('click', ouvir);
$('#escreve').addEventListener('submit', (e) => { e.preventDefault(); const c = $('#campo'), t = c.value; c.value = ''; c.blur(); ouviu(t); });

/* as falas prontas entram palavra por palavra, como se alguém estivesse falando */
$('#falas').append(...FALAS.map((t) => {
  const li = document.createElement('li'), b = Object.assign(document.createElement('button'), { type: 'button', textContent: t, disabled: true });
  b.onclick = async () => {
    if (ocupado) return;
    b.classList.add('dita'); const d = $('#diz'), ps = t.split(' '); d.classList.add('ouvindo'); d.classList.toggle('longa', t.length > 74); $('#resposta').hidden = true; ocupado = true;
    document.querySelector('.conversa').scrollIntoView({ block: 'nearest', behavior: calmo ? 'auto' : 'smooth' });
    for (let i = 1; i <= ps.length; i++) { d.textContent = ps.slice(0, i).join(' '); await espera(95); }
    await espera(320); ocupado = false; ouviu(t);
  };
  li.append(b); return li;
}));

// ------------------------------------------------------------------ por dentro

const VERBO = { anota: 'anota', tira: 'tira', muda: 'muda', mais: 'mais', menos: 'menos', 'preço': 'diz o preço', fecha: 'fecha a nota', sim: 'sim', 'não': 'não', 'lê': 'lê a nota', ajuda: 'chama uma pessoa', oi: 'oi', tchau: 'tchau', fora: 'não tem na loja', nada: 'conversa', pra: 'para', 'último': 'o último', tudo: 'tudo', med: 'medida', fim: 'fim' };
function nomeFicha(f) {
  const x = f.slice(1, -1);
  if (VERBO[x]) return VERBO[x];
  if (x.startsWith('c:')) return balcao.cores.get(x.slice(2)).formas[0];
  if (x.startsWith('u:')) return { m: 'metro', cm: 'centímetro', rolo: 'rolo', pct: 'pacote', cx: 'caixa', dz: 'dúzia', par: 'par' }[x.slice(2)];
  return balcao.produtos.get(x)?.nome || x;
}
function porDentro(e) {
  if (!e.passos.length) return;
  $('#dentro').hidden = false;
  const spans = e.palavras.map((p) => Object.assign(document.createElement('span'), { textContent: p }));
  $('#palavras').replaceChildren(...spans);
  const mostrar = (b, passo) => {
    document.querySelectorAll('#fichas button').forEach((x) => x.setAttribute('aria-pressed', x === b));
    const maior = Math.max(...passo.olhar), total = passo.olhar.reduce((a, v) => a + v, 0) || 1;
    spans.forEach((s, i) => { const v = passo.olhar[i] / maior; s.style.setProperty('--peso', v > .18 ? v.toFixed(2) : 0); s.style.setProperty('--aro', v > .6 ? 1 : 0); s.title = `${Math.round(100 * passo.olhar[i] / total)}% do olhar`; });
  };
  const lis = [];
  for (const passo of e.passos) {
    const li = document.createElement('li'), b = document.createElement('button'), pct = passo.chance > .995 ? 'certeza' : `${Math.round(passo.chance * 100)}%`;
    b.type = 'button'; b.innerHTML = `${nomeFicha(passo.ficha)}<small>${pct}</small>`; b.setAttribute('aria-pressed', false); b.onclick = () => mostrar(b, passo); li.append(b); lis.push([li, b, passo]);
  }
  $('#fichas').replaceChildren(...lis.map((x) => x[0]));
  const alvo = lis.find(([, , p]) => /^<(c:|[a-z-]+>)/.test(p.ficha) && balcao.produtos.has(p.ficha.slice(1, -1))) || lis[0]; mostrar(alvo[1], alvo[2]);
  const barrada = e.passos.find((p) => p.barrada), b = $('#barrou'); b.hidden = !barrada;
  if (barrada) b.textContent = `A trava agiu: ele ia escrever “${nomeFicha(barrada.barrada).trim()}”, que não cabia ali, e ficou com “${nomeFicha(barrada.ficha)}”.`;
}

// ------------------------------------------------------------------ a prova

async function prova() {
  const r = await fetch('provas/resultado.json').then((x) => (x.ok ? x.json() : null)).catch(() => null);
  if (!r) return $('.prova').remove();
  const pct = (a) => Math.round(100 * a / r.provas), b2 = new Balcao(cerebro.catalogo);
  const conta = (fs) => { const c = document.createElement('span'); c.textContent = fs.split(' ').map(nomeFicha).join(' '); return c.textContent; };
  const erro = (e) => `<li><b>“${e.fala}”</b>Era: ${conta(e.certo)}<br>Ele escreveu: ${conta(e.disse)}</li>`;
  $('#prova').innerHTML = `<p>Escrevi ${r.provas} falas do jeito que se fala no balcão e guardei fora do treino. Só vale quando a nota sai inteira certa. Do outro lado, um programa comum que procura palavras-chave.</p>
    <ul class="barras"><li><span><b>Fala que eu anoto</b><b>${r.certas} de ${r.provas}</b></span><i style="--v:${pct(r.certas)}"></i></li><li><span><b>Palavras-chave</b><b>${r.base} de ${r.provas}</b></span><i style="--v:${pct(r.base)}"></i></li></ul>
    <h3>Por tipo de fala</h3><table class="tipos">${Object.entries(r.tipos).map(([k, [a, n]]) => `<tr><td>${k[0].toUpperCase() + k.slice(1)}</td><td>${a} de ${n}</td></tr>`).join('')}</table>
    ${r.erros.length ? `<h3>Onde ele errou</h3><ul class="erros">${r.erros.slice(0, 4).map(erro).join('')}</ul>${r.erros.length > 4 ? `<details class="mais-erros"><summary>Ver as outras ${r.erros.length - 4} falas que ele errou</summary><ul class="erros">${r.erros.slice(4).map(erro).join('')}</ul></details>` : ''}` : ''}`;
}

// ------------------------------------------------------------------ começo

carregar('./').then((x) => {
  cerebro = x.cerebro; cerebro.catalogo = x.catalogo; balcao = new Balcao(x.catalogo);
  $('#microfone').disabled = $('#anotar').disabled = false; document.querySelectorAll('#falas button').forEach((b) => { b.disabled = false; });
  $('#dica').textContent = DICA; document.documentElement.dataset.pronto = 1; prova();
}).catch(() => { $('#dica').textContent = 'Não consegui carregar. Recarregue a página.'; });
