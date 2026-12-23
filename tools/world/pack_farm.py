"""Arte da fazenda e placas de construção, no estilo do pack: SEM contorno,
cores chapadas, luz de cima-esquerda (docs/ARTE.md). Gera:
  images/farm/soil, seed, sprout (32x32), young, wheat (32x40)  {1..3}
  images/farm/tuft_n/s/w/e.png  (borda de grama por lado do campo, FarmPlot)
  images/pack/farm.png + farm.json  (cerca, porteira, espantalho, feno, placas)
Rodar: .venv/bin/python tools/world/pack_farm.py"""
import json
import math
import random
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
# paleta tirada do pack (houses.png / Grass.png): só estes tons
GRASS = [(90, 123, 80), (118, 143, 93), (150, 158, 96)]
SOIL = [(72, 52, 58), (96, 70, 70), (122, 92, 80), (146, 116, 96)]
GREEN = [(67, 103, 77), (86, 128, 90), (118, 155, 100), (150, 176, 112)]
WHEAT = [(110, 86, 52), (145, 124, 68), (167, 150, 90), (190, 176, 118)]
WOOD = [(70, 50, 62), (96, 72, 80), (130, 104, 96), (160, 136, 112)]
GOLD = [(122, 104, 40), (150, 131, 37), (180, 160, 82), (210, 194, 128)]
STEM = [(96, 108, 48), (128, 136, 58), (160, 160, 84)]
CLOTH3 = [(122, 64, 62), (150, 84, 76), (178, 112, 96)]
HAT = [(150, 131, 37), (180, 160, 82), (204, 186, 120)]
SHADOW = (90, 123, 80, 170)                            # sombra = grama escura
RED = [(77, 38, 38), (108, 58, 55), (138, 80, 74), (164, 106, 92)]
TEAL = [(44, 58, 60), (55, 80, 79), (68, 101, 92), (88, 125, 106)]
IRON = [(66, 72, 84), (92, 98, 110)]
CLOTH = (189, 177, 138)
GRAIN = random.Random(5)

def px(im, x, y, c):
    if 0 <= x < im.width and 0 <= y < im.height:
        im.putpixel((x, y), tuple(c[:3]) + (255,) if len(c) == 3 else tuple(c))


def pn(x, y, seed, period=32):
    # ruído periódico em x (emenda com o vizinho): soma de senos
    r = random.Random(seed)
    v = 0.0
    for k in (1, 2, 3, 5):
        a, b = r.uniform(0, 6.28), r.uniform(0, 6.28)
        v += math.sin(2 * math.pi * k * x / period + a + y * r.uniform(0.3, 0.9)) * math.cos(y * r.uniform(0.2, 0.7) + b) / k
    return v

def soil(seed):
    """32x32: sulcos ondulados e irregulares, manchas de tom como a grama do pack,
    torrões com luz em cima e sombra embaixo. Emenda nas laterais."""
    r = random.Random(seed)
    im = Image.new("RGBA", (32, 32))
    for x in range(32):
        # deslocamento da crista por coluna (onda suave, periódica)
        off = [round(0.9 * pn(x, row * 7, seed * 13 + row)) for row in range(4)]
        for y in range(32):
            row, yy = divmod(y, 8)
            yy = (yy - off[row]) % 8
            c = {0: 1, 1: 3, 2: 2, 3: 2, 4: 2, 5: 1, 6: 0, 7: 0}[yy]
            # manchas: dither de borda irregular como o Grass.png
            n = pn(x, y * 0.9, seed * 7 + 99) + r.uniform(-0.35, 0.35)
            if c in (2,) and n > 0.75:
                c = 1
            elif c == 1 and n < -0.75:
                c = 2
            px(im, x, y, SOIL[c])
    # torrões: 2x1 / 2x2 com luz em cima e sombra embaixo
    for _ in range(5):
        x, row = r.randrange(0, 31), r.randrange(4)
        y = row * 8 + r.choice((2, 3, 4))
        w = r.choice((1, 2, 2))
        for i in range(w):
            px(im, (x + i) % 32, y, SOIL[3])
            px(im, (x + i) % 32, y + 1, SOIL[2])
            px(im, (x + i) % 32, y + 2, SOIL[0])
    # pedrinhas raras (tom claro do pack)
    for _ in range(2):
        x, y = r.randrange(32), r.randrange(32)
        px(im, x, y, (160, 150, 128)); px(im, x, (y + 1) % 32, SOIL[1])
    return im

