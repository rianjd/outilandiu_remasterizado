#!/usr/bin/env python3
"""Ruínas do mundo: cada uma é um prédio inteiro que caiu, composto por semente.

  1. planta    paredes com cômodos, portas, janelas, colunas e piso (PLANTAS)
  2. queda     campo contínuo 0..1: alto no canto que ficou em pé, descendo até o alicerce;
               a parede perde tijolo por tijolo da fiada de cima
  3. entulho   blocos ao lado de onde falta parede, na mesma quantidade: grande perto, miúdo longe
  4. capa      neve, areia, musgo ou raiz do bioma; capim nas frestas e na base
Tudo vira um mapa de altura (px) desenhado de trás para a frente, na vista do pack: topo claro,
face da frente com as fiadas de images/pack/Wall.png lidas como degraus da rampa da ruína.
Nenhuma peça vem de lista: cada bloco, tambor de coluna e laje tem forma própria.

Cores, plantas e capas por bioma: tools/world/ruinas.json.
Saída: images/pack/ruinas/<id>.png + .json, no formato de PackSprite (partes no y-sort, uma por
fileira de tiles), com "solid" = tiles que a parede de pé e os blocos grandes ocupam.
"""
import json
import math
import os
import zlib

import numpy as np
from PIL import Image
from scipy import ndimage as nd

import pack_vila as V
import pegada

AQUI = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(AQUI, "ruinas.json")))
T, FIADA, TIJOLO = 16, 8, 17             # tile; altura e comprimento do tijolo do pack
ORDEM = pegada.PASSO                     # fundo de cada fileira do y-sort: o da grade da pegada
MARGEM = 64                              # chão em volta da planta (entulho, areia, sombra)
NADA, PAREDE, COLUNA, BLOCO, PISO, MONTE, TAMBOR, ROCHA = range(8)       # ROCHA: pedra viva (pontos.py)
SOL = (.48, -.26)                        # para onde a sombra corre no chão, por px de altura
SOMBRA = (44, 33, 51, 96)
GRUPO = 12                               # px de altura: daqui para cima nada nasce no lugar do bloco


