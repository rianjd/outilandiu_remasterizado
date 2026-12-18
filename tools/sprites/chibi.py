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
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from build_sprites import OUT_DIR, opaque_bbox, _preview  # noqa: E402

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


class Pix(Shape):
    """Pixels já coloridos (rastros e efeitos desenhados direto na tela)."""

    def __init__(self, cmap, depth):
        super().__init__(((0, 0, 0), (0, 0, 0)), depth, outline=False, shade=False)
        self.cmap = cmap

    def pixels(self):
        return {p: 0.0 for p in self.cmap}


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


class Rig:
    """Humanoide chibi. Tudo em pixels nativos; pé em y=0, x = direita do
    personagem, z = frente do personagem."""

    DEFAULTS = dict(
        head_r=4.8, head_y=14.6, torso=(3.5, 3.1, 2.4), torso_y=7.6,
        shoulder=(3.0, 9.6), arm_len=4.2, arm_r=1.05, hip_x=1.5, leg_top=4.8, leg_r=1.25,
        hover=0.0, eye_h=-0.12, eye_sep=0.36, eye_px=2,
        hair_style="short", extras=(),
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
                       + (az * F.fwd[2] * KZ) ** 2 + (ax * F.right[2] * KZ) ** 2)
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
        self.F = Frame3D(facing, pose.get("lean", 0.0), pose.get("fall", 0.0), pose.get("roll", 0.0))
        self.lift = o["hover"] + pose.get("hover_bob", 0.0)
        self.pose = pose
        self.out = []
        bob = pose.get("bob", 0.0)
        pal = o["pal"]

        # pernas e pés
        for side in (-1, 1):
            stride, lift = pose.get("leg_r" if side > 0 else "leg_l", (0.0, 0.0))
            hip = (side * o["hip_x"], o["leg_top"] + bob * 0.5, 0.0)
            foot = (side * o["hip_x"], 1.2 + lift, stride)
            kb = pose.get("knee_r" if side > 0 else "knee_l", 0.0)
            if kb:      # joelho levemente dobrado: empurrado para a frente
                knee = (side * o["hip_x"], (hip[1] + foot[1]) / 2, (hip[2] + foot[2]) / 2 + kb)
                self.capsule(hip, knee, o["leg_r"], pal["pants"], group="legs")
                self.capsule(knee, foot, o["leg_r"], pal["pants"], group="legs")
            else:
                self.capsule(hip, foot, o["leg_r"], pal["pants"], group="legs")
            self.ellipsoid((side * o["hip_x"], 0.9 + lift, stride + 0.6), (1.25, 0.85, 1.6),
                           pal["boots"], bias=0.05)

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
        hands = {}
        for side in (-1, 1):
            a, b = pose.get("arm_r" if side > 0 else "arm_l", (0.0, 8.0))
            b += o.get("arm_open", 0.0)
            a += o.get("arm_fwd", 0.0)          # mãos para a frente (ex.: saindo da capa aberta)
            sh = (side * o["shoulder"][0], o["shoulder"][1] + bob, 0.0)
            ar, br = math.radians(a), math.radians(b)
            d = (side * math.sin(br), -math.cos(ar) * math.cos(br), math.sin(ar) * math.cos(br))
            sleeve = pal["sleeve"] if "sleeve" in pal else pal["shirt"]
            eb = math.radians(pose.get("elbow_r" if side > 0 else "elbow_l", pose.get("elbow", 0.0)))
            if eb:      # cotovelo dobrado: o antebraço gira para a frente e para cima
                elbow = add(sh, mul(d, o["arm_len"] * 0.55))
                f = (d[0], d[1] * math.cos(eb) - d[2] * math.sin(eb), -d[1] * math.sin(eb) + d[2] * math.cos(eb))
                hand = add(elbow, mul(f, o["arm_len"] * 0.5))
                self.capsule(sh, elbow, o["arm_r"], sleeve, group="arm%d" % side)
                self.capsule(elbow, hand, o["arm_r"], sleeve, group="arm%d" % side)
            else:
                hand = add(sh, mul(d, o["arm_len"]))
                if o.get("arm_shadow"):     # sombra do braço no corpo: separa braço do tronco/saia
                    dk = o["arm_shadow"]
                    inw = (-side * 0.45, -0.2, 0.0)
                    self.capsule(add(sh, inw), add(hand, inw), o["arm_r"], (dk, dk), bias=0.25,
                                 group="armsh%d" % side, shade=False)
                self.capsule(sh, hand, o["arm_r"], sleeve, group="arm%d" % side,
                             bias=0.5 if o.get("arm_shadow") else 0.0)
            self.ellipsoid(hand, (1.05, 1.05, 1.05), pal["skin"], bias=o.get("hand_bias", 0.1), group="hand%d" % side)
            hands[side] = hand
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
        if not o.get("hair_layer"):       # quem usa capacete tem o cabelo numa camada à parte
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

    def hand_of(self, pose, side=1):
        """Posição local da mão numa pose qualquer (mesma conta da montagem)."""
        o = self.o
        a, b = pose.get("arm_r" if side > 0 else "arm_l", (0.0, 8.0))
        a += o.get("arm_fwd", 0.0)            # mesma conta da montagem
        sh = (side * o["shoulder"][0], o["shoulder"][1] + pose.get("bob", 0.0), 0.0)
        ar, br = math.radians(a), math.radians(b)
        d = (side * math.sin(br), -math.cos(ar) * math.cos(br), math.sin(ar) * math.cos(br))
        return add(sh, mul(d, o["arm_len"]))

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
                    pts.append((loc[0], loc[1] - 1.0 / RES, loc[2]))
                    if o.get("lashes"):     # cílio: 1 px no canto de fora, em cima
                        pts.append((loc[0] + side * 1.0 / RES, loc[1] + 1.0 / RES, loc[2]))
                else:
                    pts.append(loc)
                    if o["eye_px"] > 1:
                        pts.append((loc[0], loc[1] - 1.0, loc[2]))
        shine_col = tuple(min(255, c + (70 if glow else 80)) for c in eye_col)
        for group, col in ((pts, eye_col), (shine, shine_col)):
            if group:
                dots = self.dots(group, col)
                dots.depth = d + 0.05
                if getattr(self, "side_view", False):
                    self._side_eyes(dots)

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


