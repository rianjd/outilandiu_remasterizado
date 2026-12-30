#!/usr/bin/env python3
"""Mina velha por fora (missão sombras_mina), na máquina das ruínas e da pedreira
(ruinas.py e pontos.py): encosta de blocos com alturas próprias, boca escorada,
sarilho, telheiro, monte de rejeito, carrinho e trilho meio enterrado.

As peças ficam na posição que o jogo já usa (mina_site.py): recorte de 600 x 462
px com a boca em (430, 276). As duas versões têm o mesmo morro e a mesma colisão;
só a boca muda.

  import mina_fora; mina_fora.pinta(selada) -> {"chao", "monte"} (RGBA), "camadas", "barra"
  (colisão) e "vidro", os pixels da luz do candeeiro

  python3 mina_fora.py                 grava images/world/mina (arte, pedaços e colisão em mina.json)
  python3 mina_fora.py prancha.png [selada]   só mostra

O lugar no mundo (origin, hole, clear, stain_rect, filete e mancha do rio) é de mina_site.py e
fica como está.   python3 mina_fora.py ordem           só reordena os pedaços gravados (ordena)

Depois de gravar: gen_continent.py, que transforma a colisão em tiles sólidos.
"""
import json
import math
import os

import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree

import pack_modelos as M
import pontos as P
import rocha
import ruinas as R
import terra_gasta as G

TELA = (600, 462)
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "images", "world", "mina")      # o mesmo de mina_site.py
CORPO = (6, 6)                           # colisão do jogador, nos pés: meia largura e altura (SpeciesConfig.footprint)
PE = 6                                   # meia largura dos pés
REJEITO = ["56474a", "6b5b5a", "82716b", "998a80"]          # terra e pedra moída, da cor da rocha
BOCA = (430, 291)                        # meio da soleira
# altura do morro por x: [x, altura no meio, onde a rocha encosta no chão ao sul, ao norte]
PERFIL = np.array([[206, 5, 262, 240], [232, 40, 283, 222], [268, 74, 288, 196], [300, 84, 279, 182], [326, 70, 291, 176], [352, 98, 284, 160], [386, 132, 288, 148], [418, 122, 290, 148],
                   [452, 128, 290, 142], [478, 92, 287, 156], [506, 78, 294, 170], [534, 44, 283, 190], [562, 26, 276, 214], [580, 5, 262, 236]], float)
TRILHO = [(430, 288), (430, 312), (424, 334), (402, 354), (366, 368), (322, 374), (296, 377)]
TRILHA = [(430, 306), (438, 330), (452, 352), (470, 376), (484, 402), (508, 424), (534, 444)]


def beirada(pts, xx, yy):
    """por pixel: distância com lado até a linha e quanto dela já passou (px)"""
    p = M.curva([[a, b, 0] for a, b in pts], 1.)[:, :2]
    d, i = cKDTree(p).query(np.c_[xx.ravel(), yy.ravel()])
    t = np.gradient(p, axis=0)
    t /= np.hypot(*t.T)[:, None] + 1e-6
    v = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    dx, dy = xx.ravel() - p[i, 0], yy.ravel() - p[i, 1]
    lado = np.sign(dx * -t[i, 1] + dy * t[i, 0])
    return (d * lado).reshape(xx.shape), v[i].reshape(xx.shape), v[-1]


