"""Inventa falas de balcão e a anotação certa de cada uma. É daqui que sai todo o treino.

    python treino/falas.py        # mostra 25 exemplos

Cada fala vira uma lista de fichas de comando, sempre no mesmo formato:

    "ô moça, me vê duas linha branca, não, preta"  ->  <anota> <2> <linha> <c:preto>
"""
import json
import random
import re
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).parent.parent
CATALOGO = json.load(open(RAIZ / "dados" / "catalogo.json", encoding="utf-8"))
PRODUTOS = {p["id"]: p for p in CATALOGO["produtos"]}
CORES = {c["id"]: c for c in CATALOGO["cores"]}

VERBOS = ["<anota>", "<tira>", "<muda>", "<mais>", "<menos>", "<preço>"]
SOLTOS = ["<fecha>", "<sim>", "<não>", "<lê>", "<ajuda>", "<oi>", "<tchau>", "<fora>", "<nada>"]
APOIO = ["<pra>", "<último>", "<tudo>", "<med>"]
UNIDADES = ["<u:m>", "<u:cm>", "<u:rolo>", "<u:pct>", "<u:cx>", "<u:dz>", "<u:par>"]
MEDIDAS = ["<cm>", "<mm>", "<nº>"]
NUMEROS = [f"<{d}>" for d in "0123456789"] + ["<,>"]
FICHAS = (["<fim>", "<nota>"] + VERBOS + SOLTOS + APOIO + UNIDADES + MEDIDAS + NUMEROS
          + [f"<{p}>" for p in PRODUTOS] + [f"<c:{c}>" for c in CORES])

UM_A_VINTE = ("zero um dois três quatro cinco seis sete oito nove dez onze doze treze quatorze quinze dezesseis "
              "dezessete dezoito dezenove").split()
DEZENAS = " . vinte trinta quarenta cinquenta sessenta setenta oitenta noventa".split(" ")[1:]


# ------------------------------------------------------------------ números

def por_extenso(n, g="m"):
    if n < 20:
        t = UM_A_VINTE[n]
        return {"um": "uma", "dois": "duas"}.get(t, t) if g == "f" else t
    if n < 100:
        d, u = divmod(n, 10)
        return DEZENAS[d - 1] + (f" e {por_extenso(u, g)}" if u else "")
    return "cem" if n == 100 else {200: "duzentos", 300: "trezentos", 500: "quinhentos"}[n]


def fichas_num(n):
    return [f"<{c}>" for c in (str(n).rstrip("0").rstrip(".") if isinstance(n, float) else str(n)).replace(".", ",")]


def fala_num(r, n, g="m"):
    if isinstance(n, float) and n != int(n):
        inteiro = int(n)
        if r.random() < .35:
            return str(n).replace(".", ",")
        return (por_extenso(inteiro, g) + " e meio") if n - inteiro == .5 else str(n).replace(".", ",")
    n = int(n)
    if r.random() < .33:
        return str(n)
    t = por_extenso(n, g)
    if n == 14 and r.random() < .4: t = "catorze"
    if n == 6 and r.random() < .15: t = "meia"  # número de telefone e de agulha: "meia"
    return t


# ------------------------------------------------------------------ um item

def sorteia_qtd(r, p):
    if p["venda"] == "m":
        return r.choice([1, 1, 2, 2, 3, 3, 4, 5, 5, 6, 8, 10, 10, 15, 20, .5, 1.5, 2.5])
    return r.choice([1, 1, 1, 1, 2, 2, 2, 3, 3, 4, 5, 6, 8, 10, 10, 12, 15, 20, 25, 30, 50, 100])


def fala_cor(r, cor, g, plural, relaxa):
    c = CORES[cor]
    if c["apelidos"] and r.random() < .5:
        base = r.choice(c["apelidos"])
    else:
        f = c["formas"]
        base = f[(1 if g == "f" else 0) + (2 if plural and not relaxa else 0)]
    x = r.random()
    if x < .72: return base
    if x < .82: return "na cor " + base
    if x < .87: return "cor " + base
    if x < .93: return ("daquela " if g == "f" else "daquele ") + base
    return ("bem " if r.random() < .5 else "da ") + base if g == "f" else "bem " + base


def fala_medida(r, tipo, v):
    n = fala_num(r, v)
    if tipo == "cm":
        return r.choice([f"de {n} centímetros", f"de {n} centímetros", f"de {n} cm", f"de {n}", f"de {n}", f"com {n} centímetros",
                         f"tamanho {n}", f"de {n} centímetro", f"{n} centímetros", f"{n} cm"])
    if tipo == "mm" and v % 5 == 0 and v >= 10 and r.random() < .3:  # "elástico de dois centímetros"
        k = v // 10
        if v % 10: return r.choice([f"de {por_extenso(k)} centímetro{'s' if k > 1 else ''} e meio", f"de {k},5 cm"])
        return r.choice([f"de {por_extenso(k)} centímetro{'s' if k > 1 else ''}", f"de {k} cm", f"de {k} centímetro{'s' if k > 1 else ''}"])
    if tipo == "mm":
        return r.choice([f"de {n} milímetros", f"de {n} mm", f"de {n} milímetro", f"{n} mm", f"de {n} milímetros de largura"])
    return r.choice([f"número {n}", f"número {n}", f"número {n}", f"nº {n}", f"n° {n}", f"do {n}", f"da número {n}", f"{n}", f"n {n}", f"tamanho {n}"])


