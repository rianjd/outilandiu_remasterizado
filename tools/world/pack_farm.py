"""Arte da fazenda e placas de construção, no estilo do pack: SEM contorno,
cores chapadas, luz de cima-esquerda (docs/ARTE.md). Gera:
  images/farm/soil, seed, sprout (32x32), young, wheat (32x40)  {1..3}
  images/farm/tuft_h.png, tuft_v.png  (tufos de grama na borda do campo, FarmPlot)
  images/pack/farm.png + farm.json  (cerca, porteira, espantalho, feno, placas)
Rodar: .venv/bin/python tools/world/pack_farm.py"""
import json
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


def soil(seed):
    """32x32, emenda com o vizinho: 4 sulcos (crista clara, vale escuro)."""
    r = random.Random(seed)
    im = Image.new("RGBA", (32, 32))
    for y in range(32):
        row = y % 8
        c = {0: 1, 1: 3, 2: 2, 3: 2, 4: 2, 5: 1, 6: 0, 7: 0}[row]
        for x in range(32):
            px(im, x, y, SOIL[c])
    # torrões: 1 px claro com sombra embaixo, poucos
    for _ in range(5):
        x, y = r.randrange(0, 31), r.randrange(0, 4) * 8 + r.choice((2, 3, 4))
        px(im, x, y, SOIL[3])
        px(im, x, y + 1, SOIL[1])
    return im


def seeds(seed):
    im = soil(seed)
    r = random.Random(seed + 3)
    for row in range(4):
        for x in range(2, 32, 6):
            xx, y = x + r.randint(0, 1), row * 8 + 5
            px(im, xx, y, (214, 196, 140))
            px(im, xx, y + 1, SOIL[0])
    return im


def plants(seed, stage):
    """stage 1 broto, 2 verde, 3 maduro. 32x40 (8 px acima do canteiro)."""
    base = soil(seed)
    im = Image.new("RGBA", (32, 40))
    im.paste(base, (0, 8))
    r = random.Random(seed + 11 * stage)
    for row in range(4):
        ground = 8 + row * 8 + 5
        for x in range(0, 32, 3 if stage > 1 else 4):
            xx = x + r.randint(0, 1)
            if stage == 1:
                h = r.randint(2, 3)
                for k in range(h):
                    px(im, xx, ground - k, GREEN[2 if k < h - 1 else 3])
                px(im, xx - 1, ground - h + 1, GREEN[1])
                px(im, xx + 1, ground - h + 2, GREEN[2])
            else:
                h = r.randint(9, 12) if stage == 3 else r.randint(6, 9)
                col = STEM if stage == 3 else GREEN
                lean = r.choice((-1, 0, 0, 1))
                for k in range(h):
                    sx = xx + (lean if k > h * 0.6 else 0)
                    px(im, sx, ground - k, col[0] if k < 2 else col[1])
                    if k == h // 2:
                        px(im, sx + 1, ground - k, col[2] if stage == 3 else GREEN[2])
                # espiga
                tx = xx + lean
                ty = ground - h
                if stage == 3:
                    for k in range(4):
                        px(im, tx, ty - k, GOLD[3 if k == 3 else 2])
                        px(im, tx + 1, ty - k + 1, GOLD[1] if k else GOLD[0])
                    px(im, tx, ty - 4, GOLD[3])
                else:
                    for k in range(3):
                        px(im, tx, ty - k, GREEN[3])
            px(im, xx, ground + 1, SOIL[0])
    return im


def sprout(seed):
    """Broto 32x32 (o canteiro inteiro, sem os 8 px de cima)."""
    return plants(seed, 1).crop((0, 8, 32, 40))


def young(seed):
    return plants(seed, 2)


def wheat(seed):
    """Trigo maduro: 32x40 (passa 8 px para cima do canteiro; base = embaixo)."""
    return plants(seed, 3)


