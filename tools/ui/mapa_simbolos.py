"""Símbolos do mapa (WorldMap) desenhados a pena: traço de tinta tremido, hachura do lado
da sombra e o miolo da cor do papel. Cada um tem variações para não parecer carimbo.
Saída: images/ui/mapa_simbolos.png + .json {tipo: [{rect, base}, ...]}.
uso: .venv/bin/python tools/ui/mapa_simbolos.py"""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
OUT = os.path.join(ROOT, "images", "ui", "mapa_simbolos")
S = 8                       # desenha 8x maior e reduz: a pena fica lisa
TINTA = (62, 40, 24)
PAPEL = (222, 203, 162)
rnd = random.Random(7)


class Pena:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w * S, h * S), TINTA + (0,))
        self.d = ImageDraw.Draw(self.im)

    def treme(self, pts, amp=0.35):
        """divide em pedaços curtos e desloca cada ponto um pouco"""
        out = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 3))
            for i in range(n):
                t = i / n
                out.append((x0 + (x1 - x0) * t + rnd.uniform(-amp, amp), y0 + (y1 - y0) * t + rnd.uniform(-amp, amp)))
        out.append(pts[-1])
        return out

    def traco(self, pts, w=1.1, a=235, amp=0.35):
        """a pena aperta no meio e alivia nas pontas"""
        p = self.treme(pts, amp)
        for i, ((x0, y0), (x1, y1)) in enumerate(zip(p, p[1:])):
            t = i / max(1, len(p) - 1)
            r = w * (0.7 + 0.45 * math.sin(math.pi * t)) * S / 2
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) * S / max(r * 0.5, 1)))
            for k in range(n + 1):
                x, y = (x0 + (x1 - x0) * k / n) * S, (y0 + (y1 - y0) * k / n) * S
                self.d.ellipse([x - r, y - r, x + r, y + r], fill=TINTA + (a,))

    def papel(self, pts):
        self.d.polygon([(x * S, y * S) for x, y in pts], fill=PAPEL + (225,))

    def fim(self):
        return reduz(self.im, self.w, self.h)


def reduz(im, w, h):
    a = np.asarray(im).astype("f4").reshape(h, S, w, S, 4)
    al = a[..., 3:].sum((1, 3))
    rgb = (a[..., :3] * a[..., 3:]).sum((1, 3)) / np.maximum(al, 1)
    return Image.fromarray(np.dstack([rgb, al / (S * S)]).clip(0, 255).astype("u1"))


def copa(cx, cy, rx, ry, gomos):
    """contorno de copa em gominhos"""
    pts = []
    for i in range(gomos * 6 + 1):
        a = math.tau * i / (gomos * 6)
        k = 1 + 0.13 * abs(math.sin(a * gomos / 2))
        pts.append((cx + math.cos(a) * rx * k, cy + math.sin(a) * ry * k))
    return pts


def arvore():
    p = Pena(18, 21)
    rx, ry = rnd.uniform(5.6, 6.8), rnd.uniform(5.2, 6.4)
    p.traco([(8.4, 13), (8.2, 20)], 1.1)
    p.traco([(9.8, 13), (10.2, 20)], 1.1)
    c = copa(9, 8, rx, ry, rnd.choice([6, 7, 8]))
    p.papel(c)
    p.traco(c, 1.1, amp=0.2)
    for i in range(3):
        y = 7.5 + i * 2.1
        p.traco([(10.5 + i * 0.3, y), (9 + rx * 0.78 - i * 0.7, y + 0.8)], 0.7, 170)
    return p


def pinheiro():
    p = Pena(15, 23)
    p.traco([(7.5, 18), (7.5, 22.3)], 1.4)
    m = rnd.uniform(5.2, 6.3)
    zig = [(7.5, 0.8)]
    for y, r in ((6, 0.5), (11, 0.75), (18.4, 1.0)):
        zig += [(7.5 + m * r, y), (7.5 + m * r * 0.5, y - 0.3)]
    dir_ = zig[:-1]
    esq = [(15 - x, y) for x, y in dir_]
    p.papel(dir_ + esq[::-1])
    p.traco(dir_, 1.1, amp=0.2)
    p.traco(esq, 1.0, amp=0.2)
    p.traco([(7.5 - m, 18.4), (7.5 + m, 18.4)], 1.0)
    for y in (7.5, 11.5, 14, 16.3):
        p.traco([(8, y), (8 + (y - 3) * 0.24, y + 0.8)], 0.8, 190)
    return p