def seeds(seed):
    im = soil(seed)
    r = random.Random(seed + 3)
    for row in range(4):
        for x in range(1, 32, 5):
            xx, y = (x + r.randint(0, 2)) % 32, row * 8 + 4 + r.randint(0, 1)
            px(im, xx, y, (214, 196, 140)); px(im, xx, y + 1, SOIL[0])
    return im

def plants(seed, stage):
    """Touceiras na crista de cada sulco: base escura que toca a terra, folhas
    caídas no chão, caules mais escuros embaixo e claros em cima, espigas curvas."""
    base = soil(seed)
    im = Image.new("RGBA", (32, 40))
    im.paste(base, (0, 8))
    r = random.Random(seed + 11 * stage)
    for row in range(4):
        ground = 8 + row * 8 + 5
        x = r.randint(0, 2)
        while x < 32:
            # sombra da touceira no chão
            for dx in (-2, -1, 0, 1, 2, 3):
                px(im, (x + dx) % 32, ground + 1, SOIL[0])
            for dx in (0, 1):
                px(im, (x + dx) % 32, ground + 2, SOIL[0])
            if stage == 1:
                h = r.randint(2, 3)
                for k in range(h):
                    px(im, x % 32, ground - k, GREEN[1] if k == 0 else GREEN[2 if k < h - 1 else 3])
                px(im, (x - 1) % 32, ground - h + 1, GREEN[2]); px(im, (x + 1) % 32, ground - h + 2, GREEN[1])
                x += r.randint(3, 5)
                continue
            n = r.randint(2, 3)        # caules por touceira
            lean = 1 if r.random() < 0.7 else 0   # vento comum
            for s in range(n):
                sx0 = x + s
                h = (r.randint(8, 10) if stage == 3 else r.randint(5, 7)) - s % 2
                for k in range(h):
                    sx = sx0 + (lean if k > h * 0.6 else 0)
                    if stage == 3:
                        col = STEM[0] if k < 3 else (STEM[1] if k < h - 3 else STEM[2])
                    else:
                        col = GREEN[0] if k < 2 else (GREEN[1] if k < h - 2 else GREEN[2])
                    px(im, sx % 32, ground - k, col)
                tx, ty = (sx0 + lean) % 32, ground - h
                if stage == 3:
                    for k in range(4):   # espiga curva para o lado do vento
                        ex = (tx + (1 if k >= 2 else 0)) % 32
                        px(im, ex, ty - k + (1 if k == 3 else 0), GOLD[3] if k == 3 else GOLD[2])
                        if k < 3:
                            px(im, (ex - 1) % 32, ty - k, GOLD[1] if k else GOLD[0])
                else:
                    for k in range(2):
                        px(im, tx, ty - k, GREEN[3])
            # folhas caídas na base (ligam a planta ao chão)
            px(im, (x - 1) % 32, ground, (STEM if stage == 3 else GREEN)[1])
            px(im, (x - 2) % 32, ground + 1, (STEM if stage == 3 else GREEN)[0])
            px(im, (x + n) % 32, ground - 1, (STEM if stage == 3 else GREEN)[1])
            px(im, (x + n + 1) % 32, ground, (STEM if stage == 3 else GREEN)[0])
            x += n + r.randint(2, 4)
    return im

def edge(w, h, seed, horizontal, top=True):
    """Borda: a grama (tom do chão) avança sobre a terra em dentes irregulares,
    como as manchas do pack; sem linha escura. Na borda de cima a grama faz
    sombra na terra (luz de cima)."""
    r = random.Random(seed)
    im = Image.new("RGBA", (w, h))
    L = w if horizontal else h
    for i in range(L):
        d = 2 + round(1.6 * pn(i, 3, seed)) + (2 if r.random() < 0.15 else 0)
        d = max(1, d)
        for k in range(d):
            x, y = (i, k) if horizontal else (k, i)
            px(im, x, y, GRASS[1] if k < d - 1 or r.random() < 0.5 else GRASS[2])
        if horizontal and top:
            px(im, i, d, SOIL[0])
    return im


