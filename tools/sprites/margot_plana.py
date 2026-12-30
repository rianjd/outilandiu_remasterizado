#!/usr/bin/env python3
"""Margot, a dragoa preta, desenhada por formas chapadas (nada é esculpido): cada parte é um recorte com um tom
base, sombra em bloco e uma luz pequena. As partes ficam separadas em `Tela.partes`, para animar depois.
Uso: python3 -B margot_plana.py <saída.png>   (prova parada, no campo do jogo)"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

F = 4  # as formas são riscadas 4x maiores e reduzidas por maioria: curva limpa, sem meio-tom
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")

# Cinco tons por material: fundo, sombra, base, luz, brilho
COR = {
    "preto": ["101015", "1a1b22", "282931", "3d3f4a", "5b5e6b"],
    "ventre": ["393a43", "54565e", "74767d", "92959a", "b0b3b5"],
    "cinza": ["3d3e47", "595b64", "7b7e86", "9b9ea4", "b9bcbf"],
    "chifre": ["68666a", "918e8c", "bab6ae", "d8d4ca", "efebe0"],
    "asa": ["23242b", "31333c", "41434e", "525560", "686c78"],
    "olho": ["10291c", "1f5a36", "3f9c50", "7fd866", "dcf8a4"],
}
MAT = list(COR)
RAMPA = np.array([[[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in COR[m]] for m in MAT], np.uint8)


def curva(pts, fechada=True, n=10):
    """Passa macio pelos pontos; (x, y, 1) é quina."""
    N, sai = len(pts), []
    P = [np.array(p[:2], float) for p in pts]
    quina = [len(p) > 2 for p in pts]
    for i in range(N if fechada else N - 1):
        j = (i + 1) % N
        a, b = P[i], P[j]
        ant = P[i - 1] if (fechada or i) else a
        dep = P[(j + 1) % N] if (fechada or j + 1 < N) else b
        ta = (b - a) if quina[i] else (b - ant) / 2
        tb = (b - a) if quina[j] else (dep - a) / 2
        for k in range(n):
            t = k / n
            sai.append((2 * t**3 - 3 * t * t + 1) * a + (t**3 - 2 * t * t + t) * ta
                       + (3 * t * t - 2 * t**3) * b + (t**3 - t * t) * tb)
    if not fechada:
        sai.append(P[-1])
    return np.array(sai)


class Fita:
    """Pescoço, cauda, perna, osso: linha do meio com largura. `s` = caminho andado, `u` = -1 a 1 de um lado ao outro."""

    def __init__(self, tela, pts):
        c = curva([p[:2] for p in pts], False, 14)
        w = np.interp(np.linspace(0, len(pts) - 1, len(c)), range(len(pts)), [p[2] for p in pts]) / 2
        d = np.gradient(c, axis=0)
        d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None]
        self.c, self.w, self.n = c, w, np.stack([-d[:, 1], d[:, 0]], 1)
        self.passo = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
        self.tela = tela
        m = np.zeros((tela.h, tela.w), bool)
        for i in range(len(c) - 1):
            q = [c[i] + self.n[i] * w[i], c[i + 1] + self.n[i + 1] * w[i + 1],
                 c[i + 1] - self.n[i + 1] * w[i + 1], c[i] - self.n[i] * w[i]]
            m |= tela.risca([q], solto=True)
        self.m = m | tela.risca([np.r_[c + self.n * w[:, None], (c - self.n * w[:, None])[::-1]]])
        dx, dy = tela.X[..., None] - c[:, 0], tela.Y[..., None] - c[:, 1]
        k = (dx * dx + dy * dy).argmin(-1)
        i = np.indices(k.shape)
        fora = dx[i[0], i[1], k] * self.n[k, 0] + dy[i[0], i[1], k] * self.n[k, 1]
        self.s, self.u = self.passo[k], fora / np.maximum(w[k], .5)

    def em(self, s, u=0.0):
        k = int(np.searchsorted(self.passo, s).clip(0, len(self.c) - 1))
        return self.c[k] + self.n[k] * self.w[k] * u, self.n[k]


class Tela:
    def __init__(self, w, h, ox, oy):
        self.w, self.h, self.ox, self.oy = w, h, ox, oy
        self.Y, self.X = np.mgrid[0:h, 0:w].astype(float)
        self.X += .5 - ox
        self.Y += .5 - oy
        self.partes, self.pes = [], []

    def risca(self, polis, solto=False):
        im = Image.new("L", (self.w * F, self.h * F))
        d = ImageDraw.Draw(im)
        for p in polis:
            d.polygon([((x + self.ox) * F, (y + self.oy) * F) for x, y in p], fill=1)
        a = np.asarray(im).reshape(self.h, F, self.w, F).sum((1, 3))
        return a >= F * F / 2

    def area(self, *pts):
        return self.risca([curva(list(pts))])

    def fita(self, *pts):
        return Fita(self, pts)

    def parte(self, nome, m, mat, tom=2, cai=(3, 4)):
        """Recorte novo por cima dos outros. `cai`: quanto a sombra dele escorrega no que está atrás."""
        p = {"nome": nome, "m": m.copy(), "mat": np.full(m.shape, MAT.index(mat)), "tom": np.full(m.shape, tom), "cai": cai}
        self.partes.append(p)
        return p

    def bloco(self, m, tom, mat=None, cresce=False):
        p = self.partes[-1]
        if cresce:
            p["m"] |= m
        q = m & p["m"]
        p["tom"][q] = tom
        if mat:
            p["mat"][q] = MAT.index(mat)

    def mancha(self, m, tom, mat=None):
        """Bloco grande de tom com a beira quebrada em degraus, como o pelo do urso e a pele do troll."""
        sorte = np.random.default_rng(7)
        g = lambda: np.kron(sorte.integers(-2, 3, (self.h // 3 + 1, self.w // 4 + 1)), np.ones((3, 4), int))[:self.h, :self.w]
        y, x = np.indices(m.shape)
        self.bloco(m[(y + g()).clip(0, self.h - 1), (x + g()).clip(0, self.w - 1)], tom, mat)

    def monta(self):
        m = np.zeros((self.h, self.w), bool)
        mat, tom = np.zeros(m.shape, int), np.zeros(m.shape, int)
        for p in self.partes:
            if p["cai"]:
                dx, dy = p["cai"]
                q = np.roll(p["m"], (dy, dx), (0, 1)) & m & ~p["m"]
                tom[q] = np.maximum(tom[q] - 1, 0)
            m |= p["m"]
            mat[p["m"]], tom[p["m"]] = p["mat"][p["m"]], p["tom"][p["m"]]
        sai = np.zeros((self.h, self.w, 4), np.uint8)
        sai[..., :3] = RAMPA[mat, tom]
        sai[..., 3] = m * 255
        sai[~m] = 0
        return Image.fromarray(sai)


# ---------------------------------------------------------------- partes
def faixas(t, f, lado, s0, s1, passo=9, dentro=.12, tom=2):
    """Barriga clara em faixas largas."""
    v = (f.u * lado > dentro) & (f.s >= s0) & (f.s <= s1)
    t.bloco(v, tom, "ventre")
    t.bloco(v & ((f.s + 3 * f.u * lado) % passo < 1.6), tom - 1, "ventre")


def crista(t, f, lado, s0, s1, n, alt, volta=-1, tom=2, mat="cinza"):
    """Poucos espinhos grandes, deitados para trás, na linha do dorso."""
    for i in range(n):
        s = s0 + (s1 - s0) * i / max(n - 1, 1)
        h = alt * (1 - .45 * abs(2 * i / max(n - 1, 1) - .8))
        a, no = f.em(s - h * .42, lado * .8)
        b, _ = f.em(s + h * .42, lado * .8)
        ta = (b - a) / max(np.hypot(*(b - a)), 1e-6)
        p = (a + b) / 2 + no * lado * h + ta * h * .7 * volta
        t.bloco(t.risca([[a, p, b]]), tom, mat, cresce=True)
        t.bloco(t.risca([[(a + b) / 2, p, b if volta < 0 else a]]), tom - 1, mat)


def escamas(t, pts, tom=3, k=1.0):
    """Umas poucas escamas maiores, em gota."""
    for x, y in pts:
        t.bloco(t.risca([[(x - 4 * k, y - 2 * k), (x + 4 * k, y - 2 * k), (x + 3 * k, y + 1.5 * k), (x, y + 3.5 * k), (x - 3 * k, y + 1.5 * k)]]), tom)


def asa(t, nome, ombro, cotovelo, punho, pontas, preso, fundo=.72, longe=False, polegar=None, braco=(13, 9, 7), sombra=None):
    """Membrana lisa presa a poucos ossos: `pontas` do dedo da frente ao de trás, `preso` = onde ela volta ao corpo."""
    d = 1 if longe else 0
    P, borda = np.array(punho, float), []
    todas = [np.array(p, float) for p in pontas] + [np.array(preso, float)]
    for a, b in zip(todas, todas[1:]):
        meio = (a + b) / 2
        borda += [(*a, 1), tuple(meio + (P - meio) * (1 - fundo))]
    m = t.area((*ombro, 1), (*cotovelo, 1), (*punho, 1), *dedo(punho, pontas[0]), *borda, (*preso, 1))
    t.parte(nome, m, "asa", 2 - d, cai=None if longe else (4, 6))
    # um gomo sim, um não: sombra em bloco, do osso até a borda
    for i, (a, b) in enumerate(zip(todas, todas[1:])):
        meio = (a + b) / 2 + (P - (a + b) / 2) * (1 - fundo)
        t.bloco(t.risca([np.r_[curva([punho, *dedo(punho, a, .1 if i else .17), tuple(a)], False), [tuple(meio)],
                              [tuple(P + (meio - P) * .35)]]]), 1 - d)
    if sombra is not None:
        t.bloco(t.area(*sombra), 1 - d)
    for i, p in enumerate(pontas):
        o = t.fita((*punho, 5.5 if i == 0 else 4), *[(*q, 4 if i == 0 else 3) for q in dedo(punho, p, .1 if i else .17)], (*p, 1.4))
        t.bloco(o.m, 2 - d, "cinza", cresce=True)
        if not longe:
            t.bloco(o.m & (o.u < -.05) & (o.s < o.passo[-1] * (.75 if i == 0 else .35)), 3, "cinza")
    b = t.fita((*ombro, braco[0]), (*cotovelo, braco[1]), (*punho, braco[2]))
    t.bloco(b.m, 2 - d, "preto", cresce=True)
    if not longe:
        t.bloco(b.m & (b.u * (1 if ombro[0] > punho[0] else -1) > .25) & (b.s > b.passo[-1] * .42), 3, "preto")
    if polegar:
        t.bloco(t.area(*polegar), 3 - d, "cinza", cresce=True)


def dedo(a, b, k=.17):
    """Barriga do dedo: abre para fora, como na referência."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    n = np.array([d[1], -d[0]]) * (1 if d[0] > 0 else -1)
    return [tuple(a + d * .45 + n * k)]


