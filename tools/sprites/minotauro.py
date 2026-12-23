#!/usr/bin/env python3
"""Minotauro refeito: corpo montado por direção (de frente é simétrico e virado para nós), 65 px com
os chifres; cabeça de touro, juba vermelha, saiote e machado do minotauro do jogo. As animações são
as do humano aprovado (chibi.py, via pose_humana.py), com o peso dele.

Uso: .venv/bin/python tools/sprites/criaturas.py minotaur"""
import math

import numpy as np

import build_sprites as B
import chibi
from escultor import Boneco, Tela, ik3, poeira
from arma_na_mao import Armado, anota
from pose_humana import Corpo, andar, leva, mistura

PELE = ((185, 117, 87), (168, 106, 75), (138, 76, 58), (92, 62, 46))       # luz, base, sombra; o último só em traço do rosto
JUBA = ((161, 62, 52), (140, 51, 41), (110, 39, 39))
SAIO = ((190, 176, 118), (171, 146, 98), (142, 112, 74), (108, 84, 58))
ACO = ((214, 217, 221), (180, 190, 194), (121, 132, 147), (96, 96, 112))
COURO = ((128, 92, 70), (109, 74, 65), (77, 52, 46))
CABO = ((128, 92, 70), (109, 74, 65), (77, 52, 46), (61, 41, 36))
OSSO = ((226, 225, 182), (219, 204, 167), (180, 152, 122))
CASCO = ((92, 74, 72), (61, 48, 52), (46, 34, 47))
OURO = ((203, 154, 74), (161, 110, 37))
OLHO = ((245, 220, 149), (46, 34, 47))
BOCA = ((61, 30, 30), (46, 34, 47))
TERRA = ((219, 204, 167), (180, 152, 122))

BASE = dict(sink=0, sway=0, lean=0, twist=0, head=(0, 0, 0), fr=(7.5, 1, 0), fl=(-7.5, -1, 0),
            hr=(22, 3, 20), hl=(-22, 3, 20), armada=1, estica=1.0, cot=(0.7, -0.9, -0.25), solto=1.4, boca=0, rabo=0.0, dust=(), tomba=None)


