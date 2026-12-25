#!/usr/bin/env python3
"""Folhas de animação dos monstros e animais (receitas em monstros.py), em 8 direções, no formato de SpriteLibrary.gd.

Uma ação é uma lista de quadros (duração, pose). O pé que está no chão recua na velocidade do jogo ("passada" px/s), o golpe
acerta em "hit", e a sombra sai do próprio corpo: por quadro [x, y, raio maior, raio menor, giro, altura no ar], a partir do pé.
Especial: linha própria. Preparo que segura (o corpo recolhe e a magia acende), golpe num quadro só, recuperação pesada.
Uso: python tools/sprites/monstros_anim.py <pasta> [id ...]      (id:comum = a versão sem magia)
"""
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image

import monstros as M
from monstros_motor import giro

DIRS = ("down", "down_left", "left", "up_left", "up", "up_right", "right", "down_right")
PI2 = 2 * math.pi
sen, cos = math.sin, math.cos


# ─── Poses ───────────────────────────────────────────────────────────────────
def vai(a, b, t):
    """Pose a caminho de b (o que falta em uma vale o de repouso)."""
    o = {}
    for k in {**a, **b}:
        x, y = a.get(k, M.BASE[k]), b.get(k, M.BASE[k])
        if k == "pes":
            x, y = [list(v) + [(0, 0, 0)] * (8 - len(v)) for v in (x, y)]
            o[k] = [tuple(p + (q - p) * t for p, q in zip(u, v)) for u, v in zip(x, y)]
        elif isinstance(x, (tuple, list)) or isinstance(y, (tuple, list)):
            x, y = [tuple(v) + (0,) * (6 - len(v)) for v in (x, y)]
            o[k] = tuple(p + (q - p) * t for p, q in zip(x, y))
        else:
            o[k] = x + (y - x) * t
    return o


def pousa(t, fase, duty, A, alto):
    """Um pé: no chão recua a velocidade constante; no ar volta por cima."""
    u = (t - fase) % 1
    if u < duty:
        return (0, A * (1 - 2 * u / duty), 0)
    w = (u - duty) / (1 - duty)
    return (0, -A + 2 * A * w * w * (3 - 2 * w), alto * sen(math.pi * w))


def monte(t, centro, larg):
    d = abs((t - centro + 0.5) % 1 - 0.5) / larg
    return 0.5 + 0.5 * cos(math.pi * d) if d < 1 else 0.0


def ciclo(n, fn):
    return [(1, fn(k / n)) for k in range(n)]


def respira(alto=1.0, **leva):
    """Parado: enche, segura, esvazia. leva = o que acompanha o fôlego."""
    return [(d, dict(sobe=alto * k, **{a: (tuple(x * k for x in v) if isinstance(v, tuple) else v * k) for a, v in leva.items()}))
            for d, k in ((2, 0.0), (1, 0.5), (1.8, 1.0), (1, 0.5))]


# ─── Quadrúpedes (javali, urso) ──────────────────────────────────────────────
def anda4(A, alto, bob=0.5, cab=0.05, n=8):
    f = (0.75, 0.25, 0.5, 0.0)                                              # pés de trás no chão nos quadros 0 e n/2
    return ciclo(n, lambda t: dict(pes=[pousa(t, k, 0.66, A, alto) for k in f], sobe=bob * cos(2 * PI2 * t + 0.6),
                                   tronco=(0, 0.035 * sen(PI2 * t), 0.03 * sen(PI2 * t), 0, 0, 0), cab=(0, 0, 0, cab * cos(2 * PI2 * t), 0, 0)))


def galopa(A, alto, pulo, pitch, cab=0.0, n=8, **mais):
    """Trás, trás, frente, frente, e o corpo recolhido no ar."""
    f = (0.52, 0.42, 0.10, 0.0)

    def q(t):
        g = pitch * sen(PI2 * (t - 0.08))
        ar = pulo * (monte(t, 0.90, 0.16) + 0.45 * monte(t, 0.36, 0.12))
        return dict(pes=[pousa(t, k, 0.30, A, alto) for k in f], mundo=(0, 0, 0, 0, 0, ar), tronco=(g, 0, 0, 0, 0, -0.8), cab=(0, 0, 0, cab - g * 0.7, 0, 0), **mais)
    return ciclo(n, q)


def apanha4(k=1.0):
    d = dict(tronco=(0.13 * k, 0.10, 0.10, 0, -3.5 * k, -0.6), cab=(0, -1.0, 0, 0.30, 0.45, 0.1), pes=[(0, -1, 0), (0, 2, 1.5), (0, -2, 0), (0, -2, 0)], boca=0.5)
    return [(1, d), (1.4, vai(d, {}, 0.25)), (1.2, vai(d, {}, 0.7))]


