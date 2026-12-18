#!/usr/bin/env python3
"""
Monta a vila central (o novo spawn) no map1.tmj usando peças que já existem
no próprio mapa como "carimbos" (casas, estátua, bancos, postes, árvores).

Uso:  python3 tools/world/stamp_village.py            # grava no map1.tmj
      python3 tools/world/stamp_village.py --out X.tmj
Depois: python3 tools/world/build_world.py  (regera os chunks do jogo)

Antes de gravar no mapa, guarda uma cópia do original em
../outilandiu_map_backup/map1.tmj (só na primeira vez). É idempotente: a
área da vila é limpa antes de carimbar.
"""
import argparse
import json
import math
import os
import random
import shutil

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MAP = os.path.join(ROOT, "images/TilesetGrass/map1.tmj")
BACKUP = os.path.join(ROOT, "..", "outilandiu_map_backup", "map1.tmj")

# bordas do calçamento: tiles gerados com o recorte irregular das pedras; o que sai
# vira a cor-chave da grama (o shader do chão põe a grama contínua ali)
EDGE_PNG = os.path.join(ROOT, "images/TilesetGrass/village_ground.png")
MAGECITY_PNG = os.path.join(ROOT, "images/TilesetGrass/magecity.png")
GRASS_KEY = (128, 157, 73)           # = tools/tiles/chibify.py / shaders/ground_tint.gdshaderinc

AREA = (238, 222, 297, 273)          # x0, y0, x1, y1 (tiles, exclusivo) — gramado livre
SPAWN_TILE = (266, 251)              # em frente à estátua (GameData.START_POSITION)

# Carimbos: retângulos (x0, y0, x1, y1) na vila antiga; só camadas acima do chão
STAMPS = {
    "casa_roxa":   (1, 0, 15, 15),    # casa grande roxa + barris e toras
    "loja":        (30, 0, 39, 9),    # loja de telhado verde
    "casa_ardosia": (25, 15, 38, 31), # casa grande de ardósia + poste
    "cabana":      (17, 30, 25, 39),  # cabana azul + balde e placa
    "estatua":     (19, 1, 21, 7),
    "banco":       (21, 13, 25, 16),
    "poste":       (25, 27, 27, 30),
    "arvore":      (50, 24, 54, 30),
    "arbusto":     (45, 32, 49, 37),
}


# Filtros por carimbo: só/sem certos tilesets (tira pedaços de árvores e
# cercas vizinhas que caíram dentro do retângulo)
STAMP_ONLY = {"arvore": ("tiletree",), "arbusto": ("tiletree", "grass")}
STAMP_SKIP = {"casa_roxa": ("tiletree", "tree_lay"), "casa_ardosia": ("tiletree", "tree_lay"),
              "loja": ("tiletree", "tree_lay"), "cabana": ("tiletree", "tree_lay")}


