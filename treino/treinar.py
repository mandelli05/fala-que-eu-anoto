"""Treina o modelo na CPU com falas inventadas na hora.

    python treino/treinar.py --passos 7000
"""
import argparse
import json
import pickle
import random
import time
from pathlib import Path

import jax
import jax.numpy as jnp
import numpy as np

import falas
from bpe import Tokenizador, treinar as treinar_bpe
from modelo import Config, criar, perda

AQUI = Path(__file__).parent
SAIDA = AQUI / "saida"
PEDACOS = 512
TAMANHOS = (32, 56, 112)  # frases curtas treinam em lotes curtos, e sobra tempo


def fichas_de(tok):
    """O vocabulário inteiro: os pedaços de palavra e, depois deles, os comandos. <fim> fica por último."""
    return tok.vocab + [f for f in falas.FICHAS if f != "<fim>"] + ["<fim>"]


def codifica(tok, idc, fala, nota):
    a = [*tok.codificar(" " + fala), idc["<nota>"]]
    return a, [*(idc[f] for f in nota), idc["<fim>"]]


def junta(tok, idc, r, n):
    """Sorteia n falas e separa por tamanho."""
    baldes = {T: ([], []) for T in TAMANHOS}
    while n:
        a, b = codifica(tok, idc, *falas.inventa(r))
        for T in TAMANHOS:
            if len(a) + len(b) <= T + 1:
                linha = np.full(T + 1, idc["<fim>"], np.int16); linha[: len(a) + len(b)] = a + b
                baldes[T][0].append(linha); baldes[T][1].append(len(a)); n -= 1
                break
    return {T: (np.stack(x), np.array(y, np.int16)) for T, (x, y) in baldes.items() if x}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--passos", type=int, default=7000); a.add_argument("--lote", type=int, default=64)
    a.add_argument("--lr", type=float, default=2e-3); a.add_argument("--falas", type=int, default=450_000)
    a.add_argument("--solta", type=float, default=0.0); a.add_argument("--continuar", action="store_true")
    a = a.parse_args()
    SAIDA.mkdir(exist_ok=True)
    r = random.Random(1)

    if (SAIDA / "tokenizador.json").exists(): tok = Tokenizador.abrir(SAIDA / "tokenizador.json")
    else:
        tok = Tokenizador(*treinar_bpe("\n".join(" " + falas.inventa(r)[0] for _ in range(60_000)), PEDACOS)); tok.salvar(SAIDA / "tokenizador.json")
    vocab = fichas_de(tok); idc = {f: i for i, f in enumerate(vocab) if f.startswith("<") and i >= len(tok.vocab)}
    cfg = Config(vocab=len(vocab))
    t0 = time.time(); dados = junta(tok, idc, r, a.falas); valida = junta(tok, idc, random.Random(99), 4000)
    pesos = np.array([len(dados[T][1]) for T in TAMANHOS], float)
    print({T: len(dados[T][1]) for T in TAMANHOS}, f"{time.time() - t0:.0f}s para inventar", flush=True)

    p = criar(cfg, jax.random.PRNGKey(7)); total = sum(x.size for x in jax.tree.leaves(p))
    print(f"{total:,} parâmetros, vocabulário {cfg.vocab}", flush=True)
    quente = 200
    ritmo = lambda i: jnp.where(i < quente, a.lr * (i + 1) / quente, a.lr * (.04 + .96 * .5 * (1 + jnp.cos(jnp.pi * jnp.clip((i - quente) / (a.passos - quente), 0, 1)))))

    @jax.jit
    def passo(p, m, v, i, ids, fala, chave):  # AdamW escrito à mão
        l, g = jax.value_and_grad(perda)(p, ids, fala, cfg, chave, a.solta)
        tam = jnp.sqrt(sum((x ** 2).sum() for x in jax.tree.leaves(g)))
        g = jax.tree.map(lambda x: x * jnp.minimum(1.0, 1.0 / (tam + 1e-6)), g)
        m = jax.tree.map(lambda m, g: .9 * m + .1 * g, m, g); v = jax.tree.map(lambda v, g: .98 * v + .02 * g * g, v, g)
        lr, t = ritmo(i), i + 1
        novo = lambda x, m, v: x - lr * (m / (1 - .9 ** t) / (jnp.sqrt(v / (1 - .98 ** t)) + 1e-8) + (.05 if x.ndim > 1 else 0) * x)
        return jax.tree.map(novo, p, m, v), m, v, l

    avalia = jax.jit(lambda p, ids, fala: perda(p, ids, fala, cfg))
    def validar(p):
        s = n = 0
        for T, (x, y) in valida.items():
            for k in range(0, len(y) - 63, 64): s += float(avalia(p, x[k:k + 64].astype(np.int32), y[k:k + 64].astype(np.int32))) * 64; n += 64
        return s / n

    rng = np.random.default_rng(3); chave = jax.random.PRNGKey(0)
    m = jax.tree.map(jnp.zeros_like, p); v = jax.tree.map(jnp.zeros_like, p)
    melhor, historia, soma, ja, t0, inicio = 9e9, [], [], 0.0, time.time(), 0
    if a.continuar and (SAIDA / "estado.pkl").exists():  # o treino caiu no meio: volta do último ponto guardado
        e = pickle.load(open(SAIDA / "estado.pkl", "rb")); p, m, v, chave, historia, melhor, inicio = (e[k] for k in ("p", "m", "v", "chave", "historia", "melhor", "i"))
        rng = np.random.default_rng(3 + inicio); ja = historia[-1]["min"]; print("continua do passo", inicio, flush=True)
    for i in range(inicio, a.passos):
        T = int(rng.choice(TAMANHOS, p=pesos / pesos.sum())); x, y = dados[T]
        k = rng.integers(0, len(y), a.lote); chave, c = jax.random.split(chave)
        p, m, v, l = passo(p, m, v, i, x[k].astype(np.int32), y[k].astype(np.int32), c); soma.append(l)
        if (i + 1) % 250 == 0 or i + 1 == a.passos:
            lv, lt = validar(p), float(np.mean([float(x) for x in soma])); soma = []
            historia.append({"passo": i + 1, "treino": round(lt, 4), "validacao": round(lv, 4), "min": round(ja + (time.time() - t0) / 60, 1)})
            print(historia[-1], flush=True)
            json.dump({"config": cfg.dict(), "parametros": int(total), "falas": a.falas, "historia": historia}, open(SAIDA / "historia.json", "w"), indent=1)
            if lv < melhor:
                melhor = lv; pickle.dump({"config": cfg.dict(), "vocab": vocab, "p": jax.tree.map(np.asarray, p), "passo": i + 1}, open(SAIDA / "melhor.pkl", "wb"))
            pickle.dump({**{k: jax.tree.map(np.asarray, x) for k, x in (("p", p), ("m", m), ("v", v), ("chave", chave))}, "historia": historia, "melhor": melhor, "i": i + 1}, open(SAIDA / "estado.pkl", "wb"))


if __name__ == "__main__":
    main()
