#!/usr/bin/env python3
"""Textura de grama contínua (sem grade de tiles) no estilo do pack Resurrected RPG.

O shader do chão (shaders/ground.gdshaderinc) troca a cor-chave dos tiles de grama
por esta textura, amostrada em coordenadas de mundo (1 px da textura = 1 px de mundo,
a mesma densidade dos personagens e das árvores do pack).

  tons   : os 3 verdes chapados do pack (images/pack/Grass.png): oliva claro, sálvia
           e verde escuro. Um ruído de baixa frequência faz manchas grandes em faixas
           (claro - sálvia - escuro: o claro nunca encosta no escuro);
  bordas : como no pack, a borda de cada mancha é feita de fiapos verticais
           (lâminas de grama) e pontinhos soltos, nada de linha lisa;
  manchas: bolinhas menores de outro tom (como os tiles de mancha do pack);
  tufos  : recortados de images/pack/Grass 2 layer.png, de um tom diferente do chão
           embaixo (tufo claro/escuro no sálvia, sálvia no claro e no escuro);
  flores : as estrelinhas do pack, em grupinhos raros.

A textura é periódica (repete a cada SIZE px sem emenda).

Uso: python3 tools/tiles/grass_texture.py   -> images/TilesetGrass/grass_world.png
"""
import math
import os
import random

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
LAYER2 = os.path.join(ROOT, 'images', 'pack', 'Grass 2 layer.png')
OUT = os.path.join(ROOT, 'images', 'TilesetGrass', 'grass_world.png')
OUT_SNOW = os.path.join(ROOT, 'images', 'TilesetGrass', 'snow_world.png')
# neve: mesmos desenhos, tons frios do branco (sombra, meio, luz)
S_DARK = (190, 200, 214)
S_MID = (216, 223, 232)
S_LIGHT = (236, 240, 245)
SIZE = 1024
SEED = 23
C = 32                                     # célula do Grass 2 layer

LIGHT = (150, 158, 96)
MID = (118, 143, 93)
DARK = (90, 123, 80)
TONES = [DARK, MID, LIGHT]

# colunas de tufos no Grass 2 layer: tom -> colunas (pequeno, grande)
TUFT_COLS = {LIGHT: (4, 5), MID: (6, 7), DARK: (8, 9)}
FLOWER_COLS = (0, 1, 2, 3)
TUFT_TRIES = 1100
SPROUT_TRIES = 1600                        # fiapinhos soltos (linhas 3-7 do pack)
FLOWER_CLUSTERS = 26


def hash2(i, j, s):
    return random.Random(i * 7919 + j * 104729 + s * 15485863).random()


class PNoise:
    """Value noise suave e periódico (período SIZE) com `cells` células por lado."""
    def __init__(self, cells, seed):
        self.c, self.s = cells, SIZE / cells
        self.h = [[hash2(i, j, seed) for j in range(cells)] for i in range(cells)]

    def __call__(self, x, y):
        fx, fy = x / self.s, y / self.s
        ix, iy = int(math.floor(fx)), int(math.floor(fy))
        tx, ty = fx - ix, fy - iy
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        c, h = self.c, self.h
        a, b = h[ix % c][iy % c], h[(ix + 1) % c][iy % c]
        d, e = h[ix % c][(iy + 1) % c], h[(ix + 1) % c][(iy + 1) % c]
        top = a + (b - a) * tx
        return top + (d + (e - d) * tx - top) * ty


def stamps(sheet, cols, rows):
    """Células do Grass 2 layer -> lista de sprites [(dx, dy, rgba)] (só pixels opacos)."""
    px = sheet.load()
    out = []
    for cx in cols:
        for cy in rows:
            pts = [(x, y, px[cx * C + x, cy * C + y]) for y in range(C) for x in range(C)
                   if px[cx * C + x, cy * C + y][3] > 0]
            if len(pts) >= 2:
                x0 = min(p[0] for p in pts)
                y1 = max(p[1] for p in pts)
                out.append([(x - x0, y - y1, c) for x, y, c in pts])   # âncora: pé do tufo
    return out


