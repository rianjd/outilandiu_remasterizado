"""Sala de interior comum (vazia), no estilo do pack: só tons do pack,
forma por sombreado, sem contorno. Saída: images/interior/room_common.png
e room_common.json (medidas que scenes/interior/Interior.gd usa).
Rodar: .venv/bin/python tools/world/pack_interior.py"""
import json
import random
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
WOOD = [(77, 52, 46), (99, 66, 56), (106, 80, 68), (133, 101, 85), (157, 128, 104)]
STONE = [(133, 101, 85), (157, 135, 112), (180, 159, 125), (189, 177, 138)]
RED = [(77, 38, 38), (108, 58, 55), (138, 80, 74), (164, 106, 92)]

TILES_W, TILES_H = 15, 9          # piso em tiles de 16 px
SIDE = 16                          # topo das paredes laterais
WALL = 56                          # parede do fundo (vista de frente)
BOTTOM = 12                        # topo da parede da frente
DOOR_W = 32


def main():
    r = random.Random(3)
    fw, fh = TILES_W * 16, TILES_H * 16
    W, H = fw + SIDE * 2, WALL + fh + BOTTOM
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    put = lambda x, y, c: im.putpixel((x, y), c + (255,))

    # piso: tábuas horizontais de 8 px, emendas desencontradas, veio leve
    for y in range(WALL, WALL + fh):
        row = (y - WALL) // 8
        ry = (y - WALL) % 8
        off = (row * 37) % 48
        for x in range(SIDE, SIDE + fw):
            c = WOOD[3]
            if ry == 0:
                c = WOOD[4]                       # luz na borda de cima
            elif ry == 7:
                c = WOOD[2]                       # sombra embaixo
            elif r.random() < 0.04:
                c = WOOD[2]
            if (x - SIDE + off) % 48 == 0 and ry != 0:
                c = WOOD[1]                       # emenda
            put(x, y, c)
    # sombra da parede no piso
    for y in range(WALL, WALL + 5):
        for x in range(SIDE, SIDE + fw):
            put(x, y, WOOD[2] if y < WALL + 3 else WOOD[3])

    # parede do fundo: viga em cima, tijolos, rodapé
    for y in range(WALL):
        for x in range(SIDE, SIDE + fw):
            if y < 8:
                c = WOOD[1] if y < 7 else WOOD[0]
                if y == 0:
                    c = WOOD[2]
            elif y >= WALL - 8:
                yy = y - (WALL - 8)
                c = WOOD[4] if yy == 0 else WOOD[1] if yy == 7 else WOOD[3]
            else:
                by = (y - 8) // 8
                bx = (x - SIDE + (8 if by % 2 else 0)) // 16
                in_y = (y - 8) % 8
                in_x = (x - SIDE + (8 if by % 2 else 0)) % 16
                if in_y == 7 or in_x == 15:
                    c = STONE[1]                  # junta
                elif in_y == 0:
                    c = STONE[3]
                else:
                    c = STONE[2] if (bx + by) % 5 else STONE[1]
                    if r.random() < 0.06:
                        c = STONE[3]
            put(x, y, c)

    # topos das paredes laterais e da frente (madeira escura, borda interna clara)
    def wall_top(x0, y0, w, h, inner):
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                c = WOOD[0]
                if inner == "right" and x == x0 + w - 1:
                    c = WOOD[2]
                if inner == "left" and x == x0:
                    c = WOOD[2]
                if inner == "top" and y == y0:
                    c = WOOD[2]
                if c == WOOD[0] and r.random() < 0.1:
                    c = WOOD[1]
                put(x, y, c)
    wall_top(0, 0, SIDE, H, "right")
    wall_top(W - SIDE, 0, SIDE, H, "left")
    door_x = W // 2 - DOOR_W // 2
    wall_top(SIDE, H - BOTTOM, door_x - SIDE, BOTTOM, "top")
    wall_top(door_x + DOOR_W, H - BOTTOM, W - SIDE - door_x - DOOR_W, BOTTOM, "top")
    # soleira na abertura da porta
    for y in range(H - BOTTOM, H):
        for x in range(door_x, door_x + DOOR_W):
            put(x, y, STONE[2] if y > H - BOTTOM else STONE[3])
    # tapete na entrada
    for y in range(H - BOTTOM - 14, H - BOTTOM - 2):
        for x in range(door_x + 2, door_x + DOOR_W - 2):
            edge = y in (H - BOTTOM - 14, H - BOTTOM - 3) or x in (door_x + 2, door_x + DOOR_W - 3)
            c = RED[1] if edge else (RED[2] if (x + y) % 4 else RED[3])
            put(x, y, c)

    out = ROOT / "images/interior"
    out.mkdir(parents=True, exist_ok=True)
    im.save(out / "room_common.png")
    json.dump({"size": [W, H], "side": SIDE, "wall": WALL, "bottom": BOTTOM,
               "door": [door_x, DOOR_W]}, open(out / "room_common.json", "w"), indent=1)
    print("ok", W, H)


if __name__ == "__main__":
    main()