def folha(t, x, y, ang, k=1.0):
    """Ponta da cauda: folha vermelha de três pontas."""
    c, s = math.cos(ang), math.sin(ang)
    g = lambda pts: [(x + (px * c - py * s) * k, y + (px * s + py * c) * k) for px, py in pts]
    t.parte("cauda_folha", t.risca([g([(-3, 0), (4, -5), (3, -12), (12, -7), (28, -1), (13, 6), (5, 12), (5, 5)])]), "cinza", 3)
    t.bloco(t.risca([g([(-3, 0), (28, -1), (13, 6), (5, 12), (5, 5)])]), 2)
    t.bloco(t.risca([g([(9, -4), (18, -3), (12, -1)])]), 4)


def olho(t, pts, pupila, aberto):
    """Fenda verde: o termômetro do humor. Fechado é só um risco claro; `aberto` 0.5 apaga, 1 acende."""
    if not aberto:
        xs, y = [q[0] for q in pts], sum(q[1] for q in pts) / len(pts)
        a, b = min(xs) - 1, max(xs) + 1
        t.bloco(t.risca([curva([(a, y - 1), ((a + b) / 2, y + 1.6), (b, y - 1.6), ((a + b) / 2, y + 3.6)])]), 0)
        return
    t.bloco(t.risca([pts]), 3 if aberto > .6 else 2, "olho")
    x, y = pupila
    t.bloco((t.X < x - 1) & (t.X > x - 4) & (t.Y < y) & t.risca([pts]), 4 if aberto > .6 else 3, "olho")
    t.bloco((abs(t.X - x) < .9) & t.risca([pts]), 0, "olho")