def freia4(k=1.0):
    """Fim da corrida: as patas da frente fincam, o corpo senta para trás e volta. Serve para o comum também."""
    f = dict(tronco=(0.07 * k, 0, 0, 0, -4.5, -2.2), cab=(0, 0, 0, 0.16, 0, 0), pes=[(1.5, 8, 0), (-1.5, 6, 0), (0, 5, 0), (0, 6, 0)])
    s = dict(tronco=(-0.07 * k, 0, 0, 0, 1.5, -1.2), cab=(0, 0, 0, -0.10, 0, 0), pes=[(0, 3, 0), (0, 2, 0), (0, 2, 0), (0, 2, 0)])
    return [(1, vai({}, f, 0.7)), (1.6, f), (1, vai(f, s, 0.6)), (1.2, s), (1, vai(s, {}, 0.6))]


def morre4(w, alto, mole=1.0):
    """Joelhos da frente cedem, o corpo tomba de lado com um quique e as pernas esticam."""
    lado = lambda g, dh=0.0: (0, g, 0, -(w + alto) * 0.55 * sen(g), 0, dh)
    enc = [(-1, -4, 1.5), (-1, -3, 1.0), (0, 2, 0), (0, 2, 0)]
    sol = [(0, 7, 0), (0, 4, 0), (0, -5, 0), (0, -8, 0)]                       # caído, as pernas se abrem para a frente e para trás
    dor = dict(tronco=(0.16, 0.08, 0, 0, -2, 0), cab=(0, 0, 0, 0.45, 0.3, 0), boca=0.8)
    cede = dict(tronco=(-0.20, 0.05, 0, 0, 1, -3.0), cab=(0, 0, 0, -0.35, 0.1, 0), pes=enc, boca=0.4, apaga=0.35)
    v = lambda g, c, a, dh=0.0, ps=sol: dict(mundo=lado(g, dh), cab=(0, 0, 0, c, 0, 0.1), pes=ps, tronco=(-0.05 * mole, 0, 0, 0, 0, 0), apaga=a, boca=0.35)
    return [(1.2, dor), (1, vai(dor, cede, 0.6)), (1.6, cede), (0.8, v(0.42, -0.30, 0.5, 0, enc)), (0.8, v(1.05, 0.12, 0.6)),
            (1.4, v(1.62, 0.22, 0.8)), (1, v(1.48, 0.02, 0.9, 1.0)), (1.4, v(1.56, -0.12, 1.0)), (4, v(1.56, -0.16, 1.0, -0.3))]


def javali():
    rec = dict(tronco=(-0.10, 0, 0, 0, -3.5, -1.2), cab=(0, -1, -0.5, -0.38, 0, 0), pes=[(0, 2, 0), (0, 2, 0), (0, 0, 0), (0, 0, 0)])
    gol = dict(tronco=(0.13, 0, 0, 0, 6.5, 0.6), cab=(0, 2.0, 1.0, 0.62, 0, 0), pes=[(0, 7, 0), (0, 6, 1.5), (0, -1, 0), (0, 1, 0)])
    # especial: raspa o chão, os espinhos se abrem em brasa; sai num bote esticado e corre em linha
    arma = dict(tronco=(-0.17, 0, 0, 0, -5.5, -2.4), cab=(0, -1.5, -1, -0.55, 0, 0), pes=[(1, 4, 0), (-1, 3, 0), (0, 1, 0), (0, 1, 0)], luz=1.0)
    raspa = vai(arma, dict(arma, pes=[(1, 4, 0), (-1, 7, 4), (0, 1, 0), (0, 1, 0)]), 1)
    raspa2 = dict(arma, pes=[(1, 4, 0), (-1, -4, 0.5), (0, 1, 0), (0, 1, 0)])
    bote = dict(mundo=(0.10, 0, 0, 0, 4, 5.0), tronco=(0.02, 0, 0, 0, 2, 0), cab=(0, 2.5, 0, -0.10, 0, 0), pes=[(0, 11, 5), (0, 9, 6), (0, -10, 1), (0, -12, 1.5)], luz=1.0)
    freia = dict(tronco=(-0.06, 0, 0, 0, -4, -2.4), cab=(0, 0, 0, 0.32, 0, 0), pes=[(1.5, 7, 0), (-1.5, 6, 0), (0, 4, 0), (0, 5, 0)], luz=0.8)
    sac = lambda y, r: dict(tronco=(0, r, 0, 0, -1, -0.8), cab=(0, 0, 0, -0.1, y, r * 2), luz=0.25)
    return dict(
        idle=(4, True, respira(0.9, cab=(0, 0, -0.4, -0.05))),
        walk=(10, True, anda4(6.2, 3.2, 0.5, 0.06), (6.2, 0.66)),
        run=(14, True, galopa(10.5, 5.0, 3.0, 0.15), (10.5, 0.30)),
        freia=(11, False, freia4()),
        attack=(12, False, [(1, vai({}, rec, 0.5)), (1, rec), (3, vai(rec, dict(rec, cab=(0, -1.5, -1, -0.5, 0, 0)), 1)), (0.7, vai(rec, gol, 0.45)), (2, gol), (1.4, vai(gol, {}, 0.3)),
                            (1.2, vai(gol, {}, 0.65)), (1, vai(gol, {}, 0.9))], 0, 4),
        special=(10, False, [(1, vai({}, arma, 0.45)), (1.4, vai(raspa, arma, 0.3)), (1, raspa2), (1.4, raspa), (1, raspa2), (4, arma), (1.6, bote)], 0, 6),
        special_vai=(16, True, galopa(12.5, 5.0, 3.2, 0.13, cab=-0.30, luz=1.0), (12.5, 0.30)),
        special_fim=(10, False, [(1.4, freia), (1.4, vai(freia, dict(freia, tronco=(-0.10, 0, 0, 0, -5, -3)), 1)), (1, sac(0.5, 0.12)), (1, sac(-0.5, -0.12)), (1, sac(0.35, 0.08)), (1.6, vai(sac(0, 0), {}, 0.5))]),
        hurt=(10, False, apanha4()),
        death=(9, False, morre4(7, 13)))