DASH = [  # arrancada e esticado: tronco bem à frente, braços para trás
    {"leg_l": (2.6, 0.8), "leg_r": (-3.4, 0.6), "knee_l": 1.0, "knee_r": 0.3,
     "arm_l": (-55, 32), "arm_r": (-55, 32), "elbow": 15, "bob": 0.4, "lean": 24},
    {"leg_l": (3.0, 1.0), "leg_r": (-3.8, 0.9), "knee_l": 1.1, "knee_r": 0.2,
     "arm_l": (-62, 36), "arm_r": (-62, 36), "elbow": 10, "bob": 0.8, "lean": 28},
]


def pose_dash(i, rig=None):
    return dict(DASH[i])


def pose_fly6(i, rig=None):
    """Voo rápido (fada correndo): tronco inclinado, pernas juntas para trás
    batendo de leve, braços para trás; as asas batem mais rápido (decorate)."""
    s = math.sin(2 * math.pi * i / 6)
    return {"leg_l": (-1.4 + 0.15 * s, 0.6), "leg_r": (-1.6 - 0.15 * s, 0.7), "knee_l": 0.4, "knee_r": 0.3,
            "arm_l": (-40, 18), "arm_r": (-40, 18), "elbow": 20, "lean": 16,
            "hover_bob": 0.6 + 0.5 * abs(s), "flap": [0, 24, 40, 30, 14, 4][i]}


def pose_flydash(i, rig=None):
    """Arrancada voando: bem esticada, pernas e braços para trás, asas abertas."""
    return {"leg_l": (-2.6, 1.0), "leg_r": (-3.0, 1.2), "knee_l": 0.3, "knee_r": 0.2,
            "arm_l": (-60, 30), "arm_r": (-60, 30), "elbow": 10, "lean": 26 + 4 * i,
            "hover_bob": 0.4, "flap": 40 - 30 * i}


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
# (borda, meio, núcleo). Por enquanto os quatro clássicos.

ELEMENTS = {
    "fogo":  ((222, 84, 48), (255, 160, 60), (255, 236, 170)),
    "agua":  ((40, 110, 200), (90, 176, 240), (220, 246, 255)),
    "terra": ((128, 92, 52), (186, 146, 78), (238, 214, 150)),
    "ar":    ((120, 176, 200), (196, 232, 240), (255, 255, 255)),
}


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

def pose_punch(i, rig):
    """Sem arma: soco direto, com estrela de impacto."""
    steps = [
        {"arm_r": (-35, 14), "arm_l": (45, 18), "lean": -4, "leg_l": (1.0, 0), "leg_r": (-0.8, 0)},
        {"arm_r": (88, 4), "arm_l": (20, 18), "lean": 7, "leg_l": (1.8, 0), "leg_r": (-1.2, 0)},
        {"arm_r": (88, 4), "arm_l": (20, 18), "lean": 8, "leg_l": (1.8, 0), "leg_r": (-1.2, 0),
         "fx": [impact_star]},
        {"arm_r": (35, 10), "arm_l": (25, 14), "lean": 2, "leg_l": (1.0, 0), "leg_r": (-0.6, 0)},
    ]
    return steps[i]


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
    return _with_prev(SWORD_STEPS, i)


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
    return steps[i]


def pose_bow(i, rig):
    """Arco: ergue, puxa a corda, solta a flecha."""
    steps = [
        {"arm_r": (85, -5), "arm_l": (45, -45), "lean": -2, "aim": True, "leg_l": (1.0, 0), "leg_r": (-0.8, 0)},
        {"arm_r": (90, -5), "arm_l": (40, -55), "lean": -3, "draw": True, "arrow": True, "aim": True,
         "leg_l": (1.2, 0), "leg_r": (-1.0, 0)},
        {"arm_r": (90, -5), "arm_l": (25, -10), "lean": 1, "trail": 0, "aim": True,
         "leg_l": (1.2, 0), "leg_r": (-1.0, 0)},
        {"arm_r": (50, 10), "arm_l": (20, 12), "lean": 0, "leg_l": (0.8, 0), "leg_r": (-0.6, 0)},
    ]
    return steps[i]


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
    return _with_prev(STAFF_STEPS, i)


# ─── Trabalho (só humanoides) ────────────────────────────────────────────────
# Cortar: machado de lenhador com as duas mãos, golpe de lado no tronco à frente.
# Plantar: agacha, mexe na terra com as mãos e levanta.

