#!/usr/bin/env python3
"""Gera o atlas de casas reais em pixel art, alinhado à grade de 16 px.

O atlas é intencionalmente separado de house.png: ele pode ser adicionado a mapas
novos sem alterar os gids do mapa principal. A arte usa superfícies lisas, arcos,
cúpulas e ornamentos reais; não usa textura de tijolos.
"""
from __future__ import annotations

import json
import os
from typing import Dict, Iterable, Tuple

from PIL import Image, ImageDraw


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(ROOT, "images")
ATLAS_PATH = os.path.join(OUT_DIR, "royal_houses.png")
PREVIEW_PATH = os.path.join(OUT_DIR, "royal_houses_preview.png")
REGIONS_PATH = os.path.join(OUT_DIR, "royal_houses.json")

RGBA = Tuple[int, int, int, int]
RGB = Tuple[int, int, int]

OUTLINE: RGB = (15, 18, 36)
OUTLINE_SOFT: RGB = (29, 29, 50)
SHADOW: RGB = (35, 31, 48)
GOLD_DARK: RGB = (119, 76, 39)
GOLD: RGB = (213, 166, 74)
GOLD_LIGHT: RGB = (247, 213, 122)
IVORY: RGB = (238, 224, 184)
IVORY_LIGHT: RGB = (255, 244, 210)


def rgb(c: RGB) -> RGBA:
    return c + (255,)


def offset_box(box: Iterable[int], ox: int, oy: int) -> Tuple[int, int, int, int]:
    x0, y0, x1, y1 = box
    return x0 + ox, y0 + oy, x1 + ox, y1 + oy


def line(draw: ImageDraw.ImageDraw, points, fill: RGB, width: int = 2) -> None:
    draw.line(points, fill=rgb(fill), width=width, joint="curve")


def stepped_line(draw: ImageDraw.ImageDraw, points, fill: RGB) -> None:
    """Linha curta com cortes de 2 px, preservando o aspecto de pixel art."""
    line(draw, points, fill, 2)
    for x, y in points[1:-1]:
        draw.rectangle((x, y, x + 1, y + 1), fill=rgb(fill))


