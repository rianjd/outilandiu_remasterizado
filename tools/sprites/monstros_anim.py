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
from monstros_motor import VISTAS, giro

DIRS = ("down", "down_left", "left", "up_left", "up", "up_right", "right", "down_right")
PI2 = 2 * math.pi
sen, cos = math.sin, math.cos


# ─── Poses ───────────────────────────────────────────────────────────────────
def vai(a, b, t):
    """Pose a caminho de b (o que falta em uma vale o de repouso)."""
    o = {}
    for k in {**a, **b}:
        if k == "de_lado":
            o[k] = 1
            continue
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


# ─── Lote 2 ──────────────────────────────────────────────────────────────────
def aranha():
    """Patas: (direita, esquerda) de cada par, da frente para trás. No passo o par alterna e a onda vem de trás (4, 3, 2, 1);
    na corrida são quatro e quatro ao mesmo tempo, e entre um apoio e outro ela sai do chão."""
    par = [((i // 2 + i % 2) % 2) * 0.5 for i in range(8)]
    abre = (2.0, 2.5, 0.5, 0.0)                                              # correndo as patas se espalham, para não se cruzarem
    viva = lambda l, **m: [(d, dict(dict(onda=1.0, fase=k / len(l)), **dict(q, **m))) for k, (d, q) in enumerate(l)]        # luz e fio nunca param
    vao = lambda pares: [(q[0] * l, q[1], q[2]) for q in pares for l in (1, -1)]        # o mesmo para os dois lados
    passo = lambda t: dict(pes=[pousa(t, par[i] + 0.06 * (3 - i // 2), 0.64, 5.0, 4.2) for i in range(8)], sobe=0.5 * cos(2 * PI2 * t),
                           tronco=(0.02 * sen(2 * PI2 * t), 0.035 * sen(PI2 * t), 0.03 * sen(PI2 * t), 0, 0, 0), cauda=0.05 * sen(2 * PI2 * (t - 0.12)))

    def corre(t):
        ar = monte(t, 0.46, 0.13) + monte(t, 0.96, 0.13)
        pes = [pousa(t, par[i], 0.42, 8.0, 5.0) for i in range(8)]
        return dict(pes=[(0, z + abre[i // 2], h) for i, (_, z, h) in enumerate(pes)], sobe=-1.4, mundo=(0, 0, 0, 0, 0, 1.8 * ar), lingua=0.35,
                    tronco=(-0.10 + 0.05 * sen(2 * PI2 * t), 0.03 * sen(PI2 * t), 0, 0, 1.5, 0), cauda=-0.16 + 0.09 * sen(2 * PI2 * (t - 0.16)))
    # golpe: senta para trás com o par da frente erguido e as presas abertas; salta e crava
    arma = dict(tronco=(0.50, 0, 0, 0, -6, 5), cauda=0.35, boca=1.5, pes=vao(((5, -16, 40), (1, 2, 0), (1, 0, 0), (0, 0, 0))))
    salta = dict(mundo=(0, 0, 0, 0, 3, 3.5), tronco=(0.12, 0, 0, 0, 4, 1), cauda=0.10, boca=1.7, pes=vao(((-1, 10, 13), (0, 4, 3), (0, -4, 1), (0, -4, 0))))
    crava = dict(tronco=(-0.20, 0, 0, 0, 11, -1.8), cauda=-0.22, boca=-0.2, pes=vao(((-3, 13, 0), (0, 7, 0), (1, 2, 0), (0, 2, 0))))
    # especial: ergue-se nas quatro de trás, dobra o abdômen por baixo do corpo até a fiandeira apontar para o alvo; atira e recolhe o fio com as quatro da frente
    ergue = lambda k, luz, **m: dict(dict(tronco=(0.55 * k, 0, 0, 0, -5 * k, 15 * k), cauda=2.15 * k, luz=luz, lingua=-1.0, boca=0.6 * k, papo=0.0,
                                          pes=vao(((5 * k, -11 * k, 42 * k), (3 * k, 4 * k, 24 * k), (2.5 * k, 3 * k, 0), (2 * k, 1 * k, 0)))), **m)
    atira = ergue(1, 1.0, tronco=(0.42, 0, 0, 0, -1, 14), papo=-0.06, pes=vao(((5, 0, 26), (3, 5, 14), (2.5, 3, 0), (2, 1, 0))))

    def puxa(k, z, luz):
        """k = que mão está na frente: uma pega o fio longe, a outra já o traz para a boca."""
        a, b_ = (-9, 3, 13), (-9, -6, 17)
        q = [tuple(x + (y - x) * m for x, y in zip(a, b_)) for m in (k, 1 - k)] + [tuple(x + (y - x) * m for x, y in zip((-12, 12, 11), (-13, 7, 15))) for m in (1 - k, k)]
        return ergue(1, luz, tronco=(0.50, 0.05 * (1 - 2 * k), 0.06 * (1 - 2 * k), 0, z, 13.5), papo=0.04, pes=[(v[0] * l, v[1], v[2]) for v, l in zip(q, (1, -1, 1, -1))] + vao(((2.5, 4, 0), (2, 3, 0))))
    # morte: um tranco, tomba de costas e as patas se fecham como um punho enquanto a ninhada se apaga
    fecha_p = vao(((-9.0, -8, -5), (-15, 3, -7), (-14.5, 5, -7), (-9.5, 11, -5)))
    solta_p = (1.0, 0.86, 0.80, 1.05, 1.02, 0.72, 0.62, 0.95)                # cada pata fecha o seu tanto: punho mole, não guarda-chuva
    punho = lambda k: [tuple(v * k * m for v in q) for q, m in zip(fecha_p, solta_p)]
    vira = lambda g, k, a, h=0.0, d=0.45: dict(mundo=(0, g, 0.10 * g, 0, 0, h), tronco=(0.22 * sen(g / 2), 0, 0, 0, 0, 0), cauda=d, pes=punho(k), apaga=a, papo=-0.16 * a, boca=0.8 * (1 - a), lingua=-0.45 if g < 1 else -1.0)
    return dict(
        idle=(6, True, viva([(1.3, dict(sobe=0.9 * k, papo=0.03 * k, cauda=-0.03 * k)) for k in (0, 0.35, 0.8, 1.0, 0.75, 0.3)])),
        walk=(13, True, viva(ciclo(8, passo), asa=0.8), (5.0, 0.64)),
        run=(24, True, viva(ciclo(8, corre), asa=1.0), (8.0, 0.42)),
        attack=(12, False, viva([(1, vai({}, arma, 0.4)), (1, vai({}, arma, 0.85)), (3.2, arma), (0.7, salta), (2, crava), (1.3, vai(crava, dict(cauda=0.12), 0.35)), (1.1, vai(crava, dict(cauda=0.08), 0.7)), (1, vai(crava, {}, 0.92))]), 0, 4),
        special=(10, False, viva([(1.1, dict(tronco=(-0.10, 0, 0, 0, -2, -2.2), cauda=0.15, luz=0.2, lingua=-0.6)), (1, ergue(0.55, 0.5)), (1.2, ergue(1.0, 0.8)), (3.6, ergue(1.04, 1.25)), (1.4, atira),
                                  (1.1, puxa(0, -2, 0.9)), (1.1, puxa(1, -4, 0.8)), (1.1, puxa(0, -4.5, 0.8)), (1.4, puxa(1, -7, 0.6)), (1.2, ergue(0.5, 0.2)), (1.1, dict(vai(ergue(0.5, 0), {}, 0.75), luz=0))]), 0, 4),
        hurt=(10, False, viva([(1, dict(tronco=(0.16, 0.12, 0.12, 0, -5, 0.5), cauda=0.35, boca=1.2, pes=[(-2, 3, 9), (2, 2, 5)] + [(0, 0, 0)] * 6)), (1.3, dict(tronco=(0.06, 0.05, 0.05, 0, -3, 0), cauda=-0.18, pes=[(-1, 1, 3), (0, 0, 0)])), (1.2, dict(tronco=(0, 0, 0, 0, -1, 0), cauda=0.07))])),
        death=(9, False, viva([(1.2, dict(tronco=(0.30, 0.10, 0, 0, -4, 1), cauda=0.35, boca=1.6, luz=0.8, pes=vao(((2, 0, 16), (2, 0, 6), (1, 0, 0), (0, 0, 0))))), (1, vira(0.7, 0.05, 0.1, 3.0, 0.2)), (0.8, vira(1.7, 0.0, 0.2, 7.0)),
                               (0.8, vira(2.6, -0.1, 0.3, 3.5)), (1.3, vira(3.05, 0.15, 0.4, -0.5, 0.60)), (1, vira(2.70, 0.45, 0.55, 1.6)), (1.2, vira(2.84, 0.75, 0.7, 0.2)), (1.4, vira(2.80, 1.0, 0.85, 0.0)), (1, vira(2.82, 0.86, 0.95, 0.0)), (4, vira(2.80, 1.0, 1.0, -0.4))])))


def morcego():
    """Voa: a asa desce aberta e devagar empurrando o ar (o corpo sobe) e volta depressa com o punho dobrado (o corpo cai um pouco)."""
    ALTO = 10.0                                                              # do rastro ao chão

    def bate(t, topo=1.5, fundo=-1.1, desce=0.56, sobe=2.4, alto=ALTO, **m):
        t %= 1
        ab = t < desce
        u = t / desce if ab else (t - desce) / (1 - desce)
        a = (topo + fundo) / 2 + (topo - fundo) / 2 * cos(math.pi * u) * (1 if ab else -1)
        d = dict(asa=a, ponta=0.55 * sen(math.pi * u) if ab else -0.70 * sen(math.pi * u), dobra=0.0 if ab else 0.85 * sen(math.pi * u),
                 varre=0.45 * sen(math.pi * u) if ab else -0.25 * sen(math.pi * u), mundo=(0, 0, 0, 0, 0, alto - sobe * cos(PI2 * (t - 0.10))), onda=1.0, fase=t)
        return dict(d, **m)
    paira = lambda t: bate(t, 1.45, -0.75, cauda=0.10 + 0.08 * sen(PI2 * (t - 0.3)), cab=(0, 0, 0, 0.05 * sen(PI2 * t), 0, 0))
    voo = lambda t: bate(t, 1.75, -1.25, cauda=0.62 + 0.12 * sen(PI2 * (t - 0.3)), tronco=(-0.42, 0, 0, 0, 0, 0), cab=(0, 0, 0, 0.30, 0, 0), ouvido=0.3)

    def rapido(t):
        """Duas batidas fundas e um mergulho de asa fechada."""
        base = dict(tronco=(-0.95, 0, 0, 0, 0, 0), cab=(0, 0.5, 0, 0.72, 0, 0), ouvido=0.8, cauda=0.95, lingua=0)
        if t < 0.70:
            d = bate(t / 0.35, 1.9, -1.5, 0.55, 1.4, ALTO - 1.5 + 3.0 * t, **base)
        else:
            u = sen(math.pi * (t - 0.70) / 0.30)
            d = dict(base, asa=0.4 + 0.9 * (t - 0.7) / 0.3, dobra=1.0 * u ** 0.5, varre=-1.0 * u, ponta=-0.3 * u, mundo=(0, 0, 0, 0, 0, ALTO + 0.6 - 3.0 * u), onda=1.0)
        return dict(d, fase=t)
    vivo = lambda l: [(d, dict(dict(onda=1.0, fase=k / len(l)), **q)) for k, (d, q) in enumerate(l)]
    ar = lambda h, z=0.0, **m: dict(dict(mundo=(0, 0, 0, 0, z, h)), **m)
    # golpe: recua e sobe com as asas armadas e a boca aberta; cai em cima do alvo, as asas fecham em volta dele e morde
    arma = ar(16, -7, asa=2.0, ponta=0.5, varre=-0.35, tronco=(0.50, 0, 0, 0, 0, 0), cab=(0, 0, 0, -0.22, 0, 0), boca=1.0, cauda=0.0)
    desce = ar(9, 6, asa=0.9, ponta=0.7, varre=0.5, tronco=(-0.55, 0, 0, 0, 0, 0), cab=(0, 1, 0, 0.42, 0, 0), boca=1.25, cauda=0.8, ouvido=0.8)
    morde = ar(4, 15, asa=-0.9, ponta=-0.35, varre=1.15, dobra=0.25, tronco=(-0.62, 0, 0, 0, 0, 0), cab=(0, 2, 0, 0.25, 0, 0), boca=0.0, cauda=0.9, ouvido=1.0)
    solta_ = ar(8, 6, asa=1.5, dobra=0.6, varre=0.1, tronco=(0.15, 0, 0, 0, 0, 0), cauda=0.35, boca=0.3)
    # especial: embrulha-se nas asas, os olhos acendem, e ele se desmancha; a nuvem passa rente ao chão por dentro do alvo e o bicho se junta do outro lado, já virado para ele
    capa = lambda k: ar(10 - 2.0 * k, -2 * k, asa=0.6 - 0.5 * k, dobra=1.05 * k, varre=1.0 * k, ponta=-0.5 * k, cab=(0, 0, -1.5 * k, -0.28 * k, 0, 0), cauda=-0.15 * k, luz=k)
    nuvem = lambda tam, estica, h, z=0.0, luz=1.0: ar(h, z, fumo=1.0, papo=tam, lingua=estica, luz=luz)
    corre = lambda t: dict(nuvem(0.92 + 0.07 * sen(PI2 * t), 1.0, 1.0 + 0.8 * sen(PI2 * t)), fase=t, onda=1.0, tronco=(0, 0.10 * sen(PI2 * t), 0, 0, 0, 0))
    abre = ar(12, 0, asa=1.9, ponta=0.4, boca=1.2, tronco=(0.35, 0, 0, 0, 0, 0), cab=(0, 0, 0, -0.1, 0, 0), luz=1.0, cauda=0.0)
    # morte: a fumaça o larga no ar; sem ela é só um bicho pequeno, que cai de asa para cima e fica de bruços
    cai = lambda h, g, a, dob, ap, **m: dict(mundo=(g, 0.10, 0.5 * ap, 0, 0, h), asa=a, dobra=dob, ponta=-0.3, apaga=ap, cauda=-0.1, boca=0.6 * (1 - ap), **m)
    chao_ = lambda k, h=0.0, a=0.0: dict(mundo=(-1.45, 0.10, 0.45, 0, 0, -14.6 + h), asa=-0.30 + a, chato=1.0, varre=-0.10 + 0.2 * k, dobra=0.30 * k, ponta=-0.5, apaga=1.0, cab=(0, 0, 0, 0.55, 0.35, 0), ouvido=0.7)
    return dict(
        idle=(14, True, ciclo(8, paira)),
        walk=(16, True, ciclo(8, voo), 62),
        run=(18, True, ciclo(12, rapido), 135),
        attack=(12, False, vivo([(1, vai(ar(10, asa=1.45, cauda=0.1), arma, 0.5)), (1, vai(ar(10, asa=1.45), arma, 0.9)), (3, arma), (0.7, desce), (2, morde), (1.2, vai(morde, solta_, 0.6)), (1.2, solta_), (1, vai(solta_, paira(0), 0.7))]), 0, 4),
        special=(10, False, vivo([(1, capa(0.55)), (1.2, capa(1.0)), (3.4, dict(capa(1.08), luz=1.0)), (0.8, dict(capa(1.0), fumo=0.45, papo=1.05)), (1, nuvem(1.45, 0.0, 7)), (1, nuvem(1.15, 0.6, 3, 3))])),
        special_vai=(14, True, ciclo(6, corre), 230),
        special_fim=(11, False, vivo([(1, nuvem(1.2, 0.3, 4)), (1, nuvem(1.45, 0.0, 9)), (0.9, dict(capa(0.6), fumo=0.35, papo=1.0)), (1.6, abre), (0.7, desce), (2, morde), (1.3, vai(morde, solta_, 0.6)), (1.3, solta_), (1.2, vai(solta_, paira(0), 0.7))]), 0, 5),
        hurt=(10, False, vivo([(1, ar(12, -6, asa=1.1, varre=0.9, ponta=0.5, dobra=0.2, tronco=(0.55, 0.15, 0.2, 0, 0, 0), cab=(0, 0, 0, -0.35, 0.3, 0), boca=0.9, cauda=0.5, luz=0.0)),
                                (1.3, ar(8.5, -4, asa=-0.4, varre=0.2, dobra=0.3, tronco=(0.20, 0.06, 0.08, 0, 0, 0), cauda=0.3, boca=0.3)), (1.2, ar(9, -1.5, asa=0.9, dobra=0.5, cauda=0.15))])),
        death=(10, False, vivo([(1.4, ar(14, -4, asa=1.7, varre=0.6, ponta=0.6, tronco=(0.6, 0.1, 0.15, 0, 0, 0), cab=(0, 0, 0, -0.4, 0.2, 0), boca=1.2, apaga=0.15)), (1.1, cai(12.5, 0.15, 2.0, 0.5, 0.35)), (0.9, cai(7.0, -0.35, 2.4, 0.75, 0.6)),
                                 (0.7, cai(-3.0, -0.95, 2.6, 0.85, 0.85)), (1.2, dict(chao_(0, -0.6, -0.10), amassa=(1.15, 1.1, 0.8))), (1, chao_(0.6, 2.6, 0.5)), (1.1, chao_(0.8, 0.0, 0.05)), (1.4, chao_(1.0, 0.0, 0.12)), (4, chao_(1.15))])))


def caranguejo():
    """Anda de lado: o corpo se vira de costas para o lado do caminho e quem vai na frente são as pernas de um lado só (de_lado, em `quadro`).
    Os pés do lado da frente são os pares, os de trás, os ímpares; a onda corre de uma perna para a vizinha."""
    f = (0.0, 0.5, 0.36, 0.86, 0.70, 0.20)
    passo = lambda t: dict(de_lado=1, fase=t, pes=[pousa(t, k, 0.62, 4.6, 4.0) for k in f], sobe=0.6 * cos(2 * PI2 * t), tronco=(0.045 * sen(2 * PI2 * (t - 0.1)), 0, 0, 0, 0, 0),
                           garra=(0.6 * sen(PI2 * t), 0, 0.9 * sen(2 * PI2 * (t - 0.15)), 0.05 * sen(PI2 * t)), pinca=(0, 0, 0.6 * sen(2 * PI2 * (t - 0.25)), 0), olhos=(0, 0.6 * sen(2 * PI2 * (t - 0.2))))

    def corre(t):
        ar = monte(t, 0.46, 0.14) + monte(t, 0.96, 0.14)
        return dict(de_lado=1, fase=t, pes=[pousa(t, k, 0.40, 7.6, 5.2) for k in f], sobe=-1.6, mundo=(0, 0, 0, 0, 0, 2.0 * ar), tronco=(-0.13 + 0.05 * sen(2 * PI2 * (t - 0.1)), 0, 0, 0, 1.5, 0),
                    garra=(-4.0, 2.0, -4.0 + 0.8 * sen(2 * PI2 * t), -0.15), pinca=(-1, 0, -1.5, 0), boca=-0.2, olhos=(0, -1.2))
    finca = dict(de_lado=1, pes=[(0, 7, 0), (0, 5, 0)] * 3, sobe=-2.6, tronco=(0.10, 0, 0, 0, -3.5, 0), garra=(1.5, 0, 2.0, 0.2))
    volta = dict(de_lado=1, pes=[(0, 3, 0), (0, 2, 0)] * 3, sobe=-1.0, tronco=(-0.10, 0, 0, 0, 1.0, 0), garra=(-0.5, 0, -1.0, -0.1))
    # golpe: recua por cima das pernas com a pinça grande armada lá em cima e aberta; despenca com ela na frente e fecha
    arma = dict(tronco=(0.15, 0, -0.10, 0, -5, 0), garra=(1.0, -1.5, -1.0, 0), pinca=(1.5, -5, 9, 0.45), boca=1.1, sobe=0.8, pes=[(0, 2, 0)] * 6)
    bate_ = dict(tronco=(-0.13, 0, 0.12, 0, 8, 0), garra=(0, -1, -1, 0), pinca=(-9, 9, -6.5, -1.25), boca=-0.35, sobe=-1.6, pes=[(0, 3, 0), (0, 3, 0), (0, 0, 0), (0, 0, 0), (0, -2, 0), (0, -2, 0)])
    meio = dict(vai(arma, bate_, 0.5), boca=1.3)
    # especial: pernas, olhos e pinças somem debaixo da pedra; a runa carrega e a parede treme; estoura para todo lado e as pedras voltam a cair no lugar
    guarda = lambda k, **m: dict(dict(fecha=k, garra=(-6.0 * k, -2.0 * k, -1.0 * k, -0.25 * k), pinca=(-0.5 * k, -1.5 * k, -1.5 * k, 0), boca=-0.3 * k), **m)
    estoura = guarda(1.0, luz=1.0, racha=1.0, mundo=(0, 0, 0, 0, 0, 1.5), garra=(-3.5, 0, 1.0, 0.1))
    # morte: as pernas cedem de um lado, a runa apaga e a parede que ele carregava desmorona em cima dele
    cede = lambda k, a, r=0.0, **m: dict(dict(morto=min(1.0, k), sobe=-5.0 * k, tronco=(-0.05 * k, 0.10 * k, 0, 0, 0, 0),
                                              garra=(2.5 * k, 2 * k, -4.5 * k, -1.15 * k), pinca=(0, 1 * k, -0.5 * k, 0), apaga=a, ruina=r, boca=0.35 * k), **m)
    # o comum, que não carrega nada, vira de costas e fecha as pernas em cima da barriga
    punho = lambda k: [(-9.5 * l * k, z * k, 4.5 * k) for z in (-4, 0, 4) for l in (1, -1)]
    vira = lambda g, k, h, a: dict(mundo=(0, g, 0, 0, 0, h), pes=punho(k), apaga=a, morto=k, garra=(-7 * k, -9 * k, -5 * k, -0.4 * k), olhos=(0, -12 * k), boca=0.5 * (1 - k))
    return dict(
        idle=(5, True, [(d, dict(sobe=0.9 * k, garra=(0, 0, 0.8 * k, 0.05 * k), boca=b_, olhos=(o, 0))) for d, k, b_, o in ((1.6, 0, 0, 0), (1, 0.5, 0, 0), (1.4, 1.0, 0.35, 0), (1, 0.8, 0, 0.9), (1, 0.4, 0.35, 0.9), (1, 0.1, 0, 0))]),
        walk=(12, True, ciclo(8, passo), (4.6, 0.62)),
        run=(22, True, ciclo(8, corre), (7.6, 0.40)),
        freia=(11, False, [(1, vai(corre(0), finca, 0.6)), (1.6, finca), (1.2, vai(finca, volta, 0.6)), (1.2, volta), (1, dict(vai(volta, {}, 0.6), de_lado=1))]),
        attack=(12, False, [(1, vai({}, arma, 0.4)), (1, vai({}, arma, 0.85)), (3.2, arma), (0.7, meio), (2, bate_), (1.3, vai(bate_, {}, 0.25)), (1.1, vai(bate_, {}, 0.6)), (1, vai(bate_, {}, 0.88))], 0, 4),
        special=(10, False, [(1, guarda(0.45)), (1.2, guarda(1.0, sobe=-0.6)), (1.2, guarda(1.0, luz=0.5, fase=0.1)), (0.9, guarda(1.0, luz=0.8, fase=0.25)), (0.9, guarda(1.0, luz=0.9, fase=0.42)), (0.9, guarda(1.0, luz=1.0, fase=0.58, sobe=-0.4)), (0.9, guarda(1.0, luz=1.0, fase=0.75, sobe=-0.4)),
                             (1.2, estoura), (1.2, vai(estoura, guarda(1.0, luz=0.7, racha=0.55), 1)), (0.7, guarda(1.0, luz=0.3, racha=0.12)), (1.6, guarda(1.0, sobe=-0.8)), (1.2, guarda(0.55)), (1, guarda(0.15))], 0, 7),
        hurt=(10, False, [(1, dict(tronco=(0.13, 0.08, 0.10, 0, -4, 0), garra=(-2, -3, 2, 0.3), pinca=(-2, 0, 0, 0), boca=0.8, sobe=-1.0, olhos=(0, -3), pes=[(1, 0, 3), (0, 0, 0)] + [(0, 0, 0)] * 4)), (1.3, dict(tronco=(0.05, 0.03, 0.04, 0, -2.5, 0), garra=(-1, -1, 1, 0.1), sobe=-0.6, olhos=(0, -1.5))), (1.2, dict(tronco=(0, 0, 0, 0, -0.8, 0)))]),
        death=(9, False, [(1.3, dict(tronco=(0.14, 0.10, 0, 0, -3, 0), garra=(2, -1, 5, 0.4), boca=1.2, luz=1.0, sobe=0.5, fase=0.1)), (1, cede(0.35, 0.3, luz=0.4)), (0.9, cede(0.85, 0.5, 0.10)), (0.7, cede(1.12, 0.65, 0.45)), (1.4, cede(1.05, 0.8, 1.0)),
                          (1, cede(0.94, 0.9, 0.96)), (1.2, cede(1.0, 1.0, 1.0)), (4, cede(1.03, 1.0, 1.0))]),
        death_comum=(10, False, [(1.2, dict(tronco=(0.2, 0.1, 0, 0, -3, 1), garra=(2, -1, 5, 0.4), boca=1.2, pes=[(0, 0, 3), (0, 0, 0)] * 3)), (1, vira(0.7, 0.0, 6, 0.2)), (0.8, vira(1.8, -0.1, 11, 0.4)), (0.8, vira(2.8, 0.0, 6, 0.6)), (1.3, vira(3.25, 0.2, 1.0, 0.8)), (1, vira(3.0, 0.5, 3.0, 0.9)),
                                (1.2, vira(3.14, 1.0, 1.0, 1.0)), (1, vira(3.14, 0.85, 1.0, 1.0)), (4, vira(3.14, 1.0, 1.0, 1.0))]))


def jacare():
    """Andando, arrasta a barriga: patas abertas, diagonais juntas, o corpo em S e o rabo atrasado. Para correr, ergue a barriga e põe as patas embaixo."""
    fas, oito = (0.0, 0.5, 0.5, 0.0), dict(mato=1.0)
    passo = lambda t: dict(oito, pes=[pousa(t, k, 0.68, 5.0, 2.6) for k in fas], fase=t, onda=0.9, tronco=(0, 0.035 * sen(PI2 * t), 0.075 * sen(PI2 * (t + 0.02)), 0, 0, 0),
                           cab=(0, 0, 0, 0, -0.12 * sen(PI2 * (t - 0.04)), 0), sobe=0.35 * cos(2 * PI2 * t))

    def corre(t):
        ar = monte(t, 0.46, 0.13) + monte(t, 0.96, 0.13)
        pes = [pousa(t, k, 0.42, 8.6, 5.0) for k in fas]
        return dict(mato=1.6, vento=1.0, pes=[(-3.4 * (1, -1)[i % 2], z + (0, 0, 2.0, 2.0)[i], h) for i, (_, z, h) in enumerate(pes)], fase=t, onda=0.45, cauda_h=1.0 + 0.25 * sen(2 * PI2 * (t - 0.2)), mundo=(0, 0, 0, 0, 0, 1.8 * ar),
                    tronco=(0.05 + 0.045 * sen(2 * PI2 * t), 0.03 * sen(PI2 * t), 0.05 * sen(PI2 * t), 0, 0, 5.6), cab=(0, 0, 0, -0.03 - 0.05 * sen(2 * PI2 * (t - 0.1)), -0.07 * sen(PI2 * t), 0))
    vida = lambda l: [(d, dict(dict(fase=k / len(l), mato=1.0), **q)) for k, (d, q) in enumerate(l)]
    finca = dict(tronco=(-0.10, 0, 0, 0, -4.0, 2.4), pes=[(1.5, 9, 0), (-1.5, 8, 0), (0, 7, 0), (0, 7, 0)], vento=-0.9, cab=(0, 0, 0, 0.12, 0, 0), cauda_h=1.6)
    barriga = dict(amassa=(1.10, 1.02, 0.84), tronco=(0, 0, 0, 0, 1.0, 0), pes=[(2, 4, 0), (-2, 4, 0), (1, 3, 0), (-1, 3, 0)], vento=-0.4, cauda_h=0.2)
    # golpe: recolhe-se com a cabeça erguida e a boca escancarada; avança e a boca bate fechada num quadro só; sacode o que pegou
    arma = dict(tronco=(0.13, 0, 0.06, 0, -6.5, 1.0), cab=(0, -1.5, 0.5, 0.22, 0.12, 0), boca=1.0, cauda=-2.5, pes=[(1, -1, 0), (-1, -1, 0), (0, 0, 0), (0, 0, 0)], vento=0.2)
    salta = dict(tronco=(0.04, 0, 0, 0, 5, 2.2), cab=(0, 1, 0, 0.12, 0, 0), boca=1.15, cauda=1.0, pes=[(0, 6, 2), (0, 5, 2), (0, -1, 0), (0, -1, 0)], vento=0.9)
    fecha = lambda y, z=10.0, **m: dict(dict(tronco=(-0.03, 0, 0.3 * y, 0, z, 0.2), cab=(0, 1.5, 0, 0.0, y, 0.6 * y), boca=0.0, cauda=-6 * y, pes=[(0, 7, 0), (0, 7, 0), (0, 0, 0), (0, 0, 0)], vento=-0.5), **m)
    # especial: vira tronco caído; as raízes do flanco entram no chão, os cogumelos incham de luz e o mato treme. As raízes saem no alvo, e ele voa em cima
    tronco_ = lambda k, luz, **m: dict(dict(amassa=(1 + 0.08 * k, 1.0, 1 - 0.14 * k), crava=k, luz=luz, tronco=(0, 0, 0, 0, -4.0 * k, -0.8 * k), cab=(0, -1.0 * k, 0, -0.03 * k, 0, 0), pes=[(3.5 * k * l, z * k, 0) for z in (-3, 2) for l in (1, -1)], mato=1 + 2.5 * luz), **m)
    bote = dict(mundo=(0.10, 0, 0, 0, 9, 5.5), tronco=(0.10, 0, 0, 0, 0, 1.0), cab=(0, 1, 0, 0.16, 0, 0), boca=1.3, luz=1.0, cauda_h=0.8, pes=[(0, 8, 3), (0, 7, 3), (0, -9, 0), (0, -10, 0)], vento=1.4, mato=1.0)
    # morte: um último tranco de rabo; o queixo cai no chão, o mato do dorso murcha e os cogumelos apagam
    mole = lambda k, a, h=0.0, **m: dict(dict(morto=min(1.0, k), amassa=(1 + 0.12 * k, 1.0, 1 - 0.20 * k), tronco=(-0.02 * k, 0.10 * k, 0, 0, 0, h), cab=(0, 0.5 * k, -0.6 * k, 0.0, 0.20 * k, 0.16 * k), boca=0.30 * k, cauda=-4.5 * k, apaga=a, mato=0.4 * (1 - a)), **m)
    # o comum rola e fica de barriga para cima
    rola = lambda g, h, k, a: dict(mundo=(0, g, 0, 0, 0, h), pes=[(-2.5 * l * k, z * k, 3.5 * k) for z in (-3, 3) for l in (1, -1)], apaga=a, cauda=-4 * cos(g), boca=0.35 * (1 - k) + 0.15, cab=(0, 0, 0, 0, 0.15 * k, 0))
    return dict(
        idle=(4, True, vida([(d, dict(sobe=0.9 * k, onda=0.28, mato=0.7, boca=0.0)) for d, k in ((1.5, 0), (1, 0.4), (1, 0.85), (1.6, 1.0), (1, 0.6), (1, 0.2))])),
        walk=(11, True, ciclo(8, passo), (5.0, 0.68)),
        run=(18, True, ciclo(8, corre), (8.6, 0.42)),
        freia=(11, False, vida([(1, vai(corre(0.5), finca, 0.7)), (1.6, finca), (1.6, barriga), (1.2, vai(barriga, {}, 0.6)), (1, {})])),
        attack=(12, False, vida([(1, vai({}, arma, 0.45)), (1, vai({}, arma, 0.9)), (3.2, arma), (0.7, salta), (1.6, fecha(0.10)), (0.9, fecha(-0.26, 8.5)), (0.9, fecha(0.24, 7.0)), (1.2, vai(fecha(-0.10, 5.0), {}, 0.3)), (1.1, vai(fecha(0, 4.0), {}, 0.7))]), 0, 4),
        special=(10, False, vida([(1.1, tronco_(0.6, 0.2)), (1.2, tronco_(1.0, 0.5)), (1.2, tronco_(1.05, 0.8)), (1.2, tronco_(1.05, 1.0)), (1.4, tronco_(1.1, 1.2)), (0.8, bote), (1.8, fecha(0.10, 16.0, luz=0.8, cauda_h=0.3, amassa=(1.08, 1, 0.88))),
                                  (0.9, fecha(-0.30, 14.0, luz=0.5)), (0.9, fecha(0.28, 12.0, luz=0.3)), (0.9, fecha(-0.20, 9.0, luz=0.1)), (1.3, vai(fecha(0, 7.0), {}, 0.3)), (1.2, vai(fecha(0, 5.0), {}, 0.75))]), 0, 6),
        hurt=(10, False, vida([(1, dict(tronco=(0.10, 0.08, 0.14, 0, -4.5, 0.5), cab=(0, -1, 0, 0.22, 0.30, 0.1), boca=0.65, cauda=5, vento=-0.8)), (1.3, dict(tronco=(0.03, 0.03, 0.06, 0, -2.8, 0), cab=(0, 0, 0, 0.06, 0.12, 0), boca=0.15, cauda=2)), (1.2, dict(tronco=(0, 0, 0, 0, -0.9, 0)))])),
        death=(9, False, vida([(1.3, dict(tronco=(0.16, 0.05, 0.08, 0, -4, 1), cab=(0, -1, 1, 0.42, 0.25, 0), boca=1.1, luz=1.0, cauda=-7, cauda_h=1.2, mato=2.0)), (1.1, dict(tronco=(0.05, -0.04, -0.10, 0, -2, 0.5), cab=(0, 0, 0, 0.20, -0.30, 0), boca=0.7, cauda=8, cauda_h=0.8, apaga=0.2, luz=0.4)),
                               (0.8, mole(0.5, 0.35, 0.6, cauda=2.0, cauda_h=0.5, cab=(0, 0, 0, 0.10, 0.0, 0.05), boca=0.5)), (1.3, mole(1.35, 0.5, cauda=-3.0)), (1, mole(0.88, 0.62, 0.9, cab=(0, 0.4, 0, 0.07, 0.17, 0.13), boca=0.42)), (1.2, mole(1.06, 0.75)), (1.4, mole(1.0, 0.88)), (4, mole(1.0, 1.0))])),
        death_comum=(10, False, [(1.2, dict(tronco=(0.16, 0.05, 0.08, 0, -4, 1), cab=(0, -1, 1, 0.42, 0.25, 0), boca=1.1, cauda=-7, cauda_h=1.2)), (1, rola(0.7, 2.0, 0.1, 0.2)), (0.8, rola(1.7, 5.0, 0.3, 0.3)), (0.8, rola(3.1, 2.5, 0.5, 0.4)), (0.8, rola(4.7, 5.0, 0.5, 0.5)), (0.8, rola(6.6, 2.0, 0.5, 0.6)),
                                 (0.9, rola(8.2, 4.0, 0.7, 0.8)), (1.2, rola(9.65, 0.0, 0.9, 1.0)), (1, rola(9.25, 0.6, 0.95, 1.0)), (4, rola(9.42, 0.0, 1.0, 1.0))]))


def besouro():
    """Dois trios de patas: frente e trás de um lado com a do meio do outro. Três no chão, três no ar; o corpo de ferro balança por cima deles."""
    trio = (0.0, 0.5, 0.5, 0.0, 0.0, 0.5)
    passo = lambda t: dict(pes=[pousa(t, k, 0.58, 4.8, 3.4) for k in trio], fase=t, sobe=0.6 * cos(2 * PI2 * t), tronco=(0.02 * sen(2 * PI2 * t), 0.055 * sen(PI2 * t), 0.045 * sen(PI2 * t), 0, 0, 0),
                           cab=(0, 0, 0, 0.05 * sen(2 * PI2 * (t - 0.12)), -0.05 * sen(PI2 * t), 0), boca=0.3 + 0.3 * sen(PI2 * t))

    def corre(t):
        ar = monte(t, 0.46, 0.12) + monte(t, 0.96, 0.12)
        return dict(pes=[pousa(t, k, 0.42, 7.6, 4.6) for k in trio], fase=t, sobe=-0.8, mundo=(0, 0, 0, 0, 0, 1.6 * ar), luz=0.5, tronco=(-0.10 + 0.05 * sen(2 * PI2 * (t + 0.05)), 0.04 * sen(PI2 * t), 0.03 * sen(PI2 * t), 0, 1.5, 0),
                    cab=(0, 0.5, -0.5, -0.30 + 0.05 * sen(2 * PI2 * (t - 0.12)), 0, 0), boca=0.2)
    par = lambda f, m, t: [(q[0] * l, q[1], q[2]) for q in (f, m, t) for l in (1, -1)]
    finca = dict(tronco=(-0.13, 0, 0, 0, -3.5, -0.4), cab=(0, 0, 0, 0.12, 0, 0), pes=par((2, 7, 0), (1.5, 6, 0), (1, 5, 0)), luz=0.4)
    senta = dict(tronco=(0.09, 0, 0, 0, 1.0, -0.6), cab=(0, 0, 0, -0.10, 0, 0), pes=par((1, 3, 0), (1, 2, 0), (0, 2, 0)))
    # golpe: enfia o chifre rente ao chão e segura; avança e joga para cima, com o corpo inteiro atrás
    arma = dict(tronco=(-0.17, 0, 0, 0, -5, 0.5), cab=(0, -0.5, 0.8, -0.62, 0, 0), boca=0.9, luz=0.4, pes=par((1.5, 1, 0), (1, 0, 0), (0.5, 0, 0)))
    entra = dict(tronco=(-0.10, 0, 0, 0, 6, 0), cab=(0, 1, 0.6, -0.50, 0, 0), boca=0.5, luz=0.4, pes=par((0, 6, 1.5), (0, 3, 0), (0, -2, 0)))
    joga = dict(tronco=(0.30, 0, 0, 0, 8, 2.5), cab=(0, 0, 1, 0.58, 0, 0), boca=1.0, luz=0.6, pes=par((0, 7, 5), (0.5, 4, 0), (0.5, -1, 0)))
    # especial: encolhe, a couraça treme e as frestas incham; abre as tampas e solta o vapor para a frente, e o coice o empurra para trás
    enche = lambda k, luz, t=0.0, x=0.0: dict(tronco=(0.10 * k, 0.05 * sen(PI2 * 3 * t) * luz, 0, 0.7 * sen(PI2 * 3 * t) * luz, -2.5 * k, -1.2 * k), cab=(0, -1.5 * k, 0, -0.16 * k, 0, 0), luz=luz, racha=x, boca=0.2, pes=par((2 * k, 0, 0), (2 * k, 0, 0), (2 * k, 0, 0)))
    solta_ = lambda z, t, x=1.0, luz=1.3: dict(tronco=(-0.14, 0.03 * sen(PI2 * 2 * t), 0, 0, z, -0.8), cab=(0, 1.0, 0, 0.20, 0.06 * sen(PI2 * 2 * t), 0), luz=luz, racha=x, boca=1.2, pes=par((3, 3, 0), (3, 1, 0), (2, -2, 0)))
    # morte: a fornalha tosse fogo, as patas cedem, a couraça arrebenta aberta e o ferro esfria
    # tomba de barriga, um pouco para o lado: chifre deitado, patas dobradas para dentro, chaminés quebradas no pé; a fornalha, à vista, é a última a apagar
    cede = lambda k, a, x, h=0.0, **m: dict(dict(morto=min(1.0, k), tronco=(-0.06 * k, -0.24 * k, 0, 0, 0, -1.8 * k + h), cab=(0, 0, -2.0 * k, -0.30 * k, 0.25 * k, -0.9 * k), apaga=a, racha=x, boca=0.7 * k), **m)
    vida = lambda l: [(d, dict(dict(fase=k / len(l)), **q)) for k, (d, q) in enumerate(l)]
    return dict(
        idle=(5, True, vida([(d, dict(sobe=0.9 * k, luz=0.32 * k, cab=(0, 0, 0, -0.04 * k, 0, 0), boca=b_)) for d, k, b_ in ((1.5, 0, 0), (1, 0.45, 0.4), (1, 0.85, 0), (1.5, 1.0, 0), (1, 0.6, 0.4), (1, 0.2, 0))])),
        walk=(12, True, ciclo(8, passo), (4.8, 0.58)),
        run=(20, True, ciclo(8, corre), (7.6, 0.42)),
        freia=(11, False, vida([(1, vai(corre(0), finca, 0.7)), (1.6, finca), (1.1, vai(finca, senta, 0.6)), (1.2, senta), (1, vai(senta, {}, 0.6))])),
        attack=(12, False, vida([(1, vai({}, arma, 0.45)), (1, vai({}, arma, 0.9)), (3.2, arma), (0.7, entra), (2, joga), (1.2, vai(joga, dict(tronco=(-0.06, 0, 0, 0, 5, -0.6)), 0.6)), (1.3, dict(tronco=(-0.05, 0, 0, 0, 3.5, -0.8), cab=(0, 0, 0, -0.12, 0, 0))), (1.1, dict(tronco=(0, 0, 0, 0, 1.2, 0)))]), 0, 4),
        special=(10, False, vida([(1.1, enche(0.5, 0.4)), (1.1, enche(0.9, 0.7, 0.05)), (0.9, enche(1.0, 0.9, 0.25, 0.10)), (0.9, enche(1.05, 1.0, 0.08, 0.16)), (0.9, enche(1.1, 1.1, 0.25, 0.24)), (0.9, enche(1.15, 1.2, 0.08, 0.32)), (1, solta_(5, 0.1)), (1, solta_(3.5, 0.35, 1.08)),
                                  (1, solta_(2, 0.6, 1.0, 1.1)), (1, solta_(1, 0.85, 0.92, 0.8)), (1.3, dict(tronco=(-0.05, 0, 0, 0, 0.5, -1.4), racha=0.5, luz=0.3, cab=(0, 0, 0, -0.10, 0, 0), boca=0.5)), (0.8, dict(tronco=(0, 0, 0, 0, 0, -1.6), sobe=-0.4)), (1.4, dict(tronco=(0, 0, 0, 0, 0, -0.5)))]), 0, 6),
        hurt=(10, False, vida([(1, dict(tronco=(0.12, 0.12, 0.12, 0, -4.5, 0.5), cab=(0, -1, 0, 0.30, 0.2, 0), luz=0.9, racha=0.18, boca=0.9, pes=par((0, 1, 3), (0, 0, 0), (0, 0, 0)))), (1.3, dict(tronco=(0.04, 0.05, 0.05, 0, -2.6, -0.5), cab=(0, 0, 0, 0.08, 0.08, 0), luz=0.4)), (1.2, dict(tronco=(0, 0, 0, 0, -0.8, 0)))])),
        death=(9, False, vida([(1.3, dict(tronco=(0.24, 0.08, 0, 0, -4, 2), cab=(0, -1, 1, 0.42, 0.15, 0), luz=1.5, racha=0.35, boca=1.2, pes=par((1, 2, 8), (0, 0, 0), (0, 0, 0)))), (1, cede(0.25, 0.2, 0.25, luz=0.9)), (0.8, cede(0.6, 0.3, 0.7, luz=0.8)), (1.3, cede(0.9, 0.4, 1.1, -0.9, luz=0.5)),
                               (1, cede(0.96, 0.44, 0.75, 0.9, luz=0.3)), (1.4, cede(1.0, 0.6, 0.50)), (1.4, cede(1.0, 0.80, 0.55)), (4, cede(1.0, 1.0, 0.55))])))


def lobo():
    """Bicho comum: sem especial. Orelha e cauda contam o humor: baixas no medo e no golpe, soltas no passo, altas no uivo."""
    cheio = dict(sobe=0.8, cab=(0, 0, -0.3, -0.05, 0, 0), cauda=0.05, varre=0.25)
    olha = lambda y, **m: dict(dict(cab=(0, 0, 0.6, 0.06, y, 0), ouvido=-0.25), **m)
    # farejar: o focinho vai ao chão e varre de um lado para o outro, com puxadas curtas de ar
    cheira = lambda y, k=0.0: dict(tronco=(-0.14, 0, 0, 0, 1.0, -1.0), cab=(0, 3.5, -6.0 + 0.6 * k, -0.66 + 0.07 * k, y, 0), pes=[(0, 1.5, 0), (0, 3, 0), (0, 0, 0), (0, 0, 0)], cauda=-0.05, varre=y * 2, ouvido=0.1 * k)
    # uivar: finca, encolhe a cabeça, joga o focinho para o céu e segura, com o peito cheio
    junta_ = dict(tronco=(-0.05, 0, 0, 0, -1.0, -0.8), cab=(0, -1.0, -2.5, -0.40, 0, 0), ouvido=0.5, cauda=-0.1)
    uiva = lambda k, b_: dict(tronco=(0.16, 0, 0, 0, -1.5, -0.6 + 0.3 * k), sobe=0.5 * k, cab=(0, -2.0, 1.5 + 0.3 * k, 0.92 + 0.05 * k, 0, 0), boca=b_, ouvido=0.9, cauda=0.0, pes=[(0, 1, 0), (0, 1, 0), (0, 2, 0), (0, 2, 0)])
    # golpe: abaixa a frente e recua por cima das patas de trás, orelha colada, e segura; salta com a boca aberta e fecha embaixo
    arma = dict(tronco=(-0.17, 0, 0, 0, -5.0, -2.0), cab=(0, -2.0, -0.5, 0.08, 0, 0), ouvido=1.0, boca=0.35, cauda=0.35, pes=[(0.5, 2, 0), (-0.5, 1, 0), (0, 0, 0), (0, 0, 0)])
    salta = dict(mundo=(0, 0, 0, 0, 3, 2.6), tronco=(0.16, 0, 0, 0, 3, 0.5), cab=(0, 1.5, 0.5, 0.18, 0, 0), ouvido=1.0, boca=1.5, cauda=0.2, pes=[(0, 7, 5), (0, 6, 6), (0, -6, 0), (0, -7, 0)])
    morde = dict(mundo=(0, 0, 0, 0, 5, 0), tronco=(-0.10, 0, 0.05, 0, 4, -1.0), cab=(0, 2.5, -0.5, -0.30, 0.10, 0.12), ouvido=1.0, boca=0.15, cauda=0.3, varre=-0.6, pes=[(0.5, 5, 0), (-0.5, 4, 0), (0, -3, 0), (0, -2, 0)])
    puxa = dict(morde, tronco=(-0.06, 0, -0.08, 0, 1.0, -1.2), cab=(0, 0.5, 0.5, -0.12, -0.28, -0.22), varre=0.6)
    dor = [(d, dict(q, ouvido=1.0 * k, cauda=-0.15 * k)) for (d, q), k in zip(apanha4(1.1), (1, 0.8, 0.4))]
    return dict(
        idle=(4, True, [(1.6, {}), (1, vai({}, cheio, 0.5)), (1.6, cheio), (1, vai({}, cheio, 0.5)), (1.4, {}), (0.8, vai({}, olha(0.38), 0.6)), (2.4, olha(0.42)), (0.8, dict(vai({}, olha(0.38), 0.4), sobe=0.4))]),
        fareja=(8, False, [(1, vai({}, cheira(0), 0.5)), (1.2, cheira(0.0)), (0.8, cheira(0.16, 1)), (0.8, cheira(0.24)), (0.8, cheira(0.30, 1)), (1.0, cheira(0.10)), (0.8, cheira(-0.14, 1)), (0.8, cheira(-0.24)), (0.8, cheira(-0.28, 1)), (1.2, vai(cheira(0), {}, 0.5)), (2.4, olha(0.0, ouvido=-0.4))]),
        uiva=(8, False, [(1.2, vai({}, junta_, 0.6)), (1.8, junta_), (0.8, vai(junta_, uiva(0, 0.3), 0.6)), (1.4, uiva(0.2, 0.5)), (2.2, uiva(1.0, 0.8)), (1.6, uiva(0.7, 0.7)), (2.2, uiva(1.0, 0.8)), (1.8, uiva(0.3, 0.45)), (1.2, vai(uiva(0, 0.1), {}, 0.45)), (1.2, vai(uiva(0, 0), {}, 0.85))]),
        walk=(11, True, [(d, dict(q, varre=0.7 * sen(PI2 * k / 8), cauda=0.04)) for k, (d, q) in enumerate(anda4(6.0, 3.4, 0.5, 0.05))], (6.0, 0.66)),
        run=(15, True, [(d, dict(q, cauda=0.62 + 0.14 * sen(PI2 * (k / 8 - 0.2)), ouvido=0.75, boca=0.25)) for k, (d, q) in enumerate(galopa(11.5, 5.0, 3.4, 0.17, cab=-0.04))], (11.5, 0.30)),
        freia=(11, False, [(d, dict(q, cauda=c, ouvido=0.6)) for (d, q), c in zip(freia4(), (0.5, 0.3, 0.1, 0, 0))]),
        attack=(12, False, [(1, vai({}, arma, 0.45)), (1, vai({}, arma, 0.9)), (3.4, arma), (0.8, salta), (2, morde), (1.2, puxa), (1.3, vai(puxa, {}, 0.45)), (1.1, vai(puxa, {}, 0.8))], 0, 4),
        hurt=(10, False, dor),
        death=(9, False, [(d, dict(q, ouvido=min(1, 0.3 * k), cauda=-0.05 * min(k, 3))) for k, (d, q) in enumerate(morre4(5, 15))]))


# O que o jogo toca de data/world/efeitos.json (ou fx_lote1) em cada quadro: {ação: {quadro: (efeito, força, px adiante[, altura do corpo])}}.
# Passo pesado cai nos quadros 0 e n/2, como Efeitos.passos espera.
EVENTOS = {
    "caranguejo": dict(walk={0: ("passo_pesado", 0.5, 0), 4: ("passo_pesado", 0.5, 4)}, run={0: ("passo_pesado", 1.0, -6), 4: ("passo_pesado", 1.0, 4)}, freia={0: ("dash_para", 1.2, 8), 1: ("freia_trilha", 1.6, 6)}, attack={4: ("pancada", 1.0, 30)},
                       special={1: ("passo_pesado", 1.0, 0), 7: ("runa_estoura", 1.0, 0), 9: ("pancada", 1.0, 0)}, death={3: ("passo_pesado", 0.9, 0), 4: ("pancada", 1.4, 0)}),
    "jacare": dict(walk={0: ("passo_pesado", 0.4, 8), 4: ("passo_pesado", 0.4, 8)}, run={0: ("passo_pesado", 0.9, -8), 4: ("passo_pesado", 0.9, 10)}, freia={0: ("dash_para", 1.2, 12), 1: ("freia_trilha", 1.6, 8), 2: ("pancada", 0.9, 0)}, attack={4: ("passo_pesado", 0.8, 14)},
                   special={1: ("passo_pesado", 0.7, 0), 3: ("passo_pesado", 0.4, 0), 4: ("raizes", 1.0, 0), 5: ("dash_sai", 0.8, 0), 6: ("pancada", 1.4, 18)}, death={3: ("pancada", 1.2, 10)}),
    "jacare:comum": dict(run={0: ("passo_pesado", 0.8, -8), 4: ("passo_pesado", 0.8, 10)}, freia={0: ("dash_para", 1.0, 12), 1: ("freia_trilha", 1.4, 8), 2: ("pancada", 0.8, 0)}, attack={4: ("passo_pesado", 0.7, 14)}, death={3: ("passo_pesado", 1.0, 0), 5: ("passo_pesado", 1.0, 0), 7: ("pancada", 1.2, 0)}),
    "besouro": dict(idle={3: ("fumo_chamine", 1.0, -14, 28)}, walk={0: ("passo_pesado", 0.5, 0), 4: ("passo_pesado", 0.5, 6)}, run={0: ("passo_pesado", 1.0, -8), 2: ("fumo_chamine", 1.0, -18, 28), 4: ("passo_pesado", 1.0, 8), 6: ("fumo_chamine", 1.0, -18, 28)}, freia={0: ("dash_para", 1.3, 10), 1: ("freia_trilha", 1.8, 8)},
                    attack={3: ("corre", 1.0, 0), 4: ("passo_pesado", 0.8, 16)}, special={2: ("fumo_chamine", 1.5, -14, 28), 4: ("fumo_chamine", 1.5, -14, 28), 6: ("bafo", 1.0, 20), 11: ("passo_pesado", 1.0, 0)},
                    death={0: ("fumo_chamine", 2.0, -14, 28), 3: ("pancada", 1.8, 22), 5: ("fumo_chamine", 1.5, -14, 16), 6: ("fumo_chamine", 1.0, -14, 14)}),
    "caranguejo:comum": dict(run={2: ("corre", 0.4, -2)}, death={4: ("corre", 0.4, 0)}),
    "morcego": dict(special={4: ("fumo_some", 1.0, 0, 24)}, special_vai={0: ("fumo_some", 0.3, -8, 16), 3: ("fumo_some", 0.3, -8, 16)}, special_fim={1: ("fumo_some", 1.0, 0, 24), 5: ("esp_sombra", 0.8, 12, 16)}, death={4: ("corre", 0.8, 0)}),
    "javali": dict(run={0: ("passo_pesado", 0.7, 0), 4: ("passo_pesado", 0.7, 8)}, freia={0: ("dash_para", 1.0, 6), 1: ("freia_trilha", 1.2, 4)}, special={2: ("corre", 1.0, 8), 4: ("corre", 1.0, 8), 6: ("dash_sai", 0.7, 0)},
                   special_vai={0: ("passo_pesado", 1.1, 0), 2: ("corre", 1.4, -8), 4: ("passo_pesado", 1.1, 8), 6: ("corre", 1.4, -8)},
                   special_fim={0: ("dash_para", 1.2, 6), 1: ("freia_trilha", 1.6, 4)}, death={5: ("passo_pesado", 1.3, 0)}),
    "urso": dict(walk={0: ("passo_pesado", 0.6, -8), 4: ("passo_pesado", 0.6, 8)}, run={0: ("passo_pesado", 1.2, -8), 4: ("passo_pesado", 1.2, 10)}, freia={0: ("dash_para", 1.4, 9), 1: ("freia_trilha", 1.8, 6)}, attack={5: ("passo_pesado", 1.0, 18)},
                 special={5: ("pancada", 1.7, 20)}, death={2: ("passo_pesado", 0.9, 12), 5: ("pancada", 1.4, 0)}),
    "escorpiao": dict(special={5: ("ferroada", 1.0, 32)}, death={4: ("passo_pesado", 0.6, 0)}),
    "sapo": dict(walk={2: ("corre", 0.8, -14), 6: ("pouso", 1.0, 0)}, run={2: ("corre", 1.0, -14), 6: ("pouso", 1.2, 0)}, special={5: ("fatuo", 1.0, 25)}),
    "aranha": dict(attack={4: ("passo_pesado", 0.5, 14)}, special={4: ("fio", 1.0, 0)}, death={4: ("passo_pesado", 0.6, 0)}),
    "lobo": dict(run={0: ("passo_pesado", 0.4, 0), 4: ("passo_pesado", 0.4, 8)}, freia={0: ("dash_para", 0.8, 6), 1: ("freia_trilha", 1.0, 4)}, attack={4: ("corre", 0.8, 10)}, death={5: ("passo_pesado", 1.0, 0)}),
    "salamandra": dict(special={5: ("brasa_sai", 1.0, 0)}, special_fim={0: ("dash_para", 0.7, 6)}),
}
ACOES = dict(javali=javali, urso=urso, escorpiao=escorpiao, sapo=sapo, salamandra=salamandra, aranha=aranha, morcego=morcego, caranguejo=caranguejo, jacare=jacare, besouro=besouro, lobo=lobo)


def eventos(chave):
    """O comum toca os mesmos do monstro, na força do tamanho dele, se não tiver os seus."""
    return EVENTOS.get(chave) or EVENTOS[chave.partition(":")[0]]


def acoes(chave):
    """{ação: dict(fps, loop, quadros, passada, hit)}; o comum não tem especial."""
    esp, _, comum = chave.partition(":")
    out = {}
    for nome, (fps, loop, quadros, *r) in ACOES[esp]().items():
        if nome.startswith("special") if comum else nome.endswith("_comum"):
            continue
        nome = nome.removesuffix("_comum")                                   # o comum pode ter a sua (a morte de quem não carrega magia)
        fps *= M.COMUNS[esp].get("pressa", 1) if comum and loop and nome != "idle" else 1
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


CAMINHO = {"left": "down", "right": "down", "down": "left", "up": "left", "down_left": "down_right", "up_right": "down_right", "up_left": "down_left", "down_right": "down_left"}


def de_lado(dire, pose):
    """Quem anda de lado: para onde ele se vira indo para `dire`, e a pose (feita como se fosse para a frente) deitada nesse rumo."""
    vista = CAMINHO[dire]
    x, y = (sum({"left": -1, "right": 1}.get(k, 0) for k in dire.split("_")), sum({"up": -1, "down": 1}.get(k, 0) for k in dire.split("_")))
    n, espelho = math.hypot(x, y), -1 if "right" in vista else 1
    x, y, F = x / n * espelho, y / n, VISTAS[vista.replace("right", "left")]
    r, z = -F[1] * x + F[0] * y, F[0] * x + F[1] * y                         # o caminho nos eixos do bicho
    lado = 1 if r > 0 else -1
    pes = [(v[0] + r * v[1], z * v[1], v[2]) for v in pose["pes"]]
    pt, _, yw, _, m, h = pose.get("tronco", (0,) * 6)
    return vista, dict(pose, pes=pes if lado > 0 else [pes[i ^ 1] for i in range(len(pes))], tronco=(0, -pt * lado, yw, r * m, z * m, h), olhos=(pose.get("olhos", (0, 0))[1] * lado, 0))


def quadro(tarefa):
    chave, sub, dire, pose = tarefa
    if "de_lado" in pose:
        dire, pose = de_lado(dire, {k: v for k, v in pose.items() if k != "de_lado"})
    esp, _, comum = chave.partition(":")
    b = M.monta(esp, dire, sub, bool(comum), tela=(W, H, OX, OY), **pose)
    return b.fim().copy(), [round(v, 2) for v in b.sombra()]


def ponta_do_fio(esp, acao, dire):
    """Onde está a fiandeira em cada quadro, em px da tela a partir do pé (é dela que o jogo puxa o fio do especial)."""
    return [[round(float(v), 1) for v in M.monta(esp, dire, tela=(W, H, OX, OY), **p).fio] for _, p in ACOES[esp]()[acao][2]]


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
    pontas = {f"special_{d}": ponta_do_fio(chave, "special", d) for d in DIRS} if chave == "aranha" else {}
    anims["death"] = anims["death_left"]                                     # Enemy.gd toca "death"
    parado = res["idle", "down"][0][0][..., 3] > 125
    alto = OY - int(np.nonzero(parado.any(1))[0][0])
    os.makedirs(pasta, exist_ok=True)
    Image.fromarray(im).save(os.path.join(pasta, nome + ".png"), optimize=True)
    json.dump(dict(id=nome, cell=[int(cw), int(ch)], anchor=[int(OX - x0), int(OY - y0)], body_height=alto, passada={a: e["passada"] for a, e in ac.items() if e["passada"]},
                   eventos={a: {str(k): v for k, v in e.items()} for a, e in eventos(chave).items() if a in ac}, anims=anims, sombra=sombra, **({"fio": pontas} if pontas else {}), generated_by="tools/sprites/monstros_anim.py"), open(os.path.join(pasta, nome + ".json"), "w"))
    return cw, ch, im.shape


if __name__ == "__main__":
    pasta, ids = sys.argv[1], sys.argv[2:] or ["javali", "javali:comum", "urso", "urso:comum", "escorpiao", "sapo", "salamandra"]
    with Pool(4) as pool:
        for i in ids:
            print(i, folha(i, rende(pool, i), pasta))
