"""Casas do pack (tools/world/pack_houses.py) no lugar das casas antigas.

As casas antigas são tiles de house.png / snow_houses.png espalhados por várias
camadas. Aqui cada grupo conexo desses tiles sai do mapa (em memória: o .tmj não
muda) e vira um ou mais objetos {"kind": "house", "v": <variante>} do chunk,
com a base no meio da frente do grupo antigo. O World cria um PackHouse por
objeto (sprite + colisão).

Grupo muito largo (várias casas encostadas) vira várias casas lado a lado.
"""
import json
import os
import random

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
META = os.path.join(ROOT, "images", "pack", "houses.json")
HOUSE_TEX = {"house.png": "green", "snow_houses.png": "snow"}
# construções dentro de outros atlas: retângulos de tiles (x0, y0, x1, y1 inclusive)
HOUSE_RECTS = {"grass.png": [(12, 5, 22, 13), (23, 6, 27, 14), (6, 21, 11, 30), (12, 22, 22, 30)]}


def _house_kind(ts, local):
    name = os.path.basename(ts.texture)
    if name in HOUSE_TEX:
        return HOUSE_TEX[name]
    for x0, y0, x1, y1 in HOUSE_RECTS.get(name, ()):
        ax, ay = ts.atlas(local)
        if x0 <= ax <= x1 and y0 <= ay <= y1:
            return "green"
    return None
SEED = 4242


def _components(cells):
    seen, out = set(), []
    for c in cells:
        if c in seen:
            continue
        stack, comp = [c], []
        seen.add(c)
        while stack:
            x, y = stack.pop()
            comp.append((x, y))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    n = (x + dx, y + dy)
                    if n in cells and n not in seen:
                        seen.add(n)
                        stack.append(n)
        out.append(comp)
    return out


def strip_and_place(src, tile, cs, ground_layer):
    """Remove os tiles das casas antigas; devolve ({chunk: [objetos]}, células sólidas
    {(tx, ty)} sob as casas novas, n_casas, n_tiles)."""
    variants = [v for v in json.load(open(META))["variants"]
                if any(k in v["id"] for k in ("cottage", "manor", "grand", "hall"))]
    cells = {}                                   # (x, y) -> "green"/"snow"
    removed = 0
    for layer in src.tile_layers:
        if layer["name"] == ground_layer:
            continue
        data, W = layer["data"], layer["width"]
        for i, raw in enumerate(data):
            if not raw:
                continue
            ts, local = src.resolve(raw & 0x1FFFFFFF)
            kind = _house_kind(ts, local)
            if kind:
                cells.setdefault((i % W, i // W), kind)
    rng = random.Random(SEED)
    out, total, solid = {}, 0, set()
    cands = []
    for comp in sorted(_components(cells)):
        if len(comp) < 6:
            continue                             # pedacinho (parte de banco etc.): fica
        xs = [p[0] for p in comp]
        ys = [p[1] for p in comp]
        x0, x1, y1 = min(xs), max(xs) + 1, max(ys) + 1
        y0 = min(ys)
        comp_set = set(comp)
        for layer in src.tile_layers:           # os tiles da casa antiga saem
            if layer["name"] == ground_layer:
                continue
            data, W = layer["data"], layer["width"]
            for (tx, ty) in comp_set:
                raw = data[ty * W + tx]
                if raw and _house_kind(*src.resolve(raw & 0x1FFFFFFF)):
                    data[ty * W + tx] = 0
                    removed += 1
        # o que ficou preso na casa antiga (tochas, janelas, chaminés de outros
        # atlas) sai junto: tudo acima do chão dentro do retângulo (+1 dos lados)
        for layer in src.tile_layers:
            if layer["name"] == ground_layer:
                continue
            data, W = layer["data"], layer["width"]
            for ty in range(y0 + 1, y1):          # a linha do topo fica (banco encostado)
                for tx in range(max(0, x0 - 1), min(W, x1 + 1)):
                    if data[ty * W + tx]:
                        data[ty * W + tx] = 0
                        removed += 1
        snow = sum(1 for p in comp if cells[p] == "snow") * 2 > len(comp)
        pool = [v for v in variants if v["id"].startswith("snow")] if snow else \
               [v for v in variants if not v["id"].startswith("snow")]
        width_px = (x1 - x0) * tile
        n = max(1, round(width_px / 300))
        slot = width_px / n
        big = len(comp) / n >= 140                  # casa antiga grande -> casarão
        for k in range(n):
            if big:
                fits = [v for v in pool if "cottage" not in v["id"]]
            else:
                fits = [v for v in pool if "cottage" in v["id"] or "manor" in v["id"]]
            v = rng.choice(fits or pool)
            px = x0 * tile + slot * (k + 0.5)
            py = y1 * tile - 2
            cands.append((v, px, py))
    # casas grandes primeiro; a que encavala numa já posta sai
    def area(v):
        rs = [p["rect"] for p in v["parts"]] if "parts" in v else [v["rect"]]
        return sum(r[2] * r[3] for r in rs)
    cands.sort(key=lambda c: -area(c[0]))
    kept = []
    for v, px, py in cands:
        feet = v.get("feet") or [[-v["foot"][0] / 2, -v["foot"][1], v["foot"][0], v["foot"][1]]]
        rects = [(px + fx, py + fy, px + fx + fw, py + fy + fh) for fx, fy, fw, fh in feet]
        # encavalar só conta na parte de baixo do pé (as paredes); o fundo do
        # telhado de uma pode ficar atrás da outra
        core = [(a, d - (d - b) * 0.75, c, d) for a, b, c, d in rects]
        if any(r[0] < q[2] - 8 and q[0] < r[2] - 8 and r[1] < q[3] - 8 and q[1] < r[3] - 8
               for r in core for q in kept):
            continue
        kept.extend(core)
        c = (int(px // (cs * tile)), int(py // (cs * tile)))
        out.setdefault(c, []).append({
            "kind": "house", "v": v["id"],
            "x": round(px - c[0] * cs * tile, 1), "y": round(py - c[1] * cs * tile, 1)})
        total += 1
        for (ax, ay, bx, by) in rects:
            for ty in range(int(ay // tile), int(by // tile) + 1):
                for tx in range(int(ax // tile), int(bx // tile) + 1):
                    cxp, cyp = tx * tile + tile / 2, ty * tile + tile / 2
                    if ax <= cxp <= bx and ay <= cyp <= by:
                        solid.add((tx, ty))
    return out, solid, total, removed
