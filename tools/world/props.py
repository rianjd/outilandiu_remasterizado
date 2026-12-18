"""Props do pack (images/pack/Props.png) no lugar de peças antigas do mapa.

Cada regra diz: tiles de um atlas antigo dentro de um retângulo (em tiles) ->
prop do pack. Cada grupo conexo desses tiles sai do mapa (em memória) e vira
um objeto {"kind": "prop", "v": <prop>} com a base no meio do pé do grupo
antigo; as células sob o pé do prop ficam sólidas. O World cria um PackSprite.

Também grava images/pack/props.json (recortes do Props.png, base e pé).
"""
import json
import os

HOUSES_META = os.path.join(os.path.dirname(__file__), "..", "..", "images", "pack", "houses.json")


def _foot(pid):
    """pé de colisão do prop: Props.png (tabela PROPS) ou houses.json ("houses:id")."""
    if pid.startswith("houses:"):
        vid = pid.split(":", 1)[1]
        for v in json.load(open(HOUSES_META))["variants"]:
            if v["id"] == vid:
                return v["foot"]
        raise KeyError(pid)
    return PROPS[pid][1]

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
META = os.path.join(ROOT, "images", "pack", "props.json")

# prop -> (x, y, w, h) no Props.png, pé de colisão (largura, profundidade) em px
PROPS = {
    "angel_l":     ((205, 16, 51, 160), (40, 22)),
    "angel_r":     ((304, 16, 51, 160), (40, 22)),
    "obelisk":     ((16, 16, 32, 80), (24, 12)),
    "pillar_bits": ((86, 56, 46, 40), (36, 10)),
    "pillar_down": ((152, 41, 40, 56), (30, 12)),
    "rune_stone":  ((400, 64, 32, 112), (28, 14)),
    "shrine":      ((208, 198, 31, 46), (26, 10)),
    "gazebo":      ((335, 207, 82, 88), (74, 30)),
    "rock_big_a":  ((2, 376, 59, 70), (50, 18)),
    "rock_big_b":  ((113, 380, 59, 66), (50, 18)),
}

# (atlas, (x0, y0, x1, y1) inclusive em tiles) -> props (alterna entre eles)
RULES = [
    ("magecity.png", (4, 24, 5, 29), ["angel_l", "angel_r"]),     # estátua
    ("magecity.png", (10, 82, 11, 83), ["houses:lamp_post"]),     # lampião -> poste
    ("magecity.png", (8, 2, 9, 3), ["houses:barrel"]),            # barril
    ("magecity.png", (0, 31, 3, 33), ["houses:bench"]),           # banco
    ("magecity.png", (8, 28, 15, 38), []),                        # árvore seca grande: só sai
    ("magecity.png", (2, 25, 3, 29), ["obelisk"]),                # pedestal
    ("magecity.png", (2, 34, 3, 37), ["pillar_bits"]),            # estátua quebrada
]


