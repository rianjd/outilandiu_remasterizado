"""Grava em cada images/sprites/<corpo>.json a posição das duas mãos, quadro a
quadro: "hands": {"main"|"off": {linha: [[x, y, frente], ...]}} (main = arma,
off = escudo/tocha; ItemConfig.hands_of diz qual item usa qual), x/y em px a partir do pé,
frente = 1 se a mão aparece no quadro (pele no pixel da mão na própria
folha, ajustada à mão ou não), 0 se o corpo a cobre. Usa o mesmo rig e as mesmas poses
de chibi.py, mas NÃO renderiza nem toca nas folhas (arte ajustada à mão fica).
Uso: .venv/bin/python tools/sprites/hand_anchors.py [espécie ...]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import chibi as C  # noqa: E402
from PIL import Image  # noqa: E402

HANDS = {"main": 1, "off": -1}   # lado do rig: 1 = draw_blade/draw_staff, -1 = draw_shield


def _hand(rig, ang, pose, side_view=False, side=1, mirror=False):
    rig.side_view = side_view
    rig.mirror = mirror
    rig.build(ang, pose)
    rig.mirror = False
    h = getattr(rig, "hands", {}).get(side)
    if h is None:
        return None
    x, y = rig.P(h)
    hx, hy = rig.P(rig.head_c)          # pele da cabeça não conta como mão à vista
    px = lambda a, b: [round((a - C.FOOT[0]) * C.RES, 1), round((b - C.FOOT[1]) * C.RES, 1)]
    return px(x, y) + [px(hx, hy) + [rig.o["head_r"] * C.RES]]


def _visible(sheet, m, row, f, h, skin):
    """A mão aparece se há pele em volta do ponto, dentro da célula do quadro."""
    cw, ch = m["cell"]
    r = m["anims"][row]["row"]
    cx, cy = m["anchor"][0] + h[0], m["anchor"][1] + h[1]
    hx, hy, hr = h[2]
    hx, hy = m["anchor"][0] + hx, m["anchor"][1] + hy
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            x, y = int(cx + dx), int(cy + dy)
            if (x - hx) ** 2 + (y - hy) ** 2 <= hr * hr:
                continue
            if 0 <= x < cw and 0 <= y < ch:
                px = sheet.getpixel((f * cw + x, r * ch + y))
                if px[3] and px[:3] in skin:
                    return 1
    return 0


def rows_for(rig, spec, hand=1):
    side = rig.o.get("side_diag")
    out = {}
    for action, n, fps, loop, fn in C.species_actions(spec):
        for dname, ang in C.DIRS.items():
            row = f"{action}_{dname}"
            if side and dname == "left":
                hs = [_hand(rig, C.DIRS["down_left"], C.decorate(fn(i, rig), rig, action, i), True, hand)
                      for i in range(n)]
            elif side and dname == "right":   # esqueleto espelhado (C.right_pose): mesma mão de verdade
                hs = [_hand(rig, C.DIRS["down_left"], C.right_pose(C.decorate(fn(i, rig), rig, action, i), action),
                            True, hand, True) for i in range(n)]
                hs = [None if h is None else [-h[0], h[1], [-h[2][0], h[2][1], h[2][2]]] for h in hs]
            else:
                turn = C.item_ahead if dname in C.HAND_BEHIND else dict
                hs = [_hand(rig, ang, turn(C.decorate(fn(i, rig), rig, action, i)), False, hand) for i in range(n)]
            if all(h is not None for h in hs):
                out[row] = hs
    return out


def main(ids):
    for sid in ids:
        spec = C.SPECIES[sid]
        if spec.get("keep_body"):
            continue
        stages = spec.get("built_stages") or range(1, spec["stages"] + 1)
        elements = list(C.ELEMENTS) if spec["elements"] else [None]
        outfits = [None] + list(C.OUTFITS.get(sid, {}))
        for st in stages:
            for el in elements:
                for of in outfits:
                    rig = spec["make"](st, el) if el else spec["make"](st)
                    if of:
                        C.OUTFITS[sid][of](rig)
                    bid = C.body_id(sid, st, el) + ("_" + of if of else "")
                    path = os.path.join(C.OUT_DIR, bid + ".json")
                    if not os.path.exists(path):
                        continue
                    with open(path) as f:
                        m = json.load(f)
                    sheet = Image.open(path[:-5] + ".png").convert("RGBA")
                    skin = {tuple(c) for c in rig.o["pal"]["skin"]}
                    hands = {}
                    for key, side in HANDS.items():
                        rows = rows_for(rig, spec, side)
                        for row, hs in rows.items():
                            for i, h in enumerate(hs):
                                h[2] = _visible(sheet, m, row, i, h, skin) if row in m["anims"] else 0
                        if rows:
                            hands[key] = rows
                    if hands:
                        m["hands"] = hands
                    else:
                        m.pop("hands", None)
                    with open(path, "w") as f:
                        json.dump(m, f, indent=1)
                    print(f"{bid}: " + ", ".join(f"{k} {len(v)}" for k, v in hands.items()))


if __name__ == "__main__":
    main([a for a in sys.argv[1:]] or list(C.SPECIES))