def sprout(seed):
    """Broto 32x32 (o canteiro inteiro, sem os 8 px de cima)."""
    return plants(seed, 1).crop((0, 8, 32, 40))


def young(seed):
    return plants(seed, 2)


def wheat(seed):
    """Trigo maduro: 32x40 (passa 8 px para cima do canteiro; base = embaixo)."""
    return plants(seed, 3)


def tuft(side):
    """Borda do campo por lado (n/s/w/e): FarmPlot centraliza na linha da borda,
    então a metade de fora é vazia e os dentes de grama entram na terra."""
    horizontal = side in "ns"
    e = edge(32, 4, {"n": 1, "s": 3, "w": 2, "e": 4}[side], horizontal, side == "n") if horizontal \
        else edge(4, 32, {"w": 2, "e": 4}[side], False)
    im = Image.new("RGBA", (32, 8) if horizontal else (8, 32))
    if side == "n":
        im.alpha_composite(e, (0, 4))
    elif side == "s":
        im.alpha_composite(e.transpose(Image.FLIP_TOP_BOTTOM), (0, 0))
    elif side == "w":
        im.alpha_composite(e, (4, 0))
    else:
        im.alpha_composite(e.transpose(Image.FLIP_LEFT_RIGHT), (0, 0))
    return im


def plank(im, x0, y0, w, h, horizontal=True):
    """Tábua sem contorno: luz em cima/esquerda, sombra embaixo/direita."""
    for y in range(h):
        for x in range(w):
            if horizontal:
                c = WOOD[3] if y == 0 else WOOD[1] if y == h - 1 else WOOD[2]
            else:
                c = WOOD[3] if x == 0 else WOOD[1] if x == w - 1 else WOOD[2]
            if c == WOOD[2] and GRAIN.random() < 0.18:
                c = WOOD[1]
            px(im, x0 + x, y0 + y, c)


def post3(im, x, y, h):
    for k in range(h):
        for i in range(3):
            px(im, x + i, y - k, WOOD[2] if i == 0 else (WOOD[1] if i == 1 else WOOD[0]))
    px(im, x, y - h, WOOD[3]); px(im, x + 1, y - h, WOOD[2])
    # tufo no pé
    for i in (-1, 0, 2, 3):
        px(im, x + i, y, GRASS[1]); px(im, x + i, y - 1 if i in (0, 2) else y, GRASS[2])


def post(im, x0, y0, h):
    """Mourão (3 px, sem contorno) com tufo no pé; y0 = topo."""
    post3(im, x0 + 1, y0 + h - 1, h - 1)


def rails(im, x0, x1):
    for rail in (6, 12):
        for x in range(x0, x1):
            px(im, x, rail, WOOD[3]); px(im, x, rail + 1, WOOD[2]); px(im, x, rail + 2, WOOD[0])


def fence_h():
    """Cerca de frente: 32x22, mourão só à esquerda (o seguinte fecha)."""
    im = Image.new("RGBA", (32, 22), (0, 0, 0, 0))
    rails(im, 1, 32)
    post(im, 0, 2, 19)
    return im


def fence_v():
    """Cerca de lado (vai para baixo): 10x36, mourão em cima e embaixo."""
    im = Image.new("RGBA", (10, 36), (0, 0, 0, 0))
    for y in range(4, 34):
        px(im, 4, y, WOOD[3]); px(im, 5, y, WOOD[2]); px(im, 6, y, WOOD[0])
    post(im, 3, 0, 12)
    post(im, 3, 22, 13)
    return im


def lone_post():
    im = Image.new("RGBA", (6, 22), (0, 0, 0, 0))
    post(im, 0, 2, 19)
    return im


def gate():
    """Porteira aberta (só os mourões e a tábua encostada)."""
    im = Image.new("RGBA", (34, 22), (0, 0, 0, 0))
    post(im, 0, 2, 19)
    post(im, 29, 2, 19)
    plank(im, 5, 14, 8, 3)
    return im