def chifre(t, nome, pts, tom=2, aneis=3):
    """Grosso na base, varrido para trás, com poucos anéis largos."""
    f = t.fita(*pts)
    t.parte(nome, f.m, "chifre", tom, cai=(2, 4))
    t.bloco(f.m & (f.u * (1 if pts[-1][0] >= pts[0][0] else -1) > .2), tom - 1)
    for i in range(aneis):
        t.bloco(f.m & (abs(f.s - 9 - 9 * i) < 1), tom - 1 if i else tom - 2)


def espinhos(t, nome, tris, tom=2):
    t.parte(nome, t.risca(tris), "cinza", tom)
    t.bloco(t.risca([[((a[0] + c[0]) / 2, (a[1] + c[1]) / 2), b, c] for a, b, c in tris]), tom - 1)


def cabeca_lado(t, x, y, v=1, aberto=1.0, claro=0, k=1.0):
    """Perfil: arcada pesada sobre o olho, queixada forte, narina marcada. `claro` sobe um tom (dormindo no escuro)."""
    g = lambda *pts: [(x + v * q[0] * k, y + q[1] * k, *q[2:]) for q in pts]
    b = 2 + claro
    h = lambda *pts: [(*g(q[:2])[0], q[2]) for q in pts]
    chifre(t, "chifre_longe", h((-15, -12, 11), (-4, -29, 10), (16, -42, 7), (42, -50, 1.5)), 1, 0)
    chifre(t, "chifre", h((-8, -8, 14), (6, -23, 14), (28, -34, 10), (58, -38, 1.5)), 3)
    espinhos(t, "face", [g((-4, -9), (18, -7), (0, 1)), g((-2, 0), (23, 7), (-3, 9)), g((-7, 7), (12, 20), (-12, 15))])
    t.parte("cabeca", t.area(*g((5, -7), (1, -14), (-6, -19), (-14, -20), (-22, -17, 1), (-27, -12), (-37, -10), (-45, -12), (-51, -9), (-54, -3, 1),
                                (-52, 1, 1), (-51, 7), (-45, 10), (-33, 9), (-22, 13), (-12, 17), (-2, 13), (5, 3))), "preto", b)
    # queixo em sombra, boca reta que sobe no canto
    t.bloco(t.area(*g((-54, 2, 1), (-38, 3), (-20, 3), (-13, 7, 1), (-6, 8), (6, 2, 1), (4, 22, 1), (-54, 14, 1))), b - 1)
    t.bloco(t.risca([g((-54, 1), (-40, 2), (-26, 2), (-15, -1), (-14, 1), (-26, 4), (-40, 4), (-54, 3))]), 0)
    # testa e dorso do focinho, a luz maior
    t.bloco(t.risca([g((-20, -21), (-28, -13), (-37, -11), (-45, -13), (-53, -9), (-49, -8), (-44, -9), (-37, -6), (-26, -4), (-22, -10))]), b + 1)
    t.bloco(t.risca([g((-50, -6), (-46, -8), (-43, -5), (-47, -3))]), 0)
    # queixada: placa clara atrás da boca
    t.bloco(t.risca([g((-11, -2), (-2, -5), (3, 2), (-3, 9), (-11, 8))]), b + 1)
    if aberto:
        t.bloco(t.risca([g((-27, -9), (-10, -13), (-7, -7), (-13, -2), (-24, -3))]), 0)
    olho(t, g((-23.5, -8.5), (-10.5, -11.5), (-11, -6), (-19, -4.4)), g((-16.5, -8))[0], aberto)
    t.bloco(t.risca([g((-29, -9), (-24, -17), (-13, -21), (-1, -18), (-7, -12), (-20, -10))]), b + 1, cresce=True)
    t.bloco(t.risca([g((-24, -17), (-13, -21), (-3, -19), (-12, -16.5), (-24, -13))]), min(b + 2, 4))


