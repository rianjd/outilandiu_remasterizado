#!/usr/bin/env python3
"""Etapa final do restyle: aproxima os tiles do estilo dos personagens (tools/sprites/chibi.py).

Chamado por restyle.py no fim de process(): recebe o atlas ja restilizado e devolve o
atlas com o MESMO tamanho/grade (ids de tile, colisoes e o TMJ continuam validos).

  objetos (casas, arvores, props):
    1. poucos tons por objeto -- quantiza cada grupo de pixels opacos conectados com a
       sua propria paleta (nao mistura o matiz da casa com o da arvore do lado);
    2. limpeza -- pixel solto vira a cor da maioria dos vizinhos (textura menos ruidosa);
    3. contorno de 1 px por dentro da silhueta (o pixel da beira vira contorno; na borda
       do tile so quando o atlas do outro lado e vazio). "navy" = o azul-escuro dos personagens (e as linhas mais escuras viram ele);
       "soft" = tom escuro da propria cor (copas/troncos: contorno discreto).
  chao de grama (grass.png):
    4. todo verde dos tiles de chao vira a cor-chave GRASS_KEY; o shader do chao
       (shaders/ground_tint.gdshaderinc) a troca pela textura continua de
       tools/tiles/grass_texture.py -> a grama e uma peca unica, sem grade de tiles.
"""
import colorsys
import json
import os
from collections import Counter

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
MAP = os.path.join(ROOT, 'images', 'TilesetGrass', 'map1.tmj')
OUTLINE = (12, 15, 42)          # o mesmo de chibi.py
T = 16
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = N4 + ((1, 1), (1, -1), (-1, 1), (-1, -1))

LIGHT = dict(colors=12, clean=1, sat=1.12, dark=0.16, outline='navy')
PROFILES = {
    'images/house.png': LIGHT,
    'images/snow_houses.png': LIGHT,
    # calcamento: poucos tons (a versao "forte" do teste)
    'images/TilesetGrass/magecity.png': dict(colors=4, clean=2, sat=1.08, dark=0.18, outline=None),
    # arvores: contorno no tom escuro da propria cor, sem o azul-escuro
    'images/tiletree.png': dict(colors=10, clean=1, sat=1.12, dark=0.0, outline='soft'),
    'images/tree.png': dict(colors=10, clean=1, sat=1.12, dark=0.0, outline='soft'),
    # grass.png: objetos com contorno automatico (verde = soft) + tratamento do chao
    'images/TilesetGrass/grass.png': dict(colors=12, clean=1, sat=1.12, dark=0.16, outline='auto',
                                          ground=True),
}

# Estilo "flat" (o de wall.png / terrain.png): poucas cores chapadas por objeto, quase
# sem textura, sem contorno escuro, tons claros e suaves. CHIBI_STYLE=flat liga.
#   colors: tons por objeto (teto); smooth: passadas do filtro de maioria (chapa
#   a textura); floor: luminância mínima (sem preto); desat: corte de saturação
FLAT = dict(colors=6, smooth=3, floor=0.22, desat=1.0)
FLAT_PROFILES = {
    'images/house.png': FLAT,
    'images/snow_houses.png': FLAT,
    'images/TilesetGrass/magecity.png': dict(FLAT, colors=4, per_tile=True),
    'images/tiletree.png': dict(FLAT, colors=4, floor=0.26),
    'images/tree.png': dict(FLAT, colors=4, floor=0.26),
    'images/dungeontileset.png': FLAT,
    'images/TilesetGrass/grass.png': dict(FLAT, ground=True),
}


def _lab(c):
    from restyle import to_oklab
    return to_oklab(c)


