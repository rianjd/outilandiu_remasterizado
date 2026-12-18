#!/usr/bin/env python3
"""Restyle dos tilesets do map1.tmj para o estilo do altar (terrain.png) + grama (grass.png).

Mantem EXATAMENTE as dimensoes e a grade de atlas (16px) de cada PNG, entao ids de tile,
colisoes e o TMJ continuam validos. Sempre le dos ORIGINAIS em
../outilandiu_tiles_original/ (idempotente: rodar de novo nao acumula efeito).

Pipeline por tileset (perfil em PROFILES):
  1. outline  : contornos pretos/quase pretos viram "sel-out" -- versao escura e quente da cor
                vizinha (o altar nao usa preto; borda = tom escuro do proprio material).
  2. grade    : gradacao por cor unica em OKLab -- levanta os pretos, limita o croma,
                puxa verdes para o verde-oliva da grama de referencia, sombras para o
                quente/arroxeado e luzes para o amarelado (luz de cima-esquerda, como o altar).
  3. remap    : regras por familia de material (ex.: pedra fria -> arenito quente).
  4. snap     : quantiza para a paleta mestre (paleta do altar + rampas geradas no mesmo
                espirito), para todo mundo falar a mesma "lingua" de cor.
  5. overrides: ajustes manuais por tile (tools/tiles/overrides.py).
  6. chibify  : estilo dos personagens -- poucos tons por objeto, contorno, grama lisa
                (tools/tiles/chibify.py; RESTYLE_NOCHIBI=1 pula).

Uso:
  python3 tools/tiles/restyle.py                # gera em /tmp/claude-1000/agents/tiles/out
  python3 tools/tiles/restyle.py --apply        # grava por cima dos PNGs do projeto
  python3 tools/tiles/restyle.py --only house   # um tileset so
"""
import argparse, colorsys, json, math, os, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
BACKUP = os.path.join(os.path.dirname(ROOT), 'outilandiu_tiles_original')
sys.path.insert(0, HERE)

# ----------------------------------------------------------------------------- cor

def _lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _gam(c):
    c = 12.92 * c if c <= 0.0031308 else 1.055 * (max(c, 0) ** (1 / 2.4)) - 0.055
    return max(0, min(255, int(round(c * 255))))


def to_oklab(rgb):
    r, g, b = (_lin(float(x)) for x in rgb)
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (math.copysign(abs(v) ** (1 / 3), v) for v in (l, m, s))
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def from_oklab(lab):
    L, a, b = lab
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (_gam(4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s),
            _gam(-1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s),
            _gam(-0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s))


def to_lch(rgb):
    L, a, b = to_oklab(rgb)
    return L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def from_lch(L, C, h):
    return from_oklab((L, C * math.cos(math.radians(h)), C * math.sin(math.radians(h))))


def hue_toward(h, target, t):
    d = (target - h + 540) % 360 - 180
    return (h + d * t) % 360


def hex2rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

# ----------------------------------------------------------------------------- paleta mestre

# Paleta extraida do altar (terrain.png) -- referencia de estilo.
REF_ALTAR = """83a448 d5c78e d2cd87 99876e f1eee9 846851 2e8049 83883c d0c289 c7c282 6d7271
867673 b0a67b cdbe7a 8bac50 ab9e80 6f726a 7d7669 91af55 6c6168 626b3b 8cb541 e8de9c a0b74f
50555c 8d8579 566165 b3ad6e 6f695f 5e6f56 399557 c3ba8b 59606c b8b17e 807777 a89b92 a29c70
b0a88a 736b6a 696d2f""".split()

# Tons dominantes da grama/agua de grass.png (chao de referencia em volta do altar).
REF_GROUND = """809d49 669344 53786f 466e70 366365 d0e3e8 e6f2f5""".split()

# Rampas geradas no mesmo espirito (hue-shift: sombra quente/roxa, luz amarelada;
# croma moderado). (nome, hue OKLCh, croma max, n passos)
RAMPS = [
    ('folha',   128, 0.115, 8),   # verdes de copa (oliva -> amarelo-verde)
    ('pinho',   155, 0.080, 7),   # verde azulado de pinheiro
    ('madeira',  55, 0.075, 8),   # madeira/tronco
    ('arenito',  85, 0.060, 7),   # pedra quente (altar)
    ('pedra',    75, 0.018, 8),   # cinza quente
    ('ardosia', 250, 0.030, 7),   # telhado cinza-azulado
    ('ameixa',  315, 0.060, 7),   # telhado roxo
    ('teal',    200, 0.060, 7),   # telhado/agua teal
    ('tijolo',   35, 0.090, 7),   # telha/tijolo avermelhado
    ('ouro',     90, 0.110, 6),   # dourado / feno
    ('neve',    235, 0.025, 6),   # neve (claro azulado)
    ('flor_verm', 20, 0.150, 4),
    ('flor_azul', 260, 0.110, 4),
    ('flor_rosa', 350, 0.120, 4),
    ('fogo',     60, 0.150, 4),
]


