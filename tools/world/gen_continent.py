#!/usr/bin/env python3
"""
Gera o continente procedural (sem Tiled) direto no formato de chunks que o
jogo lê (scenes/world/WorldData.gd / ChunkStreamer.gd; formato descrito em
tools/world/build_world.py).

Entrada : tools/world/continent.json — esquema: regiões (bioma, sementes),
          vulcões, lagos e assentamentos, em coordenadas da imagem de referência.
Saída   : world_data/continent/
          world.json  manifesto (+ "biome_ramps", "villages", "spawn", "regions")
          index.bin / chunks.bin   chunks (chão = tile chave da grama; o shader
                                   pinta cada bioma)
          water.bin   distância com sinal até a costa (como build_world.py)
          snow.bin    região de neve     path.bin  estradas (lajes do shader)
          biome.bin   bioma por célula (índice+1)   height.bin  altitude 0..255
          preview.png visão geral (1 px = 2 tiles)

Passos: forma do continente (ruído) -> regiões (Voronoi distorcido) ->
altitude (cordilheiras, vulcões) -> rios (priority-flood numa grade 1/4) ->
lagos -> assentamentos (marcados: área limpa + praça; casas virão depois) ->
estradas (Dijkstra na grade 1/4) -> árvores e pedras por região -> chunks.

Uso: .venv/bin/python tools/world/gen_continent.py   (numpy + scipy)
"""
import heapq
import json
import math
import os
import struct
import sys
import time
import zlib

import numpy as np
import scipy.ndimage as nd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra, minimum_spanning_tree

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CFG = os.path.join(ROOT, "tools", "world", "continent.json")
OUT = os.path.join(ROOT, "world_data", "continent")
TILE = 16
CS = 32
WATER_MIN, WATER_MAX = -16.0, 4.0
INFO_WATER, INFO_SOLID = 0x40, 0x80
GROUND_LAYER = "Kachelebene 1"
COARSE = 4

BIOMES = ["grass", "forest", "meadow", "darkwood", "cursed", "hills", "redland",
          "desert", "ash", "lava", "rock", "snow", "swamp", "peak"]
# tons que substituem os 4 verdes da grama (escuro, médio, claro, brilho) + destaque (flores)
RAMPS = {
    "grass":    None,
    "forest":   [(62, 96, 68), (84, 116, 74), (108, 132, 80), (140, 152, 104), (150, 110, 160)],
    "meadow":   [(104, 140, 78), (134, 166, 90), (170, 180, 98), (204, 206, 142), (240, 200, 110)],
    "darkwood": [(50, 58, 70), (64, 76, 80), (82, 94, 86), (106, 112, 104), (122, 98, 150)],
    "cursed":   [(60, 50, 72), (80, 68, 90), (102, 88, 106), (128, 116, 128), (110, 150, 96)],
    "hills":    [(110, 120, 70), (140, 146, 82), (170, 160, 92), (196, 184, 126), (220, 150, 80)],
    "redland":  [(118, 62, 48), (148, 84, 60), (174, 110, 72), (198, 140, 98), (90, 52, 44)],
    "desert":   [(196, 140, 86), (214, 164, 102), (228, 186, 122), (240, 208, 150), (182, 124, 76)],
    "ash":      [(50, 44, 46), (68, 58, 56), (90, 76, 70), (114, 98, 88), (226, 108, 48)],
    "lava":     [(120, 30, 20), (200, 60, 20), (240, 120, 30), (255, 200, 80), (60, 20, 20)],
    "rock":     [(88, 86, 94), (112, 108, 112), (138, 132, 128), (166, 160, 150), (96, 104, 90)],
    "snow":     None,
    "swamp":    [(56, 70, 54), (70, 86, 60), (90, 98, 64), (114, 116, 82), (128, 90, 140)],
    "peak":     [(70, 68, 76), (94, 90, 96), (120, 114, 112), (150, 144, 136), (80, 78, 84)],
}
# cor da árvore (paleta da região) -> cor do arbusto em images/pack/fm.json (tools/world/pack_fm.py)
BUSH_OF = {"green": "green", "dark": "green", "olive": "olive", "willow": "olive", "yellow": "yellow",
           "birch": "yellow", "autumn": "red", "rust": "red", "teal": "teal"}
# Mina velha (tools/world/mina_site.py): monte de pedra com colisão própria e
# área sem árvores. mina_site.py só lê a água deste mundo (que a mina não muda),
# então a ordem é: mina_site.py (quando a arte mudar) -> gen_continent.py.
MINE_JSON = os.path.join(ROOT, "images", "world", "mina", "mina.json")
TREES_JSON = os.path.join(ROOT, "images", "pack", "trees.json")
HOUSES_JSON = os.path.join(ROOT, "images", "pack", "houses.json")
# capacidade (moradores) por tipo de casa; o resto da vila mora na mais perto
HOUSE_CAP = {"cottage": 4, "manor": 6, "grand": 8, "hall": 10}


def log(*a):
    print("[%6.1fs]" % (time.time() - T0), *a, flush=True)


# ─── ruído ────────────────────────────────────────────────────────────────────

def value_noise(shape, cell, rng):
    gh, gw = shape[0] // cell + 4, shape[1] // cell + 4
    g = rng.random((gh, gw)).astype(np.float32)
    z = nd.zoom(g, cell, order=3, prefilter=False)
    oy, ox = rng.integers(0, cell), rng.integers(0, cell)
    return z[oy:oy + shape[0], ox:ox + shape[1]]


def fbm(shape, cell, octaves, rng, gain=0.5):
    s = np.zeros(shape, np.float32)
    a, tot = 1.0, 0.0
    for o in range(octaves):
        c = max(2, int(cell / (2 ** o)))
        s += a * value_noise(shape, c, rng)
        tot += a
        a *= gain
    s /= tot
    lo, hi = np.percentile(s, 1), np.percentile(s, 99)
    return np.clip((s - lo) / (hi - lo), 0, 1)


def chaikin(pts, it=3):
    for _ in range(it):
        if len(pts) < 3:
            return pts
        out = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            out.append((0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]))
            out.append((0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]))
        out.append(pts[-1])
        pts = out
    return pts


def stamp(mask, pts, radius, value=1.0):
    """disco suave (raio em tiles) em cada ponto (x, y) em tiles; mask float."""
    H, W = mask.shape
    r = int(math.ceil(radius + 1))
    for (x, y) in pts:
        xi, yi = int(x), int(y)
        x0, x1 = max(0, xi - r), min(W, xi + r + 1)
        y0, y1 = max(0, yi - r), min(H, yi + r + 1)
        if x0 >= x1 or y0 >= y1:
            continue
        yy, xx = np.ogrid[y0:y1, x0:x1]
        d = np.sqrt((xx + 0.5 - x) ** 2 + (yy + 0.5 - y) ** 2)
        v = np.clip(radius + 0.5 - d, 0, 1) * value
        np.maximum(mask[y0:y1, x0:x1], v, out=mask[y0:y1, x0:x1])


def densify(pts, step=0.5):
    out = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / step))
        for i in range(n):
            t = i / n
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    out.append(pts[-1])
    return out


