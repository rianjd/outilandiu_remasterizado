"""Humano a partir do molde do usuário (assets_src/humano_ref/molde_vistas_original.png).

1) extrai as 4 vistas na grade real (pixel = 10,5 px na imagem) em 3 tons;
2) pinta cada vista como humano, sem contorno: claro = cor base, médio = sombra; o escuro
   da borda copia o tom vizinho de dentro e o escuro de dentro vira sombra.
Saída: assets_src/humano_ref/h_{vista}.png
"""
import os

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(__file__), "..", "..", "assets_src", "humano_ref")
P, OX, OY = 10.5, 0.0, 167.5
VIEWS = {"frente_diag": (6, 26), "frente": (37, 59), "costas_diag": (70, 89), "costas": (101, 123)}
TONES = np.array([(71, 66, 77), (55, 50, 63), (30, 28, 42)])     # claro, médio, escuro

PAL = {  # base, sombra, sombra funda
    "skin": ((240, 192, 150), (208, 150, 112), (168, 112, 86)),
    "hair": ((116, 70, 48), (88, 52, 40), (62, 36, 30)),
    "shirt": ((60, 104, 160), (44, 80, 128), (32, 58, 98)),
    "pants": ((112, 84, 70), (84, 62, 54), (60, 44, 40)),
    "boots": ((86, 56, 44), (64, 42, 36), (44, 30, 26)),
    "belt": ((150, 108, 60), (118, 84, 48), (86, 62, 38)),
}
EYE = ((74, 42, 30), (156, 100, 62))       # castanho, brilho embaixo
HAIR_LIGHT = (152, 98, 66)

# Penteado: mechas no topo (2 linhas acima da cabeça), franja com pontas caindo na testa,
# nuca recortada. H base, h sombra, L brilho; "." mantém o que está embaixo.
# A linha 0 do mapa é 2 linhas acima do topo da cabeça.
HAIR = {
    "frente": """
.........H..H.........
......HH.HHHHH.H......
.....HHHHHHHHHHHH.....
....HHHLLHHHHHHHHH....
...HHHLLHHHHHHHHHHH...
...HHHHHHHHHHHHHHhH...
..HHHHHHHHHHHHHHHhHH..
..HHHhHHHHhHHHHhhHHH..
..HHH.hHHH.hHHHh.hHH..
..HH...hH...hH....HH..
..Hh....h.....h...hH..
..h...............h...""",
    "frente_diag": """
........H..H........
.....HH.HHHHH.H.....
.....HHHHHHHHHH.....
....HLLHHHHHHHHH....
...HLLHHHHHHHHHHH...
..HHHHHHHHHHHHHhHH..
..HHHHHHHHHHHHHhHHH.
.HHHhHHHhHHHhHHhHHH.
.HH.hHH..hH.HHHHhHH.
.H...h....h..HHHhHH.
.h...........HHhHHH.
..............HhHHH.
..............HHhHH.
..............hHHhH.
...............hHH..
................h...""",
    "costas_diag": """
.........H..H......
......HH.HHHHH.H...
......HHHHHHHHH....
.....HHHHHHHHHHH...
....HHHHHHHHHHHHH..
...HHHHhHHHHHHHHHH.
..HHHHHhHHHHhHHHHH.
..HHHHhHHHHHhHHHHH.
.HHHHHhHHHHHHhHHHHH
.HHHHHHHHhHHHhHHHHH
.h..HHHHHhHHHHHHHHH
.h..HhHHHHHHHHHHHhH
....hHHHHHHHHHHHHhH
....HhHHHhHHHHHHhHH
....HhHHHhHHHhHHhH.
....hHhHHhHHhHHhHH.
....h.hHh.HhH.hH...
......h...h...h....""",
    "costas": """
.........H..H.........
......HH.HHHHH.H......
.....HHHHHHHHHHHH.....
....HHHHHHHHHHHHHH....
...HHHHHHHHHHHHHHHH...
...HHHHhHHHHHHHHHHH...
..HHHHHhHHHHHhHHHHHH..
..HHHHhHHHHHHhHHHHHH..
..HHHHhHHHHHHHhHHHHH..
..HHHHHHHHhHHHhHHHHH..
..HHHHHHHHhHHHHHHHHH..
..HhHHHHHHHHHHHHHHhH..
..HhHHHHHHHHHHHHHHhH..
..HHhHHHHHHHHHHHHhHH..
..HHhHHhHHHHhHHHhHHH..
...HHhHHhHHhHHHhHHH...
...hH.hHHhHHhHh.hHh...
......h..h..h.........""",
}