def monta_item(r, simples=False):
    """Escolhe produto, quantidade, cor e medida, e devolve isso em partes, já com a fala de cada uma."""
    p = r.choice(list(PRODUTOS.values()))
    if r.random() < .3: p = PRODUTOS[r.choice(["linha", "ziper", "botao", "elastico", "agulha", "barbante", "la", "fita-cetim"])]
    it = {"p": p, "q": sorteia_qtd(r, p), "u": None, "cor": None, "med": None}
    if p["cor"] and r.random() < .62: it["cor"] = r.choice(list(CORES))
    if p["medida"] and r.random() < (.62 if p["medida"]["tipo"] != "mm" else .3): it["med"] = r.choice(p["medida"]["valores"])
    x = r.random()
    if p["venda"] == "m":
        if x < .62: it["u"] = "<u:m>"
        elif x < .69: it["u"], it["q"] = "<u:cm>", r.choice([10, 15, 20, 30, 40, 50, 60, 70, 80])
        elif x < .78: it["u"], it["q"] = "<u:rolo>", r.choice([1, 1, 1, 2, 2, 3, 4])
        elif it["q"] != int(it["q"]): it["q"] = 1
    else:
        if x < .10: it["u"] = "<u:pct>"
        elif x < .17: it["u"] = "<u:cx>"
        elif x < .25 and p["preco"] < 5: it["u"] = "<u:dz>"
        elif x < .28 and p["id"] in ("agulha-trico", "agulha", "agulha-croche"): it["u"] = "<u:par>"
        if it["u"]: it["q"] = r.choice([1, 1, 1, 2, 2, 3, 4, 5])
    if simples and it["med"]: it["med"] = None
    return it


PALAVRA_U = {"<u:m>": ("metro", "metros", "m"), "<u:cm>": ("centímetro", "centímetros", "m"), "<u:rolo>": ("rolo", "rolos", "m"),
             "<u:pct>": ("pacote", "pacotes", "m"), "<u:cx>": ("caixa", "caixas", "f"), "<u:dz>": ("dúzia", "dúzias", "f"), "<u:par>": ("par", "pares", "m")}
TROCA_U = {"<u:rolo>": [("peça", "peças", "f"), ("rolinho", "rolinhos", "m")], "<u:pct>": [("pacotinho", "pacotinhos", "m"), ("saquinho", "saquinhos", "m"), ("cartela", "cartelas", "f")],
           "<u:cx>": [("caixinha", "caixinhas", "f")], "<u:m>": [("metrinho", "metrinhos", "m")]}


def fala_qtd(r, it, relaxa):
    """'três metros de', 'duas', 'meia dúzia de'... Devolve (texto, plural do nome, gênero que a cor segue)."""
    p, q, u = it["p"], it["q"], it["u"]
    if u:
        s, pl, g = r.choice(TROCA_U[u]) if u in TROCA_U and r.random() < .3 else PALAVRA_U[u]
        if u == "<u:m>" and q == .5: return "meio metro de", False
        if u == "<u:m>" and q == 1.5: return r.choice(["um metro e meio de", "metro e meio de", "1,5 metro de"]), False
        if u == "<u:m>" and q == 2.5: return r.choice(["dois metros e meio de", "2,5 metros de", "dois metro e meio de"]), False
        n = fala_num(r, q, g)
        if u in ("<u:m>", "<u:cm>") and n.isdigit() and r.random() < .4: return f"{n} {'m' if u == '<u:m>' else 'cm'} de", False
        nome = s if q == 1 or relaxa else pl
        return f"{n} {nome} de", u in ("<u:pct>", "<u:cx>", "<u:dz>", "<u:par>")
    if q == 6 and r.random() < .3: return "meia dúzia de", True
    if q == 12 and r.random() < .5: return "uma dúzia de", True
    n = fala_num(r, q, p["genero"])
    if p["embalagem"] and r.random() < .2:
        k = r.randrange(0, len(p["embalagem"]), 2)
        s, pl = p["embalagem"][k], p["embalagem"][k + 1]
        g = "f" if s.endswith("a") else "m"
        return f"{fala_num(r, q, g)} {s if q == 1 or relaxa else pl} de", False
    if q > 1 and r.random() < .05: n = ("umas " if p["genero"] == "f" else "uns ") + n
    return n, q > 1


def fala_item(r, it, com_qtd=True, artigo=False):
    p = it["p"]
    relaxa = r.random() < .33  # "duas linha branca"
    qtd, plural = fala_qtd(r, it, relaxa) if com_qtd else ("", False)
    if com_qtd and it["q"] == 1 and not it["u"] and r.random() < .22: qtd = ""
    s, pl = r.choice(p["falas"])
    nome = pl if plural and not relaxa else s
    if r.random() < .05: nome = ("aquelas " if p["genero"] == "f" else "aqueles ") + nome if plural else ("aquela " if p["genero"] == "f" else "aquele ") + nome
    partes = []
    if it["cor"]: partes.append(fala_cor(r, it["cor"], p["genero"], plural, relaxa))
    if it["med"]: partes.append(fala_medida(r, p["medida"]["tipo"], it["med"]))
    r.shuffle(partes)
    if artigo: nome = ("a " if p["genero"] == "f" else "o ") + nome
    if qtd and r.random() < .16 and com_qtd:  # quantidade no fim: "linha branca, duas"
        q2 = re.sub(r" de$", "", qtd)
        return " ".join([nome, *partes, q2])
    return " ".join(x for x in [qtd, nome, *partes] if x)


def fichas_alvo(it):
    s = [f"<{it['p']['id']}>"]
    if it["cor"]: s.append(f"<c:{it['cor']}>")
    if it["med"]: s += ["<med>", *fichas_num(it["med"]), {"cm": "<cm>", "mm": "<mm>", "nº": "<nº>"}[it["p"]["medida"]["tipo"]]]
    return s


def fichas_item(it):
    return ["<anota>", *fichas_num(it["q"]), *([it["u"]] if it["u"] else []), *fichas_alvo(it)]


# ------------------------------------------------------------------ o jeito de falar