def trilhos(im, pts, rng, some=.4, bitola=7, onde=None):
    """trilho de mina seguindo uma curva: dormente podre que falta, ferro que some na terra"""
    H, W = im.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    c = np.s_[max(0, int(min(q[1] for q in pts)) - 16):int(max(q[1] for q in pts)) + 16, max(0, int(min(q[0] for q in pts)) - 16):int(max(q[0] for q in pts)) + 16]
    a, b = xx[c], yy[c]
    d, p, comp = beirada(pts, a, b)
    n = np.floor(p / 10).astype(int)
    q = rng.random(400)
    torto = (q[(n * 7 + 3) % 400] - .5) * .5
    pos = (p + d * torto) % 10
    larg = bitola + 3 + q[(n * 3 + 11) % 400] * 3
    enterra = R.macio(rng, a.shape, 11) * .7 + R.macio(rng, a.shape, 4) * .3
    ponta = np.clip(np.minimum(p, comp - p) / 14, 0, 1)
    vivo = (enterra > some * (1.35 - ponta * .35)) & (p > 1) & (p < comp - 1)
    if onde is not None:
        vivo &= onde[c]
    madeira, ferro = np.array(M.RAMPAS["madeira_escura"]), np.array(M.RAMPAS["oxido"])
    alvo = im[c]
    m = vivo & (np.abs(d) < larg) & (pos < 4.6) & (q[n % 400] > .22)
    alvo[m] = np.c_[madeira[np.clip(3 + (pos < 1.2) - (pos > 3.6) - (enterra < some + .1), 0, 5)[m]], np.full(m.sum(), 255)]
    for s in (-1, 1):
        e = d - s * bitola
        quebra = q[(np.floor(p / 34).astype(int) * 5 + s * 9) % 400] > .16
        m = vivo & quebra & (np.abs(e) < 1.3)
        alvo[m] = np.c_[ferro[np.where(e < -.4, 3, 1)[m] - (enterra < some + .08)[m]], np.full(m.sum(), 255)]
        m = vivo & quebra & (e >= 1.3) & (e < 2.4) & (alvo[..., 3] > 0)      # sombra do ferro
        alvo[m, :3] = (alvo[m, :3] * .72).astype(np.uint8)


