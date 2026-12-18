"""Porta aberta de cada casa (images/pack/houses.png): acha as folhas da porta
dupla no desenho (cores de madeira/ferro de pack_houses.py, no vão do arco
acima da base) e gera um sprite do mesmo formato com a porta aberta: vão
escuro (interior na sombra, chão de tábua aparecendo) e as duas folhas
abertas encostadas nos lados. Só tons do pack, sem contorno (docs/ARTE.md).
Saída: images/pack/doors.png + doors.json {variant: {rect, off}} onde off é
o canto de cima/esquerda relativo à base da casa (a origem do PackSprite).
Rodar: .venv/bin/python tools/world/pack_doors.py"""
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
WOOD = [(77, 52, 46), (99, 66, 56), (133, 101, 85), (157, 128, 104)]
IRON = [(48, 54, 64), (66, 72, 84), (92, 98, 110)]
KNOB = (251, 185, 84)
DOORISH = set(WOOD) | set(IRON) | {KNOB}
DARK = [(44, 30, 28), (58, 40, 34), (77, 52, 46)]     # sombra do interior (rampa da madeira)
FLOOR = [(99, 66, 56), (106, 80, 68)]
DW = 28


STEP = {(157, 135, 112), (189, 177, 138), (180, 159, 125), (133, 101, 85)}
RING = {(180, 159, 125), (189, 177, 138), (144, 127, 100), (151, 141, 110)}


def find_door(im, bx, by, cx):
    """Pé da porta = primeira linha acima dos degraus; topo = onde começa a
    pedra do arco (pela coluna ao lado do meio). Máscara: retângulo de 28 px
    com o topo em meio-círculo (o formato de draw_door)."""
    x0 = cx - DW // 2
    y = by - 1
    # degraus: a 1ª linha (sombra) pode ter a cor da madeira; pula 2 antes
    while y > by - 20 and (y > by - 3 or im.getpixel((cx + 3, y))[3] == 0
                           or im.getpixel((cx + 3, y))[:3] in STEP - {(133, 101, 85)}):
        y -= 1
    y1 = y + 1
    y = y1 - 1
    while y > y1 - 60 and im.getpixel((cx + 3, y))[:3] not in RING:
        y -= 1
    y0 = y + 1
    r = DW / 2
    c = x0 + r - 0.5
    mask = []
    for yy in range(y0, y1):
        row = []
        for xx in range(x0, x0 + DW):
            if yy < y0 + r:
                row.append((xx - c) ** 2 + (yy - (y0 + r)) ** 2 <= r * r)
            else:
                row.append(True)
        mask.append(row)
    return x0, y0, mask


def open_door(mask):
    h, w = len(mask), len(mask[0])
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for y in range(h):
        for x in range(w):
            if not mask[y][x]:
                continue
            # interior: mais escuro em cima, chão de tábua no pé
            t = y / max(1, h - 1)
            c = DARK[0] if t < 0.45 else DARK[1] if t < 0.8 else DARK[2]
            if y >= h - 4:
                c = FLOOR[0] if y < h - 1 else FLOOR[1]
            # folhas abertas: faixa estreita de madeira em cada lado (luz na borda)
            if x < 4 or x >= w - 4:
                edge = x == 3 or x == w - 4
                c = WOOD[3] if edge else WOOD[2] if (x in (1, w - 2)) else WOOD[1]
                if y in (h // 3, h - 10):
                    c = IRON[1]
            im.putpixel((x, y), c + (255,))
    return im


def main():
    meta = json.load(open(ROOT / "images/pack/houses.json"))
    sheet = Image.open(ROOT / "images/pack" / meta.get("sheet", "houses.png")).convert("RGBA")
    out, pieces = {}, []
    for v in meta["variants"]:
        if "parts" in v or "door" not in v or "foot" not in v:
            continue
        rx, ry = v["rect"][0], v["rect"][1]
        bx, by = rx + v["base"][0], ry + v["base"][1]
        cx = bx + int(v["door"][0])
        x0, y0, mask = find_door(sheet, bx, by, cx)
        if len(mask) < 20:
            continue
        pieces.append((v["id"], open_door(mask), [x0 - bx, y0 - by]))
    W = sum(p[1].width + 2 for p in pieces)
    H = max(p[1].height for p in pieces)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x = 0
    for vid, im, off in pieces:
        img.paste(im, (x, 0))
        out[vid] = {"rect": [x, 0, im.width, im.height], "off": off}
        x += im.width + 2
    img.save(ROOT / "images/pack/doors.png")
    json.dump(out, open(ROOT / "images/pack/doors.json", "w"), indent=1)
    print("ok", list(out))


if __name__ == "__main__":
    main()
