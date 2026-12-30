#!/usr/bin/env python3
"""Prancha da casa da Amanda e linhas de data/world/cenario.json: a mesma lista de lugares serve às duas.
Uso: cd tools/world && ../../.venv/bin/python -B pecas_amanda_previa.py <prancha.png> [referencia.png]   (grava a prancha)
     ../../.venv/bin/python -B pecas_amanda_previa.py cenario                                             (troca as linhas da casa no jogo)
"""
import json
import os
import sys

import numpy as np
from PIL import Image

import pack_ruas as R
import pack_vila as V

CASA = [1430, -4554]                                               # a partir de "brisa": (26590, 20750); campo limpo em continent.json "campos"
# (folha, peça, x, y, sólida) a partir do pé da casa
LUGARES = [
    ("campo_amanda", "pedras_caminho", -24, 18, False),
    ("campo_amanda", "marca_geada", 10, 262, False),
    ("campo_amanda", "sulco_l", 158, 206, False), ("campo_amanda", "sulco_l", 222, 206, False), ("campo_amanda", "sulco_ne", 286, 206, False),
    ("campo_amanda", "sulco_ne", 350, 142, False), ("campo_amanda", "sulco_n", 414, 78, False), ("campo_amanda", "sulco_n", 414, 14, False),
    ("campo_amanda", "escama_chao_a", -96, 196, False), ("campo_amanda", "escama_chao_b", 184, 312, False), ("campo_amanda", "escama_chao_c", 172, 168, False),
    ("casa_amanda", "casa_torta", 0, 0, True),
    ("campo_amanda", "galpao_margot", 262, 14, True),
    ("campo_amanda", "batente_riscos", 172, 16, True),
    ("campo_amanda", "panela_mingau", 146, 52, True),
    ("campo_amanda", "canteiro_ini", -230, 92, True), ("campo_amanda", "canteiro_a", -166, 92, True), ("campo_amanda", "canteiro_fim", -102, 92, True),
    ("campo_amanda", "canteiro_ini", 14, 104, True), ("campo_amanda", "canteiro_b", 78, 104, True), ("campo_amanda", "canteiro_fim", 142, 104, True),
]


def cenario():
    alvo = os.path.join(R.ROOT, "data/world/cenario.json")
    linhas = open(alvo).read().rstrip().split("\n")
    fim = len(linhas) - 2                                          # "  ]" e "}"
    corpo = [l for l in linhas[:fim] if '"casa_amanda"' not in l and '"campo_amanda"' not in l]
    corpo[-1] = corpo[-1].rstrip(",") + ","
    novas = []
    for f, id, x, y, solido in LUGARES:
        p = {"folha": f, "at": "brisa", "off": [CASA[0] + x, CASA[1] + y]}
        if not solido:
            p["chao"] = True
        p["estados"] = [{"peca": id, **({"solido": True} if solido else {})}]
        novas.append("    " + json.dumps(p, ensure_ascii=False))
    open(alvo, "w").write("\n".join(corpo + [",\n".join(novas)] + linhas[fim:]) + "\n")
    print(len(novas), "linhas em", alvo)


def pack(s):
    j = json.load(open(os.path.join(R.PACK, s + ".json")))
    a, n = (Image.open(os.path.join(R.PACK, s + q + ".png")).convert("RGBA") for q in ("", "_night"))
    return {v["id"]: (v, a, n) for v in j["variants"]}


def gente(anim):
    j = json.load(open(os.path.join(R.ROOT, "images/sprites/dude.json")))
    (w, h), k = j["cell"], j["anims"][anim]["row"]
    im = Image.open(os.path.join(R.ROOT, "images/sprites/dude.png")).convert("RGBA").crop((0, k * h, w, k * h + h))
    s = Image.new("RGBA", im.size)
    for i in range(-7, 8):
        for b in range(-2, 3):
            if (i / 7) ** 2 + (b / 2.4) ** 2 <= 1:
                s.putpixel((j["anchor"][0] + i, j["anchor"][1] + b), V.SOMBRA)
    s.alpha_composite(im)
    return s, j["anchor"]


NOITE = (.27, .29, .50)                                            # DayNightCycle às 20h; só para a prancha


def cena(noite, W=800, H=800, em=(290, 410)):
    bioma = Image.open(os.path.join(R.ROOT, "images/TilesetGrass/biomes_world.png")).convert("RGBA").crop((0, 0, 512, 512))
    t = Image.new("RGBA", (W, H))
    for x in range(0, W, 512):
        for y in range(0, H, 512):
            t.paste(bioma, (x, y))
    tudo, luz = {**pack("casa_amanda"), **pack("campo_amanda")}, Image.new("RGBA", (W, H))
    itens = [(-1e6 + i if not s else y, x, y, id) for i, (_f, id, x, y, s) in enumerate(LUGARES)]
    itens += [(y, x, y, a) for x, y, a in ((-56, 36, "idle_down"), (-118, 268, "idle_up_left"), (352, 40, "idle_left"))]
    for _o, x, y, id in sorted(itens):
        X, Y = em[0] + x, em[1] + y
        if id in tudo:
            v, a, n = tudo[id]
            r = v["rect"]
            q = (r[0], r[1], r[0] + r[2], r[1] + r[3])
            o = (X - v["base"][0], Y - v["base"][1])
            t.alpha_composite(a.crop(q), o)
            luz.paste((0, 0, 0, 0), o, a.crop(q).split()[3])       # o que está na frente tapa a janela de trás
            luz.alpha_composite(n.crop(q), o)
        else:
            im, anc = gente(id)
            t.alpha_composite(im, (X - anc[0], Y - anc[1]))
    if noite:
        q = np.array(t).astype(float)
        q[..., :3] *= np.array(NOITE)
        yy, xx = np.mgrid[0:H, 0:W]
        g = np.zeros((H, W))
        for _k, (lx, ly) in tudo["casa_torta"][0]["lights"]:       # clarão do lampião e das janelas
            d = np.hypot(xx - em[0] - lx, (yy - em[1] - ly) * 1.15) / 90
            g = np.maximum(g, np.clip(1 - d, 0, 1) ** 1.5)
        q[..., :3] += g[..., None] * np.array([72, 46, 18]) * (q[..., :3] / 90 + .25).clip(0, 1.2)
        t = Image.fromarray(q.clip(0, 255).astype(np.uint8))
        t.alpha_composite(luz)
    return t


def main(saida, ref=None):
    dia, noite = cena(False), cena(True)
    W, H = dia.size
    lado = 420
    t = Image.new("RGB", (W * 2 + 12 + lado, H), (24, 22, 28))
    t.paste(dia.convert("RGB"), (0, 0))
    t.paste(noite.convert("RGB"), (W + 6, 0))
    if ref:
        r = Image.open(ref).convert("RGB")
        r = r.resize((round(r.width * 388 / r.height), 388), Image.LANCZOS)
        t.paste(r, (W * 2 + 12 + (lado - r.width) // 2, 6))
        t.paste(dia.crop((120, 24, 480, 424)).convert("RGB"), (W * 2 + 12 + 30, 400))
    t.save(saida)


if __name__ == "__main__":
    cenario() if sys.argv[1] == "cenario" else main(*sys.argv[1:])
