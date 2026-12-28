#!/usr/bin/env python3
"""Interior da mina velha (missão sombras_mina): salas e túneis de contorno livre, da terra
da boca até o cristal da sala da pedra.

  1. planta    salas (elipses) e túneis (curvas), com a beira roída por ruído
  2. fundura   0..1 pela distância andando desde a boca: muda parede, chão e sinal do Fluxo
  3. paredes   face em blocos (rocha.py) onde o chão tem rocha ao norte; a rocha some no escuro
  4. chão      terra, pedra e cristal; poças, trilho quebrado, veios que brilham
  5. peças     escoras, lampiões, cristais, caixas: folha à parte, cada uma com a sua base (y-sort)

python3 mina_dentro.py grava images/interior/mina_* (arte, brilho, peças e mina_interior.json).
Os nomes em PONTOS são os "spot" que a missão usa.
"""
import json
import math
import os

import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree

import mina_fora as F
import pack_modelos as M
import pack_ruas
import pedra_fluxo as PF
import pontos as P
import rocha
import ruinas as R
import simbolos_fluxo as S

W, H, CEL = 3072, 1536, 32
LESTE = 2048          # daqui para leste o ruído é outro: mexer no fundo da mina não refaz as salas do oeste
PASSOS = 441      # caminhada (células de 8 px) em que a mina já é toda cristal
TELA = (900 / 1.6 / 2, 700 / 1.6 / 2)      # meia tela do jogador, em px do mapa
SEMENTE = 21
BOCA = (1040, 1536)
# sala: meio, meia largura, meia altura do chão
SALAS = {
    "entrada": (1040, 1316, 100, 66), "curva": (800, 862, 128, 70), "caixas": (620, 1356, 186, 84), "poco_oeste": (196, 1316, 128, 92),
    "galeria": (330, 262, 206, 92), "canto_no": (118, 470, 66, 62), "topo": (738, 196, 132, 66), "ponte": (1040, 520, 190, 92),
    "poco_leste": (1868, 356, 116, 104), "descida": (1826, 946, 122, 92), "fundo": (2600, 1160, 244, 176)}
# túnel: pontos, meia largura
TUNEIS = [
    ([(1040, 1560), (1038, 1450), (1044, 1330)], 46), ([(1040, 1300), (1076, 1160), (1030, 1020), (930, 930), (820, 868)], 40),
    ([(790, 880), (716, 990), (640, 1080), (668, 1200), (630, 1340)], 38), ([(600, 1370), (470, 1404), (340, 1340), (210, 1320)], 34),
    ([(790, 850), (668, 790), (560, 700), (598, 580), (560, 450), (600, 350)], 38), ([(600, 360), (500, 320), (350, 270)], 40),
    ([(600, 350), (650, 270), (738, 200)], 36), ([(300, 280), (190, 340), (124, 460)], 32),
    ([(580, 560), (700, 590), (850, 540), (1040, 520)], 38), ([(760, 200), (900, 220), (980, 330), (1010, 500)], 34),
    ([(1060, 520), (1240, 530), (1380, 440), (1540, 380), (1700, 390), (1868, 360)], 40), ([(1500, 390), (1470, 540), (1560, 680), (1700, 780), (1800, 930)], 38),
    ([(1870, 380), (1930, 520), (1880, 660), (1910, 800), (1840, 930)], 34), ([(1820, 960), (1846, 1070), (1950, 1190), (2100, 1232), (2240, 1186), (2400, 1160)], 34),
    ([(560, 700), (430, 690), (350, 740)], 32)]                                  # galeria que desabou
PONTOS = {"entrada": (1040, 1290), "curva": (806, 868), "caixas": (610, 1360), "poco_oeste": (170, 1322), "galeria": (300, 262), "canto_no": (112, 476),
          "topo": (742, 200), "ponte": (948, 530), "poco_leste": (1850, 366), "descida": (1830, 960), "corredor": (2090, 1232), "laje": (2127, 1211), "fundo": (2600, 1152)}
TRILHOS = [[(1040, 1530), (1036, 1400), (1062, 1250), (1066, 1150), (1020, 1026), (920, 934), (800, 884), (716, 996), (650, 1090), (672, 1200), (640, 1320), (520, 1372)],
           [(800, 884), (680, 806), (572, 700), (596, 600), (720, 594), (850, 552), (984, 530)], [(1128, 530), (1240, 536), (1384, 448), (1540, 388), (1470, 540), (1556, 676), (1694, 776), (1790, 900)],
           [(1838, 1040), (1880, 1122), (1964, 1194), (2096, 1230), (2226, 1190)]]
ABISMO = [(1052, 380), (1044, 450), (1062, 520), (1040, 600), (1064, 680)]     # fenda que a ponte atravessa

PAREDE = [["2a2026", "42302f", "5a4239", "735746", "8c6f58", "a68a6e"], ["2a262d", "3f3a41", "575054", "716867", "8b8079", "a69a8d"], ["171a2a", "26304a", "384563", "4f6180", "6d839c", "97aebd"]]
CHAO = [["4a3631", "5a433a", "6b5143", "7a5f4c"], ["37333a", "453f45", "534c50", "61595a"], ["1c2134", "262d44", "313a54", "3e4a66"]]
FLUXO = [tuple(int(v) for v in c) for c in PF.FLUXO]
AGUA = [(20, 28, 42), (28, 42, 58), (42, 64, 80), (86, 120, 134)]
ESCURO = (11, 9, 14)
M.RAMPAS["fluxo"] = [(30, 52, 92), (44, 84, 132), (70, 128, 172), (118, 178, 206), (190, 230, 238)]
M.RAMPAS["lousa"] = [R.cor(c) for c in PAREDE[2]]
M.RAMPAS["rocha_mina"] = [R.cor(c) for c in PAREDE[1]]


def mistura(rampas, nivel, fundura):
    """cor pelo degrau e pela fundura (0 terra, 1 pedra, 2 cristal), em passos para não virar degradê"""
    t = np.array([[R.cor(c) for c in q] for q in rampas], float)
    f = np.clip(np.round(fundura * 4) / 4, 0, 2)
    a = np.minimum(f.astype(int), 1)
    k = (f - a)[..., None]
    n = np.clip(nivel, 0, t.shape[1] - 1)
    return t[a, n] * (1 - k) + t[a + 1, n] * k