CHOP_STEPS = [
    {"arm_r": (120, 70), "arm_l": (105, 45), "tool": (0.7, 0.65, -0.3), "lean": -6,
     "leg_l": (1.4, 0), "leg_r": (-1.0, 0)},
    {"arm_r": (100, 35), "arm_l": (92, 15), "tool": (0.65, 0.35, 0.7), "lean": 2,
     "leg_l": (1.6, 0), "leg_r": (-1.0, 0), "smear": 1.0},
    {"arm_r": (82, -5), "arm_l": (76, -25), "tool": (-0.25, -0.25, 0.95), "lean": 7, "bob": -0.6,
     "leg_l": (1.8, 0), "leg_r": (-1.2, 0), "smear": 0.9, "chips": True},
    {"arm_r": (80, 15), "arm_l": (72, -5), "tool": (0.5, 0.25, 0.8), "lean": 3,
     "leg_l": (1.6, 0), "leg_r": (-1.0, 0)},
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
    cx, cy = rig.P((0.0, 10.0, 0.0))
    cx, cy = cx + sx * 1.0, cy - 1.0 + (4.0 if sy < -0.5 else 0.0)   # de costas: na altura dos ombros
    phi = math.atan2(sy, sx)
    sgn = 1.0 if sx >= -0.1 else -1.0
    a0, a1 = phi - sgn * math.radians(80), phi + sgn * math.radians(55)
    cmap = {}
    for k in range(3):
        R = 7.0 + 2.6 * k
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
CAST_FX5 = [0, 0, 1, 1, 2, 3, 3, 4]   # efeitos antigos de 5 quadros (fada/dragão)


def pose_cast(i, rig):
    # junta energia com as mãos em concha, ergue, segura... e empurra para frente
    arms = [(28, 30), (40, 28), (56, 24), (66, 20), (72, 18), (78, 16), (104, 8), (62, 14)]
    lean = [-4, -4, -3, -2, -2, -1, 7, 2]
    a = arms[i]
    pose = {"arm_r": a, "arm_l": a, "lean": lean[i], "leg_l": (0.8 + (0.6 if i == 6 else 0), 0),
            "leg_r": (-0.6, 0), "blade": (0.0, 0.85, 0.5), "cast": i, "bob": -0.3 if i in (4, 5) else 0}
    body_fx = rig.o.get("body_cast")
    if body_fx is breath:             # dragão: junta a energia nas garras (como o mago)
        fwd = rig.o.get("arm_fwd", 0.0)
        pose["arm_r"] = pose["arm_l"] = (a[0] - fwd, a[1])
        hr, hl = rig.hand_of(pose, 1), rig.hand_of(pose, -1)
        at = add(mul(add(hr, hl), 0.5), (0.0, 0.0, 1.8))
        pose["fx"] = [magic_orb(i, rig.o["elem"], at=at, element=rig.o.get("elem_name"))]
    elif body_fx:                     # fada: o efeito é parte do corpo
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


def fairy_glow(i, colors):
    def fx(rig):
        at = (0.0, 7.5 + rig.o["hover"], 4.5)
        glow_at(at, [1.4, 2.4, 3.4, 4.6, 1.8][i], colors, rig)
        sparks(at, 6 + 2 * i, 4.0 + i, colors[2] if i % 2 else colors[1], 10 + i, rig)
    return fx


def breath(i, colors):
    """Sopro do dragão: cone do elemento saindo da boca."""
    def fx(rig):
        if i == 0:
            return
        mouth = add(rig.head_c, (0, -1.6, rig.o["head_r"] + 2.2))
        n = [0, 2, 4, 6, 4][i]
        for k in range(n):
            t = k + 1
            c = add(mouth, (0, -0.3 * t, 2.4 * t))
            glow_at(c, 1.2 + 0.6 * t, colors, rig, bias=3.0 + 0.01 * k)
        sparks(add(mouth, (0, -1, 2.0 * n)), 3 * n, 2 + n, colors[2], 20 + i, rig)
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
        for side in (-1, 1):      # costeleta descendo fina pela lateral até o queixo
            if rig.facing_cam((side, 0, 0.4)) > -0.25:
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
        rig.capsule((-r * 0.25, jaw_y - r * 0.05, r * 0.74), (r * 0.25, jaw_y - r * 0.05, r * 0.74), r * 0.16, color,
                    head_off=0.3, group="beard")
        rig.capsule(chin, mid, r * 0.2, color, head_off=0.31, group="beard")
        rig.capsule(mid, tip, r * 0.09, color, head_off=0.31, group="beard")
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
GARMENTS["capuz_gorro"] = dict(GARMENTS["capuz"], hood="up")   # mesmo capuz com o gorro na cabeça
CLOTH_N = {"idle": 2, "walk": 6, "run": 6, "dash": 2, "attack": 4, "hurt": 2, "swim": 4, "chop": 4, "plant": 4}


def cloth_motion(action, i, n=None):
    """(lift, sway, flap, fase) da barra em cada ação."""
    n = n or CLOTH_N.get(action.split("_")[0], 4)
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
            _hood_up(rig, cols, top_y, tz)


def _hood_up(rig, cols, top_y=None, tz=None):
    """Gorro colocado: cobre a cabeça e o cabelo; borda interna de sombra de 1 px,
    sombra projetada no alto do rosto e bordas que descem até o pescoço (decote em V)."""
    hy, r = rig.head_c[1], rig.o["head_r"]
    skin = rig.o["pal"]["skin"]
    px = 1.0 / RES                                        # 1 pixel em unidades do boneco
    cast = rig.ellipsoid((0, hy + r * 0.12, -r * 0.1), (r * 1.1, r * 1.1, r * 1.1), (skin[1], skin[1]),
                         head_off=0.09, group="hood", shade=False)
    shadow = rig.ellipsoid((0, hy + r * 0.12, -r * 0.1), (r * 1.14, r * 1.12, r * 1.14), (cols[1], cols[1]),
                           head_off=0.11, group="hood", shade=False)
    outer = rig.ellipsoid((0, hy + r * 0.12, -r * 0.1), (r * 1.2, r * 1.16, r * 1.2), (cols[0], cols[0]),
                          head_off=0.14, group="hood", shade=False)
    if rig._face_visible():
        fw = r * rig.o.get("face_w", 0.84)
        rx, ry = fw * 0.98, r * 0.86
        fc = rig.P((0, hy - r * 0.42, r * 0.62))
        outer.minus = (fc, rx, ry)
        # sombra: mesma abertura, 1 px menor dos lados e 1 px abaixo no alto (sem borda embaixo)
        shadow.minus = ((fc[0], fc[1] + px), rx - px, ry)
        # sombra projetada no rosto: mais 1 px abaixo
        cast.minus = ((fc[0], fc[1] + 2 * px), rx - px, ry)
    else:
        cast.minus = None
    # ponta do gorro: sobe e afina para trás
    for k in range(8):                    # gota: esferas que afinam do meio do gorro até a ponta
        t = k / 7
        c = (0, hy + r * (0.3 + 1.15 * t), -r * (0.25 + 0.5 * t))
        rr = r * (0.95 - 0.8 * t)
        e = rig.ellipsoid(c, (rr, rr, rr), (cols[0], cols[0]), head_off=0.1, group="hood", shade=False)
        e.minus = getattr(outer, "minus", None)      # não cobre o rosto
    if top_y is not None and rig.facing_cam((0, 0, 1)) > 0.2:
        # decote: as bordas do gorro descem do rosto até o pescoço em V
        y0, y1 = hy - r * 0.85, top_y - 1.4
        a, z0, z1 = r * 0.38, r * 0.55, tz * 0.95
        rig.poly([(-a, y0, z0), (a, y0, z0), (0, y1, z1)], (skin[1], skin[1]), bias=1.0, group="hood", shade=False)
        for sx in (-1, 1):
            rig.capsule((sx * (a + px), y0, z0), (sx * px * 0.5, y1, z1), 0.5, (cols[1], cols[1]),
                        bias=1.05, group="hood", shade=False)


def horn_shadow(img, horn, skin):
    """Sombra embaixo dos chifres: pele logo abaixo de um pixel de chifre vira o tom de sombra."""
    px = img.load()
    w, h = img.size
    hc = {tuple(c) for c in horn}
    for x in range(w):
        for y in range(h - 1):
            if px[x, y][3] and px[x, y][:3] in hc and px[x, y + 1][3] and px[x, y + 1][:3] == tuple(skin[0]):
                px[x, y + 1] = tuple(skin[1]) + (px[x, y + 1][3],)
    return img


def neck_shadow(img, skin, cols, rows=1, chin=False):
    """Sombra da cabeça no pescoço: na metade de cima do boneco, o tecido logo abaixo
    de um pixel de pele (queixo) vira o tom de sombra por `rows` px."""
    px = img.load()
    w, h = img.size
    skin_c = {tuple(c) for c in skin}
    base = tuple(cols[0])
    ys = [y for y in range(h) for x in range(w) if px[x, y][3]]
    if not ys:
        return img
    top, bot = min(ys), max(ys)
    lim = top + 2 * (bot - top) // 3        # chifres/orelhas puxam o topo: ir até 2/3
    for x in range(w):
        for y in range(top, lim):
            if px[x, y][:3] in skin_c and px[x, y + 1][3] and px[x, y + 1][:3] not in skin_c:
                if chin and px[x, y][:3] == tuple(skin[0]):     # 1 linha de sombra no queixo
                    px[x, y] = tuple(skin[1]) + (px[x, y][3],)
                for k in range(1, rows + 1):
                    if y + k < h and px[x, y + k][:3] == base:
                        px[x, y + k] = tuple(cols[1]) + (px[x, y + k][3],)
                break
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
        sp = math.radians(10 + flap)
        out = (s * math.cos(sp), 0.0, -math.sin(sp))
        if st < 3:
            k, pal = (1.15 if st == 1 else 1.45), FAIRY_WING[st]
            up = [root, add(root, mul(out, 3.5 * k), (0, 5.5 * k, 0)), add(root, mul(out, 7.0 * k), (0, 7.0 * k, 0)),
                  add(root, mul(out, 8.2 * k), (0, 5.0 * k, 0)), add(root, mul(out, 4.0 * k), (0, 1.2 * k, 0))]
            lo = [add(root, (0, -0.6, 0)), add(root, mul(out, 5.4 * k), (0, -1.4 * k, 0)),
                  add(root, mul(out, 5.6 * k), (0, -3.6 * k, 0)), add(root, mul(out, 2.4 * k), (0, -2.6 * k, 0))]
            xs = [rig.P(q)[0] for q in up]
            if max(xs) - min(xs) < 3.0:
                continue
            rig.poly(up, pal, bias=-0.6 + wb, outline=False, group=g)
            rig.poly(lo, pal, bias=-0.62 + wb, outline=False, group=g)
            if st == 2:
                rig.dots([up[2], up[3], lo[2]], (250, 222, 140), bias=-0.5 + wb)
        else:
            mid = add(root, mul(out, 0.5), (0, 1.0, 0))
            for j in range(7):
                a = math.radians(-30 + j * 12)
                L = 11.5 - abs(j - 4) * 1.2
                tip = add(root, mul(out, L * math.cos(a)), (0, L * math.sin(a) + 1.5, 0))
                rig.capsule(mid, tip, 1.35 - 0.06 * j, FAIRY_FEATHER, bias=-0.6 - 0.005 * j + wb, outline=False, group=g)
            rig.capsule(mid, add(root, mul(out, 5), (0, 6.5, 0)), 0.5, GOLD, bias=-0.55 + wb, outline=False, group=g)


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


def dragon_parts(rig, pose):
    o, pal = rig.o, rig.o["pal"]
    r = o["head_r"]
    hy = rig.head_c[1]
    wk, tk, hk = o.get("wing_k", 1.0), o.get("tail_k", 1.0), o.get("horn_k", 1.0)
    # focinho
    rig.ellipsoid((0, hy - r * 0.55, r * 0.8), (r * 0.62, r * 0.42, r * 0.6), pal["snout"], head_off=0.1, group="snout")
    if rig.facing_cam((0, 0, 1)) > -0.2:
        nose = [(-r * 0.22, hy - r * 0.5, r * 1.35), (r * 0.22, hy - r * 0.5, r * 1.35)]
        rig.dots(nose, OUTLINE, head_off=0.3)
    # barriga
    ty = o["torso_y"] + pose.get("bob", 0.0)
    rig.ellipsoid(
        (0, ty - 0.4, o["torso"][2] * 0.55), (o["torso"][0] * 0.66, o["torso"][1] * 0.8, o["torso"][2] * 0.5),
        pal["belly"], bias=0.02, group="body")
    # chifres (crescem com o estágio)
    for side in (-1, 1):
        a = (side * r * 0.55, hy + r * 0.7, -r * 0.3)
        b = (side * r * (0.6 + 0.25 * hk), hy + r * (0.85 + 0.5 * hk), -r * (0.4 + 0.55 * hk))
        rig.capsule(a, b, 0.55 + 0.15 * hk, pal["horn"], head_off=0.2, group="horn%d" % side)
    # espinhos nas costas (adulto)
    if o.get("spikes"):
        for k in range(3):
            base = (0, o["shoulder"][1] - 1.5 * k, -o["torso"][2] * 0.95)
            rig.poly([add(base, (-0.7, 0, 0)), add(base, (0.7, 0, 0)), add(base, (0, 1.0, -1.6))],
                     pal["horn"], bias=-0.2, group="spike")
    # asas
    flap = pose.get("flap", 0.0)
    sh = o["shoulder"]
    for side in (-1, 1):
        root = (side * 1.6, sh[1] + 0.6, -o["torso"][2] * 0.7)
        spread = math.radians(30 + flap)
        outv = (side * math.cos(spread), 0.0, -math.sin(spread))
        p1 = add(root, mul(outv, 5.0 * wk), (0, 7.0 * wk, 0))
        p2 = add(root, mul(outv, 11.0 * wk), (0, 4.5 * wk, 0))
        p3 = add(root, mul(outv, 9.5 * wk), (0, -1.5 * wk, 0))
        p4 = add(root, mul(outv, 4.5 * wk), (0, 0.2 * wk, 0))
        p5 = add(root, mul(outv, 2.0 * wk), (0, -1.8 * wk, 0))
        rig.poly([root, p1, p2, p3, p4, p5], pal["wing"], bias=-0.8, group="wing%d" % side)
        rig.capsule(root, p1, 0.6, pal["skin"], bias=-0.7, group="wing%d" % side)
        rig.capsule(p1, p2, 0.55, pal["skin"], bias=-0.7, group="wing%d" % side)
    # cauda
    swing = pose.get("tail", 0.0)
    tz = o["torso"][2]
    pts = [(0, 3.2 * min(1.0, tk + 0.2), -tz * 0.8), (0.8 + swing, 1.8, -tz - 2.0 * tk),
           (1.6 + swing * 1.5, 0.9, -tz - 4.2 * tk), (2.6 + swing * 2, 1.0, -tz - 6.0 * tk)]
    for k in range(len(pts) - 1):
        rig.capsule(pts[k], pts[k + 1], [1.6, 1.2, 0.8][k] * (0.7 + 0.3 * tk), pal["skin"], bias=-0.3 - k * 0.01,
                    group="tail")
    tip = pts[-1]
    rig.poly([add(tip, (0, 1.4, 0)), add(tip, (0.6, 0, -1.8)), add(tip, (0, -1.0, 0)), add(tip, (-0.6, 0, 0.6))],
             pal["belly"], bias=-0.25, group="tail")


# ─── Itens (peças de lego) ───────────────────────────────────────────────────
# Cada item tem forma, cores e rastro próprios. O mesmo item é desenhado no
# corpo de cada espécie que pode usá-lo, e sai numa folha só dele.

def _trail_colors(it):
    return it.get("trail", ((150, 190, 230), (245, 250, 255)))


def draw_blade(it):
    """Espada, machado e adaga."""
    def fn(rig, pose):
        hand = rig.hands[1]
        d = _norm(pose.get("blade", (0.1, -0.45, 0.9)))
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
                dd = _norm(p.get("blade", (0.1, -0.45, 0.9)))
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




def draw_bow(it):
    def fn(rig, pose):
        aim = pose.get("aim")
        # atirando: arco na mão direita (a esquerda puxa a corda);
        # parado/andando/correndo: SEMPRE na mão esquerda, baixo, apontado pro chão
        bow_side = 1 if aim else -1
        g = rig.hands[bow_side]
        wood, string = it["wood"], it.get("string", (232, 224, 204))
        if not aim:      # segue a mão; inclina junto com o balanço do braço
            rest = rig.hand_of({}, bow_side)
            sw = g[2] - rest[2]
            g = add(g, (0.0, 0.0, 0.4))
            u = _norm((0.0, -0.3 + 0.07 * sw, 1.0))
            w = _norm((0.0, 1.0, 0.3 - 0.07 * sw))
            if "elbow" in pose and pose.get("lean", 0) >= 10:   # correndo: balança muito, mesma altura
                k = math.sin(math.radians(pose.get("arm_l", (0, 0))[0]))
                g = (g[0], rest[1] + 1.2, rest[2] + 0.6 + 3.2 * k)
                u = _norm((0.0, -0.3 + 0.35 * k, 1.0))
                w = _norm((0.0, 1.0, 0.3 - 0.35 * k))
        if pose.get("aim"):      # atirando: arco de pé, de frente para o alvo, curva e corda para o arqueiro
            u = _norm((-0.12, 1.0, 0.0))
            w = (0.0, 0.0, -1.0)
        bend = 0.45 if aim else 1.0           # atirando: curva rasa, a madeira fica na mão e não atrás dela
        tips = [add(g, mul(u, 4.6 * s), mul(w, 2.4 * bend)) for s in (1, -1)]
        mids = [add(g, mul(u, 2.6 * s), mul(w, 0.8 * bend)) for s in (1, -1)]
        gap = 1.15 if pose.get("aim") else 0.0     # a mão (do corpo) aparece segurando no meio
        for s in (0, 1):
            rig.capsule(add(g, mul(u, gap * (1 if s == 0 else -1))), mids[s], 0.75, wood, bias=0.25, group="bow")
            rig.capsule(mids[s], tips[s], 0.65, wood, bias=0.25, group="bow")
        if it.get("tips"):
            rig.dots(tips, it["tips"], bias=0.3)
        nock = rig.hands[-bow_side] if pose.get("draw") else add(g, mul(w, 2.4 * bend))
        pts = []
        for a, b in ((tips[0], nock), (nock, tips[1])):
            for k in range(9):
                pts.append(_lerp(a, b, k / 8))
        rig.dots(pts, string, bias=0.24)
        if pose.get("arrow"):
            head = add(g, (0, 0, 2.2))
            rig.capsule(nock, head, 0.35, it.get("shaft", WOOD), bias=0.27, outline=False)
            rig.dots([head, add(head, (0, 0.6, -0.4)), add(head, (0, -0.6, -0.4))], STEEL[2], bias=0.28)
        if pose.get("trail") is not None:
            streaks(rig, g, 10.0, _trail_colors(it), n=1, skip=2.0)
            streaks(rig, add(g, (0, 0.8, 0)), 5.0, _trail_colors(it), n=2, spacing=2.6, skip=0.5)
    return fn


STAFF_LEN = 15.0        # do pé ao topo
STAFF_GRIP = 4.5        # a mão fica a esta distância do pé do bastão


def _staff_line(rig, pose):
    """(mão, direção, distância mão->topo) do bastão nesta pose."""
    hand = rig.hand_of(pose)
    if "staff_to" in pose:
        to = pose["staff_to"]
        v = (to[0] - hand[0], to[1] - hand[1], to[2] - hand[2])
        return hand, _norm(v), math.sqrt(sum(c * c for c in v))
    d = _norm(pose["staff"]) if "staff" in pose else (0.12, 1.0, 0.1)
    return hand, d, STAFF_LEN - STAFF_GRIP


def draw_staff(it):
    def fn(rig, pose):
        hand, d, reach = _staff_line(rig, pose)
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
        hand = rig.hands[1]

        def line_of(p):
            return rig.hand_of(p), _norm(p["tool"]), 4.0, 7.6
        d = _norm(pose["tool"])
        side = _perp(d)
        top = add(hand, mul(d, 6.0))
        rig.capsule(add(hand, mul(d, -1.6)), top, 0.6, it["grip"], bias=0.2, group="tool")
        up = (0.0, 1.0, 0.0)
        side = _norm(add(side, mul(up, 0.6)))      # lâmina inclinada: aparece também de frente
        pts = [add(top, mul(d, 0.8), mul(side, 0.3)), add(top, mul(d, 1.8), mul(side, 3.0)),
               add(top, mul(d, -1.8), mul(side, 3.1)), add(top, mul(d, -1.0), mul(side, 0.3))]
        rig.poly(pts, it["blade"], bias=0.3, group="tool")
        if "smear" in pose:
            smear(rig, pose, line_of, ((176, 184, 196), (240, 244, 248)), pose["smear"])
        if pose.get("chips"):          # lascas de madeira voando do tronco
            at = add(top, mul(d, 1.0), mul(side, 2.0))
            sparks(at, 7, 2.4, (196, 150, 96), 31, rig)
            sparks(at, 4, 3.0, (120, 84, 56), 32, rig)
    return fn


def draw_hair(rig, pose):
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
}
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