def urso():
    ei, pf = M.ESPECIES["urso"]["garupa"], [np.array((7.0 * l, 7.6, 4.0)) for l in (1, -1)]

    def ergue(ang, extra, h=0.0, z=0.0):
        """O tronco sobe em cima das patas de trás; as da frente vão com ele."""
        R, t = giro(ang, 0, 0, ei, (0, z, h))
        return dict(tronco=(ang, 0, 0, 0, z, h), pes=[tuple(R @ q + t - q + np.array((e[0] * l, e[1], e[2]))) for q, l, e in zip(pf, (1, -1), extra)] + [(0.5, 1, 0), (-0.5, 1, 0)])
    pat = dict(tronco=(0.24, 0.14, 0.26, 0, -3.5, 1.0), cab=(0, 0, 0, 0.0, 0.05, 0), pes=[(1, 1, 0), (-13, 9, 23), (0, 0, 0), (0, 0, 0)], boca=0.4)
    gol = dict(tronco=(-0.08, -0.08, -0.28, 0, 6, -2), cab=(0, 0, 1, 0.12, 0.25, 0), pes=[(1, 3, 0), (-13, 21, 9), (0, -1, 0), (0, 0, 0)], boca=1.0)
    fim = dict(tronco=(-0.10, 0, -0.12, 0, 4, -2), cab=(0, 1, -1, -0.12, 0, 0), pes=[(1, 3, 0), (3, 9, 0), (0, -1, 0), (0, 0, 0)], boca=0.3)
    # especial: ergue-se, os cristais crescem acesos; cai com as duas patas
    meio = dict(ergue(0.45, ((0, 1, 1), (0, 1, 1))), cab=(0, 0, 0, -0.25, 0, 0), luz=0.4, boca=0.2)
    alto = dict(ergue(1.02, ((3, 7, 6), (3, 7, 6)), 2.0), cab=(0, 0, 0, -0.50, 0, 0), luz=1.0, boca=1.0)
    alto2 = dict(ergue(1.12, ((4, 6, 10), (4, 6, 10)), 2.5, -1), cab=(0, 0, 0, -0.42, 0, 0), luz=1.0, boca=1.0)
    cai = dict(ergue(0.35, ((2, 11, 7), (2, 11, 7)), 2.0, 3), cab=(0, 0, 0, -0.35, 0, 0), luz=1.0, boca=0.8)
    bate = dict(tronco=(-0.20, 0, 0, 0, 6, -4.5), cab=(0, 1, -1, -0.25, 0, 0), pes=[(3, 8, 0), (-3, 8, 0), (1, -1, 0), (-1, -1, 0)], luz=1.0, boca=0.6)
    afunda = dict(bate, tronco=(-0.16, 0, 0, 0, 5, -5.2), luz=0.5, boca=0.2)
    return dict(
        idle=(4, True, respira(1.1, cab=(0, 0, -0.5, -0.05))),
        walk=(9, True, anda4(6.4, 3.4, 0.6, 0.06), (6.4, 0.66)),
        run=(12, True, galopa(10.0, 5.5, 3.2, 0.13), (10.0, 0.30)),
        freia=(10, False, freia4(0.9)),
        attack=(12, False, [(1, vai({}, pat, 0.4)), (1, vai({}, pat, 0.8)), (3.4, pat), (0.8, vai(pat, gol, 0.55)), (2, gol), (1.4, fim), (1.4, vai(fim, {}, 0.35)), (1.2, vai(fim, {}, 0.75))], 0, 4),
        special=(10, False, [(1.2, vai({}, dict(tronco=(-0.06, 0, 0, 0, -2, -2), luz=0.2), 1)), (1, meio), (1.2, alto), (4, alto2), (0.7, cai), (2.4, bate), (2, afunda), (1.6, vai(afunda, {}, 0.4)), (1.4, vai(afunda, {}, 0.8))], 0, 5),
        hurt=(10, False, apanha4(0.8)),
        death=(8, False, morre4(9, 17)))


