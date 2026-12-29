"""Leva o modelo treinado para o navegador: pesos em int8, com uma escala por linha, e um JSON com o resto.

Guarda também as notas de uma frase, calculadas aqui no Python, para o teste do JavaScript comparar.
"""
import json
import pickle
from pathlib import Path

import jax.numpy as jnp
import numpy as np

import falas
from bpe import Tokenizador
from modelo import Config, aplicar
from treinar import PEDACOS

AQUI = Path(__file__).parent
MODELO = AQUI.parent / "modelo"


def main():
    d = pickle.load(open(AQUI / "saida" / "melhor.pkl", "rb"))
    cfg, p, tok = Config(**d["config"]), d["p"], Tokenizador.abrir(AQUI / "saida" / "tokenizador.json")
    historia = json.load(open(AQUI / "saida" / "historia.json"))
    planos = {"ficha": p["ficha"], "posicao": p["posicao"], "nfg": p["nfg"], "nfb": p["nfb"]}
    for i, b in enumerate(p["blocos"]):
        planos.update({f"b{i}.{k}": v for k, v in b.items()})

    mapa, pedacos, inicio, volta = [], [], 0, {}
    for nome, w in planos.items():
        w = np.asarray(w, np.float32)
        if w.ndim == 1:
            bruto, tipo, volta[nome] = w.tobytes(), "f32", w
        else:
            escala = np.maximum(np.abs(w).max(1), 1e-9) / 127
            q = np.clip(np.round(w / escala[:, None]), -127, 127).astype(np.int8)
            bruto, tipo, volta[nome] = escala.astype(np.float32).tobytes() + q.tobytes(), "int8", (q * escala[:, None]).astype(np.float32)
        bruto += b"\0" * (-len(bruto) % 4)
        mapa.append({"nome": nome, "forma": list(w.shape), "tipo": tipo, "inicio": inicio}); pedacos.append(bruto); inicio += len(bruto)
    MODELO.mkdir(exist_ok=True); (MODELO / "modelo.bin").write_bytes(b"".join(pedacos))
    json.dump({"config": cfg.dict(), "bytes": inicio, "parametros": historia["parametros"], "falas": historia["falas"], "minutos": historia["historia"][-1]["min"], "pedacos": len(tok.vocab),
               "mapa": mapa, "vocab": d["vocab"], "fusoes": tok.fusoes}, open(MODELO / "modelo.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    pq = {k: volta[k] for k in ("ficha", "posicao", "nfg", "nfb")}
    pq["blocos"] = [{k: volta[f"b{i}.{k}"] for k in b} for i, b in enumerate(p["blocos"])]
    fala = "ô moça me vê duas linha branca não preta e um zíper de vinte centímetros"
    ids = [*tok.codificar(" " + falas.limpa(fala)), d["vocab"].index("<nota>")]
    notas = np.asarray(aplicar(pq, jnp.array([ids]), jnp.array([len(ids)]), cfg))[0, -1]
    json.dump({"fala": fala, "ids": [int(i) for i in ids], "notas": [round(float(x), 5) for x in notas]}, open(AQUI.parent / "testes" / "referencia.json", "w"), ensure_ascii=False)
    print(f"passo {d['passo']} | {inicio / 1e6:.2f} MB | {historia['parametros']:,} parâmetros")


if __name__ == "__main__":
    main()