def cabeca_frente(t, x, y, aberto=1.0):
    """3/4 de frente: testa larga, arcada em viga sobre os olhos, focinho quadrado e queixada."""
    g = lambda *p: [(x + a, y + b, *r) for a, b, *r in p]
    h = lambda *p: [(x + a, y + b, w) for a, b, w in p]
    chifre(t, "chifre_esq", h((-13, -12, 13), (-26, -27, 11), (-40, -44, 9), (-50, -70, 1.5)), 2)
    chifre(t, "chifre_dir", h((13, -13, 14), (28, -28, 12), (46, -45, 10), (62, -71, 1.5)), 3)
    espinhos(t, "face_dir", [g((18, -9), (38, -15), (22, -1)), g((20, -1), (43, 2), (20, 9)), g((18, 8), (35, 19), (13, 17))])
    espinhos(t, "face_esq", [g((-20, -9), (-34, -12), (-21, -1)), g((-19, 0), (-34, 5), (-18, 9))], 1)
    espinhos(t, "testa", [g((-8, -16), (-3, -31), (3, -16))], 3)
    t.parte("cabeca", t.area(*g((-14, -19), (-3, -21), (13, -19), (25, -12), (27, -2), (26, 9), (19, 19), (11, 25), (8, 34), (-4, 39), (-17, 36),
                                (-23, 29), (-22, 21), (-18, 13), (-22, 7), (-25, -3), (-24, -12))), "preto", 2)
    # lado direito do focinho e queixada, em bloco
    t.bloco(t.risca([g((3, 4), (28, 2), (28, 12), (11, 28), (9, 40), (-2, 42), (4, 30), (6, 20))]), 1)
    # testa e dorso do focinho
    t.bloco(t.risca([g((-9, -21), (4, -21), (2, -8), (1, 5), (6, 18), (4, 23), (-19, 23), (-20, 19), (-13, 5), (-13, -8))]), 3)
    t.bloco(t.risca([g((15, 6), (25, 3), (25, 9), (18, 18), (12, 21), (10, 14))]), 2)
    t.bloco(t.risca([g((-7, -19), (-1, -19), (-4, -4), (-5, 12), (-10, 14), (-9, -4))]), 4)
    # boca fechada, reta e firme
    t.bloco(t.risca([g((-23, 28), (-15, 30), (-4, 30), (7, 27), (14, 20), (22, 12), (23, 14), (16, 22), (8, 29.4), (-4, 32), (-15, 32), (-23, 30))]), 0)
    # narinas com aba
    t.bloco(t.risca([g((-22, 21), (-16, 19), (-12, 22), (-13, 26), (-20, 26))]), 3)
    t.bloco(t.risca([g((-3, 22), (1, 19), (8, 20), (8, 25), (0, 26))]), 3)
    t.bloco(t.risca([g((-20, 22), (-15, 22), (-15, 25), (-18, 25))]), 0)
    t.bloco(t.risca([g((0, 22), (6, 22), (4, 25), (0, 25))]), 0)
    # olho fundo sob a arcada
    t.bloco(t.risca([g((1, -4), (22, -10), (23, 0), (12, 6), (3, 5))]), 0)
    t.bloco(t.risca([g((-12, -4), (-24, -9), (-23, 1), (-18, 5), (-13, 4))]), 0)
    olho(t, g((4, -1.5), (13, -5), (20.5, -7), (19, 0), (13, 3), (7, 2.5)), g((11.5, -1))[0], aberto)
    olho(t, g((-22.5, -6), (-17, -4.5), (-13.5, -1.5), (-15, 2.5), (-20, 1.5)), g((-17.5, -1))[0], aberto)
    t.bloco(t.risca([g((0, 0), (2, -9), (13, -15), (27, -15), (26, -8), (13, -4.5))]), 3)
    t.bloco(t.risca([g((3, -9), (13, -15), (27, -15), (26, -12), (13, -11.5))]), 4)
    t.bloco(t.risca([g((-12, 0), (-13, -9), (-20, -14), (-27, -12.5), (-25, -6.5), (-18, -4))]), 3)
    t.bloco(t.risca([g((-13, -9), (-20, -14), (-27, -12.5), (-19, -10))]), 4)


