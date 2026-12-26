#!/usr/bin/env python3
"""Morte do minotauro com o corpo de sempre (minotauro.py, que não muda), do mesmo jeito da do ogro (ogro_morte.py): cai nos dois joelhos,
o machado escapa, ele ergue a cabeça e urra uma vez, os chifres pesam e o corpo tomba de lado. Pose em px da tela: (x, altura)."""
import math

import escultor
import minotauro as M
from arma_na_mao import anota, monta
from escultor import Boneco, Tela, ik
from ogro_morte import TelaCai, quadro_2d

COM_CABECA, COM_TRONCO = ("juba", "cabeca"), ("rabo", "tronco", "pano")


def minotauro_cai(vista, p):
    t = TelaCai(260, 200, 130, 150)

    class Caixa(Boneco):
        def __init__(self, v, _):
            super().__init__(v, t)

        def fim(self):
            partes = {}
            for chave, _, fn, membro in sorted(self.fila, key=lambda f: (f[0], f[1])):
                partes.setdefault(membro, []).append(fn)
            bacia, nuca = self.p((0, 0, 20.0)), self.p((0, 1.5, 38.0))
            tronco = quadro_2d(p["tomba"], bacia, (p["bacia"][0], -p["bacia"][1]))
            t.gira(*tronco, p["larg"])
            pesc = t.leva(*nuca)
            cabeca = quadro_2d(p["tomba"] + p["cab"], nuca, (pesc[0] + p["pesc"][0], pesc[1] - p["pesc"][1]))
            ombro = {l: t.leva(*self.p((17.0 * l, 0, 36.0))) for l in (1, -1)}
            anca = {l: t.leva(*self.p((6.6 * l, 0, 20.0))) for l in (1, -1)}
            for nome in p["ordem"]:
                if nome in ("tronco", "cabeca"):
                    t.gira(*(tronco + (p["larg"],) if nome == "tronco" else cabeca))
                    for parte in COM_TRONCO if nome == "tronco" else COM_CABECA:
                        for fn in partes[parte]:
                            t.agora = parte
                            fn()
                    continue
                t.gira(0)
                membro, l = nome[:-1], 1 if nome[-1] == "+" else -1
                t.agora, k = f"{membro}{l}", 0 if l > 0 else 1
                longe = -0.22 if nome in p["longe"] else 0.0
                if membro == "perna":
                    a, (x, h) = anca[l], p["pes"][k]
                    j = ik(a, (x, -h), 9.0, 8.4, p["dobra"][k])
                    bx, bh = p["bico"][k]
                    n = math.hypot(bx, bh) or 1.0
                    g = t.novo()                                              # casco, na ponta da canela
                    t.osso((x, -h), (x + bx / n * 3.4, -h - bh / n * 3.4), 3.6, 4.0, M.CASCO, g=g)
                    g = t.novo()
                    t.osso(j, (x, -h), 5.0, 3.6, M.PELE, luz=longe - 0.06, g=g)
                    t.osso(a, j, 7.4, 5.6, M.PELE, luz=longe)
                else:
                    a, (x, h) = ombro[l], p["maos"][k]
                    d = math.hypot(x - a[0], -h - a[1])
                    if d > 22.0:                                              # a mão não estica além do osso
                        x, h = a[0] + (x - a[0]) * 22.0 / d, -(a[1] + (-h - a[1]) * 22.0 / d)
                    j = ik(a, (x, -h), 11.6, 11.0, p["dobra"][2 + k])
                    br.append(t.osso(a, j, 5.8, 4.8, M.PELE, luz=longe))
                    t.agora = "tronco"
                    br.append(t.elipse(a[0], a[1] + 0.6, 7.0, 6.6, M.PELE, luz=longe + 0.06))
                    t.agora = f"{membro}{l}"
                    ponto = lambda q: (j[0] + (x - j[0]) * q, j[1] + (-h - j[1]) * q)
                    br.append(t.osso(j, (x, -h), 5.0, 3.8, M.PELE, luz=longe + 0.02))
                    br.append(t.osso(ponto(0.52), ponto(0.7), 4.6, 4.4, M.COURO, min_tom=1, max_tom=2))
                    g = t.novo()
                    t.elipse(x, -h, 4.2, 4.0, M.PELE, luz=longe + 0.08, g=g)
                    for u in (-1.6, 0, 1.6):
                        t.px(x + u, -h + 1.4, M.PELE, 2)
                    anota(t, "main" if l == p.get("armada", 1) else "off", j, (x, -h), 4.2, g, nome in p["longe"])
            t.gira(0)
            return t
    br, antes, olho = [], M.Boneco, M.OLHO
    M.Boneco = Caixa
    if not p["vivo"]:
        M.OLHO = (M.PELE[2], M.PELE[3])                                       # olho fechado: só o traço
    try:
        t2 = M.minotauro(vista, boca=p["boca"], rabo=p["rabo"])
    finally:
        M.Boneco, M.OLHO = antes, olho
    t2.partes_braco = br
    return t2


