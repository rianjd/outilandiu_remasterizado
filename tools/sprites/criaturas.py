#!/usr/bin/env python3
"""Criaturas por bioma: compõe folhas novas com arte que já está no projeto.

Entrada : images/boss/minotaur.png, images/enemies/{wolf,ogre}.png, images/bear.png,
          images/sprites/dude.png, images/dungeontileset.png (chama) e o pack (cores)
Saída   : assets_src/criaturas/<id>.png/json — uma ação por linha, pé no mesmo ponto
          de toda célula. build_sprites.py lê daqui, espelha o lado que falta e monta
          images/sprites/<id>.png/json como nos outros monstros.

Regras (docs/ARTE.md): sem contorno escuro, luz em cima/esquerda, cor do pack
(toda cor final é trocada pela mais próxima da paleta de images/pack + goblins).
A silhueta de cada bicho muda de verdade (chifre, carapaça, ferrão, brasa, alga).

Linha do json: [nome, quadros, fps, repete, {times: duração de cada quadro, hit: quadro do acerto}]
(o mesmo "times"/"hit" que SpriteLibrary.gd lê na folha final).

Uso: python3 tools/sprites/criaturas.py [id ...]   e depois   build_sprites.py <id ...>
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

import build_sprites as B
import deoutline
from minotauro import Minotauro
from ogro import Ogro

ROOT = B.ROOT
OUT = os.path.join(ROOT, "assets_src", "criaturas")
BOX3 = np.ones((3, 3), bool)


# ─── Cores ───────────────────────────────────────────────────────────────────

PACK = [f"images/pack/{n}.png" for n in ("Plants", "Props", "houses", "trees", "fm", "epic", "Grass", "Wall")] \
    + [f"assets_src/goblin/strips/goblin_{n}.png" for n in ("warrior", "hunter", "rogue", "barbarian", "king")] \
    + [f"assets_src/skeletons/Skeletons/Skeleton_{n}-NoOutline.png" for n in range(1, 5)]


def _pack_palette():
    out = set()
    for f in PACK:
        a = np.array(Image.open(os.path.join(ROOT, f)).convert("RGBA")).reshape(-1, 4)
        cols, n = np.unique(a[a[:, 3] > 200][:, :3], axis=0, return_counts=True)
        out |= {tuple(int(v) for v in c) for c in cols[n >= 30]}
    return np.array(sorted(out), int)


PALETTE = _pack_palette()


def pack_color(c):
    d = (((PALETTE - np.array(c[:3], int)) * (0.55, 0.9, 0.45)) ** 2).sum(1)
    return tuple(int(v) for v in PALETTE[d.argmin()])


def to_pack(a):
    """Troca cada cor pela mais próxima da paleta do pack; alfa só 0 ou 255."""
    a[..., 3] = np.where(a[..., 3] > 127, 255, 0)
    a[a[..., 3] == 0] = 0
    src = a.copy()
    for q in np.unique(a[a[..., 3] > 0][:, :3], axis=0):
        a[(src[..., :3] == q).all(-1) & (src[..., 3] > 0), :3] = pack_color(q)
    return a


def is_(a, c, tol=3):
    return (a[..., 3] > 0) & (np.abs(a[..., :3].astype(int) - c).max(-1) <= tol)


def remap(a, ramp):
    o = a.copy()
    for k, v in ramp.items():
        o[is_(a, k)] = v + (255,)
    return o


# ─── Formas ──────────────────────────────────────────────────────────────────

def curve(pts, n=6):
    """Catmull-Rom: suaviza uma lista de pontos."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = (np.array(q, float) for q in p[i - 1:i + 3])
        for t in np.arange(n) / n:
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out + [tuple(map(float, pts[-1]))]