def perna(t, nome, pts, px, py, v=0, tom=2, mais=None, cai=(3, 4), k=1.0):
    """Perna e pata num recorte só: afina no tornozelo e abre em três dedos. v: 0 de frente, 1 para a esquerda, -1 para a direita."""
    f = t.fita(*pts)
    g = lambda *p: [(px + (v or 1) * a * k, py + b * k, *r) for a, b, *r in p]
    if v:
        m = t.area(*g((7, -15), (-5, -16), (-12, -9), (-19, -5), (-20, 1, 1), (6, 1, 1), (9, -4)))
        dedos, vaos = (-17, -10, -3), (-13.5, -6.5)
    else:
        m = t.area(*g((-6, -17), (-11, -9), (-15, -4), (-14, 1, 1), (14, 1, 1), (15, -4), (11, -9), (6, -17)))
        dedos, vaos = (-10, 0, 10), (-5, 5)
    t.parte(nome, f.m | m | (mais if mais is not None else False), "preto", tom, cai=cai)
    t.bloco((f.m & (f.u < -.2) & (f.s > f.passo[-1] * .3)) | (m & (t.X > px + 3 * k) & (t.Y > py - 17)), tom - 1)
    if tom > 1:
        t.bloco(t.risca([g((-5, -13), (1, -13), (-3, -7), (-11, -5), (-10, -9))]), tom + 1)
    for a in vaos:
        t.bloco(t.risca([g((a - .8, -5), (a + .8, -5), (a + .8, 1), (a - .8, 1))]), 0)
    for a in dedos:
        t.bloco(t.risca([g((a - 2.4, -1.4), (a + 2.4, -1.4), (a - (1.4 if v else 0), 3))]), 3 if tom > 1 else 1, "cinza", cresce=True)
    t.pes.append((px - v * 5 * k, py + 1, 17 * k))


def fumaca(t, pts):
    """Fio de fumaça cinza: bolas que se juntam numa nuvem só, chapada."""
    m = np.logical_or.reduce([np.hypot(t.X - x, (t.Y - y) * 1.15) < q for x, y, q in pts])
    t.parte("fumaca", m, "cinza", 1, cai=None)
    t.bloco(m & np.roll(m, (2, 2), (0, 1)) & np.logical_or.reduce([np.hypot(t.X - x + q * .3, t.Y - y + q * .3) < q * .7 for x, y, q in pts]), 2)