def minotauro(vista, **pose):
    q = dict(BASE, **pose)
    b = Boneco(vista, Tela(260, 200, 130, 150))
    b.t.lisos = (PELE, JUBA)
    t, perto = b.t, b.fundo
    frente, lado_, costas = (vista == v for v in ("down", "left", "up"))
    hip = 20.0 - q["sink"]
    peito = lambda r, z, h: b.vira((r + q["sway"], z + q["lean"] * (h - 20) / 20, h - q["sink"]), q["twist"])

    # rabo, com o tufo da cor da juba
    def rabo():
        g, s = t.novo(), q["rabo"]
        pts = [b.p(v) for v in ((0, -7, hip + 3), (2 + s, -13, hip + 1), (4 + 2 * s, -16, hip - 6), (4 + 3 * s, -16.5, hip - 11))]
        for i in range(3):
            t.osso(pts[i], pts[i + 1], 1.7 - 0.3 * i, 1.4 - 0.3 * i, PELE, g=g, luz=-0.1)
        t.osso(pts[3], (pts[3][0] + 0.6 * s, pts[3][1] + 3), 2.2, 1.0, JUBA)
    b.parte(5 if costas else -9, rabo, "rabo")

    # pernas: coxa grossa, canela fina, casco
    for lado, pe in ((1, q["fr"]), (-1, q["fl"])):
        coxa = (6.6 * lado + q["sway"] * 0.5, 0, hip)
        joelho, tornozelo = ik3(coxa, (pe[0], pe[1], pe[2] + 4.6), 9.0, 8.4, (0.3 * lado, 1, 0.2))
        longe = -0.22 if perto(coxa) < -1 else 0.0

        def perna(coxa=coxa, joelho=joelho, tornozelo=tornozelo, longe=longe):
            c = (tornozelo[0], tornozelo[1] + 1.2, tornozelo[2] - 2.4)
            x, y = b.p(c)
            w = b.largo(4.4, 5.2)
            g = t.novo()
            t.elipse(x, y + 0.6, w, 2.9, CASCO, g=g)
            t.elipse(x, y - 1.2, w - 0.9, 2.0, CASCO, luz=0.2, g=g)
            if frente:
                t.linha([(x, y + 0.4), (x, y + 2.6)], CASCO, 2)            # casco fendido
            g = t.novo()
            t.osso(b.p(joelho), b.p(tornozelo), 5.0, 3.6, PELE, luz=longe - 0.06, g=g)
            t.osso(b.p(coxa), b.p(joelho), 7.4, 5.6, PELE, luz=longe)
        b.parte(-6 + perto(coxa) * 0.1 + perto(tornozelo) * 0.05, perna, f"perna{lado}")

    # quadril; o saiote e o cinto vêm por cima da barriga
    b.parte(-3, lambda: b.massa((q["sway"] * 0.5, 0, hip + 2), 13.4, 10.2, 6.5, PELE), "tronco")

    def saiote():
        x, y = b.p((q["sway"] * 0.5, 0, hip))
        w = b.largo(13.2, 9.8)
        if lado_:
            t.poli([(x - w, y - 4), (x + 4, y - 4), (x + 3, y + 7), (x - 2, y + 9.5), (x - w - 1, y + 7.5)], SAIO, 1)
            dobras, brilho = (-5, 0), (-w + 1, -6.5)
        else:
            t.poli([(x - 9, y - 4), (x + 9, y - 4), (x + 8.5, y + 6.5), (x + 4.5, y + 10), (x, y + 8), (x - 4.5, y + 10), (x - 8.5, y + 6.5)], SAIO, 1)
            dobras, brilho = (-4, 1, 5), (-8, -5)
        for k in dobras:
            t.linha([(x + k, y), (x + k - (0.8 if k < 0 else 0), y + 8)], SAIO, 2, SAIO)
        for k in ((dobras[-1] + 2, dobras[-1] + 3) if not lado_ else (2,)):
            t.linha([(x + k, y - 1), (x + k, y + 7)], SAIO, 2, SAIO)
        t.linha([(x + brilho[0], y), (x + brilho[0], y + 5)], SAIO, 0, SAIO)
        t.poli([(x - w + 1, y - 6), (x + w - 1, y - 6), (x + w - 1, y - 2.4), (x - w + 1, y - 2.4)], CABO, 2)       # cinto
        t.linha([(x - w + 1.5, y - 5.4), (x + w - 3, y - 5.4)], CABO, 0)
        if not costas:
            fx = x - w + 3 if lado_ else x
            t.poli([(fx - 2.5, y - 6), (fx + 2.5, y - 6), (fx + 2.5, y - 1.8), (fx - 2.5, y - 1.8)], OURO, 0)
            t.linha([(fx - 1, y - 3), (fx + 1.6, y - 3)], OURO, 1)
    b.parte(0.5, saiote, "pano")

    # tronco: barriga, peitoral em duas massas, trapézio ligando ombro e pescoço
    def trapezio():
        """Desce do pescoço até o ombro, sem degrau (o ombro fica abaixo da orelha)."""
        for lado in (1, -1):
            t.osso(b.p(peito(5 * lado, -0.5, 41.0)), b.p(peito(15.5 * lado, 0, 37.0)), 4.6, 5.6, PELE)

    def tronco():
        if costas:
            b.massa(peito(0, 0, 27), 13.6, 10, 9.0, PELE, luz=-0.14)
            b.massa(peito(0, 0, 34.0), 17.6, 11, 9.0, PELE)
            trapezio()
            for lado in (1, -1):
                x, y = b.p(peito(8 * lado, 0, 33.5))
                t.elipse(x, y, 6.8, 7.0, PELE, ang=0.35 * lado, luz=0.06)
            return
        g = t.novo()
        b.massa(peito(0, 0, 33.6), 17.2, 11.5, 9.0, PELE, luz=-0.12, g=g, chato=0.85)
        trapezio()
        b.massa(peito(0, 0.8, 27.5), 13.2, 10.6, 9.0, PELE, luz=-0.02, chato=0.9)
        for lado in (-1, 1) if frente else (-1,):           # peito: um traço de um tom em cada lado
            t.linha([b.p(peito(k * lado, 11, h)) for k, h in ((1.5, 32.0), (7, 30.0), (12, 32.4))], PELE, 2, PELE)
        if frente:
            x, y = b.p(peito(0, 10, 25))
            t.linha([(x, y - 2), (x, y + 1)], PELE, 2, PELE)
    b.parte(0, tronco, "tronco")

    # juba atrás da cabeça e caindo no peito (de costas ela cobre a nuca e desce em ponta)
    hx = q["head"]
    cab = lambda r, z, h: peito(r + hx[0], z + hx[1] + (2.5 if costas else 6.0), h + hx[2])

    def fios(ls, tom):
        for a, c in ls:
            t.linha([b.p(a), b.p(c)], JUBA, 2, JUBA)

    def juba():
        g = t.novo()
        if costas:
            t.osso(b.p(peito(0, -4, 38)), b.p(peito(0, -9, 24)), 11.5, 1.6, JUBA, g=g)
            b.massa(cab(0, -5, 45.5), 13.0, 10, 11.0, JUBA, g=g)
            fios([(cab(-6, -9, 48), peito(-5, -9, 34)), (cab(-1, -9, 52), peito(-1, -9, 30)), (cab(5, -9, 47), peito(3, -9, 31))], 2)
            fios([(cab(1, -9, 50), peito(0.5, -9, 40)), (cab(-8, -9, 44), peito(-7, -9, 38)), (cab(8, -9, 45), peito(6, -9, 38))], 3)
            return
        b.massa(cab(0, -6, 43.5), 14.2, 9.5, 11.5, JUBA, luz=-0.05, g=g)
        if lado_:
            t.osso(b.p(cab(0, -9, 44)), b.p(peito(0, -13, 31)), 7.0, 1.4, JUBA, g=g)
            t.osso(b.p(cab(0, -1, 40)), b.p(peito(0, 9, 28)), 8.0, 1.2, JUBA, g=g)
            fios([(cab(-9, -7, 50), peito(-9, -11, 35)), (cab(-9, -3, 44), peito(-9, 2, 31)), (cab(-9, -9, 47), peito(-9, -8, 33))], 2)
            fios([(cab(-9, -5, 48), peito(-9, -5, 34))], 3)
        else:
            t.osso(b.p(cab(0, 0, 38)), b.p(peito(0, 9, 26.5)), 10.5, 1.2, JUBA, g=g)
            fios([(cab(-10, 0, 46), peito(-6, 8, 35)), (cab(11, 0, 45), peito(6, 8, 35)), (cab(-3, 4, 36), peito(-1, 9, 30))], 2)
            fios([(cab(9, 0, 42), peito(4, 9, 32)), (cab(3, 4, 36), peito(1.5, 9, 31))], 3)
    b.parte(2.4 if costas else 1.2, juba, "juba")

    faixa = []

    def chifre(lado):
        t.agora = "chifre"
        pts = [b.p(cab(r * lado, z, h)) for r, z, h in ((7, 0, 48.6), (12, 1.0, 49.4), (15.6, 2.5, 53.0), (16.2, 4.0, 58.2), (14.8, 4.5, 63.6))]
        g = t.novo()
        for i, (ra, rb) in enumerate(((3.1, 3.0), (3.0, 2.5), (2.5, 1.7), (1.7, 0.7))):
            t.osso(pts[i], pts[i + 1], ra, rb, OSSO, g=g, luz=-0.1 if perto(cab(lado, 0, 0)) < perto(cab(0, 0, 0)) - 0.5 else 0.12)

    def orelha(lado):
        t.agora = f"orelha{lado}"
        t.osso(b.p(cab(8 * lado, -1, 45.0)), b.p(cab(13.0 * lado, -1.5, 43.2)), 2.2, 1.0, PELE, luz=-0.1)

    def cabeca():
        ordem = sorted((1, -1), key=lambda l: perto(cab(6 * l, 0, 40)))
        if costas:
            for l in ordem:
                orelha(l)
                chifre(l)
            t.agora = "juba"
            b.massa(cab(0, 0, 47.5), 8.6, 8, 6.0, JUBA)
            return
        chifre(ordem[0])
        orelha(ordem[0])
        if frente:
            chifre(ordem[1])
            orelha(ordem[1])
        t.agora = "cabeca"
        g = t.novo()
        b.massa(cab(0, 0, 45.4), 8.8, 8.4, 7.4, PELE, luz=0.08, g=g)
        aberta = q["boca"]
        if aberta:                                          # queixo desce
            b.massa(cab(0, 8, 36.4 - aberta), 5.0, 5.0, 3.0, PELE, luz=-0.3)
        b.massa(cab(0, 7.0, 40.6), 6.4, 6.6, 4.9, PELE, luz=0.06)                # focinho
        t.agora = "topete"
        b.massa(cab(0, -1, 52.0), 6.4, 5.4, 3.0, JUBA)                           # topete
        if frente:
            x, y = b.p(cab(0, 7, 41))
            x, y = round(x), math.floor(y)
            par = lambda k: ((x + k, 1), (x - k - 1, -1))
            for k in (2, 3):
                for px, _ in par(k):                        # narinas
                    t.px(px, y + 1, BOCA, 0)
            for px, _ in par(3):
                t.px(px, y, PELE, 2)
            for k in range(4):                              # boca
                for px, _ in par(k):
                    t.px(px, y + 5 - (k == 3), BOCA, 0)
                    for i in range(aberta * 2 if k < 3 else 0):
                        t.px(px, y + 6 + i, BOCA, 1 if i else 0)
            for px, _ in par(1):                            # argola
                t.px(px, y + 2, OURO, 1)
                t.px(px, y + 3, OURO, 0)
            for px, _ in par(0):
                t.px(px, y + 4, OURO, 0)
            for px, d in par(4):                            # olhos bravos: sobrancelha desce para o meio
                t.px(px, y - 5, OLHO, 1)
                t.px(px + d, y - 5, OLHO, 0)
                t.px(px + 2 * d, y - 6, OLHO, 0)
                t.px(px - d, y - 5, PELE, 3)
                t.px(px, y - 6, PELE, 3)
                t.px(px + d, y - 6, PELE, 3)
                t.px(px + 2 * d, y - 7, PELE, 3)
                t.px(px + 3 * d, y - 7, PELE, 2)
                t.px(px, y - 4, PELE, 2)
                t.px(px + d, y - 4, PELE, 2)
            for px, _ in par(1):
                t.px(px, y - 8, PELE, 2)
                t.px(px, y - 7, PELE, 2)
        else:
            x, y = b.p(cab(0, 13.0, 41))
            x, y = round(x), math.floor(y)
            t.px(x + 1, y, BOCA, 0)
            t.px(x + 2, y - 1, PELE, 2)
            t.linha([(x + 1, y + 4), (x + 6, y + 4), (x + 8, y + 3)], BOCA, 0)
            for i in range(aberta * 2):
                t.linha([(x + 1.5, y + 5 + i), (x + 6, y + 5 + i)], BOCA, 1 if i else 0)
            for px, py, tom in ((0, 1, 1), (-1, 2, 0), (0, 3, 0), (1, 2, 1)):
                t.px(x + px, y + py, OURO, tom)
            t.px(x + 6, y - 5, OLHO, 1)
            t.px(x + 7, y - 5, OLHO, 0)
            t.px(x + 8, y - 6, OLHO, 0)
            for px, py in ((5, -6), (6, -6), (7, -6), (8, -7), (9, -7)):
                t.px(x + px, y + py, PELE, 3)
            t.linha([(x + 6, y - 4), (x + 8, y - 4)], PELE, 2)
            orelha(ordem[1])
            chifre(ordem[1])
    def cabeca_():
        antes = t.n
        cabeca()
        faixa.extend(range(antes + 1, t.n + 1))
    b.parte(2 if not costas else 2.2, cabeca_, "cabeca")

    # braços (a arma entra depois, presa à âncora: arma_na_mao.py)
    do_braco = []
    for l, mao in ((1, q["hr"]), (-1, q["hl"])):
        sobe = min(max((mao[2] - 36) / 16, 0), 1) * 3.5     # braço erguido levanta o ombro
        o = peito(17.4 * l, 0, 36.0 + sobe)
        cotovelo, punho = ik3(o, (mao[0] + q["sway"], mao[1] + q["lean"], mao[2] - q["sink"] + sobe * q["solto"]),
                              *(k * (q["estica"] if l == q["armada"] else 1) for k in (11.6, 11.0)), (q["cot"][0] * l,) + q["cot"][1:])

        def braco(o=o, cotovelo=cotovelo):
            do_braco.append(t.osso(b.p(o), b.p(cotovelo), 5.8, 4.8, PELE))
            x, y = b.p(o)
            t.agora = "tronco"                              # ombro emendado no tronco
            do_braco.append(t.elipse(x, y + 0.6, 7.0, 6.6, PELE))

        def antebraco(cotovelo=cotovelo, punho=punho, l=l):
            (ax, ay), (bx, by) = b.p(cotovelo), b.p(punho)
            do_braco.append(t.osso((ax, ay), (bx, by), 5.0, 3.8, PELE))
            ponto = lambda k: (ax + (bx - ax) * k, ay + (by - ay) * k)
            do_braco.append(t.osso(ponto(0.52), ponto(0.7), 4.6, 4.4, COURO, min_tom=1, max_tom=2))      # munhequeira
            g = t.novo()
            t.elipse(bx, by, 4.2, 4.0, PELE, g=g)
            for k in (-1.6, 0, 1.6):
                t.px(bx + k, by + 1.4, PELE, 2)
            anota(t, "main" if l == q["armada"] else "off", (ax, ay), (bx, by), 4.2, g, l == 1 and lado_)
        ko, km = perto(o), (perto(cotovelo) + perto(punho)) / 2
        b.parte(1 + ko * 0.02 if ko > -3 else -2 + ko * 0.05, braco, f"braco{l}")
        b.parte(3 + km * 0.1 if km > -2.5 else -1.5 + km * 0.02, antebraco, f"braco{l}")

    if q["tomba"]:
        t.gira(-math.radians(q["tomba"][0]), *q["tomba"][1:])
    b.fim()
    t.alisa({"tronco": 3, "cabeca": 2, "juba": 3, "topete": 2, "orelha1": 1, "orelha-1": 1, "rabo": 1, "perna1": 2, "perna-1": 2},
            {"tronco": 9, "topete": 4, "juba": 8 if costas else 0},
            [("braco1", "tronco"), ("braco-1", "tronco"), ("perna1", "tronco"), ("perna-1", "tronco"), ("tronco", "perna1"), ("tronco", "perna-1"),
             ("orelha1", "cabeca"), ("orelha-1", "cabeca"), ("juba", "topete"), ("tronco", "rabo")],
            ("braco1", "perna1") if lado_ else ())
    t.partes_braco = do_braco
    cx, cy = t._tela(*b.p(cab(0, 4, 43)))
    t.cabeca = np.isin(t.part, faixa) | ((t.part == -1) & (np.hypot(t.xx - cx, t.yy - cy) < 11))
    t.cobre = t.cabeca | np.isin(t.dono, [i for i, n in enumerate(t.cheio, 1) if n in ("cabeca", "topete", "juba")])
    t.gira(0)
    for (r, z), k, forca in q["dust"]:
        x, y = b.p((r, z, 0))
        poeira(t, x, y + 0.8, k, TERRA, 4.2 * forca ** 0.5, forca)
    return t


