#!/usr/bin/env python3
"""Texturas de chão contínuas de cada bioma do continente (tools/world/gen_continent.py),
no estilo do pack (tons chapados, bordas em fiapos, detalhes pequenos).

Cada bioma se reconhece pela ESTRUTURA, mesmo em cinza (pedido do usuário em 22/12:
"é grama colorida com rachadura, cada um ter o seu"):
  forest   tapetes de folha caída sobre musgo, gravetos
  meadow   capim cheio, flores em faixas da mesma cor
  darkwood raízes à flor da terra, agulhas, roda de cogumelos
  cursed   terra morta com chagas redondas, espinheiros, ossos
  hills    degraus de encosta (patamares), pedras aflorando
  redland  barro seco: bacias de placas rachadas (a única rachadura) e poeira lisa
  desert   ondulação de vento que muda de rumo e some, dunas
  ash      flocos de cinza fofa em camadas, galho queimado, brasa rara
  rock     cascalho com lajes soltas
  peak     faces de rocha em ângulo, neve nos côncavos
  swamp    poças ligadas, beira de lama, juncos
  snow     cristas de vento compridas (também em snow_world.png)
(grass usa a textura de tools/tiles/grass_texture.py; lava é do shader)

Os detalhes são recortes do projeto com a cor na rampa do bioma: tufos e flores do
pack (Grass 2 layer), folhas, cipós e gravetos do magecity, pedras do Props.png,
flocos da terra do Forgotten Memories.

Saída: images/TilesetGrass/biomes_world.png — atlas 4x4 de células SIZE x SIZE,
célula i = bioma BIOMES[i] (mesma ordem do gen_continent.py) — e snow_world.png.
Periódicas.

Uso: .venv/bin/python tools/tiles/biome_textures.py
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, label, map_coordinates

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


TUFTS = FLOWERS = LEAVES = VINES = TWIGS = STONES = FLAKES = None


def pecas(arquivo, caixa, minimo=6, fora=()):
    """pedaços soltos (partes ligadas) de um recorte, no formato de stamps()"""
    a = np.array(Image.open(os.path.join(ROOT, arquivo)).convert("RGBA").crop(caixa))
    m = a[..., 3] > 200
    for c in fora:
        m &= ~(a[..., :3] == c).all(-1)
    l, n = label(m, np.ones((3, 3)))
    out = []
    for i in range(1, n + 1):
        ys, xs = np.nonzero(l == i)
        if len(xs) >= minimo:
            out.append((xs - xs.min(), ys - ys.max(), a[ys, xs, :3]))
    return out


def load_stamps():
    global TUFTS, FLOWERS, LEAVES, VINES, TWIGS, STONES, FLAKES
    big_rows = (0, 1, 2, 8, 9, 11, 12, 14, 15)
    TUFTS = stamps((4, 5, 6, 7, 8, 9), big_rows) + stamps((4, 6, 8), (3, 4, 5, 6, 7, 10, 13))
    FLOWERS = [stamps((c,), range(16)) for c in range(4)]            # por cor
    maga = "images/TilesetGrass/magecity.png"
    LEAVES = pecas(maga, (128, 1248, 190, 1300), 8) + pecas(maga, (190, 1192, 224, 1230), 8)
    VINES = pecas(maga, (128, 1184, 188, 1248), 20)
    TWIGS = pecas(maga, (192, 1248, 256, 1300), 12, fora=[(10, 15, 41), (9, 13, 38)])
    TWIGS = [t for t in TWIGS if np.ptp(t[0]) > 10 and len(t[0]) < 300]
    TWIGS += [(x.max() - x, y, c) for x, y, c in TWIGS] + [(-y, -x, c) for x, y, c in TWIGS]           # os três rumos
    LEAVES += [(x.max() - x, y, c) for x, y, c in LEAVES] + [(x, -y, c) for x, y, c in LEAVES]
    STONES = pecas("images/pack/Props.png", (0, 447, 112, 512), 40)
    # floco: losango arredondado da beira de terra do Forgotten Memories
    FLAKES = [f for f in pecas("assets_src/forgotten_memories/TileSet.png", (320, 160, 640, 320), 3) if len(f[0]) < 60]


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


# ─── campos sem cara de grade ────────────────────────────────────────────────

def manso(cells, rng, sx=1, sy=1):
    """ruído periódico sem eixo (ruído branco borrado): mancha não fica quadrada.
    sx/sy = quantas vezes mais denso em cada eixo (formas alongadas)."""
    p = SIZE / cells / 2.6
    n = gaussian_filter(rng.random((SIZE, SIZE)).astype(np.float32), (p / sy, p / sx), mode="wrap")
    return (n - n.min()) / np.ptp(n)


def torto(cells, rng, forca=40, dobras=3, sx=1, sy=1):
    """manso() com o espaço entortado: formas que se enrolam"""
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    n = manso(cells, rng, sx, sy) * .75 + manso(cells * 3, rng, sx, sy) * .25
    ax, ay = manso(dobras, rng) - .5, manso(dobras, rng) - .5
    return map_coordinates(n, [yy + ay * forca * 1.4, xx + ax * forca * 1.4], order=1, mode="grid-wrap")


def faixa(f):
    """0..1 por posto: cortes viram fração da área"""
    o = np.empty(f.size, np.float32)
    o[np.argsort(f, axis=None, kind="stable")] = np.linspace(0, 1, f.size)
    return o.reshape(f.shape)


def rola(m, dy, dx=0):
    return np.roll(np.roll(m, dy, 0), dx, 1)


def um(rng, lista):
    return lista[int(rng.integers(len(lista)))]


def semeia(img, rng, n, mapa, fn, gap=8):
    """scatter com a chance dada por um mapa 0..1"""
    scatter(img, rng, n, lambda im, x, y: fn(im, x, y) if rng.random() < mapa[y, x] else None, gap)


def tufos(img, rng, n, cor, gap, mapa=None):
    semeia(img, rng, n, np.ones((SIZE, SIZE)) if mapa is None else mapa, lambda im, x, y: put(im, um(rng, TUFTS), x, y, cor), gap)


def fio(img, rng, x, y, rumo, comp, grosso, cor, giro=.10):
    """raiz à flor da terra: caminho que serpenteia e afina; luz em cima, sombra embaixo.
    Devolve pontos por onde pode sair um galho."""
    h, dh, pts = rumo, 0., []
    for i in range(int(comp)):
        dh = dh * .9 + (rng.random() - .5) * giro
        h += dh
        x, y = x + np.cos(h), y + np.sin(h) * .8
        r = grosso * (1 - i / comp) + .4
        n = int(np.ceil(r))
        for k in range(-n, n + 3):
            if k > r + 1.6:
                continue
            c = cor[0] if k > r else cor[3] if k < -r + 1 else cor[1] if k > r * .4 else cor[2]
            img[int(y + k) % SIZE, int(x) % SIZE] = c
        if i % 23 == 11:
            pts.append((x, y, h, r, comp - i))
    return pts


# ─── biomas ───────────────────────────────────────────────────────────────────

def forest(rng):
    base = faixa(torto(6, rng))
    img = paint(levels(base, (.30, .78), rng), [(62, 90, 60), (72, 101, 65), (82, 111, 69)])
    tapete = faixa(torto(5, rng, 60))
    mapa = np.clip((tapete - .55) * 5, 0, 1) + .03
    # tapete: folha sobre folha, a de cima mais clara; some em folhas soltas na beira
    r = [[(74, 74, 48), (86, 80, 50), (97, 87, 54)], [(78, 74, 48), (94, 82, 51), (106, 90, 55)],
         [(72, 80, 50), (86, 92, 54), (98, 103, 60)]]
    semeia(img, rng, 9000, mapa, lambda im, x, y: put(im, um(rng, LEAVES), x, y, um(rng, r)), 5)
    claras = [(104, 78, 50), (130, 98, 58), (148, 114, 66)]
    semeia(img, rng, 420, np.clip(mapa, .12, .5), lambda im, x, y: put(im, um(rng, LEAVES), x, y, claras), 20)
    scatter(img, rng, 16, lambda im, x, y: put(im, um(rng, TWIGS), x, y, [(62, 48, 40), (92, 72, 54), (116, 94, 68)]), 60)
    tufos(img, rng, 500, [(50, 78, 54), (66, 96, 62), (84, 116, 70), (98, 130, 78)], 16, 1 - mapa)
    return img


def meadow(rng):
    base = faixa(torto(5, rng))
    img = paint(levels(base, (.28, .74), rng), [(120, 152, 84), (131, 163, 88), (145, 174, 93)])
    tufos(img, rng, 5200, [(116, 149, 82), (124, 157, 86), (140, 170, 92), (156, 182, 102)], 7)       # capim cheio
    trevo = [(108, 142, 78), (122, 156, 84), (150, 178, 98)]
    semeia(img, rng, 1500, faixa(torto(9, rng)) > .80, lambda im, x, y: put(im, um(rng, FLAKES), x, y, trevo), 5)
    # flores em faixas, uma cor por faixa
    for c, corte in zip(FLOWERS, (.90, .91, .93, .92)):
        f = faixa(torto(4, rng, 70, sx=1, sy=2))
        semeia(img, rng, 1500, np.clip((f - corte) * 14, 0, .8) + .004, lambda im, x, y: put(im, um(rng, c), x, y), 11)
    return img


def darkwood(rng):
    base = faixa(torto(6, rng))
    img = paint(levels(base, (.34, .80), rng, bl=False), [(50, 56, 62), (57, 65, 69), (65, 75, 76)])
    ag = [(46, 52, 58), (72, 82, 80), (66, 62, 72), (78, 84, 78)]                                      # agulhas
    scatter(img, rng, 6500, lambda im, x, y: dot(im, x, y, [(i, (i * (x % 3 - 1)) // 2, ag[(x + y) % 4]) for i in range(3)]), 5)
    raiz = [(42, 46, 53), (60, 61, 65), (70, 70, 72), (82, 81, 80)]
    for i in range(16):                                                                                # espalhadas, quase todas num rumo
        x, y = ((i % 4) + rng.random()) * SIZE / 4, ((i // 4) + rng.random()) * SIZE / 4
        rumo = .45 + rng.normal() * .35 + (3.14 if rng.random() < .5 else 0)
        galhos = fio(img, rng, x, y, rumo, rng.integers(110, 210), 2.2 + rng.random() * 1.4, raiz, .035)
        for x, y, h, r, resta in galhos[:4]:
            if rng.random() < .6:
                fio(img, rng, x, y, h + (1 if rng.random() < .5 else -1) * (.4 + rng.random() * .4), resta * .55, r * .7, raiz, .05)
    tufos(img, rng, 260, [(44, 62, 62), (56, 78, 72), (68, 94, 82), (80, 108, 90)], 22)
    chapeus = [(138, 84, 84), (150, 130, 104)]
    for _ in range(3):                                                                                 # roda de cogumelos
        x, y, r = rng.random() * SIZE, rng.random() * SIZE, rng.integers(14, 22)
        for a in np.arange(0, 6.28, .62):
            c = um(rng, chapeus)
            dot(img, int(x + r * np.cos(a)), int(y + r * .6 * np.sin(a)),
                [(0, 0, c), (1, 0, c), (2, 0, c), (0, 1, (44, 48, 54)), (1, 1, (180, 170, 150)), (2, 1, (44, 48, 54))])
    return img


def cursed(rng):
    base = faixa(torto(6, rng))
    img = paint(levels(base, (.30, .76), rng, bl=False), [(72, 60, 78), (80, 67, 85), (88, 75, 92)])
    torrao = [(68, 56, 74), (78, 65, 83), (94, 81, 97)]
    scatter(img, rng, 1500, lambda im, x, y: put(im, um(rng, FLAKES), x, y, torrao), 9)
    # chagas: afundado redondo, beira clara em baixo (luz) e escura em cima, miolo salpicado
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    rugas = pnoise(24, rng) - .5
    salpico = np.kron(rng.random((SIZE // 2, SIZE // 2)), np.ones((2, 2)))
    feitas = []
    for _ in range(400):
        x, y, r = rng.random() * SIZE, rng.random() * SIZE, 6 + 24 * rng.random() ** 2
        dx = (xx - x + SIZE / 2) % SIZE - SIZE / 2
        dy = ((yy - y + SIZE / 2) % SIZE - SIZE / 2) * 1.35
        if len(feitas) >= 34 or any(np.hypot((x - a + SIZE / 2) % SIZE - SIZE / 2, (y - b + SIZE / 2) % SIZE - SIZE / 2) < r + c + 9
                                    for a, b, c in feitas):
            continue
        feitas.append((x, y, r))
        d = np.hypot(dx, dy) / r + rugas * .35
        img[d < 1] = (66, 54, 72)
        img[(d < .70)] = (58, 47, 64)
        img[(d >= .88) & (d < 1.06) & (dy < 0)] = (56, 45, 62)
        img[(d >= .88) & (d < 1.06) & (dy > r * .25)] = (102, 88, 104)
        lodo = (d < .55) & (r > 13) & (salpico > .80)
        img[lodo] = (78, 92, 80)
    esp = [(48, 38, 54), (62, 50, 66), (104, 92, 104)]
    scatter(img, rng, 26, lambda im, x, y: put(im, um(rng, VINES), x, y, esp), 60)
    bone, bd = (190, 180, 170), (140, 128, 128)
    scatter(img, rng, 12, lambda im, x, y: dot(im, x, y, [(0, 0, bone), (1, 0, bone), (2, 0, bone), (3, 0, bone), (4, 1, bone), (0, 1, bd),
                                                          (1, 1, bd), (3, 1, bd)]), 60)
    tufos(img, rng, 60, [(62, 52, 66), (92, 82, 92), (112, 102, 108), (128, 118, 120)], 40)
    return img


def hills(rng):
    f = torto(3, rng, 60, 2)
    f = (f - f.min()) / np.ptp(f)
    n = 9
    d = np.floor(f * n + (pnoise(32, rng) - .5) * .25).astype(int)
    T = np.array([(133, 137, 78), (139, 143, 81), (146, 149, 85), (152, 154, 88)], np.uint8)
    img = T[np.array([0, 1, 2, 3, 2, 1, 0, 1, 2, 3, 2])[d]].copy()
    tufos(img, rng, 900, [(124, 128, 74), (136, 139, 79), (152, 152, 88), (168, 164, 98)], 12)
    # degrau: em cima fiapos claros, embaixo a face de terra e a sombra curta
    j = np.abs(blades(rng))
    desce = d > rola(d, -1)                                                                           # o de baixo é mais fundo
    alt = (pnoise(20, rng) * 5).astype(int)
    for k in range(6, -1, -1):
        q = rola(desce, k) & (k <= alt)
        c = (120, 104, 66) if k < 3 else (108, 94, 62) if k < 4 else (126, 126, 74)
        img[q] = c
    for k in range(1, 5):
        img[rola(desce, -k) & (k <= 1 + j)] = (166, 164, 98)
    sobe = d > rola(d, 1)
    img[sobe & (rng.random(d.shape) < .5)] = (160, 160, 94)
    pedra = [(104, 98, 82), (134, 127, 106), (156, 150, 126), (174, 168, 142)]
    scatter(img, rng, 12, lambda im, x, y: put(im, um(rng, STONES), x, y, pedra), 90)
    scatter(img, rng, 110, lambda im, x, y: dot(im, x, y, pebble((168, 162, 134), (116, 108, 78))), 26)
    return img


def redland(rng):
    base = faixa(torto(5, rng))
    img = paint(levels(base, (.30, .74), rng, bl=False), [(150, 86, 62), (160, 94, 66), (170, 103, 72)])
    bacia = faixa(torto(4, rng, 60)) + (pnoise(30, rng) - .5) * .10
    f1, f2, ids = voronoi(17, rng, (1.0, 1.3))
    gap = f2 - f1
    dentro = np.random.default_rng(5).random(ids.max() + 1)[ids] * .16 + bacia > .60                   # placa inteira ou nada
    tom = np.array([(154, 89, 63), (164, 98, 69), (174, 107, 76)], np.uint8)[np.random.default_rng(3).integers(0, 3, ids.max() + 1)[ids]]
    img[dentro] = tom[dentro]
    larga = 1.0 + np.clip((bacia - .5) * 3, 0, 1.4)
    img[dentro & (gap < larga)] = (118, 64, 48)
    img[dentro & (gap >= larga) & (gap < larga + 1.2) & rola(gap < larga, 2)] = (186, 122, 88)        # luz na beira de cima
    # poeira lisa: riscos curtos de vento e pedrinhas
    po = [(146, 83, 60), (174, 108, 76)]
    semeia(img, rng, 900, (~dentro).astype(float), lambda im, x, y: dot(im, x, y, [(i, 0, po[(x + y) % 2]) for i in range(3 + x % 6)]), 9)
    semeia(img, rng, 220, (~dentro).astype(float), lambda im, x, y: dot(im, x, y, pebble((188, 128, 98), (118, 66, 50))), 14)
    tufos(img, rng, 45, [(122, 78, 52), (150, 104, 66), (176, 134, 84), (194, 156, 102)], 44)
    return img


def desert(rng):
    yy = np.mgrid[0:SIZE, 0:SIZE][0].astype(np.float32)
    # nada de marco: calmaria grande ou onda comprida denuncia a repetição a cada 512 px;
    # as ondas vêm em grupos curtos do mesmo tamanho, espalhados por igual
    duna = faixa(torto(9, rng, 34, 2))
    fase = yy * 36 / SIZE + (torto(7, rng, 24) - .5) * 2.6 + (pnoise(17, rng) - .5) * .9 + (pnoise(34, rng) - .5) * .35
    dente = fase - np.floor(fase)
    forca = faixa(torto(15, rng, 26, 2)) + (pnoise(48, rng) - .5) * .3
    img = paint(np.digitize(duna + (pnoise(32, rng) - .5) * .05, (.22, .78)), [(225, 180, 115), (229, 185, 120), (233, 191, 127)])
    clara, sombra = (241, 204, 142), (214, 167, 105)
    img[(dente < .15 + .11 * forca) & (forca > .42)] = clara
    img[(dente > .84 - .06 * forca) & (forca > .54)] = sombra
    graos = [(210, 162, 102), (242, 208, 150)]
    scatter(img, rng, 900, lambda im, x, y: dot(im, x, y, [(0, 0, graos[(x + y) % 2])]), 8)
    scatter(img, rng, 90, lambda im, x, y: dot(im, x, y, pebble((198, 156, 112), (164, 118, 80))), 28)
    tufos(img, rng, 14, [(176, 140, 88), (190, 154, 96), (202, 170, 108), (212, 184, 122)], 100)
    return img


def ash(rng):
    f = torto(5, rng, 60)
    base = faixa(f)
    T = [(57, 52, 53), (65, 59, 59), (73, 67, 66), (83, 77, 75)]
    img = paint(np.digitize(base, (.28, .62, .88)), T)
    # flocos: camada sobre camada, cada um com o pé na sombra; mais claros no alto dos montes
    def floco(im, x, y):
        k = int(np.clip(base[y, x] * 3.4 + rng.random() - .5, 0, 3))
        c = T[k]
        xs, ys, _ = um(rng, FLAKES)
        im[(ys + y + 1) % SIZE, (xs + x) % SIZE] = tuple(int(v * .70) for v in c)
        im[(ys + y) % SIZE, (xs + x) % SIZE] = c
        im[(ys.min() + y) % SIZE, (xs[ys == ys.min()] + x) % SIZE] = tuple(min(255, v + 17) for v in c)
    scatter(img, rng, 5200, floco, 7)
    carvao = [(34, 29, 31), (46, 40, 41), (92, 84, 82)]
    scatter(img, rng, 15, lambda im, x, y: put(im, um(rng, TWIGS), x, y, carvao), 80)
    scatter(img, rng, 160, lambda im, x, y: dot(im, x, y, pebble((52, 46, 47), (34, 30, 31))), 22)
    # brasa: ninhos pequenos e raros
    for _ in range(9):
        x, y = rng.random() * SIZE, rng.random() * SIZE
        for _ in range(int(rng.integers(5, 12))):
            a, b = int(x + rng.normal() * 6), int(y + rng.normal() * 4)
            dot(img, a, b, [(-1, 0, (92, 48, 40)), (1, 0, (92, 48, 40)), (0, 1, (74, 42, 38)), (0, 0, um(rng, [(206, 100, 52), (232, 142, 70)]))])
    return img


def rockfloor(rng):
    """cascalho com lajes soltas: pedra solta por todo lado, laje inteira de vez em quando"""
    base = faixa(torto(5, rng))
    img = paint(np.digitize(base + (pnoise(40, rng) - .5) * .1, (.32, .74)), [(110, 106, 108), (118, 114, 114), (126, 122, 120)])
    seixos = [[(92, 88, 92), (128, 123, 121), (144, 139, 134)], [(96, 92, 94), (120, 116, 116), (136, 131, 128)],
              [(90, 87, 92), (112, 109, 113), (128, 125, 127)]]
    dens = np.clip(faixa(torto(6, rng, 50)) * 1.3 - .15, .05, 1)

    def seixo(im, x, y):
        w, h, c = int(rng.integers(3, 8)), int(rng.integers(2, 5)), um(rng, seixos)
        for b in range(h + 1):
            for a in range(w):
                if (a in (0, w - 1)) and b in (0, h - 1, h):
                    continue
                dot(im, x + a, y + b, [(0, 0, c[0] if b == h else c[2] if b == 0 or (a < 2 and b < h - 1) else c[1])])
    semeia(img, rng, 12000, dens, seixo, 6)
    # lajes: células sorteadas, afastadas, de borda quebrada
    f1, f2, ids = voronoi(9, rng, (.8, 1.25))
    laje = (np.random.default_rng(8).random(ids.max() + 1)[ids] < .24) \
        & (f2 - f1 + (pnoise(48, rng) - .5) * 5 > 5 + 16 * np.random.default_rng(9).random(ids.max() + 1)[ids])
    tom = np.array([(119, 115, 115), (126, 122, 120), (132, 128, 124)], np.uint8)[np.random.default_rng(4).integers(0, 3, ids.max() + 1)[ids]]
    for k in (3, 2, 1):
        img[rola(laje, k, k // 2) & ~laje] = (90, 86, 90)
    img[laje] = tom[laje]
    img[laje & ~rola(laje, 1)] = (146, 141, 135)
    img[laje & ~rola(laje, 0, 1)] = (139, 134, 129)
    img[laje & ~rola(laje, -1)] = (104, 100, 102)
    lasca = np.abs(pnoise(12, rng) - .5) < .010
    img[laje & lasca & (pnoise(7, rng) > .55)] = (110, 106, 108)
    scatter(img, rng, 4, lambda im, x, y: put(im, um(rng, STONES), x, y, [(84, 80, 86), (118, 113, 114), (134, 129, 126), (148, 142, 137)]), 110)
    tufos(img, rng, 55, [(84, 96, 74), (98, 112, 82), (114, 128, 92), (128, 142, 104)], 44)
    return img


def peak(rng):
    """faces de rocha em ângulo (cada face um tom chapado, como as pedras do pack) e neve nos côncavos"""
    a1, a2, ia = voronoi(8, rng, (.6, 1.3))
    b1, b2, ib = voronoi(20, rng, (1.35, .7))
    gr, gf = np.random.default_rng(11).random(ia.max() + 1), np.random.default_rng(12).random(ib.max() + 1)
    n = gr[ia] * .62 + gf[ib] * .38
    T = np.array([(74, 73, 84), (82, 81, 91), (90, 88, 98), (99, 97, 105), (109, 106, 112)], np.uint8)
    lv = np.digitize(faixa(n), (.16, .42, .70, .90))
    img = T[lv].copy()
    muda = lv != rola(lv, 1)
    img[muda & (lv > rola(lv, 1))] = (122, 119, 124)                                                  # quina que pega luz
    scatter(img, rng, 260, lambda im, x, y: dot(im, x, y, pebble((116, 113, 119), (66, 65, 76))), 16)
    f = faixa(torto(11, rng, 40)) - (gr[ia] - .5) * .14 + (pnoise(44, rng) - .5) * .05
    neve = f > .93
    for k in (1, 2):
        img[rola(neve, k) & ~neve] = (68, 68, 82)
    img[neve] = (140, 148, 164)
    img[f > .955] = (152, 160, 175)
    img[neve & ~rola(neve, -1)] = (120, 127, 144)
    img[neve & ~rola(neve, 1)] = (166, 174, 188)
    return img


def swamp(rng):
    f = torto(17, rng, 30)
    p = faixa(f) + (pnoise(34, rng) - .5) * .035
    img = paint(np.digitize(p, (.22, .50)), [(88, 94, 62), (80, 86, 58), (73, 77, 54)])                # capim ralo -> lama
    mapa = np.clip((.52 - p) * 4, 0, 1)
    tufos(img, rng, 1700, [(66, 80, 48), (78, 94, 56), (92, 108, 64), (102, 120, 72)], 10, mapa)
    img[p > .68] = (67, 69, 51)                                                                       # lama molhada
    agua = p > .80
    img[agua] = (66, 81, 68)
    img[p > .87] = (61, 77, 68)
    img[p > .96] = (57, 73, 67)
    img[agua & ~rola(agua, 1)] = (44, 52, 44)                                                         # barranco que faz sombra na água
    img[agua & rola(agua, 1) & ~rola(agua, 2)] = (50, 66, 62)
    img[agua & ~rola(agua, -1)] = (84, 98, 80)
    marolas = [(82, 100, 84), (76, 93, 78)]
    semeia(img, rng, 420, (p > .84).astype(float), lambda im, x, y: dot(im, x, y, [(i, 0, marolas[x % 2]) for i in range(4 + x % 7)]), 12)
    # furos e bolhas na lama
    semeia(img, rng, 900, ((p > .5) & (p < .78)).astype(float), lambda im, x, y: dot(im, x, y, [(0, 0, (54, 56, 44)), (1, 0, (54, 56, 44)),
                                                                                             (0, 1, (92, 94, 68))]), 7)
    junco = [(56, 72, 42), (82, 100, 54), (108, 124, 66), (134, 142, 82)]
    semeia(img, rng, 1500, ((p > .72) & (p < .82)) * .55, lambda im, x, y: put(im, um(rng, TUFTS), x, y, junco), 9)
    g, e = (86, 120, 72), (66, 98, 62)

    def vitoria(im, x, y):
        dot(im, x, y, [(1, -1, g), (2, -1, g), (3, -1, g), (0, 0, g), (1, 0, g), (2, 0, e), (3, 0, g), (4, 0, g), (0, 1, e), (1, 1, g), (2, 1, g),
                       (3, 1, g), (4, 1, e), (1, 2, e), (2, 2, e), (3, 2, e)])
        if rng.random() < .15:
            dot(im, x + 1, y - 1, [(0, 0, (214, 176, 190)), (1, 0, (214, 176, 190))])
    semeia(img, rng, 700, np.clip((p - .84) * 4, 0, .4), vitoria, 11)
    return img


def snow(rng):
    """cristas de vento: compridas, quase deitadas, luz em cima e sombra azulada embaixo"""
    k = SIZE // 512
    largo = faixa(torto(4 * k, rng, 60, 2 * k))
    img = paint(np.digitize(largo + (pnoise(40 * k, rng) - .5) * .06, (.24, .72)), [(210, 218, 229), (217, 224, 233), (225, 230, 238)])
    # crista = onde o relevo alongado corta o meio: linha solta que afina nas pontas
    for _ in range(3):
        f = torto(5 * k, rng, 26, 4 * k, 1, 4) - .5
        corta = manso(9 * k, rng, 1, 1.5)
        q = (f > np.median(f)) & ~rola(f > np.median(f), 1)
        for d, c, m in ((3, (211, 219, 230), .62), (2, (204, 213, 226), .56), (1, (197, 207, 222), .50), (0, (240, 244, 248), .46), (-1, (232, 237, 243), .60)):
            img[rola(q & (corta > m), d)] = c
    scatter(img, rng, 260 * k * k, lambda im, x, y: dot(im, x, y, [(0, 0, (246, 249, 252))]), 16)
    tufos(img, rng, 14 * k * k, [(120, 132, 128), (146, 156, 150), (176, 186, 184), (206, 214, 218)], 70)
    return img


FAZ = {"forest": forest, "meadow": meadow, "darkwood": darkwood, "cursed": cursed, "hills": hills, "redland": redland,
       "desert": desert, "ash": ash, "rock": rockfloor, "snow": snow, "swamp": swamp, "peak": peak}


def main():
    global SIZE
    load_stamps()
    grass = np.array(Image.open(GRASS).convert("RGB"))[:SIZE, :SIZE]
    atlas = np.zeros((SIZE * 4, SIZE * 4, 3), np.uint8)
    for i, b in enumerate(BIOMES):
        t = grass if b == "grass" else FAZ[b](np.random.default_rng(100 + i)) if b in FAZ else 0
        atlas[(i // 4) * SIZE:(i // 4 + 1) * SIZE, (i % 4) * SIZE:(i % 4 + 1) * SIZE] = t
        print("ok", b)
    Image.fromarray(atlas).save(OUT, optimize=True)
    SIZE = 1024                                                      # a neve do jogo tem a folha dela
    Image.fromarray(snow(np.random.default_rng(111))).save(SNOW, optimize=True)
    print("->", OUT, SNOW)


if __name__ == "__main__":
    main()
