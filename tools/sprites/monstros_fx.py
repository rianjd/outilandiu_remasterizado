#!/usr/bin/env python3
"""Efeitos dos especiais do lote 1, esculpidos com o mesmo motor e as mesmas cores dos bichos.

Cada efeito devolve [(duração em quadros, imagem)], com o chão em (OX, OY). `volta` = quadros que repetem enquanto dura.
Uso: python tools/sprites/monstros_fx.py <pasta>
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image

import monstros as M
from monstros_motor import Bicho

W, H, OX, OY = 64, 64, 32, 44
sen, cos = math.sin, math.cos
BRASEIRO = ((96, 62, 60), (68, 44, 50), (48, 32, 42), (36, 26, 36))


def tela():
    b = Bicho("down", 0.6, W, H, OX, OY)
    b.macio = {}
    return b


def lingua(b, x, z, alto, larg, mat, nome, t, h0=0.0, tomba=0.0):
    """Língua de fogo: base larga e calma, ponta que torce."""
    v = 0.9 * sen(t * 2 * math.pi + x)
    b.cadeia([(x, z, h0, larg), (x + tomba * 0.4 + v * 0.4, z, h0 + alto * 0.45, larg * 0.72), (x + tomba + v, z, h0 + alto, 0.35)], mat, nome)


def brasa():
    """Rastro da salamandra: o chão pega fogo, arde e esfria até virar mancha de cinza."""
    rng, out = random.Random(4), []
    carvao = [(rng.uniform(-7, 7), rng.uniform(-5, 5), rng.uniform(1.4, 2.6)) for _ in range(9)]
    for k in range(12):
        b, t = tela(), k / 6
        vivo = 1.0 if k < 8 else 1 - (k - 7) / 4.5                            # 0-1 acende, 2-7 arde (volta), 8-11 esfria
        nasce = (0.5, 0.85)[k] if k < 2 else 1
        for i, (x, z, e) in enumerate(carvao):
            e *= nasce * (1 if k < 9 else 0.82 if k < 11 else 0.6)
            aceso = (i * 0.37 + 0.15 * sen(2 * math.pi * t + i)) % 1 < 0.62 * vivo
            b.massa((x, z, 0.2), (e, e, 0.9), M.L_FOGO if aceso else BRASEIRO, f"c{i % 3}")
        for i, (x, z, a) in enumerate(((-4.5, 1, 8), (0.5, -2, 12), (4.5, 1.5, 9), (-1, 3.5, 7))):
            a *= nasce * vivo * (1 + 0.28 * sen(2 * math.pi * t + i * 2.1))
            if a > 2.5:
                lingua(b, x, z, a, 1.9 * (0.6 + 0.4 * vivo), M.CHAMA, f"f{i}", t + i * 0.3)
                b.cadeia([(x, z + 0.5, 0.6, 1.0), (x + 0.3, z + 0.5, a * 0.4, 0.5)], M.L_FOGO, f"m{i}", b=1)
        out.append((1, b))
    return out, (2, 7), 10


def fatuo():
    """O que o sapo cospe: bola de fogo-fátuo com a cauda para cima, sempre mexendo. Quica no chão."""
    out = []
    for k in range(6):
        b, t = tela(), k / 6
        e = 1 + 0.10 * sen(2 * math.pi * t)
        b.massa((0, 0, 7), (4.6 * e, 4.6, 4.4 / e), M.L_FATUO, "bola")
        for i, x in enumerate((-2.4, 0.2, 2.6)):
            lingua(b, x, 0, (5, 9, 6)[i] * (1 + 0.3 * sen(2 * math.pi * t + i * 2.2)), 1.9, M.L_FATUO, "bola", t + i * 0.33, 8.0, x * 0.4)
        b.px((1.5, 5, 7), M.PRETO, 1, folga=20)                                # dois vãos escuros: quase uma cara
        b.px((-1.5, 5, 7), M.PRETO, 1, folga=20)
        out.append((1, b))
    return out, (0, 5), 12


def fatuo_estoura():
    """Bate e se parte em fogos menores que se arrastam pelo chão (o alvo fica lento)."""
    out = []
    for k in range(7):
        b, t = tela(), k / 7.5
        r = 13 * (1 - (1 - t) ** 2.2)
        n = 7
        if k == 0:
            b.massa((0, 0, 4), (8, 6, 6.5), M.L_FATUO, "clarao")
        for i in range(n):
            a = 2 * math.pi * i / n + 0.3
            e = (2.6 + (i % 3) * 0.5) * (1 - t) ** 0.6 * (0.8 if k == 0 else 1)
            if e < 0.5:
                continue
            x, z, h = cos(a) * r, sen(a) * r, 5.0 * sen(math.pi * min(1, t * 1.6)) * (1 if i % 2 else 0.6)
            b.massa((x, z, h + e), (e, e, e), M.L_FATUO, f"g{i}")
            lingua(b, x, z, e * 2.3, e * 0.8, M.L_FATUO, f"g{i}", t + i * 0.2, h + e, cos(a) * -2)
        out.append((1, b))
    return out, None, 14



def cristal(var=0):
    """Cristal que o urso arranca do chão: a terra racha acesa, a lança passa do ponto, segura, apaga e se esfarela."""
    rng = random.Random(11 + var)
    lancas = [(0, 0, 1.0, 21, 3.4)] + [(rng.choice((-1, 1)) * rng.uniform(3.5, 5.5), rng.uniform(-2, 3), 1, rng.uniform(9, 14), rng.uniform(2.0, 2.7)) for _ in range(3)]
    out = []
    #        racha  sobe   passa  assenta segura segura apaga  racha  cai    pó
    fases = ((0.0, 1), (0.6, 1), (1.18, 1), (1.0, 1), (1.0, 1), (1.0, 0.6), (0.98, 0), (0.70, 0), (0.38, 0), (0.0, 0))
    for k, (g, luz) in enumerate(fases):
        b = tela()
        mat = M.L_CRISTAL_CHEIO if luz == 1 else M.CRISTAL if luz else M.tons(M.CRISTAL, M.MORTO, 0.55)
        for i, (x, z, _, alto, e) in enumerate(lancas):
            d = 0.16 * (1 if x > 0 else -1 if x else (0.4 if var else -0.4))
            if g:
                b.osso((x, z, -1), (x + alto * g * d * (1.6 if i else 0.5), z, alto * g), e * (0.7 + 0.3 * min(1, g)), 0.45, mat, f"l{i}")
                b.macio[f"l{i}"] = 0
        for i in range(7):                                                   # torrões e lascas em volta
            a = 2 * math.pi * i / 7 + var
            r = 6.5 + (i % 3) * 1.4 + (0 if k < 7 else (k - 6) * 1.2)
            e = (1.6 if i % 2 else 1.2) * (0.7 if k == 0 else 1 if k < 8 else 0.75 if k == 8 else 0.55)
            b.massa((cos(a) * r, sen(a) * r * 0.8, 0.3 + (3.0 if k == 1 else 1.5 if k == 2 else 0) * (i % 2)), (e, e, e * 0.8), M.MORTO if k > 6 and i % 2 else BRASEIRO, f"t{i % 3}")
        if k == 0:
            b.linha([(-7, 1, 0.4), (-3, -1, 0.4), (0, 1, 0.4), (4, -1, 0.4), (7, 1, 0.4)], M.L_CRISTAL, 0, folga=20)
        out.append(((1, 0.7, 1, 1.2, 3, 2, 1.4, 1, 1, 1.4)[k], b))
    return out, None, 12


def ferroada():
    """O ferrão crava: estrela de luz no chão, fagulhas que saltam e a areia vira vidro quente que esfria."""
    out = []
    for k in range(8):
        b, t = tela(), k / 7
        poca = (0.5, 1, 1, 0.95, 0.9, 0.85, 0.75, 0.6)[k]
        b.massa((0, 0, 0.1), (8.5 * poca, 7.0 * poca, 0.7), M.L_BRASA if k < 3 else M.L_FOGO if k < 5 else BRASEIRO, "poca")
        if k in (5, 6):
            b.massa((0.5, 0.5, 0.2), (4.0 - (k - 5) * 1.6, 3.2 - (k - 5) * 1.3, 0.9), M.L_FOGO, "miolo")
        if k < 3:                                                            # um quadro de estrela, dois de labareda
            for i in range(8):
                a = 2 * math.pi * i / 8 + (0.2 if k else 0)
                r = ((13, 9)[i % 2] if k == 0 else (9, 12)[i % 2] * (1 - k * 0.15))
                b.osso((cos(a) * 2, sen(a) * 2, 1.5), (cos(a) * r, sen(a) * r * 0.8, 1.5 + (5 + i % 3 * 2) * k), 1.9 - k * 0.4, 0.35, M.L_BRASA, f"r{i}")
        for i in range(9):                                                   # fagulhas com peso
            a, v, sobe = 2 * math.pi * i / 9, 13 + i % 4 * 3, 24 + i % 3 * 8
            h = 1 + sobe * t - 34 * t * t
            if 0 < k < 7 and h > 0:
                b.px((cos(a) * v * t + 0.5, sen(a) * v * t, h), M.L_BRASA if k < 4 else M.L_FOGO, 0 if k < 4 else 1, folga=30)
        out.append(((0.8, 1, 1, 1, 1.4, 1.8, 2, 2)[k], b))
    return out, None, 14


FX = dict(brasa=brasa, fatuo=fatuo, fatuo_estoura=fatuo_estoura, cristal=cristal, cristal_b=lambda: cristal(1), ferroada=ferroada)


def pronto(nome):
    q, volta, fps = FX[nome]()
    return [(d, Image.fromarray(b.fim())) for d, b in q], volta, fps


if __name__ == "__main__":
    pasta = sys.argv[1]
    os.makedirs(pasta, exist_ok=True)
    todos = {n: pronto(n) for n in FX}
    col = max(len(q) for q, _, _ in todos.values())
    im, anims = Image.new("RGBA", (W * col, H * len(todos))), {}
    for r, (n, (q, volta, fps)) in enumerate(todos.items()):
        for k, (_, i) in enumerate(q):
            im.paste(i, (W * k, H * r))
        anims[n] = dict(row=r, frames=len(q), fps=fps, loop=volta == (0, len(q) - 1), times=[d for d, _ in q], **({"volta": volta} if volta else {}))
    im.save(os.path.join(pasta, "fx_lote1.png"), optimize=True)
    json.dump(dict(id="fx_lote1", cell=[W, H], anchor=[OX, OY], anims=anims, generated_by="tools/sprites/monstros_fx.py"), open(os.path.join(pasta, "fx_lote1.json"), "w"))
