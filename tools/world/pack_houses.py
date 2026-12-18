#!/usr/bin/env python3
"""Casas no estilo do pack Resurrected RPG (o pack não tem casas: desenhadas aqui
com a mesma linguagem: sem contorno preto, 3-4 tons chapados por material, paleta
apagada, musgo e fiapos de grama na base).

Vista de cima-frente (como as ruínas do pack): o telhado ocupa a parte de cima,
caído para o jogador, com fileiras de telhas; embaixo a fachada (base de tijolo
recortada de images/pack/Wall.png, parte de cima em reboco com vigas de madeira),
janelas e porta. 1 px = 1 px de mundo (mesma densidade de personagens e árvores).

Saída: images/pack/houses.png + houses.json
  {"res": 1, "variants": [{"name", "rect": [x,y,w,h], "base": [bx,by],
                           "foot": [w,h], "door": [dx, dy]}]}
  base = ponto do chão no meio da frente da casa (origem do objeto no mundo);
  foot = retângulo de colisão (largura, profundidade) logo acima de base.

Uso: python3 tools/world/pack_houses.py
"""
import json
import math
import os
import random

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
WALL = os.path.join(ROOT, "images", "pack", "Wall.png")
OUT_PNG = os.path.join(ROOT, "images", "pack", "houses.png")
OUT_JSON = os.path.join(ROOT, "images", "pack", "houses.json")
OUT_NIGHT = os.path.join(ROOT, "images", "pack", "houses_night.png")   # vidros acesos (PackSprite à noite)

BRICK_SRC = (40, 452, 408, 540)        # trecho de tijolos com musgo no Wall.png

PLASTER = [(160, 144, 114), (189, 177, 138), (206, 194, 156)]
WOOD = [(77, 52, 46), (99, 66, 56), (133, 101, 85), (157, 128, 104)]
GLASS = [(40, 44, 58), (55, 62, 77), (72, 76, 105)]
MOSS = [(73, 103, 43), (90, 123, 80), (118, 143, 93)]
GRASS = [(90, 123, 80), (118, 143, 93)]
SNOW = [(214, 222, 230), (238, 242, 246)]
IRON = [(48, 54, 64), (66, 72, 84), (92, 98, 110)]
FLAME = [(242, 211, 171), (251, 185, 84)]
STONE = [(133, 101, 85), (157, 135, 112), (180, 159, 125), (189, 177, 138)]
ROOFS = {
    "teal":   [(44, 58, 60), (55, 80, 79), (68, 101, 92), (88, 125, 106)],
    "red":    [(77, 38, 38), (108, 58, 55), (138, 80, 74), (164, 106, 92)],
    "slate":  [(52, 46, 56), (72, 62, 76), (94, 82, 96), (120, 108, 118)],
    "straw":  [(110, 86, 52), (145, 124, 68), (167, 150, 90), (190, 176, 118)],
    "snow":   [(138, 150, 168), (186, 196, 210), (214, 222, 230), (238, 242, 246)],
}


class Canvas:
    def __init__(self, w, h):
        self.im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.px = self.im.load()
        self.w, self.h = w, h

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[x, y] = c + (255,) if len(c) == 3 else c

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.px[x, y]
        return (0, 0, 0, 0)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1):
            for x in range(x0, x1):
                self.set(x, y, c)

    def shade(self, x0, y0, x1, y1, k):
        for y in range(y0, y1):
            for x in range(x0, x1):
                p = self.get(x, y)
                if p[3]:
                    self.set(x, y, tuple(int(v * k) for v in p[:3]))


def brick_tex():
    im = Image.open(WALL).convert("RGBA").crop(BRICK_SRC)
    return im


