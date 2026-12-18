"""Floresta do mapa de teste com as árvores do pack (usado por build_world.py).

1. strip_old_trees: apaga do mapa carregado (só em memória) todas as árvores e
   plantas antigas — a parte de vegetação do tiletree.png e o tree.png da
   camada de árvores. O .tmj não muda.
2. plant: sorteia árvores novas (variantes de images/pack/trees.json) em grama
   ou neve livres, longe de água, caminhos, construções e do ponto de partida.
   Manchas de floresta densa vêm de um ruído de baixa frequência; fora delas
   ficam árvores soltas. Determinístico (semente fixa).

Cada árvore vira um objeto {"kind": "tree", "v": <variante>} do chunk; o jogo
cria um ChoppableTree para cada uma (todas podem ser cortadas).
"""
import json
import math
import os
import random

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TREES_JSON = os.path.join(ROOT, "images", "pack", "trees.json")
GRASS_KEY = (128, 157, 73)
TILETREE = "tiletree.png"
OLD_TREE_ROWS = 124           # tiletree.png: linhas 0..123 são árvores, arbustos e plantas
SEED = 1337

# cores por região (verde domina; outono e amarelo aparecem em manchas)
COLOR_BANDS = [(0.30, "dark"), (0.62, "green"), (0.80, "olive"), (0.90, "yellow"), (1.01, "autumn")]


def strip_old_trees(src, tree_layer):
    gone = 0
    for layer in src.tile_layers:
        data = layer["data"]
        for i, raw in enumerate(data):
            if not raw:
                continue
            ts, local = src.resolve(raw & 0x1FFFFFFF)
            name = os.path.basename(ts.texture)
            ax, ay = ts.atlas(local)
            if (name == TILETREE and ay < OLD_TREE_ROWS) or \
               (name == "tree.png" and layer["name"] == tree_layer):
                data[i] = 0
                gone += 1
    return gone


class Noise:
    """Ruído de valor suave (grade aleatória + interpolação), 0..1."""

    def __init__(self, seed, scale):
        self.r = random.Random(seed)
        self.scale = scale
        self.g = {}

    def _v(self, x, y):
        k = (x, y)
        if k not in self.g:
            self.g[k] = self.r.random()
        return self.g[k]

    def __call__(self, x, y):
        fx, fy = x / self.scale, y / self.scale
        x0, y0 = math.floor(fx), math.floor(fy)
        tx, ty = fx - x0, fy - y0
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        a = self._v(x0, y0) + (self._v(x0 + 1, y0) - self._v(x0, y0)) * tx
        b = self._v(x0, y0 + 1) + (self._v(x0 + 1, y0 + 1) - self._v(x0, y0 + 1)) * tx
        return a + (b - a) * ty


def _grass_fraction(ts, ax, ay, cache, images):
    k = (ts.idx, ax, ay)
    if k in cache:
        return cache[k]
    png = os.path.join(ROOT, ts.texture.replace("res://", ""))
    if png not in images:
        images[png] = Image.open(png).convert("RGBA") if os.path.exists(png) else None
    im = images[png]
    f = 0.0
    if im is not None:
        x0 = ts.margin + ax * (ts.tw + ts.spacing)
        y0 = ts.margin + ay * (ts.th + ts.spacing)
        px = im.crop((x0, y0, x0 + ts.tw, y0 + ts.th)).getdata()
        f = sum(1 for p in px if p[:3] == GRASS_KEY and p[3] == 255) / float(ts.tw * ts.th)
    cache[k] = f
    return f


def _dilate(mask, w, h, r):
    out = bytearray(mask)
    for y in range(h):
        for x in range(w):
            if mask[y * w + x]:
                for dy in range(-r, r + 1):
                    yy = y + dy
                    if 0 <= yy < h:
                        for dx in range(-r, r + 1):
                            xx = x + dx
                            if 0 <= xx < w:
                                out[yy * w + xx] = 1
    return out


