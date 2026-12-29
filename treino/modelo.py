"""O modelo, escrito do zero em JAX: um transformer pequeno que lê a fala inteira e escreve os comandos.

A máscara é o que muda de um GPT comum. As fichas da fala se enxergam nos dois sentidos, porque o fim da frase
muda o começo ("duas brancas, não, pretas"). As fichas do comando só enxergam o que já foi escrito.
"""
from dataclasses import asdict, dataclass

import jax
import jax.numpy as jnp


@dataclass(frozen=True)
class Config:
    vocab: int
    contexto: int = 112
    camadas: int = 4
    cabecas: int = 4
    largura: int = 128
    perto: int = 24       # até quantas fichas de distância ele aprende um peso próprio

    def dict(self):
        return asdict(self)


def criar(cfg, chave):
    k = iter(jax.random.split(chave, 4 + 8 * cfg.camadas))
    d, normal = cfg.largura, lambda forma, desvio=0.02: jax.random.normal(next(k), forma) * desvio
    fundo = 0.02 / (2 * cfg.camadas) ** 0.5
    return {
        "ficha": normal((cfg.vocab, d)), "posicao": normal((cfg.contexto, d)),
        "blocos": [{
            "n1g": jnp.ones(d), "n1b": jnp.zeros(d), "n2g": jnp.ones(d), "n2b": jnp.zeros(d),
            "qkv": normal((d, 3 * d)), "qkvb": jnp.zeros(3 * d), "proj": normal((d, d), fundo), "projb": jnp.zeros(d),
            "perto": jnp.zeros((cfg.cabecas, 2 * cfg.perto + 1)),
            "sobe": normal((d, 4 * d)), "sobeb": jnp.zeros(4 * d), "desce": normal((4 * d, d), fundo), "desceb": jnp.zeros(d),
        } for _ in range(cfg.camadas)],
        "nfg": jnp.ones(d), "nfb": jnp.zeros(d),
    }


def norma(x, g, b):
    m = x.mean(-1, keepdims=True)
    return (x - m) / jnp.sqrt(((x - m) ** 2).mean(-1, keepdims=True) + 1e-5) * g + b


def aplicar(p, ids, fala, cfg, chave=None, solta=0.0):
    """ids: (lote, tempo). fala: quantas fichas de cada linha são da fala. Devolve as notas do vocabulário."""
    B, T = ids.shape
    chaves = iter(jax.random.split(chave, 1 + 2 * cfg.camadas)) if chave is not None and solta else None
    soltar = lambda x: x if chaves is None else jnp.where(jax.random.bernoulli(next(chaves), 1 - solta, x.shape), x / (1 - solta), 0)
    i = jnp.arange(T)
    dentro = i[None] < fala[:, None]
    pode = (i[None, :, None] >= i[None, None, :]) | (dentro[:, :, None] & dentro[:, None, :])
    longe = jnp.clip(i[None] - i[:, None], -cfg.perto, cfg.perto) + cfg.perto  # "duas linhas": o número que vale é o vizinho
    x = soltar(p["ficha"][ids] + p["posicao"][:T])
    for b in p["blocos"]:
        h = norma(x, b["n1g"], b["n1b"]) @ b["qkv"] + b["qkvb"]
        q, k, v = (y.reshape(B, T, cfg.cabecas, -1).transpose(0, 2, 1, 3) for y in jnp.split(h, 3, -1))
        a = q @ k.transpose(0, 1, 3, 2) / q.shape[-1] ** 0.5 + b["perto"][:, longe]
        a = jax.nn.softmax(jnp.where(pode[:, None], a, -1e9), -1)
        x = x + soltar((a @ v).transpose(0, 2, 1, 3).reshape(B, T, -1) @ b["proj"] + b["projb"])
        h = jax.nn.gelu(norma(x, b["n2g"], b["n2b"]) @ b["sobe"] + b["sobeb"], approximate=True)
        x = x + soltar(h @ b["desce"] + b["desceb"])
    return norma(x, p["nfg"], p["nfb"]) @ p["ficha"].T


def perda(p, ids, fala, cfg, chave=None, solta=0.0):
    """Só conta o que vem depois da fala: o modelo é cobrado pela anotação, não por repetir a pessoa."""
    logp = jax.nn.log_softmax(aplicar(p, ids[:, :-1], fala, cfg, chave, solta), -1)
    certo = -jnp.take_along_axis(logp, ids[:, 1:, None], -1)[..., 0]
    i = jnp.arange(ids.shape[1] - 1)[None]
    vale = (i >= fala[:, None] - 1) & (jnp.cumsum(ids[:, :-1] == cfg.vocab - 1, 1) == 0)  # da ficha <nota> até o <fim>
    return (certo * vale).sum() / vale.sum()
