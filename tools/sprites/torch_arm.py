"""Corpo "com tocha": para cada images/sprites/<corpo>.json que tem "hands"
(rode antes tools/sprites/hand_anchors.py), grava <corpo>_tocha.png/.json, uma
cópia da folha em que, parado e andando, o braço da mão "off" (a do escudo;
a arma fica na outra) vai esticado para a
frente segurando a tocha. Correr e o resto ficam iguais.
- parte da folha que está no jogo (ajustada à mão): só troca os pixels que o
  braço mudou no rig e apaga os do braço antigo que saíam do corpo;
- <corpo>_tocha_mao.png: só a mão, mesma grade, desenhada por cima do cabo;
- "hands" do novo manifesto: a mão nova nessas linhas (frente = mão à vista).
Uso: .venv/bin/python tools/sprites/torch_arm.py [espécie ...]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import chibi as C  # noqa: E402
from PIL import Image, ImageChops  # noqa: E402
import hand_anchors  # noqa: E402
from hand_anchors import _visible  # noqa: E402

ACTIONS = ("idle", "walk")
ARM = (40.0, -10.0)    # braço: para a frente e um pouco para dentro (graus)
ARM_SWING = 0.15       # quanto do balanço normal do braço sobra
ELBOW = 35.0
HAND = "off"           # ItemConfig: tocha = slot do escudo
SIDE = hand_anchors.HANDS[HAND]
ARM_KEY = "arm_r" if SIDE > 0 else "arm_l"


def _render(rig, ang, pose, sv):
    rig.side_view = sv
    shapes = rig.build(ang, pose)
    if rig.o.get("flat"):
        for s in shapes:
            s.outline = False
    img = C.render(shapes)
    hand = C.render([s for s in shapes if s.group == "hand%d" % SIDE])
    mask = Image.new("L", img.size, 0)
    for y in range(img.height):
        for x in range(img.width):
            p = hand.getpixel((x, y))
            if p[3] and img.getpixel((x, y)) == p:
                mask.putpixel((x, y), 255)
    top = Image.new("RGBA", img.size, (0, 0, 0, 0))
    top.paste(img, (0, 0), mask)
    px = lambda q: [round((q[0] - C.FOOT[0]) * C.RES, 1), round((q[1] - C.FOOT[1]) * C.RES, 1)]
    head = px(rig.P(rig.head_c)) + [rig.o["head_r"] * C.RES]
    return img, top, px(rig.P(rig.hands[SIDE])) + [head]


def _layers(rig, fn, action, d, i):
    ang, sv, flip = C.DIRS[d], False, False
    if rig.o.get("side_diag") and d in ("left", "right"):
        ang, sv, flip = C.DIRS["down_left"], True, d == "right"
    p0 = C.decorate(fn(i, rig), rig, action, i)
    p1 = C.decorate(fn(i, rig), rig, action, i)
    a, _ = p1.get(ARM_KEY, (0.0, 8.0))
    p1[ARM_KEY] = (ARM[0] + a * ARM_SWING, ARM[1])
    p1["elbow_r" if SIDE > 0 else "elbow_l"] = ELBOW
    base, _, _ = _render(rig, ang, p0, sv)
    comp, top, h = _render(rig, ang, p1, sv)
    under = C._diff(base, comp)
    gone = ImageChops.subtract(base.split()[3], comp.split()[3]).point(lambda v: 255 if v else 0)
    if flip:
        under, gone, top = [im.transpose(Image.FLIP_LEFT_RIGHT) for im in (under, gone, top)]
        h = [-h[0], h[1], [-h[2][0], h[2][1], h[2][2]]]
    return under, gone, top, h


def build(rig, spec, bid):
    path = os.path.join(C.OUT_DIR, bid + ".json")
    with open(path) as f:
        m = json.load(f)
    if not m.get("hands", {}).get(HAND):
        return False
    sheet = Image.open(path[:-5] + ".png").convert("RGBA")
    hand_sheet = Image.new("RGBA", sheet.size, (0, 0, 0, 0))
    cw, ch = m["cell"]
    off = (m["anchor"][0] - C.FOOT_PX[0], m["anchor"][1] - C.FOOT_PX[1])
    fns = {a: f for a, n, fps, loop, f in C.species_actions(spec)}
    all_hands = {k: {r: [list(h) for h in v] for r, v in rows.items()} for k, rows in m["hands"].items()}
    hands = all_hands[HAND]
    skin = {tuple(c) for c in rig.o["pal"]["skin"]}
    for action in ACTIONS:
        for d in C.DIRS:
            row = f"{action}_{d}"
            if row not in m["anims"] or row not in hands:
                continue
            r = m["anims"][row]["row"]
            for i in range(m["anims"][row]["frames"]):
                under, gone, top, h = _layers(rig, fns[action], action, d, i)
                box = (i * cw, r * ch, (i + 1) * cw, (r + 1) * ch)
                cell = sheet.crop(box)
                g = Image.new("L", (cw, ch), 0)
                g.paste(gone, off)
                cell.paste((0, 0, 0, 0), (0, 0), g)
                u = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
                u.paste(under, off)
                cell.alpha_composite(u)
                sheet.paste(cell, box[:2])
                t = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
                t.paste(top, off)
                hand_sheet.paste(t, box[:2])
                hands[row][i] = h
    for row in [f"{a}_{d}" for a in ACTIONS for d in C.DIRS]:
        for i, h in enumerate(hands.get(row, [])):
            if isinstance(h[2], list):          # mão nova: frente = aparece na folha nova
                hands[row][i] = h[:2] + [_visible(sheet, m, row, i, h, skin)]
    out = dict(m, id=bid + "_tocha", hands=all_hands, torch_hand=bid + "_tocha_mao.png",
               generated_by="tools/sprites/torch_arm.py (de %s.png)" % bid)
    sheet.save(os.path.join(C.OUT_DIR, bid + "_tocha.png"), optimize=True)
    hand_sheet.save(os.path.join(C.OUT_DIR, bid + "_tocha_mao.png"), optimize=True)
    with open(os.path.join(C.OUT_DIR, bid + "_tocha.json"), "w") as f:
        json.dump(out, f, indent=1)
    return True


def main(ids):
    for sid in ids:
        spec = C.SPECIES[sid]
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
                    if os.path.exists(os.path.join(C.OUT_DIR, bid + ".json")) and build(rig, spec, bid):
                        print(bid + "_tocha")


if __name__ == "__main__":
    main(sys.argv[1:] or list(C.SPECIES))