def morta():
    p = Pena(17, 21)
    p.traco([(8.5, 20.3), (8.3, 12), (9, 6)], 1.7)
    for x, y, xx, yy in ((8.4, 13, 3, 7), (8.5, 10.5, 14, 5), (5.3, 9.6, 4.8, 4), (9, 7, 7, 1.5), (9, 7, 12, 1.8), (11.5, 7.6, 14.6, 8.4)):
        p.traco([(x, y), (xx, yy)], 1.0)
    return p


def salgueiro():
    p = Pena(22, 20)
    p.traco([(10.6, 9), (10.2, 19.3)], 1.7)
    for i in range(9):
        x = 2.2 + i * 2.2
        y = 3 + abs(i - 4) * 0.9
        p.traco([(11, 2.4), ((11 + x) / 2, y - 1.2), (x, y + 3), (x + rnd.uniform(-0.8, 0.8), y + rnd.uniform(8, 11))], 0.85, 215)
    return p


def cacto():
    p = Pena(14, 18)
    p.traco([(7, 17), (7, 2.4)], 2.4)
    p.traco([(7, 11.5), (3, 11), (2.8, 6.5)], 1.7)
    p.traco([(7, 9.4), (11, 9), (11.2, 5)], 1.7)
    p.traco([(3, 17.3), (11.4, 17.2)], 0.8, 170)
    return p


def montanha(grande=True):
    w, h = (46, 32) if grande else (27, 17)
    p = Pena(w, h)
    picos = [(w * 0.68, h * 0.34, w * 0.3), (w * 0.38, 1.6, w * 0.36)] if grande else [(w * 0.5, 1.6, w * 0.44)]
    for cx, topo, meia in picos:
        cx += rnd.uniform(-1.5, 1.5)
        base = h - 1.5
        alt = base - topo
        e = [(cx, topo), (cx - meia * 0.3, topo + alt * 0.36), (cx - meia * 0.52, topo + alt * 0.5), (cx - meia, base)]
        d = [(cx, topo), (cx + meia * 0.26, topo + alt * 0.28), (cx + meia * 0.62, topo + alt * 0.62), (cx + meia, base)]
        p.papel(e + d[::-1])
        p.traco(e, 1.25, amp=0.5)
        p.traco(d, 1.5, amp=0.5)
        # crista descendo e hachura do lado da sombra
        p.traco([(cx, topo), (cx + meia * 0.06, topo + alt * 0.3), (cx - meia * 0.08, topo + alt * 0.52), (cx + meia * 0.05, topo + alt * 0.78)], 0.85, 200)
        n = 7 if grande else 4
        for i in range(n):
            t = 0.2 + 0.68 * i / n
            x0 = cx + meia * (0.1 + 0.02 * i)
            x1 = cx + meia * t * 0.94
            y1 = topo + alt * (t + 0.02)
            p.traco([(x1, y1), (x0 + (x1 - x0) * 0.35, y1 + alt * 0.17)], 0.75, 185, 0.2)
    return p


def casa():
    p = Pena(24, 21)
    p.papel([(3.4, 10), (12, 2.4), (20.6, 10), (20, 19.6), (4, 19.6)])
    p.traco([(1.6, 11.4), (12, 1.8), (22.4, 11.4)], 1.7, amp=0.3)
    p.traco([(4.2, 10), (4, 19.6), (20, 19.6), (19.8, 10)], 1.3, amp=0.3)
    p.traco([(4.6, 10.6), (19.6, 10.6)], 1.0, 210)
    for i in range(5):
        x = 13 + i * 1.6
        p.traco([(x, 4.0 + i * 1.45), (x - 0.7, 9.9)], 0.75, 190, 0.15)
    p.traco([(10.2, 19.4), (10.2, 14), (13.6, 14), (13.6, 19.4)], 1.1, amp=0.15)
    return p


def vila():
    p = Pena(30, 17)
    for x, y, k in ((15, 1, 0.9), (2, 4.5, 0.75), (17.5, 5.5, 0.72)):
        w, h = 14 * k, 12.5 * k
        p.papel([(x, y + h * 0.45), (x + w / 2, y), (x + w, y + h * 0.45), (x + w * 0.93, y + h), (x + w * 0.07, y + h)])
        p.traco([(x - 0.4, y + h * 0.5), (x + w / 2, y), (x + w + 0.4, y + h * 0.5)], 1.2, amp=0.2)
        p.traco([(x + w * 0.09, y + h * 0.48), (x + w * 0.09, y + h), (x + w * 0.91, y + h), (x + w * 0.91, y + h * 0.48)], 1.0, amp=0.2)
        p.traco([(x + w * 0.45, y + h), (x + w * 0.45, y + h * 0.7)], 1.3)
    return p