def ramp(h, cmax, n):
    out = []
    for i in range(n):
        t = i / (n - 1)                      # 0 escuro -> 1 claro
        L = 0.22 + 0.74 * t
        C = cmax * (0.55 + 0.45 * math.sin(math.pi * min(1, t * 1.15)))
        hh = h + (-18 * (1 - t) + 14 * t) * (1 if 30 < h < 200 else 0.5)  # escuro->quente/roxo, claro->amarelo
        if 200 <= h <= 320:
            hh = h - 8 * (1 - t)
        out.append(from_lch(L, C * (0.6 if t > 0.92 else 1), hh))
    return out


def ground_palette(n=72):
    """Cores do chao de referencia (grama/flores/agua de grass.png + altar), median-cut."""
    src = os.path.join(BACKUP, 'images/TilesetGrass/grass.png')
    if not os.path.exists(src):
        src = os.path.join(ROOT, 'images/TilesetGrass/grass.png')
    g = Image.open(src).convert('RGB')
    cls = json.load(open(os.path.join(HERE, 'tile_classes.json')))['grass']['classes']
    tiles = [tuple(c) for k in ('grass', 'flowers', 'water', 'water_edge') for c in cls[k]]
    t = Image.open(os.path.join(BACKUP if os.path.isdir(BACKUP) else ROOT, 'images/terrain.png')).convert('RGB')
    sheet = Image.new('RGB', (16 * len(tiles) + t.width, max(16, t.height)), (131, 164, 72))
    for i, (x, y) in enumerate(tiles):
        sheet.paste(g.crop((x * 16, y * 16, x * 16 + 16, y * 16 + 16)), (i * 16, 0))
    sheet.paste(t, (16 * len(tiles), 0))
    q = sheet.quantize(n, method=Image.Quantize.MEDIANCUT)
    p = q.getpalette()[:3 * n]
    return [tuple(p[i:i + 3]) for i in range(0, len(p), 3)]


def master_palette():
    cols = [hex2rgb(c) for c in REF_ALTAR + REF_GROUND] + ground_palette()
    for _, h, c, n in RAMPS:
        cols += ramp(h, c, n + 4)
    # dedupe
    seen, out = set(), []
    for c in cols:
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out

# ----------------------------------------------------------------------------- etapas


def grade(rgb, p):
    """Gradacao de uma cor (perfil p)."""
    L, C, h = to_lch(rgb)
    # levanta pretos / comprime contraste para a faixa do altar
    if L < 0.42:                               # levanta so as sombras (sem lavar os meios-tons)
        L += p['lmin'] * ((0.42 - L) / 0.42) ** 1.3
    L = min(L * p.get('lmul', 1.0), p['lmax'])
    # croma
    C = min(C * p['chroma'], p['cmax'])
    # verdes -> verde-oliva da grama
    if 95 <= h <= 175 and C > 0.02:
        h = hue_toward(h, p.get('green_hue', 128), p.get('green_pull', 0.5))
    # sombras quentes (puxa pra marrom-arroxeado), luzes amarelas
    if L < 0.45:
        sw = p.get('shadow_warm', 0.15) * (0.3 if 95 <= h <= 175 else 1.0)   # verdes: pouco (senao acinzenta)
        h = hue_toward(h, 40, sw * (0.45 - L) / 0.45 * (C > 0.015))
    elif L > 0.75 and C > 0.03:
        h = hue_toward(h, 100, p.get('light_yellow', 0.1))
    # temperatura geral (+ = quente)
    a, b = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
    a += p.get('warm', 0) * 0.5
    b += p.get('warm', 0)
    C, h = math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360
    return from_lch(L, C, h)


