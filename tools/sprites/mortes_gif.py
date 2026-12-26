#!/usr/bin/env python3
"""Prévias em movimento das mortes (gente, ogro) e da queda das árvores, com a sombra e a poeira do jogo.

python tools/sprites/mortes_gif.py <pasta> [gente] [ogro] [arvores]
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "world"))
import chibi
import monstros_gif as G
import monstros_prancha as P
import mortes
import ogro_morte
import queda_arvore as Q

DT, EF = G.DT, G.EF["efeitos"]
MADEIRA = ["#d9b27c", "#a87c4c", "#7c5636"]
# partículas novas, no formato de data/world/efeitos.json (o agente codigo leva para lá)
EF["corpo_cai"] = {"particulas": [dict(EF["passo_pesado"]["particulas"][0], n=4, larg=[10, 1], tam=[1, 3], vel=[14, 50], sobe=[2, 7])]}
EF["corpo_pesado"] = {"particulas": [dict(EF["pouso"]["particulas"][0], n=9, larg=[26, 2], tam=[2, 5], vida=[0.4, 0.7], sobe=[1, 5]), dict(EF["pouso"]["particulas"][1], n=8)]}
EF["arvore_estala"] = {"particulas": [dict(tipo="lasca", n=12, cor=MADEIRA, tam=[1, 2], vel=[20, 90], leque=200, sobe=[30, 100], grav=300, vida=[0.35, 0.6], larg=[4, 1], alt=1.0)]}


EF["lasca_pedra"] = {"particulas": [dict(tipo="lasca", n=5, cor=["#969492", "#6c6a70", "#52505c"], tam=[1, 2], vel=[8, 40], leque=360, sobe=[5, 25], grav=260, vida=[0.35, 0.6], larg=[3, 3], alt=1.0)]}
EF["brasa_solta"] = {"particulas": [dict(tipo="lasca", n=6, cor=["#ffd678", "#f08c34", "#c8502a"], tam=[1, 1], vel=[4, 16], leque=360, sobe=[14, 30], grav=-6, freio=1.5, vida=[0.5, 1.0], larg=[4, 3], alt=1.0)]}
EF["fumaca_fina"] = {"particulas": [dict(tipo="nuvem", cor=["#8a848a", "#5c565e"], n=1, tam=[1, 2], vel=[0, 3], leque=360, sobe=[12, 16], freio=1, vida=[0.8, 1.2], achata=1, larg=[1, 0], alt=1.0)]}
EF["brilho_solta"] = {"particulas": [dict(tipo="lasca", n=8, cor=["#fadE8c", "#c8f0d0", "#f4fff0"], tam=[1, 1], vel=[4, 18], leque=360, sobe=[0, 8], grav=14, freio=1.5, vida=[0.6, 1.1], larg=[6, 5], alt=1.0)]}


def folhas(cor, larg, n, neve=False):
    c = np.array([int(cor[i:i + 2], 16) for i in (0, 2, 4)], float)
    tons = ["#%02x%02x%02x" % tuple(np.clip(c * k, 0, 255).astype(int)) for k in (0.75, 1.0, 1.25)]
    out = [dict(tipo="lasca", n=n, cor=tons, tam=[1, 2], vel=[10, 70], leque=360, sobe=[20, 70], grav=70, freio=2.2, vida=[0.7, 1.5], larg=[larg, 10])]
    if neve:
        out += [dict(tipo="lasca", n=n * 2, cor=["#ffffff", "#e6eef4", "#c4d2de"], tam=[1, 2], vel=[10, 60], leque=360, sobe=[10, 50], grav=150, freio=1.5, vida=[0.5, 1.0], larg=[larg, 10]),
                dict(tipo="nuvem", cor=["#ffffff", "#ccd8e2"], n=max(4, n // 2), tam=[3, 6], vel=[8, 40], leque=360, sobe=[2, 9], freio=5, vida=[0.5, 0.9], achata=0.8, larg=[larg, 8])]
    return out


class Palco:
    def __init__(self, bioma, w, h, z):
        self.bioma, self.w, self.h, self.z, self.tufos, self.parts, self.fundo, self.qs = bioma, w, h, z, [], [], [], []
        self.chao = P.chao(bioma, w, h)
        self.letras = []

    def solta(self, nome, x, y, d=(0, 1), forca=1, alto=0):
        G.solta(self, nome, x, y, d, forca, alto)

    def atras(self, nome, x, y, forca=1):
        """A mesma poeira, por trás de quem caiu."""
        n = len(self.tufos)
        self.solta(nome, x, y, (0, -1), forca)
        self.fundo += self.tufos[n:]
        del self.tufos[n:]

    def quadro(self, monta):
        im = self.chao.copy()
        G.pinta_nuvem(im, self.fundo)
        monta(im)
        G.passa(self.fundo, DT)
        G.pinta_nuvem(im, self.tufos)
        G.pinta_parts(im, self.parts)
        G.passa(self.tufos, DT)
        G.passa(self.parts, DT)
        g = im.resize((self.w * self.z, self.h * self.z), 0).convert("RGB")
        d = ImageDraw.Draw(g)
        for x, y, t, tam in self.letras:
            d.text((x + 1, y + 1), t, (36, 40, 30), G.fonte(tam))
            d.text((x, y), t, (250, 244, 226), G.fonte(tam))
        self.qs.append(g)

    def grava(self, arq, cores=()):
        am = Image.new("RGB", (self.qs[0].width, self.qs[0].height * 12))
        for i in range(12):
            am.paste(self.qs[len(self.qs) * i // 12], (0, i * self.qs[0].height))
        pal = am.quantize(255, method=0, dither=0)
        qs = [q.quantize(palette=pal, dither=0) for q in self.qs]
        qs[0].save(arq, save_all=True, append_images=qs[1:], duration=int(DT * 1000), loop=0, optimize=False)
        print(os.path.basename(arq), self.qs[0].size, len(qs), round(os.path.getsize(arq) / 1e6, 2), "MB")


def poe(im, a, o, x, y):
    """Cola a (com a âncora o) em x, y, cortando o que sai da tela."""
    a = a if isinstance(a, Image.Image) else Image.fromarray(a)
    bb = a.getbbox()
    if bb:
        G.poe(im, a.crop(bb), int(round(x - o[0] + bb[0])), int(round(y - o[1] + bb[1])))


def sombra_do_corpo(a, o, larg=1.0):
    """A sombra sai do que toca o chão: a faixa de baixo do corpo, na largura que ela tem no quadro."""
    ys, xs = np.nonzero(a[..., 3] > 125)
    baixo = ys.max()
    alt = baixo - ys.min()
    f = ys > baixo - 9
    x0, x1 = np.percentile(xs[f], [1, 99])
    a_ = max(5.0, (x1 - x0) / 2 + 1) * larg
    return ((x0 + x1) / 2 + 0.5 - o[0], min(0, baixo - o[1]) - (0 if alt > 20 else 2), a_, max(2.6, a_ * (0.30 if alt > 20 else 0.36)), 0.0, 0.0)


# ─── gente ───────────────────────────────────────────────────────────────────

VISTAS = (("left", "lado"), ("down", "frente"), ("up", "costas"))


def pessoa(tipo, cabelo, vista, desmaio, arma=True):
    r = chibi.human()
    if tipo:
        chibi.OUTFITS["dude"][tipo](r)
    cam = {"cabelo": (chibi.hair_style_fn(cabelo), "cabeca")}
    if arma:
        cam["arma"] = (chibi.ITEMS["espada_ferro"]["draw"], "arma")
    return mortes.quadros(r, vista, cam, desmaio)


def linha_do_tempo(qs, passo, antes, depois):
    """Índice do quadro em cada DT."""
    out = [0] * int(antes / DT)
    t, fim = 0.0, 0.0
    for k, q in enumerate(qs):
        fim += q[0] * passo
        while t < fim - 1e-6:
            out.append(k)
            t += DT
    return out + [len(qs) - 1] * int(depois / DT)


ELENCO = (("Morte", "tunica", "curto", False), ("Morte", "f_vestido", "longo", False), ("Desmaio (respira)", "tunica", "curto", True))


def gente(pasta, elenco):
    W, H, Z = 68, 52, 4
    p = Palco("grass", W * 3, H * len(elenco), Z)
    L = []
    for j, (nome, tipo, cab, desm) in enumerate(elenco):
        for i, (v, leg) in enumerate(VISTAS):
            qs = pessoa(tipo, cab, v, desm)
            nu = [np.asarray(q[1]) for q in pessoa(tipo, cab, v, desm, False)]      # a espada caída não engorda a sombra do corpo
            L.append((W * i + W // 2, H * j + 36, qs, nu, linha_do_tempo(qs, 0.1, 0.5, 0.0)))
            p.letras.append((W * i * Z + 6, H * j * Z + 4, f"{nome}, {leg}", 15))
    n = max(len(l[4]) for l in L) + int(1.4 / DT)
    for t in range(n):
        def monta(im):
            for x, y, qs, nu, lt in L:
                k = lt[min(t, len(lt) - 1)]
                a = np.asarray(qs[k][1])
                G.sombra(im, x, y, sombra_do_corpo(nu[k], (48, 75)))
                poe(im, a, (48, 75), x, y)
        for x, y, qs, nu, lt in L:
            k = lt[min(t, len(lt) - 1)]
            po = qs[k][2].get("po")
            if po and t < len(lt) and (t == 0 or lt[t - 1] != k):
                p.solta("corpo_cai", x + po[0] * 1.5, y + po[1] * 1.5 * 0.45 + 3, forca=po[2])
                p.atras("corpo_cai", x + po[0] * 1.5, y + po[1] * 1.5 * 0.45 - 4, forca=po[2])
        p.quadro(monta)
    p.grava(os.path.join(pasta, "morte_humano.gif"))


# ─── povos ───────────────────────────────────────────────────────────────────

SEIS = ("pedrino", "ignari", "velados", "fairy", "dragon", "sibilantes")


def povos(pasta, desmaio, nome):
    """Os seis povos lado a lado: de lado, de frente e de costas."""
    import mortes_povos as MP
    W, H, Z = 70, 54, 3
    p = Palco("grass", W * 6, H * 3, Z)
    L = []
    for i, sid in enumerate(SEIS):
        p.letras.append((W * i * Z + 6, 3, MP.NOME[sid], 15))
        for j, (v, leg) in enumerate(VISTAS):
            qs, nu = MP.quadros(sid, v, desmaio), [np.asarray(q[1]) for q in MP.quadros(sid, v, desmaio, False)]
            L.append((W * i + W // 2, H * j + 40, qs, nu, linha_do_tempo(qs, MP.POVOS[sid].passo, 0.4, 0.0)))
    n = max(len(l[4]) for l in L) + int(1.0 / DT)
    for t in range(n):
        for x, y, qs, nu, lt in L:
            k = lt[min(t, len(lt) - 1)]
            e = qs[k][2]
            if t < len(lt) and t and lt[t - 1] != k:
                if e.get("po"):
                    a, b, f = e["po"]
                    p.solta("corpo_cai", x + a * 1.5, y + b * 0.65 + 3, forca=f)
                    p.atras("corpo_cai", x + a * 1.5, y + b * 0.65 - 5, forca=f)
                if e.get("fx"):
                    p.solta(e["fx"][0], x + e["fx"][1] * (1 if qs is not None else 1), y, alto=e["fx"][2])
            if "fogo" in e and e["fogo"] == 0 and t % 9 == 0:             # o fio de fumaça que fica
                p.solta("fumaca_fina", x - 8 * (1 if e["cima"][0] < 0 else -1), y, alto=6)

        def monta(im):
            for x, y, qs, nu, lt in L:
                k = lt[min(t, len(lt) - 1)]
                G.sombra(im, x, y, sombra_do_corpo(nu[k], (48, 75)))
                poe(im, qs[k][1], (48, 75), x, y)
        p.quadro(monta)
    p.grava(os.path.join(pasta, nome))


# ─── lobo ────────────────────────────────────────────────────────────────────

def lobo(pasta):
    """Em cima, três lobos cruzam a mata (andar, correr, frear, farejar, uivar, atacar, apanhar, morrer); embaixo, os mesmos gestos nas 8 direções."""
    from multiprocessing import Pool
    import monstros_anim as A
    W, H, Z, topo = 352, 196, 3, 88
    p = Palco("grass", W, H, Z)
    ac = A.acoes("lobo")
    oito = ("left", "down_left", "down", "down_right", "right", "up_right", "up", "up_left")
    cores = ("cinza", "branco", "negro")
    with Pool(4) as pool:
        R = {c: A.rende(pool, "lobo", c, oito) for c in cores}
    ev = A.EVENTOS["lobo"]
    seg = lambda a: sum(q[0] for q in ac[a]["quadros"]) / ac[a]["fps"]

    def qual(a, t):
        """Quadro da ação no instante t."""
        t = t * ac[a]["fps"]
        qs = [q[0] for q in ac[a]["quadros"]]
        t = t % sum(qs) if ac[a]["loop"] else t
        for i, d in enumerate(qs):
            if t < d:
                return i
            t -= d
        return len(qs) - 1
    vel = {a: ac[a]["passada"] or 0 for a in ac}                       # px por segundo em que a pata não escorrega
    rota = [("walk", 1.4), ("run", 1.1), ("freia", seg("freia")), ("idle", 0.5), ("fareja", seg("fareja")), ("uiva", seg("uiva")), ("attack", seg("attack")), ("idle", 0.3), ("attack", seg("attack")),
            ("hurt", seg("hurt")), ("idle", 0.3), ("death", seg("death") + 1.4)]
    nome = dict(walk="Anda", run="Corre", freia="Freia", idle="Parado", fareja="Fareja", uiva="Uiva", attack="Ataca", hurt="Apanha", death="Morre")
    corrido = sum(vel[a] * d for a, d in rota if a in ("walk", "run")) + 10
    dura = sum(d for _, d in rota)
    marca = {}
    for f in range(int(dura / DT)):
        t, x = f * DT, 0.0
        for a, d in rota:
            if t < d:
                x += vel[a] * t if a in ("walk", "run") else 10 * min(1, t / 0.25) if a == "freia" else 0
                break
            t -= d
            x += vel[a] * d if a in ("walk", "run") else 10 if a == "freia" else 0
        k = qual(a, t)
        p.letras = [(8, 6, nome[a], 22), (8, topo * Z + 4, "As 8 direções", 14)]
        cena = []
        for i, c in enumerate(cores):                                   # a matilha cruza a tela
            cena.append((c, "left", 44 + corrido + 70 * i - x - 10 * (i == 1), 46 + 16 * i))
        for i, v in enumerate(oito):
            cena.append((cores[i % 3], v, 44 + 88 * (i % 4), topo + 42 + 52 * (i // 4)))
        for i, (c, v, px, py) in enumerate(cena):
            e = ev.get(a, {}).get(k)
            if e and marca.get(i) != (a, k, int(t / max(seg(a), 0.01))):
                sx = {"left": -1, "right": 1}.get(v, 0)
                p.solta(e[0], px + sx * e[2], py + 1, (sx or 0, 0 if sx else 1), e[1])
            marca[i] = (a, k, int(t / max(seg(a), 0.01)))

        def monta(im):
            ImageDraw.Draw(im).rectangle((0, topo, W, topo + 1), fill=(46, 52, 40))
            for c, v, px, py in cena:
                q, s = R[c][a, v][k]
                if -40 < px < W + 40:
                    G.sombra(im, int(px), py, s)
                    poe(im, q, (A.OX, A.OY), px, py)
        p.quadro(monta)
    p.grava(os.path.join(pasta, "lobo_completo.gif"))


# ─── ogro ────────────────────────────────────────────────────────────────────

def ogro(pasta):
    W, H, Z = 108, 70, 3
    vs = (("left", "esquerda"), ("right", "direita"), ("down", "frente"), ("up", "costas"))
    p = Palco("grass", W * 4, H, Z)
    L = []
    for i, (v, leg) in enumerate(vs):
        qs = [(t, *ogro_morte.desenha(v, e), e) for t, e in ogro_morte.passos(v)]
        L.append((W * i + W // 2 + (10 if v == "left" else -10 if v == "right" else 2), H - 16, qs, linha_do_tempo(qs, 0.11, 0.5, 1.6)))
        p.letras.append((W * i * Z + 6, 4, f"Morte do ogro, {leg}", 15))
    treme = 0.0
    for t in range(max(len(l[3]) for l in L)):
        ks = [l[3][min(t, len(l[3]) - 1)] for l in L]
        for (x, y, qs, lt), k in zip(L, ks):
            e = qs[k][3]
            if t and t < len(lt) and lt[t - 1] != k:
                if e.get("po"):
                    q = "corpo_pesado" if e["po"][1] >= 1 else "passo_pesado"
                    p.solta(q, x + e["po"][0], y + 4)
                    p.atras(q, x + e["po"][0], y - 6, max(1, e["po"][1]))
                treme = max(treme, e.get("treme") or 0)
        mexe = round(treme * math.sin(t * 2.6))
        treme *= 0.72

        def monta(im):
            for (x, y, qs, lt), k in zip(L, ks):
                G.sombra(im, x, y + mexe, sombra_do_corpo(qs[k][2] if qs[k][2].ndim == 3 else qs[k][1], (110, 115), 1.05))
                poe(im, qs[k][1], (110, 115), x, y + mexe)
        p.quadro(monta)
    p.grava(os.path.join(pasta, "morte_ogro.gif"))


# ─── árvores ─────────────────────────────────────────────────────────────────

GOLPES = (0.70, 1.55, 2.40)                    # o machado bate; o terceiro derruba


def verga(a, base, q):
    """A árvore em pé vergada pela pancada: o pé fica, a ponta anda (não é giro)."""
    out = np.zeros_like(np.pad(a, ((0, 0), (28, 28), (0, 0))))
    for y in range(a.shape[0]):
        d = 28 + int(round(q * max(0, (base[1] - y) / 60) ** 1.4))
        out[y, d:d + a.shape[1]] = a[y]
    return out, (base[0] + 28, base[1])


def balanco(t):
    """O balanço de hoje, em fração (1 = todo para longe do machado)."""
    p = ((0, 0), (0.07, 1), (0.19, -0.57), (0.29, 0.21), (0.39, 0))
    return float(np.interp(t, [a for a, _ in p], [b for _, b in p]))


class Hoje:
    """A queda que está no jogo: o desenho inteiro gira 90 graus e apaga."""
    def __init__(self, c, lado):
        self.c, self.lado, v = c, lado, c["v"]
        self.im, self.base = Image.fromarray(Q.recorte(v["rect"])), v["base"]
        self.toco, self.tb = Q.recorte(v["stump"]["rect"]), v["stump"]["base"]

    def monta(self, im, x, y, t, n):
        q = t - GOLPES[2]
        if q >= 0:
            poe(im, self.toco, self.tb, x, y)
        ang = 0.07 * balanco(t - GOLPES[n - 1]) * self.lado if 0 < n < 3 else 0 if q < 0 else self.lado * math.pi / 2 * min(1, q / 0.85) ** 2
        if q >= 1.2:
            return
        w, h = self.im.size
        r = max(w, h) + 4
        tela = Image.new("RGBA", (2 * r, 2 * r))
        tela.paste(self.im, (r - self.base[0], r - self.base[1]))
        a = np.asarray(tela.rotate(-math.degrees(ang), Image.NEAREST)).copy()
        if q > 0.85:
            a[..., 3] = (a[..., 3] * (1 - (q - 0.85) / 0.35)).astype(np.uint8)
        else:
            G.sombra(im, x, y, (0, 0, self.c["w"] * 0.5 + 9, 5, 0, 0)) if q < 0 else None
        poe(im, a, (r, r), x, y)


class Nova:
    def __init__(self, c, lado):
        self.c, self.lado = c, lado
        self.r = Q.roteiro(c, lado, int(1 / DT))
        self.pe = [Q.talho(c, lado, n) if n else (Q.recorte(c["v"]["rect"]), c["base"]) for n in range(3)]
        self.toco = Q.toco(c, lado)
        self.cache = {}

    def estado(self, t):
        k = int(round((t - GOLPES[2]) / DT))
        return None if k < 0 or k >= len(self.r) else (k, *self.r[k])

    def monta(self, im, x, y, t, n):
        e, sx = self.estado(t), self.c["w"] * 0.5 + 9
        if t < GOLPES[2]:
            a, o = verga(*self.pe[n], 2.0 * balanco(t - GOLPES[n - 1]) * self.lado if n else 0)
            G.sombra(im, x, y, (0, 0, sx, 5, 0, 0))
            poe(im, a, o, x, y)
            return
        G.sombra(im, x, y, (0, 0, sx, 5, 0, 0))
        if not e:
            poe(im, *self.toco, x, y)
            for i, dx in enumerate((0.30, 0.52)):                         # a madeira que fica
                poe(im, MAD, (8, 12), x + self.lado * (18 + self.c["alto"] * dx), y + 2 + 4 * i)
            return
        k, est, _ = e
        a, o, pt = Q.quadro(self.c, lado=self.lado, **est)
        if self.lado < 0:
            a, o = a[:, ::-1], (a.shape[1] - o[0], o[1])
        if pt and a[..., 3].any():                                        # a sombra corre no chão debaixo do tronco; perto do chão vira a silhueta de quem cai
            deita = min(1, max(0, (est["ang"] - 58) / (Q.solo(self.c, self.lado) - 58)))
            if deita < 0.6:
                px, alto = pt["ponta"][0], max(0, -pt["ponta"][1] * 0.5)
                meia = max(6, (px - pt["boca"][0]) / 2)
                G.sombra(im, x, y + 1, (self.lado * (pt["boca"][0] + meia), 0, meia, 5 + 4 * deita, 0, min(12, alto * 0.25)))
            if deita > 0:
                m = np.asarray(Image.fromarray(a[..., 3]).resize((a.shape[1], max(1, round(a.shape[0] * (0.25 + 0.75 * deita)))), 0)) > 0
                b = np.zeros(m.shape + (4,), np.uint8)
                b[m] = (26, 18, 36, int(80 * deita))
                poe(im, b, (o[0] + 1, o[1] * m.shape[0] / a.shape[0]), x, y + 4 + est.get("sobe", 0) * 0.6)
        if est["ang"] < 45:
            poe(im, *self.toco, x, y)
            poe(im, a, o, x, y)
        else:                                                             # deitada, a árvore passa na frente do toco só se cair para quem olha; aqui a boca encosta atrás da raiz
            poe(im, a, o, x, y)
            poe(im, *self.toco, x, y)

    def efeitos(self, p, x, y, t):
        e, c = self.estado(t), self.c
        if not e or not e[2]:
            return
        folha, meio, neve = c["v"]["leaf"], x + self.lado * c["alto"] * 0.55, c["id"].startswith("snow")
        h = c["base"][1] - c["y"]
        if e[2] == "estala":
            p.solta("arvore_estala", x + self.lado * c["w"] / 2, y, (self.lado, 0), alto=h)
        elif e[2] == "bate":
            EF["lascas_"] = {"particulas": [dict(EF["arvore_cai"]["particulas"][1], n=6 if folha else 20, larg=[c["alto"] * 0.4, 5])]}
            p.solta("lascas_", meio, y + 2)
            # a poeira sai de baixo: pela beira da copa que encosta no chão, na frente e atrás (atrás, coberta pela árvore)
            EF["po_"] = {"particulas": [dict(EF["arvore_cai"]["particulas"][0], n=2, larg=[5, 1], vel=[12, 55], leque=150, sobe=[2, 8])]}
            a, o, _ = Q.quadro(c, lado=self.lado, **self.r[-int(1 / DT)][0])
            cols = np.nonzero((a[..., 3] > 0).any(0))[0]
            for q in np.linspace(cols[0] + 8, cols[-1] - 4, 11 if folha else 7).astype(int):
                ys = np.nonzero(a[:, q, 3])[0]
                ys = ys if folha else ys[ys > o[1] - 14]                  # galho no alto não levanta pó
                if len(ys):
                    p.solta("po_", x + self.lado * (q - o[0]), y + max(3, ys.max() - o[1]), (0, 1))
                    p.atras("po_", x + self.lado * (q - o[0]), y + min(-3, ys.min() - o[1] + 6))
            if folha:
                EF["folhas_"] = {"particulas": folhas(folha, c["alto"] * 0.34, 34, neve)}
                p.solta("folhas_", x + self.lado * c["alto"] * 0.68, y - 4)
        elif e[2] == "assenta":
            p.solta("passo_pesado", meio, y + 3, forca=2)
            if folha:
                EF["folhas_"] = {"particulas": folhas(folha, c["alto"] * 0.30, 12, neve)}
                p.solta("folhas_", x + self.lado * c["alto"] * 0.68, y - 2)
        elif e[2] == "some":
            EF["folhas_"] = {"particulas": folhas(folha or "8a6a4a", c["alto"] * 0.36, 22)}
            p.solta("folhas_", meio, y - 2)


MAD = Image.open(os.path.join(P.ROOT, "images/collectable_arvore_texture.png")).convert("RGBA").crop((0, 0, 16, 16))


def lenhador(t, lado):
    """O humano do jogo no golpe de machado, com o acerto no instante de GOLPES."""
    tempos, hit = (0.75, 0.85, 0.4, 0.9, 0.5, 0.6), 3
    d = "right" if lado > 0 else "left"
    fs, ax, ay = LEN.setdefault(d, (G.humano("chop_" + d), G.humano("idle_" + d)))[0]
    for g in GOLPES:
        ini = g - sum(tempos[:hit]) * 0.1
        if ini <= t < ini + sum(tempos) * 0.1:
            s = ini
            for k, q in enumerate(tempos):
                s += q * 0.1
                if t < s:
                    return fs[k], ax, ay
    fs, ax, ay = LEN[d][1]
    return fs[0], ax, ay


LEN = {}


def arvore(pasta, vid, bioma, nome, lado=1):
    c, Z = Q.corte(vid), 2
    lado = Q.para_onde(c, lado)
    H = max(c["base"][1] + 10, 100) + 56
    meio = c["v"]["rect"][2] - c["base"][0]
    esq = max(c["base"][0], 44) + 8
    W = int(esq + max(meio, c["alto"] + 34) + 14)
    p = Palco(bioma, W * 2 + 2, H, Z)
    p.letras += [(8, 6, f"{nome}: hoje", 18), ((W + 2) * Z + 8, 6, f"{nome}: nova", 18)]
    x, y = (esq if lado > 0 else W - esq), H - 46
    a, b = Hoje(c, lado), Nova(c, lado)
    folha, dura = c["v"]["leaf"], GOLPES[2] + len(b.r) * DT + 0.9
    for i in range(int(dura / DT)):
        t = i * DT
        n = sum(t >= g - 1e-6 for g in GOLPES)
        for g in GOLPES:
            if abs(t - g) < DT / 2:
                for ox in (0, W + 2):
                    p.solta("machadada", ox + x - lado * c["w"] / 2, y, (lado, 0), alto=c["base"][1] - c["y"])
                    if folha:
                        EF["folhas_"] = {"particulas": [dict(folhas(folha, c["v"]["rect"][2] * 0.35, 6)[0], sobe=[0, 5], grav=60)]}
                        p.solta("folhas_", ox + x, y - c["alto"] * 0.45)
        if abs(t - GOLPES[2] - 0.85) < DT / 2:
            p.solta("arvore_cai", x + lado * c["base"][1] * 0.5, y + 1)
            if folha:
                EF["folhas_"] = {"particulas": [dict(folhas(folha, c["v"]["rect"][2] * 0.35, 14)[0], sobe=[0, 5], grav=60)]}
                p.solta("folhas_", x + lado * c["base"][1] * 0.5, y - 8)
        b.efeitos(p, x + W + 2, y, t)

        def monta(im):
            f, ax, ay = lenhador(t, lado)
            for q, ox in ((a, 0), (b, W + 2)):
                hx = ox + x - lado * (c["w"] / 2 + 17)
                G.sombra(im, hx, y + 3, (0, 0, 8, 3, 0, 0))
                q.monta(im, ox + x, y, t, n)
                poe(im, f, (ax, ay), hx, y + 3)
            d = ImageDraw.Draw(im)
            d.rectangle((W, 0, W + 1, H), fill=(46, 52, 40))
        p.quadro(monta)
    p.grava(os.path.join(pasta, f"queda_{vid}.gif"))
    return p.qs


ARVORES = (("green_tree0", "grass", "Copa larga"), ("snow_pine10", "rock", "Pinheiro"), ("ash_tree0", "grass", "Seca"))

if __name__ == "__main__":
    pasta, quais = sys.argv[1], sys.argv[2:] or ["gente", "ogro", "arvores"]
    if "gente" in quais:
        gente(pasta, ELENCO)
    if "ogro" in quais:
        ogro(pasta)
    if "povos" in quais:
        povos(pasta, False, "mortes_povos.gif")
        povos(pasta, True, "desmaios_povos.gif")
    if "lobo" in quais:
        lobo(pasta)
    for v, b, n in ARVORES:
        if "arvores" in quais or v in quais:
            arvore(pasta, v, b, n)
