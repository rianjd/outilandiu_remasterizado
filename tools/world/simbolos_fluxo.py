#!/usr/bin/env python3
"""Os símbolos do Fluxo: a escrita da pedra da mina, que volta nos totens das outras regiões.

Uma língua só, de traço de 1 px: anel, ponto, linha. Cada símbolo é uma máscara de 13 x 13
em tools/world/simbolos_fluxo.json (# = traço), editável à mão.

  simbolo(nome) -> matriz 13 x 13 de bool
  grava(im, nome, x, y, cor)   carimba com o meio em (x, y)
  python3 tools/world/simbolos_fluxo.py   grava images/pack/simbolos_fluxo.png + .json (branco, para tingir)
"""
import json
import os

import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.join(AQUI, "..", "..", "images", "pack")
N = 13
SIMBOLOS = {k: np.array([[c == "#" for c in lin] for lin in v])
            for k, v in json.load(open(os.path.join(AQUI, "simbolos_fluxo.json")))["simbolos"].items()}
NOMES = list(SIMBOLOS)


def simbolo(nome):
    return SIMBOLOS[nome]


def grava(im, nome, x, y, cor):
    yy, xx = np.nonzero(SIMBOLOS[nome])
    im[int(y) - N // 2 + yy, int(x) - N // 2 + xx] = (*cor, 255)[:im.shape[2]]


if __name__ == "__main__":
    lado = N + 3
    folha = np.zeros((lado, lado * len(NOMES), 4), np.uint8)
    for i, k in enumerate(NOMES):
        grava(folha, k, i * lado + lado // 2, lado // 2, (255, 255, 255))
    Image.fromarray(folha).save(os.path.join(PACK, "simbolos_fluxo.png"))
    json.dump({"res": 1, "sheet": "simbolos_fluxo.png", "source": "tools/world/simbolos_fluxo.py",
               "variants": [{"id": k, "rect": [i * lado, 0, lado, lado], "base": [lado // 2, lado // 2], "foot": [0, 0]} for i, k in enumerate(NOMES)]},
              open(os.path.join(PACK, "simbolos_fluxo.json"), "w"), indent=1)
