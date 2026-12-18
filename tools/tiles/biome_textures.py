#!/usr/bin/env python3
"""Texturas de chão contínuas de cada bioma do continente (tools/world/gen_continent.py),
no estilo do pack (tons chapados, bordas em fiapos, detalhes pequenos).

Cada bioma tem desenho próprio (não é a grama recolorida):
  forest   chão de floresta: musgo, folhas caídas, gravetos, samambaias
  meadow   campo florido: grama clara, muitas flores
  darkwood musgo azulado escuro, folhas escuras, cogumelos
  cursed   terra morta arroxeada com rachaduras, ossinhos, brilho doentio
  hills    capim oliva, pedrinhas, tufos secos
  redland  barro seco rachado em placas
  desert   areia com ondulações de vento, pedrinhas, arbustos secos
  ash      cinza vulcânica, fendas com brasa, pedrinhas pretas
  rock     lajes de pedra com juntas, musgo, cascalho
  peak     rocha escura de cume, fendas fundas, pontos de neve
  swamp    lama com poças, juncos e vitórias-régias
(grass e snow usam as texturas de tools/tiles/grass_texture.py; lava é do shader)

Saída: images/TilesetGrass/biomes_world.png — atlas 4x4 de células SIZE x SIZE,
célula i = bioma BIOMES[i] (mesma ordem do gen_continent.py). Periódicas.

Uso: .venv/bin/python tools/tiles/biome_textures.py
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "world"))
LAYER2 = os.path.join(ROOT, "images", "pack", "Grass 2 layer.png")
GRASS = os.path.join(ROOT, "images", "TilesetGrass", "grass_world.png")
SNOW = os.path.join(ROOT, "images", "TilesetGrass", "snow_world.png")
OUT = os.path.join(ROOT, "images", "TilesetGrass", "biomes_world.png")
SIZE = 512
BIOMES = ["grass", "forest", "meadow", "darkwood", "cursed", "hills", "redland",
          "desert", "ash", "lava", "rock", "snow", "swamp", "peak"]
C = 32


# ─── ruído periódico ──────────────────────────────────────────────────────────

def pnoise(cells, rng):
    g = rng.random((cells, cells)).astype(np.float32)
    t = np.arange(SIZE, dtype=np.float32) * cells / SIZE
    i0 = np.floor(t).astype(int)
    f = t - i0
    f = f * f * (3 - 2 * f)
    i1 = (i0 + 1) % cells
    i0 %= cells
    a = g[i0][:, i0]; b = g[i0][:, i1]; c = g[i1][:, i0]; d = g[i1][:, i1]
    fx, fy = f[None, :], f[:, None]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(cells, rng, octaves=3):
    s = sum(pnoise(cells * 2 ** o, rng) * 0.5 ** o for o in range(octaves))
    s = s - s.min()
    return s / s.max()


def voronoi(cells, rng, squash=(1.0, 1.0)):
    """F1, F2 (px) e id da célula; pontos numa grade cells x cells (periódico)."""
    pts = rng.random((cells, cells, 2))
    step = SIZE / cells
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    gx, gy = (xx // step).astype(int), (yy // step).astype(int)
    f1 = np.full((SIZE, SIZE), 1e9, np.float32)
    f2 = np.full((SIZE, SIZE), 1e9, np.float32)
    ids = np.zeros((SIZE, SIZE), np.int32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx, cy = gx + dx, gy + dy
            p = pts[cy % cells, cx % cells]
            px = (cx + 0.1 + p[..., 0] * 0.8) * step
            py = (cy + 0.1 + p[..., 1] * 0.8) * step
            d = np.hypot((xx - px) * squash[0], (yy - py) * squash[1])
            idn = (cy % cells) * cells + (cx % cells)
            closer = d < f1
            f2 = np.where(closer, f1, np.minimum(f2, d))
            ids = np.where(closer, idn, ids)
            f1 = np.where(closer, d, f1)
    return f1, f2, ids


def blades(rng):
    """deslocamento vertical por coluna (fiapos na borda das manchas, como no pack)"""
    j = np.where(rng.random((SIZE // 5 + 1, SIZE)) < 0.45, 0, rng.integers(-4, 5, (SIZE // 5 + 1, SIZE)))
    yy = np.arange(SIZE)[:, None] // 5
    return j[yy, np.arange(SIZE)[None, :]]


def levels(field, cuts, rng, bl=True):
    """campo 0..1 -> índice de tom, com bordas em fiapos verticais e pontinhos soltos"""
    if bl:
        off = blades(rng)
        rows = (np.arange(SIZE)[:, None] + off) % SIZE
        field = field[rows, np.arange(SIZE)[None, :]]
    field = field + (rng.random(field.shape) - 0.5) * 0.015
    return np.digitize(field, cuts)


def paint(lv, tones):
    tones = np.array(tones, np.uint8)
    return tones[np.clip(lv, 0, len(tones) - 1)].copy()


# ─── carimbos do pack (tufos, flores) ─────────────────────────────────────────

def stamps(cols, rows):
    sheet = Image.open(LAYER2).convert("RGBA")
    px = np.array(sheet)
    out = []
    for cx in cols:
        for cy in rows:
            cell = px[cy * C:(cy + 1) * C, cx * C:(cx + 1) * C]
            ys, xs = np.nonzero(cell[..., 3] > 0)
            if len(xs) >= 2:
                out.append((xs - xs.min(), ys - ys.max(), cell[ys, xs, :3]))
    return out


TUFTS = None
FLOWERS = None


def load_stamps():
    global TUFTS, FLOWERS
    big_rows = (0, 1, 2, 8, 9, 11, 12, 14, 15)
    TUFTS = stamps((4, 5, 6, 7, 8, 9), big_rows) + stamps((4, 6, 8), (3, 4, 5, 6, 7, 10, 13))
    FLOWERS = stamps((0, 1, 2, 3), range(16))


def put(img, spr, x, y, color=None, shade=None):
    xs, ys, cs = spr
    X, Y = (xs + x) % SIZE, (ys + y) % SIZE
    if color is None:
        img[Y, X] = cs
    else:
        lum = cs.astype(np.float32).mean(axis=1)
        k = (lum - lum.min()) / max(1.0, lum.max() - lum.min())
        cols = np.array(color, np.float32)
        idx = np.clip((k * (len(color) - 1)).round().astype(int), 0, len(color) - 1)
        img[Y, X] = cols[idx].astype(np.uint8)


def scatter(img, rng, n, fn, gap=8):
    taken = set()
    for _ in range(n):
        x, y = int(rng.integers(0, SIZE)), int(rng.integers(0, SIZE))
        g = (x // gap, y // gap)
        if g in taken:
            continue
        taken.add(g)
        fn(img, x, y)


def dot(img, x, y, pix):
    for dx, dy, c in pix:
        img[(y + dy) % SIZE, (x + dx) % SIZE] = c


def pebble(c_light, c_dark):
    return [(0, 0, c_light), (1, 0, c_light), (0, 1, c_dark), (1, 1, c_dark)]


def bigpebble(c_light, c_mid, c_dark):
    return [(1, 0, c_light), (2, 0, c_light), (0, 1, c_light), (1, 1, c_mid), (2, 1, c_mid), (3, 1, c_mid),
            (0, 2, c_dark), (1, 2, c_dark), (2, 2, c_dark), (3, 2, c_dark)]


# ─── biomas ───────────────────────────────────────────────────────────────────

def patches(rng, tones, cuts=(0.33, 0.68), big=6, mid=16):
    f = pnoise(big, rng) * 0.65 + pnoise(mid, rng) * 0.27 + pnoise(48, rng) * 0.08
    return paint(levels(f, cuts, rng), tones)


def forest(rng):
    T = [(58, 88, 62), (74, 104, 68), (92, 118, 72)]
    img = patches(rng, T, (0.36, 0.7))
    leaves = [(168, 120, 60), (140, 96, 52), (186, 150, 70), (120, 70, 46)]
    dens = pnoise(5, rng)

    def leaf(im, x, y):
        if rng.random() > dens[y, x] * 1.3:
            return
        c = leaves[int(rng.integers(0, len(leaves)))]
        sh = [(0, 0), (1, 0), (0, 1)] if rng.random() < 0.5 else [(0, 0), (1, 1), (1, 0)]
        dot(im, x, y, [(a, b, c) for a, b in sh])
    scatter(img, rng, 2600, leaf, 6)

    def twig(im, x, y):
        c = (96, 70, 48)
        L = int(rng.integers(3, 7))
        d = 1 if rng.random() < 0.5 else -1
        dot(im, x, y, [(i, (i * d) // 2, c) for i in range(L)])
    scatter(img, rng, 220, twig, 20)
    fern = [(40, 70, 50), (60, 96, 60), (84, 122, 70), (110, 140, 80)]
    scatter(img, rng, 500, lambda im, x, y: put(im, TUFTS[int(rng.integers(0, len(TUFTS)))], x, y, fern), 16)
    return img


def meadow(rng):
    T = [(112, 148, 80), (138, 170, 90), (170, 186, 100)]
    img = patches(rng, T, (0.3, 0.66))
    tuft = [(96, 130, 72), (126, 160, 86), (162, 184, 100), (196, 206, 130)]
    scatter(img, rng, 1400, lambda im, x, y: put(im, TUFTS[int(rng.integers(0, len(TUFTS)))], x, y, tuft), 14)
    dens = pnoise(7, rng)

    def fl(im, x, y):
        if rng.random() < dens[y, x] * 1.4:
            put(im, FLOWERS[int(rng.integers(0, len(FLOWERS)))], x, y)
    scatter(img, rng, 1500, fl, 10)
    return img


def darkwood(rng):
    T = [(44, 52, 62), (56, 68, 72), (72, 86, 80)]
    img = patches(rng, T, (0.38, 0.72))
    leaves = [(96, 80, 110), (74, 96, 90), (120, 104, 128), (64, 58, 76)]
    scatter(img, rng, 2600, lambda im, x, y: dot(im, x, y, [(0, 0, leaves[x % 4]), (1, 0, leaves[x % 4]), (0, 1, leaves[(x + 1) % 4])]), 6)
    moss = [(40, 58, 60), (54, 80, 72), (70, 100, 84), (90, 120, 96)]
    scatter(img, rng, 380, lambda im, x, y: put(im, TUFTS[int(rng.integers(0, len(TUFTS)))], x, y, moss), 18)

    def mush(im, x, y):
        cap = [(150, 60, 70), (120, 90, 170), (190, 170, 120)][int(rng.integers(0, 3))]
        st = (210, 200, 180)
        dot(im, x, y, [(0, 0, cap), (1, 0, cap), (2, 0, cap), (1, 1, st), (1, 2, st)])
    scatter(img, rng, 120, mush, 30)
    return img


def cursed(rng):
    T = [(58, 46, 66), (74, 60, 82), (92, 78, 98)]
    img = patches(rng, T, (0.35, 0.7))
    f1, f2, _ = voronoi(9, rng)
    crack = (f2 - f1) < 1.3
    keep = pnoise(10, rng) > 0.42
    img[crack & keep] = (38, 28, 44)
    edge = ((f2 - f1) < 2.4) & ~crack & keep
    img[edge] = (66, 52, 74)
    bone = (214, 206, 190)
    bdark = (160, 150, 140)

    def bones(im, x, y):
        if rng.random() < 0.5:
            dot(im, x, y, [(0, 0, bone), (1, 0, bone), (2, 0, bone), (3, 0, bone), (0, 1, bdark), (3, 1, bdark)])
        else:
            dot(im, x, y, [(0, 0, bone), (1, 1, bone), (2, 2, bdark)])
    scatter(img, rng, 70, bones, 40)
    glow = [(120, 190, 110), (90, 150, 90)]
    scatter(img, rng, 260, lambda im, x, y: dot(im, x, y, [(0, 0, glow[0]), (1, 0, glow[1])]), 18)
    dead = [(70, 64, 70), (96, 88, 90), (120, 112, 110), (140, 132, 126)]
    scatter(img, rng, 420, lambda im, x, y: put(im, TUFTS[int(rng.integers(0, len(TUFTS)))], x, y, dead), 18)
    return img


def hills(rng):
    T = [(118, 124, 70), (146, 148, 82), (172, 166, 96)]
    img = patches(rng, T, (0.32, 0.68))
    dry = [(130, 120, 64), (170, 156, 80), (200, 184, 104), (224, 208, 140)]
    scatter(img, rng, 1100, lambda im, x, y: put(im, TUFTS[int(rng.integers(0, len(TUFTS)))], x, y, dry), 14)
    scatter(img, rng, 380, lambda im, x, y: dot(im, x, y, pebble((176, 170, 150), (126, 120, 104))), 14)
    scatter(img, rng, 40, lambda im, x, y: put(im, FLOWERS[int(rng.integers(0, len(FLOWERS)))], x, y), 40)
    return img


def redland(rng):
    f1, f2, ids = voronoi(20, rng, (1.0, 1.25))
    tone = pnoise(6, rng)
    plate = np.random.default_rng(3).random(ids.max() + 1)[ids]
    T = np.array([(150, 82, 58), (172, 102, 68), (192, 124, 84)], np.uint8)
    lv = np.digitize(tone * 0.7 + plate * 0.3, (0.38, 0.66))
    img = T[lv].copy()
    gap = f2 - f1
    img[gap < 1.4] = (98, 50, 40)
    img[(gap >= 1.4) & (gap < 2.6)] = (128, 66, 48)
    # luz na borda de cima de cada placa
    hi = (gap > 2.6) & (gap < 3.6) & (np.roll(gap, 2, axis=0) < 2.0)
    img[hi] = (206, 146, 102)
    scatter(img, rng, 260, lambda im, x, y: dot(im, x, y, pebble((184, 120, 90), (110, 60, 44))), 18)
    dry = [(130, 84, 52), (166, 120, 70), (196, 156, 96), (220, 190, 130)]
    scatter(img, rng, 200, lambda im, x, y: put(im, TUFTS[int(rng.integers(0, len(TUFTS)))], x, y, dry), 28)
    return img


def desert(rng):
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    warp = pnoise(4, rng) * 60 + pnoise(12, rng) * 10
    k = 2 * np.pi * 26 / SIZE        # 26 ondas por período (periódico em y)
    wave = np.sin(yy * k + warp * 0.18 + np.sin(xx * 2 * np.pi * 3 / SIZE) * 2.0)
    base = pnoise(5, rng)
    T = [(206, 152, 92), (222, 174, 108), (234, 192, 126), (244, 214, 156)]
    lv = np.digitize(base, (0.3, 0.7))
    lv = np.where(wave > 0.82, lv + 1, lv)
    lv = np.where(wave < -0.9, lv - 1, lv)
    img = paint(np.clip(lv, 0, 3), T)
    scatter(img, rng, 300, lambda im, x, y: dot(im, x, y, pebble((200, 150, 110), (150, 104, 72))), 16)
    scatter(img, rng, 40, lambda im, x, y: dot(im, x, y, bigpebble((214, 170, 130), (176, 128, 92), (130, 90, 64))), 50)
    shrub = [(120, 96, 60), (150, 124, 72), (178, 152, 92), (200, 180, 120)]
    scatter(img, rng, 70, lambda im, x, y: put(im, TUFTS[int(rng.integers(0, len(TUFTS)))], x, y, shrub), 50)
    return img


def ash(rng):
    T = [(46, 40, 42), (62, 54, 52), (80, 70, 66)]
    img = patches(rng, T, (0.38, 0.72))
    f1, f2, _ = voronoi(7, rng)
    gap = f2 - f1
    keep = pnoise(8, rng) > 0.55
    img[(gap < 1.2) & keep] = (30, 24, 26)
    hot = (gap < 0.7) & keep & (pnoise(6, rng) > 0.62)
    img[hot] = (220, 96, 40)
    img[(gap >= 0.7) & (gap < 1.4) & hot.copy()] = (150, 50, 30)
    ember = [(240, 130, 50), (200, 80, 36)]
    scatter(img, rng, 160, lambda im, x, y: dot(im, x, y, [(0, 0, ember[(x + y) % 2])]), 22)
    scatter(img, rng, 420, lambda im, x, y: dot(im, x, y, pebble((70, 64, 64), (24, 20, 22))), 12)
    scatter(img, rng, 60, lambda im, x, y: dot(im, x, y, bigpebble((84, 76, 74), (52, 46, 46), (26, 22, 24))), 44)
    return img


def rockfloor(rng, dark=False):
    """rocha natural: manchas de tom, fendas soltas (não é calçamento), cascalho, pedras"""
    if dark:
        T = [(70, 68, 78), (88, 86, 94), (106, 102, 108)]
        J, S, L = (40, 38, 46), (58, 56, 64), (130, 126, 130)
    else:
        T = [(106, 102, 106), (124, 120, 120), (144, 138, 134)]
        J, S, L = (70, 68, 74), (90, 86, 90), (170, 164, 156)
    f = pnoise(5, rng) * 0.6 + pnoise(14, rng) * 0.3 + pnoise(40, rng) * 0.1
    img = paint(levels(f, (0.36, 0.68), rng, bl=False), T)
    f1, f2, _ = voronoi(8, rng, (0.8, 1.2))
    gap = f2 - f1
    keep = pnoise(9, rng) > 0.5
    crack = (gap < 1.1) & keep
    img[crack] = J
    img[(gap >= 1.1) & (gap < 2.2) & keep & (np.roll(gap, 2, axis=0) < 1.1)] = L     # luz na borda de cima
    img[(gap >= 1.1) & (gap < 2.2) & keep & (np.roll(gap, -2, axis=0) < 1.1)] = S    # sombra embaixo
    scatter(img, rng, 700, lambda im, x, y: dot(im, x, y, pebble(L, S)), 9)
    scatter(img, rng, 90, lambda im, x, y: dot(im, x, y, bigpebble(L, T[1], J)), 36)
    if dark:
        snow = [(220, 226, 234), (190, 198, 210)]
        scatter(img, rng, 300, lambda im, x, y: dot(im, x, y, [(0, 0, snow[0]), (1, 0, snow[0]), (0, 1, snow[1])]), 14)
    else:
        moss = [(70, 90, 64), (88, 110, 74), (108, 128, 82), (130, 146, 96)]
        scatter(img, rng, 160, lambda im, x, y: put(im, TUFTS[int(rng.integers(0, len(TUFTS)))], x, y, moss), 30)
    return img


def swamp(rng):
    T = [(56, 64, 46), (70, 80, 54), (88, 96, 62)]
    img = patches(rng, T, (0.34, 0.7))
    pud = pnoise(9, rng) * 0.7 + pnoise(26, rng) * 0.3
    water = pud > 0.66
    img[water] = (52, 78, 76)
    img[water & (pud > 0.74)] = (44, 66, 68)
    rim = water & ~np.roll(water, 1, axis=0)
    img[rim] = (40, 50, 38)                                         # beirada de lama
    shine = water & ~np.roll(water, -2, axis=0) & (np.arange(SIZE)[None, :] % 5 < 2)
    img[shine] = (98, 130, 120)
    reed = [(48, 70, 40), (70, 100, 52), (96, 126, 62), (130, 150, 80)]

    def reeds(im, x, y):
        if water[y % SIZE, x % SIZE]:
            return
        put(im, TUFTS[int(rng.integers(0, len(TUFTS)))], x, y, reed)
    scatter(img, rng, 900, reeds, 14)

    def lily(im, x, y):
        if not water[y % SIZE, x % SIZE]:
            return
        g, d = (84, 130, 70), (60, 100, 56)
        dot(im, x, y, [(0, 0, g), (1, 0, g), (2, 0, g), (0, 1, d), (1, 1, g), (2, 1, d)])
        if rng.random() < 0.3:
            dot(im, x + 1, y - 1, [(0, 0, (230, 180, 200))])
    scatter(img, rng, 900, lily, 12)
    return img


def main():
    load_stamps()
    rng = np.random.default_rng(31)
    grass = np.array(Image.open(GRASS).convert("RGB"))[:SIZE, :SIZE]
    snow = np.array(Image.open(SNOW).convert("RGB"))[:SIZE, :SIZE]
    lava = np.zeros((SIZE, SIZE, 3), np.uint8)
    make = {"grass": lambda r: grass, "snow": lambda r: snow, "lava": lambda r: lava,
            "forest": forest, "meadow": meadow, "darkwood": darkwood, "cursed": cursed, "hills": hills,
            "redland": redland, "desert": desert, "ash": ash, "rock": rockfloor,
            "peak": lambda r: rockfloor(r, True), "swamp": swamp}
    atlas = np.zeros((SIZE * 4, SIZE * 4, 3), np.uint8)
    for i, b in enumerate(BIOMES):
        t = make[b](np.random.default_rng(100 + i))
        atlas[(i // 4) * SIZE:(i // 4 + 1) * SIZE, (i % 4) * SIZE:(i % 4 + 1) * SIZE] = t
        print("ok", b)
    Image.fromarray(atlas).save(OUT, optimize=True)
    print("->", OUT)


if __name__ == "__main__":
    main()