def extract():
    a = np.asarray(Image.open(os.path.join(SRC, "molde_vistas_original.png")).convert("RGBA")).astype(int)
    ny = int((620 - OY) // P)
    out = {}
    for name, (x0, x1) in VIEWS.items():
        t = np.full((ny, x1 - x0), -1)
        for j in range(ny):
            for i in range(x1 - x0):
                cy, cx = int(OY + (j + .5) * P), int(OX + (x0 + i + .5) * P)
                b = a[cy - 2:cy + 3, cx - 2:cx + 3].reshape(-1, 4)
                if b[:, 3].mean() > 128 and b[:, :3].sum(1).mean() < 450:
                    c = np.median(b[:, :3], 0)
                    t[j, i] = ((TONES - c) ** 2).sum(1).argmin()
        ys = np.nonzero((t >= 0).any(1))[0]
        out[name] = t[ys.min():ys.max() + 1]
    return out


# regiões por vista: (y, x, largura) -> peça. Linhas contadas do topo da vista.
def region(view, y, x, w):
    back = view.startswith("costas")
    if y <= 16:                                   # cabeça (o cabelo é o penteado, por cima)
        return "skin"
    if y <= 18:
        return "skin"                             # pescoço
    if y >= 37:
        return "boots"
    if y >= 32:
        return "pants"
    # tronco e braços
    arm_l, arm_r = {"frente": (5, 16), "costas": (5, 16), "frente_diag": (4, 13),
                    "costas_diag": (6, 15)}[view]
    is_arm = x <= arm_l or x >= arm_r
    if is_arm and y >= 29:
        return "skin"                             # mãos
    if y == 31 and not is_arm:
        return "belt"
    return "shirt"


def paint(view, t):
    h, w = t.shape
    out = np.zeros((h, w, 4), np.uint8)
    def edge(y, x):
        return any(not (0 <= y + dy < h and 0 <= x + dx < w) or t[y + dy, x + dx] < 0
                   for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))
    def inner_tone(y, x):
        nb = [int(t[y + dy, x + dx]) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
              if 0 <= y + dy < h and 0 <= x + dx < w and t[y + dy, x + dx] in (0, 1)]
        return max(nb) if nb else 1               # o mais escuro de dentro: sem aro claro

    for y in range(h):
        for x in range(w):
            if t[y, x] >= 0:
                k = int(t[y, x])
                if k == 2:                        # sem contorno: borda copia o tom de dentro, escuro de dentro -> sombra
                    k = inner_tone(y, x) if edge(y, x) else 1
                out[y, x, :3] = PAL[region(view, y, x, w)][k]
                out[y, x, 3] = 255
    eyes = {"frente": [7, 14], "frente_diag": [3, 9]}.get(view)    # frente: rosto cols 2-19
    for x in eyes or []:
        out[10, x, :3], out[11, x, :3] = EYE
    # penteado (2 linhas a mais no topo), numa camada à parte
    out = np.concatenate([np.zeros((2, w, 4), np.uint8), out])
    hair = np.zeros_like(out)
    hp = PAL["hair"]
    cols = {"H": hp[0], "h": hp[1], "L": HAIR_LIGHT}
    for y, row in enumerate(HAIR[view].strip("\n").splitlines()):
        for x, c in enumerate(row):
            if c in cols and (y < 2 or out[y, x, 3]):
                hair[y, x, :3] = cols[c]
                hair[y, x, 3] = 255
    return out, hair


def over(a, b):
    m = b[..., 3] > 0
    a = a.copy()
    a[m] = b[m]
    return a


def views():
    """{vista: (corpo careca, cabelo)} já pintados, mesmo tamanho, pé na última linha."""
    return {name: paint(name, t) for name, t in extract().items()}


if __name__ == "__main__":
    for name, (body, hair) in views().items():
        Image.fromarray(over(body, hair)).save(os.path.join(SRC, f"h_{name}.png"))
        print(name, body.shape)