# ─── Os outros ───────────────────────────────────────────────────────────────
def escorpiao():
    f = [0.0, 0.5, 0.5, 0.0, 0.0, 0.5, 0.5, 0.0]                             # quatro e quatro
    anda = lambda A, h, bx, n=8, **m: ciclo(n, lambda t: dict(pes=[pousa(t, k, 0.55, A, h) for k in f], sobe=bx + 0.4 * cos(2 * PI2 * t), cauda=0.09 * sen(PI2 * t) + m.get("cauda", 0),
                                                              cab=(0, m.get("z", 0) + 0.8 * sen(PI2 * t), 0), tronco=(0, 0.04 * sen(PI2 * t), 0, 0, 0, 0)))
    # o corpo recua e senta por cima das patas fincadas, pinças abertas e altas; depois passa inteiro por cima delas
    arma = dict(cab=(0, -8, 5.0), boca=3.2, tronco=(0.16, 0, 0, 0, -8, 0.5), cauda=-0.55, pes=[(0, 7, 0)] * 8)
    fecha = dict(cab=(0, 9, 0.5), boca=-0.9, tronco=(-0.08, 0, 0, 0, 9, -0.5), cauda=0.15, pes=[(0, -6, 0)] * 8)
    # especial: a cauda recua toda, o ferrão incha de luz; desce por cima da cabeça e crava
    prep = dict(cauda=-1.0, luz=1.0, sobe=-1.6, tronco=(-0.15, 0, 0, 0, -3, 0), cab=(0, -4, 0), boca=1.6, pes=[(1.5, 0, 0), (-1.5, 0, 0)] * 4)
    crava = dict(cauda=1.0, luz=1.0, sobe=-0.6, tronco=(-0.06, 0, 0, 0, 3.5, 0), cab=(0, -6, 0), boca=1.8, pes=[(1.5, 1, 0), (-1.5, 1, 0)] * 4)
    # morte de bicho de casca: um espasmo, vira de costas e as pernas se fecham sobre a barriga
    fecha_p = lambda k: [((-11 if i % 2 == 0 else 11) * k, 0, -3.5 * k) for i in range(8)]
    vira = lambda g, c, k, a, h=0.0: dict(mundo=(0, g, 0, 0, 0, h), cauda=c, pes=fecha_p(k), apaga=a, cab=(0, -3 * k, 0), boca=0.6)
    return dict(
        idle=(4, True, respira(0.8, cauda=-0.10, boca=0.35)),
        walk=(12, True, anda(4.4, 3.0, 0.0), (4.4, 0.55)),
        run=(24, True, anda(7.0, 3.6, -0.8, cauda=-0.18, z=-3), (7.0, 0.55)),
        attack=(12, False, [(1, vai({}, arma, 0.35)), (1, vai({}, arma, 0.75)), (3.4, arma), (0.6, vai(arma, dict(fecha, boca=2.6), 0.6)), (2, fecha), (1.2, vai(fecha, {}, 0.25)), (1, vai(fecha, {}, 0.6)), (1, vai(fecha, {}, 0.9))], 0, 4),
        special=(10, False, [(1, vai({}, prep, 0.4)), (1, vai({}, prep, 0.8)), (1.4, prep), (4, dict(prep, cauda=-1.08, sobe=-2.0)), (0.7, vai(prep, crava, 0.62)), (3, crava), (1.6, dict(crava, cauda=0.92, luz=0.5)),
                             (1.4, vai(crava, {}, 0.45)), (1.2, vai(crava, {}, 0.8))], 0, 5),
        hurt=(10, False, [(1, dict(tronco=(0.08, 0.12, 0.12, 0, -4, 0), cauda=-0.4, cab=(0, -4, 1), boca=0.6)), (1.3, dict(tronco=(0.04, 0.06, 0.06, 0, -2.5, 0), cauda=-0.2, cab=(0, -2, 0))), (1.2, dict(tronco=(0, 0, 0, 0, -0.8, 0)))]),
        death=(9, False, [(1.2, dict(tronco=(0.16, 0.15, 0, 0, -4, 0), cauda=-0.8, luz=0.8, boca=2.2, cab=(0, -4, 3))), (1, vira(0.5, 0.0, -0.1, 0.2, 2.0)), (0.8, vira(1.5, 2.2, 0.1, 0.4, 6.0)), (0.8, vira(2.7, 2.7, 0.2, 0.6, 3.0)),
                          (1.2, vira(3.3, 3.0, 0.35, 0.7)), (1, vira(3.05, 3.0, 0.55, 0.8, 0.5)), (1.2, vira(3.14, 3.0, 0.95, 0.9)), (1, vira(3.14, 3.0, 0.80, 1.0)), (4, vira(3.14, 3.0, 1.0, 1.0))]))


