#!/usr/bin/env python3
"""Interior da mina do lago (missão mina_do_lago): a obra do velho rei. Mesma máquina da mina de Brasa (mina_dentro.py),
com outra planta e outra cara: cantaria e arcos do castelo até onde a obra parou, depois a pedra bruta. A água nasce na
laje, enche a represa velha e sai num canal cortado no chão, que acompanha a galeria até a boca.

Origem: rocha, trilho, cristal, menir, lampião de mina_dentro; arcos, muro, coluna de pack_modelos (pedra_igreja, a mesma da
boca lá fora); caixotes de images/pack/vila; sacos de mina_lago_sacos.py. Inventado: canal, represa, balança, mesa do livro.

python3 mina_lago_dentro.py              grava images/interior/mina_lago_* (mesmo formato de mina_interior/mina_laje)
python3 mina_lago_dentro.py previa <png>  a planta com as luzes do jogo e o recorte da laje
"""
import json
import math
import os
import shutil
import sys
import tempfile

import numpy as np
from PIL import Image
from scipy import ndimage as nd

import mina_dentro as D
import mina_lago as L
import mina_lago_sacos as Z
import pack_modelos as M
import pedra_fluxo as PF
import pontos as P
import ruinas as R

W, H, CEL, BOCA = 2560, 1664, 32, (2096, 1664)
OBRA = [(2060, 1000, 270, 120), (2104, 1220, 92, 130), (2080, 1400, 170, 86), (2096, 1580, 46, 110)]     # salas de cantaria: meio e metades, retas
SALAS = {"poco_leste": (2350, 620, 112, 88), "galeria": (1960, 380, 200, 88), "topo": (1540, 330, 130, 70), "curva": (1570, 1036, 134, 78), "poco_oeste": (1380, 1414, 142, 88),
         "ponte": (1140, 985, 188, 106), "descida": (730, 1020, 132, 92), "canto_no": (440, 1320, 112, 78), "fundo": (290, 400, 220, 150), "represa": (1130, 690, 172, 92)}
TUNEIS = [([(2240, 900), (2330, 780), (2356, 640)], 38), ([(2320, 580), (2200, 440), (1980, 385)], 36), ([(1940, 370), (1740, 380), (1550, 335)], 36), ([(1510, 340), (1470, 480), (1490, 660), (1560, 840), (1570, 1000)], 38),
          ([(1880, 1010), (1720, 1036), (1580, 1040)], 54), ([(1570, 1080), (1500, 1220), (1400, 1390)], 36), ([(1560, 1045), (1400, 1052), (1220, 1010)], 50), ([(1060, 1000), (900, 1022), (740, 1024)], 48),
          ([(700, 1060), (600, 1220), (460, 1310)], 34), ([(724, 1000), (704, 860), (644, 720), (616, 540)], 44), ([(740, 500), (620, 512), (480, 484), (320, 400)], 50)]
RIACHO = [(716, 520), (780, 540), (850, 590), (930, 640), (1010, 680)]                        # da laje à represa: leito natural
CANAL = [(1130, 870), (1130, 1000), (1134, 1072), (1180, 1108), (1280, 1118), (1420, 1112), (1570, 1118), (1740, 1106), (1900, 1100), (1990, 1102), (2026, 1130), (2030, 1220), (2028, 1310), (1970, 1352), (1938, 1400), (1936, 1500)]
PONTOS = {"entrada": (2100, 1400), "caixas": (2070, 1010), "curva": (1580, 1040), "poco_leste": (2350, 640), "galeria": (1950, 390), "volta": (2096, 440), "topo": (1540, 340), "poco_oeste": (1390, 1420), "ponte": (1240, 1010),
          "represa": (1060, 930), "descida": (730, 1030), "canto_no": (440, 1330), "corredor": (590, 545), "fundo": (290, 400)}
TRILHOS = [[(1900, 1020), (1740, 1050), (1580, 1056), (1400, 1066), (1250, 1030), (1170, 1016)], [(1090, 1014), (900, 1040), (770, 1020), (712, 860), (650, 712), (620, 580), (640, 520)], [(2110, 1640), (2110, 1420), (2114, 1200), (2112, 1040)]]
PO = [(620, 505, 150, 64, 1.25), (1130, 900, 40, 20, .5), (690, 985, 80, 34, .8), (2180, 960, 120, 40, .8), (1910, 960, 90, 34, .7), (2090, 1220, 40, 60, .4), (660, 640, 40, 90, .6), (2110, 1440, 50, 40, .4), (1960, 1090, 80, 20, .6), (400, 420, 120, 60, .5)]
PO_COR = (134, 134, 142)

D.W, D.H, D.BOCA, D.SALAS, D.TUNEIS, D.PONTOS, D.TRILHOS, D.SEMENTE = W, H, BOCA, SALAS, TUNEIS, PONTOS, TRILHOS, 57
D.PAREDE[0] = ["2c2a30", "46434a", "625d60", "807a78", "9c958e", "b8b0a4"]
D.PAREDE[1] = ["26242e", "3a3843", "52505a", "6c6970", "868288", "a09b9c"]
D.CHAO[0] = ["47444a", "575358", "676266", "777174"]
D.CHAO[1] = ["33323b", "3f3d46", "4b4951", "59565c"]
M.RAMPAS["rocha_mina"] = [R.cor(c) for c in D.PAREDE[1]]
M.RAMPAS["obra"] = [R.cor(c) for c in ["36323a", "524d53", "6e686a", "8c8582", "a8a097", "c2b9ac"]]        # pedra_igreja, na sombra da mina
AGUA = [(24, 34, 46), (38, 54, 66), (60, 82, 92), (108, 134, 140)]
OSSO = (188, 178, 156)


