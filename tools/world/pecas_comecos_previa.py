#!/usr/bin/env python3
"""Prancha das peças dos começos: cada uma no chão do bioma dela (grama/rocha/mangue/prado do jogo + piso da cidade), ao lado de gente.
Uso: cd tools/world && ../../.venv/bin/python pecas_comecos.py <prancha.png>
Guilda e encosta: ../../.venv/bin/python -B -c "import pecas_comecos_previa as P; P.guilda('<prancha.png>')" """
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import pack_ruas as R
import pack_vila as V
import pecas_comecos as C

W, H, Z, G = 128, 92, 4, 1.6
ler = lambda *c: Image.open(os.path.join(R.ROOT, "images", *c)).convert("RGBA")


def chao(bioma, piso=None, cel=0, canto=(0, 0), ate=None):
    """ate = altura em que o piso acaba e o chão do bioma continua"""
    t = Image.fromarray(R.chao_bioma(bioma)).convert("RGBA").crop((*canto, canto[0] + W, canto[1] + H))
    if piso:
        p = ler("pack", "piso_%s.png" % piso).crop((cel * 256 + 20, 30, cel * 256 + 20 + W, 30 + H))
        if ate:
            p.paste((0, 0, 0, 0), (0, ate, W, H))
        t.alpha_composite(p)
    return t


def cola(t, im, x, y):
    c = Image.new("RGBA", t.size)
    c.paste(im, (x, y))
    t.alpha_composite(c)


def peca(t, nome, x, y):
    b = json.load(open(os.path.join(C.SAIDA, "pecas.json")))[nome]["base"]
    cola(t, Image.open(os.path.join(C.SAIDA, nome + ".png")), x - b[0], y - b[1])


def gente(t, nome, x, y):
    s = Image.new("RGBA", t.size)
    ImageDraw.Draw(s).ellipse((x - 9, y - 3, x + 9, y + 3), fill=V.SOMBRA)
    t.alpha_composite(s)
    s, anim = nome.split(":")
    im, j = ler("sprites", s + ".png"), json.load(open(os.path.join(R.ROOT, "images/sprites", s + ".json")))
    (w, h), a, b = j["cell"], j["anims"][anim], j["anchor"]
    c, l = divmod(a["cells"][0], j["cols"])[::-1] if "cells" in a else (0, a["row"])
    cola(t, im.crop((c * w, l * h, c * w + w, l * h + h)), x - b[0], y - b[1])
    if s == "dude":
        cab, jc = ler("sprites/equip", "hair_dude.png"), json.load(open(os.path.join(R.ROOT, "images/sprites/equip/hair_dude.json")))
        (w, h), a, b = jc["cell"], jc["anims"][anim], jc["anchor"]
        c, l = divmod(a["cells"][0], jc["cols"])[::-1] if "cells" in a else (0, a["row"])
        cola(t, cab.crop((c * w, l * h, c * w + w, l * h + h)), x - b[0], y - b[1])


def casa_mare(t, x, y):
    j = json.load(open(os.path.join(R.PACK, "houses_mare.json")))
    v = next(q for q in j["variants"] if q["id"] == "cottage_junco")
    a, b, w, h = v["rect"]
    cola(t, ler("pack", "houses_mare.png").crop((a, b, a + w, b + h)), x - v["base"][0], y - v["base"][1])


