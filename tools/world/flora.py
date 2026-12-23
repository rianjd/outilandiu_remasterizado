#!/usr/bin/env python3
"""Flora por bioma: árvores e plantas baixas feitas da arte do projeto por operações
genéricas (secar, tingir, cobrir, alongar, inclinar, pendurar...). A receita de cada
bioma está em tools/world/flora.json; aqui não há nada de um bioma só.

Tamanho muda SEM ampliar pixel: alongar repete linhas do tronco, copa maior soma
pedaços de outra copa. Galho seco é a casca do tronco do pack corrida num caminho.

Quem chama: pack_trees.py (árvores -> trees.png/json, id "<bioma>_tree<N>") e
pack_fm.py (plantas -> fm.png/json, id "bush_<bioma><0-3>", a 2 é a grande e sólida;
pedras -> id "pedra_<bioma><0-5>", tons e cobertura de data/world/ambiente.json).
"""
import json
import os

import numpy as np
from PIL import Image

import pack_modelos as M
from pack_modelos import LADO, OX, OY, RAMPAS, cola, raiz, ruido
from pack_vila import corta, descasca, solido, vira

RECEITAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "flora.json")
CORES = json.load(open(RECEITAS))["cores"]
for _n, _r in CORES.items():
    RAMPAS[_n] = [tuple(c) for c in _r]
    for _a, _b in zip(RAMPAS[_n], RAMPAS[_n][1:]):
        M._ABAIXO.setdefault(_b, _a)
M.V.FONTES.update({"epic_atlas": "assets_src/epic_rpg/Props/Atlas-Props.png",
                   "props": "images/pack/Props.png", "fm": "assets_src/forgotten_memories/Props.png"})


def _tronco():
    """tronco da árvore grande do pack: riscos de luz em pé"""
    t = M.degraus(corta("plantas", 185, 140, 200, 168), (62, 72, 84, 98))
    return M.espelha(t) - 2


M.MATERIAIS["tronco"] = _tronco


def e_folha(im):
    """a regra de pack_trees.is_leaf: tronco é roxo-amarronzado"""
    r, g, b = (im[..., i].astype(int) for i in range(3))
    return ~((r > g) & (b > g * .8)) & (im[..., 3] > 0)