def machado(t, x, y, ang, gume=1, comp=23.0):
    """A peça: cabo reto que passa pela mão (x, y), meia-lua do lado `gume` (o lado em que desce) e esporão do outro."""
    ux, uy = math.cos(ang), -math.sin(ang)
    nx, ny = uy * gume, -ux * gume
    pt = lambda d: (x + ux * d, y + uy * d)
    t.osso(pt(-9), pt(comp), 1.5, 1.5, CABO)
    t.cabo = t.mat > 0
    t.elipse(*pt(-9), 1.9, 1.9, ACO, luz=-0.4)
    cx, cy = pt(comp - 6)
    f = lambda a, d: (cx + ux * a + nx * d, cy + uy * a + ny * d)
    g = t.novo()
    t.poli([f(-3, -1), f(3, -1), f(2.4, -4), f(0, -6.5), f(-2.4, -4)], ACO, 2, g)
    fio = [f(10, 7.5), f(6.5, 11), f(2, 12.8), f(-2, 12.8), f(-6.5, 11), f(-10, 7.5)]
    t.poli([f(3, 0), f(4, 3)] + fio + [f(-4, 3), f(-3, 0)], ACO, 1, g)
    t.poli([f(3, 0), f(4, 3), f(3.4, 5.4), f(-3.4, 5.4), f(-4, 3), f(-3, 0)], ACO, 2, g)
    for a, c in zip(fio[:-1], fio[1:]):
        t.linha([(a[0] - nx * 0.8, a[1] - ny * 0.8), (c[0] - nx * 0.8, c[1] - ny * 0.8)], ACO, 0, ACO)