ABRE = ["", "", "", "", "oi", "bom dia", "boa tarde", "boa noite", "oi bom dia", "olá", "ô moça", "ô moço", "ô minha filha", "meu filho", "ô meu filho", "minha filha",
        "olha", "olha só", "então", "então tá", "deixa eu ver", "deixa eu pensar", "hum", "é", "ah", "ah tá", "bom", "escuta", "moça", "ó", "tudo bem", "oi tudo bem", "por favor"]
PEDE = ["", "", "", "eu queria", "eu quero", "queria", "quero", "eu vou querer", "vou querer", "me vê", "me vê aí", "me dá", "me dê", "me arruma", "me arranja", "separa pra mim", "separa aí",
        "bota", "bota aí", "põe", "põe aí", "pode pôr", "pode botar", "anota", "anota aí", "pode anotar", "coloca", "coloca aí", "eu preciso de", "preciso de", "tô precisando de",
        "eu tô precisando de", "estou precisando de", "tava querendo", "eu tava querendo", "tava precisando de", "manda", "me manda", "vê pra mim", "vou levar", "eu levo", "eu vou levar",
        "quero comprar", "eu queria comprar", "eu gostaria de", "gostaria de", "eu ia querer", "pega pra mim", "pega", "quero ver", "vim buscar", "eu vim buscar", "tem que ser", "falta",
        "tá faltando", "eu tô procurando", "tô procurando", "tô atrás de", "eu vim atrás de", "minha neta pediu", "a minha filha pediu", "me pediram", "eu vou precisar de", "vai ser", "me separa", "pode separar", "marca aí", "escreve aí",
        "bota na lista", "põe na lista", "acrescenta", "inclui", "adiciona", "eu ia esquecendo", "já ia esquecendo", "lembrei que preciso de", "ia me esquecendo", "acabou aqui em casa", "eu queria ver se você me arruma", "será que você me vê", "dá pra me ver", "faz pra mim"]
LIGA = [" e ", " e ", " e ", " e ", ", ", ", ", ", ", " mais ", " e mais ", " e também ", " também ", " ah e ", " aí ", " aí mais ", " depois ", " e aí ", " junto com ", " com ", " e depois ", " ah também quero ",
        " e eu quero também ", " e me vê também ", " e bota também ", " aí eu quero ", " e aí você me vê "]
FECHA = ["", "", "", "", "", "", "por favor", "por gentileza", "faz favor", "tá", "viu", "tá bom", "né", "minha filha", "meu filho", "moça", "obrigada", "obrigado", "só que eu tô sem óculos", "tá bom meu filho"]
MOTIVO = ["pra costurar a calça do meu neto", "que é pra minha filha", "pra uma toalha", "pra fazer um crochê", "pra pregar botão", "pra pregar um botão", "pra fazer barra de calça", "pra uma almofada", "pra consertar uma saia",
          "que o meu acabou", "que a minha acabou", "que a minha quebrou", "que eu perdi o meu", "pra igreja", "pro bazar da igreja", "pra um vestido", "pro vestido da minha neta", "pra fazer uma boneca", "pra um enxoval",
          "pra fechar a blusa", "pra colcha da minha mãe", "pra passar na cintura", "igual eu levei da outra vez", "que eu sempre levo", "pra bordar um paninho", "pra máquina", "pra costura", "pra um tapete", "pra fazer tapete",
          "pra eu terminar um casaquinho", "pro casaquinho do bebê", "pra enfeitar o pano de prato", "pra pôr no zíper", "pra trocar o elástico", "daquele bom", "daquela boa", "do bom", "da boa", "do comum", "da comum", "que não desbota"]
OPA = ["não", "não não", "não minto", "minto", "não é isso não", "quer dizer", "ou melhor", "aliás", "digo", "não digo", "peraí", "não peraí", "ai não", "ih não", "opa", "opa não", "não na verdade", "na verdade", "não espera", "desculpa"]
HESITA = ["é", "hum", "ah", "assim", "né", "tipo", "como é que chama", "deixa eu ver", "eu acho", "acho que"]


def tempera(r, t, p=.10):
    """Enfia um 'é...' ou um 'né' no meio da fala, como todo mundo faz."""
    ps = t.split(" ")
    while r.random() < p and len(ps) > 3:
        ps.insert(r.randrange(1, len(ps)), r.choice(HESITA))
    return " ".join(ps)


def outra(r, lista, menos):
    x = r.choice(lista)
    while x == menos: x = r.choice(lista)
    return x


def item_corrigido(r, it):
    """A pessoa fala uma coisa, percebe o erro e conserta na mesma frase. Vale só o conserto."""
    errado, p, tipos = dict(it), it["p"], ["q", "p"]
    if it["cor"]: tipos += ["cor", "cor", "cor", "cor"]
    if it["med"]: tipos += ["med", "med"]
    t, opa = r.choice(tipos), r.choice(OPA)
    if t == "cor":
        errado["cor"] = outra(r, list(CORES), it["cor"])
        velha, nova = (r.choice(CORES[c]["formas"][1 if p["genero"] == "f" else 0:: 2]) for c in (errado["cor"], it["cor"]))
        volta = r.choice([f"{opa} {nova}", f"{opa} {nova}", f"{velha} não {nova}", f"não {velha} não {nova}", f"{opa} é {nova}", f"{velha} não quero {nova}", f"{opa} eu quero {nova}", f"{opa} {fala_item(r, {**it, 'med': None})}"])
        base = fala_item(r, errado)
        if it["med"] and "número" not in base and str(it["med"]) not in base and r.random() < .5: pass
        return f"{base} {volta}"
    if t == "med":
        errado["med"] = outra(r, p["medida"]["valores"], it["med"])
        return f"{fala_item(r, errado)} {opa} {fala_medida(r, p['medida']['tipo'], it['med'])}"
    if t == "q":
        errado["q"] = outra(r, [1, 2, 3, 4, 5, 6, 10], it["q"])
        qtd, _ = fala_qtd(r, it, False)
        if r.random() < .5:
            qe, _ = fala_qtd(r, errado, False)
            resto = fala_item(r, it, com_qtd=False)
            return f"{re.sub(' de$', '', qe)} {opa} {qtd} {resto}"
        return f"{fala_item(r, errado)} {opa} {r.choice(['', 'são ', 'é ', 'eu quero ', 'bota '])}{re.sub(' de$', '', qtd)}"
    troca = monta_item(r, simples=True)
    while troca["p"]["id"] == p["id"]: troca = monta_item(r, simples=True)
    return f"{fala_item(r, troca)} {r.choice(OPA)} {fala_item(r, it)}"