def main(snow=False):
    rnd = random.Random(SEED + (7 if snow else 0))
    sheet = Image.open(LAYER2).convert('RGBA')
    big_rows = (0, 1, 2, 8, 9, 11, 12, 14, 15)
    tufts = {t: stamps(sheet, cs, big_rows) for t, cs in TUFT_COLS.items()}
    sprouts = {t: stamps(sheet, cs, (3, 4, 5, 6, 7, 10, 13)) for t, cs in TUFT_COLS.items()}
    flowers = stamps(sheet, FLOWER_COLS, range(16))
    print('tufos', sum(map(len, tufts.values())), 'fiapos', sum(map(len, sprouts.values())),
          'flores', len(flowers))

    big = PNoise(7, SEED)
    mid = PNoise(18, SEED + 1)
    fine = PNoise(46, SEED + 2)
    spot = PNoise(40, SEED + 3)
    # fiapos verticais da borda: deslocamento por coluna, trocado a cada poucos px
    jit = {}

    def jitter(x, y):
        k = (x, y // 5)
        if k not in jit:
            r = rnd.random()
            jit[k] = 0 if r < 0.45 else (rnd.randint(1, 4) * (1 if rnd.random() < 0.5 else -1))
        return jit[k]

    def field(x, y):
        return big(x, y) * 0.62 + mid(x, y) * 0.24 + fine(x, y) * 0.06

    level = [[0] * SIZE for _ in range(SIZE)]          # 0 escuro, 1 sálvia, 2 claro
    for y in range(SIZE):
        for x in range(SIZE):
            yy = y + jitter(x, y)
            n = field(x, yy)
            n += (rnd.random() - 0.5) * 0.012          # pontinhos soltos na borda
            lv = 2 if n > 0.70 else (0 if n < 0.29 else 1)
            s = spot(x, yy)
            if s > 0.88:                               # bolinhas de outro tom
                lv = 1 if lv != 1 else (2 if big(x + 300, y) > 0.5 else 0)
            level[y][x] = lv

    out = Image.new('RGBA', (SIZE, SIZE))
    dst = out.load()
    tones = [S_DARK, S_MID, S_LIGHT] if snow else TONES
    recolor = dict(zip(TONES, tones))
    for y in range(SIZE):
        for x in range(SIZE):
            dst[x, y] = tones[level[y][x]] + (255,)

    def under(x, y):
        return TONES[level[y % SIZE][x % SIZE]]

    def put(spr, x, y, keep=False):
        for dx, dy, c in spr:
            if not keep:
                c = recolor.get(c[:3], c[:3]) + (255,)
            dst[(x + dx) % SIZE, (y + dy) % SIZE] = c

    dens = PNoise(9, SEED + 4)
    taken = set()
    for kind, tries, gap in (('tuft', TUFT_TRIES, 22), ('sprout', SPROUT_TRIES, 10)):
        for _ in range(tries):
            x, y = rnd.randrange(SIZE), rnd.randrange(SIZE)
            if rnd.random() > dens(x, y) * 1.35 - 0.15:
                continue
            g = (x // gap, y // gap, kind)
            if g in taken:
                continue
            taken.add(g)
            base = under(x, y)
            if base == MID:
                tone = LIGHT if rnd.random() < 0.55 else DARK
            else:
                tone = MID
            pool = (tufts if kind == 'tuft' else sprouts)[tone]
            put(rnd.choice(pool), x, y)
    if snow:
        # raminhos de grama escura furando a neve (raros)
        for _ in range(90):
            x, y = rnd.randrange(SIZE), rnd.randrange(SIZE)
            put(rnd.choice(sprouts[DARK]), x, y, keep=True)
        # pedrinhas
        for _ in range(60):
            x, y = rnd.randrange(SIZE), rnd.randrange(SIZE)
            for dx, dy, c in ((0, 0, (150, 158, 172)), (1, 0, (150, 158, 172)), (0, 1, (120, 128, 144)),
                              (1, 1, (120, 128, 144))):
                dst[(x + dx) % SIZE, (y + dy) % SIZE] = c + (255,)
    else:
        for _ in range(FLOWER_CLUSTERS):
            x, y = rnd.randrange(SIZE), rnd.randrange(SIZE)
            put(rnd.choice(flowers), x, y)
    path = OUT_SNOW if snow else OUT
    out.save(path, optimize=True)
    print('ok', path)


if __name__ == '__main__':
    main()
    main(snow=True)
