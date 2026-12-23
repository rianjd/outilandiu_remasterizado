#!/usr/bin/env python3
"""Árvores do pack (images/pack/Plants.png) prontas para o jogo.

Escreve:
  images/pack/trees.png   — cada árvore/toco recortado numa célula própria
                            (normais + versões com neve), 32 px por tile
  images/pack/trees.json  — por variante: região na folha, base do tronco
                            (origem do nó no jogo), linha da copa (vento),
                            toco correspondente, se é de neve e a cor das
                            folhas que caem no corte ("" = árvore seca)

Plants.png: 5 linhas de cor (verde, amarelo, verde-escuro, outono, oliva), cada
uma com 6 árvores grandes, tocos, arbustos e 2 pinheirinhos. ChoppableTree lê
o json; build_world.py sorteia as variantes ao plantar a floresta.
"""
import json
import os

import numpy as np
from PIL import Image

import flora

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "images", "pack", "Plants.png")
OUT_PNG = os.path.join(ROOT, "images", "pack", "trees.png")
FM_SRC = os.path.join(ROOT, "assets_src", "forgotten_memories", "Trees_seperated.png")
# árvores do Forgotten Memories (faixa do meio: árvore inteira + toco embaixo), da esquerda p/ direita
FM_TREES = [("rust", "tree"), ("teal", "tree"), ("birch", "tree"), ("fir", "pine"), ("willow", "tree")]
FM_BAND = (270, 500)
OUT_JSON = os.path.join(ROOT, "images", "pack", "trees.json")

COLORS = ["green", "yellow", "dark", "autumn", "olive"]
ROW_H = 205          # altura aproximada de cada linha de cor no Plants.png
TREE_MIN = 3000      # componentes com mais pixels que isso são árvores grandes
PINE = (900, 1200)   # pinheirinhos
STUMP = (440, 500)   # toco com raízes (o arbusto pequeno tem ~514)


def components(im):
    w, h = im.size
    a = im.getchannel("A").load()
    seen = bytearray(w * h)
    out = []
    for y in range(h):
        for x in range(w):
            if a[x, y] == 0 or seen[y * w + x]:
                continue
            st = [(x, y)]
            seen[y * w + x] = 1
            n, x0, y0, x1, y1 = 0, x, y, x, y
            while st:
                px, py = st.pop()
                n += 1
                x0, y0, x1, y1 = min(x0, px), min(y0, py), max(x1, px), max(y1, py)
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        qx, qy = px + dx, py + dy
                        if 0 <= qx < w and 0 <= qy < h and a[qx, qy] and not seen[qy * w + qx]:
                            seen[qy * w + qx] = 1
                            st.append((qx, qy))
            out.append((x0, y0, x1 + 1, y1 + 1, n))
    return out


def base_of(crop):
    """Pé do tronco: centro dos pixels cheios (sombra não conta) nas últimas linhas, 2 px acima do fim."""
    w, h = crop.size
    a = crop.getchannel("A").load()
    bottom = max(y for y in range(h) for x in range(w) if a[x, y] >= 200)
    xs = [x for y in range(max(0, bottom - 5), bottom + 1) for x in range(w) if a[x, y] >= 200]
    return round(sum(xs) / len(xs)), bottom - 2


def canopy_line(crop):
    """Linha onde a copa acaba (abaixo dela só o tronco, que não balança)."""
    w, h = crop.size
    a = crop.getchannel("A").load()
    widths = [sum(1 for x in range(w) if a[x, y]) for y in range(h)]
    top = max(widths)
    for y in range(h - 1, -1, -1):
        if widths[y] > top * 0.45:
            return y
    return h // 2


def is_leaf(r, g, b):
    # tronco/raiz: roxo-amarronzado (r >= g e b alto em relação a g)
    return not (r > g and b > g * 0.8)