def trim_arch(draw: ImageDraw.ImageDraw, box, fill: RGB, inner: RGB, width: int = 4) -> None:
    draw.arc(box, 180, 360, fill=rgb(fill), width=width)
    x0, y0, x1, y1 = box
    line(draw, [(x0, (y0 + y1) // 2), (x0, y1), (x1, y1), (x1, (y0 + y1) // 2)], fill, width)
    inner_box = (x0 + width, y0 + width, x1 - width, y1 - width)
    draw.arc(inner_box, 180, 360, fill=rgb(inner), width=2)


def medallion(draw: ImageDraw.ImageDraw, cx: int, cy: int, radius: int, color: RGB) -> None:
    draw.ellipse((cx - radius - 2, cy - radius - 2, cx + radius + 2, cy + radius + 2), fill=rgb(OUTLINE))
    draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=rgb(color))
    draw.rectangle((cx - 1, cy - radius + 2, cx + 1, cy + radius - 2), fill=rgb(GOLD_LIGHT))
    draw.rectangle((cx - radius + 2, cy - 1, cx + radius - 2, cy + 1), fill=rgb(GOLD_LIGHT))


def crown(draw: ImageDraw.ImageDraw, cx: int, y: int, color: RGB = GOLD) -> None:
    pts = [(cx - 18, y + 16), (cx - 14, y), (cx - 3, y + 10), (cx, y - 4),
           (cx + 4, y + 10), (cx + 15, y), (cx + 19, y + 16)]
    draw.polygon(pts, fill=rgb(OUTLINE))
    inner = [(x, yy + 2) for x, yy in pts[1:-1]]
    draw.polygon(inner, fill=rgb(color))
    draw.rectangle((cx - 14, y + 14, cx + 14, y + 19), fill=rgb(GOLD_DARK))
    draw.rectangle((cx - 10, y + 14, cx + 10, y + 16), fill=rgb(color))


def leaf(draw: ImageDraw.ImageDraw, cx: int, cy: int, color: RGB, flip: bool = False) -> None:
    s = -1 if flip else 1
    pts = [(cx, cy + 12), (cx + s * 5, cy + 2), (cx + s * 15, cy - 4),
           (cx + s * 8, cy + 8)]
    draw.polygon(pts, fill=rgb(OUTLINE))
    pts2 = [(cx, cy + 8), (cx + s * 5, cy + 3), (cx + s * 11, cy), (cx + s * 6, cy + 7)]
    draw.polygon(pts2, fill=rgb(color))
    line(draw, [(cx, cy + 8), (cx + s * 8, cy + 1)], GOLD_LIGHT, 1)


def human_house() -> Image.Image:
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    roof_dark, roof, roof_hi = (40, 37, 70), (75, 71, 126), (116, 108, 177)
    wall_shadow, wall, wall_hi = (152, 126, 98), (220, 198, 151), (255, 231, 180)
    blue = (54, 92, 139)

    d.ellipse((23, 202, 233, 236), fill=rgb(SHADOW))
    # torres laterais arredondadas
    for box in ((22, 90, 83, 213), (173, 90, 234, 213)):
        d.rounded_rectangle(box, radius=25, fill=rgb(OUTLINE))
        d.rounded_rectangle(offset_box(box, 4, 4), radius=21, fill=rgb(wall))
        d.rounded_rectangle(offset_box(box, 8, 8), radius=17, fill=rgb(wall_hi))
    # corpo central e cúpula lisa
    d.rounded_rectangle((62, 82, 194, 220), radius=31, fill=rgb(OUTLINE))
    d.rounded_rectangle((68, 88, 188, 216), radius=26, fill=rgb(wall))
    d.rounded_rectangle((74, 94, 182, 211), radius=21, fill=rgb(wall_hi))
    d.ellipse((28, 28, 228, 151), fill=rgb(OUTLINE))
    d.ellipse((35, 35, 221, 145), fill=rgb(roof))
    d.arc((42, 41, 214, 132), 180, 360, fill=rgb(roof_hi), width=4)
    # faixas grandes, sem tijolos
    line(d, [(43, 128), (213, 128)], roof_dark, 5)
    line(d, [(45, 134), (211, 134)], roof_hi, 2)
    line(d, [(39, 147), (217, 147)], GOLD_DARK, 4)
    line(d, [(42, 151), (214, 151)], GOLD_LIGHT, 2)
    # torre real no topo
    d.rounded_rectangle((93, 14, 163, 84), radius=20, fill=rgb(OUTLINE))
    d.rounded_rectangle((99, 20, 157, 80), radius=16, fill=rgb(roof))
    d.ellipse((110, 32, 146, 68), fill=rgb(OUTLINE_SOFT))
    d.ellipse((114, 36, 142, 64), fill=rgb(blue))
    medallion(d, 128, 48, 5, GOLD)
    crown(d, 128, 4, GOLD)
    # janelas de vitral e portal
    for cx in (54, 202):
        d.ellipse((cx - 17, 150, cx + 17, 192), fill=rgb(OUTLINE))
        d.ellipse((cx - 12, 155, cx + 12, 187), fill=rgb(blue))
        line(d, [(cx, 157), (cx, 185)], GOLD_LIGHT, 2)
        line(d, [(cx - 10, 171), (cx + 10, 171)], GOLD_LIGHT, 2)
    trim_arch(d, (100, 151, 156, 225), OUTLINE, (88, 62, 63), 5)
    d.rounded_rectangle((109, 176, 147, 220), radius=12, fill=rgb((129, 79, 69)))
    d.rectangle((113, 180, 143, 219), fill=rgb((149, 93, 78)))
    d.rectangle((119, 190, 123, 194), fill=rgb(GOLD_LIGHT))
    # brasões e colunas
    medallion(d, 128, 116, 11, blue)
    for x in (74, 182):
        line(d, [(x, 101), (x, 205)], wall_shadow, 5)
        line(d, [(x + 4, 106), (x + 4, 201)], wall_hi, 2)
    return im


def dwarf_house() -> Image.Image:
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    roof_dark, roof, roof_hi = (64, 35, 48), (133, 59, 67), (193, 91, 82)
    stone_shadow, stone, stone_hi = (119, 103, 100), (178, 161, 144), (220, 202, 166)
    teal = (52, 117, 111)

    d.ellipse((18, 205, 238, 238), fill=rgb(SHADOW))
    # salão baixo, largo e arredondado
    d.rounded_rectangle((18, 83, 238, 221), radius=35, fill=rgb(OUTLINE))
    d.rounded_rectangle((25, 90, 231, 214), radius=29, fill=rgb(stone))
    d.rounded_rectangle((32, 98, 224, 210), radius=23, fill=rgb(stone_hi))
    # cúpula pesada e lisa
    d.ellipse((19, 28, 237, 154), fill=rgb(OUTLINE))
    d.ellipse((27, 36, 229, 147), fill=rgb(roof))
    d.arc((39, 49, 217, 133), 180, 360, fill=rgb(roof_hi), width=5)
    line(d, [(30, 139), (226, 139)], roof_dark, 6)
    line(d, [(36, 146), (220, 146)], GOLD_DARK, 4)
    line(d, [(42, 150), (214, 150)], GOLD_LIGHT, 2)
    # cúpula central com gema
    d.rounded_rectangle((87, 14, 169, 95), radius=24, fill=rgb(OUTLINE))
    d.rounded_rectangle((94, 21, 162, 88), radius=19, fill=rgb(roof))
    d.ellipse((108, 38, 148, 78), fill=rgb(OUTLINE_SOFT))
    d.ellipse((113, 43, 143, 73), fill=rgb(teal))
    medallion(d, 128, 58, 6, GOLD)
    crown(d, 128, 5, GOLD)
    # pilares largos e portais circulares
    for x in (46, 210):
        d.rounded_rectangle((x - 9, 99, x + 9, 209), radius=7, fill=rgb(OUTLINE))
        d.rounded_rectangle((x - 5, 103, x + 5, 205), radius=4, fill=rgb(stone_shadow))
        line(d, [(x - 2, 108), (x - 2, 199)], stone_hi, 2)
    for cx in (78, 178):
        d.ellipse((cx - 22, 153, cx + 22, 197), fill=rgb(OUTLINE))
        d.ellipse((cx - 16, 159, cx + 16, 191), fill=rgb(teal))
        d.ellipse((cx - 8, 167, cx + 8, 185), fill=rgb((83, 164, 150)))
        line(d, [(cx, 160), (cx, 190)], GOLD_LIGHT, 2)
    trim_arch(d, (103, 144, 153, 225), OUTLINE, (83, 56, 60), 5)
    d.rounded_rectangle((112, 174, 144, 220), radius=10, fill=rgb((91, 57, 52)))
    d.rectangle((116, 179, 140, 219), fill=rgb((116, 68, 57)))
    d.rectangle((123, 194, 127, 198), fill=rgb(GOLD_LIGHT))
    # ornamentos de metal, não alvenaria repetitiva
    line(d, [(32, 122), (224, 122)], GOLD_DARK, 3)
    for x in (64, 192):
        d.ellipse((x - 7, 115, x + 7, 129), fill=rgb(OUTLINE))
        d.ellipse((x - 4, 118, x + 4, 126), fill=rgb(GOLD))
    return im


def elf_house() -> Image.Image:
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    roof_dark, roof, roof_hi = (28, 67, 72), (42, 119, 105), (88, 174, 137)
    wall_shadow, wall, wall_hi = (142, 157, 132), (207, 218, 178), (244, 240, 195)
    rose = (166, 104, 128)

    d.ellipse((24, 204, 232, 237), fill=rgb(SHADOW))
    # corpo orgânico com laterais arredondadas
    d.rounded_rectangle((30, 83, 226, 220), radius=37, fill=rgb(OUTLINE))
    d.rounded_rectangle((37, 90, 219, 213), radius=31, fill=rgb(wall))
    d.rounded_rectangle((44, 98, 212, 208), radius=25, fill=rgb(wall_hi))
    # telhado oval, com folhas grandes em vez de tijolos
    d.ellipse((25, 25, 231, 153), fill=rgb(OUTLINE))
    d.ellipse((33, 33, 223, 145), fill=rgb(roof))
    d.arc((45, 42, 211, 131), 180, 360, fill=rgb(roof_hi), width=5)
    line(d, [(39, 137), (217, 137)], roof_dark, 5)
    line(d, [(44, 145), (212, 145)], GOLD_DARK, 4)
    line(d, [(51, 149), (205, 149)], GOLD_LIGHT, 2)
    # torre/cúpula de cristal
    d.rounded_rectangle((91, 13, 165, 88), radius=25, fill=rgb(OUTLINE))
    d.rounded_rectangle((98, 20, 158, 81), radius=19, fill=rgb(roof))
    d.ellipse((108, 31, 148, 71), fill=rgb(OUTLINE_SOFT))
    d.ellipse((113, 36, 143, 66), fill=rgb(rose))
    medallion(d, 128, 51, 6, GOLD)
    crown(d, 128, 3, GOLD)
    # folhas/arabescos simétricos
    leaf(d, 65, 96, roof_hi)
    leaf(d, 191, 96, roof_hi, flip=True)
    leaf(d, 58, 118, roof_hi)
    leaf(d, 198, 118, roof_hi, flip=True)
    # janelas ovais, portal real
    for cx in (72, 184):
        d.ellipse((cx - 18, 151, cx + 18, 195), fill=rgb(OUTLINE))
        d.ellipse((cx - 12, 157, cx + 12, 189), fill=rgb(rose))
        d.ellipse((cx - 6, 161, cx + 6, 185), fill=rgb((209, 139, 153)))
        line(d, [(cx, 157), (cx, 189)], GOLD_LIGHT, 2)
    trim_arch(d, (101, 147, 155, 225), OUTLINE, (54, 91, 82), 5)
    d.rounded_rectangle((110, 174, 146, 220), radius=15, fill=rgb((58, 101, 88)))
    d.rectangle((115, 180, 141, 219), fill=rgb((74, 128, 104)))
    d.ellipse((124, 195, 132, 203), fill=rgb(GOLD_LIGHT))
    # brasão em forma de folha
    medallion(d, 128, 117, 10, rose)
    leaf(d, 128, 109, GOLD_LIGHT)
    return im


def paste_sprite(atlas: Image.Image, sprite: Image.Image, cell_x: int, cell_y: int) -> None:
    atlas.alpha_composite(sprite, (cell_x * 16, cell_y * 16))


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    atlas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    sprites = {
        "human_royal_house": (human_house(), 0, 0),
        "dwarf_royal_house": (dwarf_house(), 16, 0),
        "elf_royal_house": (elf_house(), 32, 0),
    }
    regions: Dict[str, Dict[str, int]] = {}
    for name, (sprite, cx, cy) in sprites.items():
        paste_sprite(atlas, sprite, cx, cy)
        regions[name] = {
            "x": cx * 16,
            "y": cy * 16,
            "width": 256,
            "height": 256,
            "tile_x": cx,
            "tile_y": cy,
            "tile_width": 16,
            "tile_height": 16,
            "footprint": {"x": cx + 2, "y": cy + 11, "width": 12, "height": 3},
        }

    # Um pequeno kit de ornamentos reutilizáveis ocupa a faixa inferior do atlas.
    # Cada peça fica em 32x32 px e mantém a mesma leitura das casas grandes.
    kits = [
        (human_house(), 0, 16, "human"),
        (dwarf_house(), 16, 16, "dwarf"),
        (elf_house(), 32, 16, "elf"),
    ]
    for sprite, cx, cy, kind in kits:
        # Recortes de 32 px: brasão, janela e porta, para composição rápida no editor.
        for label, box, dx in (
            ("crest", (112, 100, 144, 132), 0),
            ("window", (48, 152, 80, 184), 2),
            ("door", (112, 184, 144, 216), 4),
        ):
            crop = sprite.crop(box)
            px = (cx + dx) * 16
            py = cy * 16
            atlas.alpha_composite(crop, (px, py))

    atlas.save(ATLAS_PATH, optimize=True)
    preview = atlas.resize((1024, 1024), Image.Resampling.NEAREST)
    preview.save(PREVIEW_PATH, optimize=True)
    with open(REGIONS_PATH, "w", encoding="utf-8") as fh:
        json.dump({
            "image": "res://images/royal_houses.png",
            "tile_size": [16, 16],
            "atlas_size": [64, 64],
            "style": "pixel-art royal rounded houses; smooth surfaces; no brick texture",
            "regions": regions,
        }, fh, indent=2, ensure_ascii=False)
    print(ATLAS_PATH)
    print(PREVIEW_PATH)
    print(REGIONS_PATH)


if __name__ == "__main__":
    main()