def plant(src, builder, tile, cs, tree_layer):
    variants = json.load(open(TREES_JSON))["variants"]
    by_color = {}
    for v in variants:
        by_color.setdefault(v["color"], []).append(v)
    w, h = src.w, src.h
    ground = src.tile_layers[builder.ground_idx]["data"]
    ok = bytearray(w * h)        # grama/neve lisa
    snow = bytearray(w * h)
    blocked = bytearray(w * h)   # água, construções, objetos
    cache, images = {}, {}
    for i, raw in enumerate(ground):
        if not raw:
            continue
        ts, local = src.resolve(raw & 0x1FFFFFFF)
        ax, ay = ts.atlas(local)
        if (ts.idx, ax, ay) in builder.water_tiles:
            blocked[i] = 1
            continue
        kind = str(ts.props.get(local, {}).get("type", ""))
        if kind == "snow":
            ok[i] = snow[i] = 1
        elif _grass_fraction(ts, ax, ay, cache, images) > 0.92:
            ok[i] = 1
    for li, layer in enumerate(src.tile_layers):
        if li == builder.ground_idx:
            continue
        for i, raw in enumerate(layer["data"]):
            if raw:
                blocked[i] = 1
    blocked = _dilate(blocked, w, h, 4)     # a copa do pack é larga: longe de casas e cercas
    # objetos do Tiled (partida, canteiros, chefes...): clareira em volta
    clear = bytearray(w * h)
    for ol in src.object_layers:
        for o in ol.get("objects", []):
            cx = int((o["x"] + o.get("width", 0) / 2) // tile)
            cy = int((o["y"] + o.get("height", 0) / 2) // tile)
            r = 10 if ol["name"] == "Spawn" else 4
            for yy in range(max(0, cy - r), min(h, cy + r + 1)):
                for xx in range(max(0, cx - r), min(w, cx + r + 1)):
                    clear[yy * w + xx] = 1
    # caminhos e praças: qualquer chão que não é grama lisa fecha a área em volta
    not_ok = bytearray(0 if ok[i] else 1 for i in range(w * h))
    not_ok = _dilate(not_ok, w, h, 4)

    forest = Noise(SEED, 34.0)
    detail = Noise(SEED + 1, 11.0)
    tint = Noise(SEED + 2, 60.0)
    rng = random.Random(SEED)
    cells = list(range(w * h))
    rng.shuffle(cells)
    grid = {}                    # célula de 12x12 tiles -> árvores (x, y)
    out = {}
    total = 0
    for i in cells:
        if not ok[i] or blocked[i] or clear[i] or not_ok[i]:
            continue
        x, y = i % w, i // w
        n = 0.7 * forest(x, y) + 0.3 * detail(x, y)
        if n > 0.58:
            p, gap = 0.9, 5.0          # floresta fechada (árvore do pack: ~7 tiles de altura)
        elif n > 0.48:
            p, gap = 0.25, 8.0         # borda da mata
        else:
            p, gap = 0.02, 12.0        # árvore solta no campo
        if rng.random() > p:
            continue
        gx, gy = x // 12, y // 12
        near = False
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                for (tx, ty) in grid.get((gx + dx, gy + dy), ()):
                    if (tx - x) ** 2 + (ty - y) ** 2 < gap * gap:
                        near = True
                        break
                if near:
                    break
            if near:
                break
        if near:
            continue
        grid.setdefault((gx, gy), []).append((x, y))
        if snow[i]:
            color = "snow"
        else:
            t = tint(x, y) * 0.8 + rng.random() * 0.2
            color = next(c for lim, c in COLOR_BANDS if t < lim)
        pool = by_color[color]
        bigs = [v for v in pool if v["kind"] == "tree"]
        pines = [v for v in pool if v["kind"] == "pine"]
        v = rng.choice(pines) if pines and rng.random() < 0.12 else rng.choice(bigs)
        c = (x // cs, y // cs)
        lx, ly = x - c[0] * cs, y - c[1] * cs
        out.setdefault(c, []).append({
            "kind": "tree", "layer": tree_layer, "cell": [lx, ly], "v": v["id"],
            "x": lx * tile + tile / 2 + rng.randint(-4, 4),
            "y": ly * tile + tile - 1})
        total += 1
    return out, total