# ─── Animações: poses do humano com o peso do minotauro ──────────────────────

CORPO = Corpo(quadril=20.0, pe=7.5, ombro=(17.4, 36.0), braco=21.0, abre=3)
PESO = (1.6, 3.6, 3.4, 1.8, 0.4, 0.2)
PESO_CORRE = (2.2, 3.6, -1.0)
# ângulo do machado na tela de cada vista (graus, 90 = para cima); de costas é o espelho da frente
SEGURA = {"down": 128, "up": 52, "left": 166, "right": 138}
BRACO = {"down": (4, 18), "up": (4, 18), "left": (24, 20), "right": (56, 0)}       # de lado a mão vai à frente da barriga


def segura(p, vista, balanco=1.0):
    sw, out = BRACO[vista]
    p["hr"] = CORPO.mao((sw + balanco, out), 1, 30 if vista in ("left", "right") else 12)
    p["ang"] = SEGURA[vista]
    return p


def passo(i, vista, correr=False):
    p = andar(CORPO, i, PESO_CORRE if correr else PESO, ergue=1.2, correr=correr, inclina=1.2)
    idade, apoio = round((i % 3) * (1 if correr else 2)), p.pop("apoio")
    p["dust"] = [((apoio[0], apoio[1] + 1), idade, 1.7 if correr else 1.4)] if idade < 4 else ()
    p["rabo"] = 1.2 * math.sin(2 * math.pi * i / 6)
    return segura(p, vista, (12 if correr else 8) * math.cos(2 * math.pi * i / 6))


