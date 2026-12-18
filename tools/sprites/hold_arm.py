"""Corpos "segurando": para cada images/sprites/<corpo>.json que tem "hands"
(rode antes tools/sprites/hand_anchors.py), grava <corpo>_<pose>.png/.json, uma
cópia da folha em que o braço da mão do item vai para a frente segurando-o.
Uma regra para todos os itens (HOLDS): mão, ângulo do braço e linhas.
- parte da folha que está no jogo (ajustada à mão): só troca os pixels que o
  braço mudou no rig e apaga os do braço antigo que saíam do corpo;
- "swap": a vista da direita (espelho da esquerda) é desenhada com as mãos
  trocadas antes do espelho, então o item fica sempre na MESMA mão de verdade;
- "hand_layer": <corpo>_<pose>_mao.png, só a mão, por cima do item (tocha);
- "items": a camada do item também é refeita nessas linhas, em
  equip/<arte>_<espécie>_<pose>.png (o resto das linhas fica igual);
- "hands" do novo manifesto: a mão nova nessas linhas (frente = mão à vista).
O jogo escolhe o corpo/camada pela pose do item (ItemConfig.hold_pose).
Uso: .venv/bin/python tools/sprites/hold_arm.py [pose ...] [espécie ...]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import chibi as C  # noqa: E402
from PIL import Image, ImageChops  # noqa: E402
import hand_anchors  # noqa: E402
from hand_anchors import _visible  # noqa: E402

HOLDS = {
    # tocha: mão do escudo, braço para a frente e um pouco para dentro
    "tocha": {"hand": "off", "arm": (40.0, -10.0), "swing": 0.15, "elbow": 35.0,
              "actions": ("idle", "walk"), "swap": False, "hand_layer": True, "items": None},
    # cajado: mão da arma, braço para a frente e para fora (longe do corpo)
    "cajado": {"hand": "main", "arm": (30.0, 35.0), "swing": 0.15, "elbow": 35.0,
               "actions": ("idle", "walk", "run"), "swap": True, "hand_layer": False, "items": "staff"},
}


def _render(rig, ang, pose, sv, side, swap, item_fn=None):
    rig.side_view = sv
    shapes = rig.build(ang, pose)
    if swap:          # espelho da esquerda: a mão "do outro lado" vira a mesma de verdade
        rig.hands = {1: rig.hands[-1], -1: rig.hands[1]}
    if rig.o.get("flat"):
        for s in shapes:
            s.outline = False
    img = C.render(shapes)
    hs = side * (-1 if swap else 1)       # lado do rig onde está a mão do item
    hand = C.render([s for s in shapes if s.group == "hand%d" % hs])
    mask = Image.new("L", img.size, 0)
    for y in range(img.height):
        for x in range(img.width):
            p = hand.getpixel((x, y))
            if p[3] and img.getpixel((x, y)) == p:
                mask.putpixel((x, y), 255)
    top = Image.new("RGBA", img.size, (0, 0, 0, 0))
    top.paste(img, (0, 0), mask)
    item = None
    if item_fn:
        ex = rig.draw(item_fn, pose)
        for s in ex:
            s.outline = not rig.o.get("flat") and s.outline
        item = C._diff(img, C.render(shapes + ex)) if ex else Image.new("RGBA", img.size, (0, 0, 0, 0))
    px = lambda q: [round((q[0] - C.FOOT[0]) * C.RES, 1), round((q[1] - C.FOOT[1]) * C.RES, 1)]
    head = px(rig.P(rig.head_c)) + [rig.o["head_r"] * C.RES]
    return img, top, item, px(rig.P(rig.hands[side])) + [head]


def _cell(rig, fn, action, d, i, hold, item_fn=None):
    side = hand_anchors.HANDS[hold["hand"]]
    ang, sv, flip = C.DIRS[d], False, False
    if rig.o.get("side_diag") and d in ("left", "right"):
        ang, sv, flip = C.DIRS["down_left"], True, d == "right"
    swap = flip and hold["swap"]
    arm_side = side * (-1 if swap else 1)
    ak, ek = ("arm_r", "elbow_r") if arm_side > 0 else ("arm_l", "elbow_l")
    p0 = C.decorate(fn(i, rig), rig, action, i)
    p1 = C.decorate(fn(i, rig), rig, action, i)
    a, _ = p1.get(ak, (0.0, 8.0))
    p1[ak] = (hold["arm"][0] + a * hold["swing"], hold["arm"][1])
    p1[ek] = hold["elbow"]
    base, _, _, _ = _render(rig, ang, p0, sv, side, swap)
    comp, top, item, h = _render(rig, ang, p1, sv, side, swap, item_fn)
    under = C._diff(base, comp)
    gone = ImageChops.subtract(base.split()[3], comp.split()[3]).point(lambda v: 255 if v else 0)
    if flip:
        under, gone, top = [im.transpose(Image.FLIP_LEFT_RIGHT) for im in (under, gone, top)]
        item = item.transpose(Image.FLIP_LEFT_RIGHT) if item else None
        h = [-h[0], h[1], [-h[2][0], h[2][1], h[2][2]]]
    return under, gone, top, item, h


def _rows(m, hold):
    for action in hold["actions"]:
        for d in C.DIRS:
            row = f"{action}_{d}"
            if row in m["anims"]:
                yield action, d, row, m["anims"][row]["row"], m["anims"][row]["frames"]


def build_body(rig, spec, bid, pose):
    hold = HOLDS[pose]
    path = os.path.join(C.OUT_DIR, bid + ".json")
    with open(path) as f:
        m = json.load(f)
    if not m.get("hands", {}).get(hold["hand"]):
        return False
    sheet = Image.open(path[:-5] + ".png").convert("RGBA")
    hand_sheet = Image.new("RGBA", sheet.size, (0, 0, 0, 0))
    cw, ch = m["cell"]
    off = (m["anchor"][0] - C.FOOT_PX[0], m["anchor"][1] - C.FOOT_PX[1])
    fns = {a: f for a, n, fps, loop, f in C.species_actions(spec)}
    all_hands = {k: {r: [list(h) for h in v] for r, v in rows.items()} for k, rows in m["hands"].items()}
    hands = all_hands[hold["hand"]]
    skin = {tuple(c) for c in rig.o["pal"]["skin"]}
    for action, d, row, r, n in _rows(m, hold):
        if row not in hands:
            continue
        for i in range(n):
            under, gone, top, _, h = _cell(rig, fns[action], action, d, i, hold)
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
    for action, d, row, r, n in _rows(m, hold):
        for i, h in enumerate(hands.get(row, [])):
            if isinstance(h[2], list):          # mão nova: frente = aparece na folha nova
                hands[row][i] = h[:2] + [_visible(sheet, m, row, i, h, skin)]
    out_id = f"{bid}_{pose}"
    out = dict(m, id=out_id, hands=all_hands, hold=pose,
               generated_by="tools/sprites/hold_arm.py (de %s.png)" % bid)
    if hold["hand_layer"]:
        out[f"{pose}_hand"] = out_id + "_mao.png"
        out["torch_hand"] = out_id + "_mao.png"      # nome que o SpriteLibrary lê
        hand_sheet.save(os.path.join(C.OUT_DIR, out_id + "_mao.png"), optimize=True)
    sheet.save(os.path.join(C.OUT_DIR, out_id + ".png"), optimize=True)
    with open(os.path.join(C.OUT_DIR, out_id + ".json"), "w") as f:
        json.dump(out, f, indent=1)
    return True


def build_items(sid, spec, pose):
    """Camada do item refeita nas linhas da pose, desenhada no rig de referência
    da espécie (o mesmo que chibi.py usa para as peças)."""
    hold = HOLDS[pose]
    if not hold["items"]:
        return []
    rig = spec["make"](1) if not spec["elements"] else None
    done = []
    for key, it in C.ITEMS.items():
        if it["kind"] != hold["items"] or sid not in it["species"] or rig is None:
            continue
        path = os.path.join(C.OUT_DIR, "equip", f"{key}_{sid}.json")
        if not os.path.exists(path):
            continue
        with open(path) as f:
            m = json.load(f)
        sheet = Image.open(path[:-5] + ".png").convert("RGBA")
        cw, ch = m["cell"]
        off = (m["anchor"][0] - C.FOOT_PX[0], m["anchor"][1] - C.FOOT_PX[1])
        fns = {a: f for a, n, fps, loop, f in C.species_actions(spec)}
        for action, d, row, r, n in _rows(m, hold):
            for i in range(n):
                _, _, _, item, _ = _cell(rig, fns[action], action, d, i, hold, it["draw"])
                box = (i * cw, r * ch, (i + 1) * cw, (r + 1) * ch)
                t = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
                t.paste(item, off)
                sheet.paste(t, box[:2])
        out_id = f"{key}_{sid}_{pose}"
        sheet.save(os.path.join(C.OUT_DIR, "equip", out_id + ".png"), optimize=True)
        with open(os.path.join(C.OUT_DIR, "equip", out_id + ".json"), "w") as f:
            json.dump(dict(m, id=out_id, hold=pose, generated_by="tools/sprites/hold_arm.py"), f, indent=1)
        done.append(out_id)
    return done


def main(poses, ids):
    for sid in ids:
        spec = C.SPECIES[sid]
        stages = spec.get("built_stages") or range(1, spec["stages"] + 1)
        elements = list(C.ELEMENTS) if spec["elements"] else [None]
        outfits = [None] + list(C.OUTFITS.get(sid, {}))
        for pose in poses:
            if HOLDS[pose]["items"] and not any(it["kind"] == HOLDS[pose]["items"] and sid in it["species"]
                                                for it in C.ITEMS.values()):
                continue                  # espécie que não usa o item: sem corpo para ele
            for st in stages:
                for el in elements:
                    for of in outfits:
                        rig = spec["make"](st, el) if el else spec["make"](st)
                        if of:
                            C.OUTFITS[sid][of](rig)
                        bid = C.body_id(sid, st, el) + ("_" + of if of else "")
                        if os.path.exists(os.path.join(C.OUT_DIR, bid + ".json")) and build_body(rig, spec, bid, pose):
                            print(f"{bid}_{pose}")
            for out_id in build_items(sid, spec, pose):
                print("equip/" + out_id)


if __name__ == "__main__":
    args = sys.argv[1:]
    poses = [a for a in args if a in HOLDS] or list(HOLDS)
    ids = [a for a in args if a not in HOLDS] or list(C.SPECIES)
    main(poses, ids)