def draw_roof(cv, rnd, x0, x1, y0, y1, ramp, moss=0.05, row_h=8):
    """Telhado caído para a frente: fileiras de telhas, cumeeira em cima."""
    d, m, l, h = ramp
    # cumeeira
    cv.rect(x0 + 2, y0, x1 - 2, y0 + 5, l)
    cv.rect(x0 + 2, y0, x1 - 2, y0 + 2, h)
    cv.rect(x0 + 2, y0 + 5, x1 - 2, y0 + 6, d)
    y = y0 + 6
    r = 0
    while y < y1:
        hh = min(row_h, y1 - y)
        x = x0 - (r % 2) * 6
        while x < x1:
            w = rnd.randint(10, 14)
            mossy = rnd.random() < moss
            for yy in range(y, y + hh):
                for xx in range(max(x, x0), min(x + w, x1)):
                    t = yy - y
                    c = m
                    if t == 0:
                        c = l
                    elif t >= hh - 1:
                        c = d
                    elif xx == x + w - 1:
                        c = d                                   # junta entre telhas
                    elif xx == x and t < hh - 2:
                        c = h if t == 1 else l
                    if mossy and t < hh - 1 and rnd.random() < 0.8:
                        c = MOSS[1] if t > 1 else MOSS[2]
                    cv.set(xx, yy, c)
            x += w
        y += hh
        r += 1
    # luz: perto da cumeeira mais claro, perto do beiral mais escuro (pontilhado)
    span = max(1, y1 - y0)
    for yy in range(y0 + 4, y1):
        f = (yy - y0) / span
        for xx in range(x0, x1):
            if f > 0.72 and (xx + yy) % 2 == 0 or f > 0.86:
                p = cv.get(xx, yy)
                if p[3]:
                    cv.set(xx, yy, tuple(int(v * 0.86) for v in p[:3]))
    # bordas laterais do telhado (beiral) e sombra embaixo
    for yy in range(y0, y1):
        cv.set(x0, yy, d)
        cv.set(x1 - 1, yy, d)
        cv.set(x0 + 1, yy, m if (yy // 3) % 2 else l)
    cv.rect(x0, y1 - 5, x1, y1 - 1, WOOD[1])                     # tábua do beiral
    cv.rect(x0, y1 - 5, x1, y1 - 4, WOOD[2])
    cv.rect(x0, y1 - 1, x1, y1, WOOD[0])


def draw_gable(cv, rnd, cx, top, bottom, half, ramp):
    """Frontão triangular saindo do telhado, acima da porta."""
    d, m, l, h = ramp
    hgt = bottom - top
    for yy in range(top, bottom):
        t = (yy - top) / hgt
        hw = int(half * t)
        for xx in range(cx - hw, cx + hw + 1):
            cv.set(xx, yy, PLASTER[1])
            if rnd.random() < 0.05:
                cv.set(xx, yy, PLASTER[2])
        # tábuas inclinadas (telhado do frontão), 7 px
        for k in range(7):
            cv.set(cx - hw - 7 + k, yy, (d, l, l, m, m, m, d)[k])
            cv.set(cx + hw + 7 - k, yy, (d, h, m, m, m, d, d)[k])
    # vigas do frontão: pendural no meio e linha
    cv.rect(cx - 1, top + 4, cx + 2, bottom, WOOD[1])
    cv.rect(cx - 1, top + 4, cx, bottom, WOOD[2])
    yb = bottom - 4
    cv.rect(cx - half + 2, yb, cx + half - 1, yb + 2, WOOD[1])
    # janela redonda
    wy = top + hgt * 50 // 100
    for yy in range(wy - 8, wy + 9):
        for xx in range(cx - 8, cx + 9):
            r2 = (xx - cx) ** 2 + (yy - wy) ** 2
            if r2 <= 64:
                c = WOOD[2] if r2 > 42 else (GLASS[2] if xx < cx - 1 and yy < wy - 1 and r2 > 14 else GLASS[1])
                if r2 <= 42 and (xx == cx or yy == wy):
                    c = WOOD[1]
                cv.set(xx, yy, c)
    cv.shade(cx - half, bottom, cx + half + 1, bottom + 3, 0.72)


def draw_cross_roof(cv, rnd, cx, ridge_y, bottom, half, gh, ramp):
    """Telhadinho de um frontão que sai da água da frente: a cumeeira dele corre
    do bico do frontão para trás até a cumeeira principal; as duas águas dele
    encontram a água da frente nas calhas (linhas do pé do frontão até o topo)."""
    d, m, l, h = ramp
    span = half + 7
    apex = bottom - gh
    for x in range(cx - span, cx + span + 1):
        dx = abs(x - cx)
        f = dx / span
        valley = ridge_y + (bottom - ridge_y) * f            # calha
        rake = apex + gh * f                                  # beira do frontão
        left = x < cx
        strip = int(dx // 8)
        for y in range(int(valley), int(rake) + 1):
            t = y - valley
            c = l if left else m
            if dx % 8 == 0:
                c = m if left else d
            elif (int(t) + strip * 4) % 10 == 0:
                c = m if left else d
            if abs(dx) <= 1:
                c = h if left else l                          # cumeeira do frontão
            if y - valley < 1.5:
                c = d                                         # calha
            cv.set(x, y, c)


def draw_window(cv, x, y, w=16, h=22, shutters=True):
    """Janela alta com arco raso, caixilho em cruz, peitoril e venezianas."""
    cv.rect(x - 2, y - 2, x + w + 2, y + h + 1, WOOD[2])       # moldura
    cv.rect(x - 2, y - 2, x + w + 2, y - 1, WOOD[3])
    cv.rect(x, y, x + w, y + h, GLASS[1])
    cv.rect(x, y, x + w, y + 4, GLASS[0])                       # sombra do lintel
    cv.rect(x + w // 2, y, x + w // 2 + 1, y + h, WOOD[1])      # cruz
    cv.rect(x, y + h * 2 // 5, x + w, y + h * 2 // 5 + 1, WOOD[1])
    for k in range(3):
        cv.set(x + 2 + k, y + 6 - k, GLASS[2])                 # reflexo
        cv.set(x + 3 + k, y + 7 - k, GLASS[2])
    cv.rect(x - 4, y + h + 1, x + w + 4, y + h + 4, STONE[3])   # peitoril de pedra
    cv.rect(x - 4, y + h + 3, x + w + 4, y + h + 4, STONE[1])
    if shutters:
        for sx in (x - 8, x + w + 2):
            cv.rect(sx, y - 1, sx + 6, y + h + 1, ROOF_SHUTTER[1])
            cv.rect(sx, y - 1, sx + 1, y + h + 1, ROOF_SHUTTER[2])
            cv.rect(sx + 5, y - 1, sx + 6, y + h + 1, ROOF_SHUTTER[0])
            for yy in range(y + 2, y + h, 4):
                cv.rect(sx + 1, yy, sx + 5, yy + 1, ROOF_SHUTTER[0])
    return x + w // 2, y + h // 2


def draw_door(cv, x, y, w=28, h=46):
    """Portal em arco de pedra (aduelas, como as portas das ruínas do pack) com
    porta dupla de tábuas."""
    cx = x + w / 2 - 0.5
    r = w / 2
    # aduelas: anel de pedra em volta do arco
    for yy in range(y - 7, y + h):
        for xx in range(x - 6, x + w + 6):
            dx = xx - cx
            if yy < y + r:
                d = (dx * dx + (yy - (y + r)) ** 2) ** 0.5
                if d > r + 6:
                    continue
                ring = d > r
            else:
                if abs(dx) > r + 6:
                    continue
                ring = abs(dx) > r
            if ring:
                ang = int((math.atan2(yy - (y + r), dx) + math.pi) * 6) if yy < y + r else (yy - y) // 7
                c = STONE[3] if ang % 2 else STONE[2]
                if (yy < y + r and d > r + 5) or (yy >= y + r and abs(dx) > r + 5):
                    c = STONE[0]
                cv.set(xx, yy, c)
    # folhas da porta
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            dx = xx - cx
            if yy < y + r and dx * dx + (yy - (y + r)) ** 2 > r * r:
                continue
            k = (xx - x) % 6
            c = WOOD[2]
            if k == 0:
                c = WOOD[0]
            elif k == 1:
                c = WOOD[3]
            if abs(dx) < 1:
                c = WOOD[0]                                      # meio das duas folhas
            cv.set(xx, yy, c)
    for yy in (y + int(r) + 6, y + h - 10):
        cv.rect(x, yy, x + w, yy + 2, IRON[1])
        cv.rect(x, yy, x + w, yy + 1, IRON[2])
    cv.rect(int(cx) - 4, y + h // 2 + 4, int(cx) - 2, y + h // 2 + 7, (251, 185, 84))
    cv.rect(int(cx) + 3, y + h // 2 + 4, int(cx) + 5, y + h // 2 + 7, (251, 185, 84))
    cv.shade(x, y, x + w, y + 5, 0.8)
    # degraus
    cv.rect(x - 8, y + h, x + w + 8, y + h + 3, STONE[3])
    cv.rect(x - 8, y + h + 2, x + w + 8, y + h + 3, STONE[1])
    cv.rect(x - 4, y + h - 2, x + w + 4, y + h, STONE[2])


def draw_quoins(cv, x, y0, y1, w=8):
    """Cunhais: blocos claros alternados no canto da parede de pedra."""
    k = 0
    for yy in range(y0, y1, 8):
        ww = w if k % 2 == 0 else w - 3
        cv.rect(x, yy, x + ww, min(yy + 7, y1), STONE[3])
        cv.rect(x, min(yy + 7, y1) - 1, x + ww, min(yy + 7, y1), STONE[1])
        cv.rect(x + ww - 1, yy, x + ww, min(yy + 7, y1), STONE[1])
        cv.rect(x, min(yy + 7, y1), x + w, min(yy + 8, y1), STONE[0])
        k += 1


def draw_back_slope(cv, rnd, x0, x1, y0, y1, ramp):
    """Água de trás do telhado (vista de cima: encurtada e mais clara, pega luz)."""
    d, m, l, h = ramp
    row_h = 5
    y = y0
    r = 0
    while y < y1:
        hh = min(row_h, y1 - y)
        x = x0 - (r % 2) * 6
        while x < x1:
            w = rnd.randint(10, 14)
            for yy in range(y, y + hh):
                for xx in range(max(x, x0), min(x + w, x1)):
                    t = yy - y
                    c = l
                    if t == hh - 1:
                        c = m                                       # sombra da fileira de cima
                    elif xx == x + w - 1:
                        c = m
                    elif t == 0:
                        c = h
                    cv.set(xx, yy, c)
            x += w
        y += hh
        r += 1
    cv.rect(x0, y0, x1, y0 + 2, d)                                  # beiral de trás
    for yy in range(y0, y1):
        cv.set(x0, yy, d)
        cv.set(x1 - 1, yy, d)


def draw_hip_roof(cv, rnd, xl, xr, T, R, F, ramp, moss=0.05):
    """Telhado de quatro águas visto de cima-frente: água da frente (trapézio do
    beiral F até a cumeeira R), água de trás (trapézio de R até o beiral de trás
    T, encurtada), e as duas águas laterais em triângulo (esquerda na luz,
    direita na sombra). A cumeeira é mais curta que o beiral."""
    d, m, l, h = ramp
    hp = int((F - T) * 0.62)
    ins = 0                                     # recuo da cumeeira
    rl, rr = xl + hp, xr - hp

    def face(x, y):
        # qual água contém (x, y)?
        if y >= R:
            # frente: dentro das linhas do canto (xl,F)-(rl,R) e (xr,F)-(rr,R)
            f = (F - y) / max(1, F - R)
            if x < xl + hp * f:
                return "L"
            if x > xr - hp * f:
                return "Rt"
            return "F"
        f = (y - T) / max(1, R - T)
        if x < xl + ins * (1 - f) or x >= xr - ins * (1 - f):
            return None                                          # fora (beiral de trás mais curto)
        if x < xl + ins + (hp - ins) * f:
            return "L"
        if x > xr - ins - (hp - ins) * f:
            return "Rt"
        return "B"
    for y in range(T, F):
        for x in range(xl, xr):
            fc = face(x, y)
            if fc is None:
                continue
            if fc == "F":
                t = (y - R)
                row = t // 8
                k = t % 8
                xo = (x - xl + (row % 2) * 6) % 12
                c = m
                if k == 0:
                    c = l
                elif k == 7 or xo == 11:
                    c = d
                if (F - y) < 10 and (x + y) % 2 == 0:
                    c = tuple(int(v * 0.88) for v in c)          # perto do beiral, mais escuro
            elif fc == "B":
                t = (y - T)
                row = t // 4                                     # telhas de trás menores (mais longe)
                k = t % 4
                xo = (x - xl + (row % 2) * 4) % 8
                c = l
                if k == 0 or xo == 7:
                    c = m
                elif k == 3:
                    c = h                                        # brilho embaixo (luz vem de cima)
                # desce para longe: escurece em direção ao beiral de trás (pontilhado)
                f = (R - y) / max(1, R - T)
                if f > 0.55 and ((x + y) % 2 == 0 or f > 0.78):
                    c = tuple(int(v * 0.9) for v in c)
            else:
                left = fc == "L"
                dx = (x - xl) if left else (xr - 1 - x)
                strip = dx // 8
                c = l if left else d
                if dx % 8 == 7:
                    c = m if left else tuple(int(v * 0.8) for v in d)
                elif (y + strip * 4) % 10 == 0:
                    c = m if left else tuple(int(v * 0.8) for v in d)
            cv.set(x, y, c)
    # espigões (encontro das águas) e cumeeira
    for y in range(T, F):
        if y >= R:
            f = (F - y) / max(1, F - R)
            hl, hr = xl + hp * f, xr - hp * f
        else:
            f = (y - T) / max(1, R - T)
            hl, hr = xl + ins + (hp - ins) * f, xr - ins - (hp - ins) * f
        for xx, c in ((int(hl), h), (int(hr) - 1, d)):
            cv.set(xx, y, c)
            cv.set(xx + (1 if c == h else -1), y, c if c == d else l)
    cv.rect(rl, R - 1, rr, R + 2, h)
    cv.rect(rl, R + 1, rr, R + 2, l)
    # musgo na frente
    if moss:
        for _ in range((xr - xl) // 16):
            mx = rnd.randint(rl, max(rl + 1, rr - 10))
            my = rnd.randint(R + 4, max(R + 5, F - 10))
            for yy in range(my, my + rnd.randint(3, 5)):
                for xx in range(mx, mx + rnd.randint(6, 12)):
                    if rnd.random() < 0.85 and face(xx, yy) == "F":
                        cv.set(xx, yy, MOSS[1] if (xx + yy) % 3 else MOSS[2])
    # beirais: frente com tábua, trás com linha escura
    cv.rect(xl, F - 5, xr, F - 1, WOOD[1])
    cv.rect(xl, F - 5, xr, F - 4, WOOD[2])
    cv.rect(xl, F - 1, xr, F, WOOD[0])
    cv.rect(xl + ins, T, xr - ins, T + 1, d)


def draw_house(seed, width, roof_h, upper_h, lower_h, roof, windows, gables=1, chimneys=1, back_h=0):
    rnd = random.Random(seed)
    pad_top = 22 + back_h
    W, H = width + 16, pad_top + roof_h + upper_h + lower_h + 6
    cv = Canvas(W, H)
    x0, x1 = 8, W - 8
    ry0 = pad_top
    ry1 = ry0 + roof_h
    split = ry1 + upper_h                                        # piso do 2º andar
    wy1 = split + lower_h                                        # pé da parede
    snow = roof == "snow"
    # andar de cima: reboco com enxaimel
    if upper_h:
        cv.rect(x0 + 3, ry1 - 4, x1 - 3, split, PLASTER[1])
        for yy in range(ry1 - 4, split):
            for xx in range(x0 + 3, x1 - 3):
                if rnd.random() < 0.05:
                    cv.set(xx, yy, PLASTER[2] if rnd.random() < 0.5 else PLASTER[0])
        posts = list(range(x0 + 3, x1 - 6, max(36, width // (windows * 2 + 1))))
        posts.append(x1 - 8)
        for px in posts:
            cv.rect(px, ry1, px + 5, split, WOOD[1])
            cv.rect(px, ry1, px + 1, split, WOOD[2])
            cv.rect(px + 4, ry1, px + 5, split, WOOD[0])
    # térreo: pedra do pack
    tex = brick_tex()
    tp = tex.load()
    top_stone = split if upper_h else ry1 - 4
    for yy in range(top_stone, wy1):
        for xx in range(x0 + 3, x1 - 3):
            c = tp[(xx + seed * 17) % tex.width, (yy - top_stone + 6) % tex.height]
            cv.set(xx, yy, c[:3] if c[3] else PLASTER[0])
    draw_quoins(cv, x0 + 3, top_stone, wy1)
    draw_quoins(cv, x1 - 11, top_stone, wy1)
    # embasamento: blocos grandes
    cv.rect(x0 + 1, wy1 - 8, x1 - 1, wy1, STONE[1])
    cv.rect(x0 + 1, wy1 - 8, x1 - 1, wy1 - 7, STONE[3])
    for bx in range(x0 + 1, x1 - 1, 18):
        cv.rect(bx, wy1 - 7, bx + 1, wy1, STONE[0])
    cv.rect(x0 + 1, wy1 - 1, x1 - 1, wy1, STONE[0])
    if upper_h:
        # viga do piso
        cv.rect(x0 + 1, split - 4, x1 - 1, split + 1, WOOD[1])
        cv.rect(x0 + 1, split - 4, x1 - 1, split - 3, WOOD[3])
        cv.rect(x0 + 1, split, x1 - 1, split + 1, WOOD[0])
        cv.shade(x0 + 3, split + 1, x1 - 3, split + 4, 0.78)
    cv.shade(x0 + 3, ry1, x1 - 3, ry1 + 7, 0.72)                # sombra do beiral
    # porta
    dw, dh = 28, min(46, lower_h - 12)
    door_x = (x0 + x1) // 2 - dw // 2 + rnd.choice((-1, 0, 1)) * (width // 7 if windows > 1 else 0)
    door_y = wy1 - 8 - dh
    lights = []
    # janelas do térreo (sem venezianas) e de cima
    def row_slots(n, avoid):
        out = []
        for i in range(n):
            sx = x0 + 22 + (width - 60) * (i + 0.5) / n
            if avoid is None or abs(sx + 8 - avoid) > 34:
                out.append(int(sx))
        return out
    gy = wy1 - 8 - dh + 6
    for sx in row_slots(windows + 1, door_x + dw // 2):
        c = draw_window(cv, sx, gy, 16, 24, shutters=False)
        lights.append(["window", [c[0] - W // 2, c[1] - wy1]])
    draw_door(cv, door_x, door_y, dw, dh)
    if upper_h:
        uy = ry1 + (upper_h - 24) // 2 + 2
        for sx in row_slots(windows + 1, None):
            c = draw_window(cv, sx, uy, 16, 22)
            lights.append(["window", [c[0] - W // 2, c[1] - wy1]])
    # telhado: água de trás (profundidade), cumeeira e água da frente
    if back_h:
        draw_hip_roof(cv, rnd, x0 - 4, x1 + 4, ry0 - back_h, ry0, ry1, ROOFS[roof], moss=0 if snow else 0.05)
    else:
        draw_roof(cv, rnd, x0 - 4, x1 + 4, ry0, ry1, ROOFS[roof], moss=0 if snow else 0.05)
    cxs = [door_x + dw // 2] if gables == 1 else [x0 + width // 4, x1 - width // 4]
    for gx in cxs[:gables]:
        ghalf = min(44, roof_h * 3 // 5)
        ggh = (ry1 + 4 - ry0) * 62 // 100
        draw_cross_roof(cv, rnd, gx, ry0 + 3, ry1 + 4, ghalf, ggh, ROOFS[roof])
        draw_gable(cv, rnd, gx, ry1 + 4 - ggh, ry1 + 4, ghalf, ROOFS[roof])
    spots = [W // 2 - width // 5 - 8, W // 2 + width // 5 - 8, W // 2 - 8] if back_h else [x0 + 24, x1 - 40, W // 2 - 8]
    spots = [c for c in spots if all(abs(c + 8 - g) > 56 for g in cxs[:gables])] or [x0 + 24]
    rnd.shuffle(spots)
    for k in range(min(chimneys, len(spots))):
        ccx = spots[k]
        cy = ry0 - 18 - back_h // 2
        cv.rect(ccx, cy, ccx + 16, ry0 + 10, STONE[1])
        cv.rect(ccx, cy, ccx + 5, ry0 + 10, STONE[2])
        cv.rect(ccx + 12, cy, ccx + 16, ry0 + 10, STONE[0])
        for yy in range(cy + 3, ry0 + 10, 6):
            cv.rect(ccx, yy, ccx + 16, yy + 1, (138, 113, 105))
        cv.rect(ccx - 2, cy - 4, ccx + 18, cy, STONE[3])
        cv.rect(ccx - 2, cy - 1, ccx + 18, cy, STONE[1])
        cv.rect(ccx + 2, cy - 3, ccx + 14, cy - 1, (84, 77, 68))
    # fiapos de grama/neve na base
    for xx in range(x0 + 1, x1 - 1):
        if door_x - 9 <= xx < door_x + dw + 9:
            continue
        hgt = rnd.choice((0, 1, 2, 2, 3, 4, 5))
        for k in range(hgt):
            cv.set(xx, wy1 - 1 - k, (SNOW if snow else GRASS)[(k + xx) % 2])
    return cv.im, {"base": [W // 2, wy1], "foot": [width + 4, wy1 - ry0 - 4],   # pé até a cumeeira: a água de trás fica livre (passa-se atrás dela)
                   "door": [door_x + dw // 2 - W // 2, 0], "lights": lights}


def draw_house_front(seed, width, depth, gh, upper_h, lower_h, roof, windows, chimneys=1):
    """Casa de frente para a rua, vista de cima-frente: o frontão fica sobre a
    fachada e o telhado de duas águas corre para trás (para cima na tela) com a
    cumeeira no meio: água da esquerda iluminada, da direita na sombra, e a ponta
    de trás aparecendo no alto. Dá a profundidade da casa."""
    rnd = random.Random(seed)
    d, m, l, h = ROOFS[roof]
    snow = roof == "snow"
    ov = 8                                                       # beiral lateral
    pad = 26
    W = width + 2 * ov + 4
    H = pad + gh + depth + upper_h + lower_h + 8
    cv = Canvas(W, H)
    cx = W // 2
    xl, xr = 2, W - 3                                            # borda do telhado
    x0, x1 = xl + ov, xr - ov                                    # paredes
    F = pad + gh + depth                                         # beiral da frente
    half = cx - xl

    def rake(x):                                                 # linha do frontão
        return F - gh * (1.0 - abs(x - cx) / half)

    # águas do telhado
    for x in range(xl, xr + 1):
        ry = rake(x)
        by = ry - depth
        left = x < cx
        strip = int(abs(x - cx) // 9)
        for y in range(int(by), int(ry) + 1):
            t = y - by
            c = (l if left else m)
            if abs(x - cx) % 9 == 0:
                c = (m if left else d)                           # junta entre fiadas
            elif (int(t) + strip * 5) % 11 == 0:
                c = (m if left else d)                           # junta entre telhas
            elif (int(t) + strip * 5) % 11 == 1 and left:
                c = h
            if t < 3:
                c = d                                            # beiral de trás
            if abs(x - cx) <= 2:
                c = h if x <= cx - 1 else (l if x <= cx else m)  # cumeeira
            cv.set(x, y, c)
    # musgo
    if not snow:
        for _ in range(width // 14):
            mx = rnd.randint(xl + 6, xr - 6)
            if abs(mx - cx) < 6:
                continue
            my = int(rake(mx) - rnd.uniform(8, depth - 8))
            for yy in range(my, my + rnd.randint(3, 6)):
                for xx in range(mx, mx + rnd.randint(6, 12)):
                    if rnd.random() < 0.85 and cv.get(xx, yy)[3] and abs(xx - cx) > 2:
                        cv.set(xx, yy, MOSS[1] if (xx + yy) % 3 else MOSS[2])
    # luz: perto do beiral de trás um pouco mais claro? escurece perto da frente
    # frontão (parede triangular)
    for x in range(x0, x1):
        for y in range(int(rake(x)) + 4, F):
            cv.set(x, y, PLASTER[1] if rnd.random() > 0.05 else PLASTER[2])
    apex = int(F - gh)
    cv.rect(cx - 2, apex + 8, cx + 3, F, WOOD[1])                # pendural
    cv.rect(cx - 2, apex + 8, cx - 1, F, WOOD[2])
    cb = F - gh // 3
    for x in range(x0, x1):
        if rake(x) + 4 < cb:
            cv.set(x, cb, WOOD[1])
            cv.set(x, cb + 1, WOOD[1])
            cv.set(x, cb - 1, WOOD[2])
    # janela redonda no frontão
    wy = F - gh * 3 // 5
    for yy in range(wy - 9, wy + 10):
        for xx in range(cx - 9, cx + 10):
            r2 = (xx - cx) ** 2 + (yy - wy) ** 2
            if r2 <= 81:
                c = WOOD[2] if r2 > 52 else (GLASS[2] if xx < cx - 1 and yy < wy - 1 and r2 > 16 else GLASS[1])
                if r2 <= 52 and (xx == cx or yy == wy):
                    c = WOOD[1]
                cv.set(xx, yy, c)
    lights = [["window", [0, wy - (F + upper_h + lower_h)]]]
    # tábuas do frontão (bordas inclinadas), 6 px
    for x in range(xl, xr + 1):
        ry = int(rake(x))
        left = x < cx
        for k in range(6):
            c = (WOOD[3], WOOD[2], WOOD[2], WOOD[1], WOOD[1], WOOD[0])[k] if left else \
                (WOOD[2], WOOD[1], WOOD[1], WOOD[1], WOOD[0], WOOD[0])[k]
            cv.set(x, ry - 1 + k, c)
    # paredes
    wtop = F
    wy1 = F + upper_h + lower_h
    if upper_h:
        cv.rect(x0, F, x1, F + upper_h, PLASTER[1])
        for px in list(range(x0, x1 - 6, max(36, width // (windows * 2 + 1)))) + [x1 - 5]:
            cv.rect(px, F, px + 5, F + upper_h, WOOD[1])
            cv.rect(px, F, px + 1, F + upper_h, WOOD[2])
    tex = brick_tex()
    tp = tex.load()
    st = F + upper_h
    for yy in range(st, wy1):
        for xx in range(x0, x1):
            c = tp[(xx + seed * 17) % tex.width, (yy - st + 6) % tex.height]
            cv.set(xx, yy, c[:3] if c[3] else PLASTER[0])
    draw_quoins(cv, x0, st, wy1)
    draw_quoins(cv, x1 - 8, st, wy1)
    cv.rect(x0 - 2, wy1 - 8, x1 + 2, wy1, STONE[1])
    cv.rect(x0 - 2, wy1 - 8, x1 + 2, wy1 - 7, STONE[3])
    for bx in range(x0 - 2, x1 + 2, 18):
        cv.rect(bx, wy1 - 7, bx + 1, wy1, STONE[0])
    cv.rect(x0 - 2, wy1 - 1, x1 + 2, wy1, STONE[0])
    # viga entre frontão e paredes, e sombra
    cv.rect(x0 - 2, F - 2, x1 + 2, F + 3, WOOD[1])
    cv.rect(x0 - 2, F - 2, x1 + 2, F - 1, WOOD[3])
    cv.rect(x0 - 2, F + 2, x1 + 2, F + 3, WOOD[0])
    cv.shade(x0, F + 3, x1, F + 8, 0.76)
    if upper_h:
        cv.rect(x0 - 1, st - 3, x1 + 1, st + 1, WOOD[1])
        cv.rect(x0 - 1, st - 3, x1 + 1, st - 2, WOOD[3])
        cv.shade(x0, st + 1, x1, st + 4, 0.78)
    # porta e janelas
    dw, dh = 28, min(46, lower_h - 12)
    door_x = cx - dw // 2 + rnd.choice((-1, 1)) * (width // 5 if windows > 2 else 0)
    door_y = wy1 - 8 - dh

    def row_slots(n, avoid):
        out = []
        for i in range(n):
            sx = x0 + 18 + (width - 52) * (i + 0.5) / n
            if avoid is None or abs(sx + 8 - avoid) > 34:
                out.append(int(sx))
        return out
    for sx in row_slots(windows, door_x + dw // 2):
        c = draw_window(cv, sx, door_y + 6, 16, 24, shutters=False)
        lights.append(["window", [c[0] - cx, c[1] - wy1]])
    draw_door(cv, door_x, door_y, dw, dh)
    if upper_h:
        for sx in row_slots(windows, None):
            c = draw_window(cv, sx, F + (upper_h - 22) // 2 + 2, 16, 22)
            lights.append(["window", [c[0] - cx, c[1] - wy1]])
    # chaminés no telhado
    for k in range(chimneys):
        side = -1 if k % 2 == 0 else 1
        ccx = cx + side * (half // 2) - 8
        base_y = int(rake(ccx + 8) - depth * (0.35 + 0.3 * rnd.random()))
        top = base_y - 26
        cv.rect(ccx, top, ccx + 16, base_y, STONE[1])
        cv.rect(ccx, top, ccx + 5, base_y, STONE[2])
        cv.rect(ccx + 12, top, ccx + 16, base_y, STONE[0])
        for yy in range(top + 3, base_y, 6):
            cv.rect(ccx, yy, ccx + 16, yy + 1, (138, 113, 105))
        cv.rect(ccx - 2, top - 4, ccx + 18, top, STONE[3])
        cv.rect(ccx - 2, top - 1, ccx + 18, top, STONE[1])
        cv.rect(ccx + 2, top - 3, ccx + 14, top - 1, (84, 77, 68))
        cv.shade(ccx + 16, top + 4, ccx + 22, base_y + 2, 0.8)
    # fiapos na base
    for xx in range(x0 - 2, x1 + 2):
        if door_x - 9 <= xx < door_x + dw + 9:
            continue
        for k in range(rnd.choice((0, 1, 2, 2, 3, 4, 5))):
            cv.set(xx, wy1 - 1 - k, (SNOW if snow else GRASS)[(k + xx) % 2])
    return cv.im, {"base": [cx, wy1], "foot": [width - 4, wy1 - (pad + gh + depth // 3)],   # o fundo do telhado fica livre (passa-se atrás dele)
                   "door": [door_x + dw // 2 - cx, 0], "lights": lights}


def draw_compound(seed, main, wing, side, forward):
    """Casa em T/L: corpo principal deitado (draw_house, sem frontões) e uma ala de
    frente (draw_house_front) que avança `forward` px para a rua, deslocada para
    `side` (-1 esquerda, 0 meio, 1 direita). A ala fica na frente (por cima) e a
    cumeeira dela corre para trás até o corpo principal."""
    mi, mm = draw_house(seed, *main)
    wi, wm = draw_front_cached(seed + 50, *wing)
    mbx, mby = mm["base"]
    wbx, wby = wm["base"]
    mw = mi.width
    off = side * (mw // 2 - wi.width // 2 - 10)
    # posição da ala no sistema do corpo principal
    wx = mbx + off - wbx
    wy = mby + forward - wby
    top = min(0, wy)
    W = mw
    H = max(mi.height, wy + wi.height) - top
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(mi, (0, -top))
    out.alpha_composite(wi, (wx, wy - top))
    base = [wx + wbx, wy - top + wby]
    lights = []
    for k, (lx, ly) in mm["lights"]:
        lights.append([k, [mbx + lx - base[0], (mby - top) + ly - base[1]]])
    for k, (lx, ly) in wm["lights"]:
        lights.append([k, [lx, ly]])
    # pés: corpo principal (atrás) e ala (na frente), relativos à base
    mfw, mfh = mm["foot"]
    wfw, wfh = wm["foot"]
    feet = [[mbx - mfw / 2 - base[0], (mby - top) - mfh - base[1], mfw, mfh],
            [-wfw / 2, -wfh, wfw, wfh]]
    # partes desenhadas separadas, cada uma no y-sort pela própria base (quem
    # passa ao lado do corpo principal, acima da base da ala, fica na frente dele)
    parts = [(mi, [-base[0], -top - base[1]], [mbx - base[0], (mby - top) - base[1]]),
             (wi, [wx - base[0], wy - top - base[1]], [0, 0])]
    return out, {"base": base, "foot": [mfw, mfh + forward], "feet": feet,
                 "door": wm["door"], "lights": lights, "_parts": parts}


def draw_front_cached(*a):
    return draw_house_front(*a)


ROOF_SHUTTER = [(55, 80, 79), (68, 101, 92), (88, 125, 106)]

SPECS = [
    # frente para a rua: nome, largura, profundidade, frontão, andar de cima, térreo, telhado, janelas, chaminés
    ("cottage_red", "front", 176, 104, 64, 0, 72, "red", 2, 1),
    ("cottage_straw", "front", 176, 96, 60, 0, 72, "straw", 2, 1),
    ("cottage_teal", "front", 176, 104, 64, 0, 72, "teal", 2, 1),
    ("manor_red", "front", 216, 136, 80, 54, 72, "red", 3, 1),
    ("manor_slate", "front", 216, 136, 80, 54, 72, "slate", 3, 2),
    ("manor_teal", "front", 216, 136, 80, 54, 72, "teal", 3, 1),
    # em T/L: corpo deitado (largura, água da frente, água de trás, andar de cima, térreo, janelas,
    # chaminés) + ala de frente (largura, profundidade, frontão, andar de cima, térreo, janelas),
    # lado da ala, quanto ela avança
    ("grand_slate", "compound", "slate", (296, 96, 44, 60, 80, 4, 2), (152, 88, 64, 54, 76, 2), -1, 70),
    ("grand_red", "compound", "red", (296, 96, 44, 60, 80, 4, 2), (152, 88, 64, 54, 76, 2), 1, 70),
    ("hall_teal", "compound", "teal", (336, 108, 50, 64, 84, 4, 2), (168, 96, 70, 58, 80, 2), 0, 80),
    ("snow_cottage", "front", 176, 104, 64, 0, 72, "snow", 2, 1),
    ("snow_manor", "front", 216, 136, 80, 54, 72, "snow", 3, 2),
    ("snow_grand", "compound", "snow", (296, 96, 44, 60, 80, 4, 2), (152, 88, 64, 54, 76, 2), 1, 70),
]


# ─── Props da vila (mesma linguagem: sem contorno, 3-4 tons por material) ────



def draw_lamp_post():
    cv = Canvas(16, 58)
    # base de pedra
    cv.rect(3, 50, 13, 57, STONE[1])
    cv.rect(3, 50, 13, 51, STONE[3])
    cv.rect(3, 51, 5, 57, STONE[2])
    cv.rect(11, 51, 13, 57, STONE[0])
    cv.rect(3, 56, 13, 57, STONE[0])
    # poste de madeira escura
    cv.rect(6, 18, 10, 50, WOOD[1])
    cv.rect(6, 18, 7, 50, WOOD[2])
    cv.rect(9, 18, 10, 50, WOOD[0])
    for y in (26, 40):
        cv.rect(5, y, 11, y + 2, IRON[1])
        cv.rect(5, y, 11, y + 1, IRON[2])
    # lampião: chapéu, vidro aceso, base
    cv.rect(3, 4, 13, 6, IRON[1])
    cv.rect(5, 2, 11, 4, IRON[1])
    cv.rect(6, 1, 10, 2, IRON[2])
    cv.rect(3, 4, 13, 5, IRON[2])
    cv.rect(4, 6, 12, 15, IRON[0])
    cv.rect(5, 6, 11, 14, FLAME[1])
    cv.rect(6, 7, 10, 12, FLAME[0])
    cv.rect(7, 8, 9, 10, (253, 240, 220))
    cv.rect(7, 6, 9, 14, (200, 140, 70))        # haste no meio do vidro
    cv.rect(7, 8, 9, 10, (253, 240, 220))
    cv.rect(3, 15, 13, 17, IRON[1])
    cv.rect(3, 15, 13, 16, IRON[2])
    cv.rect(7, 17, 9, 18, IRON[0])
    return cv.im, {"base": [8, 56], "foot": [12, 8], "lights": [["lamp", [0, -46]]]}


def draw_barrel():
    cv = Canvas(20, 25)
    light, mid, dark, deep = (170, 136, 106), WOOD[3], WOOD[2], WOOD[1]
    for y in range(4, 24):
        bulge = 1 if 9 <= y <= 18 else 0
        x0, x1 = 2 - bulge, 18 + bulge
        n = x1 - x0
        for x in range(x0, x1):
            t = (x - x0) / (n - 1)
            c = light if t < 0.25 else (mid if t < 0.6 else (dark if t < 0.88 else deep))
            if (x - x0) in (5, 10, 14) and y not in (8, 9, 18, 19):
                c = {light: mid, mid: dark, dark: deep, deep: deep}[c]   # junta das aduelas
            if y in (8, 9, 18, 19):                                       # aros de ferro
                c = IRON[2] if t < 0.3 else (IRON[1] if t < 0.85 else IRON[0])
                if y in (9, 19):
                    c = IRON[0] if t > 0.5 else IRON[1]
            if y == 23:
                c = deep
            cv.set(x, y, c)
    # tampa: elipse clara com borda
    for y in range(1, 7):
        for x in range(2, 18):
            dx, dy = (x - 9.5) / 8.0, (y - 4.0) / 3.0
            d = dx * dx + dy * dy
            if d <= 1.0:
                cv.set(x, y, dark if d > 0.62 else (STONE[2] if dy < 0.2 else STONE[1]))
    return cv.im, {"base": [10, 24], "foot": [16, 8]}


def draw_bench(w=58):
    cv = Canvas(w, 28)
    hi = (180, 152, 122)
    # encosto: duas tábuas
    for y0 in (2, 7):
        cv.rect(2, y0, w - 2, y0 + 4, WOOD[3])
        cv.rect(2, y0 + 3, w - 2, y0 + 4, WOOD[2])
        cv.rect(2, y0, w - 2, y0 + 1, hi)
    for x in (5, w - 8):
        cv.rect(x, 2, x + 3, 16, WOOD[1])
        cv.rect(x, 2, x + 1, 16, WOOD[2])
    # assento
    cv.rect(1, 14, w - 1, 20, WOOD[3])
    cv.rect(1, 14, w - 1, 15, hi)
    cv.rect(1, 17, w - 1, 18, WOOD[2])
    cv.rect(1, 19, w - 1, 21, WOOD[1])
    # pés
    for x in (5, w - 8):
        cv.rect(x, 21, x + 3, 27, WOOD[1])
        cv.rect(x, 21, x + 1, 27, WOOD[2])
    return cv.im, {"base": [w // 2, 26], "foot": [w - 6, 10]}


PROPS = [("lamp_post", draw_lamp_post), ("barrel", draw_barrel), ("bench", draw_bench)]


# vidro -> vidro aceso (luz de dentro da casa): lintel em sombra laranja,
# vidro amarelo quente, reflexos quase brancos
LIT = {GLASS[0]: (182, 108, 54), GLASS[1]: (244, 184, 94), GLASS[2]: (255, 224, 158)}


def night_overlay(sheet):
    """Mesma grade de houses.png, transparente exceto as janelas: o vidro aceso e,
    em volta dele (1 px), a moldura pegando um pouco da luz."""
    w, h = sheet.size
    src = sheet.load()
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = out.load()
    lit = set()
    for y in range(h):
        for x in range(w):
            p = src[x, y]
            if p[3] and p[:3] in LIT:
                c = LIT[p[:3]]
                # metade de baixo do vidro um tom mais clara, em pontilhado
                below = src[x, y - 3] if y >= 3 else (0, 0, 0, 0)
                if p[:3] == GLASS[1] and below[:3] in LIT and (x + y) % 2 == 0:
                    c = tuple(min(255, v + 10) for v in c)
                px[x, y] = c + (255,)
                lit.add((x, y))
    # luz fraca que vaza na parede em volta da janela: some em ~7 px, em
    # pontilhado (2x2), mais forte embaixo (peitoril) do que em cima
    R = 7
    best = {}
    for x, y in lit:
        for dy in range(-R + 2, R + 2):
            for dx in range(-R, R + 1):
                q = (x + dx, y + dy)
                if q in lit:
                    continue
                d = max(abs(dx), abs(dy - 1) * 1.2)
                if d <= R and d < best.get(q, 99):
                    best[q] = d
    for (qx, qy), d in best.items():
        if not (0 <= qx < w and 0 <= qy < h) or not src[qx, qy][3]:
            continue
        k = 1.0 - d / (R + 1)
        bay = ((qx % 2) * 2 + (qy % 2) * 3) % 4 / 4.0 + 0.125
        if k * 1.15 < bay:
            continue
        a = 34 + int(56 * k)
        px[qx, qy] = (255, 192, 112, a)
    return out


def main():
    ims = []
    for i, spec in enumerate(SPECS):
        name, style = spec[0], spec[1]
        if style == "front":
            w, depth, gh, uh, lh, roof, win, chim = spec[2:]
            im, meta = draw_house_front(100 + i, w, depth, gh, uh, lh, roof, win, chim)
        elif style == "compound":
            roof, (w, rh, bh, uh, lh, win, chim), (ww, wd, wgh, wuh, wlh, wwin), side, fwd = spec[2:]
            im, meta = draw_compound(100 + i, (w, rh, uh, lh, roof, win, 0, chim, bh),
                                     (ww, wd, wgh, wuh, wlh, roof, wwin, 0), side, fwd)
        else:
            w, rh, bh, uh, lh, roof, win, gab, chim = spec[2:]
            im, meta = draw_house(100 + i, w, rh, uh, lh, roof, win, gab, chim, back_h=bh)
        ims.append((name, im, meta))
    for name, fn in PROPS:
        im, meta = fn()
        ims.append((name, im, meta))
    W = 2048
    x = y = rowh = 0
    place = []
    def slot(im):
        nonlocal x, y, rowh
        if x + im.width > W:
            x, y = 0, y + rowh + 2
            rowh = 0
        at = (x, y)
        x += im.width + 2
        rowh = max(rowh, im.height)
        return at

    for name, im, meta in ims:
        if "_parts" in meta:
            meta = dict(meta)
            parts = []
            for pim, origin, sort in meta.pop("_parts"):
                parts.append((pim, slot(pim), origin, sort))
            place.append((name, None, meta, parts, None))
        else:
            place.append((name, im, meta, None, slot(im)))
    sheet = Image.new("RGBA", (W, y + rowh), (0, 0, 0, 0))
    variants = []
    for name, im, meta, parts, at in place:
        if parts:
            meta["parts"] = []
            for pim, (px, py), origin, sort in parts:
                sheet.paste(pim, (px, py))
                meta["parts"].append({"rect": [px, py, pim.width, pim.height], "origin": origin, "sort": sort})
            im = None
            px, py = parts[-1][1]
            im = parts[-1][0]
        else:
            px, py = at
            sheet.paste(im, (px, py))
        if "door" in meta and name not in dict(PROPS):
            # à noite a casa não tem uma luz por janela (o vidro aceso vem de
            # houses_night.png); só um brilho fraco no chão em frente à porta
            meta = dict(meta, lights=[["door", [meta["door"][0], 10]]])
        variants.append(dict(id=name, width=im.width, rect=[px, py, im.width, im.height], **meta))
    sheet.save(OUT_PNG, optimize=True)
    night_overlay(sheet).save(OUT_NIGHT, optimize=True)
    with open(OUT_JSON, "w") as f:
        json.dump({"res": 1, "sheet": "houses.png", "night": "houses_night.png", "variants": variants}, f, indent=1)
    print("casas:", len(variants), sheet.size)


if __name__ == "__main__":
    main()
