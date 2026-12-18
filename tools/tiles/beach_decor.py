#!/usr/bin/env python3
"""Decorações raras da areia da praia (8 sprites de 8x8 numa tira 64x8).

O shader do chão (shaders/ground.gdshaderinc) sorteia, por célula de praia, se e qual
decoração aparece: nada fica no mapa. Desenho no estilo dos tiles (contorno no tom
escuro da própria cor).

Uso: python3 tools/tiles/beach_decor.py  -> images/TilesetGrass/beach_decor.png
"""
import os

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'images', 'TilesetGrass', 'beach_decor.png')

PAL = {
    'p': (238, 182, 176), 'P': (196, 128, 126), 'w': (250, 238, 226),     # concha rosa
    'c': (236, 214, 178), 'C': (176, 146, 108), 'k': (130, 98, 74),       # concha espiral
    'o': (240, 140, 74), 'O': (190, 92, 52), 'y': (255, 196, 120),        # estrela
    'g': (150, 146, 138), 'G': (104, 100, 98), 'l': (196, 192, 182),      # pedrinhas
    'b': (150, 112, 78), 'B': (104, 74, 54), 'n': (186, 148, 104),        # madeira
    'v': (86, 132, 92), 'V': (56, 92, 70),                                # alga
    'r': (222, 86, 64), 'R': (150, 52, 44), 'e': (30, 26, 34),            # caranguejo
    's': (196, 178, 132),                                                 # marca na areia
}

SPRITES = [
    # concha de leque
    ["........",
     "..PPPP..",
     ".PpwpwP.",
     "PpwpwpwP",
     "PwpwpwpP",
     ".PpppP..",
     "..PPP...",
     "........"],
    # concha espiral
    ["........",
     "...CC...",
     "..CccC..",
     ".CckccC.",
     ".CcckcC.",
     "..CcccC.",
     "...CCC..",
     "........"],
    # estrela-do-mar
    ["...O....",
     "...oO...",
     "O.Ooy.OO",
     ".OoyoOO.",
     "..OooO..",
     ".Oo.Oo..",
     ".O...O..",
     "........"],
    # pedrinhas
    ["........",
     "........",
     ".GG.....",
     "Glg..GG.",
     "GgG.GlgG",
     ".G..GggG",
     ".....GG.",
     "........"],
    # graveto
    ["........",
     "........",
     "......B.",
     "BBBBBBnB",
     "BnnbbbbB",
     ".BBBBBB.",
     "........",
     "........"],
    # alga
    ["........",
     "..V.....",
     ".VvV..V.",
     "..VvVVv.",
     "...VvvV.",
     "..VvVV..",
     "...V....",
     "........"],
    # caranguejinho
    ["........",
     "R.....R.",
     "rR...Rr.",
     ".RRRRR..",
     "RrererR.",
     ".RrrrR..",
     "R.R.R.R.",
     "........"],
    # marcas de ondulação
    ["........",
     "........",
     ".sss....",
     "....sss.",
     "........",
     "..sss...",
     ".....ss.",
     "........"],
]


def main():
    out = Image.new('RGBA', (8 * len(SPRITES), 8), (0, 0, 0, 0))
    px = out.load()
    for k, rows in enumerate(SPRITES):
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != '.':
                    px[k * 8 + x, y] = PAL[ch] + (255,)
    out.save(OUT, optimize=True)
    print('ok', OUT)


if __name__ == '__main__':
    main()