def flat(img, colors, smooth, floor, desat, per_tile=False, merge=0.045, light=1.10,
         shade_k=0.84, **_):
    """Regiões de material chapadas: agrupa as cores do objeto por material (tons do
    mesmo matiz se juntam: telha clara + escura = telhado), arredonda as regiões
    (maioria 3x3 nos rótulos) e pinta cada uma lisa, com 1 px mais claro em cima e
    1 px mais escuro embaixo (o bloco do wall.png: tampa clara, frente escura)."""
    img = img.convert('RGBA')
    w, h = img.size
    src = img.load()
    out = Image.new('RGBA', img.size, (0, 0, 0, 0))
    dst = out.load()
    for y in range(h):
        for x in range(w):
            a = src[x, y][3]
            if 0 < a < 200:
                dst[x, y] = src[x, y]     # sombra semitransparente fica
    label = [0] * (w * h)             # 0 = vazio
    color = [None]

    def adj(c):
        hh, ll, ss = colorsys.rgb_to_hls(*(v / 255 for v in c))
        r, g, b = colorsys.hls_to_rgb(hh, min(max(ll, floor), 0.92), ss * desat)
        return (round(r * 255), round(g * 255), round(b * 255))

    for comp in _components(src, w, h, per_tile):
        n = len(comp)
        k = max(2, min(8, round(n ** 0.5 / 4)))
        strip = Image.new('RGB', (n, 1))
        strip.putdata([src[p][:3] for p in comp])
        q = strip.quantize(colors=k, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        pal = q.getpalette()
        idx = list(q.getdata())
        cnt = Counter(idx)
        used = sorted(cnt, key=lambda i: -cnt[i])
        labs = {i: _lab(tuple(pal[i * 3:i * 3 + 3])) for i in used}
        # junta tons do mesmo material: distância com o L valendo pouco
        group = {}
        reps = []
        for i in used:
            L, A, B = labs[i]
            best = None
            for r in reps:
                L2, A2, B2 = labs[r]
                d = ((L - L2) * 0.6) ** 2 + (A - A2) ** 2 + (B - B2) ** 2
                if d ** 0.5 < merge and (best is None or d < best[0]):
                    best = (d, r)
            group[i] = best[1] if best else i
            if not best:
                reps.append(i)
        reps = reps[:colors] if len(reps) > colors else reps
        acc = {}
        for i in used:
            g = group[i]
            if g not in reps:      # sobrou além do teto: vai para o representante mais perto
                g = min(reps, key=lambda r: sum((u - v) ** 2 for u, v in zip(labs[i], labs[r])))
                group[i] = g
            c = pal[i * 3:i * 3 + 3]
            t = acc.setdefault(g, [0, 0, 0, 0])
            for j in range(3):
                t[j] += c[j] * cnt[i]
            t[3] += cnt[i]
        base = len(color)
        ids = {}
        for g in reps:
            t = acc[g]
            ids[g] = len(color)
            color.append(adj(tuple(v / t[3] for v in t[:3])))
        for p, i in zip(comp, idx):
            label[p[1] * w + p[0]] = ids[group[i]]
    # regiões arredondadas: maioria 3x3 nos rótulos (atravessa a borda do tile: o
    # objeto continua no atlas)
    for _ in range(smooth):
        cur = list(label)
        for y in range(h):
            for x in range(w):
                c = cur[y * w + x]
                if not c:
                    continue
                cnt = Counter()
                for dx, dy in N8:
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h:
                        v = cur[ny * w + nx]
                        if v:
                            cnt[v] += 1
                if cnt and cnt[c] < 3:
                    top, kk = cnt.most_common(1)[0]
                    if kk >= 4:
                        label[y * w + x] = top
    for y in range(h):
        for x in range(w):
            c = label[y * w + x]
            if not c:
                continue
            col = color[c]
            up = label[(y - 1) * w + x] if y > 0 else 0
            dn = label[(y + 1) * w + x] if y < h - 1 else 0
            if dn != c and dn:
                col = shade(col, shade_k)
            elif up != c:
                col = shade(col, light)
            dst[x, y] = col + (255,)
    return out


# cor-chave da grama do chao: o verde base dos tiles originais. TEM que ser igual a
# GRASS_KEY em shaders/ground_tint.gdshaderinc
GRASS_KEY = (128, 157, 73)


def lum(c):
    return (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255


def leafy(c):
    r, g, b = c[:3]
    return g > r * 1.05 and g > b * 1.15


def shade(c, k):
    return tuple(max(0, min(255, round(v * k))) for v in c[:3])


def _components(src, w, h, per_tile=False):
    seen = bytearray(w * h)
    for y0 in range(h):
        for x0 in range(w):
            if seen[y0 * w + x0] or src[x0, y0][3] < 200:
                continue
            comp, stack = [], [(x0, y0)]
            seen[y0 * w + x0] = 1
            while stack:
                x, y = stack.pop()
                comp.append((x, y))
                for dx, dy in N4:
                    nx, ny = x + dx, y + dy
                    if per_tile and (nx // T != x // T or ny // T != y // T):
                        continue
                    if 0 <= nx < w and 0 <= ny < h and not seen[ny * w + nx] and src[nx, ny][3] >= 200:
                        seen[ny * w + nx] = 1
                        stack.append((nx, ny))
            yield comp


def stylize(img, colors, clean, sat, dark, outline, open_sides=None, **_):
    img = img.convert('RGBA')
    w, h = img.size
    src = img.load()
    out = Image.new('RGBA', img.size, (0, 0, 0, 0))
    dst = out.load()
    soft_comp = bytearray(w * h)      # pixel pertence a objeto com contorno suave

    def adj(c, soft):
        hh, ll, ss = colorsys.rgb_to_hls(*(v / 255 for v in c))
        r, g, b = colorsys.hls_to_rgb(hh, ll, min(1.0, ss * sat))
        if not soft and lum(c) < dark:
            return OUTLINE
        return (round(r * 255), round(g * 255), round(b * 255))

    for y in range(h):                # sombra semitransparente fica como esta
        for x in range(w):
            a = src[x, y][3]
            if 0 < a < 200:
                dst[x, y] = src[x, y]
    # 1) paleta propria por objeto
    for comp in _components(src, w, h):
        n = len(comp)
        k = max(3, min(colors, round(n ** 0.5 / 6)))
        cols = [src[p][:3] for p in comp]
        mean = tuple(sum(c[i] for c in cols) / n for i in range(3))
        soft = outline == 'soft' or (outline == 'auto' and leafy(mean))
        strip = Image.new('RGB', (n, 1))
        strip.putdata(cols)
        q = strip.quantize(colors=k, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        pal = q.getpalette()
        pal = [adj(tuple(pal[i * 3:i * 3 + 3]), soft) for i in range(len(pal) // 3)]
        for p, i in zip(comp, q.getdata()):
            dst[p] = pal[i] + (255,)
            if soft:
                soft_comp[p[1] * w + p[0]] = 1
    # 2) limpeza: pixel isolado -> cor da maioria dos vizinhos (dentro do tile)
    for _ in range(clean):
        cur = out.copy().load()
        for y in range(h):
            for x in range(w):
                c = cur[x, y]
                if c[3] < 255 or c[:3] == OUTLINE:
                    continue
                tx, ty = x // T, y // T
                cnt, same = Counter(), 0
                for dx, dy in N8:
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < w and 0 <= ny < h) or nx // T != tx or ny // T != ty:
                        continue
                    nb = cur[nx, ny]
                    if nb[3] < 255:
                        continue
                    same += nb == c
                    cnt[nb] += 1
                if same == 0 and cnt:
                    top, kk = cnt.most_common(1)[0]
                    if kk >= 4 and top[:3] != OUTLINE:
                        dst[x, y] = top
    # 3) contorno de 1 px POR DENTRO da silhueta: o pixel da beira do objeto vira o
    #    contorno (não engrossa o que já tinha borda escura). Beira = vizinho
    #    transparente no tile, ou na borda do tile quando o atlas do outro lado é
    #    vazio (o objeto acaba ali: telhado que termina na grade também ganha borda).
    if outline:
        cur = out.copy().load()

        open_sides = open_sides or {}

        def solid(x, y):
            return 0 <= x < w and 0 <= y < h and cur[x, y][3] >= 200

        def across(x, y, dx, dy):
            """Vizinho do outro lado da borda do tile: no mapa a célula daquele lado
            fica vazia (o objeto acaba ali) -> conta como transparente."""
            tx, ty = x // T, y // T
            if (x + dx) // T == tx and (y + dy) // T == ty:
                return solid(x + dx, y + dy)
            k = y % T if dx else x % T
            if k in open_sides.get((tx, ty), {}).get((dx, dy), ()):
                return False
            return solid(x + dx, y + dy)

        edge = bytearray(w * h)
        for y in range(h):
            for x in range(w):
                if cur[x, y][3] < 200:
                    continue
                for dx, dy in N4:
                    if not across(x, y, dx, dy):
                        edge[y * w + x] = 1
                        break
        for y in range(h):
            for x in range(w):
                if not edge[y * w + x]:
                    continue
                if soft_comp[y * w + x]:
                    acc, n = [0, 0, 0], 0
                    for dx, dy in N8:
                        nx, ny = x + dx, y + dy
                        if solid(nx, ny) and not edge[ny * w + nx]:
                            for i in range(3):
                                acc[i] += cur[nx, ny][i]
                            n += 1
                    base = tuple(v / n for v in acc) if n else cur[x, y][:3]
                    dst[x, y] = shade(base, 0.72) + (255,)
                else:
                    dst[x, y] = OUTLINE + (255,)
    return out


# ----------------------------------------------------------------------------- chao

def ground_tiles(im):
    """Tiles de grass.png que formam o chao: usados na camada de chao do mapa ou
    classificados como grama/flores/margem. So os 100% opacos."""
    cls = json.load(open(os.path.join(HERE, 'tile_classes.json')))['grass']['classes']
    tiles = set()
    for k in ('grass', 'flowers', 'water_edge'):
        tiles |= {tuple(c) for c in cls[k]}
    d = json.load(open(MAP))
    ts = sorted(d['tilesets'], key=lambda t: t['firstgid'])
    fg = [t for t in ts if t['name'] == 'grass'][0]['firstgid']
    nxt = min([t['firstgid'] for t in ts if t['firstgid'] > fg] or [1 << 30])
    cols = im.width // T
    layers = []

    def walk(ls):
        for l in ls:
            if l['type'] == 'group':
                walk(l['layers'])
            elif l['type'] == 'tilelayer':
                layers.append(l)
    walk(d['layers'])
    ground = layers[0]
    for g in set(ground['data']):
        g &= 0x1FFFFFFF
        if fg <= g < nxt:
            tiles.add(((g - fg) % cols, (g - fg) // cols))
    out = set()
    for tx, ty in tiles:
        t = im.crop((tx * T, ty * T, tx * T + T, ty * T + T))
        if min(p[3] for p in t.getdata()) == 255:
            out.add((tx, ty))
    return out


def is_grass(c):
    h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in c[:3]))
    return 0.17 <= h <= 0.36 and s > 0.18 and 0.18 < l < 0.75


def ground(im):
    """Todo verde dos tiles de chao vira a cor-chave GRASS_KEY: o shader do chao troca
    a chave pela textura continua (grass_texture.py), em coordenadas de mundo. Flores,
    terra, pedra e agua desses tiles ficam como estao."""
    im = im.copy()
    px = im.load()
    for tx, ty in ground_tiles(im):
        for y in range(ty * T, ty * T + T):
            for x in range(tx * T, tx * T + T):
                if is_grass(px[x, y]):
                    px[x, y] = GRASS_KEY + (255,)
    return im


def map_open_sides(rel, im):
    """(tx, ty) -> {(dx, dy): pixels k da borda (0..15) onde, na maioria dos usos do
    tile no mapa, o pixel vizinho do outro lado (qualquer camada fora o chão, qualquer
    tileset) é transparente: o objeto acaba ali, mesmo que no atlas continue."""
    if not os.path.exists(MAP):
        return {}
    d = json.load(open(MAP))
    ts = sorted(d['tilesets'], key=lambda t: t['firstgid'])
    name = os.path.basename(rel)
    mine = [t for t in ts if os.path.basename(t.get('image', '')) == name]
    if not mine:
        return {}
    alphas = []                                  # (firstgid, cols, alpha px)
    for t in ts:
        path = os.path.normpath(os.path.join(os.path.dirname(MAP), t['image']))
        if os.path.basename(path) == name:
            a = im.getchannel('A')
        elif os.path.exists(path):
            a = Image.open(path).convert('RGBA').getchannel('A')
        else:
            a = None
        alphas.append((t['firstgid'], a.width // T if a else 1, a.load() if a else None))

    def tile_of(g):
        for fg, cols, a in reversed(alphas):
            if g >= fg:
                return (g - fg) % cols, (g - fg) // cols, a
        return None
    fg = mine[0]['firstgid']
    nxt = min([t['firstgid'] for t in ts if t['firstgid'] > fg] or [1 << 30])
    W, H = d['width'], d['height']
    layers = []

    def walk(ls):
        for l in ls:
            if l['type'] == 'group':
                walk(l['layers'])
            elif l['type'] == 'tilelayer':
                layers.append(l)
    walk(d['layers'])
    upper = [l['data'] for l in layers[1:]]
    votes = {}
    for data in upper:
        for i, g in enumerate(data):
            g &= 0x1FFFFFFF
            if not (fg <= g < nxt):
                continue
            x, y = i % W, i // W
            tx, ty, _ = tile_of(g)
            v = votes.setdefault((tx, ty), {})
            for dx, dy in N4:
                nx, ny = x + dx, y + dy
                opaque = [0] * T
                if 0 <= nx < W and 0 <= ny < H:
                    for dd in upper:
                        ng = dd[ny * W + nx] & 0x1FFFFFFF
                        if not ng:
                            continue
                        ax, ay, a = tile_of(ng)
                        if a is None:
                            continue
                        for k in range(T):
                            # pixel do vizinho que encosta na borda (lado oposto dele)
                            px = ax * T + (0 if dx > 0 else T - 1 if dx < 0 else k)
                            py = ay * T + (0 if dy > 0 else T - 1 if dy < 0 else k)
                            if a[px, py] >= 200:
                                opaque[k] = 1
                c = v.setdefault((dx, dy), [[0, 0] for _ in range(T)])
                for k in range(T):
                    c[k][opaque[k]] += 1
    return {t: {side: {k for k in range(T) if c[k][0] > c[k][1]} for side, c in v.items()}
            for t, v in votes.items()}


def map_ground_tiles(rel, im):
    """Tiles deste atlas usados na camada de chão do mapa (a primeira camada)."""
    if not os.path.exists(MAP):
        return set()
    d = json.load(open(MAP))
    ts = sorted(d['tilesets'], key=lambda t: t['firstgid'])
    mine = [t for t in ts if os.path.basename(t.get('image', '')) == os.path.basename(rel)]
    if not mine:
        return set()
    fg = mine[0]['firstgid']
    nxt = min([t['firstgid'] for t in ts if t['firstgid'] > fg] or [1 << 30])
    cols = im.width // T
    layers = []

    def walk(ls):
        for l in ls:
            if l['type'] == 'group':
                walk(l['layers'])
            elif l['type'] == 'tilelayer':
                layers.append(l)
    walk(d['layers'])
    out = set()
    for g in set(layers[0]['data']):
        g &= 0x1FFFFFFF
        if fg <= g < nxt:
            out.add(((g - fg) % cols, (g - fg) // cols))
    return out


def apply(rel, im):
    cur = _apply(rel, im)
    if os.environ.get('CHIBI_STYLE') != 'flat':
        return cur
    p = FLAT_PROFILES.get(rel)
    if p is None:
        return cur
    # estilo flat só nos OBJETOS: chão (grama, caminhos, calçamento) fica como está
    keep = map_ground_tiles(rel, im)
    if p.get('ground'):
        cls = json.load(open(os.path.join(HERE, 'tile_classes.json')))['grass']['classes']
        keep |= ground_tiles(im) | {tuple(c) for k in ('water', 'water_edge', 'snow', 'grass', 'flowers')
                                    for c in cls[k]}
    objs = im.copy()
    for tx, ty in keep:
        objs.paste((0, 0, 0, 0), (tx * T, ty * T, tx * T + T, ty * T + T))
    st = flat(objs, **p)
    res = cur.copy()
    for ty in range(im.height // T):
        for tx in range(im.width // T):
            if (tx, ty) not in keep:
                box = (tx * T, ty * T, tx * T + T, ty * T + T)
                res.paste(st.crop(box), box[:2])
    return res


def _apply(rel, im):
    p = PROFILES.get(rel)
    if p is None:
        return im
    stylize_fn = stylize
    if p.get('outline'):
        p = dict(p, open_sides=map_open_sides(rel, im))
    if not p.get('ground'):
        return stylize_fn(im, **p)
    # grass.png: objetos estilizados; chao (opaco) e agua ficam fora do stylize
    gtiles = ground_tiles(im)
    cls = json.load(open(os.path.join(HERE, 'tile_classes.json')))['grass']['classes']
    skip = gtiles | {tuple(c) for k in ('water', 'water_edge', 'snow') for c in cls[k]}
    objs = im.copy()
    for tx, ty in skip:
        objs.paste((0, 0, 0, 0), (tx * T, ty * T, tx * T + T, ty * T + T))
    st = stylize_fn(objs, **p)
    res = im.copy()
    for ty in range(im.height // T):
        for tx in range(im.width // T):
            if (tx, ty) not in skip:
                box = (tx * T, ty * T, tx * T + T, ty * T + T)
                res.paste(st.crop(box), box[:2])
    return ground(res)
