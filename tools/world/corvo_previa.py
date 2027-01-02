#!/usr/bin/env python3
"""Prévia do corvo: GIF 5x com as quatro cenas em Ravendell e a folha de quadros numerados.
Uso: cd tools/world && ../../.venv/bin/python -B corvo_previa.py <pasta>"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

import corvo as C

ler = lambda *c: Image.open(os.path.join(C.RAIZ, "images", *c)).convert("RGBA")
dado = lambda *c: json.load(open(os.path.join(C.RAIZ, "images", *c)))
FOLHA, J = ler("world", "comecos", "corvo.png"), dado("world", "comecos", "corvo.json")
RUA, RJ = ler("pack", "rua_ravendell.png"), {v["id"]: v for v in dado("pack", "rua_ravendell.json")["variants"]}
GENTE, GJ = ler("sprites", "cinzento.png"), dado("sprites", "cinzento.json")
W, H, Z = 84, 92, 5
SOMBRA = (44, 33, 51, 110)
NOITE = (0.46, 0.50, 0.68)
LETRA = lambda n: ImageFont.load_default(n)
# pés do corvo em relação à base do cinzento: (dx, dy, espelha)
OMBRO = {"right": (-6, -16, False), "left": (6, -16, True), "down": (7, -16, False)}


def cola(t, im, x, y):
    c = Image.new("RGBA", t.size)
    c.paste(im, (int(x), int(y)))
    t.alpha_composite(c)


def sombra(t, x, y, r):
    s = Image.new("RGBA", t.size)
    ImageDraw.Draw(s).ellipse((x - r, y - r // 3, x + r, y + r // 3), fill=SOMBRA)
    t.alpha_composite(s)


def quadro(nome, ms):
    a = J["anims"][nome]
    ms = ms % sum(a["ms"]) if a["loop"] else min(ms, sum(a["ms"]) - 1)
    for i, d in enumerate(a["ms"]):
        if ms < d:
            return i
        ms -= d


def corvo(t, nome, ms, x, y, espelha=False, i=None):
    (w, h), (ax, ay) = J["cell"], J["anchor"]
    i, l = quadro(nome, ms) if i is None else i, J["anims"][nome]["row"]
    im = FOLHA.crop((i * w, l * h, i * w + w, l * h + h))
    if espelha:
        im, ax = im.transpose(Image.FLIP_LEFT_RIGHT), w - 1 - ax
    cola(t, im, x - ax, y - ay)


def peca(t, nome, x, y, corta=0):
    (a, b, w, h), base = RJ[nome]["rect"], RJ[nome]["base"]
    cola(t, RUA.crop((a, b + corta, a + w, b + h)), x - base[0], y - base[1] + corta)


def gente(t, lado, ms, x, y):
    a, (w, h), b = GJ["anims"]["idle_" + lado], GJ["cell"], GJ["anchor"]
    i = int(ms // (1000 / a["fps"])) % a["frames"]
    sombra(t, x, y, 9)
    q = GENTE.crop((i * w, a["row"] * h, i * w + w, a["row"] * h + h))
    cola(t, q, x - b[0], y - b[1])
    return q.getbbox()[1] - GENTE.crop((0, a["row"] * h, w, a["row"] * h + h)).getbbox()[1]


def no_ombro(t, lado, ms, x, y, nome="parado"):
    dx, dy, e = OMBRO[lado]
    if lado == "down":                  # de frente ele fica atrás do capuz, senão tapa o olho
        sobe = gente(t.copy(), lado, ms, x, y)
        corvo(t, nome, ms, x + dx, y + dy + sobe, e)
        gente(t, lado, ms, x, y)
    else:
        corvo(t, nome, ms, x + dx, y + dy + gente(t, lado, ms, x, y), e)


def chao():
    return ler("pack", "piso_ravendell.png").crop((20, 60, 20 + W, 60 + H))


def cena(n, ms):
    t = Image.new("RGBA", (W, H), (58, 60, 67, 255))
    t.alpha_composite(chao())
    if n == 0:
        peca(t, "poste_corvo", 20, 78, 10)
        corvo(t, "parado", ms, 21, 38)
        gente(t, "down", ms, 45, 80)
        peca(t, "lapide", 68, 82)
        corvo(t, "parado_geada", ms + 2400, 66, 55)
    elif n == 1:
        sombra(t, 17, 79, 6)
        corvo(t, "fala", ms, 17, 80)
        gente(t, "right", ms, 42, 80)
        sombra(t, 65, 79, 6)
        corvo(t, "fala_geada", ms + 300, 65, 80, True)
    elif n == 2:
        gente(t, "right", ms, 20, 80)
        d = sum(J["anims"]["decola"]["ms"])
        if ms < 900 + d:
            k = max(0, ms - 900)
            v = max(0, k - 220) / 1000
            sombra(t, 42 + 40 * v, 79, 6)
            corvo(t, "parado" if ms < 900 else "decola", ms if ms < 900 else k, 42 + 40 * v, 80 - 30 * v)
        for ini, x0, y0, sub in ((900 + d, 50, 74, 24), (2600, -14, 44, 2), (4000, -14, 30, 0)):
            v = (ms - ini) / 1000
            if 0 <= v < 1.35 and ms >= ini:
                x = x0 + 50 * v + 22 * v * v
                sombra(t, x, 79, 5)
                corvo(t, "voa", ms - ini, x, y0 - sub * v)
    else:
        no_ombro(t, "right", ms, 22, 80)
        no_ombro(t, "left", ms + 2400, 62, 80, "parado_geada")
    return t


def noite(im):
    r, g, b, a = im.split()
    return Image.merge("RGBA", [c.point(lambda v, k=k: int(v * k)) for c, k in zip((r, g, b), NOITE)] + [a])


def gif(pasta):
    fs, n, passo = [], 125, 40          # 5 s
    for k in range(n):
        t = Image.new("RGBA", (W * 4 + 6, H), (24, 22, 28, 255))
        for i in range(4):
            t.paste(cena(i, k * passo), (i * (W + 2), 0))
        fs.append(t.resize((t.width * Z, t.height * Z), 0).convert("RGB"))
    pal = Image.new("RGB", (fs[0].width, fs[0].height * 3))
    for i, k in enumerate((0, 30, 70)):
        pal.paste(fs[k], (0, i * fs[0].height))
    pal = pal.quantize(255, dither=0)
    fs = [f.quantize(palette=pal, dither=0) for f in fs]
    fs[0].save(os.path.join(pasta, "corvo.gif"), save_all=True, append_images=fs[1:], duration=passo, loop=0, disposal=1)


def folha(pasta):
    z, cw, ch = 4, 27, 34
    ordem = [("parado", "1 pousado"), ("parado_geada", "1 com geada"), ("fala", "2 falando"), ("fala_geada", "2 com geada"), ("decola", "3 levanta voo"), ("voa", "3 voa (ciclo)")]
    lw = 14 * cw * z + 20
    T = Image.new("RGBA", (lw, 6 * (ch * z + 20) + 20 + H * 4 + 30 + H * 2 + 10), (34, 32, 40, 255))
    d = ImageDraw.Draw(T)
    for j, (nome, rot) in enumerate(ordem):
        y = j * (ch * z + 20)
        a = J["anims"][nome]
        for i in range(a["frames"]):
            q = Image.new("RGBA", (cw - 1, ch), (100, 102, 106, 255))
            corvo(q, nome, 0, 12, 26 if nome in ("voa", "decola") else 24, i=i)
            T.paste(q.resize((q.width * z, q.height * z), 0), (10 + i * cw * z, y + 18))
            d.text((13 + i * cw * z, y + 19), str(i), fill=(230, 226, 214), font=LETRA(12))
            d.text((58 + i * cw * z, y + 18 + ch * z - 15), "%d ms" % a["ms"][i], fill=(230, 226, 214), font=LETRA(11))
        d.text((10, y + 2), rot, fill=(230, 226, 214), font=LETRA(13))
    y = 6 * (ch * z + 20)
    d.text((10, y + 2), "nas cenas, 4x", fill=(230, 226, 214), font=LETRA(13))
    c = Image.new("RGBA", (W * 4, H))
    for i, ms in enumerate((0, 260, 3000, 0)):
        c.paste(cena(i, ms), (i * W, 0))
    T.paste(c.resize((c.width * 4, c.height * 4), 0), (10, y + 20))
    f = Image.new("RGBA", (40, H), (58, 60, 67, 255))
    f.alpha_composite(chao().crop((0, 0, 40, H)))
    no_ombro(f, "down", 0, 18, 80)
    T.paste(f.resize((160, H * 4), 0), (W * 16 + 16, y + 20))
    y += 20 + H * 4 + 8
    d.text((10, y), "tamanho do jogo: dia e noite", fill=(230, 226, 214), font=LETRA(13))
    T.paste(c, (10, y + 20))
    T.paste(noite(c), (20 + c.width, y + 20))
    T.paste(noite(c).resize((c.width * 2, c.height * 2), 0), (30 + 2 * c.width, y + 20))
    T.convert("RGB").save(os.path.join(pasta, "corvo.png"))


if __name__ == "__main__":
    folha(sys.argv[1])
    gif(sys.argv[1])
