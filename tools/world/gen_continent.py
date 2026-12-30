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
          grades em zlib (grids.py; nome, largura e altura no manifesto):
          water       distância com sinal até a costa (como build_world.py)
          snow        região de neve (1/2)     path   lajes de vila   pave  rua da capital
          trail       estrada de terra         biome  bioma por célula (índice+1)
          height      altitude 0..255 (1/2)
          preview.png visão geral (1 px = 2 tiles)

Passos: forma do continente (ruído) -> regiões (Voronoi distorcido) ->
altitude (cordilheiras, vulcões) -> rios (priority-flood numa grade 1/4) ->
lagos -> assentamentos (marcados: área limpa + praça; casas virão depois) ->
estradas (Dijkstra na grade 1/4) -> pontos de interesse -> árvores e pedras por
região -> chunks -> mina (mina_site.place: mancha no rio, com a água já gravada).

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
from collections import Counter

import numpy as np
import scipy.ndimage as nd
from PIL import Image
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra, minimum_spanning_tree

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CFG = os.path.join(ROOT, "tools", "world", "continent.json")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruinas  # noqa: E402
import ruas  # noqa: E402  (ruas, móveis e mapa do piso das cidades)
import tharion  # noqa: E402  (planta da cidade murada)
from shops import KINDS, USE as SHOP_USE  # noqa: E402
import lugares  # noqa: E402  (praça, feira, portões e postos de cada cidade)
import check_places  # noqa: E402  (um bioma por lugar, folga, água)
import grids  # noqa: E402  (grades comprimidas)
import mina_site  # noqa: E402  (lugar da mina: mancha e filete)
import mina_lago  # noqa: E402  (córrego e mancha da mina do lago)
from scipy.spatial import cKDTree  # noqa: E402
import pegada  # noqa: E402  (onde cada peça encosta no chão)
import pois  # noqa: E402  (montagem dos pontos de interesse)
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
# mato e pedra de cada bioma (folha fm): 4 arbustos (o 2 é tronco caído, sólido),
# pedras sólidas (a primeira é a grande) e pedrinhas de passar
WILD = {b: {"bush": ["fm:bush_%s%d" % (b, k) for k in range(4)],
            "rock": ["fm:pedra_%s%d" % (b, k) for k in range(4)],
            "pebble": ["fm:pedra_%s%d" % (b, k) for k in (4, 5)]}
        for b in ("forest", "meadow", "darkwood", "cursed", "hills", "redland", "desert", "ash", "rock", "snow", "swamp")}
WILD["grass"] = {"bush": ["fm:bush_green%d" % k for k in range(4)],
                 "rock": ["props:rock_big_a", "props:rock_big_b", "fm:rock_moss", "fm:rock_small"],
                 "pebble": ["fm:pebbles_a", "fm:pebbles_b"]}
RUINS = ["pillar_bits", "pillar_down", "obelisk", "rune_stone", "shrine"]
# Mina velha (tools/world/mina_site.py): monte de pedra com colisão própria e área sem
# árvores. mina.json traz a arte e as partes; o lugar é o "mine" de continent.json.
MINE_JSON = os.path.join(ROOT, "images", "world", "mina", "mina.json")
HOUSES_JSON = os.path.join(ROOT, "images", "pack", "houses.json")
# capacidade (moradores) por tipo de casa; o resto da vila mora na mais perto
HOUSE_CAP = {"cottage": 4, "manor": 6, "hall": 10}
PLAZA_R = {"city": 12, "village": 7}    # raio da praça (tiles), calçada como a rua
# máximo de cada tamanho por lugar; continent.json "homes" troca
HOMES = {"hall": 1, "mid": 8, "small": 10 ** 6}
# como as casas se arrumam (continent.json "lots" troca). hug: peso da distância da porta
# até a rua (0 = só vale o centro); front: tiles livres na frente; gap: folga em volta;
# jitter: sorteio; inner: miolo sem casa; reach: quanto o lote pode custar além do limite do tamanho;
# path: caminho mais comprido (tiles) da porta até a rua
LOTS = {"hug": 0.0, "front": 3, "gap": 1, "jitter": 0.15, "inner": 0.1, "reach": 0.0, "path": 10 ** 6}
STREET_LOTS = dict(LOTS, hug=0.05, front=1, jitter=0.03, inner=0.0, reach=0.6, path=24)      # vila com ruas próprias


def house_sheet(s):
    """folha das casas do lugar (tools/world/pack_modelos.py)"""
    return "houses_" + s["style"]


def sheet_meta(name):
    """folha de images/pack -> {id: variante}"""
    if name not in _SHEETS:
        _SHEETS[name] = {v["id"]: v for v in json.load(open(os.path.join(ROOT, "images", "pack", name + ".json")))["variants"]}
    return _SHEETS[name]


_SHEETS = {}


def house_size(vid):
    return vid.split("_")[0]


def sprite_span(v):
    """(base até a borda esquerda, largura, base até o topo) do desenho, com todas as partes"""
    parts = v.get("parts") or [{"rect": v["rect"], "origin": [-v["base"][0], -v["base"][1]]}]
    x0 = min(p["origin"][0] for p in parts)
    x1 = max(p["origin"][0] + p["rect"][2] for p in parts)
    return -x0, x1 - x0, -min(p["origin"][1] for p in parts)