class Interior:
    def __init__(self):
        self.r, self.leste = np.random.default_rng(SEMENTE), np.random.default_rng(SEMENTE + 1)
        self.yy, self.xx = np.mgrid[0:H, 0:W]
        self.pecas, self.luzes, self.barra = [], [], np.zeros((H, W), bool)
        self.planta()
        self.paredes()
        self.chao()
        self.sala_da_pedra()
        self.mobilia()

    def ruido(self, k):
        return self.macio(H, k) - .5

    def macio(self, h, k):
        """ruído suave 0..1 da largura do mapa: o do oeste e o do leste, emendados sem costura"""
        a, b = R.macio(self.r, (h, LESTE), k), R.macio(self.leste, (h, W - LESTE + 64), k)
        e = np.linspace(0, 1, 64)
        a[:, -64:] = a[:, -64:] * (1 - e) + b[:, :64] * e
        return np.hstack([a, b[:, 64:]])

    def ruido_fio(self, i):
        """liga e desliga aos trechos, ao longo de uma racha"""
        return .5 + .5 * math.sin(i * .37 + math.sin(i * .11) * 3)

    def linha(self, pts):
        """distância até uma curva, no mapa todo, e quanto dela já passou (0..1)"""
        p = M.curva([[a, b, 0] for a, b in pts], 2.)[:, :2]
        d, i = cKDTree(p).query(np.c_[self.xx[::4, ::4].ravel(), self.yy[::4, ::4].ravel()])
        amplia = lambda q: nd.zoom(q.reshape(H // 4, W // 4), 4, order=1)
        return amplia(d), amplia(i / len(p))

    # ─── planta ──────────────────────────────────────────────────────────────
    def planta(self):
        d = np.full((H, W), 1e9)
        for x, y, a, b in SALAS.values():
            d = np.minimum(d, (np.hypot((self.xx - x) / a, (self.yy - y) / b) - 1) * min(a, b))
        for pts, larg in TUNEIS:
            d = np.minimum(d, self.linha(pts)[0] - larg)
        roe = self.ruido(46) * 34 + self.ruido(17) * 17 + self.ruido(6) * 6
        limpa = np.clip((np.abs(self.xx - BOCA[0]) + np.maximum(0, 1470 - self.yy)) / 90, .15, 1)     # a boca não fecha
        chao = d + roe * limpa < 0
        chao[:, :24] = chao[:, -24:] = chao[:76] = False
        chao[H - 26:] &= np.abs(self.xx[H - 26:] - BOCA[0]) < 46
        lab, _n = nd.label(chao)
        chao = lab == lab[1400, 1040]
        ilha, _n = nd.label(~chao)
        chao |= np.bincount(ilha.ravel())[ilha] < 5200                       # ilha de rocha pequena demais para ter parede
        # fenda da ponte: não se pisa, a não ser no tablado
        df, pos = self.linha(ABISMO)
        larg = 27 + 9 * np.sin(pos * 9) + self.ruido(9) * 16
        self.abismo = (df < larg * np.clip(np.minimum(pos, 1 - pos) * 7, 0, 1)) & chao
        self.pisa = chao
        # quanto se anda desde a boca
        g = chao[::8, ::8]
        dist = np.full(g.shape, np.inf)
        fila = [(188, 130)]
        dist[188, 130] = 0
        while fila:
            nova = []
            for y, x in fila:
                for dy, dx, c in ((0, 1, 1), (1, 0, 1), (0, -1, 1), (-1, 0, 1), (1, 1, 1.41), (1, -1, 1.41), (-1, 1, 1.41), (-1, -1, 1.41)):
                    v, u = y + dy, x + dx
                    if 0 <= v < g.shape[0] and 0 <= u < g.shape[1] and g[v, u] and dist[y, x] + c < dist[v, u]:
                        dist[v, u] = dist[y, x] + c
                        nova.append((v, u))
            fila = nova
        i = nd.distance_transform_edt(~np.isfinite(dist), return_distances=False, return_indices=True)
        dist = dist[i[0], i[1]]
        self.passos = dist
        self.longe = nd.gaussian_filter(nd.zoom(np.minimum(1, dist / PASSOS), 8, order=1), 14)
        self.fundo = np.clip(np.interp(self.longe, [0, .16, .34, .62, .80, 1], [0, .1, .9, 1.05, 1.8, 2]) + self.ruido(30) * .45 + self.ruido(9) * .2, 0, 2)

    # ─── paredes ─────────────────────────────────────────────────────────────
    def paredes(self):
        r = self.r
        alto = (54 + (self.macio(1, 60)[0] - .5) * 26 + (self.macio(1, 14)[0] - .5) * 12)
        falta = np.full((H, W), 999)                                     # px até o chão, para baixo
        v = np.full(W, 999)
        for y in range(H - 1, -1, -1):
            v = np.where(self.pisa[y], 0, v + 1)
            falta[y] = v
        self.face = ~self.pisa & (falta <= alto[None])
        self.face = nd.binary_opening(self.face, iterations=2)
        aberto = self.pisa | self.face
        d = nd.distance_transform_edt(~aberto)
        idx = [(i, 0, 0) for i in range(6)]
        tom = np.zeros((H, W), int)
        img = np.zeros((H, W, 3)) + ESCURO
        # a rocha de cima: beira clara de pedra solta que some no escuro
        beira = (d > 0) & (d < 74)
        some = np.clip((d - 14 + self.ruido(12) * 26) / 17, 0, 3).astype(int)
        t = rocha.blocos(beira, idx, 31, (22, 50), -some - 1, 0)
        q = nd.binary_dilation(self.face, iterations=1)
        tom[beira] = t[..., 0][beira]
        cor = mistura(PAREDE, tom, self.fundo)
        apaga = np.clip((d - 8 + self.ruido(8) * 14) / 40, 0, 1)
        apaga = np.round(apaga * 5) / 5
        img[beira] = (cor * (1 - apaga[..., None]) + np.array(ESCURO) * apaga[..., None])[beira]
        t = rocha.blocos(self.face, idx, 32, (20, 46), np.full((H, W), -1) + (falta > alto[None] * .7), 1)
        cor = mistura(PAREDE, t[..., 0], self.fundo)
        sombra = np.where(falta < 5, .74, 1.)                              # pé da parede
        img[self.face] = (cor * sombra[..., None])[self.face]
        self.img, self.falta, self.alto = img, falta, alto

    # ─── chão ────────────────────────────────────────────────────────────────
    def chao(self):
        r, p = self.r, self.pisa
        f = self.fundo
        nivel = np.clip(np.round(1.5 + self.ruido(34) * 2 + self.ruido(8) * .9), 0, 3).astype(int)
        # pedra: placas naturais, cada uma num tom; cristal: lascas
        fa, fb = M.facetas(self.xx + self.ruido(20) * 26, self.yy + self.ruido(20) * 26, 30, 4, 1.3)
        s = (np.sin(fa * 78.2) * 43758.5) % 1
        placa = f > .55
        nivel = np.where(placa, np.clip(nivel + (s > .7) * 1 - (s < .25) * 1, 0, 3), nivel)
        nivel = np.where(placa & (fb < 1.4) & (self.ruido(14) > -.05), np.maximum(nivel - 1, 0), nivel)
        cor = mistura(CHAO, nivel, f)
        self.img[p] = cor[p]
        # sombra das paredes
        d = nd.distance_transform_edt(p)
        cima = np.zeros((H, W), bool)
        for k in range(1, 9):
            cima |= np.roll(~p, k, 0)
        self.img[p & cima] *= .66
        self.img[p & (d < 3)] *= .8
        self.vivo = np.zeros((H, W, 4), np.uint8)                         # o que brilha sozinho no escuro: antes e depois do toque
        self.vivo_t = np.zeros((H, W, 4), np.uint8)
        self.d = d
        self.cascalho(2600)
        self.pocas()
        for t in TRILHOS:
            q = np.dstack([self.img, np.where(p, 255, 0)]).astype(np.uint8)
            F.trilhos(q, t, np.random.default_rng(len(t)), .34, 9, p & ~self.abismo)
            self.img = q[..., :3].astype(float)
        self.fenda()
        self.veios()

    def cascalho(self, n):
        """pedrinha solta, mais perto da parede"""
        r = self.r
        ys, xs = np.nonzero(self.pisa & (self.d > 3))
        for k in r.integers(0, len(ys), n):
            y, x = ys[k], xs[k]
            if r.random() > math.exp(-self.d[y, x] / 17) + .07:
                continue
            a, b = r.uniform(1.2, 4.6), r.uniform(1., 3.2)
            v, u = np.mgrid[-4:5, -6:7]
            m = np.hypot(u / a, v / b) < 1
            t = np.where(u + v * 1.4 < -1, 4, np.where(v > b * .4, 2, 3))
            c = mistura(PAREDE, t, np.full(m.shape, self.fundo[y, x]))
            q = np.s_[y - 4:y + 5, x - 6:x + 7]
            if self.img[q].shape == c.shape:
                s = np.roll(m, 1, 0) & ~m
                self.img[q][s] *= .72
                self.img[q][m] = c[m]

    def pocas(self):
        """água parada nos baixos: beira molhada, reflexo quebrado em cima"""
        n = self.ruido(26) + self.ruido(7) * .22
        molha = np.zeros((H, W))
        for x, y, a, b, k in ((170, 1360, 120, 60, .62), (560, 1408, 60, 26, .3), (1900, 420, 90, 50, .5), (420, 300, 60, 34, .3), (1060, 1210, 40, 30, .22), (640, 470, 40, 50, .2), (1560, 640, 60, 40, .3), (880, 226, 40, 24, .2), (1760, 1000, 44, 26, .22)):
            molha = np.maximum(molha, np.clip(1 - np.hypot((self.xx - x) / a, (self.yy - y) / b), 0, 1) * k * 2)
        v = n + molha
        agua = (v > .52) & (self.d > 7) & self.pisa
        poca, _n = nd.label(agua)
        agua &= np.bincount(poca.ravel())[poca] > 420                        # pingo solto não é poça
        self.lamina(agua)

    def lamina(self, agua):
        fora = nd.distance_transform_edt(~agua)
        dentro = nd.distance_transform_edt(agua)
        beira = self.pisa & ~agua & (fora < 6 + self.ruido(6) * 5)
        self.img[beira] *= .8
        cima = agua & ~np.roll(agua, 2, 0)
        n = self.ruido(18) + (self.ruido(5)) * .3
        k = np.select([dentro < 2.5, n > .22], [1, 1], 0)
        self.img[agua] = np.array(AGUA)[k[agua]]
        self.img[cima] *= .7
        onda = agua & (dentro > 4) & (np.sin((self.yy + self.ruido(24) * 40) * .9) > .93) & (self.ruido(12) > .12)
        self.img[nd.binary_opening(onda, np.ones((1, 6)))] = AGUA[2]
        self.agua = getattr(self, "agua", False) | agua

    def fenda(self):
        """o abismo da ponte: parede que cai no escuro"""
        a = self.abismo
        cai = np.zeros((H, W))
        v = np.zeros(W)
        for y in range(H):
            v = np.where(a[y], v + 1, 0)
            cai[y] = v
        idx = [(i, 0, 0) for i in range(6)]
        t = rocha.blocos(a, idx, 33, (14, 30), np.full((H, W), -1), 1)[..., 0]
        c = mistura(PAREDE, t, self.fundo)
        k = np.round(np.clip((cai + self.ruido(6) * 10) / 34, 0, 1) * 5) / 5
        self.img[a] = (c * (1 - k[..., None]) + np.array((8, 9, 18)) * k[..., None])[a]
        labio = self.pisa & ~a & np.roll(a, -1, 0)
        self.img[labio] = mistura(PAREDE, np.full((H, W), 4), self.fundo)[labio]

    def veios(self):
        """o sinal do Fluxo: fio azul que aparece no meio da mina e engrossa até a sala da pedra"""
        r = self.r
        x0, y0 = PONTOS["fundo"]
        for k in range(120):
            y, x = int(r.integers(80, H - 30)), int(r.integers(40, W - 40))
            f = self.longe[y, x]
            if not (self.pisa[y, x] or self.face[y, x]) or r.random() > np.clip((f - .42) * 2.1, 0, 1) or np.hypot(x - x0, (y - y0) * 1.3) < 210:
                continue
            a, comp = r.uniform(0, 2 * np.pi), int(r.uniform(16, 40) + 60 * f)
            px, py = float(x), float(y)
            for i in range(comp):
                a += r.normal(0, .3)
                px, py = px + math.cos(a), py + math.sin(a) * .75
                u, v = int(px), int(py)
                if not (0 < u < W - 2 and 0 < v < H - 2 and (self.pisa[v, u] or self.face[v, u])) or self.agua[v, u] or self.abismo[v, u]:
                    break
                forte = math.sin(i / comp * math.pi) * (f + .1)                     # racha escura; no meio dela, a luz fraca
                self.img[v, u] *= .55
                if forte > .5 and r.random() < .82:
                    self.brilha(v, u, int(forte > .82))

    def brilha(self, y, x, k, tocado=False):
        """ponto que brilha sozinho no escuro; tocado = só depois que o jogador encosta na pedra"""
        if not tocado:
            self.img[y, x] = np.array(FLUXO[0]) * .8 + np.array(FLUXO[k]) * .2
            self.vivo[y, x] = (*FLUXO[k], (90, 120, 150, 180)[k])
        self.vivo_t[y, x] = (*FLUXO[min(3, k + 1)], (120, 150, 190, 220)[k])

    # ─── a sala da pedra ─────────────────────────────────────────────────────
    def sala_da_pedra(self):
        """terreiro de lajes velho como a pedra: gastas, desencontradas, metade sumida debaixo de terra
        e água. A pedra do meio é uma peça à parte (monolito)"""
        r, (x0, y0) = self.r, PONTOS["fundo"]
        dx, dy = self.xx - x0, (self.yy - y0) / .72
        d, a = np.hypot(dx, dy), np.degrees(np.arctan2(dy, dx)) % 360
        torto = self.ruido(30) * 26 + self.ruido(8) * 8
        # água parada em volta, que entra pelo sul entre as lajes
        passa = np.minimum(np.abs((a - 180 + 180) % 360 - 180), 90) * np.radians(1) * d       # chega-se pelo oeste
        agua = (d + torto * .8 > 126) & (d + torto < 196) & self.pisa & (self.d > 5) & (passa > 34 + torto * .5)
        self.lamina(agua)
        # lajes: pedra das ruínas, cada uma com forma, altura e tom; miúdas perto da pedra
        n, c = 420, []
        for q in np.c_[r.uniform(-150, 150, n), r.uniform(-150, 150, n)]:
            if np.hypot(*q) < 148 and all(np.hypot(*(q - p)) > 21 + 9 * min(1, np.hypot(*q) / 90) + r.uniform(-4, 4) for p in c):
                c.append(q)
        c = np.array(c)
        mexe = lambda: self.ruido(15) * 7 + self.ruido(4) * 1.8
        k = np.c_[(dx + mexe()).ravel(), (dy + mexe()).ravel()]
        perto = (d < 172).ravel()
        dist, qual = np.full((H * W, 2), 99.), np.zeros((H * W, 2), int)
        dist[perto], qual[perto] = cKDTree(c).query(k[perto], k=2)
        laje, vao = qual[:, 0].reshape(H, W), (dist[:, 1] - dist[:, 0]).reshape(H, W)
        longe = np.hypot(*c.T)
        existe = r.random(len(c)) > np.clip((longe - 62) / 120, .04, .75)
        funda = r.random(len(c)) < .3                                       # laje que afundou: terra e água por cima
        folga = r.uniform(1.6, 5.2, len(c))
        g = r.uniform(0, 2 * np.pi, len(c))                                   # para que lado cada laje pendeu
        gasta = self.ruido(13) * .7 + self.ruido(5) * .5
        u = (dx - c[laje, 0]) * np.sin(g[laje]) - (dy - c[laje, 1]) * np.cos(g[laje])
        parte = (r.random(len(c)) < .45)[laje] & (u + self.ruido(5) * 5 > r.uniform(1, 9, len(c))[laje])       # o canto que quebrou e sumiu
        m = (d < 168) & existe[laje] & (vao > folga[laje] + gasta * 1.4) & ~parte & self.pisa
        inteira = np.zeros_like(m)
        for i in np.unique(laje[m]):                                          # laje é maciça: sem buraco nem gancho fino
            q = nd.binary_fill_holes(nd.binary_opening(m & (laje == i), np.hypot(*np.mgrid[-2:3, -2:3]) < 2.5))
            inteira |= q & (q.sum() > 90)
        m = inteira
        rampa = np.array(M.RAMPAS["pedra_antiga"], float) * .22 + np.array([R.cor(q) for q in PAREDE[2]], float) * .70
        pende = ((dx - c[laje, 0]) * np.cos(g[laje]) + (dy - c[laje, 1]) * np.sin(g[laje])) / 15
        tom = 2 + (r.random(len(c)) > .55)[laje] - funda[laje] * 1 + (pende > .45) * 1 - (pende < -.6) * 1 - (self.ruido(3) < -.36) * 1
        fa, fb = M.facetas(self.xx + self.ruido(7) * 8, self.yy * 1.3, 19, 11)         # rachadura em parte das lajes
        tom = np.where((fb < .8) & (r.random(len(c)) < .45)[laje], 0, tom)
        # quanto dela aparece: some na terra da beira para fora, em degraus roídos, e a maior parte está coberta
        beira = nd.distance_transform_edt(m)
        cobre = self.ruido(24) * 1.5 + self.ruido(8) * .5 + funda[laje] * .35 + r.uniform(-.25, .25, len(c))[laje]
        terra = beira - 2 + self.ruido(6) * 8 - np.clip(cobre + .02, 0, 1) * 34
        ve = np.select([terra > 3.2, terra > 0], [.84, .42], 0.) * m * np.where(self.agua, .45, 1)     # debaixo da água só se adivinha
        self.laje_vista = ve > 0
        self.img += (rampa[np.clip(tom, 0, 5)] - self.img) * ve[..., None]
        self.lajes = m
        # entalhes no chão: três ou quatro ainda se adivinham
        base = np.dstack([self.img, np.full((H, W), 255.)]).astype(np.uint8)
        antes = M.OX, M.OY
        M.OX, M.OY = 0, 0
        ordem = [i for i in np.argsort(np.abs(longe - 72)) if existe[i] and ve[int(y0 + c[i, 1] * .72), int(x0 + c[i, 0])] > .55]
        for i, nome in zip(ordem[:4], ("volta", "no", "fonte", "eco", "corrente")):
            PF.entalha(base, r, nome, int(x0 + c[i, 0]), int(y0 + c[i, 1] * .72), 1.3, r.uniform(.2, .4), r.uniform(-.5, .5))
        M.OX, M.OY = antes
        talho = (base[..., :3] != np.clip(self.img, 0, 255).astype(np.uint8)).any(-1)
        escuro = base[..., :3] @ (.3, .59, .11) < 60
        self.img[talho] *= np.where(escuro, .55, 1.22)[talho][:, None]
        # a luz mora no vão entre as lajes perto da pedra, e só depois do toque se espalha
        frincha = (d < 96) & ~m & (vao < 3.4) & self.pisa & (d > 20) & (self.ruido(12) > d / 130 - .32)
        for y, x in np.argwhere(frincha):
            f = 1 - d[y, x] / 96
            self.brilha(y, x, 0 if f < .5 else 1, d[y, x] > 38 or r.random() < .5)
        for q in (24, 131, 176, 238, 292, 338):                                 # rachas que correm para as paredes
            q, px, py = math.radians(q), x0 + math.cos(math.radians(q)) * 130, y0 + math.sin(math.radians(q)) * 94
            for i in range(100):
                q += r.normal(0, .2)
                px, py = px + math.cos(q), py + math.sin(q) * .75
                u, v = int(px), int(py)
                if not (self.pisa[v, u] or self.face[v, u]):
                    break
                if not self.agua[v, u] and not m[v, u]:
                    self.img[v, u] *= .55
                    if r.random() < .7:
                        self.brilha(v, u, 0, i % 60 > 24)
        self.luzes.append([x0, y0 - 40, "fluxo", 250, 1.15])

    # ─── peças ───────────────────────────────────────────────────────────────
    def poe(self, x, y, desenha, solido=None, luz=None):
        """desenha(T) com a base em (0, 0); solido = (largura, fundo) que barra o passo"""
        self.toque = None                                                   # luz depois do toque, quando muda
        T = M.tela(420, 210, 300)
        desenha(T)
        ys, xs = np.nonzero(T[..., 3])
        c = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        self.pecas.append({"im": T[c].copy(), "luz": M.NOITE[c].copy(), "toque": None if self.toque is None else self.toque[c].copy(), "x": int(x), "y": int(y), "ox": int(xs.min()) - 210, "oy": int(ys.min()) - 300})
        if solido:
            a, b = solido
            self.barra |= (np.abs(self.xx - x) < a / 2) & (self.yy > y - b) & (self.yy <= y)
        pe = (T[M.OY - 7:M.OY + 6, :, 3] > 0).any(0)                             # sombra no chão, para a direita
        for X in np.nonzero(pe)[0]:
            for k in range(5):
                u, v = int(x + X - M.OX + k), int(y) + 1
                if 0 <= u < W and v + 3 < H and self.pisa[v, u]:
                    self.img[v:v + 3 - k // 2, u] *= .86
        if luz:
            self.luzes.append([int(x + luz[0]), int(y + luz[1]), *luz[2:]])

    def escora(self, x, y, larg, alto=74, torta=0, cor="casca"):
        """quadro de viga: dois pés e a verga por cima de quem passa"""
        r = self.r
        a, b = -larg // 2, larg // 2

        def f(T):
            t = lambda p, q, l, c, n: P.trave(T, p, q, l, c, n)
            t((a + r.uniform(-1, 4), -alto + 3), (a - 2, 1), 9, cor, 2)
            t((b - r.uniform(-1, 4), -alto + 3 + torta), (b + 2, 2), 9, cor, 1)
            t((a - 11, -alto), (b + 11, -alto + torta), 10, cor, 2)
            t((a, -alto + 24), (a + 17, -alto + 5), 4, "viga_escura", 2)
            t((b, -alto + 24 + torta), (b - 17, -alto + 5 + torta), 4, "viga_escura", 1)
            for q, w in ((a, 0), (b, torta)):
                t((q - 4, -alto - 5 + w), (q + 4, -alto + 6 + w), 1.6, "couro", 2); t((q + 4, -alto - 5 + w), (q - 4, -alto + 6 + w), 1.6, "couro", 1)
        self.poe(x, y, f)
        for q in (a, b):
            self.barra |= (np.abs(self.xx - x - q) < 7) & (self.yy > y - 9) & (self.yy <= y + 1)

    def lampiao(self, x, y, aceso=True, raio=118):
        """lampião de vila num gancho cravado na parede ou num mourão"""
        def f(T):
            P.trave(T, (0, -46), (1, 0), 5, "casca", 2)
            P.trave(T, (-1, -45), (13, -44), 3, "casca", 3)
            M.lanterna(T, (11, -42))
            v = M.NOITE[..., 3] > 0
            if not aceso:
                T[v, :3] = M.RAMPAS["chapa"][1]
                M.NOITE[v] = 0
        self.poe(x, y, f, (10, 6), (11, -34, "fogo", raio, .8) if aceso else None)

    def cristais(self, x, y, n, luz=0, k=1.):
        """cristal do Fluxo rompendo a rocha: cada lasca com sua altura e largura, tombada para a pedra"""
        r = self.r
        rumo = np.clip((PONTOS["fundo"][0] - x) / 260, -1, 1)

        def f(T):
            lascas = [(int((i - n / 2) * 8 * k + r.integers(-3, 4)), int(r.integers(-8, 3)), r.uniform(7, 12) * k, r.uniform(16, 46) * k) for i in range(n + 2)]
            for a, b, w, h in sorted(lascas, key=lambda q: (q[1], -q[3])):
                prisma(T, a, b, w, h, h * (rumo * .22 + r.uniform(-.14, .14)))
            for a in (-6. * n, 5.4 * n, r.uniform(-4, 4))[:2 + (n > 2)]:
                rochedo(T, r, int(a), int(r.integers(2, 7)), r.uniform(9, 17), "lousa")
        self.poe(x, y, f, (10 * n + 12, 10), (0, -16, "fluxo", luz, .55) if luz else None)

    def pedras(self, x, y, lista, cor="rocha_mina", solido=None):
        self.poe(x, y, lambda T: [rochedo(T, self.r, a, b, 17 + k * 6, cor) for a, b, k in lista], solido)

    def caixote(self, T, x, y, w=20, h=16):
        """caixa de carga, com a marca raspada"""
        yy, xx = np.mgrid[-h - 7:1, 0:w]
        n = np.where(yy < -h, 4 - (yy == -h - 7), 2 + (np.floor(yy / 5).astype(int) % 2 == 0) * 1 - (xx > w - 3) * 1)
        n = np.where((xx < 2) | ((yy >= -h) & (np.abs(xx - w / 2 - (yy + h / 2) * 1.) < 1.6)), n + 1, n)
        M.grava(T, x - w // 2, y, xx, yy, np.ones(xx.shape, bool), "madeira", np.clip(n - 1, 0, 4))

    def saco(self, T, x, y, k=1.):
        M.torno(T, (x, y), [[8 * k, 0], [9 * k, 4], [6 * k, 10 * k], [2.4, 13 * k], [3.4, 15 * k]], "couro", "gravetos", 2)

    def barril(self, T, x, y):
        M.torno(T, (x, y), [[7, 0], [8.4, 7], [8.4, 13], [7, 20]], "lamela", "madeira", 2)
        M.torno(T, (x, y), [[8, 4], [8.8, 5.2], [8.2, 6.4]], "metal", "chapa", 2, reto=True, frente=True)
        M.torno(T, (x, y), [[6.8, 20], [0, 20.1]], "liso", "madeira", 1, reto=True)

    def mobilia(self):
        r = self.r
        # boca e vestíbulo: escoras inteiras, ferramenta de quem trabalhou aqui
        self.escora(1040, 1470, 96, 78); self.escora(1070, 1190, 84, 74, 3); self.escora(1000, 1010, 92, 74, -4)
        self.lampiao(1112, 1296, False)
        self.poe(960, 1300, lambda T: (self.barril(T, -6, 0), P.trave(T, (10, 0), (18, -36), 3, "casca", 3), P.trave(T, (10, -35), (25, -33), 3, "chapa", 3), P.trave(T, (18, 2), (14, -30), 3, "casca", 2), M.torno(T, (19, 4), [[4, 0], [5, 2], [3, 6]], "metal", "chapa", 2)), (34, 9))
        self.poe(1096, 1378, lambda T: (P.trave(T, (-20, -3), (22, 1), 7, "casca", 2), P.trave(T, (-14, 4), (20, -5), 6, "casca", 1)), (44, 9))
        # curva: entroncamento, vagonete parado, lampião de quem ainda usa a passagem
        self.poe(872, 846, lambda T: ferramenta(T, "vagonete"), (46, 18))
        self.lampiao(774, 820)
        self.escora(690, 812, 84, 74, 4); self.pedras(850, 929, [[0, 0, 1], [17, 3, 3]], solido=(38, 10))
        # caixas: o depósito do contrabando
        def pilha(T):
            for a, b in ((-34, -8), (-12, -10), (-24, 4), (0, 3)):
                self.caixote(T, a, b)
            self.caixote(T, -22, -18, 20, 15)
            self.saco(T, 22, 2); self.saco(T, 35, -3, .9); self.saco(T, 29, 8, 1.1)
        self.poe(520, 1326, pilha, (86, 16)); self.poe(716, 1330, lambda T: (self.caixote(T, -8, 0), self.barril(T, 14, 1), self.saco(T, 30, 4)), (56, 12))
        self.poe(536, 1408, lambda T: (self.saco(T, -8, 0), self.saco(T, 8, 3, .85)), (30, 9)); self.lampiao(664, 1312)
        self.poe(700, 1404, lambda T: [P.trave(T, (a, b), (c, d), 5, "casca", n) for a, b, c, d, n in ((-16, 0, 14, -5, 2), (-10, 4, 20, 2, 1))], None)
        # poço do oeste: água, estalagmites na beira e um lampião esquecido aceso
        for x, y, n in ((92, 1300, 3), (250, 1376, 2), (286, 1300, 1)):
            self.agulhas(x, y, n)
        self.lampiao(150, 1258)
        self.pedras(216, 1262, [[0, 0, 0], [20, 4, 2], [-18, 5, 3]], solido=(56, 11))
        # galeria: estalagmites e o chão alto dos goblins
        for x, y, q in ((196, 226, 3), (430, 214, 2), (438, 322, 3), (236, 318, 2), (376, 196, 1)):
            self.agulhas(x, y, q)
        self.poe(330, 214, lambda T: (self.saco(T, -14, 0, .9), self.barril(T, 6, -2)), (36, 9)); self.lampiao(276, 210)
        # canto do mineiro: cama de pano, picareta, o lugar onde ele ficou
        self.poe(84, 446, lambda T: (M.muro(T, -20, 20, -9, 2, "liso", "couro_escuro", 3, 0, 2, 1), M.muro(T, -20, -10, -11, -2, "liso", "osso", 3, 0, 3, 1)), (42, 9))
        self.poe(146, 444, lambda T: (P.trave(T, (-2, 0), (5, -34), 3, "casca", 3), P.trave(T, (-3, -33), (12, -31), 3, "chapa", 3)), None); self.lampiao(134, 520, False)
        # topo: tábua de giz e escora que cede
        self.escora(824, 214, 76, 72, 9); self.agulhas(664, 172, 2); self.pedras(794, 170, [[0, 0, 2], [15, 4, 1]], solido=(34, 9))
        # ponte: tablado sobre a fenda
        self.tablado()
        self.escora(1250, 566, 90, 74, -6); self.lampiao(906, 474, False); self.pedras(1190, 470, [[0, 0, 0], [18, 3, 2]], solido=(38, 10))
        # galeria que desabou
        self.pedras(362, 742, [[-24, -20, 0], [0, -26, 1], [22, -18, 2], [-32, -4, 3], [-10, -6, 2], [14, -4, 0], [34, 0, 1], [-20, 8, 1], [4, 9, 3], [24, 10, 2]], solido=(84, 34))
        self.escora(436, 728, 78, 66, 16)
        # poço do leste: o sarilho e a ferramenta podre
        self.poe(1928, 330, lambda T: (P.trave(T, (-16, 0), (-11, -34), 4, "casca", 2), P.trave(T, (16, 0), (11, -34), 4, "casca", 1), P.trave(T, (-17, -31), (17, -30), 7, "madeira", 2), P.trave(T, (0, -28), (1, -10), 1.6, "couro", 2),
                                          M.torno(T, (1, -2), [[5, 0], [6.4, 8], [0, 8.1]], "lamela", "madeira", 2)), (38, 10))
        self.poe(1796, 316, lambda T: ferramenta(T, "picaretas"), (44, 10)); self.cristais(1950, 440, 2, 60)
        # descida: últimas escoras, sacos do pó, o cristal começa
        self.escora(1716, 806, 92, 76, 5); self.escora(1840, 1066, 86, 74, -7)
        self.poe(1900, 928, lambda T: (self.saco(T, -14, 0), self.saco(T, 2, -3, 1.1), self.saco(T, 16, 2, .9), self.saco(T, 0, 7)), (46, 12)); self.lampiao(1764, 900, False)
        self.cristais(1734, 982, 3, 84); self.cristais(1556, 636, 2, 56); self.cristais(1902, 1010, 2, 60); self.cristais(1986, 1184, 2, 66, .8); self.cristais(2254, 1160, 3, 74)
        # em volta da pedra: tudo cresce virado para ela
        x0, y0 = PONTOS["fundo"]
        for g, raio, n in ((344, 226, 3), (222, 214, 4), (250, 196, 3), (276, 198, 4), (302, 206, 4), (326, 220, 3), (12, 224, 3), (142, 222, 2), (112, 212, 2), (62, 214, 3), (40, 222, 2)):
            x, y = x0 + math.cos(math.radians(g)) * raio, y0 + math.sin(math.radians(g)) * raio * .72 + 6
            if 0 < int(y) < H and self.pisa[int(y), int(x)]:
                self.cristais(x, y, n, 58, .8)
        for x, y, larg, alto, tomba, nome in ((-104, -50, 24, 66, -7, "rede"), (-50, -84, 20, 44, 4, None), (58, -80, 27, 78, 6, "raiz"), (112, -34, 19, 38, 8, None), (126, 28, 22, 54, 9, "fenda")):
            self.menir(x0 + x, y0 + y, larg, alto, tomba, nome)
        self.poe(x0 + 74, y0 + 74, lambda T: PF.deitado(T, r, 0, 0, 62, 23, 74, 0, .5), (58, 12))       # o que caiu
        self.crava(self.pecas[-1], 5)
        self.menir(x0 - 74, y0 + 72, 25, 24, -3, None)                                       # o partido: o toco e a ponta ao lado
        self.poe(x0 - 34, y0 + 90, lambda T: PF.deitado(T, r, 0, 0, 34, 20, -68, 0, .5), (32, 10))
        self.crava(self.pecas[-1], 4)
        self.pedra = dict(zip(("im", "luz", "toque", "ox", "oy"), monolito()), x=x0, y=y0 + 4)
        self.crava(self.pedra, 9)
        self.rachas_do_pe()

    def menir(self, x, y, larg, alto, tomba, nome):
        r = self.r

        def f(T):
            c = int(tomba * .5), int(-alto * .62)
            luz = PF.menir(T, r, 0, 0, larg, alto, tomba, alto * .2, 1.05, 2, 0, 0, "pedra_antiga", .5, [(*c, 8)] if nome else [])
            if nome:
                luz = np.maximum(luz, PF.entalha(T, r, nome, *c, 1.25, r.uniform(.12, .34), r.uniform(-.2, .2), .5))
            self.toque = PF.acende(T, luz * .7, True)
            M.NOITE[:] = PF.acende(T, luz * .7, False)
        self.poe(x, y, f, (larg, 9))
        self.crava(self.pecas[-1])

    def crava(self, p, sobe=6):
        """finca a pedra no salão: a terra do próprio piso sobe nela, a cor puxa para a rocha azul (mais
        embaixo que em cima) e o chão recebe a sombra. sobe = altura média da terra, em px"""
        r, im = self.r, p["im"].astype(float)
        h, w = im.shape[:2]
        cheia = p["im"][..., 3] > 0
        X, Y = p["x"] + p["ox"], p["y"] + p["oy"]
        ch, cw = np.mgrid[0:h, 0:w]
        pe = np.where(cheia.any(0), h - 1 - np.argmax(cheia[::-1], 0), 0)              # última linha de pedra em cada coluna
        pe = nd.minimum_filter1d(nd.maximum_filter1d(pe, 9), 5)
        lomba = np.interp(np.arange(w), np.arange(0, w + 13, 13), r.uniform(.45, 1.45, len(np.arange(0, w + 13, 13)))) * sobe
        falta = pe[None] - ch - lomba[None]                                           # acima (+) ou abaixo (-) da terra
        fino, medio = R.macio(r, (h + 8, w + 8), 3)[:h, :w] - .5, R.macio(r, (h + 8, w + 8), 7)[:h, :w] - .5
        falta = falta + medio * 5 + fino * 3
        alto = np.clip((pe[None] - ch) / max(20, h * .8), 0, 1)
        # cor: cada tom vai para o tom igual da rocha do salão
        lum = im[..., :3] @ (.3, .59, .11)
        frio = np.array([R.cor(q) for q in PAREDE[2]], float)
        fl = frio @ (.3, .59, .11)
        igual = np.dstack([np.interp(lum * (.7 + .17 * alto), fl, frio[:, k]) for k in range(3)])
        k = np.round((.88 - alto * .36 + medio * .2) * 6) / 6
        cor = im[..., :3] * (1 - k[..., None]) + igual * k[..., None]
        self.monte(X, Y, pe, cheia, sobe)
        # pó e grão do piso: denso junto à terra, rareia para cima
        piso = self.img[np.clip(ch + Y, 0, H - 1), np.clip(cw + X, 0, W - 1)]
        po = np.select([falta + fino * 7 < sobe * .55, falta + fino * 9 < sobe * 1.35], [.85, .4], 0.)
        cor = cor * (1 - po[..., None]) + piso * (1.04 + 0 * fino)[..., None] * po[..., None]
        fora = cheia & (falta < 0)
        p["im"] = np.dstack([np.clip(cor, 0, 255), im[..., 3] * ~fora]).astype(np.uint8)
        for q in ("luz", "toque"):
            if p[q] is not None:
                p[q] = p[q].copy()
                p[q][fora | (po > .5)] = 0
        # chão: contato macio e a sombra que cai para baixo e para a direita, em degraus
        vis = cheia & ~fora
        base = np.zeros((H, W), bool)
        for a in np.nonzero(vis.any(0))[0]:
            b = h - 1 - int(np.argmax(vis[::-1, a]))
            if pe[a] - b < sobe * 3:
                base[Y + b - 1:Y + b + 1, X + a] = True
        q = np.s_[Y + h - 60:Y + h + 60, X - 30:X + w + 90]
        n = R.macio(r, (128, w + 128), 5)[:120, :w + 120] - .5
        cai = np.zeros(n.shape)
        for i in range(2, int(min(44, h * .45))):                                       # afina e clareia com a distância
            cai = np.maximum(cai, np.roll(np.roll(base[q], i, 1), i // 4 - 1, 0) * (1 - i / (h * .5)))
        cai = nd.gaussian_filter(cai, 1.8) * 1.5
        d = nd.distance_transform_edt(~base[q])
        s_ = .16 * np.clip(1 - (d + n * 4) / 4, 0, 1) + .26 * np.clip(cai + n * .3 * (cai > .05), 0, 1)
        self.img[q] *= (1 - np.round(s_ * 16) / 16)[..., None]

    def rachas_do_pe(self):
        """o chão rachou em volta do monolito: as fendas saem de debaixo dele e atravessam terra e laje"""
        r, (x0, y0) = self.r, PONTOS["fundo"]
        for q in (8, 38, 66, 97, 128, 157, 188, 214, 325):                         # as que nascem debaixo da pedra
            q = math.radians(q + r.uniform(-8, 8))
            px, py, comp = x0 + math.cos(q) * 20, y0 - 2 + math.sin(q) * 5, int(r.uniform(34, 92))
            for i in range(comp):
                if i % 7 == 0:                                                # quebra aos trancos, sem dar volta
                    a = q + r.normal(0, .5)
                px, py = px + math.cos(a), py + math.sin(a) * .72
                u, v = int(px), int(py)
                if self.agua[v, u] and i > 24:
                    break
                self.img[v, u] *= .5
                self.img[v, u + 1] *= .84
                if self.ruido_fio(i) > .35 + i / comp * .5:
                    self.brilha(v, u, int(i < comp * .3), i > comp * .35)

    def monte(self, X, Y, pe, cheia, sobe):
        """a terra do salão amontoada no pé da pedra: a cor é a do piso, a beira se perde nele (ou na água)"""
        r, w = self.r, len(pe)
        base = np.zeros((H, W), bool)
        for a in np.nonzero(cheia.any(0))[0]:
            base[Y + pe[a] - int(sobe * 1.4):Y + pe[a] + 1, X + a] = True
        q = np.s_[Y + pe.max() - 50:Y + pe.max() + 50, X - 40:X + w + 40]
        n = lambda k: R.macio(r, (108, w + 88), k)[:100, :w + 80] - .5
        d = nd.distance_transform_edt(~base[q], sampling=(1.5, 1)) + n(12) * 17 + n(5) * 4
        yy, xx = np.mgrid[0:100, 0:w + 80]
        fa, _fb = M.facetas(xx + n(9) * 14, yy * 1.4 + n(9) * 14, 13, int(r.integers(1, 90)), 1.2)      # mesmas manchas chapadas do piso
        nivel = np.clip(1 + ((np.sin(fa * 78.2) * 43758.5) % 1 * 2.6).astype(int) - (d > 7) * 1, 0, 3)
        cor = np.array([R.cor(c) for c in CHAO[2]], float)[nivel] * .74 + np.array([R.cor(c) for c in CHAO[1]], float)[nivel] * .26
        k = np.select([d < 6, d < 9.5], [1., .5], 0.)
        self.img[q] = self.img[q] * (1 - k[..., None]) + cor * k[..., None]
        for y, x in np.argwhere((d < 14) & (r.random(d.shape) < .006)):                  # cascalho do mesmo piso
            v, u = q[0].start + y, q[1].start + x
            self.img[v:v + 2, u:u + int(r.integers(2, 5))] = np.array(R.cor(PAREDE[2][2])) * r.uniform(.8, 1.1)
            self.img[v + 2, u:u + 3] *= .75

    def agulhas(self, x, y, n):
        """estalagmites"""
        r = self.r

        def f(T):
            for i in sorted(range(n * 2), key=lambda q: q % 2 == 0):             # as altas atrás, as miúdas na frente
                k = r.uniform(.6, 1.1) if i % 2 else r.uniform(.25, .45)
                PF.estalagmite(T, r, (i / 2 - (n - 1) / 2) * 14 + r.uniform(-4, 4), -4 if i % 2 else r.uniform(0, 4), 36 * k, 4 + 5 * k, "rocha_mina")
        self.poe(x, y, f, (15 * n + 4, 10))

    def tablado(self):
        """ponte de tábua sobre a fenda, com o corrimão de corda"""
        r = self.r
        madeira = np.array(M.RAMPAS["madeira_escura"], float)
        x, x1 = 1004, 1118
        self.ponte = np.zeros((H, W), bool)
        while x < x1:
            w, s = int(r.integers(7, 11)), int(r.integers(-3, 4))
            falta = r.random() < .07 and 1030 < x < 1090
            y0, y1 = 500 + s + int(r.integers(-2, 3)), 558 + s + int(r.integers(-3, 4))
            n = 3 + int(r.integers(-1, 2))
            self.ponte[496:560, x:x + w] = True
            if not falta:
                self.img[y0:y1, x:x + w] = madeira[n]
                self.img[y0:y1, x] = madeira[min(5, n + 1)]
                self.img[y0:y1, x + w - 1] = madeira[max(0, n - 2)]
                self.img[y1:y1 + 3, x:x + w] = madeira[0]
                lasca = r.integers(y0, y1, 3)
                self.img[lasca, x + 2:x + w - 2] = madeira[max(0, n - 1)]
            x += w
        for y, nome in ((502, 0), (562, 1)):
            def f(T):
                for a in (-52, -2, 50):
                    P.trave(T, (a, -21), (a + 1, 2), 5, "casca", 2)
                for a, b in ((-52, -2), (-2, 50)):
                    M.raiz(T, [[a, -18, 1.2], [(a + b) / 2, -11, 1.2], [b, -18, 1.2]], "liso", "couro", 2)
            self.poe(1061, y, f, None)
            self.barra |= (np.abs(self.xx - 1061) < 56) & (self.yy > y - 6) & (self.yy <= y)


def ferramenta(T, id):
    """peça das ruas de Nerath montada sem o assentamento de lá: debaixo da terra não há capim nem neve"""
    antes = M.LADO, M.OX, M.OY, M.NOITE, M.PORTA
    o = next(q for q in json.load(open(os.path.join(os.path.dirname(__file__), "ruas_modelos.json")))["nerath"]["pecas"] if q["id"] == id)
    im, _luz, v = pack_ruas.objeto(dict(o, assenta=False), {})
    M.LADO, M.OX, M.OY, M.NOITE, M.PORTA = antes
    M.cola(T, im, -v["base"][0], -v["base"][1])


def rochedo(T, r, x, y, larg, cor):
    """pedra solta de planos próprios, da mesma forja da parede (rocha.py), com a base em (x, y)"""
    m, n = rocha._pedra(r, larg, larg * r.uniform(.62, .9), 0)
    ys, xs = np.nonzero(m)
    Y, X = ys - ys.max() + int(y) + M.OY, xs - m.shape[1] // 2 + int(x) + M.OX
    T[Y, X, :3], T[Y, X, 3] = np.array(M.RAMPAS[cor])[np.clip(n[ys, xs] - 1, 0, 5)], 255
    M.NOITE[Y, X] = 0


def prisma(T, x, y, larg, alto, tomba):
    """lasca de cristal: dois lados e a ponta cortada em bisel; o lado da luz também brilha sozinho"""
    yy, xx = np.mgrid[-int(alto) - 2:3, -int(larg + abs(tomba)) - 3:int(larg + abs(tomba)) + 4].astype(float)
    t = -yy / alto
    u = (xx - tomba * t) / (larg / 2)
    ponta = 1 - np.clip((t - .72) / .28, 0, 1)
    m = (np.abs(u + .25 * (1 - ponta)) < np.minimum(1, ponta * 1.15)) & (t > -.05)
    n = np.where(u < -.55, 3, np.where(u < .2, 2, 1)) + (t > .72 + u * .1) * 1 - (t < .12) * 1
    n = np.where(np.abs(u + .55) < 1.1 / larg, 4, n)
    Y, X = (yy[m] + y + M.OY).astype(int), (xx[m] + x + M.OX).astype(int)
    c = np.array(M.RAMPAS["fluxo"])[np.clip(n[m], 0, 4)]
    T[Y, X, :3], T[Y, X, 3] = c, 255
    M.NOITE[Y, X, :3], M.NOITE[Y, X, 3] = c, np.where(n[m] >= 3, 150, 55)


def monolito():
    """a pedra que o jogador toca: (imagem, luz dormindo, luz tocada, x, y do canto a partir da base).
    Bruta, torta, de topo quebrado, meio engolida pelo chão; três entalhes, o de baixo quase sumido"""
    r = np.random.default_rng(47)
    T = M.tela(420, 210, 300)
    talhos = ((2, -84, "fonte", 1.55, .22, 1.), (3, -56, "rede", 1.5, .3, .8), (-4, -31, "corrente", 1.35, .44, .4))
    luz = PF.menir(T, r, 0, 0, 48, 114, 6, 26, 1., 3, 0, 0, "pedra_antiga", .5, [(x + 1, y, 6.6 * k) for x, y, _n, k, _g, _f in talhos])
    for x, y, nome, tam, gasto, forca in talhos:
        luz = np.maximum(luz, PF.entalha(T, r, nome, x, y, tam, gasto, r.uniform(-.14, .14), forca))
    ys, xs = np.nonzero(T[..., 3])
    c = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return T[c].copy(), PF.acende(T, luz, False)[c], PF.acende(T, luz, True)[c], int(xs.min()) - M.OX, int(ys.min()) - M.OY


_mina = None


def mina():
    global _mina
    _mina = _mina or Interior()
    return _mina


def barra(m):
    """px que barram o passo: rocha, fenda fora do tablado e o pé das peças. O monolito entra à parte,
    na caixa de sempre da missão (26 x 12)"""
    return ~m.pisa | (m.abismo & ~m.ponte) | m.barra


def exporta():
    """images/interior/mina_*: chão, brilho do chão e folha das peças (cada um dormindo e tocado) e os dados"""
    from PIL import Image
    m, pasta = mina(), os.path.join(os.path.dirname(M.PACK), "interior")
    salva = lambda im, nome: Image.fromarray(im).save(os.path.join(pasta, nome + ".png"), optimize=True)
    salva(np.clip(m.img, 0, 255).astype(np.uint8), "mina_interior")
    salva(m.vivo, "mina_brilho")
    salva(m.vivo_t, "mina_brilho_tocado")
    x0, y0 = PONTOS["fundo"]
    todas = m.pecas + [dict(m.pedra, y=y0 + 1, oy=m.pedra["oy"] + 3)]               # o monolito fica 1 px à frente do que a missão desenha: a luz dele aparece
    larg, x, y, alto, lugar = 1024, 0, 0, 0, {}
    for i in sorted(range(len(todas)), key=lambda i: -todas[i]["im"].shape[0]):
        h, w = todas[i]["im"].shape[:2]
        if x + w > larg:
            x, y, alto = 0, y + alto + 1, 0
        lugar[i] = (x, y)
        x, alto = x + w + 1, max(alto, h)
    folha = [np.zeros((y + alto, larg, 4), np.uint8) for _ in range(3)]
    lista = []
    for i, p in enumerate(todas):
        (x, y), (h, w) = lugar[i], p["im"].shape[:2]
        for f, im in zip(folha, (p["im"], p["luz"], p["luz"] if p["toque"] is None else p["toque"])):
            f[y:y + h, x:x + w] = im * (p["im"][..., 3:] > 0)
        lista.append({"rect": [x, y, w, h], "pos": [int(p["x"]), int(p["y"])], "offset": [int(p["ox"]), int(p["oy"])]})
    for f, nome in zip(folha, ("mina_pecas", "mina_pecas_brilho", "mina_pecas_tocado")):
        salva(f, nome)
    # a missão desenha o monolito no ponto dela, por cima do fixo: a mesma arte, centrada, com a base 4 px abaixo
    g = m.pedra
    lado = max(-g["ox"], g["ox"] + g["im"].shape[1])
    fixo = np.zeros((-g["oy"], lado * 2, 4), np.uint8)
    cabe = g["im"][:-g["oy"]]
    fixo[:cabe.shape[0], lado + g["ox"]:lado + g["ox"] + cabe.shape[1]] = cabe
    print("monolito: px abaixo da base:", int((g["im"][-g["oy"]:, :, 3] > 0).sum()))
    Image.fromarray(fixo).save(os.path.join(os.path.dirname(pasta), "world", "mina", "monolito.png"), optimize=True)
    b = barra(m)
    livre = (~b).reshape(H // CEL, CEL, W // CEL, CEL).mean((1, 3)) > .7
    passo = np.kron(b.reshape(H // 8, 8, W // 8, 8).mean((1, 3)) >= .5, np.ones((8, 8))) > 0
    ret = []
    for q in _faixas(passo[::8, ::8]):
        ret.append([v * 8 for v in q])
    ret.append([x0 - 13, y0 - 6, 26, 12])
    luzes = [[int(x), int(y), t, int(raio), e] for x, y, t, raio, e in m.luzes if (x, y) != (x0, y0 - 40)]
    # a pedra só aparece na tela de quem já está no corredor dela
    g = m.passos[y0 // 8, x0 // 8] - m.passos
    ve = (np.abs(m.xx[::8, ::8] - x0) < TELA[0] + 60) & (m.yy[::8, ::8] - y0 < TELA[1]) & (y0 - 110 - m.yy[::8, ::8] < TELA[1]) & m.pisa[::8, ::8]
    print("vê a pedra a no máximo", int(g[ve].max() * 8), "px andando")
    assert (g[ve] * 8 < 480).all(), "a sala da pedra aparece de outra parte da mina"
    json.dump({"cell": CEL, "size": [W, H], "grid": ["".join("01"[int(v)] for v in li) for li in livre], "mouth": [31, 47],
               "spots": {k: [x / CEL - 1, y / CEL - 1] for k, (x, y) in PONTOS.items()}, "solid": ret, "pieces": lista, "lights": luzes},
              open(os.path.join(pasta, "mina_interior.json"), "w"), separators=(",", ":"))
    # anda-se da boca a cada ponto? corpo do jogador, 24 x 16 px
    anda = ~nd.binary_dilation(passo, np.ones((17, 25)))
    anda[y0 - 11:y0 + 11, x0 - 20:x0 + 20] = False
    lab, _n = nd.label(anda)
    d = lambda q: float(np.hypot(*(np.argwhere(lab == lab[H - 40, BOCA[0]]) - [q[1], q[0]]).T).min())
    print(len(lista), "peças;", len(luzes), "luzes;", len(ret), "caixas; px que faltam andar até cada ponto:", {k: round(d(q)) for k, q in PONTOS.items()})


def _faixas(cheio):
    """retângulos que cobrem a máscara: faixas de cada linha, empilhadas quando iguais"""
    abertas, out = {}, []
    for y in range(cheio.shape[0] + 1):
        li = np.concatenate([[0], cheio[y].astype(int), [0]]) if y < cheio.shape[0] else np.zeros(cheio.shape[1] + 2, int)
        d = np.diff(li)
        agora = set(zip(np.nonzero(d == 1)[0].tolist(), np.nonzero(d == -1)[0].tolist()))
        for q in [k for k in abertas if k not in agora]:
            out.append([q[0], abertas[q], q[1] - q[0], y - abertas.pop(q)])
        for q in agora:
            abertas.setdefault(q, y)
    return out


if __name__ == "__main__":
    exporta()
