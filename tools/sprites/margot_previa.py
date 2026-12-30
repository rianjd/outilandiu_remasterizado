#!/usr/bin/env python3
"""Prancha, folha de quadros e GIF da Margot, lidos das folhas prontas (o que aparece aqui é o que o jogo vai ler).
Uso, em tools/sprites: ../../.venv/bin/python -B margot_previa.py <pasta das folhas> <pasta da prévia>"""
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "world"))
import pack_ruas as R
import pecas_amanda_previa as P

CAMPO = P.pack("campo_amanda")
CHAO = Image.open(os.path.join(R.ROOT, "images/TilesetGrass/biomes_world.png")).convert("RGBA").crop((0, 0, 512, 512))


class Folha:
    def __init__(self, pasta, nome):
        self.j = json.load(open(os.path.join(pasta, nome + ".json")))
        self.im = Image.open(os.path.join(pasta, nome + ".png")).convert("RGBA")

    def quadro(self, a, k):
        (w, h), r = self.j["cell"], self.j["anims"][a]["row"]
        return self.im.crop((k * w, r * h, k * w + w, r * h + h))

    def poe(self, t, a, k, x, y, alfa=1.0):
        q = self.quadro(a, k)
        if alfa < 1:
            q.putalpha(q.split()[3].point(lambda v: int(v * alfa)))
        x, y = int(x - self.j["anchor"][0]), int(y - self.j["anchor"][1])
        c = q.crop((max(0, -x), max(0, -y), q.width, q.height))
        if x < t.width and y < t.height and c.width > 0 and c.height > 0:
            t.alpha_composite(c, (max(0, x), max(0, y)))


def fundo(w, h, marca=None, porao=False):
    t = Image.new("RGBA", (w, h), (46, 45, 54, 255))
    if not porao:
        for x in range(0, w, 512):
            for y in range(0, h, 512):
                t.paste(CHAO, (x, y))
    if marca:
        peca(t, "marca_queimada", *marca)
    return t


def peca(t, id, x, y):
    v, a, _ = CAMPO[id]
    r = v["rect"]
    t.alpha_composite(a.crop((r[0], r[1], r[0] + r[2], r[1] + r[3])), (x - v["base"][0], y - v["base"][1]))


def gente(t, x, y, a="idle_left"):
    h, an = P.gente(a)
    t.alpha_composite(h, (x - an[0], y - an[1]))


