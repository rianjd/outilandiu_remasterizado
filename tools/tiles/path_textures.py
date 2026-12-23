#!/usr/bin/env python3
"""Estrada de terra de cada bioma: textura contínua feita da tabela data/world/ambiente.json
("caminho": tons + marcas). Cada marca é uma operação genérica daqui; nada é de um bioma só.

Saída: images/TilesetGrass/paths_world.png, atlas 4x4 de células de 256 px periódicas, na
ordem de BIOMES (a mesma de biomes_world.png). O shader do chão recorta com trail.bin.

Uso: .venv/bin/python tools/tiles/path_textures.py
"""
import json
import os

import numpy as np
from PIL import Image

import biome_textures as B

B.SIZE = S = 256
TABELA = os.path.join(B.ROOT, "data", "world", "ambiente.json")
OUT = os.path.join(B.ROOT, "images", "TilesetGrass", "paths_world.png")


def cor(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def pedrinhas(img, rng, n, clara, escura):
    B.scatter(img, rng, n, lambda im, x, y: B.dot(im, x, y, B.pebble(cor(clara), cor(escura))[:B.um(rng, [2, 3, 4, 4])]), 5)


def folhas(img, rng, n, cores):
    B.scatter(img, rng, n, lambda im, x, y: B.put(im, B.um(rng, B.LEAVES), x, y, [cor(c) for c in cores]), 9)


def tufos(img, rng, n, cores):
    B.tufos(img, rng, n, [cor(c) for c in cores], 30)


def pocas(img, rng, n, funda, beira):
    """mancha de terra encharcada"""
    f = B.faixa(B.torto(n, rng, 22))
    img[f > .87], img[f > .91] = cor(beira), cor(funda)


def pegadas(img, rng, n, funda, beira):
    """passos aos pares, em qualquer rumo"""
    def par(im, x, y):
        h = rng.random() * 2 * np.pi
        dx, dy = np.cos(h), np.sin(h)
        for i in range(int(rng.integers(3, 7))):
            lado = 2.6 if i % 2 else -2.6
            a, b = int(x + dx * i * 6 - dy * lado), int(y + dy * i * 6 + dx * lado)
            B.dot(im, a, b, [(i_, j, cor(funda)) for i_ in (0, 1) for j in (0, 1, 2)] + [(0, 3, cor(beira)), (1, 3, cor(beira))])
    B.scatter(img, rng, n, par, 30)


def ossos(img, rng, n, claro, escuro):
    def osso(im, x, y):
        k = int(rng.integers(4, 8))
        B.dot(im, x, y, [(i, 1, cor(escuro)) for i in range(k)] + [(i, 0, cor(claro)) for i in range(k)]
              + [(e, d, cor(claro)) for e in (0, k - 1) for d in (-1, 1)])
    B.scatter(img, rng, n, osso, 40)


def tabuas(img, rng, n, cores):
    """pranchas atravessadas meio enterradas na lama"""
    e, m, c = [cor(v) for v in cores]
    def tabua(im, x, y):
        w, alto = int(rng.integers(18, 32)), int(rng.integers(4, 6))
        tom = [m, tuple(int(v * .9) for v in m), tuple(int(v * 1.08) for v in m)][int(rng.integers(3))]
        for i in range(w):
            d = int(round((i - w / 2) * .06 * (1 if x % 2 else -1)))
            falta = int(rng.random() < .3 and (i < 2 or i > w - 3))
            for j in range(alto):
                if not falta:
                    B.dot(im, x + i, y + j + d, [(0, 0, c if j == 0 else e if j == alto - 1 or (j == 2 and (i * 7 + x) % 11 < 5) else tom)])
    B.scatter(img, rng, n, tabua, 34)


MARCAS = {f.__name__: f for f in (pedrinhas, folhas, tufos, pocas, pegadas, ossos, tabuas)}


def textura(linha, rng):
    e, m, c = (np.array(cor(v)) for v in linha["tons"])
    tons = [(e + (m - e) * .35), m, (c + (m - c) * .35)]            # manchas discretas: quem aparece é o caminho
    img = B.paint(np.digitize(B.faixa(B.torto(7, rng, 24)) + (B.pnoise(64, rng) - .5) * .12, (.27, .76)), tons)
    for nome, *args in linha["marcas"]:
        MARCAS[nome](img, rng, *args)
    return img


def main():
    B.load_stamps()
    t = json.load(open(TABELA))["biomas"]
    atlas = np.zeros((S * 4, S * 4, 3), np.uint8)
    for i, b in enumerate(B.BIOMES):
        atlas[i // 4 * S:i // 4 * S + S, i % 4 * S:i % 4 * S + S] = textura(t[b]["caminho"], np.random.default_rng(900 + i))
    Image.fromarray(atlas).save(OUT, optimize=True)
    print("->", OUT)


if __name__ == "__main__":
    main()
