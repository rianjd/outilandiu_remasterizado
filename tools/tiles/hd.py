#!/usr/bin/env python3
"""Atlas em alta densidade (32 px por tile do mapa) para o jogo.

O mapa continua numa grade de 16 unidades de mundo por tile (posições, colisão
e saves não mudam), mas a câmera aproxima 2x e cada tile é desenhado com uma
textura de 32x32: o TileMapLayer usa tile_size 32 com escala 1/2
(ChunkStreamer). Este passo escreve images/hd/<nome>.png para cada tileset do
mapa:

  1. a base é o atlas de 16 px (pipeline restyle/chibify) ampliado 2x sem
     filtro: o que ainda não foi redesenhado fica igual ao de hoje;
  2. por cima entram as peças redesenhadas em 32 px (tools/tiles/hd_art.py,
     se existir), que trocam objetos inteiros (árvores, muros, props).

Ordem do pipeline: restyle.py --apply -> grass_texture.py -> beach_decor.py ->
stamp_village.py -> hd.py (+ hd_art.py) -> [pack_trees.py, pack_houses.py
quando a arte mudar] -> build_world.py -> import do Godot.
"""
import json
import os
import sys

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MAP = os.path.join(ROOT, "images", "TilesetGrass", "map1.tmj")
OUT = os.path.join(ROOT, "images", "hd")
HD = 2
MAX_TEX = 4096       # textura segura também no celular/Web: atlas mais altos são dobrados


def fold(im, tile):
    """Atlas alto demais -> blocos de R linhas de tiles lado a lado.
    O tile (ax, ay) vai para (ax + cols * (ay // R), ay % R): ver build_world.fold_xy."""
    rows = im.height // tile
    cols = im.width // tile
    R = MAX_TEX // tile
    nb = -(-rows // R)
    out = Image.new("RGBA", (cols * tile * nb, R * tile), (0, 0, 0, 0))
    for b in range(nb):
        out.paste(im.crop((0, b * R * tile, cols * tile, min(rows, (b + 1) * R) * tile)), (b * cols * tile, 0))
    return out, {"rows": R, "cols": cols}


def sources():
    tmj = json.load(open(MAP))
    base = os.path.dirname(MAP)
    for ts in tmj["tilesets"]:
        img = ts.get("image")
        if img:
            yield os.path.normpath(os.path.join(base, img))


def main():
    os.makedirs(OUT, exist_ok=True)
    sys.path.insert(0, os.path.dirname(__file__))
    try:
        import hd_art  # noqa: E402
    except ImportError:
        hd_art = None
    folds = {}
    for png in sources():
        name = os.path.basename(png)
        im = Image.open(png).convert("RGBA")
        big = im.resize((im.width * HD, im.height * HD), Image.Resampling.NEAREST)
        if hd_art:
            big = hd_art.paint(name, big, HD)
        if big.height > MAX_TEX:
            big, folds[name] = fold(big, 16 * HD)
        big.save(os.path.join(OUT, name), optimize=True)
        print(f"{name:22s} {im.size} -> {big.size}" + (" (dobrado)" if name in folds else ""))
    with open(os.path.join(OUT, "fold.json"), "w") as f:
        json.dump(folds, f, indent=1)


if __name__ == "__main__":
    main()