def main(saida):
    CENAS = [("Cesto de peixes (Brasa)", chao("grass", "brasa", 0), [("dude:idle_down", 36, 64), ("cesto_peixes", 80, 66)]),
             ("Bigorna antiga da praça (Nerath)", chao("rock", "nerath", 4), [("bigorna_antiga", 52, 80), ("anao:idle_down", 112, 80)]),
             ("Barco inacabado, seco (Maré)", chao("swamp", canto=(200, 60)), [("barco_seco", 48, 66), ("ribeirino:idle_down", 110, 66)]),
             ("Barco inacabado, molhado (Maré)", chao("swamp", canto=(200, 60)), [("barco_molhado", 48, 66), ("ribeirino:idle_down", 110, 66)]),
             ("Remo encostado na parede (Maré)", chao("swamp", canto=(60, 200)), ["casa", ("remo_encostado", 84, 62), ("ribeirino:idle_down", 112, 76)]),
             ("Remos no chão (Maré)", chao("swamp", canto=(60, 300)), [("ribeirino:idle_down", 26, 62), ("remos_chao", 78, 60)]),
             ("Muda reta e muda torta (Brisa)", chao("meadow", canto=(100, 100)), [("muda_reta", 28, 64), ("verdanos:idle_down", 62, 66), ("muda_torta", 92, 64)]),
             ("Laço de caçador armado (Brisa)", chao("meadow", canto=(300, 200)), [("verdanos:idle_down", 30, 64), ("laco", 76, 64)])]
    gw, gh, f = round(W * G), round(H * G), ImageFont.truetype("DejaVuSans.ttf", 17)
    cw, ch = W * Z + 8, H * Z + gh + 16
    T = Image.new("RGB", (cw * 4 + 8, ch * 2 + 8), (28, 25, 32))
    d = ImageDraw.Draw(T)
    for k, (nome, t, coisas) in enumerate(CENAS):
        x, y = 8 + k % 4 * cw, 8 + k // 4 * ch
        for c in coisas:
            if c == "casa":
                casa_mare(t, 50, 60)
            else:
                (gente if ":" in c[0] else peca)(t, *c)
        t = t.convert("RGB")
        T.paste(t.resize((W * Z, H * Z), Image.NEAREST), (x, y))
        T.paste(t.resize((gw, gh), Image.NEAREST), (x, y + H * Z + 4))
        d.text((x + gw + 10, y + H * Z + 14), nome, font=f, fill=(232, 220, 186))
        d.text((x + gw + 10, y + H * Z + 42), "à esquerda, no tamanho do jogo", font=ImageFont.truetype("DejaVuSans.ttf", 13), fill=(160, 150, 140))
    os.makedirs(os.path.dirname(saida), exist_ok=True)
    T.save(saida)


def casa_tharion(t, id, x, y):
    """casa de Tharion com a base em x, y; devolve onde o jogo pendura a placa nela"""
    v = next(q for q in json.load(open(os.path.join(R.PACK, "houses_tharion.json")))["variants"] if q["id"] == id)
    a, b, w, h = v["rect"]
    im = ler("pack", "houses_tharion.png").crop((a, b, a + w, b + h))
    c = Image.new("RGBA", t.size)
    c.paste(im, (x - v["base"][0], y - v["base"][1]))
    t.alpha_composite(c)
    return x + v["placa"][0], y + v["placa"][1]


def lajota():
    """a rua de Tharion: a lajota do EPIC"""
    a = np.array(ler("pack", "epic_terrain.png"))[384:448, 736:800]
    return Image.fromarray(np.tile(a, (2, 2, 1))[:H])