def main(pasta, saida):
    m, p, v, s, f = (Folha(pasta, n) for n in ("margot", "margot_presa", "margot_voo", "margot_voo_sombra", "margot_fogo"))
    # prancha: uma pose de cada, em 1x
    W, H = 400, 330
    cenas = [(m, "dorme", 0), (m, "olha_baixo", 0), (m, "olha_esq", 0), (m, "olha_dir", 0), (m, "cauda", 4), (p, "triste", 0), (m, "sopro", 3), (m, "sopro", 9)]
    o = Image.new("RGB", (W * 4, H * 2 + 480), (30, 30, 36))
    for i, (fo, a, k) in enumerate(cenas):
        t = fundo(W, H, None if fo is p else (195, 200), fo is p)
        fo.poe(t, a, k, 195, 200)
        if a == "sopro" and k > 4:
            f.poe(t, "sopro", k - 5, 195, 200)
        gente(t, 372, 270)
        o.paste(t.convert("RGB"), (W * (i % 4), H * (i // 4)))
    t = fundo(W * 4, 480)
    peca(t, "galpao_margot", 800, 470)
    for x, y, a, k in ((230, 340, "decola_down", 3), (640, 330, "voa_down", 0), (1010, 330, "voa_left", 3), (1400, 380, "voa_up", 2)):
        s.poe(t, a, k, x, y + (0 if "decola" in a else 50), .3)
        v.poe(t, a, k, x, y)
    gente(t, 440, 420)
    o.paste(t.convert("RGB"), (0, H * 2))
    o.save(os.path.join(saida, "margot.png"))
    # folha numerada, em meia escala, para conferir quadro a quadro
    linhas = [(fo, a) for fo in (m, p, v) for a in fo.j["anims"]]
    w, h = 190, 165
    q = Image.new("RGB", (w * 15, h * len(linhas)), (112, 142, 92))
    for r, (fo, a) in enumerate(linhas):
        for k in range(fo.j["anims"][a]["frames"]):
            i = fo.quadro(a, k)
            e = min(w / i.width, h / i.height)
            i = i.resize((int(i.width * e), int(i.height * e)), Image.BOX)
            q.paste(i, (k * w, r * h), i)
    q.save(os.path.join(saida, "margot_quadros.png"))
    # GIF em cena
    gw, gh, cx, cy, quadros, tempos = 560, 470, 230, 290, [], []

    def passo(fo, a, vezes=1, so=None, porao=False):
        e = fo.j["anims"][a]
        for _ in range(vezes):
            for k in so or range(e["frames"]):
                t = fundo(gw, gh, None if porao else (cx, cy), porao)
                if not porao:
                    peca(t, "galpao_margot", 455, 190)
                fo.poe(t, a, k, cx, cy)
                if a == "sopro" and k >= 5 and k - 5 < f.j["anims"]["sopro"]["frames"]:
                    f.poe(t, "sopro", k - 5, cx, cy)
                gente(t, cx + 195, cy + 95)
                quadros.append(t.convert("RGB"))
                tempos.append(int(1000 / e["fps"] * e["times"][k]))
    passo(m, "dorme", 2)
    passo(m, "cauda")
    passo(m, "ergue")
    passo(m, "olha_baixo")
    passo(m, "vira_esq")
    passo(m, "olha_esq")
    passo(m, "vira_esq", so=[2, 1, 0])
    passo(m, "vira_dir")
    passo(m, "olha_dir")
    passo(m, "vira_dir", so=[2, 1, 0])
    passo(m, "sopro")
    passo(m, "ergue", so=[5, 4, 3, 2, 1, 0])
    passo(p, "triste", 2, porao=True)
    passo(p, "cauda", porao=True)
    alto = v.j["alto"]

    def voa(a, k, x, y, sobe):
        t = fundo(gw, gh, (cx, cy))
        peca(t, "galpao_margot", 455, 190)
        z = alto[a][k] + sobe
        s.poe(t, a, k, x, y, max(.12, .34 - z / 700))
        gente(t, cx + 195, cy + 95)
        v.poe(t, a, k, x, y - z)
        quadros.append(t.convert("RGB"))
        e = v.j["anims"][a]
        tempos.append(int(1000 / e["fps"] * e["times"][k]))
    for k in range(v.j["anims"]["decola_down"]["frames"]):
        voa("decola_down", k, cx, cy, 0)
    for i in range(16):
        voa("voa_down", i % 8, cx, cy + i * i * .5, i * 2)
    for i in range(30):
        voa("voa_left", i % 8, gw + 200 - i * 34, 330, 20)
    pal = quadros[60].quantize(255, dither=0)
    mix = Image.new("RGB", (gw * 3, gh))
    for i, k in enumerate((10, len(quadros) - 80, len(quadros) - 20)):
        mix.paste(quadros[k], (gw * i, 0))
    fg = next(i for i, _ in enumerate(quadros) if i > 90)
    mix.paste(quadros[min(fg + 25, len(quadros) - 1)].crop((0, 0, gw // 2, gh)), (0, 0))
    pal = mix.quantize(255, dither=0)
    g = [x.quantize(palette=pal, dither=0) for x in quadros]
    g[0].save(os.path.join(saida, "margot.gif"), save_all=True, append_images=g[1:], duration=tempos, loop=0, optimize=False)
    print("quadros do gif", len(g), "segundos", sum(tempos) / 1000)


if __name__ == "__main__":
    main(*sys.argv[1:])