# ---------------------------------------------------------------- poses
def de_lado():
    t = Tela(450, 330, 150, 305)
    asa(t, "asa_longe", (-14, -104), (44, -160), (46, -250), [(200, -276), (230, -190), (194, -124)], (18, -106), longe=True)
    perna(t, "perna_frente_longe", [(-30, -70, 26), (-52, -44, 15), (-52, -14, 11)], -54, -8, 1, 1, cai=None)
    perna(t, "perna_tras_longe", [(32, -66, 26), (44, -38, 15), (34, -14, 11)], 32, -8, 1, 1, cai=None)
    # cauda
    c = t.fita((44, -80, 40), (80, -68, 27), (114, -38, 18), (152, -13, 12), (194, -17, 9), (220, -48, 5))
    t.parte("cauda", c.m, "preto", 2)
    t.bloco(c.m & (c.s < 36), 1)
    faixas(t, c, 1, 20, 160, 12, .4, 1)
    escamas(t, [(78, -72), (89, -65), (98, -55)])
    crista(t, c, -1, 28, 130, 5, 17, volta=1)
    folha(t, 220, -48, -1.15, 1.2)
    # tronco: peito fundo e alto, barriga recolhida
    t.parte("tronco", t.area((-60, -106), (-32, -113), (4, -97), (36, -101), (62, -88), (64, -66), (36, -58), (6, -54),
                             (-28, -40), (-58, -50), (-74, -80)), "preto", 2)
    t.mancha(t.area((-70, -60, 1), (-26, -62), (8, -72), (36, -74), (70, -72, 1), (40, -40), (-40, -30)), 1)
    b = t.fita((-70, -78, 22), (-55, -52, 21), (-25, -44, 16), (8, -55, 12), (38, -60, 7))
    t.bloco(b.m, 1, "ventre")
    t.bloco(b.m & (b.s % 12 < 1.6), 0, "ventre")
    escamas(t, [(-2, -84), (9, -81), (4, -75), (15, -89), (20, -81)])
    # pescoço
    n = t.fita((-36, -78, 60), (-64, -106, 43), (-70, -138, 31), (-58, -168, 25), (-58, -192, 22), (-70, -206, 20))
    t.parte("pescoco", n.m, "preto", 2, cai=None)
    faixas(t, n, -1, 8, 134, 11, .2)
    escamas(t, [(-50, -122), (-42, -112), (-53, -111), (-52, -136)])
    crista(t, n, 1, 38, 124, 6, 20)
    cabeca_lado(t, -72, -206)
    # perna de trás: coxa, canela e pata num recorte só
    perna(t, "perna_tras", [(46, -62, 26), (61, -32, 15), (50, -12, 11)], 48, 0, 1, mais=t.area((28, -103), (56, -97), (70, -74), (62, -50), (40, -38), (24, -44), (16, -72)))
    t.mancha(t.risca([[(64, -78), (76, -78), (68, -46), (42, -30), (26, -36), (46, -48)]]), 1)
    t.mancha(t.risca([[(24, -103), (56, -99), (61, -89), (30, -84)]]), 3)
    escamas(t, [(32, -72), (42, -75), (38, -64)])
    perna(t, "perna_frente", [(-38, -82, 38), (-28, -50, 21), (-35, -26, 13), (-35, -12, 12)], -36, 0, 1,
          mais=t.area((-60, -92), (-40, -107), (-18, -92), (-14, -68), (-30, -50), (-50, -64)))
    t.mancha(t.risca([[(-24, -106), (-8, -106), (-8, -48), (-34, -48)]]), 1)
    t.mancha(t.risca([[(-60, -98), (-42, -109), (-30, -100), (-56, -86)]]), 3)
    asa(t, "asa", (-24, -102), (22, -154), (16, -246), [(164, -282), (200, -186), (158, -102)], (40, -88), braco=(20, 14, 10),
        polegar=((12, -244, 1), (6, -255), (-7, -262, 1), (9, -263), (20, -250, 1)))
    return t