def beira(t, y0=66):
    """água do jogo no pé da cena, com a faixa molhada"""
    a = np.array(t)
    yy, xx = np.mgrid[0:t.height, 0:t.width]
    d = yy - y0 - 4 * np.sin(xx / 17.) - 2 * np.sin(xx / 7. + 1)
    f = np.array(ler("TilesetGrass", "water_fm.png"))
    f = np.tile(f, (1 + t.height // f.shape[0], 1 + t.width // f.shape[1], 1))[:t.height, :t.width]
    m = (d > -5) & (d <= 0)
    a[m, :3] = a[m, :3] * .55 + np.array((126, 104, 78)) * .45
    a[(d > 0) & (f[..., 3] > 0), :3] = f[(d > 0) & (f[..., 3] > 0), :3]
    a[(d > 0) & (d <= 1.5), :3] = (150, 190, 190)
    return Image.fromarray(a)


def rastro():
    """o pé do morro como já está no jogo (chão, pedras, bueiro, marca de roda); a água e o fio escuro são do shader: aqui, imitados"""
    import mina_lago as L
    pasta = os.path.join(R.ROOT, "images/world/mina_lago")
    t = Image.fromarray(np.tile(R.chao_bioma("grass"), (2, 2, 1))).convert("RGBA").crop((0, 0, *L.TELA))
    a, o = np.array(t), np.array(L.ORIGEM)
    p = L.curva_corrego() - o
    yy, xx = np.mgrid[0:t.height, 0:t.width]
    dd = np.sqrt(((xx[..., None] - p[:140, 0]) ** 2 + (yy[..., None] - p[:140, 1]) ** 2).min(-1)) + 1.5 * np.sin(xx / 6.)
    a[dd < 11, :3], a[dd < 9, :3], a[dd < 4, :3] = (122, 112, 82), V.AGUA[1], (72, 92, 104)
    t = Image.fromarray(a)
    t.alpha_composite(Image.open(os.path.join(pasta, "mina_chao.png")).convert("RGBA"))
    for q in json.load(open(os.path.join(pasta, "pecas_selada.json"))):
        t.alpha_composite(Image.open(os.path.join(pasta, "pecas_selada", q["file"])).convert("RGBA"), (q["x"], q["y"]))
    return t.crop((236, 276, 236 + W, 276 + H))


def guilda(saida):
    """prancha das peças da guilda de Tharion e da encosta de Brisa"""
    GW, GH = 2 * W + 2, 2 * H + 40
    def cena(l, a, fundo):
        return fundo.crop((0, 0, l, a))
    prado = Image.fromarray(R.chao_bioma("meadow")).convert("RGBA").crop((60, 40, 60 + GW, 40 + GH))
    for n, x, y in (("encosta_queimada", 128, 112), ("tronco_queimado", 92, 96), ("toco_queimado", 178, 116), ("tora_queimada", 116, 142)):
        peca(prado, n, x, y)
    gente(prado, "verdanos:idle_down", 216, 156)
    rua = lajota
    p, q, r = rua(), rua(), beira(chao("grass", canto=(40, 60)))
    em = casa_tharion(p, "th_124_1_e_puxado_ardosia", 64, 70)
    peca(p, "placa_guilda", *em), gente(p, "dude:idle_down", 96, 82)
    casa_tharion(q, "th_124_1_e_puxado_ardosia", 50, 70)
    peca(q, "quadro_nomes", 78, 58), gente(q, "dude:idle_down", 116, 82)
    peca(r, "rede_rasgada", 76, 50), gente(r, "dude:idle_down", 20, 52)
    s = rastro()
    peca(s, "fiapo_saco", 44, 64), gente(s, "dude:idle_down", 96, 78)
    CENAS = [("Rede rasgada com a plaquinha", r), ("Placa da guilda (Tharion)", p), ("Quadro de nomes (Tharion)", q), ("Fiapo de saco no galho", s)]
    f, g = (ImageFont.truetype("DejaVuSans.ttf", k) for k in (17, 13))
    gw, gh = round(W * G), round(H * G)
    cw, ch = W * Z + 8, H * Z + gh + 16
    T = Image.new("RGB", (cw * 4 + 8, ch * 2 + 8), (28, 25, 32))
    d = ImageDraw.Draw(T)
    nota = {"Fiapo de saco no galho": "\nágua, boca e marca de roda:\njá existem na mina do lago"}
    def poe(nome, t, x, y):
        t = t.convert("RGB")
        w, h = round(t.width * G), round(t.height * G)
        T.paste(t.resize((t.width * Z, t.height * Z), Image.NEAREST), (x, y))
        T.paste(t.resize((w, h), Image.NEAREST), (x, y + t.height * Z + 4))
        d.text((x + w + 10, y + t.height * Z + 14), nome, font=f, fill=(232, 220, 186))
        d.text((x + w + 10, y + t.height * Z + 42), "à esquerda, no tamanho do jogo" + nota.get(nome, ""), font=g, fill=(160, 150, 140))
    poe("Encosta queimada, com os três tocos (Brisa)", prado.crop((0, 20, GW, 20 + (2 * ch - 16) * 10 // 56)), 8, 8)
    for k, (nome, t) in enumerate(CENAS):
        poe(nome, t, 8 + (2 + k % 2) * cw, 8 + k // 2 * ch)
    os.makedirs(os.path.dirname(saida), exist_ok=True)
    T.save(saida)