# ─── palha: a mesma dos telhados (pontas do salgueiro do pack, pack_modelos.feixes) ───
PALHA = [(110, 86, 52), (145, 124, 68), (167, 150, 90), (190, 176, 118)]
CORDA = [(99, 66, 56), (133, 101, 85), (180, 159, 125)]
SACO = [(133, 101, 85), (160, 144, 114), (189, 177, 138), (206, 194, 156)]
# pegada de sempre: o desenho pode passar dela; a cerca lateral corre 2 tiles para o fundo; porteira aberta não barra
FOOT = {"hay": [30, 6], "scarecrow": [24, 6], "fence_v": [10, 28], "gate": [0, 0]}
_pontas = None


def tuft_tips():
    """palha de 14 px de alto: nível por pixel, None no vão entre as pontas"""
    global _pontas
    if _pontas is None:
        import pack_modelos as M
        t = M.material("cortina")
        _pontas = [[None if v == M.VAZIO else int(v) for v in row] for row in t[-24:-10]]
    return _pontas


def straw(im, x, y, v, seed, light=0):
    """um pixel de palha; v = px desde o alto do monte (as fiadas acompanham a forma)"""
    t = tuft_tips()
    k, v = divmod(v, 7)                                   # a fiada de cima faz sombra no alto da de baixo
    n = t[(k % 2) * 7 + v][(x + seed * 17 + k * 23) % len(t[0])]
    px(im, x, y, PALHA[max(0, min(3, (0 if n is None else n) + 1 - (v == 0) + light))])


