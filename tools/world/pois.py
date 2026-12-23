"""Monta os pontos de interesse do continente (gen_continent.points_of_interest escolhe
o lugar e o tipo; tipos em continent.json "pois"). Cada ponto tem a própria semente."""
import math
import os
import shutil
import zlib

import numpy as np

import pontos
import ruinas


class Spot:
    """um ponto em montagem: tiles a partir do centro, y para baixo"""

    def __init__(self, c, p, wild):
        self.c, self.p, self.x, self.y = c, p, p["x"], p["y"]
        self.seed = zlib.crc32(("%s %d %d" % (p["kind"], p["x"], p["y"])).encode())
        self.rng = np.random.default_rng(self.seed)
        self.bush, self.pebble = wild["bush"], wild["pebble"]
        self.trees = c.cfg["regions"][int(c.reg[p["y"], p["x"]])]["palette"]

    def pick(self, options):
        return options[int(self.rng.integers(len(options)))]

    def put(self, spec, dx, dy):
        """peça com a base no tile; só se o pé inteiro couber em chão livre"""
        sheet, v = spec.split(":")
        meta = self.c.meta(sheet, v)
        cx, cy = int((self.x + dx) * 16) + 8, int(self.y + dy) * 16 + 15
        box = self.c.foot_box(meta, cx, cy)
        if not (self.c.solid[box] | self.c.wet[box]).any():
            self.c._piece(sheet, meta, cx, cy)

    def scatter(self, options, n, r, r0=0.0):
        for _ in range(int(n)):
            a, d = self.rng.uniform(0, 2 * math.pi), r * math.sqrt(self.rng.uniform((r0 / r) ** 2, 1))
            self.put(self.pick(options), d * math.cos(a), d * math.sin(a) * 0.8)

    def tree(self, dx, dy):
        x, y = int(self.x + dx), int(self.y + dy)
        if not self.c.solid[y, x] and not self.c.wet[y, x]:
            self.c._tree(self.pick(sum(self.c.tree_ids[self.pick(self.trees)].values(), [])), x, y)


def ruina(s):
    """um prédio que caiu"""
    v = obra(s, s.p["planta"], ruinas.Ruina)
    if v["tree"]:
        s.tree(*v["tree"])
    s.scatter(s.bush[:2] + s.bush[3:], s.rng.integers(6, 12), 17, 12)


def lugar(s):
    """ponto feito por gente (pontos.py)"""
    obra(s, s.p["kind"], pontos.Ponto)
    if s.p["kind"] != "mirante":
        s.scatter(s.bush[:2] + s.bush[3:], s.rng.integers(5, 10), s.p["r"], s.p["r"] * 0.75)


pedreira = acampamento = fazenda = mirante = lugar


def santuario(s):
    """clareira fechada, aberta ao sul, por onde a trilha chega"""
    obra(s, "santuario", pontos.Ponto)
    postos = []
    for _ in range(70):
        a = s.rng.uniform(0, 2 * math.pi)
        x, y = math.cos(a) * s.rng.uniform(11.5, 17), math.sin(a) * s.rng.uniform(10.5, 15) - 1
        if not (abs(x) < 7.5 and y > -2.5) and all(math.hypot(x - i, (y - j) * 1.5) > 3.3 for i, j in postos):
            postos.append((x, y))
            s.tree(x, y)


def obra(s, planta, classe):
    """folha própria (ruinas.grava) e a colisão de cada bloco"""
    rid = s.p["id"]
    _, v = ruinas.grava(OUT, rid, planta, s.p["biome"], s.seed, classe)
    for dx, dy in v["solid"]:
        s.c.solid[s.y + dy, s.x + dx] = True
    s.c.corpos += [(s.x * 16 + x, s.y * 16 + y, w, h) for x, y, w, h in v["pegada"]]
    s.c.put_px({"kind": "prop", "s": "ruinas/" + rid, "v": rid}, s.x * 16, s.y * 16)
    return v


def clareira(s):
    """meia roda de árvores aberta ao sul, com uma árvore ou um tronco caído no meio"""
    for k in range(int(s.rng.integers(9, 13))):
        a = math.pi * (0.95 + 1.1 * k / 11) + s.rng.uniform(-0.1, 0.1)
        s.tree(s.rng.uniform(10, 13) * math.cos(a), s.rng.uniform(8, 11) * math.sin(a))
    if s.rng.random() < 0.5:
        s.tree(s.rng.uniform(-2, 2), 0)
    else:
        s.put(s.bush[2], s.rng.uniform(-2, 2), 1)
    s.scatter(s.bush[:2] + s.bush[3:], s.rng.integers(16, 27), 9, 2)
    s.scatter(s.pebble, s.rng.integers(3, 7), 8)


OUT = os.path.join(ruinas.V.PACK, "ruinas")


def build(c, wild):
    """wild: bioma -> {bush, rock, pebble} (listas "folha:id")"""
    shutil.rmtree(OUT, ignore_errors=True)
    for p in c.pois:
        globals()[p["kind"]](Spot(c, p, wild[p["biome"]]))