def chave(p, **extra):
    return dict(CORPO.pose(p, inclina=1.4), **extra)


# Mão da arma no golpe de frente e de costas (r, z, h) e ângulo da arma: sai do lado, no alto, e termina no EIXO
# do corpo, na cintura, com a cabeça da arma no chão à frente dele (de costas, "à frente" é para cima na tela).
GOLPE = {
    "down": (((21, 4, 21), 142), ((26, 1, 42), 150), ((27, -1, 47), 152), ((19, 12, 30), 196), ((0, 14, 16), 268), ((11, 13, 20), 222)),
    "up": (((21, 4, 21), 38), ((26, 1, 42), 30), ((27, -1, 47), 28), ((14, 13, 48), 70), ((0, 14, 16), 92), ((14, 11, 30), 45))}
COTOVELO = ((0.4, -1, -0.25), (0.5, -0.4, -1), (0.5, -0.4, -1), (0.7, -0.9, -0.25), (0.7, -0.9, -0.25), (0.4, -1, -0.25))


def golpe_no_eixo(vista):
    """Golpe de frente e de costas: as poses da espada do humano; ergue ao lado, desce em diagonal, bate no centro, volta."""
    s, up = chibi.SWORD_STEPS, vista == "up"

    def k(pose, n, **e):
        mao, ang = GOLPE[vista][n]
        return dict(leva(chave(dict(s[pose]), cot=COTOVELO[n], solto=0, **e), mao), ang=ang, atras=up and n in (3, 4, 5))
    par = segura(chave(chibi.pose_idle(0)), vista)
    a0, a1 = k(0, 0, sink=1), k(0, 1, sink=0.5, boca=1)
    k0, k1 = k(0, 2, sink=1.5, boca=1, twist=-0.2), k(1, 3, sink=0.5, boca=2, twist=0.15, corta=True)
    fim = dict(boca=2, head=(0, 0, 0.5), twist=0.42, estica=1.14)
    k2, pesa, solta = k(2, 4, sink=5.5, **fim), k(2, 4, sink=6.2, **dict(fim, boca=1, head=(0, 0, 0))), k(2, 4, sink=5.5, **dict(fim, boca=0))
    k3 = k(3, 5, sink=3, head=(0, 0.5, -0.5), twist=0.2)
    return [mistura(par, a0, 0.6), a1, k0, dict(k(0, 2, sink=2.8, boca=1, twist=-0.26), ang=k0["ang"] + (4 if up else -4)),
            k1, dict(k2, corta=True, bate=0), dict(pesa, bate=1), dict(solta, bate=2), dict(k3, bate=3), dict(mistura(k3, par, 0.6), atras=False)]