def fairy(stage=1, element="terra"):
    """Fada aventureira (ref. da fada em 3 estágios): orelha de elfo, olho âmbar, túnica curta
    com cinto, calça e bota; 2 = ombreira e tiara, 3 = ouro, auréola e asas de pena."""
    cl = FAIRY_CLOTH[stage]
    pal = {
        "skin": ramp((236, 200, 172), (206, 162, 140)), "hair": FAIRY_HAIR[element][stage == 3],
        "shirt": cl, "sleeve": cl if stage == 1 else ramp((236, 200, 172), (206, 162, 140)),
        "pants": ramp((96, 108, 100), (72, 82, 80)) if stage == 1 else ramp((120, 140, 140), (90, 108, 112)),
        "boots": ramp((126, 88, 64), (96, 64, 50), (150, 110, 80)), "eye": (214, 150, 70),
        "belt": ramp((196, 168, 112), (160, 128, 84)) if stage == 1 else GOLD,
    }
    extras = [ground_shadow, fairy_wings, elf_ears, garments, fairy_pads]
    extras += ([fairy_crown] if stage >= 2 else []) + ([halo] if stage == 3 else [])
    return Rig(pal=pal, hair_style="long", extras=tuple(extras), elem=ELEMENTS[element], fstage=stage,
               garments=[{"kind": "tunica_corda", "colors": cl}], cloth_amp=1.4, fringe=True, lashes=True,
               hair_front=True, body_cast=fairy_glow, flat=True, side_diag=True, **FAIRY_STAGES[stage])


