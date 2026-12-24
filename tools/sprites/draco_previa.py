"""Folhas de aprovação do draco novo (draco_novo.py): estágios, estilos, ações e GIFs. Nada é gravado no jogo.
Uso: python tools/sprites/draco_previa.py <pasta> [estagios|estilos|acoes|gifs ...]"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi as C  # noqa: E402
import draco_novo as D  # noqa: E402
import estilos as E  # noqa: E402

GRAMA = (112, 142, 88, 255)
FX, FY = C.FOOT_PX
fonte = lambda n: ImageFont.truetype("arialbd.ttf", n)


def corta(im, w, h, pe=(FX, FY), baixo=8):
    return im.crop((pe[0] - w // 2, pe[1] - h + baixo, pe[0] + w - w // 2, pe[1] + baixo))


def _jogo(nome, d):
    """1º quadro parado de uma folha do jogo de hoje (corpo em linhas, peça em células)."""
    with open(os.path.join(C.OUT_DIR, nome + ".json"), encoding="utf-8") as f:
        m = json.load(f)
    (cw, ch), a, (px, py) = m["cell"], m["anims"]["idle_" + d], m["anchor"]
    c = a["cells"][0] if "cells" in a else a["row"] * m.get("cols", 1)
    x, y = (c % m["cols"], c // m["cols"]) if "cells" in a else (0, a["row"])
    out = Image.new("RGBA", (C.CANVAS_PX,) * 2)
    with Image.open(os.path.join(C.OUT_DIR, nome + ".png")) as im:
        out.paste(im.convert("RGBA").crop((x * cw, y * ch, x * cw + cw, y * ch + ch)), (FX - px, FY - py))
    return out


def povo(sid, d, traco=None):
    im = _jogo(sid, d)
    if traco:
        im.alpha_composite(_jogo("equip/%s_%s_%s" % (traco[0], sid, traco[1]), d))
    return im


def cola(im, q, x, y, z):
    im.alpha_composite(q.resize((q.width * z, q.height * z), 0), (x, y))


def estagios():
    z, w, alto = 4, 74, {1: 50, 2: 56, 3: 64}
    nomes = ("Draco", "Desperto", "Pleno")
    im = Image.new("RGBA", (w * z * 3 + 40, sum(alto.values()) * z * 2 + 120 + 360), GRAMA)
    t, y = ImageDraw.Draw(im), 10
    for st in (1, 2, 3):
        t.text((im.width // 2, y + 20), nomes[st - 1], (255, 255, 255), fonte(30), anchor="mm")
        y, h = y + 40, alto[st]
        for s in "mf":
            t.text((20, y + 20), {"m": "Macho", "f": "Fêmea"}[s], (255, 255, 255), fonte(20), anchor="lm")
            for i, d in enumerate(("down", "left", "up")):
                q = D.quadro(D.draco(st, "fogo", s), "curvo", "idle", d)
                cola(im, corta(q, w, h), 20 + i * w * z, y, z)
            y += h * z
    # tamanho lado a lado, com dois povos aprovados
    t.text((im.width // 2, y + 24), "Ao lado de Cauri e Ferano", (255, 255, 255), fonte(26), anchor="mm")
    fila = [povo("cauri", "down", ("chifres", "tres"))] + [D.quadro(D.draco(st), "curvo", "idle", "down") for st in (1, 2, 3)] + [povo("ferano", "down")]
    x, zz = 0, 3
    for k, q in enumerate(fila):
        larg = (48, 54, 62, 84, 48)[k]
        q = corta(q, larg, 64)
        cola(im, q, x * zz + 4, y + 50, zz)
        cola(im, q, x * zz + 4 + 4, y + 50, 1)
        x += larg
    return im.crop((0, 0, im.width, y + 50 + 64 * zz + 8))


NOMES = {"curvo": "Curvo", "carneiro": "Carneiro", "lanca": "Lança", "coroa": "Coroa"}


def estilos():
    z, w, alto = 3, 80, {1: 50, 2: 56, 3: 64}
    im = Image.new("RGBA", (w * z * 4 + 20, 2600), GRAMA)
    t, y = ImageDraw.Draw(im), 10
    for k, n in enumerate(NOMES.values()):
        t.text((10 + w * z * k + w * z // 2, y + 18), n, (255, 255, 255), fonte(28), anchor="mm")
    y += 40
    for st, vistas in ((1, ("down", "left", "up")), (2, ("down", "left", "up")), (3, ("down", "left", "up"))):
        for d in vistas:
            for k, e in enumerate(NOMES):
                cola(im, corta(D.quadro(D.draco(st), e, "idle", d), w, alto[st]), 10 + w * z * k, y, z)
            y += alto[st] * z
    t.text((im.width // 2, y + 24), "Cinco tons de escama", (255, 255, 255), fonte(28), anchor="mm")
    y += 44
    for k, (_, nome, v) in enumerate(E._DADOS["tons"]):
        tab = {c: E.tom(c, v, None) for m in ("skin", "dorso", "placa", "boots", "pants") for c in D.ESCAMA[m]}
        q = E.pinta(D.quadro(D.draco(1), "curvo", "idle", "down"), tab)
        cola(im, corta(q, 48, 50), 20 + k * 192, y, 4)
        t.text((20 + k * 192 + 96, y + 214), nome.replace("Tom ", "").capitalize(), (255, 255, 255), fonte(22), anchor="mm")
    y += 236
    t.text((im.width // 2, y + 24), "Cor dos elementos", (255, 255, 255), fonte(28), anchor="mm")
    y += 44
    for st in (1, 3):
        for k, (el, nome) in enumerate((("fogo", "Fogo"), ("agua", "Água"), ("terra", "Terra"), ("ar", "Ar"))):
            cola(im, corta(D.quadro(D.draco(st, el), "curvo", "idle", "down"), w, alto[st]), 10 + w * z * k, y, z)
            t.text((10 + w * z * k + w * z // 2, y + alto[st] * z + 12), nome, (255, 255, 255), fonte(22), anchor="mm")
        y += alto[st] * z + 34
    return im.crop((0, 0, im.width, y))


ACOES = {"idle": "Parado", "walk": "Andar", "run": "Correr", "dash": "Arrancada", "attack": "Golpe", "cast": "Sopro", "hurt": "Dano"}
SETAS = (("down", "Frente"), ("down_left", "F. esq."), ("left", "Esquerda"), ("up_left", "C. esq."), ("up", "Costas"), ("up_right", "C. dir."), ("right", "Direita"), ("down_right", "F. dir."))


def acoes(st=1, estilo="curvo", z=3, larg=56, alto=54):
    n = {a: q for a, q, *_ in C.species_actions(C.SPECIES[D.SID])}
    rig, faixa = D.draco(st), 100
    im = Image.new("RGBA", (faixa + 8 * larg * z, (5 * 8 + 1) * alto * z + 6 * 44), GRAMA)
    t, y = ImageDraw.Draw(im), 0
    for bloco in (("idle", "walk"), ("run",), ("dash", "attack"), ("cast",), ("hurt",)):
        x = faixa
        for a in bloco:
            t.text((x + 8, y + 24), "%s (%d)" % (ACOES[a], n[a]), (255, 255, 255), fonte(26), anchor="lm")
            for j, (d, _) in enumerate(SETAS):
                for i in range(n[a]):
                    cola(im, corta(D.quadro(rig, estilo, a, d, i), larg, alto, baixo=10), x + i * larg * z, y + 44 + j * alto * z, z)
            x += n[a] * larg * z
        for j, (_, nome) in enumerate(SETAS):
            t.text((8, y + 44 + j * alto * z + alto * z // 2), nome, (255, 255, 255), fonte(19), anchor="lm")
        if bloco == ("hurt",):
            quedas = D.morte(rig, estilo)
            t.text((x + 8, y + 24), "Morte (%d, só de frente)" % len(quedas), (255, 255, 255), fonte(26), anchor="lm")
            for i, q in enumerate(quedas):
                cola(im, corta(q, larg + 20, alto, baixo=10), x + (i % 3) * (larg + 20) * z, y + 44 + (i // 3) * alto * z, z)
        y += 44 + 8 * alto * z
    return im.crop((0, 0, im.width, y))


def acoes_pleno():
    return acoes(3, z=2, larg=88, alto=72)


# ─── Movimento ───

def _ruido(x, y, sem):
    """Ruído suave de valor, por pixel."""
    n = lambda a, b: np.modf(np.sin(a * 127.1 + b * 311.7 + sem * 74.7) * 43758.5453)[0] % 1.0
    a, b = np.floor(x), np.floor(y)
    u, v = x - a, y - b
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return (n(a, b) * (1 - u) + n(a + 1, b) * u) * (1 - v) + (n(a, b + 1) * (1 - u) + n(a + 1, b + 1) * u) * v


def cone(im, de, para, t, el, alcance=44, atras=None):
    """Sopro: sai fino da boca, abre e se rasga na ponta. t de 0 a 1 (nasce, corre, solta da boca e some)."""
    rampa = ((150, 56, 48), *C.ELEMENTS[el]) if el == "fogo" else (tuple(c * 7 // 10 for c in C.ELEMENTS[el][0]), *C.ELEMENTS[el])
    yy, xx = np.mgrid[0:im.height, 0:im.width]
    dx, dy = xx + 0.5 - de[0], yy + 0.5 - de[1]
    a, b = dx * para[0] + dy * para[1], -dx * para[1] + dy * para[0]
    frente, cauda = alcance * min(1.0, t / 0.35), alcance * max(0.0, (t - 0.6) / 0.4)
    h = a / alcance
    largo = 1.6 + 0.42 * alcance * np.clip(h, 0, 1)
    corre = a * 0.13 - t * 9.0
    v = 1.12 - np.abs(b + (_ruido(a * 0.09 - t * 6, b * 0 + 3, 5) - 0.5) * 9 * h) / largo - 0.3 * np.clip(h, 0, 2) - 0.7 * h * (1 - _ruido(corre, b * 0.2, 1))
    v[(a < cauda + 9 * _ruido(b * 0.35, a * 0, 4) * (cauda > 0)) | (a > frente + 3 * _ruido(b * 0.4, a * 0, 2)) | (a < 0)] = 0
    v -= 0.5 * max(0.0, t - 0.6)
    out = np.zeros((im.height, im.width, 4), np.uint8)
    xadrez = ((xx + yy) % 2) * 0.05
    for corte, cor in zip((0.12, 0.3, 0.52, 0.76), rampa):
        out[v + xadrez > corte] = (*cor, 255)
    fogo = Image.fromarray(out)
    if atras:                          # de costas o sopro passa por trás do corpo
        im.alpha_composite(fogo)
        im.alpha_composite(atras)
    else:
        im.alpha_composite(fogo)
    return im


def _gif(arq, quadros, ms):
    """Todos na mesma paleta: a cor não treme de um quadro para o outro."""
    folha = Image.new("RGB", (quadros[0].width, quadros[0].height * len(quadros)))
    for i, q in enumerate(quadros):
        folha.paste(q.convert("RGB"), (0, i * q.height))
    pal = folha.quantize(255, dither=0)
    qs = [q.convert("RGB").quantize(palette=pal, dither=0) for q in quadros]
    qs[0].save(arq, save_all=True, append_images=qs[1:], duration=ms, loop=0, disposal=1)


BORDA = 32                             # o sopro sai da célula do boneco
LADOS = ("down", "left", "up", "right")


def _cena(rigs, acao, i, z=3, w=92, h=78, desvio=None, fx=None, vistas=LADOS):
    im = Image.new("RGBA", (w * z * len(vistas), h * z * len(rigs)), GRAMA)
    for j, (rig, estilo) in enumerate(rigs):
        for k, d in enumerate(vistas):
            q = D.quadro(rig, estilo, acao, d, i)
            if fx:
                q = fx(rig, d, q)
            cola(im, corta(q, w, h, (FX + BORDA, FY + BORDA) if fx else (FX, FY), 24 if desvio else 10), k * w * z, j * h * z, z)
    return im


def gifs(pasta):
    rigs = [(D.draco(1), "curvo"), (D.draco(3), "curvo")]
    ritmo = C.TIMING["attack"]["times"]
    parado = lambda **kw: _cena(rigs, "idle", 0, **kw)
    _gif(os.path.join(pasta, "draco_3_andar.gif"), [_cena(rigs, "walk", i) for i in range(6)], 125)
    _gif(os.path.join(pasta, "draco_3_golpe.gif"), [parado()] + [_cena(rigs, "attack", i) for i in range(6)], [500] + [round(t * 100 / 12) * 10 for t in ritmo])
    # (quadro da folha, tempo do cone): o 6 segura enquanto o fogo corre
    passos = [(i, None) for i in range(6)] + [(5, None), (5, None)] + [(6, t) for t in (0.1, 0.22, 0.34, 0.46, 0.58, 0.68)] + [(7, 0.8), (7, 0.92)]

    def sopro(t):
        def fx(rig, d, q):
            if t is None:
                return q.crop((-BORDA, -BORDA, q.width + BORDA, q.height + BORDA))
            para = {"down": (0.0, 1.0), "up": (0.0, -1.0), "left": (-1.0, 0.0), "right": (1.0, 0.0)}[d]
            x, y = C._out_px(rig.P(D.boca(rig)))
            x = C.CANVAS_PX - x if d == "right" else x
            de = (x + para[0] * 1.5 + BORDA, y + para[1] * 1.5 + BORDA)
            q = q.crop((-BORDA, -BORDA, q.width + BORDA, q.height + BORDA))
            base = Image.new("RGBA", q.size) if d == "up" else q
            return cone(base, de, para, t, "fogo", alcance=(38 if rig is rigs[0][0] else 44) * {"down": 0.8}.get(d, 1.0), atras=q if d == "up" else None)
        return fx
    kw = dict(w=116, h=100, desvio=True)
    _gif(os.path.join(pasta, "draco_3_sopro.gif"), [parado(**kw)] + [_cena(rigs, "cast", i, fx=sopro(t), **kw) for i, t in passos], [500] + [80] * len(passos))


def main(pasta, quais):
    for n in quais or ("estagios", "estilos", "acoes", "acoes_pleno", "gifs"):
        if n == "gifs":
            gifs(pasta)
            continue
        globals()[n]().convert("RGB").save(os.path.join(pasta, "draco_3_%s.png" % n))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