def cor(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _tijolos():
    """fiadas da muralha do pack (Wall.png) em degraus de luz -3..1; a linha 0 é o pé da fiada"""
    t = np.searchsorted((90, 125, 150, 170), V.luz(V.sem_musgo(V.corta("wall", 40, 449, 320, 497))))
    return t.astype(int)[::-1] - 3


def _tufos():
    """tufos do pack (Grass 2 layer): degrau da rampa por pixel, -1 = vazio"""
    folha = np.array(Image.open(os.path.join(V.PACK, "Grass 2 layer.png")).convert("RGBA"))
    out = []
    for c in (4, 6, 8):
        for l in (0, 1, 2, 8, 9, 11, 14):
            a = folha[l * 32:l * 32 + 32, c * 32:c * 32 + 32, 3] > 0
            ys, xs = np.nonzero(a)
            a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            y = np.arange(a.shape[0])[:, None] / max(1, a.shape[0] - 1)
            out.append(np.where(a, np.round(3 - 2.6 * y).astype(int), -1))
    return out


TIJOLOS, TUFOS = _tijolos(), _tufos()


def macio(rng, shape, escala):
    """ruído suave 0..1"""
    h, w = shape[0] // escala + 4, shape[1] // escala + 4
    a = nd.zoom(rng.random((h, w)), escala, order=3)[escala:escala + shape[0], escala:escala + shape[1]]
    lo, hi = np.percentile(a, (2, 98))
    return np.clip((a - lo) / (hi - lo), 0, 1)


class Ruina:
    def __init__(self, planta, bioma, semente):
        self.rng = np.random.default_rng(semente)
        self.b, self.bioma = CFG["biomas"][bioma], bioma
        self.w, self.h, pecas = PLANTAS[planta](self.rng)
        W, H = self.w + 2 * MARGEM, self.h + 2 * MARGEM
        self.W, self.H_ = W, H
        self.yy, self.xx = np.mgrid[0:H, 0:W]
        z = lambda v=0, t=np.int32: np.full((H, W), v, t)
        self.inteiro, self.alt, self.mat = z(), z(), z()       # altura do prédio inteiro, a que sobrou, o que é
        self.u, self.nx, self.tom = z(), z(0, np.float32), z() # posição ao longo da parede, lado da curva, tom próprio
        self.furo0, self.furo1 = z(), z()                      # vão (porta em arco, janela) na face
        self.piso = z(0, bool)
        self.livre = z(0, bool)                                # passagem: nada grande cai aqui
        self.fia = self.rng.integers(0, 6, 64), self.rng.integers(0, 280, 64)  # fiada do pack e deslocamento, por altura
        self.pontos, self.vistas = [], set()                                       # peças caídas: recorte de altura, para conferir repetição
        self.queda()
        for p in pecas:
            getattr(self, p[0])(*p[1:])
        self.brecha()
        self.entulho()
        self.monte()

    # ─── queda ───────────────────────────────────────────────────────────────
    def queda(self):
        """0..1 por pixel: quanto da altura ficou. Um canto em pé, o resto desce na direção oposta"""
        r = self.rng
        canto = np.array([MARGEM + r.choice([.08, .92]) * self.w, MARGEM + r.choice([.05, .35]) * self.h])
        meio = np.array([MARGEM + self.w / 2, MARGEM + self.h / 2])
        self.rumo = (meio - canto) / np.hypot(*(meio - canto))
        d = np.hypot(self.xx - canto[0], (self.yy - canto[1]) * 1.15) / math.hypot(self.w, self.h)
        n = macio(r, d.shape, 40) * .6 + macio(r, d.shape, 18) * .4
        self.fica = np.clip(1.32 - 1.55 * d + (n - .5) * .8, .1, .97)

    def fiadas(self, m, alto, s, frente, y=None):
        """tira tijolo por tijolo: s = posição ao longo da parede, frente = 0/1 (metade da espessura)"""
        ch = int(self.rng.integers(1 << 30))
        h = np.zeros(m.sum(), int)
        em_pe = np.ones(m.sum(), bool)
        ys, xs = np.nonzero(m)
        for c in range(alto // FIADA):
            i = np.floor((s + (c % 2) * TIJOLO / 2) / TIJOLO).astype(np.int64)
            k = (i * 73856093 ^ (c + 7) * 19349663 ^ frente.astype(np.int64) * 83492791 ^ ch) & 0xffffffff
            k = ((k ^ (k >> 13)) * 1274126177) & 0xffffffff
            dado = ((k ^ (k >> 16)) & 1023) / 1023.
            # o tijolo inteiro decide pela queda no meio dele
            uns, inv = np.unique(i * 2 + frente, return_inverse=True)
            f = np.bincount(inv, self.fica[ys, xs]) / np.bincount(inv)
            em_pe &= ((c + .5) * FIADA < alto * f[inv] + (dado - .5) * 13) | (c == 0)
            h += em_pe * FIADA
        return h

    def _poe(self, m, inteiro, h, mat, u=None, nx=None, tom=0):
        self.inteiro[m] = np.maximum(self.inteiro[m], inteiro)
        novo = np.zeros_like(m)
        novo[m] = h >= self.alt[m]
        hh = np.zeros_like(self.alt)
        hh[m] = h
        self.alt[novo] = hh[novo]
        self.mat[novo] = mat
        self.tom[novo] = tom if np.isscalar(tom) else 0
        if not np.isscalar(tom):
            tt = np.zeros_like(self.tom)
            tt[m] = tom
            self.tom[novo] = tt[novo]
        self.u[novo] = ((self.xx if u is None else u) + int(self.rng.integers(0, 280)) * (mat == PAREDE))[novo]
        self.nx[novo] = 0 if nx is None else nx[novo]
        self.furo1[novo] = 0

    # ─── peças do prédio (px a partir do canto da planta) ────────────────────
    def reta(self, x0, y0, x1, y1, alto, vaos=()):
        """parede de (x0, y0) a (x1, y1), espessura = lado menor. vaos: [de, até, soleira, verga] ao longo dela"""
        m = (self.xx >= MARGEM + x0) & (self.xx < MARGEM + x1) & (self.yy >= MARGEM + y0) & (self.yy < MARGEM + y1)
        deitada = x1 - x0 >= y1 - y0
        s = (self.xx - MARGEM - x0 if deitada else self.yy - MARGEM - y0)[m]
        larg = (y1 - y0) if deitada else (x1 - x0)
        frente = ((self.yy - MARGEM - y0 if deitada else self.xx - MARGEM - x0)[m] * 2 // larg).astype(int)
        h = self.fiadas(m, alto, s, frente)
        q = h.reshape(int(y1 - y0), int(x1 - x0))              # lasca mais fina que meio tijolo não fica em pé
        h = nd.grey_opening(q, (1, 16) if deitada else (16, 1)).ravel()
        f0, f1 = np.zeros_like(h), np.zeros_like(h)
        for a, b, soleira, verga in vaos:
            v = (s >= a) & (s < b)
            perto = (s >= a - 6) & (s < b + 6)
            volta = np.clip(np.abs(s - (a + b - 1) / 2) / ((b - a) / 2), 0, 1)
            arco = verga - np.round((1 - np.sqrt(1 - volta ** 2)) * (b - a) * .42).astype(int)
            inteiro = deitada and h[perto].min() >= verga + FIADA
            if inteiro:                                        # a verga ficou: vão recortado na face
                f0[v], f1[v] = soleira, arco[v]
            else:
                h[v] = np.minimum(h[v], soleira)
            if soleira == 0:
                c = np.zeros_like(m); c[m] = v
                self.livre |= nd.binary_dilation(c, iterations=14)
        self._poe(m, alto, h, PAREDE)
        a = np.zeros_like(self.furo0); a[m] = f0; self.furo0 = np.where(m, a, self.furo0)
        a = np.zeros_like(self.furo1); a[m] = f1; self.furo1 = np.where(m, a, self.furo1)

    def anel(self, cx, cy, raio, esp, alto, vaos=(), de=0, ate=360):
        """parede redonda; vaos em graus (90 = sul)"""
        dx, dy = self.xx - MARGEM - cx + .5, self.yy - MARGEM - cy + .5
        d = np.hypot(dx, dy)
        ang = np.degrees(np.arctan2(dy, dx)) % 360
        m = (d < raio) & (d >= raio - esp) & (ang >= de) & (ang <= ate)
        s = np.radians(ang[m]) * raio
        h = self.fiadas(m, alto, s, (d[m] < raio - esp / 2).astype(int))
        for a, b, soleira, verga in vaos:
            v = (ang[m] >= a) & (ang[m] < b)
            h[v] = np.minimum(h[v], soleira)
            if soleira == 0:
                c = np.zeros_like(m); c[m] = v
                self.livre |= nd.binary_dilation(c, iterations=14)
        u = np.where(m, np.radians(ang) * raio, 0).astype(int)
        self._poe(m, alto, h, PAREDE, 4096 - u, np.where(m, dx / raio, 0))

    def coluna(self, x, y, raio, alto):
        """em pé conforme a queda; a que caiu deixa a base e os tambores alinhados no rumo"""
        cx, cy, r = MARGEM + x, MARGEM + y, self.rng
        f = float(self.fica[int(cy), int(cx)]) + r.uniform(-.25, .2)
        d = np.hypot(self.xx - cx + .5, (self.yy - cy + .5))
        plinto = np.maximum(np.abs(self.xx - cx + .5), np.abs(self.yy - cy + .5)) < raio + 3
        self._poe(plinto, 5, 5, COLUNA, nx=(self.xx - cx) * 0.)
        m = d < raio
        sobra = alto if f > .82 else int(np.clip(alto * f, 8, alto - 14))
        quebra = np.zeros_like(d) if sobra == alto else \
            (self.xx - cx) * r.uniform(-.7, .7) + (self.yy - cy) * r.uniform(-.3, .5) + (macio(r, d.shape, 9) - .5) * 9
        h = np.clip(sobra + quebra[m], 6, alto).astype(int)
        self._poe(m, alto, h, COLUNA, self.xx - int(cx) + 64, (self.xx - cx) / raio)
        if sobra == alto:                                      # capitel
            c = plinto & (d < raio + 4)
            self._poe(c, alto + 6, alto + 6, COLUNA, nx=(self.xx - cx) / (raio + 3.))
            v = c & ~m
            self.furo0[v], self.furo1[v] = 5, alto
            return
        a = math.atan2(self.rumo[1], self.rumo[0]) + r.uniform(-.35, .35)
        pos, falta = raio + 5 + r.uniform(0, 6), alto - sobra
        while falta > 6:
            comp = min(falta, r.uniform(9, 25))
            if r.random() < .75:                               # o resto foi levado ou afundou
                self.tambor(cx + math.cos(a) * (pos + comp / 2) + r.uniform(-2, 2), cy + math.sin(a) * (pos + comp / 2) * .85 + r.uniform(-2, 2),
                            a + r.uniform(-.16, .16), comp, raio)
            pos += comp + r.uniform(1, 7)
            falta -= comp + r.uniform(0, 5)

    def tambor(self, x, y, a, comp, raio):
        """pedaço de coluna deitado: meio cilindro com as pontas lascadas"""
        dx, dy = self.xx - x, self.yy - y
        l = dx * math.cos(a) + dy * math.sin(a)
        p = -dx * math.sin(a) + dy * math.cos(a)
        lasca = (macio(self.rng, l.shape, 4) - .5) * 5
        todo = (np.abs(p) < raio) & (np.abs(l) < comp / 2 + lasca)
        m = todo & (self.alt < 6) & ~self.livre
        if m.sum() < 40 or m.sum() < todo.sum() * .8:
            return
        h = np.round(raio * .5 + np.sqrt(np.maximum(raio ** 2 - p[m] ** 2, 0))).astype(int)
        q = p[m] / raio
        t = np.select([q < -.8, q < -.35, q < .3, q < .75], [4, 5, 4, 3], 2)
        t -= (np.floor(p[m] + 40).astype(int) % 6 == 0) & (q < .7)                        # caneluras
        t = np.where(l[m] > comp / 2 + lasca[m] - 2, 5 if math.sin(a) > 0 else 2, t)      # corte da ponta
        self.alt[m], self.mat[m], self.tom[m], self.u[m] = h, TAMBOR, t, raio
        self.nx[m] = 0
        self.furo1[m] = 0
        self.guarda(m, h, t)

    def laje(self, x0, y0, x1, y1, alto=0):
        """piso (alto = plataforma)"""
        m = (self.xx >= MARGEM + x0) & (self.xx < MARGEM + x1) & (self.yy >= MARGEM + y0) & (self.yy < MARGEM + y1)
        self.piso |= m
        if alto:
            n = m & (self.alt < alto)
            self.alt[n], self.mat[n], self.u[n] = alto, PISO, self.xx[n]
            self.inteiro[n] = np.maximum(self.inteiro[n], alto)

    def disco(self, cx, cy, raio):
        self.piso |= np.hypot(self.xx - MARGEM - cx, self.yy - MARGEM - cy) < raio

    def brecha(self):
        """a planta pode ter ficado com tudo de pé: garante um rombo longe do canto que sobrou"""
        w = (self.mat == PAREDE) & (self.fica < .62)
        ys, xs = np.nonzero(w)
        if len(ys):
            k = int(self.rng.integers(len(ys)))
            d = np.hypot(self.xx - xs[k], self.yy - ys[k]) + (macio(self.rng, w.shape, 9) - .5) * 14
            teto = np.where(d < 34, np.maximum(0, (d - 15) // 4 * FIADA), 999).astype(int)
            m = self.mat == PAREDE
            self.alt[m] = np.minimum(self.alt[m], teto[m])
            self.furo1[m & (self.furo1 > self.alt - FIADA)] = 0
            self.livre |= d < 13
        # verga sem apoio não fica no ar
        self.mat[self.alt == 0] = NADA

    # ─── entulho ─────────────────────────────────────────────────────────────
    def guarda(self, m, h, t):
        ys, xs = np.nonzero(m)
        q = np.zeros((np.ptp(ys) + 1, np.ptp(xs) + 1, 2), np.int8)
        q[ys - ys.min(), xs - xs.min(), 0], q[ys - ys.min(), xs - xs.min(), 1] = h, t
        chave = zlib.crc32(q.tobytes()), q.shape[:2]
        nova = chave not in self.vistas
        if nova:
            self.vistas.add(chave)
            self.pontos.append((int(m.sum()), *chave))
        return nova

    def entulho(self):
        """blocos no chão onde a parede falta; o volume caído decide quantos"""
        r = self.rng
        falta = np.where(self.mat == COLUNA, 0, np.maximum(self.inteiro - self.alt, 0)).astype(float)
        falta[self.inteiro <= 8] = 0
        volume, resta = falta.sum(), falta.sum() * .2
        ys, xs = np.nonzero(falta)
        if not len(ys):
            return
        p = falta[ys, xs] / volume
        for _ in range(520):
            if resta <= 0:
                break
            k = int(r.choice(len(ys), p=p))
            longe = abs(r.normal(0, 1)) * (6 + falta[ys[k], xs[k]] * .34)
            a = math.atan2(self.rumo[1], self.rumo[0]) + r.normal(0, .9)
            x, y = xs[k] + math.cos(a) * longe, ys[k] + math.sin(a) * longe * .8
            tam = r.triangular(4, 7, 15) * math.exp(-longe / 40)
            if tam < 3.2 and r.random() < .7:                  # o miúdo já virou terra
                resta -= tam ** 3
                continue
            tam = max(tam, 2.2)
            resta -= self.bloco(x, y, tam)

    def bloco(self, x, y, tam):
        """pedra de quinas próprias, com o topo inclinado; devolve o volume"""
        r = self.rng
        n = int(r.integers(4, 7))
        ang = np.sort((np.arange(n) + r.uniform(-.32, .32, n)) * 2 * math.pi / n + r.uniform(0, 7))
        raio = tam * r.uniform(.72, 1.15, n)
        R = int(tam * 1.3) + 2
        yi, xi = int(y), int(x)
        if yi - R < 0 or xi - R < 0 or yi + R >= self.H_ or xi + R >= self.W:
            return 0
        box = slice(yi - R, yi + R), slice(xi - R, xi + R)
        dx, dy = self.xx[box] - x, (self.yy[box] - y) / .8
        px, py = raio * np.cos(ang), raio * np.sin(ang)
        m = np.ones(dx.shape, bool)
        for i in range(n):
            j = (i + 1) % n
            m &= (px[j] - px[i]) * (dy - py[i]) - (py[j] - py[i]) * (dx - px[i]) >= 0
        alto = tam * r.uniform(.6, 1.05)
        gx, gy = r.uniform(-.28, .28), r.uniform(-.2, .3)
        h = np.maximum(np.round(alto + dx * gx + dy * gy), 2).astype(int)
        t = np.full(h.shape, 4 if tam > 4 else 3)
        if tam > 4:                                            # segundo plano: uma quina cortada
            c = r.uniform(0, 2 * math.pi)
            corte = np.round(alto * 1.25 - (dx * math.cos(c) + dy * math.sin(c)) * r.uniform(.7, 1.3)).astype(int)
            t[corte < h] = 5 if math.cos(c) * .8 + math.sin(c) * .6 < -.2 else 3
            h = np.maximum(np.minimum(h, corte), 2)
        m &= (self.alt[box] < h) & (self.mat[box] != COLUNA) & ~((self.mat[box] == PAREDE) & (self.alt[box] > 16))
        if tam > 4.5:
            m &= ~self.livre[box]
        if m.sum() < 5:
            return 0
        cheio = np.zeros((self.H_, self.W), bool)
        cheio[box] = m
        if not self.guarda(cheio, h[m], t[m]):                 # já existe uma igual aqui: descarta
            return 0
        self.alt[cheio], self.mat[cheio], self.tom[cheio] = h[m], BLOCO, t[m]
        self.u[cheio] = (dx < -tam * .15)[m]                   # lado da face virado para a luz
        self.nx[cheio], self.furo1[cheio] = 0, 0
        return float(h[m].sum())

    # ─── capa do bioma ───────────────────────────────────────────────────────
    def monte(self):
        """areia ou neve soprada: encosta na parede do lado do vento e some no chão"""
        forca = max(self.b["capa"].get("areia", 0), self.b["capa"].get("neve", 0))
        self.solo = self.alt.copy()
        if not forca:
            return
        par = (self.alt > 10) & np.isin(self.mat, (PAREDE, COLUNA))
        longe, (iy, ix) = nd.distance_transform_edt(~par, return_indices=True)
        lado = np.clip(.55 + ((ix - self.xx) * .8 - (iy - self.yy) * .5) / np.maximum(longe, 1) * .7, 0, 1)
        n = macio(self.rng, par.shape, 26)
        h = np.round((n * 24 * lado * forca - 2) * np.clip(1 - longe / (12 + 26 * n), 0, 1) ** 1.3).astype(int)
        m = (h > np.where(par, 999, self.alt)) & ~(self.livre & (h > 5))
        liso = nd.gaussian_filter(h.astype(float), 2.5)
        gy, gx = np.gradient(liso)
        luz = gx * .8 + gy * .5                                # sobe para a direita/baixo = virado para a luz
        self.alt[m], self.mat[m] = h[m], MONTE
        self.tom[m] = np.select([luz[m] > .12, luz[m] > -.3, luz[m] > -.75], [3, 2, 1], 0)
        self.furo1[m] = 0

    # ─── desenho ─────────────────────────────────────────────────────────────
    def pinta(self):
        """[(sort y, imagem RGBA, x0, y0)] em px da tela de montagem; a primeira é o chão"""
        r, W, H = self.rng, self.W, self.H_
        rampa = np.array([cor(c) for c in self.b["cor"]], np.uint8)
        capas = {k: np.array([cor(c) for c in CFG["capas"][k]["tons"].get(self.bioma, CFG["capas"][k]["tons"].get("padrao", ["000000"]))], np.uint8)
                 for k in self.b["capa"]}
        mato = np.array([cor(c) for c in self.b["mato"]], np.uint8)
        if "musgo" in capas:                                   # musgo é do verde do capim daquele chão
            capas["musgo"] = np.vstack([(mato[0] * .8).astype(np.uint8), mato])
        alt = self.alt
        CEU = int(alt.max()) + 12
        esq, dir_ = np.roll(alt, 1, 1), np.roll(alt, -1, 1)
        sul = np.where(self.furo1 > 0, self.furo0, alt)            # vão deixa ver o que está atrás
        sul = np.roll(sul, -1, 0); sul[-1] = 0
        # sombra: anda contra o sol e vê se algo mais alto cobre
        somb = np.zeros((H, W), bool)
        for k in range(3, int(alt.max()), 3):
            sx, sy = int(round(SOL[0] * k)), int(round(SOL[1] * k))
            q = np.zeros_like(alt)
            q[max(0, sy):H + min(0, sy), max(0, sx):W + min(0, sx)] = alt[max(0, -sy):H - max(0, sy), max(0, -sx):W - max(0, sx)]
            somb |= q > alt + k
        limpa = macio(r, (H, W), 22)
        fino = macio(r, (H, W), 6)
        mancha = {k: macio(r, (H, W), 14) * .65 + macio(r, (H, W), 5) * .35 for k in capas}
        raizes = self.raizes() if "raiz" in capas else np.zeros((H, W), bool)
        # na beira da parede cada raiz desce num fio só, do meio de onde ela cruza
        desce_raiz = np.zeros((H, W), np.int32)                # 0 = nada; senão até que altura do chão ela chega
        beira, _n = nd.label(raizes & (alt - sul > 8), structure=np.ones((3, 3)))
        for q in nd.find_objects(beira):
            meio = (q[1].start + q[1].stop) // 2
            grossa = meio - 1, meio + 1 + (q[1].stop - q[1].start > 3)
            if not desce_raiz[max(0, q[0].start - 12):q[0].stop + 12, max(0, meio - 11):meio + 12].any():
                desce_raiz[q[0], grossa[0]:grossa[1]] = 1 + int(max(0, r.uniform(-.5, .8)) * alt[q[0], meio].max())
        chao = np.zeros((H, W, 4), np.uint8)
        self.lajes(chao, rampa, mato, limpa, capas)
        s = somb & (alt == 0)
        # contato: faixa escura colada na base, do lado da sombra
        pe = nd.binary_dilation(alt > 3, structure=np.array([[0, 0, 0], [1, 1, 0], [1, 1, 0]], bool), iterations=3) & (alt == 0)
        s |= pe
        v = s & (chao[..., 3] == 0)
        chao[v] = SOMBRA
        v = s & (chao[..., 3] == 255)
        chao[v, :3] = (chao[v, :3] * .68 + np.array(SOMBRA[:3]) * .32 * .6).astype(np.uint8)
        g = raizes & (alt == 0)
        chao[g] = np.append(capas["raiz"][1], 255) if "raiz" in capas else 0
        camadas = {}
        solo = capas.get("neve", capas.get("areia", mato))       # o que aparece onde falta laje na plataforma
        for y in range(H):
            xs = np.nonzero(alt[y])[0]
            if not len(xs):
                continue
            im = camadas.setdefault(y // ORDEM, np.zeros((H + CEU, W, 4), np.uint8))
            for x in xs:
                h, mt, u = int(alt[y, x]), int(self.mat[y, x]), int(self.u[y, x])
                nx = float(self.nx[y, x])
                desce = max(0, int(sul[y, x]))
                luz = (1 if nx < -.45 else 0) - (1 if nx > .35 else 0) - (1 if nx > .78 else 0)
                sb = 1 if somb[y, x] else 0
                Y0 = CEU + y
                # topo
                if mt == MONTE:
                    c = capas["neve" if "neve" in capas else "areia"][max(0, int(self.tom[y, x]) - sb)]
                    im[Y0 - h:Y0 - min(h, desce) + 1, x] = (*c, 255)
                    continue
                if mt == TAMBOR:
                    for z in range(min(h, desce), h + 1):      # embaixo do cilindro é sombra
                        im[Y0 - z, x] = (*rampa[max(0, int(self.tom[y, x]) - sb - (z < u * .8) - (z < u * .35))], 255)
                    continue
                k = 4 + (1 if esq[y, x] < h or (y and alt[y - 1, x] < h and fino[y, x] > .4) else 0) - sb
                if mt == PAREDE:
                    junta = TIJOLOS[(int(self.yy[y, x]) * 1) % 48, (u * 1 + h * 5) % 280]
                    k += -1 if junta <= -2 else 0
                elif mt == PISO:
                    k = 4 - sb
                elif mt in (BLOCO, ROCHA):
                    k = int(self.tom[y, x]) - sb
                else:
                    k += luz
                c = rampa[int(np.clip(k, 0, 5))]
                if "neve" in capas and mancha["neve"][y, x] < capas_f(self.b, "neve") + .1:
                    c = capas["neve"][3 - sb - (1 if dir_[y, x] < h else 0)]
                elif "musgo" in capas and mancha["musgo"][y, x] < capas_f(self.b, "musgo") * .62:
                    c = capas["musgo"][int(np.clip(3 - sb + (fino[y, x] > .7) - (fino[y, x] < .25), 0, 4))]
                elif "areia" in capas and mancha["areia"][y, x] < capas_f(self.b, "areia") * .3:
                    c = capas["areia"][3 - sb]
                if mt == PISO:
                    c = chao[y, x, :3] if chao[y, x, 3] == 255 else solo[max(0, 2 - sb)]
                if raizes[y, x]:
                    c = capas["raiz"][2 - sb]
                im[Y0 - h, x] = (*c, 255)
                if h - desce <= 3 and mt != PISO:              # degrau pequeno = a mesma superfície inclinada
                    im[Y0 - h:Y0 - min(h, desce) + 1, x] = (*c, 255)
                    continue
                # face da frente
                f0, f1 = int(self.furo0[y, x]), int(self.furo1[y, x])
                for z in range(desce, h):
                    if f0 <= z < f1:
                        continue
                    if mt == COLUNA:
                        k = 3 + luz + (-1 if (u // 3) % 3 == 0 and z > 5 and h > 9 else 0) - (1 if z % 15 == 0 and z > 5 else 0) - (1 if z < 2 else 0)
                    elif mt == PISO:
                        k = 2 - (1 if (u // 21 * 7 + u) % 21 == 0 else 0)
                    elif mt == BLOCO:
                        k = 2 + u - (z < 2)
                    elif mt == ROCHA:
                        k = 3 + int(self.face[z, x]) + luz - (self.cunha[x] and z % 24 < 15) - (z < 2) + (esq[y, x] <= z) - (dir_[y, x] <= z)
                    elif abs(nx) > .85:                        # quina do cilindro: só as fiadas aparecem
                        k = 3 + luz - (z % 8 == 0)
                    else:
                        k = 3 + int(TIJOLOS[self.fia[0][z // 8] * 8 + z % 8, (u + self.fia[1][z // 8]) % 280]) + luz
                        k += 1 if esq[y, x] <= z and mt == PAREDE and x and nx == 0 else 0
                        k -= 1 if dir_[y, x] <= z or z < 2 else 0
                    if f1 and (z == f1 or z == f0 - 1):        # verga e soleira do vão
                        k = 4 if z < f0 else 1
                    k -= sb and k > 1
                    c = rampa[int(np.clip(k, 0, 5))]
                    ym = min(H - 1, max(0, y - z))
                    if "neve" in capas and z >= h - 2 - int(fino[y, x] * 3) and mancha["neve"][y, x] < capas_f(self.b, "neve"):
                        c = capas["neve"][2 - (z < h - 2)]
                    elif "musgo" in capas:
                        q = mancha["musgo"][ym, x]
                        desc = h - 4 - int(fino[0, x] * 14 * capas_f(self.b, "musgo"))
                        if q < capas_f(self.b, "musgo") * .34 or (z > desc and mancha["musgo"][y, x] < capas_f(self.b, "musgo") * .62) \
                                or z < 1 + fino[1, x] * 6 * capas_f(self.b, "musgo"):
                            c = capas["musgo"][int(np.clip(2 + (k > 3) - (k < 2) + (z > h - 3), 0, 4))]
                    xr = min(W - 2, max(1, x + round(1.6 * math.sin(z / 7. + desce_raiz[y].argmax() * 1.7) + 1.4 * math.sin(z / 17.))))
                    if 0 < desce_raiz[y, xr] <= z + 1:
                        c = capas["raiz"][1 if not desce_raiz[y, xr + 1] else 2 if desce_raiz[y, xr - 1] else 3]
                    im[Y0 - z, x] = (*c, 255)
        self.capim(camadas, chao, mato, CEU)
        out = [(-1, np.pad(chao, ((CEU, 0), (0, 0), (0, 0))))]
        out += [((k + 1) * ORDEM - 1, camadas[k]) for k in sorted(camadas)]
        return CEU, out

    def raizes(self):
        """raízes que descem do topo da parede e correm pelo chão"""
        r = self.rng
        m = np.zeros((self.H_, self.W), bool)
        ys, xs = np.nonzero((self.alt > 16) & (self.mat == PAREDE))
        for _ in range(int(2 + 9 * self.b["capa"]["raiz"]) if len(ys) else 0):
            k = int(r.integers(len(ys)))
            x, y, a, l = float(xs[k]), float(ys[k]), r.uniform(.2, math.pi - .2), r.uniform(2.5, 4)
            for _p in range(int(r.integers(50, 130))):
                a += r.normal(0, .22)
                x += math.cos(a) * .9
                y += math.sin(a) * .7
                l = max(1.2, l - .03)
                yi, xi, w = int(y), int(x), int(round(l))
                if not (4 < xi < self.W - 6 and 4 < yi < self.H_ - 6):
                    break
                m[yi:yi + max(1, w - 1), xi:xi + w] = True
        return m

    def lajes(self, chao, rampa, mato, limpa, capas):
        """piso de lajes irregulares: some por pedra inteira, mato nas juntas"""
        r = self.rng
        self.falhas = np.zeros((self.H_, self.W), bool)
        ys, xs = np.nonzero(self.piso)
        if not len(ys):
            return
        coberto = capas_f(self.b, "neve") * .45 + capas_f(self.b, "areia") * .3 + capas_f(self.b, "musgo") * .18
        y = ys.min()
        while y <= ys.max():
            alto = int(r.integers(10, 17))
            x = xs.min() - int(r.integers(0, 12))
            while x <= xs.max():
                larg = int(r.integers(12, 28))
                q = (slice(y, min(y + alto, ys.max() + 1)), slice(max(0, x), min(x + larg, xs.max() + 1)))
                x += larg
                if q[1].stop <= q[1].start:
                    continue
                m = self.piso[q].copy()
                if not m.any():
                    continue
                if limpa[q].mean() < .3 + coberto * .8 + r.uniform(-.12, .12):
                    self.falhas[q] |= m
                    continue
                h, w = m.shape
                yy, xx = np.mgrid[0:h, 0:w]
                for _c in range(int(r.integers(0, 3))):         # quina perdida
                    cx, cy = r.choice([0, w - 1]), r.choice([0, h - 1])
                    m &= np.abs(xx - cx) + np.abs(yy - cy) * r.uniform(.7, 1.5) > r.uniform(2, 8)
                corpo = m.copy()
                corpo[-1, :] = corpo[:, -1] = False
                t = 3 + int(r.integers(0, 2)) * 1 - int(r.random() < .3)
                k = np.full(m.shape, t)
                k[0, :] = k[:, 0] = t + 1
                if r.random() < .45:                            # rachadura
                    x0, inc = r.uniform(.1, .9) * w, r.uniform(-.8, .8)
                    k[np.abs(xx - x0 - yy * inc + ((yy // 3) % 2)) < .6] = t - 1
                junta = m & ~corpo
                a = chao[q]
                a[corpo, :3] = rampa[np.clip(k[corpo], 0, 5)]
                a[corpo, 3] = 255
                verde = junta & (r.random(m.shape) < .75)
                a[junta, :3], a[junta, 3] = rampa[1], 255
                a[verde, :3] = mato[(xx + yy)[verde] % 2]
                self.falhas[q] |= self.piso[q] & ~m
            y += alto

    def capim(self, camadas, chao, mato, CEU):
        """tufos na base das paredes, nas falhas do piso e em volta dos blocos"""
        r = self.rng
        cheio = self.alt > 5
        borda = nd.binary_dilation(cheio, iterations=2) & (self.alt == 0) & ~self.livre
        seco = 1 - .9 * max(capas_f(self.b, "neve"), capas_f(self.b, "areia"))
        densidade = .055 * seco
        ys, xs = np.nonzero(borda & (np.roll(cheio, 3, 0)) & (r.random(borda.shape) < densidade))
        zs, ws = np.nonzero(self.falhas & (self.alt < 7) & (r.random(borda.shape) < .009 * seco))
        for y, x in sorted(zip(np.r_[ys, zs], np.r_[xs, ws])):
            q = TUFOS[int(r.integers(len(TUFOS)))]
            q = q[:, ::-1] if r.random() < .5 else q
            h, w = q.shape
            k = (y + 1) // ORDEM
            im = camadas.setdefault(k, np.zeros((self.H_ + CEU, self.W, 4), np.uint8))
            Y, X = CEU + y + 2 - h - int(self.alt[y, x]), x - w // 2
            if Y < 0 or X < 0 or X + w > self.W or Y + h > im.shape[0]:
                continue
            a = im[Y:Y + h, X:X + w]
            m = q >= 0
            a[m, :3], a[m, 3] = mato[np.minimum(q[m], 3)], 255

    def em_pe(self):
        """px do chão da planta com pedra de pé em cima (mais alta que um degrau): a pegada"""
        return (self.alt > FIADA) & (self.mat != MONTE) & ~((self.furo1 > 0) & (self.furo0 == 0))

    def solidos(self):
        """tiles (relativos ao centro da planta) que a pedra ocupa, para nada nascer em cima"""
        alto = (self.alt >= GRUPO) & (self.mat != MONTE) & ~((self.furo1 > 0) & (self.furo0 == 0))
        cx, cy = self.centro()
        out = []
        for ty in range(self.H_ // T):
            for tx in range(self.W // T):
                if alto[ty * T:ty * T + T, tx * T:tx * T + T].mean() >= .4:
                    out.append([tx - cx // T, ty - cy // T])
        return out

    def dentro(self, solid):
        """tiles de piso em que dá para pisar e quantos deles se alcança vindo de fora"""
        cx, cy = self.centro()
        h, w = self.H_ // T, self.W // T
        cheio = np.zeros((h, w), bool)
        for x, y in solid:
            cheio[y + cy // T, x + cx // T] = True
        piso = self.piso[:h * T, :w * T].reshape(h, T, w, T).mean((1, 3)) > .5
        lab, _n = nd.label(~cheio)
        fora = lab == lab[0, 0]
        return int((piso & ~cheio).sum()), int((piso & fora).sum())

    def arvore(self, solid):
        """tile de dentro, longe das paredes, onde nasceu uma árvore; None se não nasceu"""
        if self.rng.random() > self.b["arvore"]:
            return None
        cx, cy = self.centro()
        perto = nd.distance_transform_edt(~((self.alt > GRUPO) & (self.mat != MONTE)))
        nota = np.where((self.piso | self.falhas) & ~self.livre, np.minimum(perto, 30), 0) + macio(self.rng, perto.shape, 12) * 10
        y, x = np.unravel_index(nota.argmax(), nota.shape)
        return [int(x) // T - cx // T, int(y) // T - cy // T] if perto[y, x] > 18 else None

    def centro(self):
        return self.W // 2 // T * T, self.H_ // 2 // T * T


def capas_f(b, k):
    return b["capa"].get(k, 0)


# ─── plantas: (largura, altura, peças); tudo em múltiplos do tile ────────────

def _janelas(r, de, ate, n, soleira=20, verga=44, larg=18):
    passo = (ate - de) / n
    return [[int(de + passo * (i + .5) - larg / 2), int(de + passo * (i + .5) + larg / 2), soleira, verga] for i in range(n)]


def _porta(meio, larg=40, verga=46):
    return [meio - larg // 2, meio + larg // 2, 0, verga]


def casa(r):
    """casa de dois ou três cômodos, com janelas e portas"""
    w, h, a = 16 * int(r.integers(13, 17)), 16 * int(r.integers(9, 12)), 56
    meio = 16 * int(r.integers(5, w // 16 - 5))
    porta = int(r.choice([meio // 2 + 4, (meio + w) // 2]))
    p = [("laje", 0, 0, w, h), ("reta", 0, 0, w, 16, a, _janelas(r, 16, w - 16, int(r.integers(3, 5)))),
         ("reta", 0, 0, 16, h, a), ("reta", w - 16, 0, w, h, a),
         ("reta", meio, 16, meio + 14, h - 16, a, [_porta((h // 2) + int(r.integers(-16, 17)))]),
         ("reta", 0, h - 16, w, h, a, [_porta(porta)] + [j for j in _janelas(r, 16, w - 16, 4) if abs((j[0] + j[1]) / 2 - porta) > 42])]
    if r.random() < .6:
        y = 16 * int(r.integers(4, h // 16 - 4))
        p.append(("reta", meio + 14, y, w - 16, y + 14, a, [_porta((w - meio) // 2 + int(r.integers(-10, 10)))]))
    return w, h, p


def templo(r):
    """plataforma com colunata em volta e uma sala no fundo"""
    n, m, passo = int(r.integers(6, 8)), int(r.integers(4, 6)), 40
    w, h, a = 24 + n * passo, 24 + m * passo, int(r.integers(66, 80))
    p = [("laje", 0, 0, w, h, 5), ("laje", w // 2 - 40, h, w // 2 + 40, h + 10, 2)]
    x0, x1, y0, y1 = 64, w - 64, 48, h - 64
    p += [("reta", x0, y0, x1, y0 + 14, a - 14), ("reta", x0, y0, x0 + 14, y1, a - 14), ("reta", x1 - 14, y0, x1, y1, a - 14),
          ("reta", x0, y1 - 14, x1, y1, a - 14, [_porta((x1 - x0) // 2, 44, 44)])]
    p += [("coluna", 22 + i * passo + passo * 0, y, 9, a) for y in (18, h - 18) for i in range(n + 1) if 22 + i * passo < w - 10]
    p += [("coluna", x, 18 + j * passo, 9, a) for x in (22, 22 + n * passo if 22 + n * passo < w - 10 else 22 + (n - 1) * passo) for j in range(1, m) if 18 + j * passo < h - 40]
    return w, h, p


def capela(r):
    """nave comprida com abside redonda ao norte, contrafortes e altar"""
    w, h, a = 16 * int(r.integers(8, 11)), 16 * int(r.integers(13, 16)), 72
    R, y0 = w // 2 - 8, w // 2 - 16
    p = [("laje", 0, y0, w, h), ("disco", w // 2, y0 + 8, R), ("anel", w // 2, y0 + 8, R + 8, 16, a, (), 180, 360),
         ("reta", 0, y0 + 8, 16, h, a, [_porta(int((h - y0) * r.uniform(.35, .65)), 36)] if r.random() < .5 else ()), ("reta", w - 16, y0 + 8, w, h, a),
         ("reta", 0, h - 16, w, h, a + 8, [_porta(w // 2, 44, 52)])]
    for y in range(y0 + 32, h - 24, 48):
        p += [("reta", -12, y, 0, y + 14, a - 32), ("reta", w, y, w + 12, y + 14, a - 32)]
    p.append(("reta", w // 2 - 18, y0 + 16, w // 2 + 18, y0 + 30, 16))
    p += [("coluna", x, y, 7, a - 8) for y in range(y0 + 52, h - 40, 44) for x in (38, w - 38)]
    return w, h, p


def torre(r):
    """torre redonda com porta ao sul e um anexo baixo"""
    R, a = 16 * int(r.integers(4, 6)), int(r.integers(96, 128))
    lado = 16 * int(r.integers(5, 8))
    e = bool(r.random() < .5)
    w, h = 2 * R + lado, 2 * R + 16
    cx = R if e else w - R
    p = [("disco", cx, R, R - 4), ("anel", cx, R, R, 16, a, [[90 - 22, 90 + 22, 0, 40]])]
    x0, x1 = (cx + R - 10, w) if e else (0, cx - R + 10)
    y0 = R - 16
    p += [("laje", x0, y0, x1, h), ("reta", x0, y0, x1, y0 + 14, 40, _janelas(r, 20, x1 - x0 - 8, 2, 16, 32)),
          ("reta", (x1 - 14) if e else x0, y0, x1 if e else x0 + 14, h, 40), ("reta", x0, h - 14, x1, h, 40, [_porta((x1 - x0) // 2, 36, 32)])]
    return w, h, p


def posto(r):
    """torre quadrada de vigia e pátio murado"""
    lado, a = 16 * int(r.integers(6, 8)), int(r.integers(88, 108))
    w, h = lado + 16 * int(r.integers(8, 11)), 16 * int(r.integers(10, 13))
    e = bool(r.random() < .5)
    t0, t1 = (0, lado) if e else (w - lado, w)
    p = [("laje", t0, 0, t1, lado), ("reta", t0, 0, t1, 16, a, _janelas(r, 16, lado - 16, 2, 52, 74, 12)), ("reta", t0, 0, t0 + 16, lado, a), ("reta", t1 - 16, 0, t1, lado, a),
         ("reta", t0, lado - 16, t1, lado, a, [_porta(lado // 2, 36, 44)])]
    m0, m1 = (t1, w) if e else (0, t0)
    p += [("reta", m0, 0, m1, 14, 40), ("reta", w - 14 if e else 0, 0, w if e else 14, h, 40), ("reta", t0 if e else t1 - 14, lado, t0 + 14 if e else t1, h, 40),
          ("reta", 0, h - 14, w, h, 40, [_porta(int(w * r.uniform(.35, .65)), 52, 34)])]
    y = 16 * int(r.integers(3, 5))
    p += [("reta", m0 + 24, y, m1 - 24, y + 12, 24), ("laje", m0 + 16, 14, m1 - 16, y)]
    return w, h, p


def muralha(r):
    """trecho de muralha com portão entre dois torreões"""
    w, h, a = 16 * int(r.integers(22, 27)), 16 * 7, 72
    g = 16 * int(r.integers(9, w // 16 - 9))
    p = [("reta", 0, 40, g - 40, 68, a), ("reta", g + 40, 40, w, 68, a)]
    for x in (g - 64, g + 24):
        p += [("reta", x, 24, x + 40, 84, a + 22)]
    p += [("reta", g - 24, 44, g + 24, 64, a, [[2, 46, 0, 52]]), ("laje", g - 24, 24, g + 24, h)]
    for x in range(20, w - 20, 64):
        if abs(x - g) > 90:
            p.append(("reta", x, 68, x + 18, 82, a - 28))
    return w, h, p


def aqueduto(r):
    """fileira de arcos; onde caiu ficam só os pilares"""
    n, passo, a = int(r.integers(5, 7)), 72, int(r.integers(92, 112))
    w, h = n * passo + 24, 16 * 5
    vaos = [[24 + i * passo, 24 + i * passo + passo - 24, 0, a - 26] for i in range(n)]
    p = [("reta", 0, 24, w, 48, a, vaos)]
    p += [("reta", i * passo - 2, 20, i * passo + 26, 54, 14) for i in range(n + 1)]
    return w, h, p


PLANTAS = {f.__name__: f for f in (casa, templo, capela, torre, posto, muralha, aqueduto)}


# ─── folha ───────────────────────────────────────────────────────────────────

def _fatias(q, x0, y0, base, pegadas):
    """[(de, até, linha do y-sort)]: a peça de uma fileira em fatias finas, cada uma na linha da
    pedra que está de pé nela ou acaba até uma fiada acima. Fatia sem pé (travessa entre dois
    postes) fica na linha do pé vizinho mais perto do fundo do mapa"""
    ys = np.nonzero((q[..., 3] >= pegada.CHEIO).any(1))[0]
    pe, w, passo, linhas, out = min(base, y0 + int(ys[-1]) if len(ys) else base), q.shape[1], pegada.PASSO, [], []
    for a in range(0, w, passo):
        fim = [y + h for x, y, l, h in pegadas if x < x0 + a + passo and x + l > x0 + a and y <= base and y + h > base - ORDEM - FIADA]
        linhas.append(min(base, min(fim) + pegada.CORPO[1] - 1) if fim else None)
    for i, a in enumerate(range(0, w, passo)):
        lados = [next((v for v in lado if v is not None), pe) for lado in (linhas[i::-1], linhas[i:])]
        linha = min(lados)
        if out and out[-1][2] == linha:
            out[-1] = (out[-1][0], min(w, a + passo), linha)
        else:
            out.append((a, min(w, a + passo), linha))
    return out


def grava(pasta, rid, planta, bioma, semente, classe=Ruina):
    """uma ruína (ou um ponto: pontos.Ponto) = uma folha; as partes são os retângulos cheios de cada fileira"""
    R = classe(planta, bioma, semente)
    CEU, camadas = R.pinta()
    cx, cy = R.centro()
    rets, pegadas = [], [[x - cx, y - cy, w, h] for x, y, w, h in pegada.retangulos(R.em_pe())]
    for base, im in camadas:
        cheio = nd.binary_dilation(im[..., 3] > 0, iterations=4)
        lab, _n = nd.label(cheio)
        for i, s in enumerate(nd.find_objects(lab), 1):
            q = np.where((lab[s] == i)[..., None], im[s], 0)
            x0, y0 = s[1].start - cx, s[0].start - CEU - cy
            for a, b, linha in _fatias(q, x0, y0, base - cy, pegadas) if base >= 0 else [(0, q.shape[1], -4096)]:
                f = q[:, a:b]
                ys, xs = np.nonzero(f[..., 3])
                if len(ys):
                    rets.append((linha, f[ys.min():ys.max() + 1, xs.min():xs.max() + 1], x0 + a + xs.min(), y0 + ys.min()))
    larg = max(384, max(q.shape[1] for _, q, _, _ in rets))
    x = y = alto = 0
    onde = {}
    for i in sorted(range(len(rets)), key=lambda i: -rets[i][1].shape[0]):
        h, w = rets[i][1].shape[:2]
        if x + w > larg:
            x, y, alto = 0, y + alto + 1, 0
        onde[i] = (x, y)
        x, alto = x + w + 1, max(alto, h)
    folha = np.zeros((y + alto, larg, 4), np.uint8)
    partes = []
    for i, (base, q, ox, oy) in enumerate(rets):
        px, py = onde[i]
        folha[py:py + q.shape[0], px:px + q.shape[1]] = q
        partes.append({"rect": [int(v) for v in (px, py, q.shape[1], q.shape[0])], "origin": [int(ox), int(oy)],
                       "sort": [0, int(base)]})
    os.makedirs(pasta, exist_ok=True)
    Image.fromarray(folha).save(os.path.join(pasta, rid + ".png"), optimize=True)
    v = {"id": rid, "rect": [0, 0, 1, 1], "base": [0, 0], "foot": [0, 0], "parts": partes, "solid": R.solidos(),
         "pegada": pegadas}
    v["tree"] = R.arvore(v["solid"])
    json.dump({"res": 1, "sheet": "ruinas/%s.png" % rid, "source": "tools/world/ruinas.py", "variants": [v]},
              open(os.path.join(pasta, rid + ".json"), "w"), separators=(",", ":"))
    return R, v