# ------------------------------------------------------------------ as cenas

def pedido(r):
    n = r.choices([1, 2, 3, 4], [50, 31, 14, 5])[0]
    itens = [monta_item(r) for _ in range(n)]
    falas, saida = [], []
    for it in itens:
        f = item_corrigido(r, it) if r.random() < .2 else fala_item(r, it)
        if r.random() < .13: f += " " + r.choice(MOTIVO)
        falas.append(f); saida += fichas_item(it)
    if n > 1 and r.random() < .07 and all(it["p"]["cor"] for it in itens):  # "dois zíper e uma linha, tudo preto"
        cor = r.choice(list(CORES)); falas, saida = [], []
        for it in itens: it["cor"] = None; falas.append(fala_item(r, it)); it["cor"] = cor; saida += fichas_item(it)
        c = CORES[cor]; falas[-1] += " " + r.choice([f"tudo {c['formas'][0]}", f"tudo {c['formas'][0]}", f"todos {c['formas'][2]}", f"tudo na cor {c['formas'][1]}", f"tudo da mesma cor {c['formas'][0]}"])
    t = falas[0]
    for f in falas[1:]: t += r.choice(LIGA) + f
    t = " ".join(x for x in [r.choice(ABRE), r.choice(PEDE), t, r.choice(FECHA)] if x)
    if r.random() < .06: t, saida = t + " " + r.choice(ACABOU), saida + ["<fecha>"]
    return tempera(r, t), saida


def variado(r):
    """'linha: duas brancas e uma preta', 'zíper, um de vinte e outro de trinta'. O nome só aparece uma vez."""
    p = r.choice([p for p in PRODUTOS.values() if p["cor"] or p["medida"]]); g = p["genero"]
    por = r.choice((["cor"] * 3 if p["cor"] else []) + (["med"] if p["medida"] and p["medida"]["tipo"] != "mm" else []) or ["cor"])
    k = r.choice([2, 2, 2, 3]); opcoes = r.sample(list(CORES) if por == "cor" else p["medida"]["valores"], k)
    metro = p["venda"] == "m"; its, falas = [], []
    for o in opcoes:
        q = r.choice([1, 1, 1, 2, 2, 3, 4, 5]); it = {"p": p, "q": q, "u": "<u:m>" if metro else None, "cor": None, "med": None, por: o}
        its.append(it); gq = "m" if metro else g
        n = fala_num(r, q, gq) + ((" metro" if q == 1 else " metros") if metro and r.random() < .7 else "")
        if por == "cor":
            c = r.choice([CORES[o]["formas"][(1 if g == "f" else 0) + (2 if q > 1 and not metro and r.random() < .7 else 0)], *CORES[o]["apelidos"][:1]])
            falas.append(f"{n} {'de ' if metro else ''}{c}" if r.random() < .85 else f"{c} {n}")
        else: falas.append(f"{n} {fala_medida(r, p['medida']['tipo'], o)}")
    s, pl = r.choice(p["falas"]); junta = " e ".join([" ".join(falas[:-1]) if k == 3 and r.random() < .5 else ", ".join(falas[:-1]), falas[-1]])
    x = r.random()
    if x < .45:  # "uma linha branca e uma preta"
        n, *r1 = falas[0].split(" "); cheio = n if not (metro and r1 and r1[0].startswith("metro")) else f"{n} {r1.pop(0)}"
        cheio = f"{cheio} {'de ' if metro else ''}{pl if its[0]['q'] > 1 and not metro and r.random() < .7 else s}"; r1 = [w for i, w in enumerate(r1) if not (i == 0 and w == "de" and metro)]
        if por == "cor" and falas[0].split(" ")[0] in {f for c in CORES.values() for f in c["formas"]}: t = f"{pl if r.random() < .5 else s} {junta}"
        else: t = " ".join([cheio, *r1]) + ("" if k == 2 else ", " + ", ".join(falas[1:-1])) + " e " + falas[-1]
    elif x < .8: t = f"{pl if r.random() < .4 else s} {junta}"
    else: t = f"{junta} de {s}" if por == "cor" else f"{pl} {junta}"
    t = " ".join(x for x in [r.choice(ABRE), r.choice(PEDE), t, r.choice(FECHA)] if x)
    return tempera(r, t, .05), [f for it in its for f in fichas_item(it)]


def alvo(r, artigo=True):
    """Um item que já está na nota: 'a linha branca', 'o zíper'."""
    it = monta_item(r)
    if r.random() < .55: it["med"] = None
    if r.random() < .5: it["cor"] = None
    return it, fala_item(r, it, com_qtd=False, artigo=artigo)