def sapo():
    agacha = dict(tronco=(-0.04, 0, 0, 0, -1.5, -1.6), papo=0.06)
    # as patas vão no chão do mundo: (dr, dz, dh) da mão a partir de (12.5, 9.5, 1) e dos dedos de trás a partir de (12.5, 4, 1)
    pes = lambda mao, dedo: [tuple(v * (k if e == 0 else 1) for e, v in enumerate(q)) for q in (mao, dedo) for k in (1, -1)]
    corpo = lambda larg, comp, alt, **m: dict(dict(amassa=(larg, comp, alt), salto=0.01), **m)

    def pulo(H, z, folga):
        """Comprime e segura, estoura, sobe depressa, topo curto, cai mais depressa ainda, achata no chão e fica."""
        comprime = corpo(1.20, 1.04, 0.68, tronco=(-0.06, 0, 0, 0, -2.5, 0), papo=0.10, pes=pes((1, -1, 0), (2, 0, 0)))
        return [(1, corpo(1.08, 1.02, 0.86, tronco=(-0.02, 0, 0, 0, -1.2, 0), papo=0.04, pes=pes((0, 0, 0), (1, 0, 0)))), (2, comprime),
                (0.7, corpo(0.86, 1.16, 1.04, mundo=(0, 0, 0, 0, 0, 0.5), tronco=(0.42, 0, 0, 0, 5, 4.5), papo=-0.25, salto=1.0, pes=pes((-3, -5, 6), (-2, -29, 0)))),
                (0.8, corpo(0.88, 1.16, 1.0, mundo=(0, 0, 0, 0, 0, H * 0.72), tronco=(0.30, 0, 0, 0, 3, 2.0), papo=-0.22, salto=1.0, pes=pes((-3, -7, 4), (-3, -31, -1)))),
                (1.1, corpo(0.96, 1.06, 1.0, mundo=(0, 0, 0, 0, 0, H), tronco=(0.04, 0, 0, 0, 1, 0.5), papo=-0.10, salto=0.8, pes=pes((-1, 1, 4), (0, -25, 3)))),
                (0.7, corpo(0.94, 1.08, 1.02, mundo=(0, 0, 0, 0, 0, H * 0.58), tronco=(-0.24, 0, 0, 0, 0, 0.5), papo=-0.05, salto=0.45, pes=pes((1, 4, 0), (1, -14, 3)))),
                (2.2, corpo(1.26, 1.24, 0.50, tronco=(-0.04, 0, 0, 0, 0.5, 0), cab=(0, 0, -3.0, -0.05, 0, 0), papo=0.20, pes=pes((5, 8, 0), (6, -13, 0)))),
                (1, corpo(1.12, 1.10, 0.74, tronco=(-0.02, 0, 0, 0, 0.5, 0), cab=(0, 0, -1.0, 0, 0, 0), papo=-0.08, pes=pes((4, 5, 0), (4, -7, 0)))),
                (folga, corpo(0.95, 0.98, 1.07, papo=0.12, pes=pes((1, 0, 0), (1, 0, 0))))], 0, None, [0, 0, z * 0.24, z * 0.30, z * 0.28, z * 0.18, 0, 0, 0]
    # golpe comum: a língua, com a cara para a frente
    mira = dict(tronco=(-0.06, 0, 0, 0, -3.5, -1.2), cab=(0, -1, -0.5, -0.10, 0, 0), papo=-0.10)
    lin = lambda k: dict(tronco=(-0.02, 0, 0, 0, 2.0, 0), cab=(0, 1.5, 0, 0.06, 0, 0), boca=0.75, lingua=k, papo=-0.15)
    # especial: o papo incha até quase o dobro com a cabeça para o céu; cospe o fogo-fátuo e murcha
    incha = lambda k: dict(tronco=(0.14 * k, 0, 0, 0, -2.5 * k, 1.0 * k), cab=(0, -2.0 * k, 3.0 * k, 0.50 * k, 0, 0), papo=0.42 * k, luz=k)
    cospe = dict(tronco=(-0.22, 0, 0, 0, 5, 3.0), cab=(0, 3, 0, 0.02, 0, 0), boca=1.35, papo=-0.42, amassa=(0.92, 1.14, 0.98), salto=0.5, pes=pes((3, 6, 0), (3, -12, 0)))      # a garupa sobe: por trás também se vê o coice
    murcho = dict(tronco=(-0.08, 0, 0, 0, 1, 0), cab=(0, 0, -1.0, -0.14, 0, 0), boca=0.35, papo=-0.40, amassa=(1.18, 1.04, 0.74), salto=0.01, pes=pes((4, 2, 0), (4, 1, 0)))
    abre = [(7, 6, 0), (-7, 4, 0), (6, -3, 0), (-6, -4, 0)]
    mole = lambda k, a: dict(tronco=(-0.06 * k, 0.05 * k, 0, 0, 0, -5.2 * k), cab=(0, 2 * k, -3.6 * k, -0.22 * k, 0, 0.10 * k), papo=-0.55 * k, apaga=a, pes=[tuple(x * k for x in q) for q in abre], boca=0.3 * k)
    return dict(
        idle=(4, True, respira(0.8, papo=0.13)),
        walk=(12, True, *pulo(15.0, 26, 1.5)),
        run=(16, True, *pulo(9.0, 44, 0.6)),                                  # o mesmo pulo, mais longo e baixo, quase sem folga
        attack=(12, False, [(1, vai({}, mira, 0.6)), (3, mira), (0.6, lin(9)), (1.6, lin(24)), (0.8, lin(15)), (0.8, lin(5)), (1.4, dict(papo=0.16, tronco=(0, 0, 0, 0, 0.5, -0.8))), (1.2, dict(papo=0.05))], 0, 3),
        special=(10, False, [(1.2, dict(agacha, papo=-0.10)), (1, incha(0.45)), (1.2, incha(0.8)), (4, incha(1.0)), (0.7, dict(vai(incha(1.0), cospe, 0.5), salto=0.25)), (2.2, cospe), (2, murcho), (1.8, vai(murcho, dict(papo=-0.25, salto=0.01), 0.4)), (1.4, dict(papo=-0.06, boca=0.05))], 0, 5),
        hurt=(10, False, [(1, dict(tronco=(0.16, 0.10, 0.12, 0, -3.5, -1.2), cab=(0, -1, 0, 0.12, 0.2, 0), papo=-0.2, boca=0.5)), (1.3, dict(tronco=(0.06, 0.05, 0.05, 0, -2, -0.6), papo=-0.1)), (1.2, dict(tronco=(0, 0, 0, 0, -0.6, 0), papo=0.06))]),
        death=(9, False, [(1.2, dict(tronco=(0.22, 0.05, 0, 0, -2.5, 1.0), cab=(0, 0, 1, 0.35, 0, 0), papo=0.30, boca=0.6)), (1, dict(tronco=(0.10, 0, 0, 0, -1, 0), cab=(0, 0, 0, 0.18, 0, 0), papo=-0.15, boca=1.1, apaga=0.3)),
                          (1.2, mole(0.35, 0.45)), (1, mole(0.7, 0.6)), (1.2, mole(1.08, 0.8)), (1.2, mole(0.94, 0.9)), (4, mole(1.0, 1.0))]))


