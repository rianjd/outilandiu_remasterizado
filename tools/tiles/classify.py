#!/usr/bin/env python3
"""Classifica tiles dos tilesets do map1.tmj (agua / folhagem / grama / flores / neve).

Saida: tools/tiles/tile_classes.json  (coords de atlas [col,row] por tileset).
Usa os PNGs ORIGINAIS de ../outilandiu_tiles_original se existirem (as coords nao mudam
com o restyle, mas a classificacao por cor e mais estavel na arte original).
Uso: python3 tools/tiles/classify.py
"""
import colorsys, json, os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
BACKUP = os.path.join(os.path.dirname(ROOT), 'outilandiu_tiles_original')
TMJ = os.path.join(ROOT, 'images/TilesetGrass/map1.tmj')
FLIP = 0xE0000000


def kind(p):
    r, g, b, a = p
    if a < 128:
        return None
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    if s < 0.16 and v > 0.78:
        return 'snow'
    if 0.40 <= h <= 0.58 and s >= 0.22 and 0.22 <= v <= 0.68:
        return 'water'
    if 0.17 <= h < 0.40 and s >= 0.25 and v >= 0.2:
        return 'green'
    if s > 0.45 and v > 0.55 and (h < 0.03 or h > 0.83 or 0.58 < h <= 0.83 or (0.11 <= h < 0.17 and v > 0.8)):
        return 'flower'
    return 'other'


def main():
    m = json.load(open(TMJ))
    used = {}
    for l in m['layers']:
        if l['type'] != 'tilelayer':
            continue
        for g in l['data']:
            g &= ~FLIP
            if g:
                used[g] = used.get(g, 0) + 1
    ground_sets = {'grass', 'terrain'}
    out = {'_doc': ('Coordenadas de atlas [col,row] (16px) por tileset do map1.tmj. '
                    'water=agua aberta, water_edge=margem/costa com agua, grass=chao de grama, '
                    'flowers=grama com flores, foliage=copas/arbustos/plantas (vento), snow=neve. '
                    'used_only: so tiles realmente usados no mapa. Gerado por tools/tiles/classify.py.')}
    for t in m['tilesets']:
        img_rel = os.path.normpath(os.path.join('images/TilesetGrass', t['image']))
        src = os.path.join(BACKUP, img_rel)
        if not os.path.exists(src):
            src = os.path.join(ROOT, img_rel)
        im = Image.open(src).convert('RGBA')
        key = t.get('transparentcolor')
        cols = t['columns']
        cls = {k: [] for k in ('water', 'water_edge', 'grass', 'flowers', 'foliage', 'snow')}
        for i in range(t['tilecount']):
            gid = t['firstgid'] + i
            if gid not in used:
                continue
            x, y = i % cols, i // cols
            px = list(im.crop((x * 16, y * 16, x * 16 + 16, y * 16 + 16)).getdata())
            if key:
                kc = tuple(int(key[j:j + 2], 16) for j in (1, 3, 5))
                px = [(0, 0, 0, 0) if p[:3] == kc else p for p in px]
            ks = [kind(p) for p in px]
            op = [k for k in ks if k]
            if not op:
                continue
            n = len(op)
            f = {k: op.count(k) / n for k in ('water', 'green', 'flower', 'snow')}
            full = n >= 250
            c = [x, y]
            if f['water'] >= 0.6:
                cls['water'].append(c)
            elif f['water'] >= 0.12:
                cls['water_edge'].append(c)
            if f['snow'] >= 0.5 and t['name'] in ('grass', 'terrain', 'tiletree', 'tree_lay'):
                cls['snow'].append(c)
            if t['name'] in ground_sets and full and f['green'] >= 0.6:
                (cls['flowers'] if op.count('flower') >= 3 else cls['grass']).append(c)
            elif t['name'] not in ground_sets and f['green'] >= 0.35:
                cls['foliage'].append(c)
            elif t['name'] in ground_sets and not full and f['green'] >= 0.5:
                cls['foliage'].append(c)
        out[t['name']] = {'image': 'res://' + img_rel, 'firstgid': t['firstgid'], 'columns': cols,
                          'used_only': True, 'classes': cls}
    dst = os.path.join(os.path.dirname(__file__), 'tile_classes.json')
    with open(dst, 'w') as fh:
        json.dump(out, fh, indent=1)
    for k, v in out.items():
        if k.startswith('_'):
            continue
        print(k, {c: len(l) for c, l in v['classes'].items()})


if __name__ == '__main__':
    main()