class Map:
    def __init__(self, path):
        self.d = json.load(open(path))
        self.W, self.H = self.d["width"], self.d["height"]
        self.ts = sorted(self.d["tilesets"], key=lambda t: t["firstgid"])
        self.layers = {l["name"]: l for l in self.d["layers"] if l.get("type") == "tilelayer"}
        self.objects = {l["name"]: l for l in self.d["layers"] if l.get("type") == "objectgroup"}
        self.ground = self.layers["Kachelebene 1"]
        self.upper = [n for n in self.layers if n not in ("Kachelebene 1", "Npc Things")]

    def gid(self, tileset, ax, ay):
        t = next(t for t in self.ts if t["name"] == tileset)
        return t["firstgid"] + ay * t["columns"] + ax

    def get(self, layer, x, y):
        return self.layers[layer]["data"][y * self.W + x]

    def put(self, layer, x, y, g):
        if 0 <= x < self.W and 0 <= y < self.H:
            self.layers[layer]["data"][y * self.W + x] = g

    def tileset_of(self, g):
        g &= 0x0FFFFFFF
        return next(t for t in reversed(self.ts) if t["firstgid"] <= g)["name"]

    def stamp(self, name, dx, dy):
        x0, y0, x1, y1 = STAMPS[name]
        only = STAMP_ONLY.get(name)
        skip = STAMP_SKIP.get(name, ())
        for ln in self.upper:
            for y in range(y0, y1):
                for x in range(x0, x1):
                    g = self.get(ln, x, y)
                    if g:
                        tsn = self.tileset_of(g)
                        if (only and tsn not in only) or tsn in skip:
                            continue          # restos de vizinhos (árvores, cercas) ficam de fora
                        self.put(ln, dx + x - x0, dy + y - y0, g)
        return (dx, dy, dx + x1 - x0, dy + y1 - y0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", default=MAP)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    out = args.out or args.map
    if out == MAP and not os.path.exists(BACKUP):
        os.makedirs(os.path.dirname(BACKUP), exist_ok=True)
        shutil.copy2(MAP, BACKUP)
        print("cópia do mapa original:", os.path.normpath(BACKUP))
    src = BACKUP if os.path.exists(BACKUP) else args.map   # carimba sempre a partir do original
    m = Map(src)
    rnd = random.Random(7)
    ax0, ay0, ax1, ay1 = AREA

    # ── chão: grama com variações e flores; limpa o que houver por cima ──
    G = lambda ax, ay: m.gid("grass", ax, ay)
    grass = [G(0, 0)] * 6 + [G(8, 18), G(9, 18)] * 2 + [G(1, 0), G(2, 0), G(3, 0)]
    flowers = [G(4, 0)]
    for y in range(ay0, ay1):
        for x in range(ax0, ax1):
            m.put("Kachelebene 1", x, y, rnd.choice(grass if rnd.random() > 0.05 else flowers))
            for ln in m.upper:
                m.put(ln, x, y, 0)

    cob = [[m.gid("magecity", 2 + i, j) for i in range(2)] for j in range(4)]
    cob_cells = {}                       # (x, y) -> (col, row) do tile de pedra no magecity

    def cobble(x0, y0, x1, y1):
        for y in range(y0, y1):
            r = (y % 2) if rnd.random() > 0.15 else 2 + (y % 2)
            row = cob[r]
            for x in range(x0, x1):
                m.put("Kachelebene 1", x, y, row[x % 2])
                cob_cells[(x, y)] = (2 + x % 2, r)

    def dirt(x, y0, y1):                 # trilha de terra vertical (1 tile)
        while y1 > y0 and (x, y1 - 1) in cob_cells:
            y1 -= 1                      # porta que já dá no calçamento: sem trilha por cima
        for y in range(y0, y1):
            m.put("Kachelebene 1", x, y, G(4, 1) if y == y0 else (G(4, 3) if y == y1 - 1 else G(4, 2)))

    # ── ruas: avenida leste-oeste, rua norte-sul, praça e travessa do sul ──
    cobble(ax0, 246, ax1, 248)
    cobble(265, ay0, 267, ay1)
    cobble(258, 240, 274, 254)           # praça
    cobble(244, 268, 292, 270)           # travessa do sul

    # ── praça: estátua no centro, bancos, postes nos cantos ──
    m.stamp("estatua", 265, 242)
    m.stamp("banco", 259, 250)
    m.stamp("banco", 269, 250)
    for (x, y) in [(258, 238), (273, 238), (258, 252), (273, 252)]:
        m.stamp("poste", x, y)

    # ── casas (porta embaixo): norte dão para a avenida; sul, para a travessa ──
    houses = [("casa_roxa", 241, 228), ("loja", 255, 235), ("casa_ardosia", 270, 228), ("cabana", 286, 235),
              ("casa_roxa", 243, 252), ("cabana", 257, 258), ("casa_ardosia", 269, 251)]
    for name, x, y in houses:
        r = m.stamp(name, x, y)
        door_x = (r[0] + r[2]) // 2
        if y < 246:
            dirt(door_x, r[3], 246)      # trilha da porta até a avenida
        else:
            dirt(door_x, r[3], 268)      # até a travessa

    # ── árvores: as do contorno são cortáveis (toco na Tree Layer), mais
    #    algumas decorativas e arbustos ──
    stump = m.gid("tree_lay", 4, 0)
    ring = [(x, 223) for x in range(241, 296, 6)] + [(239, y) for y in range(229, 266, 6)] + \
           [(295, y) for y in range(229, 252, 6)]
    for (x, y) in ring:
        m.put("Tree Layer", x, y, stump)
    for (x, y) in [(282, 254), (286, 262), (256, 228), (283, 228)]:
        m.stamp("arbusto", x, y)
    # mais árvores cortáveis dentro da vila (cantos livres)
    for (x, y) in [(262, 230), (276, 227), (251, 271), (290, 258), (292, 266), (283, 271)]:
        m.put("Tree Layer", x, y, stump)

    # ── canteiros (objetos "farm" da camada Trabalho), a leste da praça ──
    trab = m.objects["Trabalho"]
    trab["objects"] = [o for o in trab["objects"]
                       if not (o["name"] == "farm" and ax0 * 16 <= o["x"] < ax1 * 16 and ay0 * 16 <= o["y"] < ay1 * 16)]
    next_id = max(o["id"] for l in m.objects.values() for o in l["objects"]) + 1
    for j in range(2):
        for i in range(3):
            trab["objects"].append({
                "id": next_id, "name": "farm", "type": "work", "visible": True, "rotation": 0,
                "width": 8, "height": 8,
                "x": (284 + i * 1.25) * 16.0, "y": (249.5 + j * 1.25) * 16.0,
                "properties": [{"name": "index", "type": "string", "value": str(i + 1)}],
            })
            next_id += 1
    m.d["nextobjectid"] = max(m.d.get("nextobjectid", 0), next_id)

    ragged_edges(m, cob_cells)

    with open(out, "w") as f:
        json.dump(m.d, f, separators=(",", ":"))
    print(f"vila central em {AREA}, spawn no tile {SPAWN_TILE} -> {out}")


# ── bordas irregulares do calçamento ─────────────────────────────────────────

SIDES = {"N": (0, -1), "S": (0, 1), "W": (-1, 0), "E": (1, 0)}
CORNERS = {"NW": (-1, -1), "NE": (1, -1), "SW": (-1, 1), "SE": (1, 1)}


def _wave(u, phase):
    """Profundidade do recorte ao longo da borda (periódica em 16 px: emenda com o
    tile vizinho na mesma borda)."""
    w = 2 * math.pi * u / 16
    return 3.4 + 1.4 * math.sin(w + phase) + 0.9 * math.sin(2 * w + phase * 1.7) \
        + 0.5 * math.sin(3 * w + phase * 2.3)


def edge_tile(stone, sides, corners):
    """Tile de pedra com recorte irregular nos lados `sides` e cantos internos
    `corners`; o recortado vira GRASS_KEY e a pedra da beira escurece um pouco."""
    T = 16
    out = stone.copy()
    px = out.load()
    cut = [[False] * T for _ in range(T)]
    phase = {"N": 0.0, "S": 2.1, "W": 4.2, "E": 1.3}
    for y in range(T):
        for x in range(T):
            d = []
            if "N" in sides: d.append(y - _wave(x, phase["N"]))
            if "S" in sides: d.append((T - 1 - y) - _wave(x, phase["S"]))
            if "W" in sides: d.append(x - _wave(y, phase["W"]))
            if "E" in sides: d.append((T - 1 - x) - _wave(y, phase["E"]))
            c = any(v < 0 for v in d)
            # canto externo arredondado (dois lados abertos que se encontram)
            for a, b, cx, cy in (("N", "W", 0, 0), ("N", "E", T - 1, 0), ("S", "W", 0, T - 1), ("S", "E", T - 1, T - 1)):
                if a in sides and b in sides:
                    r = 7.0
                    ox, oy = abs(x - cx), abs(y - cy)
                    if ox < r and oy < r and (r - ox) ** 2 + (r - oy) ** 2 > r * r:
                        c = True
            # canto interno: só a diagonal é grama
            for k in corners:
                cx = 0 if "W" in k else T - 1
                cy = 0 if "N" in k else T - 1
                if math.hypot(x - cx, y - cy) < 3.6 + 0.8 * math.sin(x + y):
                    c = True
            cut[y][x] = c
    for y in range(T):
        for x in range(T):
            if cut[y][x]:
                px[x, y] = GRASS_KEY + (255,)
            elif any(0 <= x + dx < T and 0 <= y + dy < T and cut[y + dy][x + dx]
                     for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                r, g, b, a = px[x, y]
                px[x, y] = (int(r * 0.78), int(g * 0.76), int(b * 0.7), 255)
    return out


def ragged_edges(m, cells):
    """Troca as células da beira do calçamento por tiles recortados (atlas próprio,
    gerado aqui: images/TilesetGrass/village_ground.png, tileset "village_ground")."""
    src = Image.open(MAGECITY_PNG).convert("RGBA")
    tiles, index, place = [], {}, []
    for (x, y), (ax, ay) in cells.items():
        sides = tuple(k for k, (dx, dy) in SIDES.items() if (x + dx, y + dy) not in cells)
        corners = tuple(k for k, (dx, dy) in CORNERS.items()
                        if (x + dx, y + dy) not in cells and (x + dx, y) in cells and (x, y + dy) in cells)
        if not sides and not corners:
            continue
        key = (ax, ay, sides, corners)
        if key not in index:
            stone = src.crop((ax * 16, ay * 16, ax * 16 + 16, ay * 16 + 16))
            index[key] = len(tiles)
            tiles.append(edge_tile(stone, sides, corners))
        place.append((x, y, index[key]))
    cols = 16
    rows = (len(tiles) + cols - 1) // cols
    atlas = Image.new("RGBA", (cols * 16, rows * 16), (0, 0, 0, 0))
    for i, t in enumerate(tiles):
        atlas.paste(t, ((i % cols) * 16, (i // cols) * 16))
    atlas.save(EDGE_PNG, optimize=True)
    m.d["tilesets"] = [t for t in m.d["tilesets"] if t["name"] != "village_ground"]
    first = max(t["firstgid"] + t["tilecount"] for t in m.d["tilesets"])
    m.d["tilesets"].append({
        "columns": cols, "firstgid": first, "image": os.path.basename(EDGE_PNG),
        "imageheight": rows * 16, "imagewidth": cols * 16, "margin": 0,
        "name": "village_ground", "spacing": 0, "tilecount": cols * rows,
        "tileheight": 16, "tilewidth": 16,
    })
    m.ts = sorted(m.d["tilesets"], key=lambda t: t["firstgid"])
    for x, y, i in place:
        m.put("Kachelebene 1", x, y, first + i)
    print(f"bordas do calçamento: {len(place)} células, {len(tiles)} tiles -> {EDGE_PNG}")


if __name__ == "__main__":
    main()