def tira(r):
    x = r.random()
    if x < .12:
        return r.choice(["apaga tudo", "tira tudo", "cancela tudo", "começa de novo", "esquece tudo", "limpa tudo", "pode apagar tudo", "vamos começar de novo", "apaga essa lista", "desiste de tudo", "não quero mais nada disso", "zera tudo"]), ["<tira>", "<tudo>"]
    if x < .27:
        return r.choice(["tira esse", "tira essa", "tira isso", "apaga esse último", "tira o último", "tira a última", "esse não", "essa não", "não quero esse não", "essa não quero mais", "apaga isso", "desfaz", "errei esse", "volta", "cancela esse último",
                         "tira esse último aí", "pode tirar esse", "pode tirar essa", "esquece esse", "deixa esse pra lá", "não não quero isso não"]), ["<tira>", "<último>"]
    it, f = alvo(r)
    sem = re.sub(r"^(a|o) ", "", f)
    t = r.choice([f"tira {f}", f"tira {f}", f"tira {sem}", f"pode tirar {f}", f"não quero mais {f}", f"não quero mais {sem}", f"esquece {f}", f"cancela {f}", f"deixa {f} pra lá", f"{f} não precisa mais", f"{f} pode tirar",
                  f"{f} eu não quero mais", f"{f} não quero não", f"desisti d{f}", f"apaga {f}", f"{f} não vou levar", f"não vou querer {f}", f"não vou levar {f} não", f"{f} você tira", f"sem {f}", f"tira {f} que eu já tenho em casa", f"{f} eu já tenho", f"risca {f}"])
    s = ["<tira>", *fichas_alvo(it)]
    if r.random() < .18:
        novo = monta_item(r); t += r.choice([" e põe ", " e bota ", " e me vê ", " e coloca "]) + fala_item(r, novo); s += fichas_item(novo)
    return " ".join(x for x in [r.choice(["", "", "", "ah", "olha", "ô moça", "ih", "então"]), t, r.choice(["", "", "", "por favor", "tá", "viu"])] if x), s


def muda(r):
    it = monta_item(r)
    while not (it["p"]["cor"] or it["p"]["medida"]): it = monta_item(r)
    p, g = it["p"], it["p"]["genero"]
    campo = r.choice((["cor"] * 3 if p["cor"] else []) + (["med"] * 2 if p["medida"] else []) + ["q", "q", "p"])
    ultimo = r.random() < .5
    alvo_ = {"p": p, "q": 1, "u": None, "cor": None, "med": None}
    if campo == "cor":
        nova = r.choice(list(CORES)); s = [f"<c:{nova}>"]
        cn = r.choice([CORES[nova]["formas"][1 if g == "f" else 0], CORES[nova]["formas"][1 if g == "f" else 0], *(CORES[nova]["apelidos"][:2])])
        cv = ("a " if g == "f" and r.random() < .4 else "") + CORES[outra(r, list(CORES), nova)]["formas"][1 if g == "f" else 0]
        if ultimo:
            t = r.choice([f"não é {cn}", f"é {cn}", f"na verdade é {cn}", f"quero {cn}", f"troca pra {cn}", f"muda pra {cn}", f"troca por {cn}", f"a cor é {cn}", f"tem que ser {cn}", f"não quero {cn}" if False else f"eu quero {cn}",
                          f"não {cn}", f"bota {cn}", f"põe {cn}", f"{cn}", f"pode ser {cn}", f"prefiro {cn}", f"em vez dessa cor quero {cn}", f"não quero {cv} quero {cn}", f"{cv} não {cn}", f"troca {cv} por {cn}", f"em vez de {cv} quero {cn}", f"não é {cv} é {cn}", f"essa cor não quero {cn}", f"a cor eu quero {cn}", f"muda a cor pra {cn}", f"troca a cor pra {cn}"])
        else:
            if r.random() < .45: alvo_["cor"] = outra(r, list(CORES), nova)
            f = fala_item(r, alvo_, com_qtd=False, artigo=True)
            t = r.choice([f"troca {f} por {cn}", f"troca {f} pra {cn}", f"muda {f} pra {cn}", f"{f} eu quero {cn}", f"{f} é {cn}", f"{f} na verdade é {cn}", f"{f} tem que ser {cn}", f"{f} põe {cn}", f"em vez d{f} quero {cn}" if alvo_["cor"] else f"{f} quero {cn}",
                          f"{f} pode ser {cn}", f"{f} prefiro {cn}", f"não {f} é {cn}", f"{f} bota {cn}"])
    elif campo == "med":
        v = r.choice(p["medida"]["valores"]); tp = p["medida"]["tipo"]
        s = ["<med>", *fichas_num(v), {"cm": "<cm>", "mm": "<mm>", "nº": "<nº>"}[tp]]
        m = fala_medida(r, tp, v)
        while re.fullmatch(r"[\w,]+( e \w+)?", m) or (ultimo and re.fullmatch(r"(de|do) \S+( e \w+)?", m) and tp != "cm") or (ultimo and re.match(r"(de|do|tamanho) ", m) and not re.search(r"cent|cm|mil|mm", m)): m = fala_medida(r, tp, v)
        if ultimo:
            t = r.choice([f"é {m}", f"na verdade é {m}", f"não é {m}", f"quero {m}", f"troca pra um {m}" if g == "m" else f"troca pra uma {m}", f"tem que ser {m}", f"{m}", f"muda pra {m}", f"eu quero {m}"])
        else:
            f = fala_item(r, alvo_, com_qtd=False, artigo=True)
            t = r.choice([f"{f} é {m}", f"{f} eu quero {m}", f"troca {f} por {'um' if g == 'm' else 'uma'} {m}", f"muda {f} pra {m}", f"{f} tem que ser {m}", f"{f} na verdade é {m}", f"não {f} é {m}"])
    elif campo == "q":
        q = r.choice([1, 2, 2, 3, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20]); u = None
        n = fala_num(r, q, g if not ultimo or r.random() < .5 else r.choice("mf"))
        if p["venda"] == "m" and r.random() < .6: u, n = "<u:m>", fala_num(r, q, "m") + (" metro" if q == 1 else " metros")
        s = [*fichas_num(q), *([u] if u else [])]
        if ultimo:
            t = r.choice([f"são {n}", f"na verdade são {n}", f"não são {n}", f"muda pra {n}", f"troca pra {n}", f"quero {n}", f"eu quero {n}", f"põe {n}", f"bota {n}", f"não {n}", f"melhor {n}", f"é {n}", f"aliás {n}", f"faz {n}", f"deixa {n}", f"pode ser {n}", f"só {n}", f"{n} em vez de {por_extenso(q % 9 + 1)}", f"põe {n} em vez de {por_extenso(q % 7 + 1)}", f"eram {n}", f"eu falei errado são {n}"])
        else:
            f = fala_item(r, alvo_, com_qtd=False, artigo=True)
            t = r.choice([f"{f} são {n}", f"{f} na verdade são {n}", f"{f} eu quero {n}", f"{f} muda pra {n}", f"{f} põe {n}", f"{f} bota {n}", f"não {f} são {n}", f"{f} são só {n}", f"d{f} eu quero {n}", f"{f} é {n}"])
    else:
        novo = monta_item(r, simples=True)
        while novo["p"]["id"] == p["id"]: novo = monta_item(r, simples=True)
        novo.update(q=1, u=None); s = fichas_alvo(novo)
        f, fn = fala_item(r, alvo_, com_qtd=False, artigo=True), fala_item(r, novo, com_qtd=False)
        t = r.choice([f"troca {f} por {fn}", f"em vez d{f} quero {fn}", f"no lugar d{f} põe {fn}", f"troca {f} por {'uma' if novo['p']['genero'] == 'f' else 'um'} {fn}", f"não quero {f} quero {fn}", f"em vez d{f} me dá {fn}"]); ultimo = False
    cabeca = ["<último>"] if ultimo else fichas_alvo(alvo_)
    t = " ".join(x for x in [r.choice(["", "", "", "não", "ah", "ih", "olha", "ô moça", "peraí", "desculpa"]) if not t.startswith("não") else "", t, r.choice(["", "", "", "por favor", "tá", "viu", "tá bom"])] if x)
    return t, ["<muda>", *cabeca, "<pra>", *s]