def salamandra():
    fas = (0.0, 0.5, 0.5, 0.0)                                               # diagonais juntas, o corpo serpenteia
    anda = lambda A, h, on, n=8, chao=0.56, **m: ciclo(n, lambda t: dict(dict(pes=[pousa(t, k, chao, A, h) for k in fas], fase=t, onda=on, cauda=1.6 * sen(PI2 * (t - 0.2)), cab=(0, 0, 0, 0, 0.10 * sen(PI2 * t), 0)), **m))
    fogo = lambda l: [(d, dict(p, fase=k / len(l))) for k, (d, p) in enumerate(l)]        # o fogo nunca para
    rec = dict(tronco=(0, 0, 0, 0, -3.5, -0.3), cab=(0, -2, 1.0, 0.18, 0.12, 0), boca=0.25, onda=1.2, pes=[(0, 1, 0), (0, 1, 0), (0, 0, 0), (0, 0, 0)])
    mord = dict(tronco=(0, 0, 0, 0, 6.5, 0.4), cab=(0, 3.5, 0.6, 0.12, 0, 0), boca=1.25, pes=[(0, 5, 0), (0, 6, 1), (0, 1, 0), (0, 0, 0)], fogo=1.15)
    # especial: encolhe rente ao chão e o fogo do dorso dobra; sai num bote e corre deixando brasa
    arma = dict(tronco=(0, 0, 0, 0, -6, -1.6), cab=(0, -3, -0.6, -0.12, 0.30, 0), fogo=2.0, luz=1.0, onda=2.4, cauda=-4.0, pes=[(2.5, -1, 0), (-2.5, -1, 0), (2, 2, 0), (-2, 2, 0)])
    bote = dict(mundo=(0.06, 0, 0, 0, 4, 3.2), cab=(0, 3, 0, 0.10, 0, 0), boca=0.7, fogo=1.5, luz=1.0, pes=[(-3, 6, 1), (3, 6, 1), (-3, -8, 0), (3, -8, 0)])
    fim = dict(tronco=(0, 0, 0, 0, -3, -1.0), cab=(0, 0, 0.4, 0.14, 0, 0), fogo=1.2, pes=[(2, 4, 0), (-2, 4, 0), (1, 2, 0), (-1, 2, 0)], onda=1.6)
    mole = lambda k, a, r=0.0, f=0.0: dict(tronco=(0, 0, 0, 0, 0, -3.4 * k), cab=(0, 1 * k, -1.6 * k, -0.10 * k, 0.25 * k, 0.12 * k), apaga=a, mundo=(0, r, 0, 0, 0, 0), fogo=f, onda=2.2 * k, cauda=-3.0 * k,
                                          pes=[(4 * k, 5 * k, 0), (-4 * k, 1 * k, 0), (4 * k, -5 * k, 0), (-4 * k, -7 * k, 0)], boca=0.25 * k)
    return dict(
        idle=(6, True, fogo([(1.4, dict(sobe=k, cauda=0.8 * k)) for k in (0, 0.4, 0.8, 0.9, 0.5, 0.1)])),
        walk=(11, True, anda(5.0, 2.4, 1.5), (5.0, 0.56)),
        run=(22, True, anda(8.5, 3.0, 2.4, fogo=1.12), (8.5, 0.56)),
        attack=(12, False, fogo([(1, vai({}, rec, 0.6)), (1.5, rec), (1.5, dict(rec, fogo=1.2)), (0.7, vai(rec, mord, 0.5)), (2, mord), (1.2, dict(vai(mord, {}, 0.3), boca=0.1)), (1, vai(mord, {}, 0.6)), (1, dict(vai(mord, {}, 0.9), boca=0))]), 0, 4),
        special=(10, False, fogo([(1, vai({}, arma, 0.4)), (1.2, vai({}, arma, 0.8)), (1.3, arma), (1.3, dict(arma, fogo=2.2)), (1.3, arma), (1.6, bote)]), 0, 5),
        special_vai=(24, True, anda(9.5, 2.6, 2.8, chao=0.40, fogo=1.6, luz=1.0), (9.5, 0.40)),
        special_fim=(10, False, fogo([(1.4, fim), (1.6, dict(fim, tronco=(0, 0, 0, 0, -3.6, -1.6), fogo=0.8)), (1.6, vai(fim, dict(fogo=0.6), 0.5)), (1.6, vai(fim, {}, 0.85))])),
        hurt=(10, False, fogo([(1, dict(tronco=(0.06, 0.12, 0.10, 0, -4, 0), cab=(0, -1, 1.5, 0.35, 0.35, 0), boca=0.7, fogo=0.6, cauda=3)), (1.3, dict(tronco=(0, 0.05, 0.05, 0, -2.4, 0), fogo=0.8, cauda=1.5)), (1.2, dict(tronco=(0, 0, 0, 0, -0.8, 0)))])),
        death=(9, False, [(1.2, dict(tronco=(0.10, 0.10, 0, 0, -3, 0), cab=(0, 0, 2, 0.45, 0, 0), boca=1.1, fogo=1.7, fase=0.1)), (1, dict(mole(0.3, 0.15, 0, 0.9), fase=0.35)), (1, dict(mole(0.6, 0.35, 0.08, 0.5), fase=0.6)),
                          (1.2, dict(mole(1.0, 0.55, 0.04, 0.25), fase=0.85)), (1.2, mole(0.94, 0.72)), (1.2, mole(1.0, 0.88)), (4, mole(1.0, 1.0))]))


