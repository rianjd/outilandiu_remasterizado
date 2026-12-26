#!/usr/bin/env python3
"""Prévia dos animais comuns: um GIF por bicho (cena em 3x e as outras direções embaixo), a folha de quadros e a prancha de comparação.

Chão, sombra, poeira e humano são os do jogo, pelas contas de monstros_gif.py. Quem tem duas pelagens aparece com as duas.
Uso: python tools/sprites/animais_gif.py <pasta> [id ... | comparacao]      grava <id>.gif, <id>_quadros.png, folhas/ e animais_comparacao.png
"""
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw

import animais as N
import monstros as M
import monstros_anim as A
import monstros_gif as G
import monstros_prancha as P

G.EF["efeitos"].update(N.EFEITOS_NOVOS)
DT, W, H = G.DT, G.W, G.H
ALVO = 33                                                                    # do pé da cabra ao pé de quem ela acerta
AGUA = Image.open(os.path.join(P.ROOT, "images/TilesetGrass/water_fm.png")).convert("RGBA")


def lago(q, w, h, margem=0):
    """A água do jogo (quadro q de 6), com o barranco de grama em cima."""
    f = Image.new("RGBA", (w, h))
    for y in range(0, h, 32):
        for x in range(0, w, 32):
            f.paste(AGUA.crop((q * 32, (x // 32 * 7 + y // 32 * 3) % 8 % 3 * 32, q * 32 + 32, (x // 32 * 7 + y // 32 * 3) % 8 % 3 * 32 + 32)), (x, y))
    if margem:
        a, g, xs = np.array(f), np.array(P.chao("grass", w, h)), np.arange(w)
        b = (margem + 3 * np.sin(xs / 23) + 2 * np.sin(xs / 9 + 1)).astype(int)
        for x in xs:
            a[:b[x], x] = g[:b[x], x]
            a[b[x]:b[x] + 3, x, :3] = (92, 78, 58)
            a[b[x] + 3:b[x] + 5, x, :3] = (62, 58, 56)
            a[b[x] + 5, x, :3] = (150, 196, 192)
        f = Image.fromarray(a)
    return f


class Outro(G.Bicho):
    """Companheiro de cena: outra pelagem, com o ciclo deslocado."""
    def __init__(self, esp, res, x, y):
        super().__init__(esp, res)
        self.x, self.y = x, y


class Cena(G.Cena):
    def __init__(self, esp, res, outro):
        super().__init__(esp, res)
        self.res2, self.outros, self.vet, self.humano, self.agua, self.tq = outro, [], (0, 0), True, False, 0
        self.pena = ["#%02x%02x%02x" % tuple(c) for c in M.ESPECIES[esp]["subs"][next(iter(M.ESPECIES[esp]["subs"]))].get("pena", ((240, 240, 240),))[:3]]
        self.lagos, G._chao2["agua"] = [lago(q, W, H, 30) for q in range(6)], lago(0, 512, 512)

    def evento(self, k, b=None):
        b = b or self.b
        e = b.ev.get(b.acao, {}).get(k)
        if not e:
            return
        nome, forca, ad, alto = (*e, 0)[:4]
        d, x, y = G.VET[b.dire], b.x if b is not self.b else self.x, b.y if b is not self.b else self.y
        for g in G.EF["efeitos"][nome]["particulas"]:
            if g["cor"] == "pena":
                g["cor"] = self.pena
        G.solta(self, nome, x + d[0] * ad, y + d[1] * ad * 0.5, d, forca, alto)

    def tique(self, legenda):
        self.andou, self.tq = 0.0, self.tq + 1
        for _ in range(4):
            k = self.b.anda(DT / 4)
            if k is not None:
                self.evento(k)
            self.andou += self.b.v() * DT / 4
            for o in self.outros:
                k = o.anda(DT / 4)
                if k is not None:
                    self.evento(k, o)
                if any(self.vet):
                    o.x, o.y = o.x + self.vet[0] * o.v() * DT / 4, o.y + self.vet[1] * o.v() * DT / 4
        self.x, self.y = self.x + self.vet[0] * self.andou, self.y + self.vet[1] * self.andou
        G.passa(self.tufos, DT)
        G.passa(self.parts, DT)
        self.ht += DT
        self.hx, self.hv = self.hx + self.hv * DT, self.hv * math.exp(-7 * DT)
        fr = int(self.tq * DT * 2) % 6
        im = (self.lagos[fr] if self.agua else self.fundo).copy()
        fila = [(self.y, self.x, *self.b.img(), self.b)] + [(o.y, o.x, *o.img(), o) for o in self.outros]
        for y, x, _, s, _ in fila:
            G.sombra(im, round(x), round(y), s)
        if self.humano:
            G.sombra(im, round(self.hx), 78, (0, 0, 8, 3.2, 0, 0))
        G.pinta_nuvem(im, [p for p in self.tufos if not p["g"].get("frente")])
        G.pinta_parts(im, [p for p in self.parts if not p["g"].get("frente") and p["g"]["tipo"] != "lasca"])
        if self.humano:
            a, ox, oy = self.hum["hurt" if self.ht < 0.35 else "idle"]
            q = a[min(len(a) - 1, int(self.ht * 9))] if self.ht < 0.35 else a[int(self.ht * 2) % len(a)]
            G.poe(im, G.clareia(q, 4) if self.ht < 0.10 else q, round(self.hx) - ox, 78 - oy)
        for y, x, q, _, b in sorted(fila, key=lambda f: f[0]):
            G.poe(im, G.clareia(q, 3) if b.acao == "hurt" and b.t < 0.10 else q, round(x) - A.OX, round(y) - A.OY)
        G.pinta_nuvem(im, [p for p in self.tufos if p["g"].get("frente")])
        G.pinta_parts(im, [p for p in self.parts if p["g"].get("frente") or p["g"]["tipo"] == "lasca"])
        bioma, self.bioma = self.bioma, "agua" if self.agua else "grass" if self.bioma == "forest" else self.bioma      # embaixo: água, ou a clareira
        self.quadros.append(self.monta(im, legenda))
        self.bioma = bioma


COME = dict(galinha="ciscar", porco="fuçar", pato="comer", coelho="comer sentado")
GESTO = dict(vaca="rabo e orelha", porco="fareja o ar", ovelha="levanta a cabeça e bale", cabra="sacode a cabeça", veado="vira e lambe o flanco", coelho="lava a cara", galinha="bate as asas", pato="abre as asas e sacode o rabo")


def roteiro(esp, res, res2):
    c = Cena(esp, res, res2)
    b, ac = c.b, c.b.ac
    nome = N.ANIMAIS[esp]["nome"].upper()
    v = {a: e["passada"] for a, e in ac.items()}
    vao = 26 if esp in ("galinha", "pato", "coelho") else 50

    def fica(leg, seg, faz=None):
        for _ in range(max(1, round(seg / DT))):
            c.tique(f"{nome}: {leg}")
            if faz:
                faz()

    def marca(x, dire="left", hx=40, outros=(), y=78, humano=True):
        c.x, c.y, c.hx, c.hv, c.ht, c.vet, c.humano = x, y, hx, 0.0, 9.0, (0, 0), humano
        c.tufos.clear(), c.parts.clear()
        c.outros = [Outro(esp, res2 or res, ox, oy) for ox, oy in outros]
        for o in c.outros:
            o.toca("idle", dire)
            o.t = o.ate() * 0.4
        b.toca("idle", dire)

    def todos(acao, dire=None, atraso=0.35):
        b.toca(acao, dire)
        for i, o in enumerate(c.outros):
            o.toca(acao, dire)
            o.novo = False
            o.t = o.ate() * (atraso * (i + 1) % 1) if ac[acao]["loop"] else 0.0

    def uma(leg, acao, dire=None):
        b.toca(acao, dire)
        fica(leg, b.ate())

    # parado, gesto e comida, com a outra pelagem ao lado
    marca(120, outros=[(120 + vao + 34, 88)])
    fica("parado", b.ate())
    uma(GESTO[esp], "gesto")
    if esp == "vaca" or esp == "ovelha":
        c.outros[0].toca("gesto")
    b.toca("idle")
    fica("parado", 0.4)
    if "baixa" in ac:
        uma(COME.get(esp, "pastar"), "baixa")
        if c.outros:
            c.outros[0].toca("baixa")
    b.toca("come")
    fica(COME.get(esp, "pastar"), max(2.0, b.ate() * 2), lambda: [o.toca("come") for o in c.outros if o.acao == "baixa" and o.t >= o.ate()])
    if "levanta" in ac:
        uma(COME.get(esp, "pastar"), "levanta")
    b.toca("idle")
    fica("parado", 0.4)
    # andar, em dupla
    x = min(300, 120 + v["walk"] * 3.4)
    marca(x, outros=[(x + vao * 1.2, 84)], humano=False)
    todos("walk", "left")
    c.vet = (-1, 0)
    fica("andar", 3.2)
    # correr: ida e volta, com freada
    marca(50, "right", 22, outros=[(50 + vao * 1.05, 90)])
    if "vigia" in ac:
        b.toca("vigia")
        c.outros[0].toca("come")
        fica("vigia", b.ate() * (1.5 if esp == "veado" else 1.2))
    for dire, s in (("right", 1), ("left", -1)):
        if esp == "coelho" and s > 0:
            c.outros = []
            for k in range(7):                                               # dispara em zigue-zague: cada lance troca de rumo de estalo
                sobe = k % 2 == 0
                b.toca("run", "up_right" if sobe else "down_right")
                c.vet = (0.74, -0.45 if sobe else 0.45)
                fica("disparada em zigue-zague", 0.28 if k else 0.18)
            c.y = 78
        else:
            todos("run", dire)
            c.vet = (s, 0)
            fica("correr", 215 / v["run"] if s > 0 else (c.x - (62 + vao * 0.4)) / v["run"])
        todos("freia", dire)
        vf = v["run"]
        for _ in range(round(b.ate() / DT)):
            vf *= 0.60
            c.vet = (0, 0)
            c.x += s * vf * DT if vf > 8 else 0
            for o in c.outros:
                o.x += s * vf * DT if vf > 8 else 0
            fica("freada", DT)
        todos("idle", dire)
        fica("freada", 0.35)
    if esp == "pato":
        c.agua = True
        marca(200, outros=[(224, 86)], humano=False)
        todos("boia")
        fica("boiar", 1.2)
        todos("nada", "left")
        c.vet = (-1, 0)
        fica("nadar", 2.4)
        marca(290, outros=[(314, 88)], humano=False)
        todos("nada_corre", "left")
        c.vet = (-1, 0)
        fica("fugir na água", 2.0)
        c.agua = False
    if "attack" in ac:
        marca(70 + ALVO, hx=70)
        fica("cabeçada, só encurralada", 0.4)
        b.toca("attack")
        feito = []

        def ve():
            if not feito and b.q >= ac["attack"]["hit"]:
                feito.append(1)
                c.acerta(110)
        fica("cabeçada, só encurralada", b.ate(), ve)
        b.toca("idle")
        fica("cabeçada, só encurralada", 0.6)
    marca(112, hx=84 if vao < 40 else 72)
    for _ in range(2):
        G.solta(c, "acerto", c.x - 4, c.y - (7 if vao < 40 else 13), (1, 0), 1)
        b.toca("hurt")

        def coice():
            c.x += 20 * DT
        fica("apanhar", b.ate(), coice)
        b.toca("idle")
        fica("apanhar", 0.3)
    G.solta(c, "acerto_forte", c.x - 4, c.y - (7 if vao < 40 else 13), (1, 0), 1)
    uma("morte", "death")
    fica("morte", 1.2)
    return c.quadros


def faz(tarefa):
    esp, res, res2, pasta = tarefa
    if res2:
        N.grava(f"{esp}:{list(N.ANIMAIS[esp]['subs'])[1]}", res2, os.path.join(pasta, "folhas"))
    N.grava(esp, res, os.path.join(pasta, "folhas"))
    G.quadros_png(esp, res, os.path.join(pasta, esp + "_quadros.png"))
    qs = roteiro(esp, res, res2)
    am = Image.new("RGB", (qs[0].width, qs[0].height * 24))
    for i in range(24):
        am.paste(qs[len(qs) * i // 24], (0, i * qs[0].height))
    pal = am.quantize(248, method=0, dither=0)
    cores = pal.getpalette()[:744] + [222, 178, 144, 58, 92, 92, 88, 66, 60, 60, 80, 90, 190, 62, 56, 240, 240, 230, 255, 0, 255, 255, 0, 255]
    pal = Image.new("P", (1, 1))
    pal.putpalette(cores)
    ks, antes = [], None
    for q in qs:                                                             # só o que mudou entra no quadro: o resto é transparente
        k = np.array(q.quantize(palette=pal, dither=0))
        im = Image.fromarray(k if antes is None else np.where(k == antes, 255, k).astype(np.uint8), "P")
        im.putpalette(cores)
        ks.append(im)
        antes = k
    arq = os.path.join(pasta, esp + ".gif")
    ks[0].save(arq, save_all=True, append_images=ks[1:], duration=int(DT * 1000), loop=0, optimize=False, transparency=255, disposal=1)
    return esp, len(qs), round(os.path.getsize(arq) / 1e6, 1)


# ─── Comparação ──────────────────────────────────────────────────────────────
def pose(tarefa):
    esp, sub, vista, p = tarefa
    if esp.endswith(":comum"):
        b = M.monta(esp[:-6], vista, None, True, tela=(A.W, A.H, A.OX, A.OY), **p)
        return b.fim().copy(), b.sombra()
    return N.quadro((esp, sub, vista, p))


ORDEM = ("coelho", "pato", "galinha", "porco", "ovelha", "cabra", "veado", "vaca")


def comparacao(pasta, pool):
    """Todos no mesmo chão com o humano, o javali e o urso comuns: 2x e, embaixo, 1x."""
    q = lambda e, a, k: A.acoes(e)[a]["quadros"][k][1]
    segunda = {e: list(v["subs"])[1] for e, v in N.ANIMAIS.items() if len(v["subs"]) > 1}
    larg = dict(coelho=36, pato=40, galinha=40, porco=52, ovelha=54, cabra=54, veado=62, vaca=70)
    linhas = [("de lado", 66, [(e, None, "left", q(e, "idle", 0)) for e in ORDEM], 1), ("de frente", 66, [(e, None, "down", q(e, "idle", 0)) for e in ORDEM], 1),
              ("de costas, na diagonal", 66, [(e, None, "up_left", q(e, "idle", 0)) for e in ORDEM], 0), ("a segunda pelagem", 66, [(e, segunda.get(e), "left", q(e, "idle", 0)) if e in segunda else None for e in ORDEM], 0),
              ("comendo", 60, [(e, None, "left", q(e, "come", 6 if e == "galinha" else 0)) for e in ORDEM], 0), ("correndo", 66, [(e, None, "left", q(e, "run", dict(veado=6, cabra=4, coelho=7, galinha=0, pato=1).get(e, 3))) for e in ORDEM], 0),
              ("mortos", 52, [(e, None, "left", q(e, "death", -1)) for e in ORDEM], 0)]
    tar = [t for _, _, l, _ in linhas for t in l if t] + [(b, None, v, {}) for v in ("left", "down") for b in ("javali:comum", "urso:comum")]
    res = iter(pool.map(pose, tar, chunksize=4))
    feitos = [[next(res) if t else None for t in l] for _, _, l, _ in linhas]
    lado = [[next(res), next(res)], [next(res), next(res)]]
    hum = {d: G.humano("idle_" + d) for d in ("left", "down")}
    w, h = 44 + sum(larg.values()) + 60 + 70, sum(l[1] for l in linhas)
    f, y, marcas = P.chao("grass", w, h), 0, []
    for r, ((leg, alt, l, com), fs) in enumerate(zip(linhas, feitos)):
        pe, x = y + alt - 10, 22
        d = "left" if r != 1 else "down"
        G.sombra(f, x, pe, (0, 0, 8, 3.2, 0, 0))
        a, ox, oy = hum[d]
        G.poe(f, a[0], x - ox, pe - oy)
        x += 22
        for e, k in zip(ORDEM, fs):
            if k:
                G.sombra(f, x + larg[e] // 2, pe, k[1])
                G.poe(f, Image.fromarray(k[0]), x + larg[e] // 2 - A.OX, pe - A.OY)
            x += larg[e]
        if com:
            for (im, s), lg in zip(lado[r], (56, 74)):
                G.sombra(f, x + lg // 2, pe, s)
                G.poe(f, Image.fromarray(im), x + lg // 2 - A.OX, pe - A.OY)
                x += lg
        marcas.append((leg, y))
        y += alt
    g = f.resize((w * 2, h * 2), 0)
    d = ImageDraw.Draw(g)
    for leg, y in marcas:
        d.text((8, y * 2 + 4), leg, (250, 244, 226), G.fonte(15), stroke_width=2, stroke_fill=(36, 40, 30))
    x, nomes = 44, dict(N.ANIMAIS)
    cab = Image.new("RGBA", (w * 2, 34), (46, 52, 40, 255))
    dc = ImageDraw.Draw(cab)
    dc.text((44, 9), "Humano", (250, 244, 226), G.fonte(14), anchor="ma")
    for e in ORDEM:
        dc.text(((x + larg[e] / 2) * 2, 9), nomes[e]["nome"], (244, 214, 130), G.fonte(14), anchor="ma")
        x += larg[e]
    for n, lg in (("Javali comum", 56), ("Urso comum", 74)):
        dc.text(((x + lg / 2) * 2, 9), n, (250, 244, 226), G.fonte(14), anchor="ma")
        x += lg
    faixa = f.crop((0, 0, w, sum(l[1] for l in linhas[:2])))
    resto = f.crop((0, sum(l[1] for l in linhas[:4]), w, h))
    alto1 = max(faixa.height, resto.height)
    out = Image.new("RGB", (w * 2, 34 + g.height + 30 + alto1), (46, 52, 40))
    out.paste(cab, (0, 0))
    out.paste(g, (0, 34))
    ImageDraw.Draw(out).text((w, 34 + g.height + 7), "Tamanho real no jogo (1x)", (250, 244, 226), G.fonte(15), anchor="ma")
    out.paste(faixa, (0, 64 + g.height))
    out.paste(resto, (w, 64 + g.height))
    out.save(os.path.join(pasta, "animais_comparacao.png"), optimize=True)
    return out.size


if __name__ == "__main__":
    pasta, ids = sys.argv[1], sys.argv[2:] or [*N.ANIMAIS, "comparacao"]
    os.makedirs(pasta, exist_ok=True)
    with Pool(6) as pool:
        if "comparacao" in ids:
            print(comparacao(pasta, pool), flush=True)
        ids = [i for i in ids if i != "comparacao"]
        tar = []
        for i in ids:
            subs = list(N.ANIMAIS[i]["subs"])
            tar.append((i, N.rende(pool, i), N.rende(pool, f"{i}:{subs[1]}") if len(subs) > 1 else None, pasta))
        for r in pool.imap_unordered(faz, tar):
            print(*r, flush=True)