DRAGON_PAL = {  # pele, barriga, asa
    "fogo":  (ramp((176, 62, 52), (124, 38, 40), (214, 98, 70)), ramp((240, 172, 72), (196, 120, 46), (254, 210, 120)),
              ramp((110, 40, 44), (76, 26, 34), (150, 62, 56))),
    "agua":  (ramp((56, 112, 176), (38, 76, 130), (90, 150, 210)), ramp((150, 214, 230), (100, 170, 196), (210, 240, 248)),
              ramp((40, 82, 140), (28, 56, 104), (70, 120, 180))),
    "terra": (ramp((104, 124, 62), (70, 86, 44), (140, 164, 86)), ramp((206, 178, 110), (160, 132, 76), (236, 214, 150)),
              ramp((122, 88, 56), (86, 60, 42), (160, 120, 76))),
    "ar":    (ramp((206, 214, 226), (150, 160, 184), (240, 244, 250)), ramp((160, 204, 232), (116, 160, 196), (214, 236, 250)),
              ramp((130, 172, 212), (94, 128, 170), (180, 214, 240))),
}
DRAGON_STAGES = {   # filhote -> jovem -> adulto (evolução em linha)
    1: dict(head_r=5.0, head_y=11.6, torso=(3.4, 3.2, 2.9), torso_y=5.6, shoulder=(3.2, 7.6), arm_len=2.6,
            arm_r=1.15, leg_top=3.0, leg_r=1.45, hip_x=1.7, wing_k=0.55, tail_k=0.55, horn_k=0.3, shield_r=3.0),
    2: dict(head_r=5.0, head_y=15.6, torso=(4.6, 4.3, 3.8), torso_y=8.2, shoulder=(4.2, 10.8), arm_len=3.6,
            arm_r=1.35, leg_top=4.4, leg_r=1.8, hip_x=2.3, wing_k=0.9, tail_k=0.9, horn_k=0.8),
    3: dict(head_r=5.4, head_y=18.6, torso=(5.4, 5.1, 4.4), torso_y=9.8, shoulder=(5.0, 12.8), arm_len=4.4,
            arm_r=1.6, leg_top=5.2, leg_r=2.2, hip_x=2.7, wing_k=1.3, tail_k=1.2, horn_k=1.4, spikes=True),
}