def mais_menos(r):
    n = r.choice([1, 1, 1, 2, 2, 3, 4, 5]); g = r.choice("mf"); q = fala_num(r, n, g); des = {"f": "dessa", "m": "desse"}[g] + ("s" if n > 1 and r.random() < .6 else "")
    if r.random() < .68:
        t = r.choice([f"mais {q}", f"mais {q} {des}", f"põe mais {q}", f"bota mais {q}", f"me dá mais {q}", f"me vê mais {q} {des}", f"quero mais {q}", f"coloca mais {q}", f"mais {q} igual", f"mais {q} por favor", f"aumenta {q}", f"pode pôr mais {q}", f"outra {des}" if n == 1 and g == "f" else f"mais {q}",
                      f"outro igual" if n == 1 and g == "m" else f"mais {q} {des}"])
        return t, ["<mais>", *fichas_num(n), "<último>"]
    if r.random() < .5:
        return r.choice([f"tira {q}", f"tira {q} {des}", f"{q} a menos", f"menos {q}", f"diminui {q}", f"pode tirar {q}", f"põe {q} a menos"]), ["<menos>", *fichas_num(n), "<último>"]
    it, f = alvo(r, artigo=False); q = fala_num(r, n, it["p"]["genero"])
    return r.choice([f"tira {q} {f}", f"tira {q} {f} dali", f"{q} {f} a menos", f"pode tirar {q} {f}", f"diminui {q} {f}"]), ["<menos>", *fichas_num(n), *fichas_alvo(it)]


def preco(r):
    it, f = alvo(r); sem = re.sub(r"^(a|o) ", "", f); g = it["p"]["genero"]; um = "uma" if g == "f" else "um"
    t = r.choice([f"quanto é {f}", f"quanto custa {f}", f"quanto custa {um} {sem}", f"qual o preço d{f}", f"quanto que é {f}", f"quanto que tá {f}", f"quanto tá {f}", f"tá quanto {f}", f"{f} é quanto", f"{f} custa quanto", f"{f} sai por quanto", f"por quanto sai {f}",
                  f"me fala o preço d{f}", f"você tem {sem}", f"tem {sem}", f"cês têm {sem}", f"vocês têm {sem}", f"vocês vendem {sem}", f"aí tem {sem}", f"{f} tá caro", f"quanto vocês cobram n{f}", f"tem {sem} aí", f"será que tem {sem}", f"o metro d{f} é quanto" if it["p"]["venda"] == "m" else f"quanto é {um} {sem}",
                  f"qual que é o valor d{f}", f"quanto está custando {f}", f"trabalha com {sem}"])
    return " ".join(x for x in [r.choice(["", "", "", "oi", "bom dia", "ô moça", "olha", "por favor", "deixa eu te perguntar", "me diz uma coisa"]), t, r.choice(["", "", "", "hein", "por favor", "minha filha", "meu filho"])] if x), ["<preço>", *fichas_alvo(it)]