def sentada():
    t = Tela(560, 370, 275, 325)
    for nome, v, k in (("asa_esq", -1, .94), ("asa_dir", 1, 1.0)):
        q = lambda x, y: (v * x * k + (2 if v > 0 else -6), -104 + (y + 104) * k)
        asa(t, nome, q(18, -104), q(68, -156), q(104, -262), [q(258, -166), q(212, -66), q(134, -38)], q(26, -50), braco=(26, 17, 12),
            polegar=((*q(98, -259), 1), q(93, -271), (*q(80, -282), 1), q(99, -280), (*q(109, -265), 1)))
        t.partes[-1]["cai"] = None
    # cauda sai de trás e pousa na frente
    c = t.fita((36, -24, 38), (84, -20, 29), (124, 2, 21), (110, 28, 17), (58, 40, 14), (6, 39, 11), (-36, 30, 7))
    t.parte("cauda", c.m, "preto", 2, cai=None)
    t.mancha(c.m & (c.s > 76) & (c.s < 160), 1)
    escamas(t, [(80, -20), (92, -15), (101, -6)])
    crista(t, c, -1, 42, 94, 4, 16, volta=1)
    folha(t, -36, 30, 3.45, 1.2)
    # coxa, tornozelo e pé de trás num recorte só
    for nome, v in (("esq", -1), ("dir", 1)):
        a = lambda *p: [(v * x + 1, y, *r) for x, y, *r in p]
        perna(t, "perna_tras_" + nome, [(*q, w) for q, w in zip(a((44, -30), (56, -16), (60, -9)), (30, 22, 15))], 1 + v * 61, 3, 0, cai=None,
              mais=t.area(*a((24, -68), (48, -68), (69, -47), (72, -24), (60, -11), (36, -8), (18, -34))))
        t.mancha(t.risca([a((80, -40), (74, -8), (44, -4), (30, -10), (56, -24))] if v > 0 else [a((10, -64), (36, -50), (42, -20), (54, -10), (10, 0))]), 1)
        t.mancha(t.risca([a((26, -70), (49, -70), (58, -61), (32, -55))] if v > 0 else [a((68, -38), (61, -60), (47, -72), (50, -54))]), 3)
    # tronco e peito
    t.parte("tronco", t.area((-24, -130), (22, -130), (47, -110), (46, -78), (34, -46), (26, -8), (-26, -8), (-36, -46), (-48, -78), (-47, -110)), "preto", 1)
    b = t.fita((-2, -138, 40), (-4, -110, 56), (-4, -78, 54), (-2, -42, 36), (-2, -14, 22))
    f = (b.s + 5 * (1 - b.u**2)) % 13
    for m, k in ((b.m, 2), (b.m & (b.u < -.3), 1), (b.m & (b.s > 66), 1), (b.m & (b.s > 94), 0)):
        t.bloco(m, k, "ventre")
        t.bloco(m & (f < 1.8), max(k - 1, 0), "ventre")
    # pescoço em S, grosso na base
    n = t.fita((-1, -112, 60), (10, -142, 44), (17, -170, 32), (9, -196, 26), (-2, -212, 24))
    t.parte("pescoco", n.m, "preto", 2, cai=None)
    faixas(t, n, -1, 0, 106, 11, -.36)
    crista(t, n, 1, 34, 92, 4, 21)
    # pernas da frente: ombro, punho e pata num recorte só
    for nome, x in (("esq", -33), ("dir", 30)):
        e = -1 if x < 0 else 1
        perna(t, "perna_" + nome, [(x + e * 3, -92, 33), (x + e * 1, -58, 22), (x - e * 6, -30, 14), (x - e * 7, -10, 13)], x - e * 7, 8, 0,
              mais=t.area((x + e * 3 - 18, -94), (x + e * 3, -117), (x + e * 3 + 19, -96), (x + 15, -66), (x - 14, -66)))
        t.mancha(t.risca([[(x + 10, -120), (x + 28, -120), (x + 28, -60), (x + 4, -60)]]), 1)
        t.mancha(t.risca([[(x - 17, -106), (x + e * 3 - 2, -119), (x + 8, -109), (x - 13, -94)]]), 3)
        escamas(t, [(x - 6, -86), (x + 3, -91), (x - 2, -78)])
    cabeca_frente(t, -8, -226)
    return t


