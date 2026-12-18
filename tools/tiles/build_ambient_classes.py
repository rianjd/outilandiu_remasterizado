#!/usr/bin/env python3
"""Classifica os tiles do map1.tmj para os efeitos de ambiente (AmbientFx.gd).

Saída: tools/tiles/ambient_classes.json, por nome da textura do atlas:
  water      -> água aberta animada
  water_edge -> tile de margem (terra + água): idem, com espuma junto da terra
               (o shader só mexe nos pixels azulados, a terra fica parada)
  plant    -> planta de 1 tile: balança ancorada no pé do tile
  canopy1..3 -> partes de árvores de vários tiles; o número é quanto a copa
               balança (1 = perto do tronco, 3 = topo). Tronco/sombra ficam parados.
A classificação usa as cores e a posição no atlas, então sobrevive a um
restyle que mantenha o layout das folhas. Rodar de novo se o mapa mudar.
"""
import colorsys, json, os, collections
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
TS_DIR = os.path.join(ROOT, 'images', 'TilesetGrass')
MAP = os.path.join(TS_DIR, 'map1.tmj')
OUT = os.path.join(ROOT, 'tools', 'tiles', 'ambient_classes.json')
# cópia em GDScript: tools/ e *.json ficam fora do export web
OUT_GD = os.path.join(ROOT, 'scenes', 'world', 'AmbientClasses.gd')
W = 500
GROUND = 'Kachelebene 1'
FOLIAGE_LAYERS = {'Tile Layer 2', 'Extra', 'Tree Layer', 'Floor Thing'}
# só estes atlas têm vegetação; nos outros (casas, terreno, cidade) nada balança
FOLIAGE_SHEETS = {'tiletree.png', 'grass.png', 'tree.png'}

m = json.load(open(MAP))
sheets = []
for t in m['tilesets']:
    img = Image.open(os.path.join(TS_DIR, t['image'])).convert('RGBA')
    sheets.append(dict(first=t['firstgid'], cols=t['columns'], name=os.path.basename(t['image']), img=img))

def lookup(g):
    s = None
    for x in sheets:
        if g >= x['first']:
            s = x
    i = g - s['first']
    return s, (i % s['cols'], i // s['cols'])

_px = {}
def stats(s, c):
    key = (s['name'], c)
    if key in _px:
        return _px[key]
    x, y = c
    if (y + 1) * 16 > s['img'].height or (x + 1) * 16 > s['img'].width:
        _px[key] = dict(op=0, teal=0, leaf=0, snow=0, solid=0); return _px[key]
    im = s['img'].crop((x * 16, y * 16, x * 16 + 16, y * 16 + 16))
    op = teal = leaf = snow = solid = 0
    for r, g, b, a in im.getdata():
        if a < 20:
            continue
        op += 1
        if a < 200:      # sombra translúcida
            continue
        solid += 1
        h, sat, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if 0.40 < h < 0.58 and sat > 0.2 and v > 0.25 and b > r * 1.15:
            teal += 1
        if 0.13 < h <= 0.48 and sat > 0.18 and v > 0.15 and g >= r * 0.9:
            leaf += 1
        elif sat < 0.25 and v > 0.7:
            snow += 1
    d = dict(op=op / 256, teal=teal / max(solid, 1), leaf=leaf / max(solid, 1),
             snow=snow / max(solid, 1), solid=solid / 256)
    _px[key] = d
    return d

def filled(s, c):
    return stats(s, c)['op'] > 0.02

def height_in_atlas(s, c):
    """(linhas abaixo até o fim do objeto, altura total) olhando o atlas."""
    x, y = c
    below = 0
    while filled(s, (x, y + below + 1)):
        below += 1
    above = 0
    while y - above - 1 >= 0 and filled(s, (x, y - above - 1)):
        above += 1
    return below, below + above + 1

layers = {l['name']: [v & 0x1fffffff for v in l['data']] for l in m['layers'] if l['type'] == 'tilelayer'}
usage = collections.defaultdict(collections.Counter)
# forma do objeto no mapa: (tiles abaixo até o pé, altura total) em cada uso
shape = collections.defaultdict(collections.Counter)
def run(data, i, step):
    n = 0
    j = i + step
    while 0 <= j < len(data) and data[j] and n < 10:
        n += 1
        j += step
    return n
for name, data in layers.items():
    for i, g in enumerate(data):
        if g:
            usage[g][name] += 1
            if name != GROUND:
                b = run(data, i, W)
                shape[g][(b, b + run(data, i, -W) + 1)] += 1

classes = collections.defaultdict(lambda: collections.defaultdict(list))
level_of = {}
for g, used in usage.items():
    s, c = lookup(g)
    st = stats(s, c)
    if used[GROUND] and st['teal'] >= 0.25 and st['op'] >= 0.9:
        # água aberta x margem (tile com terra e água: espuma por pixel)
        classes[s['name']]['water' if st['teal'] >= 0.97 else 'water_edge'].append(c)
        continue
    if s['name'] not in FOLIAGE_SHEETS or not (set(used) & FOLIAGE_LAYERS):
        continue
    if s['name'] == 'grass.png' and c[0] < 31:
        continue  # telhados, chão e casas do grass.png
    if st['solid'] < 0.06:
        continue
    green = st['leaf'] + (st['snow'] if s['name'] == 'tiletree.png' else 0)
    if green < 0.45:
        continue
    below, h = shape[g].most_common(1)[0][0] if shape[g] else height_in_atlas(s, c)
    if h == 1:
        classes[s['name']]['plant'].append(c)
        continue
    # árvores: 0 sombra, 1 tronco -> parados; daí para cima a copa balança mais.
    # arbustos baixos (até 3 tiles): só o(s) tile(s) de cima, pouco
    lvl = max(0, min(3, below - 1)) if h > 3 else min(below, 1)
    if lvl > 0:
        level_of[g] = lvl

# Camada "Extra" (neve sobre as copas) herda o nível do tile de baixo para
# acompanhar a árvore pixel a pixel
extra = layers.get('Extra', [])
under = layers.get('Tile Layer 2', [])
votes = collections.defaultdict(collections.Counter)
for i, g in enumerate(extra):
    if g and under[i]:
        votes[g][level_of.get(under[i], 0)] += 1
for g, v in votes.items():
    if g in level_of or usage[g]['Tile Layer 2'] == 0:
        level_of[g] = v.most_common(1)[0][0]
for g, lvl in level_of.items():
    if lvl > 0:
        s, c = lookup(g)
        classes[s['name']]['canopy%d' % lvl].append(c)

out = {'version': 1, 'tile_size': 16, 'by_texture': {}}
for name, cl in sorted(classes.items()):
    out['by_texture'][name] = {k: sorted([list(c) for c in set(v)]) for k, v in sorted(cl.items())}
json.dump(out, open(OUT, 'w'), indent=1)
with open(OUT_GD, 'w') as f:
    f.write('extends RefCounted\n# GERADO por tools/tiles/build_ambient_classes.py — não editar à mão.\n')
    f.write('# Tiles com efeito de ambiente, por PNG do atlas: classe -> [[col, lin], ...]\n\n')
    f.write('const BY_TEXTURE := {\n')
    for name, cl in out['by_texture'].items():
        f.write('\t"%s": {\n' % name)
        for k, v in cl.items():
            f.write('\t\t"%s": [%s],\n' % (k, ', '.join('[%d, %d]' % (a, b) for a, b in v)))
        f.write('\t},\n')
    f.write('}\n')
for name, cl in out['by_texture'].items():
    print(name, {k: len(v) for k, v in cl.items()})