def fringe(im, x0, x1, y, seed, longest=6):
    """pontas soltas caindo da linha y; fio mais comprido aqui e ali"""
    r = random.Random(seed)
    x = x0
    while x < x1:
        w, h = r.choice((1, 2, 2, 3)), r.choice((1, 2, 3, 3, 4, longest))
        for i in range(w):
            for k in range(h - (i != w // 2) * r.randint(0, 2)):
                if x + i < x1:
                    px(im, x + i, y + k, PALHA[(2 if i == 0 else 1) - (k > h - 2)])
        x += w + (r.random() < .35)


def spikes(im, pts, seed):
    """fios espetados para fora da silhueta: (x, y, dx, dy)"""
    r = random.Random(seed)
    for x, y, dx, dy in pts:
        n = r.randint(2, 5)
        for k in range(n):
            px(im, round(x + dx * k), round(y + dy * k), PALHA[3 if k == n - 1 else 2])


def hay_pile(w, h, seed, flat=0):
    """monte solto w x h (mais a folga dos fios): topo ondulado, fiadas que descem com a
    forma, fios para fora. flat = quanto do topo é chato (0 a 1)."""
    r = random.Random(seed)
    im = Image.new("RGBA", (w + 8, h + 12))
    a, b = r.uniform(0, 6), r.uniform(0, 6)
    top = []
    for i in range(w):
        q = abs(i - (w - 1) / 2) / (w / 2)
        q = max(0, (q - flat) / (1 - flat))
        z = (1 - q ** 2.2) * h + 1.6 * math.sin(i * .55 + a) + 1.2 * math.sin(i * 1.3 + b)
        top.append(max(2, min(h + 2, round(z))))
    for i, z in enumerate(top):
        for k in range(z):
            y = 4 + h + 2 - z + k
            luz = (k < 3) + (k < z * .3 and i < w * .55) - (i > w * .78) - (z - k < 4)
            straw(im, 4 + i, y, k + round(2 * math.sin(i * .4 + b)) + 2, seed, luz)
    pts = []
    for i in range(1, w - 1, 3):
        s = (i - w / 2) / (w / 2)
        if r.random() < .75:
            pts.append((4 + i, 4 + h + 1 - top[i], s * .9 + r.uniform(-.3, .3), -(1 - abs(s)) - .15))
    spikes(im, pts, seed)
    return im


def hay():
    """Fardo: bloco de palha com duas cordas, topo claro, fiadas na frente e pontas soltas."""
    im = Image.new("RGBA", (36, 28))
    for x in range(4, 36):                                # sombra no chão, para a direita
        for y in (24, 25, 26):
            if x + (26 - y) > 5 and x < 34 + (y == 25):
                px(im, x, y, SHADOW)
    r = random.Random(3)
    for x in range(3, 33):
        borda = r.choice((0, 0, 1))
        for y in range(3 + borda, 25):
            if y < 10:                                    # face de cima: palha deitada
                px(im, x, y, PALHA[2 if ((x + y * 5) // 4 + y) % 3 == 0 else 3])
            else:
                straw(im, x, y, y - 10, 2, (y < 12) - (x > 28) - (y > 21))
    for c in (10, 24):                                    # cordas, apertando a palha
        for y in range(3, 24):
            px(im, c, y, CORDA[2 if y < 10 else 1]); px(im, c + 1, y, CORDA[1 if y < 10 else 0])
            if y >= 10:
                px(im, c + 2, y, PALHA[0]); px(im, c - 1, y, PALHA[1])
    fringe(im, 3, 33, 24, 8, 3)
    spikes(im, [(3, 14, -1, .3), (3, 20, -1, .5), (32, 12, 1, .2), (32, 18, 1, .5), (7, 4, -.5, -1), (18, 4, .4, -1), (29, 4, .7, -1)], 5)
    return im


def loose_hay():
    """Monte solto no chão."""
    m = hay_pile(38, 20, 4)
    im = Image.new("RGBA", (m.width + 4, m.height + 2))
    for y in range(4):
        for x in range(6 - y, 46 - abs(y - 1)):
            px(im, x, 24 + y, SHADOW)
    im.alpha_composite(m)
    fringe(im, 5, 41, 25, 12, 3)
    return im


def scarecrow():
    """Espantalho: cabeça e túnica do molde humano (dude_tunica) em pano de saco e camisa
    velha, braços na travessa, chapéu do mago em palha com a aba caída."""
    im = Image.new("RGBA", (38, 52))
    dude = Image.open(ROOT / "images/sprites/dude_tunica.png").convert("RGBA").crop((0, 0, 80, 79))
    dude = dude.crop(dude.getbbox())
    hat = Image.open(ROOT / "images/items/equip/chapeu_mago.png").convert("RGBA")
    lum = lambda c: c[0] * .3 + c[1] * .59 + c[2] * .11
    for x in range(12, 32):                               # sombra e mastro
        for y in (43, 44):
            px(im, x + (y == 43), y, SHADOW)
    for y in range(20, 44):
        for i in range(3):
            px(im, 18 + i, y, WOOD[2 - i] if y % 9 else WOOD[1])
    droop = lambda x: 21 + round(max(0, abs(x - 19) - 6) * .14) + (x < 19)      # travessa caída de um lado
    for x in range(1, 37):
        y = droop(x)
        px(im, x, y, WOOD[3]); px(im, x, y + 1, WOOD[2]); px(im, x, y + 2, WOOD[0])
    r = random.Random(6)
    for x in list(range(5, 14)) + list(range(25, 34)):    # mangas: pano pendurado na travessa
        d = min(abs(x - 14), abs(x - 24))
        y0, h = droop(x) - 2, 8 - d // 3 + (r.random() < .3) - (r.random() < .3)
        for k in range(h):
            c = CLOTH3[2] if k < 2 else CLOTH3[1] if k < h - 2 else CLOTH3[0]
            if x % 4 == 1 and k > 1:                      # dobra
                c = CLOTH3[0]
            px(im, x, y0 + k, c)
    for lado, x0 in ((-1, 5), (1, 33)):                   # punhos de palha
        for i, (dx, dy, n) in enumerate(((1, -.5, 4), (1, 0, 5), (1, .5, 5), (.6, 1, 5), (.2, 1, 4))):
            for k in range(n):
                px(im, round(x0 + lado * dx * k), round(droop(x0) + 1 + dy * k), PALHA[3 if k == n - 1 else 1 + (i % 2)])
    fringe(im, 13, 26, 35, 4, 5)                          # palha saindo da barra
    ragged = [35 + v for v in (1, 2, 0, 1, 3, 2, 0, 1, 2, 3, 1, 0, 2, 1)]
    for y in range(13, dude.height):                      # túnica
        for x in range(1, dude.width - 1):
            p = dude.getpixel((x, y))
            if p[3] < 200 or not (p[1] > p[0] or (p[0] - p[2] > 60 and p[1] < 160)):
                continue
            Y, X = 18 + (y - 13), 12 + x
            c = CLOTH3[0 if lum(p) < 74 else 1 if lum(p) < 86 else 2] if p[1] > p[0] else CORDA[1 if lum(p) > 110 else 0]
            if Y < 33 and 12 < X < 26:
                px(im, X, Y, c)
    for x in range(13, 26):                               # barra comprida e rasgada
        for y in range(31, ragged[x - 13] + 1):
            px(im, x, y, CLOTH3[0 if x in (16, 21, 25) or y == ragged[x - 13] else 2 if x < 16 else 1])
    for y in range(26, 31):                               # remendo costurado
        for x in range(20, 25):
            px(im, x, y, SACO[2] if y == 26 or x == 20 else SACO[1])
    for x, y in ((19, 27), (19, 29), (25, 28), (21, 31), (23, 31), (22, 25)):
        px(im, x, y, SACO[3])
    head = Image.new("RGBA", im.size)                     # cabeça: a do molde, em pano de saco
    for y in range(3, 14):
        for x in range(dude.width):
            p = dude.getpixel((x, y))
            if p[3] < 200 or p[1] > p[0]:
                continue
            c = SACO[1] if x > 9 or y > 11 else SACO[3] if x < 5 and y < 9 else SACO[2]
            px(head, 12 + x, 6 + y, SACO[1] if (x * 2 + y * 3) % 11 == 0 else c)
    for x, y in ((15, 13), (21, 13)):                     # olhos: botões
        for i, j in ((0, 0), (1, 0), (0, 1), (1, 1)):
            px(head, x + i, y + j, (99, 66, 56) if i + j == 2 else (58, 40, 34))
    for x in range(15, 24):                               # boca costurada
        y = 17 - (x in (15, 23))
        px(head, x, y, SACO[0])
        if x % 2:
            px(head, x, y - 1, SACO[0]); px(head, x, y + 1, SACO[0])
    im.alpha_composite(head)
    for x in range(14, 25):                               # corda no pescoço e palha embaixo dela
        px(im, x, 20, CORDA[2 if x < 18 else 1]); px(im, x, 21, CORDA[0])
    fringe(im, 14, 25, 22, 9, 4)
    px(im, 24, 22, CORDA[1]); px(im, 25, 23, CORDA[1]); px(im, 25, 24, CORDA[0])
    out = Image.new("RGBA", (im.width, 56))               # inclina: 1 px a cada 14 de altura
    for y in range(im.height):
        out.paste(im.crop((0, y, im.width, y + 1)), (max(0, (41 - y) // 14), y + 10))
    hat = hat.crop(hat.getbbox())                         # copa do chapéu do mago, em palha e sem contorno
    for y in range(hat.height - 5):
        for x in range(hat.width):
            p = hat.getpixel((x, y))
            if p[3] < 200 or lum(p) < 25:
                continue
            q = CLOTH3[1 if x < hat.width // 2 else 0] if p[0] > p[2] else PALHA[3 if lum(p) > 85 else 2 if lum(p) > 72 else 1]
            px(out, x + 21 - hat.width // 2, y + 19 - (hat.height - 5), q)
    for x in range(9, 33):                                # aba larga, caída para a direita
        y = 19 + round(((x - 19) / 9) ** 2 * (1.1 if x > 19 else .6))
        px(out, x, y, PALHA[3 if x < 22 else 2]); px(out, x, y + 1, PALHA[2 if x < 22 else 1])
        if 13 < x < 28:
            px(out, x, y + 2, SACO[0])                    # sombra da aba na testa
    for x, y in ((9, 21), (32, 23), (33, 24), (29, 23), (15, 21)):
        px(out, x, y, PALHA[1])
    for x, h in ((14, 3), (16, 5), (17, 3), (21, 4), (23, 5), (24, 2)):   # capim no pé
        for k in range(h):
            px(out, x + (k > 2) * (1 if x > 19 else -1), 54 - k, GRASS[0 if k < 1 else 1 if k < h - 1 else 2])
    return out


ICONS = {   # ícones 10x10 da placa: grade de caracteres
    "shop": ["...oooo...", "..oyyyyo..", "...oyyo...", "..oyyyyo..", ".oyYyyyyo.",
             "oyyyYyyyyo", "oyyyyyyyyo", "oyyyyyyYyo", ".oyyyyyyo.", "..oooooo.."],
    "inn": ["..........", ".oooooo...", ".oWWWWoo..", ".oyyyyoyo.", ".oyyyyo.o.",
            ".oyyyyo.o.", ".oyyyyoyo.", ".oyyyyoo..", ".oyyyyo...", ".oooooo..."],
    "forge": ["..........", "..........", "oooooooooo", "oGGGGGGGGo", ".oGgggggo.",
              "...oggo...", "...oggo...", "..oggggo..", ".oggggggo.", ".oooooooo."],
    "clinic": ["...oooo...", "...orro...", "...orro...", "ooooRrooo.", "orrrrrrro.",
               "orrrrrrro.", "ooooRrooo.", "...orro...", "...orro...", "...oooo..."],
    "barracks": ["oooooooooo", "obbbbbbbbo", "obbbWWbbbo", "obbbWWbbbo", "obWWWWWWbo",
                 "obbbWWbbbo", ".obbWWbbo.", "..obbbbo..", "...obbo...", "....oo...."],
    "farmhouse": ["....o.....", "...oyo....", "..oyoyo...", "...oyo.o..", "..oyoyoyo.",
                  "...oyoyo..", "....oyo...", "....ogo...", "....ogo...", "....ooo..."],
}
ICON_PAL = {"y": WHEAT[1], "Y": WHEAT[2], "W": CLOTH, "G": IRON[1],
            "g": IRON[0], "r": RED[1], "R": RED[2], "b": TEAL[2]}


def sign(kind):
    """Placa pendurada num poste: 22x34, ícone no meio. Base = pé do poste."""
    im = Image.new("RGBA", (22, 34), (0, 0, 0, 0))
    post(im, 1, 4, 30)
    plank(im, 3, 3, 18, 3)                               # braço
    for y in range(7, 21):                               # tábua
        for x in range(6, 21):
            c = (189, 177, 138) if y == 7 or x == 6 else (157, 135, 112) if (y == 20 or x == 20) else (180, 159, 125)
            px(im, x, y, c)
    px(im, 8, 6, WOOD[1]); px(im, 18, 6, WOOD[1])        # correntes
    for y, row in enumerate(ICONS[kind]):
        for x, ch in enumerate(row):
            if ch in ICON_PAL:
                px(im, 9 + x, 9 + y, ICON_PAL[ch])
    return im


def main():
    farm = ROOT / "images/farm"
    for i in (1, 2, 3):
        soil(i).save(farm / f"soil{i}.png")
        seeds(i).save(farm / f"seed{i}.png")
        sprout(i).save(farm / f"sprout{i}.png")
        young(i).save(farm / f"young{i}.png")
        wheat(i).save(farm / f"wheat{i}.png")
    for side in "nswe":
        tuft(side).save(farm / f"tuft_{side}.png")
    pieces = {"fence_h": fence_h(), "fence_v": fence_v(), "gate": gate(), "post": lone_post(),
              "scarecrow": scarecrow(), "hay": hay()}
    for k in ICONS:
        pieces["sign_" + k] = sign(k)
    pieces["hay_pile"] = loose_hay()
    W = sum(p.width + 2 for p in pieces.values())
    H = max(p.height for p in pieces.values())
    sheet = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    variants, x = [], 0
    for k, p in pieces.items():
        sheet.paste(p, (x, 0))
        base = [p.width // 2, p.height - 1]
        variants.append({"id": k, "rect": [x, 0, p.width, p.height], "base": base,
                         "foot": FOOT.get(k, [p.width, 6])})
        x += p.width + 2
    sheet.save(ROOT / "images/pack/farm.png")
    json.dump({"res": 1, "sheet": "farm.png", "variants": variants},
              open(ROOT / "images/pack/farm.json", "w"), indent=1)
    print("ok", len(variants), "peças")


if __name__ == "__main__":
    main()