class Planta:
    TUFO = {"p": (705, 48, 740, 74), "m": (766, 42, 807, 78), "g": (824, 38, 874, 80), "l": (884, 38, 942, 84)}

    def __init__(self, fontes):
        self.T, self.F = M.novo(LADO, LADO), np.zeros((LADO, LADO), bool)
        self.fontes, self.pontas, self.rampa = fontes, [], None
        self.vinha = np.zeros((LADO, LADO), bool)

    # ── de onde parte ──
    def arvore(self, de):
        """árvore pronta do pack, com o pé na base"""
        im, (bx, by) = self.fontes[de]
        im = solido(im)
        cola(self.T, im, -bx, -by)
        h, w = im.shape[:2]
        self.F[OY - by:OY - by + h, OX - bx:OX - bx + w] = e_folha(im)

    def arte(self, folha, caixa, contorno=0, em=(0, 0), espelho=False):
        im = corta(folha, *caixa)
        im = solido(descasca(im, contorno) if contorno else im)
        ys, xs = np.nonzero(im[..., 3])
        im = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        im = vira(im) if espelho else im
        self._soma(im, em[0] - im.shape[1] // 2, em[1] - im.shape[0])

    def _soma(self, im, x, y):
        h, w = im.shape[:2]
        Y, X = OY + y, OX + x
        m = im[..., 3] == 255
        self.T[Y:Y + h, X:X + w][m] = im[m]
        self.F[Y:Y + h, X:X + w][m] = e_folha(im)[m]

    def _risca(self, pts, cor):
        antes = self.T.copy()
        raiz(self.T, pts, mat="tronco", cor=cor, base=2)
        self.F[(antes != self.T).any(-1)] = False

    def seca(self, semente, alto, grosso, cor, torce=.3, abre=.7, galhos=4, niveis=2, rumo=0., comeca=.4, raizes=3):
        """árvore sem copa: tronco e galhos que se dividem; guarda as pontas"""
        r = np.random.default_rng(semente)

        def ramo(x, y, h, comp, g, nivel):
            n = max(3, int(comp / 9))
            pts, dh = [[x, y, g]], 0.
            for i in range(1, n + 1):
                dh = dh * .5 + r.normal() * torce * .5
                h += dh + (-np.pi / 2 - h) * .05                   # puxa de leve para cima
                h = np.clip(h, -np.pi / 2 - 1.35, -np.pi / 2 + 1.35)   # galho não desce para o chão
                x, y = x + np.cos(h) * comp / n, y + np.sin(h) * comp / n
                pts.append([x, y, max(g * (1 - .72 * i / n), 1.)])
            filhos = []
            if nivel:
                k = galhos if nivel == niveis else max(2, galhos - 2)
                lado = 1 if r.random() < .5 else -1
                ini = comeca if nivel == niveis else .35
                for j in range(k):
                    i = min(max(int(n * (ini + (1 - ini) * j / k)), 1), n)
                    px, py, pg = pts[i]
                    a = np.arctan2(pts[min(i + 1, n)][1] - pts[i - 1][1], pts[min(i + 1, n)][0] - pts[i - 1][0])
                    filhos.append((px, py, a + lado * abre * (.7 + .5 * r.random()), comp * (.62 - .10 * j / k) * (.8 + .4 * r.random()),
                                   pg * .72, nivel - 1))
                    lado = -lado
            for f in filhos[::2]:
                ramo(*f)
            self._risca(pts, cor)
            for f in filhos[1::2]:
                ramo(*f)
            self.pontas.append((x, y))
        ramo(0, -2, -np.pi / 2 + rumo, alto, grosso, niveis)
        self.raizes(raizes, grosso, cor, semente)

    def raizes(self, n, grosso, cor, semente=1, abre=1.):
        """pé alargado / raiz exposta"""
        r = np.random.default_rng(semente + 50)
        for i in range(n):
            s = (i / max(n - 1, 1) - .5) * 2
            c = grosso * (1.6 + r.random()) * abre
            self._risca([[s * grosso * .45, -grosso * 1.9, grosso * .45], [s * (grosso * .8 + c * .4), -grosso * .7, grosso * .42],
                         [s * (grosso * .9 + c), 1 + (1 - abs(s)) * 3, 1]], cor)

    # ── cor ──
    def _tinge(self, m, cor):
        if not m.any():
            return
        v = M.V.luz(self.T)
        lo, hi = np.percentile(v[m], (1, 99))
        r = np.array(RAMPAS[cor], np.uint8)
        self.T[m, :3] = r[np.clip(((v[m] - lo) / max(hi - lo, 1) * len(r)).astype(int), 0, len(r) - 1)]

    def folha(self, cor, tudo=False):
        self.rampa = cor
        self.F |= tudo & (self.T[..., 3] > 0)
        self._tinge(self.F, cor)

    def tronco(self, cor):
        claro = M.V.luz(self.T) > 140                              # cogumelinhos do pé ficam
        self._tinge((self.T[..., 3] > 0) & ~self.F & ~claro, cor)

    # ── forma ──
    def alongar(self, px, pe=14, miolo=14):
        """repete (ou tira) linhas do tronco entre o pé e a copa"""
        a, b = OY - pe - miolo, OY - pe
        tronco = (self.T[a:b, :, 3] > 0) & ~self.F[a:b]
        linha = np.nonzero(tronco[-1])[0]                          # tronco na linha do pé: o trecho seguido do meio
        trechos = np.split(linha, np.nonzero(np.diff(linha) > 3)[0] + 1)
        meio_x = max(trechos, key=len)
        tronco[:, :meio_x[0] - 1] = tronco[:, meio_x[-1] + 2:] = False
        dentro = np.logical_or.accumulate(tronco, 1) & np.logical_or.accumulate(tronco[:, ::-1], 1)[:, ::-1]
        so = {"T": np.where(dentro[..., None], self.T[a:b], 0).astype(np.uint8), "F": np.zeros_like(tronco)}   # só o tronco se repete
        for q in ("T", "F"):
            o = getattr(self, q)
            if px > 0:
                meio = np.concatenate([so[q][::-1], so[q]] * (px // (2 * miolo) + 1))[-px:]
                n = np.concatenate([o[px:b], meio, o[b:]])
            else:
                n = np.concatenate([np.zeros_like(o[:-px]), o[:b + px], o[b:]])
            setattr(self, q, n)
        self.pontas = [(x, y - px) for x, y in self.pontas]
        self._sem_soltos()

    def _sem_soltos(self):
        """tira o que não está ligado à árvore (capim do pé que subiu com a copa)"""
        falta = self.T[..., 3] > 0
        pecas = []
        while falta.any():
            fila, peca = [tuple(np.argwhere(falta)[0])], []
            falta[fila[0]] = False
            while fila:
                y, x = fila.pop()
                peca.append((y, x))
                for q in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                    if falta[q]:
                        falta[q] = False
                        fila.append(q)
            pecas.append(peca)
        for peca in sorted(pecas, key=len)[:-1]:
            ys, xs = zip(*peca)
            self.T[ys, xs], self.F[ys, xs] = 0, False

    def inclinar(self, px, curva=1.5):
        alto = OY - np.nonzero(self.T[..., 3])[0].min()
        for y in range(OY - alto, OY - 4):
            d = int(round(px * ((OY - y) / alto) ** curva))
            self.T[y], self.F[y] = np.roll(self.T[y], d, 0), np.roll(self.F[y], d)

    def copa(self, de, em, atras=False, espelho=False):
        """soma a copa (só folha) de outra árvore do pack"""
        im, (bx, by) = self.fontes[de]
        im = solido(im).copy()
        im[~e_folha(im)] = 0
        im = vira(im) if espelho else im
        q = Planta(self.fontes)
        q._soma(im, -bx + em[0], -by + em[1])
        m = (q.T[..., 3] > 0) & ((self.T[..., 3] == 0) | (not atras))
        self.T[m], self.F[m] = q.T[m], True
        self._sem_soltos()

    def tufos(self, cor, tipos="pm", passo=1, sobe=6):
        """folhagem só na ponta dos galhos (copa rala, guarda-chuva)"""
        teto = min(y for _, y in self.pontas)
        altas = [p for p in self.pontas if p[1] < teto * .5]
        for i, (x, y) in enumerate(sorted(altas, key=lambda p: p[1])[::passo]):
            q = Planta(self.fontes)
            q.arte("plantas", self.TUFO[tipos[i % len(tipos)]], em=(int(x), int(y) + sobe), espelho=i % 2 == 1)
            q.folha(cor, tudo=True)
            self.T[q.F], self.F[q.F] = q.T[q.F], True

    # ── por cima ──
    def cobrir(self, cor, quanto=.4, onde="folha", grosso=2):
        """cobertura no estilo da neve: na folha, a parte que pega luz; no galho, o dorso"""
        r = np.array(RAMPAS[cor], np.uint8)
        yy, xx = np.mgrid[0:LADO, 0:LADO]
        cheio = self.T[..., 3] > 0
        if onde != "tronco" and self.F.any():
            v = M.V.luz(self.T) + ruido(xx, yy, 2) * 6
            c1, c2 = np.quantile(v[self.F], (1 - quanto, 1 - quanto * .5))
            a, b = self.F & (v >= c1), self.F & (v >= c2)
            self.T[a, :3], self.T[b, :3] = r[-2], r[-1]
        if onde != "folha":
            for k in range(grosso, 0, -1):
                topo = cheio & ~self.F & ~np.roll(cheio, k, 0) & (ruido(xx, xx * 0, 3) + .5 < quanto + .1 - .25 * (k == grosso))
                self.T[topo, :3] = r[-1] if k == 1 else r[-2]

    def musgo(self, cor, quanto=.45):
        """manchas no lado esquerdo e no pé do tronco"""
        yy, xx = np.mgrid[0:LADO, 0:LADO]
        m = (self.T[..., 3] > 0) & ~self.F
        beira = sum((~np.roll(m, k, 1)).astype(int) for k in (1, 2, 3, 4, 5))
        q = m & (beira / 5 + ruido(xx, yy, 4) + ruido(xx, yy, 2) * .5 + np.clip(1 - (OY - yy) / 26, 0, .5) > 1.35 - quanto)
        r = np.array(RAMPAS[cor], np.uint8)
        n = np.clip((ruido(xx, yy, 2) + .5) * 3, 0, 2).astype(int) + (beira > 2)
        self.T[q, :3] = r[np.clip(n[q] + len(r) - 4, 0, len(r) - 1)]

    def pendurar(self, cor, comp=20, grupos=5, semente=3):
        """vinhas em grupos, nascendo dentro da beira de baixo da copa (ou sob o galho)
        com a cor da própria folha; "cor" só vale para árvore sem folha"""
        r = np.random.default_rng(semente)
        cheio = self.T[..., 3] > 0
        g = RAMPAS[self.rampa if self.F.any() else cor]
        # de onde pode nascer: ponto com vão livre embaixo, na parte baixa da copa
        origem = self.F if self.F.any() else cheio
        ys = np.nonzero(origem)[0]
        teto, chao = ys.min(), ys.max()
        piso = teto + (chao - teto) * (.55 if self.F.any() else .1)
        nasce = {}
        for x in range(LADO):
            for y in np.nonzero(origem[:, x])[0][::-1]:
                if piso < y < OY - 26 and not cheio[y + 1:y + 14, x].any():
                    nasce[x] = int(y)
                    break
        if not nasce:
            return
        xs = np.array(sorted(nasce))
        centros = np.quantile(xs, (np.arange(grupos) + .2 + r.random(grupos) * .6) / grupos).astype(int)
        fios = []
        for c in centros:
            n, longo = int(r.integers(2, 5)), .55 + r.random() * .6
            for j in range(n):
                x = int(c + (j - n / 2) * r.integers(3, 6))
                if x in nasce:
                    fios.append((bool(r.random() < .45), x, comp * longo * (.45 + r.random() * .75), r.random() * 6, r.random() * 2 - 1))
        for atras, x0, c, fase, vento in sorted(fios, key=lambda f: not f[0]):
            y0, c = nasce[x0] - 4, int(c) + 4
            c = min(c, OY - 8 - y0)
            ant = x0
            for k in range(c):
                q = k / c
                x = x0 + int(round(np.sin(fase + k * .22) * 1.1 * q + vento * 2.5 * q * q))
                larg = 1 + int(q < .55) + int(q < .25 and not atras) + int((k + x0) % 5 == 0 and .15 < q < .85)
                tom = 0 if atras else min(1 + int(q * 2.2), 2)
                for X in range(min(x, ant), max(x + larg, ant + 1)):
                    if (atras or k < 3) and self.T[y0 + k, X, 3]:
                        continue                                   # o começo fica coberto pela folha
                    self.T[y0 + k, X] = tuple(g[tom if X < x + larg - 1 or larg == 1 else max(tom - 1, 0)]) + (255,)
                    self.F[y0 + k, X] = self.vinha[y0 + k, X] = True
                ant = x

    def flores(self, cor, n=60, semente=5):
        """cachos de flor na parte clara da copa"""
        r, g = np.random.default_rng(semente), RAMPAS[cor]
        v = M.V.luz(self.T)
        ys, xs = np.nonzero(self.F & (v > np.quantile(v[self.F], .35)))
        for i in r.integers(0, len(ys), n):
            for _ in range(int(r.integers(3, 9))):
                y, x = int(ys[i] + r.normal() * 2.4), int(xs[i] + r.normal() * 3.4)
                if self.F[y, x] and self.F[y + 1, x + 1]:
                    self.T[y, x:x + 2, :3] = g[-1 - int(r.integers(0, 2))]
                    self.T[y + 1, x, :3] = g[0]

    def cogumelos(self, lista, cor="cog_ocre"):
        """orelha-de-pau no tronco [[x, y, meia largura], ...]"""
        for x, y, w in lista:
            M.torno(self.T, [x, y], [[w * .94, 0], [w, 1.4], [w * .7, w * .42], [0, w * .56]], "liso", cor, 2)
            self.T[OY + y + int(w * .5) + 1, OX + x - w + 2:OX + x + w - 1] = tuple(RAMPAS[cor][0]) + (255,)

    def brasa(self, n=8, semente=2):
        r = np.random.default_rng(semente)
        ys, xs = np.nonzero((self.T[..., 3] > 0) & ~self.F & (np.arange(LADO)[:, None] < OY - 6))
        for i in r.integers(0, len(ys), n):
            self.T[ys[i], xs[i], :3] = (206, 100, 52)
            self.T[ys[i] + 1, xs[i], :3] = (92, 48, 40)

    # ── pedra ──
    def capa(self, cor, alto, falha=.3):
        """cobertura assentada em cima da pedra"""
        M.capa(self.T, cor, alto, falha)

    def _risco(self, r, cor, y0, x0, comp):
        x = float(x0)
        rumo = .45
        for k in range(comp):
            rumo = -rumo if r.random() < .22 else rumo
            x += rumo
            q = y0 + k, int(x)
            if self.T[q][3]:
                self.T[q][:3] = cor
                if self.T[q[0], q[1] + 1, 3]:
                    self.T[q[0], q[1] + 1, :3] = np.minimum(self.T[q[0], q[1] + 1, :3].astype(int) + 14, 255)

    def rachar(self, n, cor, semente=4):
        """rachaduras descendo do alto da pedra"""
        r = np.random.default_rng(semente)
        c = tuple(int(cor[i:i + 2], 16) for i in (0, 2, 4))
        xs = np.nonzero(self.T[..., 3].any(0))[0]
        n = max(1, round(n * len(xs) / 45))                        # n = rachas numa pedra de 45 px
        for i in range(n):
            x = int(xs[0] + len(xs) * (i + .3 + r.random() * .4) / n)
            col = np.nonzero(self.T[:, x, 3])[0]
            if len(col) > 8:
                self._risco(r, c, col[0] + int(len(col) * .1), x, int(len(col) * (.45 + r.random() * .4)))

    def fendas(self, n, semente=7):
        """fenda com brasa no fundo"""
        self.rachar(n, "a8482c", semente)
        ys, xs = np.nonzero((self.T[..., :3] == (168, 72, 44)).all(-1))
        self.T[ys[::4], xs[::4], :3] = (232, 142, 70)

    def camadas(self, passo, cor):
        """faixas de sedimento gastas pelo vento"""
        c = np.array([int(cor[i:i + 2], 16) for i in (0, 2, 4)])
        yy, xx = np.mgrid[0:LADO, 0:LADO]
        k = yy + ruido(xx, yy * 0, 9) * 5 + ruido(xx, yy, 3) * 1.2
        m = (self.T[..., 3] > 0) & (np.floor(k) % passo == 0) & (ruido(xx, yy * 0 + np.floor(k / passo) * 9, 5) > -.22)
        self.T[m, :3] = (self.T[m, :3] * .45 + c * .55).astype(np.uint8)

    # ── plantas baixas ──
    def tronco_caido(self, comp, grosso, cor, inclina=5):
        m = comp / 2
        self._risca([[-m, -grosso, grosso], [0, -grosso - inclina * .4, grosso * .96], [m, -grosso - inclina, grosso * .85]], cor)
        self._risca([[m * .1, -grosso * 1.5, grosso * .4], [m * .3, -grosso * 2.6, grosso * .3], [m * .5, -grosso * 3.3, .8]], cor)
        r = RAMPAS[cor]                                            # corte com anéis na ponta
        yy, xx = np.mgrid[0:LADO, 0:LADO]
        d = np.hypot((xx - OX + m) / (grosso * .55), (yy - OY + grosso) / grosso)
        for lim, c in ((1, r[1]), (.82, r[-1]), (.5, r[-2]), (.26, r[-1])):
            self.T[d <= lim] = tuple(c) + (255,)

    def moita(self, n, alto, cor, semente=1, meia=12, fino=1.1):
        """varas secas/juncos saindo do mesmo pé"""
        r = np.random.default_rng(semente)
        for i in range(n):
            s = (i / max(n - 1, 1) - .5) * 2
            a = alto * (.65 + .45 * r.random()) * (1 - abs(s) * .25)
            self._risca([[s * meia * .25, 0, fino], [s * meia * .6, -a * .55, fino * .8], [s * meia * (1 + r.random() * .3), -a, .6]], cor)
            self.pontas.append((s * meia, -a))

    # ── saída ──
    def recorta(self):
        ys, xs = np.nonzero(self.T[..., 3])
        a, b, c, d = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        return self.T[b:d, a:c].copy(), [int(OX - a), int(OY - b)], self.F[b:d, a:c].copy()

    def faz(self, passos):
        for p in passos:
            k = dict(p)
            getattr(self, k.pop("op"))(**k)
        return self


def cor_da_folha(im, f):
    """cor das folhas que caem no corte ("" = árvore seca, não solta folha)"""
    m = f & (im[..., 3] > 0)
    return "" if m.sum() < 60 else "%02x%02x%02x" % tuple(int(round(v)) for v in im[m][:, :3].mean(0))


def arvores(fontes, toco):
    """[(meta, imagem, imagem do toco)] de todos os biomas. toco = recorte do pack"""
    out = []
    for bioma, r in json.load(open(RECEITAS))["biomas"].items():
        t = Planta(fontes)
        cola(t.T, solido(toco), -17, -22)
        ti, _, _ = t.faz(r["toco"]).recorta()
        for i, a in enumerate(r["arvores"]):
            im, base, f = Planta(fontes).faz(a["passos"]).recorta()
            tipo = a.get("tipo", "tree")
            out.append(({"id": "%s_%s%d" % (bioma, tipo, r.get("de", 0) + i), "color": bioma, "kind": tipo, "size": int((im[..., 3] > 0).sum()),
                         "snow": False, "base": base, "leaf": cor_da_folha(im, f)}, Image.fromarray(im), Image.fromarray(ti)))
    return out


def plantas(fontes=None):
    """[(id, imagem, base, foot)]: 4 por bioma"""
    out = []
    for bioma, r in json.load(open(RECEITAS))["biomas"].items():
        for i, passos in enumerate(r["plantas"]):
            im, base, _ = Planta(fontes).faz(passos).recorta()
            out.append(("bush_%s%d" % (bioma, i), Image.fromarray(im), base, (36, 10) if i == 2 else (0, 0)))
    return out


AMBIENTE = os.path.join(os.path.dirname(RECEITAS), "..", "..", "data", "world", "ambiente.json")
# formas do pack: (folha, recorte, pé de colisão); a cor e a cobertura vêm da tabela
FORMAS = [("props", (2, 375, 62, 447), (50, 18)), ("props", (1, 448, 32, 478), (26, 9)), ("props", (34, 481, 65, 512), (26, 9)),
          ("props", (0, 480, 33, 512), (28, 9)), ("props", (67, 449, 95, 465), (0, 0)), ("fm", (1, 263, 33, 285), (0, 0))]


def pedras():
    """[(id, imagem, base, foot)]: pedra_<bioma>0..5 (pico, três blocos, pedra baixa, seixos)"""
    out = []
    for bioma, linha in json.load(open(AMBIENTE))["biomas"].items():
        if "pedra" not in linha:
            continue
        nome = "pedra_" + bioma
        RAMPAS[nome] = [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in linha["pedra"]["tons"]]
        for i, (folha, caixa, pe) in enumerate(FORMAS):
            p = Planta(None)
            p.arte(folha, caixa)
            p.folha(nome, tudo=True)
            im, base, _ = p.faz(linha["pedra"]["passos"]).recorta()
            out.append(("%s%d" % (nome, i), Image.fromarray(im), base, pe))
    return out