# O que o jogo toca de data/world/efeitos.json (ou fx_lote1) em cada quadro: {ação: {quadro: (efeito, força, px adiante)}}.
# Passo pesado cai nos quadros 0 e n/2, como Efeitos.passos espera.
EVENTOS = {
    "javali": dict(run={0: ("passo_pesado", 0.7, 0), 4: ("passo_pesado", 0.7, 8)}, freia={0: ("dash_para", 1.0, 6), 1: ("freia_trilha", 1.2, 4)}, special={2: ("corre", 1.0, 8), 4: ("corre", 1.0, 8), 6: ("dash_sai", 0.7, 0)},
                   special_vai={0: ("passo_pesado", 1.1, 0), 2: ("corre", 1.4, -8), 4: ("passo_pesado", 1.1, 8), 6: ("corre", 1.4, -8)},
                   special_fim={0: ("dash_para", 1.2, 6), 1: ("freia_trilha", 1.6, 4)}, death={5: ("passo_pesado", 1.3, 0)}),
    "urso": dict(walk={0: ("passo_pesado", 0.6, -8), 4: ("passo_pesado", 0.6, 8)}, run={0: ("passo_pesado", 1.2, -8), 4: ("passo_pesado", 1.2, 10)}, freia={0: ("dash_para", 1.4, 9), 1: ("freia_trilha", 1.8, 6)}, attack={5: ("passo_pesado", 1.0, 18)},
                 special={5: ("pancada", 1.7, 20)}, death={2: ("passo_pesado", 0.9, 12), 5: ("pancada", 1.4, 0)}),
    "escorpiao": dict(special={5: ("ferroada", 1.0, 32)}, death={4: ("passo_pesado", 0.6, 0)}),
    "sapo": dict(walk={2: ("corre", 0.8, -14), 6: ("pouso", 1.0, 0)}, run={2: ("corre", 1.0, -14), 6: ("pouso", 1.2, 0)}, special={5: ("fatuo", 1.0, 25)}),
    "salamandra": dict(special={5: ("brasa_sai", 1.0, 0)}, special_fim={0: ("dash_para", 0.7, 6)}),
}
ACOES = dict(javali=javali, urso=urso, escorpiao=escorpiao, sapo=sapo, salamandra=salamandra)


