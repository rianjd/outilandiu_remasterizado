#!/usr/bin/env python3
"""Pontos de interesse feitos por gente, na mesma máquina das ruínas (ruinas.py): mapa de altura
por semente, sem peça repetida. Pedra, sombra, entulho e capim vêm de lá; aqui entram a rocha
cortada, a terra batida, a madeira e o pano (texturas de pack_modelos.py, nas cores do pack).

  pedreira     morro cortado em degraus, blocos de cantaria soltos, guindaste e carroça
  acampamento  barracas de lona ou pele, abrigo de galho, roda de fogo, tronco de sentar
  fazenda      sulcos tortos tomados pelo mato, cerca caída, alicerce do rancho
  mirante      varanda de pedra na beira da água, mureta inteira, banco
  santuario    estrado redondo, pedras em pé e trilha de lajes que serpenteia até ele

Uso: import pontos; pontos.Ponto("pedreira", bioma, semente).pinta()
"""
import math

import numpy as np
from scipy import ndimage as nd

import pack_modelos as M
import ruinas as R

ROCHA = R.ROCHA
TERRA = {"grass": ["60463f", "7a5c4b", "93735a", "a88a6a"], "rock": ["4a4144", "5e5353", "736663", "887a73"],
         "hills": ["5c4538", "785a44", "947354", "ac8c66"], "snow": ["5c5a66", "787a86", "9a9fac", "b8c0cc"],
         "forest": ["3e3530", "54463a", "6a5945", "806c52"], "desert": ["a8744c", "bf8a5a", "d09e6a", "dfb27e"],
         "meadow": ["5e463c", "7c5e49", "967757", "ab8f69"], "darkwood": ["332d30", "463d3c", "5b4f48", "706254"],
         "cursed": ["383139", "4b414a", "5f535a", "746770"], "redland": ["5a3029", "7a4334", "965843", "b07056"],
         "ash": ["37343a", "4b464b", "605a5d", "777072"], "swamp": ["3a3429", "4f4836", "655c44", "7b7154"]}


def rampa(cores):
    return np.array([R.cor(c) for c in cores], np.uint8)


def trave(T, a, b, larg, cor, base):
    """viga de pack_modelos em medidas quebradas"""
    M.trave(T, *(tuple(int(round(v)) for v in q) for q in (a, b)), max(2, int(round(larg))), cor, base)


