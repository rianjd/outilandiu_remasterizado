#!/usr/bin/env python3
"""Pranchas dos monstros para aprovação. Uso: python tools/sprites/monstros_prancha.py <pasta> [rascunho id... | antes <pasta das vistas de antes>]"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import monstros as M

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CHAO = Image.open(os.path.join(ROOT, "images/TilesetGrass/biomes_world.png")).convert("RGBA")
BIOMAS = ["grass", "forest", "meadow", "darkwood", "cursed", "hills", "redland", "desert", "ash", "lava", "rock", "snow", "swamp", "peak"]


def fonte(tam):
    """Arial na casa (Windows); no Linux, a que tiver no lugar dela."""
    for n in ("arialbd.ttf", "LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(n, tam)
        except OSError:
            pass


def chao(bioma, w, h):
    i = BIOMAS.index(bioma)
    c = CHAO.crop((i % 4 * 512, i // 4 * 512, i % 4 * 512 + 512, i // 4 * 512 + 512))
    out = Image.new("RGBA", (w, h))
    for y in range(0, h, 512):
        for x in range(0, w, 512):
            out.paste(c, (x, y))
    return out


def sprite(especie, vista, sub=None, comum=False, **pose):
    """(imagem recortada, pé x, pé y)"""
    b = M.monta(especie, vista, sub, comum, **pose)
    im = Image.fromarray(b.fim())
    cx = im.getbbox()
    return im.crop(cx), b.ox - cx[0], b.oy - cx[1]


def pronto(nome, anim="idle_down"):
    j = json.load(open(os.path.join(ROOT, f"images/sprites/{nome}.json")))
    w, h = j["cell"]
    r = j["anims"][anim]["row"]
    c = Image.open(os.path.join(ROOT, f"images/sprites/{nome}.png")).convert("RGBA").crop((0, r * h, w, r * h + h))
    b = c.getbbox()
    return c.crop(b), j["anchor"][0] - b[0], j["anchor"][1] - b[1]


def cola(fundo, s, x, y, sombra=True, voa=0):
    im, px, py = s
    if sombra:
        a = np.asarray(im)[..., 3] > 125                                  # o halo da luz não faz sombra
        cols = np.nonzero(a[0 if voa else max(0, a.shape[0] - 14):].any(0))[0]
        x0, x1 = x - px + cols[0], x - px + cols[-1]
        rx, ry = (x1 - x0) / 2 + 1, max(3, (x1 - x0) * 0.16)
        d = Image.new("RGBA", fundo.size)
        ImageDraw.Draw(d).ellipse(((x0 + x1) / 2 - rx, y - ry, (x0 + x1) / 2 + rx, y + ry), fill=(40, 30, 50, 70))
        fundo.alpha_composite(d)
    fundo.alpha_composite(im, (x - px, y - py - (FOLGA_VOO if voa else 0)))


def letreiro(im, x, y, texto, tam=26, cor=(250, 244, 226)):
    d, f = ImageDraw.Draw(im), fonte(tam)
    d.text((x + 2, y + 2), texto, (36, 40, 30), f, anchor="ma")
    d.text((x, y), texto, cor, f, anchor="ma")


MAX_PAR = 132
REFS = (("dude", "Humano"), ("ogre", "Ogro"))
FOLGA_VOO = 7                                                             # quem voa sobe isto acima da própria sombra


def par(f, lado, frente, x, y, vao, voa=0):
    """De lado e de frente, com `vao` px livres entre os dois, centrados em x."""
    vao = max(2, min(vao, MAX_PAR - lado[0].width - frente[0].width))
    larg = lado[0].width + vao + frente[0].width
    x0 = x - larg // 2
    for s, e in ((lado, x0), (frente, x0 + lado[0].width + vao)):
        cola(f, s, e + s[1], y, voa=voa)


def prancha(ids, Z=4, W=137, H=94, R=100):
    """Uma linha por trio: humano e ogro à esquerda, três monstros; no pé, a faixa em tamanho real."""
    todos = {i: (sprite(i, "left"), sprite(i, "down")) for i in ids}
    refs = {n: (pronto(n, "idle_left"), pronto(n)) for n, _ in REFS}
    linhas = [ids[k:k + 3] for k in range(0, len(ids), 3)]
    f = chao("grass", R + 3 * W, H * len(linhas))
    f.paste(f.crop((280, 296, 320, 322)), (322, 296))                         # tira a flor do chão que ficava na cabeça do verme
    for j, trio in enumerate(linhas):
        y = H * j + H - 21
        cola(f, refs["dude"][1], 18, y)
        cola(f, refs["ogre"][1], 72, y)
        for k, i in enumerate(trio):
            par(f, *todos[i], R + W * k + W // 2, y, 10, M.ESPECIES[i].get("voa"))
    g = f.resize((f.width * Z, f.height * Z), 0)
    for j, trio in enumerate(linhas):
        y = (H * j + H - 11) * Z
        letreiro(g, 18 * Z, y, "Humano", 20, (222, 214, 190))
        letreiro(g, 72 * Z, y, "Ogro", 20, (222, 214, 190))
        for k, i in enumerate(trio):
            letreiro(g, (R + W * k + W // 2) * Z, y, M.ESPECIES[i]["nome"])
    n, h1 = (len(ids) + 4) // 2, 108                                       # faixa 1x: cada um no chão do seu bioma
    faixa = Image.new("RGBA", (g.width, h1 * 2))
    itens = [(t, "grass", (pronto(n, "idle_left"), pronto(n)), 0) for n, t in REFS + (("wolf", "Lobo"),)]
    itens += [(M.ESPECIES[i]["nome"], M.ESPECIES[i]["bioma"], todos[i], M.ESPECIES[i].get("voa")) for i in ids]
    for k, (nome, bioma, (a, b), voa) in enumerate(itens):
        x0, x1 = g.width * (k % n) // n, g.width * (k % n + 1) // n
        c = chao(bioma, x1 - x0, h1)
        par(c, a, b, (x1 - x0) // 2, h1 - 32, 14, voa)
        letreiro(c, (x1 - x0) // 2, h1 - 18, nome, 13)
        faixa.paste(c, (x0, k // n * h1))
    out = Image.new("RGBA", (g.width, g.height + faixa.height + 34), (46, 52, 40, 255))
    out.paste(g, (0, 0))
    letreiro(out, g.width // 2, g.height + 6, "Tamanho real no jogo (1x), cada um no chão do seu bioma", 20)
    out.paste(faixa, (0, g.height + 34))
    return out


def titulo(larg, texto):
    im = Image.new("RGBA", (larg, 44), (46, 52, 40, 255))
    letreiro(im, larg // 2, 9, texto, 26)
    return im


def fila(ids, larg, H, Z=4, X=40):
    """Os animais comuns ao lado do humano."""
    f = chao("grass", larg // Z, H)
    W, y = (larg // Z - X) // len(ids), H - 21
    cola(f, pronto("dude"), 22, y)
    for k, i in enumerate(ids):
        par(f, sprite(i, "left"), sprite(i, "down"), X + W * k + W // 2, y, 10)
    g = f.resize((f.width * Z, f.height * Z), 0)
    letreiro(g, 22 * Z, (H - 11) * Z, "Humano", 20, (222, 214, 190))
    for k, i in enumerate(ids):
        letreiro(g, (X + W * k + W // 2) * Z, (H - 11) * Z, M.ANIMAIS[i]["nome"])
    return g


def duplas(larg, Z=4, H=88):
    """Quem existe nas duas versões: o comum, o humano e o do Fluxo, dois por fileira."""
    ids, out = list(M.COMUNS), []
    for j in range(0, len(ids), 2):
        f, W, y = chao("grass", larg // Z, H), larg // Z // 2, H - 21
        for k, i in enumerate(ids[j:j + 2]):
            for x, comum in ((58, True), (192, False)):
                par(f, sprite(i, "left", comum=comum), sprite(i, "down", comum=comum), W * k + x, y, 6)
            cola(f, pronto("dude"), W * k + 125, y)
        g = f.resize((f.width * Z, f.height * Z), 0)
        for k, i in enumerate(ids[j:j + 2]):
            letreiro(g, (W * k + 58) * Z, (H - 11) * Z, M.COMUNS[i]["nome"] + " comum")
            letreiro(g, (W * k + 192) * Z, (H - 11) * Z, M.COMUNS[i]["nome"] + " do Fluxo", 26, (240, 212, 140))
        out.append(g)
    return out


def faixa(larg, itens, H=104):
    """1x: cada item = (legenda, bioma, [(par de vistas)...])."""
    f = Image.new("RGBA", (larg, H))
    for k, (nome, bioma, pares) in enumerate(itens):
        x0, x1 = larg * k // len(itens), larg * (k + 1) // len(itens)
        c = chao(bioma, x1 - x0, H)
        for q, (a, b) in enumerate(pares):
            par(c, a, b, (x1 - x0) * (2 * q + 1) // (2 * len(pares)), H - 32, 10)
        letreiro(c, (x1 - x0) // 2, H - 18, nome, 13)
        f.paste(c, (x0, 0))
    return f


def prancha2(ids):
    vistas = lambda i, **k: (sprite(i, "left", **k), sprite(i, "down", **k))
    m, bichos = prancha(ids), list(M.ANIMAIS)
    L = m.width
    partes = [titulo(L, "MONSTROS DO FLUXO"), m,
              titulo(L, "NAS DUAS VERSÕES: o animal comum e o do Fluxo"), *duplas(L),
              titulo(L, "Tamanho real (1x): o comum à esquerda, o do Fluxo à direita"),
              faixa(L, [(M.COMUNS[i]["nome"], M.ESPECIES[i]["bioma"], [vistas(i, comum=True), vistas(i)]) for i in M.COMUNS]),
              titulo(L, "ANIMAIS: só comuns, sem magia"), fila(bichos[:4], L, 60), fila(bichos[4:], L, 78),
              titulo(L, "Tamanho real (1x)"),
              faixa(L, [("Humano", "grass", [(pronto("dude", "idle_left"), pronto("dude"))])] + [(M.ANIMAIS[i]["nome"], "grass", [vistas(i)]) for i in bichos])]
    out, y = Image.new("RGBA", (L, sum(p.height for p in partes))), 0
    for p in partes:
        out.paste(p, (0, y))
        y += p.height
    return out


def prancha3(antes, Z=4, L=2040):
    """Só o que mudou desde a prancha 2: antes e depois lado a lado. `antes` = pasta com id_left.png, id_down.png e pes.json."""
    pes, W = json.load(open(os.path.join(antes, "pes.json"))), L // Z // 2
    nome = lambda i: M.COMUNS[i]["nome"] + " comum" if i in M.COMUNS else (M.ANIMAIS.get(i) or M.ESPECIES.get(i))["nome"]
    bioma = lambda i: "grass" if i in M.ANIMAIS or i in M.COMUNS else M.ESPECIES[i]["bioma"]
    velho = lambda i: [(Image.open(os.path.join(antes, f"{i}_{v}.png")), *pes[f"{i}_{v}"]) for v in ("left", "down")]
    novo = lambda i: [sprite(i, v, comum=i in M.COMUNS) for v in ("left", "down")]
    partes = []
    for texto, ids, H in (("CORPO E PERNAS NUMA MASSA SÓ, sem bolas nas juntas", ("vaca", "cabra", "veado", "javali", "urso"), 74),
                          ("AJUSTES: focinho do porco, fogo da salamandra de frente, escorpião cor de areia", ("porco", "salamandra", "escorpiao"), 74)):
        partes.append(titulo(L, texto))
        for j in range(0, len(ids), 2):
            linha = Image.new("RGBA", (L, H * Z), (46, 52, 40, 255))
            dupla = ids[j:j + 2]
            for k, i in enumerate(dupla):
                f, y = chao(bioma(i), W, H), H - (24 if i in M.ESPECIES else 19)
                par(f, *velho(i), 60, y, 6)
                par(f, *novo(i), 196, y, 6)
                cola(f, pronto("dude"), 128, y)
                g = f.resize((W * Z, H * Z), 0)
                letreiro(g, 60 * Z, (H - 10) * Z, "antes", 22, (222, 214, 190))
                letreiro(g, 128 * Z, (H - 10) * Z, "Humano", 18, (222, 214, 190))
                letreiro(g, 196 * Z, (H - 10) * Z, nome(i) + ": depois", 24, (240, 212, 140))
                linha.paste(g, ((L - W * Z) // 2 if len(dupla) == 1 else k * W * Z, 0))
            partes.append(linha)
    todos = ("vaca", "cabra", "veado", "javali", "urso", "porco", "salamandra", "escorpiao")
    partes.append(titulo(L, "Tamanho real no jogo (1x): antes à esquerda, depois à direita"))
    partes += [faixa(L, [(nome(i), bioma(i), [velho(i), novo(i)]) for i in todos[k:k + 4]]) for k in (0, 4)]
    out, y = Image.new("RGBA", (L, sum(q.height for q in partes))), 0
    for q in partes:
        out.paste(q, (0, y))
        y += q.height
    return out


if __name__ == "__main__":
    pasta = sys.argv[1]
    os.makedirs(pasta, exist_ok=True)
    if sys.argv[2:3] == ["rascunho"]:                                     # de lado e de frente, bem ampliado, para conferir
        ids, Z, W, H = sys.argv[3:], 8, 200, 92
        im = chao("grass", W, H * len(ids))
        for k, i in enumerate(ids):
            par(im, sprite(i, "left"), sprite(i, "down"), 64, H * k + H - 14, 10, M.ESPECIES.get(i, {}).get("voa"))
            if i in M.COMUNS:
                par(im, sprite(i, "left", comum=True), sprite(i, "down", comum=True), 160, H * k + H - 14, 6, M.ESPECIES[i].get("voa"))
        im.resize((im.width * Z, im.height * Z), 0).save(os.path.join(pasta, "r.png"))
    elif sys.argv[2:3] == ["antes"]:                                      # <pasta> antes <pasta das vistas de antes>
        prancha3(sys.argv[3]).convert("RGB").save(os.path.join(pasta, "prancha_3.png"))
    else:
        prancha2(list(M.ESPECIES)).convert("RGB").save(os.path.join(pasta, "prancha_2.png"))
