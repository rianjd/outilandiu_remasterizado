#!/usr/bin/env python3
"""Morte do ogro com o corpo de sempre (ogro.py, que não muda): tronco e cabeça são as mesmas massas, pintadas já tombadas,
e pernas e braços se dobram entre a bacia, os ombros e o chão. Pose em px da tela: (x, altura), (0, 0) = chão entre os pés."""
import math

import numpy as np

import escultor
import ogro as O
from arma_na_mao import anota, monta
from escultor import Boneco, Tela, ik


class TelaCai(Tela):
    """Tela que também estreita o corpo no eixo dos ombros: de lado no chão, a largura vira profundidade."""

    def gira(self, ang, dx=0.0, dy=0.0, larg=1.0):
        super().gira(ang, dx, dy)
        self.larg = larg
        self.X = self.X / larg

    def _tela(self, x, y):
        return super()._tela(x * self.larg, y)

    def leva(self, x, y):
        c, s, dx, dy = self.giro
        x *= self.larg
        return x * c - y * s + dx, x * s + y * c + dy


def quadro_2d(ang, eixo, para):
    """(ang, dx, dy) que gira em volta de `eixo` e o leva para `para`."""
    a = -math.radians(ang)
    c, s = math.cos(a), math.sin(a)
    return a, para[0] - (eixo[0] * c - eixo[1] * s), para[1] - (eixo[0] * s + eixo[1] * c)


def ogro_cai(vista, p):
    """p: bacia (x, altura), tomba (graus, > 0 = para a esquerda da tela), larg, cab (graus a mais na cabeça), pes e maos
    ((x, h) do lado da arma, do outro), dobra (joelho direito, esquerdo, cotovelo direito, esquerdo: +1/-1), ordem, boca."""
    t = TelaCai(220, 150, 110, 115)

    class Caixa(Boneco):
        def __init__(self, v, _):
            super().__init__(v, t)

        def fim(self):
            partes = {}
            for chave, _, fn, membro in sorted(self.fila, key=lambda f: (f[0], f[1])):
                partes.setdefault(membro, []).append(fn)
            bacia = self.p((0, 0, 13.0))
            tronco = quadro_2d(p["tomba"], bacia, (p["bacia"][0], -p["bacia"][1]))
            nuca = self.p((0, 1.0, 29.0))
            t.gira(*tronco, p["larg"])
            pesc = t.leva(*nuca)
            pesc = (pesc[0] + p["pesc"][0], pesc[1] - p["pesc"][1])
            cabeca = quadro_2d(p["tomba"] + p["cab"], nuca, pesc)
            ombro = {l: t.leva(*self.p((11.6 * l, 0, 25.0))) for l in (1, -1)}
            anca = {l: t.leva(*self.p((5.0 * l, 0, 13.0))) for l in (1, -1)}
            for nome in p["ordem"]:
                if nome in ("tronco", "cabeca"):
                    t.gira(*(tronco + (p["larg"],) if nome == "tronco" else cabeca))
                    for fn in partes[nome]:
                        t.agora = nome
                        fn()
                    continue
                t.gira(0)
                membro, l = nome[:-1], 1 if nome[-1] == "+" else -1
                t.agora = f"{membro}{l}"
                k = 0 if l > 0 else 1
                longe = -0.22 if nome in p["longe"] else 0.0
                if membro == "perna":
                    a, (x, h) = anca[l], p["pes"][k]
                    j = ik(a, (x, -h), 6.0, 6.0, p["dobra"][k])
                    g = t.novo()
                    t.osso(j, (x, -h), 3.9, 3.2, O.PELE, luz=longe - 0.05, g=g)
                    bx, bh = p["bico"][k]
                    t.osso((x, -h + 0.8), (x + bx, -h + 0.8 - bh), 2.6, 2.3, O.PELE, luz=longe - 0.05, g=g)
                    t.osso(a, j, 4.8, 4.1, O.PELE, luz=longe)
                    if vista != "up":
                        for u in (-1.4, 0.4):
                            t.px(x + bx * 1.7 + u * (abs(bh) > 1), -h + 1.6 - bh * 1.7 + u * (abs(bh) <= 1), O.OSSO, 1)
                else:
                    a, (x, h) = ombro[l], p["maos"][k]
                    j = ik(a, (x, -h), 8.2, 7.6, p["dobra"][2 + k])
                    d = math.hypot(x - a[0], -h - a[1])
                    if d > 15.6:                                              # a mão não estica além do osso
                        x, h = a[0] + (x - a[0]) * 15.6 / d, -(a[1] + (-h - a[1]) * 15.6 / d)
                    br.append(t.osso(a, j, 4.1, 3.5, O.PELE, luz=longe - 0.02))
                    t.agora = "tronco"
                    br.append(t.elipse(a[0], a[1] + 0.4, 4.9, 4.7, O.PELE, luz=longe + 0.08))
                    t.agora = f"{membro}{l}"
                    br.append(t.osso(j, (x, -h), 3.6, 2.9, O.PELE, luz=longe + 0.02))
                    g = t.novo()
                    t.elipse(x, -h, 3.3, 3.1, O.PELE, luz=longe + 0.1, g=g)
                    for u in (-1, 1):
                        t.px(x + u, -h + 1, O.PELE, 2)
                    anota(t, "main" if l == p.get("armada", 1) else "off", j, (x, -h), 3.3, g, nome in p["longe"])
            t.gira(0)
            t.limpa()
            t.contato()
            return t
    br, antes = [], O.Boneco
    O.Boneco = Caixa
    olho = O.OLHO
    if not p["vivo"]:
        O.OLHO = (O.PELE[2], O.PELE[3])                                       # olho fechado: só o traço
    try:
        O.ogro(vista, boca=p["boca"])
    finally:
        O.Boneco, O.OLHO = antes, olho
    t.partes_braco = br
    return t


