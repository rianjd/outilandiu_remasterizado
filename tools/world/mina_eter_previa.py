#!/usr/bin/env python3
"""Prévia dos três momentos do Éter na mina, no corredor de verdade e com o humano do jogo ao lado (a luz imita a do jogo: tocha, luz azul e o
que brilha sozinho; o escuro foi clareado para se ver a arte).
python3 tools/world/mina_eter_previa.py <pasta da prévia> [pasta das folhas]"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
SAI = sys.argv[1]
SP, INT = os.path.join(RAIZ, "images/sprites"), os.path.join(RAIZ, "images/interior")
FXP, LJP = (sys.argv[2], sys.argv[2]) if len(sys.argv) > 2 else (os.path.join(SP, "fx"), INT)
abre = lambda *p: Image.open(os.path.join(*p)).convert("RGBA")
le = lambda *p: json.load(open(os.path.join(*p)))
DIRS = ("down", "down_left", "left", "up_left", "up", "up_right", "right", "down_right")

CHAO = abre(INT, "mina_interior.png")
MINA = le(INT, "mina_interior.json")
BRI = abre(INT, "mina_brilho.png")
PEC, PBR = abre(INT, "mina_pecas.png"), abre(INT, "mina_pecas_brilho.png")
DJ = le(SP, "dude.json")
DU = [abre(SP, "dude.png"), abre(SP, "equip/hair_dude_curto.png")]
LJ, LA, LB = le(LJP, "mina_laje.json"), abre(LJP, "mina_laje.png"), abre(LJP, "mina_laje_brilho.png")
FA, FB = abre(LJP, "mina_fio.png"), abre(LJP, "mina_fio_brilho.png")
MJ, MA, MB = le(FXP, "mina_morcego.json"), abre(FXP, "mina_morcego.png"), abre(FXP, "mina_morcego_brilho.png")
HJ, HA = le(FXP, "eter_mao.json"), abre(FXP, "eter_mao.png")


def corta(im, k, cel, cols=10 ** 6):
    return im.crop((k % cols * cel[0], k // cols * cel[1], (k % cols + 1) * cel[0], (k // cols + 1) * cel[1]))


def humano(anim, k):
    a, (w, h) = DJ["anims"][anim], DJ["cell"]
    k = min(k, a["frames"] - 1)
    c = (k * w, a["row"] * h, (k + 1) * w, (a["row"] + 1) * h)
    im = DU[0].crop(c)
    im.alpha_composite(DU[1].crop(c))
    return im


class Cena:
    """pedaço do mapa da mina: junta o que recebe luz, o que brilha sozinho e as luzes"""

    def __init__(self, x0, y0, w, h):
        self.c, self.t = (x0, y0), (w, h)
        self.base, self.sol = CHAO.crop((x0, y0, x0 + w, y0 + h)), BRI.crop((x0, y0, x0 + w, y0 + h))
        self.itens, self.luzes = [], []
        for p in MINA["pieces"]:
            r = (p["rect"][0], p["rect"][1], p["rect"][0] + p["rect"][2], p["rect"][1] + p["rect"][3])
            self.poe(PEC.crop(r), p["pos"], [-v for v in p["offset"]], PBR.crop(r))

    def chapa(self, im, x, y, onde):
        q = Image.new("RGBA", self.t)
        q.paste(im, (int(x - self.c[0]), int(y - self.c[1])))
        onde.alpha_composite(q)

    def poe(self, im, pos, anc, brilho=None, z=None):
        x, y = pos[0] - anc[0], pos[1] - anc[1]
        if -200 < x - self.c[0] < self.t[0] + 60 and -200 < y - self.c[1] < self.t[1] + 60:
            self.itens.append((pos[1] if z is None else z, len(self.itens), im, brilho, x, y))

    def fim(self, escuro=.42):
        arte, sol = self.base.copy(), self.sol.copy()
        for _z, _i, im, br, x, y in sorted(self.itens, key=lambda q: q[:2]):
            if im is not None:
                self.chapa(im, x, y, arte)
                fura = np.zeros((self.t[1], self.t[0], 4), np.uint8)                              # quem está na frente tapa o brilho de trás
                m = Image.fromarray(fura)
                self.chapa(im, x, y, m)
                s = np.array(sol)
                s[..., 3] = (s[..., 3] * (1 - np.array(m)[..., 3] / 255.)).astype(np.uint8)
                sol = Image.fromarray(s)
            if br is not None:
                self.chapa(br, x, y, sol)
        yy, xx = np.mgrid[0:self.t[1], 0:self.t[0]]
        luz = np.full((self.t[1], self.t[0], 3), escuro) * (.86, .92, 1.1)
        for x, y, raio, cor, e in self.luzes:
            k = np.clip(1 - np.hypot(xx - x + self.c[0], yy - y + self.c[1]) / raio, 0, 1)
            luz += np.ceil(k * 8)[..., None] / 8 * np.array(cor) * e
        a = np.array(arte)
        a[..., :3] = np.clip(a[..., :3] * luz, 0, 255)
        im = Image.fromarray(a)
        im.alpha_composite(sol)
        return im.convert("RGB")


TOCHA, AZUL = (1, .74, .48), (.42, .72, 1)


def laje(c, anim, k, fio=0):
    a = LJ["anims"][anim]
    i = a["from"] + k % a["frames"]
    c.chapa(FA, *LJ["fio"]["pos"], c.base)
    f = LJ["fio"]["brilho"]
    if fio is not None:
        c.poe(None, f["pos"], (0, 0), corta(FB, fio, f["cell"]), z=-1)
    c.poe(corta(LA, i, LJ["cell"]), LJ["pos"], LJ["anchor"], corta(LB, i, LJ["cell"]))
    e = LJ["luz"]["energia"][k] if anim == "fecha" else 0 if anim == "fechada" else .55
    c.luzes.append((LJ["pos"][0], LJ["pos"][1] - 14, LJ["luz"]["raio"], AZUL, e))


def gente(c, x, y, anim, k):
    c.poe(humano(anim, k), (x, y), DJ["anchor"])
    c.luzes.append((x, y - 10, 115, TOCHA, .5))


def gif(nome, quadros, zoom):
    """quadros = [(imagem, ms)]"""
    ims = [q.resize((q.width * zoom, q.height * zoom), 0) for q, _ in quadros]
    cores = Image.new("RGB", (ims[0].width, ims[0].height * 3))
    for i, k in enumerate((0, len(ims) // 2, len(ims) * 3 // 4)):
        cores.paste(ims[k], (0, i * ims[0].height))
    pal = cores.quantize(255, dither=0)
    ims = [i.quantize(palette=pal, dither=0) for i in ims]
    ims[0].save(os.path.join(SAI, nome), save_all=True, append_images=ims[1:], duration=[max(20, int(round(d / 10) * 10)) for _, d in quadros], loop=0)


VAI = (2004, 1112, 300, 158)


def cena_morcego(i=None, extra=None):
    c = Cena(*VAI)
    est = MJ["estados"]
    if i is None:
        laje(c, "aberta", extra or 0)
    else:
        q0 = est["luz"][0] - 4
        pulso = i - q0 if q0 <= i < q0 + 8 else None
        laje(c, "pulso" if pulso is not None else "aberta", pulso if pulso is not None else i // 2, 0 if pulso is None else pulso + 1)
        br = corta(MB, MJ["brilho"].index(i), MJ["cell"], 8) if i in MJ["brilho"] else None
        x, y = MJ["caminho"][i]
        c.poe(corta(MA, i, MJ["cell"], 8), (LJ["bebe"][0] + x, LJ["bebe"][1] + y), MJ["anchor"], br, z=1300 if i > est["olhos"][0] else None)
    gente(c, 2056, 1230, "idle_right", (i or 0) // 6 % 2)
    return c.fim()


def cena_mao(d, k, x=0):
    """no chão da mina, longe da laje"""
    c = Cena(2196 + x, 1168, 74, 62)
    px, py = 2196 + x + 37, 1168 + 44
    corpo = HJ["corpo"][k] if k is not None else 0
    gente(c, px, py, ("cast_" if k is not None else "idle_") + d, corpo)
    if k is not None:
        hx, hy, _ = DJ["hands"][HJ["mao"][d]]["cast_" + d][5]
        row = lambda n: HA.crop((k * 56, HJ["anims"][n]["row"] * 48, k * 56 + 56, HJ["anims"][n]["row"] * 48 + 48))
        c.poe(None, (px, py), HJ["anchor_chao"], row("chao"), z=py - 1)
        c.poe(None, (px + round(hx), py + round(hy)), HJ["anchor"], row("mao_" + d), z=py + 1)
    return c.fim(.6)


def cena_laje(anim, k, pose=("cast_up_right", 0), mao=None):
    c = Cena(2060, 1118, 168, 120)
    laje(c, anim, k, 0 if anim != "fechada" and not (anim == "fecha" and k > 3) else None)
    x, y = 2127, 1211
    gente(c, x, y, *pose)
    if mao is not None:
        d = "up_right"
        hx, hy, _ = DJ["hands"][HJ["mao"][d]]["cast_" + d][5]
        for n, p, a in (("chao", (x, y), HJ["anchor_chao"]), ("mao_up_right", (x + round(hx), y + round(hy)), HJ["anchor"])):
            r = HJ["anims"][n]["row"]
            c.poe(None, p, a, HA.crop((mao * 56, r * 48, mao * 56 + 56, r * 48 + 48)), z=y + (1 if n != "chao" else -1))
    return c.fim()


if __name__ == "__main__":
    os.makedirs(SAI, exist_ok=True)
    ms = 1000 / 12
    # 1. morcego
    q = [(cena_morcego(None, k), 160) for k in range(4)] + [(cena_morcego(i), MJ["times"][i] * ms) for i in range(MJ["frames"])] + [(cena_morcego(None, k), 160) for k in range(6)]
    gif("1_morcego.gif", q, 4)
    # 2. mão, nas 8 direções
    def oito(k):
        f = Image.new("RGB", (74 * 4, 62 * 2))
        for i, d in enumerate(DIRS):
            f.paste(cena_mao(d, k), (i % 4 * 74, i // 4 * 62))
        return f
    n = len(HJ["corpo"])
    gif("2_mao.gif", [(oito(None), 500)] + [(oito(k), ms) for k in range(n)] + [(oito(None), 700)], 4)
    # 3. laje
    fe = LJ["anims"]["fecha"]
    q = [(cena_laje("aberta", k, ("idle_up_right", k // 3)), 160) for k in range(5)]
    q += [(cena_laje("aberta", k // 2, ("cast_up_right", HJ["corpo"][k]), k), ms) for k in range(HJ["sai"])]
    q += [(cena_laje("fecha", k, ("cast_up_right", 6 if k < 5 else 7), min(n - 1, HJ["sai"] + k)), fe["times"][k] * 1000 / fe["fps"]) for k in range(fe["frames"])]
    q += [(cena_laje("fechada", 0, ("idle_up_right", k // 2 % 2)), 250) for k in range(8)]
    gif("3_laje.gif", q, 5)
    # quadros parados
    e = MJ["estados"]
    li1 = [cena_morcego(i).crop((62, 48, 162, 118)) for i in (e["arrasta"][0] + 1, e["bebe"][0] + 1, e["luz"][0] + 2, e["incha"][0] + 2, e["incha"][0] + 4, e["olhos"][0] + 2)]
    li1b = [cena_morcego(i).crop((120, 14, 220, 84)) for i in (e["voa"][0] + 1, e["voa"][0] + 4, e["bate"][0], e["bate"][1], e["some"][0] + 1, e["some"][0] + 3)]
    li2 = [cena_mao("right", k) for k in (0, 2, 4, 6, 8, 9, 10, 11, 12, 13, 14, 15)]
    li2b = [cena_mao(d, k) for d in ("down", "left", "up", "up_right") for k in (5, 9, 12)]
    li3 = [cena_laje("fecha", k, ("cast_up_right", 6)).crop((34, 6, 134, 106)) for k in range(6)] + [cena_laje("fechada", 0, ("idle_up_right", 0)).crop((34, 6, 134, 106))]
    larg, tiras = 1860, []
    for li in (li1, li1b, li2, li2b, li3):
        z = larg / sum(i.width for i in li)
        z = max(2, int(z)) if z >= 2 else z
        t = Image.new("RGB", (larg, int(li[0].height * z)), (12, 11, 16))
        for i, im in enumerate(li):
            t.paste(im.resize((int(im.width * z), int(im.height * z)), 0), (int(i * im.width * z), 0))
        tiras.append(t)
    f = Image.new("RGB", (larg, sum(t.height + 6 for t in tiras)), (12, 11, 16))
    y = 0
    for t in tiras:
        f.paste(t, (0, y))
        y += t.height + 6
    f.save(os.path.join(SAI, "quadros.png"))
    print(f.size)
