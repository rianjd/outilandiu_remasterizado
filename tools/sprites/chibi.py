#!/usr/bin/env python3
"""
Gerador dos personagens jogáveis no estilo dos inimigos (ogro/lobo):
pixel art pequena (~20 px de altura nativa, exibida em 2x), cores chapadas
com uma sombra, contorno azul-marinho de 1 px.

Cada personagem é um "boneco" 3D simples (esferas, cápsulas e polígonos) que é
rasterizado direto em pixels — por isso qualquer direção sai do mesmo desenho,
inclusive as diagonais. As poses (andar, golpe, magia, dano, morte) são
parâmetros do boneco.

Saída no mesmo formato do build_sprites.py (o jogo não distingue):
  images/sprites/<id>.png / .json, tools/sprites/preview/<id>.png

Uso:  python3 tools/sprites/chibi.py [espécie ...]   (sem argumentos: tudo + ícones + magias)
      --icons  só os ícones     --spells  só os projéteis de magia

Camadas ("peças de lego"): o corpo sai em images/sprites/<corpo>.png; cada item
sai em images/sprites/equip/<item>_<espécie>.png e o brilho da magia em
images/sprites/fx/cast_<elemento>_<espécie>.png. Todas as folhas de uma espécie
têm a mesma célula e as mesmas linhas, e o jogo empilha as camadas em sincronia.
"""
import json
import math
import os
import random
import re
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from build_sprites import OUT_DIR, ROOT, opaque_bbox, _preview  # noqa: E402

OUTLINE = (12, 15, 42)       # o mesmo do ogro e do lobo
SCALE = 1                    # a arte já sai na densidade final (ver RES)
RES = 1.5                    # o boneco é modelado em "unidades de rascunho" e rasterizado
                             # a 1,5 px por unidade: ~30 px de altura, contorno de 1 px
                             # igual ao dos tiles (antes: 2x2 px por pixel, ~40 px)
CANVAS = 64                  # rascunho (unidades)
FOOT = (32, 50)              # pé no rascunho (unidades)
CANVAS_PX = round(CANVAS * RES)
FOOT_PX = (round(FOOT[0] * RES), round(FOOT[1] * RES))
KY, KZ = 1.0, 0.25           # projeção: altura e profundidade (câmera levemente de cima)

# Direções: ângulo para onde o personagem olha (0 = para a câmera/baixo)
DIRS = {
    "down": 0, "down_left": 45, "left": 90, "up_left": 135, "up": 180,
    "up_right": 225, "right": 270, "down_right": 315,
}


# ─── Vetores ─────────────────────────────────────────────────────────────────

def add(*vs):
    return tuple(sum(c) for c in zip(*vs))


def mul(v, k):
    return tuple(c * k for c in v)


def rot_axis(v, axis, ang):
    """Rotação de Rodrigues (graus)."""
    a = math.radians(ang)
    kx, ky, kz = axis
    x, y, z = v
    c, s = math.cos(a), math.sin(a)
    dot = kx * x + ky * y + kz * z
    cx, cy, cz = ky * z - kz * y, kz * x - kx * z, kx * y - ky * x
    return (x * c + cx * s + kx * dot * (1 - c),
            y * c + cy * s + ky * dot * (1 - c),
            z * c + cz * s + kz * dot * (1 - c))


class Frame3D:
    """Base local do personagem num ângulo de visão: right/up/forward em coordenadas de mundo
    (X = direita da tela, Y = cima, Z = em direção à câmera)."""

    def __init__(self, facing, lean=0.0, fall=0.0, roll=0.0):
        f = math.radians(facing)
        self.fwd = (-math.sin(f), 0.0, math.cos(f))
        self.right = (-math.cos(f), 0.0, -math.sin(f))
        self.up = (0.0, 1.0, 0.0)
        # inclinação (para frente +, para trás -) e queda: giram em volta do eixo "right" no pé
        tilt = lean + fall
        if tilt:
            self.fwd = rot_axis(self.fwd, self.right, -tilt)
            self.up = rot_axis(self.up, self.right, -tilt)
        if roll:
            self.up = rot_axis(self.up, self.fwd, roll)
            self.right = rot_axis(self.right, self.fwd, roll)

    def world(self, p):
        x, y, z = p
        return add(mul(self.right, x), mul(self.up, y), mul(self.fwd, z))


def project(w):
    x, y, z = w
    return (FOOT[0] + x, FOOT[1] - y * KY + z * KZ)


# ─── Formas ──────────────────────────────────────────────────────────────────

class Shape:
    """Uma peça rasterizável: máscara de pixels + tom por pixel + profundidade."""

    def __init__(self, colors, depth, outline=True, group=None, shade=True):
        self.colors = colors          # (base, sombra[, brilho])
        self.depth = depth
        self.outline = outline
        self.group = group
        self.shade = shade

    def pixels(self):
        raise NotImplementedError


class Ellipse(Shape):
    def __init__(self, center, rx, ry, colors, depth, **kw):
        super().__init__(colors, depth, **kw)
        self.c, self.rx, self.ry = center, max(rx, 0.5), max(ry, 0.5)

    def pixels(self):
        cx, cy = self.c
        out = {}
        f = getattr(self, "split", 0.0)   # parte mais larga desce f*ry (cabeça: na linha dos olhos)
        wy = cy + f * self.ry
        for py in range(int(cy - self.ry) - 1, int(cy + self.ry) + 2):
            for px in range(int(cx - self.rx) - 1, int(cx + self.rx) + 2):
                nx = (px + 0.5 - cx) / self.rx
                dy = py + 0.5 - wy
                ny = dy / (self.ry * (1 + f if dy < 0 else 1 - f))
                if nx * nx + ny * ny <= 1.0:
                    lx, ly = getattr(self, "ldir", (0.55, 0.85))
                    out[(px, py)] = nx * lx + ny * ly
        return out


class Capsule(Shape):
    def __init__(self, a, b, r, colors, depth, **kw):
        super().__init__(colors, depth, **kw)
        self.a, self.b, self.r = a, b, r

    def pixels(self):
        (ax, ay), (bx, by) = self.a, self.b
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy or 1e-9
        out = {}
        r = self.r
        for py in range(int(min(ay, by) - r) - 1, int(max(ay, by) + r) + 2):
            for px in range(int(min(ax, bx) - r) - 1, int(max(ax, bx) + r) + 2):
                qx, qy = px + 0.5, py + 0.5
                t = max(0.0, min(1.0, ((qx - ax) * dx + (qy - ay) * dy) / L2))
                ex, ey = qx - (ax + dx * t), qy - (ay + dy * t)
                d2 = ex * ex + ey * ey
                if d2 <= r * r:
                    out[(px, py)] = (ex * 0.55 + ey * 0.85) / max(r, 0.5)
        return out


class Poly(Shape):
    def __init__(self, pts, colors, depth, **kw):
        super().__init__(colors, depth, **kw)
        self.pts = pts

    def pixels(self):
        xs = [p[0] for p in self.pts]
        ys = [p[1] for p in self.pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        w, h = max(x1 - x0, 1), max(y1 - y0, 1)
        out = {}
        n = len(self.pts)
        for py in range(int(y0) - 1, int(y1) + 2):
            for px in range(int(x0) - 1, int(x1) + 2):
                qx, qy = px + 0.5, py + 0.5
                inside = False
                j = n - 1
                for i in range(n):
                    xi, yi = self.pts[i]
                    xj, yj = self.pts[j]
                    if (yi > qy) != (yj > qy) and qx < (xj - xi) * (qy - yi) / (yj - yi + 1e-12) + xi:
                        inside = not inside
                    j = i
                if inside:
                    out[(px, py)] = ((qx - x0) / w - 0.5) * 1.1 + ((qy - y0) / h - 0.5) * 1.7
        return out


class Tube(Shape):
    """Trecho k de um tubo de vários pontos (cauda, tronco de serpente, pena): cada
    pixel é do trecho mais perto, então a sombra corre a linha inteira sem emenda e
    cada trecho tem a sua profundidade. bands = [(período, largura, começo, cor, alto)]:
    faixas ao longo do comprimento (alto = só a metade de cima)."""

    def __init__(self, pts, radii, k, colors, depth, run, bands=(), **kw):
        super().__init__(colors, depth, outline=False, **kw)
        self.pts, self.radii, self.k, self.bands = pts, radii, k, bands
        self.s = run                        # comprimento até cada ponto (no corpo: a faixa não escorrega)

    def pixels(self):
        k = self.k
        segs = [j for j in (k, k - 1, k + 1) if 0 <= j < len(self.pts) - 1]
        (ax, ay), (bx, by) = self.pts[k], self.pts[k + 1]
        r = max(self.radii[k], self.radii[k + 1])
        self.cmap = {}
        for py in range(int(min(ay, by) - r) - 1, int(max(ay, by) + r) + 2):
            for px in range(int(min(ax, bx) - r) - 1, int(max(ax, bx) + r) + 2):
                best = None
                for j in segs:
                    (x0, y0), (x1, y1) = self.pts[j], self.pts[j + 1]
                    dx, dy = x1 - x0, y1 - y0
                    t = max(0.0, min(1.0, ((px + 0.5 - x0) * dx + (py + 0.5 - y0) * dy) / (dx * dx + dy * dy or 1e-9)))
                    ex, ey = px + 0.5 - x0 - dx * t, py + 0.5 - y0 - dy * t
                    rr = max(0.5, self.radii[j] + (self.radii[j + 1] - self.radii[j]) * t)
                    d = math.hypot(ex, ey) / rr
                    if best is None or d < best[0] - 1e-6:
                        best = (d, j, t, (ex * 0.55 + ey * 0.85) / rr)
                d, j, t, v = best
                if j != k or d > 1.0:
                    continue
                c = self.colors[1] if v > 0.42 else self.colors[0]
                at = self.s[j] + (self.s[j + 1] - self.s[j]) * t
                for period, width, start, col, top in self.bands:
                    if at >= start and (at - start) % period < width and (not top or v < 0.12):
                        c = col[1] if v > 0.42 else col[0]
                self.cmap[(px, py)] = c
        return {p: 0.0 for p in self.cmap}


class Pix(Shape):
    """Pixels já coloridos (rastros e efeitos desenhados direto na tela)."""

    def __init__(self, cmap, depth):
        super().__init__(((0, 0, 0), (0, 0, 0)), depth, outline=False, shade=False)
        self.cmap = cmap

    def pixels(self):
        return {p: 0.0 for p in self.cmap}


class Tela(Shape):
    """Pixels de saída exatos ((x, y) -> cor), sem passar pela escala: linha de 1 px (arco, corda, flecha)."""

    def __init__(self, cmap, depth):
        super().__init__(((0, 0, 0), (0, 0, 0)), depth, outline=False, shade=False)
        self.cmap = cmap

    def pixels(self):
        return {p: 0.0 for p in self.cmap}


def _out_px(p):
    """Pixel de saída em que cai um ponto solto (Dots)."""
    return tuple(math.floor((v + 0.5) * RES - 0.5) for v in p)


class Dots(Shape):
    """Pixels soltos (olhos, brilhos, partículas): sem contorno nem sombra."""

    def __init__(self, pts, color, depth):
        super().__init__((color, color), depth, outline=False, shade=False)
        self.pts = pts

    def pixels(self):
        return {(int(math.floor(x)), int(math.floor(y))): 0.0 for x, y in self.pts}


# ─── Rasterização ────────────────────────────────────────────────────────────

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _scaled(s, k):
    """Cópia da peça em pixels de saída (k px por unidade)."""
    import copy
    t = copy.copy(s)
    if isinstance(s, Ellipse):
        t.c, t.rx, t.ry = mul(s.c, k), max(s.rx * k, 0.5), max(s.ry * k, 0.5)
        m = getattr(s, "minus", None)
        if m:                                   # recorte do rosto (cabelo/elmo)
            t.minus = (mul(m[0], k), m[1] * k, m[2] * k)
    elif isinstance(s, Capsule):
        t.a, t.b, t.r = mul(s.a, k), mul(s.b, k), s.r * k
    elif isinstance(s, Poly):
        t.pts = [mul(p, k) for p in s.pts]
    elif isinstance(s, Tube):
        t.pts, t.radii = [mul(p, k) for p in s.pts], [r * k for r in s.radii]
    elif isinstance(s, Dots):
        t.pts = [((x + 0.5) * k - 0.5, (y + 0.5) * k - 0.5) for x, y in s.pts]
    elif isinstance(s, Pix):
        cm = {}
        for (x, y), c in s.cmap.items():
            for X in range(math.ceil(x * k), math.ceil((x + 1) * k)):
                for Y in range(math.ceil(y * k), math.ceil((y + 1) * k)):
                    cm[(X, Y)] = c
        t.cmap = cm
    return t


def render(shapes, size=CANVAS, res=None):
    """Desenha as peças de trás para frente. Cada peça com contorno ganha uma
    borda de 1 px — por fora da silhueta e onde encosta em peça de outro grupo.
    `size` e as peças estão em unidades; a imagem sai com size*res px."""
    k = RES if res is None else res
    if k != 1:
        shapes = [_scaled(sh, k) for sh in shapes]
        size = round(size * k)
    img = {}      # (x,y) -> rgb
    owner = {}    # (x,y) -> grupo
    for s in sorted(shapes, key=lambda s: s.depth):
        pix = s.pixels()
        if not pix:
            continue
        base, dark = s.colors[0], s.colors[1]
        light = s.colors[2] if len(s.colors) > 2 else None
        grp = s.group if s.group is not None else id(s)
        if s.outline:
            for (x, y) in pix:
                for dx, dy in N4:
                    q = (x + dx, y + dy)
                    if q in pix:
                        continue
                    if q not in img or owner.get(q) != grp:
                        img[q] = OUTLINE
                        owner[q] = ("outline", grp)
        cmap = getattr(s, "cmap", None)
        for p, v in pix.items():
            if cmap is not None:
                c = cmap[p]
            elif not s.shade:
                c = base
            elif v > 0.42:
                c = dark
            elif light and v < -0.62:
                c = light
            else:
                c = base
            img[p] = c
            owner[p] = grp
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = out.load()
    for (x, y), c in img.items():
        if 0 <= x < size and 0 <= y < size:
            px[x, y] = c + (255,) if len(c) == 3 else c
    return out


def white_flash(img, k=0.7):
    """Quadro de impacto: cores clareadas, contorno mantido."""
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if a and (r, g, b) != OUTLINE:
                px[x, y] = (int(r + (255 - r) * k), int(g + (248 - g) * k), int(b + (236 - b) * k), a)
    return out


def dissolve(img, frac, rise, seed, tint):
    """Some em partículas, como a morte do ogro."""
    rnd = random.Random(seed)
    src = img.load()
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dst = out.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = src[x, y]
            if not a or (r, g, b) == OUTLINE or rnd.random() < frac:
                continue
            ny = y - int(rnd.random() * rise)
            nx = x + rnd.choice((-1, 0, 0, 1))
            if 0 <= ny < img.height and 0 <= nx < img.width:
                k = 0.3 + 0.5 * frac
                dst[nx, ny] = (int(r + (tint[0] - r) * k), int(g + (tint[1] - g) * k),
                               int(b + (tint[2] - b) * k), 255)
    return out


# ─── Boneco ──────────────────────────────────────────────────────────────────

def hair_wind(pose):
    """Deslocamento da ponta de cabelo/barba solta (chicote, atrasado do corpo)."""
    lift, sway, flap, ph = pose.get("cloth", (0.05, 0.0, 0.1, 0.0))
    lag = ph - 1.2
    return (sway * 0.45 + flap * 0.5 * math.sin(lag), lift * 0.5 + flap * 0.25 * math.cos(lag),
            -(lift * 1.3 + flap * 0.45 * (1 + math.cos(lag))))


def ramp(base, dark, light=None):
    return (base, dark, light) if light else (base, dark)


def legs(rig, pose):
    """Pernas e pés do humanoide (a parte de baixo padrão do Rig)."""
    o, pal = rig.o, rig.o["pal"]
    bob = pose.get("bob", 0.0)
    for side in (-1, 1):
        stride, lift = pose.get("leg_r" if side > 0 else "leg_l", (0.0, 0.0))
        hip = (side * o["hip_x"], o["leg_top"] + bob * 0.5, 0.0)
        foot = (side * o["hip_x"], 1.2 + lift, stride)
        kb = pose.get("knee_r" if side > 0 else "knee_l", 0.0)
        if kb:      # joelho levemente dobrado: empurrado para a frente
            knee = (side * o["hip_x"], (hip[1] + foot[1]) / 2, (hip[2] + foot[2]) / 2 + kb)
            rig.capsule(hip, knee, o["leg_r"], pal["pants"], group="legs")
            rig.capsule(knee, foot, o["leg_r"], pal["pants"], group="legs")
        else:
            rig.capsule(hip, foot, o["leg_r"], pal["pants"], group="legs")
        rig.ellipsoid((side * o["hip_x"], 0.9 + lift, stride + 0.6), (1.25, 0.85, 1.6),
                      pal["boots"], bias=0.05)


# Tiro com arco (Rig.mira e draw_bow), em pixels de saída menos onde diz fração
MIRA_ABRE = 30 / 90.0              # de frente a flecha sai a 30 graus da horizontal: na tela ela abre para o lado
MIRA_DESCE = 1.0                   # quanto dessa subida ou descida aparece na tela
MIRA_PUXA = 1.24                   # braço do arco esticado, em comprimentos de braço, do queixo à madeira
MIRA_FLECHA = 2                    # a flecha passa logo acima da mão que segura a madeira
ARCO_CURVA = 3                     # distância entre a madeira e a corda parada
GRIP = 2.6                         # distância entre as duas mãos no cabo do machado de lenhador


class Rig:
    """Humanoide chibi. Tudo em pixels nativos; pé em y=0, x = direita do
    personagem, z = frente do personagem."""

    DEFAULTS = dict(
        head_r=4.8, head_y=14.6, torso=(3.5, 3.1, 2.4), torso_y=7.6,
        shoulder=(3.0, 9.6), arm_len=4.2, arm_r=1.05, hip_x=1.5, leg_top=4.8, leg_r=1.25,
        hover=0.0, eye_h=-0.12, eye_sep=0.36, eye_px=2,
        hair_style="short", extras=(),
        curva=0.0,                       # corcunda: o corpo sempre inclinado (graus)
    )

    def __init__(self, **kw):
        self.o = dict(self.DEFAULTS)
        self.o.update(kw)
        self.out = []

    # utilidades de construção (local -> tela)
    def P(self, p):
        x, y, z = p
        return project(self.F.world((x, y + self.lift, z)))

    def depth(self, p):
        x, y, z = p
        w = self.F.world((x, y + self.lift, z))
        return w[2] + w[1] * 0.01

    def ellipsoid(self, c, axes, colors, bias=0.0, **kw):
        ax, ay, az = axes
        F = self.F
        rx = math.sqrt((ax * F.right[0]) ** 2 + (ay * F.up[0]) ** 2 + (az * F.fwd[0]) ** 2)
        ry = math.sqrt((ay * F.up[1] * KY) ** 2 + (az * F.fwd[1] * KY) ** 2
                       + (az * F.fwd[2] * KZ) ** 2 + (ax * F.right[2] * KZ) ** 2
                       + (ax * F.right[1] * KY) ** 2)          # deitado (roll): a largura vira altura
        head_off = kw.pop("head_off", None)
        s = Ellipse(self.P(c), rx, ry, colors, self.depth(c) + bias, **kw)
        self.out.append(s)
        return self.on_head(s, c, head_off) if head_off is not None else s

    def capsule(self, a, b, r, colors, bias=0.0, **kw):
        mid = tuple((p + q) / 2 for p, q in zip(a, b))
        head_off = kw.pop("head_off", None)
        s = Capsule(self.P(a), self.P(b), r, colors, self.depth(mid) + bias, **kw)
        self.out.append(s)
        return self.on_head(s, mid, head_off) if head_off is not None else s

    def poly(self, pts, colors, bias=0.0, **kw):
        c = tuple(sum(v) / len(pts) for v in zip(*pts))
        head_off = kw.pop("head_off", None)
        s = Poly([self.P(p) for p in pts], colors, self.depth(c) + bias, **kw)
        self.out.append(s)
        return self.on_head(s, c, head_off) if head_off is not None else s

    def dots(self, pts, color, bias=0.0, head_off=None):
        c = tuple(sum(v) / len(pts) for v in zip(*pts)) if pts else (0, 0, 0)
        s = Dots([self.P(p) for p in pts], color, self.depth(c) + bias)
        self.out.append(s)
        return self.on_head(s, c, head_off) if head_off is not None else s

    def tube(self, pts, radii, colors, bias=0.0, **kw):
        """Tubo contínuo pelos pontos locais, um trecho por par (ver Tube)."""
        scr, run, first = [self.P(p) for p in pts], [0.0], len(self.out)
        for a, b in zip(pts, pts[1:]):
            run.append(run[-1] + math.dist(a, b))
        for k in range(len(pts) - 1):
            mid = _lerp(pts[k], pts[k + 1], 0.5)
            b = bias(mid) if callable(bias) else bias
            col = colors(mid) if callable(colors) else colors
            self.out.append(Tube(scr, radii, k, col, self.depth(mid) + b, run, **kw))
        return self.out[first:]

    def ground(self, p):
        """Ponto preso ao chão (não inclina com o corpo), em coordenadas locais."""
        w = self.F0.world(p)
        return tuple(sum(a * b for a, b in zip(w, ax)) for ax in (self.F.right, self.F.up, self.F.fwd))

    def on_head(self, shape, local_c, offset=0.1):
        """Peça presa na cabeça: profundidade relativa à cabeça (não ao próprio centro),
        para não 'atravessar' a cabeça quando o corpo inclina."""
        wz = self.F.world((local_c[0], local_c[1] + self.lift, local_c[2]))[2]
        shape.depth = self.head_depth + offset + 0.2 * (wz - self.head_wz)
        return shape

    def facing_cam(self, local_dir):
        """Quanto um vetor local aponta para a câmera (z do mundo)."""
        return self.F.world(local_dir)[2]

    # ── montagem ──
    def build(self, facing, pose):
        o = self.o
        self.F = Frame3D(facing, pose.get("lean", 0.0) + o["curva"], pose.get("fall", 0.0), pose.get("roll", 0.0))
        self.F0 = Frame3D(facing)              # sem inclinar: o que encosta no chão (ver ground)
        if getattr(self, "mirror", False):     # esqueleto espelhado (vista da direita, ver right_pose)
            self.F.right = mul(self.F.right, -1.0)
            self.F0.right = mul(self.F0.right, -1.0)
        self.lift = o["hover"] + pose.get("hover_bob", 0.0)
        self.pose = pose
        self.out = []
        bob = pose.get("bob", 0.0)
        pal = o["pal"]

        o.get("lower", legs)(self, pose)       # pernas e pés (ou cauda de serpente, pata...)

        # tronco
        ty = o["torso_y"] + bob
        if o.get("pyramid"):      # ombro estreito, quadril largo (cartunesco)
            tx, tyr, tz = o["torso"]
            # peito estreito + túnica em A (abre do ombro até a coxa)
            self.ellipsoid((0, ty + tyr * 0.2, 0), (tx * 0.62, tyr * 0.85, tz * 0.8), pal["shirt"], group="body")
            _cloth(self, pose, {"kind": "tunica", "colors": pal["shirt"]}, "body")
        else:
            self.ellipsoid((0, ty, 0), o["torso"], pal["shirt"], group="body")
        if o.get("neck"):         # pescoço: 1 px de pele entre cabeça e tronco
            self.capsule((0, ty + o["torso"][1] * 0.8, 0), (0, o["head_y"] + bob - o["head_r"] * 0.7, 0),
                         o["neck"], (pal["skin"][1], pal["skin"][1]), bias=0.3, group="neck")
        if "belt" in pal:
            self.capsule((-o["torso"][0] + 0.6, ty - 1.8, 0.3), (o["torso"][0] - 0.6, ty - 1.8, 0.3), 0.5,
                         pal["belt"], bias=0.6, outline=False)

        # braços: (balanço para frente em graus, abertura lateral em graus)
        hands, self.elbows = {}, {}
        for side in (-1, 1):
            a, b = pose.get("arm_r" if side > 0 else "arm_l", (0.0, 8.0))
            b += o.get("arm_open", 0.0)
            a += o.get("arm_fwd", 0.0)          # mãos para a frente (ex.: saindo da capa aberta)
            sh = self.shoulder(pose, side)
            ar, br = math.radians(a), math.radians(b)
            d = (side * math.sin(br), -math.cos(ar) * math.cos(br), math.sin(ar) * math.cos(br))
            sleeve = pal["sleeve"] if "sleeve" in pal else pal["shirt"]
            if "mira" in pose:      # arco: ombro, cotovelo e mão nos pontos da mira
                m = self.mira(pose)
                sh, elbow, hand = m[side]
                self.capsule(sh, elbow, o["arm_r"], sleeve, group="arm%d" % side)
                self.capsule(elbow, hand, o["arm_r"], sleeve, group="arm%d" % side)
                hands[side], self.elbows[side] = hand, elbow
                punho = self.ellipsoid(hand, (1.05, 1.05, 1.05), pal["skin"], bias=m["mao"][side], group="hand%d" % side)
                if side > 0 and "solta" not in pose["mira"]:
                    punho.ldir = (0.0, -0.95)     # sob o queixo: a sombra do rosto separa a mão dele
                continue
            if "maos" in pose:      # duas mãos no cabo: o braço vai até onde a mão está nele
                hand = self.hand_of(pose, side)
                self.capsule(sh, hand, o["arm_r"], sleeve, group="arm%d" % side)
                self.ellipsoid(hand, (1.05, 1.05, 1.05), pal["skin"], bias=o.get("hand_bias", 0.1), group="hand%d" % side)
                hands[side], self.elbows[side] = hand, _lerp(sh, hand, 0.55)
                continue
            eb = math.radians(pose.get("elbow_r" if side > 0 else "elbow_l", pose.get("elbow", 0.0)))
            if eb:      # cotovelo dobrado: o antebraço gira para a frente e para cima
                elbow = add(sh, mul(d, o["arm_len"] * 0.55))
                f = (d[0], d[1] * math.cos(eb) - d[2] * math.sin(eb), -d[1] * math.sin(eb) + d[2] * math.cos(eb))
                hand = self.out_of_head(add(elbow, mul(f, o["arm_len"] * 0.5)), bob)
                self.capsule(sh, elbow, o["arm_r"], sleeve, group="arm%d" % side)
                self.capsule(elbow, hand, o["arm_r"], sleeve, group="arm%d" % side)
            else:
                hand = self.out_of_head(add(sh, mul(d, o["arm_len"])), bob)
                if o.get("arm_shadow"):     # sombra do braço no corpo: separa braço do tronco/saia
                    dk = o["arm_shadow"]
                    inw = (-side * 0.45, -0.2, 0.0)
                    self.capsule(add(sh, inw), add(hand, inw), o["arm_r"], (dk, dk), bias=0.25,
                                 group="armsh%d" % side, shade=False)
                self.capsule(sh, hand, o["arm_r"], sleeve, group="arm%d" % side,
                             bias=0.5 if o.get("arm_shadow") else 0.0)
            self.ellipsoid(hand, (1.05, 1.05, 1.05), pal["skin"], bias=o.get("hand_bias", 0.1), group="hand%d" % side)
            hands[side] = hand
            self.elbows[side] = elbow if eb else _lerp(sh, hand, 0.55)
        self.hands = hands

        # cabeça
        hy = o["head_y"] + bob
        r = o["head_r"]
        self.head_c = (0, hy, 0)
        # a cabeça fica na frente dos ombros (só um braço bem à frente a cobre)
        head = self.ellipsoid(self.head_c, (r, r * o.get("head_ky", 0.95), r), pal["skin"], bias=0.8, group="head")
        if o.get("head_split"):
            head.split = o["head_split"]
        if self.o.get("flat"):
            head.ldir = (0.08, 0.55)    # sombra embaixo, no queixo
        self.head_depth = head.depth
        self.head_wz = self.F.world((0, hy + self.lift, 0))[2]
        self.head_shape = head
        if not o.get("hair_layer") and not o.get("hood_up"):   # capacete: cabelo em camada à parte; gorro: sem cabelo
            self._hair(r, hy, head)
        self._eyes(r, hy, head.depth)

        for fn in o["extras"]:
            fn(self, pose)
        for fx in pose.get("fx", ()):        # efeitos do próprio corpo (soco, garras, sopro)
            fx(self)
        return self.out

    def draw(self, fn, pose):
        """Desenha uma peça (item ou efeito) por cima do boneco já montado e
        devolve só as formas dela."""
        self.out = []
        fn(self, self.pose)
        return self.out

    def shoulder(self, pose, side):
        """Ombro local; "twist" gira os ombros (graus): o da arma vai para a frente."""
        x, y = self.o["shoulder"][:2]
        t = math.radians(pose.get("twist", 0.0))
        return (side * x * math.cos(t), y + pose.get("bob", 0.0), side * x * math.sin(t))

    def hand_of(self, pose, side=1):
        """Posição local da mão numa pose qualquer (mesma conta da montagem)."""
        o = self.o
        if "mira" in pose:
            return self.mira(pose)[side][2]
        if "maos" in pose:                    # a da frente onde a pose diz; a outra no mesmo cabo, GRIP para trás
            front = self.front_hand(pose)
            return front if side == pose.get("frente", 1) else add(front, mul(self.tool_dir(pose), -GRIP))
        a, b = pose.get("arm_r" if side > 0 else "arm_l", (0.0, 8.0))
        a += o.get("arm_fwd", 0.0)            # mesma conta da montagem
        sh = self.shoulder(pose, side)
        ar, br = math.radians(a), math.radians(b)
        d = (side * math.sin(br), -math.cos(ar) * math.cos(br), math.sin(ar) * math.cos(br))
        return self.out_of_head(add(sh, mul(d, o["arm_len"])), pose.get("bob", 0.0))

    def front_hand(self, pose):
        """Mão mais perto da lâmina no cabo de duas mãos (x em ombros, y e z em braços)."""
        o, (x, y, z) = self.o, pose["maos"]
        return (x * o["shoulder"][0], o["shoulder"][1] + pose.get("bob", 0.0) + y * o["arm_len"], z * o["arm_len"])

    def mira(self, pose):
        """Tiro com arco, igual para toda espécie e direção: pontos locais do ombro, cotovelo e mão de
        cada lado (-1 = mão do arco, 1 = mão da corda) e, na tela, madeira, corda e flecha.
        De frente e de costas a flecha abre para o lado da mão do arco (MIRA_ABRE), e a corda parada
        passa por fora da cabeça: assim tudo aparece. Os pontos não inclinam com o corpo: o arco
        fica parado na tela enquanto a outra mão puxa e solta."""
        o, m, F = self.o, pose["mira"], self.F0
        fx, fz = (F.fwd[0], 0.0) if getattr(self, "side_view", False) else (F.fwd[0], F.fwd[2])
        lado = 1.0 if (fx if abs(fx) > 0.1 else -F.right[0]) > 0 else -1.0
        e = math.atan2(fz, abs(fx)) * MIRA_ABRE
        zf, zl = math.sin(e), -F.right[2]                       # para a câmera: a frente e o lado da mão do arco
        (ox, oy), r = o["shoulder"], o["head_r"]
        centro = lambda v, k: (math.floor((v + k) * RES) + 0.5) / RES - k      # centro do pixel
        tela = lambda x, y: (centro(x, FOOT[0]), -centro(-y, FOOT[1]))

        def ponto(x, y, z):           # tela (x para a direita, y para cima, a partir do pé) -> local
            w = (x, y + KZ * z, z)
            return tuple(sum(a * b for a, b in zip(w, ax)) for ax in (self.F.right, self.F.up, self.F.fwd))
        braco = ox * 0.5 + o["arm_len"] * MIRA_PUXA
        queixo = (lado * math.cos(e) * ox * 0.5, min(oy, o["head_y"] - r * 0.95 + 0.6 - o["arm_r"]))      # o braço que puxa passa por baixo do rosto
        y = queixo[1] - MIRA_DESCE * zf * braco
        alto = max(0.0, o["head_y"] - y - (ARCO_BRACO - 1) / RES)      # do meio da cabeça à ponta de cima do arco
        fora = math.sqrt(max(0.0, r * r - alto * alto)) + (ARCO_CURVA + (1 if zf > -0.1 else 3)) / RES
        baixo, oy = m.get("baixo", 0.0) * oy, min(oy, queixo[1] + 0.3)
        flecha = tela(lado * max(math.cos(e) * braco, fora), y - baixo)      # onde ela cruza a madeira
        puxada = math.dist(flecha, (queixo[0], queixo[1] - baixo))
        s = ((flecha[0] - queixo[0]) / puxada, (flecha[1] - queixo[1] + baixo) / puxada)
        corda = ARCO_CURVA / RES
        d = corda + (puxada - corda) * m.get("puxa", 0.0)        # quanto a corda está atrás da madeira
        nock = tela(flecha[0] - s[0] * d, flecha[1] - s[1] * d)
        solta = m.get("solta")
        mao = nock if solta is None else tela(-lado * (ox + 1.2), queixo[1] - solta)      # aberta: atrás do ombro
        zg = zf * o["arm_len"] * MIRA_PUXA + zl * 1.5
        zc = -zl * 2.0 - zf * 1.5 if solta is not None else 3.0 if zf > -0.1 else zf * 3.0     # no queixo ela aparece; solta, volta ao seu lado
        g, c = ponto(flecha[0], flecha[1] - MIRA_FLECHA / RES, zg), ponto(*mao, zc)
        a, b = (ponto(-k * lado * ox * math.cos(e) * 0.55, oy + pose.get("bob", 0.0), -k * zl * ox * 0.6) for k in (-1, 1))
        cotovelo = ponto(-lado * (ox + 1.2 + 0.8 * m.get("puxa", 0.0)), oy + 0.2 - (solta or 0.0) * 0.6, -zl * ox * 0.6 - 0.5 * zf)
        return {-1: (a, _lerp(a, g, 0.5), g), 1: (b, cotovelo, c), "mao": {-1: 0.6 + abs(zg), 1: 1.4 if solta is not None else 0.6 if zf < -0.1 else 3.0}, "z": (zg, zc),
                "lado": int(lado), "s": (s[0], -s[1]), "flecha": flecha, "nock": nock, "puxada": puxada}

    def tool_dir(self, pose):
        """Direção local do cabo de duas mãos: a da pose, girada na tela em volta da mão pelo
        menor ângulo que tira cabo e lâmina de cima da cabeça. Corpo e item usam a mesma."""
        P = lambda p: Rig.P(self, p)              # sem o giro de quem desenha o item
        hand, d = self.front_hand(pose), _norm(pose["tool"])
        (hx, hy), (x, y) = P(hand), P(add(hand, d))
        vx, vy = x - hx, y - hy
        cx, cy = P((0, self.o["head_y"] + pose.get("bob", 0.0), 0))
        r, best = self.o["head_r"] * 1.1 + 0.9, None
        for ang in [0] + [s * k for k in range(4, 141, 4) for s in (1, -1)]:
            c, s_ = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            wx, wy = vx * c - vy * s_, vx * s_ + vy * c
            n = math.hypot(wx, wy) or 1.0
            pts = [(hx + wx * t, hy + wy * t) for t in (1.5, 3.0, 4.5, 6.0, 7.5)]
            pts += [(pts[-2][0] + e * wy / n * 3.0, pts[-2][1] - e * wx / n * 3.0) for e in (1, -1)]
            hit = sum(max(0.0, r - math.hypot(x - cx, y - cy)) for x, y in pts)
            if d[2] > 0 and wx * self.F.fwd[0] < -1e-6 and abs(wx) > abs(wy):
                hit += 99                         # golpe para a frente não deita para trás
            hit += abs(ang) * 0.004
            if best is None or hit < best[0] - 1e-9:
                best = (hit, wx - vx, wy - vy)
        w, F = (best[1], -best[2] / KY, 0.0), self.F
        return add(d, (sum(a * b for a, b in zip(w, F.right)), sum(a * b for a, b in zip(w, F.up)), sum(a * b for a, b in zip(w, F.fwd))))

    def out_of_head(self, hand, bob):
        """Regra: na tela, nenhuma mão fica dentro da cabeça. Se cair dentro, vai
        para a borda (raio + 1), na direção em que já estava."""
        r = self.o["head_r"] + 1.0
        hx, hy = self.P((0, self.o["head_y"] + bob, 0))
        x, y = self.P(hand)
        dx, dy = x - hx, y - hy
        dist = math.hypot(dx, dy)
        if dist >= self.o["head_r"]:
            return hand
        ux, uy = (dx / dist, dy / dist) if dist > 1e-6 else (0.0, -1.0)
        sx, sy = ux * r - dx, uy * r - dy           # deslocamento na tela
        w = (sx, -sy / KY, 0.0)                     # no mundo (x da tela, altura)
        F = self.F
        return add(hand, (sum(a * b for a, b in zip(w, F.right)), sum(a * b for a, b in zip(w, F.up)),
                          sum(a * b for a, b in zip(w, F.fwd))))

    def screen_dir(self):
        """Para onde o personagem olha, na tela (o chão visto de cima, achatado)."""
        f = self.F.fwd
        x, y = f[0], f[2] * 0.8
        n = math.hypot(x, y) or 1.0
        return (x / n, y / n)

    def _face_visible(self):
        return self.facing_cam((0, 0, 1)) > -0.3

    def _hair(self, r, hy, head):
        o, pal = self.o, self.o["pal"]
        style = o["hair_style"]
        if style is None:
            return
        if style == "back":
            # só a nuca e as laterais (o chapéu cobre o topo)
            hb = self.ellipsoid((0, hy - r * 0.1, -r * 0.35), (r * 1.05, r * 0.85, r * 0.85), pal["hair"], group="hair")
            hb.depth = head.depth - 0.3 if self._face_visible() else head.depth + 0.02
            return
        if style == "careca":
            return
        if style == "moicano":       # laterais raspadas: só a crista do meio, da testa à nuca
            for k in range(7):          # phi: 0 = topo, + para a testa, - para a nuca
                phi = math.radians(45 - 155 * k / 6)
                p = (0, hy + r * 0.15 + r * 1.0 * math.cos(phi), r * 1.0 * math.sin(phi))
                self.ellipsoid(p, (r * 0.28, r * 0.32, r * 0.32), pal["hair"], group="hair")
            return
        c = (0, hy + r * 0.3, -r * 0.18)
        if style == "raspado":       # máquina: capa fina colada no crânio
            hair = self.ellipsoid((0, hy + r * 0.2, -r * 0.08), (r * 1.02, r * 0.9, r * 1.02), pal["hair"], group="hair")
            hair.depth = head.depth + 0.02
            if self._face_visible():
                fc = self.P((0, hy - r * 0.3, r * 0.62))
                hair.minus = (fc, r * o.get("face_w", 0.84) * 1.05, r * 0.85)
            return
        hair = self.ellipsoid(c, (r * 1.07, r * 0.98, r * 1.07), pal["hair"], group="hair")
        hair.depth = head.depth + 0.02
        if self._face_visible():
            fc = self.P((0, hy - r * 0.42, r * 0.62))
            hair.minus = (fc, r * o.get("face_w", 0.84), r * 0.78)
        col = pal["hair"]
        # pontas soltas balançam atrasadas do corpo (chicote): k = 0 na raiz, 1 na ponta
        wd = hair_wind(getattr(self, "_pose", {}))

        def whip(p, k):
            return add(p, mul(wd, k * k))

        def strand(a, b, rad, k0=0.0):
            """mecha da raiz a até a ponta b em 2 partes: o meio mexe pouco, a ponta muito"""
            m = whip(_lerp(a, b, 0.55), max(k0, 0.45))
            self.capsule(whip(a, k0), m, rad, col, group="hair")
            self.capsule(m, whip(b, 1.0), rad * 0.92, col, group="hair")
            return whip(b, 1.0)

        if style in ("longo_m", "rabo", "coque") and o.get("part") and self._face_visible():
            for sx in (-1, 1):      # repartido no meio: duas mechas da risca até as têmporas
                self.capsule((sx * r * 0.08, hy + r * 0.95, r * 0.35), whip((sx * r * 0.85, hy + r * 0.2, r * 0.62), 0.25),
                             r * 0.26, col, group="hair", head_off=0.14)
        if style == "long":
            self.capsule((0, hy - r * 0.2, -r * 0.55), (0, hy - r * 1.05, -r * 0.7), r * 0.62, col, group="hair")
        elif style == "longo":      # comprido solto até o meio das costas, cobrindo as laterais
            strand((0, hy - r * 0.1, -r * 0.5), (0, hy - r * 1.55, -r * 0.65), r * 0.78)
            for sx in (-1, 1):
                strand((sx * r * 0.85, hy - r * 0.1, -r * 0.1), (sx * r * 0.8, hy - r * 1.15, -r * 0.25), r * 0.3)
        elif style == "chanel":     # curto reto na altura do queixo
            for sx in (-1, 1):
                self.capsule((sx * r * 0.82, hy, -r * 0.1), whip((sx * r * 0.85, hy - r * 0.7, -r * 0.15), 0.4),
                             r * 0.38, col, group="hair")
            self.capsule((0, hy, -r * 0.6), whip((0, hy - r * 0.7, -r * 0.65), 0.4), r * 0.75, col, group="hair")
        elif style == "rabo":       # rabo de cavalo alto
            top = (0, hy + r * 0.55, -r * 0.85)
            self.ellipsoid(top, (r * 0.32, r * 0.32, r * 0.3), col, group="hair")
            strand(add(top, (0, -r * 0.1, -r * 0.25)), (0, hy - r * 1.2, -r * 1.25), r * 0.36)
        elif style == "cacheado":   # cachos: bolinhas por cima e nas laterais
            for k in range(9):
                ang = k * math.tau / 9
                p = (math.cos(ang) * r * 0.95, hy + r * 0.55 + math.sin(ang) * r * 0.35, -r * 0.3 + math.sin(ang * 2) * r * 0.25)
                self.ellipsoid(whip(p, 0.45), (r * 0.36, r * 0.36, r * 0.36), col, group="hair")
            self.ellipsoid((0, hy + r * 1.0, -r * 0.2), (r * 0.5, r * 0.4, r * 0.5), col, group="hair")
        elif style == "espetado":   # pontas para cima
            for dx, dz, h in ((-0.55, 0.1, 0.9), (0.0, 0.2, 1.1), (0.55, 0.05, 0.95), (-0.3, -0.5, 0.95), (0.35, -0.45, 1.0)):
                a = (dx * r, hy + r * 0.85, dz * r)
                self.capsule(a, whip((dx * r * 1.25, hy + r * (0.85 + h * 0.55), dz * r * 1.2), 0.5), r * 0.24, col, group="hair")
        elif style == "longo_m":    # solto até o ombro
            strand((0, hy - r * 0.1, -r * 0.55), (0, hy - r * 1.0, -r * 0.7), r * 0.72)
            for sx in (-1, 1):
                strand((sx * r * 0.85, hy, -r * 0.15), (sx * r * 0.9, hy - r * 0.85, -r * 0.3), r * 0.3)
        elif style == "coque":      # coque no alto da cabeça
            self.ellipsoid((0, hy + r * 1.05, -r * 0.55), (r * 0.62, r * 0.55, r * 0.62), col, group="hair")
        elif style == "trancas":    # duas tranças caindo à frente dos ombros
            for sx in (-1, 1):
                a = (sx * r * 0.8, hy - r * 0.3, -r * 0.1)
                tip = strand(a, (sx * r * 0.95, hy - r * 1.55, r * 0.2), r * 0.36)
                self.ellipsoid(add(tip, (0, -r * 0.2, 0)), (0.6, 0.5, 0.6), (col[1], col[1]),
                               group="hair", shade=False)     # laço na ponta

    def _eyes(self, r, hy, d):
        o = self.o
        pts, shine = [], []
        glow = "eye" in o["pal"]
        flat = o.get("flat")
        cv = math.radians(o["curva"])               # 1 px para baixo na tela, mesmo no corcunda
        baixo = (0, -math.cos(cv) / RES, math.sin(cv) / RES)
        eye_col = o["pal"].get("eye", (34, 30, 44) if flat else OUTLINE)
        for side in (-1, 1):
            loc = (side * r * o["eye_sep"], hy + r * o["eye_h"], r * 0.92)
            if side > 0 and o.get("eye_l_dx") and self.facing_cam((0, 0, 1)) > 0.95:
                loc = (loc[0] - o["eye_l_dx"] / RES, loc[1], loc[2])   # olho da esquerda da tela, só de frente
            n = (side * o["eye_sep"], 0, 0.92)
            if self.facing_cam(n) > 0.05:
                if flat and o["eye_px"] > 1:
                    # sem contorno: 2 px colados, o de cima mais claro (brilho)
                    shine.append(loc)
                    pts.append(add(loc, baixo))
                    if o.get("lashes"):     # cílio: 1 px no canto de fora, em cima
                        pts.append((loc[0] + side * 1.0 / RES, loc[1] + 1.0 / RES, loc[2]))
                else:
                    pts.append(loc)
                    if o["eye_px"] > 1:
                        pts.append((loc[0], loc[1] - 1.0, loc[2]))
        shine_col = tuple(min(255, c + o.get("eye_shine", 70 if glow else 80)) for c in eye_col)
        drawn = []
        for group, col in ((pts, eye_col), (shine, shine_col)):
            if group:
                dots = self.dots(group, col)
                dots.depth = d + 0.05
                if getattr(self, "side_view", False) or (o.get("eye_inset") and 0.3 < self.facing_cam((0, 0, 1)) < 0.95):
                    self._side_eyes(dots)           # no molde o olho de fora também sairia do rosto na diagonal
                drawn.append(dots)
        if len(drawn) == 2:     # com o tronco inclinado o brilho caía em cima da pupila
            lit = {_out_px(p) for p in drawn[1].pts}
            drawn[0].pts = [(x, y + 1.0 / RES) if _out_px((x, y)) in lit else (x, y) for x, y in drawn[0].pts]

    def _side_eyes(self, dots):
        """Vista lateral (feita da diagonal): os dois olhos na mesma altura e
        1 px para dentro do rosto."""
        hx = self.head_shape.c[0]
        cols = {}
        for x, y in dots.pts:
            cols.setdefault(round(x), []).append(y)
        y0 = min(min(v) for v in cols.values())
        out = {}
        for x, y in dots.pts:
            step = (1 / RES) * (1 if x < hx else -1)
            out[(x + step, y0 + (y - min(cols[round(x)])))] = 1
        dots.pts = list(out)


# Ellipse com recorte (cabelo menos o rosto)
_orig_pixels = Ellipse.pixels


def _ellipse_pixels(self):
    pix = _orig_pixels(self)
    m = getattr(self, "minus", None)
    if m:
        (cx, cy), rx, ry = m
        pix = {p: v for p, v in pix.items()
               if ((p[0] + 0.5 - cx) / rx) ** 2 + ((p[1] + 0.5 - cy) / ry) ** 2 > 1.0}
    return pix


Ellipse.pixels = _ellipse_pixels


# ─── Poses ───────────────────────────────────────────────────────────────────

def pose_idle(i):
    return {"bob": 0.0 if i == 0 else -0.6, "arm_l": (4, 10), "arm_r": (4, 10)}


def pose_walk6(i, rig=None):
    """Andar em 6 quadros (mais suave): passada em cosseno; a perna que vai
    para a frente sobe e dobra o joelho, a de apoio fica quase esticada."""
    t = 2 * math.pi * i / 6
    c, s = math.cos(t), math.sin(t)
    fwd_l = max(0.0, -s)          # perna esquerda indo para a frente (no ar)
    fwd_r = max(0.0, s)
    return {"leg_l": (2.2 * c, fwd_l ** 1.5), "leg_r": (-2.2 * c, fwd_r ** 1.5),
            "arm_l": (-28 * c, 8), "arm_r": (28 * c, 8), "bob": 0.8 * abs(s),
            "knee_l": 0.3 + 0.5 * fwd_l, "knee_r": 0.3 + 0.5 * fwd_r}


RUN = [  # (passo esq, passo dir, balanço do braço, bob, perna erguida)
    (3.4, -3.2, 55, 0.0, None),
    (0.8, -0.8, 18, 1.2, "r"),
    (-3.2, 3.4, -55, 0.0, None),
    (-0.8, 0.8, -18, 1.2, "l"),
]


def pose_run(i, rig=None):
    """Corrida: tronco para a frente, braços altos e dobrados, passada longa."""
    sl, sr, arm, bob, up = RUN[i]
    return {"leg_l": (sl, 1.8 if up == "l" else 0.3 if sl < 0 else 0.0),
            "leg_r": (sr, 1.8 if up == "r" else 0.3 if sr < 0 else 0.0),
            "arm_l": (-arm, 22), "arm_r": (arm, 22), "bob": bob, "lean": 12, "elbow": 50,
            "knee_l": 0.9 if sl > -1 else 0.4, "knee_r": 0.9 if sr > -1 else 0.4}


def pose_run6(i, rig=None):
    """Corrida em 6 quadros: a mesma pose da pose_run, em curva contínua."""
    t = 2 * math.pi * i / 6
    c, s = math.cos(t), math.sin(t)
    fwd_l, fwd_r = max(0.0, -s), max(0.0, s)
    return {"leg_l": (3.3 * c, 1.8 * fwd_l ** 1.5 + 0.3 * max(0.0, -c)),
            "leg_r": (-3.3 * c, 1.8 * fwd_r ** 1.5 + 0.3 * max(0.0, c)),
            "arm_l": (-55 * c, 22), "arm_r": (55 * c, 22), "bob": 1.2 * abs(s), "lean": 12, "elbow": 50,
            "knee_l": 0.4 + 0.5 * max(fwd_l, max(0.0, c)), "knee_r": 0.4 + 0.5 * max(fwd_r, max(0.0, -c))}


# Corrida em 8 quadros, por perna: (passo, altura, joelho). Pé no chão nos 2 primeiros: entre
# um e outro ele recua o que o chão anda (não desliza; altura negativa = o tronco inclinado
# ergue o pé de trás); nos outros 6 volta pelo ar.
RUN_LEG = [(3.5, 0.0, 0.9), (-3.4, -0.8, 0.2), (-3.8, 0.6, 0.6), (-2.4, 1.9, 1.0),
           (-0.3, 2.2, 1.1), (1.9, 1.8, 1.0), (3.4, 1.1, 0.8), (3.8, 0.4, 0.8)]


def pose_run8(i, rig=None):
    """Tronco e altura como na pose_run6: baixo quando o pé cai, alto no empurrão e no voo."""
    (sl, ul, kl), (sr, ur, kr) = RUN_LEG[i % 8], RUN_LEG[(i + 4) % 8]
    c = math.cos(2 * math.pi * i / 8)
    return {"leg_l": (sl, ul), "leg_r": (sr, ur), "knee_l": kl, "knee_r": kr, "arm_l": (-55 * c, 22),
            "arm_r": (55 * c, 22), "bob": 1.04 if i % 4 else 0.0, "lean": 12, "elbow": 50}


LUZES = {"agua": ((92, 178, 214), (56, 128, 180), (214, 244, 250)), "resina": ((232, 158, 52), (180, 104, 36), (255, 224, 140)),
         "gelo": ((168, 220, 238), (112, 172, 208), (244, 254, 255)), "lua": ((198, 200, 246), (138, 140, 210), (255, 255, 246)),
         "fogo": ((240, 140, 52), (196, 78, 40), (255, 232, 150)), "sol": ((246, 214, 112), (210, 158, 62), (255, 252, 226)),
         "po": ((246, 200, 226), (206, 140, 190), (255, 250, 230))}


def luz(cor, r, mao=0, boca=False):
    """Bola de luz do raio r: entre as mãos, na mão (1 ou -1) ou na boca."""
    base, sombra, miolo = LUZES[cor]

    def fn(rig):
        hr = rig.o["head_r"]
        c = add(rig.head_c, (0, -0.45 * hr, 1.1 * hr)) if boca else add(rig.hands[mao], (0, 0, 1.2)) if mao else add(_lerp(rig.hands[-1], rig.hands[1], 0.5), (0, 0, 1.4))
        rig.ellipsoid(c, (r, r, r), (base, sombra), bias=2.6, outline=False, shade=False, group="fluxo")
        rig.ellipsoid(c, (r * 0.55,) * 3, (miolo,) * 2, bias=3.2, outline=False, shade=False, group="fluxo2")
    return fn


def flux_glow(r):
    """Luz do Fluxo entre as mãos, do tamanho r."""
    def fn(rig):
        c = add(_lerp(rig.hands[-1], rig.hands[1], 0.5), (0, 0, 1.4))
        rig.ellipsoid(c, (r, r, r), ((127, 227, 240), (76, 178, 214)), bias=2.6, outline=False, shade=False, group="fluxo")
        rig.ellipsoid(c, (r * 0.55,) * 3, ((236, 255, 255),) * 2, bias=3.2, outline=False, shade=False, group="fluxo2")
    return fn


DASH = [  # arrancada e esticado: tronco bem à frente, braços para trás
    {"leg_l": (2.6, 0.8), "leg_r": (-3.4, 0.6), "knee_l": 1.0, "knee_r": 0.3,
     "arm_l": (-55, 32), "arm_r": (-55, 32), "elbow": 15, "bob": 0.4, "lean": 24},
    {"leg_l": (3.0, 1.0), "leg_r": (-3.8, 0.9), "knee_l": 1.1, "knee_r": 0.2,
     "arm_l": (-62, 36), "arm_r": (-62, 36), "elbow": 10, "bob": 0.8, "lean": 28},
]


def pose_dash(i, rig=None):
    return dict(DASH[i])


# Freada no fim da arrancada, por quadro: (passo do pé da frente, do pé de trás, joelho da
# frente, de trás, resto da pose). O pé da frente finca e o corpo cai para trás e afunda na
# perna de trás; os braços, que vinham atrás, abrem; o peso volta e ele se endireita.
FREIA = [
    (4.6, -2.6, 0.4, 0.8, {"arm_l": (-24, 46), "arm_r": (-30, 42), "elbow": 20, "bob": -0.8, "lean": 2}),
    (5.6, -3.4, 0.2, 2.0, {"arm_l": (34, 60), "arm_r": (-28, 58), "elbow": 25, "bob": -2.2, "lean": -15}),
    (5.2, -3.2, 0.4, 2.0, {"arm_l": (28, 52), "arm_r": (-22, 50), "elbow": 30, "bob": -2.0, "lean": -11}),
    (2.8, -1.8, 0.8, 1.0, {"arm_l": (6, 26), "arm_r": (-6, 26), "elbow": 25, "bob": -1.0, "lean": 4}),
]


def pose_freia(i, rig=None):
    zf, zt, kf, kt, resto = FREIA[i]
    a = math.radians(-resto["lean"])
    chao = lambda z: (z, (1.2 - z * math.sin(a)) / math.cos(a) - 1.2)     # o tronco inclina, o pé não sai do chão
    return dict(resto, leg_l=chao(zf), leg_r=chao(zt), knee_l=kf, knee_r=kt)


def _planta(p):
    """Pés no chão com o tronco inclinado: leg_l e leg_r são só o passo."""
    a = math.radians(-p.get("lean", 0))
    return dict(p, **{k: (p[k], (1.2 - p[k] * math.sin(a)) / math.cos(a) - 1.2) for k in ("leg_l", "leg_r")})


# Especial de cada povo (tecla E; o que faz está em data/world/especiais.json), em 6 quadros:
# recolhe, segura, sai, ACERTA, acompanha, volta. Exagerado de propósito: é o golpe crítico.
GUARDA = (0.15, 0.9, -0.45)            # a arma fica para trás e para cima: quem bate é o corpo
ESPECIAL = {
    "dude": [   # soco forte: o braço vai todo atrás, o corpo torce e o punho atravessa
        {"arm_r": (-45, 26), "elbow_r": 40, "arm_l": (50, 20), "lean": -8, "bob": -0.6, "leg_l": 1.6, "leg_r": -1.4, "twist": -20},
        {"arm_r": (-82, 34), "elbow_r": 55, "arm_l": (72, 24), "lean": -17, "bob": -1.8, "leg_l": 2.2, "leg_r": -2.4, "knee_l": 0.8, "knee_r": 1.4, "twist": -38},
        {"arm_r": (86, 8), "arm_l": (-20, 30), "lean": 8, "bob": -0.8, "leg_l": 3.6, "leg_r": -2.8, "twist": 25},
        {"arm_r": (112, 0), "arm_l": (-58, 36), "lean": 15, "bob": -1.4, "leg_l": 4.6, "leg_r": -3.8, "knee_l": 1.6, "twist": 62, "ahead": {"arm_r": (112, -34), "twist": 74}},
        {"arm_r": (100, -14), "arm_l": (-46, 34), "lean": 13, "bob": -1.2, "leg_l": 4.2, "leg_r": -3.4, "knee_l": 1.4, "twist": 58, "ahead": {"arm_r": (100, -44), "twist": 70}},
        {"arm_r": (34, 12), "arm_l": (-10, 18), "lean": 6, "bob": -0.5, "leg_l": 2.2, "leg_r": -1.8, "twist": 12}],
    "anao": [   # cabeçada: arqueia para trás e desce a testa
        {"arm_r": (20, 34), "arm_l": (20, 34), "elbow": 40, "lean": -10, "bob": -0.4, "leg_l": 1.6, "leg_r": -1.2},
        {"arm_r": (38, 56), "arm_l": (38, 56), "elbow": 50, "lean": -24, "bob": -1.2, "leg_l": 2.4, "leg_r": -1.8, "knee_r": 1.4},
        {"arm_r": (-30, 44), "arm_l": (-30, 44), "lean": 18, "bob": -0.6, "leg_l": 3.4, "leg_r": -2.4},
        {"arm_r": (-74, 44), "arm_l": (-74, 44), "lean": 32, "bob": -1.0, "leg_l": 4.2, "leg_r": -3.2, "knee_l": 1.8},
        {"arm_r": (-60, 40), "arm_l": (-60, 40), "lean": 27, "bob": -1.0, "leg_l": 4.0, "leg_r": -3.0, "knee_l": 1.6},
        {"arm_r": (-16, 24), "arm_l": (-16, 24), "lean": 12, "bob": -0.6, "leg_l": 2.0, "leg_r": -1.6}],
    "mage": [   # soco com Fluxo: junta as mãos no quadril e empurra com as duas
        {"arm_r": (-20, 14), "arm_l": (20, -10), "elbow": 40, "lean": -4, "bob": -0.8, "leg_l": 1.4, "leg_r": -1.4, "fx": [flux_glow(1.1)]},
        {"arm_r": (-48, 10), "arm_l": (4, -26), "elbow": 55, "lean": -13, "bob": -2.0, "leg_l": 2.0, "leg_r": -2.4, "knee_l": 0.8, "knee_r": 1.4, "twist": -36, "fx": [flux_glow(2.0)]},
        {"arm_r": (64, -6), "arm_l": (64, -6), "lean": 8, "bob": -1.0, "leg_l": 3.2, "leg_r": -2.6, "fx": [flux_glow(1.6)]},
        {"arm_r": (90, -8), "arm_l": (90, -8), "lean": 17, "bob": -1.8, "leg_l": 4.2, "leg_r": -3.6, "knee_l": 1.6, "fx": [flux_glow(2.6)]},
        {"arm_r": (88, 4), "arm_l": (88, 4), "lean": 12, "bob": -1.6, "leg_l": 4.0, "leg_r": -3.4, "knee_l": 1.4, "fx": [flux_glow(1.2)]},
        {"arm_r": (36, 12), "arm_l": (36, 12), "lean": 3, "bob": -0.6, "leg_l": 2.0, "leg_r": -1.8}],
    "salino": [  # giro de cauda: agacha, abre os braços e a cauda varre (o jogo gira o corpo)
        {"arm_r": (30, 20), "arm_l": (-30, 24), "elbow": 40, "lean": 6, "bob": -1.0, "leg_l": 1.8, "leg_r": -1.4, "twist": -24},
        {"arm_r": (52, 10), "arm_l": (-46, 30), "elbow": 45, "lean": 16, "bob": -2.4, "leg_l": 2.6, "leg_r": -2.2, "knee_l": 1.4, "knee_r": 1.4, "twist": -40},
        {"arm_r": (0, 74), "arm_l": (0, 74), "lean": 24, "bob": -2.0, "leg_l": 2.4, "leg_r": -2.4, "knee_l": 1.2, "varre": 1.0},
        {"arm_r": (-10, 84), "arm_l": (-10, 84), "lean": 28, "bob": -2.2, "leg_l": 2.8, "leg_r": -2.8, "knee_l": 1.4, "varre": 1.0},
        {"arm_r": (-10, 70), "arm_l": (-10, 70), "lean": 20, "bob": -1.8, "leg_l": 2.6, "leg_r": -2.4, "knee_l": 1.0, "varre": 0.8},
        {"arm_r": (0, 34), "arm_l": (0, 34), "lean": 8, "bob": -0.8, "leg_l": 1.6, "leg_r": -1.4, "varre": 0.3}],
    "cauri": [  # chifrada: baixa a cabeça, avança rente e joga para cima
        {"arm_r": (-24, 26), "arm_l": (-24, 26), "lean": 16, "bob": -0.8, "leg_l": 1.4, "leg_r": -1.8},
        {"arm_r": (-52, 34), "arm_l": (-52, 34), "lean": 38, "bob": -2.4, "leg_l": 2.4, "leg_r": -3.0, "knee_l": 1.6, "knee_r": 1.0},
        {"arm_r": (-70, 38), "arm_l": (-70, 38), "lean": 42, "bob": -2.0, "leg_l": 4.0, "leg_r": -3.6, "knee_l": 1.6},
        {"arm_r": (-30, 62), "arm_l": (-30, 62), "lean": -16, "bob": 0.6, "leg_l": 3.4, "leg_r": -2.6},
        {"arm_r": (-14, 52), "arm_l": (-14, 52), "lean": -20, "bob": 0.4, "leg_l": 3.2, "leg_r": -2.4},
        {"arm_r": (-4, 24), "arm_l": (-4, 24), "lean": -4, "bob": -0.2, "leg_l": 1.8, "leg_r": -1.4}],
    "ribeirino": [  # jato d'água: junta a água na palma e empurra
        {"arm_r": (-24, 20), "arm_l": (36, 18), "elbow": 45, "lean": -4, "bob": -0.6, "leg_l": 1.4, "leg_r": -1.4, "fx": [luz("agua", 0.9)]},
        {"arm_r": (-54, 18), "arm_l": (62, 10), "elbow": 50, "lean": -14, "bob": -1.8, "leg_l": 2.2, "leg_r": -2.4, "knee_l": 0.8, "knee_r": 1.4, "twist": -34, "fx": [luz("agua", 1.8, mao=1)]},
        {"arm_r": (70, 0), "arm_l": (-10, 30), "lean": 8, "bob": -0.8, "leg_l": 3.4, "leg_r": -2.6, "twist": 14, "fx": [luz("agua", 1.6, mao=1)]},
        {"arm_r": (96, 0), "arm_l": (-40, 34), "lean": 14, "bob": -1.6, "leg_l": 4.2, "leg_r": -3.6, "knee_l": 1.6, "twist": 34, "ahead": {"arm_r": (96, -24)}, "fx": [luz("agua", 2.2, mao=1)]},
        {"arm_r": (92, 4), "arm_l": (-34, 32), "lean": 10, "bob": -1.4, "leg_l": 4.0, "leg_r": -3.4, "knee_l": 1.4, "twist": 30, "ahead": {"arm_r": (92, -20)}, "fx": [luz("agua", 1.2, mao=1)]},
        {"arm_r": (34, 12), "arm_l": (-8, 18), "lean": 3, "bob": -0.5, "leg_l": 2.0, "leg_r": -1.8, "twist": 8}],
    "verdanos": [  # galhada no chão: ergue o corpo e crava os galhos
        {"arm_r": (30, 40), "arm_l": (30, 40), "elbow": 20, "lean": -10, "bob": 0.4, "leg_l": 1.4, "leg_r": -1.2},
        {"arm_r": (60, 62), "arm_l": (60, 62), "elbow": 20, "lean": -26, "bob": 0.8, "leg_l": 2.2, "leg_r": -1.8},
        {"arm_r": (20, 50), "arm_l": (20, 50), "lean": 26, "bob": -1.0, "leg_l": 3.2, "leg_r": -2.4},
        {"arm_r": (34, 30), "arm_l": (34, 30), "lean": 34, "bob": -3.6, "leg_l": 3.8, "leg_r": -3.0, "knee_l": 2.0, "knee_r": 1.0},
        {"arm_r": (32, 32), "arm_l": (32, 32), "lean": 31, "bob": -3.4, "leg_l": 3.8, "leg_r": -3.0, "knee_l": 2.0, "knee_r": 1.0},
        {"arm_r": (10, 22), "arm_l": (10, 22), "lean": 6, "bob": -1.0, "leg_l": 2.0, "leg_r": -1.6}],
    "ambaro": [  # cuspe de resina: enche o peito e joga a cabeça à frente
        {"arm_r": (-10, 26), "arm_l": (-10, 26), "elbow": 20, "lean": -8, "bob": 0.0, "leg_l": 1.2, "leg_r": -1.2},
        {"arm_r": (-34, 46), "arm_l": (-34, 46), "elbow": 30, "lean": -24, "bob": -0.8, "leg_l": 2.0, "leg_r": -2.0, "knee_r": 1.0, "fx": [luz("resina", 1.0, boca=True)]},
        {"arm_r": (-44, 34), "arm_l": (-44, 34), "lean": 12, "bob": -0.4, "leg_l": 2.8, "leg_r": -2.2, "fx": [luz("resina", 1.5, boca=True)]},
        {"arm_r": (-62, 34), "arm_l": (-62, 34), "lean": 28, "bob": -0.8, "leg_l": 3.4, "leg_r": -2.8, "knee_l": 1.2, "fx": [luz("resina", 1.8, boca=True)]},
        {"arm_r": (-50, 32), "arm_l": (-50, 32), "lean": 22, "bob": -0.8, "leg_l": 3.2, "leg_r": -2.6, "knee_l": 1.0},
        {"arm_r": (-14, 20), "arm_l": (-14, 20), "lean": 6, "bob": -0.3, "leg_l": 1.6, "leg_r": -1.4}],
    "cinzento": [  # salto da sombra: encolhe, some, e já corta por trás com as duas mãos
        {"arm_r": (40, -10), "arm_l": (40, -10), "elbow": 40, "lean": 14, "bob": -1.4, "leg_l": 1.6, "leg_r": -1.6, "knee_l": 0.8},
        {"arm_r": (58, -24), "arm_l": (58, -24), "elbow": 60, "lean": 30, "bob": -3.2, "leg_l": 2.0, "leg_r": -2.0, "knee_l": 2.2, "knee_r": 1.4},
        {"arm_r": (-60, 50), "arm_l": (-60, 50), "lean": 20, "bob": 0.6, "leg_l": 3.0, "leg_r": -3.0},
        {"arm_r": (80, -26), "arm_l": (80, -26), "lean": 24, "bob": -1.6, "leg_l": 4.2, "leg_r": -3.6, "knee_l": 1.8},
        {"arm_r": (60, -34), "arm_l": (60, -34), "lean": 20, "bob": -1.6, "leg_l": 4.0, "leg_r": -3.4, "knee_l": 1.6},
        {"arm_r": (20, 10), "arm_l": (20, 10), "lean": 8, "bob": -0.6, "leg_l": 1.8, "leg_r": -1.6}],
    "glaciani": [  # sopro de gelo: puxa o ar com os braços abertos e sopra com as mãos em volta da boca
        {"arm_r": (0, 50), "arm_l": (0, 50), "elbow": 10, "lean": -8, "bob": 0.2, "leg_l": 1.4, "leg_r": -1.2},
        {"arm_r": (-20, 76), "arm_l": (-20, 76), "elbow": 10, "lean": -20, "bob": 0.4, "leg_l": 2.2, "leg_r": -2.0, "fx": [luz("gelo", 0.8, boca=True)]},
        {"arm_r": (80, -10), "arm_l": (80, -10), "elbow": 50, "lean": 6, "bob": -0.6, "leg_l": 3.0, "leg_r": -2.4, "fx": [luz("gelo", 1.4, boca=True)]},
        {"arm_r": (96, -14), "arm_l": (96, -14), "elbow": 40, "lean": 20, "bob": -1.2, "leg_l": 3.8, "leg_r": -3.2, "knee_l": 1.4, "fx": [luz("gelo", 2.0, boca=True)]},
        {"arm_r": (92, -10), "arm_l": (92, -10), "elbow": 40, "lean": 17, "bob": -1.2, "leg_l": 3.8, "leg_r": -3.2, "knee_l": 1.4, "fx": [luz("gelo", 1.3, boca=True)]},
        {"arm_r": (30, 12), "arm_l": (30, 12), "elbow": 10, "lean": 5, "bob": -0.4, "leg_l": 1.8, "leg_r": -1.6}],
    "ferano": [  # bote: quase deita no chão e salta com as garras na frente
        {"arm_r": (20, 20), "arm_l": (20, 20), "elbow": 30, "lean": 20, "bob": -1.6, "leg_l": 1.6, "leg_r": -2.0, "knee_l": 1.0},
        {"arm_r": (46, 22), "arm_l": (46, 22), "elbow": 30, "lean": 44, "bob": -3.8, "leg_l": 2.4, "leg_r": -2.8, "knee_l": 2.6, "knee_r": 1.6},
        {"arm_r": (120, 26), "arm_l": (120, 26), "lean": 34, "bob": 1.0, "leg_l": -1.6, "leg_r": -4.4, "knee_r": 0.4},
        {"arm_r": (74, -8), "arm_l": (74, -8), "lean": 40, "bob": -1.6, "leg_l": 4.2, "leg_r": -4.0, "knee_l": 1.8},
        {"arm_r": (40, -16), "arm_l": (40, -16), "lean": 36, "bob": -2.0, "leg_l": 4.0, "leg_r": -3.6, "knee_l": 1.8},
        {"arm_r": (14, 14), "arm_l": (14, 14), "lean": 14, "bob": -0.8, "leg_l": 2.0, "leg_r": -1.8}],
    "lunari": [  # feixe da lua: ergue as mãos para o céu e desce a luz à frente
        {"arm_r": (80, 18), "arm_l": (80, 18), "lean": -4, "bob": 0.2, "leg_l": 1.0, "leg_r": -1.0, "fx": [luz("lua", 1.0)]},
        {"arm_r": (164, 14), "arm_l": (164, 14), "lean": -12, "bob": 0.8, "leg_l": 1.6, "leg_r": -1.6, "fx": [luz("lua", 2.4)]},
        {"arm_r": (120, 0), "arm_l": (120, 0), "lean": 2, "bob": 0.0, "leg_l": 2.4, "leg_r": -2.0, "fx": [luz("lua", 2.0)]},
        {"arm_r": (92, -8), "arm_l": (92, -8), "lean": 12, "bob": -1.0, "leg_l": 3.4, "leg_r": -3.0, "knee_l": 1.2, "fx": [luz("lua", 2.6)]},
        {"arm_r": (90, -4), "arm_l": (90, -4), "lean": 10, "bob": -1.0, "leg_l": 3.4, "leg_r": -3.0, "knee_l": 1.2, "fx": [luz("lua", 1.6)]},
        {"arm_r": (40, 10), "arm_l": (40, 10), "lean": 2, "bob": -0.3, "leg_l": 1.6, "leg_r": -1.4}],
    "musgari": [  # nuvem de esporos: se encolhe apertando o corpo e se abre de uma vez
        {"arm_r": (30, 0), "arm_l": (30, 0), "elbow": 40, "lean": 10, "bob": -1.2, "leg_l": 1.0, "leg_r": -1.0, "knee_l": 0.6, "knee_r": 0.6},
        {"arm_r": (54, -30), "arm_l": (54, -30), "elbow": 70, "lean": 26, "bob": -3.4, "leg_l": 1.4, "leg_r": -1.4, "knee_l": 2.0, "knee_r": 2.0},
        {"arm_r": (0, 60), "arm_l": (0, 60), "lean": -4, "bob": 0.4, "leg_l": 1.8, "leg_r": -1.8},
        {"arm_r": (-10, 104), "arm_l": (-10, 104), "lean": -14, "bob": 1.0, "leg_l": 2.2, "leg_r": -2.2},
        {"arm_r": (-10, 92), "arm_l": (-10, 92), "lean": -10, "bob": 0.6, "leg_l": 2.0, "leg_r": -2.0},
        {"arm_r": (0, 34), "arm_l": (0, 34), "lean": -2, "bob": 0.0, "leg_l": 1.2, "leg_r": -1.2}],
    "marechal": [  # pisão: levanta o joelho alto, segura, e desce o pé
        {"arm_r": (-20, 40), "arm_l": (-20, 40), "elbow": 20, "lean": -6, "bob": 0.0, "leg_l": (0.0, 0.0), "leg_r": (0.8, 1.6), "knee_r": 1.4},
        {"arm_r": (-30, 74), "arm_l": (-30, 74), "elbow": 20, "lean": -18, "bob": 0.6, "leg_l": (-0.6, 0.0), "leg_r": (2.8, 4.6), "knee_r": 2.6},
        {"arm_r": (10, 56), "arm_l": (10, 56), "lean": 4, "bob": 0.4, "leg_l": (-1.4, 0.0), "leg_r": (3.4, 2.2), "knee_r": 1.8},
        {"arm_r": (30, 60), "arm_l": (30, 60), "lean": 22, "bob": -2.8, "leg_l": (-2.8, 0.4), "leg_r": (3.6, -0.6), "knee_r": 2.0, "knee_l": 1.4},
        {"arm_r": (26, 52), "arm_l": (26, 52), "lean": 19, "bob": -2.6, "leg_l": (-2.8, 0.4), "leg_r": (3.6, -0.5), "knee_r": 1.8, "knee_l": 1.2},
        {"arm_r": (4, 26), "arm_l": (4, 26), "lean": 6, "bob": -0.8, "leg_l": (-1.4, 0.0), "leg_r": (1.8, 0.0)}],
    "ignari": [  # a chama estoura: junta os punhos, cresce e explode para os lados
        {"arm_r": (50, -10), "arm_l": (50, -10), "elbow": 50, "lean": 8, "bob": -1.0, "leg_l": 1.4, "leg_r": -1.4, "knee_l": 0.6, "knee_r": 0.6, "fx": [luz("fogo", 1.0)]},
        {"arm_r": (60, -30), "arm_l": (60, -30), "elbow": 70, "lean": 22, "bob": -3.0, "leg_l": 2.0, "leg_r": -2.0, "knee_l": 1.8, "knee_r": 1.8, "fx": [luz("fogo", 2.2)]},
        {"arm_r": (20, 60), "arm_l": (20, 60), "lean": 0, "bob": -0.4, "leg_l": 2.4, "leg_r": -2.4},
        {"arm_r": (-20, 86), "arm_l": (-20, 86), "elbow": -10, "lean": -18, "bob": 0.6, "leg_l": 3.0, "leg_r": -3.0},
        {"arm_r": (-20, 78), "arm_l": (-20, 78), "lean": -14, "bob": 0.2, "leg_l": 2.8, "leg_r": -2.8},
        {"arm_r": (-4, 30), "arm_l": (-4, 30), "lean": -3, "bob": -0.2, "leg_l": 1.6, "leg_r": -1.6}],
    "ferrugem": [  # vapor: trava o corpo, prende a pressão e se inclina soltando tudo
        {"arm_r": (10, 26), "arm_l": (10, 26), "elbow": 50, "lean": -4, "bob": -0.8, "leg_l": 1.6, "leg_r": -1.4},
        {"arm_r": (20, 34), "arm_l": (20, 34), "elbow": 80, "lean": -14, "bob": -2.2, "leg_l": 2.4, "leg_r": -2.2, "knee_l": 1.2, "knee_r": 1.4},
        {"arm_r": (-20, 40), "arm_l": (-20, 40), "elbow": 30, "lean": 12, "bob": -1.2, "leg_l": 3.2, "leg_r": -2.6},
        {"arm_r": (-46, 44), "arm_l": (-46, 44), "elbow": 10, "lean": 22, "bob": -1.6, "leg_l": 4.0, "leg_r": -3.6, "knee_l": 1.6},
        {"arm_r": (-42, 42), "arm_l": (-42, 42), "elbow": 10, "lean": 19, "bob": -1.4, "leg_l": 3.8, "leg_r": -3.4, "knee_l": 1.5},
        {"arm_r": (-10, 22), "arm_l": (-10, 22), "elbow": 10, "lean": 8, "bob": -0.5, "leg_l": 1.8, "leg_r": -1.6}],
    "umbrali": [  # cacos: chama os pedaços com o braço atrás e varre a mão à frente
        {"arm_r": (-10, 50), "arm_l": (20, 20), "lean": -4, "bob": 0.0, "leg_l": 1.4, "leg_r": -1.2, "twist": -16},
        {"arm_r": (-40, 92), "arm_l": (40, 14), "elbow": 10, "lean": -14, "bob": -0.6, "leg_l": 2.2, "leg_r": -2.0, "knee_r": 1.0, "twist": -40},
        {"arm_r": (60, 50), "arm_l": (0, 26), "lean": 6, "bob": -0.6, "leg_l": 3.0, "leg_r": -2.4, "twist": 20},
        {"arm_r": (100, 0), "arm_l": (-40, 40), "lean": 14, "bob": -1.2, "leg_l": 4.0, "leg_r": -3.4, "knee_l": 1.4, "twist": 48, "ahead": {"arm_r": (100, -30)}},
        {"arm_r": (92, -6), "arm_l": (-34, 36), "lean": 11, "bob": -1.0, "leg_l": 3.8, "leg_r": -3.2, "knee_l": 1.2, "twist": 42, "ahead": {"arm_r": (92, -34)}},
        {"arm_r": (36, 14), "arm_l": (-8, 20), "lean": 3, "bob": -0.4, "leg_l": 1.8, "leg_r": -1.6, "twist": 10}],
    "pedrino": [  # vira rocha: bate os punhos no peito e se fecha
        {"arm_r": (40, 30), "arm_l": (40, 30), "elbow": 20, "lean": -6, "bob": 0.0, "leg_l": 1.2, "leg_r": -1.2},
        {"arm_r": (60, 60), "arm_l": (60, 60), "elbow": 30, "lean": -16, "bob": 0.4, "leg_l": 1.8, "leg_r": -1.8},
        {"arm_r": (60, -10), "arm_l": (60, -10), "elbow": 50, "lean": 14, "bob": -2.0, "leg_l": 1.6, "leg_r": -1.6, "knee_l": 1.4, "knee_r": 1.4},
        {"arm_r": (58, -36), "arm_l": (58, -36), "elbow": 80, "lean": 34, "bob": -4.4, "leg_l": 1.4, "leg_r": -1.4, "knee_l": 2.8, "knee_r": 2.8},
        {"arm_r": (58, -36), "arm_l": (58, -36), "elbow": 80, "lean": 33, "bob": -4.2, "leg_l": 1.4, "leg_r": -1.4, "knee_l": 2.8, "knee_r": 2.8},
        {"arm_r": (30, 10), "arm_l": (30, 10), "elbow": 30, "lean": 10, "bob": -1.6, "leg_l": 1.2, "leg_r": -1.2, "knee_l": 0.8, "knee_r": 0.8}],
    "aurino": [  # clarão: junta as mãos no peito, sobe na ponta do pé e abre
        {"arm_r": (60, -16), "arm_l": (60, -16), "elbow": 60, "lean": 4, "bob": -0.6, "leg_l": 0.8, "leg_r": -0.8, "fx": [luz("sol", 0.9)]},
        {"arm_r": (70, -24), "arm_l": (70, -24), "elbow": 70, "lean": 16, "bob": -1.8, "leg_l": 1.2, "leg_r": -1.2, "knee_l": 1.0, "knee_r": 1.0, "fx": [luz("sol", 2.0)]},
        {"arm_r": (90, 40), "arm_l": (90, 40), "lean": -6, "bob": 0.8, "leg_l": 1.0, "leg_r": -1.0, "fx": [luz("sol", 1.4)]},
        {"arm_r": (60, 116), "arm_l": (60, 116), "lean": -14, "bob": 1.4, "leg_l": 1.2, "leg_r": -1.2},
        {"arm_r": (50, 104), "arm_l": (50, 104), "lean": -11, "bob": 1.0, "leg_l": 1.2, "leg_r": -1.2},
        {"arm_r": (10, 40), "arm_l": (10, 40), "lean": -2, "bob": 0.2, "leg_l": 0.8, "leg_r": -0.8}],
    "brennan": [  # arremesso do fardo: puxa das costas por cima do ombro e lança com as duas mãos
        {"arm_r": (120, 24), "arm_l": (120, 24), "elbow": 60, "lean": -4, "bob": -0.4, "leg_l": 1.4, "leg_r": -1.2},
        {"arm_r": (190, 18), "arm_l": (190, 18), "elbow": 50, "lean": -24, "bob": -0.8, "leg_l": 2.4, "leg_r": -2.2, "knee_r": 1.4},
        {"arm_r": (140, 6), "arm_l": (140, 6), "lean": 6, "bob": 0.0, "leg_l": 3.2, "leg_r": -2.4},
        {"arm_r": (88, 0), "arm_l": (88, 0), "sem_fardo": True, "lean": 28, "bob": -1.4, "leg_l": 4.2, "leg_r": -3.4, "knee_l": 1.8},
        {"arm_r": (64, 2), "arm_l": (64, 2), "sem_fardo": True, "lean": 30, "bob": -1.6, "leg_l": 4.0, "leg_r": -3.2, "knee_l": 1.8},
        {"arm_r": (20, 14), "arm_l": (20, 14), "sem_fardo": True, "lean": 10, "bob": -0.6, "leg_l": 1.8, "leg_r": -1.6}],
    "velados": [  # deixa o véu: cruza os braços puxando o pano e solta para trás
        {"arm_r": (50, -20), "arm_l": (50, -20), "elbow": 40, "lean": 6, "bob": -0.6, "leg_l": 1.2, "leg_r": -1.4},
        {"arm_r": (70, -44), "arm_l": (70, -44), "elbow": 60, "lean": 18, "bob": -2.4, "leg_l": 2.2, "leg_r": -2.2, "knee_l": 1.6, "knee_r": 1.0},
        {"arm_r": (30, 60), "arm_l": (30, 60), "lean": -14, "bob": 1.0, "leg_l": 2.6, "leg_r": -1.0},
        {"arm_r": (54, 84), "arm_l": (54, 84), "lean": -22, "bob": -0.8, "leg_l": 3.6, "leg_r": -2.6, "knee_r": 1.6},
        {"arm_r": (44, 70), "arm_l": (44, 70), "lean": -16, "bob": -1.0, "leg_l": 3.2, "leg_r": -2.4, "knee_r": 1.4},
        {"arm_r": (10, 26), "arm_l": (10, 26), "lean": -4, "bob": -0.4, "leg_l": 1.6, "leg_r": -1.4}],
    "sibilantes": [  # bote com as presas: o tronco recua enrolado e se lança inteiro
        {"arm_r": (-24, 26), "arm_l": (-24, 26), "lean": -12, "bob": -0.6},
        {"arm_r": (-46, 40), "arm_l": (-46, 40), "elbow": 20, "lean": -32, "bob": -1.4},
        {"arm_r": (-54, 34), "arm_l": (-54, 34), "lean": 22, "bob": 0.4},
        {"arm_r": (-66, 34), "arm_l": (-66, 34), "lean": 48, "bob": -0.6},
        {"arm_r": (-58, 32), "arm_l": (-58, 32), "lean": 42, "bob": -0.6},
        {"arm_r": (-14, 20), "arm_l": (-14, 20), "lean": 12, "bob": 0.0}],
    "vultari": [  # mergulho: abre as asas no alto, fecha e cai de pés na frente
        {"arm_r": (-10, 70), "arm_l": (-10, 70), "lean": 4, "bob": -1.4, "leg_l": (0.6, 0.0), "leg_r": (-0.8, 0.0), "knee_l": 0.8, "knee_r": 0.8},
        {"arm_r": (-10, 128), "arm_l": (-10, 128), "lean": -6, "bob": 1.0, "leg_l": (-0.8, 0.8), "leg_r": (-1.4, 1.2), "knee_l": 0.6, "knee_r": 0.6},
        {"arm_r": (-70, 40), "arm_l": (-70, 40), "lean": 24, "bob": 0.6, "leg_l": (1.8, 1.4), "leg_r": (2.4, 1.8), "knee_l": 0.8, "knee_r": 0.8},
        {"arm_r": (-24, 84), "arm_l": (-24, 84), "lean": -4, "bob": -2.8, "leg_l": (3.0, -0.2), "leg_r": (1.6, -0.2), "knee_l": 2.0, "knee_r": 2.0},
        {"arm_r": (-20, 74), "arm_l": (-20, 74), "lean": 4, "bob": -2.4, "leg_l": (2.8, -0.2), "leg_r": (1.4, -0.2), "knee_l": 1.8, "knee_r": 1.8},
        {"arm_r": (-10, 36), "arm_l": (-10, 36), "lean": 6, "bob": -0.8, "leg_l": (1.2, 0.0), "leg_r": (-0.4, 0.0), "knee_l": 0.6}],
    "fairy": [  # pó de encanto: junta as mãos sob o queixo, rodopia e solta o pó
        {"arm_r": (60, -14), "arm_l": (60, -14), "elbow": 60, "lean": 4, "hover_bob": 0.2, "leg_l": (-0.4, 0.4), "leg_r": (-0.8, 0.5), "flap": 28, "flap_prev": 0, "fx": [luz("po", 0.9)]},
        {"arm_r": (76, -22), "arm_l": (76, -22), "elbow": 70, "lean": 12, "hover_bob": -0.6, "leg_l": (-0.8, 0.8), "leg_r": (-1.2, 1.0), "knee_l": 0.8, "knee_r": 0.8, "flap": 44, "flap_prev": 28, "fx": [luz("po", 1.7)]},
        {"arm_r": (60, 60), "arm_l": (60, 60), "lean": -6, "hover_bob": 1.4, "leg_l": (-0.6, 0.2), "leg_r": (-1.2, 0.2), "flap": 6, "flap_prev": 44},
        {"arm_r": (20, 100), "arm_l": (20, 100), "lean": -14, "hover_bob": 2.2, "leg_l": (0.4, 0.0), "leg_r": (-0.6, 0.0), "flap": 0, "flap_prev": 20},
        {"arm_r": (14, 88), "arm_l": (14, 88), "lean": -10, "hover_bob": 1.8, "leg_l": (0.2, 0.1), "leg_r": (-0.6, 0.1), "flap": 24, "flap_prev": 0},
        {"arm_r": (6, 34), "arm_l": (6, 34), "lean": -2, "hover_bob": 0.8, "leg_l": (-0.2, 0.3), "leg_r": (-0.5, 0.3), "flap": 40, "flap_prev": 24}],
}


def pose_especial(sid):
    def pose(i, rig=None):
        p = dict(ESPECIAL[sid][i], blade=GUARDA, staff=(0.12, 1.0, 0.1), tool=GUARDA)
        return _planta(p) if type(p.get("leg_l", 0) if "leg_l" in p else None) in (int, float) else p     # pé fora do chão ou sem perna: como está
    return pose


def pose_fly6(i, rig=None):
    """Voo rápido (fada correndo): tronco inclinado, pernas juntas para trás
    batendo de leve, braços para trás; as asas batem mais rápido (decorate)."""
    s = math.sin(2 * math.pi * i / 6)
    return {"leg_l": (-1.4 + 0.15 * s, 0.6), "leg_r": (-1.6 - 0.15 * s, 0.7), "knee_l": 0.4, "knee_r": 0.3,
            "arm_l": (-40, 18), "arm_r": (-40, 18), "elbow": 20, "lean": 16,
            "hover_bob": 0.6 + 0.5 * abs(s), "flap": [0, 24, 40, 30, 14, 4][i],
            "flap_prev": [0, 24, 40, 30, 14, 4][i - 1]}


def pose_flydash(i, rig=None):
    """Arrancada voando: bem esticada, pernas e braços para trás, asas abertas."""
    return {"leg_l": (-2.6, 1.0), "leg_r": (-3.0, 1.2), "knee_l": 0.3, "knee_r": 0.2,
            "arm_l": (-60, 30), "arm_r": (-60, 30), "elbow": 10, "lean": 26 + 4 * i,
            "hover_bob": 0.4, "flap": 40 - 30 * i, "flap_prev": 40 - 30 * (i - 1)}


def pose_freia_voa(i, rig=None):
    """Freada no ar: o corpo empina, as pernas passam para a frente e as asas abrem contra o vento."""
    lean, a, b, flap = ((4, -20, 34, 24), (-18, 30, 60, 44), (-13, 24, 52, 34), (2, 4, 24, 12))[i]
    return {"arm_l": (a, b), "arm_r": (a, b), "elbow": 15, "lean": lean, "hover_bob": (0.5, 1.2, 1.0, 0.6)[i],
            "flap": flap, "flap_prev": (40, 24, 44, 34)[i]}


def pose_freia_asa(i, rig=None):
    """Ave: a freada comum com as asas abertas segurando o ar."""
    abre = (54, 84, 78, 40)[i]
    return dict(pose_freia(i), arm_l=(-14, abre), arm_r=(-14, abre), elbow=8)


def pose_slither6(i, rig=None):
    """Serpente andando: não pisa. O tronco balança de um lado para o outro e a
    "perna" só marca o compasso da onda que desce pela cauda (snake_body)."""
    t = 2 * math.pi * i / 6
    c, s = math.cos(t), math.sin(t)
    return {"leg_l": (2.2 * c, 0), "leg_r": (-2.2 * c, 0), "arm_l": (-12 * c, 14), "arm_r": (12 * c, 14),
            "roll": 4.5 * s, "bob": 0.4 * abs(s)}


def pose_slither_run6(i, rig=None):
    """Serpente correndo: tronco à frente, braços soltos para trás, onda maior."""
    t = 2 * math.pi * i / 6
    c, s = math.cos(t), math.sin(t)
    return {"leg_l": (2.8 * c, 0), "leg_r": (-2.8 * c, 0), "arm_l": (-34 - 8 * c, 20), "arm_r": (-34 + 8 * c, 20),
            "roll": 5 * s, "bob": 0.5 * abs(s), "lean": 14, "elbow": 20}


def pose_glide6(i, rig=None):
    """Ave correndo: passada da corrida com as asas abertas para trás, batendo de leve."""
    s = math.sin(2 * math.pi * i / 6)
    p = pose_run6(i)
    p.update(arm_l=(-30, 58 + 12 * s), arm_r=(-30, 58 + 12 * s), elbow=8, lean=15)
    return p


def pose_strike(i, rig):
    """Bote da serpente (sem arma): recua abrindo o capuz e lança o tronco inteiro."""
    return [{"arm_r": (-30, 26), "arm_l": (-30, 26), "lean": -15, "bob": -0.4},
            {"arm_r": (-42, 30), "arm_l": (-42, 30), "lean": 24, "bob": 0.2},
            {"arm_r": (-38, 30), "arm_l": (-38, 30), "lean": 28},
            {"arm_r": (-10, 18), "arm_l": (-10, 18), "lean": 8}][i]


def pose_talon(i, rig):
    """Chute de garra (sem arma): abre as asas, ergue a perna e crava a pata à frente."""
    return [{"arm_r": (-20, 50), "arm_l": (-20, 50), "lean": 4, "leg_l": (-0.6, 0), "leg_r": (0.4, 2.0), "knee_r": 1.4},
            {"arm_r": (-30, 78), "arm_l": (-30, 78), "lean": -10, "leg_l": (-0.4, 0), "leg_r": (4.4, 3.4), "knee_r": 0.6},
            {"arm_r": (-30, 70), "arm_l": (-30, 70), "lean": -9, "leg_l": (-0.4, 0), "leg_r": (5.0, 2.8), "knee_r": 0.3,
             "fx": [talon_marks]},
            {"arm_r": (-10, 30), "arm_l": (-10, 30), "lean": 2, "leg_l": (-0.6, 0), "leg_r": (1.6, 0.4), "knee_r": 0.6}][i]


WALK = [  # (passo esq, passo dir, balanço do braço, bob)
    (2.2, -2.2, 28, 0.0),
    (0.4, -0.4, 8, 0.8),
    (-2.2, 2.2, -28, 0.0),
    (-0.4, 0.4, -8, 0.8),
]


def pose_walk(i):
    sl, sr, arm, bob = WALK[i]
    lift_l = 1.0 if i == 3 else 0.0
    lift_r = 1.0 if i == 1 else 0.0
    # joelho levemente dobrado: mais na perna que passa (erguida), pouco nas outras
    return {"leg_l": (sl, lift_l), "leg_r": (sr, lift_r),
            "arm_l": (-arm, 8), "arm_r": (arm, 8), "bob": bob,
            "knee_l": 0.8 if lift_l else 0.3, "knee_r": 0.8 if lift_r else 0.3}


# ─── Cores e utilidades ──────────────────────────────────────────────────────

STEEL = ramp((196, 207, 214), (124, 136, 150), (244, 248, 250))
IRON = ramp((170, 180, 192), (106, 116, 134), (226, 232, 238))
WOOD = ramp((133, 87, 60), (92, 58, 46))
DARK_WOOD = ramp((96, 62, 50), (64, 42, 38))
GOLD = ramp((222, 178, 76), (156, 112, 52), (250, 222, 140))
LEATHER = ramp((150, 96, 60), (106, 64, 44), (184, 128, 82))
SKIN = ramp((240, 192, 150), (200, 140, 104))


def _norm(d):
    n = math.sqrt(sum(c * c for c in d)) or 1.0
    return mul(d, 1 / n)


def _perp(d):
    return (d[2], 0.0, -d[0]) if abs(d[1]) < 0.9 else (1.0, 0.0, 0.0)


def _lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def _rel(a):
    return (a + math.pi) % math.tau - math.pi


def glow_at(local, radius, colors, rig, bias=3.0):
    """Bolha de energia em camadas (sem contorno)."""
    outer, mid, core = colors
    for r, c in ((radius, outer), (radius * 0.66, mid), (radius * 0.33, core)):
        if r >= 0.6:
            rig.ellipsoid(local, (r, r, r), (c, c), bias=bias, outline=False, shade=False)


def sparks(local, n, spread, color, seed, rig):
    rnd = random.Random(seed)
    pts = [add(local, (rnd.uniform(-spread, spread), rnd.uniform(-spread, spread), rnd.uniform(-1, 1)))
           for _ in range(n)]
    rig.dots(pts, color, bias=3.2)


# ─── Elementos ───────────────────────────────────────────────────────────────
# (borda, meio, núcleo). COMUNS: os quatro que todo povo místico e feitiço têm; o resto é só de quem está em elementos().

ELEMENTS = {
    "fogo":  ((222, 84, 48), (255, 160, 60), (255, 236, 170)),
    "agua":  ((40, 110, 200), (90, 176, 240), (220, 246, 255)),
    "terra": ((128, 92, 52), (186, 146, 78), (238, 214, 150)),
    "ar":    ((120, 176, 200), (196, 232, 240), (255, 255, 255)),
    "natureza": ((74, 120, 52), (140, 188, 84), (232, 244, 176)),
}
COMUNS = ("fogo", "agua", "terra", "ar")


def elementos(sid):
    """Elementos que têm corpo próprio nesta espécie; [None] = o corpo não muda com o elemento."""
    spec = SPECIES[sid]
    return [*COMUNS, *spec.get("so_dele", ())] if spec["elements"] else [None]


# ─── Rastros (desenhados na tela, como o golpe do ogro) ──────────────────────
# Um arco 3D em volta do corpo vira uma linha reta em algumas vistas (era o
# rastro "estranho"); desenhando o rastro no plano da tela ele sempre aparece
# como meia-lua virada para onde o personagem olha.

def smear(rig, pose, line_of, colors, strength=1.0):
    """Rastro do golpe: a área que a parte de fora da arma varreu entre o quadro
    anterior (pose["prev"]) e este. line_of(pose) -> (mão, direção, r_dentro, r_ponta)
    em coordenadas locais. Mais largo perto do quadro atual, afinando para trás."""
    prev = pose.get("prev")
    if prev is None:
        return
    edge, core = colors
    h0, d0, rin0, rout0 = line_of(prev)
    h1, d1, rin1, rout1 = line_of(pose)
    p0 = rig.P(add(h0, mul(d0, rout0)))
    p1 = rig.P(add(h1, mul(d1, rout1)))
    steps = max(10, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) * 2))
    cmap = {}
    for k in range(steps + 1):
        u = k / steps
        h = _lerp(h0, h1, u)
        d = _norm(_lerp(d0, d1, u))
        rin, rout = rin0 + (rin1 - rin0) * u, rout0 + (rout1 - rout0) * u
        f = strength * (0.15 + 0.85 * u)          # comprimento visível do risco
        r_from = rout - (rout - rin) * f
        a = rig.P(add(h, mul(d, r_from)))
        b = rig.P(add(h, mul(d, rout)))
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(L * 2.5))
        for j in range(n + 1):
            s = j / n
            q = (int(math.floor(a[0] + (b[0] - a[0]) * s)), int(math.floor(a[1] + (b[1] - a[1]) * s)))
            col = core if s > 0.55 else edge
            if cmap.get(q) != core:
                cmap[q] = col
    mid = add(h1, mul(d1, (rin1 + rout1) / 2))
    rig.out.append(Pix(cmap, rig.depth(mid) + 0.18))       # logo atrás da própria arma


def _line(cmap, x0, y0, dx, dy, length, color, step=0.4):
    t = 0.0
    while t <= length:
        cmap[(int(math.floor(x0 + dx * t)), int(math.floor(y0 + dy * t)))] = color
        t += step


def streaks(rig, start, length, colors, n=3, spacing=1.6, skip=0.0):
    """Riscos retos para a frente (estocada da adaga)."""
    edge, core = colors
    hx, hy = rig.P(start)
    sx, sy = rig.screen_dir()
    px_, py_ = -sy, sx
    cmap = {}
    for k in range(n):
        off = (k - (n - 1) / 2) * spacing
        L = length * (1.0 - 0.3 * abs(k - (n - 1) / 2))
        x0, y0 = hx + px_ * off + sx * (1.5 + skip), hy + py_ * off + sy * (1.5 + skip)
        _line(cmap, x0, y0, sx, sy, L * 0.45, edge)
        _line(cmap, x0 + sx * L * 0.45, y0 + sy * L * 0.45, sx, sy, L * 0.55, core)
    rig.out.append(Pix(cmap, rig.depth(add(start, (0, 0, 3))) + 0.5))


def claw_marks(rig, frac, colors):
    """Três riscos paralelos de garra na frente do corpo."""
    edge, core = colors
    sx, sy = rig.screen_dir()
    hand = getattr(rig, "hands", {}).get(1)
    if hand is not None:                     # os riscos saem da mão que golpeia
        cx, cy = rig.P(hand)
        cx, cy = cx + sx * 3.0, cy + sy * 2.5
    else:
        cx, cy = rig.P((0.0, 7.0, 0.0))
        cx, cy = cx + sx * 7.0, cy + sy * 6.0
    vx, vy = -sy + 0.55 * sx, sx + 0.55 * sy          # inclinado em relação à frente
    n = math.hypot(vx, vy)
    vx, vy = vx / n, vy / n
    cmap = {}
    for k in (-1, 0, 1):
        L = 8.0 - abs(k) * 1.5
        x0 = cx + sx * k * 2.2 - vx * L / 2
        y0 = cy + sy * k * 2.2 - vy * L / 2
        _line(cmap, x0 + 0.7, y0 + 0.7, vx, vy, L * frac, edge)
        _line(cmap, x0, y0, vx, vy, L * frac, core)
    rig.out.append(Pix(cmap, rig.depth((0.0, 7.0, 4.0)) + 0.5))


def ground_ring(rig, at, rx, ry, colors):
    """Onda de choque no chão (pancada do bastão)."""
    edge, core = colors
    cx, cy = rig.P(at)
    cmap = {}
    for py in range(int(cy - ry) - 2, int(cy + ry) + 3):
        for px in range(int(cx - rx) - 2, int(cx + rx) + 3):
            d = math.hypot((px + 0.5 - cx) / rx, (py + 0.5 - cy) / ry)
            if 0.78 <= d <= 1.0:
                cmap[(px, py)] = core if d > 0.9 else edge
    rig.out.append(Pix(cmap, rig.depth(at) + 0.5))


def impact_star(rig):
    c = add(rig.hands[1], (0, 0, 1.6))
    pts = [c, add(c, (1, 0, 0)), add(c, (-1, 0, 0)), add(c, (0, 1, 0)), add(c, (0, -1, 0)),
           add(c, (2, 1, 0)), add(c, (-2, -1, 0)), add(c, (1.5, -1.5, 0)), add(c, (-1.5, 1.5, 0))]
    rig.dots(pts, (255, 246, 200), bias=3.0)


# ─── Poses de ataque (uma por tipo de arma) ──────────────────────────────────
# "blade" = direção local da lâmina; "staff" = direção do bastão;
# "trail" = trecho do rastro neste quadro (quem desenha é a arma).

# Golpe em 6 quadros: preparação, preparação funda, golpe, acerto, acompanhamento, volta.
# As poses desenhadas são as 4 do meio; a primeira e a última saem delas (_between).
ITEM_HOLD = {"blade": (0.1, -0.45, 0.9), "staff": (0.12, 1.0, 0.1), "tool": (0.1, -0.45, 0.9)}   # como se segura parado
STAFF_LOW = (0.1, -0.5, 0.85)       # bastão com a ponta no chão ("staff_to")


def _between(step, turn=0.5):
    """Meio caminho entre parado e o golpe (`turn`: quanto o item já virou): tronco e pernas do parado, só braços e item
    andam (assim o quadro serve também ao corpo ajustado à mão)."""
    p = {k: tuple((a + b) / 2 for a, b in zip((4, 10), step[k])) for k in ("arm_l", "arm_r")}
    step = dict(step, staff=STAFF_LOW) if "staff_to" in step else step
    p.update({k: _norm(_lerp(hold, _norm(step[k]), turn)) for k, hold in ITEM_HOLD.items() if k in step})
    return p


def _strike(steps, i):
    return _with_prev([_between(steps[0], 0.8), *steps, _between(steps[-1])], i)


# Tempo de cada quadro, em quadros do fps da linha, e o quadro do acerto. A soma e o começo
# do acerto são os de quando eram 4 quadros iguais: o ritmo do combate não muda.
STRIKE = {"frames": 6, "times": [0.75, 0.85, 0.4, 0.9, 0.5, 0.6], "hit": 3}
STAB = {"frames": 6, "times": [0.4, 0.6, 0.5, 1.1, 0.7, 0.7], "hit": 2}       # estocada: acerta ao esticar
BOW = {"frames": 6, "times": [0.5, 0.5, 0.5, 0.5, 1.0, 1.0], "hit": 4}     # os 4 de antes tinham 1 cada e a flecha saía no 3º: aos mesmos 0,2 s
CRITICO = {"frames": 6, "times": [0.7, 2.0, 0.4, 1.9, 0.9, 0.8], "hit": 3}  # segura antes, e o acerto fica
TIMING = {"especial": CRITICO, "attack_bow": BOW, "attack": STRIKE, "attack_sword": STRIKE, "attack_staff": STRIKE, "chop": STRIKE, "attack_dagger": STAB}


PUNCH_AHEAD = {"arm_r": (88, -45), "twist": 60}   # ombro gira e o braço cruza: o punho passa do corpo


def pose_punch(i, rig):
    """Sem arma: soco direto, com estrela de impacto."""
    steps = [
        {"arm_r": (-35, 14), "arm_l": (45, 18), "lean": -4, "leg_l": (1.0, 0), "leg_r": (-0.8, 0)},
        {"arm_r": (88, 4), "arm_l": (20, 18), "lean": 7, "leg_l": (1.8, 0), "leg_r": (-1.2, 0),
         "ahead": PUNCH_AHEAD},
        {"arm_r": (88, 4), "arm_l": (20, 18), "lean": 8, "leg_l": (1.8, 0), "leg_r": (-1.2, 0),
         "fx": [impact_star], "ahead": PUNCH_AHEAD},
        {"arm_r": (35, 10), "arm_l": (25, 14), "lean": 2, "leg_l": (1.0, 0), "leg_r": (-0.6, 0)},
    ]
    return _strike(steps, i)


SWORD_STEPS = [   # corte diagonal: de cima/direita para baixo/esquerda (lê bem em qualquer vista)
    {"arm_r": (150, 40), "arm_l": (-20, 14), "blade": (0.55, 0.75, -0.35), "lean": -5,
     "leg_l": (1.2, 0), "leg_r": (-0.8, 0)},
    {"arm_r": (115, 18), "arm_l": (-25, 14), "blade": (0.55, 0.3, 0.8), "lean": 2,
     "leg_l": (1.6, 0), "leg_r": (-1.0, 0), "smear": 1.0},
    {"arm_r": (65, -25), "arm_l": (-25, 14), "blade": (-0.55, -0.5, 0.65), "lean": 7, "bob": -0.6,
     "leg_l": (1.8, 0), "leg_r": (-1.2, 0), "smear": 1.0},
    {"arm_r": (40, -25), "arm_l": (-10, 12), "blade": (-0.6, -0.7, 0.3), "lean": 4,
     "leg_l": (1.4, 0), "leg_r": (-0.9, 0), "smear": 0.45},
]


def _with_prev(steps, i):
    p = dict(steps[i])
    if i > 0 and "smear" in p:
        p["prev"] = steps[i - 1]
    return p


def pose_sword(i, rig):
    """Espada (e machado)."""
    return _strike(SWORD_STEPS, i)


def pose_dagger(i, rig):
    """Adaga: estocada rápida para a frente."""
    steps = [
        {"arm_r": (-30, 25), "arm_l": (30, 20), "blade": (0.1, 0.3, 1.0), "lean": -4,
         "leg_l": (0.8, 0), "leg_r": (-0.6, 0)},
        {"arm_r": (95, 4), "arm_l": (-25, 18), "blade": (0.0, 0.0, 1.0), "lean": 9,
         "leg_l": (2.2, 0), "leg_r": (-1.4, 0), "trail": 0},
        {"arm_r": (92, 2), "arm_l": (-25, 18), "blade": (0.0, 0.0, 1.0), "lean": 9,
         "leg_l": (2.2, 0), "leg_r": (-1.4, 0), "trail": 1},
        {"arm_r": (30, 12), "arm_l": (10, 14), "blade": (0.1, -0.4, 0.9), "lean": 2,
         "leg_l": (1.0, 0), "leg_r": (-0.6, 0)},
    ]
    return _strike(steps, i)


# Arco: ergue, encaixa a flecha, puxa, segura, solta, recolhe. "mira" (Rig.mira): "baixo" = quanto o
# arco ainda está abaixo da linha do tiro, em alturas do ombro; "puxa" = corda, de parada (0) ao queixo (1); "solta" = a mão
# aberta atrás do ombro, e quanto já desceu. Só os braços andam: tronco,
# cabeça e pernas são os do parado, e o quadro serve também ao corpo ajustado à mão (reframe.SO_BRACO).
BOW_STEPS = [
    {"mira": {"baixo": 0.25, "puxa": 0.0}},
    {"mira": {"puxa": 0.0, "flecha": True}},
    {"mira": {"puxa": 0.5, "flecha": True}},
    {"mira": {"puxa": 1.0, "flecha": True}},
    {"mira": {"solta": 0.0}},
    {"mira": {"baixo": 0.25, "solta": 3.0}},
]


def pose_bow(i, rig):
    return dict(BOW_STEPS[i])


# Bastão: as duas mãos erguem e descem; no impacto a ponta bate no chão à
# frente ("staff_to" = onde fica a ponta), e a onda nasce ali.
STAFF_HIT = (0.8, 0.4, 9.0)
STAFF_STEPS = [
    {"arm_r": (160, 18), "arm_l": (150, -18), "staff": (0.25, 0.85, -0.45), "lean": -6,
     "leg_l": (1.0, 0), "leg_r": (-0.8, 0)},
    {"arm_r": (120, 10), "arm_l": (112, -16), "staff": (0.15, 0.75, 0.65), "lean": 2,
     "leg_l": (1.6, 0), "leg_r": (-1.0, 0), "smear": 1.0},
    {"arm_r": (70, 6), "arm_l": (62, -16), "staff_to": STAFF_HIT, "lean": 8, "bob": -0.7,
     "leg_l": (1.8, 0), "leg_r": (-1.2, 0), "smear": 1.0, "ring": 0},
    {"arm_r": (62, 6), "arm_l": (55, -14), "staff_to": STAFF_HIT, "lean": 6, "bob": -0.5,
     "leg_l": (1.8, 0), "leg_r": (-1.2, 0), "ring": 1},
]


def pose_staff(i, rig):
    """Bastão: pancada de cima para baixo com as duas mãos e onda no chão."""
    return _strike(STAFF_STEPS, i)


# ─── Trabalho (só humanoides) ────────────────────────────────────────────────
# Cortar: machado de lenhador com as duas mãos, golpe de lado no tronco à frente.
# Plantar: agacha, mexe na terra com as mãos e levanta.

# "maos" = onde a mão principal está: x em ombros, y e z em braços a partir do ombro; a outra
# mão fica no mesmo cabo (Rig.hand_of). O primeiro e o último quadro são o parado.
CHOP_STEPS = [
    {"maos": (0.85, -0.6, 0.8), "tool": (0.45, 0.45, 0.45), "twist": -20},
    {"maos": (1.1, -0.3, 0.7), "tool": (0.55, 0.8, -0.35), "twist": -45, "lean": -6,
     "leg_l": (1.4, 0), "leg_r": (-1.0, 0)},
    {"maos": (0.8, -0.3, 1.05), "tool": (0.45, 0.45, 0.7), "twist": -10, "lean": 2,
     "leg_l": (1.6, 0), "leg_r": (-1.0, 0), "smear": 1.0},
    {"maos": (0.4, -0.65, 1.1), "tool": (0.2, -0.35, 0.92), "twist": 25, "lean": 7, "bob": -0.6,
     "leg_l": (1.8, 0), "leg_r": (-1.2, 0), "smear": 0.9, "chips": True},
    {"maos": (0.7, -0.75, 0.95), "tool": (0.25, -0.4, 0.88), "twist": 15, "lean": 3,
     "leg_l": (1.6, 0), "leg_r": (-1.0, 0)},
    {"arm_r": (4, 10), "arm_l": (4, 10), "tool": ITEM_HOLD["blade"]},
]


def pose_chop(i, rig):
    return _with_prev(CHOP_STEPS, i)


PLANT_SPOT = (0.0, 0.0, 7.0)


def _ground_ellipse(rig, at, rx, ry, color, bias=-50):
    cx, cy = rig.P(at)
    cmap = {}
    for py in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for px in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if ((px + 0.5 - cx) / rx) ** 2 + ((py + 0.5 - cy) / ry) ** 2 <= 1.0:
                cmap[(px, py)] = color
    rig.out.append(Pix(cmap, bias))


def dig_fx(k):
    """Plantar: buraco na terra, torrões voando, semente caindo e o broto."""
    def fx(rig):
        at = PLANT_SPOT
        if k >= 1:
            _ground_ellipse(rig, at, 3.4, 1.7, (120, 86, 58))           # terra revirada (no chão, atrás de tudo)
            _ground_ellipse(rig, at, 2.4, 1.0, (60, 40, 32), bias=-49)  # buraco
        if k == 1:
            rnd = random.Random(7)
            clumps = [add(at, (rnd.uniform(-3.2, 3.2), rnd.uniform(1.0, 4.5), rnd.uniform(-0.5, 0.8)))
                      for _ in range(8)]
            for p in clumps:          # torrões de 2x2
                rig.dots([p, add(p, (1, 0, 0)), add(p, (0, -1, 0)), add(p, (1, -1, 0))], (110, 76, 52), bias=3.0)
            rig.dots(clumps, (156, 114, 74), bias=3.01)
        if k == 2:
            rig.dots([add(at, (0, 1.2, 0.2)), add(at, (1, 1.2, 0.2)), add(at, (0.5, 2.8, 0.2))], (250, 226, 120), bias=3.1)
        if k == 3:
            rig.dots([add(at, (0, 0.6, 0)), add(at, (0, 1.6, 0))], (96, 170, 70), bias=3.1)
            rig.dots([add(at, (-1, 2.2, 0)), add(at, (1, 2.2, 0))], (140, 210, 96), bias=3.1)
    return fx


PLANT_STEPS = [   # ajoelha (perna de trás no chão), cava com as mãos, põe a semente, levanta
    {"bob": -1.8, "lean": 16, "arm_r": (45, 14), "arm_l": (45, 14), "leg_l": (2.0, 0), "leg_r": (-2.4, 0),
     "fx": [dig_fx(0)]},
    {"bob": -3.2, "lean": 32, "arm_r": (78, 8), "arm_l": (70, 10), "leg_l": (2.4, 0), "leg_r": (-2.8, 0),
     "fx": [dig_fx(1)]},
    {"bob": -3.2, "lean": 32, "arm_r": (70, 4), "arm_l": (80, 12), "leg_l": (2.4, 0), "leg_r": (-2.8, 0),
     "fx": [dig_fx(2)]},
    {"bob": -1.0, "lean": 8, "arm_r": (25, 12), "arm_l": (25, 12), "leg_l": (1.2, 0), "leg_r": (-1.0, 0),
     "fx": [dig_fx(3)]},
]


def pose_plant(i, rig):
    return dict(PLANT_STEPS[i])


def claw_sweep(rig, head, tail, colors):
    """Rastro da garrada: três arcos paralelos varrendo na frente do corpo, de
    cima-trás para baixo-frente (como o arco da espada, só que em 3 riscos).
    head/tail = trecho do arco (0..1) visível neste quadro."""
    edge, core = colors
    sx, sy = rig.screen_dir()
    cx, cy = rig.P((0.0, 10.0 + 6.0 * (rig.o.get("garra", 1.0) - 1.0), 0.0))
    cx, cy = cx + sx * 1.0, cy - 1.0 + (4.0 if sy < -0.5 else 0.0)   # de costas: na altura dos ombros
    phi = math.atan2(sy, sx)
    sgn = 1.0 if sx >= -0.1 else -1.0
    a0, a1 = phi - sgn * math.radians(80), phi + sgn * math.radians(55)
    cmap = {}
    for k in range(3):
        R = (7.0 + 2.6 * k) * rig.o.get("garra", 1.0)      # corpo maior, arco maior
        n = int(abs(a1 - a0) * R * 3) + 2
        for j in range(n + 1):
            u = j / n
            if not (tail <= u <= head):
                continue
            if k != 1 and (u - tail) < 0.12 * (head - tail):    # riscos de fora mais curtos
                continue
            th = a0 + (a1 - a0) * u
            q = (int(math.floor(cx + math.cos(th) * R)), int(math.floor(cy + math.sin(th) * R * 0.6)))
            lead = (u - tail) / max(1e-6, head - tail)
            cmap[q] = core if lead > 0.55 else edge
    rig.out.append(Pix(cmap, rig.depth((0.0, 7.0, 4.0)) + (0.5 if sy > -0.5 else -6.0)))   # de costas: atrás do corpo


def pose_claw(i, rig):
    """Dragão: arranhão com as garras (três riscos com rastro)."""
    colors = rig.o["elem"][1], rig.o["elem"][2]
    fwd = rig.o.get("arm_fwd", 0.0)          # braço já vai à frente (capa aberta): descontar
    steps = [
        {"arm_r": (120, 50), "arm_l": (-20, 20), "lean": -5, "leg_l": (1.2, 0), "leg_r": (-0.8, 0)},
        {"arm_r": (95, 10), "arm_l": (-20, 20), "lean": 4, "leg_l": (1.6, 0), "leg_r": (-1.0, 0)},
        {"arm_r": (60, -25), "arm_l": (-20, 20), "lean": 7, "bob": -0.6, "leg_l": (1.8, 0), "leg_r": (-1.2, 0)},
        {"arm_r": (30, -5), "arm_l": (0, 14), "lean": 2, "leg_l": (1.2, 0), "leg_r": (-0.8, 0)},
    ]
    for st in steps:
        for k in ("arm_r", "arm_l"):
            a, b = st[k]
            st[k] = (a - fwd, b)
    st = dict(steps[i])
    trail = {1: (0.55, 0.0), 2: (1.0, 0.25), 3: (1.0, 0.75)}.get(i)
    if trail:
        st["fx"] = [lambda rig: claw_sweep(rig, trail[0], trail[1], colors)]
    return st


def six(pose):
    """Golpe próprio de 4 poses na linha de 6 quadros (ver _strike)."""
    return lambda i, rig: _strike([pose(k, rig) for k in range(4)], i)


def talon_marks(rig):
    """Três riscos curtos onde a pata acerta."""
    sx, sy = rig.screen_dir()
    x, y = rig.P((rig.o["hip_x"], 3.4, 5.6))
    cmap = {}
    for k in (-1, 0, 1):
        _line(cmap, x - sy * k * 1.7 + sx * 1.2, y + sx * k * 1.7 * 0.8 + sy, sx, sy, 3.6 - abs(k), CLAW[1])
        _line(cmap, x - sy * k * 1.7 + sx * 2.4, y + sx * k * 1.7 * 0.8 + sy * 2, sx, sy, 2.4 - abs(k), CLAW[2])
    rig.out.append(Pix(cmap, rig.depth((0.0, 5.0, 4.0)) + (0.5 if sy > -0.5 else -6.0)))


def pose_fairy_attack(i, rig):
    """Fada: empurrão mágico curto, com faíscas do elemento."""
    el = rig.o["elem"]

    def burst(k):
        def fx(rig):
            at = add(_lerp(rig.hands[1], rig.hands[-1], 0.5), (0, 0, 2.0))
            glow_at(at, [0, 1.6, 2.6, 1.4][k], el, rig)
            sparks(at, [0, 6, 10, 6][k], 2.0 + k, el[2], 40 + k, rig)
        return fx
    steps = [
        {"arm_r": (20, 20), "arm_l": (20, 20), "lean": -4},
        {"arm_r": (85, 10), "arm_l": (85, 10), "lean": 5, "fx": [burst(1)]},
        {"arm_r": (92, 8), "arm_l": (92, 8), "lean": 7, "fx": [burst(2)]},
        {"arm_r": (40, 14), "arm_l": (40, 14), "lean": 2, "fx": [burst(3)]},
    ]
    return steps[i]


CAST_FRAMES = 8
CAST_RELEASE = 6                 # quadro em que a magia sai da mão (Player.gd usa o mesmo)
CAST_FX5 = [0, 0, 1, 1, 2, 3, 3, 4]   # efeitos antigos de 5 quadros (fada)


def pose_cast(i, rig):
    # junta energia com as mãos em concha, ergue, segura... e empurra para frente
    arms = [(28, 30), (40, 28), (56, 24), (66, 20), (72, 18), (78, 16), (104, 8), (62, 14)]
    lean = [-4, -4, -3, -2, -2, -1, 7, 2]
    a = arms[i]
    pose = {"arm_r": a, "arm_l": a, "lean": lean[i], "leg_l": (0.8 + (0.6 if i == 6 else 0), 0),
            "leg_r": (-0.6, 0), "blade": (0.0, 0.85, 0.5), "cast": i, "bob": -0.3 if i in (4, 5) else 0}
    body_fx = rig.o.get("body_cast")
    if body_fx:                       # fada: o efeito é parte do corpo
        pose["fx"] = [body_fx(CAST_FX5[i], rig.o["elem"])]
    return pose


CAST_STAFF_STEPS = [   # ergue o cajado acima da cabeça; a energia junta acima da ponta e sai para frente
    {"arm_r": (60, 18), "arm_l": (25, 26), "staff": (0.1, 1.0, 0.2), "lean": -2},
    {"arm_r": (95, 16), "arm_l": (28, 26), "staff": (0.05, 1.0, 0.15), "lean": -3},
    {"arm_r": (125, 14), "arm_l": (30, 26), "staff": (0.02, 1.0, 0.08), "lean": -3},
    {"arm_r": (138, 12), "arm_l": (32, 26), "staff": (0.0, 1.0, 0.04), "lean": -3},
    {"arm_r": (142, 12), "arm_l": (32, 26), "staff": (0.0, 1.0, 0.03), "lean": -3, "bob": -0.3},
    {"arm_r": (145, 12), "arm_l": (30, 28), "staff": (0.0, 1.0, 0.03), "lean": -3, "bob": -0.3},
    {"arm_r": (104, 8), "arm_l": (20, 32), "staff": (0.0, 0.42, 0.9), "lean": 7},
    {"arm_r": (70, 12), "arm_l": (26, 26), "staff": (0.05, 0.8, 0.5), "lean": 2},
]


def pose_cast_staff(i, rig):
    st = CAST_STAFF_STEPS[i]
    pose = dict(st)
    pose.update({"leg_l": (0.8 + (0.6 if i == 6 else 0), 0), "leg_r": (-0.6, 0), "cast": i, "staff_cast": True})
    return pose


def staff_tip(rig, pose):
    hand, d, reach = _staff_line(rig, pose)
    hand = getattr(rig, "hands", [hand, hand])[1]   # a mesma mão que draw_staff usa
    return add(hand, mul(d, reach + 1.6))


# Nadar (só humanoides, água funda): crawl com os braços alternando por cima da
# cabeça. Na água só a cabeça e os ombros ficam de fora (o jogo corta o resto),
# então o que se vê é a braçada saindo da água. Parado: boia, braços abertos.
SWIM_ACTIONS = ("swim", "swim_idle")
SWIM_STEPS = [
    {"arm_r": (150, 44), "arm_l": (-10, 26), "lean": 10, "bob": 0.0, "leg_l": (1.0, 0.6), "leg_r": (-1.0, 0)},
    {"arm_r": (100, 52), "arm_l": (40, 44), "lean": 10, "bob": 0.5, "leg_l": (-0.6, 0), "leg_r": (0.6, 0.6)},
    {"arm_r": (-10, 26), "arm_l": (150, 44), "lean": 10, "bob": 0.0, "leg_l": (-1.0, 0), "leg_r": (1.0, 0.6)},
    {"arm_r": (40, 44), "arm_l": (100, 52), "lean": 10, "bob": 0.5, "leg_l": (0.6, 0.6), "leg_r": (-0.6, 0)},
]


def pose_swim(i, rig):
    return dict(SWIM_STEPS[i])


def pose_swim_idle(i, rig):
    a = (78, 55) if i == 0 else (68, 46)
    return {"arm_r": a, "arm_l": a, "bob": 0.0 if i == 0 else 0.6}


def pose_hurt(i, rig):
    return {"arm_r": (-25, 34), "arm_l": (-25, 34), "lean": -12 if i == 0 else -7,
            "blade": (0.3, -0.6, -0.5), "bob": -0.4, "flash": i == 0}


def pose_death(i, rig):
    steps = [
        {"arm_r": (-25, 34), "arm_l": (-25, 34), "lean": -12, "flash": True},
        {"arm_r": (20, 40), "arm_l": (20, 40), "roll": 45, "bob": -1, "leg_l": (1, 0), "leg_r": (-1, 0)},
        {"arm_r": (30, 50), "arm_l": (10, 50), "roll": 88, "leg_l": (1.5, 0), "leg_r": (-1, 0)},
    ]
    return steps[min(i, 2)]


# ─── Efeitos de magia (cor do elemento) ──────────────────────────────────────

def magic_orb(i, colors, at=(0.0, 9.5, 6.5), element=None, big=1.0, push=4.5):
    """Carga da magia em 8 quadros: faíscas convergem para as mãos, a esfera
    cresce pulsando com o enfeite do elemento girando em volta, brilha e é
    empurrada para frente (quadro CAST_RELEASE)."""
    outer, mid, core = colors
    size = [0.0, 1.0, 1.8, 2.5, 3.0, 3.6, 2.4, 1.2][i] * big

    def fx(rig):
        c = at if i != 6 else add(at, (0, 0.4, push))
        # 0-2: partículas vindas de fora, cada vez mais perto
        if i <= 2:
            rnd = random.Random(40 + i)
            dist = [8.0, 5.5, 3.5][i] * big
            pts = []
            for k in range(10):
                ang = k * math.tau / 10 + i * 0.5
                r = dist + rnd.uniform(-0.8, 0.8)
                pts.append(add(c, (math.cos(ang) * r, math.sin(ang) * r * 0.8, rnd.uniform(-1, 1))))
            rig.dots(pts, core if i == 2 else mid, bias=3.2)
            if i >= 1:
                rig.dots([add(c, (math.cos(a) * r * 1.5, math.sin(a) * r * 1.2, 0))
                          for a, r in ((k * 1.3 + i, dist * 0.6) for k in range(5))], outer, bias=3.1)
        if size > 0:
            glow_at(c, size, colors, rig)
        # 3-5: enfeite do elemento orbitando a esfera
        if 3 <= i <= 5:
            ring = size + 1.6
            spin = i * 0.9
            if element == "fogo":     # línguas de fogo subindo
                rig.dots([add(c, (dx, size + h, 0.5)) for dx, h in ((-1, 1.2), (0, 2.2 + (i % 2)), (1, 1.4))],
                         mid, bias=3.3)
                rig.dots([add(c, (0, size + 3.2 + (i % 2), 0.5))], core, bias=3.3)
            elif element == "terra":  # pedrinhas girando
                for k in range(3):
                    ang = spin + k * math.tau / 3
                    rig.ellipsoid(add(c, (math.cos(ang) * ring, math.sin(ang) * ring * 0.7, 0.8)),
                                  (0.8, 0.8, 0.8), (mid, outer), bias=3.3, outline=True, shade=False)
            else:                     # água: gotas em anel; ar: espiral de vento
                n = 6 if element == "agua" else 8
                pts = [add(c, (math.cos(spin + k * math.tau / n) * (ring + (k % 2) * (element == "ar")),
                               math.sin(spin + k * math.tau / n) * ring * 0.75, 0.5)) for k in range(n)]
                rig.dots(pts, core if element == "ar" else mid, bias=3.3)
        if i == 5:                    # clarão antes de soltar
            rig.dots([add(c, (dx, dy, 1)) for dx, dy in ((-size - 1.5, 0), (size + 1.5, 0), (0, size + 1.5),
                                                         (0, -size - 1.5))], (255, 255, 255), bias=3.4)
        if i == 6:                    # empurrão: rastro curto atrás da esfera
            rig.dots([add(c, (dx, 0, -2.0 - k)) for k in range(3) for dx in (-0.8, 0.8)], mid, bias=3.0)
        if i == 7:
            sparks(at, 6, 3.0, mid, 77, rig)
    return fx


def cast_glow(el):
    """Peça do brilho da magia: nas mãos, ou acima da ponta do bastão ("staff_cast")."""
    def fn(rig, pose):
        if "cast" not in pose:
            return
        k = pose["cast"]
        if pose.get("staff_cast"):
            up = [0.0, 1.0, 1.8, 2.5, 3.0, 3.6][k] * 1.35 + 1.6 if k < 6 else 0.0
            magic_orb(k, ELEMENTS[el], element=el, at=add(staff_tip(rig, pose), (0.0, up, 0.0)), big=1.35, push=3.0)(rig)
        else:
            magic_orb(k, ELEMENTS[el], element=el)(rig)
    return fn


def fairy_glow(i, colors):
    def fx(rig):
        at = (0.0, 7.5 + rig.o["hover"], 4.5)
        glow_at(at, [1.4, 2.4, 3.4, 4.6, 1.8][i], colors, rig)
        sparks(at, 6 + 2 * i, 4.0 + i, colors[2] if i % 2 else colors[1], 10 + i, rig)
    return fx


# ─── Partes do corpo ─────────────────────────────────────────────────────────

def beard(color, long=1.0):
    """Barba: fina pelos cantos do rosto (costeleta + linha do queixo) e o queixo
    terminando em ponta; a ponta balança (chicote)."""
    def fn(rig, pose):
        r = rig.o["head_r"]
        hy = rig.head_c[1]
        if rig.facing_cam((0, 0, 1)) < -0.2:
            return
        jaw_y = hy - r * 0.72
        for side in (-1, 1):      # costeleta descendo fina pela lateral até o queixo (fica sob o gorro)
            if rig.facing_cam((side, 0, 0.4)) > -0.25 and not rig.o.get("hood_up"):
                ear = (side * r * 0.96, hy - r * 0.05, r * 0.1)
                cheek = (side * r * 0.82, jaw_y + r * 0.15, r * 0.45)
                rig.capsule(ear, cheek, r * 0.09, color, head_off=0.29, group="beard")
                rig.capsule(cheek, (side * r * 0.3, jaw_y - r * 0.12, r * 0.72), r * 0.1, color,
                            head_off=0.29, group="beard")
        # queixo em ponta: afina em 3 partes, a ponta segue o vento
        wd = mul(hair_wind(pose), 0.6)
        chin = (0, jaw_y - r * 0.1, r * 0.72)
        mid = add((0, jaw_y - r * (0.22 + 0.12 * long), r * 0.7), mul(wd, 0.35))
        tip = add((0, jaw_y - r * (0.38 + 0.3 * long), r * 0.64), wd)
        chin_parts = [rig.capsule((-r * 0.25, jaw_y - r * 0.05, r * 0.74), (r * 0.25, jaw_y - r * 0.05, r * 0.74),
                                  r * 0.16, color, head_off=0.3, group="beard"),
                      rig.capsule(chin, mid, r * 0.2, color, head_off=0.31, group="beard"),
                      rig.capsule(mid, tip, r * 0.09, color, head_off=0.31, group="beard")]
        for sh in chin_parts:     # a barba cai por cima da roupa do peito
            sh.depth += 1.6
    return fn


def robe(rig, pose):
    pal = rig.o["pal"]
    bob = pose.get("bob", 0.0)
    rig.ellipsoid((0, 2.8 + bob * 0.5, 0.2), (3.4, 3.2, 2.9), pal["shirt"], bias=-0.05, group="body")


def glow_eyes(color):
    def fn(rig, pose):
        r, hy = rig.o["head_r"], rig.head_c[1]
        for side in (-1, 1):
            n = (side * rig.o["eye_sep"], 0, 0.92)
            if rig.facing_cam(n) > 0.05:
                loc = (side * r * rig.o["eye_sep"], hy + r * rig.o["eye_h"], r * 0.92)
                rig.dots([loc, add(loc, (0, -1, 0))], color, head_off=0.06)
    return fn


# ─── Roupas soltas (capa, manto, casaco, camisa larga) ──────────────────────
# Uma roupa é um anel de faixas: cada faixa vai de um ponto preso no corpo
# (ombro ou cintura) até a barra. Só a barra se move, conforme a ação:
#   lift  — a barra vai para trás e sobe (vento da corrida / dash)
#   sway  — a barra balança para os lados, oposta às pernas
#   flap  — ondulação que corre pelas faixas (tecido tremulando)
# Ver docs/ROUPAS_PASSOS.md.
GARMENTS = {
    #           ângulos (0 = frente)  topo        barra      raio topo  raio barra  peso do vento
    "capa":   dict(arc=(110, 250), top="shoulder", hem=0.55, rt=0.85, rh=1.25, wind=1.0, back_bias=-1.5, folds=7),
    "manto":  dict(arc=(0, 360), top="shoulder", hem=0.8, rt=1.0, rh=1.3, wind=0.7, over_arms=True, folds=14),
    "casaco": dict(arc=(25, 335), top="shoulder", hem=0.4, rt=1.05, rh=1.25, wind=0.5, over_arms=True, folds=11),
    "tunica": dict(arc=(0, 360), top="shoulder", hem=1.0, rt=0.6, rh=1.0, wind=0.25),
    "camisa": dict(arc=(0, 360), top="shoulder", hem=0.95, rt=1.05, rh=1.2, wind=0.3, over_arms=True, folds=12),
    # capa com gorro abaixado no lugar da roupa: fina, volume nos ombros (capinha),
    # cai sobre os braços e dobra acima da mão, que fica à vista
    "capuz":  dict(arc=(0, 360), top="shoulder", hem=0.72, rt=0.9, rh=1.15, wind=0.5, over_arms=True,
                   front_bias=0.6, hand_gap=1.4, folds=10, capelet=True, hood=True),
    # mesma capa aberta na frente e sem mangas: roupa de baixo aparece na abertura,
    # braços por baixo do tecido, mãos saem pela frente dobrando o pano
    "capuz_aberto": dict(arc=(62, 298), top="shoulder", hem=0.72, rt=0.9, rh=1.15, wind=0.5, over_arms=False,
                         front_bias=0.6, folds=8, capelet=True, hood=True, edge=True, arm_fold=True),
}
# roupas femininas: vestido inteiro (ombro até perto do pé, abre em sino) e saia (cintura até a canela)
# vestido = corpete justo (a própria camisa na cor do vestido) + esta saia longa da cintura
GARMENTS["vestido"] = dict(arc=(0, 360), top="waist", hem=0.18, rt=0.78, rh=1.45, wind=0.55, folds=8, leg_push=1.0)
GARMENTS["saia"] = dict(arc=(0, 360), top="waist", hem=0.3, rt=0.8, rh=1.35, wind=0.6, folds=6, leg_push=1.0)
# saiote curto dos feranos: da cintura ao joelho, deixa a pata e a cauda à vista
GARMENTS["saiote"] = dict(arc=(0, 360), top="waist", hem=0.5, rt=0.9, rh=1.12, wind=0.7, folds=5, leg_push=0.6)
# gorro colocado = manto de ceifador: até o chão, abre embaixo, capuz unido aos ombros,
# ponta caída para trás e o alto do rosto na sombra
GARMENTS["capuz_gorro"] = dict(GARMENTS["capuz"], hood="up", hem=0.12, rh=1.4, folds=12, reaper=True)
CLOTH_N = {"especial": 6, "idle": 2, "walk": 6, "run": 8, "dash": 2, "freia": 4, "attack": 6, "hurt": 2, "swim": 4, "chop": 6, "plant": 4}


def cloth_motion(action, i, n=None):
    """(lift, sway, flap, fase) da barra em cada ação."""
    n = n or CLOTH_N.get(action, CLOTH_N.get(action.split("_")[0], 4))
    t = 2 * math.pi * i / max(n, 1)
    a = action.split("_")[0]
    if a == "idle":
        return 0.08, 0.2 * math.sin(t), 0.2, t
    if a == "walk":
        return 0.28 + 0.08 * abs(math.sin(t)), -0.85 * math.cos(t), 0.45, t
    if a == "run":
        return 0.8 + 0.25 * abs(math.sin(t)), -1.1 * math.cos(t), 0.8, t
    if a == "dash":
        return 0.85 + 0.1 * i, 0.0, 0.6, t
    if a == "freia":                # a barra passa do corpo e volta
        return (0.6, 0.35, 0.25, 0.15)[i], 0.0, 0.5, t
    if a == "hurt":
        return 0.35, 0.0, 0.3, t
    if a in ("cast",):
        return 0.2 + 0.15 * math.sin(math.pi * i / max(n - 1, 1)), 0.0, 0.35, t
    return 0.2, 0.2 * math.sin(t), 0.25, t


def garments(rig, pose):
    """Desenha as roupas de o["garments"]: [{"kind", "colors", ...}]."""
    for gi, g in enumerate(rig.o.get("garments", ())):
        if g["kind"] == "tunica_corda":
            _tunic_rope(rig, pose, g, "cloth%d" % gi)
        else:
            _cloth(rig, pose, g, "cloth%d" % gi)


def _tunic_rope(rig, pose, g, group):
    """Túnica: a camisa do personagem com decote em V, corda no lugar do cinto e
    mini saia do mesmo tecido da camisa (balança com cloth_motion)."""
    o = rig.o
    pal = o["pal"]
    bob = pose.get("bob", 0.0)
    tx, tyr, tz = o["torso"]
    ty = o["torso_y"] + bob
    shirt = g.get("colors", pal["shirt"])
    skin = pal["skin"]
    rope = g.get("rope", ((176, 140, 92), (132, 100, 66)))
    # decote em V: pele na frente do peito
    top = ty + tyr * 0.85                    # nasce na base do pescoço
    for sx in (-1, 1):
        vc = skin[1] if g.get("decote_sombra") else skin[0]      # decote na sombra da cabeça
        rig.capsule((sx * 0.5, top, tz * 0.7), (0, top - 0.9, tz * 0.95), 0.5, (vc, vc),
                    bias=0.55, group=group, shade=False)
    # mini saia: do cinto até pouco abaixo do quadril
    by = ty - 1.8
    _cloth(rig, pose, dict(g, kind="tunica", colors=shirt, top_abs=by + 0.3, hem_abs=by - 2.2,
                           rt=0.95, rh=1.05, wind=0.6, folds=3, over_arms=False), group + "s")
    # corda: anel trançado (2 tons alternados) + nó com pontas
    n = 18
    for k in range(n):
        th = 2 * math.pi * k / n
        p = (math.sin(th) * tx * 1.02, by + 0.15 * (k % 2), math.cos(th) * tz * 1.02)
        c = rope[k % 2]
        back_cam = math.cos(th) < -0.2 and rig.F.world((math.sin(th), 0.0, math.cos(th)))[2] > 0
        rig.ellipsoid(p, (0.75, 0.55, 0.75), (c, c), bias=4.6 if back_cam else 0.7, group=group + "r", shade=False)
    kx = tx * 0.45
    rig.ellipsoid((kx, by, tz * 1.05), (0.8, 0.7, 0.6), (rope[0], rope[0]), bias=0.75, group=group + "r", shade=False)
    for dx in (-0.3, 0.4):
        rig.capsule((kx + dx, by - 0.4, tz * 1.08), (kx + dx * 1.5, by - 1.7, tz * 1.1), 0.45,
                    (rope[1], rope[1]), bias=0.75, group=group + "r", shade=False)


def _cloth(rig, pose, g, group):
    o = rig.o
    bob = pose.get("bob", 0.0)
    lift, sway, flap, ph = pose.get("cloth", (0.05, 0.0, 0.1, 0.0))
    tx, ty, tz = o["torso"]
    spec = dict(GARMENTS[g["kind"]], **g)
    top_y = spec["top_abs"] if "top_abs" in spec else \
        (o["shoulder"][1] - 0.3 if spec["top"] == "shoulder" else o["torso_y"] - ty * 0.55) + bob
    hem_y = spec["hem_abs"] if "hem_abs" in spec else o["leg_top"] * spec["hem"] + bob * 0.5
    L = top_y - hem_y
    a0, a1 = spec["arc"]
    n = max(4, int((a1 - a0) / 22))
    full = (a1 - a0) >= 360
    w = spec["wind"]
    over = spec.get("over_arms")
    hands = getattr(rig, "hands", {})
    cols = g["colors"]

    def ends(th, down=0.0):
        """Topo (descido `down` do comprimento) e barra da faixa no ângulo th."""
        sx, cz = math.sin(th), math.cos(th)
        top = (sx * tx * spec["rt"], top_y, cz * tz * spec["rt"])
        back = (1 - cz) / 2                   # 0 na frente, 1 atrás
        wk = w * (0.35 + 0.65 * back)
        # duas ondas de fases diferentes: cada faixa deforma de um jeito (tecido vivo)
        wave = flap * (math.sin(ph + th * 2) + 0.6 * math.sin(2 * ph + th * 3 + 1.3))
        spread = 1 + 0.3 * lift * wk                     # vento infla: a barra abre para os lados
        hem = [sx * tx * spec["rh"] * spread + sway * wk + 0.45 * wave * cz,
               hem_y + L * 0.45 * lift * wk + 0.2 * wave,
               cz * tz * spec["rh"] - L * 0.8 * lift * wk + 0.35 * wave * sx]
        if spec.get("leg_push"):              # saia: a perna que avança empurra o pano (e a de trás, atrás)
            for leg, sgn in (("leg_l", -1), ("leg_r", 1)):
                st = pose.get(leg, (0.0, 0.0))[0]
                side_w = max(0.0, 0.5 + 0.5 * sgn * sx) ** 2
                face = cz if st > 0 else -cz
                wgt = max(0.0, face) * side_w * abs(st) * spec["leg_push"]
                hem[2] += math.copysign(wgt * 0.55, st)
                hem[0] += sgn * wgt * 0.15
                hem[1] += wgt * 0.25
        if over and hands:                    # tecido fino por cima do braço: acompanha a mão
            side = 1 if sx > 0 else -1
            k = max(0.0, abs(sx) - 0.45) / 0.55 * 0.8
            h = hands.get(side)
            if h is not None and k > 0:
                hem[0] += (h[0] + side * 0.6 - hem[0]) * k
                hem[2] += (h[2] - hem[2]) * k
                if spec.get("hand_gap"):      # para acima da mão: a mão fica à vista
                    hem[1] += (h[1] + spec["hand_gap"] - hem[1]) * k
        if down:
            top = tuple(t + (e - t) * down for t, e in zip(top, hem))
        return top, tuple(hem)

    def bias_for(th, nw):
        cz = math.cos(th)
        add = spec.get("bias_add", 0.0)
        if cz > -0.2:
            return (spec.get("front_bias", 4.2) if over else 0.0) + add   # por cima dos braços
        if nw[2] > 0:                         # costas da roupa viradas para a câmera: cobrem as mãos
            return 4.0 + add
        return spec.get("back_bias", -0.4) + add

    for k in range(n if full else n + 1):
        th = math.radians(a0 + (a1 - a0) * k / n)
        sx, cz = math.sin(th), math.cos(th)
        top, hem = ends(th)
        r = max(0.6, 2 * math.pi * tx * spec["rh"] / n * 0.62)
        # cor por faixa (sem sombra própria, senão vira listra): luz da esquerda
        nw = rig.F.world((sx, 0.0, cz))
        lim = 0.45                                                          # lado escuro normal
        c = cols[1] if (nw[0] > lim or nw[2] < -0.3) else cols[0]   # 2 tons no máximo
        rig.capsule(top, hem, r, (c, c), bias=bias_for(th, nw), group=group, shade=False)
        if spec.get("edge_shade") and c == cols[0]:                  # barra em sombra (borda de baixo)
            t2, _ = ends(th, down=0.95)              # só a ponta (≈1 px)
            rig.capsule(t2, hem, r, (cols[1], cols[1]), bias=bias_for(th, nw) + 0.05, group=group, shade=False)
    # dobras: riscos finos que abrem a partir dos ombros até a barra; no lado
    # claro são sombra, no lado escuro viram vinco no tom base (2 tons só)
    nf = spec.get("folds", 0)
    for j in range(nf):
        deg = a0 + (a1 - a0) * (j + 0.5) / nf + 7 * math.sin(j * 2.3)
        th = math.radians(deg)
        nw = rig.F.world((math.sin(th), 0.0, math.cos(th)))
        if nw[2] < 0.05:
            continue
        dark_side = nw[0] > 0.3 or nw[2] < -0.3
        top, hem = ends(th, down=(0.12, 0.3, 0.45)[(j * 7) % 3])
        pt = (top[0] * 0.85 * 1.06, top[1], top[2] * 1.06)
        ph_ = (hem[0] * 1.06, hem[1], hem[2] * 1.06)
        if dark_side:
            continue
        rig.capsule(pt, ph_, 0.5, (cols[1], cols[1]), bias=bias_for(th, nw) + 0.1, group=group, shade=False)
    if spec.get("edge"):                    # bordas da abertura da frente: forro em sombra
        for deg in (a0, a1):
            th = math.radians(deg)
            top, hem = ends(th)
            nw = rig.F.world((math.sin(th), 0.0, math.cos(th)))
            rig.capsule(top, hem, 0.55, (cols[1], cols[1]), bias=bias_for(th, nw) + 0.15, group=group, shade=False)
    if spec.get("arm_fold") and hands:      # braço empurra o pano: dobra do ombro até a mão
        for side, h in hands.items():
            sh = (side * tx * 0.95, top_y - 0.6, tz * 0.5)
            mid = ((sh[0] + h[0]) / 2 + side * 0.4, (sh[1] + h[1]) / 2, max(sh[2], h[2]) + 0.6)
            rig.capsule(mid, (h[0], h[1] + 1.1, h[2] + 0.5), 0.5, (cols[1], cols[1]),
                        bias=spec.get("front_bias", 0.6) + 0.2, group=group, shade=False)
            # antebraço (roupa de baixo, outro material) sai da capa por cima do pano
            pal = o["pal"]
            sl = pal["sleeve"] if "sleeve" in pal else pal["shirt"]
            el = (h[0] + (sh[0] - h[0]) * 0.65, h[1] + (sh[1] - h[1]) * 0.65, h[2] + (sh[2] - h[2]) * 0.65 + 0.6)
            rig.capsule(el, h, o["arm_r"], sl, bias=1.2, group="arm%d" % side)
    if spec.get("hand_gap") and hands:      # dobra do tecido logo acima da mão
        for side, h in hands.items():
            y = h[1] + spec["hand_gap"] * 0.55
            rig.capsule((h[0] - 0.9, y, h[2] + 0.3), (h[0] + 0.9, y, h[2] + 0.3), 0.5,
                        (cols[1], cols[1]), bias=1.9, group=group, shade=False)
    if spec.get("capelet"):                 # capinha dos ombros: dá volume
        _cloth(rig, pose, dict(g, hem_abs=top_y - L * 0.3, rt=0.95, rh=1.15, over_arms=False, wind=0.25,
                               folds=6, bias_add=0.9, capelet=False, hood=False, hand_gap=0, edge_shade=0), group + "c")
        cy, cr = top_y - L * 0.3 - 0.4, 1.15       # sombra que a capinha faz no tecido de baixo
        for k in range(16):
            th = 2 * math.pi * k / 16
            if not (full or a0 <= math.degrees(th) <= a1):
                continue                          # capa aberta: sem sombra na abertura
            p = (math.sin(th) * tx * cr * 0.95, cy, math.cos(th) * tz * cr * 0.95)
            rig.capsule(p, (p[0], cy - 0.6, p[2]), 0.7, (cols[1], cols[1]), bias=0.85, group=group + "c", shade=False)
    if spec.get("hood"):                    # gorro abaixado: rolo de tecido em volta do pescoço, acima dos ombros
        for k in range(14):
            th = 2 * math.pi * k / 14
            sx, cz = math.sin(th), math.cos(th)
            if spec["hood"] == "up" and cz > 0.3:
                continue                          # gorro colocado: a frente abre em decote
            p = (sx * tx * 0.62, top_y + 1.0 - 0.4 * max(0.0, cz), cz * tz * 0.7)   # desce um pouco na frente
            nw = rig.F.world((sx, 0.0, cz))
            c = cols[1] if nw[0] > 0.45 else cols[0]
            rig.ellipsoid(p, (1.4, 1.1, 1.3), (c, c), bias=4.5 if (cz < -0.2 and nw[2] > 0) else 0.3, group=group + "h", shade=False)
        if spec["hood"] != "up":
            rig.ellipsoid((0, top_y - 0.6, -tz * 1.15), (2.6, 1.6, 1.0), (cols[1], cols[1]), bias=4.55, group=group + "h", shade=False)
        else:
            _hood_up(rig, cols, top_y, tz, spec.get("reaper", False), tx)


def _dark(c, k):
    return tuple(int(v * (1 - k)) for v in c)


def _hood_up(rig, cols, top_y=None, tz=None, reaper=False, tx=None):
    """Gorro colocado: cobre a cabeça e o cabelo; borda interna de sombra de 1 px,
    sombra projetada no alto do rosto e bordas que descem até o pescoço (decote em V)."""
    hy, r = rig.head_c[1], rig.o["head_r"]
    skin = rig.o["pal"]["skin"]
    px = 1.0 / RES                                        # 1 pixel em unidades do boneco
    shade_c = _dark(cols[1], 0.2) if reaper else skin[1]
    cast = rig.ellipsoid((0, hy + r * 0.12, -r * 0.1), (r * (0.98 if reaper else 1.1), r * 1.1, r * 1.1), (shade_c, shade_c),
                         head_off=0.09, group="hood", shade=False)
    shadow = rig.ellipsoid((0, hy + r * 0.12, -r * 0.1), (r * 1.14 * (0.93 if reaper else 1.0), r * 1.12, r * 1.14), (cols[1], cols[1]),
                           head_off=0.11, group="hood", shade=False)
    k = 0.9 if reaper else 1.0            # ceifador: gorro mais estreito, menos redondo
    outer = rig.ellipsoid((0, hy + r * 0.12, -r * 0.1), (r * 1.2 * k, r * 1.16, r * 1.2), (cols[0], cols[0]),
                          head_off=0.14, group="hood", shade=False)
    if rig._face_visible():
        fw = r * rig.o.get("face_w", 0.84)
        rx, ry = fw * 0.98, r * 0.86
        fc = rig.P((0, hy - r * 0.42, r * 0.62))
        outer.minus = (fc, rx, ry)
        # sombra: mesma abertura, 1 px menor dos lados e 1 px abaixo no alto (sem borda embaixo)
        shadow.minus = ((fc[0], fc[1] + px), rx - px, ry)
        # sombra projetada no rosto: mais 1 px abaixo
        cast.minus = ((fc[0], fc[1] + (4 if reaper else 2) * px), rx - px, ry)
    else:
        cast.minus = None
    # ponta do gorro: sobe e afina para trás
    for k in range(8):                    # gota: esferas que afinam do meio do gorro até a ponta
        t = k / 7
        if reaper:                        # ponta caída: sai do alto e desce pelas costas
            c = (0, hy + r * (0.45 + 0.5 * t), -r * (0.3 + 0.9 * t))   # bico curto para trás e para cima
        else:
            c = (0, hy + r * (0.3 + 1.15 * t), -r * (0.25 + 0.5 * t))
        rr = r * (0.95 - 0.8 * t) * (0.9 if reaper else 1.0)
        e = rig.ellipsoid(c, (rr, rr, rr), (cols[0], cols[0]), head_off=0.1, group="hood", shade=False)
        e.minus = getattr(outer, "minus", None)      # não cobre o rosto
    if reaper and rig._face_visible():    # aba do capuz: desce em bico sobre a testa, com sombra embaixo
        for dy, col, off, wd in ((-1.2 * px, shade_c, 0.12, 0.78), (0.0, cols[0], 0.13, 0.9)):
            rig.poly([(-r * wd, hy + r * 0.62 + dy, r * 0.75), (r * wd, hy + r * 0.62 + dy, r * 0.75),
                      (r * 0.55, hy + r * 0.38 + dy, r * 0.88), (0, hy + r * 0.2 + dy, r * 0.95),
                      (-r * 0.55, hy + r * 0.38 + dy, r * 0.88)], (col, col), head_off=off, group="hood", shade=False)
    if reaper and top_y is not None:      # manto dos ombros: liga o capuz à roupa sem degrau
        rig.ellipsoid((0, top_y + 0.4, -0.2), (tx * 1.05, 2.2, tz * 1.1), (cols[0], cols[1]), bias=-0.3,
                      group="hood", shade=True)
    if top_y is not None and rig.facing_cam((0, 0, 1)) > 0.2 and not reaper:
        # decote: as bordas do gorro descem do rosto até o pescoço em V
        y0, y1 = hy - r * 0.85, top_y - 1.4
        a, z0, z1 = r * 0.38, r * 0.55, tz * 0.95
        rig.poly([(-a, y0, z0), (a, y0, z0), (0, y1, z1)], (skin[1], skin[1]), bias=1.0, group="hood", shade=False)
        for sx in (-1, 1):
            rig.capsule((sx * (a + px), y0, z0), (sx * px * 0.5, y1, z1), 0.5, (cols[1], cols[1]),
                        bias=1.05, group="hood", shade=False)


def cheek_cloth(img, skin, cloth):
    """Gorro: pixel vazio ao lado da pele, logo abaixo de pano, vira pano (a cor de cima)."""
    src = img.copy().load()
    px = img.load()
    w, h = img.size
    sk = {tuple(c[:3]) for c in skin}
    cl = {tuple(c[:3]) for c in cloth}
    for y in range(1, h):
        for x in range(1, w - 1):
            if src[x, y][3] or tuple(src[x, y - 1][:3]) not in cl or not src[x, y - 1][3]:
                continue
            if any(src[x + d, y][3] and tuple(src[x + d, y][:3]) in sk for d in (-1, 1)):
                px[x, y] = src[x, y - 1]
    return img


def round_shoulders(img, pal):
    """Tira o pixel da ponta de cada ombro: na primeira linha da roupa em que
    o corpo alarga de repente (pescoço -> ombros), apaga o pixel de cada ponta."""
    cols = {tuple(c) for k in ("shirt", "sleeve") if k in pal for c in pal[k]}
    px = img.load()
    w, h = img.size
    prev = None
    for y in range(h):
        xs = [x for x in range(w) if px[x, y][3]]
        if not xs:
            prev = None
            continue
        a, b = xs[0], xs[-1]
        if prev and a <= prev[0] - 2 and b >= prev[1] + 2 \
                and px[a, y][:3] in cols and px[b, y][:3] in cols:
            px[a, y] = (0, 0, 0, 0)
            px[b, y] = (0, 0, 0, 0)
            return img
        prev = (a, b)
    return img


def hair_shadow(body, hair, skin):
    """1 px de sombra no rosto logo abaixo do cabelo (pixels de pele base
    do corpo que ficam embaixo de cabelo ganham o tom de sombra da pele)."""
    if hair is None:
        return hair
    hp, bp = hair.load(), body.load()
    w, h = hair.size
    out = hair.copy()
    op = out.load()
    base, dark = tuple(skin[0]), tuple(skin[1])
    for y in range(h - 1):
        for x in range(w):
            if hp[x, y][3] and not hp[x, y + 1][3] and bp[x, y + 1][:3] == base and bp[x, y + 1][3]:
                op[x, y + 1] = dark + (255,)
    return out


def antennae(rig, pose):
    r = rig.o["head_r"]
    hy = rig.head_c[1]
    tip_col = rig.o["elem"][1]
    for side in (-1, 1):
        a = (side * r * 0.4, hy + r * 0.8, 0.3)
        b = (side * r * 0.75, hy + r * 1.7, -0.2)
        rig.capsule(a, b, 0.45, rig.o["pal"]["hair"], head_off=0.2, outline=False)
        rig.dots([b, add(b, (0, 1, 0))], tip_col, head_off=0.21)


def tiara(rig, pose):
    r = rig.o["head_r"]
    hy = rig.head_c[1]
    rig.capsule((-r * 0.75, hy + r * 0.62, r * 0.45), (r * 0.75, hy + r * 0.62, r * 0.45), 0.5, GOLD,
                head_off=0.15, outline=False)
    if rig._face_visible():
        rig.dots([(0, hy + r * 0.85, r * 0.6)], rig.o["elem"][2], head_off=0.16)


FAIRY_WING = {1: ramp((176, 222, 222, 200), (140, 196, 204, 200), (214, 240, 236, 220)),
              2: ramp((176, 226, 228, 210), (128, 196, 210, 210), (226, 246, 240, 230))}
FAIRY_FEATHER = ramp((246, 236, 196), (214, 196, 140), (255, 250, 226))


def fairy_wings(rig, pose):
    """Asas da fada (ref. fada_estilo): 1-2 = libélula translúcida (lobo de cima maior),
    3 = penas creme com nervura dourada. De frente ficam atrás da cabeça; o cabelo fica
    sempre por cima delas (hair_front). De perfil a asa do outro lado vira um fio: não desenha."""
    flap = pose.get("flap", 0.0)
    st = rig.o.get("fstage", 1)
    sh = rig.o["shoulder"]
    wb = -3.0 if rig.facing_cam((0, 0, 1)) > 0.2 else 0.0
    for s in (-1, 1):
        g = "wing%d" % s
        root = (s * 0.7, sh[1] + 0.6, -1.6)
        lag = pose.get("flap_prev", flap) - flap      # chicote: a ponta vem atrasada em relação à raiz

        def at(u, v, L=8.0):
            """Ponto da asa a u de distância para fora e v para cima; quanto mais longe, mais atrasado."""
            a = math.radians(10 + flap + lag * 0.8 * min(1.0, u / L))
            return add(root, mul((s * math.cos(a), 0.0, -math.sin(a)), u), (0, v, 0))
        if st < 3:
            k, pal = (1.15 if st == 1 else 1.45), FAIRY_WING[st]
            up = [root, at(3.5 * k, 5.5 * k, 8.2 * k), at(7.0 * k, 7.0 * k, 8.2 * k),
                  at(8.2 * k, 5.0 * k, 8.2 * k), at(4.0 * k, 1.2 * k, 8.2 * k)]
            lo = [add(root, (0, -0.6, 0)), at(5.4 * k, -1.4 * k, 8.2 * k),
                  at(5.6 * k, -3.6 * k, 8.2 * k), at(2.4 * k, -2.6 * k, 8.2 * k)]
            xs = [rig.P(q)[0] for q in up]
            if max(xs) - min(xs) < 3.0:
                continue
            rig.poly(up, pal, bias=-0.6 + wb, outline=False, group=g)
            rig.poly(lo, pal, bias=-0.62 + wb, outline=False, group=g)
            if st == 2:
                rig.dots([up[2], up[3], lo[2]], (250, 222, 140), bias=-0.5 + wb)
        else:
            mid = at(0.5, 1.0, 11.5)
            for j in range(7):
                a = math.radians(-30 + j * 12)
                L = 11.5 - abs(j - 4) * 1.2
                # pena em 2 partes: a de fora atrasa mais (curva de chicote)
                knee = at(L * 0.55 * math.cos(a), L * 0.55 * math.sin(a) + 1.5, 11.5)
                tip = at(L * math.cos(a), L * math.sin(a) + 1.5, 11.5)
                for p0, p1, rr in ((mid, knee, 1.35), (knee, tip, 1.25)):
                    rig.capsule(p0, p1, rr - 0.06 * j, FAIRY_FEATHER, bias=-0.6 - 0.005 * j + wb, outline=False, group=g)
            rig.capsule(mid, at(5.0, 6.5, 11.5), 0.5, GOLD, bias=-0.55 + wb, outline=False, group=g)


def elf_ears(rig, pose):
    r = rig.o["head_r"]
    hy = rig.head_c[1]
    sk = rig.o["pal"]["skin"]
    for s in (-1, 1):
        rig.poly([(s * r * 0.86, hy + r * 0.12, -0.1), (s * r * 0.86, hy - r * 0.32, -0.1), (s * r * 1.5, hy + r * 0.42, -0.5)],
                 sk, head_off=0.25, outline=False, group="ear%d" % s)


def fairy_pads(rig, pose):
    st = rig.o.get("fstage", 1)
    if st < 2:
        return
    col = GOLD if st == 3 else ramp((88, 124, 120), (64, 94, 96), (120, 156, 150))
    sh = rig.o["shoulder"]
    for s in (-1, 1):
        rig.ellipsoid((s * sh[0] * 0.95, sh[1] - 0.1, 0), (1.0, 0.7, 1.0), col, bias=0.3, outline=False)


def fairy_crown(rig, pose):
    r = rig.o["head_r"]
    hy = rig.head_c[1]
    for s in (-1, 0, 1):
        rig.capsule((s * r * 0.35, hy + r * 0.82, r * 0.4), (s * r * 0.38, hy + r * (1.08 if s == 0 else 0.98), r * 0.35),
                    0.25, GOLD, head_off=0.3, outline=False)


def fairy_tiara(rig, pose):
    """Tiara: aro de ouro rente à cabeça, só a parte da frente (a de trás fica atrás do cabelo)."""
    r = rig.o["head_r"]
    hy = rig.head_c[1]
    n = 10
    pts = [(math.sin(t) * r * 1.0, hy + r * 0.62, math.cos(t) * r * 1.0)
           for t in [math.pi * (k / n - 0.5) for k in range(n + 1)]]
    for a, b in zip(pts, pts[1:]):
        rig.capsule(a, b, 0.3, GOLD, head_off=0.45, outline=False)
    rig.capsule((0, hy + r * 0.62, r), (0, hy + r * 0.95, r * 0.95), 0.35, GOLD, head_off=0.46, outline=False)


def halo(rig, pose):
    r = rig.o["head_r"]
    hy = rig.head_c[1]
    pts = [(math.cos(t) * r * 0.9, hy + r * 1.75, math.sin(t) * r * 0.35) for t in [i * math.pi / 10 for i in range(20)]]
    rig.dots(pts, (250, 226, 140), head_off=0.4)


def hair_front(shapes, img, rig):
    """Cabelo por cima das asas (em toda vista) + 1 px de sombra do cabelo no rosto."""
    hc = {tuple(c[:3]) for c in rig.o["pal"]["hair"]}
    a = render([sh for sh in shapes if not str(sh.group).startswith("wing")])
    hair = a.copy()
    hp = hair.load()
    for y in range(hair.height):
        for x in range(hair.width):
            if hp[x, y][3] and hp[x, y][:3] not in hc:
                hp[x, y] = (0, 0, 0, 0)
    out = img.copy()
    out.alpha_composite(hair_shadow(a, hair, rig.o["pal"]["skin"]))
    return out


def ground_shadow(rig, pose):
    c = project(rig.F.world((0, 0, 0)))
    c = (c[0], FOOT[1] - 0.2)
    rig.out.append(Ellipse(c, 3.2, 1.1, ((20, 26, 30, 90), (20, 26, 30, 90)), -100, outline=False, shade=False))


# ─── Itens (peças de lego) ───────────────────────────────────────────────────
# Cada item tem forma, cores e rastro próprios. O mesmo item é desenhado no
# corpo de cada espécie que pode usá-lo, e sai numa folha só dele.

def _trail_colors(it):
    return it.get("trail", ((150, 190, 230), (245, 250, 255)))


def axe_head(rig, hand, d, reach, colors, group):
    """Lâmina do machado de lenhador, chapada para a câmera na ponta do cabo: o fio fica do
    lado para onde o golpe vai (o cabo desce de cima para a frente: na tela, gira
    para o lado em que o boneco olha; de frente e de costas, o da mão)."""
    (hx, hy), (tx, ty) = rig.P(hand), rig.P(add(hand, mul(d, reach)))
    n = math.hypot(tx - hx, ty - hy) or 1.0
    ux, uy = (tx - hx) / n, (ty - hy) / n
    turn = 1.0 if rig.F.fwd[0] * 4 + rig.F.right[0] > 0 else -1.0
    ex, ey = -uy * turn, ux * turn
    pts = [(tx + ux * a + ex * b, ty + uy * a + ey * b)
           for a, b in ((0.8, 0.3), (1.8, 3.0), (-1.8, 3.1), (-1.0, 0.3))]
    rig.out.append(Poly(pts, colors, rig.depth(add(hand, mul(d, reach))) + 0.3, group=group))


def draw_blade(it):
    """Espada, machado e adaga."""
    def fn(rig, pose):
        rig.aims = ("blade",)      # chaves da pose que dizem para onde o item aponta (same_hand.backward)
        hand = rig.hands[1]
        d = _norm(pose.get("blade", BLADE_HOLD))
        side = _perp(d)
        shape = it.get("shape", "sword")
        if shape == "axe":
            top = add(hand, mul(d, 5.5))
            rig.capsule(add(hand, mul(d, -1.5)), top, 0.6, it["grip"], bias=0.2, group="weapon")
            pts = [add(top, mul(d, 0.8), mul(side, 0.4)), add(top, mul(d, 2.2), mul(side, 3.0)),
                   add(top, mul(d, -2.4), mul(side, 3.2)), add(top, mul(d, -1.2), mul(side, 0.4))]
            rig.poly(pts, it["blade"], bias=0.3, group="weapon")
        else:
            L = it.get("len", 7.5)
            g = it.get("guard_w", 1.4)
            rig.capsule(add(hand, mul(d, -1.2)), hand, 0.55, it["grip"], bias=0.2, group="weapon")
            rig.capsule(add(hand, mul(d, 0.9), mul(side, g)), add(hand, mul(d, 0.9), mul(side, -g)),
                        0.5, it["guard"], bias=0.25, group="weapon")
            rig.capsule(add(hand, mul(d, 1.2)), add(hand, mul(d, L)), it.get("width", 0.6), it["blade"],
                        bias=0.22, group="weapon")
            if it.get("glow") and "trail" in pose:
                sparks(add(hand, mul(d, L * 0.7)), 5, 1.5, it["glow"], 3, rig)
        if "smear" in pose and it["kind"] == "sword":
            def line_of(p):
                dd = _norm(p.get("blade", BLADE_HOLD))
                if shape == "axe":
                    return rig.hand_of(p), dd, 3.0, 7.8
                L = it.get("len", 7.5)
                return rig.hand_of(p), dd, L * 0.4, L + 0.4
            smear(rig, pose, line_of, _trail_colors(it), pose["smear"])
        tr = pose.get("trail")
        if tr is None:
            return
        if it["kind"] == "dagger":
            tip = add(hand, mul(d, it.get("len", 4.2)))
            streaks(rig, tip, [5.0, 8.0][tr], _trail_colors(it), skip=[-1.0, 1.5][tr])
    return fn




def _risca(cmap, a, b, cor):
    """Reta de 1 px entre dois pixels, de canto a canto."""
    n = max(abs(b[0] - a[0]), abs(b[1] - a[1])) or 1
    for k in range(n + 1):
        cmap[(math.floor(a[0] + (b[0] - a[0]) * k / n + 0.5), math.floor(a[1] + (b[1] - a[1]) * k / n + 0.5))] = cor


ARCO_BRACO = 7                     # linhas da madeira acima e abaixo da flecha


def arco_mirando(rig, pose, it):
    """O arco em pé no pixel: madeira na mão do arco, corda (reta, ou em V até a mão que puxa) e flecha."""
    m, mira, wood = rig.mira(pose), pose["mira"], it["wood"]
    tela = lambda p: (math.floor((FOOT[0] + p[0]) * RES), math.floor((FOOT[1] - p[1]) * RES))
    (x, y), nock, lado, (zg, zc) = tela(m["flecha"]), tela(m["nock"]), m["lado"], m["z"]
    madeira, corda = {}, {}
    for t in range(-ARCO_BRACO, ARCO_BRACO + 1):
        c = x - lado * round(ARCO_CURVA * (t / ARCO_BRACO) ** 2)
        if abs(t) < ARCO_BRACO - 1:
            madeira[(c + lado, y + t)] = wood[1]
        madeira[(c, y + t)] = it["tips"] if "tips" in it and abs(t) == ARCO_BRACO else wood[0]
    parada = x - lado * ARCO_CURVA
    for k in (-1, 1):
        _risca(corda, (parada, y + k * (ARCO_BRACO - 1)), nock if mira.get("puxa") else (parada, y), it.get("string", (232, 224, 204)))
    rig.out += [Tela(madeira, zg + 0.3), Tela(corda, (zg if "solta" in mira else max(zg, zc) if zc > 0 else (zg + zc) / 2) + 0.2)]
    if mira.get("flecha"):
        n, flecha = round(m["puxada"] * RES) + 3, {}
        _risca(flecha, nock, (nock[0] + round(m["s"][0] * n), nock[1] + round(m["s"][1] * n)), it.get("shaft", WOOD)[0])
        pts = list(flecha)
        flecha.update(dict.fromkeys(pts[1:3], (236, 236, 236)))     # penas
        flecha.update(dict.fromkeys(pts[-2:], STEEL[2]))
        rig.out.append(Tela(flecha, zg + 1.4))


def draw_bow(it):
    def fn(rig, pose):
        if "mira" in pose:
            arco_mirando(rig, pose, it)
            return
        # parado/andando/correndo: baixo, apontado pro chão, inclina junto com o balanço do braço
        g = rig.hands[-1]
        wood, string = it["wood"], it.get("string", (232, 224, 204))
        rest = rig.hand_of({}, -1)
        sw = g[2] - rest[2]
        g = add(g, (0.0, 0.0, 0.4))
        u = _norm((0.0, -0.3 + 0.07 * sw, 1.0))
        w = _norm((0.0, 1.0, 0.3 - 0.07 * sw))
        if "elbow" in pose and pose.get("lean", 0) >= 10:   # correndo: balança muito, mesma altura
            k = math.sin(math.radians(pose.get("arm_l", (0, 0))[0]))
            g = (g[0], rest[1] + 1.2, rest[2] + 0.6 + 3.2 * k)
            u = _norm((0.0, -0.3 + 0.35 * k, 1.0))
            w = _norm((0.0, 1.0, 0.3 - 0.35 * k))
        tips = [add(g, mul(u, 4.6 * s), mul(w, 2.4)) for s in (1, -1)]
        mids = [add(g, mul(u, 2.6 * s), mul(w, 0.8)) for s in (1, -1)]
        for s in (0, 1):
            rig.capsule(g, mids[s], 0.75, wood, bias=0.25, group="bow")
            rig.capsule(mids[s], tips[s], 0.65, wood, bias=0.25, group="bow")
        if it.get("tips"):
            rig.dots(tips, it["tips"], bias=0.3)
        nock = add(g, mul(w, 2.4))
        rig.dots([_lerp(a, b, k / 8) for a, b in ((tips[0], nock), (nock, tips[1])) for k in range(9)], string, bias=0.24)
    fn.lado = lambda pose: -1      # sempre na mesma mão: a do escudo (same_hand.lado)
    return fn


STAFF_LEN = 15.0        # do pé ao topo
STAFF_HOLD = ITEM_HOLD["staff"]   # bastão segurado (pose sem "staff")
STAFF_HOLD_RIGHT = (-0.5, 1.0, 0.3)   # na vista da direita (esqueleto espelhado): topo para a frente
BLADE_HOLD = ITEM_HOLD["blade"]  # lâmina segurada (pose sem "blade")
STAFF_GRIP = 4.5        # a mão fica a esta distância do pé do bastão


def _staff_line(rig, pose):
    """(mão, direção, distância mão->topo) do bastão nesta pose. Segurado (fora
    do golpe), a direção passa pela regra de não cruzar a cabeça (_clear_head)."""
    hand = rig.hand_of(pose)
    if "staff_to" in pose:
        to = pose["staff_to"]
        v = (to[0] - hand[0], to[1] - hand[1], to[2] - hand[2])
        d, reach = _norm(v), math.sqrt(sum(c * c for c in v))
    else:
        d = _norm(pose.get("staff", STAFF_HOLD))
        reach = STAFF_LEN - STAFF_GRIP
    return hand, d, reach


def _clear_head(rig, hand, d, reach):
    """Regra do bastão: na tela, nenhum ponto dele passa por cima da cabeça.
    Procura a menor inclinação (anéis de 6° em volta da direção original) que
    deixa o bastão inteiro fora do círculo da cabeça."""
    hc = rig.P(rig.head_c)
    r = rig.o["head_r"] + 0.8
    ts = [t * 0.5 for t in range(int(-STAFF_GRIP * 2), int((reach + 2.6) * 2) + 1)]

    def clear(dd):
        return min(math.dist(rig.P(add(hand, mul(dd, t))), hc) for t in ts)
    if clear(d) > r:
        return d
    a = _norm(_perp(d))
    b = _norm((d[1] * a[2] - d[2] * a[1], d[2] * a[0] - d[0] * a[2], d[0] * a[1] - d[1] * a[0]))
    best, best_c = d, clear(d)
    for k in range(1, 16):
        ang = math.radians(6 * k)
        for j in range(12):
            t = math.tau * j / 12
            dd = _norm(add(mul(d, math.cos(ang)), mul(a, math.sin(ang) * math.cos(t)), mul(b, math.sin(ang) * math.sin(t))))
            c = clear(dd)
            if c > r:
                return dd
            if c > best_c:
                best, best_c = dd, c
    return best


def draw_staff(it):
    def fn(rig, pose):
        rig.aims = ("staff_to", "staff")
        _, d, reach = _staff_line(rig, pose)
        hand = rig.hands[1]
        top = add(hand, mul(d, reach - 1.2))
        rig.capsule(add(top, mul(d, -STAFF_LEN + 1.2)), top, 0.6, it["wood"], bias=0.2, group="weapon")
        head = add(top, mul(d, 1.0))
        if it.get("shape") == "crystal":
            # cristal em volume (lê igual de qualquer ângulo, como a bola do carvalho)
            rig.capsule(add(head, mul(d, -0.6)), add(head, mul(d, 1.0)), 1.3, it["orb"], bias=0.3, group="orb")
            rig.capsule(add(head, mul(d, 1.0)), add(head, mul(d, 2.2)), 0.6, it["orb"], bias=0.31, group="orb")
        else:
            rig.ellipsoid(head, (1.6, 1.6, 1.6), it["orb"], bias=0.3, group="orb")
        cols = _trail_colors(it)
        if "smear" in pose:
            smear(rig, pose, lambda p: (lambda h, dd, r: (h, dd, r * 0.55, r + 0.6))(*_staff_line(rig, p)),
                  cols, pose["smear"])
        if "ring" in pose:          # onda de choque onde a ponta bateu
            k = pose["ring"]
            at = (STAFF_HIT[0], 0.0, STAFF_HIT[2])
            ground_ring(rig, at, [3.5, 6.0][k], [1.5, 2.5][k], cols)
            if k == 0:
                sparks(add(at, (0, 1.2, 0)), 8, 2.5, cols[1], 77, rig)
    return fn


def draw_armor(it):
    def fn(rig, pose):
        o = rig.o
        ax, ay, az = o["torso"]
        bob = pose.get("bob", 0.0)
        ty = o["torso_y"] + bob
        col = it["color"]
        rig.ellipsoid((0, ty + 0.3, 0.1), (ax * 1.07, ay * 0.93, az * 1.12), col, bias=0.05, group="armor")
        if it["style"] == "plate":
            rig.ellipsoid((0, ty - ay * 0.75, 0.05), (ax * 1.1, ay * 0.42, az * 1.14), col, bias=0.08, group="armor")
            pr = (1.9, 1.35, 1.9)
        else:
            pr = (1.4, 1.0, 1.4)
            # alça cruzando o peito
            if rig.facing_cam((0, 0, 1)) > -0.1:
                rig.capsule((-ax * 0.7, ty + ay * 0.6, az * 0.9), (ax * 0.7, ty - ay * 0.6, az * 0.9), 0.45,
                            it["trim"], bias=0.12, outline=False)
        rig.capsule((-ax + 0.4, ty - ay * 0.55, 0.4), (ax - 0.4, ty - ay * 0.55, 0.4), 0.5, it["trim"],
                    bias=0.13, outline=False)
        for side in (-1, 1):
            sx, sy = o["shoulder"]
            rig.ellipsoid((side * (sx + 0.4), sy + 0.1 + bob, 0), pr, col, bias=0.3, group="pauldron%d" % side)
    return fn


def draw_helmet(it):
    def fn(rig, pose):
        r = rig.o["head_r"]
        hy = rig.head_c[1]
        style = it["style"]
        if style == "hat":
            cloth = it["color"]
            rig.ellipsoid((0, hy + r * 0.55, 0), (r * 1.45, r * 0.32, r * 1.45), cloth, head_off=0.15, group="hat")
            band_y = hy + r * 0.78
            base_l, base_r = (-r * 0.85, band_y, 0), (r * 0.85, band_y, 0)
            tip = (r * 0.2, hy + r * 2.4, -r * 0.7)
            rig.poly([base_l, base_r, tip], cloth, head_off=0.17, group="hat")
            rig.capsule(add(base_l, (0.3, 0.4, 0.2)), add(base_r, (-0.3, 0.4, 0.2)), 0.55, it["trim"],
                        head_off=0.18, outline=False)
            return
        dome = rig.ellipsoid((0, hy + r * 0.3, -r * 0.05), (r * 1.08, r * 0.86, r * 1.08), it["color"],
                             head_off=0.12, group="helmet")
        band = rig.ellipsoid((0, hy + r * 0.02, 0), (r * 1.12, r * 0.2, r * 1.12), it.get("trim", it["color"]),
                             head_off=0.125, outline=False)
        if rig._face_visible():
            fc = rig.P((0, hy - r * 0.42, r * 0.62))
            dome.minus = (fc, r * rig.o.get("face_w", 0.84), r * 0.78)
            band.minus = dome.minus
            if rig.facing_cam((0, 0, 1)) > 0.2:
                rig.capsule((0, hy + r * 0.25, r * 1.0), (0, hy - r * 0.3, r * 1.04), 0.5, it["color"],
                            head_off=0.3, outline=False)
        if style == "horned":
            for side in (-1, 1):
                base = (side * r * 0.95, hy + r * 0.45, 0)
                mid = (side * r * 1.55, hy + r * 0.95, 0)
                tip = (side * r * 1.6, hy + r * 1.6, -0.3)
                rig.capsule(base, mid, 0.8, it["horn"], head_off=0.2, group="horn%d" % side)
                rig.capsule(mid, tip, 0.55, it["horn"], head_off=0.21, group="horn%d" % side)
        if it.get("crest"):
            rig.capsule((0, hy + r * 1.25, r * 0.4), (0, hy + r * 1.1, -r * 0.9), 0.7, it["crest"],
                        head_off=0.2, group="crest")
    return fn


def draw_shield(it):
    def fn(rig, pose):
        hand = rig.hands[-1]
        R = rig.o.get("shield_r", 3.2) * it.get("size", 1.0)
        n = _norm((-0.55, 0.0, 0.85))
        up = (0.0, 1.0, 0.0)
        side = (n[2], 0.0, -n[0])
        c = add(hand, mul(n, 0.8), (0, 0.6, 0))
        if it["style"] == "heater":
            def outline_pts(rad, push):
                return [add(c, mul(n, push), mul(side, x * rad), mul(up, y * rad))
                        for x, y in ((-1, 0.9), (1, 0.9), (1, 0.1), (0.55, -0.7), (0, -1.15), (-0.55, -0.7), (-1, 0.1))]
        else:
            def outline_pts(rad, push):
                return [add(c, mul(n, push), mul(side, rad * math.cos(t)), mul(up, rad * math.sin(t)))
                        for t in [k * math.tau / 14 for k in range(14)]]
        rig.poly(outline_pts(R, 0.0), it["rim"], bias=0.35, group="shield")
        rig.poly(outline_pts(R - 1.0, 0.1), it["face"], bias=0.36, group="shield")
        if rig.facing_cam(n) > -0.1:
            rig.ellipsoid(add(c, mul(n, 0.3)), (0.9, 0.9, 0.9), it.get("boss", GOLD), bias=0.37, outline=False)
    return fn


def draw_tool(it):
    """Ferramenta de trabalho (machado de lenhador): só existe nas linhas da sua ação."""
    def fn(rig, pose):
        if "tool" not in pose:
            return
        duas = "maos" in pose                           # o giro que livra a cabeça já vem em tool_dir
        hand, d = rig.hands[pose.get("frente", 1)], rig.tool_dir(pose) if duas else _norm(pose["tool"])

        def line_of(p):
            return rig.hand_of(p, p.get("frente", 1)), rig.tool_dir(p) if "maos" in p else _norm(p["tool"]), 4.0, 7.6
        top = add(hand, mul(d, 6.0))
        # o cabo some onde a mão fecha nele: os dedos do corpo aparecem
        maos = [rig.P(h) for h in rig.hands.values()] if duas else [rig.P(hand)]
        a, b = rig.P(add(hand, mul(d, -GRIP - 1.2 if duas else -1.6))), rig.P(top)
        n = max(2, int(math.dist(a, b) * 6))
        cabo = {}
        for k in range(n + 1):
            x, y = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
            if min(math.dist((x, y), m) for m in maos) > 0.95:
                cabo[(x, y)] = k
        pts = list(cabo)
        for p, q in zip(pts, pts[1:]):
            if math.dist(p, q) < 0.5:
                rig.out.append(Capsule(p, q, 0.6, it["grip"], rig.depth(add(hand, mul(d, 2.0))) + 0.2, group="tool"))
        axe_head(rig, hand, d, 6.0, it["blade"], "tool")
        if "smear" in pose:
            smear(rig, pose, line_of, ((176, 184, 196), (240, 244, 248)), pose["smear"])
        if pose.get("chips"):          # lascas de madeira voando do tronco
            at = add(top, mul(d, 1.0), (0.0, -2.0, 0.0))
            sparks(at, 7, 2.4, (196, 150, 96), 31, rig)
            sparks(at, 4, 3.0, (120, 84, 56), 32, rig)
    return fn


def draw_hair(rig, pose):
    """Cabelo e franja. O penteado não troca de lado com o esqueleto espelhado
    (right_pose): na tela, a franja cai sempre para o lado em que o rosto olha."""
    right = rig.F.right
    if getattr(rig, "mirror", False):
        rig.F.right = mul(right, -1.0)
    try:
        _draw_hair(rig, pose)
    finally:
        rig.F.right = right


def _draw_hair(rig, pose):
    rig._pose = pose
    rig._hair(rig.o["head_r"], rig.head_c[1], rig.head_shape)
    if rig.o.get("fringe"):
        r, hy, col = rig.o["head_r"], rig.head_c[1], rig.o["pal"]["hair"]
        wd = mul(hair_wind(pose), 0.3)        # franja e topete: só um leve balanço
        if rig._face_visible():          # franja caída de lado na testa
            rig.capsule((-r * 0.75, hy + r * 0.55, r * 0.55), add((r * 0.25, hy + r * 0.2, r * 0.8), (wd[0], 0, 0)), r * 0.3,
                        col, head_off=0.15, outline=False)
        rig.ellipsoid(add((r * 0.3, hy + r * 1.0, r * 0.1), wd), (r * 0.5, r * 0.3, r * 0.5), col,
                      head_off=0.12, outline=False)    # topete


DRAWERS = {"tool": draw_tool, "sword": draw_blade, "dagger": draw_blade, "bow": draw_bow, "staff": draw_staff,
           "armor": draw_armor, "helmet": draw_helmet, "shield": draw_shield}
SLOT_OF = {"tool": "tool", "sword": "weapon", "dagger": "weapon", "bow": "weapon", "staff": "weapon",
           "armor": "armor", "helmet": "helmet", "shield": "shield"}
# Linha de ataque do corpo para cada tipo de arma
ATTACK_OF = {"sword": "attack_sword", "dagger": "attack_dagger", "bow": "attack_bow", "staff": "attack_staff"}

EQUIPPERS = ("dude", "anao", "mage")
WORK_ACTIONS = ("chop", "plant")

ITEMS = {
    # espadas (corte em meia-lua)
    "espada_ferro": dict(kind="sword", blade=STEEL, guard=GOLD, grip=WOOD,
                         trail=((150, 190, 230), (245, 250, 255))),
    "espada_brasa": dict(kind="sword", blade=ramp((236, 112, 60), (172, 56, 40), (255, 206, 120)),
                         guard=ramp((70, 60, 74), (44, 36, 48)), grip=DARK_WOOD, glow=(255, 214, 120),
                         trail=((230, 90, 40), (255, 214, 120))),
    "machado": dict(kind="sword", shape="axe", blade=STEEL, grip=WOOD, reach=9.0,
                    trail=((176, 184, 196), (240, 244, 248))),
    # adagas (estocada)
    "adaga_ferro": dict(kind="dagger", blade=STEEL, guard=ramp((120, 120, 130), (80, 80, 92)), grip=DARK_WOOD,
                        len=4.2, width=0.5, guard_w=0.9, trail=((160, 196, 230), (245, 250, 255))),
    "adaga_veneno": dict(kind="dagger", blade=ramp((120, 200, 110), (70, 140, 70), (200, 244, 170)),
                         guard=ramp((90, 60, 110), (60, 40, 80)), grip=DARK_WOOD, len=4.2, width=0.5,
                         guard_w=0.9, trail=((80, 170, 70), (200, 250, 150))),
    # arcos (flecha)
    "arco_curto": dict(kind="bow", wood=DARK_WOOD, trail=((200, 190, 160), (255, 250, 230))),
    "arco_elfico": dict(kind="bow", wood=ramp((236, 226, 196), (190, 172, 140), (252, 246, 226)),
                        tips=(250, 214, 110), string=(200, 240, 210), trail=((120, 210, 150), (230, 255, 230))),
    # bastões (pancada com onda no chão)
    "cajado_carvalho": dict(kind="staff", wood=WOOD, orb=ramp((110, 220, 240), (60, 150, 200), (220, 250, 255)),
                            trail=((70, 150, 220), (200, 245, 255))),
    "cajado_cristal": dict(kind="staff", shape="crystal", wood=ramp((226, 222, 236), (170, 164, 186)),
                           orb=ramp((190, 120, 240), (130, 70, 190), (240, 210, 255)),
                           trail=((150, 90, 210), (240, 220, 255))),
    # armaduras
    "armadura_ferro": dict(kind="armor", style="plate", color=IRON, trim=ramp((96, 104, 120), (70, 76, 92))),
    "gibao_couro": dict(kind="armor", style="leather", color=LEATHER, trim=ramp((96, 60, 40), (70, 44, 32))),
    # capacetes
    "elmo_ferro": dict(kind="helmet", style="dome", color=IRON, trim=ramp((96, 104, 120), (70, 76, 92))),
    "elmo_chifres": dict(kind="helmet", style="horned", color=STEEL, trim=ramp((150, 100, 60), (110, 70, 44)),
                         horn=ramp((240, 230, 206), (190, 172, 150))),
    "elmo_cavaleiro": dict(kind="helmet", style="dome", color=STEEL, trim=GOLD,
                           crest=ramp((200, 50, 50), (140, 30, 40))),
    "chapeu_mago": dict(kind="helmet", style="hat", keeps_hair=True, color=ramp((88, 70, 160), (60, 46, 116), (124, 104, 200)),
                        trim=GOLD, species=("mage", "dude")),
    # escudos
    "escudo_madeira": dict(kind="shield", style="round", rim=ramp((110, 80, 60), (76, 54, 44)),
                           face=ramp((160, 112, 70), (120, 80, 52)), boss=IRON),
    "escudo_ferro": dict(kind="shield", style="heater", rim=IRON,
                         face=ramp((64, 96, 156), (42, 64, 112), (96, 132, 192)), size=1.1),
    # ferramentas (aparecem sozinhas na hora do trabalho; não ocupam espaço de equipamento)
    "machado_lenhador": dict(kind="tool", action="chop", grip=ramp((168, 70, 52), (118, 46, 40)), blade=STEEL),
}
for _k, _it in ITEMS.items():
    _it["key"] = _k
    _it["slot"] = SLOT_OF[_it["kind"]]
    _it.setdefault("species", EQUIPPERS)
    _it["draw"] = DRAWERS[_it["kind"]](_it)


def item_actions(it, actions):
    """Linhas que a folha do item precisa: a arma só aparece no ataque do seu tipo."""
    if it["slot"] == "tool":
        return [it["action"]]
    if it["slot"] == "shield":       # escudo fica guardado no nado
        return [a for a in actions if a != "attack_bow" and a not in SWIM_ACTIONS]
    if it["slot"] != "weapon":
        return list(actions)
    # a arma fica guardada no trabalho (cortar/plantar)
    mine = ATTACK_OF[it["kind"]]
    return [a for a in actions if (not a.startswith("attack") or a == mine) and a not in WORK_ACTIONS
            and a not in SWIM_ACTIONS and (a != "cast_staff" or it["kind"] == "staff")]


# ─── Espécies, estágios e elementos ──────────────────────────────────────────

def human(stage=1, element=None):
    # tons da paleta do pack (tools/world/pack_farm.py); sem contorno, com franja e topete;
    # o lado é a vista diagonal (direita = espelho da esquerda)
    pal = {
        "skin": ramp((222, 180, 146), (184, 136, 112)),
        "hair": ramp((99, 66, 56), (77, 52, 46), (133, 101, 85)),
        "shirt": ramp((68, 101, 92), (55, 80, 79), (88, 125, 106)),
        "pants": ramp((106, 80, 68), (77, 52, 46)),
        "boots": ramp((77, 52, 46), (60, 42, 40)),
        "belt": ramp((145, 124, 68), (110, 86, 52)),
    }
    return Rig(pal=pal, hair_layer=True, flat=True, fringe=True, side_diag=True)


def dwarf(stage=1, element=None):
    pal = {
        # tons do pack (ver human())
        "skin": ramp((222, 176, 140), (184, 132, 106)),
        "hair": ramp((108, 58, 55), (77, 38, 38), (138, 80, 74)),
        "beard": ramp((138, 80, 74), (108, 58, 55), (164, 106, 92)),
        "shirt": ramp((110, 114, 122), (84, 88, 100), (140, 144, 150)),
        "sleeve": ramp((133, 101, 85), (99, 66, 56)),
        "pants": ramp((106, 80, 68), (77, 52, 46)),
        "boots": ramp((77, 52, 46), (60, 42, 40)),
        "belt": ramp((167, 150, 90), (145, 124, 68)),
    }
    return Rig(pal=pal, head_r=4.6, head_y=12.0, torso=(4.1, 3.0, 3.0), torso_y=6.2,
               shoulder=(3.9, 8.0), arm_len=3.6, arm_r=1.3, leg_top=3.4, leg_r=1.5, hip_x=1.8,
               hair_style="short", face_w=1.0, eye_h=-0.18, eye_sep=0.4, extras=(beard(pal["beard"]),),
               shield_r=3.4, hair_layer=True, flat=True, fringe=True, side_diag=True)


# Mago: os estágios mudam roupa, cabelo e barba, não as proporções — assim
# as peças de equipamento do mago servem nos três.
MAGE_STAGES = {
    # tons do pack, apagados (ver human())
    1: dict(robe=ramp((74, 92, 110), (58, 72, 90), (96, 116, 130)), hair=ramp((133, 101, 85), (99, 66, 56)),
            belt=ramp((145, 124, 68), (110, 86, 52)), beard=None),
    2: dict(robe=ramp((96, 80, 118), (74, 60, 96), (122, 104, 142)), hair=ramp((190, 176, 118), (167, 150, 90)),
            belt=ramp((190, 176, 118), (145, 124, 68)), beard=(ramp((190, 176, 118), (167, 150, 90)), 0.0)),
    3: dict(robe=ramp((58, 60, 82), (42, 44, 62), (80, 84, 108)), hair=ramp((200, 198, 190), (166, 164, 158)),
            belt=ramp((190, 176, 118), (145, 124, 68)), beard=(ramp((200, 198, 190), (166, 164, 158)), 1.0),
            eyes=(150, 240, 255)),
}


def mage(stage=1, element=None):
    st = MAGE_STAGES[stage]
    pal = {
        "skin": ramp((222, 180, 146), (184, 136, 112)), "hair": st["hair"], "shirt": st["robe"],
        "pants": st["robe"], "boots": ramp((77, 52, 46), (60, 42, 40)), "belt": st["belt"],
    }
    extras = [robe]
    if st["beard"]:
        extras.append(beard(*st["beard"]))
    if st.get("eyes"):              # olhos que brilham: a própria cor do olho (segue o ajuste do lado)
        pal["eye"] = st["eyes"]
    return Rig(pal=pal, extras=tuple(extras), hair_layer=True, flat=True, fringe=True, side_diag=True)


FAIRY_HAIR = {   # (estágios 1-2, estágio 3 mais claro) — ref. fada_estilo
    "agua":  (ramp((112, 184, 176), (78, 140, 140), (160, 214, 200)), ramp((176, 214, 206), (128, 176, 176), (222, 238, 230))),
    "fogo":  (ramp((214, 150, 128), (176, 106, 98), (236, 190, 160)), ramp((236, 200, 178), (200, 150, 136), (250, 226, 206))),
    "terra": (ramp((150, 184, 120), (108, 146, 96), (190, 212, 150)), ramp((200, 222, 176), (156, 190, 140), (230, 240, 206))),
    "ar":    (ramp((206, 198, 222), (164, 156, 190), (232, 228, 240)), ramp((232, 228, 240), (196, 190, 216), (248, 246, 250))),
    "natureza": (ramp((206, 126, 164), (160, 88, 134), (236, 170, 192)), ramp((230, 170, 196), (188, 124, 164), (250, 210, 222))),
}
FAIRY_FOLHA = ((104, 152, 76), (72, 114, 62))
FAIRY_CLOTH = {1: ramp((104, 150, 132), (78, 118, 108), (132, 176, 152)),
               2: ramp((168, 200, 196), (128, 166, 170), (206, 226, 220)),
               3: ramp((220, 226, 220), (176, 190, 196), (244, 244, 236))}
FAIRY_STAGES = {
    1: dict(head_r=4.0, head_y=9.6, torso=(2.2, 2.2, 1.7), torso_y=4.8, shoulder=(2.0, 6.2), arm_len=2.5,
            arm_r=0.8, leg_top=2.8, leg_r=0.85, hip_x=0.9, hover=3.0, wing_k=0.75),
    2: dict(head_r=4.4, head_y=11.4, torso=(2.6, 2.6, 2.0), torso_y=5.8, shoulder=(2.4, 7.4), arm_len=3.0,
            arm_r=0.9, leg_top=3.4, leg_r=0.95, hip_x=1.1, hover=4.0, wing_k=1.0),
    3: dict(head_r=4.5, head_y=13.2, torso=(2.8, 3.0, 2.2), torso_y=6.8, shoulder=(2.6, 8.8), arm_len=3.5,
            arm_r=0.95, leg_top=4.3, leg_r=1.0, hip_x=1.2, hover=4.5, wing_k=1.25),
}


def fairy_folhas(rig, pose):
    """Fada de natureza: duas folhas de cada lado do cabelo cor de flor."""
    r, hy = rig.o["head_r"], rig.head_c[1]
    for s, az, k, cor in ((1, 70, 1.0, FAIRY_FOLHA), (-1, -70, 1.0, FAIRY_FOLHA), (1, 40, 0.7, FAIRY_FOLHA[1:] * 2), (-1, -40, 0.7, FAIRY_FOLHA[1:] * 2)):
        t = math.radians(az)
        a = (math.sin(t) * r * 0.8, hy + r * 0.66, math.cos(t) * r * 0.75)
        leaf(rig, a, add(a, (s * r * 0.62 * k, r * 0.42 * k, 0)), 0.9, cor, group="folha%d" % az, head_off=0.32)


def fairy(stage=1, element="terra"):
    """Fada aventureira (ref. da fada em 3 estágios): orelha de elfo, olho âmbar, túnica curta
    com cinto, calça e bota; 2 = ombreira e tiara, 3 = ouro, auréola e asas de pena."""
    cl = FAIRY_CLOTH[stage]
    pal = {
        "skin": ramp((236, 200, 172), (206, 162, 140)), "hair": FAIRY_HAIR[element][stage == 3],
        "shirt": cl, "sleeve": cl if stage == 1 else ramp((236, 200, 172), (206, 162, 140)),
        "pants": ramp((96, 108, 100), (72, 82, 80)) if stage == 1 else ramp((120, 140, 140), (90, 108, 112)),
        "boots": ramp((126, 88, 64), (96, 64, 50), (150, 110, 80)),
        "belt": ramp((196, 168, 112), (160, 128, 84)) if stage == 1 else GOLD,
    }
    if stage == 3:                  # olho dourado só no último estágio
        pal["eye"] = (214, 150, 70)
    extras = [ground_shadow, fairy_wings, elf_ears, garments, fairy_pads]
    extras += ([fairy_crown] if stage >= 2 else []) + ([fairy_tiara] if stage == 3 else []) + ([fairy_folhas] if element == "natureza" else [])
    return Rig(pal=pal, hair_style="long", extras=tuple(extras), elem=ELEMENTS[element], fstage=stage,
               garments=[{"kind": "tunica_corda", "colors": cl}], cloth_amp=1.4, fringe=True, lashes=True,
               hair_front=True, body_cast=fairy_glow, flat=True, side_diag=True, **FAIRY_STAGES[stage])


# ─── Draco ───────────────────────────────────────────────────────────────────
# Corpo no molde dos povos; o que faz dele draco são as peças abaixo. Os outros chifres e asas: estilos.py.
DRACO_ESCAMA = dict(skin=((96, 84, 112), (70, 60, 86)), dorso=((56, 47, 70), (43, 36, 56)), placa=((158, 142, 156), (118, 102, 124)),
              horn=((66, 54, 66), (45, 37, 49)), ponta=((122, 104, 110), (90, 76, 86)), pants=((66, 56, 72), (50, 42, 58)), boots=((83, 67, 97), (62, 49, 74)),
              belt=((196, 150, 74), (146, 104, 54)), boca=((56, 42, 62), (56, 42, 62)))
DRACO_ELEMENTO = {        # olho (de baixo e de cima), pano, membrana da asa, veia
    "fogo": dict(eye=(222, 120, 62), brilho=(240, 166, 94), shirt=((122, 44, 50), (86, 32, 44)), wing=((98, 62, 84), (70, 46, 68)), veia=((240, 166, 92), (206, 98, 56))),
    "agua": dict(eye=(92, 168, 192), brilho=(152, 214, 222), shirt=((48, 72, 108), (36, 50, 82)), wing=((66, 74, 108), (50, 54, 86)), veia=((152, 214, 220), (84, 150, 184))),
    "terra": dict(eye=(166, 158, 76), brilho=(212, 196, 116), shirt=((80, 86, 54), (58, 62, 44)), wing=((86, 78, 72), (62, 56, 58)), veia=((212, 196, 114), (158, 138, 74))),
    "ar": dict(eye=(166, 196, 206), brilho=(222, 236, 238), shirt=((122, 128, 142), (90, 94, 112)), wing=((98, 96, 120), (72, 70, 94)), veia=((222, 236, 236), (158, 188, 202))),
}
# O que cresce em cada estágio. corpo: medidas do Rig · chifre: comprimento e grossura · asa: tamanho e se
# já tem o recorte do estilo · cauda: elos, tamanho do elo, grossura, espinhos · ombro: espinho da ombreira ·
# barra: onde o pano acaba, em alturas de perna · veia: brasas a mais (braço, cauda, asa) · garra: tamanho do rastro do golpe ·
# ponta_asa: ponta do chifre que cai na frente da asa
DRACO_ESTAGIO = {
    1: dict(corpo=dict(head_r=4.6, head_y=14.6, torso=(3.7, 3.2, 2.5), torso_y=7.6, shoulder=(3.3, 9.6), arm_r=1.2, arm_len=4.7, leg_r=1.35, hip_x=1.6, leg_top=4.8),
            chifre=(1.0, 1.0), asa=(1.0, False), cauda=(7, 1.35, 1.0, 0), cauda_sobe=1.0, ombro=0.0, barra=(0.46, 0.69), veia=0, garra=1.0),
    2: dict(corpo=dict(head_r=4.7, head_y=16.4, torso=(4.2, 3.6, 2.8), torso_y=8.7, shoulder=(3.9, 11.0), arm_r=1.35, arm_len=5.3, leg_r=1.5, hip_x=1.8, leg_top=5.6),
            chifre=(1.22, 1.08), asa=(1.6, True), cauda=(9, 1.85, 1.15, 4), cauda_sobe=0.8, ombro=1.9, barra=(0.36, 0.64), veia=1, garra=1.25),
    3: dict(corpo=dict(head_r=4.9, head_y=18.6, torso=(4.9, 4.1, 3.1), torso_y=9.9, shoulder=(4.7, 12.7), arm_r=1.55, arm_len=6.0, leg_r=1.7, hip_x=2.1, leg_top=6.5),
            chifre=(1.42, 1.2), asa=(2.15, True), cauda=(11, 2.05, 1.3, 6), cauda_sobe=0.72, ombro=2.9, barra=(0.28, 0.6), veia=2, garra=1.55, ponta_asa=((168, 150, 144), (124, 106, 108))),
}


def draco_olhos(rig, pose):
    """Olho calmo: duas brasas pequenas sob a pálpebra pesada, que cai para fora."""
    pal = rig.o["pal"]
    olhos = [s for s in rig.out if type(s) is Dots and abs(s.depth - rig.head_shape.depth - 0.05) < 0.01]
    px = sorted({_out_px(p) for s in olhos for p in s.pts})
    if not px:
        return
    prof = max(s.depth for s in olhos)
    for s in olhos:
        rig.out.remove(s)
    cx = _out_px(rig.P(rig.head_c))[0]
    cmap = {}
    grupos = []
    for x in sorted({p[0] for p in px}):             # colunas vizinhas são o mesmo olho (cabeça inclinada)
        grupos = grupos[:-1] + [grupos[-1] + [x]] if grupos and x - grupos[-1][-1] < 3 else grupos + [[x]]
    for g in grupos:                                 # sempre uma fenda em pé, de 2 pixels
        x = max(g, key=lambda v: (sum(a == v for a, _ in px), -abs(v - cx)))
        y, fora = min(b for a, b in px if a == x), 1 if x >= cx else -1
        cmap[(x, y)], cmap[(x, y + 1)] = pal["brilho"], pal["eye"]
        cmap[(x, y - 1)] = cmap[(x - fora, y - 1)] = cmap[(x + fora, y)] = pal["dorso"][1]
    rig.out.append(Tela(cmap, prof + 3))


def draco_focinho(rig, pose, larg=0.4, alto=0.26, longe=0.4, narina=False):
    """Focinho baixo e liso, da cor da pele, que nasce da testa: sem presa e sem sobrancelha."""
    pal, r, hy = rig.o["pal"], rig.o["head_r"], rig.head_c[1]
    rig.ellipsoid((0, hy - r * 0.38, r * 0.66), (r * larg, r * alto, r * longe), pal["skin"], head_off=0.1, group="muzzle")
    if narina and rig._face_visible():
        rig.dots([(s * r * 0.15, hy - r * 0.34, r * (0.68 + longe)) for s in (-1, 1)], pal["dorso"][0], head_off=0.32)


def draco_dorso(rig, pose):
    """Placas escuras da testa à nuca."""
    pal, r, hy = rig.o["pal"], rig.o["head_r"], rig.head_c[1]
    for k in range(4):
        phi = math.radians(12 + 30 * k)
        rig.ellipsoid((0, hy + r * 0.88 * math.cos(phi), -r * 0.96 * math.sin(phi)), (r * (0.16 + 0.04 * k), r * 0.22, r * 0.22), pal["dorso"], head_off=0.05, group="mane")


def draco_orelhas(rig, pose):
    """Orelha de elfo: grossa na raiz, para trás e para cima."""
    pal, r, hy = rig.o["pal"], rig.o["head_r"], rig.head_c[1]
    for s in (-1, 1):
        a, b, c = [(s * x * r, hy + y * r, z * r) for x, y, z in ((0.8, 0.02, 0.0), (1.28, 0.2, -0.15), (1.72, 0.52, -0.3))]
        curve(rig, a, b, c, (1.35, 1.0, 0.4), pal["skin"], head_off=0.04, group="ear%d" % s)


def draco_chifres(*chifres, ponta="ponta"):
    """Osso escuro liso; só a ponta clareia um pouco. De cada chifre, os pontos em raios da cabeça (lado, altura,
    frente) e a grossura; lado 0 = um só, no meio. O tamanho vem da peça (o["peca"]), presa na raiz."""
    def fn(rig, pose):
        o, pal = rig.o, rig.o["pal"]
        for i, (pts, gr) in enumerate(chifres):
            fim = sum(math.dist(a, b) for a, b in zip(pts, pts[1:])) * o["head_r"] * 0.84 * o["peca"]
            for s in (-1, 1) if pts[0][0] else (1,):
                tubo(rig, pose, [(s * x, y, z) for x, y, z in pts], [g * o["chifre_r"] for g in gr], pal["horn"], "horn%d" % (s * (i + 1)), off=0.22,
                     bands=[(99, 99, fim, pal[ponta], False)])
    return fn


def draco_cauda(rig, pose):
    """Cauda grossa de lagarto, com a crista escura e a ponta em lança."""
    o, pal = rig.o, rig.o["pal"]
    n, elo, gr, espinhos = o["cauda"]
    root = (0, o["leg_top"] - 0.2 + pose.get("bob", 0.0), -o["torso"][2] * 0.75)
    wag = 9 * math.cos(pose.get("breath", 0.0))
    lado = max((-1, 1), key=lambda s: abs(rig.F0.world((s * 0.56, 0.0, -0.83))[0]) - 0.01 * s)      # sai para o lado em que aparece, igual na esquerda e na direita
    vento = 24 * pose.get("cloth", (0.05,))[0] + 0.5 * max(0.0, pose.get("lean", 0.0))               # correndo ela estica para trás, por baixo da asa
    pts = chain(rig, pose, root, n, elo, lambda k: lado * (34 + 4 * k) + wag * k / 7, lambda k: -50 - vento + (15 * k * 7 / n + 0.05 * vento * k) * o["cauda_sobe"])
    pts = [(x, max(y, 0.9), z) for x, y, z in pts]
    rig.tube(pts, [gr * (1.7 - 1.0 * k / n) for k in range(n + 1)], pal["skin"], bias=-0.3, group="tail")
    for k in range(espinhos):        # placas em pé no dorso da cauda
        a = pts[3 + k]
        leaf(rig, add(a, (0, 0.3, 0)), add(a, (0, gr * 2.3 - 0.2 * k, -0.9)), 0.8, pal["dorso"], bias=-0.32, group="tail")
    if o["veia"] > 1:                # o último elo aceso
        risco(rig, [_lerp(pts[-3], pts[-2], 0.5), pts[-2]], pal["veia"][1], r=0.5, bias=0.4, group="tail")
    a, b = pts[-2], pts[-1]
    d = _norm(tuple(q - p for p, q in zip(a, b)))
    leaf(rig, add(b, mul(d, -0.8)), add(b, mul(d, 2.6 * gr * gr)), 1.25 * math.sqrt(gr), pal["dorso"], bias=-0.2, group="tail")


# Asa: pulso, pontas dos dedos, recortes e o trecho aceso da veia
DRACO_ABRE = math.radians(34)
DRACO_ASA = ((3.4, 2.2), ((8.6, 2.4), (7.4, -2.6), (4.2, -4.8)), ((6.4, -0.6), (4.6, -2.8)), (0.3, 0.72))


def draco_asas(corte):
    """Asa de couro: braço e dedos de osso grossos, membrana na cor do elemento em dois tons."""
    def fn(rig, pose):
        o, pal, (k, propria) = rig.o, rig.o["pal"], rig.o["asa"]
        pulso, pontas, recortes, (v0, v1) = corte if propria else DRACO_ASA
        costas = rig.facing_cam((0, 0, -1)) > 0
        a = DRACO_ABRE + math.radians(pose.get("flap", pose.get("bob", 0.0) * 9.0))
        for s in (-1, 1):
            if abs(rig.F0.world((s * math.cos(DRACO_ABRE), 0.0, -math.sin(DRACO_ABRE)))[0]) < 0.3:       # de perfil a asa vira um fio (pela direção, não pelo quadro: não pisca)
                continue
            raiz = (s * 1.1, o["shoulder"][1] - 0.6 + pose.get("bob", 0.0), -o["torso"][2] * 1.05)
            W = lambda p: add(raiz, mul((s * math.cos(a), 0.0, -math.sin(a)), p[0] * k), (0, p[1] * k, 0))
            punho, dedos, vaos, fim = W(pulso), [W(p) for p in pontas], [W(p) for p in recortes], W((1.0, -2.4))
            g, z = "wing%d" % s, (2.4 if costas else -0.4)
            base = rig.poly([raiz, punho, dedos[0], vaos[0], dedos[1], vaos[1], dedos[2], fim], (pal["wing"][0],) * 2, bias=z, group=g, shade=False)
            for t in () if rig.facing_cam((0, 0, 1)) > 0.9 and not propria else ([punho, dedos[0], vaos[0]], [punho, dedos[1], vaos[1]]):      # dobra: metade de cada gomo na sombra
                rig.poly(t, (pal["wing"][1],) * 2, group=g, shade=False).depth = base.depth + 0.01
            for p, q, rr in [(raiz, punho, 0.62)] + [(punho, d, 0.36) for d in dedos[:2 + propria]]:
                rig.capsule(p, q, rr, (pal["horn"][0],) * 2, group=g, shade=False).depth = base.depth + 0.02
            for d, v in ((dedos[0], vaos[0]), (dedos[1], vaos[1]))[:2 if o["veia"] > 1 else 0]:      # pleno: a veia acende no couro, entre um dedo e outro
                m, cor = _lerp(d, v, 0.62), tuple(round(a) for a in _lerp(pal["veia"][1], pal["wing"][0], 0.45))
                rig.capsule(_lerp(punho, m, v0), _lerp(punho, m, v1), 0.3, (cor,) * 2, group=g, shade=False).depth = base.depth + 0.03
    return fn


def draco_estilo(chifres, corte=DRACO_ASA):
    """A camada que troca com o estilo: chifres e, do 2º estágio em diante, o recorte da asa."""
    asas = draco_asas(corte)

    def fn(rig, pose):
        asas(rig, pose)
        chifres(rig, pose)
    return fn


_curvo = draco_estilo(draco_chifres((((0.5, 0.66, 0.1), (0.86, 1.0, -0.3), (1.02, 1.42, -0.85), (0.88, 1.8, -1.45)), (1.5, 1.35, 0.6))))


def draco_curvo(rig, pose):
    """O estilo da folha: a 1ª opção do traço "chifres"."""
    _curvo(rig, pose)


def draco_peito(rig, pose):
    """Placas claras da garganta à barriga, com a veia do elemento no meio, no decote do pano."""
    o, pal = rig.o, rig.o["pal"]
    (tx, ty, tz), y = o["torso"], o["torso_y"] + pose.get("bob", 0.0)
    for a, b, w, c in ((1.0, -0.12, 1.75, 0), (-0.05, -0.6, 1.2, 1)):      # garganta e peito claros, barriga na sombra
        rig.poly([(-w, y + ty * a, tz * 0.75), (w, y + ty * a, tz * 0.75), (w * 0.7, y + ty * b, tz * 1.05), (-w * 0.7, y + ty * b, tz * 1.05)],
                 (pal["placa"][c],) * 2, bias=0.5, group="body", shade=False)
    if rig.facing_cam((0, 0, 1)) > 0.2:     # veia do elemento: a fresta entre duas placas, acesa
        fogo = pose.get("brasa", 0.0)       # antes do sopro a brasa sobe pela garganta
        for k, (alt, w) in enumerate(((0.5, 0.75), (0.08, 0.4), (0.92, 0.75))[:2 + (fogo > 0.5)]):
            cor = o["elem"][2 if k == 0 else 1] if fogo > 0.8 else pal["veia"][k == 1 and fogo < 0.4]
            risco(rig, [(-w, y + ty * alt, tz * (1 + 0.04 * (k == 1))), (w, y + ty * alt, tz * (1 + 0.04 * (k == 1)))], cor, r=0.34, bias=0.8, group="body")


def draco_pano(rig, pose):
    """Saiote de tiras: a do meio clara na frente, as do lado na sombra."""
    o, col, n = rig.o, rig.o["pal"]["shirt"], 9
    (tx, _, tz), bob = o["torso"], pose.get("bob", 0.0)
    lift, sway, flap, ph = pose.get("cloth", (0.05, 0.0, 0.1, 0.0))
    y0, barra = o["torso_y"] - 1.9 + bob, [v * o["leg_top"] for v in o["barra"]]

    def at(j, baixo):
        t = math.tau * j / n
        s, c = math.sin(t), math.cos(t)
        k = (1 - c) / 2
        if not baixo:
            return (s * tx * 0.94, y0, c * tz * 0.94)
        return (s * tx * 1.16 + sway * 0.6 * k, barra[int(2 * j) % 2] + 2.4 * lift * k, c * tz * 1.28 - 3.0 * lift * k + 0.25 * flap * math.sin(ph + t))
    for j in range(n):
        t = math.tau * j / n
        rig.poly([at(j - 0.5, 0), at(j + 0.5, 0), at(j + 0.5, 1), at(j, 1), at(j - 0.5, 1)], (col[min(j, n - j) % 2],) * 2,
                 bias=0.9 if rig.facing_cam((math.sin(t), 0, math.cos(t))) > 0 else -1.0, group="saiote", shade=False)


def draco_ombreiras(rig, pose):
    """Duas placas de escama sobrepostas em cada ombro; crescido, um espinho sai da de cima."""
    pal, r = rig.o["pal"], rig.o["arm_r"]
    for s, h in rig.hands.items():
        o = rig.shoulder(pose, s)
        for k in (1, 0):
            c = add(_lerp(o, h, 0.08 + 0.26 * k), (s * (0.35 - 0.1 * k), 0.15, 0))
            rig.ellipsoid(c, (r * (1.2 - 0.05 * k), 0.95, r * 1.2), (pal["skin"][1],) * 2 if k else pal["dorso"], bias=1.0 - 0.2 * k, group="arm%d" % s, shade=not k)
        if rig.o["ombro"]:
            a, L = add(o, (s * 0.7, 0.5, 0)), rig.o["ombro"]
            rig.tube([a, add(a, (s * 0.55 * L, 0.45 * L, -0.2 * L)), add(a, (s * 0.75 * L, 1.05 * L, -0.4 * L))], [1.0, 0.75, 0.4], pal["horn"], bias=0.6, group="espinho%d" % s, bands=[(99, 99, L * 0.95, pal["ponta"], False)])


def draco_garras(rig, pose):
    """Garras claras; crescido, a veia do elemento acende no antebraço."""
    pal = rig.o["pal"]
    for s, h in rig.hands.items():
        for k in range(rig.o["veia"]):
            rig.dots([_lerp(h, rig.elbows[s], 0.45 + 0.45 * k)], pal["veia"][k], bias=2.6)
        rig.dots([add(h, (-0.6, -0.9, 0.5)), add(h, (0.6, -0.9, 0.5))], pal["ponta"][0], bias=2.4)


def draco_boca(rig):
    r = rig.o["head_r"]
    return add(rig.head_c, (0, -0.66 * r, 1.05 * r))


# ─── Poses: as dos humanos; próprios do draco são a asa e o sopro ───

DRACO_FLAP = {    # graus somados à abertura (mais = dobrada para trás), por quadro
    "idle": (0, -5), "walk": (6, 0, -6, 6, 0, -6), "run": (22, 14, 8, 14, 22, 14, 8, 14), "dash": (24, 30), "freia": (6, -16, -12, -2), "attack": (6, 12, 2, -12, -8, 0),
    "cast": (4, 6, 9, 12, 14, 14, -14, -8), "hurt": (-16, -8)}
DRACO_SOPRO = [       # (inclinação, braço para trás, abre, altura): enche o peito, segura e despeja
    (-2, -4, 14, 0.0), (-4, -10, 20, 0.1), (-6, -16, 26, 0.3), (-8, -22, 30, 0.4), (-9, -26, 34, 0.5), (-9, -28, 36, 0.5), (15, -42, 34, -0.5), (9, -30, 28, -0.3)]


def pose_sopro(i, rig):
    """O feitiço do draco sai da boca: as faíscas do elemento entram, a brasa sobe pelo peito e, no quadro
    CAST_RELEASE, ele se inclina e solta. O cone em si é do SpellFx, por cima da folha."""
    lean, a, b, bob = DRACO_SOPRO[i]
    cores = rig.o["elem"]

    def carga(rig):
        m, (_, sy) = draco_boca(rig), rig.screen_dir()
        rnd = random.Random(60 + i)
        if i <= 4:                                   # faíscas puxadas para a boca
            d, cx, cy = (9.0, 7.0, 5.0, 3.6, 2.4)[i], *rig.P(m)
            cmap = {}
            for k in range(6):
                t = k * math.tau / 6 + 0.35 * i
                x, y = _out_px((cx + math.cos(t) * d * rnd.uniform(0.8, 1.15), cy + math.sin(t) * d * 0.75))
                cmap[(x, y)] = cores[1]
                if i >= 2:
                    cmap[(x + (1 if math.cos(t) < 0 else -1), y)] = cores[2]
            rig.out.append(Tela(cmap, rig.head_depth + (3 if sy > -0.1 else -9)))      # de costas, atrás da cabeça
        raio = (0, 0, 0.7, 0.9, 1.1, 1.25, 1.9, 1.1)[i]
        if raio and rig.facing_cam((0, 0, 1)) > -0.3:
            glow_at(add(m, (0, 0, 0.6)), raio, cores, rig, bias=rig.head_depth + 4 - rig.depth(m))
    return {"arm_r": (a, b), "arm_l": (a, b), "lean": lean, "bob": bob, "leg_l": (0.9 + 0.7 * (i == 6), 0), "leg_r": (-0.7 - 0.5 * (i == 6), 0),
            "brasa": (0.1, 0.3, 0.5, 0.7, 0.85, 1.0, 1.0, 0.5)[i], "fx": [carga]}


def _draco_pose(acao, pose):
    return lambda i, rig: dict(pose(i, rig), flap=DRACO_FLAP[acao][i])


def draco_f(rig):
    """Aprovada e fora do jogo (o draco não tem gênero): OUTFITS["dragon"] = {"f": draco_f} grava as folhas.
    Corpo feminino dos povos; chifre um pouco mais fino e o pano mais comprido."""
    peca_m = rig.o["peca"]
    _povo_f(rig)
    rig.o.update(peca=peca_m * 1.04, chifre_r=rig.o["chifre_r"] * 0.86, barra=[v * 0.72 for v in rig.o["barra"]], cauda=(*rig.o["cauda"][:2], rig.o["cauda"][2] * 0.88, rig.o["cauda"][3]))


def draco(estagio=1, elemento="fogo"):
    pal, st = dict(DRACO_ESCAMA, **DRACO_ELEMENTO[elemento]), DRACO_ESTAGIO[estagio]
    pal.update(sleeve=pal["skin"], chest=pal["placa"], ponta_asa=st.get("ponta_asa", pal["ponta"]))
    o = dict(Rig.DEFAULTS, **MOLDE)
    o.update(st["corpo"], peca=st["chifre"][0], chifre_r=st["chifre"][1], **{k: st[k] for k in ("asa", "cauda", "cauda_sobe", "ombro", "barra", "veia", "garra")}, sid="dragon",
             eye_sep=0.46, eye_h=0.06, eye_l_dx=0, neck=1.5, lower=hock_legs, elem=ELEMENTS[elemento], elem_name=elemento, boca=draco_boca,
             extras=(draco_curvo, draco_cauda, draco_peito, draco_pano, draco_ombreiras, draco_garras, draco_orelhas, draco_dorso, draco_focinho, draco_olhos))
    return Rig(pal=pal, **o)


# ─── Peças presas na cabeça: pontos em raios dela (x para o lado, y para cima, z para a frente) ───

def cab(rig):
    return rig.o["head_r"], rig.head_c[1], rig.o["pal"], rig.o.get("peca", 1.0)


def pt(rig, p, raiz=None):
    """Ponto da cabeça; com raiz, a distância até ela cresce com o tamanho da peça."""
    r, hy, _, k = cab(rig)
    if raiz:
        p = tuple(a + (b - a) * k for a, b in zip(raiz, p))
    return (p[0] * r, hy + p[1] * r, p[2] * r)


def suave(pts, n=3):
    """Curva que passa pelos pontos (Catmull-Rom)."""
    q = [pts[0], *pts, pts[-1]]
    out = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        for i in range(n):
            t = i / n
            out.append(tuple(0.5 * (2 * v1 + (v2 - v0) * t + (2 * v0 - 5 * v1 + 4 * v2 - v3) * t * t + (3 * v1 - v0 - 3 * v2 + v3) * t ** 3)
                             for v0, v1, v2, v3 in zip(a, b, c, d)))
    return out + [pts[-1]]


def tubo(rig, pose, pts, raios, cor, grupo, off=0.22, solto=0.0, **kw):
    """Tubo curvo preso na cabeça pelo 1º ponto; solto = quanto a ponta se atrasa do corpo."""
    n = len(pts)
    curva = suave([pt(rig, p, pts[0]) for p in pts])
    rad = [raios[0] + (raios[1] - raios[0]) * 2 * t if t < 0.5 else raios[1] + (raios[2] - raios[1]) * (2 * t - 1) for t in (i / (len(curva) - 1) for i in range(len(curva)))]
    if solto:
        sw = swing(rig, pose, 0.06, solto)
        curva = [add(p, mul(sw, i / (3 * n - 3))) for i, p in enumerate(curva)]
    for sh, a, b in zip(rig.tube(curva, rad, cor, group=grupo, **kw), curva, curva[1:]):
        rig.on_head(sh, _lerp(a, b, 0.5), off)


# ─── Partes soltas: cauda, penas, orelhas e capuz ───────────────────────────
# Tudo que fica preso por uma ponta só repete o movimento do corpo ATRASADO. O
# atraso é em segundos (não em quadros): vale igual no andar (8 fps), na corrida
# (12 fps) e nos golpes, e nos ciclos dá a volta, então o laço fecha sozinho.
# Usa quem tem o["sid"] (nome em SPECIES).

def _mix_pose(a, b, u):
    """Pose entre duas (só os números: braços, pernas, inclinação...)."""
    out = {}
    for k in set(a) | set(b):
        va, vb = a.get(k), b.get(k)
        ref = va if va is not None else vb
        if isinstance(ref, bool) or not isinstance(ref, (int, float, tuple)):
            continue
        zero = tuple(0.0 for _ in ref) if isinstance(ref, tuple) else 0.0
        va, vb = zero if va is None else va, zero if vb is None else vb
        out[k] = _lerp(va, vb, u) if isinstance(ref, tuple) else va + (vb - va) * u
    return out


def late(rig, action, i):
    """Devolve f(s): a pose do corpo s segundos antes do quadro i desta ação. Antes
    do começo de uma ação sem ciclo, o corpo estava parado."""
    acts = rig.o.setdefault("tracks", {})
    if not acts:
        for a, n, fps, loop, fn in species_actions(SPECIES[rig.o["sid"]]):
            acts[a] = (fps, loop, [fn(j, rig) for j in range(n)])
        acts["death"] = (8, False, [pose_death(j, rig) for j in range(3)])
    fps, loop, poses = acts[action]
    n = len(poses)

    def at(j):
        return poses[j % n] if loop else poses[min(j, n - 1)] if j >= 0 else pose_idle(0)

    def fn(s):
        t = i - s * fps
        j = math.floor(t)
        return _mix_pose(at(j), at(j + 1), t - j)
    return fn


def hip_sway(pose):
    """Giro do quadril (-1 a 1, mais ou menos): passada das pernas e balanço dos braços."""
    (sl, _), (sr, _) = pose.get("leg_l", (0, 0)), pose.get("leg_r", (0, 0))
    (al, _), (ar, _) = pose.get("arm_l", (0, 0)), pose.get("arm_r", (0, 0))
    return (sr - sl) / 5.0 + (al - ar) / 200.0


# ─── Povos do continente ─────────────────────────────────────────────────────
# Corpo no molde global (docs/PERSONAGENS_PASSOS.md, seção 9); cada povo troca as
# partes que dão a silhueta. Cores: só tons que existem em images/pack.
MOLDE = dict(flat=True, side_diag=True, head_ky=0.86, head_split=0.2, eye_sep=0.43, eye_l_dx=-1,
             eye_inset=True, round_shoulder=True, hand_bias=2.0, hair_style=None)


def vest(rig, pose):
    """Colete sem manga: decote em V com o peito do povo aparecendo."""
    o, pal = rig.o, rig.o["pal"]
    _, tyr, tz = o["torso"]
    ty = o["torso_y"] + pose.get("bob", 0.0)
    c = pal["chest"]
    rig.poly([(-1.35, ty + tyr * 0.95, tz * 0.7), (1.35, ty + tyr * 0.95, tz * 0.7), (0, ty - tyr * 0.1, tz * 1.05)],
             (c[0], c[0]), bias=0.5, group="body", shade=False)


# Sibilantes: do quadril para baixo é serpente, com capuz de naja atrás da cabeça.
SNAKE_LEN = 17                     # trechos da cauda no chão
COIL = {"walk": 0.0, "run": 0.0, "dash": 0.0, "freia": 0.0, "swim": 0.0, "swim_idle": 0.0, "death": 0.0}   # resto: enrolada


def snake_body(rig, pose):
    """Tronco de serpente: desce do quadril ao chão e segue atrás. Parada, a cauda
    passa pela frente, dá a volta e levanta a ponta de um lado; andando, cada trecho
    repete o rumo do quadril com atraso (a onda corre para a ponta, como na cobra)."""
    o, pal = rig.o, rig.o["pal"]
    bob = pose.get("bob", 0.0)
    then = pose.get("late", lambda s: pose)
    up = math.cos(math.radians(pose.get("roll", 0.0)))         # 1 em pé, 0 caída
    pts = [(0.0, o["torso_y"] - 1.6 + bob, 0.0), (0.0, 4.8 + bob * 0.5, 0.2), (0.0, 2.9, -0.2)]
    rad = [2.7, 2.6, 2.35]
    if pose.get("coil", 1.0):
        wag = math.cos(pose.get("breath", 0.0))
        path = [(-1.6, -1.6), (-3.6, -1.4), (-5.0, 0.0), (-4.7, 1.9), (-2.9, 3.2), (-0.5, 3.7), (2.0, 3.4), (4.2, 2.3),
                (5.6, 0.7), (6.5, -0.9), (7.4, -1.8), (8.3, -2.2), (8.9 + 0.5 * wag, -2.3), (9.1 + 1.0 * wag, -2.3)]
        for k, (x, z) in enumerate(path):
            u = k / (len(path) - 1)
            rise = [0.9, 0.4, 0.1, 0, 0, 0, 0, 0, 0, 0.15, 0.6, 1.5, 2.8, 4.1][k]
            rad.append(2.2 - 0.6 * u - 1.0 * max(0.0, u - 0.6) / 0.4)
            pts.append((x, rad[-1] + rise, z))
    else:
        x, z = 0.0, -0.8
        for k in range(SNAKE_LEN):
            u = k / (SNAKE_LEN - 1)
            th = 0.95 * min(1.0, 0.3 + u * 2) * hip_sway(then(0.045 * k))
            x, z = x + math.sin(th), z - math.cos(th)
            rad.append(2.25 - 0.75 * u - 1.0 * max(0.0, u - 0.7) / 0.3)
            pts.append((x, rad[-1], z))
    n0 = 2                                                      # os primeiros pontos são do corpo; o resto, do chão
    pts = [p if k < n0 else _lerp((p[2] * 0.25, 2.0 - 0.95 * (k - n0), p[0] * 0.8), rig.ground(p), up)
           for k, p in enumerate(pts)]
    skin = pal["skin"]
    # o que passa por trás do corpo fica na sombra dele
    rig.tube(pts, rad, lambda m: skin if rig.F.world(m)[2] > -1.0 or abs(m[0]) + abs(m[2]) > 4.6 else (skin[1], skin[1]),
             bias=-0.2, group="snake", bands=[(5.6, 2.1, 7.2, pal["mark"], True)])
    front = [add(p, (0, 0, r * 0.6)) for p, r in zip(pts[:3], rad)]
    front.append(_lerp((0.0, -1.0, 1.2), rig.ground((0.0, 1.45, 0.9)), up))
    rig.tube(front, [r * 0.66 for r in rad[:3]] + [1.45], pal["belly"], bias=0.5, group="snake",
             bands=[(1.34, 0.67, 0.0, (pal["belly"][1], pal["belly"][1]), False)])


# contorno do capuz: (meia largura, altura) em raios da cabeça; estreito em cima,
# mais largo na altura do ombro e fechando no meio das costas
HOOD = [(0.0, 0.5), (0.72, 0.42), (1.12, 0.0), (1.42, -0.5), (1.52, -0.95), (1.38, -1.45), (1.02, -1.95), (0.55, -2.4), (0.0, -2.65)]


def cobra_hood(rig, pose):
    """Capuz de naja atrás da cabeça: abre quando o corpo recua (susto, golpe) e
    fecha com o vento da corrida."""
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    then = pose.get("late", lambda s: pose)
    w = max(0.62, min(1.2, 1.0 - 0.018 * then(0.06).get("lean", 0.0))) * (0.5 + 0.5 * rig.o["peca"])

    def flat(half, z):
        return [(x * r * w, hy + y * r, z) for x, y in half] + [(-x * r * w, hy + y * r, z) for x, y in reversed(half[1:-1])]
    rig.poly(flat(HOOD, -1.2), pal["skin"], group="hood")
    inner = [(x - min(x, 0.24), y) for x, y in HOOD[:6]] + [(0.0, -1.7)]        # por dentro: cor da barriga
    rig.poly(flat(inner, -0.95), (pal["belly"][0],) * 2, bias=0.05, group="hood", shade=False)
    for y, hw in ((-0.42, 1.05), (-0.85, 1.2), (-1.28, 1.1)):    # costelas do capuz
        rig.capsule((-hw * r * w, hy + y * r, -0.8), (hw * r * w, hy + y * r, -0.8), 0.34, (pal["belly"][1],) * 2,
                    bias=0.06, group="hood", shade=False)
    seen = rig.facing_cam((0, 0, -1)) > 0
    for k in range(3 if seen else 0):                           # losangos descendo pelas costas
        y, a = hy + r * (0.1 - 0.8 * k), 2.0 - 0.25 * k
        rig.poly([(-a, y, -1.5), (0, y + 1.75, -1.5), (a, y, -1.5), (0, y - 1.75, -1.5)], (pal["mark"][0],) * 2,
                 bias=0.75, group="hood", shade=False)


def snake_face(rig, pose):
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    rig.ellipsoid((0, hy - r * 0.5, r * 0.72), (r * 0.66, r * 0.3, r * 0.52), pal["skin"], head_off=0.03, group="snout")
    if rig.facing_cam((0, 0, 1)) > -0.2:
        rig.dots([(-r * 0.16, hy - r * 0.42, r * 1.2), (r * 0.16, hy - r * 0.42, r * 1.2)], pal["mark"][1], head_off=0.3)
    for side in (-1, 1):                                        # pálpebra escura: olhar de cobra
        if rig.facing_cam((side * 0.43, 0, 0.92)) > 0.05:
            e = (side * r * 0.43, hy + r * 0.04, r * 0.92)
            px = 1.0 / RES
            rig.dots([add(e, (-side * px, px, 0)), add(e, (0, px, 0)), add(e, (side * px, px, 0))], pal["mark"][1], head_off=0.2)


def bracelets(rig, pose):
    o, col = rig.o, rig.o["pal"]["metal"]
    for side, h in rig.hands.items():
        e = rig.elbows[side]
        rig.capsule(_lerp(h, e, 0.5), _lerp(h, e, 0.6), o["arm_r"] + 0.1, col, bias=0.3, group="arm%d" % side)


SIBILANTES = {
    "mangue": dict(skin=ramp((88, 125, 106), (61, 89, 87)), mark=ramp((49, 72, 71), (38, 51, 52)),
                   belly=ramp((212, 197, 142), (167, 150, 90)), cloth=ramp((114, 60, 91), (82, 49, 89))),
    "areia": dict(skin=ramp((187, 133, 91), (144, 102, 86)), mark=ramp((124, 64, 62), (97, 52, 49)),
                  belly=ramp((228, 205, 136), (191, 173, 124)), cloth=ramp((61, 89, 87), (49, 72, 71))),
    "coral": dict(skin=ramp((96, 71, 85), (70, 50, 62)), mark=ramp((198, 109, 82), (150, 84, 76)),
                  belly=ramp((235, 218, 153), (195, 174, 104)), cloth=ramp((94, 113, 75), (70, 95, 62))),
}


def sibilante(stage=1, element=None, look="mangue"):
    p = SIBILANTES[look]
    pal = {"skin": p["skin"], "mark": p["mark"], "belly": p["belly"], "chest": p["belly"], "shirt": p["cloth"], "sleeve": p["skin"],
           "pants": p["skin"], "boots": p["skin"], "belt": ramp((196, 164, 73), (145, 124, 68)),
           "metal": ramp((196, 164, 73), (145, 124, 68)), "eye": (226, 195, 101)}
    return Rig(pal=pal, sid="sibilantes", peca=1.0, lower=snake_body, extras=(cobra_hood, snake_face, vest, bracelets),
               head_r=4.5, head_y=15.6, torso_y=8.6, shoulder=(3.0, 10.6), eye_h=0.04, eye_shine=20, **MOLDE)


# Feranos: cabeça de bicho (focinho, orelha em pé), pata e cauda cheia.
def hock_legs(rig, pose):
    """Perna de bicho: joelho para a frente, jarrete para trás e pata comprida."""
    o, pal = rig.o, rig.o["pal"]
    bob = pose.get("bob", 0.0)
    for side in (-1, 1):
        stride, lift = pose.get("leg_r" if side > 0 else "leg_l", (0.0, 0.0))
        kb = pose.get("knee_r" if side > 0 else "knee_l", 0.0)
        x = side * o["hip_x"]
        hip, foot = (x, o["leg_top"] + bob * 0.5, -0.2), (x, 0.8 + lift, stride + 0.3)
        knee = (x, hip[1] * 0.62 + foot[1] * 0.38, hip[2] * 0.62 + foot[2] * 0.38 + 0.7 + kb)
        hock = (x, hip[1] * 0.25 + foot[1] * 0.75 + 0.2, foot[2] - 1.0)
        rig.capsule(hip, knee, o["leg_r"] * 1.12, pal["pants"], group="legs")
        rig.capsule(knee, hock, o["leg_r"] * 0.85, pal["pants"], group="legs")
        rig.capsule(hock, foot, o["leg_r"] * 0.7, pal["boots"], group="legs")
        rig.ellipsoid((x, 0.75 + lift, stride + 1.0), (1.3, 0.75, 1.5), pal["boots"], bias=0.05)


def beast_ears(rig, pose):
    o, pal = rig.o, rig.o["pal"]
    r, hy = o["head_r"], rig.head_c[1]
    then = pose.get("late", lambda s: pose)
    back = 0.035 * max(-10.0, min(26.0, then(0.05).get("lean", 0.0)))       # orelha deita na corrida
    for side in (-1, 1):
        g = "ear%d" % side
        if o["ear"] == "round":
            c = (side * r * 0.72, hy + r * 0.72, -0.3 - back * 0.4)
            rig.ellipsoid(c, (1.55, 1.55, 0.7), pal["skin"], head_off=0.2, group=g)
            if rig.facing_cam((0, 0, 1)) > 0.05:
                rig.ellipsoid(add(c, (0, -0.1, 0.5)), (0.75, 0.8, 0.3), pal["ear"], head_off=0.25, group=g, shade=False)
            continue
        base = (side * r * 0.58, hy + r * 0.5, -0.1)            # cone: tem a mesma largura de qualquer lado
        tip = (side * r * (0.86 + 0.1 * back), hy + r * (1.6 - 0.25 * back), -0.4 - r * 0.42 * back)
        for sh in rig.tube([base, _lerp(base, tip, 0.5), tip], [1.95, 1.35, 0.34], (pal["skin"][rig.facing_cam((0, 0, 1)) < 0],) * 2, group=g,
                           bands=[(99, 99, math.dist(base, tip) * 0.74, pal["tip"], False)]):
            rig.on_head(sh, base, 0.2)
        if rig.facing_cam((0, 0, 1)) > 0.05:
            rig.poly([_lerp(base, tip, 0.2) [:2] + (0.9,), add(_lerp(base, tip, 0.2), (side * 1.1, -0.1, 0.8)), add(_lerp(base, tip, 0.72), (0, 0, 0.6)),
                      add(_lerp(base, tip, 0.2), (-side * 0.7, 0.2, 0.8))], pal["ear"], head_off=0.25, group=g, shade=False)
    for k in range(5):                                          # crina: do alto da cabeça à nuca
        phi = math.radians(8 + 27 * k)
        rig.ellipsoid((0, hy + r * 0.9 * math.cos(phi), -r * 0.98 * math.sin(phi)), (r * (0.2 + 0.03 * k), r * 0.26, r * 0.26),
                      pal["tip"], head_off=0.05, group="mane")


def beast_head(rig, pose):
    pal, r, hy = rig.o["pal"], rig.o["head_r"], rig.head_c[1]
    for side in (-1, 1):                                        # tufos da bochecha
        rig.poly([(side * r * 0.9, hy - r * 0.02, 0.1), (side * r * 0.5, hy - r * 0.86, 0.6), (side * r * 1.2, hy - r * 0.72, -0.2)],
                 pal["skin"], head_off=0.02, group="cheek%d" % side)
    face_mask(rig, "cheek", -0.52, 0.32, 0.82)
    rig.ellipsoid((0, hy - r * 0.5, r * 0.74), (r * 0.5, r * 0.34, r * 0.62), pal["muzzle"], head_off=0.1, group="muzzle")
    if rig._face_visible():
        rig.capsule((-0.4, hy - r * 0.3, r * 1.3), (0.4, hy - r * 0.3, r * 1.3), 0.5, pal["nose"], head_off=0.3, group="nose", shade=False)


def chain(rig, pose, root, n, seg, yaw, pitch, lag=0.05, amp=26.0):
    """Pontos de uma cauda presa em root: yaw = para que lado sai, pitch = quanto
    sobe (graus) em cada trecho; cada elo repete o quadril e a inclinação com atraso."""
    then = pose.get("late", lambda s: pose)
    wind = pose.get("cloth", (0.05, 0, 0, 0))
    pts = [root]
    for k in range(n):
        old = then(lag * (k + 1))
        g = 0.4 + 0.6 * k / max(1, n - 1)
        a = math.radians(yaw(k) + amp * g * hip_sway(old) + wind[1] * 6 * g)
        b = math.radians(pitch(k) + 1.1 * old.get("lean", 0.0) + 30 * wind[0] - 5 * (old.get("bob", 0.0) - pose.get("bob", 0.0)))
        d = (math.sin(a) * math.cos(b), math.sin(b), -math.cos(a) * math.cos(b))
        pts.append(add(pts[-1], mul(d, seg)))
    return pts


def beast_tail(rig, pose):
    o, pal = rig.o, rig.o["pal"]
    tz, bob = o["torso"][2], pose.get("bob", 0.0)
    root = (0, 5.0 + bob, -tz * 0.75)
    if o["ear"] == "round":
        rig.ellipsoid((0, 5.6 + bob, -tz * 1.05), (1.3, 1.2, 1.1), pal["skin"], group="tail")
        return
    wag = 9 * math.cos(pose.get("breath", 0.0))
    pts = chain(rig, pose, root, 7, 1.25, lambda k: -28 - 9 * k + wag * k / 6, lambda k: -52 + 18 * k)
    rad = [0.8, 1.25, 1.7, 1.95, 1.95, 1.65, 1.15, 0.5]
    rig.tube(pts, rad, pal["skin"], bias=-0.3, group="tail", bands=[(99, 99, 6.6, pal["tip"], False)])


CLAW = (None, (148, 156, 168), (238, 242, 246))      # risco da garra (borda, núcleo), na cor do aço do pack

# Vultari: bico, crista, asa presa no braço, leque de cauda e perna fina de ave.
def bird_legs(rig, pose):
    o, pal = rig.o, rig.o["pal"]
    bob = pose.get("bob", 0.0)
    for side in (-1, 1):
        stride, lift = pose.get("leg_r" if side > 0 else "leg_l", (0.0, 0.0))
        kb = pose.get("knee_r" if side > 0 else "knee_l", 0.0)
        x = side * o["hip_x"]
        hip, foot = (x, o["leg_top"] + bob * 0.5, 0.0), (x, 0.5 + lift, stride + 0.2)
        knee = (x, hip[1] * 0.6 + foot[1] * 0.4, hip[2] * 0.6 + foot[2] * 0.4 + 0.5 + kb)
        hock = (x, hip[1] * 0.35 + foot[1] * 0.65, foot[2] - 0.7)
        rig.capsule(hip, knee, o["leg_r"] * 1.1, pal["pants"], group="legs")
        rig.capsule(knee, hock, 0.62, pal["leg"], group="legs", bias=-0.02)
        rig.capsule(hock, foot, 0.55, pal["leg"], group="legs")
        for dx in (-0.75, 0.0, 0.75):                           # três dedos para a frente
            rig.capsule(foot, (x + dx, 0.4 + lift, stride + 1.7 - abs(dx) * 0.4), 0.42, pal["leg"], group="legs")


def feather(rig, a, b, w, col, pal, bias, group, dark=0.68, bar=0.0):
    """Pena chapada: haste na cor col, barra clara (bar do comprimento) e ponta escura."""
    L = math.dist(a, b)
    bands = [(99, 99, L * (dark - bar), pal["bar"], False)] if bar else []
    rig.tube([a, _lerp(a, b, 0.6), b], [w * 0.8, w, w * 0.42], (col, col), bias=bias, group=group,
             bands=bands + [(99, 99, L * dark, pal["tip"], False)])


def wing_arms(rig, pose):
    """Penas presas ao braço: pendem quando ele desce, abrem quando ele levanta. A
    ponta de cada pena fica onde o braço estava um instante antes."""
    o, pal = rig.o, rig.o["pal"]
    then = pose.get("late", lambda s: pose)
    lift = pose.get("cloth", (0.05, 0, 0, 0))[0]
    w = pal["wing"]
    for side in (-1, 1):
        sh = (side * o["shoulder"][0], o["shoulder"][1] + pose.get("bob", 0.0), 0.0)
        h = rig.hands[side]
        arm = _norm(add(h, mul(sh, -1)))
        out = abs(arm[0])                                       # braço aberto: as penas viram leque
        for j in range(4):
            u = j / 3
            root = _lerp(sh, h, 0.12 + 0.8 * u)
            old = rig.hand_of(then(0.03 + 0.05 * u), side)
            d = _norm(add(mul(arm, 0.45 + 0.7 * out * u), (side * (0.05 + 0.3 * u), -1.0, -0.7 + 0.3 * u), (0, 0.5 * lift, -1.0 * lift)))
            tip = add(root, mul(d, 4.0 + 2.2 * u), mul(add(old, mul(rig.hand_of(pose, side), -1)), 0.8 * (0.4 + 0.6 * u)))
            feather(rig, root, tip, 1.3, w[j % 2], pal, -0.5 - 0.02 * j, "wing%d" % side, bar=0.16)


def bird_tail(rig, pose):
    o, pal = rig.o, rig.o["pal"]
    root = (0, 5.6 + pose.get("bob", 0.0), -o["torso"][2] * 0.9)
    w = pal["wing"]
    for k in (-2, 2, -1, 1, 0):
        pts = chain(rig, pose, root, 3, 2.0 - 0.12 * abs(k), lambda j: 21 * k, lambda j: -60 + 9 * j, amp=16)
        rig.tube(pts, [0.7, 0.95, 1.05, 0.6], (w[k % 2],) * 2, bias=0.3 - 0.02 * abs(k), group="btail",
                 bands=[(99, 99, 4.0, pal["tip"], False)])


def scarf(rig, pose):
    """Cachecol: rolo no pescoço e uma ponta solta nas costas, atrasada do corpo."""
    o, col = rig.o, rig.o["pal"]["scarf"]
    y, (tx, _, tz) = o["shoulder"][1] + 0.7 + pose.get("bob", 0.0), o["torso"]
    for k in range(12):
        th = math.tau * k / 12
        sx, cz = math.sin(th), math.cos(th)
        nw = rig.F.world((sx, 0.0, cz))
        c = col[1] if nw[0] > 0.45 else col[0]
        rig.ellipsoid((sx * tx * 0.66, y - 0.35 * cz, cz * tz * 0.8), (1.15, 0.85, 1.05), (c, c), bias=4.5 if (cz < -0.2 and nw[2] > 0) else 0.3,
                      group="scarf", shade=False)
    pts = chain(rig, pose, (1.3, y - 0.3, -tz * 1.05), 4, 1.15, lambda k: 14, lambda k: -72 + 6 * k, amp=20)
    rig.tube(pts, [0.8, 0.85, 0.9, 0.95, 0.9], col, bias=4.4 if rig.facing_cam((0, 0, -1)) > 0 else -0.2, group="scarf")


def bird_head(rig, pose):
    o, pal = rig.o, rig.o["pal"]
    r, hy = o["head_r"], rig.head_c[1]
    if rig._face_visible():
        f = rig.ellipsoid((0, hy - r * 0.3, r * 0.4), (r * 0.78, r * 0.5, r * 0.62), pal["face"], group="face")
        f.depth = rig.head_depth + 0.03                         # entre a pele e o olho
        f.ldir = (0.08, 0.55)
    top, tip = (0, hy - r * 0.2, r * 0.84), (0, hy - r * 0.62, r * 1.38)
    rig.capsule(top, _lerp(top, tip, 0.5), r * 0.2, pal["beak"], head_off=0.3, group="beak")
    rig.capsule(_lerp(top, tip, 0.5), tip, r * 0.12, (pal["beak"][1],) * 2, head_off=0.31, group="beak")
    for side in (-1, 1):                                        # risco escuro no olho, como no gavião
        if rig.facing_cam((side * 0.43, 0, 0.92)) > 0.05:
            e, px = (side * r * 0.43, hy - r * 0.02, r * 0.92), 1.0 / RES
            rig.dots([add(e, (0, px, 0)), add(e, (side * px, px, 0)), add(e, (side * px, 0, 0)), add(e, (side * 2 * px, 0, 0))],
                     pal["tip"][0], head_off=0.2)


def crista_leque(rig, pose):
    o, pal, r, hy = rig.o, rig.o["pal"], rig.o["head_r"], rig.head_c[1]
    then = pose.get("late", lambda s: pose)
    back = 0.03 * then(0.06).get("lean", 0.0) + 0.5 * pose.get("cloth", (0.05, 0, 0, 0))[0]
    for k, (dx, L) in enumerate(((-0.62, 3.8), (0.62, 3.8), (-0.3, 5.0), (0.3, 5.0), (0.0, 6.2))):      # crista: cinco penas em leque
        a = (dx * r, hy + r * 0.6, -r * 0.2)
        d = _norm((dx * 1.1, 1.0 - 0.8 * back, -0.62 - back))
        feather(rig, a, add(a, mul(d, L * o["peca"])), 1.35, pal["wing"][k % 2], pal, 0.6 + 0.05 * k, "crest%d" % k, dark=0.7, bar=0.2)


VULTARI = {
    "gaviao": dict(bar=ramp((178, 157, 118), (178, 157, 118)), skin=ramp((131, 96, 66), (100, 78, 67)), wing=ramp((131, 96, 66), (100, 78, 67)), tip=ramp((71, 47, 40), (55, 37, 33)),
                   face=ramp((228, 205, 136), (190, 176, 118)), beak=ramp((226, 145, 85), (166, 133, 68)), cloth=ramp((62, 82, 106), (50, 57, 74)), scarf=ramp((150, 84, 76), (124, 64, 62))),
    "coruja": dict(bar=ramp((148, 156, 168), (148, 156, 168)), skin=ramp((214, 217, 221), (171, 177, 184)), wing=ramp((214, 217, 221), (171, 177, 184)), tip=ramp((110, 120, 134), (92, 98, 110)),
                   face=ramp((253, 240, 220), (214, 217, 221)), beak=ramp((196, 164, 73), (145, 124, 68)), cloth=ramp((62, 82, 106), (50, 57, 74)), scarf=ramp((124, 64, 62), (97, 52, 49))),
    "corvo": dict(bar=ramp((80, 142, 135), (80, 142, 135)), skin=ramp((68, 58, 81), (47, 44, 63)), wing=ramp((68, 58, 81), (47, 44, 63)), tip=ramp((61, 90, 82), (44, 69, 61)),
                  face=ramp((120, 108, 118), (96, 86, 94)), beak=ramp((196, 164, 73), (145, 124, 68)), cloth=ramp((96, 71, 85), (70, 50, 62)), scarf=ramp((196, 164, 73), (145, 124, 68))),
}


def vultari(stage=1, element=None, look="gaviao"):
    p = VULTARI[look]
    pal = {"skin": p["skin"], "wing": p["wing"], "tip": p["tip"], "bar": p["bar"], "face": p["face"], "beak": p["beak"], "leg": p["beak"], "chest": p["face"], "scarf": p["scarf"],
           "shirt": p["cloth"], "sleeve": p["skin"], "pants": p["skin"], "boots": p["beak"], "belt": ramp((110, 86, 52), (77, 52, 46)), "eye": (34, 30, 44)}
    return Rig(pal=pal, sid="vultari", peca=1.0, lower=bird_legs, extras=(wing_arms, bird_tail, bird_head, crista_leque, scarf), head_r=4.5, eye_h=-0.02, **MOLDE)


# ─── Espécies jogáveis dos pontos de nascimento ──────────────────────────────
# Mesmo esqueleto do dude (cabeça, ombro, braço, quadril): o traço de cada povo é
# só peça a mais em volta dele, e por isso cabelo, elmo, armadura e ferramenta do
# dude servem. Cor em POVOS, uma linha por paleta; a primeira é a folha do povo.

def swing(rig, pose, s=0.06, k=1.0):
    """Desvio (local) da ponta de uma peça presa na cabeça: onde o corpo ia há s segundos."""
    old = pose.get("late", lambda _: pose)(s)
    lean = max(-10.0, min(26.0, old.get("lean", 0.0)))
    return (k * 0.9 * hip_sway(old), -k * (0.03 * lean + 0.5 * (pose.get("bob", 0.0) - old.get("bob", 0.0))), -k * 0.07 * lean)


def curve(rig, a, b, tip, radii, col, **kw):
    """Peça curva presa na cabeça: raiz a, meio b, ponta tip; a profundidade segue a cabeça."""
    pts = [_lerp(_lerp(a, b, t / 4), _lerp(b, tip, t / 4), t / 4) for t in range(5)]
    rad = [radii[0] + (radii[1] - radii[0]) * t / 2 if t < 3 else radii[1] + (radii[2] - radii[1]) * (t - 2) / 2 for t in range(5)]
    off = kw.pop("head_off", 0.2)
    shapes = rig.tube(pts, rad, col, **kw)
    for sh, p in zip(shapes, pts):
        rig.on_head(sh, p, off)


def hairline(rig, dome, y, rx, ry):
    """Cabeleira logo por cima da pele, com o rosto recortado nela."""
    r = rig.o["head_r"]
    dome.depth = rig.head_depth + 0.02
    if rig._face_visible():
        dome.minus = (rig.P((0, rig.head_c[1] + r * y, r * 0.62)), r * rx, r * ry)


def face_mask(rig, key, y=-0.56, ry=0.32, rx=0.8):
    """Parte de baixo do rosto noutra cor (barriga clara, focinho)."""
    if rig._face_visible():
        r, c = rig.o["head_r"], rig.o["pal"][key]
        m = rig.ellipsoid((0, rig.head_c[1] + r * y, r * 0.42), (r * rx, r * ry, r * 0.55), (c[0], c[0]), group="mask")
        m.depth = rig.head_depth + 0.03                         # entre a pele e o olho


def marks(where, key, size=0.62):
    """Pintas chapadas na pele: where = (parte, x, y, z) em raios da cabeça ou do tronco."""
    def fn(rig, pose):
        o, col = rig.o, rig.o["pal"][key]
        bob = pose.get("bob", 0.0)
        for part, x, y, z in where:
            if rig.facing_cam(_norm((x, y * 0.5, z))) < 0.35:
                continue
            if part == "head":
                c = (x * o["head_r"], rig.head_c[1] + y * o["head_r"], z * o["head_r"])
                rig.ellipsoid(c, (size,) * 3, (col[0], col[0]), head_off=0.15, group="mark", shade=False)
            else:
                t = o["torso"]
                rig.ellipsoid((x * t[0], o["torso_y"] + bob + y * t[1], z * t[2]), (size,) * 3, (col[0], col[0]), bias=0.6, group="mark", shade=False)
    return fn


# Ribeirino: salamandra. Três brânquias em pluma de cada lado e cauda chata de nadar.
def newt_gills(rig, pose):
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    for side in (-1, 1):
        for k, (y, ang, L) in enumerate(((0.42, 52, 4.0), (0.08, 16, 4.6), (-0.26, -20, 3.8))):
            L *= rig.o["peca"]
            a = (side * r * 0.84, hy + r * y, -r * 0.25)
            t = math.radians(ang)
            tip = add(a, (side * L * math.cos(t), L * math.sin(t), -1.3), swing(rig, pose, 0.05 + 0.02 * k, 1.2))
            curve(rig, a, add(_lerp(a, tip, 0.55), (0, -0.7, 0)), tip, (0.7, 1.05, 0.45), pal["gill"], group="gill%d%d" % (side, k), head_off=-0.12)


def newt_tail(rig, pose):
    o, pal = rig.o, rig.o["pal"]
    root = (0, 5.2 + pose.get("bob", 0.0), -o["torso"][2] * 0.7)
    pts = chain(rig, pose, root, 7, 1.35, lambda k: -14 - 13 * k, lambda k: -44 + 12 * k)
    tail = rig.tube(pts, [1.4, 1.45, 1.4, 1.25, 1.05, 0.8, 0.6, 0.35], pal["skin"], bias=-0.3, group="tail")
    fin = rig.tube([add(p, (0, 1.0, 0)) for p in pts], [0.6, 1.3, 1.7, 1.8, 1.7, 1.4, 0.9, 0.4], (pal["gill"][1],) * 2, group="fin")
    for sh in fin:                                              # a nadadeira inteira atrás da cauda inteira
        sh.depth = min(t.depth for t in tail) - 0.01


# Salino: gente de recife. Vela na cabeça, orelha de nadadeira e cauda de tubarão.
def sail_fin(rig, pose):
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    sw = swing(rig, pose, 0.05, 1.0)
    rim = [(0, hy + r * 0.72, r * 0.62), (0, hy + r * 1.34, r * 0.12), (0, hy + r * 1.62, -r * 0.62), (0, hy + r * 1.08, -r * 0.92),
           (0, hy + r * 0.92, -r * 1.42), (0, hy + r * 0.1, -r * 1.02), (0, hy, -r * 0.4)]
    rim = [(p[0], hy + r * 0.7 + (p[1] - hy - r * 0.7) * (rig.o["peca"] if p[1] > hy + r * 0.7 else 1.0), p[2]) for p in rim]
    rim = [add(p, mul(sw, max(0.0, (p[1] - hy) / r - 0.6))) for p in rim]
    top = rim[2]
    rig.poly([(-r * 0.34, hy + r * 0.8, 0), add(top, (-0.7, -1.0, 0)), top, add(top, (0.7, -1.0, 0)), (r * 0.34, hy + r * 0.8, 0)],
             (pal["fin"][0],) * 2, head_off=0.11, group="sail", shade=False)       # base larga: a vela existe também de frente
    rig.poly(rim, (pal["fin"][0],) * 2, head_off=0.12, group="sail", shade=False)
    for a in (rim[1], top, rim[4]):                             # raios
        rig.capsule((0, hy + r * 0.6, -r * 0.35), a, 0.36, (pal["fin"][1],) * 2, head_off=0.13, group="sail")


def fin_ears(rig, pose):
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    sw = swing(rig, pose, 0.06, 0.8)
    for side in (-1, 1):
        root = [(side * r * 0.86, hy + r * 0.3, 0), (side * r * 0.82, hy - r * 0.45, 0)]
        tips = [add((side * r * x, hy + r * y, -r * z), sw) for x, y, z in ((1.62, 0.72, 0.35), (1.7, 0.08, 0.4), (1.42, -0.5, 0.35))]
        dip = [add(_lerp(_lerp(p, q, 0.5), root[1], 0.22), (0, 0.2, 0)) for p, q in zip(tips, tips[1:])]
        rig.poly([root[0], tips[0], dip[0], tips[1], dip[1], tips[2], root[1]], (pal["fin"][0],) * 2, head_off=-0.1, group="fin%d" % side, shade=False)
        for t in tips:                                          # raios da nadadeira
            rig.capsule(_lerp(root[0], root[1], 0.5), t, 0.34, (pal["fin"][1],) * 2, head_off=-0.05, group="fin%d" % side)


def shark_tail(rig, pose):
    o, pal = rig.o, rig.o["pal"]
    root = (0, 5.4 + pose.get("bob", 0.0), -o["torso"][2] * 0.7)
    v = pose.get("varre", 0.0)       # especial: a cauda estica rente ao chão
    pts = chain(rig, pose, root, 5, 1.35 + 0.6 * v, lambda k: -16 - 12 * k, lambda k: (-44 + 12 * k) * (1 - v) - 22 * v)
    rig.tube(pts, [1.6, 1.45, 1.2, 0.95, 0.75, 0.6], pal["skin"], bias=-0.3, group="tail")
    d = _norm(add(pts[-1], mul(pts[-2], -1)))
    up = _norm(add((0, 1, 0), mul(d, 0.6)))
    p = pts[-1]
    rig.poly([add(p, mul(d, -1.4)), add(p, mul(up, 3.6), mul(d, 1.2)), add(p, mul(up, 1.4), mul(d, 1.5)), add(p, mul(d, 1.0)), add(p, (0, -1.8, 0), mul(d, 1.8)), add(p, (0, -0.6, 0), mul(d, -0.4))],
             (pal["fin"][0],) * 2, bias=-0.25, group="tail", shade=False)


# Cauri: besouro do deserto. Casco nas costas, placa no ombro, elmo natural com chifre.
def beetle_shell(rig, pose):
    o, pal = rig.o, rig.o["pal"]
    y, tz = 7.6 + pose.get("bob", 0.0), o["torso"][2]
    back = rig.facing_cam((0, 0, -1))
    c, ax = (0, y, -tz * 1.05), (4.9, 5.2, 3.3)
    shell = rig.ellipsoid(c, ax, pal["shell"], bias=4.4 if back > 0 else -1.2, group="shell")       # de costas cobre braço e quadril
    rim = rig.ellipsoid(add(c, (0, -0.25, -0.1)), (ax[0] + 0.55, ax[1] + 0.45, ax[2] + 0.2), pal["rim"], group="shell")
    rim.depth = shell.depth - 0.01                              # friso por baixo, em qualquer inclinação
    if back > 0.05:
        def on(u, v):                                           # ponto do casco: u = lado, v = altura
            return (c[0] + ax[0] * u, c[1] + ax[1] * v, c[2] - ax[2] * math.sqrt(max(0.0, 1 - u * u - v * v)))
        first = len(rig.out)
        seam = [on(0, 0.95 - 0.27 * k) for k in range(8)]       # risca do meio: as duas asas do besouro
        for p, q in zip(seam, seam[1:]):
            rig.capsule(p, q, 0.42, (pal["shell"][1],) * 2, group="shell")
        for u, v in ((0.42, 0.42), (-0.42, 0.42), (0.5, -0.12), (-0.5, -0.12)):
            rig.ellipsoid(on(u, v), (0.85, 0.85, 0.6), (pal["rim"][0],) * 2, group="shell", shade=False)
        for sh in rig.out[first:]:
            sh.depth = shell.depth + 0.01


def shell_plates(rig, pose):
    """Ombreira e braçadeira da mesma carapaça."""
    o, pal = rig.o, rig.o["pal"]
    for side in (-1, 1):
        s = add(rig.shoulder(pose, side), (side * 0.55, 0.1, 0))
        rig.ellipsoid(add(s, (0, -0.55, 0)), (1.75, 1.35, 1.75), (pal["rim"][0],) * 2, bias=2.4, group="pauldron%d" % side, shade=False)
        rig.ellipsoid(s, (1.75, 1.4, 1.75), pal["shell"], bias=2.5, group="pauldron%d" % side)
        h, e = rig.hands[side], rig.elbows[side]
        rig.capsule(_lerp(h, e, 0.45), _lerp(h, e, 0.85), o["arm_r"] + 0.15, pal["shell"], bias=0.9, group="arm%d" % side)


def shell_dome(rig, pose):
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    dome = rig.ellipsoid((0, hy + r * 0.24, -r * 0.14), (r * 1.08, r * 0.96, r * 1.06), pal["shell"], head_off=0.02, group="dome")
    if rig._face_visible():
        dome.minus = (rig.P((0, hy - r * 0.5, r * 0.62)), r * 0.86, r * 0.72)


def tres_chifres(rig, pose):
    r, hy, pal, k = rig.o["head_r"], rig.head_c[1], rig.o["pal"], rig.o["peca"]

    def horn(a, b, tip, radii, group, off):
        curve(rig, a, _lerp(a, b, k), _lerp(a, tip, k), radii, pal["horn"], group=group, head_off=off)
    horn((0, hy + r * 0.66, r * 0.72), (0, hy + r * 1.35, r * 1.15), (0, hy + r * 1.95, r * 0.72), (1.25, 0.95, 0.4), "horn", 0.3)     # sobe da testa e curva para a frente
    for side in (-1, 1):                                        # dois chifres menores na borda
        horn((side * r * 0.78, hy + r * 0.6, 0), (side * r * 1.22, hy + r * 0.95, 0.2), (side * r * 1.12, hy + r * 1.35, 0.4), (0.8, 0.6, 0.32), "hornl%d" % side, 0.2)


# Verdanos: gente do bosque. Galhada com folha, juba de folhas e manto de folhas.
def leaf(rig, a, b, w, col, **kw):
    """Folha chapada de a (cabo) até b (ponta), virada para a câmera."""
    (ax, ay), (bx, by) = rig.P(a), rig.P(b)
    n = math.hypot(bx - ax, by - ay) or 1.0
    ux, uy = (bx - ax) / n, (by - ay) / n
    first = rig.capsule(a, b, 0.4, col, **kw)                   # só dá a profundidade
    rig.out.pop()
    pts = [(ax, ay)] + [(ax + ux * n * t + s * -uy * w * k, ay + uy * n * t + s * ux * w * k)
                        for s, seq in ((1, ((0.28, 0.85), (0.55, 1.0), (0.82, 0.55))), (0, ((1.0, 0),)), (-1, ((0.82, 0.55), (0.55, 1.0), (0.28, 0.85))))
                        for t, k in seq]
    rig.out.append(Poly(pts, (col[0], col[0]), first.depth, group=kw.get("group"), shade=False))


def antlers(rig, pose):
    r, hy, pal, size = rig.o["head_r"], rig.head_c[1], rig.o["pal"], rig.o["peca"]
    for side in (-1, 1):
        def at(x, y, z):                                        # ponto da galhada, medido da raiz dela
            return (side * r * (0.42 + (x - 0.42) * size), hy + r * (0.8 + (y - 0.8) * size), z)
        g = "antler%d" % side
        curve(rig, at(0.42, 0.8, 0.2), at(1.05, 1.35, -0.4), at(0.98, 2.15, 0.2), (0.8, 0.72, 0.4), pal["horn"], group=g, head_off=0.25)
        curve(rig, at(0.82, 1.38, -0.2), at(1.35, 1.4, -0.2), at(1.5, 1.8, 0.2), (0.62, 0.55, 0.36), pal["horn"], group=g, head_off=0.24)
        curve(rig, at(0.7, 1.2, 0.0), at(0.5, 1.45, 0.6), at(0.45, 1.8, 0.9), (0.55, 0.5, 0.34), pal["horn"], group=g, head_off=0.26)
        t = at(1.5, 1.75, 0.2)
        leaf(rig, t, add(t, (side * 1.0, -3.6, 0), swing(rig, pose, 0.06, 0.7)), 1.0, pal["leaf"], group=g + "l", head_off=0.3)


LEAF_MANE = [(az, -0.1) for az in (180, -138, 138, -96, 96)] + [(az, 0.38) for az in (-160, 160, -115, 115)] + [(-46, 0.92), (50, 0.86), (6, 0.98)]


def leaf_mane(rig, pose):
    """Cabelo de folhas: a camada de baixo cai na nuca e atrás da orelha, a de cima cobre o alto."""
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    cap = rig.ellipsoid((0, hy + r * 0.3, -r * 0.16), (r * 1.04, r * 0.88, r * 1.02), pal["leaf"], head_off=0.02, group="mane")
    if rig._face_visible():
        cap.minus = (rig.P((0, hy - r * 0.42, r * 0.62)), r * 0.86, r * 0.76)
    for k, (az, y) in enumerate(LEAF_MANE):
        t = math.radians(az)
        d = (math.sin(t), 0.0, math.cos(t))
        a = (d[0] * r * 0.85, hy + r * (y + 0.45), d[2] * r * 0.85)
        long = 0.75 if y < 0.8 else 0.5                         # franja mais curta: acaba acima do olho
        b = add((d[0] * r * 2 * long, hy + r * (y - long), d[2] * r * 1.8 * long), swing(rig, pose, 0.05, 0.8))
        leaf(rig, a, b, 2.0 * long / 0.75, pal["leaf2" if y < 0 else "leaf"], group="mane%d" % k,
             head_off=(0.06 if y < 0 else 0.1) if rig.facing_cam(d) > 0.05 else -0.5)
    for side in (-1, 1):                                        # orelha: uma folha deitada
        a = (side * r * 0.82, hy + r * 0.02, r * 0.1)
        leaf(rig, a, add(a, (side * r * 0.95, -r * 0.32, 0), swing(rig, pose, 0.05, 0.8)), 1.3, pal["leaf2"], group="lear%d" % side, head_off=0.12)


def leaf_mantle(rig, pose):
    """Colar de folhas largas sobre o peito e os ombros."""
    o, pal = rig.o, rig.o["pal"]
    y, (tx, _, tz) = o["shoulder"][1] + 0.5 + pose.get("bob", 0.0), o["torso"]
    lift = pose.get("cloth", (0.05, 0, 0, 0))[0]
    for k in range(8):
        t = math.tau * k / 8
        s, c = math.sin(t), math.cos(t)
        a = (s * tx * 0.55, y, c * tz * 0.6)
        b = (s * tx * 1.32, y - 3.1 + 1.2 * lift * (1 - c) / 2, c * tz * 1.45 - lift * (1 - c))
        seen = rig.facing_cam((s, 0, c))
        leaf(rig, a, b, 2.0, pal["leaf2" if k % 2 else "mantle"], group="mantle%d" % k, bias=(2.6 if k % 2 else 2.7) if seen > 0 else -1.0)


# Âmbaro: a seiva dele escorre e endurece. Cabeleira de resina, casca na pele e veio dourado.
RESIN_DROPS = ((-28, 0.46), (-88, -0.95), (90, -0.4), (-128, -0.45), (126, -1.2), (-166, -1.35), (166, -0.6))
RESIN_FRINGE = ((-0.66, 0.3), (-0.1, 0.42), (0.46, 0.26))      # mechas da testa: (lado, até onde descem)


def resin_hair(rig, pose, gotas=RESIN_DROPS, franja=RESIN_FRINGE, broto=True):
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    res = pal["resin"]
    dome = rig.ellipsoid((0, hy + r * 0.34, -r * 0.16), (r * 1.12, r * 1.02, r * 1.1), res, head_off=0.02, group="resin")
    hairline(rig, dome, -0.62, 0.8, 0.84)
    for az, y in gotas:                                   # gotas de comprimento diferente em volta da cabeça
        t = math.radians(az)
        d = (math.sin(t), 0.0, math.cos(t))
        a, b = (d[0] * r * 0.95, hy + r * 0.7, d[2] * r * 0.95), (d[0] * r * 1.02, hy + r * y, d[2] * r * 1.02)
        off = 0.08 if rig.facing_cam(d) > -0.05 else -0.45
        rig.capsule(a, b, 0.75, (res[0], res[0]), head_off=off, group="resin")
        rig.ellipsoid(b, (1.45, 1.6, 1.45), (res[0], res[1]), head_off=off + 0.01, group="resin")
    for x, y, z, w in ((-0.55, 0.92, 0.4, 0.75), (-0.2, 1.14, 0.35, 0.55), (0.5, 0.7, -0.85, 0.75), (0.2, 0.98, -0.85, 0.55)):
        if rig.facing_cam((0, 0, z)) > 0:                       # brilho: dentro da resina a luz passa
            rig.ellipsoid((x * r, hy + y * r, z * r), (w, w, w), (pal["shine"][0],) * 2, head_off=0.3, group="resin", shade=False)
    if rig.facing_cam((0, 0, -1)) > 0.05:                       # miolo claro com um inseto preso
        rig.ellipsoid((0.3, hy + r * 0.12, -r), (r * 0.6, r * 0.5, 0.5), (pal["mark"][0],) * 2, head_off=0.25, group="resin", shade=False)
        px = 1.0 / RES
        rig.dots([(0.3 + x * px, hy + r * 0.12 + y * px, -r) for x, y in ((-1, -1), (0, -1), (0, 0), (1, 0), (1, 1))], pal["bark"][1], head_off=0.35)
    if rig._face_visible():                                     # franja: a resina sai do topo e para em gota acima do olho
        for x, y in franja:
            a, b = (x * r * 0.5, hy + r * 1.02, r * 0.3), (x * r * 1.05, hy + r * y, r * 0.86)
            curve(rig, a, add(_lerp(a, b, 0.5), (0, 0.5, 0.9)), b, (1.5, 1.25, 0.8), (res[0], res[0]), group="resin", head_off=0.2)
            rig.ellipsoid(b, (1.15, 1.2, 1.0), res, head_off=0.22, group="resin")
    if not broto:
        return
    rig.ellipsoid((0, hy + r * 1.12, -r * 0.1), (r * 0.62, r * 0.42, r * 0.6), res, head_off=0.14, group="resin")       # olho d'água da resina
    top, sw = (0, hy + r * 1.38, -r * 0.1), swing(rig, pose, 0.07, 1.4)
    tip = add(top, (0, 2.3 * rig.o["peca"], 0), mul(sw, 0.5))
    rig.capsule(top, tip, 0.42, (pal["leaf"][1],) * 2, head_off=0.33, group="sprout")
    for side, L in ((-1, 3.0), (1, 3.7)):                       # broto: talo e duas folhas
        leaf(rig, tip, add(tip, (side * L * rig.o["peca"], 1.1, 0), sw), 1.25, pal["leaf" if side < 0 else "leaf2"], group="sprout%d" % side, head_off=0.36)


def bark_shoulders(rig, pose):
    """Nó de madeira no ombro, com uma gota de resina."""
    pal = rig.o["pal"]
    for side in (-1, 1):
        c = add(rig.shoulder(pose, side), (side * 0.7, 0.1, 0))
        rig.ellipsoid(c, (1.6, 1.4, 1.6), pal["bark"], bias=2.4, group="knot%d" % side)
        rig.ellipsoid(add(c, (side * 0.4, -1.1, 0.4)), (0.85, 1.1, 0.85), pal["resin"], bias=2.6, group="knot%d" % side)


def apron(rig, pose):
    """Avental de boticário."""
    o, pal = rig.o, rig.o["pal"]
    ty, (tx, tyr, tz) = o["torso_y"] + pose.get("bob", 0.0), o["torso"]
    if rig.facing_cam((0, 0, 1)) > 0:
        c = pal["apron"]
        rig.poly([(-tx * 0.5, ty + tyr * 0.55, tz * 0.9), (tx * 0.5, ty + tyr * 0.55, tz * 0.9), (tx * 0.62, ty - tyr * 0.5, tz * 1.1), (tx * 0.6, ty - tyr * 1.35, tz * 1.2),
                  (-tx * 0.6, ty - tyr * 1.35, tz * 1.2), (-tx * 0.62, ty - tyr * 0.5, tz * 1.1)], (c[0], c[0]), bias=0.7, group="apron", shade=False)
        rig.capsule((-tx * 0.6, ty - tyr * 0.55, tz * 1.15), (tx * 0.6, ty - tyr * 0.55, tz * 1.15), 0.42, (c[1], c[1]), bias=0.8, group="apron")


# Cinzento: morcego. Orelha enorme aberta para o lado, olho pálido e capa em pontas.
def bat_ears(rig, pose):
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    sw = swing(rig, pose, 0.05, 0.9)
    for side in (-1, 1):
        def ear(k, z):
            pts = ((0.42, 0.72), (0.72, 1.5), (1.62, 1.86), (1.5, 1.05), (1.18, 0.42), (0.92, -0.05))
            m, k = (0.9, 0.62), k * rig.o["peca"]
            return [add((side * r * (m[0] + (x - m[0]) * k), hy + r * (m[1] + (y - m[1]) * k), z), mul(sw, max(0.0, y - 0.6))) for x, y in pts]
        front = rig.facing_cam((0, 0, 1)) > 0
        rig.poly(ear(1.0, -0.4), pal["skin"] if front else (pal["skin"][1],) * 2, head_off=-0.1, group="bear%d" % side, shade=False)
        if front:
            rig.poly(ear(0.62, 0.1), (pal["ear"][0],) * 2, head_off=-0.05, group="bear%d" % side, shade=False)


def night_mask(rig, pose):
    """Mancha escura em volta dos olhos: neles a luz fica."""
    face_mask(rig, "mask", -0.16, 0.24, 0.84)


def torn_cape(rig, pose):
    """Capa curta com a barra em pontas, como asa fechada."""
    o, col = rig.o, rig.o["pal"]["cape"]
    top = o["shoulder"][1] + 0.7 + pose.get("bob", 0.0)
    tx, _, tz = o["torso"]
    lift, sway, flap, ph = pose.get("cloth", (0.05, 0.0, 0.1, 0.0))
    back = rig.facing_cam((0, 0, -1)) > 0
    n = 12
    def at(j, long):
        u = j / n
        t = math.radians(70 + 220 * u)
        s, c = math.sin(t), math.cos(t)
        k = (1 - c) / 2
        y = 1.7 if long else 4.4
        w = flap * math.sin(ph + 5 * u)
        return ((s * tx * 0.85, top, c * tz * 0.95),
                (s * tx * 1.75 + sway * 0.8 * k + 0.4 * w, y + 3.4 * lift * k, c * tz * 1.55 - 5.0 * lift * k - 0.9 + 0.4 * w))
    for j in range(n):
        (a, b), (c, d) = at(j, j % 2 == 0), at(j + 1, j % 2 == 1)
        rig.poly([a, c, d, b], (col[j // 2 % 2],) * 2, bias=4.3 if back else -1.6, group="cape", shade=False)
    for k in range(12):                                         # gola alta
        t = math.tau * k / 12
        s, c = math.sin(t), math.cos(t)
        rig.ellipsoid((s * tx * 0.72, top + 0.1, c * tz * 0.85), (1.05, 0.9, 1.0), (col[1],) * 2, bias=4.5 if (c < -0.2 and rig.F.world((s, 0, c))[2] > 0) else 0.6, group="collar", shade=False)


# Glaciani: gelo que cresce no corpo. Coroa de cristais, ombro de cristal e gola de pele.
def shard(rig, a, b, w, pal, **kw):
    """Cristal: losango comprido com a face esquerda clara e a direita na sombra."""
    (ax, ay), (bx, by) = rig.P(a), rig.P(b)
    ref = rig.capsule(a, b, 0.4, pal["ice"], **kw)
    rig.out.pop()
    n = math.hypot(bx - ax, by - ay) or 1.0
    nx, ny = -(by - ay) / n, (bx - ax) / n
    if nx > 0:
        nx, ny = -nx, -ny
    m = (ax + (bx - ax) * 0.62, ay + (by - ay) * 0.62)
    for s, col in ((-1, pal["ice"][1]), (1, pal["ice"][0])):
        rig.out.append(Poly([(ax, ay), (ax + s * nx * w * 0.7, ay + s * ny * w * 0.7), (m[0] + s * nx * w, m[1] + s * ny * w), (bx, by)], (col, col), ref.depth + 0.005 * s,
                            group=kw.get("group"), shade=False))


ICE_CROWN = ((0, 0.62, 0.1, 5.4, 1.35), (-26, 0.6, -0.1, 4.6, 1.25), (26, 0.6, -0.1, 4.6, 1.25), (-54, 0.58, -0.3, 3.8, 1.15), (54, 0.58, -0.3, 3.8, 1.15))


def ice_cap(rig, pose):
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    cap = rig.ellipsoid((0, hy + r * 0.34, -r * 0.18), (r * 1.05, r * 0.88, r * 1.04), (pal["ice"][1], pal["deep"][0]), head_off=0.02, group="icecap")
    if rig._face_visible():
        cap.minus = (rig.P((0, hy - r * 0.4, r * 0.62)), r * 0.86, r * 0.8)


def ice_crown(rig, pose):
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    for k, (ang, k0, z, L, w) in enumerate(ICE_CROWN):          # leque de pé, da testa às têmporas
        L *= rig.o["peca"]
        t = math.radians(ang)
        a = (math.sin(t) * r * k0, hy + math.cos(t) * r * k0, z * r + 1.2)
        shard(rig, a, add(a, (math.sin(t) * (L + 1.2), math.cos(t) * (L + 1.2), -0.9)), w, pal, head_off=0.24 - 0.02 * k, group="ice%d" % k)
    for k, (x, y, L) in enumerate(((-0.45, 0.35, 4.2), (0.45, 0.35, 4.2), (0, 0.0, 4.6), (-0.7, -0.2, 3.4), (0.7, -0.2, 3.4))):    # atrás: pontas caindo na nuca
        a = (x * r, hy + y * r, -r * 0.82)
        shard(rig, a, add(a, (x * 1.6, -L * 0.75, -L * 0.45)), 1.25, pal, head_off=0.1 + 0.02 * k if rig.facing_cam((0, 0, -1)) > -0.2 else -0.4, group="iceb%d" % k)


def ice_shoulders(rig, pose):
    pal = rig.o["pal"]
    for side in (-1, 1):
        s = add(rig.shoulder(pose, side), (side * 0.6, 0.2, 0))
        for k, (dx, dy) in enumerate(((2.9, 1.5), (1.5, 2.9))):
            shard(rig, s, add(s, (side * dx, dy, -0.5)), 0.95, pal, bias=2.4 + 0.1 * k, group="ish%d%d" % (side, k))


def fur_collar(rig, pose):
    o, col = rig.o, rig.o["pal"]["fur"]
    y, (tx, _, tz) = o["shoulder"][1] - 0.2 + pose.get("bob", 0.0), o["torso"]
    for k in range(14):
        t = math.tau * k / 14
        s, c = math.sin(t), math.cos(t)
        over = c < -0.2 and rig.F.world((s, 0, c))[2] > 0
        rig.ellipsoid((s * tx * 0.98, y - 0.5 * c - 0.35 * (k % 2), c * tz * 1.12), (1.5, 1.25, 1.35), (col[k % 2],) * 2, bias=4.5 if over else 2.3, group="fur", shade=False)


# Lunari: a lua acima da cabeça, cabelo comprido de prata e manto de estrelas.
def moon_crest(rig, pose):
    """Lua crescente que paira sobre a cabeça e se atrasa do corpo; fica de frente para a câmera."""
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    c = add((0, hy + r * (1.28 + 0.78 * rig.o["peca"]), 0), swing(rig, pose, 0.1, 1.6), (0, 0.35 * math.cos(pose.get("breath", 0.0)), 0))
    R = r * 0.78 * rig.o["peca"]
    moon = rig.ellipsoid(c, (R, R, R), (pal["moon"][0],) * 2, head_off=0.3, group="moon", shade=False)
    moon.ry = moon.rx
    moon.minus = (tuple(p + q for p, q in zip(moon.c, (R * 0.42, -R * 0.34))), R * 0.84, R * 0.84)      # a sombra que faz o crescente


SILVER_LOCKS = ((-0.78, 1.35, 1.35), (0.76, 1.55, 1.35), (-0.34, 1.95, 1.5), (0.34, 1.75, 1.5), (0.0, 2.2, 1.4))      # (lado, comprimento, grossura)


def silver_hair(rig, pose):
    """Cabeleira de prata: cobre o topo, abre numa risca sobre a testa e cai em mechas até a cintura."""
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    col, wd = pal["mane"], hair_wind(pose)
    cap = rig.ellipsoid((0, hy + r * 0.28, -r * 0.16), (r * 1.1, r * 1.0, r * 1.08), col, head_off=0.02, group="mane")
    hairline(rig, cap, -0.62, 0.8, 0.84)
    if rig._face_visible():
        for x, y, w in ((-0.7, 0.0, 1.0), (-0.42, 0.2, 0.9), (0.72, -0.02, 1.0), (0.5, 0.16, 0.9), (0.08, 0.26, 0.8)):    # da risca às têmporas
            curve(rig, (-r * 0.08, hy + r * 1.08, r * 0.2), (x * r * 0.6, hy + r * 0.86, r * 0.75), (x * r, hy + r * y, r * 0.8), (0.8, w, 0.4), (col[0], col[0]), group="mane", head_off=0.16)
        rig.capsule((-r * 0.08, hy + r * 1.1, r * 0.2), (-r * 0.08, hy + r * 0.72, r * 0.72), 0.36, (col[1],) * 2, head_off=0.3, group="mane")       # a risca
    for side in (-1, 1):                                        # cortina de cada lado do rosto
        a, b = (side * r * 0.94, hy + r * 0.2, 0.1), add((side * r * 0.98, hy - r * 1.45, 0.3), mul(wd, 0.6))
        curve(rig, a, _lerp(a, b, 0.5), b, (1.35, 1.25, 0.6), col, group="lock%d" % side, head_off=0.06)
    back = rig.facing_cam((0, 0, -1)) > 0
    off = 0.1 if back else -6.0                                 # de frente, sempre atrás do corpo inteiro
    for k, (x, y, w) in enumerate(SILVER_LOCKS):                # mechas: pontas soltas de comprimento diferente
        a = (x * r * 0.5, hy + r * 0.75, -r * 0.72)
        b = add((x * r * 1.05, hy - r * y, -r * 0.78), mul(wd, 0.7 + 0.1 * k))
        curve(rig, a, (x * r * 1.25, hy - r * 0.35, -r * 1.1), b, (w * 0.8, w, 0.45), (col[0], col[0]), group="mane", head_off=off)
        if back and k != 1:                                     # sombra entre uma mecha e a outra: dá o volume
            d = (w * 0.86, 0, 0)
            curve(rig, add(_lerp(a, b, 0.12 + 0.16 * (k % 3)), d, (0, 0, -r * 0.25)), add((x * r * 1.25, hy - r * 0.35, -r * 1.1), d), add(b, (w * 0.3, 1.2, 0)), (0.3, 0.42, 0.3), (col[1], col[1]), group="mane", head_off=off + 0.12)


# ─── Os outros povos: corpo próprio no lugar do humano ───────────────────────
def placa(rig, c, pts, col, **kw):
    """Peça chata virada para a câmera: pts = (x, y) na tela, medidos do ponto c."""
    x, y = rig.P(c)
    ref = rig.capsule(c, add(c, (0, 0.01, 0)), 0.4, col, **kw)       # só dá a profundidade
    rig.out.pop()
    sh = Poly([(x + p, y - q) for p, q in pts], (col[0], col[0]), ref.depth, group=kw.get("group"), shade=False)
    rig.out.append(sh)
    return sh


def risco(rig, pts, col, r=0.34, **kw):
    """Linha fina e chapada pelos pontos (rachadura, costura, pintura)."""
    for p, q in zip(pts, pts[1:]):
        rig.capsule(p, q, r, (col, col), shade=False, **kw)


def rachaduras(key, linhas, corpo=(), r=0.34):
    """Fendas: linhas na cabeça (em raios dela) e no tronco, só do lado que a câmera vê."""
    def fn(rig, pose):
        R, hy, col, (tx, ty, tz) = rig.o["head_r"], rig.head_c[1], rig.o["pal"][key][0], rig.o["torso"]
        for pts in linhas:
            if rig.facing_cam(_norm(pts[len(pts) // 2])) > 0.25:
                risco(rig, [(x * R, hy + y * R, z * R) for x, y, z in pts], col, r, head_off=0.12, group="fenda")
        y0 = rig.o["torso_y"] + pose.get("bob", 0.0)
        for pts in corpo:
            if rig.facing_cam(_norm(pts[len(pts) // 2])) > 0.25:
                risco(rig, [(x * tx, y0 + y * ty, z * tz) for x, y, z in pts], col, r, bias=1.2, group="fenda")
    return fn


def faixa_braco(key, a=0.5, b=0.6, sobra=0.12):
    """Anel no antebraço (pulseira, pintura, fenda de luz)."""
    def fn(rig, pose):
        col = rig.o["pal"][key]
        for side, h in rig.hands.items():
            e = rig.elbows[side]
            rig.capsule(_lerp(h, e, a), _lerp(h, e, b), rig.o["arm_r"] + sobra, col, bias=0.9, group="arm%d" % side)
    return fn


def saiote(key, n=12, topo=1.35, barra=2.2, ponta=1.1, larg=1.18):
    """Saia de tiras da cintura para baixo, com a barra em pontas."""
    def fn(rig, pose):
        o, col = rig.o, rig.o["pal"][key]
        (tx, ty, tz), bob = o["torso"], pose.get("bob", 0.0)
        lift, sway, flap, ph = pose.get("cloth", (0.05, 0.0, 0.1, 0.0))
        y0 = o["torso_y"] - topo + bob

        def at(j):
            t = math.tau * j / n
            s, c = math.sin(t), math.cos(t)
            k = (1 - c) / 2
            return (s * tx * 0.94, y0, c * tz * 0.94), (s * tx * larg + sway * 0.6 * k, barra + (ponta if j % 2 else 0.0) + 2.4 * lift * k, c * tz * larg * 1.1 - 3.0 * lift * k + 0.25 * flap * math.sin(ph + t))
        for j in range(n):
            (a, b), (c, d) = at(j), at(j + 1)
            t = math.tau * (j + 0.5) / n
            rig.poly([a, c, d, b], (col[j // 2 % 2],) * 2, bias=0.9 if rig.facing_cam((math.sin(t), 0, math.cos(t))) > 0 else -1.0, group="saiote", shade=False)
    return fn


# Musgari: monte de musgo que anda. Musgo cai da cabeça e dos ombros, cogumelos no alto, pé de raiz.
MUSGO = [(az, L, w) for az, L, w in ((180, 2.0, 1.5), (-150, 1.75, 1.4), (150, 1.85, 1.4), (-118, 1.95, 1.5), (118, 1.7, 1.5), (-86, 1.55, 1.35), (86, 1.8, 1.35))]


def musgo_cabeca(rig, pose):
    r, hy, pal, sw = rig.o["head_r"], rig.head_c[1], rig.o["pal"], swing(rig, pose, 0.06, 1.0)
    m, claro = pal["musgo"], pal["broto"]
    dome = rig.ellipsoid((0, hy + r * 0.36, -r * 0.12), (r * 1.24, r * 0.98, r * 1.2), m, head_off=0.02, group="musgo")
    hairline(rig, dome, -0.5, 0.74, 0.74)
    for k, (az, L, w) in enumerate(MUSGO):                     # tufos compridos em volta
        t = math.radians(az)
        d = (math.sin(t), 0.0, math.cos(t))
        a = (d[0] * r * 1.0, hy + r * 0.42, d[2] * r * 1.0)
        b = add((d[0] * r * 1.18, hy + r * (0.42 - L), d[2] * r * 1.12), sw)
        curve(rig, a, add(_lerp(a, b, 0.5), (d[0] * 0.7, 0, d[2] * 0.7)), b, (w, w * 1.05, 0.5), (m[k % 2],) * 2, group="musgo%d" % k, head_off=0.07 if rig.facing_cam(d) > -0.05 else -0.45)
    if rig._face_visible():                                     # franja e barba de musgo: do rosto só sobra a fresta dos olhos
        for x, y, w in ((-0.68, 0.34, 1.0), (-0.24, 0.46, 1.0), (0.22, 0.38, 1.0), (0.66, 0.4, 1.0)):
            curve(rig, (x * r * 0.7, hy + r * 0.95, r * 0.4), (x * r, hy + r * 0.72, r * 0.86), (x * r, hy + r * y, r * 0.92), (1.2, w, 0.55), (m[0],) * 2, group="musgo", head_off=0.2)
        for x, L in ((-0.5, 0.8), (0.5, 0.75), (-0.17, 1.12), (0.19, 0.98)):
            a = (x * r, hy - r * 0.74, r * 0.72)
            curve(rig, a, add(a, (0, -r * L * 0.5, 0.5)), add(a, (x * 0.3, -r * L, 0.2), mul(sw, 0.5)), (1.15, 0.95, 0.42), (m[0 if abs(x) < 0.3 else 1],) * 2, group="barba", head_off=0.22)
    for x, y, z, w in ((-0.62, 0.86, 0.3, 1.25), (0.1, 1.16, 0.1, 1.0), (0.7, 0.6, -0.6, 1.3), (-0.3, 0.7, -0.9, 1.3), (0.3, 0.2, -1.05, 0.95)):
        if rig.facing_cam((x * 0.4, 0.2, z)) > -0.05:            # musgo novo, mais claro
            rig.ellipsoid((x * r, hy + y * r, z * r), (w, w * 0.72, w), (claro[0],) * 2, head_off=0.24, group="musgo", shade=False)


def cogumelos(rig, pose):
    r, hy, pal, k = rig.o["head_r"], rig.head_c[1], rig.o["pal"], rig.o["peca"]
    sw = swing(rig, pose, 0.07, 0.8)
    for i, (x, z, h, w) in enumerate(((0.36, 0.0, 3.6, 2.5), (-0.34, -0.1, 2.0, 1.75), (0.95, -0.2, 1.3, 1.3))):
        a = (x * r, hy + r * (1.18 - 0.42 * abs(x)), z * r)
        t = add(a, (x * 0.8, h * k, 0), mul(sw, 0.6))
        rig.capsule(a, t, 0.62 if i else 0.75, pal["talo"], head_off=0.28, group="cog%d" % i)
        cap = rig.ellipsoid(t, (w * k, w * 0.8 * k, w * k), pal["chapeu"], head_off=0.3, group="cog%d" % i)
        x0, y0 = rig.P(t)
        cap.minus = ((x0, y0 + w * k * 0.98), w * k * 1.3, w * k * 0.72)       # a parte de baixo do chapéu é cortada
        if w > 1.5:
            rig.dots([add(t, (-w * 0.4, w * 0.35, 0)), add(t, (w * 0.35, w * 0.42, 0))], pal["talo"][0], head_off=0.32)


def musgo_corpo(rig, pose):
    """Manto de musgo: mechas de comprimento diferente dos ombros ao quadril."""
    o, m = rig.o, rig.o["pal"]["musgo"]
    y, (tx, _, tz) = o["shoulder"][1] + 0.2 + pose.get("bob", 0.0), o["torso"]
    lift = pose.get("cloth", (0.05, 0, 0, 0))[0]
    for k in range(12):
        t = math.tau * k / 12
        s, c = math.sin(t), math.cos(t)
        L = (4.6, 3.2, 5.2, 3.8)[k % 4]
        a, b = (s * tx * 0.8, y, c * tz * 0.8), (s * tx * 1.26, y - L + 2.0 * lift * (1 - c), c * tz * 1.42 - lift * (1 - c) * 1.5)
        rig.tube([a, _lerp(a, b, 0.55), b], [1.1, 1.15, 0.45], (m[k % 2],) * 2, bias=(2.4 + 0.1 * (k % 2)) if rig.facing_cam((s, 0, c)) > 0 else -1.0, group="manto%d" % k)


def pe_raiz(rig, pose):
    legs(rig, pose)
    o, col = rig.o, rig.o["pal"]["boots"]
    for side in (-1, 1):
        stride, lift = pose.get("leg_r" if side > 0 else "leg_l", (0.0, 0.0))
        x = side * o["hip_x"]
        for dx, dz in ((side * 1.5, 0.9), (side * 0.5, 2.1), (-side * 0.5, 1.9)):
            rig.capsule((x, 0.9 + lift, stride + 0.4), (x + dx, 0.35 + lift, stride + dz), 0.45, col, group="legs")


# Pedrino: bloco de granito que anda. Cabeça e ombro de rocha facetada e um veio de cristal que brota de um lado.
ROCHA = ((-1.02, 0.62), (-0.66, 1.12), (0.1, 1.2), (0.78, 1.0), (1.1, 0.42), (1.14, -0.4), (0.78, -0.98), (-0.74, -0.98), (-1.14, -0.44), (-1.16, 0.2))


def rocha_cabeca(rig, pose):
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    c, p = (0, hy, 0), pal["rocha"]
    S = lambda pts: [(x * r, y * r) for x, y in pts]
    frente = rig._face_visible()
    base = placa(rig, c, S(ROCHA), (p[0],), head_off=-0.05 if frente else 0.05, group="rocha")
    lado = placa(rig, c, S(((0.78, 1.0), (1.1, 0.42), (1.14, -0.4), (0.78, -0.98), (0.5, -0.98), (0.72, -0.2), (0.5, 0.5))), (p[1],), head_off=0, group="rocha")
    lado.depth = base.depth + 0.01                              # face da direita na sombra
    if frente:                                                  # testa: laje saliente que faz a sombra do olhar
        placa(rig, (0, hy, r * 0.8), S(((-1.0, 0.14), (-1.0, 0.62), (-0.64, 1.12), (0.1, 1.2), (0.78, 1.0), (1.06, 0.44), (1.0, 0.14), (0.4, 0.1), (0.06, 0.26), (-0.4, 0.1))), (p[0],), head_off=0.1, group="testa")
        placa(rig, (0, hy, r * 0.8), S(((0.8, 0.18), (0.76, 0.6), (0.76, 0.98), (1.0, 0.44), (0.96, 0.2))), (p[1],), head_off=0.11, group="testa")
        placa(rig, (0, hy, r * 0.8), S(((-0.82, -0.5), (-0.36, -0.42), (0.36, -0.42), (0.86, -0.5), (0.6, -0.98), (-0.6, -0.98))), (p[0],), head_off=0.1, group="queixo")      # queixo quadrado
        risco(rig, [(-0.3 * r, hy - 0.62 * r, r), (0.34 * r, hy - 0.62 * r, r)], pal["veio"][0], head_off=0.3, group="queixo")
    else:
        for a in (((-0.6, 0.9), (-0.2, 0.35), (-0.5, -0.2)), ((-0.2, 0.35), (0.35, 0.1), (0.2, -0.6))):
            x, y = rig.P(c)
            for (px, py), (qx, qy) in zip(a, a[1:]):
                rig.out.append(Capsule((x + px * r, y - py * r), (x + qx * r, y - qy * r), 0.34, (pal["veio"][0],) * 2, base.depth + 0.02, group="veio", shade=False))


def cristais(rig, pose):
    r, hy, pal, k = rig.o["head_r"], rig.head_c[1], {"ice": rig.o["pal"]["cristal"]}, rig.o["peca"]
    for i, (x, dx, dy, w) in enumerate(((-0.4, -1.2, 4.6, 1.4), (-0.72, -3.0, 3.0, 1.2), (-0.05, 0.6, 3.0, 1.1))):       # brota do lado esquerdo do topo
        a = (x * r, hy + r * (1.0 - 0.3 * abs(x)), -r * 0.1)
        shard(rig, a, add(a, (dx * k, dy * k, -0.3)), w, pal, head_off=0.26 - 0.02 * i, group="cri%d" % i)
    bob = pose.get("bob", 0.0)
    for i, (x, y, dx, dy) in enumerate(((0.35, 10.2, 2.2, 3.4), (0.0, 9.2, 0.2, 3.2), (-0.45, 8.4, -2.4, 2.0))):          # e das costas
        a = (x * 4, y + bob, -rig.o["torso"][2] * 0.9)
        shard(rig, a, add(a, (dx * k, dy * k, -2.0)), 1.2, pal, bias=3.4 if rig.facing_cam((0, 0, -1)) > 0 else -1.5, group="crc%d" % i)


def rocha_corpo(rig, pose):
    """Ombros e punhos de pedra: grandes e desiguais."""
    o, p = rig.o, rig.o["pal"]["rocha"]
    for side in (-1, 1):
        g = 1.12 if side > 0 else 0.95
        s = add(rig.shoulder(pose, side), (side * 1.1, 0.5, 0))
        placa(rig, s, [(x * g, y * g) for x, y in ((-2.3, -0.6), (-2.0, 1.2), (-0.5, 2.1), (1.3, 1.8), (2.3, 0.4), (2.0, -1.4), (0.2, -2.0), (-1.6, -1.7))], (p[0],), bias=2.4, group="omb%d" % side)
        placa(rig, s, [(x * g, y * g) for x, y in ((1.3, 1.8), (2.3, 0.4), (2.0, -1.4), (0.2, -2.0), (0.9, -0.4))], (p[1],), bias=2.41, group="omb%d" % side)
        h = rig.hands[side]
        rig.capsule(_lerp(h, rig.elbows[side], 0.1), _lerp(h, rig.elbows[side], 0.7), o["arm_r"] + 0.45, p, bias=1.6, group="arm%d" % side)


# Ignari: brasa por baixo da pele. O alto da cabeça é fogo e a pele racha em linha de lava.
def brasa_cabeca(rig, pose):
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    base = rig.ellipsoid((0, hy + r * 0.36, -r * 0.14), (r * 1.08, r * 0.86, r * 1.06), (pal["fogo"][1],) * 2, head_off=0.02, group="chama")
    hairline(rig, base, -0.52, 0.84, 0.8)


LINGUAS = (((-1.05, 0.1), (-1.3, 0.75), (-1.02, 1.5), (-0.78, 0.95), (-0.5, 1.75), (-0.42, 2.25), (0.0, 1.7), (0.3, 2.75), (0.52, 1.75), (0.72, 1.3), (1.1, 1.75), (1.02, 1.1), (1.24, 0.6), (1.04, 0.1), (0.7, 0.42), (0.3, 0.56), (-0.1, 0.46), (-0.6, 0.5)),
           ((-0.86, 0.5), (-0.92, 0.95), (-0.55, 0.95), (-0.36, 1.6), (-0.05, 1.15), (0.24, 2.0), (0.42, 1.2), (0.78, 1.2), (0.86, 0.55), (0.3, 0.72), (-0.2, 0.62)),
           ((-0.52, 0.72), (-0.3, 1.18), (0.0, 0.86), (0.18, 1.4), (0.34, 0.95), (0.52, 0.76), (0.1, 0.84)))


def chama(rig, pose, linguas=LINGUAS):
    """Três línguas uma dentro da outra (borda, fogo, miolo), em raios da cabeça."""
    r, hy, pal, k = rig.o["head_r"], rig.head_c[1], rig.o["pal"], rig.o["peca"]
    sw, fase = swing(rig, pose, 0.08, 1.6), math.cos(pose.get("breath", 0.0))
    tras = not rig._face_visible()
    for i, (pts, cor) in enumerate(zip(linguas, (pal["fogo"][1], pal["fogo"][0], pal["miolo"][0]))):
        q = []
        for j, (x, y) in enumerate(pts):                        # quanto mais alto, mais a ponta atrasa e treme
            f = max(0.0, y - 0.7)
            alt = 0.7 + (y - 0.7) * k if y > 0.7 else (y if not tras else y - 1.0 + 0.35 * i)
            q.append((x * r + (sw[0] + 0.35 * fase * (-1) ** j) * f, alt * r + sw[1] * f))
        placa(rig, (0, hy, 0), q, (cor,), head_off=0.2 + 0.02 * i, group="chama")


# Ferrugem: metal vivo. Elmo que é a própria cabeça, engrenagem no lugar da orelha e um escape nas costas.
def cabeca_metal(rig, pose):
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    dome = rig.ellipsoid((0, hy + r * 0.22, -r * 0.1), (r * 1.1, r * 0.98, r * 1.06), pal["chapa"], head_off=0.02, group="elmo")
    if rig._face_visible():
        dome.minus = (rig.P((0, hy - r * 0.3, r * 0.62)), r * 0.82, r * 0.5)
        rig.poly([(-r * 0.66, hy - r * 0.46, r * 0.8), (r * 0.66, hy - r * 0.46, r * 0.8), (r * 0.5, hy - r * 1.04, r * 0.76), (-r * 0.5, hy - r * 1.04, r * 0.76)],
                 (pal["chapa"][0],) * 2, head_off=0.12, group="maxilar", shade=False)       # maxilar com três frestas
        for x in (-0.3, 0.0, 0.3):
            risco(rig, [(x * r, hy - r * 0.56, r * 0.9), (x * r, hy - r * 0.84, r * 0.9)], pal["cano"][1], 0.3, head_off=0.3, group="maxilar")
    for x0, y0, z0, w in ((-0.5, 0.74, 0.5, 1.25), (0.5, 0.9, 0.3, 0.9), (-0.45, 0.5, -0.9, 1.5), (0.5, -0.1, -1.0, 1.25)):
        if rig.facing_cam((x0 * 0.5, 0.2, z0)) > 0.0:            # ferrugem comendo a chapa
            rig.ellipsoid((x0 * r, hy + y0 * r, z0 * r), (w, w * 0.8, w), (pal["oxido"][0],) * 2, head_off=0.22, group="elmo", shade=False)
            rig.ellipsoid((x0 * r + 0.3, hy + y0 * r - 0.5, z0 * r), (w * 0.5, w * 0.4, w * 0.5), (pal["oxido"][1],) * 2, head_off=0.23, group="elmo", shade=False)
    crista = [(0, hy + r * 1.08, r * 0.7), (0, hy + r * 1.34, 0), (0, hy + r * 1.02, -r * 0.8)]                   # costura rebitada do alto
    rig.tube(crista, [0.7, 0.85, 0.7], pal["cano"], group="crista", bias=0.0)
    for sh, p in zip(rig.out[-2:], crista):
        rig.on_head(sh, p, 0.26)


def engrenagens(rig, pose):
    r, hy, pal, k = rig.o["head_r"], rig.head_c[1], rig.o["pal"], rig.o["peca"]
    for side in (-1, 1):
        c = (side * r * 1.12, hy + r * 0.12, -r * 0.05)
        off = 0.24 if rig.facing_cam((side, 0, 0.15)) > 0 else -0.3
        for j in range(8):                                      # oito dentes
            t = math.tau * j / 8 + 0.2
            d = (0, math.sin(t), math.cos(t))
            rig.capsule(add(c, mul(d, 1.5 * k)), add(c, mul(d, 2.75 * k)), 0.7, pal["latao"], head_off=off, group="eng%d" % side)
        rig.ellipsoid(c, (1.15, 2.1 * k, 2.1 * k), pal["latao"], head_off=off + 0.01, group="eng%d" % side)
        rig.ellipsoid(add(c, (side * 0.5, 0, 0)), (0.7, 0.95, 0.95), (pal["cano"][1],) * 2, head_off=off + 0.02, group="eng%d" % side, shade=False)


def canos(rig, pose):
    """Escape curvo saindo das costas por cima do ombro."""
    o, pal = rig.o, rig.o["pal"]
    y, tz = o["shoulder"][1] + pose.get("bob", 0.0), o["torso"][2]
    b = 3.0 if rig.facing_cam((0, 0, -1)) > 0 else -1.4
    for side, h in ((-1, 7.6),):
        h *= rig.o["peca"]
        pts = [(side * 1.4, y - 3.4, -tz * 1.1), (side * 4.2, y - 1.0, -tz * 1.7), (side * 6.2, y + h * 0.45, -tz * 1.4), (side * 6.4, y + h, -tz * 1.3)]
        rig.tube(pts, [0.9, 1.0, 1.0, 1.0], pal["cano"], bias=b, group="cano%d" % side)
        rig.capsule(add(pts[-1], (-0.35, 0, 0)), add(pts[-1], (0.35, 0, 0)), 1.2, pal["oxido"], bias=b + 0.1, group="boca%d" % side)


def chapas(rig, pose):
    o, pal = rig.o, rig.o["pal"]
    for side in (-1, 1):
        s = add(rig.shoulder(pose, side), (side * 0.6, 0.1, 0))
        rig.ellipsoid(s, (1.85, 1.5, 1.85), pal["chapa"], bias=2.5, group="omb%d" % side)
        rig.ellipsoid(add(s, (side * 0.7, 0.5, 0.6)), (0.62, 0.55, 0.62), (pal["oxido"][0],) * 2, bias=2.7, group="omb%d" % side, shade=False)
        h, e = rig.hands[side], rig.elbows[side]
        rig.capsule(_lerp(h, e, 0.35), _lerp(h, e, 0.85), o["arm_r"] + 0.3, pal["chapa"], bias=0.9, group="arm%d" % side)


# Umbrali: marcado pela Ruptura. O alto da cabeça partiu e os cacos flutuam em volta da luz.
CACOS = (((-1.0, 1.12), ((-1.5, -1.0), (-1.8, 0.9), (-0.3, 1.9), (1.0, 0.6), (0.7, -1.3))),
         ((-0.1, 1.86), ((-1.7, -0.7), (-0.9, 1.4), (0.7, 2.2), (1.6, 0.3), (0.4, -1.3))),
         ((0.96, 1.36), ((-1.0, -1.2), (-1.0, 1.1), (0.7, 1.8), (1.7, 0.0), (0.7, -1.3))),
         ((1.36, 0.5), ((-0.6, -0.8), (-0.7, 0.8), (0.5, 1.0), (1.0, -0.2))))


def casco_partido(rig, pose):
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    casco, luz = pal["casco"], pal["luz"]
    cap = rig.ellipsoid((0, hy + r * 0.24, -r * 0.14), (r * 1.08, r * 0.94, r * 1.06), casco, head_off=0.02, group="casco")
    hairline(rig, cap, -0.52, 0.82, 0.76)
    q = lambda pts: [(x * r, y * r) for x, y in pts]
    placa(rig, (0, hy, 0), q(((-0.92, 0.62), (-0.7, 1.05), (-0.36, 1.0), (-0.1, 1.36), (0.2, 1.02), (0.5, 1.18), (0.66, 0.86), (0.98, 0.66), (0.5, 0.56), (0.1, 0.78), (-0.4, 0.5))), (luz[0],), head_off=0.2, group="luz")
    placa(rig, (0, hy, 0), q(((-0.6, 0.74), (-0.34, 0.86), (-0.08, 1.1), (0.16, 0.9), (0.5, 0.92), (0.5, 0.72), (0.1, 0.86), (-0.36, 0.66))), (luz[1],), head_off=0.21, group="luz")


def cacos(rig, pose, lista=CACOS):
    r, hy, k, casco = rig.o["head_r"], rig.head_c[1], rig.o["peca"], rig.o["pal"]["casco"]
    for i, ((x, y), pts) in enumerate(lista):                   # cada caco paira com o seu próprio atraso
        sw = swing(rig, pose, 0.05 + 0.02 * i, 0.7 + 0.1 * i)
        paira = 0.3 * math.cos(pose.get("breath", 0.0) + i)
        c = (0, hy, 0)
        p = [(x * r + u * k + sw[0], (0.8 + (y - 0.8) * k) * r + v * k + sw[1] + paira) for u, v in pts]
        m = [_lerp(a + (0,), b + (0,), 0.5)[:2] for a, b in zip(p, p[1:])]
        placa(rig, c, p, (casco[0],), head_off=0.3, group="caco%d" % i)
        placa(rig, c, [p[-1], p[-2], m[-2], p[0]], (casco[1],), head_off=0.31, group="caco%d" % i)


def farrapo(rig, pose):
    """Pano de andarilho: volta no pescoço e duas tiras rasgadas, na frente e nas costas."""
    scarf(rig, pose)
    o, col = rig.o, rig.o["pal"]["pano"]
    y, (tx, _, tz) = o["shoulder"][1] + pose.get("bob", 0.0), o["torso"]
    lift = pose.get("cloth", (0.05, 0, 0, 0))[0]
    for z in (1, -1):
        if rig.facing_cam((0, 0, z)) > 0:
            zz = z * tz * 1.12 - (2.0 * lift if z < 0 else 0)
            rig.poly([(-2.2, y, z * tz * 0.9), (2.2, y, z * tz * 0.9), (2.5, 3.0, zz), (1.4, 1.7, zz), (0.5, 3.2, zz), (-0.6, 2.0, zz), (-1.5, 3.4, zz), (-2.5, 2.4, zz)], (col[0],) * 2, bias=0.75, group="pano", shade=False)
            rig.poly([(1.0, y - 1.5, z * tz), (2.2, y, z * tz * 0.9), (2.5, 3.0, zz), (1.4, 1.7, zz)], (col[1],) * 2, bias=0.76, group="pano", shade=False)


# Velado: ninguém viu o rosto. Chapéu de disco com o véu caindo em volta até o peito.
def veu(rig, pose):
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    v, hem, sw, wd = pal["veu"], pal["barra"], swing(rig, pose, 0.08, 1.2), hair_wind(pose)
    R, top, low = r * 1.36, hy + r * 0.6, hy - r * 1.75
    fundo = rig.capsule((0, top - R * 0.86, 0), (0, low + R * 0.8, 0), R * 0.84, (v[1],) * 2, group="veu", shade=False)     # nada aparece por entre as dobras
    fundo.depth = rig.head_depth + 3.0
    n = 16
    for j in range(n):
        def at(i, y, k):
            t = math.tau * i / n
            s, c = math.sin(t), math.cos(t)
            g = 0.94 + (0.2 if i % 2 else 0.08) * k
            return add((s * R * g, y, c * R * 0.92 * g), mul(add(sw, mul(wd, 0.5)), k))
        t = math.tau * (j + 0.5) / n
        see = rig.facing_cam((math.sin(t), 0, math.cos(t)))
        if see < -0.15:
            continue
        w = rig.F.world((math.sin(t), 0, math.cos(t)))[0]
        cor = v[1] if w > 0.7 or j % 3 == 2 else v[0]            # dobra a cada três panos, e o lado direito na sombra
        a, b = at(j, top, 0.0), at(j + 1, top, 0.0)
        y0 = low + 1.1 * math.sin(3 * t + 0.6)
        c, d = at(j + 1, y0, 1.0), at(j, y0, 1.0)
        rig.poly([a, b, c, d], (cor, cor), head_off=0.3, group="veu", shade=False).depth = rig.head_depth + 3.2 + 0.1 * see
        rig.poly([_lerp(a, d, 0.88), _lerp(b, c, 0.88), c, d], (hem[1] if cor == v[1] else hem[0],) * 2, group="veu", shade=False).depth = rig.head_depth + 3.3 + 0.1 * see


def bordado(rig, pose):
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    if rig._face_visible():                                     # olho fechado bordado no véu: o único sinal de rosto
        px, e = 1.0 / RES, (0, hy - r * 0.4, r * 1.4)
        rig.dots([add(e, (x * px, y * px, 0)) for x, y in ((-4, 1), (-3, 0), (-2, -1), (-1, -1), (0, -1), (1, -1), (2, -1), (3, 0), (4, 1), (-4, -1), (-2, -2), (-2, -3), (0, -2), (0, -3), (2, -2), (2, -3), (4, -1))], pal["barra"][0])
        rig.out[-1].depth = rig.head_depth + 3.45


def disco(rig, pose):
    r, hy, pal, k = rig.o["head_r"], rig.head_c[1], rig.o["pal"], rig.o["peca"]
    c = (0, hy + r * 0.72, 0)
    aba = rig.ellipsoid(c, (r * 1.78 * k, r * 0.2, r * 1.6 * k), pal["disco"], group="disco")
    aba.depth = rig.head_depth + 3.6
    fio = rig.ellipsoid(add(c, (0, -0.55, 0)), (r * 1.78 * k, r * 0.2, r * 1.6 * k), (pal["barra"][1],) * 2, group="disco", shade=False)
    fio.depth = aba.depth - 0.01
    copa = rig.ellipsoid(add(c, (0, r * 0.26, 0)), (r * 0.62, r * 0.42, r * 0.62), pal["disco"], group="copa")
    copa.depth = aba.depth + 0.01
    no = rig.ellipsoid(add(c, (0, r * 0.74, 0)), (0.85, 0.85, 0.85), (pal["barra"][0],) * 2, group="copa", shade=False)
    no.depth = aba.depth + 0.02


# Brennan: clã do couro. Chapéu de aba, poncho de couro com franja e a tenda enrolada nas costas.
def lenco_couro(rig, pose):
    r, hy, pal, sw = rig.o["head_r"], rig.head_c[1], rig.o["pal"], swing(rig, pose, 0.06, 1.0)
    nuca = rig.ellipsoid((0, hy + r * 0.22, -r * 0.14), (r * 1.06, r * 0.94, r * 1.04), pal["lenco"], head_off=0.02, group="lenco")
    hairline(rig, nuca, -0.45, 0.82, 0.76)
    gola = rig.ellipsoid((0, hy - r * 0.98, r * 0.1), (r * 0.82, r * 0.3, r * 0.8), pal["lenco"], group="lenco")
    gola.depth = rig.head_depth + 2.8                           # o lenço dá a volta no pescoço, por cima do poncho
    for x, y, z in ((-0.95, 0.0, 0.2), (-0.98, -0.42, -0.1), (0.95, 0.0, 0.2), (0.98, -0.42, -0.1), (-0.86, 0.02, -0.5), (0.86, 0.02, -0.5), (-0.55, -0.35, -0.85), (0.0, -0.05, -1.0), (0.55, -0.35, -0.85), (0.0, -0.62, -0.9)):
        if rig.facing_cam(_norm((x, 0, z))) > 0.2:               # bolinhas: é pano, não cabelo
            rig.dots([(x * r, hy + y * r, z * r), (x * r + 1.0 / RES, hy + y * r, z * r)], pal["pena"][0], head_off=0.14)
    for side in (-1, 1) if rig.facing_cam((0, 0, -1)) > 0 else ():       # pontas do nó, na nuca
        a = (side * r * 0.5, hy - r * 0.4, -r * 0.9)
        curve(rig, a, add(a, (side * 0.6, -1.6, -0.6)), add(a, (side * 1.1, -4.0, -0.6), mul(sw, 2.0)), (1.0, 1.1, 0.5), pal["lenco"], group="ponta%d" % side, head_off=0.12)


def chapeu_couro(rig, pose):
    r, hy, pal, sw = rig.o["head_r"], rig.head_c[1], rig.o["pal"], swing(rig, pose, 0.06, 1.0)
    c = (0, hy + r * 0.56, 0)
    aba = rig.ellipsoid(c, (r * 1.62, r * 0.24, r * 1.46), pal["couro"], group="chapeu")
    aba.depth = rig.head_depth + 0.6
    for q, ax, cor, d in ((0.4, (0.84, 0.56, 0.8), pal["couro"], 0.02), (0.2, (0.9, 0.24, 0.86), (pal["costura"][0],) * 2, 0.03), (0.52, (0.8, 0.5, 0.76), pal["couro"], 0.04)):       # copa, fita e copa
        rig.ellipsoid(add(c, (0, r * q, 0)), tuple(v * r for v in ax), cor, group="copa").depth = aba.depth + d
    a = (r * 0.8, hy + r * 0.8, 0)                              # pena presa na fita
    for sh in rig.tube([a, add(a, (1.3, 2.4, -0.6)), add(a, (1.0, 5.0 * rig.o["peca"], -1.4), sw)], [0.6, 0.95, 0.35], pal["pena"], group="pena"):
        sh.depth = aba.depth + 0.05


def poncho(rig, pose):
    o, pal = rig.o, rig.o["pal"]
    y, (tx, _, tz) = o["shoulder"][1] + 0.9 + pose.get("bob", 0.0), o["torso"]
    lift, sway, flap, ph = pose.get("cloth", (0.05, 0.0, 0.1, 0.0))
    col, n = pal["poncho"], 16
    for j in range(n):
        def at(i, f):
            t = math.tau * i / n
            s, c = math.sin(t), math.cos(t)
            k = (1 - c) / 2
            barra = 5.0 - 1.5 * abs(c) ** 3                      # desce em bico na frente e atrás
            return (s * tx * (0.55 + 0.95 * f), y + (barra - y) * f + 3.0 * lift * k * f, c * tz * (0.6 + 0.95 * f) - 3.0 * lift * k * f)
        t = math.tau * (j + 0.5) / n
        see = rig.facing_cam((math.sin(t), 0, math.cos(t)))
        b = 2.6 if see > 0 else -1.0
        w = rig.F.world((math.sin(t), 0, math.cos(t)))[0]
        rig.poly([at(j, 0), at(j + 1, 0), at(j + 1, 1), at(j, 1)], (col[w > 0.5],) * 2, bias=b, group="poncho", shade=False)
        rig.poly([at(j, 0.66), at(j + 1, 0.66), at(j + 1, 0.8), at(j, 0.8)], (pal["costura"][0],) * 2, bias=b + 0.1, group="poncho", shade=False)
        p, q = at(j + 0.5, 1), at(j + 0.5, 1.0)
        rig.capsule(p, add(q, (0, -1.2, 0)), 0.42, (col[1],) * 2, bias=b - 0.05, group="franja")


def fardo(rig, pose):
    """Tenda enrolada, atravessada nas costas do quadril ao alto do ombro."""
    if pose.get("sem_fardo"):                                   # acabou de arremessar
        return
    o, pal, k = rig.o, rig.o["pal"], rig.o["peca"]
    y, z = o["shoulder"][1] - 0.4 + pose.get("bob", 0.0), -o["torso"][2] - 2.0
    b = 3.2 if rig.facing_cam((0, 0, -1)) > 0 else -2.0
    p, q = (-5.6 * k, y - 4.6 * k, z), (5.6 * k, y + 5.8 * k, z)
    rig.capsule(p, q, 1.9, pal["lona"], bias=b, group="fardo")
    for i, t in enumerate((0.06, 0.24, 0.76, 0.94)):            # listras do pano e as duas correias
        rig.capsule(_lerp(p, q, t - 0.012), _lerp(p, q, t + 0.012), 1.95, (pal["listra" if i in (0, 3) else "couro"][1],) * 2, bias=b + 0.05, group="fardo%d" % i)
        rig.capsule(_lerp(p, q, t + 0.09), _lerp(p, q, t + 0.095), 1.92, pal["lona"], bias=b + 0.06, group="fardo%d" % i)
    for e, d in ((p, -1), (q, 1)):                              # a espiral do rolo
        rig.ellipsoid(add(e, (d * 0.8, d * 0.8, 0)), (0.95, 1.1, 1.1), (pal["costura"][0],) * 2, bias=b + 0.1, group="fardo", shade=False)


# Marechal: sangue de gigante. Uma cabeça mais alto, ombro de porta e pele de urso inteira por cima.
def cara_urso(rig, pose):
    r, hy, pal, k = rig.o["head_r"], rig.head_c[1], rig.o["pal"], rig.o["peca"]
    p = pal["pelo"]
    for side in (-1, 1):
        c = add((side * r * 0.86 * k, hy + r * 1.12 * k, -0.2), swing(rig, pose, 0.05, 0.4))
        rig.ellipsoid(c, (1.75, 1.75, 0.9), p, head_off=0.15, group="orelha%d" % side)
        if rig._face_visible():
            rig.ellipsoid(add(c, (0, -0.2, 0.6)), (0.85, 0.85, 0.4), (pal["focinho"][1],) * 2, head_off=0.17, group="orelha%d" % side, shade=False)
    if rig._face_visible():                                     # focinho do urso na testa, dentes à mostra
        rig.ellipsoid((0, hy + r * 0.86, r * 0.86), (r * 0.5, r * 0.32, r * 0.5), (pal["focinho"][0],) * 2, head_off=0.24, group="focinho", shade=False)
        rig.ellipsoid((0, hy + r * 1.02, r * 1.24), (1.0, 0.62, 0.6), (pal["nariz"][0],) * 2, head_off=0.28, group="focinho", shade=False)
        for side in (-1, 1):
            rig.dots([(side * r * 0.56, hy + r * 1.02, r * 0.74)], pal["nariz"][0], head_off=0.27)
            a = (side * r * 0.36, hy + r * 0.64, r * 0.94)
            rig.poly([add(a, (-0.6, 0.2, 0)), add(a, (0.6, 0.2, 0)), add(a, (0, -1.25, 0))], (pal["dente"][0],) * 2, head_off=0.26, group="dente%d" % side, shade=False)


def pele_urso(rig, pose):
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    p = pal["pelo"]
    dome = rig.ellipsoid((0, hy + r * 0.34, -r * 0.14), (r * 1.2, r * 1.04, r * 1.14), p, head_off=0.02, group="urso")
    hairline(rig, dome, -0.5, 0.8, 0.84)
    for side in (-1, 1):
        a = (side * r * 1.0, hy + r * 0.1, 0.1)                # a pele desce dos dois lados do rosto
        curve(rig, a, add(a, (side * 0.4, -r * 0.6, 0)), add(a, (side * 0.1, -r * 1.25, 0.4)), (1.5, 1.7, 1.1), p, group="aba%d" % side, head_off=0.08)
    if rig.facing_cam((0, 0, -1)) > 0:                          # nas costas a pele desce inteira, com o rabo de tufos
        for x, L, w in ((-0.62, 2.2, 1.7), (0.62, 2.0, 1.7), (-0.24, 2.7, 1.8), (0.28, 2.55, 1.8)):
            a = (x * r, hy + r * 0.1, -r * 0.9)
            curve(rig, a, add(a, (0, -r * L * 0.5, -0.8)), add(a, (x, -r * L, 0), swing(rig, pose, 0.07, 1.0)), (w, w * 1.05, 0.7), (p[1 if x > 0.5 or x == -0.24 else 0],) * 2, group="urso", head_off=0.12)
    if rig._face_visible():
        risco(rig, [(-r * 0.66, hy - r * 0.62, r * 0.74), (r * 0.66, hy - r * 0.62, r * 0.74)], pal["tinta"][0], 0.42, head_off=0.12, group="tinta")      # faixa azul no rosto


def manta_pelo(rig, pose):
    o, col = rig.o, rig.o["pal"]["pelo"]
    y, (tx, _, tz) = o["shoulder"][1] + 0.5 + pose.get("bob", 0.0), o["torso"]
    for k in range(16):
        t = math.tau * k / 16
        s, c = math.sin(t), math.cos(t)
        over = rig.facing_cam((s, 0, c)) > 0
        rig.ellipsoid((s * tx * 1.12, y - 0.6 - 0.7 * (k % 2), c * tz * 1.1), (1.8, 1.55, 1.6), (col[k % 2],) * 2, bias=2.6 if over else -0.6, group="manta", shade=False)


# Aurino: tocado pelo Fluxo de luz. Aro que paira atrás da cabeça, touca branca e marcas acesas.
def aro(rig, pose):
    r, hy, pal, k = rig.o["head_r"], rig.head_c[1], rig.o["pal"], rig.o["peca"]
    sw = swing(rig, pose, 0.09, 1.2)
    c = add((0, hy + r * 0.34, 0), sw, (0, 0.3 * math.cos(pose.get("breath", 0.0)), 0))
    x, y = rig.P(c)
    tras = -4.0                                                 # sempre atrás da pessoa, de qualquer lado
    for j in range(12):                                         # raios: um comprido, um curto
        t = math.tau * j / 12
        d, (a, b) = (math.sin(t), math.cos(t)), (1.6, 2.12 if j % 3 == 0 else 1.84)
        if d[1] < -0.3:
            continue
        n = (d[1], -d[0])
        pts = [(d[0] * r * a * k + n[0] * 0.75, d[1] * r * a * k + n[1] * 0.75), (d[0] * r * b * k, d[1] * r * b * k), (d[0] * r * a * k - n[0] * 0.75, d[1] * r * a * k - n[1] * 0.75)]
        placa(rig, c, pts, (pal["aro"][1],), head_off=tras, group="aro")
    R = r * 1.66 * k
    ring = rig.ellipsoid(c, (R, R, R), (pal["aro"][0],) * 2, head_off=tras + 0.05, group="aro", shade=False)
    ring.rx = ring.ry = R
    ring.minus = ((x, y), R - 0.95, R - 0.95)


def touca(rig, pose):
    r, hy, pal, wd = rig.o["head_r"], rig.head_c[1], rig.o["pal"], hair_wind(pose)
    col = pal["touca"]
    cap = rig.ellipsoid((0, hy + r * 0.28, -r * 0.14), (r * 1.1, r * 0.98, r * 1.08), col, head_off=0.02, group="touca")
    hairline(rig, cap, -0.6, 0.8, 0.84)
    gola = rig.capsule((-r * 0.6, hy - r * 0.62, 0), (r * 0.6, hy - r * 0.62, 0), r * 0.42, (col[1],) * 2, group="gola")
    gola.depth = rig.head_depth - 0.03                          # pano por baixo do queixo
    for side in (-1, 1):                                        # panos retos que caem no ombro
        a, b = (side * r * 0.98, hy + r * 0.2, 0), add((side * r * 1.16, hy - r * 1.3, 0.3), mul(wd, 0.5))
        curve(rig, a, _lerp(a, b, 0.5), b, (1.2, 1.5, 1.45), col, group="pano%d" % side, head_off=0.08)
        rig.ellipsoid(b, (1.5, 0.7, 1.5), (pal["ouro"][0],) * 2, head_off=0.09, group="pano%d" % side, shade=False)
    if rig.facing_cam((0, 0, -1)) > 0:                          # atrás: um pano só, até o meio das costas
        w = r * 0.86
        pts = [(-w, hy + r * 0.2, -r), (w, hy + r * 0.2, -r), add((w * 1.1, hy - r * 1.7, -r), wd), add((-w * 1.1, hy - r * 1.7, -r), wd)]
        rig.poly(pts, (col[0],) * 2, head_off=0.1, group="cauda", shade=False)
        rig.poly([pts[3], pts[2], add(pts[2], (0, 1.1, 0)), add(pts[3], (0, 1.1, 0))], (pal["ouro"][0],) * 2, head_off=0.12, group="cauda", shade=False)
        for x in (-0.3, 0.32):
            risco(rig, [(x * w, hy - r * 0.2, -r), add((x * w * 1.2, hy - r * 1.35, -r), wd)], col[1], 0.36, head_off=0.13, group="cauda")
    if rig._face_visible():                                     # diadema com a gota de luz
        risco(rig, [(-r * 0.74, hy + r * 0.26, r * 0.7), (-r * 0.3, hy + r * 0.46, r * 0.9), (r * 0.3, hy + r * 0.46, r * 0.9), (r * 0.74, hy + r * 0.26, r * 0.7)], pal["ouro"][0], 0.42, head_off=0.2, group="diadema")
        rig.ellipsoid((0, hy + r * 0.5, r * 0.95), (0.85, 1.1, 0.6), (pal["aro"][0],) * 2, head_off=0.25, group="diadema", shade=False)


def tunica_ouro(rig, pose):
    """Faixa dourada no meio da túnica comprida."""
    pal, bob = rig.o["pal"], pose.get("bob", 0.0)
    if rig.facing_cam((0, 0, 1)) > 0:
        rig.poly([(-0.85, 7.0 + bob, 2.9), (0.85, 7.0 + bob, 2.9), (1.0, 0.9, 3.3), (-1.0, 0.9, 3.3)], (pal["ouro"][0],) * 2, bias=0.9, group="faixa", shade=False)


# Goblin: baixo e corcunda, narigudo e orelhudo. Orelha e nariz são maiores que a cabeça.
def orelhas_longas(rig, pose):
    """Orelha comprida e pontuda, para o lado e para trás; a ponta atrasa e balança com a passada."""
    r, hy, pal, k = rig.o["head_r"], rig.head_c[1], rig.o["pal"], rig.o["peca"]
    sw, front = swing(rig, pose, 0.06, 1.1), rig.facing_cam((0, 0, 1)) > 0
    skin = pal["skin"]
    for side in (-1, 1):
        perto = side * rig.facing_cam((1, 0, 0))                # a do lado de lá fica atrás da cabeça e não balança

        def pt(x, y):                                           # x a partir do lado da cabeça, y do olho
            return add((side * r * (0.8 + x * k), hy + r * y, -r * 0.95 * x * k), mul(sw, x * x * 0.8 * (perto > -0.3)))
        parts = [([(-0.05, 0.4), (0.6, 0.42), (1.55, 0.42), (1.5, 0.22), (0.9, -0.12), (0.3, -0.36), (-0.05, -0.4)], skin[0 if front else 1]),
                 ([(-0.05, 0.42), (0.6, 0.44), (1.55, 0.44), (0.7, 0.24), (-0.05, 0.2)], skin[2 if front else 0]),
                 ([(0.12, 0.12), (0.6, 0.2), (1.1, 0.2), (0.7, 0.0), (0.2, -0.18)], pal["orelha"][0])][:3 if front else 2]
        base = rig.head_depth + 0.1 * (1 if perto > 0.3 else -1)
        for j, (pts, col) in enumerate(parts):
            rig.poly([pt(x, y) for x, y in pts], (col, col), group="orelha%d" % side, shade=False).depth = base + j * 0.01


def nariz_longo(rig, pose):
    """Nariz comprido e grosso: sai do meio do rosto, passa dele e cai em gancho até a boca."""
    r, hy, pal, k = rig.o["head_r"], rig.head_c[1], rig.o["pal"], rig.o["peca"]
    if rig.facing_cam((0, 0, 1)) < -0.1:
        return
    a, b, c = (0, hy, r * 0.8), (0, hy + r * 0.1, r * (0.95 + 0.5 * k)), (0, hy - r * 0.05, r * (0.95 + 0.85 * k))
    luz, sombra = pal["skin"][2], pal["skin"][1]
    for d, w, col, off in ((0.4, 1.3, sombra, 0.3), (0.0, 0.85, pal["skin"][0], 0.32)):     # sombra só por baixo
        for p, q in ((a, b), (b, c)):
            rig.capsule(add(p, (0, -d, 0)), add(q, (0, -d, 0)), w, (col, col), head_off=off, group="nariz", shade=False)
    risco(rig, [add(a, (0, 0.45, 0.2)), add(b, (0, 0.45, 0))], luz, 0.4, head_off=0.36, group="nariz")


def boca_dente(rig, pose):
    """Sobrancelha caída para o meio e boca larga embaixo do nariz, com um dente de fora."""
    r, hy, pal, e = rig.o["head_r"], rig.head_c[1], rig.o["pal"], rig.o["eye_h"]
    if rig._face_visible():
        for side in (-1, 1):
            risco(rig, [(side * r * 0.66, hy + r * (e + 0.36), r * 0.76), (side * r * 0.26, hy + r * (e + 0.24), r * 0.94)], pal["skin"][1], 0.36, head_off=0.12, group="testa")
        risco(rig, [(-r * 0.44, hy - r * 0.56, r * 0.76), (r * 0.44, hy - r * 0.56, r * 0.76)], pal["boca"][0], 0.36, head_off=0.15, group="boca")
        rig.dots([(r * 0.4, hy - r * 0.44, r * 0.8)], pal["dente"][0], head_off=0.2)


def corcova(rig, pose):
    """Costas altas atrás do pescoço, com o colete por cima."""
    o, y = rig.o, rig.o["torso_y"] + pose.get("bob", 0.0)
    tx, ty, tz = o["torso"]
    rig.ellipsoid((0, y + ty * 0.45, -tz * 0.55), (tx * 0.86, ty * 0.62, tz * 0.75), o["pal"]["shirt"], bias=0.1, group="body")


POVOS = {
    "goblin": {
        "brejo": dict(skin=((142, 158, 74), (100, 120, 60), (178, 188, 98)), orelha=((176, 118, 88), (140, 90, 72)), 
                      boca=((58, 48, 40), (58, 48, 40)), dente=((240, 232, 208), (240, 232, 208)), shirt=((112, 74, 58), (84, 54, 46)),
                      saia=((158, 112, 72), (124, 86, 58)), pants=((142, 158, 74), (100, 120, 60)), boots=((108, 126, 62), (80, 98, 52)), belt=((124, 86, 58), (124, 86, 58)), eye=(236, 188, 44)),
    },
    "ribeirino": {
        "brejo": dict(skin=((68, 101, 92), (48, 70, 69)), belly=((212, 197, 142), (178, 157, 118)), boots=((48, 70, 69), (44, 64, 63)), gill=((199, 85, 94), (147, 84, 86)), mark=((226, 195, 101), (196, 164, 73)),
                      shirt=((187, 133, 91), (144, 102, 86)), pants=((106, 80, 68), (77, 52, 46)), eye=(55, 37, 33)),
    },
    "salino": {
        "recife": dict(skin=((62, 158, 163), (56, 112, 128)), belly=((236, 242, 246), (186, 202, 212)), boots=((56, 112, 128), (50, 73, 77)), fin=((226, 145, 85), (168, 106, 75)),
                       shirt=((62, 82, 106), (50, 57, 74)), pants=((219, 197, 135), (178, 157, 118)), eye=(35, 46, 48)),
    },
    "cauri": {
        "ferrugem": dict(skin=((75, 50, 42), (55, 37, 33)), shell=((171, 81, 36), (122, 64, 62)), rim=((226, 195, 101), (175, 125, 66)), horn=((233, 211, 146), (191, 173, 124)),
                         shirt=((219, 197, 135), (178, 157, 118)), pants=((167, 140, 97), (122, 105, 87)), eye=(251, 185, 84)),
    },
    "verdanos": {
        "bosque": dict(skin=((204, 186, 140), (167, 150, 90)), leaf=((70, 95, 62), (52, 83, 39)), leaf2=((52, 83, 39), (58, 86, 68)), mantle=((94, 113, 75), (70, 95, 62)), horn=((131, 96, 66), (100, 78, 67)),
                       shirt=((100, 78, 67), (71, 47, 40)), pants=((131, 96, 66), (100, 78, 67)), eye=(41, 36, 44)),
    },
    "ambaro": {
        "mel": dict(skin=((106, 80, 68), (77, 52, 46)), bark=((131, 96, 66), (100, 78, 67)), resin=((226, 145, 85), (171, 81, 36)), shine=((254, 199, 146), (254, 199, 146)), mark=((247, 184, 123), (203, 134, 84)), leaf=((70, 95, 62), (52, 83, 39)), leaf2=((52, 83, 39), (58, 86, 68)),
                    apron=((219, 197, 135), (191, 173, 124)), shirt=((61, 89, 87), (49, 72, 71)), pants=((75, 50, 42), (61, 41, 36)), boots=((71, 47, 40), (60, 42, 40)), eye=(251, 185, 84)),
    },
    "cinzento": {
        "cinza": dict(skin=((148, 156, 168), (110, 120, 134)), ear=((87, 64, 79), (70, 50, 62)), mask=((66, 72, 84), (55, 62, 77)), cape=((62, 53, 70), (47, 44, 63)),
                      shirt=((92, 98, 110), (66, 72, 84)), pants=((55, 62, 77), (40, 44, 58)), eye=(226, 195, 101)),
    },
    "glaciani": {
        "geleira": dict(skin=((186, 202, 212), (138, 150, 168)), ice=((223, 252, 254), (98, 186, 186)), deep=((56, 112, 128), (50, 73, 77)), fur=((238, 242, 246), (192, 199, 207)),
                        shirt=((62, 82, 106), (50, 57, 74)), pants=((66, 72, 84), (55, 62, 77)), eye=(38, 58, 69)),
    },
    "ferano": {
        "lobo": dict(skin=((121, 132, 147), (92, 98, 110)), muzzle=((214, 217, 221), (171, 177, 184)), ear=((164, 106, 92), (125, 86, 91)), tip=((66, 72, 84), (55, 62, 77)), cheek=((138, 150, 168), (121, 132, 147)),
                     nose=((55, 37, 33), (55, 37, 33)), chest=((214, 217, 221), (171, 177, 184)), shirt=((140, 51, 41), (97, 52, 49)), pants=((106, 80, 68), (77, 52, 46)), boots=((92, 98, 110), (66, 72, 84)), eye=(196, 164, 73)),
    },
    "lunari": {
        "lua": dict(skin=((72, 76, 105), (65, 55, 79)), mane=((214, 222, 230), (163, 172, 184)), moon=((245, 220, 149), (226, 195, 101)), mark=((245, 220, 149), (245, 220, 149)),
                    shirt=((82, 49, 89), (63, 45, 72)), pants=((63, 45, 72), (47, 44, 63)), eye=(100, 221, 227)),
    },
    "musgari": {
        "velho": dict(skin=((106, 80, 68), (77, 52, 46)), musgo=((112, 128, 58), (80, 98, 48)), broto=((163, 170, 82), (134, 144, 66)), chapeu=((187, 84, 68), (140, 58, 54)), talo=((235, 218, 180), (201, 182, 146)),
                      shirt=((88, 74, 56), (66, 54, 44)), pants=((92, 72, 60), (68, 50, 44)), boots=((80, 60, 52), (60, 44, 40)), eye=(251, 220, 120)),
    },
    "pedrino": {
        "granito": dict(skin=((112, 112, 118), (82, 82, 92)), rocha=((150, 148, 146), (108, 106, 112)), veio=((74, 72, 84), (62, 60, 72)), cristal=((196, 148, 214), (120, 78, 158)),
                        shirt=((126, 124, 128), (94, 92, 100)), saia=((122, 88, 62), (90, 64, 50)), pants=((84, 66, 56), (64, 48, 44)), boots=((134, 132, 134), (96, 94, 102)), eye=(222, 178, 240)),
    },
    "ignari": {
        "brasa": dict(skin=((92, 56, 56), (64, 40, 46)), fogo=((240, 140, 52), (200, 76, 42)), miolo=((255, 220, 120), (255, 220, 120)), fenda=((255, 160, 70), (255, 160, 70)),
                      shirt=((52, 48, 60), (40, 36, 48)), saia=((146, 110, 78), (112, 82, 64)), pants=((60, 54, 62), (46, 42, 52)), boots=((78, 62, 56), (58, 46, 44)), eye=(255, 206, 96)),
    },
    "ferrugem": {
        "chapa": dict(skin=((62, 70, 80), (46, 52, 62)), chapa=((132, 146, 150), (92, 106, 114)), oxido=((190, 104, 56), (140, 72, 48)), cano=((96, 88, 88), (64, 60, 66)), latao=((216, 176, 92), (166, 124, 66)),
                      shirt=((82, 66, 60), (62, 50, 50)), pants=((70, 60, 60), (52, 46, 50)), boots=((104, 116, 122), (74, 84, 92)), eye=(110, 226, 204), apron=((112, 78, 60), (84, 58, 50))),
    },
    "umbrali": {
        "fenda": dict(skin=((148, 138, 152), (112, 102, 122)), casco=((84, 74, 98), (58, 50, 74)), luz=((206, 170, 255), (246, 234, 255)), fenda=((222, 196, 255), (222, 196, 255)),
                      shirt=((70, 66, 72), (54, 50, 58)), scarf=((124, 98, 74), (94, 72, 60)), pano=((126, 100, 78), (96, 74, 62)), pants=((58, 54, 62), (44, 42, 50)), eye=(238, 226, 255)),
    },
    "velados": {
        "cinza": dict(skin=((166, 158, 160), (130, 122, 130)), veu=((196, 192, 204), (156, 152, 170)), barra=((112, 58, 78), (82, 42, 62)), disco=((74, 70, 92), (54, 50, 70)),
                      shirt=((92, 86, 104), (68, 62, 82)), pants=((60, 56, 72), (46, 42, 58)), belt=((114, 60, 80), (84, 44, 64)), eye=(196, 192, 204)),
    },
    "brennan": {
        "curtume": dict(skin=((206, 152, 112), (168, 116, 90)), couro=((134, 84, 52), (98, 60, 42)), lenco=((122, 44, 46), (88, 32, 40)), pena=((238, 226, 200), (198, 182, 158)), poncho=((174, 108, 62), (136, 80, 50)), costura=((232, 200, 128), (200, 166, 100)),
                        lona=((188, 172, 140), (150, 134, 110)), listra=((122, 70, 72), (122, 70, 72)), shirt=((84, 104, 104), (62, 80, 84)), pants=((96, 76, 62), (72, 56, 50)), boots=((82, 54, 42), (62, 42, 36)), eye=(52, 38, 40)),
    },
    "marechal": {
        "montanha": dict(skin=((214, 170, 146), (176, 130, 116)), pelo=((106, 82, 72), (80, 60, 56)), focinho=((150, 122, 100), (122, 96, 82)), nariz=((44, 36, 42), (44, 36, 42)), dente=((244, 236, 214), (244, 236, 214)), tinta=((74, 118, 164), (56, 90, 130)),
                         shirt=((122, 112, 98), (94, 84, 76)), saia=((130, 58, 52), (98, 44, 46)), pants=((74, 66, 66), (56, 50, 54)), boots=((90, 66, 56), (68, 50, 46)), eye=(54, 46, 58)),
    },
    "aurino": {
        "sol": dict(skin=((168, 118, 92), (128, 86, 76)), touca=((240, 236, 222), (204, 198, 192)), ouro=((214, 166, 74), (166, 120, 58)), aro=((255, 232, 138), (240, 196, 92)), marca=((255, 240, 170), (255, 240, 170)),
                    shirt=((228, 222, 208), (190, 184, 180)), pants=((186, 176, 164), (150, 140, 136)), belt=((216, 168, 76), (168, 122, 60)), boots=((142, 104, 72), (108, 78, 60)), eye=(255, 224, 130)),
    },
}
# Medidas: "alto" sobe quadril, tronco, ombro e cabeça juntos (perna mais comprida);
# "peca" = tamanho da crista, chifre, galhada, orelha, coroa ou lua.
POVO_PARTS = {      # as peças de cada povo, e o que muda no Rig
    "goblin": dict(head_r=4.2, head_y=11.5, torso_y=6.2, torso=(2.9, 2.4, 2.2), shoulder=(2.8, 7.6), leg_top=4.2, hip_x=1.45, leg_r=1.0, arm_r=1.0, arm_len=4.6, curva=10.0, eye_h=0.12,
                   extras=(corcova, saiote("saia", 10, topo=0.9, barra=3.0, ponta=0.9), orelhas_longas, boca_dente, nariz_longo)),
    "ribeirino": dict(head_r=4.5, arm_len=4.5, arm_r=1.15, leg_r=1.35, extras=(newt_tail, newt_gills, lambda rig, pose: face_mask(rig, "belly"), vest,
                      marks([("head", -0.3, 0.8, 0.45), ("head", 0.42, 0.72, 0.3), ("head", 0.1, 0.55, -0.85), ("head", -0.5, 0.2, -0.85), ("head", 0.45, -0.1, -0.88)], "mark", 0.8))),
    "salino": dict(head_r=4.5, arm_len=4.5, arm_r=1.15, leg_r=1.35, extras=(shark_tail, fin_ears, sail_fin, lambda rig, pose: face_mask(rig, "belly", -0.54, 0.34), vest)),
    "cauri": dict(head_r=4.6, peca=0.86, torso=(3.8, 3.2, 2.6), shoulder=(3.35, 9.6), arm_r=1.3, arm_len=4.4, hip_x=1.7, leg_r=1.5, extras=(beetle_shell, shell_plates, shell_dome, tres_chifres)),
    "verdanos": dict(head_r=4.5, alto=0.7, peca=0.82, arm_len=4.7, extras=(leaf_mantle, leaf_mane, antlers)),
    "ambaro": dict(head_r=4.6, arm_r=1.15, leg_r=1.35, extras=(apron, bark_shoulders, resin_hair)),
    "cinzento": dict(head_r=4.5, peca=0.88, arm_len=4.6, extras=(torn_cape, bat_ears, night_mask)),
    "glaciani": dict(head_r=4.6, alto=0.4, peca=0.85, torso=(3.7, 3.1, 2.5), shoulder=(3.2, 9.6), arm_r=1.2, arm_len=4.5, leg_r=1.4, hip_x=1.6, extras=(fur_collar, ice_shoulders, ice_cap, ice_crown)),
    "ferano": dict(head_r=4.5, arm_r=1.2, arm_len=4.6, extras=(beast_tail, beast_head, beast_ears, vest), lower=hock_legs, ear="point", eye_h=0.08, elem=CLAW),
    "lunari": dict(head_r=4.6, alto=0.4, peca=0.8, extras=(robe, silver_hair, moon_crest, marks([("body", -0.45, 0.25, 0.95), ("body", 0.45, -1.2, 1.1), ("body", -0.35, -1.7, 1.1)], "mark", 0.42))),
    "musgari": dict(head_r=4.5, arm_r=1.15, leg_r=1.35, arm_len=4.5, lower=pe_raiz, eye_h=-0.2, extras=(musgo_corpo, musgo_cabeca, cogumelos)),
    "pedrino": dict(head_r=4.5, alto=0.5, torso=(4.4, 3.5, 2.9), shoulder=(4.1, 9.8), arm_r=1.5, arm_len=4.9, leg_r=1.75, hip_x=1.9, extras=(saiote("saia", 10, barra=3.0), rocha_corpo, rocha_cabeca, cristais)),
    "ignari": dict(head_r=4.5, arm_r=1.15, arm_len=4.5, leg_r=1.3, extras=(saiote("saia"), brasa_cabeca, chama,
                   rachaduras("fenda", (((-0.86, 0.06, 0.6), (-0.6, -0.14, 0.86), (-0.7, -0.5, 0.74)), ((0.3, -0.94, 0.7), (0.4, -0.62, 0.84), (0.72, -0.5, 0.7)), ((-0.98, 0.0, -0.2), (-0.8, -0.4, -0.4)), ((0.98, -0.1, 0.0), (0.86, -0.5, -0.3))),
                              (((-0.5, 0.7, 0.8), (-0.1, 0.3, 1.02), (-0.3, -0.1, 1.0)), ((-0.1, 0.3, 1.02), (0.4, 0.2, 0.95)), ((0.4, 0.7, -0.8), (0.0, 0.3, -1.02), (0.3, -0.2, -0.98)))))),
    "ferrugem": dict(head_r=4.5, torso=(3.7, 3.2, 2.5), shoulder=(3.3, 9.6), arm_r=1.2, arm_len=4.5, leg_r=1.45, hip_x=1.65, eye_h=-0.16, extras=(canos, apron, chapas, cabeca_metal, engrenagens)),
    "umbrali": dict(head_r=4.5, arm_len=4.7, extras=(farrapo, casco_partido, cacos,
                    rachaduras("fenda", (((0.16, 0.42, 0.9), (0.02, 0.1, 0.98), (0.2, -0.12, 0.98), (0.0, -0.4, 0.95)), ((0.0, -0.4, 0.95), (-0.36, -0.6, 0.85)),                                          ((-0.5, 0.5, -0.9), (-0.1, 0.1, -1.1), (-0.3, -0.4, -0.95)), ((-0.1, 0.1, -1.1), (0.45, -0.1, -0.95)))))),
    "velados": dict(head_r=4.5, arm_len=4.6, extras=(robe, veu, bordado, disco)),
    "brennan": dict(head_r=4.6, arm_r=1.15, leg_r=1.35, extras=(fardo, poncho, lenco_couro, chapeu_couro)),
    "marechal": dict(head_r=4.8, alto=2.4, torso=(4.9, 3.9, 3.0), shoulder=(4.7, 9.9), arm_r=1.65, arm_len=5.4, leg_r=1.9, hip_x=2.1, extras=(saiote("saia", 12, barra=3.4), manta_pelo, pele_urso, cara_urso, faixa_braco("tinta", 0.62, 0.68, 0.08))),
    "aurino": dict(head_r=4.5, alto=0.3, arm_len=4.6, extras=(aro, robe, tunica_ouro, touca, faixa_braco("marca", 0.45, 0.52, 0.06),
                   rachaduras("marca", (((0.0, -0.5, 0.95), (0.0, -0.74, 0.85)),)))),
}
# Cores de cada traço que varia no indivíduo (a 1ª é a principal). Nenhuma delas pode
# aparecer em outro material da folha: é por elas que o jogo troca o tom.
TRACOS = {
    "ribeirino": {"pele": ("skin", "boots"), "cor_branquias": ("gill",), "olhos": ("eye",)},
    "salino": {"pele": ("skin", "boots"), "cor_crista": ("fin",), "olhos": ("eye",)},
    "cauri": {"pele": ("shell",), "olhos": ("eye",)},
    "verdanos": {"pele": ("skin",), "cor_folhas": ("leaf", "leaf2", "mantle"), "olhos": ("eye",)},
    "ambaro": {"pele": ("skin", "bark"), "cor_resina": ("resin", "shine", "mark"), "olhos": ("eye",)},
    "cinzento": {"pele": ("skin",), "olhos": ("eye",)},
    "glaciani": {"pele": ("skin",), "cor_crista": ("ice", "deep"), "olhos": ("eye",)},
    "ferano": {"pele": ("skin", "tip", "cheek", "boots"), "olhos": ("eye",)},
    "lunari": {"pele": ("skin",), "cor_cabelo": ("mane",), "olhos": ("eye",)},
    "vultari": {"pele": ("skin", "wing", "pants", "sleeve", "tip", "bar"), "cor_bico": ("beak", "leg", "boots"), "olhos": ("eye",)},
    "sibilantes": {"pele": ("skin", "mark"), "olhos": ("eye",)},
    "musgari": {"pele": ("skin", "boots"), "cor_musgo": ("musgo", "broto"), "cor_chapeu": ("chapeu",), "olhos": ("eye",)},
    "pedrino": {"pele": ("rocha", "skin", "shirt", "boots", "veio"), "cor_cristal": ("cristal",), "olhos": ("eye",)},
    "ignari": {"pele": ("skin",), "cor_fogo": ("fogo", "miolo", "fenda"), "olhos": ("eye",)},
    "ferrugem": {"pele": ("chapa", "skin", "boots"), "cor_oxido": ("oxido",), "olhos": ("eye",)},
    "umbrali": {"pele": ("skin", "casco"), "cor_luz": ("luz", "fenda"), "olhos": ("eye",)},
    "velados": {"pele": ("skin",), "cor_veu": ("veu",), "cor_barra": ("barra",)},
    "brennan": {"pele": ("skin",), "cor_couro": ("couro", "poncho"), "olhos": ("eye",)},
    "marechal": {"pele": ("skin",), "cor_pelo": ("pelo", "focinho"), "olhos": ("eye",)},
    "aurino": {"pele": ("skin",), "cor_luz": ("aro", "marca"), "olhos": ("eye",)},
}
BARE_ARMS = ("goblin", "ribeirino", "salino", "cauri", "ferano", "musgari", "pedrino", "ignari", "ferrugem", "marechal")         # colete: o braço mostra a pele


def povo(sid, look=None):
    def make(stage=1, element=None):
        looks = POVOS[sid]
        p = looks[look or next(iter(looks))]
        pal = dict({"boots": ramp((77, 52, 46), (60, 42, 40)), "belt": ramp((145, 124, 68), (110, 86, 52))}, **p)
        if sid in BARE_ARMS:
            pal["sleeve"] = pal["skin"]
        if "belly" in pal:
            pal["chest"] = pal["belly"]
        o = dict(Rig.DEFAULTS, peca=1.0, **MOLDE)
        o.update(POVO_PARTS[sid])
        up = o.pop("alto", 0.0)
        o.update(leg_top=o["leg_top"] + up, torso_y=o["torso_y"] + up, head_y=o["head_y"] + up, shoulder=(o["shoulder"][0], o["shoulder"][1] + up))
        return Rig(pal=pal, sid=sid, **o)
    return make


# Os outros animais dos feranos: mesmo corpo e roupa, outra cabeça, cauda e pelo. Pontos da
# cabeça em raios dela, como em estilos.py.
def cauda_bicho(n, seg, yaw, pitch, rad, aneis=(), ponta=99.0, cor="tip"):
    """Cauda de n elos; aneis = (de, até) na cor tip; de ponta em diante, a cor da ponta."""
    def fn(rig, pose):
        o, pal = rig.o, rig.o["pal"]
        root = (0, 5.0 + pose.get("bob", 0.0), -o["torso"][2] * 0.75)
        wag = 9 * math.cos(pose.get("breath", 0.0))
        pts = chain(rig, pose, root, n, seg, lambda k: yaw(k) + wag * k / n, pitch)
        bands = [b for a, z in aneis for b in ((99, 99, a, pal["tip"], False), (99, 99, z, pal["skin"], False))]
        rig.tube(pts, rad, pal["skin"], bias=-0.3, group="tail", bands=bands + [(99, 99, ponta, pal[cor], False)])
    return fn


def toco(cor, w=1.3, h=1.2, y=5.6):
    """Cauda curta: um tufo só; cor = parte de baixo."""
    def fn(rig, pose):
        o, pal = rig.o, rig.o["pal"]
        c = (0.5 * hip_sway(pose), y + pose.get("bob", 0.0), -o["torso"][2] * 1.05)
        rig.ellipsoid(c, (w, h, 1.1), pal["skin"], group="tail")
        rig.ellipsoid(add(c, (0, -0.55, -0.35)), (w * 0.75, h * 0.7, 0.9), pal[cor], group="tail")
    return fn


def focinho(alto, largo, comprido, nariz=0.4, y=-0.5):
    """Focinho de bicho e o nariz na ponta dele (meia largura em raios da cabeça)."""
    def fn(rig, pose):
        pal, r, hy = rig.o["pal"], rig.o["head_r"], rig.head_c[1]
        face_mask(rig, "cheek", -0.52, 0.32, 0.82)
        rig.ellipsoid((0, hy + r * y, r * 0.74), (r * largo, r * alto, r * comprido), pal["muzzle"], head_off=0.1, group="muzzle")
        if rig._face_visible():
            z = r * (0.74 + 0.82 * comprido)
            rig.capsule((-nariz, hy + r * (y + alto * 0.6), z), (nariz, hy + r * (y + alto * 0.6), z), 0.5, pal["nose"], head_off=0.3, group="nose", shade=False)
    return fn


def orelhas_cone(raiz, ponta, raio, corte=0.74):
    """Orelha em pé, em cone, com a ponta escura e o miolo; deita na corrida."""
    def fn(rig, pose):
        o, pal = rig.o, rig.o["pal"]
        r, hy = o["head_r"], rig.head_c[1]
        back = 0.035 * max(-10.0, min(26.0, pose.get("late", lambda s: pose)(0.05).get("lean", 0.0)))
        frente = rig.facing_cam((0, 0, 1)) > 0.05
        for s in (-1, 1):
            a = (s * r * raiz[0], hy + r * raiz[1], -0.1)
            b = (s * r * (ponta[0] + 0.1 * back), hy + r * (ponta[1] - 0.25 * back), -0.4 - r * 0.42 * back)
            for sh in rig.tube([a, _lerp(a, b, 0.5), b], [raio, raio * 0.7, 0.4], (pal["skin"][rig.facing_cam((0, 0, 1)) < 0],) * 2, group="ear%d" % s,
                               bands=[(99, 99, math.dist(a, b) * corte, pal["tip"], False)]):
                rig.on_head(sh, a, 0.2)
            if frente:
                q = _lerp(a, b, 0.2)
                rig.poly([add(q, (-s * raio * 0.4, 0, 0.8)), add(q, (s * raio * 0.55, -0.1, 0.8)), add(_lerp(a, b, 0.7), (0, 0, 0.6))],
                         pal["ear"], head_off=0.25, group="ear%d" % s, shade=False)
    return fn


def orelhas_folha(pts, raios):
    """Orelha comprida para o lado (cervo) ou caída (javali)."""
    def fn(rig, pose):
        pal, r, hy = rig.o["pal"], rig.o["head_r"], rig.head_c[1]
        sw = swing(rig, pose, 0.06, 0.6)
        for s in (-1, 1):
            q = [add((s * x * r, hy + y * r, z * r), mul(sw, i / 2)) for i, (x, y, z) in enumerate(pts)]
            curve(rig, *q, raios, (pal["skin"][rig.facing_cam((0, 0, 1)) < 0],) * 2, head_off=0.12, group="ear%d" % s)
            if rig._face_visible():
                rig.capsule(add(_lerp(q[0], q[1], 0.7), (0, -0.1, 0.7)), add(_lerp(q[1], q[2], 0.35), (0, -0.1, 0.7)), raios[1] * 0.42, (pal["ear"][0],) * 2, head_off=0.2, group="ear%d" % s, shade=False)
    return fn


def orelhas_redondas(rig, pose):
    pal, r, hy = rig.o["pal"], rig.o["head_r"], rig.head_c[1]
    for s in (-1, 1):
        c = add((s * r * 0.74, hy + r * 0.78, -0.3), swing(rig, pose, 0.05, 0.3))
        rig.ellipsoid(c, (1.6, 1.6, 0.8), pal["skin"], head_off=0.1, group="ear%d" % s)
        if rig.facing_cam((0, 0, 1)) > 0.05:
            rig.ellipsoid(add(c, (0, -0.15, 0.6)), (0.85, 0.85, 0.3), pal["ear"], head_off=0.15, group="ear%d" % s, shade=False)


def bochecha(y0, y1, x1, cor="skin"):
    """Tufo de pelo que sai da bochecha."""
    def fn(rig, pose):
        pal, r, hy = rig.o["pal"], rig.o["head_r"], rig.head_c[1]
        for s in (-1, 1):
            rig.poly([(s * r * 0.86, hy + r * y0, 0.1), (s * r * 0.5, hy + r * (y1 - 0.12), 0.6), (s * r * x1, hy + r * y1, -0.2)],
                     pal[cor], head_off=0.02, group="cheek%d" % s)
    return fn


def listras(linhas, larg=0.42):
    """Riscos do pelo na cabeça: cada linha é a -> b, na superfície."""
    def fn(rig, pose):
        r, hy, col = rig.o["head_r"], rig.head_c[1], rig.o["pal"]["tip"][0]
        for a, b in linhas:
            m = _norm(_lerp(a, b, 0.5))
            if rig.facing_cam(m) > 0.12:
                rig.capsule((a[0] * r, hy + a[1] * r, a[2] * r), (b[0] * r, hy + b[1] * r, b[2] * r), larg, (col, col), head_off=0.12, group="listra", shade=False)
    return fn


def galhos(rig, pose):
    """Galhada de osso do cervo macho: haste para trás e para cima, com duas pontas."""
    if rig.o.get("sem_galhada"):
        return
    pal, r, hy = rig.o["pal"], rig.o["head_r"], rig.head_c[1]
    for s in (-1, 1):
        q = lambda x, y, z: (s * x * r, hy + y * r, z * r)
        for a, b, c, w in ((q(0.36, 0.8, 0.0), q(0.95, 1.35, -0.3), q(0.72, 2.25, -0.2), (0.85, 0.75, 0.45)),
                           (q(0.6, 1.2, -0.15), q(0.55, 1.5, 0.2), q(0.36, 1.75, 0.35), (0.6, 0.55, 0.4)),
                           (q(0.84, 1.6, -0.25), q(1.1, 1.75, -0.25), q(1.28, 2.1, -0.25), (0.6, 0.55, 0.4))):
            curve(rig, a, b, c, w, pal["osso"], head_off=0.24, group="galho%d" % s)


def tromba(rig, pose):
    """Javali: focinho grosso que acaba em disco, com as presas para cima."""
    pal, r, hy = rig.o["pal"], rig.o["head_r"], rig.head_c[1]
    face_mask(rig, "cheek", -0.52, 0.32, 0.82)
    rig.capsule((0, hy - r * 0.42, r * 0.6), (0, hy - r * 0.46, r * 1.3), r * 0.36, pal["muzzle"], head_off=0.1, group="muzzle")
    if rig._face_visible():
        rig.ellipsoid((0, hy - r * 0.42, r * 1.62), (r * 0.42, r * 0.3, r * 0.14), pal["ear"], head_off=0.3, group="nose", shade=False)
        for s in (-1, 1):
            if rig.facing_cam((s * 0.35, 0, 0.94)) > 0.1:
                rig.dots([(s * r * 0.17, hy - r * 0.4, r * 1.78)], pal["nose"][0], head_off=0.4)
            curve(rig, (s * r * 0.34, hy - r * 0.66, r * 1.25), (s * r * 0.68, hy - r * 0.7, r * 1.3), (s * r * 0.62, hy - r * 0.2, r * 1.4), (0.6, 0.6, 0.4),
                  (pal["osso"][0],) * 2, head_off=0.34, group="presa%d" % s, shade=False)


def cerdas(rig, pose):
    """Crista de cerdas do javali, da testa à nuca."""
    pal, r, hy = rig.o["pal"], rig.o["head_r"], rig.head_c[1]
    sw = swing(rig, pose, 0.05, 0.5)
    for k in range(6):
        t = math.radians(-28 + 30 * k)
        a, b = [(0, hy + r * R * math.cos(t), -r * R * math.sin(t)) for R in (0.86, 1.5 - 0.06 * abs(k - 2))]
        curve(rig, a, _lerp(a, b, 0.5), add(b, (0, -0.2, -0.9), mul(sw, 0.7)), (1.25, 1.0, 0.35), (pal["tip"][k % 2],) * 2, head_off=0.1 - 0.01 * k, group="cerda%d" % k)


def lua_peito(rig, pose):
    """Meia-lua clara no peito do urso, no decote."""
    pal, (_, tyr, tz) = rig.o["pal"], rig.o["torso"]
    ty = rig.o["torso_y"] + pose.get("bob", 0.0)
    rig.capsule((-0.9, ty + tyr * 0.62, tz * 1.0), (0.9, ty + tyr * 0.62, tz * 1.0), 0.4, (pal["muzzle"][0],) * 2, bias=0.7, group="body", shade=False)


# animal: partes no lugar das do lobo e as cores do pelo (o lobo é o corpo comum)
BICHOS = {
    "felino": dict(extras=(cauda_bicho(8, 1.3, lambda k: -34 - 6 * k, lambda k: -50 + 24 * k, [0.8] * 8 + [0.6], ((3.4, 4.6), (6.0, 7.2)), 8.6),
                           bochecha(-0.05, -0.62, 1.16), focinho(0.28, 0.5, 0.42, 0.3, -0.46), orelhas_cone((0.64, 0.5), (0.98, 1.26), 1.9),
                           listras((((0.0, 0.94, 0.4), (0.0, 0.6, 0.8)), ((0.44, 0.84, 0.4), (0.4, 0.62, 0.68)), ((-0.44, 0.84, 0.4), (-0.4, 0.62, 0.68)),
                                    ((1.0, 0.1, 0.1), (0.9, 0.02, 0.5)), ((-1.0, 0.1, 0.1), (-0.9, 0.02, 0.5)), ((1.0, -0.26, 0.1), (0.9, -0.3, 0.45)), ((-1.0, -0.26, 0.1), (-0.9, -0.3, 0.45)),
                                    ((-0.5, 0.6, -0.78), (0.5, 0.6, -0.78)), ((-0.62, 0.22, -0.86), (0.62, 0.22, -0.86)), ((-0.5, -0.16, -0.92), (0.5, -0.16, -0.92))))),
                   pal=dict(skin=((206, 152, 84), (166, 112, 66)), tip=((96, 62, 52), (76, 48, 46)), cheek=((224, 180, 116), (206, 152, 84)), boots=((186, 132, 74), (146, 98, 60)),
                            muzzle=((244, 228, 200), (212, 186, 156)), chest=((244, 228, 200), (212, 186, 156)), ear=((196, 124, 108), (160, 96, 90)), nose=((150, 72, 70), (150, 72, 70)), eye=(70, 112, 72))),
    "cervo": dict(extras=(toco("muzzle", 1.15, 1.35, 6.0), focinho(0.27, 0.34, 0.8, 0.45), orelhas_folha(((0.72, 0.5, 0.0), (1.3, 0.5, 0.0), (1.8, 0.86, -0.1)), (0.8, 1.35, 0.3)), galhos,
                          marks([("head", -0.4, 0.86, -0.5), ("head", 0.35, 0.72, -0.72), ("head", 0.0, 0.42, -0.95), ("head", -0.5, 0.2, -0.88), ("head", 0.5, 0.08, -0.9)], "muzzle", 0.5)),
                  pal=dict(skin=((172, 112, 78), (134, 82, 64)), tip=((116, 74, 62), (92, 58, 54)), cheek=((192, 136, 98), (172, 112, 78)), boots=((66, 50, 50), (50, 38, 42)),
                           muzzle=((236, 218, 194), (200, 176, 156)), chest=((236, 218, 194), (200, 176, 156)), ear=((214, 158, 140), (176, 122, 112)), nose=((46, 34, 38), (46, 34, 38)),
                           osso=((222, 204, 168), (172, 148, 118)), eye=(48, 34, 38))),
    "javali": dict(extras=(cauda_bicho(5, 1.0, lambda k: -40 - 14 * k, lambda k: 10 - 26 * k, [0.55, 0.5, 0.5, 0.5, 0.95, 0.6], (), 3.7), tromba,
                           orelhas_folha(((0.7, 0.6, 0.0), (1.1, 1.05, 0.0), (1.42, 0.62, 0.15)), (1.1, 1.15, 0.35)), cerdas),
                   pal=dict(skin=((124, 104, 100), (94, 76, 78)), tip=((62, 48, 52), (48, 38, 44)), cheek=((142, 120, 112), (124, 104, 100)), boots=((58, 46, 50), (44, 36, 42)),
                            muzzle=((158, 134, 124), (124, 102, 98)), chest=((158, 134, 124), (124, 102, 98)), ear=((206, 146, 134), (166, 110, 106)), nose=((84, 48, 52), (84, 48, 52)),
                            osso=((244, 234, 208), (200, 184, 156)))),
    "urso": dict(extras=(toco("skin"), bochecha(0.1, -0.5, 1.14), focinho(0.38, 0.58, 0.55, 0.35, -0.5), orelhas_redondas, vest, lua_peito),
                 pal=dict(skin=((86, 66, 62), (64, 48, 50)), tip=((64, 48, 50), (52, 40, 44)), cheek=((104, 80, 72), (86, 66, 62)), boots=((66, 52, 52), (52, 41, 45)),
                          muzzle=((190, 154, 120), (152, 118, 96)), chest=((86, 66, 62), (64, 48, 50)), ear=((146, 108, 92), (114, 82, 74)), nose=((34, 26, 32), (34, 26, 32)))),
    "raposa": dict(extras=(cauda_bicho(7, 1.45, lambda k: -34 - 9 * k, lambda k: -46 + 20 * k, [0.8, 1.5, 2.2, 2.6, 2.65, 2.2, 1.5, 0.5], (), 7.3, "muzzle"),
                           bochecha(0.0, -0.74, 1.4, "muzzle"), focinho(0.24, 0.32, 0.86, 0.35, -0.5), orelhas_cone((0.62, 0.5), (1.02, 1.95), 2.15, 0.56)),
                   pal=dict(skin=((212, 116, 62), (170, 80, 54)), tip=((74, 48, 52), (58, 40, 46)), cheek=((248, 236, 218), (214, 194, 178)), boots=((78, 52, 54), (60, 42, 48)),
                            muzzle=((248, 236, 218), (214, 194, 178)), chest=((248, 236, 218), (214, 194, 178)), ear=((236, 200, 168), (196, 154, 132)), nose=((44, 32, 38), (44, 32, 38)), eye=(56, 38, 44))),
}


def bicho(qual, antes=None):
    """O ferano noutro animal: mesmo corpo, roupa e golpes; antes = ajuste do corpo (o feminino)."""
    def fn(rig):
        if antes:
            antes(rig)
        o, b = rig.o, BICHOS[qual]
        o["pal"] = dict(o["pal"], sleeve=b["pal"]["skin"], **b["pal"])
        o["extras"] = (*b["extras"], *(() if vest in b["extras"] else (vest,)))
        o["sem_galhada"] = antes is not None                    # só o macho tem
    return fn


# Roupas opcionais por espécie: cada uma muda o boneco e vira outra folha do corpo
# (id + "_" + roupa). Ver docs/ROUPAS_PASSOS.md.
def _outfit(kind, cloth=None, hide_hair=False, **extra):
    def fn(rig):
        o = rig.o
        pal = dict(o["pal"])
        c = cloth(pal) if cloth else pal["shirt"]
        if kind in ("capuz", "capuz_gorro"):
            pal["shirt"] = pal["sleeve"] = c
        g = {"kind": kind, "colors": c}
        if kind == "tunica_corda":
            pal.pop("belt", None)
        o["pal"] = pal
        o["garments"] = [g]
        o["extras"] = tuple(o["extras"]) + (garments,)
        o["cloth_amp"] = 1.8
        o.update(extra)
        if extra.get("hood_up"):  # bochecha nunca encosta no fundo: 1 px de pano ao lado
            o["post"] = tuple(o.get("post") or ()) + (lambda im: cheek_cloth(im, pal["skin"], c),)
        if hide_hair:
            o["hair_layer"] = False
    return fn


# ─── Mulheres e estilos de cabelo ────────────────────────────────────────────
# Corpo feminino = roupa "f..." do humano (dude_f, dude_f_vestido...): ombros,
# tronco e braços mais finos e cílio. Cada estilo de cabelo vira uma camada
# hair_<corpo>_<estilo>; rabo/coque femininos (sem risca) são "rabo_f"/"coque_f"
# nas folhas que servem aos dois sexos (mago).
HAIR_M = ("curto", "raspado", "careca", "moicano", "cacheado", "espetado", "longo_m", "rabo", "coque")
HAIR_F = ("curto", "longo", "chanel", "rabo", "coque", "trancas")
HAIR_F_ONLY = ("longo", "chanel", "trancas", "rabo_f", "coque_f")
FEM_CLOTH = {"vestido": ramp((150, 84, 84), (112, 60, 66), (178, 112, 104)),
             "saia": ramp((96, 84, 126), (72, 62, 98), (120, 108, 150))}


def _female(rig):
    rig.o.update(shoulder=(2.7, 9.5), torso=(3.15, 3.0, 2.2), arm_r=0.95, hip_x=1.35, lashes=True, female=True)


def _povo_f(rig):
    """Corpo feminino dos povos: mais estreito, e a peça da espécie maior."""
    o = rig.o
    slim = lambda v: (v[0] * 0.9,) + tuple(v[1:])
    o.update(shoulder=slim(o["shoulder"]), torso=(o["torso"][0] * 0.9, o["torso"][1], o["torso"][2] * 0.92), arm_r=o["arm_r"] * 0.9,
             hip_x=o["hip_x"] * 0.9, leg_r=o["leg_r"] * 0.94, peca=o["peca"] * 1.2)


def _fem_outfit(kind=None):
    def fn(rig):
        _female(rig)
        if kind is None:
            return
        if kind == "tunica":
            _outfit("tunica_corda")(rig)
            return
        o = rig.o
        pal = dict(o["pal"])
        col = FEM_CLOTH[kind]
        if kind == "vestido":        # corpete justo na cor do vestido, braços à mostra, faixa na cintura
            pal["shirt"] = col
            pal["sleeve"] = pal["skin"]
            pal["belt"] = ramp(col[1], col[1])
        o["pal"] = pal
        o["garments"] = [{"kind": kind, "colors": col}]
        o["extras"] = tuple(o["extras"]) + (garments,)
        o["cloth_amp"] = 1.8
        o["hand_bias"] = 2.0          # mãos por cima da saia
        o["arm_open"] = 9             # braços por fora da saia
        sh = pal["shirt"]             # sombra leve do braço no corpo
        o["arm_shadow"] = tuple(round(a * 0.6 + b * 0.4) for a, b in zip(sh[0], sh[1]))
    return fn


def hair_styles(sid, rig):
    if rig.o.get("female"):
        return HAIR_F
    if sid == "mage":
        return HAIR_M + HAIR_F_ONLY
    if sid == "dude":
        return HAIR_M
    return ()


def hair_style_fn(style):
    fem = style.endswith("_f")
    st = style[:-2] if fem else style

    def fn(rig, pose):
        o = rig.o
        saved = (o["hair_style"], o.get("fringe"), o.get("part"))
        female = fem or o.get("female") or st in ("longo", "chanel", "trancas")
        o["hair_style"] = "short" if st == "curto" else st
        o["fringe"] = st == "curto"
        o["part"] = not female
        try:
            draw_hair(rig, pose)
        finally:
            o["hair_style"], o["fringe"], o["part"] = saved
    return fn


OUTFITS = {
    "dude": {"tunica": _outfit("tunica_corda"), "f": _fem_outfit(), "f_tunica": _fem_outfit("tunica"),
             "f_vestido": _fem_outfit("vestido"), "f_saia": _fem_outfit("saia")},
    "mage": {"capuz": _outfit("capuz", hand_bias=2.0),
             "gorro": _outfit("capuz_gorro", hand_bias=2.0, hide_hair=True, hood_up=True)},
    **{sid: {"f": _povo_f} for sid in ("sibilantes", "vultari", *POVOS)},
}
OUTFITS["ferano"].update({k + b: bicho(b, f) for k, f in (("f_", _povo_f), ("", None)) for b in BICHOS})


# Regras de cada espécie (ver memória "species design"):
#   equip   — usa equipamento (armas, armadura, capacete, escudo)
#   magic   — "learn" aprende magias; "element" só a do seu elemento; None não usa
#   stages  — estágios de evolução; elements — a folha do corpo muda com o elemento
SPECIES = {
    "dude":   dict(make=human, equip=True, magic="learn", stages=1, elements=False, run=True),
    # keep_body: corpo ajustado à mão, nenhuma ferramenta regrava as folhas dele
    "anao":   dict(make=dwarf, equip=True, magic=None, stages=1, elements=False, run=True, keep_body=True),
    "mage":   dict(make=mage, equip=True, magic="learn", stages=3, elements=False, run=True),
    "fairy":  dict(make=fairy, equip=False, magic="element", stages=3, elements=True, so_dele=("natureza",), attack=pose_fairy_attack,
                   run="fly"),
    "dragon": dict(make=draco, equip=False, magic="element", stages=3, elements=True, run=True, attack=pose_claw, linhas={"run": (8, 16), "attack": (6, 12)},
                   poses={a: _draco_pose(a, f) for a, f in {"idle": lambda i, rig: pose_idle(i), "walk": pose_walk6, "run": pose_run8, "dash": pose_dash, "freia": pose_freia,
                                                            "attack": six(pose_claw), "cast": pose_sopro, "hurt": pose_hurt}.items()}),
    "sibilantes": dict(make=sibilante, equip=True, magic="learn", stages=1, elements=False, run=True,
                       poses={"walk": pose_slither6, "run": lambda i, rig: pose_slither_run6(i * 0.75), "attack": six(pose_strike)}),
    "vultari":    dict(make=vultari, equip=True, magic="learn", stages=1, elements=False, run=True,
                       poses={"run": lambda i, rig: pose_glide6(i * 0.75), "freia": pose_freia_asa, "attack": six(pose_talon)}),
    **{sid: dict(make=povo(sid), equip=True, magic="learn", stages=1, elements=False, run=True) for sid in POVOS},
}
# Peças de cada povo: só o que ele usa (data/world/especies.json e "peso" do ItemConfig), mais a ferramenta
with open(os.path.join(ROOT, "data/world/especies.json"), encoding="utf-8") as _f:
    _usa = {k: v["usa"] for k, v in json.load(_f)["especies"].items()}
with open(os.path.join(ROOT, "configs/ItemConfig.gd"), encoding="utf-8") as _f:
    _txt = _f.read()
_cabe = {art: v for v, art in re.findall(r'"kind": "(\w+)", "art": "(\w+)"', _txt)}       # arma: o tipo
_cabe.update(re.findall(r'"art": "(\w+)", "peso": "(\w+)"', _txt))                          # o resto: o peso
for _k, _it in ITEMS.items():
    _it["species"] += tuple(sid for sid in ("vultari", "sibilantes", *POVOS) if _it["slot"] == "tool" or _cabe[_k] in _usa.get(sid, {}).get(_it["slot"], ()))
SPECIES["ferano"]["poses"] = {"attack": six(pose_claw)}


def body_id(species, stage, element):
    spec = SPECIES[species]
    out = species
    if spec["stages"] > 1:
        out += "_%d" % stage
    if spec["elements"]:
        out += "_" + element
    return out


for _sid in ESPECIAL:
    SPECIES[_sid]["especial"] = pose_especial(_sid)


def pose_sopro_forte(i, rig):
    """Especial do draco: o sopro do feitiço com o corpo todo, asas abertas segurando o tranco."""
    p = pose_sopro((1, 4, 5, 6, 6, 7)[i], rig)
    return dict(_planta(dict(p, lean=(-8, -24, 4, 26, 22, 6)[i], bob=(-0.4, -0.6, -0.6, -1.6, -1.4, -0.4)[i], leg_l=(1.4, 2.4, 3.2, 4.2, 4.0, 1.8)[i], leg_r=(-1.2, -2.2, -2.6, -3.6, -3.4, -1.6)[i],
                         arm_l=((-10, 30), (-30, 60), (-40, 50), (-56, 56), (-50, 52), (-10, 26))[i], arm_r=((-10, 30), (-30, 60), (-40, 50), (-56, 56), (-50, 52), (-10, 26))[i])),
                flap=(10, 34, 18, -6, 0, 10)[i])


SPECIES["dragon"]["especial"] = pose_sopro_forte


def species_actions(spec):
    """(ação, quadros, fps, loop, pose) de cada linha da folha do corpo."""
    acts = [("idle", 2, 2, True, lambda i, rig: pose_idle(i)),
            ("walk", 4, 8, True, lambda i, rig: pose_walk(i))]
    if spec.get("run") == "fly":       # quem voa: voo rápido em vez de passada
        acts += [("run", 6, 12, True, pose_fly6), ("dash", 2, 12, False, pose_flydash), ("freia", 4, 15, False, pose_freia_voa)]
    elif spec.get("run"):              # humanoides refeitos: andar em 6 quadros
        acts[1] = ("walk", 6, 8, True, pose_walk6)
        acts += [("run", 6, 12, True, pose_run6), ("dash", 2, 12, False, pose_dash), ("freia", 4, 15, False, pose_freia)]
    if spec["equip"]:
        acts[2] = ("run", 8, 16, True, pose_run8)
        acts += [("attack", 6, 12, False, pose_punch),
                 ("attack_sword", 6, 12, False, pose_sword),
                 ("attack_dagger", 6, 16, False, pose_dagger),
                 ("attack_bow", 6, 10, False, pose_bow),
                 ("attack_staff", 6, 10, False, pose_staff)]
    else:
        acts.append(("attack", 4, 12, False, spec["attack"]))
    if spec["magic"]:
        acts.append(("cast", CAST_FRAMES, 12, False, pose_cast))
        if spec["equip"]:             # conjurar pelo cajado: feitiço um nível acima
            acts.append(("cast_staff", CAST_FRAMES, 12, False, pose_cast_staff))
    if spec["equip"]:                 # trabalho e nado: só humanoides
        acts += [("chop", 6, 10, False, pose_chop), ("plant", 4, 7, False, pose_plant)]
        acts += [("swim", 4, 6, True, pose_swim), ("swim_idle", 2, 3, True, pose_swim_idle)]
    acts.append(("hurt", 2, 10, False, pose_hurt))
    if "especial" in spec:
        acts.append(("especial", 6, 12, False, spec["especial"]))
    own = spec.get("poses", {})       # jeito próprio do povo: mesma linha, mesmos quadros, outra pose
    tempo = spec.get("linhas", {})     # quadros e fps próprios da linha: {ação: (quadros, fps)}
    return [(a, *tempo.get(a, (n, fps)), loop, own.get(a, fn)) for a, n, fps, loop, fn in acts]


# ─── Goblins ─────────────────────────────────────────────────────────────────
# Um corpo só (povo "goblin"); cada tipo é tamanho + roupa por cima + arma na mão.
def capa_cabeca(key, y=0.3, alto=0.78, corte=(-0.46, 0.95, 0.86)):
    """Capacete, capuz ou gorro: casca na cabeça com o rosto recortado; a orelha passa pelo lado."""
    def fn(rig, pose):
        r, hy = rig.o["head_r"], rig.head_c[1]
        cap = rig.ellipsoid((0, hy + r * y, -r * 0.1), (r * 1.06, r * alto, r * 1.06), rig.o["pal"][key], head_off=0.02, group="casca")
        hairline(rig, cap, *corte)
    return fn


def crista_ferro(rig, pose):
    """Nervura no meio do capacete e um amassado enferrujado."""
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    risco(rig, [(0, hy + r * 0.62, r * 0.86), (0, hy + r * 1.02, r * 0.3), (0, hy + r * 1.04, -r * 0.4), (0, hy + r * 0.6, -r * 1.02)], pal["rebite"][0], 0.45, head_off=0.12, group="crista")
    rig.dots([(r * 0.56, hy + r * 0.72, r * 0.6), (r * 0.7, hy + r * 0.72, r * 0.6), (-r * 0.4, hy + r * 0.8, -r * 0.8), (-r * 0.55, hy + r * 0.8, -r * 0.8)], pal["oxido"][0], head_off=0.14)


def ombreira(rig, pose):
    o, y = rig.o, pose.get("bob", 0.0)
    x = o["shoulder"][0]
    rig.ellipsoid((-x * 1.05, o["shoulder"][1] - 0.2 + y, 0), (x * 0.5, x * 0.42, x * 0.56), o["pal"]["ferro"], bias=2.4, group="ombreira")


def escudo(it):
    """Escudo na outra mão, por cima dela quando a face está virada para a câmera."""
    base = draw_shield(it)

    def fn(rig, pose):
        n = len(rig.out)
        base(rig, pose)
        for sh in rig.out[n:]:
            sh.depth += 2.4 * (rig.facing_cam((-0.55, 0.0, 0.85)) > 0)
    return fn


def aljava(rig, pose):
    """Aljava nas costas com penas de flecha, e a tira no peito."""
    o, pal, bob = rig.o, rig.o["pal"], pose.get("bob", 0.0)
    (tx, ty, tz), y = o["torso"], o["torso_y"] + bob
    a, b = (tx * 0.5, y - ty * 0.6, -tz * 1.25), (-tx * 0.75, y + ty * 1.05, -tz * 1.3)
    atras = 4.0 if rig.facing_cam((0, 0, -1)) > 0 else -0.4
    rig.capsule(a, b, 1.15, pal["aljava"], bias=atras, group="aljava")
    for k in (-0.6, 0.1, 0.8):
        p = add(b, (k * 0.9, 0.9, 0))
        rig.capsule(p, add(p, (-0.5, 1.1, 0)), 0.45, (pal["pena"][k > 0],) * 2, bias=atras - 0.1, group="pena", shade=False)
    rig.capsule((-tx * 0.8, y + ty * 0.75, tz * 0.4), (tx * 0.8, y - ty * 0.5, tz * 0.8), 0.55, (pal["aljava"][1],) * 2, bias=0.7, group="tira", shade=False)


def pena_gorro(rig, pose):
    r, hy, pal, sw = rig.o["head_r"], rig.head_c[1], rig.o["pal"], swing(rig, pose, 0.08, 1.4)
    a = (-r * 0.62, hy + r * 0.62, r * 0.1)
    curve(rig, a, add(a, (-0.5, r * 0.55, -r * 0.3)), add(a, (-0.6, r * 0.85, -r * 1.0), mul(sw, 1.6)), (0.6, 0.8, 0.4), pal["pena"], group="penac", head_off=0.2)


def venda(rig, pose):
    """Faixa escura na altura dos olhos."""
    face_mask(rig, "venda", 0.1, 0.27, 0.92)


def chapeu_torto(rig, pose):
    """Chapéu mole e pontudo de curandeiro ruim: aba e ponta que cai para trás."""
    r, hy, pal, sw = rig.o["head_r"], rig.head_c[1], rig.o["pal"], swing(rig, pose, 0.08, 1.2)
    col = pal["chapeu"]
    rig.ellipsoid((0, hy + r * 0.62, -r * 0.05), (r * 1.3, r * 0.26, r * 1.2), (col[1], col[1]), head_off=0.15, group="aba", shade=False)
    rig.ellipsoid((0, hy + r * 0.9, -r * 0.08), (r * 0.82, r * 0.5, r * 0.82), col, head_off=0.17, group="copa")
    a = (0, hy + r * 1.1, -r * 0.1)
    curve(rig, a, add(a, (r * 0.1, r * 0.75, -r * 0.2)), add(a, (r * 0.35, r * 0.62, -r * 1.1), mul(sw, 2.0)), (r * 0.6, r * 0.36, 0.45), col, group="copa", head_off=0.18)
    for x in (-0.55, 0.0, 0.55):
        rig.dots([(r * x, hy + r * 0.7, r * 0.9), (r * x + 0.6, hy + r * 0.7, r * 0.9)], pal["veneno"][0], head_off=0.3)


def frascos(rig, pose):
    """Frascos de veneno pendurados na cintura."""
    o, pal = rig.o, rig.o["pal"]
    (tx, ty, tz), y = o["torso"], o["torso_y"] - 1.5 + pose.get("bob", 0.0)
    for x, z in ((-0.62, 0.95), (0.1, 1.2), (0.75, 0.8), (-0.5, -1.1), (0.45, -1.1)):
        rig.ellipsoid((tx * x, y - 0.5, tz * z), (0.8, 0.9, 0.7), (pal["veneno"][0], pal["veneno"][1]), bias=1.6, group="frasco")
        rig.dots([(tx * x, y + 0.75, tz * z)], pal["rolha"][0], bias=1.7)


def chifres_osso(rig, pose):
    r, hy, pal, k = rig.o["head_r"], rig.head_c[1], rig.o["pal"], rig.o["peca"]
    for side in (-1, 1):
        a = (side * r * 0.62, hy + r * 0.78, 0)
        curve(rig, a, add(a, (side * r * 0.42 * k, r * 0.3, 0)), add(a, (side * r * 0.35 * k, r * 0.95, 0.4)), (1.1, 0.95, 0.45), pal["osso"], group="chifre%d" % side, head_off=0.1)


def pintura(rig, pose):
    """Risca de guerra: uma faixa de cada lado do rosto."""
    r, hy, col = rig.o["head_r"], rig.head_c[1], rig.o["pal"]["pintura"][0]
    if rig._face_visible():
        for side in (-1, 1):
            risco(rig, [(side * r * 0.62, hy - r * 0.12, r * 0.8), (side * r * 0.56, hy - r * 0.42, r * 0.82)], col, 0.42, head_off=0.14, group="pintura")


def coroa(rig, pose):
    """Coroa de ouro um pouco torta, com pontas e pedra na frente."""
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    y0, R, n = hy + r * 0.66, r * 0.8, 10
    at = lambda j, h: (math.sin(math.tau * j / n) * R, y0 + h + 0.3 * math.sin(math.tau * j / n), math.cos(math.tau * j / n) * R)
    rig.ellipsoid((0, y0 + r * 0.02, 0), (R * 0.9, r * 0.2, R * 0.9), (pal["ouro"][1],) * 2, head_off=0.12, group="forro", shade=False)
    for j in range(n):
        c = _lerp(at(j, 0), at(j + 1, 0), 0.5)
        frente = rig.facing_cam((c[0], 0, c[2])) > 0
        col = pal["ouro"][0 if frente else 1]
        rig.poly([at(j, 0), at(j + 1, 0), at(j + 1, r * 0.3), at(j + 0.5, r * 0.72), at(j, r * 0.3)], (col, col), head_off=0.2 if frente else 0.05, group="coroa", shade=False)
    rig.dots([(0, y0 + r * 0.2, R), (0, y0 + r * 0.2 + 0.7, R)], pal["pedra"][0], head_off=0.4)


def lanca(it):
    """Lança curta de ponta envenenada; a gota escorre dela."""
    def fn(rig, pose):
        rig.aims = ("blade",)
        hand, d = rig.hands[1], _norm(pose["blade"])
        rig.capsule(add(hand, mul(d, -3.2)), add(hand, mul(d, 5.4)), 0.5, it["grip"], bias=0.2, group="weapon")
        a, b = add(hand, mul(d, 5.2)), add(hand, mul(d, 8.2))
        rig.capsule(a, _lerp(a, b, 0.45), 0.85, it["blade"], bias=0.3, group="weapon")
        rig.capsule(_lerp(a, b, 0.45), b, 0.45, it["blade"], bias=0.3, group="weapon")
        rig.dots([add(_lerp(a, b, 0.2), (0, -1.2, 0))], it["blade"][0], bias=0.4)
        if pose.get("nuvem") is not None:                       # nuvem de veneno onde a ponta entra
            sparks(add(b, (0, 0, 0.6)), 7, 1.6 + 1.4 * pose["nuvem"], it["blade"][0], 11, rig)
            sparks(add(b, (0, 0, 0.6)), 4, 1.0 + 1.2 * pose["nuvem"], it["trail"][1], 12, rig)
    return fn


def machado_duplo(it):
    """Machado de duas lâminas, nas duas mãos (golpe do machado de lenhador)."""
    base = draw_tool(it)

    def fn(rig, pose):
        base(rig, dict(pose, chips=False))
        rig.aims = () if "maos" in pose else ("tool",)
        hand, d = rig.hands[pose.get("frente", 1)], rig.tool_dir(pose) if "maos" in pose else _norm(pose["tool"])
        (hx, hy), (tx, ty) = rig.P(hand), rig.P(add(hand, mul(d, 6.0)))
        n = math.hypot(tx - hx, ty - hy) or 1.0
        ux, uy = (tx - hx) / n, (ty - hy) / n
        for s in (1, -1):
            pts = [(tx + ux * a - uy * b * s, ty + uy * a + ux * b * s) for a, b in ((0.9, 0.2), (2.3, 3.4), (-2.3, 3.4), (-1.2, 0.2))]
            rig.out.append(Poly(pts, it["blade"], rig.depth(add(hand, mul(d, 6.0))) + 0.32, group="tool"))
    return fn


DE_PE = {"arm_r": (30, 35), "elbow_r": 35}                      # arma comprida em pé, longe do corpo (como o cajado)
LANCA_HOLD = (0.5, 1.0, 0.3)
LANCA_STEPS = [
    {"arm_r": (-10, 22), "arm_l": (20, 18), "blade": (0.25, 0.55, 0.8), "lean": -2, "leg_l": (0.5, 0), "leg_r": (-0.4, 0)},
    {"arm_r": (-32, 24), "arm_l": (35, 20), "blade": (0.1, 0.15, 1.0), "lean": -5, "leg_l": (0.8, 0), "leg_r": (-0.8, 0)},
    {"arm_r": (60, 6), "arm_l": (-10, 18), "blade": (0.02, 0.0, 1.0), "lean": 5, "leg_l": (1.8, 0), "leg_r": (-1.2, 0)},
    {"arm_r": (88, 2), "arm_l": (-25, 18), "blade": (0.0, -0.06, 1.0), "lean": 9, "leg_l": (2.2, 0), "leg_r": (-1.4, 0), "nuvem": 0},
    {"arm_r": (60, 6), "arm_l": (-10, 16), "blade": (0.05, 0.1, 1.0), "lean": 5, "leg_l": (1.6, 0), "leg_r": (-1.0, 0), "nuvem": 1},
]
MACHADO_HOLD = {"maos": (0.85, -0.6, 0.8), "tool": (0.45, 0.45, 0.45)}   # machado grande: sempre nas duas mãos
MACHADAO = [{k: v for k, v in s.items() if k != "chips"} for s in CHOP_STEPS[:-1]]
FERRO_VELHO = ramp((150, 146, 142), (108, 104, 108), (196, 194, 188))
_couro = lambda a, b: dict(shirt=ramp(a, tuple(c * 3 // 4 for c in a)), saia=ramp(b, tuple(c * 3 // 4 for c in b)), belt=ramp(tuple(c * 3 // 5 for c in b), tuple(c * 3 // 5 for c in b)))
# tipo: escala do corpo, golpe (linha da folha), o que segura fora do golpe, arma, peças e cores
GOBLINS = {
    "goblin_warrior": dict(escala=1.05, golpe="attack_sword", arma=draw_blade(dict(kind="sword", blade=FERRO_VELHO, guard=ramp((122, 84, 60), (92, 62, 48)), grip=DARK_WOOD, len=5.0, guard_w=1.1, trail=((168, 166, 160), (232, 230, 222)))),
                           extras=(capa_cabeca("ferro"), crista_ferro, ombreira, escudo(dict(style="round", size=0.85, rim=ramp((84, 60, 50), (62, 44, 40)), face=ramp((166, 116, 76), (126, 86, 60)), boss=FERRO_VELHO))),
                           pal=dict(_couro((96, 70, 62), (138, 92, 64)), ferro=FERRO_VELHO, rebite=ramp((176, 172, 164), (130, 126, 124)), oxido=ramp((176, 98, 58), (132, 74, 50)))),
    "goblin_hunter": dict(escala=1.0, golpe="attack_bow", arma=draw_bow(dict(kind="bow", wood=ramp((122, 80, 54), (90, 58, 44)), trail=((200, 190, 160), (255, 250, 230)))),
                          extras=(aljava, capa_cabeca("gorro", 0.42, 0.72, (-0.3, 0.98, 0.86)), pena_gorro),
                          pal=dict(_couro((92, 76, 60), (150, 116, 78)), gorro=ramp((132, 84, 56), (98, 62, 46)), aljava=ramp((108, 66, 48), (80, 48, 40)), pena=ramp((206, 84, 62), (238, 222, 190)))),
    "goblin_rogue": dict(escala=0.95, golpe="attack_dagger", arma=draw_blade(dict(kind="dagger", blade=STEEL, guard=ramp((70, 62, 78), (52, 46, 60)), grip=DARK_WOOD, len=4.4, width=0.5, guard_w=0.9, trail=((160, 196, 230), (245, 250, 255)))),
                         extras=(capa_cabeca("capuz", 0.24, 0.9, (-0.5, 0.86, 0.9)), venda, scarf),
                         pal=dict(_couro((66, 58, 74), (92, 78, 98)), capuz=ramp((78, 68, 90), (58, 50, 70)), venda=ramp((50, 44, 58), (50, 44, 58)), scarf=ramp((140, 58, 66), (104, 44, 54)))),
    "goblin_poison": dict(escala=1.0, golpe="attack", segura=dict(DE_PE, blade=LANCA_HOLD), passos=LANCA_STEPS, arma=lanca(dict(grip=ramp((132, 98, 70), (98, 72, 54)), blade=ramp((190, 104, 206), (132, 66, 158), (232, 170, 240)), trail=((190, 104, 206), (240, 200, 246)))),
                          extras=(frascos, chapeu_torto),
                          pal=dict(_couro((90, 74, 88), (116, 90, 102)), chapeu=ramp((104, 72, 108), (76, 52, 82)), veneno=ramp((190, 104, 206), (132, 66, 158)), rolha=ramp((206, 176, 130), (206, 176, 130)))),
    "goblin_barbarian": dict(escala=1.25, golpe="attack", segura=MACHADO_HOLD, passos=MACHADAO, arma=machado_duplo(dict(grip=ramp((124, 82, 58), (92, 60, 46)), blade=FERRO_VELHO)),
                             extras=(manta_pelo, chifres_osso, pintura),
                             pal=dict(_couro((100, 66, 54), (128, 70, 56)), pelo=ramp((122, 104, 92), (92, 76, 70)), osso=ramp((232, 220, 192), (188, 172, 146)), pintura=ramp((184, 62, 54), (184, 62, 54)))),
    "goblin_king": dict(escala=1.38, golpe="attack_staff", segura=DE_PE, passos=[pose_staff(i, None) for i in range(5)], arma=draw_staff(dict(kind="staff", wood=GOLD, orb=ramp((214, 64, 68), (150, 40, 54), (250, 160, 150)), trail=((220, 150, 60), (255, 236, 170)))),
                        extras=(torn_cape, fur_collar, coroa),
                        pal=dict(_couro((112, 54, 62), (170, 128, 70)), cape=ramp((150, 48, 56), (110, 36, 48)), fur=ramp((234, 226, 212), (196, 184, 172)), ouro=ramp((238, 196, 84), (190, 142, 60)), pedra=ramp((214, 64, 68), (150, 40, 54)))),
}
GOBLIN_TAM = ("head_r", "head_y", "torso", "torso_y", "shoulder", "leg_top", "hip_x", "leg_r", "arm_r", "arm_len")


def goblin(tipo):
    g = GOBLINS[tipo]

    def make(stage=1, element=None):
        rig, k = povo("goblin")(), g["escala"]
        o = rig.o
        o.update({m: tuple(v * k for v in o[m]) if isinstance(o[m], tuple) else o[m] * k for m in GOBLIN_TAM})
        o.update(sid=tipo, pal=dict(o["pal"], **g["pal"]), extras=tuple(o["extras"]) + g["extras"], shield_r=3.0 * k)
        return rig
    return make


def _goblin_poses(tipo):
    """Fora do golpe vale o andar do humano, com a arma como o goblin segura; "passos" são os
    cinco primeiros quadros do golpe próprio e o sexto é o parado."""
    g, spec = GOBLINS[tipo], dict(equip=True, magic=None, run=True)
    seg, passos = g.get("segura", {}), g.get("passos")
    out = {a: (lambda i, rig, fn=fn: {**fn(i, rig), **seg}) for a, _, _, _, fn in species_actions(spec)}
    if passos:
        out[g["golpe"]] = lambda i, rig: _with_prev([*passos, {**pose_idle(0), **seg}], i)
    return out


for _t in GOBLINS:
    SPECIES[_t] = dict(make=goblin(_t), equip=True, magic=None, stages=1, elements=False, run=True, poses=_goblin_poses(_t))


def decorate(pose, rig, action, i):
    """Detalhes por personagem: asas batendo, flutuar, cauda balançando, roupa solta."""
    o = rig.o
    if o.get("sid"):                 # povo com parte solta: cauda, penas, orelha, capuz
        pose.setdefault("late", late(rig, action, i))
        pose.setdefault("coil", COIL.get(action, 1.0))
        pose.setdefault("breath", math.pi * i if action.endswith("idle") else 0.0)
        pose.setdefault("cloth", cloth_motion(action, i))
    if o.get("garments"):
        lift, sway, flap, ph = cloth_motion(action, i)
        k = o.get("cloth_amp", 1.0)                 # força do movimento do tecido
        pose.setdefault("cloth", (lift * k, sway * k, flap * k, ph))
    if o["hover"]:
        pose.setdefault("hover_bob", [0.0, 0.8, 1.2, 0.6][i % 4] if action in ("idle", "walk") else 0.6)
        seq = [0, 28, 40, 18]
        pose.setdefault("flap", seq[i % 4])
        pose.setdefault("flap_prev", seq[(i - 1) % 4] if pose["flap"] == seq[i % 4] else pose["flap"])
        if action.startswith(GAIT):   # voando: pernas soltas, só balançam de leve (pêndulo)
            n = {"run": 6, "dash": 2, "idle": 2}.get(action, 4)
            sw = 0.3 * math.sin(2 * math.pi * i / n)
            back = {"run": 0.8, "dash": 0.8, "freia": -1.2}.get(action, 0.2)      # rápido: pernas ficam para trás; freando, passam à frente
            pose["leg_l"] = (-back + sw, 0.3)
            pose["leg_r"] = (-back - 0.2 - sw, 0.4)
            pose["knee_l"], pose["knee_r"] = 0.45 + 0.1 * sw, 0.35 - 0.1 * sw
            for k in ("arm_l", "arm_r"):  # braços quase parados: só um balanço curto
                if k in pose:
                    pose[k] = (pose[k][0] * 0.2, pose[k][1])
    return pose


# ─── Montagem das folhas ─────────────────────────────────────────────────────

def _diff(base, comp):
    """Só os pixels que a peça mudou (a camada vai por cima do corpo)."""
    from PIL import ImageChops
    chans = ImageChops.difference(base, comp).split()
    mask = chans[0]
    for ch in chans[1:]:
        mask = ImageChops.lighter(mask, ch)
    mask = mask.point(lambda v: 255 if v else 0)
    out = Image.new("RGBA", comp.size, (0, 0, 0, 0))
    out.paste(comp, (0, 0), mask)
    return out


GAIT = ("walk", "run", "dash", "freia", "swim", "idle")


HAND_BEHIND = ("right", "down_right", "up_left")   # vistas em que a mão da arma fica do lado de trás


def item_ahead(pose, trail=False):
    """Nas vistas HAND_BEHIND, o item que aponta para a frente fecha para dentro:
    abrindo para o lado da mão, na tela ele iria para trás. O recuo do golpe
    (item apontando para trás) fica como está; só o rastro que sai dele (trail)
    nasce em cima e à frente, senão atravessaria a cabeça. "ahead" = o que a
    própria pose troca nessas vistas (o soco)."""
    p = dict(pose)
    if "frente" in p:                   # já espelhado
        return p
    if "maos" in p:                     # cabo de duas mãos: a outra mão vai na frente, tudo espelhado
        (x, y, z), (a, b, c) = p["maos"], p["tool"]
        p.update(maos=(-x, y, z), tool=(-a, b, c), twist=-p.get("twist", 0), frente=-1,
                 prev=item_ahead(p.get("prev") or {}))
        return p
    p.update(p.pop("ahead", {}))
    for k in ("staff", "staff_to", "blade", "tool"):
        if k in p and (trail or p[k][2] > 0):
            p[k] = (-abs(p[k][0]), p[k][1], abs(p[k][2]))
    if p.get("prev"):
        p["prev"] = item_ahead(p["prev"], True)
    return p


def right_pose(pose, action):
    """Pose para desenhar a vista da DIREITA: renderiza a esquerda com o esqueleto
    espelhado (rig.mirror) e vira a imagem. Assim cada item fica sempre na mesma
    mão de verdade. As pernas trocam de lado; na marcha os braços também."""
    p = item_ahead(pose)
    keys = [("leg_l", "leg_r"), ("knee_l", "knee_r")]
    if action.startswith(GAIT):         # marcha: os braços balançam com as pernas
        keys += [("arm_l", "arm_r"), ("elbow_l", "elbow_r")]
    p.setdefault("staff", STAFF_HOLD_RIGHT)
    if "late" in p:                     # o corpo de um instante atrás também é espelhado
        p["late"] = lambda s, f=p["late"]: right_pose(f(s), action)
    if p.get("prev"):                   # o rastro (smear) parte do quadro anterior, também espelhado
        p["prev"] = right_pose(p["prev"], action)
    for a, b in keys:
        va, vb = p.pop(a, None), p.pop(b, None)
        if vb is not None:
            p[a] = vb
        if va is not None:
            p[b] = va
    return p


def row_action(row):
    """'attack_sword_down_left' -> 'attack_sword'."""
    for d in sorted(DIRS, key=len, reverse=True):
        if row.endswith("_" + d):
            return row[:-len(d) - 1]
    return row


DEATH_STEPS = ((0.3, 1), (0.6, 3), (0.9, 6))


def death_row(caidos, shirt):
    """A queda e, a partir do último quadro dela, o corpo se desfazendo na cor da roupa."""
    tint = tuple(min(255, c + 60) for c in (shirt[2] if len(shirt) > 2 else shirt[0]))
    return caidos + [dissolve(caidos[-1], f, rise, 5 + k, tint) for k, (f, rise) in enumerate(DEATH_STEPS)]


def _frames_for(rig, spec, layers, needs=None):
    """Renderiza todas as linhas. layers: nome -> função que desenha a peça
    (ou None para o corpo); needs: nome -> ações que a peça usa (as outras
    linhas ficam fora da folha dela). Devolve nome -> {linha: ([imgs], fps, loop)}."""
    out = {name: {} for name in layers}
    acts = species_actions(spec)
    needs = needs or {}

    flat = rig.o.get("flat")
    side = rig.o.get("side_diag")

    def one(action, ang, pose, side_view=False, mirror=False):
        rig.side_view = side_view
        rig.mirror = mirror
        body_shapes = rig.build(ang, pose)
        if flat:
            for sh in body_shapes:
                sh.outline = False
        body = render(body_shapes)
        if rig.o.get("hair_front"):   # fada: cabelo por cima das asas
            body = hair_front(body_shapes, body, rig)
        raw = body                    # as peças comparam com o corpo sem o ajuste de ombro
        if rig.o.get("round_shoulder"):
            body = round_shoulders(body.copy(), rig.o["pal"])
        if rig.o.get("post"):         # sombras feitas no pixel (pescoço, chifres...)
            body = body.copy()
            for fx in rig.o["post"]:
                body = fx(body)
        imgs = {}
        for name, fn in layers.items():
            if name in needs and action not in needs[name] and action != "death":
                img = None
            elif fn is None:
                img = body
            else:
                extra = rig.draw(fn, pose)
                if flat:
                    for sh in extra:
                        sh.outline = False
                img = _diff(raw, render(body_shapes + extra)) if extra else None
                if name.startswith("hair") and img is not None:      # 1 px de sombra do cabelo no rosto
                    img = hair_shadow(raw, img, rig.o["pal"]["skin"])
            if img is not None and pose.get("flash"):
                img = white_flash(img)
            imgs[name] = img
        return imgs

    for action, n, fps, loop, fn in acts:
        left = None
        for dname, ang in DIRS.items():
            row = f"{action}_{dname}"
            if side and dname == "left":
                frames = left = [one(action, DIRS["down_left"], decorate(fn(i, rig), rig, action, i), True)
                                 for i in range(n)]
            elif side and dname == "right":
                frames = [{k: (im.transpose(Image.FLIP_LEFT_RIGHT) if im is not None else None)
                           for k, im in one(action, DIRS["down_left"], right_pose(decorate(fn(i, rig), rig, action, i),
                                                                                   action), True, True).items()}
                          for i in range(n)]
                rig.mirror = False
            else:
                turn = item_ahead if dname in HAND_BEHIND else dict
                frames = [one(action, ang, turn(decorate(fn(i, rig), rig, action, i))) for i in range(n)]
            hair = [k for k in layers if k.startswith("hair")]
            if dname == "down_right" and hair:      # franja para o lado do rosto (ver draw_hair)
                for i, f in enumerate(frames):
                    turned = one(action, DIRS["down_left"], right_pose(decorate(fn(i, rig), rig, action, i), action), False, True)
                    f.update({k: turned[k] and turned[k].transpose(Image.FLIP_LEFT_RIGHT) for k in hair})
                rig.mirror = False
            for name in layers:
                if name in needs and action not in needs[name]:
                    continue
                imgs = [f[name] for f in frames]
                if any(im is not None and im.getbbox() for im in imgs):
                    out[name][row] = ([im or Image.new("RGBA", (CANVAS_PX, CANVAS_PX)) for im in imgs], fps, loop)
    # morte: cai de lado e se desfaz em partículas (como o ogro)
    frames = [one("death", DIRS["down"], decorate(pose_death(i, rig), rig, "death", i)) for i in range(3)]
    for name in layers:
        base = death_row([f[name] or Image.new("RGBA", (CANVAS_PX, CANVAS_PX)) for f in frames], rig.o["pal"]["shirt"])
        if any(im.getbbox() for im in base):
            out[name]["death"] = (base, 8, False)
    return out


def _bbox(sheets):
    box = None
    for rows in sheets:
        for imgs, _, _ in rows.values():
            for im in imgs:
                bb = im.getbbox()
                if bb:
                    box = bb if box is None else (min(box[0], bb[0]), min(box[1], bb[1]),
                                                  max(box[2], bb[2]), max(box[3], bb[3]))
    return box


def timing(row, frames):
    """O que a linha tem além de quadros e fps: tempo de cada quadro e quadro do acerto (TIMING)."""
    t = TIMING.get(row_action(row), {})
    return {"times": list(t["times"]), "hit": t["hit"]} if t and t["frames"] == frames else {}


def _write(out_id, folder, rows, box, meta, preview=False, ritmos={}):
    x0, y0, x1, y1 = box
    cw, ch = (x1 - x0) * SCALE, (y1 - y0) * SCALE
    anchor = ((FOOT_PX[0] - x0) * SCALE, (FOOT_PX[1] - y0) * SCALE)
    names = list(rows.keys())
    cols = max(len(v[0]) for v in rows.values())
    sheet = Image.new("RGBA", (cw * cols, ch * len(names)), (0, 0, 0, 0))
    anims = {}
    for r, name in enumerate(names):
        imgs, fps, loop = rows[name]
        for c, im in enumerate(imgs):
            cell = im.crop((x0, y0, x1, y1)).resize((cw, ch), Image.Resampling.NEAREST)
            sheet.alpha_composite(cell, (c * cw, r * ch))
        anims[name] = {"row": r, "frames": len(imgs), "fps": fps, "loop": loop, **(ritmos.get(name) or timing(name, len(imgs)))}
    d = os.path.join(OUT_DIR, folder) if folder else OUT_DIR
    os.makedirs(d, exist_ok=True)
    sheet.save(os.path.join(d, f"{out_id}.png"), optimize=True)
    manifest = {"id": out_id, "cell": [cw, ch], "anchor": list(anchor), "anims": anims,
                "generated_by": "tools/sprites/chibi.py"}
    manifest.update(meta)
    with open(os.path.join(d, f"{out_id}.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    if preview:
        _preview(out_id, sheet, names, cw, ch, anchor, {n: v[0] for n, v in rows.items()})
    return sheet, cw, ch, anchor


def cast_from(rig, spec):
    """{"cast_height"}: de que altura (px do chão) sai a magia de quem não a solta das mãos (o["boca"])."""
    if "boca" not in rig.o:
        return {}
    rig.side_view = True
    pose = {a: f for a, _, _, _, f in species_actions(spec)}["cast"](CAST_RELEASE, rig)
    rig.build(DIRS["down_left"], decorate(pose, rig, "cast", CAST_RELEASE))
    return {"cast_height": FOOT_PX[1] - _out_px(rig.P(rig.o["boca"](rig)))[1]}


def build_species(sid):
    """Corpo de cada estágio/elemento + uma folha por item e por efeito de magia.
    Todas as folhas da espécie usam a mesma célula, então se encaixam."""
    spec = SPECIES[sid]
    stages = spec.get("built_stages") or range(1, spec["stages"] + 1)
    elements = elementos(sid)
    outfits = [None] + list(OUTFITS.get(sid, {}))
    bodies = {}
    for st in stages:
        for el in elements:
            for of in outfits:
                rig = spec["make"](st, el) if el else spec["make"](st)
                if of:
                    OUTFITS[sid][of](rig)
                layers = {"body": None}
                if rig.o.get("hair_layer"):
                    layers["hair"] = draw_hair
                    for stl in hair_styles(sid, rig):
                        layers["hair:" + stl] = hair_style_fn(stl)
                bid = body_id(sid, st, el) + ("_" + of if of else "")
                bodies[bid] = (rig, _frames_for(rig, spec, layers))
    # peças e efeitos são desenhados no primeiro estágio (as proporções não mudam no mago;
    # dragão e fada não equipam nada)
    ref_rig = spec["make"](1) if not spec["elements"] else None
    layers = {}
    if spec["equip"]:
        for key, it in ITEMS.items():
            if sid in it["species"]:
                layers["item:" + key] = it["draw"]
    if spec["magic"] and spec["equip"]:
        for el in COMUNS:
            layers["fx:" + el] = cast_glow(el)
    all_acts = [a for a, *_ in species_actions(spec)]
    needs = {n: set(item_actions(ITEMS[n[5:]], all_acts)) for n in layers if n.startswith("item:")}
    needs.update({n: {"cast", "cast_staff"} for n in layers if n.startswith("fx:")})
    extra = _frames_for(ref_rig, spec, layers, needs) if layers else {}
    box = _bbox([rows for _, layers in bodies.values() for rows in layers.values()] + list(extra.values()))
    x0, y0, x1, y1 = box
    half = max(FOOT_PX[0] - x0, x1 - FOOT_PX[0]) + 1
    box = (FOOT_PX[0] - half, y0, FOOT_PX[0] + half, max(y1, FOOT_PX[1] + 1))

    out = []
    for bid, (rig, layers) in bodies.items():
        rows = layers["body"]
        if "hair" in layers:
            _write(f"hair_{bid}", "equip", layers["hair"], box, {"species": sid, "kind": "hair"})
        for name, hrows in layers.items():
            if name.startswith("hair:") and hrows:
                _write(f"hair_{bid}_{name[5:]}", "equip", hrows, box,
                       {"species": sid, "kind": "hair", "style": name[5:]})
        idle = rows["idle_down"][0][0].getbbox()
        body_h = (FOOT_PX[1] - idle[1]) * SCALE
        st = int(bid.split("_")[1]) if spec["stages"] > 1 else 1
        outfit = next((of for of in OUTFITS.get(sid, {}) if bid.endswith("_" + of)), "")
        _, cw, ch, _ = _write(bid, "", rows, box, {
            "species": sid, "stage": st, "body_height": body_h, "kind": "body", "outfit": outfit, **cast_from(rig, spec)},
            preview=bid in (sid, sid + "_1", sid + "_3", sid + "_1_fogo", sid + "_3_agua"))
        out.append((bid, cw, ch, body_h))
    for name, rows in extra.items():
        kind, key = name.split(":")
        if kind == "item":
            it = ITEMS[key]
            _write(f"{key}_{sid}", "equip", rows, box, {"species": sid, "item": key, "slot": it["slot"],
                                                         "kind": "item", "weapon_kind": it["kind"],
                                                         "hides_hair": it["slot"] == "helmet" and not it.get("keeps_hair")})
        else:
            _write(f"cast_{key}_{sid}", "fx", rows, box, {"species": sid, "element": key, "kind": "fx"})
    return out, len(extra)


# ─── Ícones dos itens ────────────────────────────────────────────────────────

def item_icon(it):
    """Ícone 16x16 (salvo em 32x32) feito com as cores do próprio item."""
    def C(a, b, r, col, d=0.0, **kw):
        return Capsule(a, b, r, col, d, **kw)
    k = it["kind"]
    if k == "tool":
        sh = [C((3.5, 13), (11, 4), 0.7, it["grip"], 0), Poly([(9.5, 3), (13.5, 3.5), (12.5, 8), (10.5, 6)], it["blade"], 1)]
    elif k == "sword" and it.get("shape") == "axe":
        sh = [C((3.5, 13), (11, 4), 0.7, it["grip"], 0), Poly([(9, 3), (14, 4), (13, 10), (10, 7)], it["blade"], 1)]
    elif k in ("sword", "dagger"):
        L = 1.0 if k == "sword" else 0.6
        tip = (6 + 6.5 * L, 10 - 6.5 * L)
        sh = [C((4, 12), (5.5, 10.5), 0.7, it["grip"], 0), C((3.5, 9.5), (6.5, 12.5), 0.6, it["guard"], 1),
              C((6, 10), tip, 0.8 if k == "sword" else 0.7, it["blade"], 2)]
    elif k == "bow":
        pts = [(4 + 6 * math.sin(t * math.pi) * 0.9, 2 + 12 * t) for t in [j / 8 for j in range(9)]]
        sh = [C(pts[j], pts[j + 1], 0.7, it["wood"], 0, group="b") for j in range(8)]
        sh.append(Dots([(4, 2 + j * 1.5) for j in range(9)], it.get("string", (232, 224, 204)), 1))
    elif k == "staff":
        sh = [C((3.5, 13.5), (11, 4.5), 0.7, it["wood"], 0)]
        if it.get("shape") == "crystal":
            sh.append(Poly([(12.5, 0.5), (14, 3.5), (11.5, 6.5), (10, 3.5)], it["orb"], 1))
        else:
            sh.append(Ellipse((11.6, 3.8), 2.4, 2.4, it["orb"], 1))
    elif k == "armor":
        sh = [Ellipse((8, 9), 5, 5.5, it["color"], 0), Ellipse((3.5, 5.5), 2, 1.6, it["color"], 1),
              Ellipse((12.5, 5.5), 2, 1.6, it["color"], 1), C((4, 11), (12, 11), 0.6, it["trim"], 2, outline=False)]
    elif k == "helmet":
        if it["style"] == "hat":
            sh = [Ellipse((8, 11), 6.5, 1.8, it["color"], 0), Poly([(4, 11), (12, 11), (9, 1)], it["color"], 1),
                  C((4.8, 10), (11.2, 10), 0.6, it["trim"], 2, outline=False)]
        else:
            sh = [Ellipse((8, 8.5), 5.8, 5.5, it["color"], 0, group="h"),
                  Dots([(4, 9), (5, 9), (6, 9), (10, 9), (11, 9), (12, 9), (4, 10), (12, 10)], OUTLINE, 1),
                  C((8, 7.5), (8, 12.5), 0.55, it["color"], 2, outline=False)]
            if it["style"] == "horned":
                sh += [C((3, 6), (1.5, 2), 0.7, it["horn"], 3), C((13, 6), (14.5, 2), 0.7, it["horn"], 3)]
            if it.get("crest"):
                sh.append(C((8, 3), (8, 1.5), 1.0, it["crest"], 3))
    elif k == "shield":
        if it["style"] == "heater":
            sh = [Poly([(2, 2), (14, 2), (14, 8), (8, 15), (2, 8)], it["rim"], 0, group="s"),
                  Poly([(3.5, 3.5), (12.5, 3.5), (12.5, 8), (8, 13), (3.5, 8)], it["face"], 1, group="s")]
        else:
            sh = [Ellipse((8, 8), 6, 6.5, it["rim"], 0, group="s"), Ellipse((8, 8), 4.6, 5, it["face"], 1, group="s"),
                  Ellipse((8, 8), 1.2, 1.2, it.get("boss", GOLD), 2, outline=False)]
    img = render(sh, size=16, res=1)
    return img.resize((32, 32), Image.Resampling.NEAREST)


def item_icons():
    d = os.path.join(OUT_DIR, "..", "items", "equip")
    os.makedirs(d, exist_ok=True)
    for key, it in ITEMS.items():
        item_icon(it).save(os.path.join(d, f"{key}.png"))
    fist = render([Ellipse((8, 9), 4.2, 3.6, SKIN, 0),
                   Capsule((5, 7), (11, 7), 0.6, ramp((200, 140, 104), (170, 110, 84)), 1, outline=False)], size=16, res=1)
    fist.resize((32, 32), Image.Resampling.NEAREST).save(os.path.join(d, "punho.png"))
    print(f"ícones: {len(ITEMS)} itens + punho -> images/items/equip/")


# ─── Magias (projéteis por elemento) ─────────────────────────────────────────
# Arte apontando para a DIREITA; o jogo gira para a direção do lançamento.

SPELL_CELL = (28, 18)


SPELL_TIER_K = {1: 1.0, 2: 1.35}     # tamanho do feitiço por nível


def _spell_frame(element, anim, i, tier=1):
    outer, mid, core = ELEMENTS[element]
    W, H = SPELL_CELL
    cx, cy = 18, H // 2
    sh = []
    if tier >= 2 and anim == "fly":   # nível 2: aura girando e rastro de faíscas
        sh.append(Dots([(cx + math.cos(i * 0.8 + k * math.tau / 7) * 6.2, cy + math.sin(i * 0.8 + k * math.tau / 7) * 5.2)
                        for k in range(7)], core, 4))
        sh.append(Dots([(cx - 9 - k * 2.2, cy + math.sin(i + k) * 2.5) for k in range(5)], mid, -1))
    rnd = random.Random(hash((element, anim, i)) & 0xffff)
    if anim == "fly":
        if element == "fogo":
            for k in range(4):        # cauda de chamas
                x = cx - 3 - k * 2.6
                r = 2.6 - k * 0.5
                sh.append(Ellipse((x, cy + rnd.uniform(-0.8, 0.8)), r * 1.3, r, ramp(outer, outer), k * 0.01,
                                  outline=False, shade=False))
            sh += [Ellipse((cx, cy), 4.0, 3.6, ramp(outer, outer), 1, outline=False, shade=False),
                   Ellipse((cx + 0.6, cy), 2.8, 2.5, ramp(mid, mid), 2, outline=False, shade=False),
                   Ellipse((cx + 1.2, cy - 0.3), 1.4, 1.3, ramp(core, core), 3, outline=False, shade=False)]
        elif element == "agua":
            sh += [Ellipse((cx, cy), 4.0, 3.8, ramp(mid, outer, core), 1, group="b"),
                   Dots([(cx + 1.2, cy - 1.6), (cx + 2.0, cy - 1.0)], core, 2)]
            sh.append(Dots([(cx - 6 - k * 2.5 + rnd.uniform(-1, 1), cy + rnd.uniform(-2.5, 2.5)) for k in range(5)],
                           mid, 0))
        elif element == "terra":
            a0 = i * math.pi / 4
            pts = [(cx + math.cos(a0 + j * math.tau / 6) * r, cy + math.sin(a0 + j * math.tau / 6) * r * 0.9)
                   for j, r in enumerate((4.0, 3.2, 3.8, 3.0, 3.9, 3.4))]
            sh += [Poly(pts, ramp(mid, outer, core), 1)]
            sh.append(Dots([(cx - 6 - k * 2 + rnd.uniform(-1, 1), cy + rnd.uniform(-2, 2)) for k in range(6)],
                           outer, 0))
        else:  # ar: lâmina de vento em meia-lua
            cmap = {}
            for py in range(H):
                for px in range(W):
                    d1 = math.hypot((px + 0.5 - (cx - 3)) / 7.0, (py + 0.5 - cy) / 6.0)
                    d2 = math.hypot((px + 0.5 - (cx - 5.5)) / 6.4, (py + 0.5 - cy) / 5.4)
                    if d1 <= 1.0 and d2 > 1.0 and px + 0.5 > cx - 3:
                        cmap[(px, py)] = core if d1 > 0.86 else mid
            sh.append(Pix(cmap, 1))
            cmap2 = {}
            for k in range(3):
                y = cy - 3 + k * 3 + (i % 2)
                _line(cmap2, cx - 12 + k, y, 1, 0, 5 + k, outer)
            sh.append(Pix(cmap2, 0))
    else:   # hit: estouro que cresce e some
        r = [2.5, 4.5, 6.0, 6.5, 5.5][i]
        cols = [core, mid, outer, outer, outer][i]
        cx = W // 2
        if i < 3:
            sh.append(Ellipse((cx, cy), r, r * 0.8, ramp(cols, cols), 0, outline=False, shade=False))
        if i >= 1:
            pts = []
            for j in range(10):
                a = j * math.tau / 10 + i * 0.3
                rr = r + 1.5 + rnd.uniform(-0.5, 1.0)
                if i < 4 or j % 2:
                    pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr * 0.8))
            sh.append(Dots(pts, core if i < 3 else mid, 1))
    if tier >= 2 and anim == "hit":   # estouro maior com anel
        r = [3.0, 6.0, 8.0, 9.0, 8.0][i]
        sh.append(Dots([(W // 2 + math.cos(k * math.tau / 14) * r, cy + math.sin(k * math.tau / 14) * r * 0.75)
                        for k in range(14)], core if i < 3 else mid, 5))
    k = RES * SPELL_TIER_K[tier]
    return render(sh, size=max(W, H), res=k).crop((0, 0, round(W * k), round(H * k)))


def build_spells():
    for tier in SPELL_TIER_K:
        k = RES * SPELL_TIER_K[tier]
        W, H = round(SPELL_CELL[0] * k), round(SPELL_CELL[1] * k)
        for el in COMUNS:
            rows = {"fly": [_spell_frame(el, "fly", i, tier) for i in range(4)],
                    "hit": [_spell_frame(el, "hit", i, tier) for i in range(5)]}
            sheet = Image.new("RGBA", (W * 5, H * 2), (0, 0, 0, 0))
            anims = {}
            for r, (name, imgs) in enumerate(rows.items()):
                for c, im in enumerate(imgs):
                    sheet.alpha_composite(im, (c * W, r * H))
                anims[name] = {"row": r, "frames": len(imgs), "fps": 10 if name == "fly" else 14,
                               "loop": name == "fly"}
            sid = el if tier == 1 else f"{el}_{tier}"
            d = os.path.join(OUT_DIR, "spells")
            os.makedirs(d, exist_ok=True)
            sheet.save(os.path.join(d, f"{sid}.png"), optimize=True)
            with open(os.path.join(d, f"{sid}.json"), "w") as f:
                json.dump({"id": sid, "cell": [W, H], "anchor": [W // 2 + round(3 * k), H // 2], "tier": tier,
                           "anims": anims, "generated_by": "tools/sprites/chibi.py"}, f, indent=1)
    # flecha do arco: mesmo formato (voa apontando para a direita)
    W2, H2 = 20, 8
    U2 = W2

    def arrow(i, hit):
        sh = []
        if not hit:
            sh += [Capsule((3, 4), (15, 4), 0.45, ramp((150, 104, 66), (110, 74, 50)), 0, outline=False),
                   Poly([(14, 2.2), (19, 4), (14, 5.8)], STEEL, 1),
                   Dots([(2, 3), (3, 2), (2, 5), (3, 6), (4, 3), (4, 5)], (236, 236, 236), 2)]
        else:
            pts = [(10 + math.cos(a) * (1.5 + i), 4 + math.sin(a) * (1.0 + i * 0.6)) for a in
                   [k * math.tau / 8 + i for k in range(8)]]
            sh.append(Dots(pts, (250, 240, 210) if i < 2 else (200, 190, 170), 0))
        return render(sh, size=U2).crop((0, 0, round(W2 * RES), round(H2 * RES)))
    rows = {"fly": [arrow(i, False) for i in range(1)], "hit": [arrow(i, True) for i in range(3)]}
    W2, H2 = round(W2 * RES), round(H2 * RES)
    sheet = Image.new("RGBA", (W2 * SCALE * 3, H2 * SCALE * 2), (0, 0, 0, 0))
    anims = {}
    for r, (name, imgs) in enumerate(rows.items()):
        for c, im in enumerate(imgs):
            sheet.alpha_composite(im.resize((W2 * SCALE, H2 * SCALE), Image.Resampling.NEAREST),
                                  (c * W2 * SCALE, r * H2 * SCALE))
        anims[name] = {"row": r, "frames": len(imgs), "fps": 14, "loop": name == "fly"}
    d = os.path.join(OUT_DIR, "spells")
    sheet.save(os.path.join(d, "flecha.png"), optimize=True)
    with open(os.path.join(d, "flecha.json"), "w") as f:
        json.dump({"id": "flecha", "cell": [W2 * SCALE, H2 * SCALE], "anchor": [W2 * SCALE // 2, H2 * SCALE // 2],
                   "anims": anims, "generated_by": "tools/sprites/chibi.py"}, f, indent=1)
    print("magias:", ", ".join(COMUNS), "+ flecha")


if __name__ == "__main__":
    if "--icons" in sys.argv:
        item_icons()
        sys.exit(0)
    if "--spells" in sys.argv:
        build_spells()
        sys.exit(0)
    ids = [a for a in sys.argv[1:] if not a.startswith("-")] or list(SPECIES)
    for sid in ids:
        bodies, n = build_species(sid)
        for bid, cw, ch, bh in bodies:
            print(f"  {bid:16s} célula {cw}x{ch}  corpo {bh}px")
        print(f"{sid}: {len(bodies)} corpo(s), {n} peça(s)/efeito(s)")
    if not [a for a in sys.argv[1:] if not a.startswith("-")]:
        item_icons()
        build_spells()