def desenha(vista, p):
    """(corpo com a arma, só o corpo), em RGBA. A direita é a queda da esquerda virada, com a luz do lado certo."""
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
    t = minotauro_cai(vista, p)
    corpo = t.imagem()
    if p["arma"] is None:
        return monta(t, vista, M.machado, p["ang"], t.cabeca, -1 if vista == "up" else 1, fixo=True, atras=p["atras"])[0], corpo
    c = Tela(t.w, t.h, t.ox, t.oy)                                            # solta: pega (x, h) no chão, por baixo do corpo
    M.machado(c, p["arma"][0], -p["arma"][1], math.radians(p["ang"]), p["gume"])
    c.limpa()
    c.contato()
    m, out = c.mat > 0, corpo.copy()
    if p["atras"]:
        m &= t.mat == 0
    out[m] = c.imagem()[m]
    return out, corpo


# ─── A queda (dado; os campos são os do ogro) ────────────────────────────────
BASE = dict(tomba=0, larg=1.0, cab=0, pesc=(0, 0), boca=0, vivo=1, arma=None, atras=False, gume=1, po=None, luz=0.0, treme=0, rabo=0.0, bico=((0, -1), (0, -1)), longe=())
PELADO = dict(BASE, bacia=(0, 20), dobra=(1, 1, -1, -1))
QUEDA = {
    "left": (dict(PELADO, pes=((-3, 5.4), (4, 3.6)), maos=((-14, 21), (9, 15)), ang=142, longe=("braco+", "perna+"), ordem=("braco+", "perna+", "perna-", "tronco", "cabeca", "braco-")), [
        (1.2, dict(luz=0.4, bacia=(3.5, 19.6), tomba=-12, cab=-10, boca=2, maos=((-14, 27), (17, 24)), ang=130, rabo=1)),
        (1.2, dict(luz=0, bacia=(3.5, 17), tomba=6, cab=8, boca=1, maos=((-13, 17), (4, 22)), pes=((-3, 5.4), (9, 3.6)), ang=196, rabo=-1)),
        (1.0, dict(bacia=(2.5, 12.6), tomba=10, cab=16, maos=((-14, 12), (3, 16)), pes=((8, 4.4), (14, 3.4)), bico=((1, -0.4), (1, -0.2)), arma=(-24, 8), ang=176)),
        (1.6, dict(bacia=(2.0, 11.0), tomba=14, cab=22, boca=0, maos=((-11, 9), (2, 11)), pes=((12, 4.2), (16, 3.2)), bico=((1, 0), (1, 0)), arma=(-19, -8), ang=182, po=(6, 1.4), treme=0.6, rabo=0)),
        (1.0, dict(bacia=(2.5, 12.4), tomba=0, cab=-14, boca=1, maos=((-10, 13), (12, 13)), rabo=1)),
        (2.0, dict(bacia=(2.5, 12.8), tomba=-6, cab=-26, boca=2, maos=((-12, 17), (16, 14)))),
        (1.0, dict(bacia=(2.0, 11.0), tomba=16, cab=10, boca=0, maos=((-12, 9), (-2, 10)), rabo=0)),
        (0.8, dict(bacia=(2.5, 10.8), tomba=46, cab=8, maos=((-24, 8), (-18, 8)))),
        (0.7, dict(bacia=(4.0, 11.0), tomba=74, cab=-4, maos=((-31, 7), (-28, 5)), pes=((17, 5), (19, 4)))),
        (1.4, dict(bacia=(6.0, 10.0), tomba=93, cab=-12, boca=1, maos=((-30, 6), (-26, 3)), pes=((21, 9), (22, 6.4)), bico=((1, 0.8), (1, 0.6)), po=(-10, 2.6), treme=1.2, rabo=1)),
        (0.9, dict(bacia=(6.0, 11.4), tomba=88, cab=-6, maos=((-29, 7), (-25, 5)), pes=((22, 6), (23, 4)))),
        (1.4, dict(bacia=(6.0, 10.0), tomba=93, cab=-4, boca=0, vivo=0, maos=((-28, 5), (-23, 3)), pes=((22.5, 5.6), (23.5, 3.4)), bico=((1, 0.1), (1, 0)), po=(-16, 1.0), rabo=0)),
        (6.0, dict(bacia=(6.0, 9.6), cab=0))]),
    "down": (dict(PELADO, pes=((-7.5, 4.0), (7.5, 4.6)), maos=((-21, 17), (21, 17)), dobra=(1, -1, -1, 1), ang=142, ordem=("perna+", "perna-", "tronco", "cabeca", "braco+", "braco-")), [
        (1.2, dict(luz=0.4, bacia=(0, 20.4), tomba=-5, cab=-8, boca=2, maos=((-24, 28), (25, 28)), ang=132, rabo=1)),
        (1.2, dict(luz=0, bacia=(0.5, 17), tomba=3, cab=6, pesc=(0, -1.5), boca=1, maos=((-20, 14), (8, 22)), pes=((-8, 4.0), (9, 4.6)), ang=205, rabo=-1)),
        (1.0, dict(bacia=(0.5, 12.6), tomba=2, cab=2, pesc=(0, -3), maos=((-19, 13), (9, 17)), pes=((-9, 3.6), (9, 4.0)), arma=(-26, 7), ang=170)),
        (1.6, dict(bacia=(0.5, 11), tomba=2, cab=4, pesc=(0, -5), boca=0, maos=((-16, 8), (13, 9)), pes=((-9.5, 2.6), (9.5, 2.8)), arma=(-19, -5), ang=184, po=(0, 1.4), treme=0.6, rabo=0)),
        (1.0, dict(bacia=(0.5, 12.4), tomba=0, cab=-3, pesc=(0, -1), boca=1, maos=((-20, 12), (19, 12)), rabo=1)),
        (2.0, dict(bacia=(0.5, 13), tomba=-2, cab=-8, pesc=(0, 1.5), boca=2, maos=((-24, 15), (24, 15)))),
        (1.0, dict(bacia=(1.0, 11), tomba=-15, cab=2, pesc=(0, -3), boca=0, maos=((-16, 12), (24, 12)), rabo=0)),
        (0.8, dict(bacia=(1.5, 11.4), tomba=-42, cab=6, pesc=(0, -1), larg=0.94, ordem=("perna-", "perna+", "braco-", "tronco", "cabeca", "braco+"), maos=((-8, 14), (36, 9)), pes=((-9, 3.0), (5, 3.0)))),
        (0.7, dict(bacia=(0.5, 11.8), tomba=-70, cab=8, larg=0.84, maos=((-1, 15), (41, 4)), pes=((-14, 5), (-6, 3.2)))),
        (1.4, dict(bacia=(-2, 11.4), tomba=-92, cab=8, larg=0.70, boca=1, maos=((10, 22), (36, -2)), pes=((-19, 11), (-19, 3.4)), bico=((-1, 0.8), (-1, 0.3)), dobra=(1, -1, -1, -1), po=(16, 2.6), treme=1.2, rabo=1)),
        (0.9, dict(bacia=(-2, 12.8), tomba=-88, cab=2, maos=((8, 18), (36, 0)), pes=((-19, 10), (-19, 3.8)))),
        (1.4, dict(bacia=(-2, 11.0), tomba=-92, cab=-2, boca=0, vivo=0, maos=((9, 6), (35, -3)), pes=((-19, 8.6), (-20, 1.0)), bico=((-1, 0), (-1, -0.2)), po=(22, 1.0), rabo=0)),
        (6.0, dict(bacia=(-2, 10.6), cab=-5, maos=((10, 2.4), (35, -3.4))))]),
    "up": (dict(PELADO, pes=((7.5, 4.6), (-7.5, 4.0)), maos=((21, 17), (-21, 17)), dobra=(-1, 1, 1, -1), ang=38, atras=True, gume=-1, ordem=("perna+", "perna-", "tronco", "cabeca", "braco+", "braco-")), [
        (1.2, dict(luz=0.4, bacia=(0, 20.4), tomba=5, cab=8, maos=((24, 28), (-25, 28)), ang=48, rabo=1)),
        (1.2, dict(luz=0, bacia=(-0.5, 17), tomba=-3, cab=-6, pesc=(0, -1.5), maos=((20, 14), (-20, 14)), pes=((8, 4.6), (-9, 4.0)), ang=-25, rabo=-1)),
        (1.0, dict(bacia=(-0.5, 12.6), tomba=-2, cab=-2, pesc=(0, -3), maos=((20, 13), (-19, 12)), pes=((9, 4.0), (-9, 3.6)), arma=(26, 7), ang=10)),
        (1.6, dict(bacia=(-0.5, 11), tomba=-2, cab=-4, pesc=(0, -5), maos=((18, 9), (-18, 9)), pes=((9.5, 2.8), (-9.5, 2.6)), arma=(28, 1), ang=-4, po=(0, 1.4), treme=0.6, rabo=0)),
        (1.0, dict(bacia=(-0.5, 12.4), tomba=0, cab=3, pesc=(0, -1), maos=((20, 12), (-20, 12)), rabo=1)),
        (2.0, dict(bacia=(-0.5, 13), tomba=2, cab=8, pesc=(0, 1.5), maos=((24, 15), (-24, 15)))),
        (1.0, dict(bacia=(-1.0, 11), tomba=15, cab=-2, pesc=(0, -3), maos=((16, 12), (-24, 12)), rabo=0)),
        (0.8, dict(bacia=(-1.5, 11.4), tomba=42, cab=-6, pesc=(0, -1), larg=0.94, ordem=("perna-", "perna+", "braco-", "tronco", "braco+", "cabeca"), maos=((0, 32), (-36, 9)), pes=((9, 3.0), (-5, 3.0)))),
        (0.7, dict(bacia=(-0.5, 11.8), tomba=70, cab=-8, larg=0.84, maos=((-20, 34), (-41, 4)), pes=((14, 5), (6, 3.2)))),
        (1.4, dict(bacia=(2, 11.0), tomba=92, cab=-8, larg=0.70, maos=((-29, 22), (-18, -4)), pes=((19, 11), (19, 4)), bico=((1, 0.8), (1, 0.3)), po=(-16, 2.6), treme=1.2, rabo=1)),
        (0.9, dict(bacia=(2, 12.4), tomba=88, cab=-2, maos=((-29, 22), (-18, -3)), pes=((19, 10), (19, 4.4)))),
        (1.4, dict(bacia=(2, 10.8), tomba=92, cab=2, vivo=0, maos=((-31, 18), (-15, -5)), pes=((19, 8.6), (20, 1.4)), bico=((1, 0), (1, -0.2)), po=(-22, 1.0), rabo=0)),
        (6.0, dict(bacia=(2, 10.4), cab=5, maos=((-31, 17), (-14, -5))))]),
}


def passos(vista):
    est, lista = QUEDA["left" if vista == "right" else vista]
    est, out = dict(est), []
    for tempo, muda in lista:
        est = dict(est, po=None, treme=0)
        est.update(muda)
        out.append((tempo, est))
    return out