# ─── gerador ──────────────────────────────────────────────────────────────────

class Continent:
    def __init__(self, cfg):
        self.cfg = cfg
        self.W, self.H = cfg["size"]
        self.rng = np.random.default_rng(cfg.get("seed", 1))
        rw, rh = cfg["ref_size"]
        self.sx, self.sy = self.W / rw, self.H / rh
        self.mine = json.load(open(MINE_JSON)) if os.path.exists(MINE_JSON) else None
        c = self.mine["clear"] if self.mine else None
        self.mine_clear = (c[0], c[1], c[0] + c[2], c[1] + c[3]) if c else None   # px do mundo

    def ref(self, p):
        return (p[0] * self.sx, p[1] * self.sy)

    # forma do continente + ilhas
    def land(self):
        H, W, rng = self.H, self.W, self.rng
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.yy, self.xx = yy, xx
        dx = (xx / W - 0.5) / 0.47
        dy = (yy / H - 0.5) / 0.46
        d = (np.abs(dx) ** 2.6 + np.abs(dy) ** 2.6) ** (1 / 2.6)
        n = fbm((H, W), 220, 7, rng)
        v = 1.0 - d + (n - 0.5) * 0.75
        land = v > 0.12
        isl = fbm((H, W), 36, 4, rng)
        land |= (d > 0.88) & (d < 1.1) & (isl > 0.84)
        m = 14
        land[:m, :] = land[-m:, :] = False
        land[:, :m] = land[:, -m:] = False
        # limpa: só massas com >= 300 células; buracos pequenos viram terra
        lab, k = nd.label(land)
        sizes = nd.sum(land, lab, range(1, k + 1))
        keep = np.zeros(k + 1, bool)
        keep[1:] = sizes >= 300
        land = keep[lab]
        sea = ~land
        lab, k = nd.label(sea)
        sizes = nd.sum(sea, lab, range(1, k + 1))
        small = np.zeros(k + 1, bool)
        small[1:] = sizes < 2500
        land |= small[lab]
        self.landmask = land
        self.d_shape = d
        log("terra: %.1f%%" % (100 * land.mean()))

    def regions(self):
        H, W, rng = self.H, self.W, self.rng
        regs = self.cfg["regions"]
        wx = (fbm((H, W), 160, 6, rng, 0.55) - 0.5) * 230
        wy = (fbm((H, W), 160, 6, rng, 0.55) - 0.5) * 230
        X, Y = self.xx + wx, self.yy + wy
        best = np.full((H, W), np.inf, np.float32)
        reg = np.zeros((H, W), np.int16)
        for i, r in enumerate(regs):
            for s in r["seeds"]:
                px, py = self.ref(s)
                dd = (X - px) ** 2 + (Y - py) ** 2 - float(r.get("weight", 0.0))
                upd = dd < best
                best[upd] = dd[upd]
                reg[upd] = i
        self.reg = reg
        self.reg_biome = np.array([BIOMES.index(r["biome"]) for r in regs], np.int16)

    def elevation(self):
        H, W, rng = self.H, self.W, self.rng
        regs = self.cfg["regions"]
        coast = nd.distance_transform_edt(self.landmask).astype(np.float32)
        base = np.clip(coast / 110.0, 0, 1) ** 0.7 * 0.32 + (fbm((H, W), 120, 5, rng) - 0.5) * 0.14
        mstr = np.array([float(r.get("mountain", 0)) for r in regs], np.float32)[self.reg]
        mmask = nd.gaussian_filter(mstr, 22)
        ridge = 1.0 - np.abs(2.0 * fbm((H, W), 70, 5, rng) - 1.0)
        bumps = fbm((H, W), 30, 3, rng)
        elev = base + mmask * (0.18 + 0.62 * ridge ** 1.6 + 0.12 * bumps)
        self.lava = np.zeros((H, W), bool)
        self.volc = []
        for v in self.cfg.get("volcanoes", []):
            px, py = self.ref(v["at"])
            r = v["r"] * self.sx
            dist = np.sqrt((self.xx - px) ** 2 + (self.yy - py) ** 2)
            cone = np.clip(1 - dist / r, 0, 1)
            elev += cone ** 1.3 * 0.75
            crater = dist < r * 0.13 * (0.8 + 0.4 * bumps)
            self.lava |= crater
            elev[crater] -= 0.15
            self.volc.append((px, py, r))
        elev = np.where(self.landmask, elev, -0.1)
        self.elev = np.clip(elev, -0.1, 1.2).astype(np.float32)
        self.mmask = mmask
        # rios de lava: descem a encosta a partir da cratera, sinuosos
        lrng = np.random.default_rng(self.cfg.get("seed", 1) + 7)
        flow = np.zeros((H, W), np.float32)
        for (px, py, r) in self.volc:
            for k in range(3):
                a = lrng.random() * 6.283
                x, y = px + math.cos(a) * r * 0.12, py + math.sin(a) * r * 0.12
                pts = [(x, y)]
                for _ in range(int(r * 0.7)):
                    best = None
                    for t in range(12):
                        b = a + (t - 5.5) * 0.18
                        nx, ny = x + math.cos(b), y + math.sin(b)
                        if not (0 <= int(nx) < W and 0 <= int(ny) < H):
                            continue
                        z = self.elev[int(ny), int(nx)] + lrng.random() * 0.01
                        if best is None or z < best[0]:
                            best = (z, nx, ny, b)
                    if best is None or not self.landmask[int(best[2]), int(best[1])]:
                        break
                    _, x, y, a = best
                    pts.append((x, y))
                stamp(flow, pts, 1.2)
        self.lava |= (flow > 0.5) & self.landmask
        self.peak = self.landmask & (self.elev > 0.74) & (mmask > 0.25) & ~self.lava
        for (px, py, r) in self.volc:      # encosta do vulcão: cinza andável (sem neve, sem pico)
            self.peak &= ((self.xx - px) ** 2 + (self.yy - py) ** 2) > (r * 0.8) ** 2
        log("picos: %.1f%%  lava: %d células" % (100 * self.peak.mean(), self.lava.sum()))

    # rios: priority-flood (sem depressões) na grade 1/4 e descida até o mar
    def rivers(self):
        k = COARSE
        land = self.landmask[::k, ::k]
        e = self.elev[::k, ::k] + fbm(land.shape, 12, 3, np.random.default_rng(9)) * 0.06
        h, w = e.shape
        parent = np.full(h * w, -1, np.int64)
        done = np.zeros(h * w, bool)
        heap = []
        ef = e.ravel()
        lf = land.ravel()
        for i in np.flatnonzero(~lf):
            done[i] = True
        # semeia com a costa (mar vizinho de terra)
        sea = ~land
        edge = sea & nd.binary_dilation(land)
        for i in np.flatnonzero(edge.ravel()):
            heapq.heappush(heap, (float(ef[i]), int(i)))
        nbs = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)]
        while heap:
            z, i = heapq.heappop(heap)
            y, x = divmod(i, w)
            for dy, dx in nbs:
                yy, xx = y + dy, x + dx
                if 0 <= yy < h and 0 <= xx < w:
                    j = yy * w + xx
                    if not done[j]:
                        done[j] = True
                        parent[j] = i
                        heapq.heappush(heap, (max(float(ef[j]), z + 1e-5), j))
        # nascentes: encostas altas, espalhadas
        rng = np.random.default_rng(self.cfg.get("seed", 1) + 3)
        mm = self.mmask[::k, ::k]
        cand = np.flatnonzero((land & (e > 0.45) & (e < 0.72) & (mm > 0.3)).ravel())
        rng.shuffle(cand)
        sources = []
        for c in cand:
            y, x = divmod(int(c), w)
            if all((y - a) ** 2 + (x - b) ** 2 > 45 ** 2 for a, b in sources):
                sources.append((y, x))
            if len(sources) >= 26:
                break
        # algumas nascentes em florestas e campos (rios de planície)
        cand2 = np.flatnonzero((land & (e > 0.25) & (mm < 0.2)).ravel())
        rng.shuffle(cand2)
        for c in cand2[:400]:
            y, x = divmod(int(c), w)
            if all((y - a) ** 2 + (x - b) ** 2 > 70 ** 2 for a, b in sources):
                sources.append((y, x))
            if len(sources) >= 38:
                break
        flow = np.zeros(h * w, np.int32)
        paths = []
        for (y, x) in sources:
            i = y * w + x
            path = []
            while i >= 0 and lf[i]:
                path.append(i)
                flow[i] += 1
                i = int(parent[i])
            if len(path) > 25:
                paths.append(path)
        river = np.zeros((self.H, self.W), np.float32)
        nrng = np.random.default_rng(5)
        for path in paths:
            pts = [((i % w) * k + k / 2, (i // w) * k + k / 2) for i in path]
            pts = chaikin(pts, 3)
            # meandro: desvio perpendicular por ruído suave
            ph = nrng.random() * 10
            mp = []
            for j, (x, y) in enumerate(pts):
                a = pts[min(j + 1, len(pts) - 1)]
                b = pts[max(j - 1, 0)]
                tx, ty = a[0] - b[0], a[1] - b[1]
                L = math.hypot(tx, ty) or 1
                off = math.sin(j * 0.07 + ph) * 3.0 + math.sin(j * 0.23 + ph * 2) * 1.2
                mp.append((x - ty / L * off, y + tx / L * off))
            dense = densify(mp, 0.6)
            n = len(dense)
            for j0 in range(0, n, 40):
                seg = dense[j0:j0 + 41]
                ci = path[min(len(path) - 1, int(j0 / n * len(path)))]
                r = 0.9 + min(3.2, math.sqrt(flow[ci]) * 0.9) * (0.4 + 0.6 * j0 / n)
                stamp(river, seg, r)
        self.river = (river > 0.5) & self.landmask
        log("rios: %d  células de rio: %d" % (len(paths), self.river.sum()))

    def lakes(self):
        lake = np.zeros((self.H, self.W), bool)
        warp = fbm((self.H, self.W), 25, 3, self.rng)
        for l in self.cfg.get("lakes", []):
            px, py = self.ref(l["at"])
            r = l["r"] * self.sx
            d = np.sqrt((self.xx - px) ** 2 + ((self.yy - py) * 1.25) ** 2) / r
            lake |= (d + (warp - 0.5) * 0.7) < 1.0
        self.lake = lake & self.landmask

    def water(self):
        self.wet = ~self.landmask | self.river | self.lake

    # ─── assentamentos (só marcados: área livre + praça) ─────────────────────
    def settlements(self):
        sdf_land = nd.distance_transform_edt(~self.wet)
        ok = ~self.wet & ~self.peak & ~self.lava & (sdf_land > 18) & (self.elev < 0.6) & (self.mmask < 0.5)
        _, (iy, ix) = nd.distance_transform_edt(~ok, return_indices=True)
        self.sites = []
        for s in self.cfg["settlements"]:
            px, py = self.ref(s["at"])
            x, y = int(px), int(py)
            x, y = int(ix[y, x]), int(iy[y, x])
            city = s.get("kind") == "city"
            rx, ry = s.get("size") or ((40, 32) if city else (32, 26))   # tiles (vila ~1000x800 px)
            self.sites.append({"id": s["id"], "kind": s.get("kind", "village"), "name": s.get("name", s["id"]),
                               "x": x, "y": y, "rx": rx, "ry": ry, "start": bool(s.get("start")),
                               "build": bool(s.get("build")),
                               "region": self.cfg["regions"][int(self.reg[y, x])]["id"]})
        self.site_mask = np.zeros((self.H, self.W), bool)
        for s in self.sites:
            d = ((self.xx - s["x"]) / s["rx"]) ** 2 + ((self.yy - s["y"]) / s["ry"]) ** 2
            area = d < 1.0
            self.site_mask |= area
            self.peak &= ~area
            self.lava &= ~area
            # terreno plano na vila
            self.elev = np.where(area, np.minimum(self.elev, 0.5) * 0.6 + float(self.elev[s["y"], s["x"]]) * 0.4, self.elev)

    # ─── estradas: Dijkstra na grade 1/4, árvore geradora + vizinhos ─────────
    def roads(self):
        k = COARSE
        e = self.elev[::k, ::k]
        h, w = e.shape
        wet = self.wet[::k, ::k]
        ocean = ~self.landmask[::k, ::k]
        peak = self.peak[::k, ::k]
        river = (self.river | self.lake)[::k, ::k]
        gy, gx = np.gradient(e)
        slope = np.hypot(gx, gy)
        cost = 1.0 + slope * 60 + peak * 25.0 + river * 12.0 + self.lava[::k, ::k] * 80.0
        cost = np.where(ocean, np.inf, cost).astype(np.float64)
        idx = np.arange(h * w).reshape(h, w)
        rows, cols, vals = [], [], []
        for dy, dx in [(0, 1), (1, 0), (1, 1), (1, -1)]:
            ys0, ys1 = (0, h - dy) if dy >= 0 else (-dy, h)
            xs0, xs1 = (0, w - dx) if dx >= 0 else (-dx, w)
            a = idx[ys0:ys1, xs0:xs1]
            b = idx[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx]
            c = (cost.ravel()[a.ravel()] + cost.ravel()[b.ravel()]) * 0.5 * math.hypot(dx, dy)
            good = np.isfinite(c)
            rows.append(a.ravel()[good]); cols.append(b.ravel()[good]); vals.append(c[good])
        rows, cols, vals = np.concatenate(rows), np.concatenate(cols), np.concatenate(vals)
        G = csr_matrix((np.concatenate([vals, vals]), (np.concatenate([rows, cols]), np.concatenate([cols, rows]))),
                       shape=(h * w, h * w))
        nodes = [(s["y"] // k) * w + s["x"] // k for s in self.sites]
        dist, pred = dijkstra(G, indices=nodes, return_predecessors=True)
        n = len(nodes)
        D = dist[:, nodes]
        mst = minimum_spanning_tree(csr_matrix(np.where(np.isfinite(D), D, 0))).tocoo()
        edges = {(min(a, b), max(a, b)): 1 for a, b in zip(mst.row, mst.col)}
        for a in range(n):
            order = [b for b in np.argsort(D[a]) if b != a and np.isfinite(D[a, b])]
            for b in order[:2]:
                key = (min(a, b), max(a, b))
                if key not in edges:
                    edges[key] = 0
        road = np.zeros((self.H, self.W), np.float32)
        self.road_lines = []
        for (a, b), main in edges.items():
            j = nodes[b]
            cells = []
            while j != nodes[a] and j >= 0:
                cells.append(j)
                j = int(pred[a, j])
            cells.append(nodes[a])
            pts = [((c % w) * k + k / 2, (c // w) * k + k / 2) for c in cells]
            pts = chaikin(pts, 4)
            dense = densify(pts, 0.6)
            stamp(road, dense, 1.7 if main else 1.1)
            self.road_lines.append({"a": self.sites[a]["id"], "b": self.sites[b]["id"], "main": bool(main),
                                    "pts": [[round(x * TILE), round(y * TILE)] for x, y in pts[::6]]})
        for s in self.sites:     # praça
            stamp(road, [(s["x"], s["y"])], 7 if s["kind"] == "city" else 5.5)
        self.road = road
        on = road > 0.3
        bridge = on & self.wet & self.landmask           # vau / ponte sobre rio e lago
        self.river &= ~nd.binary_dilation(bridge, iterations=1)
        self.lake &= ~nd.binary_dilation(bridge, iterations=1)
        self.water()
        self.peak &= ~nd.binary_dilation(on, iterations=3)
        self.lava &= ~nd.binary_dilation(on, iterations=2)
        log("estradas: %d trechos" % len(edges))

    # ─── vegetação e pedras ──────────────────────────────────────────────────
    def objects(self):
        H, W, rng = self.H, self.W, np.random.default_rng(self.cfg.get("seed", 1) + 11)
        regs = self.cfg["regions"]
        tv = json.load(open(TREES_JSON))["variants"]
        names = list(tv.keys()) if isinstance(tv, dict) else [v["id"] for v in tv]
        by_color = {}
        for nm in names:
            col = nm.split("_")[0]
            by_color.setdefault(col, {"tree": [], "pine": []})
            by_color[col]["pine" if "pine" in nm else "tree"].append(nm)
        forest_n = fbm((H, W), 60, 4, rng)
        dens = np.array([float(r.get("trees", 0)) for r in regs], np.float32)[self.reg]
        dens = nd.gaussian_filter(dens, 8)
        sdf_land = nd.distance_transform_edt(~self.wet)
        near_road = nd.distance_transform_edt(self.road < 0.2) < 3.5
        free = (~self.wet) & (sdf_land > 1.8) & ~self.peak & ~self.lava & ~near_road & \
               ~nd.binary_dilation(self.site_mask, iterations=6) & (self.elev < 0.82)
        p = dens * (0.12 + 1.3 * np.clip((forest_n - 0.35) / 0.3, 0, 1))
        step = 3
        objs = {}
        ntree = nrock = nruin = nbush = 0
        snowb = BIOMES.index("snow")
        for y in range(1, H - 1, step):
            for x in range(1, W - 1, step):
                jx = x + int(rng.integers(0, step))
                jy = y + int(rng.integers(0, step))
                if jx >= W or jy >= H or not free[jy, jx]:
                    continue
                r = regs[int(self.reg[jy, jx])]
                u = rng.random()
                if u < p[jy, jx] and r.get("palette"):
                    col = r["palette"][int(rng.integers(0, len(r["palette"])))]
                    if self.biome[jy, jx] == snowb:
                        col = "snow"
                    pool = by_color.get(col) or by_color["green"]
                    pine = pool["pine"] and (rng.random() < (0.45 if self.mmask[jy, jx] > 0.3 else 0.1))
                    v = pool["pine" if pine else "tree"][int(rng.integers(0, len(pool["pine" if pine else "tree"])))]
                    self._obj(objs, jx, jy, {"kind": "tree", "layer": "Tree Layer", "v": v}, rng)
                    ntree += 1
                elif u < p[jy, jx] * 1.6 + 0.01 and r.get("palette") and self.biome[jy, jx] != snowb:
                    # arbusto do Forgotten Memories (cor pela paleta da região); o grande é sólido
                    col = r["palette"][int(rng.integers(0, len(r["palette"])))]
                    k = int(rng.integers(0, 4))
                    self._obj(objs, jx, jy, {"kind": "prop", "s": "fm", "v": "bush_%s%d" % (BUSH_OF.get(col, "green"), k)},
                              rng, solid=(k == 2))
                    nbush += 1
                elif u > 0.9975 and r["biome"] in ("hills", "rock", "redland", "grass", "meadow", "desert"):
                    v = ["rock_moss", "rock_small", "pebbles_a", "pebbles_b"][int(rng.integers(0, 4))]
                    self._obj(objs, jx, jy, {"kind": "prop", "s": "fm", "v": v}, rng, solid=v.startswith("rock"))
                    nbush += 1
                elif u > 0.9985 - 0.004 * float(self.mmask[jy, jx]) - (0.002 if r["biome"] in ("desert", "ash", "rock", "redland") else 0):
                    self._obj(objs, jx, jy, {"kind": "prop", "s": "props",
                                             "v": "rock_big_a" if rng.random() < 0.5 else "rock_big_b"}, rng, solid=True)
                    nrock += 1
                elif u > 0.9995 - 0.003 * float(r.get("ruins", 0)):
                    v = ["pillar_bits", "pillar_down", "obelisk", "rune_stone", "shrine"][int(rng.integers(0, 5))]
                    self._obj(objs, jx, jy, {"kind": "prop", "s": "props", "v": v}, rng, solid=True)
                    nruin += 1
        self.objs = objs
        nfarm = self.farm_plots(rng)
        log("árvores: %d  arbustos/pedrinhas: %d  pedras: %d  ruínas: %d  canteiros: %d" % (ntree, nbush, nrock, nruin, nfarm))
        return {"tree": ntree, "rock": nrock, "ruin": nruin, "farm": nfarm}

    # ─── fazenda: campo cercado com porteira e caminho até a rua ─────────
    FARM_W, FARM_H = 6, 4          # canteiros (cada um 2x2 tiles = 32 px)

    def farm_plots(self, rng):
        """Um campo por vila "build" (ou a inicial): canteiros de 32 px colados,
        cerca em volta (sólida), porteira do lado da rua mais perto e caminho
        até ela; espantalho e feno do lado de fora. Limpa árvores e pedras
        da área. Saída: objetos "Trabalho" farm<N> (FarmPlot) + props "farm"
        e self.farms[vid] = {plots, gate, rect} (o NpcManager usa)."""
        self.farms = {}
        self.farm_mask = np.zeros((self.H, self.W), bool)
        n = 0
        for site in self.sites:
            if site.get("build") or site["start"]:
                n += self._farm(site, rng)
        return n

    def _farm(self, s, rng):
        H, W = self.H, self.W
        iw, ih = self.FARM_W * 2, self.FARM_H * 2          # miolo em tiles
        ow, oh = iw + 2, ih + 2                            # com a cerca
        best = None
        for ty in range(s["y"] - s["ry"], s["y"] + s["ry"] - oh):
            for tx in range(s["x"] - s["rx"], s["x"] + s["rx"] - ow):
                cx, cy = tx + ow / 2, ty + oh / 2
                e = ((cx - s["x"]) / s["rx"]) ** 2 + ((cy - s["y"]) / s["ry"]) ** 2
                if not (0.3 < e < 0.8):
                    continue
                ok = True
                for (yy, xx) in ((ty, tx), (ty, tx + ow), (ty + oh, tx), (ty + oh, tx + ow)):
                    if ((xx - s["x"]) / s["rx"]) ** 2 + ((yy - s["y"]) / s["ry"]) ** 2 > 0.95:
                        ok = False
                if not ok:
                    continue
                area = (slice(ty - 2, ty + oh + 2), slice(tx - 2, tx + ow + 2))
                if self.wet[area].any() or self.peak[area].any() or self.lava[area].any() \
                        or (self.road[area] > 0.05).any():
                    continue
                score = e + float(rng.random()) * 0.05
                if best is None or score < best[0]:
                    best = (score, tx, ty)
        if best is None:
            log("fazenda: sem lugar em %s" % s["id"])
            return 0
        _, fx, fy = best
        x0, y0 = fx + 1, fy + 1                            # primeiro tile do miolo
        # limpa árvores/pedras da área (e a colisão delas)
        rx0, ry0, rx1, ry1 = fx - 2, fy - 2, fx + ow + 2, fy + oh + 2
        for ch in list(self.objs):
            keep = []
            for o in self.objs[ch]:
                tx = int((ch[0] * CS * TILE + o["x"]) // TILE)
                ty = int((ch[1] * CS * TILE + o["y"]) // TILE)
                if rx0 <= tx < rx1 and ry0 <= ty < ry1:
                    continue
                keep.append(o)
            self.objs[ch] = keep
        self.solid[ry0:ry1, rx0:rx1] = False
        self.farm_mask[ry0:ry1, rx0:rx1] = True

        def put(px_, py_, rec):
            ch = (int(px_ // (CS * TILE)), int(py_ // (CS * TILE)))
            rec = dict(rec)
            rec["x"] = px_ - ch[0] * CS * TILE
            rec["y"] = py_ - ch[1] * CS * TILE
            self.objs.setdefault(ch, []).append(rec)

        plots = []
        k = 0
        for j in range(self.FARM_H):
            for i in range(self.FARM_W):
                k += 1
                cxp = (x0 + i * 2 + 1) * TILE
                cyp = (y0 + j * 2 + 1) * TILE
                plots.append([cxp, cyp])
                put(cxp, cyp, {"kind": "object", "layer": "Trabalho", "name": "farm%d" % k, "type": "",
                               "w": 0, "h": 0, "props": {"index": 1 + (i + j) % 3}, "point": True})
        # porteira: no meio do lado (cima/baixo) mais perto de uma rua
        roads = np.argwhere(self.road > 0.5)
        mids = {"top": (fy, fx + ow // 2), "bottom": (fy + oh - 1, fx + ow // 2)}
        def road_d(p):
            d = (roads[:, 0] - p[0]) ** 2 + (roads[:, 1] - p[1]) ** 2
            return float(d.min()) if len(d) else 0.0
        side = min(mids, key=lambda k_: road_d(mids[k_]))
        gate_seg = (ow // 2 - 1) // 2                      # segmento de 2 tiles no meio
        # cerca de cima e de baixo: segmentos de 2 tiles (32 px), base embaixo
        for row, name in ((fy, "top"), (fy + oh - 1, "bottom")):
            nseg = ow // 2
            for i in range(nseg):
                tx = fx + i * 2
                v = "gate" if (name == side and i == gate_seg) else "fence_h"
                put(tx * TILE + 16, row * TILE + TILE - 1,
                    {"kind": "prop", "s": "farm", "v": v})
                if v != "gate":
                    self.solid[row, tx:tx + 2] = True
            put((fx + nseg * 2) * TILE + 3, row * TILE + TILE - 1, {"kind": "prop", "s": "farm", "v": "post"})
            self.solid[row, fx + nseg * 2 - 1:fx + nseg * 2 + 1] = True
        # laterais: mourão e travessa a cada 2 tiles
        for col in (fx, fx + ow - 1):
            self.solid[fy:fy + oh, col] = True
            for j in range(1, oh - 1, 2):
                put((col if col == fx else col + 1) * TILE + 3, (fy + j + 1) * TILE + TILE - 1,
                    {"kind": "prop", "s": "farm", "v": "fence_v"})
        gx = fx + gate_seg * 2
        gy = fy if side == "top" else fy + oh - 1
        self.solid[gy, gx:gx + 2] = False
        out_y = gy - 1 if side == "top" else gy + 1
        gate_px = [(gx + 1) * TILE, out_y * TILE + TILE // 2]
        # caminho da porteira até a rua (contorna a própria cerca)
        taken = np.zeros((H, W), bool)
        taken[fy:fy + oh, fx:fx + ow] = True
        route = self._door_route((gate_px[0], gate_px[1]), taken, (slice(0, 0), slice(0, 0)), out_y - 1)
        if route:
            stamp(self.road, densify(route, 0.5), 0.9, 0.85)
        # espantalho no canto de fora; feno ao lado da porteira
        put((fx + ow) * TILE + 14, (fy + 2) * TILE + TILE - 1, {"kind": "prop", "s": "farm", "v": "scarecrow"})
        self.solid[fy + 2, fx + ow:fx + ow + 2] = True
        hx = gx + 4
        put(hx * TILE + 8, (out_y + (0 if side == "bottom" else 0)) * TILE + TILE - 1, {"kind": "prop", "s": "farm", "v": "hay"})
        self.solid[out_y, hx - 1:hx + 2] = True
        self.farms[s["id"]] = {"plots": plots, "gate": gate_px,
                               "rect": [fx * TILE, fy * TILE, ow * TILE, oh * TILE]}
        log("fazenda %s: %dx%d canteiros, porteira %s" % (s["id"], self.FARM_W, self.FARM_H, side))
        return len(plots)

    # ─── construções das cidades com "build" (casas do pack, porta, caminho) ─
    def towns(self):
        hv = {v["id"]: v for v in json.load(open(HOUSES_JSON))["variants"]}
        self.buildings = {}
        total = 0
        for s in self.sites:
            if s.get("build"):
                self.buildings[s["id"]] = self._build_town(s, hv)
                total += len(self.buildings[s["id"]])
        log("casas: %d" % total)
        return total

    def mine_site(self):
        """Silhueta do monte da mina (px, retângulos de mina.json) -> tiles
        sólidos: o tile coberto pela metade ou mais vira sólido, como casa e
        pedra. A colisão e os caminhos (NavService) leem isto dos chunks."""
        if not self.mine:
            log("mina: sem %s" % MINE_JSON)
            return
        ox, oy = self.mine["origin"]
        cw, ch = self.mine["size"]
        tx0, ty0 = ox // TILE, oy // TILE
        tx1, ty1 = -(-(ox + cw) // TILE), -(-(oy + ch) // TILE)
        px = np.zeros(((ty1 - ty0) * TILE, (tx1 - tx0) * TILE), bool)
        dx, dy = ox - tx0 * TILE, oy - ty0 * TILE
        for x, y, w, h in self.mine["solid"]:
            px[dy + y:dy + y + h, dx + x:dx + x + w] = True
        cover = px.reshape(ty1 - ty0, TILE, tx1 - tx0, TILE).mean(axis=(1, 3))
        block = cover >= 0.5
        # pedras soltas / grupos: silhueta inteira, mesma regra do monte
        # (tile coberto em 50% ou mais), e o centro de cada pedra sempre
        rk = np.zeros_like(px)
        for x, y, w, h in self.mine.get("rocks", []):
            rk[dy + y:dy + y + h, dx + x:dx + x + w] = True
        block |= rk.reshape(ty1 - ty0, TILE, tx1 - tx0, TILE).mean(axis=(1, 3)) >= 0.5
        feet = self.mine.get("rock_feet", [])
        for fx, fy in feet:
            block[(oy + fy) // TILE - ty0, (ox + fx) // TILE - tx0] = True
        self.solid[ty0:ty1, tx0:tx1] |= block
        log("mina: %d tiles sólidos (%d pedras soltas)" % (int(block.sum()), len(feet)))

    def _build_town(self, s, hv):
        rng = np.random.default_rng(self.cfg.get("seed", 1) * 31 + len(s["id"]))
        H, W = self.H, self.W
        snow = self.biome[s["y"], s["x"]] == BIOMES.index("snow")
        pool = [v for v in hv.values() if v["id"].startswith("snow_") == bool(snow) and "parts" not in v]
        big = [v for v in pool if v["id"].split("_")[0] in ("hall", "grand")]
        mid = [v for v in pool if v["id"].split("_")[0] == "manor"]
        small = [v for v in pool if v["id"].split("_")[0] == "cottage"] or pool
        taken = np.zeros((H, W), bool)                 # sprite + margem já ocupados
        # canteiros e praça ficam livres
        farm = getattr(self, "farm_mask", np.zeros((H, W), bool))
        plaza_r = 9 if s["kind"] == "city" else 7
        cands = []
        for ty in range(s["y"] - s["ry"], s["y"] + s["ry"] + 1, 2):
            for tx in range(s["x"] - s["rx"], s["x"] + s["rx"] + 1, 2):
                e = ((tx - s["x"]) / s["rx"]) ** 2 + ((ty - s["y"]) / s["ry"]) ** 2
                if 0.1 < e < 0.95 and math.hypot(tx - s["x"], ty - s["y"]) > plaza_r + 4:
                    cands.append((e + float(rng.random()) * 0.15, tx, ty))
        cands.sort()
        out = []
        n_big = n_mid = 0
        def fits(v, tx, ty):
            bw = v["rect"][2]
            bx_px, by_px = v["base"]
            fw, fh = v["foot"]
            base = (tx * TILE + TILE // 2, ty * TILE + TILE - 1)
            sx0 = int((base[0] - bx_px) // TILE) - 1
            sy0 = int((base[1] - by_px) // TILE) - 1
            sx1 = int((base[0] - bx_px + bw) // TILE) + 2
            sy1 = ty + 4
            if sx0 < 0 or sy0 < 0 or sx1 >= W or sy1 >= H:
                return None
            area = (slice(sy0, sy1), slice(sx0, sx1))
            fx0 = int((base[0] - fw / 2) // TILE)
            fx1 = int((base[0] + fw / 2) // TILE) + 1
            fy0 = int((base[1] - fh) // TILE)
            foot = (slice(fy0, ty + 1), slice(fx0, fx1))
            front = (slice(fy0 - 1, ty + 4), slice(fx0 - 1, fx1 + 1))   # base + frente da porta
            if taken[area].any() or farm[area].any() or self.wet[area].any():
                return None
            # REGRA: nada da casa (sprite inteiro + margem) em cima de rua/caminho
            if self.solid[foot].any() or (self.road[area] > 0.05).any():
                return None
            for (yy, xx) in ((sy0, sx0), (sy0, sx1), (sy1, sx0), (sy1, sx1)):
                if ((xx - s["x"]) / s["rx"]) ** 2 + ((yy - s["y"]) / s["ry"]) ** 2 > 1.05:
                    return None
            return base, area, foot

        for _, tx, ty in cands:
            want = (big if n_big < 2 else []) + (mid if n_mid < 5 else []) + small
            got = None
            for v in sorted(want, key=lambda v: (0 if v in big else 1 if v in mid else 2, float(rng.random()))):
                got = fits(v, tx, ty)
                if got:
                    break
            if not got:
                continue
            base, area, foot = got
            kind = big if v in big else mid if v in mid else small
            taken[area] = True
            self.solid[foot] = True
            if kind is big:
                n_big += 1
            elif kind is mid:
                n_mid += 1
            door = (base[0] + int(v["door"][0]), base[1] + 10)
            ch = (base[0] // (CS * TILE), base[1] // (CS * TILE))
            self.objs.setdefault(ch, []).append({"kind": "house", "v": v["id"],
                                                 "x": base[0] - ch[0] * CS * TILE, "y": base[1] - ch[1] * CS * TILE})
            # caminho de pedra da porta até a rua mais perto, contornando casas
            route = self._door_route(door, taken, area, ty)
            if route is None:          # porta sem saída: desfaz esta casa
                taken[area] = False
                self.solid[foot] = False
                self.objs[ch].pop()
                continue
            stamp(self.road, densify(route, 0.5), 0.9, 0.85)
            size = v["id"].replace("snow_", "").split("_")[0]
            out.append({"id": "%s_b%02d" % (s["id"], len(out) + 1), "v": v["id"], "kind": size,
                        "cap": HOUSE_CAP.get(size, 4), "base": [int(base[0]), int(base[1])],
                        "door": [int(door[0]), int(door[1])]})
        self._building_uses(s, out)
        return out

    # categorias: lojas e serviços perto da praça, a casa da roça perto da
    # fazenda, o resto moradia. Cada uma (menos moradia) ganha placa na porta.
    USES_CITY = ["shop", "inn", "clinic", "forge", "barracks"]
    USES_VILLAGE = ["shop", "inn"]

    def _building_uses(self, s, out):
        for b in out:
            b["use"] = "house"
        if not out:
            return
        c = (s["x"] * TILE + TILE // 2, s["y"] * TILE + TILE // 2)
        farm = getattr(self, "farms", {}).get(s["id"])
        free = list(out)
        if farm and len(free) > 3:
            g = farm["gate"]
            fh = min(free, key=lambda b: (b["door"][0] - g[0]) ** 2 + (b["door"][1] - g[1]) ** 2)
            fh["use"] = "farmhouse"
            free.remove(fh)
        uses = self.USES_CITY if s["kind"] == "city" else self.USES_VILLAGE
        uses = uses[:max(0, len(free) - 3)]                # sobra moradia
        free.sort(key=lambda b: (b["door"][0] - c[0]) ** 2 + (b["door"][1] - c[1]) ** 2)
        # grandes primeiro para estalagem e loja
        for u in uses:
            pick = free[0]
            if u in ("inn", "shop"):
                big = [b for b in free[:4] if b["kind"] != "cottage"]
                pick = big[0] if big else free[0]
            pick["use"] = u
            free.remove(pick)
        for b in out:
            if b["use"] == "house":
                continue
            dx, dy = b["door"]
            for off in (26, -26):
                tx, ty = int((dx + off) // TILE), int((dy - 6) // TILE)
                if self.road[ty, tx] < 0.5 and not self.solid[ty, tx]:
                    ch = (int((dx + off) // (CS * TILE)), int((dy - 6) // (CS * TILE)))
                    self.objs.setdefault(ch, []).append({"kind": "prop", "s": "farm", "v": "sign_" + b["use"],
                        "x": dx + off - ch[0] * CS * TILE, "y": ty * TILE + TILE - 1 - ch[1] * CS * TILE})
                    self.solid[ty, tx] = True
                    b["sign"] = [int(dx + off), int(ty * TILE + TILE - 1)]
                    break

    def _door_route(self, door, taken, own, ty, win=40):
        """BFS (4 vizinhos) da frente da porta até a rua, sem passar por casa;
        devolve pontos (tiles) ou None."""
        H, W = self.H, self.W
        sx, sy = int(door[0] // TILE), int(door[1] // TILE)
        x0, y0 = max(0, sx - win), max(0, sy - win)
        x1, y1 = min(W, sx + win), min(H, sy + win)
        blocked = taken[y0:y1, x0:x1].copy() | self.wet[y0:y1, x0:x1] | self.solid[y0:y1, x0:x1]
        # a frente da própria casa (abaixo da base) é livre
        oy0, oy1 = max(ty + 1, own[0].start), own[0].stop
        blocked[max(0, oy0 - y0):max(0, oy1 - y0), max(0, own[1].start - x0):max(0, own[1].stop - x0)] = False
        goal = self.road[y0:y1, x0:x1] > 0.5
        start = (sy - y0, sx - x0)
        if not (0 <= start[0] < y1 - y0 and 0 <= start[1] < x1 - x0) or blocked[start]:
            return None
        prev = {start: None}
        q = [start]
        i = 0
        end = None
        while i < len(q):
            cy, cx = q[i]; i += 1
            if goal[cy, cx]:
                end = (cy, cx)
                break
            for dy, dx in ((1, 0), (0, 1), (0, -1), (-1, 0)):
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < y1 - y0 and 0 <= nx < x1 - x0 and not blocked[ny, nx] and (ny, nx) not in prev:
                    prev[(ny, nx)] = (cy, cx)
                    q.append((ny, nx))
        if end is None:
            return None
        pts = []
        c = end
        while c is not None:
            pts.append((c[1] + x0 + 0.5, c[0] + y0 + 0.5))
            c = prev[c]
        return pts[::-1]

    def landmarks(self, sdf):
        """Pontos úteis perto do spawn (testes, debug): margem e água funda do lago mais perto."""
        start = next((s for s in self.sites if s["start"]), self.sites[0])
        deep = np.argwhere(sdf < -5)
        d2 = (deep[:, 0] - start["y"]) ** 2 + (deep[:, 1] - start["x"]) ** 2
        y, x = deep[int(np.argmin(d2))]
        # anda do ponto fundo em direção ao spawn até a terra firme (margem)
        vx, vy = start["x"] - x, start["y"] - y
        L = math.hypot(vx, vy) or 1
        sx, sy = float(x), float(y)
        for _ in range(int(L)):
            sx += vx / L
            sy += vy / L
            if sdf[int(sy), int(sx)] > 1.5:
                break
        return {"deep_water": [int(x) * TILE + 8, int(y) * TILE + 8],
                "shore": [int(sx) * TILE + 8, int(sy) * TILE + 8]}

    def _obj(self, objs, x, y, rec, rng, solid=False):
        c = (x // CS, y // CS)
        lx, ly = x - c[0] * CS, y - c[1] * CS
        rec = dict(rec)
        rec["cell"] = [lx, ly]
        rec["x"] = lx * TILE + TILE / 2 + int(rng.integers(-4, 5))
        rec["y"] = ly * TILE + TILE - 1
        # o monte da mina ocupa esse lugar (o sorteio acima continua igual: o
        # resto do mundo não muda)
        if self.mine_clear and rec.get("kind") in ("tree", "prop"):
            wx, wy = c[0] * CS * TILE + rec["x"], c[1] * CS * TILE + rec["y"]
            x0, y0, x1, y1 = self.mine_clear
            if x0 <= wx < x1 and y0 <= wy < y1:
                return
        objs.setdefault(c, []).append(rec)
        if solid:
            self.solid[y, max(0, x - 1):x + 2] = True

    def biomes(self):
        b = self.reg_biome[self.reg].astype(np.int16)
        b = np.where(self.peak, BIOMES.index("peak"), b)
        b = np.where(self.lava, BIOMES.index("lava"), b)
        self.biome = b
        self.solid = self.peak | self.lava

    # ─── saída ───────────────────────────────────────────────────────────────
    def write(self, totals):
        os.makedirs(OUT, exist_ok=True)
        H, W = self.H, self.W
        land_d = nd.distance_transform_edt(~self.wet)
        water_d = nd.distance_transform_edt(self.wet)
        sdf = np.where(self.wet, -(water_d - 0.5), land_d - 0.5)
        wb = np.clip((sdf - WATER_MIN) * 255.0 / (WATER_MAX - WATER_MIN), 0, 255).astype(np.uint8)
        wb.tofile(os.path.join(OUT, "water.bin"))
        snow = nd.uniform_filter((self.biome == BIOMES.index("snow")).astype(np.float32), 7)
        (snow * 255).astype(np.uint8).tofile(os.path.join(OUT, "snow.bin"))
        # lajes de pedra só dentro de vilas e cidades; fora delas, terra batida
        town = np.zeros((H, W), bool)
        for s in self.sites:
            town |= ((self.xx - s["x"]) / s["rx"]) ** 2 + ((self.yy - s["y"]) / s["ry"]) ** 2 < 1.0
        road = np.clip(self.road * 1.2, 0, 1)
        path = nd.gaussian_filter(np.where(town, road, 0), 0.7)
        (path * 255).astype(np.uint8).tofile(os.path.join(OUT, "path.bin"))
        trail = nd.gaussian_filter(np.where(town, 0, road), 0.9)
        (trail * 255).astype(np.uint8).tofile(os.path.join(OUT, "trail.bin"))
        (self.biome + 1).astype(np.uint8).tofile(os.path.join(OUT, "biome.bin"))
        hgt = nd.gaussian_filter(np.clip(self.elev, 0, 1), 1.2)
        (hgt * 255).astype(np.uint8).tofile(os.path.join(OUT, "height.bin"))

        info = (self.biome + 1).astype(np.uint8)
        info |= np.where(self.wet, INFO_WATER, 0).astype(np.uint8)
        info |= np.where(self.solid & ~self.wet, INFO_SOLID, 0).astype(np.uint8)
        cx_n, cy_n = (W + CS - 1) // CS, (H + CS - 1) // CS
        ground = bytearray(struct.pack("<H", 0))
        for ly in range(CS):
            for lx in range(CS):
                ground += struct.pack("<hhHHHH", lx, ly, 0, 0, 0, 0)
        ground = bytes(ground)
        offsets = {}
        nonempty = 0
        with open(os.path.join(OUT, "chunks.bin"), "wb") as fc, open(os.path.join(OUT, "index.bin"), "wb") as fi:
            fi.write(b"OWIX" + struct.pack("<IIII", 1, cx_n, cy_n, CS))
            table = bytearray()
            for cy in range(cy_n):
                for cx in range(cx_n):
                    blk = np.zeros((CS, CS), np.uint8)
                    sub = info[cy * CS:(cy + 1) * CS, cx * CS:(cx + 1) * CS]
                    blk[:sub.shape[0], :sub.shape[1]] = sub
                    solid = (blk & INFO_SOLID) != 0
                    rects = greedy_rects(solid)
                    objs = self.objs.get((cx, cy), [])
                    out = bytearray(struct.pack("<BB", 1, 1))
                    out += struct.pack("<BI", 0, len(ground)) + ground
                    out += blk.tobytes()
                    out += struct.pack("<H", len(rects))
                    for r in rects:
                        out += struct.pack("<BBBB", *r)
                    js = json.dumps(objs, separators=(",", ":"), ensure_ascii=False).encode() if objs else b""
                    out += struct.pack("<I", len(js)) + js
                    blob = struct.pack("<I", len(out)) + zlib.compress(bytes(out), 9)
                    ent = offsets.get(blob)
                    if ent is None:
                        ent = (fc.tell(), len(blob))
                        fc.write(blob)
                        offsets[blob] = ent
                    nonempty += 1
                    table += struct.pack("<II", *ent)
            fi.write(table)
        start = next((s for s in self.sites if s["start"]), self.sites[0])
        villages = {}
        for s in self.sites:
            villages[s["id"]] = {"kind": s["kind"], "name": s["name"], "region": s["region"],
                                 "center": [s["x"] * TILE + TILE // 2, s["y"] * TILE + TILE // 2],
                                 "radius": [s["rx"] * TILE, s["ry"] * TILE],
                                 "buildings": getattr(self, "buildings", {}).get(s["id"], []),
                                 "farm": getattr(self, "farms", {}).get(s["id"])}
        ramps = []
        for b in BIOMES:
            r = RAMPS.get(b)
            ramps.append([list(c) for c in r] if r else None)
        manifest = {
            "version": 1, "source": "tools/world/gen_continent.py", "tile_size": TILE, "tex_scale": 2,
            "chunk_size": CS, "width": W, "height": H, "chunks_x": cx_n, "chunks_y": cy_n, "repeat": 1,
            "ground_layer": GROUND_LAYER,
            "layers": [{"name": GROUND_LAYER, "offset": [0, 0], "visible": True, "collision": True,
                        "opacity": 1, "properties": {"animate": True}}],
            "biomes": BIOMES, "biome_ramps": ramps,
            "water": {"file": "water.bin", "width": W, "height": H, "min": WATER_MIN, "max": WATER_MAX,
                      "info_bit": INFO_WATER, "snow": "snow.bin", "path": "path.bin", "trail": "trail.bin",
                      "biome": "biome.bin", "height_map": "height.bin"},
            "tilesets": [{"id": 0, "name": "grass", "texture": "res://images/hd/grass.png", "scale": 2,
                          "tile_size": [32, 32], "margin": 0, "spacing": 0, "columns": 52,
                          "tiles": [{"a": [0, 0], "alt": [0], "ys": -100000, "p": {"type": "grass"}}],
                          "fold": None}],
            "spawn": villages[start["id"]]["center"],
            "villages": villages,
            "regions": [{"id": r["id"], "name": r["name"], "biome": r["biome"],
                         "at": [round(self.ref(r["seeds"][0])[0] * TILE), round(self.ref(r["seeds"][0])[1] * TILE)]}
                        for r in self.cfg["regions"]],
            "roads": self.road_lines,
            "totals": totals,
            "landmarks": self.landmarks(sdf),
        }
        with open(os.path.join(OUT, "world.json"), "w") as f:
            json.dump(manifest, f, ensure_ascii=False, separators=(",", ":"))
        log("chunks: %d (únicos %d)  chunks.bin %.1f MB" % (nonempty, len(offsets),
            os.path.getsize(os.path.join(OUT, "chunks.bin")) / 1e6))

    def preview(self):
        from PIL import Image, ImageDraw
        pal = np.zeros((len(BIOMES), 3), np.uint8)
        for i, b in enumerate(BIOMES):
            r = RAMPS.get(b)
            pal[i] = r[1] if r else ((118, 143, 93) if b == "grass" else (216, 223, 232))
        img = pal[self.biome].astype(np.float32)
        gy, gx = np.gradient(nd.gaussian_filter(np.clip(self.elev, 0, 1), 2))
        shade = np.clip(1.0 - (gx + gy) * 18, 0.7, 1.3)
        img *= shade[..., None]
        deep = nd.distance_transform_edt(self.wet)
        wc = np.where((deep > 10)[..., None], [46, 87, 105], [110, 163, 153]).astype(np.float32)
        img = np.where(self.wet[..., None], wc, img)
        img = np.where((self.road > 0.4)[..., None], [200, 185, 140], img)
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
        dr = ImageDraw.Draw(im)
        for s in self.sites:
            r = 9 if s["kind"] == "city" else 6
            dr.ellipse([s["x"] - r, s["y"] - r, s["x"] + r, s["y"] + r],
                       fill=(250, 220, 90) if s["start"] else (240, 240, 240), outline=(30, 30, 30), width=2)
            dr.text((s["x"] + 12, s["y"] - 6), s["name"], fill=(20, 20, 20))
        im = im.resize((self.W // 2, self.H // 2), Image.LANCZOS)
        im.save(os.path.join(OUT, "preview.png"))


def greedy_rects(solid):
    cs = solid.shape[0]
    used = np.zeros_like(solid)
    rects = []
    for y in range(cs):
        for x in range(cs):
            if not solid[y, x] or used[y, x]:
                continue
            w = 1
            while x + w < cs and solid[y, x + w] and not used[y, x + w]:
                w += 1
            h = 1
            while y + h < cs and solid[y + h, x:x + w].all() and not used[y + h, x:x + w].any():
                h += 1
            used[y:y + h, x:x + w] = True
            rects.append((x, y, w, h))
    return rects


def main():
    global T0
    T0 = time.time()
    cfg = json.load(open(CFG))
    c = Continent(cfg)
    c.land()
    c.regions()
    c.elevation()
    c.rivers()
    c.lakes()
    c.water()
    c.settlements()
    c.roads()
    c.biomes()
    totals = c.objects()
    totals["houses"] = c.towns()
    c.mine_site()
    c.write(totals)
    c.preview()
    log("pronto:", OUT)


if __name__ == "__main__":
    main()