def dormindo():
    t = Tela(340, 250, 160, 135)
    # tronco deitado, como um gato
    t.parte("tronco", t.area((-80, -12), (-66, -44), (-24, -64), (34, -66), (82, -48), (102, -8), (88, 32), (30, 46), (-34, 48), (-72, 24)), "preto", 2)
    t.mancha(t.area((-80, 0), (-20, 4), (40, 8), (110, -4), (90, 54), (-60, 60)), 1)
    t.mancha(t.risca([[(-58, -60), (-20, -72), (40, -74), (84, -58), (60, -52), (0, -54), (-40, -42)]]), 3)
    escamas(t, [(-52, -34), (-43, -39), (-42, -30)])
    # anca e pé de trás
    perna(t, "perna_tras", [(72, 14, 30), (64, 32, 18), (60, 38, 13)], 58, 47, 1, mais=t.area((40, -26), (76, -34), (102, -10), (98, 20), (76, 38), (46, 34), (30, 4)))
    t.mancha(t.area((108, -10), (100, 30), (76, 44), (40, 34), (66, 24), (90, 8)), 1)
    # cauda dá a volta pela frente
    c = t.fita((84, -10, 38), (116, 14, 31), (108, 48, 25), (66, 67, 20), (12, 76, 16), (-42, 79, 12), (-90, 68, 7))
    t.parte("cauda", c.m, "preto", 2)
    t.mancha(c.m & (c.s < 78), 1)
    escamas(t, [(93, 51), (82, 58), (71, 62), (59, 67)])
    crista(t, c, -1, 26, 88, 4, 18, volta=1)
    folha(t, -90, 68, 3.7, 1.2)
    # patas da frente dobradas, na sombra; a cabeça pousa nelas
    perna(t, "perna_frente", [(-40, 22, 28), (-8, 38, 20), (10, 43, 13)], 18, 51, -1, 1)
    n = t.fita((-46, -6, 54), (-88, -2, 42), (-110, 22, 32), (-94, 46, 25), (-68, 53, 21), (-50, 50, 20))
    t.parte("pescoco", n.m, "preto", 2, cai=None)
    escamas(t, [(-78, -14), (-69, -19), (-88, -5), (-80, -3)])
    faixas(t, n, -1, 62, 140, 11, .3, 1)
    crista(t, n, 1, 32, 104, 5, 20)
    # asa recolhida: o punho baixo, no ombro; os dedos seguem o dorso até a cauda
    asa(t, "asa", (-6, 30), (-30, 4), (-46, -26), [(136, -10), (112, 20), (66, 32)], (4, 32), fundo=.9, braco=(17, 13, 11),
        polegar=((-42, -20, 1), (-52, -20), (-64, -10, 1), (-59, -26), (-48, -32), (-40, -30, 1)))
    cabeca_lado(t, -48, 47, -1, 0, 1)
    fumaca(t, [(8, 38, 1.8), (10, 35, 2.2), (12, 31, 2.6), (11, 26, 3.2), (8, 21, 3.6), (9, 15, 4.2), (14, 11, 4.6), (19, 6, 3.4), (22, 1, 2.2)])
    return t


def abre(nome, a):
    j = json.load(open(os.path.join(RAIZ, "images/sprites", nome + ".json")))
    (w, h), r = j["cell"], j["anims"][a]["row"]
    im = Image.open(os.path.join(RAIZ, "images/sprites", nome + ".png")).convert("RGBA")
    return im.crop((0, r * h, w, r * h + h)), j["anchor"]


def prova(saida):
    sys.path.insert(0, os.path.join(RAIZ, "tools", "world"))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import margot_previa as V
    W, H = 1230, 590
    c = V.fundo(W, H, (176, 440))

    def chao(*elipses):
        s = Image.new("L", (W, H))
        for x, y, rx, ry in elipses:
            ImageDraw.Draw(s).ellipse((x - rx, y - ry, x + rx, y + ry), fill=80)
        c.paste((24, 26, 40, 255), (0, 0), s)

    def poe(t, x, y, *sombra):
        if sombra:
            chao((x + sombra[0], y + sombra[1], *sombra[2:]), *[(x + a, y + b, q, q * .32) for a, b, q in t.pes])
        c.alpha_composite(t.monta(), (x - t.ox, y - t.oy))
    poe(dormindo(), 176, 440)
    poe(sentada(), 575, 350, 6, -2, 92, 13)
    poe(de_lado(), 966, 352, 4, -4, 78, 9)
    V.peca(c, "escama_chao_a", 330, 548)
    V.peca(c, "escama_chao_b", 350, 556)
    V.peca(c, "escama_chao_c", 370, 546)
    for nome, a, x in (("urso", "idle_left", 640), ("dragon_3_terra", "idle_down_left", 740), ("troll", "idle_down_left", 830)):
        im, an = abre(nome, a)
        chao((x, 520, 17, 5))
        c.alpha_composite(im, (x - an[0], 520 - an[1]))
    V.gente(c, 560, 520)
    c.alpha_composite(Image.open(os.path.join(RAIZ, "images/items/icons/escama_dragao.png")).convert("RGBA"), (390, 530))
    p = Image.new("RGB", (W * 2, H * 2 + 660), (30, 30, 36))
    p.paste(c.convert("RGB").resize((W * 2, H * 2), 0), (0, 0))
    x0 = 10
    for x, y, w, h in ((496, 42, 142, 128), (838, 76, 128, 128), (485, 272, 210, 128)):      # rosto de frente, de lado, pés
        p.paste(c.convert("RGB").crop((x, y, x + w, y + h)).resize((w * 5, h * 5), 0), (x0, H * 2 + 10))
        x0 += w * 5 + 12
    p.save(saida)


if __name__ == "__main__":
    prova(sys.argv[1])