def snowy(crop):
    """Copa coberta de neve: luz de cima vira neve, meio-tom azul-acinzentado,
    sombra continua verde-escura. Tronco igual."""
    px = crop.load()
    w, h = crop.size
    lum = []
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a and is_leaf(r, g, b):
                lum.append(0.3 * r + 0.59 * g + 0.11 * b)
    if not lum:
        return crop
    lum.sort()
    t1, t2 = lum[len(lum) * 50 // 100], lum[len(lum) * 74 // 100]
    out = crop.copy()
    po = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if not a or not is_leaf(r, g, b):
                continue
            L = 0.3 * r + 0.59 * g + 0.11 * b
            if L >= t2:
                po[x, y] = (236, 242, 246, a)
            elif L >= t1:
                po[x, y] = (186, 202, 212, a)
            else:
                po[x, y] = (round(r * 0.75), round(g * 0.8), round(b * 0.9), a)
    return out


def fm_cells():
    """Árvores do Forgotten Memories: mesmo estilo (sem contorno, sombreado suave)."""
    if not os.path.exists(FM_SRC):
        return []
    im = Image.open(FM_SRC).convert("RGBA")
    band = [c for c in components(im) if c[4] > 30 and FM_BAND[0] <= c[1] < FM_BAND[1]]
    trees = sorted([c for c in band if c[3] - c[1] > 60], key=lambda c: c[0])
    stumps = [c for c in band if c[3] - c[1] <= 60]
    out = []
    for (color, kind), c in zip(FM_TREES, trees):
        mid = (c[0] + c[2]) / 2
        st = min(stumps, key=lambda s: abs((s[0] + s[2]) / 2 - mid) + (0 if s[1] > c[1] else 999))
        names = [color] if kind == "tree" else ["rust", "teal", "birch"]   # pinheiro entra nos 3 tons
        for col in names:
            out.append(({"id": f"{col}_{kind}{0 if kind == 'tree' else 9}", "color": col, "kind": kind,
                         "size": c[4], "snow": False}, im.crop(c[:4]), (im, st)))
    return out


EPIC_SRC = os.path.join(ROOT, "assets_src", "epic_rpg", "Props", "Atlas-Props.png")
# árvores grandes do EPIC RPG (Atlas-Props.png): cor nova; o Epic não tem toco,
# usa o da árvore parecida (rust, Forgotten Memories: tronco marrom, corte claro)
EPIC_TREES = [("gold", (9, 1, 112, 185)), ("sage", (137, 1, 240, 185))]
EPIC_STUMP_OF = "rust_tree0"


def epic_cells(cells):
    if not os.path.exists(EPIC_SRC):
        return []
    im = Image.open(EPIC_SRC).convert("RGBA")
    stump = next((st for m, _, st in cells if m["id"] == EPIC_STUMP_OF), None)
    return [({"id": f"{col}_tree0", "color": col, "kind": "tree", "size": (r[2] - r[0]) * (r[3] - r[1]),
              "snow": False}, im.crop(r), stump) for col, r in EPIC_TREES]


def main():
    im = Image.open(SRC).convert("RGBA")
    comps = [c for c in components(im) if c[4] > 30]
    rows = {i: [] for i in range(len(COLORS))}
    for c in comps:
        rows[min(len(COLORS) - 1, c[1] // ROW_H)].append(c)
    cells = []      # (variant dict sem rect, crop)
    for ri, color in enumerate(COLORS):
        row = sorted(rows[ri], key=lambda c: c[0])
        big = [c for c in row if c[4] >= TREE_MIN]
        pines = [c for c in row if PINE[0] <= c[4] <= PINE[1] and c[3] - c[1] > c[2] - c[0]]
        stumps = [c for c in row if STUMP[0] <= c[4] <= STUMP[1]]
        stump = stumps[0] if stumps else None
        for kind, group in (("tree", big), ("pine", pines)):
            for si, c in enumerate(group):
                cells.append(({"id": f"{color}_{kind}{si}", "color": color, "kind": kind,
                               "size": c[4], "snow": False}, im.crop(c[:4]), stump))
                if color == "dark":
                    cells.append(({"id": f"snow_{kind}{si}", "color": "snow", "kind": kind,
                                   "size": c[4], "snow": True}, snowy(im.crop(c[:4])), stump))
    cells += fm_cells()
    cells += epic_cells(cells)
    # flora de cada bioma (tools/world/flora.json): parte das árvores acima
    fontes = {m["id"]: (np.array(c), base_of(c)) for m, c, _ in cells}
    toco = np.array(im.crop(next(st for m, _, st in cells if m["id"] == "green_tree0")[:4]))
    cells += flora.arvores(fontes, toco)
    # folha: uma linha por variante + o toco ao lado (empacotamento simples em prateleiras)
    pad = 2
    sheet_w = 1024
    x = y = shelf = 0
    placed = []
    for meta, crop, stump in cells:
        if isinstance(stump, Image.Image):
            sc = stump
        elif isinstance(stump, tuple) and len(stump) == 2:
            sc = stump[0].crop(stump[1][:4])
        else:
            sc = im.crop(stump[:4]) if stump else None
        if meta["snow"] and sc is not None:
            sc = snowy(sc)
        need = crop.width + pad + (sc.width + pad if sc else 0)
        if x + need > sheet_w:
            x, y, shelf = 0, y + shelf + pad, 0
        placed.append((meta, crop, (x, y), sc, (x + crop.width + pad, y + crop.height - (sc.height if sc else 0))))
        x += need
        shelf = max(shelf, crop.height)
    sheet = Image.new("RGBA", (sheet_w, y + shelf), (0, 0, 0, 0))
    variants = []
    for meta, crop, (cx, cy), sc, (sx, sy) in placed:
        sheet.alpha_composite(crop, (cx, cy))
        v = dict(meta)
        bx, by = v.pop("base", None) or base_of(crop)
        a = np.array(crop)
        v.setdefault("leaf", flora.cor_da_folha(a, flora.e_folha(a)))
        v.update({"rect": [cx, cy, crop.width, crop.height], "base": [bx, by],
                  "canopy_y": canopy_line(crop)})
        if sc:
            sheet.alpha_composite(sc, (sx, sy))
            v["stump"] = {"rect": [sx, sy, sc.width, sc.height], "base": list(base_of(sc))}
        variants.append(v)
    sheet.save(OUT_PNG, optimize=True)
    with open(OUT_JSON, "w") as f:
        json.dump({"res": 1, "variants": variants}, f, indent=1)
    print(f"{len(variants)} variantes -> {os.path.relpath(OUT_PNG, ROOT)} {sheet.size}")


if __name__ == "__main__":
    main()