def dragon(stage=1, element="fogo"):
    skin, belly, wing = DRAGON_PAL[element]
    pal = {
        "skin": skin, "belly": belly, "wing": wing, "shirt": skin, "pants": skin[:2],
        "boots": ramp(skin[1], tuple(c * 3 // 4 for c in skin[1])), "eye": ELEMENTS[element][2] if element != "ar" else (60, 90, 160),
        "snout": ramp(skin[2] if len(skin) > 2 else skin[0], skin[0]), "horn": ramp((236, 214, 170), (186, 156, 116)),
    }
    return Rig(pal=pal, hair_style=None, eye_px=2, eye_h=0.22, eye_sep=0.42, extras=(dragon_parts,),
               elem=ELEMENTS[element], elem_name=element, body_cast=breath, **DRAGON_STAGES[stage])


# ─── Draco novo (no Rig), aparência das referências do usuário ──────────────
# Estágio 1 usa este; 2 e 3 continuam em tools/sprites/draco_ref.py.
DRACO_SKIN = ramp((92, 70, 94), (66, 48, 66), (110, 86, 108))
DRACO_HORN = ramp((58, 40, 52), (40, 28, 38), (80, 60, 72))
DRACO_CLOTH = {   # tecido por elemento (o vermelho do fogo é o da referência)
    "fogo":  ramp((115, 42, 48), (84, 24, 36), (140, 62, 63)),
    "agua":  ramp((52, 78, 128), (36, 54, 96), (72, 104, 152)),
    "terra": ramp((74, 104, 56), (52, 76, 42), (98, 128, 70)),
    "ar":    ramp((150, 164, 176), (112, 124, 140), (180, 192, 200)),
}


def draco_parts(rig, pose):
    o, pal = rig.o, rig.o["pal"]
    r = o["head_r"]
    hy = rig.head_c[1]
    for side in (-1, 1):            # orelhas pontudas para os lados, sombra na metade de baixo
        base = (side * r * 0.8, hy + r * 0.2, -r * 0.1)
        rig.poly([add(base, (0, r * 0.32, 0)), add(base, (side * r * 0.85, r * 0.38, -r * 0.15)),
                  add(base, (0, -r * 0.28, 0))], pal["skin"], bias=-0.05, group="ear%d" % side)
        rig.poly([add(base, (0, r * 0.05, 0)), add(base, (side * r * 0.7, r * 0.3, -r * 0.15)),
                  add(base, (0, -r * 0.28, 0))], (pal["skin"][1], pal["skin"][1]), bias=-0.04, group="ear%d" % side)
    for side in (-1, 1):            # chifres grossos na base, curvam para fora e voltam na ponta
        pts = [(side * r * 0.42, hy + r * 0.72, -r * 0.1), (side * r * 0.68, hy + r * 1.02, -r * 0.15),
               (side * r * 0.74, hy + r * 1.36, -r * 0.2), (side * r * 0.6, hy + r * 1.62, -r * 0.2)]
        for k, rad in enumerate((1.15, 0.85, 0.5)):
            rig.capsule(pts[k], pts[k + 1], rad, pal["horn"], head_off=0.2 + k * 0.01, group="horn%d" % side)
    tz = o["torso"][2]              # cauda: sai de trás e chicoteia de um lado para o outro
    t = pose.get("tail_t", 0.0)
    amp = pose.get("tail_amp", 1.6)
    sw = [amp * k * math.sin(t - 0.9 * k) for k in range(4)]     # a ponta vem atrasada (chicote)
    pts = [(-0.4, 3.0, -tz * 0.8), (-1.6 + sw[1], 1.6, -tz - 1.6), (-3.4 + sw[2], 0.8, -tz - 2.6),
           (-5.0 + sw[3], 1.6, -tz - 2.8)]
    for k in range(len(pts) - 1):
        rig.capsule(pts[k], pts[k + 1], [1.3, 1.0, 0.7][k], pal["skin"], bias=-0.3 - k * 0.01, group="tail")
    tip = pts[-1]
    rig.poly([add(tip, (0, 1.0, 0)), add(tip, (-1.6, 0.8, 0)), add(tip, (-0.2, -0.8, 0))], pal["skin"],
             bias=-0.29, group="tail")
    if o.get("garments"):           # a capa dá uma volta de 1 px no rabo, onde ele sai
        c = pal["shirt"]
        a = _lerp(pts[0], pts[1], 0.55)
        b = _lerp(pts[0], pts[1], 0.8)
        rig.capsule(a, b, 1.3 + 1.0 / RES, (c[1], c[1]), bias=-0.25, group="tail", shade=False)


def draco(stage=1, element="fogo"):
    """Draco estágio 1: túnica com cinto e sainha + capa aberta, na cor do elemento."""
    cloth = DRACO_CLOTH[element]
    belt = ((70, 44, 40), (70, 44, 40))
    pal = {"skin": DRACO_SKIN, "shirt": cloth, "sleeve": cloth, "pants": DRACO_SKIN[:2],
           "boots": ramp(DRACO_SKIN[1], (50, 36, 50)), "horn": DRACO_HORN, "eye": (100, 22, 32)}
    post = (lambda im: horn_shadow(im, DRACO_HORN, DRACO_SKIN),
            lambda im: neck_shadow(im, DRACO_SKIN, cloth, chin=True))
    return Rig(pal=pal, extras=(draco_parts, garments), flat=True, side_diag=True, hair_style=None,
               eye_h=0.02, eye_sep=0.43, eye_l_dx=-1, head_r=5.2, head_ky=0.86, head_split=0.2,
               hand_bias=2.0, arm_fwd=28, arm_open=-7, cloth_amp=1.8, post=post,
               elem=ELEMENTS[element], elem_name=element, body_cast=breath,
               garments=[{"kind": "tunica_corda", "colors": cloth, "rope": belt, "edge_shade": 1, "decote_sombra": True},
                         {"kind": "capuz_aberto", "colors": cloth, "bias_add": 0.8, "edge_shade": 1}])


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
             "gorro": _outfit("capuz_gorro", hand_bias=2.0, hide_hair=True)},
}