ACABOU = ["é só isso", "só isso", "só isso mesmo", "mais nada", "pode fechar", "é só", "só", "por hoje é só", "é isso aí", "pronto", "acabou", "não quero mais nada", "pode fechar o pedido", "fecha a conta", "tá bom assim", "é só isso mesmo"]
SOLTAS = {
    "<fecha>": ACABOU + ["não só isso", "não é só isso", "não só isso mesmo", "não mais nada", "não obrigada só isso", "não obrigado é só isso", "só isso minha filha", "só isso mesmo meu filho", "é só isso que eu quero", "terminei", "já terminei", "finaliza", "pode finalizar", "finalizar pedido",
                         "fechar pedido", "vamos fechar", "quero fechar", "fecha aí", "fecha pra mim", "encerra", "pode encerrar", "por enquanto é só", "por enquanto é só isso", "não preciso de mais nada", "tá bom só isso", "chega", "chega por hoje", "quero pagar", "vou pagar", "pode passar no caixa", "é tudo", "é tudo isso", "isso é tudo", "só isso mesmo obrigada", "não quero mais nada não", "só essas coisas", "é só essas coisas mesmo", "mais nada não"],
    "<sim>": ["sim", "sim", "sim senhor", "sim senhora", "isso", "isso mesmo", "isso aí", "tá certo", "certo", "certinho", "tá certinho", "pode", "pode sim", "pode ser", "confirma", "confirmo", "pode confirmar", "tá bom", "tá", "ok", "okay", "claro", "com certeza", "é", "é isso", "é isso mesmo", "exatamente", "correto", "tá correto", "beleza", "positivo", "uhum", "aham",
              "tá ótimo", "ótimo", "perfeito", "tudo certo", "tudo certinho", "pode mandar", "quero sim", "é sim", "isso isso", "sim pode", "sim tá certo", "tá certo sim", "sim minha filha", "isso meu filho", "é esse mesmo", "é essa mesmo", "tá joia", "joia", "sim é isso", "tá tudo certo"],
    "<não>": ["não", "não", "não não", "não é isso", "não é isso não", "não tá certo", "tá errado", "errado", "negativo", "ainda não", "não pode", "não senhora", "não senhor", "de jeito nenhum", "não era isso", "não foi isso que eu falei", "não foi isso", "tá errado isso aí", "não moça", "não minha filha", "assim não", "não tá não", "não quero", "nada disso", "não espera", "não calma"],
    "<lê>": ["lê pra mim", "lê de novo", "repete", "repete pra mim", "repete por favor", "o que você anotou", "o que que você anotou", "o que que tem aí", "fala de novo", "não escutei", "não ouvi", "como ficou", "como que ficou", "me fala o que tá anotado", "o que eu já pedi", "o que que eu pedi", "lê a lista", "lê tudo", "o que tem na lista", "deixa eu conferir", "quero conferir", "pode ler pra mim",
             "lê o pedido", "quanto deu", "quanto ficou", "quanto deu tudo", "quanto ficou tudo", "qual o total", "deu quanto", "quanto vai dar", "quanto tá dando", "ficou quanto tudo", "fala mais alto", "como é que tá a lista", "não entendi repete", "me lê o que tem aí", "e aí quanto deu", "soma pra mim", "quanto é tudo", "que que você falou", "fala outra vez"],
    "<ajuda>": ["quero falar com uma pessoa", "quero falar com alguém", "chama alguém", "chama uma pessoa", "me passa pra moça da loja", "me passa pro atendente", "não estou entendendo", "não tô entendendo nada", "não sei mexer nisso", "não sei mexer nisso não", "me ajuda", "me ajuda aqui", "preciso de ajuda", "ajuda", "socorro", "quero falar com atendente", "tem alguém aí", "quero atendimento", "eu não sei usar isso",
                "prefiro falar com gente", "chama o vendedor", "chama a vendedora", "quero falar com o gerente", "como que funciona isso", "como é que usa", "como faz", "o que eu faço agora", "alô tem alguém", "tem alguém pra atender", "tem alguém que possa me atender", "não tô conseguindo", "não consigo fazer isso", "chama a moça", "chama o moço da loja", "me liga", "pede pra alguém me ligar", "quero falar com um atendente de verdade", "tem telefone aí", "você é uma pessoa", "é uma pessoa que tá falando", "tô perdida", "tô perdido"],
    "<oi>": ["oi", "olá", "bom dia", "boa tarde", "boa noite", "oi bom dia", "oi tudo bem", "tudo bem", "tudo bom", "olá boa tarde", "oi moça", "ô de casa", "alô", "opa", "oi minha filha", "bom dia meu filho", "bom dia tudo bem com você", "e aí", "oi oi", "boa tarde minha filha", "tudo bem com você", "oi boa noite", "bom dia moça como vai"],
    "<tchau>": ["obrigada", "obrigado", "muito obrigada", "muito obrigado", "tchau", "tchau obrigada", "brigada viu", "brigado", "valeu", "até logo", "até mais", "deus te abençoe", "fica com deus", "fique com deus", "deus abençoe", "deus te pague", "obrigada minha filha deus te abençoe", "vai com deus", "amém", "obrigada viu", "agradecida", "muito agradecido", "até a próxima", "tchau tchau", "um abraço", "bom trabalho pra você", "obrigada fica com deus"],
}
FORA = ["arroz", "feijão", "remédio", "sapato", "chinelo", "celular", "pilha", "vassoura", "sabão em pó", "detergente", "café", "açúcar", "pão", "leite", "carne", "frango", "tomate", "banana", "laranja lima", "caderno", "caneta", "lápis", "borracha de apagar", "guarda-chuva", "panela", "prato", "copo", "garrafa", "cadeira", "mesa", "lâmpada", "tomada", "prego",
        "parafuso", "martelo", "tinta de parede", "cimento", "ração de cachorro", "coleira", "perfume", "batom", "esmalte", "shampoo", "sabonete", "pasta de dente", "escova de dente", "toalha de banho", "travesseiro", "cobertor", "lençol", "óculos", "relógio", "carregador", "ventilador", "televisão", "rádio", "bolo", "biscoito", "refrigerante", "suco", "água mineral",
        "gás", "vela de aniversário", "balão de festa", "brinquedo", "bola", "boneca", "bicicleta", "pneu", "óleo de cozinha", "óleo de carro", "sal", "ovo", "queijo", "presunto", "margarina", "flor", "vaso de planta", "terra de planta", "mala", "mochila", "meia", "calça jeans", "camisa social", "cueca", "sutiã", "boné", "gravata", "terno", "vestido de festa", "fralda", "mamadeira", "chupeta", "livro", "bíblia", "revista"]