def desenha(vista, p):
    """(corpo com a arma, só o corpo), em RGBA. Da direita é a queda da esquerda virada, com a clava na outra mão do desenho e a luz do lado certo."""
    luz = escultor.LUZ.copy()
    if vista == "right":
        m, d = p["maos"], p["dobra"]
        escultor.LUZ[0] = -luz[0]
        try:
            return tuple(im[:, ::-1] for im in _desenha("left", dict(p, armada=-1, maos=(m[1], m[0]), dobra=(d[0], d[1], d[3], d[2]))))
        finally:
            escultor.LUZ[:] = luz
    return _desenha(vista, p)


def _desenha(vista, p):
    luz = escultor.LUZ.copy()
    t = ogro_cai(vista, p)
    corpo = t.imagem()
    if p["arma"] is None:
        out, _, _ = monta(t, vista, O.porrete, p["ang"], t.cabeca, -1 if vista == "up" else 1, fixo=True, atras=p["atras"])
    else:                                                                     # solta: pega (x, h) no chão, por cima ou por baixo do corpo
        c = Tela(t.w, t.h, t.ox, t.oy)
        O.porrete(c, p["arma"][0], -p["arma"][1], math.radians(p["ang"]))
        c.limpa()
        c.contato()
        m, out = c.mat > 0, corpo.copy()
        if p["atras"]:
            m &= t.mat == 0
        out[m] = c.imagem()[m]
    escultor.LUZ[:] = luz
    return out, corpo


