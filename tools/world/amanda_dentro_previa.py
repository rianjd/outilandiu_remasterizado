"""Prova dos interiores da missão da Amanda (chamada por amanda_dentro.py <prova.png>): as salas montadas com gente do jogo e a Margot, 2x;
as peças soltas, 3x; os três estados do teto, 2x."""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import pack_ruas as R

SPR = os.path.join(R.ROOT, "images/sprites")


def quadro(nome, acao, k=0):
    j = json.load(open(os.path.join(SPR, nome + ".json")))
    im, (w, h), a = Image.open(os.path.join(SPR, nome + ".png")).convert("RGBA"), j["cell"], j["anims"][acao]
    c = a["cells"][k] if "cells" in a else a["row"] * (im.width // w) + k
    n = j.get("cols") or im.width // w
    return im.crop((c % n * w, c // n * h, c % n * w + w, c // n * h + h)), j["anchor"], a


def sombra(t, x, y, a, b, al=80):
    s = Image.new("RGBA", t.size)
    ImageDraw.Draw(s).ellipse((x - a, y - b, x + a, y + b), fill=(20, 22, 38, al))
    t.alpha_composite(s)


def monta(D, s, gente=(), margot=None, estado=None, troca=None):
    """a sala com as peças na ordem do pé; margot = "triste", "sopra" ou nada"""
    t = Image.fromarray(np.clip(s.img, 0, 255).astype(np.uint8)).convert("RGBA")
    itens = []
    for p in s.pecas:
        id = (troca or {}).get(p["id"], p["id"])
        im, _n, v = D.FOLHA[id]
        itens.append((-1e5 + len(itens) if p["chao"] else p["y"], "p", Image.fromarray(im), p["x"] - v["base"][0], p["y"] - v["base"][1]))
    if estado:
        q, l = s.teto[["inteiro", "rachado", "aberto"].index(estado)]
        t.alpha_composite(Image.fromarray(q), (D.PORAO[0] - 280, 0))
        itens.append((-1, "l", Image.fromarray(l), D.PORAO[0] - 280, 0))             # a luz fica no chão e na parede, atrás de quem está na sala
        for id, x, y in {"inteiro": [], "rachado": [("gelo_caido", 960, 560)], "aberto": [("neve_chao", *D.MARGOT), ("gelo_caido_muito", 884, 548)]}[estado]:
            im, _n, v = D.FOLHA[id]
            itens.append((-5e4 + len(itens), "p", Image.fromarray(im), x - v["base"][0], y - v["base"][1]))
    for esp, acao, x, y in gente:
        im, a, _q = quadro(esp, acao)
        itens.append((y, "g", im, x - a[0], y - a[1]))
    if margot:
        mx, my = D.MARGOT
        im, a, q = quadro("margot_" + margot, margot, 0 if margot == "triste" else 30)
        if margot == "sopra":
            sys.path.insert(0, os.path.join(R.ROOT, "tools/sprites"))
            import margot_fogo as F
            ra = F.Rajada(F.MARGOT, (0, -1))
            for _ in range(66):
                ra.passa(.02)
            bx, by = q["boca"][30]
            itens.append((my, "f", ra.desenha(200, 330, 100, 320), int(mx + bx - 100), int(my + by - 320)))
        itens.append((my + .1, "m", im, mx - a[0], my - a[1]))
        if margot == "triste":
            c, ac, _q = quadro("margot_corrente", "triste")
            itens.append((my + .2, "c", c, mx - ac[0], my - ac[1]))
    for o, tipo, im, x, y in sorted(itens, key=lambda i: i[0]):
        if tipo == "g":
            sombra(t, x + 38, int(o), 8, 3)
        if tipo == "m":
            sombra(t, D.MARGOT[0] + (0 if margot == "triste" else 20), D.MARGOT[1] + (38 if margot == "triste" else 0), 92, 13)
        c = Image.new("RGBA", t.size)
        c.paste(im, (x, y))
        t.alpha_composite(c)
    if estado == "aberto":
        t.alpha_composite(Image.fromarray(D.neve_cai()[:, :300]), (D.TETO[0] - 150, D.TETO[1] - 10))
    if s.nome.endswith("morna"):
        t.alpha_composite(Image.fromarray(D.ar_quente()[:, 84:112]), (s.ar[0] - 14, s.ar[1] - 34))
    return t


def prova(D, morna, baixo, saida):
    G, F = "glaciani", "glaciani_f"
    a = monta(D, morna, [(F, "idle_right", 318, 224), (G, "idle_left", 412, 212), (F, "idle_down", 640, 176), (G, "idle_down", 288, 122), ("dude", "idle_up", 104, 290), (F, "idle_left", 600, 240)])
    b = monta(D, baixo, [(G, "idle_right", 104, 250), (G, "idle_down", 396, 420), (F, "idle_left", 1050, 500), ("dude", "idle_right", 690, 440), (G, "idle_up", 884, 606)], "triste", "inteiro")
    caixa = (600, 40, 1160, 690)
    solta = {"argola_norte": "argola_norte_partida", "argola_leste": "argola_leste_partida"}
    c = [monta(D, baixo, [(G, "idle_up", 884, 606)], "triste", "inteiro"), monta(D, baixo, [(F, "idle_right", 700, 470), ("dude", "idle_up", 830, 590)], "sopra", "rachado", troca=solta), monta(D, baixo, [(F, "idle_up", 1000, 500), ("dude", "idle_up", 790, 560)], None, "aberto", troca=solta)]
    soltas = ["treno_carga", "treno_geada", "flor_gelo", "ovo_morno", "barris_peixe", "argola_norte", "argola_leste", "argola_leste_partida", "alcapao_fechado", "alcapao_aberto", "banco_vigia", "panela_nicho", "fogo_apagado",
              "esteira_b", "esteira_f", "esteira_rolos", "botinhas", "tigelas", "desenho_bicho", "lenha_fria"]
    larg = 3 * 560 * 2 + 40
    o = Image.new("RGB", (larg, 20 + 704 + 40 + 1472 + 40 + 1300 + 40), (30, 30, 38))
    fonte = ImageFont.truetype("DejaVuSans.ttf", 26)
    d = ImageDraw.Draw(o)
    diz = lambda x, y, tx: d.text((x, y), tx, fill=(240, 238, 230), font=fonte)
    dobra = lambda im, k=2: im.convert("RGB").resize((im.width * k, im.height * k), 0)
    diz(16, 4, "Casa Morna"); o.paste(dobra(a), (10, 40))
    diz(16, 750, "Corredor de gelo e porão"); o.paste(dobra(b), (10, 786))
    x, y, alto = 1580, 40, 0
    diz(x, 4, "Peças soltas (3x)")
    for id in soltas:
        im = Image.fromarray(D.FOLHA[id][0])
        if y > 700 and x < 2500:
            x = 2500
        im = im.resize((im.width * 3, im.height * 3), 0)
        if x + im.width > larg - 10:
            x, y, alto = 1580 if y + alto < 760 else 2470, y + alto + 14, 0
            if y >= 700:
                x = 2470
        fundo = Image.new("RGBA", (im.width + 12, im.height + 12), (104, 112, 124, 255) if not id.startswith(("est", "fogo", "bot", "tig", "des", "alc", "len")) else (142, 108, 80, 255))
        fundo.alpha_composite(im, (6, 6))
        o.paste(fundo.convert("RGB"), (x, y))
        x, alto = x + fundo.width + 10, max(alto, fundo.height)
    im = Image.open(os.path.join(R.ROOT, "images/items/icons/ovo_morno.png")).resize((128, 128), 0)
    o.paste(im, (x, y), im); diz(x, y + 130, "ícone")
    y = 786 + 1472 + 10
    for i, (im, tx) in enumerate(zip(c, ("Teto inteiro", "Teto rachado, ela soprando", "Teto aberto, depois da fuga"))):
        diz(16 + i * 1130, y, tx)
        o.paste(dobra(im.crop(caixa)), (10 + i * 1130, y + 36))
    o.save(saida)
    print(saida, o.size)
