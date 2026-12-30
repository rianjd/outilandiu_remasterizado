#!/usr/bin/env python3
"""Interiores da missão da Amanda, em Pedrafria (santuário da neve): a Casa Morna em cima; embaixo, o corredor de gelo e o porão.
Composto com o que o projeto já tem:
  Casa Morna  parede e tábuas do chão de Pedrafria (images/interior/cascas.png), janela, lenha e banco dos móveis
  corredor    blocos de rocha.py na rampa do gelo, neve do bioma no chão, degraus na pedra de Pedrafria
  porão       tijolo da mesma casca em volta da roda, laje do bioma "peak" com a pedra miúda de piso_pedrafria.png,
              barril dos móveis, ferro e elos de tools/sprites/margot_poses2.py, flor do canteiro da Amanda
Inventado: a forma das salas, das esteiras, do ovo, do trenó grande e dos três estados do teto.

Uso (tools/world): ../../.venv/bin/python -B amanda_dentro.py                -> images/interior/amanda_*, images/pack/amanda_dentro.*, ícone do ovo
                   ../../.venv/bin/python -B amanda_dentro.py <prova.png>    -> grava e monta a prova
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree

import mina_dentro as D
import pack_modelos as M
import pack_ruas as R
import pack_vila as V
import pecas_amanda as A
import pecas_amanda_campo as C
import rocha
import ruinas

sys.path.insert(0, os.path.join(R.ROOT, "tools/sprites"))
import margot_poses2 as MP

grava, trave, torno, raiz, suave, ruido = M.grava, M.trave, M.torno, M.raiz, M.ruido_suave, M.ruido
CEL, DENTRO = 32, os.path.join(R.ROOT, "images/interior")
ESCURO = np.array((11, 12, 18.))
M.RAMPAS.update({
    "gelo_fundo": [(38, 50, 74), (54, 72, 98), (78, 101, 128), (108, 136, 162), (146, 174, 196), (190, 211, 223)],
    "ovo": [(24, 22, 30), (34, 32, 41), (47, 44, 53), (63, 59, 66), (84, 78, 82), (112, 104, 102)],
    "tijolo_frio": [(52, 60, 78), (74, 84, 103), (98, 109, 128), (122, 134, 151), (148, 159, 174), (176, 186, 197)]})
GEADA = np.array((206, 220, 229.))


def abre(rel):
    return np.array(Image.open(os.path.join(R.ROOT, rel)).convert("RGBA"))


def azulejo(im, H, W, dy=0, dx=0):
    yy, xx = np.mgrid[0:H, 0:W]
    return im[(yy + dy) % im.shape[0], (xx + dx) % im.shape[1]]


def movel(id, parte=None):
    m = json.load(open(os.path.join(R.PACK, "furniture.json")))
    x, y, w, h = next(v for v in m["variants"] if v["id"] == id)["rect"]
    return abre("images/pack/" + m["sheet"])[y:y + h, x:x + w].copy()


def bioma(cx, cy):
    return abre("images/TilesetGrass/biomes_world.png")[cy * 512:cy * 512 + 512, cx * 512:cx * 512 + 512, :3].astype(float)


class Sala:
    """uma imagem de chão e parede, as peças que ordenam pela base, o que barra e as luzes: o formato de mina_interior.json"""

    def __init__(self, nome, w, h, semente):
        self.nome, self.W, self.H, self.r = nome, w, h, np.random.default_rng(semente)
        self.yy, self.xx = np.mgrid[0:h, 0:w].astype(float)
        self.img = np.zeros((h, w, 3)) + ESCURO
        self.pisa, self.barra = np.zeros((h, w), bool), np.zeros((h, w), bool)
        self.pecas, self.luzes, self.spots = [], [], {}

    def ruido(self, k):
        return ruinas.macio(self.r, (self.H, self.W), k) - .5

    def veu(self, m, cor, a):
        a = np.broadcast_to(np.asarray(a, float), m.shape)[m][:, None]
        self.img[m] = self.img[m] * (1 - a) + np.array(cor, float) * a

    def cola(self, im, x, y):
        """im (RGBA) com o canto em (x, y), direto no chão ou na parede"""
        h, w = im.shape[:2]
        a = im[..., 3:] / 255.
        q = np.s_[y:y + h, x:x + w]
        self.img[q] = self.img[q] * (1 - a) + im[..., :3] * a

    def risca(self, x, y, desenha):
        """desenha(T) com (0, 0) em (x, y), colado na imagem"""
        T = M.tela(420, 210, 300)
        desenha(T)
        ys, xs = np.nonzero(T[..., 3])
        self.cola(T[ys.min():ys.max() + 1, xs.min():xs.max() + 1], int(x + xs.min() - M.OX), int(y + ys.min() - M.OY))

    def poe(self, id, x, y, solido=False, estado=None, ordem=None, sombra=True):
        self.pecas.append({"id": id, "x": int(x), "y": int(y), "estado": estado, "ordem": ordem, "chao": ordem == "chao"})
        im, _n, v = FOLHA[id]
        if solido:
            a, b = v["foot"]
            self.barra |= (np.abs(self.xx - x) < a / 2) & (self.yy > y - b) & (self.yy <= y)

    def sombra_parede(self, d=None):
        p, s = self.pisa, np.zeros((self.H, self.W), bool)
        for k in range(1, 8):
            s |= np.roll(~p, k, 0)
        self.img[p & s] *= .72
        self.img[p & (nd.distance_transform_edt(p) < 3)] *= .84


# ─── peças soltas (images/pack/amanda_dentro) ────────────────────────────────

FOLHA = {}


def peca(id, desenha, foot=(0, 0), sombra=True, luzes=()):
    T = M.tela(420, 210, 300)
    desenha(T)
    if sombra:                                                     # contato no chão, para a direita, sempre atrás da peça
        m = T[..., 3] > 0
        pe = np.zeros_like(m)
        alto = sombra if type(sombra) is int else 9
        for x in np.nonzero(m.any(0))[0]:
            y = np.nonzero(m[:, x])[0].max()
            pe[max(0, y - alto):y + 1, x] = m[max(0, y - alto):y + 1, x]
        s = np.zeros_like(m)
        for k in range(1, 5):
            s |= np.roll(np.roll(pe, k, 1), (k + 1) // 2, 0)
        T[s & ~m] = (*V.SOMBRA[:3], 84)
    f = A.fecha(T, id, foot, luzes)
    FOLHA[id] = f[1:]


def cola(T, im, x, y):
    M.cola(T, im, x, y)


def geia(T, forca=.5, k=7, lado=0., cor="gelo", topo=2):
    """geada por cima do que já está desenhado: pega o que está virado para cima e cresce com o ruído"""
    m = T[..., 3] == 255
    yy, xx = np.mgrid[0:M.LADO, 0:M.LADO]
    alto = m & ~np.roll(m, topo, 0)
    n = suave(xx + 500, yy * 1.3 + 90, k) + suave(xx + 90, yy + 700, 3) * .4 + alto * .35 + lado * (M.OX - xx) / 14.
    g = np.array(M.RAMPAS[cor], float)
    q = m & (n > .5 - forca)
    c = q & (n > .72 - forca)
    base = T[..., :3].astype(float)
    luz = base.mean(-1, keepdims=True) / 255
    f = base * .45 + (g[2] * .55 + g[3] * .45) * .55 * (.72 + luz * .5)
    T[q, :3] = np.clip(f, 0, 255)[q]
    T[c, :3] = np.clip(base * .16 + g[3] * .84 * (.86 + luz * .16), 0, 255)[c]
    return c


def pingentes(T, xs, y, alto, cor="gelo"):
    for x, h in zip(xs, alto):
        for i in range(h):
            w = max(1, round((1 - i / h) * 3))
            for j in range(w):
                T[M.OY + y + i, M.OX + x + j] = (*M.RAMPAS[cor][4 if j == 0 else 2 + (i < 2)], 255)


def esteira(cor, estado, semente, curta=0, vira=False):
    """esteira de palha com a cabeceira para cima (vira = para baixo). estado: usada, vazia (só a esteira, manta dobrada no pé)"""
    def f(T):
        w, h = 27 - curta // 3, 50 - curta
        yy, xx = np.mgrid[0:h, 0:w]
        fio = (xx // 3 + yy // 2) % 2
        n = 1 + fio + (ruido(xx // 3 * 3, yy // 2 * 2 + semente * 40, 2) > .2) - (xx > w - 3) - (yy > h - 3)
        n = np.where((yy % 12 == 5), 1, n)
        falha = ((yy < 2) | (yy > h - 3)) & (ruido(xx, yy * 0 + semente * 9 + (yy > 9) * 30, 1) > .1)
        grava(T, -w // 2, -h + 1, xx, yy, ~falha, "palha", n)
        m = T[..., 3] > 0
        T[m, :3] = (T[m, :3] * .55 + np.array((126, 112, 92)) * .45).astype(np.uint8)          # palha velha, não palha nova
        topo = (lambda y, a: y - h + 1) if not vira else (lambda y, a: -y - a + 1)
        if estado == "usada":
            W, L = w + 3, h - 17
            yy, xx = np.mgrid[0:L, 0:W]
            r = np.random.default_rng(semente)
            fase = r.uniform(0, 6)
            torta = np.round(np.sin(yy / 13. + fase) * .8 + (yy / L) * r.uniform(-2, 2)).astype(int)
            dobra = suave(xx * 1.4 + yy * r.uniform(-.5, .5) + 300 * semente, yy * .8 + 60, 8) * 3.4
            bojo = np.sin(np.clip((xx + .5) / W, 0, 1) * np.pi) ** .6                        # o meio ainda guarda a forma de quem levantou
            k = 2 + (dobra > .62) * 1 - (dobra < -.72) * 1 - (bojo < .45) * (xx > W / 2) * 1 - (yy > L - 3) * 1
            aba = yy < 6 + np.round(np.sin(xx * .3 + fase) * 1.2)
            k = np.where(aba, k + 1 + 0 * k, k)
            k = np.where((yy == np.round(6 + np.sin(xx * .3 + fase) * 1.2)), 0, k)
            y0 = -h + 15 if not vira else -L - 13
            q = yy if not vira else L - 1 - yy
            grava(T, -W // 2, y0, xx + torta, q, np.ones(k.shape, bool), cor, k)
            y = -h + 9 if not vira else -7
            raiz(T, [[-8, y + 1, 4.2], [0, y - 1, 4.6], [8, y, 4]], "liso", "talo", 1)
        else:
            y = -9 if not vira else -h + 15
            for i, (a, b) in enumerate(((0, 0), (-4, 1), (-8, 0))):                          # três dobras, a beira da frente à mostra
                yy, xx = np.mgrid[0:9, 0:18]
                grava(T, -9 + b, y - 6 + a, xx, yy, np.ones(xx.shape, bool), cor, np.where(yy < 5, 3 - (xx > 15), 1 - (yy == 8)))
    return f


def rolo(cor):
    """esteira enrolada e amarrada, encostada na parede"""
    def f(T):
        torno(T, (0, 0), [[7, 0], [7.4, 8], [7, 27]], "lamela", "palha", 1)
        torno(T, (0, 0), [[7, 27], [0, 27.1]], "liso", "palha", 2, reto=True)
        for v in np.linspace(0, 5 * np.pi, 70):                       # a volta da esteira enrolada
            T[M.OY + round(-27 + .16 * v * math.sin(v) * 1.2), M.OX + round(.4 * v * math.cos(v))] = (*M.RAMPAS["palha"][0], 255)
        for z in (8, 22):
            torno(T, (0, 0), [[7.8, z], [7.8, z + 2]], "liso", cor, 2, reto=True, frente=True)
    return f


def tigela(T, x, y, k=1., cheia=False, cor="gravetos"):
    torno(T, (x, y), [[2.4 * k, 0], [4.6 * k, 2 * k], [5.2 * k, 4.4 * k]], "liso", cor, 2)
    yy, xx = np.mgrid[-3:4, -6:7]
    e = (xx / (4.2 * k)) ** 2 + (yy / (1.9 * k)) ** 2 <= 1
    grava(T, int(x), int(y - 4.4 * k), xx, yy, e, "talo" if cheia else cor, np.where(yy < 0, 0, 1) + 2 * cheia)


def botas(T, x, y):
    for a in (0, 6):
        torno(T, (x + a, y), [[2.2, 0], [2.2, 3], [2, 7]], "liso", "couro", 1)
        raiz(T, [[x + a - 3, y, 1.4], [x + a, y, 1.6]], "liso", "couro", 1)


def papel(T):
    """o desenho da criança que nunca desceu: um bicho preto em roda"""
    C.desenho(T, [-9, -12], ["..55555555555555", ".555555355555555", ".555553355335555", ".555533333335553", "5555.3333333355.".replace(".", "5"), "5555353555535555",
                              "5555355555533555", "555553555533555.", "555555333355555.", "55555555555555..", "3333333333333..."], "osso")
    q = {(6, 2), (5, 3), (6, 3), (9, 3), (10, 3), (4, 4), (5, 4), (6, 4), (7, 4), (8, 4), (9, 4), (10, 4), (3, 5), (5, 5), (11, 5), (4, 6), (11, 6), (12, 6), (5, 7), (10, 7), (11, 7), (6, 8), (7, 8), (8, 8), (9, 8), (7, 4)}
    for x, y in q:
        T[M.OY - 12 + y, M.OX - 9 + x] = (*M.RAMPAS["pedra_escura"][1 + (x + y) % 2], 255)


def fogo_apagado(T):
    """roda de pedra com cinza fria: dois tocos pretos que ninguém precisou acender de novo"""
    r = np.random.default_rng(8)
    pedras = [(31 * math.cos(a), 15 * math.sin(a)) for a in np.linspace(0, 2 * np.pi, 13, endpoint=False) + .2]
    for x, y in sorted((p for p in pedras if p[1] < 0), key=lambda p: p[1]):
        D.rochedo(T, r, x, y, r.uniform(13, 17), "tijolo_frio")
    yy, xx = np.mgrid[-13:15, -29:30]
    e = np.hypot(xx / 28., yy / 13.) + ruido(xx, yy, 3) * .12
    n = 1 + (suave(xx + 90, yy * 1.7 + 40, 7) > .02) + (suave(xx + 20, yy * 1.7 + 140, 5) > .16)
    grava(T, 0, 0, xx, yy, e < 1, "cinza_chao", n)
    grava(T, 0, 0, xx, yy, np.hypot((xx + 3) / 17., (yy + 1) / 7.) + ruido(xx, yy, 2) * .3 < 1, "rocha_cinza", 3 + (ruido(xx, yy, 2) > .1))
    raiz(T, [[-19, 4, 3.4], [-4, -1, 3.6], [10, -5, 2.6]], "casca", "madeira_escura", 1)
    raiz(T, [[17, 6, 3], [4, 0, 3.2], [-8, -7, 2.4]], "casca", "madeira_escura", 1)
    for x, y in ((9, -5), (-7, -7), (10, -6), (-8, -8)):
        T[M.OY + y, M.OX + x] = (*M.RAMPAS["rocha_cinza"][4], 255)
    for x, y in sorted((p for p in pedras if p[1] >= 0), key=lambda p: p[1]):
        D.rochedo(T, r, x, y + 3, r.uniform(13, 18), "tijolo_frio")


def alcapao(aberto):
    """no chão: moldura de viga e tampa de tábua com argola; aberto, a tampa encosta na parede e a escada desce"""
    def f(T):
        w, h = 27, 40
        A.pano(T, -w, w, -h, 0, cor="madeira", base=2, semente=5, gasto=0, quina=False)
        for a, b in (((-w - 3, -h), (w + 3, -h)), ((-w, -h - 2), (-w, 2)), ((w, -h - 2), (w, 2)), ((-w - 3, 0), (w + 3, 0))):
            trave(T, a, b, 5, "viga_escura", 2)
        if aberto:
            yy, xx = np.mgrid[-h + 3:-2, -w + 3:w - 2]
            grava(T, 0, 0, xx, yy, np.ones(xx.shape, bool), "pedra_escura", 0 * xx)
            for i in range(5):                                      # degraus que descem para o norte e somem
                y = -5 - i * 7
                q = np.s_[M.OY + y - 4:M.OY + y + 1, M.OX - w + 4:M.OX + w - 3]
                T[q] = (*(np.array(M.RAMPAS["tijolo_frio"][3]) * (1 - i * .17)).astype(np.uint8), 255)
                T[M.OY + y + 1:M.OY + y + 3, M.OX - w + 4:M.OX + w - 3] = (*(np.array(M.RAMPAS["tijolo_frio"][1]) * (1 - i * .17)).astype(np.uint8), 255)
            A.pano(T, -w - 1, w + 1, -h - 32, -h - 1, cor="madeira", base=2, semente=5, gasto=0)
            for y in (-h - 26, -h - 8):
                trave(T, (-w + 2, y), (w - 2, y), 4, "viga_escura", 3)
        else:
            for y in (-h + 9, -9):
                trave(T, (-w + 5, y), (w - 5, y), 4, "chapa", 3)
            o = MP.mascara(24, 20, [(12 + 7 * math.cos(v), 9 + 5 * math.sin(v)) for v in np.linspace(0, 2 * np.pi, 24, False)], [(12 + 4 * math.cos(v), 9 + 2.6 * math.sin(v)) for v in np.linspace(0, 2 * np.pi, 24, False)])
            im = np.zeros((20, 24, 4), np.uint8)
            MP.ferro(im, o, 2)
            cola(T, im, -12, -29)
    return f


def barris(T):
    """três de pé e um caído, com peixe na boca e geada nas tampas"""
    b = movel("barril")[:, :23]
    pe = abre("images/items/icons/peixe.png")
    ys, xs = np.nonzero(pe[..., 3])
    pe = pe[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    pe[pe[..., :3].max(-1) < 78] = 0
    pe[..., :3] = (pe[..., :3] * .8 + np.array((60, 70, 84)) * .2).astype(np.uint8)
    b[b[..., 3] < 255] = 0
    for x, y, cheio in ((-22, -11, 0), (3, -13, 1), (-34, 1, 1), (-9, 3, 1), (16, 1, 0)):
        cola(T, b, x - 11, y - 27)
        if cheio:
            yy, xx = np.mgrid[-4:4, -8:9]
            grava(T, x, y - 22, xx, yy, (xx / 7.5) ** 2 + (yy / 3.2) ** 2 <= 1, "pedra_escura", 0 * xx)
            cola(T, pe[:, ::-1], x - 13, y - 34)
            cola(T, pe, x - 8, y - 32)
    geia(T, .22, 8)


def ovo(T):
    """pedra com casca de escama gasta: geada de um lado, o outro limpo e escuro de quem está morno"""
    torno(T, (0, 0), [[6, 0], [10.4, 5], [11.4, 11], [9.6, 18], [5.6, 24], [0, 26.6]], "escama", "ovo", 3)
    yy, xx = np.mgrid[0:M.LADO, 0:M.LADO]
    m = T[..., 3] == 255
    lado = (M.OX - 1 - xx) / 4.5 + suave(xx + 60, yy + 30, 4) * 1.5 + (M.OY - 14 - yy) / 30.
    luz = T[..., :3].astype(float).mean(-1, keepdims=True) / 92.
    g = np.array(M.RAMPAS["gelo"], float)
    for corte, k, tom in ((.05, .5, g[1]), (.62, .8, g[2]), (1.15, .9, g[3])):
        q = m & (lado > corte)
        T[q, :3] = np.clip(T[..., :3] * (1 - k) + tom * (.72 + .4 * luz) * k, 0, 255)[q]


def icone_ovo():
    T = M.tela(420, 210, 300)
    ovo(T)
    im = np.zeros((32, 32, 4), np.uint8)
    q = T[M.OY - 28:M.OY + 4, M.OX - 16:M.OX + 16]
    m = nd.binary_fill_holes(q[..., 3] == 255)
    im[m] = q[m]
    im = np.roll(im, -1, 0)
    m = im[..., 3] > 0
    im[nd.binary_dilation(m) & ~m] = (12, 11, 18, 255)
    return Image.fromarray(im)


def argola(rumo, partida=False):
    """chapa cravada no chão e a corrente que vai até ela (mesmo ferro e mesmos elos da folha margot_corrente).
    rumo = pontos da corrente a partir da argola"""
    def f(T):
        w, h = 200, 160
        g = np.zeros((h, w, 4), np.uint8)
        P = lambda p: [(x + 100, y + 80) for x, y in p]
        MP.ferro(g, MP.mascara(w, h, P([(-19, 6), (-12, 1), (12, 1), (19, 6), (19, 13), (12, 18), (-12, 18), (-19, 13)])), 2)
        for x in (-15, 13):
            g[88:91, 100 + x:103 + x] = [*MP.FERRO[4], 255]
            g[89:91, 101 + x:103 + x] = [*MP.FERRO[1], 255]
        aro = lambda a, b: [(a * math.cos(v), b * math.sin(v)) for v in np.linspace(0, 2 * np.pi, 36, False)]
        MP.ferro(g, MP.mascara(w, h, P(aro(13, 11)), P(aro(8, 6.2))), 2)
        c = np.zeros_like(g)
        l = M.curva([[x, y] for x, y in rumo], 1.)
        u = np.r_[0, np.cumsum(np.hypot(*np.diff(l, axis=0).T))]
        n = max(3, math.ceil(u[-1] / 13.5) + 1)
        v = np.linspace(2, u[-1], n)
        X, Y = np.interp(v, u, l[:, 0]) + 100, np.interp(v, u, l[:, 1]) + 80
        ang = np.arctan2(np.gradient(Y), np.gradient(X))
        fica = range(n) if not partida else range(max(1, n - 2))
        for i in [i for i in fica if i % 2 == 0] + [i for i in fica if i % 2]:
            MP.elo(c, X[i], Y[i], ang[i], partida and i == fica[-1], i % 2 == 0)
        if partida:
            MP.elo(c, X[-1] + 5, Y[-1] + 9, ang[-1] + .9, 1)
        cola(T, g, -100, -80)
        cola(T, c, -100, -80)
    return f


def flor_gelo(T):
    """a flor do canteiro presa num bloco baixo de gelo limpo"""
    fl = max(C._flores(), key=lambda a: a.shape[0] * a.shape[1])
    lascas = [(-9, 1, 13, 15, -2), (9, 2, 12, 13, 2), (0, 3, 21, 25, 1)]                      # bloco de três lascas, a do meio com a flor dentro
    for x, y, w, h, tomba in lascas:
        yy, xx = np.mgrid[-h:1, -w:w + 1]
        u = (xx + tomba * yy / h) / (w / 2.)
        m = np.abs(u) < np.minimum(1, (yy + h + 1) / 6. + .35)
        n = np.where(yy < -h + 5, 4, np.where(u < -.45, 3, np.where(u < .5, 2, 1)))
        n = np.where((np.abs(u + .45) < 1.3 / w) & (yy > -h + 4), 4, n)
        grava(T, x, y, xx, yy, m, "gelo_fundo", n + (x == 0) * (n == 2) - (yy > -2))
    q = np.kron(fl, np.ones((1, 1, 1), np.uint8))
    base = T.copy()
    trave(T, (0, -9), (1, 1), 2, "capim", 1)
    for x, y in ((-2, -2), (-3, -3), (-4, -3), (3, -4), (4, -5), (5, -5), (-2, -3), (3, -5)):
        T[M.OY + y, M.OX + x] = (*M.RAMPAS["capim"][1 + (x > 0)], 255)
    cola(T, q, -q.shape[1] // 2, -13 - q.shape[0] // 2)
    d = (T != base).any(-1)
    T[d, :3] = (T[d, :3] * .93 + np.array(M.RAMPAS["gelo"][2]) * .07).astype(np.uint8)
    for x, y in ((-5, -15), (-5, -14), (-6, -13), (-6, -12), (6, -6), (6, -5), (5, -4)):          # o reflexo da face passa por cima dela
        T[M.OY + y, M.OX + x] = (*M.RAMPAS["gelo"][4], 255)
    r = np.random.default_rng(3)
    for x, y, w in ((-12, 3, 11), (12, 4, 9), (3, 5, 8)):
        D.rochedo(T, r, x, y, w, "gelo_fundo")


def treno(geada):
    """trenó de carga, o que trouxe Margot: dois patins de osso, estrado de tábua, cabeços e corda"""
    def f(T):
        def patim(y, base):
            raiz(T, [[-66, y - 1, 2.6], [30, y, 2.8], [54, y - 6, 2.6], [66, y - 20, 2.4], [62, y - 30, 2]], "liso", "osso", base)
        patim(-24, 1)
        for x in (-52, -18, 16, 42):
            trave(T, (x, -26), (x, -36), 4, "viga_escura", 1)
        yy, xx = np.mgrid[-46:-12, -62:52]
        k = (yy + 46) // 7                                          # tábuas ao comprido, cada uma acaba onde quer
        ponta = np.array([0, 4, 1, 5, 2])[k]
        n = 2 + np.array([1, 0, 1, 0, 1])[k] + (ruido(xx // 9, yy, 1) > .3) - ((yy + 46) % 7 == 6) * 2 + ((yy + 46) % 7 == 0)
        grava(T, 0, 0, xx, yy, (xx > -62 + ponta) & (xx < 51 - ponta[:, ::-1]), "barco", n)
        for x in (-52, -18, 16, 42):                                # travessas por cima do estrado
            trave(T, (x, -47), (x, -11), 5, "viga_escura", 2)
        for x in (-52, -18, 16, 42):
            trave(T, (x, -11), (x, -2), 4, "viga_escura", 2)
        yy, xx = np.mgrid[-12:-8, -62:52]
        grava(T, 0, 0, xx, yy, np.ones(xx.shape, bool), "barco", 1 - (yy == -9))
        patim(0, 3)
        trave(T, (62, -53), (62, -29), 4, "viga_escura", 2)           # testeira que junta os patins
        for x, y in ((-56, -46), (-56, -12), (46, -46), (46, -12)):
            trave(T, (x, y - 11), (x, y + 1), 5, "viga_escura", 3)
        raiz(T, [[-56, -54, 1.3], [-30, -40, 1.3], [-4, -34, 1.3], [20, -26, 1.3], [46, -20, 1.3]], "liso", "couro", 3)
        raiz(T, [[-56, -20, 1.3], [-34, -28, 1.3], [-14, -26, 1.3], [4, -16, 1.3], [10, -11, 1.3], [12, -4, 1.3]], "liso", "couro", 2)
        for x in (3, 7, 11):
            raiz(T, [[x + 18, -34, 1.2], [x + 26, -31, 1.2], [x + 24, -26, 1.2], [x + 16, -28, 1.2], [x + 18, -34, 1.2]], "liso", "couro", 2 + (x == 7))
        if geada:
            geia(T, .36, 9)
            pingentes(T, (-58, -44, -39, -22, -8, 6, 20, 33, 45), -8, (5, 7, 4, 6, 4, 7, 5, 6, 4))
            yy, xx = np.mgrid[-46:-13, -60:50]
            q = suave(xx + 400, yy * 2.4 + 60, 16) + suave(xx, yy * 1.8, 5) * .25 - (yy + 46) / 120.
            grava(T, 0, 0, xx, yy, q > .10, "neve", 1 + (q > .13))
    return f


def prat(T):
    """duas tábuas na parede com as coisas de quem dorme embaixo"""
    for y, w in ((0, 46), (-24, 40)):
        for x in (-w + 10, w - 10):
            trave(T, (x, y + 2), (x, y + 9), 3, "viga_escura", 1)
        yy, xx = np.mgrid[y - 5:y + 4, -w:w]
        grava(T, 0, 0, xx, yy, np.ones(xx.shape, bool), "madeira", np.where(yy < y, 4 - (yy == y - 5), 2 - (yy == y + 3)))
    for x, y, k, c in ((-36, -2, 1, 0), (-36, -6, 1, 0), (-22, -2, 1.1, 1), (-28, -26, .9, 0), (28, -26, 1, 0), (28, -30, 1, 0)):
        tigela(T, x, y, k, c, "gravetos" if x < 0 else "couro")
    torno(T, (-8, -2), [[3, 0], [3.6, 3], [3.2, 8], [3.6, 9]], "liso", "barro", 2)            # caneca
    torno(T, (-12, -26), [[2.6, 0], [4.6, 3], [3.4, 7], [1.8, 9], [2.4, 11]], "liso", "tijolo_frio", 3)
    C.desenho(T, [6, -10], ["..22222222222", ".2333333333320", "23333333333200", "22222222222040", "04444444444040", "14343434343400", "11111111111.."], "vinho")       # caderno
    for x in range(8, 17):
        T[M.OY - 6, M.OX + x] = T[M.OY - 5, M.OX + x] = (*M.RAMPAS["osso"][3 + x % 2], 255)
    C.desenho(T, [24, -14], ["...33....", "..3443...", "..3443.3.", ".34443343", ".34444443", ".3444443.", "..3333332", "..32..32.", "..22..22."], "osso")         # bicho de osso
    for x, c in ((-4, "couro"), (3, "gelo"), (10, "vinho")):                                    # meias dobradas
        raiz(T, [[x, -28, 2.2], [x + 4, -28, 2.4]], "liso", c, 2)


def remo(T):
    """o remo do Gel, com o gelo que nunca soltou da pá"""
    trave(T, (-46, 2), (26, -4), 4, "gravetos", 3)
    yy, xx = np.mgrid[-14:8, 22:54]
    v = (yy + 4 + (xx - 22) * .08)
    m = np.abs(v) < np.interp(xx, [22, 30, 44, 53], [2, 6.4, 7.2, 4])
    grava(T, 0, 0, xx, yy, m, "gravetos", 3 - (v > 4) + (v < -5) - (np.abs(v) < .7) * 1)
    trave(T, (-49, -1), (-49, 6), 4, "gravetos", 2)
    yy, xx = np.mgrid[-14:8, 30:56]
    v = yy + 4 + (xx - 22) * .08
    g = (np.abs(v) < np.interp(xx, [30, 38, 50, 55], [2, 7.4, 8.6, 3])) & (suave(xx + 9, yy + 30, 5) + (xx - 40) / 26. > -.05)
    grava(T, 0, 0, xx, yy, g, "gelo", 2 + (v < -3) + (np.abs(xx + v - 44) < 1.5) - (v > 5))
    pingentes(T, (38, 43, 48), 2, (6, 10, 5))
    for x in (-30, 12):
        trave(T, (x, -7), (x, 5), 3, "viga_escura", 2)


def lanca(T):
    trave(T, (-52, 0), (36, 0), 3, "viga_escura", 3)
    for x in (24, 27, 30, -8, -5, -2):
        trave(T, (x, -3), (x, 3), 2, "couro", 3 - x % 2)
    C.desenho(T, [35, -5], ["..3333.........", ".344444433.....", "34555555554433.", "233333333333333", "122222222222...", ".1111111.......", "..111.........."], "chapa")
    for x in (-34, 12):
        trave(T, (x, -3), (x, 6), 3, "chapa", 2)


def panela_nicho(T):
    """panela de ferro com mingau, no pano dobrado em que Teo a traz"""
    yy, xx = np.mgrid[-6:7, -18:19]
    grava(T, 0, 2, xx, yy, np.abs(xx / 17.) ** 3 + np.abs(yy / 5.5) ** 3 + ruido(xx, yy, 3) * .2 < 1, "vinho", 2 + (yy < -2) - (yy > 3) + (xx % 7 == 0))
    torno(T, (0, 1), [[6, 0], [11, 3], [12, 9], [10.4, 13], [11.2, 15]], "metal", "chapa", 2)
    yy, xx = np.mgrid[-6:7, -12:13]
    grava(T, 0, -14, xx, yy, (xx / 11.) ** 2 + (yy / 5.) ** 2 <= 1, "chapa", 1 + 0 * xx)
    grava(T, 0, -13, xx, yy, (xx / 9.4) ** 2 + (yy / 3.8) ** 2 <= 1, "talo", 3 + (ruido(xx, yy, 3) > .1) - (yy < -1))
    trave(T, (3, -14), (15, -25), 3, "gravetos", 3)                                             # a colher ficou dentro


def banco_vigia(T):
    """banco de gelo da rua de Pedrafria com a manta, a lança em pé e a caneca do turno"""
    f = abre("images/pack/rua_pedrafria.png")
    x, y, w, h = next(v["rect"] for v in json.load(open(os.path.join(R.PACK, "rua_pedrafria.json")))["variants"] if v["id"] == "banco_gelo")
    q = f[y:y + h, x:x + w].copy()
    q[q[..., 3] < 255] = 0
    trave(T, (32, 0), (29, -58), 3, "viga_escura", 3)
    C.desenho(T, [26, -70], ["..4...", ".344..", ".3452.", "34552.", "34552.", ".3452.", ".3442.", "..32.."], "chapa")
    cola(T, q, -w // 2, -h + 2)
    yy, xx = np.mgrid[0:17, 0:20]                                    # a manta cai pela frente
    grava(T, -16, -21, xx, yy, np.ones(xx.shape, bool), "vinho", 2 + (yy < 8) - (np.sin(xx * .7) < -.6) - (yy == 8) - (yy > 14))
    torno(T, (14, -12), [[3, 0], [3.4, 5], [3.2, 6]], "liso", "gravetos", 3)


def gelo_caido(k):
    """placas do teto no chão"""
    def f(T):
        r = np.random.default_rng(40 + k)
        q = [(r.normal(0, 24 + 16 * k), r.normal(0, 10 + 7 * k), r.uniform(9, 17 + 6 * k)) for _ in range(6 + 7 * k)]
        for x, y, w in sorted(q, key=lambda p: p[1]):
            D.rochedo(T, r, x, y, w, "gelo_fundo" if r.random() < .5 else "gelo")
    return f


def neve_chao(T):
    """a neve que entrou pelo buraco: um tapete fino, mais alto no meio"""
    yy, xx = np.mgrid[-46:47, -96:97]
    d = np.hypot(xx / 92., yy / 42.) + suave(xx + 300, yy * 1.6 + 200, 17) * .8 + suave(xx, yy * 1.6, 6) * .3
    m = nd.binary_opening(d < .84, np.hypot(*np.mgrid[-4:5, -4:5]) < 4.5)
    alto = nd.binary_opening(d < .5, np.hypot(*np.mgrid[-3:4, -3:4]) < 3.5)
    grava(T, 0, 0, xx, yy, m, "neve", 1 + (np.roll(m, 3, 0) & np.roll(m, 2, 1)) + alto * 1 - (m & ~np.roll(m, -1, 0)))


def pecas():
    p = peca
    for i, (cor, est, curta, vira) in enumerate((("couro_escuro", "usada", 0, 0), ("vinho", "usada", 0, 0), ("telha_ardosia", "usada", 0, 0), ("couro", "usada", 14, 0), ("tijolo_frio", "usada", 14, 0),
                                                ("vinho", "vazia", 0, 0), ("tijolo_frio", "vazia", 0, 0),
                                                ("telha_ardosia", "usada", 0, 1), ("couro", "usada", 0, 1), ("vinho", "usada", 14, 1), ("couro_escuro", "vazia", 0, 1))):
        p(f"esteira_{'abcdefghijk'[i]}", esteira(cor, est, 3 + i, curta, bool(vira)), sombra=2)
    p("esteira_rolo", lambda T: (rolo("vinho")(T),), (16, 8))
    p("esteira_rolos", lambda T: [cola(T, q, x, y) for q, x, y in _varios(rolo("couro"), ((-10, 0), (8, 1)))], (34, 8))
    p("fogo_apagado", fogo_apagado, (64, 26), sombra=5)
    p("tigela", lambda T: tigela(T, 0, 0, 1.1, True), sombra=3)
    p("tigelas", lambda T: (tigela(T, -7, -1), tigela(T, -7, -5), tigela(T, 6, 1, 1.1)), sombra=3)
    p("botas", lambda T: botas(T, -3, 0), sombra=3)
    p("botinhas", lambda T: (botas(T, -9, 0), botas(T, 8, 1)), sombra=3)
    p("desenho_bicho", papel, sombra=1)
    p("alcapao_fechado", alcapao(False), sombra=False)
    p("alcapao_aberto", alcapao(True), sombra=False)
    p("lenha_fria", lambda T: (cola(T, _limpa(movel("lenha")), -29, -41), geia(T, .30, 9)), (56, 18))
    p("panela_nicho", panela_nicho, (26, 10), sombra=4)
    p("banco_vigia", banco_vigia, (56, 12))
    p("barris_peixe", barris, (66, 20))
    p("ovo_morno", ovo, (18, 8), sombra=4)
    norte, leste = [(2, 0), (12, 12), (8, 27), (0, 42)], [(0, 2), (-18, 7), (-38, 2), (-54, 6)]
    for q, rumo in (("norte", norte), ("leste", leste)):
        p(f"argola_{q}", argola(rumo), sombra=False)
        p(f"argola_{q}_partida", argola(rumo, True), sombra=False)
    p("flor_gelo", flor_gelo, (22, 10), sombra=3)
    p("treno_carga", treno(False), (122, 26), sombra=5)
    p("treno_geada", treno(True), (122, 26), sombra=5)
    p("gelo_caido", gelo_caido(0), sombra=4)
    p("gelo_caido_muito", gelo_caido(1), sombra=4)
    p("neve_chao", neve_chao, sombra=False)


def _limpa(im):
    im = im.copy()
    im[im[..., 3] < 255] = 0
    return im


def _varios(desenha, em):
    T = M.tela(420, 210, 300)
    desenha(T)
    ys, xs = np.nonzero(T[..., 3])
    q = T[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
    M.tela(420, 210, 300)
    return [(q, x + xs.min() - 210, y + ys.min() - 300) for x, y in em]


# ─── a Casa Morna ────────────────────────────────────────────────────────────

def casa_morna():
    s = Sala("amanda_casa_morna", 768, 352, 5)
    cs, cj = abre("images/interior/cascas.png"), json.load(open(os.path.join(DENTRO, "cascas.json")))["pedrafria"]
    parte = lambda k: cs[cj[k][1]:cj[k][1] + cj[k][3], cj[k][0]:cj[k][0] + cj[k][2], :3].astype(float)
    x0, x1, y0, y1, porta = 32, 736, 98, 304, (80, 128)
    xx, yy = s.xx, s.yy
    sala = (xx >= x0) & (xx < x1)
    s.pisa = sala & (yy >= y0) & (yy < y1) | (xx >= porta[0]) & (xx < porta[1]) & (yy >= y1 - 1)
    ch = azulejo(parte("chao"), s.H, s.W, -y0, -x0)
    s.img[s.pisa] = ch[s.pisa]
    pr = azulejo(parte("parede"), s.H, s.W, -(y0 - 64), -x0)
    m = sala & (yy >= y0 - 64) & (yy < y0)
    s.img[m] = pr[m]
    for k, a in (("lado_e", x0 - 16), ("lado_d", x1)):
        m = (xx >= a) & (xx < a + 16) & (yy >= y0 - 64) & (yy < y1 + 12)
        s.img[m] = azulejo(parte(k), s.H, s.W, -(y0 - 64), -a)[m]
    m = sala & (yy >= y1) & (yy < y1 + 12) & ~((xx >= porta[0]) & (xx < porta[1]))
    s.img[m] = azulejo(parte("frente"), s.H, s.W, -y1, -x0)[m]
    # tábua: gasta no caminho do meio, escurecida de calor em volta do alçapão
    alc = (664, 204)
    n1, n2 = s.ruido(26), s.ruido(7)
    gasto = np.exp(-((yy - 206 + n1 * 30) / 30.) ** 2) + n2 * .3
    s.veu(s.pisa & (gasto > .62), (176, 146, 108), .16)
    q = np.hypot((xx - alc[0]) / 118., (yy - alc[1] + 18) / 84.) + n1 * .5 + n2 * .2
    s.veu(s.pisa & (q < 1), (122, 74, 48), .12)
    s.veu(s.pisa & (q < .66), (122, 74, 48), .12)
    s.sombra_parede()
    # geada só junto da porta: entra pela soleira e morre em três passos
    d = np.hypot((xx - 104) / 92., (yy - 312) / 74.) + n1 * .55 + n2 * .3
    for corte, a in ((1., .20), (.78, .26), (.5, .42)):
        s.veu((s.pisa | (yy >= y1) & (yy < y1 + 12) & sala) & (d < corte), GEADA, a)
    s.veu(s.pisa & (d < 1.2) & (s.ruido(3) > .3), GEADA, .3)
    p = (xx < x0) & (xx >= x0 - 16) & (yy > 214 + n2 * 60) & (yy < y1 + 12)
    s.veu(p, GEADA, .5)
    m = (xx >= porta[0]) & (xx < porta[1]) & (yy >= y1) & (yy < y1 + 12)      # soleira de pedra com a neve que o pé trouxe
    s.img[m] = azulejo(parte("soleira"), s.H, s.W, -y1, -porta[0])[m]
    q = m & (yy - y1 + n2 * 9 > 4)
    s.img[q] = np.array(M.RAMPAS["neve"][2], float)
    s.img[q & ~np.roll(q, 1, 0)] = np.array(M.RAMPAS["neve"][3], float)
    s.pisa &= yy < y1 + 12
    s.img[yy >= y1 + 12] = ESCURO
    # paredes: postes de madeira, janela fria, prateleira, remo, lança
    for x in (38, 206, 372, 538, 730):
        s.risca(x, y0, lambda T: (trave(T, (0, -62), (0, 1), 10, "madeira", 2), trave(T, (-9, -58), (9, -58), 5, "madeira", 3)))
        m = (np.abs(xx - x - 7) < 3) & (yy >= y0 - 52) & (yy < y0 - 3) & sala
        s.img[m] *= .8
    jan = movel("janela")
    s.cola(jan, 116, 52)
    m = (xx >= 114) & (xx < 138) & (yy >= 50) & (yy < 82) & (n2 + (yy - 66) / 30. > .1)
    s.veu(m, GEADA, .55)
    for f, x, y in ((prat, 288, 78), (remo, 456, 66), (lanca, 634, 60)):
        antes = s.img.copy()
        s.risca(x, y, f)
        novo = (antes != s.img).any(-1)
        sombra = np.roll(np.roll(novo, 3, 0), 2, 1) & ~novo & (yy < y0)
        s.img[sombra] *= .78
    # quem dorme ali: quanto mais perto do alçapão, mais juntos
    casa = [("esteira_f", 170, 156), ("esteira_a", 268, 154), ("esteira_b", 318, 157), ("esteira_c", 420, 154), ("esteira_i", 256, 296), ("esteira_k", 196, 298), ("esteira_h", 452, 297), ("esteira_b", 494, 155),
            ("esteira_a", 580, 156), ("esteira_d", 618, 144), ("esteira_e", 650, 145), ("esteira_j", 588, 296), ("esteira_c", 700, 158), ("esteira_i", 544, 298), ("esteira_g", 372, 299)]
    for id, x, y in casa:
        s.poe(id, x, y, ordem="chao")
    for id, x, y, sol in (("esteira_rolos", 66, 106, 1), ("lenha_fria", 180, 116, 0), ("fogo_apagado", 356, 220, 1), ("tigelas", 414, 232, 0), ("tigela", 296, 200, 0), ("botas", 292, 164, 0), ("botas", 480, 262, 0), ("botinhas", 636, 160, 0),
                          ("tigela", 520, 128, 0), ("esteira_rolo", 720, 296, 1)):
        if id == "lenha_fria":
            x, y = 86 + 72, 118
            continue
        s.poe(id, x, y, bool(sol))
    s.poe("lenha_fria", 60, 206, True)
    s.poe("desenho_bicho", 612, 252, ordem="chao")
    s.poe("alcapao_fechado", *alc, ordem="chao", estado="fechado")
    s.barra |= ~s.pisa
    s.luzes = [[126, 90, "frio", 90, .4], [alc[0], alc[1] - 20, "brasa", 120, .35]]
    s.spots = {"porta": (104, 286), "fogo": (356, 236), "prateleira": (288, 112), "remo": (456, 112), "lanca": (640, 112), "desenho": (612, 262), "alcapao": (664, 222), "lenha": (60, 220)}
    s.boca = [3, 9]
    s.ar = (alc[0] + 2, alc[1] - 40)
    return s


# ─── corredor e porão ────────────────────────────────────────────────────────

PORAO = (880, 446, 256, 190)                                       # meio e meias medidas do chão: 16 x 12 tiles
MARGOT = (884, 470)                                                # (0, 0) da folha margot_triste; a pose de pé usa o mesmo chão
TETO_H = 250
TETO = (880, 150)                                                  # meio do alçapão de carga, na volta do teto
CAMINHO = [(104, 190), (104, 330), (112, 440), (210, 486), (330, 470), (372, 380), (366, 290), (450, 240), (548, 268), (610, 350), (690, 410)]


def porao():
    s = Sala("amanda_porao", 1216, 736, 12)
    xx, yy, W, H = s.xx, s.yy, s.W, s.H
    cx, cy, a, b = PORAO
    pts = M.curva([[x, y] for x, y in CAMINHO], 2.)
    dist, i = cKDTree(pts).query(np.c_[xx.ravel(), yy.ravel()])
    dist, anda = dist.reshape(H, W), (i / len(pts)).reshape(H, W)   # anda: 0 na escada, 1 na porta do porão
    n30, n12, n5 = s.ruido(30), s.ruido(12), s.ruido(5)
    e = np.hypot((xx - cx) / a, (yy - cy) / b)
    roda = e < 1
    cor = dist + n30 * 26 + n12 * 12 + n5 * 4 < 36
    cor |= np.hypot((xx - 236) / 46., (yy - 438) / 34.) + n12 * .3 < 1        # nicho da panela, sob a chaminé
    cor |= np.hypot((xx - 420) / 62., (yy - 408) / 34.) + n12 * .3 < 1        # canto do vigia, na segunda curva
    escada = (np.abs(xx - 104) < 30) & (yy > 112) & (yy < 196)
    cor &= (yy > 192)
    cor = nd.binary_opening(cor, iterations=2)
    s.pisa = roda | cor | escada
    ilha, _n = nd.label(~s.pisa)
    s.pisa |= np.bincount(ilha.ravel())[ilha] < 1200
    perto = np.clip((anda - .55) / .4, 0, 1) * (~roda)                       # o gelo já derreteu e tornou a gelar
    # parede: na roda, tijolo que sobe e fecha em abóbada; no corredor, gelo
    falta, v = np.full((H, W), 999.), np.full(W, 999.)
    dono, q = np.zeros((H, W), bool), np.zeros(W, bool)
    for y in range(H - 1, -1, -1):
        v = np.where(s.pisa[y], 0, v + 1)
        q = np.where(s.pisa[y], roda[y], q)
        falta[y], dono[y] = v, q
    arco = np.sqrt(np.clip(1 - ((xx - cx) / a) ** 2, 0, 1))
    alto = np.where(dono, 74 + 84 * arco, 66 + n30[0][None] * 18 + n12[0][None] * 8)
    face = ~s.pisa & (falta <= alto)
    face = nd.binary_opening(face, iterations=2)
    gelo = lambda m, sem, tam, rel, pe, rampa="gelo_fundo": rocha.blocos(m, M.RAMPAS[rampa], sem, tam, rel, pe)[..., :3].astype(float)
    # beira de cima: gelo que some no escuro
    d = nd.distance_transform_edt(~(s.pisa | face))
    beira = (d > 0) & (d < 60)
    s.img[beira] = gelo(beira, 31, (18, 42), -np.clip((d - 8 + n12 * 24) / 14, 0, 3).astype(int) - 1, 0)[beira]
    some = np.round(np.clip((d - 4 + n12 * 20) / 34, 0, 1) * 5) / 5
    s.img[beira] = (s.img * (1 - some[..., None]) + ESCURO * some[..., None])[beira]
    f = face & ~dono
    s.img[f] = gelo(f, 32, (18, 40), np.full((H, W), -1), 1)[f]
    # tijolo da casca de Pedrafria em volta da roda
    tij = abre("images/interior/cascas.png")[622 + 9:622 + 57, 0:280, :3].astype(float)
    u = np.arcsin(np.clip((xx - cx) / a, -1, 1)) * a
    t = tij[(np.floor(-falta).astype(int)) % tij.shape[0], np.floor(u + 900).astype(int) % 280]
    lado = .80 - .10 * np.clip((xx - cx) / a, -1, 1) + .06 * arco                # a luz vem da esquerda
    f = face & dono
    s.img[f] = (t * lado[..., None] * np.array((.78, .84, .94)))[f]
    # a abóbada: do tijolo para cima é gelo, mais escuro quanto mais alto
    sobe = f & (falta > 66 + 16 * arco + n12 * 26 + n30 * 18)
    g = gelo(f, 35, (22, 46), np.where(falta > alto * .82, -2, -1), 1)
    s.img[sobe] = g[sobe]
    labio = sobe & ~np.roll(sobe, -2, 0)
    s.img[labio] = np.array(M.RAMPAS["gelo_fundo"][4], float)
    s.img[np.roll(sobe, 5, 0) & f & ~sobe] *= .74
    # gelo escorrido: língua lisa que desce pela parede; no corredor só aparece perto do porão
    escorre = ruinas.macio(s.r, (1, W), 9)[0] * .7 + ruinas.macio(s.r, (1, W), 3)[0] * .3
    desce = np.where(dono, 66 + 16 * arco - escorre[None] * 74, alto - escorre[None] * 90 * perto)
    ling = face & (falta > desce) & ~sobe & np.where(dono, True, perto > .12) & (falta > 6)
    fio = ruinas.macio(s.r, (1, W), 3)[0][None] + ruinas.macio(s.r, (H, W), 22) * .5
    k = np.clip(np.searchsorted((.45, .7, 1.0), fio.ravel()).reshape(H, W) + 1, 0, 4)
    r6 = np.array(M.RAMPAS["gelo_fundo"], float)
    s.img[ling] = s.img[ling] * .25 + r6[k][ling] * .75
    ponta = ling & ~np.roll(ling, -3, 0)
    s.img[ponta] = r6[4]
    s.img[np.roll(ling, 3, 0) & face & ~ling & ~sobe] *= .8
    s.img[face & (falta < 5)] *= .74
    # chão
    laje = azulejo(bioma(1, 3), H, W, 60, 40) * np.array((.94, 1.0, 1.1))
    neve = azulejo(bioma(3, 2), H, W, 30, 90)
    neve[neve.mean(-1) < 200] = np.median(neve.reshape(-1, 3), 0)
    s.img[s.pisa] = laje[s.pisa]
    piso = azulejo(abre("images/pack/piso_pedrafria.png"), H, W, 20, 0).astype(float)
    al = piso[..., 3:] / 255 * .62
    s.img = np.where((roda & s.pisa)[..., None], s.img * (1 - al) + piso[..., :3] * np.array((.66, .7, .78)) * al, s.img)
    c = s.pisa & ~roda
    tom = neve * np.array((.56, .64, .74))
    pisado = np.exp(-(dist / 20.) ** 2) + n12 * .7
    tom = np.where((pisado > .62)[..., None], tom * .86, tom)
    s.img[c] = tom[c]
    liso = c & (perto + n12 * .9 + n30 * .5 > .42)                       # derretido e refeito: vidro escuro com riscos de luz
    s.img[liso] = (r6[2] * .72 + r6[1] * .28)
    risco = np.zeros((H, W), int)
    for _ in range(620):
        x, y, w_ = int(s.r.integers(10, W - 60)), int(s.r.integers(8, H - 8)), int(s.r.integers(5, 26))
        for o in range(int(s.r.integers(1, 4))):
            c0 = x + o * 5 + int(s.r.integers(-3, 4))
            for q in range(w_ - o * 4):
                risco[min(H - 1, y + o * 3 - q // 9), min(W - 1, c0 + q)] = 2 - (o > 0 or q < 2 or q > w_ - 4)
    funda = liso & (n30 + n12 * .5 > .12)                                # onde o gelo é mais grosso, mais escuro
    s.img[funda] = r6[1] * .55 + r6[2] * .45
    s.img[liso & (risco > 0)] = (r6[3] * .8 + r6[2] * .2)
    s.img[liso & (risco > 1)] = r6[4] * .94
    s.img[liso & ~np.roll(liso, 2, 0) & s.pisa] = r6[1]
    s.img[liso & ~np.roll(liso, -1, 0) & s.pisa] = r6[4] * .92
    # a roda onde ela deita: pedra gasta e quente no meio, molhada em volta, gelo para fora
    mx, my = MARGOT
    w = np.hypot((xx - mx) / 128., (yy - my) / 78.)
    j = w + n12 * .16 + n5 * .06
    p = roda & s.pisa
    cama = p & (j < 1)
    quente = np.array([(74, 68, 74), (86, 79, 83), (98, 90, 92), (110, 101, 101), (123, 114, 112)], float)
    tom = nd.gaussian_filter(s.img.mean(-1), 1.6)
    tom = np.clip(np.round((tom - tom[cama].mean()) / 9. + 2 + n5 * .7 + n12 * 1.4), 0, 4).astype(int)
    s.img[cama] = quente[tom][cama] * .86 + s.img[cama] * .14                       # alisada: some a junta
    s.img[p & (np.abs(j - .74) < .14)] *= .93
    anel = p & (np.abs(j - 1.0) < .05)
    s.img[anel] = s.img[anel] * .6 + np.array((158, 152, 150)) * .4
    s.img[p & (j > 1.05) & (j < 1.27 + n30 * .4)] *= .82
    for k in range(26):                                                  # riscos de garra e de corrente, na volta da roda
        t0, raio, comp = s.r.uniform(0, 2 * np.pi), s.r.uniform(.78, 1.06), s.r.uniform(.06, .2)
        for o in (0, 1, 2)[:int(s.r.integers(1, 4))]:
            for t_ in np.linspace(t0, t0 + comp, 40):
                x, y = int(mx + 128 * (raio + o * .045) * math.cos(t_)), int(my + 78 * (raio + o * .045) * math.sin(t_))
                if p[y, x]:
                    s.img[y, x] = s.img[y, x] * .5 + np.array((168, 164, 164)) * .5
    fora = np.clip((w - 1.3) / .9, 0, 1) + np.clip((e - .8) * 1.6, 0, 1) * .5
    ge = p & (j > 1.2) & (fora + n30 * 1.1 + n12 * .4 > .62)
    s.img[ge] = s.img[ge] * .25 + (r6[3] * .6 + r6[2] * .4) * .75
    s.img[ge & (n12 + n30 * .6 > .16)] = r6[2] * .6 + r6[3] * .4
    s.img[ge & (risco > 0)] = r6[3] * .5 + r6[4] * .5
    s.img[ge & (risco > 1)] = r6[4] * .6 + r6[5] * .4
    s.img[ge & ~np.roll(ge, 2, 0)] = r6[2]
    s.img[ge & ~np.roll(ge, -1, 0)] = r6[4]
    s.veu(p & ~ge & (j > 1.12) & (fora + n30 * 1.1 + n12 * .4 > .46), GEADA, .22)
    s.sombra_parede()
    # monte de gelo no pé da parede, em volta
    r = s.r
    for ang in np.linspace(math.radians(196), math.radians(344), 34):
        if r.random() < .72:
            x, y = cx + a * .985 * math.cos(ang), cy + b * .985 * math.sin(ang)
            s.risca(x, y + 5, lambda T: D.rochedo(T, r, 0, 0, r.uniform(9, 21), "gelo_fundo"))
    # escada: degraus que sobem para o alçapão da Casa Morna, com a luz quente dela no alto
    for k in range(8):
        y = 186 - k * 10
        q = np.array(M.RAMPAS["tijolo_frio"], float) * (.92 - .085 * k) + np.array((34, 16, -8)) * (k / 8)
        m = (np.abs(xx - 104) < 27) & s.pisa
        s.img[m & (yy >= y) & (yy < y + 6)] = q[4 - (k % 3 == 1)]
        s.img[m & (yy == y)] = q[5]
        s.img[m & (yy >= y + 6) & (yy < y + 10)] = q[1]
        s.img[m & (yy > y) & (yy < y + 6) & (n5 > .2)] = q[3]
    m = escada & (yy < 126)
    s.img[m] *= .7
    s.risca(104, 116, lambda T: (trave(T, (-33, -10), (-33, 6), 6, "viga_escura", 2), trave(T, (33, -10), (33, 6), 6, "viga_escura", 2), trave(T, (-38, -10), (38, -10), 8, "madeira", 2)))
    # a chaminé: rasgo claro no alto do nicho e o frio que cai dele
    eixo = 246 + (yy - 392) * -.06 + n12 * 5
    m = face & (np.abs(xx - eixo) < 15 + n5 * 4) & (xx > 190) & (xx < 300) & (yy < 440)
    topo = np.where(m.any(0), m.argmax(0), 999)[None]
    desce = yy - topo
    k = np.clip(5 - np.floor((desce + n12 * 12) / 13.), 1, 5).astype(int)          # claro em cima, onde é o céu; escuro no fundo do rasgo
    s.img[m] = r6[k][m]
    for y in range(340, 440, 11):                                       # apoios de pé cortados no gelo
        q = m & (np.abs(yy - y) < 2) & (np.abs(xx - eixo - (3 if y // 11 % 2 else -5)) < 5)
        s.img[q] = r6[4]
        s.img[np.roll(q, 3, 0) & m] = r6[0]
    s.img[m & ~np.roll(m, 3, 1)] = r6[1]
    s.img[nd.binary_dilation(m, iterations=1) & face & ~m] = r6[4]
    q = s.pisa & (np.hypot((xx - 246) / 34., (yy - 424) / 17.) + n12 * .5 + n5 * .2 < 1) & (xx < 330)       # neve que cai por ela
    s.img[q] = np.array(M.RAMPAS["neve"][1], float) * .92
    s.img[q & (np.hypot((xx - 244) / 34., (yy - 421) / 17.) + n12 * .5 + n5 * .3 < .7)] = np.array(M.RAMPAS["neve"][2], float) * .96
    # peças
    s.poe("panela_nicho", 214, 446, True)
    s.poe("banco_vigia", 424, 398, True)
    s.poe("ovo_morno", 684, 529, estado="ovo")
    s.poe("barris_peixe", 720, 548, True)
    s.poe("argola_norte", mx - 6, my - 112, ordem="chao", estado="presa")
    s.poe("argola_leste", mx + 152, my + 4, ordem="chao", estado="presa")
    s.poe("flor_gelo", 1058, 382, True)
    s.barra |= ~s.pisa
    s.luzes = [[104, 120, "fogo", 110, .5], [236, 380, "frio", 90, .6], [mx, my, "brasa", 170, .35], [TETO[0], TETO[1] + 40, "frio", 200, .5]]
    s.spots = {"escada": (104, 206), "nicho": (214, 466), "chamine": (252, 446), "vigia": (404, 414), "entrada_porao": (672, 404), "margot": MARGOT, "ovo": (668, 536), "barris": (720, 566),
               "elo_norte": (mx - 40, my - 92), "elo_leste": (mx + 152, my + 32), "elo_oeste": (mx - 142, my + 74), "flor": (1058, 402), "orla": (884, 600), "teo": (1040, 520), "alcapao_carga": TETO}
    s.boca = [3, 4]
    s.r6 = r6
    return s


def teto(s, estado):
    """(peça do teto, luz) do tamanho do porão: canto em (cx - 280, 0). estado: inteiro, rachado, aberto"""
    r = np.random.default_rng(77)
    cx, cy, a, b = PORAO
    x0, W, H = cx - 280, 560, 640
    q, luz = np.zeros((TETO_H, W, 4), np.uint8), np.zeros((H, W, 4), np.uint8)
    yy, xx = np.mgrid[0:TETO_H, 0:W].astype(float)
    tx, ty = TETO[0] - x0, TETO[1]
    r6, rn = np.array(M.RAMPAS["gelo_fundo"]), ruinas.macio(r, (TETO_H, W), 13) - .5
    n4 = ruinas.macio(r, (TETO_H, W), 4) - .5
    # moldura de pedra e a tampa de tábua, vistas de baixo, no declive da volta
    T = M.tela(420, 210, 300)
    w, h = 68, 40
    trap = lambda t: 1 + .16 * t                                      # mais larga embaixo: está mais perto
    Y, X = np.mgrid[-h:1, -100:101]
    t = (Y + h) / h
    ux = X / trap(t)
    m = np.abs(ux) < w
    k = np.floor((ux + w) / 11.4).astype(int)
    n = 1 + (ruido(k * 3, k * 0 + 5) > .1) + (ruido(X // 2, Y // 9 + k * 7, 1) > .34) - (t < .16)
    n = np.where(np.abs((ux + w) % 11.4) < 1.1, 0, n)
    grava(T, 0, 0, X, Y, m, "madeira", n)
    for f0, f1 in ((.18, .34), (.68, .84)):
        g = m & (t > f0) & (t < f1)
        grava(T, 0, 0, X, Y, g, "chapa", 2 + (t < f0 + .05) - (t > f1 - .05))
    fora = (np.abs(ux) < w + 9) & (np.abs(ux) >= w)
    grava(T, 0, 0, X, Y, fora, "tijolo_frio", 2 + (ux < 0) - ((Y + h) % 13 == 0) * 2)
    for yb, tom_ in ((-h - 7, 1), (1, 3)):
        Yb, Xb = np.mgrid[yb:yb + 7, -100:101]
        grava(T, 0, 0, Xb, Yb, np.abs(Xb) < (w + 9) * (1 if yb < 0 else 1.16), "tijolo_frio", tom_ - ((Xb + 200) % 23 == 0) + (Yb == yb))
    ys, xs = np.nonzero(T[..., 3])
    tampa = T[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    oy, ox = ty - 20 + ys.min() - M.OY + h // 2, tx + xs.min() - M.OX
    ceu = np.array([(150, 170, 192), (176, 194, 211), (204, 217, 228), (228, 236, 242)])
    if estado != "aberto":
        q[oy:oy + tampa.shape[0], ox:ox + tampa.shape[1]] = tampa
        fresta = (tampa[..., :3] == M.RAMPAS["madeira"][0]).all(-1)
        fy, fx = np.nonzero(fresta)
        liga = np.sin(fx * 1.7) > (.1 if estado == "inteiro" else -.6)                       # a luz do dia passa por umas juntas
        q[fy[liga] + oy, fx[liga] + ox] = (*ceu[1 if estado == "inteiro" else 3], 255)
    if estado == "rachado":
        for i in range(13):                                             # rachas no gelo, a partir da moldura
            g = 2 * np.pi * i / 13 + r.uniform(-.2, .2)
            x, y = tx + 78 * math.cos(g), ty + 25 * math.sin(g)
            for passo in range(int(r.integers(26, 74))):
                g += r.normal(0, .24)
                x, y = x + math.cos(g), y + math.sin(g) * .6
                grosso = 2 if passo < 22 else 1
                if 8 < y < 214 and 4 < x < W - 4 and s.img[int(y), int(x + x0)].sum() > 60:
                    q[int(y):int(y) + grosso, int(x):int(x) + grosso] = (*(ceu[3] if passo < 12 else r6[0]), 255)
                    q[int(y) + grosso, int(x)] = (*(r6[0] if passo < 12 else r6[4]), 255)
        furo = np.zeros((TETO_H, W), bool)                              # três tábuas que cederam, partidas cada uma na sua altura
        for i, a0, a1 in ((7, .42, .66), (8, .1, .8), (9, .22, .97), (10, .4, .7), (2, .56, .9)):
            g = m & (k == i) & (t > a0 + ruido(X, Y * 0 + i * 9, 4) * .16) & (t < a1 + ruido(X, Y * 0 + i * 5 + 3, 4) * .16)
            gy, gx = np.nonzero(g)
            furo[gy + ty - 20 - h + h // 2, gx + tx - 100] = True
        q[furo] = np.c_[ceu[np.clip((2.4 + rn * 5).astype(int), 1, 3)[furo]], np.full(furo.sum(), 255)]
        lb = np.roll(furo, -2, 0) & ~furo & (q[..., 3] > 0)
        q[lb] = (*M.RAMPAS["madeira_escura"][1], 255)
    if estado == "aberto":
        d = np.hypot((xx - tx) / 146., (yy - ty + 6) / 52.) + rn * .42 + n4 * .16
        furo = nd.binary_fill_holes(nd.binary_opening(d < 1, iterations=2))
        g = np.clip(np.floor((yy - ty + 62 + rn * 26) / 34.), 0, 3).astype(int)                # céu de neve: claro perto do horizonte
        q[furo] = np.c_[ceu[g[furo]], np.full(furo.sum(), 255)]
        aba = nd.binary_dilation(furo, iterations=12) & ~furo
        fc = rocha.blocos(aba, M.RAMPAS["gelo_fundo"], 9, (9, 18), np.where(yy > ty, 1, 0), 1)
        q[aba] = fc[aba]
        dentro_ = furo & ~np.roll(furo, 9, 0)                             # a espessura do gelo quebrado, na sombra, no alto do rasgo
        q[dentro_] = np.c_[r6[np.clip(1 + (n4 > 0) + (rn > .1), 0, 5)[dentro_]], np.full(dentro_.sum(), 255)]
        neva = aba & np.roll(furo, 4, 0)                                    # neve pousada na beira de baixo
        q[neva] = (*M.RAMPAS["neve"][3], 255)
        T = M.tela(420, 210, 300)
        for x, y, g, l in ((-138, -24, .35, 46), (-112, -42, .8, 34), (128, -34, 2.7, 44), (96, -48, 2.2, 28), (62, 46, -1.9, 26), (-74, 44, -1.1, 22)):
            trave(T, (x, y), (int(x + l * math.cos(g)), int(y + l * math.sin(g))), 8, "madeira", 2)
        ys, xs = np.nonzero(T[..., 3])
        for y, x in zip(ys, xs):
            if y - M.OY + ty < TETO_H:
                q[y - M.OY + ty, x - M.OX + tx] = T[y, x]
    # luz que desce até o chão, em degraus largos
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    v = np.clip((yy - ty) / (MARGOT[1] - ty), 0, 1.4)
    meia, forca = {"inteiro": (30, 22), "rachado": (56, 34), "aberto": (128, 46)}[estado]
    larg = meia + v * (26 if estado == "inteiro" else 40)
    fim = np.hypot((xx - tx) / (meia + 40), (yy - MARGOT[1]) / ((meia + 40) * .46))
    dentro = (yy > ty + 14) & ((yy < MARGOT[1]) | (fim < 1))
    k = np.zeros((H, W))
    for f in (1., .72, .42) if estado != "inteiro" else (1., .5):
        k += np.abs(xx - tx) < larg * f
    if estado != "aberto":                                               # pelas frestas ela desce em fitas
        k *= np.sin((xx - tx) / (1 + v * .7) * (.32 if estado == "inteiro" else .15) + 1) > (-.1 if estado == "inteiro" else -.5)
    chao = (fim < 1) * 1. + (fim < .72)
    k = np.maximum(k * (1 - .42 * np.round(v * 5) / 5), chao * .5 * (yy > MARGOT[1] - 90))
    luz[..., :3] = (206, 224, 238)
    luz[..., 3] = np.clip(k * forca * (dentro | (fim < 1)), 0, 120)
    luz[:ty - 10, :, 3] = 0
    return q, luz


def neve_cai(n=12):
    """laço de neve do buraco até o chão: cada floco desce um número inteiro de voltas"""
    r = np.random.default_rng(5)
    W, H = 300, 330
    out = np.zeros((H, W * n, 4), np.uint8)
    for i in range(190):
        u, v0, k, g, fase = r.uniform(-1, 1), r.random(), 1, r.random() < .5, r.uniform(0, 6)
        for q in range(n):
            v = (v0 + q / n * k) % 1
            x = int(W / 2 + u * (112 + 24 * v) + 5 * math.sin(2 * np.pi * v + fase))
            y = int(v * (H - 60) + (1 - u * u) * 34 * v + 8 * math.sin(i))
            al = 235 if v < .86 else 120
            t = 1 + g
            if 0 <= y < H - 2:
                out[y:y + t, q * W + x:q * W + x + t] = (*M.RAMPAS["neve"][2 + g], al)
    return out


def ar_quente(n=16):
    """fio de ar morno pela fresta do alçapão: fita fina que ondula, alarga e some encolhendo"""
    W, H = 28, 58
    out = np.zeros((H, W * n, 4), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    sobe = (H - 1 - yy) / (H - 1)
    for q in range(n):
        f = 2 * np.pi * q / n
        for base, amp, fase, larg, a in ((11, 4.4, 0, 1.9, 74), (17, 3.6, 2.4, 1.5, 58)):
            eixo = base + amp * sobe * np.sin(sobe * 6.4 - f + fase) + sobe * 2
            grosso = larg * (.7 + 1.1 * sobe) * np.clip((1 - sobe) * 3, 0, 1) * (.72 + .28 * np.sin(sobe * 9 - 2 * f + fase))
            d = np.abs(xx - eixo)
            for c, m in ((a // 2, d < grosso + .8), (a, d < grosso * .55)):
                p = out[:, q * W:q * W + W]
                p[m, :3], p[m, 3] = (236, 222, 202), np.maximum(p[m, 3], c)
    return out


# ─── grava ───────────────────────────────────────────────────────────────────

def grade(s):
    livre = (~s.barra).reshape(s.H // CEL, CEL, s.W // CEL, CEL).mean((1, 3)) > .7
    passo = s.barra.reshape(s.H // 8, 8, s.W // 8, 8).mean((1, 3)) >= .5
    anda = ~nd.binary_dilation(np.kron(passo, np.ones((8, 8))) > 0, np.ones((17, 25)))
    lab, _n = nd.label(anda)
    ini = s.spots["porta"] if "porta" in s.spots else s.spots["escada"]
    q = np.argwhere(anda)
    casa = lab[tuple(q[np.hypot(*(q - [ini[1], ini[0]]).T).argmin()])]
    ali = np.argwhere(lab == casa)
    print(s.nome, "px até cada ponto:", {k: round(float(np.hypot(*(ali - [y, x]).T).min())) for k, (x, y) in s.spots.items()})
    return ["".join("01"[int(v)] for v in li) for li in livre], [[v * 8 for v in f] for f in D._faixas(passo)]


def exporta():
    pecas()
    morna, baixo = casa_morna(), porao()
    A.folha("amanda_dentro", [(k, *v) for k, v in FOLHA.items()], 720)
    vs = {v["id"]: v for v in json.load(open(os.path.join(R.PACK, "amanda_dentro.json")))["variants"]}
    salva = lambda im, nome: Image.fromarray(im).save(os.path.join(DENTRO, nome + ".png"), optimize=True)
    for s in (morna, baixo):
        salva(np.clip(s.img, 0, 255).astype(np.uint8), s.nome)
        g, caixas = grade(s)
        extra = {}
        if s is baixo:
            es = [teto(s, e) for e in ("inteiro", "rachado", "aberto")]
            salva(np.concatenate([q for q, _l in es], 1), "amanda_teto")
            salva(np.concatenate([l for _q, l in es], 1), "amanda_teto_luz")
            salva(neve_cai(), "amanda_neve_cai")
            s.teto = es
            extra = {"teto": {"pos": [PORAO[0] - 280, 0], "cell": [560, TETO_H], "luz": [560, 640], "estados": ["inteiro", "rachado", "aberto"],
                              "pecas": {"inteiro": [], "rachado": [["gelo_caido", 960, 560]], "aberto": [["neve_chao", *MARGOT], ["gelo_caido_muito", 884, 548]]},
                              "neve": {"sheet": "amanda_neve_cai", "pos": [TETO[0] - 150, TETO[1] - 10], "cell": [300, 330], "frames": 12, "fps": 8}}}
        else:
            salva(ar_quente(), "amanda_ar_quente")
            extra = {"ar": {"sheet": "amanda_ar_quente", "pos": [s.ar[0] - 14, s.ar[1] - 34], "cell": [28, 58], "frames": 16, "fps": 8}}
        lista = [{"id": p["id"], "rect": vs[p["id"]]["rect"], "pos": [p["x"], p["y"]], "offset": [-q for q in vs[p["id"]]["base"]], **({"chao": True} if p["chao"] else {}), **({"estado": p["estado"]} if p["estado"] else {})} for p in s.pecas]
        json.dump({"cell": CEL, "size": [s.W, s.H], "sheet": "images/pack/amanda_dentro.png", "grid": g, "mouth": s.boca, "spots": {k: list(v) for k, v in s.spots.items()}, "solid": caixas,
                   "pieces": lista, "lights": s.luzes, **extra}, open(os.path.join(DENTRO, s.nome + ".json"), "w"), separators=(",", ":"))
    icone_ovo().save(os.path.join(R.ROOT, "images/items/icons/ovo_morno.png"))
    return morna, baixo


if __name__ == "__main__":
    salas = exporta()
    if len(sys.argv) > 1:
        import amanda_dentro_previa
        amanda_dentro_previa.prova(sys.modules[__name__], *salas, sys.argv[1])