def cidade():
    p = Pena(40, 30)
    muro = [(3, 16), (37, 16), (36.6, 28.4), (3.4, 28.4)]
    # torre do meio com telhado, por trás do muro
    p.papel([(14.5, 9), (20, 1.4), (25.5, 9), (25, 18), (15, 18)])
    p.traco([(13.4, 10), (20, 1.2), (26.6, 10), (13.4, 10)], 1.3, amp=0.25)
    p.traco([(15.2, 10), (15.2, 17)], 1.1)
    p.traco([(24.8, 10), (24.8, 17)], 1.1)
    for i in range(4):
        p.traco([(20.8 + i * 1.3, 3.4 + i * 1.7), (20.6 + i * 1.2, 9.4)], 0.7, 190, 0.1)
    p.papel(muro)
    ameia = []
    for i in range(12):
        x = 3 + i * 34 / 12
        y = 16 if i % 2 else 13.6
        ameia += [(x, y), (x + 34 / 12, y)]
    p.traco(ameia, 1.05, amp=0.1)
    p.traco([(3, 14), (3.4, 28.4), (36.6, 28.4), (37, 14)], 1.35, amp=0.3)
    arco = [(16.4, 28.2), (16.4, 23)] + [(20 - 3.6 * math.cos(a * math.pi / 6), 23 - 3.4 * math.sin(a * math.pi / 6)) for a in range(7)] + [(23.6, 23), (23.6, 28.2)]
    p.traco(arco, 1.2, amp=0.1)
    for x, y in ((7, 20), (11, 24), (28, 19.6), (32, 23.4), (8, 26), (29, 26)):
        p.traco([(x, y), (x + 2.4, y)], 0.7, 170, 0.1)
    return p


def tufo():
    p = Pena(13, 8)
    for x, dx in ((3, -1.6), (4.6, -0.2), (6.2, 1.4), (9, -0.8), (10.4, 1.0)):
        p.traco([(x, 7), (x + dx, 7 - rnd.uniform(3.4, 5.6))], 0.8, 200, 0.15)
    return p


def duna():
    p = Pena(26, 9)
    y = 6
    p.traco([(1, y + 1), (7, y - 3), (12, y - 3.6), (18, y - 0.6), (25, y + 1.4)], 0.95, 200, 0.2)
    for i in range(6):
        x = 12.5 + i * 1.7
        p.traco([(x, y - 2.2 + i * 0.5), (x + 0.9, y + 0.6 + i * 0.25)], 0.6, 140, 0.1)
    return p


def brejo():
    p = Pena(22, 12)
    for x, y, w in ((1, 8, 9), (7, 10.6, 12), (13, 7, 7)):
        p.traco([(x, y), (x + w, y)], 0.75, 185, 0.2)
    for x, dx in ((6, -1), (7.4, 0.2), (8.8, 1.2)):
        p.traco([(x, 7.6), (x + dx, 2.2)], 0.8, 210, 0.15)
    return p


def pedra():
    p = Pena(17, 11)
    c = [(1.4, 9.4), (3.6, 4.2), (8, 1.8), (12.6, 3.8), (15.4, 9.4)]
    p.papel(c)
    p.traco(c + [c[0]], 1.1, amp=0.3)
    for i in range(3):
        p.traco([(10 + i * 1.5, 4.4 + i * 0.9), (9.6 + i * 1.5, 8.4)], 0.7, 180, 0.15)
    return p


TIPOS = {"arvore": (arvore, 5), "pinheiro": (pinheiro, 4), "morta": (morta, 3), "salgueiro": (salgueiro, 3), "cacto": (cacto, 2),
         "montanha": (montanha, 5), "morro": (lambda: montanha(False), 4), "casa": (casa, 4), "vila": (vila, 1), "cidade": (cidade, 1),
         "tufo": (tufo, 4), "duna": (duna, 3), "brejo": (brejo, 3), "pedra": (pedra, 3)}
atlas = Image.new("RGBA", (512, 256), TINTA + (0,))
meta, x, y, row = {}, 0, 0, 0
for tipo, (f, n) in TIPOS.items():
    meta[tipo] = []
    for _ in range(n):
        im = f().fim()
        if x + im.width + 1 > atlas.width:
            x, y, row = 0, y + row + 1, 0
        atlas.paste(im, (x, y))
        meta[tipo].append({"rect": [x, y, im.width, im.height], "base": [im.width // 2, im.height - 1]})
        x += im.width + 1
        row = max(row, im.height)
atlas = atlas.crop((0, 0, atlas.width, y + row))
atlas.save(OUT + ".png", optimize=True)
json.dump(meta, open(OUT + ".json", "w"), separators=(",", ":"))
print({k: len(v) for k, v in meta.items()}, atlas.size)