def golpe(vista):
    """As poses do golpe do humano (SWORD_STEPS, espada e machado): ergue, desce, embaixo, volta; o machado
    fica do lado da mão que o segura e nunca passa na frente do rosto nem dos chifres."""
    if vista in GOLPE:
        return golpe_no_eixo(vista)
    s = chibi.SWORD_STEPS
    lado = vista in ("left", "right")
    br = [(80, 14), (150, 26), (222, 22), (110, 12), (62, 8), (40, 14)] if lado else [(92, 44), (126, 46), (146, 44), (108, 38), (48, 18), (38, 18)]
    an = [138, 94, 38, 172, 238, 196] if lado else [126, 118, 110, 172, 240, 200]
    if vista == "right":        # braço de perto: a mão arma por trás do quadril e desce abaixo do queixo, longe do rosto
        br[:2], an[:2], br[3], an[3] = [(38, 2), (-62, 16)], [214, 338], (84, 0), 180
        an = [an[0], an[1], 400] + an[3:]
    if vista == "up":
        an = [180 - a for a in an]
    # só o cotovelo muda (baixo e atrás): o antebraço cruza o cabo e a sobra aparece dos dois lados do punho
    def k(pose, n, **e):
        p = chave(dict(s[pose], arm_r=br[n]), ang=an[n], cot=(0.2, -0.7, -1), **e)
        o = (CORPO.ombro[0], 0, CORPO.ombro[1])                  # mesmo arco, com o braço um pouco dobrado
        return dict(p, hr=tuple(a + (b - a) * 0.8 for a, b in zip(o, p["hr"])))
    par = segura(chave(chibi.pose_idle(0)), vista)
    a0, a1 = k(0, 0, sink=1), k(0, 1, sink=0.5, boca=1)
    k0, k1 = k(0, 2, sink=1.5, boca=1), k(1, 3, sink=0.5, boca=2, corta=True)
    k2, k3 = k(2, 4, sink=6.5, boca=2, head=(0, 1, -1.5)), k(3, 5, sink=3, head=(0, 0.5, -0.5))
    pesa = dict(k2, sink=7.4, head=(0, 1, -2.4), boca=1)
    dg = 4 if vista == "up" else -4
    return [dict(mistura(par, a0, 0.6)), a1, k0, dict(k0, sink=3, lean=k0["lean"] - 1, ang=k0["ang"] + dg, rabo=1),
            k1, dict(k2, corta=True, bate=0, rabo=-1), dict(pesa, bate=1), dict(pesa, sink=6.6, boca=0, bate=2), dict(k3, bate=3), mistura(k3, par, 0.6)]