def house_tiles(v, bx, by):
    """tiles sólidos da casa com a base em (bx, by): a pegada e o que ela tem encostado no
    chão ao lado ("solids": pedra, lenha, carroça), em cada tile coberto por 5 px ou mais"""
    fw, fh = v["foot"]
    out = [(slice(int((by - fh) // TILE), int(by // TILE) + 1), slice(int((bx - fw / 2) // TILE), int((bx + fw / 2) // TILE) + 1))]
    for x, y, w, h in v.get("solids", []):
        out.append(tuple(slice(math.ceil((a - 11) / TILE), int((a + n - 5) // TILE) + 1) for a, n in ((by + y, h), (bx + x, w))))
    return out


T0 = time.time()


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


def enlarge(a, shape):
    return a if a.shape == tuple(shape) else \
        nd.zoom(a, (shape[0] / a.shape[0], shape[1] / a.shape[1]), order=1, grid_mode=True, mode="nearest").astype(np.float32)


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
        # escala do mundo: o ruído grande (costa, fronteira, relevo, rios) foi afinado
        # em base_size e cresce com o mapa, que mantém a mesma forma; cidade, estrada,
        # árvore e largura de rio são sempre em tiles
        self.base = tuple(cfg["base_size"][::-1])
        self.u = self.W / cfg["base_size"][0]
        self.mine = json.load(open(MINE_JSON))
        self.mine["origin"] = cfg["mine"]["origin"]        # px do mundo
        ox, oy = self.mine["origin"]
        w, h = self.mine["size"]
        self.mine_box = (slice(oy // TILE, (oy + h) // TILE + 1), slice(ox // TILE, (ox + w) // TILE + 1))

    def noise(self, cell, octaves, rng, gain=0.5):
        """fbm no tamanho-base, ampliado para o mapa"""
        return enlarge(fbm(self.base, cell, octaves, rng, gain), (self.H, self.W))

    def shrink(self, a):
        """amostra um campo do mapa no tamanho-base"""
        iy = ((np.arange(self.base[0]) + 0.5) * self.H / self.base[0]).astype(int)
        ix = ((np.arange(self.base[1]) + 0.5) * self.W / self.base[1]).astype(int)
        return a[np.ix_(iy, ix)]

    def soft(self, a, sigma):
        """desfoque largo (sigma em células do tamanho-base)"""
        return enlarge(nd.gaussian_filter(self.shrink(a), sigma), (self.H, self.W))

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
        n = self.noise(220, 7, rng)
        v = 1.0 - d + (n - 0.5) * 0.75
        land = v > self.cfg["sea_level"]
        isl = self.noise(36, 4, rng)
        land |= (d > 0.88) & (d < 1.1) & (isl > 0.84)
        m = 14
        land[:m, :] = land[-m:, :] = False
        land[:, :m] = land[:, -m:] = False
        # limpa: só massas com >= 300 células; buracos pequenos viram terra
        lab, k = nd.label(land)
        sizes = nd.sum(land, lab, range(1, k + 1))
        keep = np.zeros(k + 1, bool)
        keep[1:] = sizes >= 300 * self.u ** 2
        land = keep[lab]
        sea = ~land
        lab, k = nd.label(sea)
        sizes = nd.sum(sea, lab, range(1, k + 1))
        small = np.zeros(k + 1, bool)
        small[1:] = sizes < 2500 * self.u ** 2
        land |= small[lab]
        self.landmask = land
        self.d_shape = d
        log("terra: %.1f%%" % (100 * land.mean()))

    # ─── terreno de cada lugar ───────────────────────────────────────────────
    CITY_AREA = (75, 65)       # meia largura e altura reservadas a cidade ainda sem planta
    LAND_MARGIN = 40, 160       # tiles do bioma dono em volta do terreno: mínimo + ruído (0..1)
    VALLEY = 30, 100           # em volta do terreno não há montanha; ela volta aos poucos

    def places(self):
        """Onde fica cada lugar e que terreno ocupa: o contorno da cidade murada,
        ou a elipse "area" (meia largura, meia altura em tiles). "region" = a
        região dona: o terreno inteiro e uma margem ficam nela (regions)."""
        ids = [r["id"] for r in self.cfg["regions"]]
        self.sites = []
        for s in self.cfg["settlements"]:
            x, y = (int(v) for v in self.ref(s["at"]))
            city = s.get("kind") == "city"
            rx, ry = s.get("size") or ((40, 32) if city else (32, 26))   # tiles (vila ~1000x800 px)
            self.sites.append({"id": s["id"], "kind": s.get("kind", "village"), "name": s.get("name", s["id"]),
                               "x": x, "y": y, "rx": rx, "ry": ry, "start": bool(s.get("start")),
                               "area": tuple(s.get("area") or s.get("size") or self.CITY_AREA),
                               "build": bool(s.get("build")), "style": s["style"], "people": s.get("people", ""),
                               "walls": s.get("walls", ""), "streets": s.get("streets", []), "ponds": s.get("ponds", []),
                               "lots": s.get("lots", {}), "homes": s.get("homes", {}), "uses": s.get("uses"),
                               "farm": s.get("farm"), "trees": s.get("trees", 0),
                               "groves": s.get("groves", []),
                               "region": s["region"], "reg": ids.index(s["region"])})

    def _ellipse(self, s, rx, ry):
        return ((self.xx - s["x"]) / rx) ** 2 + ((self.yy - s["y"]) / ry) ** 2 < 1.0

    def _dentro(self, s, x, y):
        return ((x - s["x"]) / s["rx"]) ** 2 + ((y - s["y"]) / s["ry"]) ** 2 < 1.0

    folha = staticmethod(lambda nome: sheet_meta(nome))

    def terrain(self, s):
        """tiles do terreno do lugar"""
        return self._walled_mask(s) if s["walls"] else self._ellipse(s, *s["area"])

    def _around(self, s, pad):
        """janela do mapa com o terreno do lugar e pad tiles em volta"""
        r = 150 + pad                      # nenhum terreno passa de 150 tiles do centro
        return (slice(max(0, s["y"] - r), s["y"] + r), slice(max(0, s["x"] - r), s["x"] + r))

    def _margin(self, i):
        """largura (tiles) da margem da região i: ruído com sorteio próprio, esticado para variar toda"""
        n = self.noise(70, 6, np.random.default_rng([self.cfg.get("seed", 1), i]), 0.6)
        lo, hi = np.percentile(n, (4, 96))
        return self.LAND_MARGIN[0] + self.LAND_MARGIN[1] * np.clip((n - lo) / (hi - lo), 0, 1)

    def regions(self):
        H, W, rng = self.H, self.W, self.rng
        regs = self.cfg["regions"]
        wx = (self.noise(160, 6, rng, 0.55) - 0.5) * 230 * self.u
        wy = (self.noise(160, 6, rng, 0.55) - 0.5) * 230 * self.u
        X, Y = self.xx + wx, self.yy + wy
        best = np.full((H, W), np.inf, np.float32)
        reg = np.zeros((H, W), np.int16)
        for i, r in enumerate(regs):
            for s in r["seeds"]:
                px, py = self.ref(s)
                dd = (X - px) ** 2 + (Y - py) ** 2 - float(r.get("weight", 0.0)) * self.u ** 2
                upd = dd < best
                best[upd] = dd[upd]
                reg[upd] = i
        self.reg_free = reg.copy()     # sem os lugares: os rios correm por este relevo
        # cada lugar puxa a fronteira: do terreno (0) até a margem (1) vale a região
        # dona; entre dois lugares ganha o de menor proporção, então nenhum perde terreno
        pull = np.ones((H, W), np.float32)
        self.near_place = np.full((H, W), np.inf, np.float32)
        margins = {i: self._margin(i) for i in sorted({s["reg"] for s in self.sites})}
        for s in self.sites:
            box = self._around(s, max(sum(self.LAND_MARGIN), sum(self.VALLEY)))
            d = nd.distance_transform_edt(~self.terrain(s)[box]).astype(np.float32)
            np.minimum(self.near_place[box], d, out=self.near_place[box])
            part = d / margins[s["reg"]][box]
            upd = part < pull[box]
            pull[box][upd] = part[upd]
            reg[box][upd] = s["reg"]
        self.reg = reg
        self.reg_biome = np.array([BIOMES.index(r["biome"]) for r in regs], np.int16)

    def elevation(self):
        H, W, rng = self.H, self.W, self.rng
        regs = self.cfg["regions"]
        coast = nd.distance_transform_edt(self.landmask).astype(np.float32)
        base = np.clip(coast / (110.0 * self.u), 0, 1) ** 0.7 * 0.32 + (self.noise(120, 5, rng) - 0.5) * 0.14
        mountain = np.array([float(r.get("mountain", 0)) for r in regs], np.float32)
        self.flow_mmask = self.soft(mountain[self.reg_free], 22)
        mmask = self.soft(mountain[self.reg], 22) * np.clip((self.near_place - self.VALLEY[0]) / self.VALLEY[1], 0, 1)
        ridge = 1.0 - np.abs(2.0 * self.noise(70, 5, rng) - 1.0)
        bumps = self.noise(30, 3, rng)
        rise = 0.18 + 0.62 * ridge ** 1.6 + 0.12 * bumps
        elev = base + mmask * rise
        self.lava = np.zeros((H, W), bool)
        self.volc = []
        for v in self.cfg.get("volcanoes", []):
            px, py = self.ref(v["at"])
            r = v["r"] * self.sx
            dist = np.sqrt((self.xx - px) ** 2 + (self.yy - py) ** 2)
            cone = np.clip(1 - dist / r, 0, 1)
            base += cone ** 1.3 * 0.75
            elev += cone ** 1.3 * 0.75
            crater = dist < r * 0.13 * (0.8 + 0.4 * bumps)
            self.lava |= crater
            base[crater] -= 0.15
            elev[crater] -= 0.15
            self.volc.append((px, py, r))
        elev = np.where(self.landmask, elev, -0.1)
        self.elev = np.clip(elev, -0.1, 1.2).astype(np.float32)
        self.flow_elev = np.clip(np.where(self.landmask, base + self.flow_mmask * rise, -0.1), -0.1, 1.2).astype(np.float32)
        self.mmask = mmask
        # rios de lava: descem a encosta a partir da cratera, sinuosos
        lrng = np.random.default_rng(self.cfg.get("seed", 1) + 7)
        flow = np.zeros((H, W), np.float32)
        for (px, py, r) in self.volc:
            for k in range(3):
                a = lrng.random() * 6.283
                x, y = px + math.cos(a) * r * 0.12, py + math.sin(a) * r * 0.12
                pts = [(x, y)]
                for _ in range(int(r * 0.7 / self.u)):
                    best = None
                    for t in range(12):
                        b = a + (t - 5.5) * 0.18
                        nx, ny = x + math.cos(b) * self.u, y + math.sin(b) * self.u
                        if not (0 <= int(nx) < W and 0 <= int(ny) < H):
                            continue
                        z = self.elev[int(ny), int(nx)] + lrng.random() * 0.01
                        if best is None or z < best[0]:
                            best = (z, nx, ny, b)
                    if best is None or not self.landmask[int(best[2]), int(best[1])]:
                        break
                    _, x, y, a = best
                    pts.append((x, y))
                stamp(flow, densify(pts, 1.0), 1.2)
        self.lava |= (flow > 0.5) & self.landmask
        self.peak = self.landmask & (self.elev > 0.74) & (mmask > 0.25) & ~self.lava
        for (px, py, r) in self.volc:      # encosta do vulcão: cinza andável (sem neve, sem pico)
            self.peak &= ((self.xx - px) ** 2 + (self.yy - py) ** 2) > (r * 0.8) ** 2
        log("picos: %.1f%%  lava: %d células" % (100 * self.peak.mean(), self.lava.sum()))

    # rios: priority-flood (sem depressões) na grade 1/4 e descida até o mar. Correm
    # pelo relevo sem os lugares: mover ou crescer uma vila não muda o curso deles
    def rivers(self):
        k = round(COARSE * self.u)
        land = self.landmask[::k, ::k]
        e = self.flow_elev[::k, ::k] + fbm(land.shape, 12, 3, np.random.default_rng(9)) * 0.06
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
        mm = self.flow_mmask[::k, ::k]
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
                off = (math.sin(j * 0.07 + ph) * 3.0 + math.sin(j * 0.23 + ph * 2) * 1.2) * self.u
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
        warp = self.noise(25, 3, self.rng)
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
        self.site_mask = np.zeros((self.H, self.W), bool)
        for s in self.sites:
            area = self._town_mask(s)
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
        cost = 1.0 + slope * 60 * self.u + peak * 25.0 + river * 12.0 + self.lava[::k, ::k] * 80.0
        cost = np.where(ocean, np.inf, cost).astype(np.float64)
        for s in self.sites:
            if s["walls"]:
                cost[self._walled_mask(s)[::k, ::k]] = np.inf
        cost[tuple(slice(b.start // k - 1, b.stop // k + 2) for b in self.mine_box)] = np.inf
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
        nodes = [(self._entry(s)[1] // k) * w + self._entry(s)[0] // k for s in self.sites]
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
        for s in self.sites:     # praça (a cidade murada tem a própria planta)
            if not s["walls"]:
                stamp(road, [(s["x"], s["y"])], PLAZA_R[s["kind"]])
        self.road = road
        on = road > 0.3
        bridge = on & self.wet & self.landmask           # vau / ponte sobre rio e lago
        lab, n = nd.label(nd.binary_dilation(bridge & self.river, iterations=3))
        self.bridges = [(int(x), int(y)) for y, x in nd.center_of_mass(lab > 0, lab, range(1, n + 1))]
        self.river &= ~nd.binary_dilation(bridge, iterations=1)
        self.lake &= ~nd.binary_dilation(bridge, iterations=1)
        self.water()
        self.peak &= ~nd.binary_dilation(on, iterations=3)
        self.lava &= ~nd.binary_dilation(on, iterations=2)
        log("estradas: %d trechos" % len(edges))

    # ─── pontos de interesse: na beira da estrada, a cada "gap" tiles, e soltos no mato ─
    SEEN = 40              # tiles da estrada: dali o jogador vê o ponto

    def points_of_interest(self):
        """self.pois = [{"id", "kind", "x", "y", "r"}] (tiles). Ponte e cidade contam
        como algo visto no caminho. O sorteio é próprio: não mexe no resto do mundo."""
        cfg, rng = self.cfg["pois"], np.random.default_rng(self.cfg.get("seed", 1) + 23)
        block = self.wet | self.peak | self.lava
        block[self.mine_box] = True
        self.poi_mask = np.zeros((self.H, self.W), bool)   # chão dos pontos: sem árvore do sorteio
        town = np.zeros((self.H, self.W), bool)
        for s in self.sites:
            box = self._around(s, 30)
            town[box] |= nd.binary_dilation(self.terrain(s)[box], iterations=20)
        self.pois = []
        seen = list(self.bridges)

        def add(x, y, apart, away=(0.0, 0.0)):
            """away: direção da estrada para fora; o ponto fica logo depois da beira"""
            if not (0 <= x < self.W and 0 <= y < self.H) or not self.landmask[int(y), int(x)]:
                return False
            near = sorted(self.pois, key=lambda p: math.hypot(p["x"] - x, p["y"] - y))[:2]
            if near and math.hypot(near[0]["x"] - x, near[0]["y"] - y) < apart:
                return False
            bio = BIOMES[self.biome[int(y), int(x)]]
            kinds = [k for k in cfg["kinds"] if (not k["biomes"] or bio in k["biomes"]) and not k.get("shore")
                     and k["id"] not in [p["kind"] for p in near if k["id"] != "ruina"]]
            if not kinds:
                return False
            w = np.array([k["weight"] for k in kinds])
            k = kinds[int(rng.choice(len(kinds), p=w / w.sum()))]
            gap = k["r"] + rng.uniform(5, 14)
            x, y, q = x + away[0] * gap, y + away[1] * gap, k["r"] + 2
            box, far = ((slice(max(0, int(y) - n), int(y) + n), slice(max(0, int(x) - n), int(x) + n)) for n in (q, q + cfg["margin"]))
            if block[box].any() or town[box].any() or (self.road[box] > 0.05).any() or np.ptp(self.reg[far]):
                return False
            fixa(k, bio, int(x), int(y), near)
            if any(away):                                  # trilha que sai da estrada
                stamp(self.road, densify([(x - away[0] * d, y - away[1] * d) for d in (gap, k["r"] * k.get("trail", 0.6))], 0.5), 0.9, 0.85)
            self.road[self.wet] = 0.0
            return True

        def fixa(k, bio, x, y, near):
            p = {"id": "%s_%02d" % (k["id"], len(self.pois)), "kind": k["id"], "biome": bio, "x": x, "y": y, "r": k["r"]}
            if k["id"] == "ruina":                         # prédio diferente dos dois vizinhos
                plans = sorted(set(ruinas.CFG["biomas"][bio]["planta"]) - {n.get("planta") for n in near})
                p["planta"] = plans[int(rng.integers(len(plans)))]
            self.pois.append(p)
            seen.append((x, y))
            # sem árvore em volta; ao sul vai mais longe, senão a copa cobre o ponto
            box = (slice(max(0, y - k["r"]), y + 2 * k["r"]), slice(max(0, x - k["r"]), x + k["r"]))
            dy = self.yy[box] - y
            self.poi_mask[box] |= np.hypot(self.xx[box] - x, np.where(dy > 0, dy * 0.55, dy)) < k["r"]

        for k in cfg["kinds"]:                             # os da beira da água escolhem primeiro
            if k.get("shore"):
                self._vistas(k, block | town, fixa)
        for line in self.road_lines:
            pts = densify([(x / TILE, y / TILE) for x, y in line["pts"]], 4.0)
            run, goal = 0.0, rng.uniform(*cfg["gap"]) * 0.6
            for (x0, y0), (x, y) in zip(pts, pts[1:]):
                step = math.hypot(x - x0, y - y0)
                run += step
                if town[int(y), int(x)] or any(abs(a - x) < self.SEEN and abs(b - y) < self.SEEN for a, b in seen):
                    run = 0.0
                    continue
                if run < goal or step == 0:
                    continue
                for side in rng.permutation([-1, 1]):
                    if add(x, y, 120, (-(y - y0) / step * side, (x - x0) / step * side)):
                        run, goal = 0.0, rng.uniform(*cfg["gap"])
                        break
        on_road = len(self.pois)
        far = nd.distance_transform_edt(self.road[::8, ::8] < 0.05) * 8
        g = cfg["wild"]
        for y in range(g // 2, self.H, g // 2):
            for x in range(g // 2, self.W, g // 2):
                px, py = x + rng.uniform(-g / 5, g / 5), y + rng.uniform(-g / 5, g / 5)
                if far[min(int(py) // 8, far.shape[0] - 1), min(int(px) // 8, far.shape[1] - 1)] > 90:
                    add(px, py, g * 0.7)
        log("pontos de interesse: %d na estrada, %d no mato, %d pontes" % (on_road, len(self.pois) - on_road, len(self.bridges)))

    def _vistas(self, k, block, fixa):
        """pontos com terra ao norte e água ao sul, perto de uma estrada, ligados a ela por uma trilha"""
        rng = np.random.default_rng(self.cfg.get("seed", 1) + 29)
        agua = np.roll(nd.minimum_filter(self.wet, (8, 11)), -4, 0)            # y de 0 a +7
        chao = np.roll(nd.maximum_filter(block | (self.road > 0.05), (9, 15)), 7, 0)      # y de -11 a -3
        dist, perto = nd.distance_transform_edt(self.road < 0.5, return_indices=True)
        ys, xs = np.nonzero(agua & ~chao & (dist > 16) & (dist < k["shore"]))
        feitos = []
        for i in rng.permutation(len(ys)):
            x, y = int(xs[i]), int(ys[i])
            if not (60 < x < self.W - 60 and 60 < y < self.H - 60) or any(math.hypot(x - a, y - b) < k["apart"] for a, b in feitos):
                continue
            longe = slice(y - 16, y - 3), slice(x - 14, x + 15)
            if np.ptp(self.reg[longe]):
                continue
            ry, rx = (int(v[y - 9, x]) for v in perto)
            pts = densify([(x + 0.5, y - 5.0), (x + 0.5, y - 9.0), (rx + 0.5, ry + 0.5)], 0.5)
            if any(block[int(b), int(a)] for a, b in pts):
                continue
            feitos.append((x, y))
            fixa(k, BIOMES[self.biome[y - 6, x]], x, y, [])
            stamp(self.road, pts, 0.9, 0.85)
            aterro = np.hypot(self.xx[y - 9:y + 7, x - 8:x + 9] - x, self.yy[y - 9:y + 7, x - 8:x + 9] - y + 0.9) < 5.6      # firme embaixo do piso
            box = slice(y - 9, y + 7), slice(x - 8, x + 9)
            self.river[box] &= ~aterro
            self.lake[box] &= ~aterro
            self.landmask[box] |= aterro
        self.water()

    # ─── vegetação e pedras ──────────────────────────────────────────────────
    def objects(self):
        H, W, rng = self.H, self.W, np.random.default_rng(self.cfg.get("seed", 1) + 11)
        regs = self.cfg["regions"]
        by_color = {}
        for nm in sheet_meta("trees"):
            by_color.setdefault(nm.split("_")[0], {"tree": [], "pine": []})["pine" if "pine" in nm else "tree"].append(nm)
        forest_n = fbm((H, W), 60, 4, rng)
        dens = np.array([float(r.get("trees", 0)) for r in regs], np.float32)[self.reg]
        dens = nd.gaussian_filter(dens, 8)
        sdf_land = nd.distance_transform_edt(~self.wet)
        near_road = nd.distance_transform_edt(self.road < 0.2) < 3.5
        free = (~self.wet) & (sdf_land > 1.8) & ~self.peak & ~self.lava & ~near_road & \
               ~nd.binary_dilation(self.site_mask, iterations=6) & (self.elev < 0.82) & ~self.poi_mask
        free[self.mine_box] = False
        p = dens * (0.12 + 1.3 * np.clip((forest_n - 0.35) / 0.3, 0, 1))
        step = 3
        objs = {}
        ntree = nrock = nruin = nbush = 0
        rocky = np.isin(self.biome, [BIOMES.index(b) for b in ("hills", "rock", "redland", "desert", "ash")])
        stone = 0.0015 + 0.004 * self.mmask + 0.002 * rocky
        for y in range(1, H - 1, step):
            for x in range(1, W - 1, step):
                jx = x + int(rng.integers(0, step))
                jy = y + int(rng.integers(0, step))
                if jx >= W or jy >= H or not free[jy, jx]:
                    continue
                r = regs[int(self.reg[jy, jx])]
                wild = WILD[r["biome"]]
                u, rare = rng.random(), 1.0 - stone[jy, jx]
                if u < p[jy, jx]:
                    pool = by_color[r["palette"][int(rng.integers(0, len(r["palette"])))]]
                    pine = pool["pine"] and (rng.random() < (0.45 if self.mmask[jy, jx] > 0.3 else 0.1) or not pool["tree"])
                    pool = pool["pine" if pine else "tree"]
                    self._obj(objs, jx, jy, {"kind": "tree", "layer": "Tree Layer", "v": pool[int(rng.integers(0, len(pool)))]}, rng)
                    ntree += 1
                elif u < p[jy, jx] * 1.6 + 0.01:
                    self._wild(objs, jx, jy, wild["bush"][int(rng.integers(0, 4))], rng)
                    nbush += 1
                elif u > rare:
                    # a pedra grande é um terço; o resto divide entre médias e pedrinhas
                    k = max(0, int(rng.integers(-2, 6)))
                    self._wild(objs, jx, jy, (wild["rock"] + wild["pebble"])[k], rng)
                    nrock += 1
                elif u > rare - 0.0013 * r.get("ruins", 0):
                    self._wild(objs, jx, jy, "props:" + RUINS[int(rng.integers(0, 5))], rng)
                    nruin += 1
        self.objs = objs
        self.tree_ids = by_color
        self.streets()
        nfarm = self.farm_plots(np.random.default_rng(self.FARM_SEED))
        pois.build(self, WILD)
        self.campos_abertos()
        log("árvores: %d  arbustos: %d  pedras: %d  ruínas: %d  canteiros: %d" % (ntree, nbush, nrock, nruin, nfarm))
        return {"tree": ntree, "rock": nrock, "ruin": nruin, "farm": nfarm}

    def campos_abertos(self):
        """cfg "campos": elipse (px do mundo) em que o sorteio não deixa árvore nem pedra; a beira desfia e o capim baixo
        fica. Tira do que já foi sorteado: o resto do mundo sai igual."""
        for f in self.cfg.get("campos", []):
            (mx, my), (rx, ry) = f["at"], f["r"]
            fica = np.random.default_rng(int(mx + my))
            for (cx, cy), lista in self.objs.items():
                ox, oy = cx * CS * TILE, cy * CS * TILE
                if abs(ox - mx) > rx + CS * TILE or abs(oy - my) > ry + CS * TILE:
                    continue
                novo = []
                for o in lista:
                    d = math.hypot((ox + o["x"] - mx) / rx, (oy + o["y"] - my) / ry)
                    baixo = o["kind"] != "tree" and "up" in o
                    if baixo or d > 1 or (d > .84 and fica.random() < (d - .84) * 3):
                        novo.append(o)
                        continue
                    tx, ty = int(ox + o["x"]) // TILE, int(oy + o["y"]) // TILE
                    self.solid[ty, tx - 2:tx + 3] = False
                self.objs[(cx, cy)] = novo

    # ─── fazenda: campo cercado com porteira e caminho até a rua ─────────
    # sorteio próprio: o campo (e as casas em volta) não muda quando o resto do mundo muda
    FARM_SEED = 274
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
            if (site.get("build") or site["start"]) and not site["walls"]:   # murada: campo fora (depois)
                n += self._farm(site, rng)
        return n

    FARM_PENS = 2          # cercados por vila, lado a lado no sul (perto das últimas casas)

    def _farm(self, s, rng):
        pens = []
        spots = s["farm"] or [None] * self.FARM_PENS       # continent.json "farm": [[x, y], ...] (tiles do centro)
        near = None
        for at in spots:
            pen = self._pen(s, rng, sum(len(p["plots"]) for p in pens), near, at)
            if pen is None:
                break
            pens.append(pen)
            near = pen["center"]
        if not pens:
            log("fazenda: sem lugar em %s" % s["id"])
            return 0
        self.farms[s["id"]] = {"plots": [q for p in pens for q in p["plots"]], "gate": pens[0]["gate"],
                               "rect": pens[0]["rect"], "pens": [{"gate": p["gate"], "rect": p["rect"]} for p in pens]}
        log("fazenda %s: %d cercados, %d canteiros" % (s["id"], len(pens), len(self.farms[s["id"]]["plots"])))
        return len(self.farms[s["id"]]["plots"])

    def _pen(self, s, rng, k0, near, at=None):
        """um cercado de canteiros na metade sul da vila (o mais ao sul que couber;
        com near, o mais perto do cercado anterior; com at, o mais perto desse lugar)."""
        H, W = self.H, self.W
        iw, ih = self.FARM_W * 2, self.FARM_H * 2          # miolo em tiles
        ow, oh = iw + 2, ih + 2                            # com a cerca
        best = None
        if at:
            near = (s["x"] + at[0], s["y"] + at[1])
        for ty in range(s["y"] - s["ry"], s["y"] + s["ry"] - oh):
            for tx in range(s["x"] - s["rx"], s["x"] + s["rx"] - ow):
                cx, cy = tx + ow / 2, ty + oh / 2
                e = ((cx - s["x"]) / s["rx"]) ** 2 + ((cy - s["y"]) / s["ry"]) ** 2
                if not at and (not (0.45 < e < 0.9) or cy < s["y"]):
                    continue
                ok = True
                for (yy, xx) in ((ty, tx), (ty, tx + ow), (ty + oh, tx), (ty + oh, tx + ow)):
                    if ((xx - s["x"]) / s["rx"]) ** 2 + ((yy - s["y"]) / s["ry"]) ** 2 > 0.95:
                        ok = False
                if not ok:
                    continue
                area = (slice(ty - 2, ty + oh + 2), slice(tx - 2, tx + ow + 2))
                if self.wet[area].any() or self.peak[area].any() or self.lava[area].any() \
                        or (self.road[area] > 0.05).any() or self.farm_mask[area].any() \
                        or (at and self.keep[area].any()):
                    continue
                score = -(cy - s["y"]) / s["ry"] + float(rng.random()) * 0.05
                if near:
                    score = math.hypot(cx - near[0], cy - near[1]) / s["rx"] + float(rng.random()) * 0.02
                if best is None or score < best[0]:
                    best = (score, tx, ty)
        if best is None:
            return None
        _, fx, fy = best
        x0, y0 = fx + 1, fy + 1                            # primeiro tile do miolo
        # limpa árvores/pedras da área (e a colisão delas)
        rx0, ry0, rx1, ry1 = fx - 2, fy - 2, fx + ow + 2, fy + oh + 2
        for ch in [(cx, cy) for cy in range(ry0 // CS, ry1 // CS + 1) for cx in range(rx0 // CS, rx1 // CS + 1)]:
            keep = []
            for o in self.objs.get(ch, []):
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
        k = k0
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
            ruas.ruela(self, s, route)
        # espantalho no canto de fora; feno ao lado da porteira
        put((fx + ow) * TILE + 14, (fy + 2) * TILE + TILE - 1, {"kind": "prop", "s": "farm", "v": "scarecrow"})
        self.solid[fy + 2, fx + ow:fx + ow + 2] = True
        hx = gx + 4
        put(hx * TILE + 8, (out_y + (0 if side == "bottom" else 0)) * TILE + TILE - 1, {"kind": "prop", "s": "farm", "v": "hay"})
        self.solid[out_y, hx - 1:hx + 2] = True
        return {"plots": plots, "gate": gate_px, "rect": [fx * TILE, fy * TILE, ow * TILE, oh * TILE],
                "center": (fx + ow / 2, fy + oh / 2)}

    # ─── construções das cidades com "build" (casas do pack, porta, caminho) ─
    def towns(self):
        self.buildings = {}
        total = 0
        for s in self.sites:
            if s.get("build"):
                if s["walls"]:
                    self.buildings[s["id"]] = self._walled_town(s)
                else:
                    out = self.buildings[s["id"]] = self._build_town(s)
                    ruas.apara(self, s)
                    usados = ruas.mobilia(self, s, [self._no_mapa(b, s) for b in out])
                    log("%s: %d móveis e luzes" % (s["id"], sum(map(len, usados.values()))))
                    self._dress(s)
                total += len(self.buildings[s["id"]])
        log("casas: %d" % total)
        return total

    def _no_mapa(self, b, s):
        """(x0, y0, x1, y1 do desenho, porta) em px do mundo"""
        left, w, top = sprite_span(tharion.house_of(b["v"])[1] if s["walls"] else sheet_meta(house_sheet(s))[b["v"]])
        x, y = b["base"]
        return x - left, y - top, x - left + w, y, b["door"][0], b["door"][1]

    # ─── vilas com traçado próprio (continent.json "streets") ────────────────
    def streets(self):
        """Área construída, lagoas e ruas das vilas com "streets". Roda depois do
        sorteio das árvores: o resto do mundo sai igual, e a vila limpa a área dela
        e replanta (_dress). Tudo em tiles a partir do centro da vila:
          area   [rx, ry]                       elipse construída
          ponds  [[x, y, rx, ry, bioma da beira?], ...]
          streets, uma por item (ruas.py desenha):
            {"line": [[x, y], ...]}             rua com curvas suaves
            {"arc": [cx, cy, rx, ry, a0, a1]}   anel ou meia-lua (graus; 90 = sul)
            {"court": [x0, y0, x1, y1]}         pátio calçado
            "w": meia largura; lista = valores ao longo da rua ([1, 3.5, 1] = meia-lua)
            "ford": true = onde a rua cruza o rio vira vau, como nas estradas
            "shore": n = a rua acompanha a margem, a n tiles da água"""
        self.keep = np.zeros((self.H, self.W), bool)       # chão que nada sólido ocupa
        self.corpos = []                                   # o que barra e não é peça de folha: (x, y, w, h) px
        self.portas_pintadas = []                          # porta no alto da muralha: o muro embaixo dela barra
        self.passagens = []                                # vãos de portão e torre: arco desenhado, chão livre
        self.oasis = np.zeros((self.H, self.W), bool)      # beira de lagoa com bioma próprio (oásis)
        for s in self.sites:
            for x, y in lugares.reservado(s["id"]):
                self.keep[int(s["y"]) + y, int(s["x"]) + x] = True
            s["rede"] = []
            if s["walls"] or not s["build"]:
                continue
            if not s["streets"]:
                ruas.traca(self, s)
                continue
            s["rx"], s["ry"] = s["area"]
            win = (slice(s["y"] - s["ry"], s["y"] + s["ry"] + 1), slice(s["x"] - s["rx"], s["x"] + s["rx"] + 1))
            yy, xx = np.mgrid[-s["ry"]:s["ry"] + 1, -s["rx"]:s["rx"] + 1]
            area = (xx / s["rx"]) ** 2 + (yy / s["ry"]) ** 2 < 1.0
            self.solid[win] = np.where(area, self.peak[win] | self.lava[win], self.solid[win])
            for ch in [(cx, cy) for cy in range(win[0].start // CS, win[0].stop // CS + 1) for cx in range(win[1].start // CS, win[1].stop // CS + 1)]:
                self.objs[ch] = [o for o in self.objs.get(ch, []) if
                                 ((ch[0] * CS + o["x"] / TILE - s["x"]) / s["rx"]) ** 2 +
                                 ((ch[1] * CS + o["y"] / TILE - s["y"]) / s["ry"]) ** 2 >= 1.0]
            for x, y, rx, ry, *bank in s["ponds"]:
                a = np.arctan2(yy - y, xx - x)
                d = np.hypot((xx - x) / rx, (yy - y) / ry) / (1 + 0.10 * np.sin(3 * a + x) + 0.06 * np.sin(5 * a + y))
                self.lake[win] |= d < 1.0
                if bank:
                    green = d < 1.0 + 5.0 / min(rx, ry)
                    self.biome[win] = np.where(green, BIOMES.index(bank[0]), self.biome[win])
                    self.oasis[win] |= green
            self.water()
            ruas.traca(self, s)
            # mata da beira do terreno: nenhuma copa por cima de rua
            tv = sheet_meta("trees")
            for ch in [(cx, cy) for cy in range(win[0].start // CS - 1, win[0].stop // CS + 2) for cx in range(win[1].start // CS - 1, win[1].stop // CS + 2)]:
                fica = []
                for o in self.objs.get(ch, []):
                    if o["kind"] == "tree":
                        (bx, by), (_, _, w, h) = tv[o["v"]]["base"], tv[o["v"]]["rect"]
                        x, y = ch[0] * CS * TILE + o["x"], ch[1] * CS * TILE + o["y"]
                        copa = tuple(slice(max(0, int(a // TILE)), int(b // TILE) + 1) for a, b in ((y - by + h / 6, y), (x - bx + w / 6, x - bx + w * 5 / 6)))
                        if (self.road[copa] > 0.4).any():
                            self.solid[int(y // TILE), int(x // TILE)] = False
                            continue
                    fica.append(o)
                self.objs[ch] = fica

    def _street(self, s, st):
        """rua do traçado -> pontos (tiles do mundo) a cada meio tile"""
        if "arc" in st:
            cx, cy, rx, ry, a0, a1 = st["arc"]
            pts = [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 72)]
        elif "court" in st:
            x0, y0, x1, y1 = st["court"]
            pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        else:
            pts = chaikin(st["line"])
        pts = densify([(s["x"] + 0.5 + x, s["y"] + 0.5 + y) for x, y in pts], 0.5)
        return self._to_shore(pts, st["shore"]) if "shore" in st else pts

    def _to_shore(self, pts, off):
        """leva cada ponto da rua, pela inclinação da distância até a água, para a linha a `off` tiles dela"""
        p = np.array(pts)
        x0, y0 = (p.min(0) - 30).astype(int)
        x1, y1 = (p.max(0) + 30).astype(int)
        wet = self.wet[y0:y1, x0:x1]
        d = nd.gaussian_filter(nd.distance_transform_edt(~wet) - nd.distance_transform_edt(wet), 2.5)
        gy, gx = np.gradient(d)
        for _ in range(60):
            at = [p[:, 1] - y0 - 0.5, p[:, 0] - x0 - 0.5]
            g = np.stack([nd.map_coordinates(q, at, order=1, mode="nearest") for q in (gx, gy)], 1)
            miss = np.clip(off - nd.map_coordinates(d, at, order=1, mode="nearest"), -1, 1)
            p += g / np.maximum(np.hypot(g[:, 0], g[:, 1]), 0.2)[:, None] * miss[:, None]
        p = nd.gaussian_filter1d(p, 8, axis=0, mode="nearest")
        return densify([tuple(q) for q in p[::4]], 0.5)

    def _dress(self, s):
        """árvores em fileira ("groves") e soltas ("trees" = densidade) nas vilas com traçado próprio"""
        if not s["streets"]:
            return
        rng = np.random.default_rng(zlib.crc32(s["id"].encode()))
        taken = s.pop("taken")
        # plantio: a copa inteira fora de casa, rua, roça, água e ponto de rotina
        tv = sheet_meta("trees")
        busy = taken | (self.road > 0.05) | self.farm_mask | nd.binary_dilation(self.wet, iterations=2) | self.keep | self.solid

        def plant(v, tx, ty, room=0):
            (bx, by), (_, _, w, h) = tv[v]["base"], tv[v]["rect"]
            px, py = tx * TILE + TILE // 2, ty * TILE + TILE - 1
            box = (slice((py - by) // TILE, (py + 8) // TILE + 1), slice((px - bx) // TILE - room, (px - bx + w) // TILE + 1 + room))
            if busy[box].any():
                return False
            self._tree(v, tx, ty)
            return True

        for x0, y0, cols, rows, *kinds in s["groves"]:     # pomar: passo de 5x5 tiles
            for j in range(rows):
                for i in range(cols):
                    plant(kinds[(i + j) % len(kinds)], s["x"] + x0 + i * 5, s["y"] + y0 + j * 5)
        for ty in range(s["y"] - s["ry"], s["y"] + s["ry"], 3):
            for tx in range(s["x"] - s["rx"], s["x"] + s["rx"], 3):
                x, y = tx + int(rng.integers(0, 3)), ty + int(rng.integers(0, 3))
                u = float(rng.random())
                region = self.cfg["regions"][int(self.reg[y, x])]
                pal = region["palette"]
                if u > s["trees"] or ((x - s["x"]) / s["rx"]) ** 2 + ((y - s["y"]) / s["ry"]) ** 2 > 1.0:
                    continue
                ids = sum(self.tree_ids[pal[int(rng.integers(0, len(pal)))]].values(), [])
                if not plant(ids[int(rng.integers(0, len(ids)))], x, y) and not busy[y - 1:y + 1, x - 1:x + 2].any():
                    self._prop("fm", WILD[region["biome"]]["bush"][int(rng.integers(0, 2))][3:], x * TILE, y * TILE)

    def minas_depois(self):
        """Minas postas sobre o mundo já pronto ("minas_depois" de continent.json; o lugar vem do
        mina.json de cada uma): córrego, chão limpo e o monte. Não usam self.rng nem mexem em
        estrada, ponto de interesse ou vegetação longe delas: o resto do mundo sai igual."""
        self.corrego = np.full((self.H, self.W), np.inf)      # distância com sinal do córrego (tiles), como a sdf
        for nome in self.cfg.get("minas_depois", []):
            m = json.load(open(os.path.join(ROOT, "images", "world", nome, "mina.json")))
            linha = m.get("corrego", [])
            limpa = []                                        # (x0, y0, x1, y1) em px
            x, y, w, h = m["clear"]
            limpa.append((x, y, x + w, y + h))
            if linha:
                d = _corrego(self.W, self.H, linha)
                self.corrego = np.minimum(self.corrego, d)
                self.wet |= d < 0
                for (ax, ay), (bx, by) in zip(linha, linha[1:]):
                    for k in np.linspace(0, 1, 5):
                        px, py = ax + (bx - ax) * k, ay + (by - ay) * k
                        limpa.append((px - 60, py - 60, px + 60, py + 60))
            lado, n = CS * TILE, 0
            for (cx, cy), lista in self.objs.items():
                fica = [o for o in lista if not any(x0 <= cx * lado + o["x"] < x1 and y0 <= cy * lado + o["y"] < y1
                                                    for x0, y0, x1, y1 in limpa)]
                n += len(lista) - len(fica)
                self.objs[(cx, cy)] = fica
            log("%s: córrego e %d peças tiradas" % (nome, n))
            self.mine_site(m)

    def mine_site(self, m=None):
        """Silhueta do monte da mina (px, retângulos de mina.json) -> tiles
        sólidos: o tile coberto pela metade ou mais vira sólido, como casa e
        pedra. A colisão e os caminhos (NavService) leem isto dos chunks."""
        m = m or self.mine
        ox, oy = m["origin"]
        cw, ch = m["size"]
        tx0, ty0 = ox // TILE, oy // TILE
        tx1, ty1 = -(-(ox + cw) // TILE), -(-(oy + ch) // TILE)
        px = np.zeros(((ty1 - ty0) * TILE, (tx1 - tx0) * TILE), bool)
        dx, dy = ox - tx0 * TILE, oy - ty0 * TILE
        for x, y, w, h in m["solid"]:
            px[dy + y:dy + y + h, dx + x:dx + x + w] = True
        cover = px.reshape(ty1 - ty0, TILE, tx1 - tx0, TILE).mean(axis=(1, 3))
        block = cover >= 0.5
        # pedras soltas / grupos: silhueta inteira, mesma regra do monte
        # (tile coberto em 50% ou mais), e o centro de cada pedra sempre
        rk = np.zeros_like(px)
        for x, y, w, h in m.get("rocks", []):
            rk[dy + y:dy + y + h, dx + x:dx + x + w] = True
        block |= rk.reshape(ty1 - ty0, TILE, tx1 - tx0, TILE).mean(axis=(1, 3)) >= 0.5
        self.corpos += [(ox + x, oy + y, w, h) for x, y, w, h in m["solid"] + m.get("rocks", [])]
        feet = m.get("rock_feet", [])
        for fx, fy in feet:
            block[(oy + fy) // TILE - ty0, (ox + fx) // TILE - tx0] = True
        self.solid[ty0:ty1, tx0:tx1] |= block
        log("mina: %d tiles sólidos (%d pedras soltas)" % (int(block.sum()), len(feet)))

    def _build_town(self, s):
        rng = np.random.default_rng(self.cfg.get("seed", 1) * 31 + len(s["id"]))
        H, W = self.H, self.W
        sheet = house_sheet(s)
        of = {k: [v for v in sheet_meta(sheet).values() if house_size(v["id"]) == k] for k in HOUSE_CAP}
        lots = dict(STREET_LOTS if s["streets"] else LOTS, **s["lots"])
        homes = dict(HOMES, **s["homes"])
        gap, front = lots["gap"], lots["front"]
        taken = np.zeros((H, W), bool)                 # sprite + margem já ocupados
        # canteiros e praça ficam livres
        farm = getattr(self, "farm_mask", np.zeros((H, W), bool))
        cands = []
        win = (slice(s["y"] - s["ry"] - 1, s["y"] + s["ry"] + 3), slice(s["x"] - s["rx"] - 1, s["x"] + s["rx"] + 2))
        to_road = nd.distance_transform_edt(self.road[win] < 0.5)
        for ty in range(s["y"] - s["ry"], s["y"] + s["ry"] + 1, 2):
            for tx in range(s["x"] - s["rx"], s["x"] + s["rx"] + 1, 2):
                e = ((tx - s["x"]) / s["rx"]) ** 2 + ((ty - s["y"]) / s["ry"]) ** 2
                if lots["inner"] < e < 0.95:
                    door_d = float(to_road[ty + 1 - win[0].start, tx - win[1].start])
                    cands.append((e + lots["hug"] * door_d + float(rng.random()) * lots["jitter"], tx, ty))
        cands.sort()
        out = []
        refused, used = {}, Counter()

        def fits(v, tx, ty):
            bx_px, bw, by_px = sprite_span(v)
            base = (tx * TILE + TILE // 2, ty * TILE + TILE - 1)
            sx0 = int((base[0] - bx_px) // TILE) - gap
            sy0 = int((base[1] - by_px) // TILE) - gap
            sx1 = int((base[0] - bx_px + bw) // TILE) + 1 + gap
            sy1 = ty + 1 + front
            if sx0 < 0 or sy0 < 0 or sx1 >= W or sy1 >= H:
                return None
            area = (slice(sy0, sy1), slice(sx0, sx1))
            why = refused.setdefault(v["id"].split("_")[0], {})
            foot = house_tiles(v, *base)
            if taken[area].any() or farm[area].any() or self.wet[area].any() or self.peak[area].any() \
                    or self.keep[area].any():
                why["ocupado"] = why.get("ocupado", 0) + 1
                return None
            # REGRA: nada da casa (sprite inteiro + margem) em cima de rua/caminho
            if any(self.solid[t].any() for t in foot) or (self.road[area] > 0.05).any():
                why["rua"] = why.get("rua", 0) + 1
                return None
            for (yy, xx) in ((sy0, sx0), (sy0, sx1), (sy1, sx0), (sy1, sx1)):
                if ((xx - s["x"]) / s["rx"]) ** 2 + ((yy - s["y"]) / s["ry"]) ** 2 > 1.05:
                    why["fora"] = why.get("fora", 0) + 1
                    return None
            return base, area, foot

        # casarões primeiro (perto do centro), depois médias, depois chalés: cada
        # faixa percorre a vila toda antes da próxima
        tiers = (("hall", "hall", 0.3), ("manor", "mid", 0.8), ("cottage", "small", 1.0))
        for size, cap, emax in tiers:
            count = 0
            for e, tx, ty in cands:
                if e > emax + lots["reach"] or count >= homes[cap]:
                    continue
                got = None
                for v in sorted(of[size], key=lambda v: (used[v["id"]], float(rng.random()))):      # o modelo menos usado primeiro
                    got = fits(v, tx, ty)
                    if got:
                        break
                if not got:
                    continue
                base, area, foot = got
                taken[area] = True
                for t in foot:
                    self.solid[t] = True
                door = (base[0] + int(v["door"][0]), base[1] + 10)
                ch = (base[0] // (CS * TILE), base[1] // (CS * TILE))
                obj = {"kind": "house", "s": sheet, "v": v["id"],
                       "x": base[0] - ch[0] * CS * TILE, "y": base[1] - ch[1] * CS * TILE}
                self.objs.setdefault(ch, []).append(obj)
                # caminho de pedra da porta até a rua mais perto, contornando casas
                route = self._door_route(door, taken, area, ty)
                if route is None or len(route) > lots["path"]:      # porta sem saída (ou longe demais): desfaz esta casa
                    taken[area] = False
                    for t in foot:
                        self.solid[t] = False
                    self.objs[ch].pop()
                    continue
                ruas.ruela(self, s, route, [self._no_mapa(b, s) for b in out + [{"v": v["id"], "base": base, "door": door}]])
                count += 1
                used[v["id"]] += 1
                out.append({"id": "%s_b%02d" % (s["id"], len(out) + 1), "v": v["id"], "kind": size,
                            "cap": HOUSE_CAP[size], "base": [int(base[0]), int(base[1])],
                            "door": [int(door[0]), int(door[1])]})
        log("%s: %d casas; recusas %s" % (s["id"], len(out), refused))
        self._building_uses(s, out)
        s["taken"] = taken
        return out

    # categorias: lojas e serviços perto da praça, a casa da roça perto da
    # fazenda, o resto moradia. Cada uma (menos moradia) ganha placa na porta.
    USES_CITY = ["shop", "inn", "clinic", "forge", "barracks"]
    USES_VILLAGE = ["shop", "inn", "clinic", "forge"]

    # ─── cidade murada (tools/world/tharion.py) ──────────────────────────────
    def _walled_origin(self, s):
        """tile do canto da planta"""
        return tharion.origin(s["x"], s["y"])

    def _walled_mask(self, s):
        """tiles dentro da muralha externa (com a muralha)"""
        from PIL import ImageDraw
        tx0, ty0 = self._walled_origin(s)
        im = Image.new("L", (self.W, self.H), 0)
        poly = [(tx0 + x / TILE, ty0 + (y + tharion.C.FOOT) / TILE) for x, y in map(tharion.at, tharion.OUT)]
        ImageDraw.Draw(im).polygon(poly, fill=255)
        return np.array(im) > 0

    def _town_mask(self, s):
        """chão do lugar: dentro da muralha, ou a elipse da vila"""
        if s["walls"]:
            return self._walled_mask(s)
        return self._ellipse(s, s["rx"], s["ry"])

    def _entry(self, s):
        """onde a estrada chega: o centro, ou o pé do portão da cidade murada"""
        if not s["walls"]:
            return s["x"], s["y"]
        tx0, ty0 = self._walled_origin(s)
        gx, gy = tharion.layout_gates()[0]
        return tx0 + int(gx // TILE), ty0 + int(gy // TILE) + 2

    def _walled_town(self, s):
        """muralha (peças tharion.png), colisão com passarela e passagens, ruas da
        planta, casas, placas, barracas, jardim e praça; devolve as construções
        ("use" = o que é; "shop" = tipo da loja, tools/world/shops.py)."""
        L = tharion.layout()
        tx0, ty0 = self._walled_origin(s)
        ox, oy = tx0 * TILE, ty0 * TILE
        gh, gw = L["solid"].shape
        area = (slice(ty0, ty0 + gh), slice(tx0, tx0 + gw))
        inside = self._walled_mask(s)[area]
        self.road[area] = np.where(inside, 0.0, self.road[area])      # só as ruas da planta
        self.road[area] = np.maximum(self.road[area], L["road"] * 1.0)
        self.solid[area] = (self.solid[area] & ~inside) | L["solid"]
        self.corpos += [(ox + x, oy + y, w, h) for x, y, w, h in L["corpo"]]
        self.passagens += [[ox + v * TILE if i == 0 else oy + v * TILE if i == 1 else v * TILE for i, v in enumerate(r)] for r in pegada.retangulos(L["passage"], 1)]
        self.portas_pintadas += [[ox + x, oy + y] for x, y in L["portas"]]
        # estrada de fora até o portão
        ex, ey = self._entry(s)
        stamp(self.road, densify([(ex + 0.5, ey - 2.0), (ex + 0.5, ey + 1.5)], 0.5), 1.4, 0.9)
        L["muro"]["sombra"] &= ~np.kron(self.road[area] > 0, np.ones((TILE, TILE), bool))       # nem nas estradas de fora

        put = self.put_px
        for vid, (bx, by) in tharion.write_sheet(L):
            put({"kind": "prop", "s": tharion.SHEET, "v": vid}, ox + bx, oy + by)
        out = []
        for (vid, bx, by), use in zip(L["houses"], L["uses"]):
            sheet, v = tharion.house_of(vid)
            bx, by = ox + bx, oy + by
            for t in house_tiles(v, bx, by):
                self.solid[t] = True
            put({"kind": "house", "s": sheet, "v": vid}, bx, by)
            size = "cottage" if (vid + "__").split("_")[2] == "0" else "manor"      # térrea ou sobrado
            door = (bx + int(v["door"][0]), by + 10)
            out.append({"id": "%s_b%02d" % (s["id"], len(out) + 1), "v": vid, "kind": size,
                        "cap": HOUSE_CAP.get(size, 4), "base": [int(bx), int(by)],
                        "door": [int(door[0]), int(door[1])], "use": use})
            if use in KINDS:
                out[-1].update(use=SHOP_USE[KINDS[use][0]], shop=use)
                name, x, y = tharion.sign_at(v, use)       # pendurada na parede: a base fica 1 px à frente da casa
                put({"kind": "prop", "s": tharion.SIGNS, "v": name, "up": 1 - y}, bx + x, by + 1)
        log("%s: %d casas" % (s["id"], len(out)))
        for vid, _, bx, by in L["stalls"]:
            put({"kind": "prop", "s": tharion.SHEET, "v": vid}, ox + bx, oy + by)
            w = sheet_meta(tharion.SHEET)[vid]["foot"][0]
            self.solid[(oy + by) // TILE, (ox + bx - w // 2) // TILE:(ox + bx + w // 2) // TILE] = True
        for x, y in L["lamps"]:
            put({"kind": "prop", "s": "houses_capital", "v": "lamp_post"}, ox + x, oy + y)
            self.solid[(oy + y) // TILE, (ox + x) // TILE] = True
        fora = L["wa"] | ~L["inside"] | L["core"]          # móvel de rua: nem na arte do muro, nem no pátio do rei
        s["vetado"] = np.ones((self.H, self.W), bool)
        s["vetado"][area] = fora[:gh * TILE, :gw * TILE].reshape(gh, TILE, gw, TILE).any((1, 3))
        ruas.murada(s, [[(tx0 + x / TILE, ty0 + y / TILE) for x, y in map(tharion.at, t)] for t in tharion.STREETS], tharion.STREET / TILE / 2)
        moveis = [(x - ox, y - oy) for q in ruas.mobilia(self, s, [self._no_mapa(b, s) for b in out]).values() for x, y in q]
        for v, sheet, bx, by in L["garden"]:
            if any(abs(x - bx) < 30 and abs(y - by) < 20 for x, y in moveis):
                continue
            put({"kind": "tree", "layer": "Tree Layer", "v": v, "cell": [((ox + bx) // TILE) % CS, ((oy + by) // TILE) % CS]} if sheet == "tree"
                else {"kind": "prop", "s": sheet, "v": v}, ox + bx, oy + by)
        px, py = L["plaza"]
        fonte = sheet_meta("epic")["fountain"]
        self._piece("epic", fonte, ox + px, oy + py + fonte["foot"][1] // 2)
        log("%s: %d postes, %d móveis" % (s["id"], len(L["lamps"]), len(moveis)))
        return out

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
        uses = s["uses"] or (self.USES_CITY if s["kind"] == "city" else self.USES_VILLAGE)
        uses = uses[:max(0, len(free) - 3)]                # sobra moradia
        free.sort(key=lambda b: (b["door"][0] - c[0]) ** 2 + (b["door"][1] - c[1]) ** 2)
        # o serviço fica na maior entre as casas mais perto do centro
        for u in uses:
            pick = ([b for b in free[:4] if b["kind"] != "cottage"] or free)[0]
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

    def _prop(self, sheet, v, px, py, on_road=True):
        """peça solta (poste, banco, barril, coreto) com a base no tile de (px, py);
        só em chão livre (e fora da rua, se on_road=False). Devolve se pôs."""
        tx, ty = int(px // TILE), int(py // TILE)
        if not (0 <= tx < self.W and 0 <= ty < self.H) or self.solid[ty, tx] or self.wet[ty, tx]:
            return False
        if not on_road and self.road[ty, tx] >= 0.5:
            return False
        self._put(sheet, v, px, py)
        self.solid[ty, tx] = True
        return True

    def put_px(self, obj, px, py):
        """objeto com a base no pixel exato"""
        ch = (int(px // (CS * TILE)), int(py // (CS * TILE)))
        obj.update(x=int(px) - ch[0] * CS * TILE, y=int(py) - ch[1] * CS * TILE)
        self.objs.setdefault(ch, []).append(obj)

    def _put(self, sheet, v, px, py):
        """desenha a peça com a base no fim do tile de (px, py)"""
        meta = sheet_meta(sheet)[v]
        if pegada.raso(meta):
            return ruas.chato(self, sheet, meta, int(px), int(py // TILE) * TILE + TILE - 1)
        ch = (int(px // (CS * TILE)), int(py // (CS * TILE)))
        self.objs.setdefault(ch, []).append({"kind": "prop", "s": sheet, "v": v,
            "x": int(px) - ch[0] * CS * TILE, "y": int(py // TILE) * TILE + TILE - 1 - ch[1] * CS * TILE})

    meta = staticmethod(lambda sheet, v: sheet_meta(sheet)[v])

    @staticmethod
    def foot_box(meta, cx, cy):
        """tiles do pé de uma peça com a base em (cx, cy)"""
        fw, fh = meta["foot"]
        return (slice(min(int((cy - fh) // TILE) + 1, int(cy // TILE)), int(cy // TILE) + 1),
                slice(int((cx - fw / 2) // TILE), int((cx + fw / 2) // TILE) + 1))

    def _piece(self, sheet, meta, cx, cy):
        """peça grande (fonte, coreto, estátua) com os tiles do pé inteiro sólidos; pé [0, 0] = só desenho"""
        self._put(sheet, meta["id"], cx, cy)
        self.solid[self.foot_box(meta, cx, cy)] |= meta["foot"][0] > 0 and not pegada.raso(meta)

    def _tree(self, v, tx, ty):
        """árvore (ChoppableTree) com o pé no tile"""
        ch = (tx // CS, ty // CS)
        self.objs.setdefault(ch, []).append({"kind": "tree", "layer": "Tree Layer", "v": v, "cell": [tx - ch[0] * CS, ty - ch[1] * CS],
            "x": (tx - ch[0] * CS) * TILE + TILE // 2, "y": (ty - ch[1] * CS) * TILE + TILE - 1})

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

    def _obj(self, objs, x, y, rec, rng):
        c = (x // CS, y // CS)
        lx, ly = x - c[0] * CS, y - c[1] * CS
        rec = dict(rec, cell=[lx, ly], x=lx * TILE + TILE / 2 + int(rng.integers(-4, 5)), y=ly * TILE + TILE - 1)
        objs.setdefault(c, []).append(rec)
        return rec

    def _wild(self, objs, x, y, spec, rng):
        """mato ou pedra solta; o pé da folha diz quais tiles são sólidos (cobertos pela metade)"""
        sheet, v = spec.split(":")
        rec = self._obj(objs, x, y, {"kind": "prop", "s": sheet, "v": v}, rng)
        if pegada.raso(sheet_meta(sheet)[v]):
            topo = sheet_meta(sheet)[v]["base"][1]      # como ruas.chato, já no lugar
            rec.update(y=rec["y"] - topo, up=-topo)
            return
        half, mid = sheet_meta(sheet)[v]["foot"][0] / 2, x // CS * CS * TILE + rec["x"]
        self.solid[y, round((mid - half) / TILE):round((mid + half) / TILE)] = True

    def biomes(self):
        b = self.reg_biome[self.reg].astype(np.int16)
        b = np.where(self.peak, BIOMES.index("peak"), b)
        b = np.where(self.lava, BIOMES.index("lava"), b)
        self.biome = b
        self.solid = self.peak | self.lava

    REGION_STEP = 32          # tiles por célula do mapa de regiões do manifesto

    def _region_names(self):
        """(regiões do manifesto, mapa pequeno de regiões: uma letra por célula). O nome no
        mapa fica no ponto mais fundo da região"""
        k = self.REGION_STEP
        small = self.reg[k // 2::k, k // 2::k]
        land = self.landmask[k // 2::k, k // 2::k]
        out = []
        for i, r in enumerate(self.cfg["regions"]):
            d = nd.distance_transform_edt(np.pad((small == i) & land, 1))[1:-1, 1:-1]
            y, x = np.unravel_index(int(d.argmax()), d.shape)
            out.append({"id": r["id"], "name": r["name"], "biome": r["biome"],
                        "at": [(int(x) * k + k // 2) * TILE, (int(y) * k + k // 2) * TILE]})
        return out, {"step": k * TILE, "rows": ["".join(chr(97 + v) for v in row) for row in small]}

    def _moved(self):
        """versão antiga do mapa -> {"size": px, "places": {lugar: [x, y de antes, x, y de agora]}} (WorldMove.gd)"""
        now = {s["id"]: [s["x"] * TILE + TILE // 2, s["y"] * TILE + TILE // 2] for s in self.sites}
        now["mina"] = [self.mine["origin"][0] + mina_site.HOLE[0], self.mine["origin"][1] + mina_site.HOLE[1]]
        return {v: {"size": [n * TILE for n in o["size"]], "places": {k: at + now[k] for k, at in o["places"].items()}}
                for v, o in self.cfg["old_maps"].items()}

    # ─── colisão ─────────────────────────────────────────────────────────────
    # self.solid (tiles) só serve para arrumar as peças sem encavalar. O que barra o passo
    # no jogo sai daqui, em px: a pegada de cada peça onde ela foi posta, o relevo, a mina,
    # a muralha e as ruínas.
    def _corpos(self):
        """({chunk: [(x, y, w, h) em px do chunk]}, {"folha:peça": até 3 lugares, para os testes})"""
        pegadas, lado, onde, out = pegada.grava(), CS * TILE, {}, {}
        todos = list(self.corpos)
        for (cx, cy), lista in self.objs.items():
            for o in lista:
                if o["kind"] != "object":
                    x, y = cx * lado + o["x"], cy * lado + o["y"]
                    nome = "%s:%s" % ("tree" if o["kind"] == "tree" else o["s"], o["v"])
                    onde.setdefault(nome, []).append([x, y])
                    if o["kind"] != "tree" and not o.get("up"):      # árvore: o corpo é dela, some no corte
                        todos += [(x + r[0], y + r[1], r[2], r[3]) for r in pegadas.get(nome, {"r": []})["r"]]
        relevo = self.solid & (self.peak | self.lava)
        for cy, cx in np.unique(np.argwhere(relevo) // CS, axis=0):
            todos += [((cx * CS + x) * TILE, (cy * CS + y) * TILE, w * TILE, h * TILE)
                      for x, y, w, h in greedy_rects(relevo[cy * CS:(cy + 1) * CS, cx * CS:(cx + 1) * CS])]
        for x, y, w, h in todos:                                    # o que cruza a borda do chunk é cortado nela
            x, y, w, h = int(x), int(y), int(w), int(h)
            for cy in range(y // lado, (y + h - 1) // lado + 1):
                for cx in range(x // lado, (x + w - 1) // lado + 1):
                    x0, y0 = max(x, cx * lado), max(y, cy * lado)
                    out.setdefault((cx, cy), []).append((x0 - cx * lado, y0 - cy * lado, min(x + w, (cx + 1) * lado) - x0, min(y + h, (cy + 1) * lado) - y0))
        amostra = {k: [v[len(v) * i // 3] for i in range(3)] if len(v) > 3 else v for k, v in sorted(onde.items())}
        log("colisão: %d retângulos" % sum(map(len, out.values())))
        return out, amostra

    def _sem_passo(self, corpos):
        """tiles em que um corpo parado no meio esbarra (caminhos dos NPCs, NavService)"""
        t = np.zeros((self.H, self.W), bool)
        for (cx, cy), lista in corpos.items():
            for x, y, w, h in lista:
                x, y = x + cx * CS * TILE, y + cy * CS * TILE
                t[slice(*_miolo(y, h, 2, 11)), slice(*_miolo(x, w, 2, 14))] = True
        return t

    # ─── saída ───────────────────────────────────────────────────────────────
    def write(self, totals):
        os.makedirs(OUT, exist_ok=True)
        H, W = self.H, self.W
        land_d = nd.distance_transform_edt(~self.wet)
        water_d = nd.distance_transform_edt(self.wet)
        sdf = np.minimum(np.where(self.wet, -(water_d - 0.5), land_d - 0.5), self.corrego)
        wb = np.clip((sdf - WATER_MIN) * 255.0 / (WATER_MAX - WATER_MIN), 0, 255).astype(np.uint8)
        snow = nd.uniform_filter((self.biome == BIOMES.index("snow")).astype(np.float32), 7)
        # calçamento só dentro de vila e cidade (mapa próprio de cada uma, ruas.grava); fora, terra batida
        town = np.zeros((H, W), bool)
        for s in self.sites:
            town |= self._town_mask(s)
        road = np.clip(self.road * 1.2, 0, 1)
        self.pave = nd.gaussian_filter(np.where(town, road, 0), 0.7)
        trail = np.where(town, 0, road)
        for s in self.sites:                               # a terra segue pela estrada que chega até o piso tomar conta
            for pts, forca, r in s.get("trilha", []):
                for p, f in zip(pts, forca):
                    stamp(trail, [p], r, float(f))
        trail = nd.gaussian_filter(trail, 0.9)
        hgt = nd.gaussian_filter(np.clip(self.elev, 0, 1), 1.2)
        packed = grids.save(OUT, water=wb, biome=self.biome + 1, trail=trail * 255,
                            snow=grids.halve(snow) * 255, height=grids.halve(hgt) * 255)

        corpos, amostra = self._corpos()
        info = (self.biome + 1).astype(np.uint8)
        info |= np.where(self.wet, INFO_WATER, 0).astype(np.uint8)
        info |= np.where(self._sem_passo(corpos) & ~self.wet, INFO_SOLID, 0).astype(np.uint8)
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
                    rects = corpos.get((cx, cy), [])
                    objs = self.objs.get((cx, cy), [])
                    out = bytearray(struct.pack("<BB", 1, 1))
                    out += struct.pack("<BI", 0, len(ground)) + ground
                    out += blk.tobytes()
                    out += struct.pack("<H", len(rects))
                    for r in rects:
                        out += struct.pack("<HHHH", *r)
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
        mapas = ruas.grava(self, OUT)
        for s in self.sites:
            villages[s["id"]] = {"kind": s["kind"], "name": s["name"], "region": s["region"],
                                 "center": [s["x"] * TILE + TILE // 2, s["y"] * TILE + TILE // 2],
                                 "radius": [s["rx"] * TILE, s["ry"] * TILE], "ruas": mapas[s["id"]],
                                 "buildings": getattr(self, "buildings", {}).get(s["id"], []),
                                 "farm": getattr(self, "farms", {}).get(s["id"])}
        ramps = []
        for b in BIOMES:
            r = RAMPS.get(b)
            ramps.append([list(c) for c in r] if r else None)
        regions, region_map = self._region_names()
        manifest = {
            "version": 1, "source": "tools/world/gen_continent.py", "tile_size": TILE, "tex_scale": 2,
            "chunk_size": CS, "width": W, "height": H, "chunks_x": cx_n, "chunks_y": cy_n, "repeat": 1,
            "ground_layer": GROUND_LAYER,
            "layers": [{"name": GROUND_LAYER, "offset": [0, 0], "visible": True, "collision": True,
                        "opacity": 1, "properties": {"animate": True}}],
            "biomes": BIOMES, "biome_ramps": ramps,
            "water": {"width": W, "height": H, "min": WATER_MIN, "max": WATER_MAX, "info_bit": INFO_WATER, "grids": packed},
            "tilesets": [{"id": 0, "name": "grass", "texture": "res://images/hd/grass.png", "scale": 2,
                          "tile_size": [32, 32], "margin": 0, "spacing": 0, "columns": 52,
                          "tiles": [{"a": [0, 0], "alt": [0], "ys": -100000, "p": {"type": "grass"}}],
                          "fold": None}],
            "spawn": villages[start["id"]]["center"],
            "villages": villages,
            "regions": regions, "region_map": region_map,
            "map_version": self.cfg["map_version"], "moved": self._moved(),
            "roads": self.road_lines,
            # tipos de data/world/guia.json (a clareira é só cenário)
            "points": [{"id": "mina_velha", "kind": "mina", "x": int(self.mine["hole"][0]), "y": int(self.mine["hole"][1])}]
            + [dict(p, x=p["x"] * TILE + TILE // 2, y=p["y"] * TILE + TILE // 2, r=p["r"] * TILE) for p in self.pois if p["kind"] != "clareira"],
            "totals": totals,
            "landmarks": self.landmarks(sdf),
            "amostra": amostra, "passagens": self.passagens, "portas_pintadas": self.portas_pintadas,
        }
        with open(os.path.join(OUT, "world.json"), "w") as f:
            json.dump(manifest, f, ensure_ascii=False, separators=(",", ":"))
        lugares.grava(OUT)
        mina_site.place(manifest, sdf, self.mine["origin"])
        if "mina_lago" in self.cfg.get("minas_depois", []):
            mina_lago.mancha(sdf)
        log("chunks: %d (únicos %d)  chunks.bin %.1f MB" % (nonempty, len(offsets),
            os.path.getsize(os.path.join(OUT, "chunks.bin")) / 1e6))

    def preview(self):
        pal = np.zeros((len(BIOMES), 3), np.uint8)
        for i, b in enumerate(BIOMES):
            r = RAMPS.get(b)
            pal[i] = r[1] if r else ((118, 143, 93) if b == "grass" else (216, 223, 232))
        img = pal[self.biome].astype(np.float32)
        gy, gx = np.gradient(nd.gaussian_filter(np.clip(self.elev, 0, 1), 2))
        shade = np.clip(1.0 - (gx + gy) * 18 * self.u, 0.7, 1.3)
        img *= shade[..., None]
        deep = nd.distance_transform_edt(self.wet)
        wc = np.where((deep > 10)[..., None], [46, 87, 105], [110, 163, 153]).astype(np.float32)
        img = np.where(self.wet[..., None], wc, img)
        img = np.where((self.road > 0.4)[..., None], [200, 185, 140], img)
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))      # nomes e marcas: WorldMap.gd
        im.resize((self.W // 2, self.H // 2), Image.LANCZOS).save(os.path.join(OUT, "preview.png"))


def _corrego(W, H, linha):
    """distância com sinal (tiles; < 0 = água) da água que corre pela linha (px), mais larga na foz"""
    d = np.full((H, W), np.inf)
    pts = np.array(linha, float)
    x0, y0 = [max(0, int(v) // TILE - 6) for v in pts.min(0)]
    x1, y1 = [int(v) // TILE + 7 for v in pts.max(0)]
    yy, xx = np.mgrid[y0:y1, x0:x1]
    p = mina_lago.curva_corrego(linha)
    dist, i = cKDTree(p).query(np.c_[xx.ravel() * TILE + TILE // 2, yy.ravel() * TILE + TILE // 2])
    larg = np.interp(np.arange(len(p)), [0, len(p) * .5, len(p)], [11, 18, 44])[i]
    d[y0:y1, x0:x1] = ((dist - larg) / TILE).reshape(xx.shape)
    return d


def _miolo(a, n, m0, m1):
    """tiles cujo miolo [m0, m1) é tocado por [a, a + n)"""
    return (a - m1) // TILE + 1, (a + n - m0 - 1) // TILE + 1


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
    cfg = json.load(open(CFG))
    c = Continent(cfg)
    c.land()
    c.places()
    c.regions()
    c.elevation()
    c.rivers()
    c.lakes()
    c.water()
    c.settlements()
    c.roads()
    c.biomes()
    c.points_of_interest()
    totals = c.objects()
    totals["houses"] = c.towns()
    c.mine_site()
    c.minas_depois()
    check_places.check(c, BIOMES)
    c.write(totals)
    c.preview()
    log("pronto:", OUT)


if __name__ == "__main__":
    main()