class Mina(P.Ponto):
    selada = False
    faixa = 196, 599                         # de onde a onde há morro (x)

    def batido(self, x, y, rx, ry, forca=1.):
        """a mancha de terra só soma aqui; quem pinta é terra_gasta"""
        d = np.hypot((self.xx - R.MARGEM - x) / rx, (self.yy - R.MARGEM - y) / ry)
        self.gasto = np.maximum(getattr(self, "gasto", 0.), np.clip(1.2 - d, 0, 1) * forca)

    def encosta(self):
        """morro de blocos: cada pedra tem altura, inclinação e lado próprios"""
        r, xx, yy = self.rng, self.xx.astype(float), self.yy.astype(float)
        ondas = (R.macio(r, xx.shape, 24) - .5) * 26 + (R.macio(r, xx.shape, 9) - .5) * 9
        perto = np.clip((np.abs(xx - BOCA[0]) - 34) / 22, 0, 1)     # a boca foi cortada reta
        X = xx + ondas * .7 * perto
        alto, sul, norte = (np.interp(X, PERFIL[:, 0], PERFIL[:, k], left=v, right=v) for k, v in ((1, 0), (2, 260), (3, 260)))
        Y = yy + ondas * perto * .45
        frente, tras = sul - Y, Y - norte
        campo = alto * np.minimum(np.clip(.5 + frente / 92, 0, 1), np.clip(tras / 58, 0, 1) ** .7) * ((frente > 0) & (tras > 0))
        # pedras de tamanho misturado: sementes mais juntas em alguns trechos
        n = 1500
        s = np.c_[r.uniform(*self.faixa, n), r.uniform(120, 306, n)]
        dens = R.macio(r, xx.shape, 38)
        fica, livre = [], []
        for q in s:
            raio = 7 + 13 * dens[int(q[1]), int(q[0])] * r.uniform(.5, 1.3)
            if all(math.hypot(q[0] - a[0], (q[1] - a[1]) * 1.25) > (raio + b) * .75 for a, b in zip(fica, livre)):
                fica.append(q); livre.append(raio)
        c = np.array(fica)
        k = np.c_[xx.ravel() + (R.macio(r, xx.shape, 6).ravel() - .5) * 5, yy.ravel() * 1.25]
        d, i = cKDTree(c * [1, 1.25]).query(k, k=2)
        cel, borda = i[:, 0].reshape(xx.shape), (d[:, 1] - d[:, 0]).reshape(xx.shape)
        yi, xi = np.clip(c[:, 1].astype(int), 0, self.H_ - 1), np.clip(c[:, 0].astype(int), 0, self.W - 1)
        base = campo[yi, xi]
        m = base[cel] > 7
        cai = r.uniform(-.34, .34, len(c)), r.uniform(-.1, .42, len(c))
        h = base[cel] + r.uniform(-7, 9, len(c))[cel] + (xx - c[cel, 0]) * cai[0][cel] + (yy - c[cel, 1]) * cai[1][cel]
        quina = np.clip(2.6 - borda, 0, 2.6)
        h = np.round(np.maximum(h - quina * 1.4, 5)).astype(int)
        corte = (np.abs(xx - BOCA[0]) < 33 + (R.macio(r, xx.shape, 7) - .5) * 9) & (yy > 246)
        m = np.where(corte, yy < BOCA[1], m)
        h = np.where(corte & m, np.maximum(h, 74 + (xi[cel] % 9) + (BOCA[1] - yy).clip(0, 40).astype(int) // 3), h)
        self.alt[m], self.mat[m], self.inteiro[m] = h[m], R.ROCHA, h[m]
        self.u[m] = self.xx[m]
        lado = np.clip((xx - c[cel, 0]) / 11 + r.uniform(-.35, .35, len(c))[cel], -.9, .9)
        self.nx[m] = lado[m]
        t = np.where(cai[0] * .8 + cai[1] * .6 > .12, 5, np.where(cai[0] * .8 + cai[1] * .6 < -.12, 3, 4))[cel]
        self.tom[m] = np.where(borda < 1.2, np.maximum(t - 1, 2), t)[m]
        # lasca da face: planos altos e tortos, sem fiada
        fa, fb = M.facetas(self.xx.astype(float) + self.yy * .18, self.yy.astype(float) * .55, 15, 7, 1.)
        k = (np.sin(fa * 78.2) * 43758.5) % 1
        self.face = np.where(fb < 1., -1, np.select([k < .2, k > .76], [-1, 1], 0))
        self.livre |= (np.abs(xx - BOCA[0]) < 26) & (yy > BOCA[1] - 4) & (yy < BOCA[1] + 26)      # a boca fica limpa

    def sopé(self, lista):
        """blocos que rolaram: [x, y, espalha x, espalha y, quantos, tamanho]"""
        r = self.rng
        for x, y, ex, ey, n, tam in lista:
            for _ in range(n):
                a = r.normal(0, 1, 2)
                self.bloco(x + a[0] * ex, y + a[1] * ey, max(2.3, r.triangular(.35, .6, 1.25) * tam * math.exp(-np.hypot(*a) * .25)))

    def rejeito(self, x, y, rx, ry, alto):
        """monte de terra e pedra moída tirada de dentro"""
        r = self.rng
        d = np.hypot((self.xx - x) / rx, (self.yy - y) / ry) + (R.macio(r, self.xx.shape, 12) - .5) * .5
        h = np.round(alto * np.clip(1.1 - d, 0, 1) ** .8 + (R.macio(r, d.shape, 4) - .5) * 2.5).astype(int)
        m = (d < 1) & (h > self.alt) & (h > 1)
        gx = np.gradient(nd.gaussian_filter(h.astype(float), 2), axis=1)
        self.alt[m], self.mat[m], self.nx[m], self.u[m] = h[m], R.MONTE, 0, 0
        grao, _b = M.facetas(self.xx.astype(float), self.yy.astype(float), 5, 3)
        g = (np.sin(grao * 78.2) * 43758.5) % 1
        self.tom[m] = np.clip(np.select([gx > .3, gx > -.3, gx > -.9], [3, 2, 1], 0) + (g > .8) * 1 - (g < .22) * 1, 0, 3)[m]

    def boca(self):
        """vão escorado em viga velha, ou o mesmo vão entulhado e tapado com tábua"""
        r, sel = np.random.default_rng(5), self.selada

        def f(T):
            yy, xx = np.mgrid[-62:3, -34:35]
            arco = 25 + np.sin(yy / 7.) * 1.6 - np.clip(-yy - 44, 0, 20) * 1.4
            v = (np.abs(xx + np.sin(yy / 11.)) < arco) & (yy < 1) & (yy > -58)
            fundo = np.where(yy < -30, 0, np.where(yy < -10, 0, 1))
            M.grava(T, 0, 0, xx, yy, v, "basalto", fundo)
            M.grava(T, 0, 0, xx, yy, v & (yy > -9 + np.abs(xx) * .2), "terra_morta", yy * 0)
            M.grava(T, 0, 0, xx, yy, v & (yy > -4 + np.abs(xx) * .12), "terra_morta", yy * 0 + 1)
            v2 = lambda a, b, l, c, n: P.trave(T, a, b, l, c, n)
            # segunda escora, já no escuro
            for a, b in (((-14, -44), (-15, -8)), ((14, -44), (15, -8)), ((-18, -45), (18, -44))):
                v2(a, b, 4, "madeira_escura", 0)
            if not sel:                                       # o trilho some para dentro
                for s in (-1, 1):
                    v2((s * 4, -9), (s * 7, 2), 1.6, "oxido", 1)
            else:
                for a, b, k, c in ((-14, -27, 1, 1), (13, -24, 2, 1), (0, -20, 0, 1), (-19, -12, 3, 1), (18, -10, 0, 1), (1, -7, 1, 2), (-12, 0, 2, 2), (12, 1, 3, 2), (-20, 5, 0, 2), (22, 6, 1, 2), (2, 7, 3, 2)):
                    M.pedras(T, [[a, b, k]], "mina_funda" if c == 1 else "mina")
                for a, b, q in ((-9, 9, 3.2), (9, 11, 2.6), (30, 10, 3), (-29, 9, 2.4), (17, 13, 2.2)):      # miúdo que escorreu para fora
                    yy, xx = np.mgrid[-6:2, -5:6]
                    M.grava(T, a, b, xx, yy, np.hypot(xx / q, (yy + 2) / q / .75) < 1, "mina", 3 + (xx + yy < -4) * 1 - (yy > -2) * 1)
                v2((-26, -36), (23, -19), 6, "madeira", 2)
                v2((-24, -17), (26, -31), 6, "madeira", 1)
                v2((-22, -4), (15, -10), 5, "casca", 2)
            v2((-26, -53), (-29, 3), 8, "casca", 2)
            v2((27, -54), (28, 3), 8, "casca", 1)
            v2((-37, -55), (38, -52 + sel * 5), 9, "casca", 2)
            v2((-27, -38), (-15, -51), 4, "viga_escura", 2)
            v2((27, -38), (16, -50), 4, "viga_escura", 1)
            v2((-32, -61), (12, -62), 4, "viga_escura", 2)
            for x, y in ((-29, -55), (29, -53 + sel * 4)):   # corda que amarra a verga
                v2((x - 3, y - 4), (x + 3, y + 5), 1.6, "junco", 2)
                v2((x + 3, y - 4), (x - 3, y + 5), 1.6, "junco", 1)
            for k in range(6):                                # calço de pedra no pé das escoras
                s = -1 if k % 2 else 1
                x = s * int(r.integers(26, 40))
                yy, xx = np.mgrid[-7:1, -6:7]
                q = np.hypot(xx / r.uniform(3, 5.5), (yy + 2) / r.uniform(2, 3.6)) < 1
                M.grava(T, x, int(r.integers(1, 5)), xx, yy, q, "mina", 3 + (xx + yy < -4) * 1 - (yy > -2) * 1)
        self.monta(*[v - R.MARGEM for v in BOCA], f, 12)

    def sarilho(self, x, y):
        """dois cavaletes, tambor de corda e balde: o guincho de braço dos mineiros de Brasa"""
        def f(T):
            t = lambda a, b, l, c="madeira", n=2: P.trave(T, a, b, l, c, n)
            M.torno(T, (2, 4), [[25, 0], [25, 5], [20, 6]], "placa", "mina", 3)
            M.torno(T, (2, 4), [[18, 5.5], [0, 5.6]], "liso", "basalto", 0, reto=True)
            t((-26, 0), (-14, -46), 5, "casca"); t((-3, 5), (-15, -46), 5, "casca", 3)
            t((31, 0), (20, -45), 5, "casca", 1); t((8, 5), (19, -45), 5, "casca", 2)
            t((-24, -37), (30, -35), 9, "madeira", 2)
            for a in range(-9, 13, 3):
                t((a, -42), (a + 1, -31), 2.6, "junco", 1 + a % 2)
            t((30, -36), (38, -36), 3, "chapa", 3); t((38, -36), (38, -26), 3, "chapa", 2); t((38, -26), (43, -26), 3, "madeira", 3)
            t((3, -32), (3, -13), 1.6, "junco", 3)
            M.torno(T, (3, -4), [[5, 0], [6.5, 9], [5.4, 9.1], [0, 9.2]], "lamela", "madeira", 2)
        self.monta(x - R.MARGEM, y - R.MARGEM, f, 8)

    def telheiro(self, x, y):
        """abrigo aberto de tábua, como os galpões de Brasa: ferramenta, saco e lenha"""
        def f(T):
            t = lambda a, b, l, c="madeira", n=2: P.trave(T, a, b, l, c, n)
            M.muro(T, -40, 38, -46, -8, "tabua", "madeira_escura", 2, 0, 3, 0)
            M.sombra(T, caixa=[-40, -48, 38, -26], passos=2)
            for a, b, c in ((-30, -10, -26), (-22, -9, -21)):  # picareta e pá encostadas
                t((a, b), (c, -40), 2.4, "casca", 3)
            t((-34, -37), (-20, -41), 3, "chapa", 3)
            t((-23, -14), (-23, -6), 5, "chapa", 2)
            for a, b in ((8, -4), (20, -3), (13, -12)):
                M.torno(T, (a, b), [[7, 0], [8, 4], [6, 10], [2, 12], [3, 14]], "couro", "gravetos", 3)
            M.torno(T, (-6, -4), [[7, 0], [8.4, 8], [8, 15], [6.8, 19]], "lamela", "madeira", 3)
            M.torno(T, (-6, -4), [[6.6, 19], [0, 19.1]], "liso", "basalto", 2, reto=True)
            t((-41, -44), (-42, 0), 5, "casca"); t((39, -47), (40, 0), 5, "casca", 1); t((2, -47), (1, -30), 4, "casca", 1)
            M.cobertura(T, (0, -44), [[-50, -7], [-30, 7], [6, 27], [26, 13], [47, -4]], 25, "telha_madeira", 2, "madeira", {"mat": "tabua", "cor": "madeira", "base": 1}, 4)
            for a, b, w, h in ((-33, -61, 9, 5), (20, -70, 8, 6)):    # tábua que falta
                yy, xx = np.mgrid[0:h, 0:w]
                M.grava(T, a, b, xx, yy, xx + yy > 2, "madeira_escura", 0 + (yy > h - 2))
            t((24, -80), (39, -62), 5, "madeira", 3)
        self.monta(x - R.MARGEM, y - R.MARGEM, f, 5)

    def carrinho(self, x, y):
        """vagonete da mina com rocha moída no lugar do minério"""
        def f(T):
            M.pecapack(T, (0, 0), "rua_nerath", "vagonete")
            c = T[..., :3].astype(int)
            yy = np.mgrid[0:T.shape[0], 0:T.shape[1]][0]
            m = (T[..., 3] > 0) & (yy < M.OY - 38)
            T[m, :3] = np.array(M.RAMPAS["mina"])[np.clip(c.sum(-1) // 118, 0, 4)[m]]
        self.monta(x - R.MARGEM, y - R.MARGEM, f, 6)

    def tabuas(self, x, y):
        """escoras que sobraram, largadas no mato"""
        for a, b, c, g, l in ((0, 0, 52, .1, 7), (7, 8, 44, -.08, 6), (-9, 13, 30, .32, 6)):
            self.tora(x + a - R.MARGEM, y + b - R.MARGEM, c, g, l)

    def candeeiro(self, x, y):
        """aceso enquanto alguém usa a mina"""
        def f(T):
            P.trave(T, (0, -40), (0, 0), 4, "casca", 2)
            P.trave(T, (-1, -39), (11, -39), 3, "casca", 3)
            M.lanterna(T, (9, -37))
            v = M.NOITE[..., 3] > 0
            self.vidro = [(int(b) - M.OX + x, int(a) - M.OY + y) for a, b in np.argwhere(v)]
            T[v, :3] = np.where(self.selada, np.array(M.RAMPAS["chapa"][1]), T[v, :3])
        self.monta(x - R.MARGEM, y - R.MARGEM, f, 3)

    def pinta(self):
        R.CFG["capas"]["areia"]["tons"][self.bioma] = REJEITO
        CEU, camadas = super().pinta()
        return CEU, camadas

    def lajes(self, chao, rampa_, mato, limpa, capas):
        super().lajes(chao, rampa_, mato, limpa, capas)
        tr = [M.curva([[a, b, 0] for a, b in q], 1.)[:, :2] for q in (TRILHO, TRILHA)]
        pisado = [(*BOCA, 34), (548, 384, 14)] + [(*q, 13) for q in tr[0][::8]] + [(*tr[1][k], 15 - k * .05) for k in range(0, len(tr[1]), 8)]
        g = G.terra_gasta(self.gasto, self.bioma, 6, pisado)
        v = (g[..., 3] > 0) & (chao[..., 3] < 255)
        chao[v] = np.where((chao[v][:, 3:] > 0) & [True, True, True, False], g[v] * .72, g[v]).astype(np.uint8)     # onde há sombra, terra na sombra
        trilhos(chao, TRILHO, np.random.default_rng(3), .3)


    def barra(self):
        """o que barra o passo, px do chão: pedra a partir da altura das ruínas, o monte de rejeito alto e
        o pé (16 px de fundo) de cada coluna do que foi montado. Telha, braço e verga não barram"""
        m = (self.alt >= R.GRUPO) & ~((self.furo1 > 0) & (self.furo0 == 0))
        for _y, im, x0, y0, pe in self.vivas:
            cheio = im[..., 3] > 0
            chao = im.shape[0] - 1 - cheio[::-1].argmax(0)
            for x in np.nonzero((cheio.sum(0) >= 12) & (chao >= im.shape[0] - 9 - pe))[0]:
                m[max(0, y0 + chao[x] - 15):y0 + chao[x] + 1, x0 + x] = True
        m[BOCA[1] + 4:BOCA[1] + 32, BOCA[0] - 20:BOCA[0] + 20] = False          # diante da porta passa sempre
        return m[:TELA[1], :TELA[0]]


def _planta(r):
    m = R.MARGEM
    tr = M.curva([[a, b, 0] for a, b in TRILHA], 1.)[:, :2]
    p = [("encosta",), ("batido", BOCA[0] - m, BOCA[1] + 20 - m, 58, 30, 1.1)]
    p += [("batido", tr[k][0] - m, tr[k][1] - m, 24 - k * .06, 14 - k * .02, 1. - k / len(tr) * .78) for k in range(0, len(tr), 14)]
    p += [("batido", 352 - m, 372 - m, 74, 21, .9), ("batido", 538 - m, 380 - m, 48, 15, .8)]
    p += [("rejeito", 268, 384, 47, 25, 30), ("rejeito", 236, 398, 27, 15, 15)]
    p += [("sopé", [(300, 294, 26, 7, 16, 11), (366, 297, 12, 4, 6, 7), (250, 296, 16, 9, 9, 12), (514, 301, 22, 6, 15, 10), (566, 288, 10, 8, 9, 10), (262, 398, 30, 9, 26, 7),
                    (300, 392, 14, 7, 9, 5), (420, 146, 70, 6, 10, 9), (225, 236, 9, 18, 8, 9), (584, 246, 5, 14, 6, 7), (478, 340, 34, 16, 9, 4.5), (505, 420, 40, 22, 9, 4)])]
    p += [("boca",), ("sarilho", 360, 338), ("telheiro", 540, 376), ("carrinho", 314, 392), ("tabuas", 408, 420), ("candeeiro", 391, 314),
          ("peca", 246 - m, 306 - m, "fm", "bush_green2"), ("peca", 566 - m, 300 - m, "fm", "bush_green1"), ("peca", 330 - m, 303 - m, "fm", "bush_olive0")]
    return TELA[0] - 2 * m, TELA[1] - 2 * m, p


def pinta(selada=False, bioma="grass", semente=14):
    b = R.CFG["biomas"][bioma]
    antes = dict(b)
    pedra_ = ["4a4046", "655a5c", "80736f", "9a8d84", "b3a698", "c9beae"]        # pedra da mina de sempre, na escala de seis tons
    b.update(cor=pedra_, capa={"musgo": .22, "areia": .001})
    b_rocha = np.array([R.cor(c) for c in pedra_], np.uint8)
    M.RAMPAS["mina"] = [R.cor(c) for c in pedra_]
    M.RAMPAS["mina_funda"] = [R.cor(c) for c in ["2e282e", "40383d", "554b4d", "6c605f", "837571", "9a8d84"]]
    P.PONTOS["mina"] = _planta
    try:
        m = type("MinaX", (Mina,), {"selada": selada})("mina", bioma, semente)
        CEU, camadas = m.pinta()
    finally:
        b.clear(); b.update(antes)
    rocha.refaz(m, CEU, camadas, b_rocha, 4, (20, 46))
    rocha.refaz(m, CEU, camadas, P.rampa(REJEITO), 9, (6, 15), R.MONTE)
    corta = lambda im: im[CEU:CEU + TELA[1]]
    alto = np.zeros((TELA[1] + CEU, TELA[0], 4), np.uint8)
    for _base, im in camadas[1:]:
        v = im[..., 3] > 0
        alto[v] = im[v]
    return {"chao": corta(camadas[0][1]), "monte": corta(alto), "sobra": int((alto[:CEU, :, 3] > 0).sum()), "vidro": m.vidro,
            "camadas": [(int(b), corta(im)) for b, im in camadas[1:]], "barra": m.barra()}


def pedacos(camadas):
    """cada fileira em pedaços soltos: o que toca o chão ordena pela última linha dele; o resto, pela fileira"""
    for base, im in camadas:
        lab, _n = nd.label(nd.binary_dilation(im[..., 3] > 0, iterations=2))
        for i, s in enumerate(nd.find_objects(lab), 1):
            q = np.where((lab[s] == i)[..., None], im[s], 0)
            ys, xs = np.nonzero(q[..., 3])
            x, y, pe = int(s[1].start + xs.min()), int(s[0].start + ys.min()), int(s[0].start + ys.max()) + 1
            yield {"x": x, "y": y, "base": pe if pe > base - R.T else base + 1}, q[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def linha_pisada(solido, base):
    """por coluna: até onde a colisão atrás de `base` deixa o jogador chegar (y dos pés); base = livre"""
    topo = np.where(solido.any(0), solido.argmax(0), solido.shape[0])
    ate = np.where(np.arange(solido.shape[0])[:, None] < base, solido, False)
    fundo = np.where((topo < base) & ate.any(0), solido.shape[0] - ate[::-1].argmax(0), -999)
    fundo = nd.minimum_filter1d(nd.maximum_filter1d(fundo, 2 * CORPO[0] + 1), 2 * PE + 1)      # corpo e pé do jogador
    return np.where(fundo < 0, base, np.minimum(base, fundo + CORPO[1]))


def ordena():
    """Só a ordem, o desenho não muda: coluna de pedaço não passa à frente de onde o jogador pisa
    (soleira, saia do monte, pé de pedra). Corta o pedaço em faixas, igual nas duas versões."""
    meta = json.load(open(os.path.join(OUT, "mina.json")))
    solido = np.zeros(TELA[::-1], bool)
    for x, y, w, h in meta["solid"] + meta["rocks"]:
        solido[y:y + h, x:x + w] = True
    pasta = {n: os.path.join(OUT, "pecas_" + n) for n in ("aberta", "selada")}
    listas = {n: json.load(open(pasta[n] + ".json")) for n in pasta}
    novas = {n: [] for n in pasta}
    imgs = {n: [] for n in pasta}
    for i, p in enumerate(listas["aberta"]):
        im = {n: np.array(Image.open(os.path.join(pasta[n], listas[n][i]["file"])).convert("RGBA")) for n in pasta}
        cheio = np.any([v[..., 3] > 0 for v in im.values()], 0)
        linha = linha_pisada(solido, p["base"])[p["x"]:p["x"] + cheio.shape[1]]
        for base in sorted(set(linha.tolist())):
            m = cheio & (linha == base)
            if not m.any():
                continue
            ys, xs = np.nonzero(m)
            corte = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            for n in pasta:
                q = dict(listas[n][i], x=p["x"] + int(xs.min()), y=p["y"] + int(ys.min()), base=int(base), file="%03d.png" % len(novas[n]))
                q["lights"] = [l for l in q["lights"] if q["x"] <= int(l[1]) < p["x"] + int(xs.max()) + 1]
                novas[n].append(q)
                imgs[n].append(np.where(m[..., None], im[n], 0)[corte].astype(np.uint8))
    for n in pasta:
        for q, im in zip(novas[n], imgs[n]):
            Image.fromarray(im).save(os.path.join(pasta[n], q["file"]), optimize=True)
        for velho in set(os.listdir(pasta[n])) - {q["file"] + f for q in novas[n] for f in ("", ".import")}:
            os.remove(os.path.join(pasta[n], velho))
        json.dump(novas[n], open(pasta[n] + ".json", "w"))
        print(n, len(listas[n]), "->", len(novas[n]), "pedaços; luzes:", sum(len(q["lights"]) for q in novas[n]))


def exporta():
    from mina_site import collision_rects
    estado = {"aberta": pinta(), "selada": pinta(True)}
    lx, ly = np.mean(estado["aberta"]["vidro"], 0)
    for nome, e in estado.items():
        pasta = os.path.join(OUT, "pecas_" + nome)
        os.makedirs(pasta, exist_ok=True)
        lista = []
        for p, im in pedacos(e["camadas"]):
            p["file"] = "%03d.png" % len(lista)
            Image.fromarray(im).save(os.path.join(pasta, p["file"]), optimize=True)
            v = int(ly) - p["y"], int(lx) - p["x"]
            if 0 <= v[0] < im.shape[0] and 0 <= v[1] < im.shape[1] and im[v][3] == 255:
                vidro = len(lista)                             # o da frente ganha
            p["lights"] = []
            lista.append(p)
        lista[vidro]["lights"] = {"aberta": [["lamp", float(lx), float(ly)]]}.get(nome, [])     # só há fogo com a mina aberta
        for velho in set(os.listdir(pasta)) - {q["file"] + f for q in lista for f in ("", ".import")}:
            os.remove(os.path.join(pasta, velho))
        json.dump(lista, open(os.path.join(OUT, "pecas_%s.json" % nome), "w"))
        Image.fromarray(e["monte"]).save(os.path.join(OUT, "mina_%s.png" % nome), optimize=True)
        print(nome, len(lista), "pedaços; luzes:", sum(len(q["lights"]) for q in lista))
    e = estado["aberta"]
    Image.fromarray(e["chao"]).save(os.path.join(OUT, "mina_chao.png"), optimize=True)
    lab, n = nd.label(e["barra"], np.ones((3, 3)))
    area = np.bincount(lab.ravel())
    monte = lab == int(area[1:].argmax()) + 1
    soltas = [i for i in range(1, n + 1) if area[i] >= 40 and not monte[lab == i].any()]
    pes = []
    for i in soltas:                                          # o px da pedra mais perto do meio dela
        ys, xs = np.nonzero(lab == i)
        k = np.hypot(ys - ys.mean(), xs - xs.mean()).argmin()
        pes.append([int(xs[k]), int(ys[k])])
    arq = os.path.join(OUT, "mina.json")
    meta = json.load(open(arq))
    meta.update(size=list(TELA), base_y=302, solid=collision_rects(monte), rocks=collision_rects(np.isin(lab, soltas)), rock_feet=pes)
    json.dump(meta, open(arq, "w"), indent=1)
    ordena()
    print("colisão:", len(meta["solid"]), "faixas do morro,", len(pes), "peças soltas; igual fechada:", bool((estado["selada"]["barra"] == e["barra"]).all()))



if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2 or sys.argv[1] == "ordem":
        (ordena if sys.argv[1:] else exporta)()
        sys.exit()
    s = pinta("selada" in sys.argv)
    print("acima do recorte:", s["sobra"], "px")
    o = Image.new("RGBA", TELA, (112, 144, 92, 255))
    for k in ("chao", "monte"):
        o.alpha_composite(Image.fromarray(s[k]))
    o.save(sys.argv[1])