def dano(vista):
    a, b = (chave(chibi.pose_hurt(i, None), boca=1, rabo=1) for i in (0, 1))
    for q, g in ((a, 14), (b, 7)):
        segura(q, vista, -6)
        q["ang"] += -g if vista == "up" else -g * 0.6 if vista == "left" else g
    return [a, dict(a, sink=2.2), dict(b, sink=1.4, boca=0)]


def morte():
    """Como o humano: leva o golpe, tomba de lado, deita e some; o chão levanta pó na linha do corpo."""
    a, b = chave(chibi.pose_hurt(0, None), boca=2, ang=142), chave(chibi.pose_death(1, None), boca=2, tomba=(45, 4, 0), ang=172)
    c = chave(dict(chibi.pose_death(2, None), arm_l=(62, 12)), boca=1, tomba=(88, 26, -9), ang=183)
    pe = lambda k: [((x, 30), k, 2.0) for x in (38, 6, -22)]
    return [a, b, dict(c, dust=pe(0)), dict(c, dust=pe(1)), dict(c, dust=pe(2)), c]


class Minotauro(Armado):
    MEIA = 13.0
    body_height, COMP, RASTRO, TERRA, GROSSO = 65, 20.0, ACO, TERRA, 5.0
    corpo, arma = staticmethod(minotauro), staticmethod(machado)

    def rows(self):
        out, f = [], self.linha
        for d in ("down", "left", "right", "up"):
            ar = [segura(chave(dict(chibi.pose_idle(0), leg_l=(0.5, 0), leg_r=(-0.5, 0)), sink=s, head=(0, 0, h), rabo=r), d)
                  for s, h, r in ((0, 0, 0), (0.7, -0.3, 0.4), (1.4, -0.7, 0.6), (0.7, -0.5, 0.2))]
            out.append((f"idle_{d}", f(f"idle_{d}", d, ar), 4, True, {"times": [2, 1, 1.5, 1]}))
            out.append((f"walk_{d}", f(f"walk_{d}", d, [passo(k / 2, d) for k in range(12)]), 9, True, {"times": [1, 1.3, 1.3, 1, 1, 1] * 2}))
            out.append((f"run_{d}", f(f"run_{d}", d, [passo(k, d, True) for k in range(6)]), 8, True, {"times": [1, 1.3, 1] * 2}))
            out.append((f"attack_{d}", f(f"attack_{d}", d, golpe(d)), 10, False, {"times": [1, 1.2, 1.5, 4, 0.7, 1, 2.5, 2.5, 1.5, 1], "hit": 5}))
            h = f(f"hurt_{d}", d, dano(d))
            out.append((f"hurt_{d}", [B.fx_flash(h[0], 0.4)] + h[1:], 10, False, {}))
        *m, fim = f("death", "down", morte())
        cor = PELE[1]
        out.append(("death", [B.fx_flash(m[0], 0.4)] + m[1:] + [B.fx_dissolve(fim, q, n, 3 + n, cor) for q, n in ((0.35, 2), (0.65, 5), (0.9, 9))],
                    8, False, {"times": [1.5, 1.2, 1, 1, 3.5, 1, 1, 1]}))
        return out