def write_meta():
    variants = []
    for pid, ((x, y, w, h), foot) in PROPS.items():
        variants.append({"id": pid, "rect": [x, y, w, h], "base": [w // 2, h - 2], "foot": list(foot)})
    with open(META, "w") as f:
        json.dump({"res": 1, "sheet": "Props.png", "variants": variants}, f, indent=1)


def _rule_of(ts, local):
    name = os.path.basename(ts.texture)
    ax, ay = ts.atlas(local)
    for i, (atlas, (x0, y0, x1, y1), _) in enumerate(RULES):
        if atlas == name and x0 <= ax <= x1 and y0 <= ay <= y1:
            return i
    return None


def strip_and_place(src, tile, cs, ground_layer):
    """-> ({chunk: [objetos]}, células sólidas, n_props, n_tiles)."""
    write_meta()
    cells = {}
    removed = 0
    for layer in src.tile_layers:
        if layer["name"] == ground_layer:
            continue
        data, W = layer["data"], layer["width"]
        for i, raw in enumerate(data):
            if not raw:
                continue
            ts, local = src.resolve(raw & 0x1FFFFFFF)
            r = _rule_of(ts, local)
            if r is not None:
                cells.setdefault((i % W, i // W), r)
                data[i] = 0
                removed += 1
    seen = set()
    out, solid, total = {}, set(), 0
    count = {}
    for c in sorted(cells):
        if c in seen:
            continue
        rule = cells[c]
        stack, comp = [c], []
        seen.add(c)
        while stack:
            x, y = stack.pop()
            comp.append((x, y))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    n = (x + dx, y + dy)
                    if cells.get(n) == rule and n not in seen:
                        seen.add(n)
                        stack.append(n)
        xs = [p[0] for p in comp]
        ys = [p[1] for p in comp]
        choices = RULES[rule][2]
        if not choices:
            continue                                               # regra de remoção
        k = count.get(rule, 0)
        count[rule] = k + 1
        pid = choices[k % len(choices)]
        px = (min(xs) + max(xs) + 1) / 2 * tile
        py = (max(ys) + 1) * tile - 2
        ch = (int(px // (cs * tile)), int(py // (cs * tile)))
        sheet, vid = pid.split(":", 1) if ":" in pid else ("props", pid)
        out.setdefault(ch, []).append({"kind": "prop", "v": vid, "s": sheet,
                                       "x": round(px - ch[0] * cs * tile, 1),
                                       "y": round(py - ch[1] * cs * tile, 1)})
        total += 1
        fw, fh = _foot(pid)
        for ty in range(int((py - fh) // tile), int(py // tile) + 1):
            for tx in range(int((px - fw / 2) // tile), int((px + fw / 2) // tile) + 1):
                cx, cy = tx * tile + tile / 2, ty * tile + tile / 2
                if abs(cx - px) <= fw / 2 and py - fh <= cy <= py:
                    solid.add((tx, ty))
    return out, solid, total, removed


# ─── Postes na vila ──────────────────────────────────────────────────────────
# A vila central não tinha postes: eles vão na grama logo ao lado da borda dos
# caminhos (path.bin), longe das casas, árvores e outros props, com espaçamento.
VILLAGE = (232, 216, 304, 280)          # tiles (x0, y0, x1, y1) = SAFE_ZONE do EnemySpawner
LAMP_SPACING = 8                         # tiles entre postes


def _house_boxes(houses_objs, tile, cs):
    """Retângulos (x0, y0, x1, y1, base_y) do desenho de cada casa, em px do mundo."""
    meta = {v["id"]: v for v in json.load(open(os.path.join(ROOT, "images", "pack", "houses.json")))["variants"]}
    boxes = []
    for ch, objs in houses_objs.items():
        for o in objs:
            v = meta.get(o["v"])
            if not v:
                continue
            bx, by = ch[0] * cs * tile + o["x"], ch[1] * cs * tile + o["y"]
            if "parts" in v:
                rs = [(p["origin"][0], p["origin"][1], p["origin"][0] + p["rect"][2], p["origin"][1] + p["rect"][3])
                      for p in v["parts"]]
                x0, y0 = min(r[0] for r in rs), min(r[1] for r in rs)
                x1, y1 = max(r[2] for r in rs), max(r[3] for r in rs)
            else:
                x0, y0 = -v["base"][0], -v["base"][1]
                x1, y1 = x0 + v["rect"][2], y0 + v["rect"][3]
            boxes.append((bx + x0, by + y0, bx + x1, by + y1, by))
    return boxes


def place_lamps(src, path, ground_idx, tile, cs, out, solid, forest, houses_objs=None, region=VILLAGE):
    """Acrescenta postes (houses:lamp_post) em `out`/`solid`. -> quantos."""
    boxes = _house_boxes(houses_objs or {}, tile, cs)

    def hidden(x, y):
        # atrás do desenho de uma casa (telhado por cima do poste)
        px, py = x * tile + tile / 2, (y + 1) * tile
        return any(b[0] - 8 <= px <= b[2] + 8 and b[1] <= py - 56 + 60 and py <= b[4] + 4 for b in boxes)

    W, H = src.w, src.h
    x0, y0, x1, y1 = region
    ground = src.tile_layers[ground_idx]["data"]

    def is_path(x, y):
        return 0 <= x < W and 0 <= y < H and path[y * W + x] > 0

    busy = set(solid)
    for ch, objs in list(forest.items()) + list(out.items()):
        for o in objs:
            busy.add((int((ch[0] * cs * tile + o["x"]) // tile), int((ch[1] * cs * tile + o["y"]) // tile)))
    for layer_i, layer in enumerate(src.tile_layers):
        if layer_i == ground_idx:
            continue
        data = layer["data"]
        for y in range(y0 - 2, y1 + 2):
            for x in range(x0 - 2, x1 + 2):
                if 0 <= x < W and 0 <= y < H and data[y * W + x]:
                    busy.add((x, y))

    # nada de poste colado no ponto onde o jogador nasce
    for ol in getattr(src, "object_layers", []):
        if ol.get("name") != "Spawn":
            continue
        for o in ol.get("objects", []):
            sx, sy = int(o["x"] // tile), int(o["y"] // tile)
            for dy in range(-4, 5):
                for dx in range(-4, 5):
                    busy.add((sx + dx, sy + dy))

    def free(x, y, r):
        return all((x + dx, y + dy) not in busy for dx in range(-r, r + 1) for dy in range(-r, r + 1))

    # postes antigos do mapa que ficaram atrás de uma casa: saem
    for ch, objs in out.items():
        keep = []
        for o in objs:
            wx, wy = ch[0] * cs * tile + o["x"], ch[1] * cs * tile + o["y"]
            if o["v"] == "lamp_post" and hidden(int(wx // tile), int(wy // tile)):
                solid.discard((int(wx // tile), int(wy // tile)))
                continue
            keep.append(o)
        objs[:] = keep
    cands = []
    for y in range(y0, y1):
        for x in range(x0, x1):
            if is_path(x, y) or not ground[y * W + x]:
                continue
            if not any(is_path(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                continue
            if free(x, y, 2) and not hidden(x, y):
                cands.append((x, y))
    # ordem estável e espalhada (hash da posição), para não encher um lado só
    cands.sort(key=lambda c: (c[0] * 73856093 ^ c[1] * 19349663) & 0xFFFF)
    placed = []
    fw, fh = _foot("houses:lamp_post")
    for x, y in cands:
        if any(max(abs(x - px), abs(y - py)) < LAMP_SPACING for px, py in placed):
            continue
        placed.append((x, y))
        px, py = x * tile + tile / 2, (y + 1) * tile - 2
        ch = (int(px // (cs * tile)), int(py // (cs * tile)))
        out.setdefault(ch, []).append({"kind": "prop", "v": "lamp_post", "s": "houses",
                                       "x": round(px - ch[0] * cs * tile, 1),
                                       "y": round(py - ch[1] * cs * tile, 1)})
        solid.add((x, y))
    return len(placed)