def acoes(chave):
    """{ação: dict(fps, loop, quadros, passada, hit)}; o comum não tem especial."""
    esp, _, comum = chave.partition(":")
    out = {}
    for nome, (fps, loop, quadros, *r) in ACOES[esp]().items():
        if comum and nome.startswith("special"):
            continue
        v = r[0] if r else 0
        if isinstance(v, tuple):                                             # (meio passo, fração do ciclo no chão) -> a velocidade em que o pé não escorrega
            v = round(2 * v[0] * 0.95 * (M.COMUNS[esp]["esc"] if comum else 1) / (v[1] * sum(d for d, _ in quadros) / fps), 1)
        anda = [k * (M.COMUNS[esp]["esc"] if comum else 1) for k in r[2]] if len(r) > 2 else None
        tempo = sum(d for d, _ in quadros) / fps
        if anda:                                                              # px andados em cada quadro: a passada é a média, o ritmo é quanto dela vale em cada um
            v = round(sum(anda) / tempo, 1)
        out[nome] = dict(fps=fps, loop=loop, quadros=quadros, passada=v, hit=r[1] if len(r) > 1 else None,
                         ritmo=[round(k * fps / d / v, 3) for k, (d, _) in zip(anda, quadros)] if anda else None)
    return out


# ─── Render ──────────────────────────────────────────────────────────────────
W, H, OX, OY = 190, 150, 95, 104


def quadro(tarefa):
    chave, sub, dire, pose = tarefa
    esp, _, comum = chave.partition(":")
    b = M.monta(esp, dire, sub, bool(comum), tela=(W, H, OX, OY), **pose)
    return b.fim().copy(), [round(v, 2) for v in b.sombra()]


def rende(pool, chave, sub=None, dirs=DIRS, so=None):
    """{(ação, direção): [(imagem, sombra), ...]}"""
    ac = acoes(chave)
    ids = [(a, d) for a in ac for d in dirs if not so or a in so]
    tar = [(chave, sub, d, p) for a, d in ids for _, p in ac[a]["quadros"]]
    res = iter(pool.map(quadro, tar, chunksize=8))
    return {(a, d): [next(res) for _ in ac[a]["quadros"]] for a, d in ids}


def folha(chave, res, pasta, sub=None):
    """PNG + JSON como images/sprites/<id>."""
    ac, nome = acoes(chave), chave.replace(":", "_") + (f"_{sub}" if sub else "")
    tudo = np.zeros((H, W), bool)
    for l in res.values():
        for a, _ in l:
            tudo |= a[..., 3] > 0
    y, x = np.nonzero(tudo)
    assert x.min() > 0 and y.min() > 0 and x.max() < W - 1 and y.max() < H - 1, f"{chave}: cortou na borda"
    x0, y0, cw, ch = x.min() - 1, y.min() - 1, x.max() - x.min() + 3, y.max() - y.min() + 3
    col, anims, sombra, linhas = max(len(l) for l in res.values()), {}, {}, list(res)
    im = np.zeros((ch * len(linhas), cw * col, 4), np.uint8)
    for r, (a, d) in enumerate(linhas):
        for k, (q, s) in enumerate(res[a, d]):
            im[r * ch:(r + 1) * ch, k * cw:(k + 1) * cw] = q[y0:y0 + ch, x0:x0 + cw]
        e = ac[a]
        anims[f"{a}_{d}"] = dict(row=r, frames=len(res[a, d]), fps=e["fps"], loop=e["loop"], times=[t for t, _ in e["quadros"]], **({"hit": e["hit"]} if e["hit"] is not None else {}), **({"ritmo": e["ritmo"]} if e["ritmo"] else {}))
        sombra[f"{a}_{d}"] = [s for _, s in res[a, d]]
    anims["death"] = anims["death_left"]                                     # Enemy.gd toca "death"
    parado = res["idle", "down"][0][0][..., 3] > 125
    alto = OY - int(np.nonzero(parado.any(1))[0][0])
    os.makedirs(pasta, exist_ok=True)
    Image.fromarray(im).save(os.path.join(pasta, nome + ".png"), optimize=True)
    json.dump(dict(id=nome, cell=[int(cw), int(ch)], anchor=[int(OX - x0), int(OY - y0)], body_height=alto, passada={a: e["passada"] for a, e in ac.items() if e["passada"]},
                   eventos={a: {str(k): v for k, v in e.items()} for a, e in EVENTOS[chave.partition(":")[0]].items() if a in ac}, anims=anims, sombra=sombra, generated_by="tools/sprites/monstros_anim.py"), open(os.path.join(pasta, nome + ".json"), "w"))
    return cw, ch, im.shape


if __name__ == "__main__":
    pasta, ids = sys.argv[1], sys.argv[2:] or ["javali", "javali:comum", "urso", "urso:comum", "escorpiao", "sapo", "salamandra"]
    with Pool(4) as pool:
        for i in ids:
            print(i, folha(i, rende(pool, i), pasta))
