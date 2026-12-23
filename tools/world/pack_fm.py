#!/usr/bin/env python3
"""Arbustos e pedras do Forgotten Memories (assets_src/forgotten_memories/Props.png).

Escreve images/pack/fm.png + fm.json no formato de props do PackSprite
({"id", "rect", "base", "foot"}). gen_continent.py espalha os arbustos pelas
regiões com árvores (cor pela paleta da região) e as pedras nas áreas secas.
Mesmo estilo do pack: sem contorno, sombreado suave.
"""
import json
import os

from PIL import Image

import flora

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "assets_src", "forgotten_memories", "Props.png")
OUT_PNG = os.path.join(ROOT, "images", "pack", "fm.png")
OUT_JSON = os.path.join(ROOT, "images", "pack", "fm.json")

BUSH_X = [(576, 608), (609, 639), (647, 701), (704, 736)]     # 4 formatos
BUSH_ROWS = [("green", 51, 96), ("olive", 115, 160), ("yellow", 179, 224), ("red", 243, 288), ("teal", 307, 352)]
ROCKS = {"rock_moss": (18, 226, 59, 256), "rock_small": (66, 235, 96, 256),
         "pebbles_a": (1, 263, 32, 284), "pebbles_b": (73, 269, 88, 283)}
# pé de colisão (largura, profundidade); 0 = decoração atravessável
FOOT = {"bush2": (36, 10), "rock_moss": (32, 10), "rock_small": (22, 8)}


def tight(im, box):
    c = im.crop(box)
    bb = c.getbbox()
    return c.crop(bb) if bb else c


def main():
    im = Image.open(SRC).convert("RGBA")
    crops = []
    for color, y0, y1 in BUSH_ROWS:
        for i, (x0, x1) in enumerate(BUSH_X):
            crops.append((f"bush_{color}{i}", tight(im, (x0, y0, x1 + 1, y1 + 1)), FOOT.get(f"bush{i}", (0, 0))))
    for rid, box in ROCKS.items():
        crops.append((rid, tight(im, (box[0], box[1], box[2] + 1, box[3] + 1)), FOOT.get(rid, (0, 0))))
    crops = [(vid, c, foot, [c.width // 2, c.height - 2]) for vid, c, foot in crops]
    crops += [(vid, c, foot, base) for vid, c, base, foot in flora.plantas() + flora.pedras()]      # de cada bioma
    pad, W = 2, 512
    x = y = shelf = 0
    pos = []
    for _, c, *_ in crops:
        if x + c.width > W:
            x, y, shelf = 0, y + shelf + pad, 0
        pos.append((x, y))
        x += c.width + pad
        shelf = max(shelf, c.height)
    sheet = Image.new("RGBA", (W, y + shelf), (0, 0, 0, 0))
    variants = []
    for (vid, c, foot, base), (px, py) in zip(crops, pos):
        sheet.alpha_composite(c, (px, py))
        variants.append({"id": vid, "rect": [px, py, c.width, c.height], "base": base,
                         "foot": list(foot),
                         **({} if foot[0] or vid.startswith("bush") else {"chao": True})})       # seixo: desenhado embaixo de quem pisa
    sheet.save(OUT_PNG, optimize=True)
    with open(OUT_JSON, "w") as f:
        json.dump({"res": 1, "sheet": "fm.png", "variants": variants}, f, indent=1)
    print(f"{len(variants)} variantes -> images/pack/fm.png {sheet.size}")


if __name__ == "__main__":
    main()