# ─── A queda (dado) ──────────────────────────────────────────────────────────
# Leva o golpe, um joelho cede, ele se apoia na clava e teima em levantar; a clava escorrega e o corpo inteiro vai ao chão de uma vez.
# po = (x, força) da poeira do que bateu neste quadro; treme = o baque sacode a câmera.
BASE = dict(tomba=0, larg=1.0, cab=0, pesc=(0, 0), boca=0, vivo=1, arma=None, atras=False, po=None, luz=0.0, treme=0, bico=((0, 0), (0, 0)), longe=())
QUEDA = {
    "left": (dict(BASE, bacia=(0, 13), pes=((-3, 4), (3, 2.2)), maos=((-15, 17), (6, 9)), dobra=(1, 1, -1, -1), ang=150, bico=((-3, 0), (-3, 0)), longe=("braco+", "perna+"),
                  ordem=("braco+", "perna+", "perna-", "tronco", "cabeca", "braco-")), [
        (1.2, dict(luz=0.4, bacia=(2.5, 12.6), tomba=-13, cab=-12, boca=2, maos=((-15, 20), (13, 16)), ang=128)),
        (1.2, dict(luz=0, bacia=(2.5, 11.8), tomba=4, cab=4, boca=1, maos=((-13, 12), (13, 11)), pes=((-4, 4), (7, 2.2)), ang=196)),
        (1.0, dict(bacia=(2.0, 9.0), tomba=14, cab=6, maos=((-13, 12), (13, 8)), pes=((-6, 4), (11, 2.6)), ang=252)),
        (2.0, dict(bacia=(2.0, 7.6), tomba=16, cab=12, boca=0, maos=((-13.5, 13), (12, 5.5)), pes=((-6, 4), (13, 2.6)), ang=262, po=(4, 1.2))),
        (1.6, dict(bacia=(1.2, 9.4), tomba=10, cab=-8, boca=2, maos=((-13.5, 15), (10, 6.5)), ang=262)),
        (1.0, dict(bacia=(1.5, 7.4), tomba=26, cab=4, boca=1, maos=((-15, 8), (-4, 5)), pes=((-1, 3.4), (14, 2.6)), arma=(-22, 9), ang=226)),
        (0.8, dict(bacia=(1.5, 7.6), tomba=52, cab=-6, maos=((-20, 5), (-14, 5)), pes=((8, 3.2), (14, 2.6)), arma=(-28, 5), ang=200)),
        (0.7, dict(bacia=(3.0, 7.8), tomba=78, cab=-16, maos=((-24, 5), (-21, 4)), pes=((13, 4), (14.5, 3.4)), arma=(-31, 1), ang=180)),
        (1.4, dict(bacia=(4.0, 7.0), tomba=93, cab=-14, boca=2, maos=((-22, 4), (-20, 2.6)), pes=((15, 6.5), (16, 5)), bico=((1, 2.6), (1, 2.6)), arma=(-32, -2), ang=174, po=(-6, 2.2), treme=1)),
        (0.9, dict(bacia=(4.0, 8.4), tomba=88, cab=-6, boca=1, maos=((-21, 5), (-19, 4)), pes=((15.5, 4), (16.5, 2.8)))),
        (1.4, dict(bacia=(4.0, 7.0), tomba=93, cab=-2, boca=0, vivo=0, maos=((-20, 3.6), (-17, 2.4)), pes=((15.5, 4.4), (16.5, 2.6)), bico=((3, 0.6), (3, 0.2)), po=(-10, 0.9))),
        (6.0, dict(bacia=(4.0, 6.6), cab=2))]),
    "down": (dict(BASE, bacia=(0, 13), pes=((-5.4, 2.6), (5.4, 3.2)), maos=((-15.5, 12.4), (15, 12.5)), dobra=(1, -1, -1, 1), ang=125,
                  ordem=("perna+", "perna-", "tronco", "cabeca", "braco+", "braco-")), [
        (1.2, dict(luz=0.4, bacia=(0, 13.2), tomba=-5, cab=-10, boca=2, maos=((-18, 20), (18, 20)), ang=118)),
        (1.2, dict(luz=0, bacia=(0.5, 11.6), tomba=2, cab=6, pesc=(0, -1), boca=1, maos=((-16, 11), (6, 15)), pes=((-6, 2.6), (7, 3.2)), ang=205)),
        (1.0, dict(bacia=(0.5, 9.0), tomba=5, cab=6, pesc=(0, -2), maos=((-15, 12), (5, 12)), pes=((-6, 2.0), (8, 3.2)), ang=258)),
        (2.0, dict(bacia=(0.5, 7.6), tomba=6, cab=8, pesc=(0, -2.6), boca=0, maos=((-15, 13), (5, 9)), pes=((-6, 1.6), (9, 3.0)), ang=264, po=(-5, 1.2))),
        (1.6, dict(bacia=(0.5, 9.6), tomba=1, cab=-6, pesc=(0, 0), boca=2, maos=((-15, 15.4), (8, 9)), ang=264)),
        (1.0, dict(bacia=(1.0, 7.4), tomba=-16, cab=4, boca=1, maos=((-13, 10), (16, 9)), arma=(-19, 9), ang=236)),
        (0.8, dict(bacia=(1.5, 7.8), tomba=-44, cab=8, larg=0.95, ordem=("perna-", "perna+", "braco-", "tronco", "cabeca", "braco+"), maos=((-8, 7), (24, 6)), pes=((-7, 2.2), (4, 2.6)), arma=(-21, 4), ang=214)),
        (0.7, dict(bacia=(1.0, 8.6), tomba=-72, cab=12, larg=0.86, maos=((-3, 9), (28, 3)), pes=((-9, 3.4), (-3, 2.2)), arma=(-20, 0), ang=196)),
        (1.4, dict(bacia=(0.0, 8.6), tomba=-92, cab=10, larg=0.74, boca=2, maos=((2, 16), (26, -1)), pes=((-12, 8), (-12, 2.6)), bico=((-1.4, 2.4), (-2.4, 1.6)), dobra=(1, -1, -1, -1), arma=(-19, -4), ang=186, po=(12, 2.2), treme=1)),
        (0.9, dict(bacia=(0.0, 9.8), tomba=-88, cab=2, boca=1, maos=((1, 13), (26, 0)), pes=((-12, 7), (-12, 2.8)))),
        (1.4, dict(bacia=(0.0, 8.4), tomba=-92, cab=-2, boca=0, vivo=0, maos=((3, 5), (25, -2.4)), pes=((-12, 6), (-12.5, 0.6)), po=(16, 0.9))),
        (6.0, dict(bacia=(0.0, 8.0), cab=-6, maos=((4, 2.6), (25, -2.8))))]),
    "up": (dict(BASE, bacia=(0, 13), pes=((5.4, 3.2), (-5.4, 2.6)), maos=((15.5, 12.4), (-15, 12.5)), dobra=(-1, 1, 1, -1), ang=55, atras=True,
                ordem=("perna+", "perna-", "cabeca", "tronco", "braco+", "braco-")), [
        (1.2, dict(luz=0.4, bacia=(0, 13.2), tomba=5, cab=10, maos=((18, 20), (-18, 20)), ang=62)),
        (1.2, dict(luz=0, bacia=(-0.5, 11.6), tomba=-2, cab=-6, pesc=(0, -1), maos=((16, 11), (-15, 10)), pes=((6, 3.2), (-7, 2.6)), ang=-25)),
        (1.0, dict(bacia=(-0.5, 9.0), tomba=-5, cab=-6, pesc=(0, -2), maos=((16, 12), (-15, 8)), pes=((6, 3.0), (-8, 2.2)), ang=-78)),
        (2.0, dict(bacia=(-0.5, 7.6), tomba=-6, cab=-8, pesc=(0, -2.6), maos=((16, 13), (-14, 5)), pes=((6, 2.6), (-9, 1.8)), ang=-84, po=(5, 1.2))),
        (1.6, dict(bacia=(-0.5, 9.6), tomba=-1, cab=6, pesc=(0, 0), maos=((16, 15.4), (-14, 7)), ang=-84)),
        (1.0, dict(bacia=(-1.0, 7.4), tomba=16, cab=-4, maos=((14, 10), (-18, 9)), arma=(19, 9), ang=-56, atras=False)),
        (0.8, dict(bacia=(-1.5, 7.8), tomba=44, cab=-8, larg=0.95, ordem=("perna-", "perna+", "braco+", "tronco", "braco-", "cabeca"), pesc=(-0.5, -0.5), maos=((-4, 24), (-24, 6)), pes=((7, 2.6), (-4, 2.2)), arma=(21, 4), ang=-34)),
        (0.7, dict(bacia=(-1.0, 8.6), tomba=72, cab=-12, larg=0.86, maos=((-18, 24), (-27, 3)), pes=((9, 3.4), (3, 2.2)), arma=(20, 0), ang=-16)),
        (1.4, dict(bacia=(0.0, 8.2), tomba=92, cab=-10, larg=0.74, pesc=(0.6, -1.0), maos=((-22, 17), (-13, -3.6)), pes=((12, 8), (12, 3)), bico=((1.6, 2.2), (2.2, 1.6)), arma=(19, -4), ang=-6, po=(-12, 2.2), treme=1)),
        (0.9, dict(bacia=(0.0, 9.4), tomba=88, cab=-2, maos=((-22, 17), (-13, -3)), pes=((12, 7), (12, 3.2)))),
        (1.4, dict(bacia=(0.0, 8.0), tomba=92, cab=2, vivo=0, maos=((-24, 14), (-11, -4.4)), pes=((12, 6.4), (12.6, 1.2)), po=(-16, 0.9))),
        (6.0, dict(bacia=(0.0, 7.6), cab=6, maos=((-24, 13), (-10, -4.6))))]),
}


def passos(vista):
    est, lista = QUEDA["left" if vista == "right" else vista]
    est, out = dict(est), []
    for tempo, muda in lista:
        est = dict(est, po=None, treme=0)
        est.update(muda)
        out.append((tempo, est))
    return out