# Regras de cada espécie (ver memória "species design"):
#   equip   — usa equipamento (armas, armadura, capacete, escudo)
#   magic   — "learn" aprende magias; "element" só a do seu elemento; None não usa
#   stages  — estágios de evolução; elements — a folha do corpo muda com o elemento
SPECIES = {
    "dude":   dict(make=human, equip=True, magic="learn", stages=1, elements=False, run=True),
    "anao":   dict(make=dwarf, equip=True, magic=None, stages=1, elements=False, run=True),
    "mage":   dict(make=mage, equip=True, magic="learn", stages=3, elements=False, run=True),
    "fairy":  dict(make=fairy, equip=False, magic="element", stages=3, elements=True, attack=pose_fairy_attack,
                   run="fly"),
    "dragon": dict(make=draco, equip=False, magic="element", stages=3, elements=True, attack=pose_claw,
                   run=True, built_stages=(1,)),   # 2 e 3: tools/sprites/draco_ref.py
}


def body_id(species, stage, element):
    spec = SPECIES[species]
    out = species
    if spec["stages"] > 1:
        out += "_%d" % stage
    if spec["elements"]:
        out += "_" + element
    return out


def species_actions(spec):
    """(ação, quadros, fps, loop, pose) de cada linha da folha do corpo."""
    acts = [("idle", 2, 2, True, lambda i, rig: pose_idle(i)),
            ("walk", 4, 8, True, lambda i, rig: pose_walk(i))]
    if spec.get("run") == "fly":       # quem voa: voo rápido em vez de passada
        acts += [("run", 6, 12, True, pose_fly6), ("dash", 2, 12, False, pose_flydash)]
    elif spec.get("run"):              # humanoides refeitos: andar em 6 quadros
        acts[1] = ("walk", 6, 8, True, pose_walk6)
        acts += [("run", 6, 12, True, pose_run6), ("dash", 2, 12, False, pose_dash)]
    if spec["equip"]:
        acts += [("attack", 4, 12, False, pose_punch),
                 ("attack_sword", 4, 12, False, pose_sword),
                 ("attack_dagger", 4, 16, False, pose_dagger),
                 ("attack_bow", 4, 10, False, pose_bow),
                 ("attack_staff", 4, 10, False, pose_staff)]
    else:
        acts.append(("attack", 4, 12, False, spec["attack"]))
    if spec["magic"]:
        acts.append(("cast", CAST_FRAMES, 12, False, pose_cast))
        if spec["equip"]:             # conjurar pelo cajado: feitiço um nível acima
            acts.append(("cast_staff", CAST_FRAMES, 12, False, pose_cast_staff))
    if spec["equip"]:                 # trabalho e nado: só humanoides
        acts += [("chop", 4, 10, False, pose_chop), ("plant", 4, 7, False, pose_plant)]
        acts += [("swim", 4, 6, True, pose_swim), ("swim_idle", 2, 3, True, pose_swim_idle)]
    acts.append(("hurt", 2, 10, False, pose_hurt))
    return acts