MEDE_FORA = ["um quilo de", "dois quilos de", "meio quilo de", "uma caixa de", "um pacote de", "um", "uma", "dois", "duas", "três", "", "um litro de", "uma garrafa de", "seis", "10"]
NADA = ["que calor hoje", "tá quente demais", "meu neto faz aniversário amanhã", "minha filha mora longe", "será que vai chover", "choveu muito ontem", "eu moro aqui perto", "minha vizinha que me falou de vocês", "vocês abrem domingo", "que horas vocês fecham", "onde fica a loja", "vocês entregam em casa", "entrega na serra", "aceita cartão", "aceita pix", "parcela em quantas vezes",
        "tem desconto", "eu costuro desde menina", "minha mãe era costureira", "antigamente era melhor", "hoje em dia tá tudo caro", "deixa eu pegar meu óculos", "peraí que o telefone tá tocando", "espera um pouquinho", "só um minuto", "calma aí", "já volto", "a panela tá no fogo", "o cachorro tá latindo", "fala com meu neto aqui", "meu marido tá me chamando", "tô com dor nas costas",
        "eu gosto muito de costurar", "faço crochê todo dia", "aprendi a bordar com a minha avó", "a loja é bonita", "tá me ouvindo", "a internet tá ruim", "meu nome é maria", "meu nome é josé", "o jogo é que horas", "que dia é hoje", "que horas são", "conta uma piada", "canta uma música", "quem descobriu o brasil", "quanto é dois mais dois", "vou na igreja domingo", "tenho três netos",
        "eu tenho oitenta anos", "tenho 72 anos", "minha máquina quebrou", "a máquina tá fazendo barulho", "não sei que cor eu quero", "não sei o tamanho", "qual você acha melhor", "qual cor combina", "tô só olhando", "depois eu vejo", "vou pensar", "deixa eu pensar um pouco", "tem estacionamento", "qual o telefone de vocês", "vocês consertam máquina", "vocês dão aula de costura", "blá blá blá", "hã", "hein", "ué"]


def solta(r):
    k = r.choice(list(SOLTAS)); t = r.choice(SOLTAS[k])
    if r.random() < .12: t += " " + r.choice(["viu", "tá", "minha filha", "meu filho", "moça", "moço"])
    return t, [k]


def fora_nada(r):
    if r.random() < .5:
        coisa = r.choice(FORA); m = r.choice(MEDE_FORA)
        if r.random() < .25: return f"{r.choice(['tem', 'vocês têm', 'vocês vendem', 'quanto é', 'quanto custa', 'você tem'])} {coisa}", ["<fora>"]
        t = " ".join(x for x in [r.choice(ABRE), r.choice(PEDE), m, coisa] if x)
        if r.random() < .3:
            it = monta_item(r); a, b = (fala_item(r, it), f"{m} {coisa}".strip())
            if r.random() < .5: return f"{r.choice(PEDE)} {a}{r.choice(LIGA)}{b}".strip(), [*fichas_item(it), "<fora>"]
            return f"{r.choice(PEDE)} {b}{r.choice(LIGA)}{a}".strip(), ["<fora>", *fichas_item(it)]
        return t, ["<fora>"]
    return " ".join(x for x in [r.choice(["", "", "", "olha", "ah", "minha filha", "ô moça", "então"]), r.choice(NADA)] if x), ["<nada>"]


# ------------------------------------------------------------------ limpeza, igual no Python e no JavaScript

def limpa(t):
    t = unicodedata.normalize("NFC", t.lower()).replace("n°", "nº")
    t = re.sub(r"(\d)\.(\d)", r"\1,\2", t)
    t = re.sub(r"(\d)\s*,\s*(\d)", r"\1§\2", t)
    t = re.sub(r"(\d)(cm|mm|m)\b", r"\1 \2", t)
    t = re.sub(r"[^\wº§]+", " ", t, flags=re.UNICODE).replace("_", " ").replace("§", ",")
    return re.sub(r"\s+", " ", t).strip()


def sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c))


def ruido(r, t):
    """O microfone erra e o dedo também."""
    if r.random() < .16: t = sem_acento(t)
    if r.random() < .12:
        ps = t.split(" "); i = r.randrange(len(ps)); w = ps[i]
        if len(w) > 3 and not w[0].isdigit():
            k = r.randrange(1, len(w) - 1); op = r.random()
            ps[i] = w[:k] + w[k + 1:] if op < .4 else w[:k] + w[k] + w[k:] if op < .7 else w[:k] + w[k + 1] + w[k] + w[k + 2:]
        t = " ".join(ps)
    if r.random() < .04:
        t = re.sub(r"\bque\b", "qui", t)
    if r.random() < .10: t = t.replace("três", "treis")
    if r.random() < .10: t = t.replace("para ", "pra ")
    elif r.random() < .10: t = t.replace("pra ", "para ").replace("pro ", "para o ")
    return t


CENAS = [(pedido, 52), (variado, 9), (tira, 6), (muda, 12), (mais_menos, 4), (preco, 6), (solta, 7), (fora_nada, 5)]


def inventa(r):
    f = r.choices([c for c, _ in CENAS], [w for _, w in CENAS])[0]
    t, s = f(r)
    return limpa(ruido(r, limpa(t))), s


if __name__ == "__main__":
    r = random.Random(7)
    for _ in range(25):
        t, s = inventa(r); print(f"{t}\n    {' '.join(s)}")