class Lago(D.Interior):
    # ─── planta ──────────────────────────────────────────────────────────────
    def planta(self):
        xx, yy = self.xx, self.yy
        d = np.full((H, W), 1e9)
        for x, y, a, b in SALAS.values():
            d = np.minimum(d, (np.hypot((xx - x) / a, (yy - y) / b) - 1) * min(a, b))
        for pts, larg in TUNEIS:
            d = np.minimum(d, self.linha(pts)[0] - larg)
        roe = self.ruido(46) * 30 + self.ruido(17) * 16 + self.ruido(6) * 6
        chao = d + roe < 0
        reto = np.zeros((H, W), bool)
        for x, y, a, b in OBRA:
            reto |= (np.abs(xx - x) < a) & (np.abs(yy - y) < b)
        self.obra = nd.gaussian_filter(((xx > 1812) & (yy > 800)).astype(float), 14) + self.ruido(20) * .5 + self.ruido(6) * .3 > .5     # onde a obra parou
        chao = np.where((xx > 1880) & (yy > 850) & ~((xx > 2190) & (yy < 890)), reto, chao | reto)
        chao |= (np.abs(xx - 1130) < 74) & (yy > 740) & (yy < 900)                                     # a garganta que a represa fecha
        self.dr, self.pr = self.linha(RIACHO)
        self.dc, self.pc = self.linha(CANAL)
        riacho = self.dr < 6 + 4 * self.pr + self.ruido(8) * 5
        canal = self.dc < 12
        fim = yy < 1500
        chao |= ((self.dr < 14 + self.ruido(10) * 8) | (self.dc < 20)) & fim
        chao[:, :24] = chao[:, -24:] = chao[:76] = False
        ilha, _n = nd.label(~chao)
        chao |= np.bincount(ilha.ravel())[ilha] < 5200
        x, y, a, b = SALAS["represa"]
        poca = chao & (yy > 560) & (yy < 846) & (xx > 930) & (xx < 1330) & ((np.hypot((xx - x) / (a + 40), (yy - y) / (b + 40)) < 1) | ((np.abs(xx - 1130) < 96) & (yy > 745)))
        self.canal, self.riacho, self.represa = canal & fim & ~poca, riacho & ~poca, poca
        self.abismo = (self.canal | self.riacho | self.represa) & chao
        self.pisa = chao
        self.passos = None
        x, y = 640, 470
        longe = np.minimum(np.hypot(xx - x, yy - y), np.hypot(xx - 290, yy - 400))
        self.longe = np.clip(1.05 - longe / 760, 0, 1)
        self.fundo = np.clip(1 + np.clip(1.25 - longe / 420, 0, 1) + self.ruido(30) * .5 + self.ruido(9) * .2, .8, 2)
        self.fundo = np.where(self.obra, 0, self.fundo)

    # ─── paredes ─────────────────────────────────────────────────────────────
    def macio(self, h, k):
        """a altura da parede sai daqui (h = 1): a de cantaria é uma só, na régua"""
        v = super().macio(h, k)
        if h == 1:
            v[:, 1812:] = .72
        return v

    def paredes(self):
        super().paredes()
        f = self.face & self.obra
        t = M.material("tijolo")
        n = 3 + t[(-self.falta) % t.shape[0], self.xx % t.shape[1]] + (self.ruido(24) * 2.4).round() - (self.falta < 8)
        self.img[f] = np.array(M.RAMPAS["obra"], float)[np.clip(n, 0, 5).astype(int)][f]
        topo = self.pisa | self.face
        for k, tom in ((1, 5), (2, 4), (3, 4), (4, 2), (5, 1)):                                   # cornija no alto do pano
            q = f & ~np.roll(topo, k, 0)
            self.img[q & np.roll(topo, k - 1, 0)] = M.RAMPAS["obra"][tom]
        self.img[f & (self.falta < 4)] *= .7

    # ─── chão ────────────────────────────────────────────────────────────────
    def cascalho(self, n):
        """primeiro o lajeado do castelo: fiadas desencontradas, gastas, com laje que falta"""
        yy, xx = self.yy + self.ruido(14) * 5, self.xx + self.ruido(14) * 5
        fi = np.floor(yy / 15).astype(int)
        h = lambda v: (np.sin(v * 127.1 + 11.7) * 43758.5453) % 1
        u = xx + h(fi) * 40
        co = np.floor(u / 26).astype(int)
        junta = (yy % 15 < 1.3) | (u % 26 < 1.3)
        s = h(co * 3.7 + fi * 17.3)
        nivel = np.clip(1.4 + s * 1.9 + self.ruido(5) * .9, 0, 3).astype(int)
        nivel = np.where(junta, 0, nivel)
        cor = np.array([R.cor(c) for c in D.CHAO[0]], float)[nivel]
        cor[junta] *= .84
        claro = ~junta & ((yy % 15 < 2.4) | (u % 26 < 2.4)) & (s > .35)
        cor[claro] *= 1.08
        falta = (h(co * 9.1 + fi * 5.3) < .10) | (self.ruido(30) + self.ruido(8) * .5 > .30)            # terra por cima ou laje arrancada
        m = self.pisa & self.obra & ~falta
        sombra = np.where(self.d < 3, .8, 1.)
        for k in range(1, 9):
            sombra = np.where(np.roll(~self.pisa, k, 0), .62, sombra)
        self.img[m] = (cor * sombra[..., None])[m]
        super().cascalho(1500)

    def pocas(self):
        n = self.ruido(26) + self.ruido(7) * .22
        molha = np.zeros((H, W))
        for x, y, a, b, k in ((1350, 1440, 120, 54, .62), (1540, 1180, 30, 40, .3), (2390, 640, 50, 34, .4), (800, 1060, 44, 24, .24), (1500, 560, 40, 50, .24)):
            molha = np.maximum(molha, np.clip(1 - np.hypot((self.xx - x) / a, (self.yy - y) / b), 0, 1) * k * 2)
        agua = (n + molha > .52) & (self.d > 7) & self.pisa & ~self.abismo
        q, _n = nd.label(agua)
        agua &= np.bincount(q.ravel())[q] > 420
        self.lamina(agua)

    def fenda(self):
        """a água da mina: leito natural, represa e canal de pedra cortada, com o fio da corrente"""
        r = self.r
        img, a, pisa = self.img, self.abismo, self.pisa
        rampa = np.array(M.RAMPAS["obra"], float)
        # beira do canal: pedras cortadas postas em fila; fora da obra, muitas já se foram
        comp = float(np.hypot(*np.diff(np.array(CANAL, float), axis=0).T).sum())
        anda = self.pc * comp
        h = lambda v: (np.sin(v * 91.7 + 3.1) * 43758.5453) % 1
        bloco = np.floor(anda / 17).astype(int)
        lip = (self.dc >= 12) & (self.dc < 18.4 + self.ruido(5) * 1.6) & pisa & ~self.represa & (h(bloco) > np.where(self.obra, .03, .26)) & (self.yy > 884)
        tom = 3 + (h(bloco + 50) > .55) - (self.dc > 16.6) * 1 - (anda % 17 < 1.4) * 2
        cor = rampa[np.clip(tom, 0, 5)] * np.where(self.obra, 1., .82)[..., None]
        img[lip] = cor[lip]
        img[pisa & ~a & ~lip & np.roll(lip, 2, 0)] *= .74
        molhado = pisa & ~a & (self.dr < 16 + self.ruido(6) * 10)
        img[molhado] *= .74
        # dentro: a parede do norte desce até a água
        cai = np.zeros((H, W), int)
        v = np.zeros(W, int)
        for y in range(H):
            v = np.where(a[y], v + 1, 0)
            cai[y] = v
        fundo = np.where(self.canal, 7, np.where(self.represa, 5, 2))
        par = a & (cai <= fundo)
        img[par] = (rampa[np.clip(2 - (cai > 4) * 1 - (anda % 13 < 1.3) * 1, 0, 5)] * .72)[par]
        agua = a & ~par
        L_ = [np.where(self.riacho, self.pr * 340, anda), np.where(self.riacho, self.dr, self.dc)]
        faixa = np.floor((L_[1] * np.sign(self.ruido(400) + 1) + self.ruido(20) * 6) / 2.2).astype(int)
        fio = np.sin(L_[0] / 9 + h(faixa) * 40 + self.ruido(16) * 5)
        k = np.where(fio > .93, 3, np.where(fio > .55, 2, np.where(L_[1] < 7, 1, 0)))
        n = self.ruido(24) + self.ruido(7) * .3
        parada = np.where(n > .16, 1, 0) + (np.sin((self.yy + self.ruido(26) * 40) * .8) > .95) * (self.ruido(12) > .05) * 1
        k = np.where(self.represa, parada, k)
        img[agua] = np.array(AGUA, float)[k[agua]]
        img[agua & ~np.roll(agua, 1, 0)] *= .7
        # pó cinza que a corrente encosta na beira
        d = nd.distance_transform_edt(a)
        borra = agua & (d < 3.4) & (self.ruido(9) > .02)
        img[borra] = img[borra] * .6 + np.array(PO_COR) * .4 * .8
        self.agua = getattr(self, "agua", False) | a
        self.ponte = np.zeros((H, W), bool)
        self.pontes()

    def pontes(self):
        r, img = self.r, self.img
        rampa = np.array(M.RAMPAS["obra"], float)
        # a de pedra, no caminho principal: tabuleiro gasto e o arco de frente para quem vê
        x0, x1, y0, y1 = 1100, 1161, 980, 1050
        yy, xx = self.yy, self.xx
        arco = np.abs(xx - 1130.5) / 31
        curva_ = y1 + 9 - np.sqrt(np.clip(1 - (np.abs(xx - 1130.5) / 12.5) ** 2, 0, 1)) * 8
        m = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
        fi = ((xx - x0 + (np.floor((yy - y0) / 11) % 2) * 8) // 15).astype(int)
        s = (np.sin(fi * 12.9 + np.floor((yy - y0) / 11) * 78.2) * 43758.5) % 1
        t = 3 + (s > .7) - (s < .25) - (((yy - y0) % 11 < 1) | ((xx - x0 + (np.floor((yy - y0) / 11) % 2) * 8) % 15 < 1)) * 1
        img[m] = rampa[np.clip(t, 0, 5)][m] * .92
        frente = (xx >= x0) & (xx < x1) & (yy >= y1) & (yy < y1 + 11) & (yy < curva_ + 0)
        img[frente] = (rampa[np.clip(2 - ((xx - x0) % 9 < 1) * 1, 0, 5)])[frente]
        img[(xx >= x0) & (xx < x1) & (yy == y1)] = rampa[4]
        escuro = (np.abs(xx - 1130.5) < 12) & (yy >= y1) & (yy < y1 + 11) & (yy >= curva_)
        img[escuro] = (12, 16, 24)
        img[self.canal & (yy >= y1 + 11) & (yy < y1 + 18)] *= .6
        self.ponte |= m
        # a de tábua, para o poço do oeste
        madeira = np.array(M.RAMPAS["madeira_escura"], float)
        y = 1094
        while y < 1142:
            w, s, n = int(r.integers(6, 9)), int(r.integers(-2, 3)), 3 + int(r.integers(-1, 2))
            img[y:y + w, 1536 + s:1580 + s] = madeira[n]
            img[y, 1536 + s:1580 + s] = madeira[min(5, n + 1)]
            img[y + w - 1, 1536 + s:1580 + s] = madeira[max(0, n - 2)]
            img[y:y + w, 1580 + s:1583 + s] *= .6
            y += w
        self.ponte |= (xx > 1536) & (xx < 1582) & (yy > 1090) & (yy < 1144)

    def veios(self):
        super().veios()
        # pó cinza: assenta perto da laje e onde se carrega, em manchas chapadas
        f = np.zeros((H, W))
        for x, y, a, b, k in PO:
            f = np.maximum(f, np.clip(1.2 - np.hypot((self.xx - x) / a, (self.yy - y) / b), 0, 1) * k)
        f = f + (self.ruido(18) * .7 + self.ruido(5) * .45) * (f > 0)
        m = self.pisa & ~self.abismo
        for corte, k in ((.34, .22), (.60, .26), (.88, .30)):
            q = m & (f > corte)
            self.img[q] = self.img[q] * (1 - k) + np.array(PO_COR) * k

    def sala_da_pedra(self):
        d = self.d
        self.d = np.where((self.xx > 290) & (np.abs(self.yy - 412) < 46), 0, d)                       # chega-se pelo leste, a pé enxuto
        super().sala_da_pedra()
        self.d = d

    # ─── peças ───────────────────────────────────────────────────────────────
    def norte(self, x, y, mais=5):
        """o pé da parede do norte, subindo de (x, y)"""
        while self.pisa[y, x]:
            y -= 1
        return y + mais

    def cola(self, x, y, im, base, solido=None, luz=None):
        self.poe(x, y, lambda T: M.cola(T, im, -base[0], -base[1]), solido, luz)

    def arco(self, x, y, esq, dir_, w, h, agua=None):
        """parede de cantaria atravessada, com o arco de passar e, ao lado, o arquinho do canal; esq e dir_ = até onde ela vai"""
        def f(T):
            M.muro(T, -esq, dir_, -h - 22, 0, "tijolo", "obra", 3, 0, 3, 1)
            M.cornija(T, -esq - 1, dir_ + 1, -h - 27, 6, "obra")
            for em, a, b in [(0, w, h)] + ([(agua, 30, 36)] if agua else []):
                v = M.moldura(T, (em, 0), a, b, "redondo", "obra", 2, 5, 4)
                q = T[M.OY - b:M.OY, M.OX + em - a // 2:M.OX + em - a // 2 + a]
                q[v] = 0
            for s in (-1, 1):
                M.pilastra(T, s * (w // 2 + 8), -h + 24, 1, 9, "obra")
            M.muro(T, -7, 8, -h - 17, -h + 3, "liso", "obra", 4, borda=2)
            L.selo(T, M.OX - 4, M.OY - h - 13, M.RAMPAS["obra"][0])
        self.poe(x, y, f)
        pe = lambda a, b: (self.xx >= x + a) & (self.xx < x + b) & (self.yy > y - 9) & (self.yy <= y)
        self.barra |= pe(-esq, -w // 2 - (0 if not agua else 0)) | pe(w // 2, dir_)

    def caixas(self, x, y, k=0):
        im, b = L.recorte("vila", "caixotes")
        for a, c in ((5, 25), (28, 12), (28, 25)):
            L.selo(im, a + 2, c + 2, (52, 34, 30))
        im = L.empoa(im, .16, .7)
        if k:
            im, b = im[:, 22:], (10, b[1])
        self.cola(x, y, im, b, (im.shape[1], 12))

    def sacos(self, x, y, lista):
        im, b = Z.junta(lista)
        self.cola(x, y, L.empoa(im, .06, .6), b, (im.shape[1] - 6, 12))

    def lamp(self, x, y, aceso=True, raio=130):
        self.lampiao(x, self.norte(x, y), aceso, raio)

    def coluna(self, x, y, alto=70, quebrada=False):
        self.poe(x, y, lambda T: (M.coluna(T, (0, 0), alto, "obra", quebrada)), (16, 9))

    def pilha_solta(self, x, y, n=5, larg=40):
        """blocos cortados que a obra não chegou a usar"""
        r = np.random.default_rng(x)

        def f(T):
            for i in range(n):
                a, b, w = int(r.integers(-larg // 2, larg // 2)), int(-6 * (i < n // 2) + r.integers(-2, 3)), int(r.integers(12, 17))
                M.muro(T, a - w // 2, a - w // 2 + w, b - 12, b - 7, "liso", "obra", 4, borda=1)
                M.muro(T, a - w // 2, a - w // 2 + w, b - 7, b, "liso", "obra", 2, borda=1)
        self.poe(x, y, f, (larg + 10, 12))

    def mobilia(self):
        r, t = self.r, P.trave
        # ── entrada e galeria: arcos do castelo
        self.arco(2096, 1536, 50, 50, 72, 62)
        self.arco(2114, 1322, 104, 84, 112, 78, -84)
        self.arco(2114, 1216, 104, 84, 112, 78, -84)
        self.lamp(2226, 1380); self.lamp(1962, 1380, raio=110)
        self.poe(1936, 1484, lambda T: [t(T, (a, -15), (a, 1), 2, "chapa", 2) for a in range(-12, 14, 5)] + [t(T, (-15, -15), (15, -15), 3, "chapa", 3)])     # a grade por onde a água sai
        self.caixas(2222, 1450); self.sacos(2190, 1476, Z.PAR)
        self.lampiao(2180, 1262, raio=120); self.lampiao(2210, 1420, raio=120)
        # ── depósito em uso
        for x in (1880, 1960, 2040, 2120, 2186):
            self.poe(x, 884, lambda T: M.pilastra(T, 0, -60, 1, 11, "obra"), (16, 8))
        for x in (1920, 2080, 2276):
            self.lamp(x, 960, raio=140)
        self.caixas(2300, 930); self.caixas(2262, 922, 1); self.caixas(2308, 978); self.sacos(2200, 916, Z.PILHA)
        self.caixas(1838, 924); self.sacos(1896, 922, Z.PAR); self.sacos(2296, 1080, [("deitado", -14, -4, 13, True, False), ("deitado", 12, -2, 14, True, True), ("deitado", 0, -13, 15, True, False)])
        self.lampiao(2184, 1040, raio=150); self.lampiao(1880, 1072, raio=140)
        self.balanca(2000, 922); self.mesa(2150, 944)
        self.poe(2062, 900, lambda T: [(t(T, (a, 0), (a + 5, -34), 3, "casca", 3), M.muro(T, a - 4, a + 5, -9, 1, "liso", "chapa", 3, borda=1)) for a in (-14, 0, 13)], (34, 7))      # as pás
        for i, (x, y) in enumerate(((2240, 1052), (2196, 1082), (2246, 1100))):                          # onde dorme quem raspa o pó
            self.colchao(x, y, i)
        self.poe(2160, 1050, lambda T: (M.torno(T, (0, 0), [[6, 0], [7, 6], [6.4, 6.4]], "lamela", "madeira", 2), M.torno(T, (13, 2), [[3, 0], [3.6, 3], [2, 4]], "liso", "barro", 3)), (20, 6))
        # ── onde a obra parou
        self.coluna(1800, 984, 66); self.coluna(1796, 1074, 40, True); self.pilha_solta(1756, 1000, 6); self.pilha_solta(1726, 1082, 3, 26)
        self.poe(1780, 958, lambda T: (t(T, (-22, 0), (-20, -58), 4, "casca", 2), t(T, (20, 0), (18, -58), 4, "casca", 1), t(T, (-26, -34), (25, -33), 4, "madeira", 3), t(T, (-22, -4), (18, -34), 3, "casca", 1), t(T, (-26, -57), (25, -56), 5, "madeira", 2)), (48, 8))
        # ── curva
        self.lamp(1610, 1030); self.poe(1500, 1006, lambda T: D.ferramenta(T, "vagonete"), (46, 18)); self.escora(1572, 900, 82, 72, 4)
        # ── poço do oeste: água, cogumelo que brilha
        for x, y, n in ((1290, 1392, 3), (1470, 1452, 2), (1330, 1366, 1)):
            self.agulhas(x, y, n)
        for x, y in ((1424, 1376), (1300, 1440), (1452, 1424)):
            self.cogumelos(x, y)
        self.pedras(1396, 1352, [[0, 0, 0], [20, 4, 2]], solido=(38, 10))
        # ── ponte e represa
        self.represa_()
        self.parapeito(); self.lamp(1262, 960); self.lamp(1000, 960); self.pedras(1296, 1018, [[0, 0, 1], [16, 3, 3]], solido=(36, 10)); self.pilha_solta(1010, 1064, 4, 30)
        # ── volta opcional: poço do leste, galeria, topo
        self.poe(2404, 590, lambda T: D.ferramenta(T, "picaretas"), (44, 10)); self.escora(2342, 760, 82, 70, 5); self.pedras(2300, 588, [[0, 0, 0], [18, 4, 2], [-15, 5, 3]], solido=(50, 10)); self.lamp(2352, 640, False)
        for x, y, q in ((1830, 366, 3), (2060, 348, 2), (2068, 430, 3), (1870, 436, 2)):
            self.agulhas(x, y, q)
        self.poe(1906, 346, lambda T: (self.barril(T, 6, -2), self.barril(T, -13, 0)), (36, 9)); self.lamp(1990, 380); self.colchao(2010, 412, 5)
        self.agulhas(1460, 300, 2); self.pedras(1612, 306, [[0, 0, 2], [15, 4, 1]], solido=(34, 9)); self.lamp(1540, 330, False); self.escora(1494, 640, 84, 72, -6)
        # ── descida: a escora de madeira volta, sacos do pó
        self.escora(708, 872, 94, 76, 5); self.escora(630, 660, 92, 74, -4); self.lamp(790, 1000)
        self.sacos(652, 988, [("deitado", -14, -4, 23, True, False), ("deitado", 13, -3, 24, True, True), ("deitado", 0, -13, 25, True, False)]); self.sacos(836, 1016, Z.PAR)
        self.poe(806, 1058, lambda T: D.ferramenta(T, "vagonete"), (46, 18))
        self.cristais(676, 800, 2, 56, .8); self.cristais(572, 700, 2, 52, .7)
        # ── canto antigo: do tempo do velho rei
        self.canto()
        # ── a sala do totem
        x0, y0 = PONTOS["fundo"]
        for g, raio, n in ((200, 216, 3), (222, 196, 4), (250, 184, 3), (276, 186, 4), (304, 192, 3), (166, 210, 2), (120, 196, 2), (64, 196, 3)):
            x, y = x0 + math.cos(math.radians(g)) * raio, y0 + math.sin(math.radians(g)) * raio * .72 + 8
            if self.pisa[int(y), int(x)]:
                self.cristais(x, y, n, 58, .8)
        for x, y, larg, alto, tomba, nome in ((-92, -46, 22, 52, -6, "volta"), (52, -84, 26, 70, 5, "fonte"), (-116, 34, 20, 40, -8, None)):
            self.menir(x0 + x, y0 + y, larg, alto, tomba, nome)
        self.poe(x0 - 60, y0 + 84, lambda T: PF.deitado(T, r, 0, 0, 58, 22, 80, 0, .5), (54, 12)); self.crava(self.pecas[-1], 5)
        self.pedra = dict(zip(("im", "luz", "toque", "ox", "oy"), D.monolito()), x=x0, y=y0 + 4)
        self.crava(self.pedra, 9)
        self.rachas_do_pe()

    def balanca(self, x, y):
        def f(T):
            t = lambda *a: P.trave(T, *a)
            M.muro(T, -13, 14, -5, 1, "liso", "madeira_escura", 3, borda=1)
            t((0, -3), (0, -38), 4, "casca", 2); t((-19, -34), (19, -38), 3, "chapa", 4)
            for a, b in ((-18, -34), (18, -38)):
                t((a, b), (a - 6, b + 17), 1.2, "couro", 3); t((a, b), (a + 6, b + 17), 1.2, "couro", 3)
                M.torno(T, (a, b + 21), [[5, 0], [8, 3], [7.4, 3.6]], "metal", "chapa", 3)
            im, bs = Z.saco("sentado", 31, False, .6)
            M.cola(T, im, -18 - bs[0], -14 - bs[1])
            M.muro(T, 14, 23, -23, -17, "liso", "chapa", 2, borda=1)                                      # o peso
        self.poe(x, y, f, (34, 8))

    def mesa(self, x, y):
        """a mesa das contas: livro-caixa aberto, tinteiro, vela (é dela a luz)"""
        def f(T):
            for a in (-25, 22):
                M.muro(T, a, a + 4, -12, 1, "liso", "madeira_escura", 2, borda=1)
            M.muro(T, -28, 29, -32, -15, "liso", "madeira", 4, borda=1); M.muro(T, -28, 29, -15, -10, "liso", "madeira_escura", 3, borda=1)
            M.muro(T, -13, 0, -29, -19, "liso", "osso", 4, borda=1); M.muro(T, 0, 13, -29, -19, "liso", "osso", 3, borda=1)
            for a in (-11, 2):
                for b in (-27, -25, -23, -21):
                    T[M.OY + b, M.OX + a:M.OX + a + 8 - (b == -21) * 3, :3] = M.RAMPAS["couro_escuro"][2]
            M.torno(T, (18, -23), [[2.4, 0], [2.6, 3], [1.4, 4]], "liso", "chapa", 2)
            M.torno(T, (-21, -22), [[3.4, 0], [3.4, 1]], "metal", "chapa", 3); M.muro(T, -22, -19, -30, -22, "liso", "osso", 4, borda=0)
            c = np.s_[M.OY - 34:M.OY - 30, M.OX - 21:M.OX - 19]
            T[c] = M.NOITE[c] = (246, 206, 122, 255)
        self.poe(x, y, f, (58, 14), (-20, -32, "fogo", 74, .6))
        self.poe(x - 2, y + 14, lambda T: (M.torno(T, (0, 0), [[6, 0], [6, 9]], "lamela", "madeira", 2), M.torno(T, (0, 0), [[6.4, 9], [0, 9.2]], "liso", "madeira", 3)), (13, 6))

    def colchao(self, x, y, i):
        cor = ("couro", "gravetos", "couro_escuro")[i % 3]

        def f(T):
            M.muro(T, -24, 25, -17, -3, "liso", "gravetos", 3, 0, i + 2, 2); M.muro(T, -24, 25, -3, 1, "liso", "gravetos", 1, 0, i + 2, 1)
            M.muro(T, -10, 23, -17, -3, "liso", cor, 2 + (i % 2), 0, i + 5, 2); M.muro(T, -22, -12, -15, -5, "liso", "osso", 3, 0, 3, 1)
            for a in (-4, 5, 14):
                T[M.OY - 15:M.OY - 4, M.OX + a, :3] = M.RAMPAS[cor][1]
            for a, b in ((-24, -17), (24, -17), (-24, 0), (24, 0), (-23, -17), (-24, -16), (23, -17), (24, -16)):
                T[M.OY + b, M.OX + a] = 0
        self.poe(x, y, f, None)

    def cogumelos(self, x, y):
        r = np.random.default_rng(x)

        def f(T):
            for a, b, h in ((-7, 0, 7), (6, 1, 9), (0, 3, 5), (-2, -4, 11)):
                w = 3 + h // 4
                T[M.OY + b - h:M.OY + b, M.OX + a:M.OX + a + 2] = (*D.FLUXO[2][:3], 255)
                T[M.OY + b - h:M.OY + b, M.OX + a:M.OX + a + 2, :3] = (112, 120, 134)
                for j in range(4):
                    k = [w - 2, w - 1, w, w - 1][j]
                    c = np.s_[M.OY + b - h - 3 + j, M.OX + a - k + 1:M.OX + a + k + 1]
                    T[c] = (*M.RAMPAS["fluxo"][3 - j // 2 - (j == 3)], 255)
                    M.NOITE[c] = (*M.RAMPAS["fluxo"][3 - j // 2 - (j == 3)], 130)
        self.poe(x, y, f, None, (0, -8, "fluxo", 48, .5))

    def represa_(self):
        """muralha velha que segura a água: contrafortes, o ladrão no meio e a queda no canal"""
        def f(T):
            M.muro(T, -84, 85, -58, 0, "tijolo", "obra", 2, 0, 9, 1)
            M.muro(T, -86, 87, -68, -58, "liso", "obra", 4, 0, 4, 1)                                 # o passeio em cima
            for a in range(-80, 86, 17):
                T[M.OY - 68:M.OY - 58, M.OX + a, :3] = M.RAMPAS["obra"][2]
            for a in (-62, 62, -28, 28):
                M.pilastra(T, a, -58, 1, 11, "obra")
            rr = np.random.default_rng(4)
            for a in range(-84, 85):                                                              # a umidade que escorre de cima, escura
                if abs(a) > 15 and rr.random() < .42:
                    T[M.OY - 57:M.OY - 57 + int(rr.integers(8, 46)), M.OX + a, :3] = (T[M.OY - 57, M.OX + a, :3] * .62).astype(np.uint8)
            yy, xx = np.mgrid[-68:2, -12:13]
            s = rr.random(25)
            n = np.where(np.sin(yy * .5 + s[xx + 12] * 30) > .2, 2, 1) + (np.abs(xx) < 4) * (s[xx + 12] > .5)
            n = np.where((np.abs(xx) > 10) | (yy < -64), 1, n)
            n = np.where(yy > -5, 3 - (s[xx + 12] > .6), n)                                       # espuma no pé
            T[M.OY - 68:M.OY + 2, M.OX - 12:M.OX + 13] = np.dstack([np.array(AGUA)[np.clip(n, 0, 3)], np.full(n.shape, 255)])
            for a in (-14, 13):
                M.muro(T, a, a + 2, -62, 0, "liso", "obra", 1, borda=0)
        self.poe(1130, 884, f)
        self.barra |= (np.abs(self.xx - 1130) < 86) & (self.yy > 800) & (self.yy <= 884)

    def parapeito(self):
        for y in (984, 1052):
            def f(T):
                M.muro(T, -33, 34, -15, -10, "liso", "obra", 4, borda=1); M.muro(T, -33, 34, -10, 0, "tijolo", "obra", 2, 0, 2, 1)
                for a in (-33, 28):
                    M.muro(T, a, a + 7, -20, 0, "liso", "obra", 3, borda=2)
            self.poe(1130, y, f, (68, 6))

    def canto(self):
        """a tumba que ninguém fechou: laje do velho rei com a coroa, ossos de quem ficou, a parede de cantaria dele"""
        y = self.norte(430, 1310)
        self.poe(430, y, lambda T: (M.muro(T, -52, 53, -56, 0, "tijolo", "obra", 2, 12, 6, 2), M.pilastra(T, -46, -44, 1, 9, "obra"), M.pilastra(T, 46, -36, 1, 9, "obra"),
                                    M.muro(T, -20, 21, -46, -8, "liso", "obra", 4, 0, 5, 2), coroa(T, 0, -28, 2)), (104, 8))
        self.poe(430, y + 34, lambda T: (M.muro(T, -36, 37, -20, -5, "liso", "obra", 4, 0, 7, 2), M.muro(T, -36, 37, -5, 0, "liso", "obra", 1, 0, 7, 1), coroa(T, -14, -13, 1)), (74, 18))
        self.poe(500, 1352, lambda T: ossada(T, 0), None); self.poe(366, 1340, lambda T: ossada(T, 1), None)
        self.colchao(520, 1306, 2); self.lamp(500, 1310, False); self.lamp(352, 1310, raio=88)


def coroa(T, x, y, k):
    """a marca do velho rei: coroa de três pontas talhada na pedra"""
    d = ["#...#...#", "##.###.##", "#########", ".#######.", ".#.#.#.#.", ".#######."]
    for j, li in enumerate(d):
        for i, c in enumerate(li):
            if c == "#":
                q = np.s_[M.OY + y + (j - 3) * k:M.OY + y + (j - 2) * k, M.OX + x + (i - 4) * k:M.OX + x + (i - 3) * k]
                T[q][..., :3] = M.RAMPAS["obra"][1]
                T[q][-1:, ..., :3] = M.RAMPAS["obra"][0]


def ossada(T, k):
    r = np.random.default_rng(k)
    c = lambda n: M.RAMPAS["osso"][n]
    t = lambda a, b, l, n: P.trave(T, a, b, l, "osso", n)
    s = 1 - 2 * k
    for i in range(5):
        t((s * (2 + i * 4), -6 + i % 2), (s * (4 + i * 4), 0), 1.4, 3)                                   # costelas
    t((s * 1, -7), (s * 21, -5), 1.6, 3); t((s * 22, -3), (s * 34, 1), 2, 3); t((s * 21, -6), (s * 33, -7), 2, 2); t((s * 6, 3), (s * 16, 5), 1.6, 3)
    x = -s * 7
    yy, xx = np.mgrid[-11:1, -6:7]
    m = np.hypot(xx / 5.4, (yy + 6) / 5) < 1
    n = np.where((xx + yy) < -8, 4, np.where(xx > 2, 2, 3))
    Y, X = yy[m] + M.OY, xx[m] + x + M.OX
    T[Y, X, :3], T[Y, X, 3] = np.array(M.RAMPAS["osso"])[n[m]], 255
    for a in (-2, 2):
        T[M.OY - 6:M.OY - 4, M.OX + x + a - 1:M.OX + x + a + 1, :3] = (44, 36, 44)
    T[M.OY - 2, M.OX + x - 2:M.OX + x + 3, :3] = (70, 58, 62)


_m = None


def mina():
    global _m
    _m = _m or Lago()
    return _m


def exporta(pasta):
    m = mina()
    salva = lambda im, nome: Image.fromarray(im).save(os.path.join(pasta, "mina_lago_" + nome + ".png"), optimize=True)
    salva(np.clip(m.img, 0, 255).astype(np.uint8), "interior"); salva(m.vivo, "brilho"); salva(m.vivo_t, "brilho_tocado")
    x0, y0 = PONTOS["fundo"]
    todas = m.pecas + [dict(m.pedra, y=y0 + 1, oy=m.pedra["oy"] + 3)]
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
    for f, nome in zip(folha, ("pecas", "pecas_brilho", "pecas_tocado")):
        salva(f, nome)
    im, _b = Z.saco("deitado", 6)                                                          # o que se abre (sacos_lago na missão)
    Image.fromarray(L.empoa(im, .06, .6)).save(os.path.join(L.OUT, "saco.png"), optimize=True)
    b = D.barra(m)
    livre = (~b).reshape(H // CEL, CEL, W // CEL, CEL).mean((1, 3)) > .7
    passo8 = b.reshape(H // 8, 8, W // 8, 8).mean((1, 3)) >= .5
    ret = [[v * 8 for v in q] for q in D._faixas(passo8)] + [[x0 - 13, y0 - 6, 26, 12]]
    luzes = [[int(x), int(y), t, int(raio), e] for x, y, t, raio, e in m.luzes if (x, y) != (x0, y0 - 40)]
    laje = grava_laje(pasta, m, ret)
    json.dump({"cell": CEL, "size": [W, H], "grid": ["".join("01"[int(v)] for v in li) for li in livre], "mouth": [64, 51],
               "spots": {k: [x / CEL - 1, y / CEL - 1] for k, (x, y) in dict(PONTOS, laje=laje).items()}, "solid": ret, "pieces": lista, "lights": luzes, "generated_by": "tools/world/mina_lago_dentro.py"},
              open(os.path.join(pasta, "mina_lago_interior.json"), "w"), separators=(",", ":"))
    # anda-se da boca a cada ponto? corpo do jogador, 24 x 16 px
    passo = np.kron(passo8, np.ones((8, 8))) > 0
    passo[laje[1] - 25:laje[1] - 17, laje[0] - 45:laje[0] + 19] = True
    anda = ~nd.binary_dilation(passo, np.ones((17, 25)))
    lab, _n = nd.label(anda)
    d = lambda q: float(np.hypot(*(np.argwhere(lab == lab[H - 40, BOCA[0]]) - [q[1], q[0]]).T).min())
    print(len(lista), "peças;", len(luzes), "luzes;", len(ret), "caixas; px que faltam andar:", {k: round(d(q)) for k, q in PONTOS.items()})


def grava_laje(pasta, m, ret):
    """a laje rachada: a mesma pedra e as mesmas animações de mina_laje.py, espelhada, mais aberta (alargada a talhadeira) e com
    a coroa do velho rei. Devolve o ponto da frente dela"""
    import mina_laje as ML
    y = m.norte(LAJE_X, 510, 6)
    antes = ML.PEDRA
    ML.PEDRA = ML.PEDRA[:, ::-1].copy()
    ML.FOLGA = [13, 11, 8, 5.2, 2.6, 0.8, 0]
    oy, ox = M.OY, M.OX
    M.OY, M.OX = ML.OY, ML.OX
    M.RAMPAS["obra"], guarda = [tuple(int(v * .7) for v in c) for c in M.RAMPAS["obra"]], M.RAMPAS["obra"]
    q = ML.PEDRA[..., 3].copy()
    coroa(ML.PEDRA, 15, -13, 1)
    ML.PEDRA[..., 3] = q
    M.RAMPAS["obra"], M.OY, M.OX = guarda, oy, ox
    ML.LUGAR = (LAJE_X, y)
    ML.BEBE = (LAJE_X + 34, y + 15)
    ML.FIO = [(LAJE_X + 2, y + 1), (LAJE_X + 10, y + 7), (LAJE_X + 22, y + 11), ML.BEBE, (LAJE_X + 48, y + 18), (LAJE_X + 60, y + 24), RIACHO[0], (RIACHO[0][0] + 14, RIACHO[0][1] + 5)]
    with tempfile.TemporaryDirectory() as tmp:
        ML.INTERIOR = tmp
        Image.fromarray(np.clip(m.img, 0, 255).astype(np.uint8)).save(os.path.join(tmp, "mina_interior.png"))
        so_rocha = [[v * 8 for v in q] for q in D._faixas((~m.pisa).reshape(H // 8, 8, W // 8, 8).mean((1, 3)) >= .5)]
        json.dump({"solid": so_rocha}, open(os.path.join(tmp, "mina_interior.json"), "w"))
        ML.grava(tmp)
        for n in ("laje", "laje_brilho", "fio", "fio_brilho"):
            shutil.copy(os.path.join(tmp, "mina_%s.png" % n), os.path.join(pasta, "mina_lago_%s.png" % n))
        j = json.load(open(os.path.join(tmp, "mina_laje.json")))
    j.update(fechada=["lago_mina_fechada"], morcego={"raio": 80, "tag": "viu:mina_lago_morcego"}, generated_by="tools/world/mina_lago_dentro.py")
    j["luz"].update(raio=130, energia=[round(v * 1.7, 3) for v in j["luz"]["energia"]])
    json.dump(j, open(os.path.join(pasta, "mina_lago_laje.json"), "w"))
    ML.PEDRA = antes
    return LAJE_X - 13 + 26, y + 20


LAJE_X = 640


# ─── prévia: monta pelo que foi gravado, com as luzes de MineInterior ─────────
def cena(pasta, gente=(), dormindo=True):
    le = lambda n: np.array(Image.open(os.path.join(pasta, "mina_lago_%s.png" % n)).convert("RGBA"))
    j, lj = (json.load(open(os.path.join(pasta, "mina_lago_%s.json" % n))) for n in ("interior", "laje"))
    arte = Image.fromarray(le("interior"))
    luz = Image.fromarray(le("brilho"))
    arte.alpha_composite(Image.fromarray(le("fio")), tuple(lj["fio"]["pos"]))
    cw, ch = lj["fio"]["brilho"]["cell"]
    luz.alpha_composite(Image.fromarray(le("fio_brilho")[:, cw * 5:cw * 6]), tuple(lj["fio"]["brilho"]["pos"]))
    fp, fl = Image.fromarray(le("pecas")), Image.fromarray(le("pecas_brilho"))
    ordem = [(p["pos"][1], fp.crop((p["rect"][0], p["rect"][1], p["rect"][0] + p["rect"][2], p["rect"][1] + p["rect"][3])),
              fl.crop((p["rect"][0], p["rect"][1], p["rect"][0] + p["rect"][2], p["rect"][1] + p["rect"][3])), p["pos"][0] + p["offset"][0], p["pos"][1] + p["offset"][1]) for p in j["pieces"]]
    (cw, ch), (ax, ay) = lj["cell"], lj["anchor"]
    ordem.append((lj["pos"][1], Image.fromarray(le("laje")[:, :cw]), Image.fromarray(le("laje_brilho")[:, :cw]), lj["pos"][0] - ax, lj["pos"][1] - ay))
    for im, x, y in gente:
        ordem.append((y, im, Image.new("RGBA", im.size), x - im.width // 2, y - im.height + 16))
    for _y, im, lz, x, y in sorted(ordem, key=lambda q: q[0]):
        arte.alpha_composite(im, (x, y))
        a = np.array(luz.crop((x, y, x + im.width, y + im.height)))                                    # a peça tapa o brilho de trás
        a[np.array(im)[..., 3] > 0] = 0
        luz.paste(Image.fromarray(a), (x, y))
        luz.alpha_composite(lz, (x, y))
    todas = j["lights"] + [[lj["pos"][0], lj["pos"][1] - 14, "fluxo", lj["luz"]["raio"], lj["luz"]["energia"][0]], [PONTOS["fundo"][0], PONTOS["fundo"][1] - 40, "fluxo", 190, .55]]
    return arte.convert("RGB"), luz, todas


def ilumina(arte, brilho, luzes, ambiente):
    cor = {"fogo": (1.0, .74, .46), "fluxo": (.42, .68, 1.0), "tocha": (1.0, .66, .36)}
    a = np.asarray(arte, float)
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    s = np.zeros(a.shape) + ambiente
    for x, y, t, raio, e in luzes:
        k = np.clip(1 - np.hypot(xx - x, yy - y) / raio, 0, 1)
        k = np.array([0, .07, .17, .31, .50, .74, 1.])[np.digitize(k, (.02, .12, .28, .46, .64, .82))]      # os degraus de NightLights
        s += k[..., None] * np.array(cor[t]) * e
    b = np.asarray(brilho, float)
    v = b[..., 3:] / 255
    return Image.fromarray(np.clip(a * s * (1 - v) + b[..., :3] * v, 0, 255).astype(np.uint8))


def previa(pasta, saida):
    from PIL import ImageDraw, ImageFont
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "sprites"))
    import amanda_gente_previa as V
    V.QUEM["eu"] = ("dude", {"pele": "clara", "olhos": "castanho", "cor_cabelo": "castanho", "cor_roupa": "azul"}, ["dude", "equip/hair_dude_curto"])
    gente = [(V.tira("eu", "idle_" + w), x, y) for x, y, w in ((2100, 1420, "up"), (2076, 1020, "up_right"), (1214, 1016, "left"), (590, 534, "up_right"), (440, 1372, "up"))]
    arte, brilho, luzes = cena(pasta, gente)
    tochas = [[x, y - 10, "tocha", 115, 1.15] for _i, x, y in gente]
    planta = ilumina(arte, brilho, luzes + tochas, .45).crop((0, 110, W, H))
    jogo = ilumina(arte, brilho, luzes + tochas, 0.)
    o = Image.new("RGB", (W + 40, planta.height + 1010), (30, 30, 38))
    d, f = ImageDraw.Draw(o), ImageFont.truetype("DejaVuSans.ttf", 30)
    d.text((20, 12), "Mina do lago por dentro: planta inteira, luzes do jogo (a pedra escura foi clareada um pouco para se ver a planta)", fill=(240, 238, 230), font=f)
    o.paste(planta, (20, 60))
    y = planta.height + 90
    d.text((20, y), "A laje, 3x, como no jogo", fill=(240, 238, 230), font=f); d.text((1310, y), "O depósito, 2x", fill=(240, 238, 230), font=f)
    o.paste(jogo.crop((440, 400, 860, 670)).resize((1260, 810), 0), (20, y + 50))
    o.paste(jogo.crop((1770, 790, 2400, 1195)).resize((1260, 810), 0), (1310, y + 50))
    o.save(saida)


if __name__ == "__main__":
    PASTA = os.path.join(os.path.dirname(M.PACK), "interior")
    if sys.argv[1:2] == ["previa"]:
        previa(PASTA, sys.argv[2])
    else:
        exporta(sys.argv[1] if len(sys.argv) > 1 else PASTA)