def decorate(pose, rig, action, i):
    """Detalhes por personagem: asas batendo, flutuar, cauda balançando, roupa solta."""
    o = rig.o
    if o.get("garments"):
        lift, sway, flap, ph = cloth_motion(action, i)
        k = o.get("cloth_amp", 1.0)                 # força do movimento do tecido
        pose.setdefault("cloth", (lift * k, sway * k, flap * k, ph))
    if o["hover"]:
        pose.setdefault("hover_bob", [0.0, 0.8, 1.2, 0.6][i % 4] if action in ("idle", "walk") else 0.6)
        pose.setdefault("flap", [0, 28, 40, 18][i % 4])
        if action == "walk":          # voando: pernas quase paradas, só balançam
            for k in ("leg_l", "leg_r"):
                dx, dy = pose.get(k, (0.0, 0.0))
                pose[k] = (dx * 0.2, dy * 0.2)
            pose["knee_l"] = pose["knee_r"] = 0.3
    if draco_parts in o["extras"]:   # chicote: um ciclo inteiro em cada animação
        n = CLOTH_N.get(action.split("_")[0], 4)
        pose.setdefault("tail_t", 2 * math.pi * i / n)
        pose.setdefault("tail_amp", 1.6 if action in ("walk", "run", "dash", "attack") else 0.8)
    if dragon_parts in o["extras"]:
        pose.setdefault("flap", [0, 10, 18, 8][i % 4] if action != "cast" else 22)
        pose.setdefault("tail", [0.0, 0.6, 0.0, -0.6][i % 4])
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


def row_action(row):
    """'attack_sword_down_left' -> 'attack_sword'."""
    for d in sorted(DIRS, key=len, reverse=True):
        if row.endswith("_" + d):
            return row[:-len(d) - 1]
    return row


DEATH_STEPS = ((0.3, 1), (0.6, 3), (0.9, 6))


def _frames_for(rig, spec, layers, needs=None):
    """Renderiza todas as linhas. layers: nome -> função que desenha a peça
    (ou None para o corpo); needs: nome -> ações que a peça usa (as outras
    linhas ficam fora da folha dela). Devolve nome -> {linha: ([imgs], fps, loop)}."""
    out = {name: {} for name in layers}
    acts = species_actions(spec)
    needs = needs or {}

    flat = rig.o.get("flat")
    side = rig.o.get("side_diag")

    def one(action, ang, pose, side_view=False):
        rig.side_view = side_view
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
                           for k, im in f.items()} for f in left]
            else:
                frames = [one(action, ang, decorate(fn(i, rig), rig, action, i)) for i in range(n)]
            for name in layers:
                if name in needs and action not in needs[name]:
                    continue
                imgs = [f[name] for f in frames]
                if any(im is not None and im.getbbox() for im in imgs):
                    out[name][row] = ([im or Image.new("RGBA", (CANVAS_PX, CANVAS_PX)) for im in imgs], fps, loop)
    # morte: cai de lado e se desfaz em partículas (como o ogro)
    frames = [one("death", DIRS["down"], decorate(pose_death(i, rig), rig, "death", i)) for i in range(3)]
    shirt = rig.o["pal"]["shirt"]
    tint = tuple(min(255, c + 60) for c in (shirt[2] if len(shirt) > 2 else shirt[0]))
    for name in layers:
        base = [f[name] or Image.new("RGBA", (CANVAS_PX, CANVAS_PX)) for f in frames]
        base += [dissolve(base[2], f, rise, 5 + k, tint) for k, (f, rise) in enumerate(DEATH_STEPS)]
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


def _write(out_id, folder, rows, box, meta, preview=False):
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
        anims[name] = {"row": r, "frames": len(imgs), "fps": fps, "loop": loop}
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


def build_species(sid):
    """Corpo de cada estágio/elemento + uma folha por item e por efeito de magia.
    Todas as folhas da espécie usam a mesma célula, então se encaixam."""
    spec = SPECIES[sid]
    stages = spec.get("built_stages") or range(1, spec["stages"] + 1)
    elements = list(ELEMENTS) if spec["elements"] else [None]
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
        for el, cols in ELEMENTS.items():
            layers["fx:" + el] = (lambda el, cols: lambda rig, pose: (
                magic_orb(pose["cast"], cols, element=el, at=add(staff_tip(rig, pose), (0.0, ([0.0, 1.0, 1.8, 2.5, 3.0, 3.6][pose["cast"]] * 1.35 + 1.6) if pose["cast"] < 6 else 0.0, 0.0)), big=1.35, push=3.0)(rig)
                if pose.get("staff_cast") else magic_orb(pose["cast"], cols, element=el)(rig))
                if "cast" in pose else None)(el, cols)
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
            "species": sid, "stage": st, "body_height": body_h, "kind": "body", "outfit": outfit},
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
        for el in ELEMENTS:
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
    print("magias:", ", ".join(ELEMENTS), "+ flecha")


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