class Ponto(R.Ruina):
    def __init__(self, tipo, bioma, semente):
        self.vivas, self.pisado, self.gasto, self.cortada, self.semente = [], [], None, False, semente
        R.PLANTAS[tipo] = PONTOS[tipo]
        super().__init__(tipo, bioma, semente)

    # um ponto não desabou: nada de queda nem rombo, só o que a planta pedir
    def queda(self):
        z = lambda v, t: np.full((self.H_, self.W), v, t)
        self.rumo, self.fica = np.array([0., 1.]), z(1., float)
        self.terra, self.trilha, self.trilha_m = z(-1, np.int8), z(0, np.int8), z(False, bool)
        self.fila, self.brejo, self.cinza = z(False, bool), z(False, bool), z(-1, np.int8)
        r = self.rng
        a, b = self.xx.astype(float), self.yy.astype(float)
        ff, fb = M.facetas(a, b, 21, int(r.integers(1, 90)), .8)
        n = (np.sin(ff * 78.2) * 43758.5) % 1
        self.face = np.where(fb < 1.2, -2, np.select([n < .22, n > .74], [-1, 1], 0))      # lascas da rocha (z, u)
        self.cunha = np.zeros(self.W, bool)

    def pinta(self):
        CEU, camadas = super().pinta()
        if self.cortada:                                   # a frente da pedreira é bloco sobre bloco
            import rocha
            rocha.refaz(self, CEU, camadas, rampa(self.b["cor"]), self.semente, (17, 38))
        return CEU, camadas

    def brecha(self):
        self.mat[self.alt == 0] = R.NADA

    # ─── pedra ───────────────────────────────────────────────────────────────
    def degraus(self, cx, cy, larg, passos):
        """morro ao norte cortado em degraus que abrem para o sul; cada frente anda em
        mordidas do tamanho dos blocos que saíram"""
        self.cortada = True
        r, xx, yy = self.rng, self.xx - R.MARGEM - cx, self.yy - R.MARGEM - cy
        h, fundo, x = np.zeros_like(self.alt), 0, np.arange(self.W) - R.MARGEM - cx
        for i, (alt, prof) in enumerate(passos):
            meia = larg / 2 * (1 - i * .13)
            arco = -np.sqrt(np.maximum(0, 1 - (x / meia) ** 2)) * meia * .42 + meia * .16
            corte, k = np.zeros(self.W), 0
            while k < self.W:                              # mordidas de 14 a 42 px, cada uma com seu recuo
                w = int(r.integers(14, 43))
                corte[k:k + w] = r.integers(-9, 10)
                k += w
            frente = arco - fundo + corte
            tras = arco - fundo - prof * 2.1
            dentro = (np.abs(xx) < meia - 8 * R.macio(r, xx.shape, 12)) & (yy < frente[None]) & (yy > tras[None] - 26 * R.macio(r, xx.shape, 16))
            ponta = np.clip((meia - np.abs(xx)) / 46, 0, 1)      # o morro morre nas duas pontas
            q = np.round(alt * np.minimum(1, ponta * 1.4 + (R.macio(r, xx.shape, 15) - .5) * .5) / 6).astype(int) * 6
            h = np.where(dentro, h + np.maximum(q, 0), h)
            fundo += prof
        m = h > 4
        h = np.where(m, h + np.round((R.macio(r, h.shape, 7) - .5) * 4).astype(int), 0)
        self.alt[m], self.mat[m], self.inteiro[m] = h[m], ROCHA, h[m] + 9
        self.u[m] = self.xx[m]
        f, b = M.facetas(self.xx.astype(float), self.yy.astype(float), 17, int(r.integers(1, 90)))
        self.tom[m] = np.where(b < 1.1, 3, 4 + ((np.sin(f * 12.9) * 43758.5) % 1 > .72))[m]
        self.cunha = np.isin(np.arange(self.W), np.cumsum(r.integers(6, 15, self.W // 6)))      # marcas da cunha

    def cantaria(self, x, y, w, d, h, ang):
        """bloco cortado: caixa girada, quinas claras e um canto lascado"""
        dx, dy = self.xx - R.MARGEM - x, (self.yy - R.MARGEM - y) / .85
        a, b = dx * math.cos(ang) + dy * math.sin(ang), -dx * math.sin(ang) + dy * math.cos(ang)
        todo = (np.abs(a) < w / 2) & (np.abs(b) < d / 2)
        m = todo & (np.abs(a) / w + np.abs(b) / d < self.rng.uniform(.84, .97)) & (self.alt < 4)
        if m.sum() < todo.sum() * .8:
            return
        self.alt[m], self.mat[m] = h, R.BLOCO
        self.tom[m] = np.where((a < 1.5 - w / 2) | (b < 1.5 - d / 2), 5, 4)[m]
        self.u[m], self.nx[m], self.furo1[m] = (a < -w * .3)[m], 0, 0

    def menir(self, x, y, larg, alto):
        """pedra em pé, mais fina no alto"""
        r = self.rng
        dx, dy = self.xx - R.MARGEM - x, (self.yy - R.MARGEM - y) * 1.5
        d = np.hypot(dx, dy) / (larg / 2) + (R.macio(r, dx.shape, 5) - .5) * .3
        m = (d < 1) & (self.alt < 8)
        h = np.round(alto * np.clip(1.25 - d ** 2 * .5 - np.abs(dx - r.uniform(-3, 3)) / larg * .5, .3, 1)).astype(int)
        self.alt[m], self.mat[m], self.tom[m], self.inteiro[m] = h[m], ROCHA, 5, h[m]
        self.u[m], self.nx[m] = self.xx[m], (np.clip(dx / larg * 2, -1, 1) * .8)[m]

    def estrado(self, x, y, raio, alto):
        """degrau redondo de pedra"""
        d = np.hypot(self.xx - R.MARGEM - x, (self.yy - R.MARGEM - y) / .8) + (R.macio(self.rng, self.xx.shape, 9) - .5) * 2
        m = d < raio
        self.piso |= m
        self.alt[m], self.mat[m], self.u[m], self.inteiro[m] = alto, R.PISO, self.xx[m], alto

    def aterro(self, alto):
        """firma o piso: onde falta laje aparece terra, não o que está embaixo"""
        self.alt[self.piso], self.mat[self.piso], self.u[self.piso] = alto, R.PISO, self.xx[self.piso]

    def pes(self):
        """px do chão sob o que foi montado: o pé de cada coluna com 12 px ou mais de altura"""
        pe_ = np.zeros((self.H_, self.W), bool)
        for y, im, x0, y0, pe in self.vivas:
            cheio = im[..., 3] > 0
            chao = im.shape[0] - 1 - cheio[::-1].argmax(0)
            v = (cheio.sum(0) >= 12) & (chao >= im.shape[0] - 1 - pe)
            for x in np.nonzero(v)[0]:
                pe_[y0 + chao[x] - 9:y0 + chao[x] + 1, x0 + x] = True
        return pe_

    def em_pe(self):
        return super().em_pe() | self.pes()

    def solidos(self):
        """os da pedra e os do que foi montado"""
        out, pe_ = super().solidos(), self.pes()
        h, w = self.H_ // R.T, self.W // R.T
        n = pe_[:h * R.T, :w * R.T].reshape(h, R.T, w, R.T).sum((1, 3))
        cx, cy = self.centro()
        return out + [q for q in ([int(x) - cx // R.T, int(y) - cy // R.T] for y, x in np.argwhere(n >= 50)) if q not in out]

    def arvore(self, solid):
        return None

    # ─── chão ────────────────────────────────────────────────────────────────
    def batido(self, x, y, rx, ry, forca=1.):
        """terra pisada que se perde no capim"""
        d = np.hypot((self.xx - R.MARGEM - x) / rx, (self.yy - R.MARGEM - y) / ry)
        v = np.clip((1.15 - d) * forca + (R.macio(self.rng, d.shape, 24) - .5) * .5, 0, 1)
        self.gasto = v if self.gasto is None else np.maximum(self.gasto, v)
        self.pisa(x, y, min(rx, ry) * .45)

    def pisa(self, x, y, raio):
        """onde se anda muito: a terra fica limpa"""
        self.pisado.append((R.MARGEM + x, R.MARGEM + y, raio))

    def sulcos(self, x, y, w, h, ang):
        """lavoura velha: sulcos que entortam, falham e somem no mato"""
        r = self.rng
        dx, dy = self.xx - R.MARGEM - x, (self.yy - R.MARGEM - y) / .8
        a, b = dx * math.cos(ang) + dy * math.sin(ang), -dx * math.sin(ang) + dy * math.cos(ang)
        b = b + 9 * np.sin(a / 61 + r.uniform(0, 6)) + (R.macio(r, a.shape, 26) - .5) * 11
        beira = np.hypot(np.abs(a / w) ** 1.6, np.abs(b / h) ** 1.6) + (R.macio(r, a.shape, 24) - .5) * .5
        falha = r.random(400)[np.floor(b / 13).astype(int) % 400] * 60
        vivo = (beira < .92) & (R.macio(r, a.shape, 30) + np.sin(a / 23 + falha) * .16 > .37)
        k = b % 13
        self.terra = np.where(vivo & (k < 11), np.select([k < 2, k < 5, k < 8.5], [3, 2, 1], 0), self.terra).astype(np.int8)
        self.fila, self.brejo = vivo & (k > 11), (beira < 1.) & ~vivo

    def caminho(self, pts, larg):
        """trilha de lajes soltas por uma linha curva"""
        p, r, k = M.curva([[a, b, 0] for a, b in pts], 1.)[:, :2] + R.MARGEM, self.rng, 0.
        while k < len(p):
            x, y = p[int(k)]
            self.lajota(x + r.uniform(-1, 1) * larg, y + r.uniform(-3, 3), r.uniform(6, 11), r.uniform(4.5, 8))
            k += r.uniform(8, 14)

    def lajota(self, x, y, rx, ry):
        r = self.rng
        dx, dy = self.xx - x, self.yy - y
        a, raio = np.arctan2(dy / ry, dx / rx), np.hypot(dx / rx, dy / ry)
        quina = 1 - .22 * np.abs(np.sin((a[..., None] - np.sort(r.uniform(0, 2 * math.pi, 6))) * 1.5)).min(-1) * r.uniform(.6, 1.4)
        m, k = (raio < quina) & ~self.trilha_m, int(r.integers(3, 5))
        self.trilha[m] = np.where(raio > quina - .22, np.where(dx + dy < 0, k + 1, k - 2), k)[m]
        self.trilha_m |= nd.binary_dilation(m, iterations=1)

    def lajes(self, chao, rampa_, mato, limpa, capas):
        super().lajes(chao, rampa_, mato, limpa, capas)
        t = (self.terra >= 0) & (chao[..., 3] == 0)
        chao[t, :3], chao[t, 3] = rampa(TERRA[self.bioma])[self.terra[t]], 255
        if self.gasto is not None:
            import terra_gasta
            g = terra_gasta.terra_gasta(self.gasto, self.bioma, self.semente, self.pisado)
            v = (g[..., 3] > 0) & (chao[..., 3] < 255)
            chao[v] = np.where((chao[v][:, 3:] > 0) & [True, True, True, False], g[v] * .72, g[v]).astype(np.uint8)      # sombra na terra
        for n, cores in ((self.trilha, rampa_), (self.cinza + 1, rampa(["000000", "4a4348", "2e272e"]))):
            m = n > 0
            chao[m, :3], chao[m, 3] = cores[np.clip(n[m], 0, len(cores) - 1)], 255

    # ─── madeira e pano: desenhados à parte e postos na fileira do pé ────────
    def monta(self, x, y, desenha, pe=6):
        """desenha(T) numa tela de pack_modelos com a base em (0, 0); vira peça com sombra em (x, y)"""
        T = M.tela(420, 210, 300)
        desenha(T)
        ys, xs = np.nonzero(T[..., 3])
        c = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        x, y = R.MARGEM + int(x), R.MARGEM + int(y)
        self.vivas.append((y, T[c].copy(), x + int(xs.min()) - 210, y + int(ys.min()) - 300, pe))

    def peca(self, x, y, folha, vid, pedra=False):
        """objeto pronto de images/pack; pedra = na cor da pedra do bioma"""
        M.RAMPAS["ponto"] = [R.cor(c) for c in self.b["cor"]]
        self.monta(x, y, lambda T: M.pecapack(T, (0, 0), folha, vid, "ponto" if pedra else None))

    def urna_velha(self, x, y):
        """urna de pack_vila que o tempo comeu: pedra do bioma, torta, boca quebrada, trinca, musgo e
        capim no lugar da planta cuidada. O pé fica inteiro (é a colisão)"""
        r, mato = np.random.default_rng(self.semente + 7), rampa(self.b["mato"])
        M.RAMPAS["ponto"] = [R.cor(c) for c in self.b["cor"]]

        def desenha(T):
            tela = np.zeros_like(T)
            M.pecapack(tela, (0, 0), "vila", "vaso_urna")
            verde = tela[..., 1].astype(int) > tela[..., 0].astype(int) + 6
            tela[verde] = 0
            ys, xs = np.nonzero(tela[..., 3])
            y0, y1, x0, x1 = ys.min() - 6, ys.max() + 1, xs.min() - 6, xs.max() + 7
            im = M.degrau_pedra(tela[y0:y1, x0:x1].copy(), "ponto")
            h, w = im.shape[:2]
            yy, xx = np.mgrid[:h, :w]
            lado = int(r.choice([-1, 1]))
            boca = 6 + h * r.uniform(.02, .1) + lado * (xx - w / 2) * r.uniform(.25, .5) + (R.macio(r, (h, w), 4)[0][None] - .5) * 5
            im[(yy < boca) & (yy < h * .4)] = 0                       # a boca caiu mais de um lado
            cheio = im[..., 3] > 0
            tom = np.round((R.macio(r, (h, w), 5) - .8) * 2.2).astype(int)
            esc = np.where(cheio & (tom < -1), .9, 1.)                 # manchas de umidade
            tx = w / 2 + np.cumsum(r.integers(-1, 2, h)) + lado * 2
            esc[cheio & (np.abs(xx - tx[:, None]) < .6) & (yy > h * .2) & (yy < h * .6)] = .68      # trinca
            im[..., :3] = (im[..., :3] * esc[..., None]).astype(np.uint8)
            cima = cheio & ~np.roll(cheio, 1, 0)
            for k in range(1, 4):                                      # musgo escorre das quinas de cima e do pé
                cima |= cheio & np.roll(cima, 1, 0) & (R.macio(r, (h, w), 4) > .55 + k * .08)
            pe = cheio & (yy > h - 7 * R.macio(r, (h, w), 5))
            musgo = cheio & ((cima & (R.macio(r, (h, w), 6) > .5)) | pe)
            im[musgo, :3] = mato[np.clip((R.macio(r, (h, w), 3) * len(mato)).astype(int), 0, len(mato) - 1)][musgo]
            topo = np.where(cheio.any(0), cheio.argmax(0), h)
            for i in np.nonzero(topo < h * .45)[0]:                    # fios de capim nascidos na boca
                if r.random() < .45:
                    k = int(r.integers(2, 6))
                    im[max(0, topo[i] - k):topo[i] + 1, i] = (*mato[int(r.integers(len(mato)))], 255)
            for i in range(h):                                         # torta: o alto pende, o pé não sai do lugar
                im[i] = np.roll(im[i], int(round(lado * max(0, h * .72 - i) * .16)), 0)
            c = T[y0:y1, x0:x1]
            c[im[..., 3] > 0] = im[im[..., 3] > 0]
        self.monta(x, y, desenha)

    def zorra(self, x, y, lado):
        """trenó de toras com um bloco em cima"""
        r = self.rng
        w, bw, bh = int(r.integers(38, 50)), int(r.integers(20, 28)), int(r.integers(11, 16))

        def f(T):
            for y0 in (-11, 0):
                trave(T, (-w / 2, y0), (w / 2, y0), 5, "casca", 2 + (y0 == 0))
            for a in (-.3, .28):
                trave(T, (a * w, -14), (a * w + 2, 1), 4, "viga_escura", 3)
            self.caixa(T, int(r.integers(-5, 6)) - bw // 2, -13 - bh, bw, 9, bh)
            trave(T, (lado * w / 2, -5), (lado * (w / 2 + 16), 2), 2, "junco", 2)
        self.monta(x, y, f, 7)

    def caixa(self, T, x, y, w, topo, alto):
        """bloco de pedra visto de frente"""
        yy, xx = np.mgrid[y:y + alto + topo, x:x + w]
        n = np.where(yy < y + topo, 4 + (xx < x + 2), 2 + (xx < x + 2)) - (xx > x + w - 3)
        T[M.OY + yy, M.OX + xx] = np.dstack([rampa(self.b["cor"])[np.clip(n, 0, 5)], np.full(n.shape, 255)])

    def capim(self, camadas, chao, mato, CEU):
        nova = lambda: np.zeros((self.H_ + CEU, self.W, 4), np.uint8)
        for base, im, x, y, pe in self.vivas:
            h, w = im.shape[:2]
            cheio = im[..., 3] > 0
            chega = np.where(cheio.any(0), h - 1 - cheio[::-1].argmax(0), -1)
            m = np.zeros((self.H_, self.W), bool)              # sombra: o pé de cada coluna, para a direita
            for X in np.nonzero(chega >= h - 1 - pe)[0]:
                for dx in range(9):
                    Y0 = y + chega[X] - 2
                    m[max(0, Y0):Y0 + 6 - abs(dx - 3) // 2, min(self.W - 1, x + X + dx)] = True
            v = m & (chao[..., 3] == 0)
            chao[v] = R.SOMBRA
            v = m & (chao[..., 3] == 255)
            chao[v, :3] = (chao[v, :3] * .72 + np.array(R.SOMBRA[:3]) * .2).astype(np.uint8)
            c = camadas.setdefault((base - 1) // R.ORDEM, nova())
            c[CEU + y:CEU + y + h, x:x + w][cheio] = im[cheio]
        super().capim(camadas, chao, mato, CEU)
        # o mato tomou a roça: nas falhas e em cima da fileira
        d = np.where(self.fila, .012, np.where(self.brejo, .011, 0)) * (self.alt == 0)
        r = self.rng
        for y, x in sorted(zip(*np.nonzero(r.random(d.shape) < d))):
            q = R.TUFOS[int(r.integers(len(R.TUFOS)))]
            q = q[:, ::-1] if r.random() < .5 else q
            h, w = q.shape
            a = camadas.setdefault(y // R.ORDEM, nova())[CEU + y + 2 - h:CEU + y + 2, x - w // 2:x - w // 2 + w]
            a[q >= 0, :3], a[q >= 0, 3] = mato[np.minimum(q[q >= 0], 3)], 255

    def barraca(self, x, y, w, h, fundo, cor):
        """lona sobre uma cumeeira torta: duas águas remendadas, boca escura e estais presos no chão"""
        r = self.rng
        pico, cai = r.uniform(-.14, .14) * w, r.uniform(.42, .6)
        perfil = [[-w / 2, 0], [pico - w * cai * .5, h * r.uniform(.40, .5)], [pico, h], [pico + w * cai * .5, h * r.uniform(.40, .5)], [w / 2, 0]]
        perfil = [[int(a), int(b)] for a, b in perfil]
        boca = r.uniform(.24, .34) * w

        def f(T):
            for s in (-1, 1):
                e = s * (w / 2 + r.uniform(9, 17))
                trave(T, (int(pico + s * w * .24), int(-h * .5)), (int(e), int(r.integers(1, 5))), 1.4, "junco", 2)
                trave(T, (int(e), -3), (int(e + s * 2), 5), 3, "viga_escura", 2)
            trave(T, (int(pico), -h - fundo - 7), (int(pico), -h - fundo + 10), 4, "viga_escura", 2)
            M.cobertura(T, (0, 0), perfil, fundo, cor, 2, "viga_escura", {"mat": "liso", "cor": cor, "base": 1}, 2, "couro", 3)
            yy, xx = np.mgrid[-h:3, -int(w) // 2:int(w) // 2]
            abre = np.clip(1 + yy / (h * .86), 0, 1) ** .8
            meio = pico * (-yy / h)
            v = (np.abs(xx - meio) < boca * abre * (1 + .08 * np.sin(yy / 5.))) & (yy < 1)
            M.grava(T, 0, 0, xx, yy, v, "brasa", np.where(yy < -h * .3, 0, 1))
            M.grava(T, 0, 0, xx, yy, v & (xx < meio - boca * abre * .45), cor, 3 - ((xx + yy // 9) % 6 == 0) * 1)      # aba dobrada
            trave(T, (int(pico), -h - 6), (int(pico) + int(r.integers(-1, 2)), 2), 4, "viga_escura", 2)
        self.monta(x, y, f, 8)

    def galhos(self, x, y, w, h):
        """abrigo de galho: ramos e folhagem seca encostados dos dois lados de uma cumeeira de tora"""
        r = self.rng
        pico, fundo = int(r.uniform(-.12, .12) * w), int(r.integers(20, 30))
        perfil = [[-w // 2, 0], [int(pico - w * .22), int(h * r.uniform(.5, .62))], [pico, h], [int(pico + w * .22), int(h * r.uniform(.5, .62))], [w // 2, 0]]

        def f(T):
            M.cobertura(T, (0, 0), perfil, fundo, "gravetos", 2, "viga_escura", {"mat": "liso", "cor": "brasa", "base": 0}, 2, "feixes", 3)
            for k in range(int(w / 3.4)):                      # ramos por cima, da cumeeira ao chão
                s_, c = int(r.choice([-1, 1])), r.uniform(0, fundo)
                a = r.uniform(.25, 1.)
                trave(T, (pico + s_ * r.uniform(-6, 4), -h - c - r.uniform(0, 7)), (pico + (s_ * w / 2 - pico) * a, -h * (1 - a) - c + r.uniform(0, 4)),
                      r.uniform(2, 3), str(r.choice(["casca", "gravetos", "viga_escura"])), int(r.integers(1, 4)))
            mato = rampa(self.b["mato"])
            for k in range(int(w / 7)):                        # folhagem jogada por cima
                q = R.TUFOS[int(r.integers(len(R.TUFOS)))]
                s_, a, c = int(r.choice([-1, 1])), r.uniform(.1, .9), r.uniform(2, fundo)
                X0, Y0 = int(pico + (s_ * w / 2 - pico) * a), int(-h * (1 - a) - c + 4)
                Y, X = np.nonzero(q >= 0)
                T[M.OY + Y0 + Y - q.shape[0], M.OX + X0 + X - q.shape[1] // 2] = np.c_[mato[np.minimum(q[Y, X], 3)], np.full(len(Y), 255)]
            for s_ in (-1, 1):                                 # forquilha da boca
                trave(T, (pico + s_ * 5, -h - 9), (pico - s_ * w * .3, 1), 4, "casca", 2)
        self.monta(x, y, f, 6)

    def fogo(self, x, y, raio):
        """roda de fogo: pedras desiguais, cinza e lenha queimada"""
        r = self.rng
        self.pisa(x, y, raio * 1.7)
        d = np.hypot(self.xx - R.MARGEM - x, (self.yy - R.MARGEM - y) / .72) + (R.macio(r, self.xx.shape, 5) - .5) * 6
        self.cinza[d < raio], self.cinza[d < raio * .55] = 0, 1
        a = 0.
        while a < 2 * math.pi - .2:
            tam = r.uniform(3.2, 5.8)
            self.bloco(R.MARGEM + x + math.cos(a) * raio, R.MARGEM + y + math.sin(a) * raio * .72, tam)
            a += tam * 1.9 / raio

        def f(T):
            for _ in range(int(r.integers(3, 6))):
                q, c = r.uniform(0, math.pi), r.uniform(6, raio * .8)
                trave(T, (int(-math.cos(q) * c), int(-3 - math.sin(q) * c * .5)), (int(math.cos(q) * c) + 1, int(-3 + math.sin(q) * c * .5)),
                        r.uniform(3, 4.4), "viga_escura", int(r.integers(0, 2)))
        self.monta(x, y, f, 30)

    def tora(self, x, y, comp, ang, larg=8):
        r = self.rng

        def f(T):
            dx, dy = math.cos(ang) * comp / 2, math.sin(ang) * comp / 2
            for _ in range(int(comp / 14)):                    # toco de galho
                k = r.uniform(-.8, .8)
                trave(T, (int(k * dx), int(k * dy) - larg // 2), (int(k * dx + r.uniform(-3, 3)), int(k * dy) - larg - 2), 3, "casca", 3)
            trave(T, (int(-dx), int(-dy) - larg // 2), (int(dx), int(dy) - larg // 2), larg, "casca", 2)
            yy, xx = np.mgrid[-larg:larg + 1, -larg:larg + 1]
            q, s = np.hypot(xx / .62, yy), 1 if dy >= -.1 else -1
            M.grava(T, int(s * dx), int(s * dy) - larg // 2, xx, yy, q < larg / 2 + .4, "madeira", np.where(q > larg / 2 - .8, 1, np.where(q.astype(int) % 2 == 0, 4, 3)))
        self.monta(x, y, f, 12)

    def cerca(self, pts, some=.2):
        """mourões de altura própria ao longo de uma linha; travessa inteira, caída de um lado ou no chão"""
        r = self.rng
        p, q, k = M.curva([[a, b, 0] for a, b in pts], 1.)[:, :2], [], 0.
        while k < len(p):
            q.append((p[int(k)] + r.uniform(-1.5, 1.5, 2), r.uniform(15, 23), r.uniform(-3, 3), r.random() < some))
            k += r.uniform(24, 38)
        for (a, ha, ta, ca), (b, hb, tb, cb) in zip(q, q[1:]):
            y, dx, dy = int(max(a[1], b[1])), b[0] - a[0], b[1] - a[1]
            for alto in (.82, .42):
                sorte, cor = r.random(), str(r.choice(["casca", "casca", "gravetos"]))
                if sorte < .24 or (ca and cb):
                    continue
                za, zb = (0 if ca else ha * alto), (0 if cb else hb * alto)
                if sorte < .42:                                # soltou de um lado
                    za, zb = (za, -2) if r.random() < .5 else (-2, zb)
                self.monta(a[0], y, lambda T: trave(T, (0, int(a[1] - y - za)), (int(dx) + 1, int(a[1] - y + dy - zb)), 3, cor, 2), 1)
        for a, h, t, caiu in q:
            if caiu:
                g = r.uniform(-.5, .5)
                self.monta(a[0], a[1], lambda T: trave(T, (0, 0), (int(math.cos(g) * h * 1.3), int(math.sin(g) * h)), 5, "casca", 2), 5)
            else:
                self.monta(a[0], a[1] + 1, lambda T: (trave(T, (int(t), int(-h)), (0, 1), 5, "casca", 2),
                                                      trave(T, (int(t) - 2, int(-h)), (int(t) + 3, int(-h)), 2, "madeira", 4)), 2)

    def guindaste(self, x, y, lado):
        """tripé de toras com braço, corda e o último bloco pendurado"""
        r = self.rng
        h, b = int(r.integers(58, 74)), int(r.integers(34, 48)) * lado
        bw, bh, g = int(r.integers(16, 22)), int(r.integers(10, 15)), b - lado * 2

        def f(T):
            trave(T, (0, -h), (-14 * lado, -10), 4, "viga_escura", 1)
            trave(T, (2 * lado, -h), (12 * lado, 2), 5, "casca", 2)
            trave(T, (0, -h), (-9 * lado, 4), 5, "casca", 2)
            trave(T, (-int(b * .5), -h + 12), (b, -h - 12), 5, "casca", 3)
            trave(T, (-3 * lado, -h + 2), (4 * lado, -h + 8), 2, "junco", 2)
            trave(T, (g, -h - 8), (g, -26), 1.6, "junco", 2)
            for s in (-1, 1):
                trave(T, (g, -28), (g + s * bw // 2, -20), 1.6, "junco", 1)
            self.caixa(T, g - bw // 2, -20, bw, 7, bh)
        self.monta(x, y, f, 5)


# ─── plantas ─────────────────────────────────────────────────────────────────

def pedreira(r):
    w, h, lado = int(r.integers(20, 25)) * 16, 16 * 15, int(r.choice([-1, 1]))
    cx, cy = w // 2 + int(r.integers(-20, 21)), 128
    p = [("batido", cx, cy + 42, w * .36, 58), ("degraus", cx, cy, w, [(int(r.integers(20, 30)), int(r.integers(24, 36))) for _ in range(3)])]
    for _ in range(int(r.integers(9, 14))):
        a, k = r.uniform(.12, .88) * math.pi, r.uniform(.45, 1.)
        p.append(("cantaria", cx + math.cos(a) * w * .32 * k, cy + 4 + math.sin(a) * 66 * k, r.uniform(14, 34), r.uniform(10, 20), int(r.integers(7, 19)), r.uniform(-.5, .5)))
    p += [("guindaste", cx - lado * int(r.integers(54, 78)), cy + int(r.integers(8, 26)), lado),
          ("zorra", cx + lado * int(r.integers(70, 100)), cy + int(r.integers(70, 92)), lado),
          ("tora", cx - lado * 10, cy + 96, r.uniform(34, 48), r.uniform(-.2, .2), 7), ("tora", cx - lado * 24, cy + 108, r.uniform(26, 40), r.uniform(-.2, .2), 6)]
    return w, h, p


def acampamento(r):
    w, h, lado = 16 * 16, 16 * 13, int(r.choice([-1, 1]))
    cx, cy = w // 2, h // 2 + 18
    cores = [str(c) for c in r.permutation(["cal", "cal_ocre", "couro", "couro_escuro", "taipa"])]
    p = [("batido", cx, cy, 84, 52), ("fogo", cx + int(r.integers(-6, 7)), cy + int(r.integers(4, 12)), r.uniform(12, 16)),
         ("barraca", cx - lado * int(r.integers(58, 70)), cy - int(r.integers(22, 34)), int(r.integers(62, 78)), int(r.integers(44, 54)), int(r.integers(26, 36)), cores[0]),
         ("barraca", cx + lado * int(r.integers(20, 34)), cy - int(r.integers(48, 58)), int(r.integers(50, 62)), int(r.integers(36, 44)), int(r.integers(20, 28)), cores[1]),
         ("galhos", cx + lado * int(r.integers(86, 98)), cy + int(r.integers(4, 16)), int(r.integers(54, 66)), int(r.integers(34, 42))),
         ("tora", cx - lado * int(r.integers(34, 42)), cy + int(r.integers(28, 38)), r.uniform(38, 54), lado * r.uniform(.1, .35)),
         ("tora", cx + lado * int(r.integers(24, 40)), cy + int(r.integers(38, 48)), r.uniform(24, 34), -lado * r.uniform(.2, .5), 7),
         ("peca", cx - lado * int(r.integers(98, 112)), cy + int(r.integers(4, 14)), "vila", "sacos")]
    return w, h, p


def fazenda(r):
    w, h, lado = 16 * int(r.integers(22, 26)), 16 * int(r.integers(14, 17)), int(r.choice([-1, 1]))
    a = r.uniform(-.18, .18)
    fx, fw, fh = w // 2 - lado * 40, w * .33, h * .36
    canto = [(fx + sx * (fw + r.uniform(6, 22)), h // 2 + 8 + sy * (fh + r.uniform(0, 14)) + sx * a * fw)
             for sx, sy in ((-1, -1), (0, -1.06), (1, -1), (1.04, 0), (1, 1), (.1, 1.05), (-1, 1), (-1.05, .1))]
    x0, y0 = int(fx + lado * (fw + 58)) - 36, h // 2 - 42
    p = [("batido", x0 + 36, h // 2 + 6, 58, 46, .8), ("sulcos", fx, h // 2 + 8, fw, fh, a),
         ("cerca", canto[:4], .22), ("cerca", canto[4:7], .3), ("cerca", [canto[6], canto[7], canto[0]], .18)]
    for q, alto in (((0, 0, 74, 12), 24), ((0, 0, 12, 58), 24), ((62, 0, 74, 40), 16)):      # alicerce do rancho
        p.append(("alicerce", x0 + q[0], y0 + q[1], x0 + q[2], y0 + q[3], alto))
    p += [("tora", x0 + 40, y0 + 44, 50, r.uniform(-.5, -.2), 6), ("tora", x0 + 30, y0 + 78, 36, r.uniform(.1, .4), 5),
          ("peca", int(fx + r.uniform(-.4, .4) * fw), int(h // 2 + r.uniform(-.3, .3) * fh), "farm", "scarecrow")]
    return w, h, p


def alicerce(s, x0, y0, x1, y1, alto):
    """parede baixa que foi caindo aos poucos"""
    s.fica = .15 + .85 * R.macio(s.rng, s.fica.shape, 14)
    s.reta(x0, y0, x1, y1, alto)


Ponto.alicerce = alicerce


def mirante(r):
    raio = int(r.integers(70, 86))
    w, h = raio * 2 + 40, raio + 90
    cx, cy = w // 2, 66
    p = [("disco", cx, cy, raio - 6), ("laje", cx - raio + 20, cy - 26, cx + raio - 20, cy), ("aterro", 3),
         ("anel", cx, cy, raio, 12, 16, (), 0, 180)]
    for s in (-1, 1):
        p.append(("reta", cx + s * (raio - 6) - 8, cy - 22, cx + s * (raio - 6) + 8, cy + 2, 24))
    p += [("peca", cx + int(r.integers(-26, 27)), cy + 26, "houses_rural", "bench"), ("caminho", [(cx + 6, cy - 100), (cx - 12, cy - 62), (cx, cy - 24)], 9),
          ("peca", cx + int(r.choice([-1, 1])) * int(raio * .62), cy - 14, "houses_rural", "lamp_post")]
    return w, h, p


def santuario(r):
    w, h = 16 * 17, 16 * 20
    cx, cy, raio, s = w // 2, 110, int(r.integers(44, 54)), int(r.choice([-1, 1]))
    p = [("batido", cx, cy + 6, raio * 1.5, raio * 1.1, .7), ("estrado", cx, cy, raio, 5), ("estrado", cx + int(r.integers(-3, 4)), cy - 4, raio * .62, 10),
         ("caminho", [(cx + s * 20, h + 30), (cx - s * 34, h - 46), (cx + s * 26, h - 96), (cx, cy + raio * .8)], 8)]
    a = r.uniform(3.3, 3.6)
    while a < 6.2:                                             # meia roda de pedras em pé atrás do estrado
        p.append(("menir", cx + math.cos(a) * (raio + r.uniform(12, 24)), cy + math.sin(a) * (raio + 8) * .8, r.uniform(15, 24), int(r.integers(30, 66))))
        a += r.uniform(.42, .72)
    p += [("menir", cx - s * (raio + 14), cy + 30, 20, int(r.integers(12, 20))),
          ("peca", cx, cy, *[("props", "angel_r"), ("epic", "shrine_a"), ("props", "rune_stone")][int(r.integers(3))], True),
          ("menir", cx + s * (raio + 10), cy + 24, 15, int(r.integers(8, 14))), ("urna_velha", cx - s * int(raio * .8), cy + int(raio * .3))]
    return w, h, p


PONTOS = {f.__name__: f for f in (pedreira, acampamento, fazenda, mirante, santuario)}