def soften_outlines(im, p):
    """Pixels quase pretos -> tom escuro do material vizinho (sel-out)."""
    thr = p.get('outline_v', 0.16)
    if thr <= 0:
        return im
    W, H = im.size
    src = im.load()
    out = im.copy()
    dst = out.load()
    for y in range(H):
        for x in range(W):
            r, g, b, a = src[x, y]
            if a < 128 or max(r, g, b) > thr * 255:
                continue
            # vizinhos opacos e nao escuros, raio 2
            acc = {}
            edge = False
            dark_n = 0
            for dy in (-2, -1, 0, 1, 2):
                for dx in (-2, -1, 0, 1, 2):
                    xx, yy = x + dx, y + dy
                    if not (0 <= xx < W and 0 <= yy < H):
                        continue
                    q = src[xx, yy]
                    if q[3] < 128:
                        if abs(dx) <= 1 and abs(dy) <= 1:
                            edge = True
                        continue
                    if abs(dx) <= 1 and abs(dy) <= 1 and max(q[:3]) <= thr * 255:
                        dark_n += 1
                    if max(q[:3]) > thr * 255 + 10:
                        w = 3 if abs(dx) <= 1 and abs(dy) <= 1 else 1
                        acc[q[:3]] = acc.get(q[:3], 0) + w
            if dark_n >= 6 and not edge:
                # area escura cheia (interior de janela, porta, sombra funda): fica escura,
                # so troca o preto chapado por um roxo-azulado bem escuro
                c = from_lch(0.20 + 0.012 * (9 - dark_n), 0.025, 300)
            elif not acc:
                c = p.get('outline_fallback', (52, 40, 44))
            else:
                base = max(acc, key=acc.get)
                L, C, h = to_lch(base)
                k = p.get('outline_edge_L', 0.30) if edge else p.get('outline_in_L', 0.36)
                # sempre mais escuro que o material (le como linha), mas nunca preto chapado
                if edge:   # silhueta: tom escuro do material (sel-out)
                    L = max(0.17, min(L * 0.62, L - 0.12, k))
                else:      # linha interna (tabua, telha, janela): mantem contraste forte
                    L = max(0.11, min(L * 0.5, L - 0.16, k))
                h = hue_toward(h, 30, 0.35)          # contorno levemente quente/arroxeado
                c = from_lch(L, min(C * 0.9 + 0.02, 0.07), h)
            dst[x, y] = c + (a,)
    return out


def nearest(c, pal_lab, w_hue=2.0):
    L, a, b = to_oklab(c)
    best, bd = None, 1e9
    for pc, (pL, pa, pb) in pal_lab:
        d = (L - pL) ** 2 + w_hue * ((a - pa) ** 2 + (b - pb) ** 2)
        if d < bd:
            bd, best = d, pc
    return best


def map_colors(im, fn):
    """Aplica fn(rgb)->rgb por cor unica (rapido) preservando alfa."""
    cache = {}
    data = []
    for px in im.getdata():
        if px[3] == 0:
            data.append(px)
            continue
        k = px[:3]
        if k not in cache:
            cache[k] = fn(k)
        data.append(cache[k] + (px[3],))
    out = Image.new('RGBA', im.size)
    out.putdata(data)
    return out

# ----------------------------------------------------------------------------- perfis

BASE = dict(lmin=0.10, lmax=1.0, chroma=0.95, cmax=0.16, green_hue=128, green_pull=0.45,
            shadow_warm=0.20, light_yellow=0.12, warm=0.004, outline_v=0.16, snap=True)

PROFILES = {
    # referencia: so suaviza contornos pretos de objetos e deixa o chao intacto
    'images/terrain.png': None,
    'images/TilesetGrass/grass.png': dict(BASE, lmin=0.0, lmax=1.0, chroma=1.0, cmax=1.0,
                                          green_pull=0.0, shadow_warm=0.0, light_yellow=0.0,
                                          warm=0.0, outline_v=0.12, snap=False,
                                          only_tiles='grass_objects', teal_calm=True,
                                          dirt_sand=True),
    'images/house.png': dict(BASE, chroma=0.85, cmax=0.10, cool_snow=True, snow_L=0.88),
    'images/snow_houses.png': dict(BASE, chroma=0.85, cmax=0.10, light_yellow=0.0, warm=-0.002,
                                   cool_snow=True),
    'images/TilesetGrass/magecity.png': dict(BASE, chroma=0.95, cmax=0.15, stone_warm=True),
    # arvores ja sao da mesma familia da grama: sem snap (a paleta achata as copas)
    'images/tiletree.png': dict(BASE, chroma=1.0, cmax=0.2, green_pull=0.2, snap=False),
    'images/tree.png': dict(BASE, chroma=0.8, cmax=0.13, green_hue=142, green_pull=0.55, lmax=0.96,
                            lmul=0.9, outline_edge_L=0.25),
    'images/dungeontileset.png': dict(BASE, chroma=0.85, cmax=0.12, outline_v=0.10),
}


def stone_warm(rgb):
    """Pedra fria/cinza (calcamento branco) -> arenito/cinza quente do altar."""
    L, C, h = to_lch(rgb)
    if C < 0.035 and L > 0.45:
        return from_lch(L * 0.93, 0.03 + 0.02 * (L - 0.45), 88)
    return rgb


def cool_snow(rgb, lthr=0.70):
    """Branco/cinza claro (neve nos telhados) -> branco azulado da neve do chao."""
    L, C, h = to_lch(rgb)
    if C < 0.045 and L > lthr:
        return from_lch(L, 0.010 + 0.02 * (1 - L), 235)
    return rgb