def stroke(a, pts, radii, cols, smooth=True, cuts=(-0.25, 0.45), only=None, ss=4):
    """Traço que engrossa/afina (chifre, dedo, alga), em 3 tons: luz, meio, sombra."""
    if smooth:
        pts = curve(pts)
    radii = np.interp(np.linspace(0, 1, len(pts)), np.linspace(0, 1, len(radii)), radii)
    h, w = a.shape[:2]
    xs, ys, r = [p[0] for p in pts], [p[1] for p in pts], max(radii) + 2
    x0, x1 = max(0, int(min(xs) - r)), min(w, int(max(xs) + r) + 2)
    y0, y1 = max(0, int(min(ys) - r)), min(h, int(max(ys) + r) + 2)
    if x0 >= x1 or y0 >= y1:
        return
    yy, xx = np.mgrid[0:(y1 - y0) * ss, 0:(x1 - x0) * ss]
    X, Y = (xx + 0.5) / ss + x0, (yy + 0.5) / ss + y0
    best, side = np.full(X.shape, 1e9), np.zeros(X.shape)
    for i in range(len(pts) - 1):
        (ax, ay), (bx, by) = pts[i], pts[i + 1]
        ax, ay, bx, by = ax + 0.5, ay + 0.5, bx + 0.5, by + 0.5
        dx, dy = bx - ax, by - ay
        t = np.clip(((X - ax) * dx + (Y - ay) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
        px, py, rr = ax + t * dx, ay + t * dy, radii[i] + (radii[i + 1] - radii[i]) * t
        d = np.hypot(X - px, Y - py) - rr
        m = d < best
        best[m] = d[m]
        side[m] = (((X - px) * 0.6 + (Y - py) * 0.8) / np.maximum(rr, 0.01))[m]
    cell = lambda v: v.reshape(y1 - y0, ss, x1 - x0, ss).sum((1, 3))
    n = cell((best <= 0).astype(float))
    tone = np.digitize(cell(np.where(best <= 0, side, 0)) / np.maximum(n, 1), cuts)
    mask = n / ss ** 2 >= 0.45
    sub = a[y0:y1, x0:x1]
    if only is not None:
        mask &= only[y0:y1, x0:x1]
    for k, c in enumerate(cols):
        sub[mask & (tone == k)] = tuple(c) + (255,)


def scale3x(a):
    """EPX/Scale3x: aumenta 3x com a borda lisa, sem inventar cor."""
    h, w = a.shape[:2]
    v = (np.pad(a, ((1, 1), (1, 1), (0, 0)), mode="edge").astype(np.int64) * (1, 256, 65536, 16777216)).sum(-1)
    g = lambda dy, dx: v[1 + dy:h + 1 + dy, 1 + dx:w + 1 + dx]
    A, B_, C, D, E, F, G, H, I = (g(y, x) for y in (-1, 0, 1) for x in (-1, 0, 1))
    o, c = np.repeat(np.repeat(E, 3, 0), 3, 1), (B_ != H) & (D != F)
    for r, k, m, val in (
            (0, 0, D == B_, D), (0, 2, B_ == F, F), (2, 0, D == H, D), (2, 2, H == F, F),
            (0, 1, ((D == B_) & (E != C)) | ((B_ == F) & (E != A)), B_),
            (1, 0, ((D == B_) & (E != G)) | ((D == H) & (E != A)), D),
            (1, 2, ((B_ == F) & (E != I)) | ((H == F) & (E != C)), F),
            (2, 1, ((D == H) & (E != I)) | ((H == F) & (E != G)), H)):
        o[r::3, k::3] = np.where(c & m, val, o[r::3, k::3])
    return np.stack([(o >> s) & 255 for s in (0, 8, 16, 24)], -1).astype(np.uint8)


def enlarge(a, num, den):
    """Aumenta 3*num/den: Scale3x e depois a cor mais comum de cada célula (nada de borrar)."""
    b = scale3x(a)
    h, w = b.shape[0] * num // den, b.shape[1] * num // den
    keys = (b.astype(np.int64) * (1, 256, 65536, 16777216)).sum(-1)
    keys[b[..., 3] < 128] = 0
    s, o = den / num, np.zeros((h, w), np.int64)
    for y in range(h):
        ys = np.arange(int(y * s), math.ceil((y + 1) * s))
        wy = np.minimum((y + 1) * s, ys + 1) - np.maximum(y * s, ys)
        for x in range(w):
            xs = np.arange(int(x * s), math.ceil((x + 1) * s))
            wx = np.minimum((x + 1) * s, xs + 1) - np.maximum(x * s, xs)
            k, inv = np.unique(keys[np.ix_(ys, xs)], return_inverse=True)
            o[y, x] = k[np.bincount(inv.ravel(), np.outer(wy, wx).ravel()).argmax()]
    return np.stack([(o >> q) & 255 for q in (0, 8, 16, 24)], -1).astype(np.uint8)


def paste(dst, src, dx=0, dy=0, only=None):
    """Cola os pixels opacos de src, deslocados; `only` limita onde pode cair."""
    ys, xs = np.nonzero(src[..., 3])
    y, x = ys + int(round(dy)), xs + int(round(dx))
    ok = (y >= 0) & (y < dst.shape[0]) & (x >= 0) & (x < dst.shape[1])
    y, x, ys, xs = y[ok], x[ok], ys[ok], xs[ok]
    if only is not None:
        k = only[y, x]
        y, x, ys, xs = y[k], x[k], ys[k], xs[k]
    dst[y, x] = src[ys, xs]


def shift(a, dx, dy):
    o = np.zeros_like(a)
    paste(o, a, dx, dy)
    return o


def bottom(a):
    return int(np.nonzero((a[..., 3] > 0).any(1))[0][-1])


# Quadro = (Image, (pé_x, pé_y)), como em build_sprites
def fr(a, anchor):
    return Image.fromarray(to_pack(a.copy())), anchor


def hurt(base, back):
    """Dano: clarão + empurrão + inclinação (o mesmo dos outros monstros)."""
    return B.derive_hurt({"x": [base]}, "x", back)


# ─── Minotauro (chefe): images/boss/minotaur.png, 96x96, olha para a direita ──
# Linhas: 0 parado, 1 andar, 3 machadada, 8 dano, 9 morte; 6 (giro) empresta a juba
# de costas. Chifres maiores e a vista de costas são compostos aqui.

M_LINE, M_DARK, M_SHADE = (47, 47, 46), (61, 41, 36), (74, 34, 40)
M_RAMP = {
    (160, 96, 64): (168, 106, 75), (128, 64, 32): (124, 72, 66),                                  # pele
    (111, 72, 39): (109, 74, 65), (68, 49, 34): (77, 52, 46),                                     # cabo
    (152, 54, 54): (158, 69, 57), (126, 48, 48): (110, 39, 39),                                   # juba
    (40, 93, 170): (171, 146, 98), (45, 106, 197): (190, 176, 118),                               # saiote
    (37, 81, 144): (142, 102, 84), (47, 84, 137): (142, 102, 84),
    (255, 255, 255): (214, 217, 221), (212, 212, 215): (180, 190, 194), (176, 176, 176): (162, 142, 151),
    (146, 153, 164): (121, 132, 147), (126, 133, 144): (110, 120, 134), (80, 86, 93): (72, 76, 105),
    (218, 169, 53): (203, 154, 74), (192, 148, 45): (161, 110, 37)}                               # argola
BONE = ((226, 225, 182), (219, 204, 167), (180, 152, 122))
HORNS_FRONT = [([(46, 33), (42, 31), (39, 27), (40, 21)], (2.4, 2.3, 1.8, 0.7)),
               ([(56, 30), (60, 29), (63, 26), (62, 20)], (1.9, 1.9, 1.4, 0.6))]
HORNS_BACK = [([(43, 29), (39, 29), (36, 26), (37, 20)], (2.1, 2.1, 1.7, 0.7)),
              ([(52, 29), (56, 29), (59, 26), (58, 20)], (2.1, 2.1, 1.7, 0.7))]
M_FOOT = (46, 65)          # pé no quadro de 96 (o contorno que sai desce a peça 1 px)


class Minotaur:
    side = "right"
    body_height = 44

    def __init__(self):
        img = Image.open(os.path.join(ROOT, "images/boss/minotaur.png")).convert("RGBA")
        self.cell = lambda r, c: np.array(img.crop((c * 96, r * 96, c * 96 + 96, r * 96 + 96)))
        idle, spin = self.cell(0, 0), self.cell(6, 4)
        self.face = idle[26:44, 44:60].astype(int)
        # juba vista por trás (giro) e o braço de perto, recortados com o contorno
        zone = np.zeros((96, 96), bool)
        zone[22:51, 25:48] = True
        fill = nd.binary_fill_holes(zone & (is_(spin, (152, 54, 54)) | is_(spin, (126, 48, 48))))
        keep = nd.binary_dilation(fill, BOX3) & zone & (fill | is_(spin, M_LINE))
        self.mane = np.where(keep[..., None], spin, 0).astype(np.uint8)
        arm = np.zeros_like(idle)
        arm[33:55, 31:40] = idle[33:55, 31:40]
        arm[(arm[..., 0] > 140) & (arm[..., 1] < 60)] = 0
        self.arm, self.axe = arm, np.zeros_like(idle)
        self.axe[38:53, 58:82] = idle[38:53, 58:82]
        self.axe[46:53, 58:61] = 0

    def head(self, a):
        """Deslocamento da cabeça em relação ao quadro parado (casa o recorte do rosto)."""
        return min((np.abs(a[26 + y:44 + y, 44 + x:60 + x].astype(int) - self.face).sum(), x, y)
                   for y in range(-6, 24) for x in range(-8, 10))[1:]

    @staticmethod
    def split_fx(a):
        """Rastro do golpe: branco sem contorno, encostado no transparente."""
        white = is_(a, (255, 255, 255)) | is_(a, (212, 212, 215))
        lab, _ = nd.label(white)
        ids = np.unique(lab[white & nd.binary_dilation(a[..., 3] == 0)])
        m = np.isin(lab, ids[ids > 0])
        m &= m.sum() > 25
        body, fx = a.copy(), np.zeros_like(a)
        fx[m] = (192, 199, 207, 255)
        fx[m & is_(a, (255, 255, 255))] = (229, 229, 229, 255)
        body[m] = 0
        lab, n = nd.label(fx[..., 3] > 0, BOX3)         # respingos do fim do rastro
        for i in range(1, n + 1):
            if (lab == i).sum() < 9:
                fx[lab == i] = 0
        return body, fx

    def finish(self, a, dx, dy, horns, face, fx, behind):
        line = is_(a, M_LINE)
        # casco e boca têm 2 px ou mais: ficam escuros em vez de sumir com o contorno
        core = line[:-1, :-1] & line[1:, :-1] & line[:-1, 1:] & line[1:, 1:]
        thick = np.zeros_like(line)
        for y, x in ((0, 0), (1, 0), (0, 1), (1, 1)):
            thick[y:95 + y, x:95 + x] |= core
        zone = np.zeros_like(line)
        zone[58:] = True
        head = np.zeros_like(line)
        head[max(0, 30 + dy):40 + dy, 46 + dx:62 + dx] = True
        if face:
            zone[max(0, 36 + dy):44 + dy, 52 + dx:62 + dx] = True
        out = remap(a, M_RAMP)
        steel = is_(a, (255, 255, 255)) | is_(a, (212, 212, 215))
        if face:
            out[head & is_(a, (255, 255, 255))] = (245, 220, 149, 255)
            out[head & is_(a, (176, 176, 176))] = (203, 154, 74, 255)
            steel &= ~head
        out[line] = M_LINE + (255,)
        out[line & thick & zone] = M_DARK + (255,)
        o = np.array(deoutline.process(Image.fromarray(out), M_LINE, M_SHADE))
        blade = shift(np.where(steel[..., None], out, 0).astype(np.uint8), 0, 1)
        paste(o, blade, only=o[..., 3] > 0)             # o fio da lâmina é a luz: sem borda escura
        self.join(o, shift(np.where(line[..., None], a, 0).astype(np.uint8), 0, 1)[..., 3] > 0)
        h = np.zeros_like(o)
        for pts, rad in horns:
            stroke(h, [(x + dx, y + dy + 1) for x, y in pts], rad, BONE)
        paste(o, h, only=(o[..., 3] == 0) if behind else None)
        paste(o, fx, 0, 1, only=(o[..., 3] == 0) if behind else None)
        return fr(o, M_FOOT)

    @staticmethod
    def join(o, line):
        """Ponta do cabo que ficou solta sem o contorno: liga de novo ao corpo."""
        solid = o[..., 3] > 0
        lab, n = nd.label(solid, BOX3)
        size = nd.sum(solid, lab, range(1, n + 1))
        main = lab == 1 + int(np.argmax(size))
        for i in range(1, n + 1):
            part = lab == i
            if size[i - 1] > 40:
                continue
            gap = nd.binary_dilation(part, BOX3, 2) & nd.binary_dilation(main, BOX3, 2) & line & ~solid
            o[gap if gap.any() else part] = tuple(int(v) for v in o[part][:, :3].mean(0)) + (255,) if gap.any() else 0

    def front(self, r, c):
        a = self.cell(r, c)
        dx, dy = self.head(a)
        a, fx = self.split_fx(a)
        # chifres pequenos da arte: o de perto vira juba/pele, o de longe some
        for x0, w, rows in ((43, 5, 8), (55, 4, 5)):
            reg = a[26 + dy:26 + dy + rows, x0 + dx:x0 + dx + w]
            old = is_(reg, (255, 255, 255)) | is_(reg, (176, 176, 176)) | is_(reg, M_LINE)
            if x0 == 43:
                reg[:6][old[:6]], reg[6:][old[6:]] = (152, 54, 54, 255), (128, 64, 32, 255)
            else:
                reg[old] = 0
                reg[:, 0][old[:, 0]] = M_LINE + (255,)
        return self.finish(a, dx, dy, HORNS_FRONT, True, fx, False)

    def visage(self):
        """Rosto de frente: metade de perto (testa e olho) espelhada e o focinho inteiro no meio."""
        idle, o = self.cell(0, 0), np.zeros((96, 96, 4), np.uint8)
        half = idle[29:44, 46:54].copy()
        horn = is_(half, (255, 255, 255)) | is_(half, (176, 176, 176)) | is_(half, M_LINE)
        horn[5:] = False                                # abaixo disso é o olho
        half[horn] = (128, 64, 32, 255)
        half[:7, :2][horn[:7, :2]] = M_LINE + (255,)
        half[9:, 0] = half[12:, 1] = 0
        o[29:44, 40:48], o[29:44, 48:56] = half, half[:, ::-1]
        o[36:45, 43:52] = idle[36:45, 52:61]
        o[36:45, 43] = o[36:45, 51]
        return o

    def down(self, r, c, swing=0):
        """De frente: o corpo montado das costas com o rosto; swing = quadro do golpe para baixo."""
        fx = None
        if swing:
            arc = self.split_fx(self.cell(3, swing))[1]
            thin = np.zeros_like(arc)                   # de frente o arco aparece fino
            thin[:, 24:72] = np.where(arc[:, ::2, 3:] > 0, arc[:, ::2], arc[:, 1::2])
            fx = shift(thin, 0, 3) if swing < 6 else None
        return self.back(r, c, (0, 0), fx, True, swing)

    def rear(self, swing):
        """Golpe de costas: o machado e o rastro passam por trás dele."""
        arc = shift(self.split_fx(self.cell(3, swing))[1], 0, -6)
        return self.back(0, 0, (2, -4) if swing < 6 else (1, -2), arc)

    def back(self, r, c, axe=(0, 0), fx=None, face=False, swing=0):
        """De costas: juba por trás, os dois braços, pernas do quadro e o machado do lado de lá."""
        a = self.cell(r, c)
        dx, dy = self.head(a)
        a, _ = self.split_fx(a)
        raised, b = r == 3, np.zeros_like(a)
        if not raised and not swing:
            paste(b, self.axe, dx + axe[0], dy + axe[1])
        legs = a.copy()
        legs[:53 + dy] = 0
        legs[:, :31 + dx] = 0
        legs[:, 62 + dx:] = 0
        paste(b, legs)
        t = np.zeros_like(a)
        t[42:54, 40:54] = (160, 96, 64, 255)
        t[42:54, 46:48] = t[42:54, 52:54] = t[50:54, 40:42] = (128, 64, 32, 255)
        t[42:54, 39] = t[42:54, 54] = t[53, 40:54] = M_LINE + (255,)
        paste(b, t, dx, dy)
        paste(b, self.arm[:, ::-1], dx - 2, dy)
        if raised:
            up = a.copy()
            up[42:] = up[:, 42:] = 0
            wood = a.copy()
            wood[~(is_(a, (111, 72, 39)) | is_(a, (68, 49, 34)))] = 0
            wood[26:] = wood[:, 48:] = 0
            paste(b, self.mane, 12, 1)
            paste(b, up)
            paste(b, wood)
        else:
            paste(b, self.arm, dx, dy)
            paste(b, self.mane, 12 + dx, 1 + dy)
        if face:
            if raised:
                dx, dy = 0, 0
            paste(b, self.visage(), dx, dy)
            if swing:                                   # machado cravado no chão, na frente dele
                paste(b, np.rot90(self.axe[36:55, 56:84], -1).copy(), 38 + dx, 52)
            horns = [([(x + 7, y) for x, y in pts], rad) for pts, rad in HORNS_BACK]
            return self.finish(b, dx - 7, dy, horns, True, np.zeros_like(a) if fx is None else fx, False)
        return self.finish(b, dx, dy, HORNS_BACK, False, np.zeros_like(a) if fx is None else fx, True)

    def rows(self):
        step = [64 - 1 - bottom(self.cell(1, c)) for c in range(8)]       # andar: sempre um casco no chão
        ground = lambda f, n: B.fx_shift(f, 0, n)
        lean = lambda f, x, k=0: B.fx_lean(B.fx_shift(f, x, 0), k)
        arc = lambda c: shift(self.split_fx(self.cell(3, c))[1], 0, -16)
        out = []
        for d, idle, walk in (("right", [self.front(0, c) for c in range(5)], [self.front(1, c) for c in range(8)]),
                              ("up", [self.back(0, c) for c in range(5)], [self.back(1, c) for c in range(8)])):
            k = 3 if d == "right" else 0
            out += [(f"idle_{d}", idle, 6, True),
                    (f"walk_{d}", [ground(f, n) for f, n in zip(walk, step)], 9, True),
                    (f"run_{d}", [lean(f, 0, k) for f in walk], 13, True)]
        raise_, hit = self.front(3, 0), [self.front(3, c) for c in (1, 2, 3, 4, 6, 8)]
        out.append(("attack_right", [lean(raise_, 0), lean(raise_, -1, -1), lean(raise_, -2, -2), lean(raise_, -2, -2),
                                     lean(hit[0], 3), lean(hit[1], 3), lean(hit[2], 2), lean(hit[3], 1), hit[4], hit[5]], 10, False))
        raise_ = self.back(3, 0)
        out.append(("attack_up", [raise_, ground(raise_, 1), ground(raise_, 2), ground(raise_, 2)]
                    + [ground(self.back(0, 0, (2, -4), arc(c)), n) for c, n in ((1, -3), (2, -3), (3, -2), (4, -1))]
                    + [self.back(0, 0, (1, -2)), self.back(0, 0)], 10, False))
        out += [("hurt_right", hurt(self.front(8, 1), -1), 12, False), ("hurt_up", hurt(self.back(0, 0), -1), 12, False),
                ("death", [self.front(9, c) for c in range(6)], 8, False)]
        return out


# ─── Lobo de base (images/enemies/wolf.png, 48x48, olha para a esquerda) ─────
# Linhas: 0 frente, 1 lado, 2 costas (andar); 3 frente, 4 lado, 5 costas (golpe); 7 morte

PIX_LINE = (12, 15, 42)


class Quadruped:
    side = "left"
    pad = 22

    def __init__(self, path="images/enemies/wolf.png"):
        img = Image.open(os.path.join(ROOT, path)).convert("RGBA")
        self.cell = lambda r, c: np.array(img.crop((c * 48, r * 48, c * 48 + 48, r * 48 + 48)))
        self.ground = {r: max(bottom(self.cell(r, c)) for c in range(4 if r == 7 else 6)) for r in (0, 1, 2, 3, 4, 5, 7)}

    @staticmethod
    def cut_tail(a, view):
        """Tira a cauda do lobo; devolve a linha das costas (y) e o fim do corpo (x)."""
        a, s = a.copy(), a[..., 3] > 0
        if view == "left":
            y = int(np.median(np.where(s.any(0), s.argmax(0), 99)[23:27]))
            a[:y, 26:] = 0
            return a, y, int(np.nonzero((a[y:y + 3, :, 3] > 0).any(0))[0].max())
        if view == "down":
            y = int(np.nonzero(s.sum(1) >= 10)[0][0])
            a[:y] = 0
            return a, y, 0
        return a, int(np.nonzero(s.any(1))[0][0]), 0


# ─── Lacrau do deserto: lobo com carapaça em placas, pinças e cauda de ferrão ─

SHELL = [(46, 34, 47), (67, 52, 85), (105, 90, 126), (149, 126, 163)]     # costura, casco, claro, brilho
AMBER = [(110, 86, 52), (161, 110, 37), (203, 154, 74), (251, 185, 84)]


class Lacrau(Quadruped):
    body_height = 38
    K = 7 / 4
    RAMP = {(108, 129, 161): (67, 52, 85), (64, 82, 115): (142, 88, 41), (48, 56, 67): (110, 66, 50),
            (254, 225, 184): (219, 204, 167), (181, 89, 69): (127, 48, 49)}
    # cauda parada, a partir da garupa (px finais): lado, frente, costas
    TAIL = {"left": [(6, -6), (6, -14), (-1, -20), (-9, -18)], "down": [(3, -6), (5, -13), (2, -19), (-3, -16)],
            "up": [(1, -9), (3, -18), (2, -27), (-1, -34)]}
    COCK = {"left": [(8, -5), (11, -13), (6, -21), (-2, -23)], "down": [(3, -7), (4, -15), (2, -22), (0, -27)],
            "up": [(1, -7), (4, -14), (4, -20), (1, -25)]}
    LASH = {"left": [(0, -9), (-12, -18), (-26, -18), (-36, -9)], "down": [(6, -8), (9, 2), (5, 14), (0, 22)],
            "up": [(1, -14), (1, -26), (0, -38), (0, -46)]}

    def base(self, r, c, view):
        a, back, end = self.cut_tail(self.cell(r, c), view)
        a = remap(a, self.RAMP)
        if view != "left":                                  # patas claras do lobo: cor do corpo
            a[self.ground[r] - 6:][is_(a[self.ground[r] - 6:], (67, 52, 85))] = (142, 88, 41, 255)
        o = np.array(deoutline.process(Image.fromarray(enlarge(a, 7, 12)), PIX_LINE, (60, 34, 30)))
        o = np.pad(o, ((self.pad, 6), (self.pad, self.pad), (0, 0)))
        at = lambda x, y: (x * self.K + self.pad, y * self.K + self.pad + 1)
        return o, at, back, end, (24 * self.K + self.pad, (self.ground[r] + 1) * self.K + self.pad + 1)

    @staticmethod
    def pincer(o, x, y, ang, gap=0.35, flip=1):
        """Pinça: palma redonda e dois dedos curvos; `gap` abre."""
        ca, sa = math.cos(ang), math.sin(ang)
        f = lambda u, v: (x + u * ca - v * flip * sa, y + u * sa + v * flip * ca)
        dark, lit = (AMBER[2], AMBER[1], AMBER[0]), (AMBER[3], AMBER[2], AMBER[1])
        stroke(o, [f(1, 2.2), f(4.5, 3.8 + gap * 2), f(8.5, 1.6 + gap * 3)], (1.7, 1.4, 0.5), dark)
        stroke(o, [f(0, 0), f(2.5, 0)], (3.2, 3.0), lit)
        stroke(o, [f(1, -1.8), f(5, -3.8 - gap * 2), f(10, -1.0 - gap * 3)], (2.0, 1.7, 0.5), lit)

    @staticmethod
    def tail(o, pts):
        """Cauda em gomos com o ferrão na ponta; um fio escuro a separa do casco."""
        t = np.zeros_like(o)
        cp = curve(pts, 8)
        run = np.concatenate(([0], np.cumsum(np.hypot(*np.diff(np.array(cp), axis=0).T))))
        yy, xx = np.mgrid[0:o.shape[0], 0:o.shape[1]]
        d = 0.0
        while d <= run[-1]:
            x, y = cp[min(np.searchsorted(run, d), len(cp) - 1)]
            r = 3.4 - 1.2 * d / run[-1]
            m = (xx - x) ** 2 + (yy - y) ** 2 <= r * r + 0.3
            v = ((xx - x) * 0.55 + (yy - y) * 0.85) / r
            for c, lo, hi in ((SHELL[2], -9, -0.45), (SHELL[1], -0.45, 0.5), (SHELL[0], 0.5, 9)):
                t[m & (v >= lo) & (v < hi)] = c + (255,)
            d += r * 1.55
        (px, py), (ex, ey) = pts[-2], pts[-1]
        n = math.hypot(ex - px, ey - py)
        dx, dy = (ex - px) / n, (ey - py) / n
        stroke(t, [(ex, ey), (ex + dx * 3, ey + dy * 3), (ex + dx * 7.5, ey + dy * 7.5)], (3.1, 2.4, 0.4),
               (AMBER[3], AMBER[2], AMBER[1]), smooth=False)
        rim = nd.binary_dilation(t[..., 3] > 0) & (t[..., 3] == 0) & (o[..., 3] > 0)
        o[rim] = SHELL[0] + (255,)
        paste(o, t)

    @staticmethod
    def plates_side(o, x0, x1, n):
        """Placas seguindo o contorno das costas; cada aba passa 1 px da silhueta."""
        s = o[..., 3] > 0
        top = np.where(s.any(0), s.argmax(0), -1)
        wide = (x1 - x0) / n
        for x in range(int(x0), int(x1) + 1):
            if top[x] < 0:
                continue
            u = ((x - x0) / wide) % 1.0
            y0 = top[x] - (1 if 0.25 < u < 0.95 else 0)
            low = top[x] + 8 - int(3.6 * abs(u - 0.5))
            for y in range(y0, low + 1):
                q = ((x - x0 + (y - top[x]) * 0.35) / wide) % 1.0
                o[y, x] = (SHELL[0] if q < 0.14 or y == low else SHELL[3] if y == y0 and q < 0.7
                           else SHELL[2] if y <= y0 + 2 and q < 0.8 else SHELL[1]) + (255,)

    @staticmethod
    def plates_rows(o, y0, y1, n):
        """Placas vistas de frente/costas: arcos empilhados com aba dos dois lados."""
        s, high = o[..., 3] > 0, (y1 - y0) / n
        for y in range(max(0, int(y0)), int(y1) + 1):
            xs = np.nonzero(s[y])[0]
            if len(xs) == 0:
                continue
            u = ((y - y0) / high) % 1.0
            e = 1 if 0.3 < u < 0.9 else 0
            cx, hw = (xs[0] + xs[-1]) / 2, (xs[-1] - xs[0]) / 2 + 0.5 + e
            for x in range(xs[0] - e, xs[-1] + e + 1):
                q = ((y - y0 + ((x - cx) / hw) ** 2 * 2.4) / high) % 1.0
                lit = x < cx + hw * 0.45
                o[y, x] = (SHELL[0] if q < 0.16 else SHELL[3] if q < 0.32 and lit else SHELL[2] if q < 0.5 and lit else SHELL[1]) + (255,)

    @staticmethod
    def eye(o, x, y):
        x, y = int(round(x)), int(round(y))
        o[y, x:x + 2], o[y + 1, x:x + 2] = (251, 185, 84, 255), (171, 81, 36, 255)

    def pose(self, view, r, c, tail, claw=(0, 0), gap=0.35):
        o, at, back, end, foot = self.base(r, c, view)
        if view == "left":
            rx, ry = at(end - 1, back + 2)
            self.plates_side(o, at(18, 0)[0], rx + 2, 5)
            self.tail(o, [(rx - 1, ry)] + [(rx + x, ry + y) for x, y in tail])
            self.eye(o, *at(16.4, back + 3.4))
            hx, hy = at(15, back + 8)
            hx, hy = hx + claw[0], hy + claw[1]
            stroke(o, [(hx + 8 - claw[0], hy + 1), (hx + 4, hy + 6), (hx - 1, hy + 5)], (1.6, 1.4), (AMBER[2], AMBER[1], AMBER[0]))
            self.pincer(o, hx - 2, hy + 4, math.pi, gap, -1)
            return fr(o, foot)
        xs = np.nonzero(o[..., 3].any(0))[0]
        cx = (xs[0] + xs[-1]) / 2
        mirror = lambda q: np.roll(q[:, ::-1], int(round(2 * cx - (o.shape[1] - 1))), 1)
        q = np.zeros_like(o)
        if view == "down":
            yb = at(0, back)[1]
            self.plates_rows(o, yb, at(0, back + 7.5)[1], 3)
            t = o.copy()
            self.tail(t, [(cx, yb + 3)] + [(cx + x, yb + y) for x, y in tail])
            over = np.ones(o.shape[:2], bool)
            if tail[-1][1] < 0:                             # cauda em pé: a raiz fica atrás do corpo
                over[int(yb + 3):] = False
            o[over] = t[over]
            ye = at(0, back + 10.2)[1]
            self.eye(o, cx - 4, ye), self.eye(o, cx + 3, ye)
            ax, ay = cx - 9.5 - claw[0], ye + 6 + claw[1]
            stroke(q, [(cx - 7, ye - 3), (cx - 11, ye), (ax - 1, ay - 3)], (1.6, 1.3), (AMBER[2], AMBER[1], AMBER[0]))
            self.pincer(q, ax, ay - 1, math.pi / 2 + 0.25, gap)
            paste(o, q)
            paste(o, mirror(q))
            return fr(o, foot)
        yh, yr = at(0, back + 7)[1], at(0, back + 17)[1]
        ax, ay = cx - 11 - claw[0], yh - 5 + claw[1]
        stroke(q, [(cx - 6, yh + 5), (cx - 11, yh + 1), (ax, ay)], (1.6, 1.3), (AMBER[2], AMBER[1], AMBER[0]))
        self.pincer(q, ax, ay - 1, -math.pi / 2 - 0.2, gap, -1)
        paste(o, q, only=o[..., 3] == 0)
        paste(o, mirror(q), only=o[..., 3] == 0)
        self.plates_rows(o, at(0, back + 8.5)[1], yr, 4)
        self.tail(o, [(cx, yr - 2)] + [(cx + x, yr + y) for x, y in tail])
        return fr(o, foot)

    @staticmethod
    def sway(tail, k, n, amp=1.6):
        a = math.sin(2 * math.pi * k / n) * amp
        return [(x + a * (j + 1) / len(tail), y + abs(a) * 0.25 * (j + 1) / len(tail)) for j, (x, y) in enumerate(tail)]

    def rows(self):
        out = []
        for view, walk, atk in (("down", 0, 3), ("left", 1, 4), ("up", 2, 5)):
            rest, cock, lash = self.TAIL[view], self.COCK[view], self.LASH[view]
            idle = [B.fx_crouch(self.pose(view, atk, 0, self.sway(rest, k, 4, 1.4), (0, k % 2 * 0.5), 0.35 + 0.25 * (k == 2)), 1 if k in (1, 2) else 0)
                    for k in range(4)]
            legs = [self.pose(view, walk, c, self.sway(rest, c, 6), (math.sin(c * math.pi / 3), 0)) for c in range(6)]
            step = [round((self.ground[walk] - bottom(self.cell(walk, c))) * self.K) for c in range(6)]
            fast = [self.pose(view, walk, c, self.sway([(x * 1.1, y * 0.9) for x, y in rest], c, 6, 2.2), (-1, -1), 0.6) for c in range(6)]
            mid = [((x + p) / 2, (y + q) / 2 - 3) for (x, y), (p, q) in zip(cock, lash)]
            blow = [(cock, (0, 0), 0.5, 0), (cock, (-1, -1), 0.8, 0), (self.sway(cock, 1, 4, 2), (-1, -1), 1.0, 0), (mid, (0, 0), 1.0, 3),
                    (lash, (3, 1), 0.9, 4), (lash, (2, 1), 0.2, 4), (mid, (1, 0), 0.2, 5), (rest, (0, 0), 0.35, 5)]
            out += [(f"idle_{view}", idle, 5, True), (f"walk_{view}", [B.fx_shift(f, 0, n) for f, n in zip(legs, step)], 9, True),
                    (f"run_{view}", fast, 13, True),
                    (f"attack_{view}", [self.pose(view, atk, c, t, w, g) for t, w, g, c in blow], 10, False),
                    (f"hurt_{view}", hurt(self.pose(view, atk, 0, cock, (-2, 0), 0.9), 1 if view == "left" else 0), 12, False)]
        fall = [self.pose("left", 7, 0, self.COCK["left"], (0, 0), 0.8), self.pose("left", 7, 1, [(9, -3), (15, -7), (18, -13), (14, -18)], (0, 0), 0.8),
                self.pose("left", 7, 2, [(8, 0), (15, 1), (22, 1), (28, 0)], (-1, -4), 0.2), self.pose("left", 7, 3, [(8, 3), (15, 4), (22, 4), (28, 4)], (-1, -5), 0.1)]
        dust = [B.fx_dissolve(fall[3], f, n, 21 + i, (219, 204, 167)) for i, (f, n) in enumerate(((0.35, 2), (0.7, 5)))]
        return out + [("death", fall + dust, 8, False)]


# ─── Peso: corpo que afunda no apoio, ombro que balança, poeira ──────────────

def dust_sheet():
    """Fumaça da corrida do jogador (images/dash_smoke.png, quadros de 48x32) na cor de terra do pack."""
    img = np.array(Image.open(os.path.join(ROOT, "images/dash_smoke.png")).convert("RGBA"))
    img = remap(img, {(199, 207, 204): (203, 182, 148), (129, 151, 150): (166, 137, 108)})
    out = []
    for k in range(9):
        c = img[:, k * 48:k * 48 + 48].copy()
        out.append(c)
    return out


class Heavy:
    """Bicho grande: quadros prontos + deformação por linhas inteiras (nada de girar pixel)."""
    HIP, KNEE = 0, 0                    # quanto acima do pé: quadril e altura do ombro
    dust = None

    def load_dust(self):
        self.dust = dust_sheet()

    def heavy(self, a, foot, sink=0, sway=0, lean=0):
        """sink: corpo desce e a perna dobra (some linha da perna); sway: ombro para o lado,
        cabeça acompanha pela metade; lean: tronco inclina (o topo anda mais)."""
        fy, o = foot[1], np.zeros_like(a)
        hip = fy - self.HIP
        leg = list(range(hip, fy))
        for i in range(min(sink, len(leg) - 3)):        # tira linhas espalhadas da coxa para o pé
            leg.pop(int((i * 2.6 + 1) % len(leg)))
        rows = [(y + sink, y) for y in range(hip)] + [(fy - len(leg) + i, y) for i, y in enumerate(leg)] + [(y, y) for y in range(fy, a.shape[0])]
        if sink < 0:                                    # estica: repete linha da coxa
            rows = [(y + sink, y) for y in range(hip)] + [(hip + sink + i, hip) for i in range(-sink)] + [(y, y) for y in range(hip, a.shape[0])]
        sh = self.SHOULDER
        for to, y in rows:
            if not 0 <= to < a.shape[0]:
                continue
            up = max(0.0, (hip - y) / (sh - self.HIP))  # 0 no quadril, 1 no ombro
            dx = sway * (up if up <= 1 else 1 - 0.5 * min(up - 1, 1)) + lean * min(up, 1.6)
            dx = int(round(dx))
            src = a[y]
            o[to, max(0, dx):a.shape[1] + min(0, dx)] = src[max(0, -dx):a.shape[1] - max(0, dx)]
        return o

    def puff(self, o, x, y, k, small=False):
        """Duas nuvens de poeira saindo de (x, y); k = idade."""
        if k >= 7:
            return
        c = self.dust[k]
        ox, oy = 44, 31                                 # base da nuvem no quadro
        if small:
            c = c[1::2, ::2]
            ox, oy = ox // 2, oy // 2
        paste(o, c, x - ox, y - oy)
        c = c[:, ::-1]
        paste(o, c, x - (c.shape[1] - 1 - ox), y - oy)


class BigMinotaur(Heavy):
    """O Minotauro acima em 1,5x (Scale3x e metade): 66 px até a testa, chefe pesado."""
    side, body_height, HIP, SHOULDER = "right", 66, 15, 40
    FOOT = (100, 115)

    def __init__(self):
        self.m, self.memo = Minotaur(), {}
        self.load_dust()

    def big(self, key):
        if key not in self.memo:
            kind, *args = key
            img, foot = getattr(self.m, kind)(*args)
            b = enlarge(np.array(img), 1, 2)
            o = np.zeros((160, 220, 4), np.uint8)
            paste(o, b, self.FOOT[0] - round(foot[0] * 1.5), self.FOOT[1] - round(foot[1] * 1.5))
            self.memo[key] = o
        return self.memo[key].copy()

    def f(self, key, sink=0, sway=0, lean=0, puffs=(), behind=False, dy=0):
        a = self.big(key)
        if dy:
            a = shift(a, 0, dy)
        o = self.heavy(a, self.FOOT, sink, sway, lean)
        if behind:
            body, o = o, np.zeros_like(o)
        for x, y, k, small in puffs:
            self.puff(o, self.FOOT[0] + x, self.FOOT[1] + y, k, small)
        if behind:
            paste(o, body)
        return fr(o, self.FOOT)

    def rows(self):
        F, out = self.f, []
        low = [64 - 1 - bottom(self.m.cell(1, c)) for c in range(8)]
        view = {"down": "down", "right": "front", "up": "back"}
        for d, v in view.items():
            idle = [F((v, 0, c), s) for c, s in ((0, 0), (1, 0), (2, 1), (3, 2), (4, 1))]
            out.append((f"idle_{d}", idle, 5, True, {"times": [2, 1, 1.5, 1.5, 1]}))
            ln = 1 if d == "right" else 0
            foot = {"down": (-9, 9), "up": (-9, 9), "right": (8, -4)}[d]

            def walk(e, L):
                w = lambda c, s, sw, p=(): F((v, 1, c), s, sw, L, p, dy=round(low[c] * 1.5))
                return [w(0, 1, -1 - e), w(1, -1, -2 - e), w(2, 0, 0), w(2, 4, 2 + e, [(foot[0], 0, 2, True)]), w(3, 2, 2 + e, [(foot[0], 0, 4, True)]),
                        w(4, 1, 1 + e), w(5, -1, 2 + e), w(6, 0, 0), w(6, 4, -2 - e, [(foot[1], 0, 2, True)]), w(7, 2, -2 - e, [(foot[1], 0, 4, True)])]
            t = {"times": [1, 1.4, 0.7, 1.5, 1] * 2}
            out.append((f"walk_{d}", walk(0, ln), 8, True, t))
            out.append((f"run_{d}", walk(1, ln * 4), 12, True, t))
            b = {"down": 0, "right": -5, "up": 0}[d]
            tip = {"down": (-2, 14), "right": (46, 6), "up": (34, -14)}[d]
            up, bh = (v, 3, 0), d == "up"
            boom = lambda k: [(tip[0], tip[1], k, False)]
            hit = {"right": [(v, 3, 1), (v, 3, 3), (v, 3, 4), (v, 3, 6), (v, 3, 8)],
                   "down": [(v, 0, 0, 1), (v, 0, 0, 3), (v, 0, 0, 6), (v, 0, 0, 6), (v, 0, 0)],
                   "up": [("rear", 1), ("rear", 3), ("rear", 6), ("rear", 6), (v, 0, 0)]}[d]
            fw = -b
            out.append((f"attack_{d}", [
                F((v, 0, 0), 2), F(up, 0, 0, b // 3), F(up, 2, 0, b), F(up, 5, 0, b), F(up, -2, 0, b // 3),
                F(hit[0], 1, 0, fw), F(hit[1], 6, 0, fw, boom(1), bh), F(hit[2], 6, 0, fw, boom(3), bh),
                F(hit[3], 4, 0, fw // 2, boom(5), bh), F(hit[4], 1)],
                10, False, {"times": [1, 1.5, 2, 3.5, 0.8, 0.5, 1.5, 2, 2.2, 1.5], "hit": 6}))
            h = -2 if d == "right" else 0
            out.append((f"hurt_{d}", [B.fx_flash(F((v, 0, 0), 2, 0, h), 0.4), F((v, 0, 0), 4, 0, h), F((v, 0, 0), 2, 0, h // 2), F((v, 0, 0), 1)], 12, False, {}))
        D = lambda c, p=(): F(("front", 9, c), 0, 0, 0, p)
        boom = lambda k: [(-22, 0, k, False), (26, 0, k, False)]
        end, tint = D(5), (168, 106, 75)
        out.append(("death", [B.fx_flash(D(0), 0.4), D(0), D(1), D(2), D(3, boom(1)), D(4, boom(3)), D(5, boom(5)),
                              B.fx_dissolve(end, 0.35, 2, 3, tint), B.fx_dissolve(end, 0.65, 5, 4, tint), B.fx_dissolve(end, 0.9, 9, 5, tint)],
                    9, False, {"times": [1, 1.5, 2, 1, 1, 1.5, 4, 1, 1, 1]}))
        return out


# ─── Goblins (Goblin Pack #1, assets_src/goblin/strips) ──────────────────────
# A fonte só olha para a direita, com pontilhado e muitas cores. Aqui: cor chapada
# (2-3 tons por material), 2/3 do tamanho no bando (menor que o humano), 1:1 nos
# chefes, e cabeça de frente/costas montada espelhando a metade da própria cabeça.

G_MAT = {                                        # cor da fonte -> (material, tom 0 luz .. 2 sombra)
    "pele": (((143, 152, 122), (176, 175, 135), (131, 128, 114), (183, 177, 150), (154, 140, 124)),
             ((111, 121, 88), (119, 129, 96), (116, 124, 95), (126, 103, 94)), ((70, 75, 54), (53, 49, 38), (67, 62, 49), (50, 37, 32), (86, 86, 85))),
    "orelha": (((191, 127, 100), (186, 97, 86)), ((154, 104, 84), (108, 66, 72), (154, 76, 76)), ()),
    "pano": (((150, 66, 83), (140, 63, 93), (176, 48, 92), (84, 126, 100), (162, 75, 111)),
             ((87, 41, 75), (115, 39, 92), (117, 60, 84), (55, 78, 74), (69, 41, 63)), ((62, 35, 71), (49, 54, 56))),
    "capa": (((161, 62, 52),), ((127, 48, 49),), ((110, 39, 39),)),
    "ferro": (((126, 126, 143), (127, 112, 138), (194, 194, 209), (199, 220, 208)), ((98, 85, 101), (96, 96, 112), (105, 79, 98)), ((62, 53, 70), (52, 39, 48), (46, 34, 47))),
    "madeira": (((107, 80, 91),), ((87, 64, 79),), ()),
    "couro": (((255, 145, 102), (255, 181, 112)), ((235, 86, 75),), ()),
    "olho": (((218, 209, 112),), (), ()), "dente": (((226, 225, 182), (219, 204, 167)), (), ()),
    "la": (((255, 255, 235), (229, 229, 229)), ((156, 156, 156),), ()), "fio": (((255, 255, 255),), (), ()),
    "veneno": (((145, 219, 105),), (), ())}
G_BASE = {"pele": ((150, 158, 96), (116, 124, 72), (82, 87, 38)), "orelha": ((191, 127, 100), (148, 98, 87)) * 2,
          "ferro": ((126, 126, 143), (96, 96, 112), (62, 53, 63)), "madeira": ((131, 96, 66), (97, 65, 60)) * 2,
          "couro": ((157, 115, 99), (109, 74, 65)) * 2, "olho": ((245, 220, 149),) * 3, "dente": ((226, 225, 182),) * 3,
          "la": ((219, 204, 167), (180, 152, 122)) * 2, "fio": ((214, 217, 221),) * 3, "veneno": ((131, 164, 72),) * 3,
          "capa": ((158, 69, 57), (127, 48, 49), (97, 52, 49))}


def turned(a, ang, foot):
    """Gira em volta do pé: Scale3x, giro sem mistura e a amostra do meio de cada 3x3."""
    b, (h, w) = scale3x(a), a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    c, s = math.cos(ang), math.sin(ang)
    dx, dy = xx - foot[0], yy - foot[1]
    x, y = (dx * c + dy * s + foot[0]) * 3 + 1, (-dx * s + dy * c + foot[1]) * 3 + 1
    x, y = np.round(x).astype(int), np.round(y).astype(int)
    ok = (x >= 0) & (y >= 0) & (x < w * 3) & (y < h * 3)
    o = np.zeros_like(a)
    o[ok] = b[y[ok], x[ok]]
    return o


def fall(frame, tint, seed, big=False):
    """Morte: clarão, perde o equilíbrio, cai de costas, levanta poeira, some."""
    img, (ax, ay) = frame
    pad = 60
    a = np.zeros((img.height + 2 * pad, img.width + 2 * pad, 4), np.uint8)
    a[pad:-pad, pad:-pad] = np.array(img)
    f = (int(round(ax)) + pad, int(round(ay)) + pad)
    dust = Heavy()
    dust.load_dust()

    def pose(ang, k=None):
        o = turned(a, math.radians(ang), f)
        o = shift(o, 0, min(0, f[1] + 1 - bottom(o)))
        if k is not None:
            xs = np.nonzero(o[..., 3].any(0))[0]
            dust.puff(o, int(xs.mean()), f[1] + 3, k, not big)
        return fr(o, f)
    down = pose(90)
    return ([B.fx_flash(pose(8), 0.4), pose(14), pose(38), pose(90, 1), pose(90, 3), pose(90, 5), down,
             B.fx_dissolve(down, 0.35, 2, seed, tint), B.fx_dissolve(down, 0.65, 5, seed + 1, tint), B.fx_dissolve(down, 0.9, 9, seed + 2, tint)],
            9, False, {"times": [1, 1, 0.8, 1, 1, 1, 3, 1, 1, 1]})


def recoil(base, d, back=1):
    """Dano em qualquer direção: clarão, empurrão para trás e volta."""
    x, y = {"left": (back, 0), "right": (-back, 0), "down": (0, -1), "up": (0, 1)}[d]
    lean = 2 * x
    p = lambda k, l: B.fx_lean(B.fx_shift(base, 2 * x * k, 2 * y * k), l)
    return [B.fx_flash(p(1, 0), 0.4), p(1, lean), p(1, lean // 2), base], 12, False


class Goblin:
    side = "left"
    # id: (quadro, n, pano luz/meio/sombra, olho de perto (x,y), linha da barra, fração do tamanho)
    KIND = {
        "goblin_warrior": ((70, 39), 10, ((158, 69, 57), (127, 48, 49), (95, 51, 48)), (23, 11), 33, (2, 9)),
        "goblin_hunter": ((53, 42), 17, ((142, 102, 84), (108, 76, 63), (77, 52, 46)), (18, 14), 36, (2, 9)),
        "goblin_rogue": ((58, 44), 14, ((105, 90, 126), (67, 52, 85), (46, 34, 47)), (24, 16), 38, (2, 9)),
        "goblin_poison": ((58, 44), 14, ((84, 126, 100), (61, 90, 82), (44, 64, 63)), (24, 16), 38, (2, 9)),
        "goblin_barbarian": ((80, 54), 10, ((142, 102, 84), (108, 76, 63), (77, 52, 46)), (36, 27), 48, None),
        "goblin_king": ((82, 65), 18, ((158, 69, 57), (127, 48, 49), (97, 52, 49)), (29, 38), 62, None)}

    def __init__(self, gid):
        self.size, self.n, pano, self.eye, self.hem, self.frac = self.KIND[gid]
        self.gid, self.boss = gid, self.KIND[gid][5] is None
        self.pal = dict(G_BASE, pano=pano)
        if self.boss:                                   # lâmina escura sumia no chão da mina
            self.pal["ferro"] = ((162, 163, 172), (121, 132, 147), (96, 96, 112))
        self.names = list(G_MAT)
        self.lut = {c: (i + 1) * 4 + t for i, m in enumerate(self.names) for t, cs in enumerate(G_MAT[m]) for c in cs}
        img = Image.open(os.path.join(ROOT, f"assets_src/goblin/strips/{gid}.png")).convert("RGBA")
        w, h = self.size
        self.code = lambda k: self.flat(self.index(np.array(img.crop((k * w, 0, k * w + w, h)))))
        self.body_height = 37 if self.boss else 26

    def index(self, a):
        o = np.zeros(a.shape[:2], int)
        for c, v in self.lut.items():
            o[is_(a, c, 0)] = v
        o[(a[..., 3] > 0) & (o == 0)] = self.lut[(87, 41, 75)]
        # rastro do golpe: mancha grande de uma cor só
        if self.gid == "goblin_hunter":                 # corda e penas do arco são fio claro
            o[is_(a, (194, 194, 209), 0)] = (self.names.index("fio") + 1) * 4
        for c in ((255, 255, 255), (98, 85, 101), (145, 219, 105)):
            lab, n = nd.label(is_(a, c, 0))
            for i in range(1, n + 1):
                if (lab == i).sum() > 45:
                    o[lab == i] = -1
        return o

    def flat(self, o):
        """Tira o pontilhado: dentro do mesmo material vale o tom da maioria em volta."""
        mat = o // 4
        for m in (self.names.index("pano") + 1, self.names.index("pele") + 1, self.names.index("capa") + 1):
            zone = mat == m
            for _ in range(2):
                votes = np.stack([nd.convolve((zone & (o % 4 == t)).astype(float), np.array([[1, 1, 1], [1, 1.5, 1], [1, 1, 1]]), mode="constant") for t in range(3)])
                o = np.where(zone, m * 4 + votes.argmax(0), o)
        return o

    def is_mat(self, o, *names):
        return np.isin(o // 4, [self.names.index(m) + 1 for m in names]) & (o > 0)

    def head(self, o, view):
        """Cabeça de frente: a metade de perto (orelha, capuz, olho) espelhada no meio do rosto."""
        ex, ey = self.eye
        if not self.boss:
            return self.hood(o, view), 0
        axis, y1, wide = ex + 3, ey + (8 if self.boss else 7), 2 if self.boss else 4
        h = np.zeros_like(o)
        x0 = max(0, ex - 14)
        h[:y1, x0:axis + 1] = o[:y1, x0:axis + 1]
        if self.boss:                                   # a lâmina no ombro não é cabeça
            h[~self.is_mat(h, "pele", "orelha", "olho", "dente")] = 0
        else:
            h[self.is_mat(h, "ferro", "madeira", "fio", "la")] = 0
        lab, n = nd.label(h != 0, BOX3)
        h[lab != 1 + int(np.argmax(nd.sum(h != 0, lab, range(1, n + 1))))] = 0
        cut = list(range(ex - 4 - wide, ex - 4)) if not self.boss else [ex - 5, ex - 4]
        half = np.delete(h, cut, 1)[:, :axis + 1 - len(cut)]
        full = np.concatenate([half, half[:, ::-1][:, 1:]], 1)
        if view == "up":                                # costas = sem rosto
            fill = "pele" if self.boss else "pano"
            c = full.shape[1] // 2
            face = self.is_mat(full, "pele", "olho", "dente") if not self.boss else self.is_mat(full, "olho", "dente") | (full == 4 + 2)
            yy, xx = np.mgrid[0:full.shape[0], 0:full.shape[1]]
            if self.boss:                               # cicatriz não aparece na nuca
                face |= self.is_mat(full, "orelha") & (abs(xx - c) < 7)
            full[face] = ((self.names.index(fill) + 1) * 4 + np.where(xx > c + 3, 1, 0) + (yy > ey + 3))[face].clip(0, None)
            full = self.flat(full)
        return full, len(cut)

    def hood(self, o, view):
        """Capuz de frente/costas: cúpula redonda, rosto da fonte espelhado e a orelha da fonte nos dois lados."""
        ex, ey = self.eye
        pano, box = (self.names.index("pano") + 1) * 4, (slice(ey - 9, ey - 2), slice(max(0, ex - 12), ex - 1))
        ear = np.where(self.is_mat(o, "pele", "orelha"), o, 0)[box]
        lab, n = nd.label(ear != 0, BOX3)
        ear[lab != 1 + int(np.argmax(nd.sum(ear != 0, lab, range(1, n + 1))))] = 0
        ear = ear[:, (ear != 0).any(0)]
        rx, H, c = 9, 18, 9 + ear.shape[1]               # cúpula de 19 px, topo em ey-10
        yy, xx = np.mgrid[0:H, 0:2 * c + 1]
        dome = np.where(yy < 10, ((xx - c) / (rx + 0.4)) ** 2 + ((yy - 10) / 10.4) ** 2 <= 1, abs(xx - c) <= rx - (yy > 14) - (yy > 16))
        d = (xx - c) * 0.8 + (yy - 8) * 0.6
        out = np.where(dome, pano + np.where(d < -1, 0, np.where(d < 6, 1, 2)), 0)
        if view == "down":
            half = o[ey - 5:ey + 8, ex - 3:ex + 4].copy()    # rosto: do canto do olho ao meio
            half[~self.is_mat(half, "pele", "olho", "dente", "orelha", "pano")] = 0
            face = np.concatenate([half, half[:, ::-1][:, 1:]], 1)
            keep = nd.binary_fill_holes(self.is_mat(face, "pele", "olho", "dente", "orelha"))
            out[5:18, c - 6:c + 7][keep & (face != 0)] = face[keep & (face != 0)]
        else:
            out[(yy > 9) & (xx == c) & dome] = pano + 2       # costura do capuz
            out[(yy == H - 1) & dome] = pano + 2
        for side in (0, 1):
            e = ear if side == 0 else ear[:, ::-1]
            if view == "up":
                e = np.where(e != 0, (self.names.index("pele") + 1) * 4 + side, 0)
            x = 2 if side == 0 else 2 * c + 1 - 2 - ear.shape[1]
            sub = out[3:3 + ear.shape[0], x:x + ear.shape[1]]
            sub[e != 0] = e[e != 0]
        full = np.zeros((o.shape[0], 2 * c + 1), int)
        full[ey - 10:ey + 8] = out
        return full

    PAD = 48
    # golpe de lado: quadros da fonte; "mira": (quadro limpo, quadro do rastro) para girar a arma nas outras vistas
    HIT = {"goblin_warrior": ([6, 6, 7, 8, 9, 0], {2: (9, 7), 3: (9, 8), 4: (9, None)}, [1.5, 2.5, 0.5, 1, 2, 1.5]),
           "goblin_hunter": ([11, 12, 13, 14, 16, 0], {0: (11, None), 1: (12, None), 2: (13, None), 3: (14, None), 4: (16, None)}, [1.5, 1.5, 3, 1, 1.5, 1]),
           "goblin_rogue": ([6, 7, 8, 9, 10, 0], {2: (10, 8), 3: (10, 9), 4: (10, None)}, [1.5, 2.5, 0.5, 1, 2, 1.5]),
           "goblin_barbarian": ([6, 6, 7, 8, 9, 0], {2: (9, 7), 3: (9, 8), 4: (9, None)}, [1.5, 3, 0.5, 1, 2, 1.5]),
           "goblin_king": ([6, 8, 9, 10, 11, 0], {2: (11, 9), 3: (11, 10), 4: (11, None)}, [2.5, 2, 0.5, 1, 2, 1.5])}
    HIT["goblin_poison"] = HIT["goblin_rogue"]

    def wide(self, k):
        """Quadro da fonte com folga em volta; o caçador perde os borrões da corda."""
        o = self.code(k)
        if self.gid == "goblin_hunter" and k == 14:
            fio, nxt = o == (self.names.index("fio") + 1) * 4, self.code(16)
            blur = nd.binary_dilation(nd.binary_opening(fio, np.ones((3, 3))), iterations=2) & fio
            line = blur & ~np.roll(blur, -1, 1)
            o = np.where(blur & ~line | (o == -1), nxt, o)
        return np.pad(o, self.PAD)

    def look(self, o):
        """Onde está a cabeça neste quadro, em relação ao parado."""
        ex, ey = self.eye
        t = self.code(0)[ey - 9:ey + 4, max(0, ex - 6):ex + 7]
        H, W, best = t.shape[0], t.shape[1], (1e9, 0, 0)
        y0, x0 = ey - 9 + self.PAD, max(0, ex - 6) + self.PAD
        for dy in range(-14, 26):
            for dx in range(-22, 30):
                s = ((o[y0 + dy:y0 + dy + H, x0 + dx:x0 + dx + W] != t) & (t != 0)).sum()
                if s < best[0]:
                    best = (s, dx, dy)
        return best[1:]

    def turn(self, o, view, at=None, whole=False):
        """Corpo do quadro com a cabeça de frente ou de costas (costas = corpo espelhado)."""
        moved = at is not None
        at = at or (0, 0)
        ex, ey = self.eye[0] + self.PAD + at[0], self.eye[1] + self.PAD + at[1]
        head, _ = self.head(self.code(0), view)
        o = o.copy()
        zone = np.zeros(o.shape, bool)
        zone[ey - 11 if moved else 0:ey + (8 if self.boss else 7), ex - 14:ex + 12] = True
        if moved and not self.boss:                     # abaixo da orelha o braço erguido continua ligado
            zone[ey - 2:, :ex - 9] = False
            zone[ey - 11:ey + 4, ex + 12:ex + 17] = self.is_mat(o, "pano", "orelha", "pele")[ey - 11:ey + 4, ex + 12:ex + 17]
        keep = self.is_mat(o, "ferro", "madeira", "la") if self.boss else self.is_mat(o, "madeira", "ferro", "veneno") if moved else self.is_mat(o, "madeira")
        o[zone & ~keep] = 0
        if self.boss:                                   # atrás da cabeça só aparece a lâmina larga
            iron = self.is_mat(o, "ferro") & zone
            o[iron & ~nd.binary_dilation(nd.binary_opening(iron, np.ones((4, 4))), BOX3, iterations=3)] = 0
        hem = self.hem + self.PAD
        if moved:
            cx = ex + 2
        else:
            xs = np.nonzero((o[ey + 9:hem] > 0).sum(0) > (hem - ey - 9) * 0.6)[0]
            cx = (xs[0] + xs[-1]) // 2 if len(xs) else ex + 2
        if view == "up":
            o, cx = o[:, ::-1].copy(), o.shape[1] - 1 - cx
        h = head[self.eye[1] - 11 if self.eye[1] > 11 else 0:]
        top = ey - min(11, self.eye[1])
        h = h[:min(h.shape[0], 11 + 9)]
        sub = o[top:top + h.shape[0], cx - h.shape[1] // 2:cx - h.shape[1] // 2 + h.shape[1]]
        sub[h != 0] = h[h != 0]
        if self.boss:                                   # pescoço
            neck = o[ey + 5:ey + 12, cx - 4:cx + 5]
            neck[neck == 0] = (self.names.index("pele") + 1) * 4 + 2
        return o

    def aim(self, clean, blur, view):
        """Golpe para a frente ou para trás. Lança e lâmina giram 90 graus (3/4 de cima encurta), o arco de
        flecha fica quase de perfil, o corte de cima para baixo fica fino e o giro das adagas não muda."""
        o = self.wide(clean)
        at = self.look(o)
        ex, ey = self.eye[0] + self.PAD + at[0], self.eye[1] + self.PAD + at[1]
        yy, xx = np.mgrid[0:o.shape[0], 0:o.shape[1]]
        front, W = view == "down", o.shape[1]
        cx = ex + 2 if front else W - 1 - (ex + 2)
        fx = self.wide(blur) == -1 if blur is not None else np.zeros(o.shape, bool)
        spin, bow = self.gid in ("goblin_rogue", "goblin_poison"), self.gid == "goblin_hunter"
        if spin:                                        # giro das adagas: igual visto de qualquer lado
            body = self.turn(np.where(o == -1, 0, o), view, at)
            fx = fx if front else fx[:, ::-1]
            return np.where(fx & ((yy > ey + 6) if front else (body == 0)), -1, body)
        if bow:
            arms = self.is_mat(o, "madeira", "ferro", "fio") & (xx > ex - 8)
            gone = arms | (o == -1) | (o > 0) & (xx > ex + 12) | self.is_mat(o, "madeira") & (xx <= ex - 8)
        else:
            arms = (o > 0) & (xx > ex + 9) if not self.boss else (o > 0) & (xx > ex + 14)
            gone = arms | (o == -1) | (self.is_mat(o, "ferro") & (xx > ex + 7) & (yy > ey + 3) if self.boss else False)
        lab, n = nd.label(arms, BOX3)
        for i in range(1, n + 1):
            if (lab == i).sum() < 5:
                arms[lab == i] = False
        near = nd.distance_transform_edt(gone, return_indices=True)[1]
        inside = nd.binary_erosion(nd.binary_closing(o > 0, iterations=2), iterations=1) & (xx <= ex + 9)
        body = self.turn(np.where(gone, np.where(inside, o[near[0], near[1]], 0), o), view, at)
        gun = np.zeros_like(o)

        def put(mask, code, X, Y):
            X, Y = np.round(X).astype(int), np.round(Y).astype(int)
            ok = (X >= 0) & (Y >= 0) & (X < W) & (Y < o.shape[0])
            gun[Y[ok], X[ok]] = code[mask][ok]
        ys, xs = np.nonzero(arms)
        if bow:
            mx = ex + 6
            o = np.where(self.is_mat(o, "fio"), (self.names.index("ferro") + 1) * 4, o)     # corda fina, sem brilho
            if front:
                put(arms, o, cx + 7 + (xs - mx) * 0.35, ys + 3 + (xs - mx) * 0.15)
            else:
                put(arms, o, cx - 9 - (xs - mx) * 0.35, ys - 4 - (xs - mx) * 0.15)
        else:
            u0, py = xs.min(), np.median(ys[xs <= xs.min() + 4])
            f = 0.75 if front else 1.0
            y0 = ey + (11 if not self.boss else 12) if front else ey - (0 if not self.boss else 4)
            fy, fx_ = np.nonzero(fx & ~arms)
            if self.boss:                               # corte de cima para baixo: arco fino
                m = fx & ~arms
                if front:
                    put(m, np.full_like(o, -1), cx + 4 + (fx_ - ex) * 0.4, fy + 10)
                else:
                    put(m, np.full_like(o, -1), cx - 4 - (fx_ - ex) * 0.4, fy - 10)
            else:
                d = 1 if front else -1
                m = fx & (xx > ex + 9)
                fy, fx_ = np.nonzero(m)
                put(m, np.full_like(o, -1), cx - d * (fy - py), y0 + d * (fx_ - u0) * f)
            d = 1 if front else -1
            put(arms, o, cx - d * (ys - py), y0 + d * (xs - u0) * f)
            if not self.boss:                           # lâmina de 1 px sumiria na redução
                for q in (1, -1, 1, -1):
                    side = np.roll(gun, q, 1)
                    gun = np.where((gun == 0) & (side != 0) & (((q == 1) & (np.roll(side, 1, 1) <= 0)) | (side == -1)), side, gun)
                gun = np.where((gun == 0) & (np.roll(gun, 1, 0) > 0) & (np.roll(gun, -2, 0) > 0), np.roll(gun, 1, 0), gun)
            if self.boss:
                gun = np.where((gun == 0) & nd.binary_closing(gun == -1, iterations=2), -1, gun)
        return np.where(gun != 0, gun, body) if front else np.where(body > 0, body, gun)

    LEGS = [((3, 0), (1, 0)), ((2, 0), (3, -1)), ((0, 0), (2, -2)), ((0, 3), (0, 1)), ((0, 2), (-1, 3)), ((0, 0), (-2, 2))]

    def step(self, o, k, mid0, run=False):
        """Passo de 6 quadros: perna levanta, avança e apoia, uma de cada vez; a túnica comprida balança."""
        o, y = o.copy(), self.hem + self.PAD
        if self.gid == "goblin_king":
            amp, top = 3 * math.sin(k * math.pi / 3), y - 18
            for r in range(top, o.shape[0]):
                o[r] = np.roll(o[r], int(round(amp * min(1, (r - top) / 18))))
        legs = o[y:].copy()
        cols = np.arange(o.shape[1])
        xs = np.nonzero((legs != 0).any(0) & (cols > mid0 - 14) & (cols < mid0 + 14))[0]
        if len(xs) == 0:
            return o
        mid = int(round((xs[0] + xs[-1]) / 2))
        o[y:, xs[0]:xs[-1] + 1] = 0
        (la, lb), (da, db) = self.LEGS[k]
        for side, lift, dx in ((slice(xs[0], mid + 1), la, da), (slice(mid + 1, xs[-1] + 1), lb, db)):
            leg = np.zeros_like(legs)
            leg[:, side] = legs[:, side]
            leg = np.roll(leg, dx + (int(np.sign(dx)) if run else 0), 1)
            if lift:
                leg = np.concatenate([leg[lift:], np.zeros_like(leg[:lift])])
            o[y:][leg != 0] = leg[leg != 0]
        return o

    def paint(self, o, foot):
        """Código -> cor; reduz pela cor mais comum, com peso maior para olho, dente e membro fino."""
        o = o[:, ::-1]
        fx, foot = np.isin(o, (-1,)), (o.shape[1] - foot[0], foot[1])
        body = np.where(fx, 0, o)
        fx &= nd.binary_erosion(fx, iterations=1, border_value=0) | (nd.uniform_filter(fx.astype(float), 5) < 0.35)
        lab, n = nd.label(fx, BOX3)
        for i in range(1, n + 1):
            fx[lab == i] = (lab == i).sum() >= 12
        if self.frac:
            body, fx = self.reduce(body), self.reduce(fx.astype(int) * 999) > 0
            foot = (foot[0] * 2 / 3, foot[1] * 2 / 3)
        a = np.zeros(body.shape + (4,), np.uint8)
        for m, name in enumerate(self.names, 1):
            for t in range(3):
                a[body == m * 4 + t] = self.pal[name][t] + (255,)
        a[fx & (body == 0)] = ((178, 186, 144) if self.gid == "goblin_poison" else (229, 229, 229)) + (255,)
        lab, n = nd.label(body != 0, BOX3)
        if n > 1:
            sz = nd.sum(body != 0, lab, range(1, n + 1))
            a[np.isin(lab, [i + 1 for i in range(n) if sz[i] < 7])] = 0
        return fr(a, foot)

    def reduce(self, o):
        weight = {0: 0.8, self.names.index("olho") + 1: 3.0, self.names.index("dente") + 1: 1.6, self.names.index("fio") + 1: 1.4}
        H, W = o.shape[0] * 2 // 3, o.shape[1] * 2 // 3
        out, s = np.zeros((H, W), int), 1.5
        for y in range(H):
            for x in range(W):
                votes = {}
                for yy in range(int(y * s), min(math.ceil((y + 1) * s), o.shape[0])):
                    wy = min((y + 1) * s, yy + 1) - max(y * s, yy)
                    for xx in range(int(x * s), min(math.ceil((x + 1) * s), o.shape[1])):
                        v = o[yy, xx]
                        votes[v] = votes.get(v, 0) + wy * (min((x + 1) * s, xx + 1) - max(x * s, xx)) * weight.get(v // 4 if v else 0, 1.0)
                out[y, x] = max(votes, key=votes.get)
        return out

    def rows(self):
        P, ex = self.PAD, self.eye[0]
        low = max(np.nonzero((self.code(0) != 0)[:, ex - 8:ex + 12].any(1))[0]) + 1 + P
        W = self.size[0] + 2 * P
        out, side = [], None
        seq, mira, times = self.HIT[self.gid]
        for view in ("down", "left", "up"):
            fx = ex + P if view != "up" else W - 1 - ex - P
            foot = (fx, low)
            get = (lambda o: o) if view == "left" else (lambda o, v=view: self.turn(o, v))
            pic = lambda o, f=foot: self.paint(o, f)
            still = [get(self.wide(k)) for k in range(6)]
            out.append((f"idle_{view}", [pic(o) for o in still], 6, True))
            for act, fps, run in (("walk", 9, False), ("run", 13, True)):
                fs = [B.fx_shift(pic(self.step(still[0], k, fx, run)), 0, (0, -1, 0)[k % 3] * (2 if run and not self.boss else 1)) for k in range(6)]
                if run:
                    fs = [B.fx_lean(f, {"left": -3, "down": 0, "up": 0}[view]) for f in fs]
                out.append((f"{act}_{view}", fs, fps, True))
            hits = []
            for i, k in enumerate(seq):
                if view == "left":
                    f = pic(self.wide(k))
                elif i in mira:
                    f = pic(self.aim(*mira[i], view))
                else:
                    if self.boss and i == 0 or self.gid == "goblin_barbarian" and i == 1:
                        k = 0                           # de frente, a lâmina sobe por trás do ombro
                    o = self.wide(k)
                    f = pic(self.turn(o, view, self.look(o) if k else None))
                    if self.boss and i == 1:
                        f = B.fx_shift(f, 0, -2)
                if i == 1 and seq[0] == seq[1]:         # segura a preparação um pouco mais atrás
                    f = B.fx_crouch(B.fx_lean(f, {"left": 2, "down": 0, "up": 0}[view]), 1)
                hits.append(f)
            out.append((f"attack_{view}", hits, 10, False, {"times": times, "hit": 3}))
            base = pic(still[0])
            side = base if view == "left" else side
            out.append((f"hurt_{view}", *recoil(base, view), {}))
        out.append(("death", *fall(side, (150, 158, 96), 9, self.boss)))
        return out


# ─── Esqueletos: cabeça do Skeletons Pack #1 (1:1) sobre o corpo humano do jogo ─
# O corpo vem pronto e animado de images/sprites/dude.png (só leitura): pele vira
# osso, calça vira canela fina, a camisa vira trapo aberto nas costelas. A arma é a
# camada de equipamento que já existe para esse mesmo corpo.

OSSO = ((219, 204, 167), (180, 152, 122), (110, 86, 75))


class Skeleton:
    side, body_height = "left", 29
    ROW = {"down": 0, "left": 4, "up": 2}             # linhas da fonte com essas vistas
    # id: (nº, caixa da cabeça x0,y0,x1,y1, pano luz/meio/sombra, golpe, camadas, cores da cabeça)
    IRON = {(180, 167, 182): (162, 163, 172), (149, 126, 163): (121, 132, 147), (105, 90, 126): (96, 96, 112), (41, 48, 81): (66, 72, 84),
            (175, 146, 172): (162, 163, 172), (46, 38, 67): (60, 53, 63), (62, 53, 70): (60, 53, 63), (39, 39, 54): (45, 40, 49), (46, 34, 47): (45, 40, 49)}
    SKULL = {(182, 173, 158): (219, 204, 167), (159, 120, 120): (180, 152, 122)}
    RED = {(205, 66, 82): (158, 69, 57), (149, 46, 81): (127, 48, 49), (98, 37, 79): (97, 52, 49), (55, 33, 58): (67, 33, 33), (54, 32, 59): (67, 33, 33)}
    BAND = {(167, 110, 103): (157, 115, 99), (173, 132, 120): (157, 115, 99), (117, 70, 91): (109, 74, 65), (186, 97, 86): (157, 115, 99)}
    PLUM = {(140, 93, 142): (116, 90, 88), (93, 60, 108): (87, 64, 79), (84, 53, 87): (87, 64, 79)}
    KIND = {
        "skeleton_1": (1, (9, 9, 21, 19), ((116, 124, 95), (89, 102, 59), (76, 67, 50)), "attack_bow", ("arco_curto",)),
        "skeleton_2": (2, (10, 9, 20, 20), ((99, 101, 103), (79, 79, 87), (60, 53, 63)), "attack_dagger", ("adaga_ferro",)),
        "skeleton_3": (3, (9, 9, 19, 18), ((158, 69, 57), (127, 48, 49), (97, 52, 49)), "attack_staff", ("cajado_carvalho",)),
        "skeleton_4": (4, (8, 6, 21, 17), ((142, 102, 84), (108, 76, 63), (77, 52, 46)), "attack_sword", ("escudo_madeira", "espada_ferro"))}

    def __init__(self, sid):
        n, self.box, self.cloth, self.HIT_ANIM, self.gear = self.KIND[sid]
        self.src = np.array(Image.open(os.path.join(ROOT, f"assets_src/skeletons/Skeletons/Skeleton_{n}-NoOutline.png")).convert("RGBA"))
        self.sheets = {}

    def frame(self, sid, anim, k):
        if sid not in self.sheets:
            p = os.path.join(ROOT, "images/sprites", sid)
            self.sheets[sid] = (np.array(Image.open(p + ".png").convert("RGBA")), json.load(open(p + ".json")))
        img, info = self.sheets[sid]
        w, h = info["cell"]
        y = info["anims"][anim]["row"] * h
        return img[y:y + h, k * w:k * w + w].copy()

    def head(self, view):
        x0, y0, x1, y1 = self.box
        r = self.ROW[view] * 32
        a = self.src[r:r + 32, :32].copy()
        a[..., 3][is_(a, (180, 190, 194), 0)] = 0           # flechas da aljava não são cabeça
        top = int(np.nonzero(a[..., 3].any(1))[0][0]) - y0  # frente e costas estão uns pixels mais baixas
        a = a[y0 + top:y1 + top + 1, max(0, x0):x1 + 1]
        a = remap(a, {**self.IRON, **self.SKULL, **self.RED, **self.BAND, **self.PLUM, (242, 166, 94): (203, 154, 74)})
        lab, n = nd.label(a[..., 3] > 0)
        a[lab != 1 + int(np.argmax(nd.sum(a[..., 3] > 0, lab, range(1, n + 1))))] = 0
        return a

    def pose(self, view, anim, k, gear=True, name=None):
        name = name or f"{anim}_{view}"
        a = self.frame("dude", name, k)
        skin = is_(a, (222, 180, 146)) | is_(a, (184, 136, 112))
        lab, n = nd.label(skin)
        big = lab == 1 + int(np.argmax(nd.sum(skin, lab, range(1, n + 1))))
        ys, xs = np.nonzero(big)
        hx, hy = (xs[xs.size and ys < ys[0] + 10].min() + xs[ys < ys[0] + 10].max() + 1) / 2, ys[0]
        hole = np.zeros_like(big)
        hole[hy:hy + 14, max(0, int(hx) - 8):int(hx) + 8] = True
        shirt = is_(a, (68, 101, 92)) | is_(a, (88, 125, 106)) | is_(a, (55, 80, 79)) | is_(a, (145, 124, 68)) | is_(a, (110, 86, 52))
        head = hole & ~shirt & ~is_(a, (106, 80, 68)) & ~is_(a, (77, 52, 46))
        o = np.zeros_like(a)
        legs = is_(a, (106, 80, 68)) | is_(a, (77, 52, 46)) | is_(a, (60, 42, 40))
        hand = (skin | is_(a, (148, 98, 87))) & ~head
        o[hand] = OSSO[0] + (255,)
        o[hand & ~np.roll(hand, 1, 0)] = OSSO[0] + (255,)
        yb = np.nonzero(legs.any(1))[0]
        for y in yb:                                    # canela: 2 px por perna; 2 linhas de trapo em cima
            xs = np.nonzero(legs[y])[0]
            if y < yb[0] + 3:
                o[y, xs] = self.cloth[1 if y < yb[0] + 2 else 2] + (255,)
                if y == yb[0] + 2:
                    o[y, xs[1::3]] = 0
                continue
            runs = np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1)
            for run in runs:
                for part in (np.array_split(run, 2) if len(run) > (6 if anim in ("walk", "run") else 4) else [run]):
                    foot = y >= yb[-1] - 1
                    keep = part if foot and len(part) <= 3 else part[max(0, (len(part) - (3 if foot else 2)) // 2):][:3 if foot else 2]
                    o[y, keep] = OSSO[0] + (255,)
                    if len(keep) > 1:
                        o[y, keep[-1]] = OSSO[1] + (255,)
        for c, t in (((68, 101, 92), 1), ((88, 125, 106), 0), ((55, 80, 79), 2), ((145, 124, 68), 2), ((110, 86, 52), 2)):
            o[is_(a, c)] = self.cloth[t] + (255,)
        if view != "up":                                # peito aberto: costelas
            ys, xs = np.nonzero(shirt)
            if len(ys):
                y0, cx = ys.min(), int(round(hx - (1 if view == "left" else 0.5)))
                for i, y in enumerate(range(y0 + 1, y0 + 7)):
                    for x in range(cx - 2, cx + 3):
                        if shirt[y, x] and not hand[y, x]:
                            o[y, x] = (OSSO[2] if i % 2 else OSSO[1] if x == cx + 2 else OSSO[0]) + (255,)
        h = self.head(view)
        paste(o, h, round(hx - h.shape[1] / 2), hy + 13 - h.shape[0])
        self.cranio = np.zeros(o.shape[:2], bool)
        self.cranio[hy + 13 - h.shape[0]:hy + 13, round(hx - h.shape[1] / 2):round(hx - h.shape[1] / 2) + h.shape[1]] = h[..., 3] > 0
        self.cintura = yb[0]                            # daqui para baixo são as pernas
        if gear:
            for g in self.gear:
                paste(o, self.frame(f"equip/{g}_dude", name, k))
        if gear and self.HIT_ANIM == "attack_staff" and name.startswith("attack_staff"):
            g = self.frame(f"equip/{self.gear[0]}_dude", name, k)[..., 3] > 0
            rows = np.nonzero(g.any(1))[0]
            for y0, y1 in zip(rows[:-1], rows[1:]):     # vão do cabo = mão atrás da cabeça no humano
                if 2 < y1 - y0 < 9:
                    xa, xb = np.nonzero(g[y0])[0].mean(), np.nonzero(g[y1])[0].mean()
                    ym, xm = (y0 + y1) / 2, (xa + xb) / 2
                    for t in np.linspace(0, 1, 40):
                        y, x = ym + 1 + (hy + 16 - ym) * t, xm + 1 + (hx - 4 - xm) * t
                        for dy in (0, 1, 2):
                            if o[int(y) + dy, int(x), 3] == 0:
                                o[int(y) + dy, int(x)] = self.cloth[dy] + (255,)
                    for y in range(y0 + 1, y1):
                        x = int(round(xa + (xb - xa) * (y - y0) / (y1 - y0)))
                        o[y, x] = (131, 96, 66, 255)
                    o[int(ym) - 1:int(ym) + 2, int(xm) - 1:int(xm) + 2] = OSSO[0] + (255,)
                    o[int(ym) + 1, int(xm) - 1:int(xm) + 2] = OSSO[1] + (255,)
        return fr(o, (40, 62))

    def rows(self):
        out = []
        for view in ("down", "left", "up"):
            still = self.pose(view, "idle", 0)
            for anim, n, fps in (("idle", 2, 2), ("walk", 6, 8), ("run", 6, 12)):
                out.append((f"{anim}_{view}", [self.pose(view, anim, k) for k in range(n)], fps, True))
            swing = [self.pose(view, self.HIT_ANIM, k) for k in range(4)]
            out.append((f"attack_{view}", [still] + swing + [still], 10, False, {"times": [1, 3, 0.5 if self.HIT_ANIM != "attack_bow" else 2, 1, 2, 1], "hit": 3}))
            h = [self.pose(view, "hurt", 1)] * 2
            out.append((f"hurt_{view}", [B.fx_flash(h[0], 0.4), h[0], h[1], still], 12, False, {}))
        out.append(("death", *self.desmonta()))
        return out

    def desmonta(self):
        """Morte: a arma escapa, o crânio e os ossos se soltam, caem com gravidade, quicam uma vez e
        viram um montinho que some. As peças são recortes do próprio boneco, giradas só de 90 em 90."""
        golpe = self.pose("down", "hurt", 1, gear=False)
        (img, foot) = self.pose("down", "idle", 0, gear=False)
        a, topo = np.array(img), self.cranio
        chao, meio = foot[1], foot[0]
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        corpo = (a[..., 3] > 0) & ~topo
        perna = corpo & (yy >= self.cintura + 2)
        tronco = corpo & ~perna
        cols = np.nonzero(tronco.any(0))[0]
        e, d = cols[0] + 3, cols[-1] - 3                # três colunas de cada lado são os braços
        mp = int(round(np.nonzero(perna.any(0))[0].mean()))
        tira = lambda m: np.where(m[..., None], a, 0).astype(np.uint8)
        ys = np.nonzero(tronco.any(1))[0]
        costela = tronco & (xx >= e) & (xx <= d) & (yy <= ys[0] + 6)
        # peça: (recorte, x final do centro, altura do apoio, giros de 90 graus, atraso em s); de trás para a frente
        pecas = []
        for g, x in zip(self.gear, (-11, 10) if len(self.gear) > 1 else (10,)):
            arma = self.frame(f"equip/{g}_dude", "idle_down", 0)
            w, h = (np.ptp(np.nonzero(arma[..., 3].any(k))[0]) for k in (0, 1))
            pecas.append((arma, 5 if h > 20 else x, -2, 1 if h > w and g != "escudo_madeira" else 0, 0.0))
        pecas += [(tira(perna & (xx > mp)), 6, -1, 3, 0.30), (tira(tronco & (xx > d)), 9, 2, 3, 0.16),
                  (tira(tronco & ~costela & (xx >= e) & (xx <= d)), 1, 2, 0, 0.26), (tira(costela), 3, 1, 1, 0.24),
                  (tira(perna & (xx <= mp)), 0, 4, 1, 0.28), (tira(tronco & (xx < e)), -10, 3, 1, 0.10),
                  (tira(topo), -6, 3, 1, 0.20)]
        g, fps, passos = 300.0, 14, 13

        def monte(t):
            o = np.zeros((a.shape[0] + 24, a.shape[1] + 24, 4), np.uint8)
            for p, dx, apoio, giros, atraso in pecas:
                ys, xs = np.nonzero(p[..., 3])
                if not len(ys):
                    continue
                r = p[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
                x0, alto = (xs.min() + xs.max() + 1) / 2, max(chao + apoio - ys.max() - 1, 0)
                u = max(t - atraso, 0.0)
                cai = max(math.sqrt(2 * alto / g), 0.08)
                pulo = 0.42 * g * cai if alto > 4 else 40.0
                fim = cai + 2 * pulo / g
                h = alto - g * u * u / 2 if u < cai else max(pulo * (u - cai) - g * (u - cai) ** 2 / 2, 0) if u < fim else 0
                k = min(u / fim, 1.0)
                r = np.rot90(r, giros if u > cai * 0.55 else 0)
                if r.shape[1] > 20:                     # cajado: vem inclinado e assenta reto no chão
                    solto, r = r, np.zeros_like(r)
                    for x in range(solto.shape[1]):
                        col = np.nonzero(solto[:, x, 3])[0]
                        if len(col):
                            r[:, x] = np.roll(solto[:, x], int(round((solto.shape[0] - 1 - col[-1]) * min(u / fim, 1.0))), 0)
                paste(o, r, int(round(x0 + (meio + dx - x0) * k - r.shape[1] / 2)) + 12, int(round(chao + apoio - max(h, 0))) - r.shape[0] + 12)
            return fr(o, (foot[0] + 12, foot[1] + 12))
        q = [monte((k + 1) / fps) for k in range(passos)]
        fim, osso = monte(9), OSSO[1]
        return ([B.fx_flash(golpe, 0.4)] + q + [fim] + [B.fx_dissolve(fim, f, n, 5 + n, osso) for f, n in ((0.35, 1), (0.65, 3), (0.9, 5))],
                fps, False, {"times": [1.2] + [1] * passos + [9, 1.6, 1.6, 1.6]})


# ─── Saída ───────────────────────────────────────────────────────────────────

CREATURES = {"ogre": Ogro, "minotaur": Minotauro, "lacrau": Lacrau,
             **{g: (lambda g=g: Goblin(g)) for g in Goblin.KIND}, **{k: (lambda k=k: Skeleton(k)) for k in Skeleton.KIND}}


def write(cid):
    """Folha crua: células iguais, pé no mesmo ponto; o json diz o que é cada linha."""
    kind = CREATURES[cid]()
    rows = kind.rows()
    pose = [(i, (float(x), float(y))) for _, frames, *_ in rows for i, (x, y) in frames]
    boxes = [(i.getbbox(), a) for i, a in pose if i.getbbox()]
    left = math.ceil(max(a[0] - b[0] for b, a in boxes)) + 1
    up = math.ceil(max(a[1] - b[1] for b, a in boxes)) + 1
    w = left + math.ceil(max(b[2] - a[0] for b, a in boxes)) + 1
    h = up + math.ceil(max(max(b[3] - a[1] for b, a in boxes), 0)) + 1
    cols = max(len(f) for _, f, *_ in rows)
    sheet = Image.new("RGBA", (w * cols, h * len(rows)))
    for r, (_, frames, *_) in enumerate(rows):
        for c, (img, (ax, ay)) in enumerate(frames):
            cell = Image.new("RGBA", (w, h))
            cell.paste(Image.fromarray(to_pack(np.array(img))), (round(left - ax), round(up - ay)))
            sheet.paste(cell, (c * w, r * h))
    os.makedirs(OUT, exist_ok=True)
    sheet.save(os.path.join(OUT, f"{cid}.png"))
    info = {"cell": [w, h], "foot": [left, up], "body_height": kind.body_height,
            **({"hands": kind.ancoras} if getattr(kind, "ancoras", None) else {}),
            "rows": [[n, len(f), fps, loop, *more] for n, f, fps, loop, *more in rows]}
    with open(os.path.join(OUT, f"{cid}.json"), "w") as f:
        json.dump(info, f)
    print(f"{cid}: {len(rows)} ações, célula {w}x{h}")


def jogo(cid):
    """Folha crua -> images/sprites/<id>.png/.json (SpriteLibrary). Linha "right" própria entra como é
    (arma na mão certa); quem não tem ganha a "left" espelhada."""
    with open(os.path.join(OUT, f"{cid}.json")) as f:
        info = json.load(f)
    folha, (w, h), (fx, fy) = Image.open(os.path.join(OUT, f"{cid}.png")).convert("RGBA"), info["cell"], info["foot"]
    nomes = [r[0] for r in info["rows"]]
    meia = max(fx, w - fx)                                         # pé no meio da célula: virar não o tira do lugar
    linhas = []
    for r, (nome, n, fps, loop, *mais) in enumerate(info["rows"]):
        fs = [folha.crop((c * w, r * h, c * w + w, r * h + h)) for c in range(n)]
        dado = {"frames": n, "fps": fps, "loop": loop, **(mais[0] if mais else {})}
        linhas.append((nome, fs, meia - fx, dado))
        par = nome.replace("_left", "_right")
        if par not in nomes:
            linhas.append((par, [i.transpose(Image.FLIP_LEFT_RIGHT) for i in fs], meia - (w - fx), dado))
    out = Image.new("RGBA", (2 * meia * max(len(l[1]) for l in linhas), h * len(linhas)))
    anims = {}
    for r, (nome, fs, x, dado) in enumerate(linhas):
        for c, i in enumerate(fs):
            out.paste(i, (c * 2 * meia + x, r * h))
        anims[nome] = {"row": r, **dado}
    out.save(os.path.join(B.OUT_DIR, f"{cid}.png"))
    with open(os.path.join(B.OUT_DIR, f"{cid}.json"), "w") as f:
        json.dump({"id": cid, "cell": [2 * meia, h], "anchor": [meia, fy], "body_height": info["body_height"],
                   "anims": anims, "generated_by": "tools/sprites/criaturas.py"}, f, indent=1)
    print(f"{cid}: no jogo, {len(linhas)} linhas, célula {2 * meia}x{h}")


if __name__ == "__main__":
    # "jogo ogre minotaur": leva a folha aprovada para images/sprites (depois: BakeBreath e import)
    if sys.argv[1:2] == ["jogo"]:
        for name in sys.argv[2:]:
            jogo(name)
    else:
        for name in sys.argv[1:] or CREATURES:
            write(name)
