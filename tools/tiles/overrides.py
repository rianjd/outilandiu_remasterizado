"""Ajustes manuais por tile, aplicados no fim do restyle.py.

KEEP_ORIGINAL: tiles que devem ficar com a arte original (o automatico ficou pior).
    {'images/house.png': [(col, row), ...]}
PATCHES: tiles pintados a mao -- coloque um PNG 16x16 (RGBA) em
    tools/tiles/patches/<nome_do_png_sem_ext>/<col>_<row>.png
    (ex.: tools/tiles/patches/house/12_30.png) e ele substitui o tile inteiro.
"""
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))

KEEP_ORIGINAL = {
    # fogo/brilho dos lampioes: o snap de paleta apagava o laranja da chama
    'images/dungeontileset.png': [(8, 22), (9, 22)],
}


def apply(rel, im, orig):
    for (cx, cy) in KEEP_ORIGINAL.get(rel, []):
        box = (cx * 16, cy * 16, cx * 16 + 16, cy * 16 + 16)
        im.paste(orig.crop(box), box[:2])
    pdir = os.path.join(HERE, 'patches', os.path.splitext(os.path.basename(rel))[0])
    if os.path.isdir(pdir):
        for f in sorted(os.listdir(pdir)):
            if not f.endswith('.png'):
                continue
            cx, cy = (int(v) for v in f[:-4].split('_'))
            tile = Image.open(os.path.join(pdir, f)).convert('RGBA')
            assert tile.size == (16, 16), f
            im.paste(tile, (cx * 16, cy * 16))
    return im
