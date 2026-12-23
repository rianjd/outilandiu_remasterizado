#!/usr/bin/env python3
"""
Confere as construções de todas as vilas do mundo gerado (world_data/continent),
lendo os mesmos arquivos que o jogo lê. Uma linha por vila:
  casas     construções; vagas (casas de morar) / moradores de data/npcs
  em cima   sprites inteiros sobre rua, água, pico/lava, outra casa ou roça
  sem saída portas que não se alcançam a pé a partir da praça
  pontos    praça, passeio, feira, portões e postos (lugares.py) em chão livre e alcançável / total
  estrada   estradas do mundo que chegam à praça a pé / total
Sai com código 1 se algo falhar.

Uso: .venv/bin/python tools/world/check_towns.py
"""
import collections
import glob
import json
import os
import struct
import sys
import zlib

import numpy as np
import scipy.ndimage as nd

import gen_continent as G
import grids
import ruas

T = G.TILE


def chunks(W, H):
    """(bloqueado, água, picos e lava) por tile + objetos em px do mundo, dos chunks"""
    idx = open(os.path.join(G.OUT, "index.bin"), "rb").read()
    raw = open(os.path.join(G.OUT, "chunks.bin"), "rb").read()
    _, nx, ny, cs = struct.unpack_from("<IIII", idx, 4)
    info = np.zeros((ny * cs, nx * cs), np.uint8)
    objs = []
    for k in range(nx * ny):
        at, n = struct.unpack_from("<II", idx, 20 + 8 * k)
        cx, cy = k % nx, k // nx
        d = zlib.decompress(raw[at + 4:at + n])
        p = 2
        for _ in range(d[1]):
            p += 5 + struct.unpack_from("<I", d, p + 1)[0]
        info[cy * cs:(cy + 1) * cs, cx * cs:(cx + 1) * cs] = np.frombuffer(d, np.uint8, cs * cs, p).reshape(cs, cs)
        p += cs * cs
        p += 2 + 4 * struct.unpack_from("<H", d, p)[0]
        n = struct.unpack_from("<I", d, p)[0]
        for o in json.loads(d[p + 4:p + 4 + n]) if n else []:
            objs.append(dict(o, x=cx * cs * T + o["x"], y=cy * cs * T + o["y"]))
    info = info[:H, :W]
    biome = info & 0x1F
    rough = np.isin(biome, [G.BIOMES.index("peak") + 1, G.BIOMES.index("lava") + 1])
    wet = (info & G.INFO_WATER) != 0
    blocked = ((info & G.INFO_SOLID) != 0) | wet
    for o in objs:
        if o["kind"] == "tree":
            blocked[int(o["y"] - 3) // T, int(o["x"]) // T] = True
    return blocked, wet, rough, objs


def main():
    world = json.load(open(os.path.join(G.OUT, "world.json")))
    W, H = world["width"], world["height"]
    blocked, wet, rough, objs = chunks(W, H)
    road = (grids.load(G.OUT, "trail", world) > 127) | ruas.carrega(G.OUT, world)
    area, _ = nd.label(~blocked)
    gente = collections.Counter(n["village"] for f in glob.glob(os.path.join(G.ROOT, "data", "npcs", "*.json")) for n in json.load(open(f, encoding="utf-8")).get("npcs", []))
    styles = {s["id"]: s.get("style", "rural") for s in json.load(open(G.CFG))["settlements"]}
    houses = {(o["x"], o["y"]): o for o in objs if o["kind"] == "house"}
    sheets = {}
    bad = 0
    print("%-10s %5s %9s %8s %9s %8s %7s" % ("vila", "casas", "vagas", "em cima", "sem saída", "pontos", "estrada"))
    for vid, v in world["villages"].items():
        bs = v["buildings"]
        if not bs:
            continue
        cx, cy = v["center"][0] // T, v["center"][1] // T
        near = area[cy - 12:cy + 13, cx - 12:cx + 13]
        main_area = np.bincount(near[near > 0]).argmax()             # chão da praça

        def walk(px, py, r=1):
            tx, ty = int(px // T), int(py // T)
            return (area[ty - r:ty + r + 1, tx - r:tx + r + 1] == main_area).any()

        used, boxes = np.zeros((H, W), bool), []
        over = []
        for b in bs:
            o = houses[tuple(b["base"])]
            sheet = sheets.setdefault(o["s"], {m["id"]: m for m in json.load(open(
                os.path.join(G.ROOT, "images", "pack", o["s"] + ".json")))["variants"]})
            left, w, top = G.sprite_span(sheet[b["v"]])
            x, y = b["base"]
            # 2 px de folga: a sombra/beiral que encosta no tile vizinho não conta
            box = (slice((y - top + 2) // T, (y - 2) // T + 1), slice((x - left + 2) // T, (x - left + w - 3) // T + 1))
            for name, m in (("rua", road), ("água", wet), ("pico", rough)):
                if m[box].any():
                    over.append("%s sobre %s" % (b["id"], name))
            # geminadas encostam parede com parede: só conta o que cobre de verdade
            if any(min(x - left + w, r) - max(x - left, l) > 4 and min(y, b_) - max(y - top, t) > 4 for l, t, r, b_ in boxes):
                over.append("%s sobre casa" % b["id"])
            boxes.append((x - left, y - top, x - left + w, y))
            used[box] = True
        shut = [b["id"] for b in bs if not walk(*b["door"])]
        l = v["lugares"]
        pts = [p for k in ("village", "passeio", "market", "gate") for p in l.get(k, [])] + [p for o in l.get("postos", {}).values() for p in o["pts"]]
        # a peça da praça ocupa o meio: lá o jogo usa o chão livre mais perto (até 8 tiles)
        ok = sum(walk(x, y, 4) and not used[int(y // T), int(x // T)] for x, y in pts)
        cap = sum(b["cap"] for b in bs if b["use"] in ("house", "farmhouse"))
        n = gente[vid]
        ways = [r["pts"][0 if r["a"] == vid else -1] for r in world["roads"] if vid in (r["a"], r["b"])]
        came = sum(walk(x, y, 4) for x, y in ways)
        fail = bool(over or shut or ok < len(pts) or cap < n or came < len(ways))
        bad += fail
        print("%-10s %5d %5d/%-3d %8d %9d %4d/%-3d %4d/%-2d %s  %s" % (vid, len(bs), cap, n, len(over), len(shut), ok, len(pts),
              came, len(ways), "FALHA" if fail else "ok", styles[vid]))
        for m in over + ["%s sem saída" % s for s in shut]:
            print("     ", m)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