def teal_calm(rgb):
    """Teal saturado (lago congelado) -> familia da agua principal, um pouco mais clara."""
    L, C, h = to_lch(rgb)
    if 160 <= h <= 215 and C > 0.075:
        return from_lch(min(L * 1.04, 0.9), 0.062, hue_toward(h, 192, 0.5))
    return rgb


def dirt_sand(rgb):
    """Terra laranja saturada (trilhas/canteiros) -> terra/areia do altar."""
    L, C, h = to_lch(rgb)
    if 45 <= h <= 80 and C > 0.065 and L > 0.55:
        return from_lch(L * 0.97, C * 0.8, hue_toward(h, 84, 0.75))
    return rgb


def grass_object_tiles(im):
    """Em grass.png so mexe em tiles de objeto (casas/props): tiles com transparencia
    ou fora das areas de chao. Retorna set de (col,row)."""
    cls = json.load(open(os.path.join(HERE, 'tile_classes.json')))['grass']['classes']
    ground = set()
    for k in ('water', 'water_edge', 'grass', 'flowers', 'snow'):
        ground |= {tuple(c) for c in cls[k]}
    W, H = im.size
    out = set()
    for ty in range(H // 16):
        for tx in range(W // 16):
            if (tx, ty) in ground:
                continue
            t = im.crop((tx * 16, ty * 16, tx * 16 + 16, ty * 16 + 16))
            al = [p[3] for p in t.getdata()]
            if max(al) > 0:
                out.add((tx, ty))
    return out


def process(rel, pal_lab):
    p = PROFILES[rel]
    src = os.path.join(BACKUP, rel)
    if not os.path.exists(src):
        src = os.path.join(ROOT, rel)
    orig = Image.open(src).convert('RGBA')
    if p is None:
        return orig
    # colorkey preto (tilesets com transparentcolor #000000 no TMJ): preserva o preto chave
    key_black = rel != 'images/terrain.png'
    im = orig
    if key_black:
        data = [(0, 0, 0, 0) if px[:3] == (0, 0, 0) else px for px in im.getdata()]
        im = Image.new('RGBA', im.size)
        im.putdata(data)
    im = soften_outlines(im, p)

    def fn(c):
        if p.get('stone_warm'):
            c = stone_warm(c)
        c = grade(c, p)
        if p.get('cool_snow'):
            c = cool_snow(c, p.get('snow_L', 0.70))
        if p.get('snap') and not os.environ.get('RESTYLE_NOSNAP'):
            c = nearest(c, pal_lab)
        if c == (0, 0, 0):
            c = (1, 1, 1)
        return c
    im = map_colors(im, fn)
    # restaura alfa/pixels-chave originais
    if key_black:
        od, nd = orig.getdata(), im.getdata()
        im.putdata([o if (o[:3] == (0, 0, 0) and o[3] > 0) or o[3] == 0 else n for o, n in zip(od, nd)])
    if p.get('only_tiles') == 'grass_objects':
        keep = grass_object_tiles(orig)
        res = orig.copy()
        for tx, ty in keep:
            box = (tx * 16, ty * 16, tx * 16 + 16, ty * 16 + 16)
            res.paste(im.crop(box), box[:2])
        im = res
    if p.get('teal_calm'):
        im = map_colors(im, teal_calm)
    if p.get('dirt_sand'):
        im = map_colors(im, dirt_sand)
    try:
        import overrides
        im = overrides.apply(rel, im, orig)
    except ImportError:
        pass
    # etapa final: estilo dos personagens (poucos tons, contorno, grama lisa)
    if not os.environ.get('RESTYLE_NOCHIBI'):
        import chibify
        im = chibify.apply(rel, im)
    assert im.size == orig.size
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--out', default='/tmp/claude-1000/agents/tiles/out')
    ap.add_argument('--only')
    a = ap.parse_args()
    pal = master_palette()
    pal_lab = [(c, to_oklab(c)) for c in pal]
    print('paleta mestre:', len(pal), 'cores')
    for rel in PROFILES:
        if a.only and a.only not in rel:
            continue
        if PROFILES[rel] is None:      # referencia (altar): nao reescreve
            continue
        im = process(rel, pal_lab)
        dst = os.path.join(ROOT if a.apply else a.out, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        im.save(dst, optimize=True)
        print('ok', rel, '->', dst)
    # amostra da paleta
    sw = Image.new('RGB', (16 * 16, 16 * ((len(pal) + 15) // 16)))
    for i, c in enumerate(pal):
        sw.paste(c, ((i % 16) * 16, (i // 16) * 16, (i % 16) * 16 + 16, (i // 16) * 16 + 16))
    sw.save(os.path.join(a.out if not a.apply else HERE, 'palette.png'))


if __name__ == '__main__':
    main()