def tuft_strip(w, h, seed, horizontal):
    """Faixa de tufos de grama (por cima da borda da terra, sem contorno)."""
    r = random.Random(seed)
    im = Image.new("RGBA", (w, h))
    def tuft(cx, cy):
        n = r.randint(3, 5)
        for i in range(n):
            x = cx + i - n // 2
            hh = r.randint(2, 4)
            for k in range(hh):
                px(im, x, cy - k, GRASS[2] if k == hh - 1 else GRASS[1])
            px(im, x, cy + 1, GRASS[0])
    if horizontal:
        for x in range(1, w, 3):
            tuft(x, h // 2 + 1 + r.randint(-1, 1))
    else:
        for y in range(3, h, 3):
            tuft(w // 2 + r.randint(-1, 1), y)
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


def scarecrow():
    im = Image.new("RGBA", (24, 40))
    for k in range(26):                      # mastro
        px(im, 11, 39 - k, WOOD[2]); px(im, 12, 39 - k, WOOD[1])
    for x in range(3, 21):                   # braço
        px(im, x, 16, WOOD[3]); px(im, x, 17, WOOD[1])
    for y in range(14, 28):                  # camisa
        for x in range(7, 17):
            c = CLOTH3[2] if x < 10 else (CLOTH3[1] if x < 14 else CLOTH3[0])
            if (x + y) % 5 == 0:
                c = CLOTH3[0]
            px(im, x, y, c)
    for x in (4, 5, 18, 19):                 # palha nas mãos
        px(im, x, 17, GOLD[2]); px(im, x, 18, GOLD[1])
    for y in range(6, 14):                   # cabeça de saco
        for x in range(8, 16):
            px(im, x, y, (204, 186, 140) if x < 12 else (180, 160, 118))
    px(im, 10, 9, (60, 44, 50)); px(im, 13, 9, (60, 44, 50))
    for x in range(9, 15):
        px(im, x, 11, (150, 120, 96)) if x % 2 else None
    for x in range(4, 20):                   # chapéu
        px(im, x, 6, HAT[1] if x < 14 else HAT[0])
    for y in range(1, 6):
        for x in range(8, 16):
            px(im, x, y, HAT[2] if x < 11 else HAT[1])
    for x in (9, 10, 11):
        px(im, x, 28, GOLD[2]); px(im, x + 4, 28, GOLD[1])
    return im


def hay():
    im = Image.new("RGBA", (30, 22), (0, 0, 0, 0))
    for y in range(22):
        for x in range(30):
            d = ((x - 14.5) ** 2) / 210 + ((y - 12) ** 2) / 100
            if d <= 1.0:
                c = WHEAT[3] if y < 7 else WHEAT[2] if y < 13 else WHEAT[1]
                if (x * 7 + y * 3) % 11 == 0:
                    c = WHEAT[0]
                px(im, x, y, WHEAT[0] if (d > 0.82 and y > 12) else c)
    return im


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
    tuft_strip(32, 8, 1, True).save(farm / "tuft_h.png")
    tuft_strip(8, 32, 2, False).save(farm / "tuft_v.png")
    pieces = {"fence_h": fence_h(), "fence_v": fence_v(), "gate": gate(), "post": lone_post(),
              "scarecrow": scarecrow(), "hay": hay()}
    for k in ICONS:
        pieces["sign_" + k] = sign(k)
    W = sum(p.width + 2 for p in pieces.values())
    H = max(p.height for p in pieces.values())
    sheet = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    variants, x = [], 0
    for k, p in pieces.items():
        sheet.paste(p, (x, 0))
        base = [p.width // 2, p.height - 1]
        variants.append({"id": k, "rect": [x, 0, p.width, p.height], "base": base,
                         "foot": [p.width, 6]})
        x += p.width + 2
    sheet.save(ROOT / "images/pack/farm.png")
    json.dump({"res": 1, "sheet": "farm.png", "variants": variants},
              open(ROOT / "images/pack/farm.json", "w"), indent=1)
    print("ok", len(variants), "peças")


if __name__ == "__main__":
    main()
