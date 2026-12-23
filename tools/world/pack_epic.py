#!/usr/bin/env python3
"""Pedras, ruínas e fonte do EPIC RPG World Pack (assets_src/epic_rpg, demo
gratuita "Ancient Ruins") -> images/pack/epic.png/json (mesmo formato de
props.json: rect, base no pé, foot = área sólida w x h acima da base).
Lajotas do chão: assets_src/epic_rpg/Tilesets/Tileset-Terrain2.png ->
images/pack/epic_terrain.png (autotile de 16 peças, tile 16 px).

Uso: .venv/bin/python tools/world/pack_epic.py
"""
import json
import os
import shutil

from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
SRC = os.path.join(ROOT, "assets_src", "epic_rpg")
PACK = os.path.join(ROOT, "images", "pack")

# id: (x, y, w, h) no Atlas-Props.png, foot (w, h) sólido; pedrinhas e lajes soltas
# não têm colisão (foot 0)
ITEMS = {
    "pebble_a": ((41, 198, 19, 12), (0, 0)), "pebble_b": ((71, 199, 16, 10), (0, 0)),
    "pebble_c": ((105, 199, 11, 8), (0, 0)), "pebble_d": ((70, 231, 20, 14), (0, 0)),
    "pebble_e": ((41, 233, 14, 10), (0, 0)), "pebble_f": ((103, 233, 15, 10), (0, 0)),
    "pebble_g": ((41, 262, 19, 12), (0, 0)), "pebble_h": ((71, 263, 16, 10), (0, 0)),
    "pebble_i": ((105, 263, 11, 8), (0, 0)),
    "slab_a": ((140, 199, 43, 23), (0, 0)), "slab_b": ((134, 226, 49, 29), (0, 0)),
    "slab_c": ((137, 263, 40, 22), (0, 0)),
    "column": ((204, 208, 38, 73), (34, 14)),
    "wall_block": ((258, 234, 92, 50), (88, 22)),
    "fountain": ((82, 293, 125, 121), (100, 64)),
    "shrine_a": ((262, 113, 55, 78), (50, 22)),
    "shrine_b": ((326, 128, 53, 62), (48, 22)),
    "plaque": ((388, 147, 55, 44), (50, 20)),
    "ruin_tower": ((358, 193, 146, 191), (110, 60)),
    # arbustos, galhos e palmeirinhas (as árvores grandes vão para trees.json, pack_trees.py)
    "bush_gold": ((256, 0, 32, 64), (10, 6)), "sapling": ((288, 13, 32, 47), (8, 6)),
    "branches": ((320, 12, 27, 51), (0, 0)), "bush_round": ((265, 65, 50, 30), (30, 10)),
    "fern_a": ((324, 70, 18, 22), (0, 0)), "fern_b": ((356, 67, 27, 29), (0, 0)),
}


def main():
    atlas = Image.open(os.path.join(SRC, "Props", "Atlas-Props.png")).convert("RGBA")
    crops = {k: atlas.crop((x, y, x + w, y + h)) for k, ((x, y, w, h), _) in ITEMS.items()}
    SW, pad = 512, 2
    x = y = rowh = 0
    pos = {}
    for k, im in sorted(crops.items(), key=lambda kv: -kv[1].size[1]):
        w, h = im.size
        if x + w > SW:
            x, y, rowh = 0, y + rowh + pad, 0
        pos[k] = (x, y)
        x += w + pad
        rowh = max(rowh, h)
    out = Image.new("RGBA", (SW, y + rowh))
    meta = {"res": 1, "sheet": "epic.png", "source": "EPIC RPG World Pack (demo gratuita)", "variants": []}
    for k, im in crops.items():
        px, py = pos[k]
        out.alpha_composite(im, (px, py))
        bb = im.getbbox()
        w, h = im.size
        meta["variants"].append({"id": k, "rect": [px, py, w, h],
                                 "base": [w // 2, bb[3] - 1], "foot": list(ITEMS[k][1])})
    out.save(os.path.join(PACK, "epic.png"))
    json.dump(meta, open(os.path.join(PACK, "epic.json"), "w"), indent=1)
    shutil.copy(os.path.join(SRC, "Tilesets", "Tileset-Terrain2.png"), os.path.join(PACK, "epic_terrain.png"))
    # franja de grama das bordas do ladrilho (shader do chão): a do pé da muralha
    # (city_walls.franja(), 8 linhas) achatada para 3 px
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import city_walls
    fr = city_walls.franja()[[2, 5, 7]]
    Image.fromarray(fr).save(os.path.join(PACK, "road_fringe.png"))
    print("epic: %d peças" % len(crops))


if __name__ == "__main__":
    main()
