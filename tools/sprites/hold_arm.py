"""Corpos "segurando": para cada images/sprites/<corpo>.json que tem "hands"
(rode antes tools/sprites/hand_anchors.py), grava <corpo>_<pose>.png/.json, uma
cópia da folha em que o braço da mão do item vai para a frente segurando-o.
Uma regra para todos os itens (HOLDS): mão, ângulo do braço e linhas.
- parte da folha que está no jogo (ajustada à mão): só troca os pixels que o
  braço mudou no rig e apaga os do braço antigo que saíam do corpo;
- linhas de "also": o corpo é o da folha, só completa o braço que ela cortou;
- vista da direita: esqueleto espelhado (chibi.right_pose + rig.mirror), como
  same_hand.py: o item fica sempre na MESMA mão de verdade;
- "hand_layer": <corpo>_<pose>_mao.png, só a mão, por cima do item (tocha);
- "items": a camada do item também é refeita nessas linhas e nas de "also", em
  equip/<arte>_<espécie>_<pose>.png (o resto das linhas fica igual). A linha
  inteira escolhe o giro junto (_row_angles): fora da cabeça e do cabelo, sem
  tremer de um quadro para o outro. O brilho da magia acompanha a ponta, em
  fx/cast_<elemento>_<espécie>_<pose>.png;
- "hands" do novo manifesto: a mão nova nessas linhas (frente = mão à vista).
O jogo escolhe o corpo/camada pela pose do item (ItemConfig.hold_pose).
Uso: .venv/bin/python tools/sprites/hold_arm.py [pose ...] [espécie ...]"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import chibi as C  # noqa: E402
from PIL import Image, ImageChops  # noqa: E402
import hand_anchors  # noqa: E402
import same_hand  # noqa: E402
from hand_anchors import _visible  # noqa: E402

HOLDS = {
    # tocha: mão do escudo, braço esticado para a frente e para fora: a chama fica ao
    # lado da cabeça. "views": vistas em que esse braço cairia no rosto ou atrás do corpo
    "tocha": {"hand": "off", "arm": (75.0, 45.0), "swing": 0.15, "elbow": 10.0,
              "views": {"left": (20.0, 70.0), "down_left": (20.0, 70.0), "up_right": (-15.0, 65.0)},
              "actions": ("idle", "walk"), "also": (), "hand_layer": True, "items": None},
    # cajado: mão da arma, braço para a frente e para fora (longe do corpo)
    "cajado": {"hand": "main", "arm": (30.0, 35.0), "swing": 0.15, "elbow": 35.0,
               "actions": ("idle", "walk", "run"), "also": ("cast_staff",), "hand_layer": False, "items": "staff"},
}


def _render(rig, ang, pose, sv, side, mirror):
    rig.side_view, rig.mirror = sv, mirror
    shapes = rig.build(ang, pose)
    if rig.o.get("flat"):
        for s in shapes:
            s.outline = False
    img = C.render(shapes)
    hand = C.render([s for s in shapes if s.group == "hand%d" % side])
    mask = Image.new("L", img.size, 0)
    for y in range(img.height):
        for x in range(img.width):
            p = hand.getpixel((x, y))
            if p[3] and img.getpixel((x, y)) == p:
                mask.putpixel((x, y), 255)
    top = Image.new("RGBA", img.size, (0, 0, 0, 0))
    top.paste(img, (0, 0), mask)
    rig.mirror = False
    px = lambda q: [round((q[0] - C.FOOT[0]) * C.RES, 1), round((q[1] - C.FOOT[1]) * C.RES, 1)]
    head = px(rig.P(rig.head_c)) + [rig.o["head_r"] * C.RES]
    return img, top, px(rig.P(rig.hands[side])) + [head]


def _poses(rig, fn, action, d, i, hold):
    """(ângulo, vista lateral, espelhada, pose comum, pose segurando) do quadro."""
    ang, sv, flip = C.DIRS[d], False, False
    if rig.o.get("side_diag") and d in ("left", "right"):
        ang, sv, flip = C.DIRS["down_left"], True, d == "right"
    p0, p1 = [C.decorate(fn(i, rig), rig, action, i) for _ in range(2)]
    if flip:
        p0, p1 = C.right_pose(p0, action), C.right_pose(p1, action)
    if d in C.HAND_BEHIND:
        p0, p1 = C.item_ahead(p0), C.item_ahead(p1)
    if action in hold["actions"]:
        ak, ek = ("arm_r", "elbow_r") if hand_anchors.HANDS[hold["hand"]] > 0 else ("arm_l", "elbow_l")
        a, _ = p1.get(ak, (0.0, 8.0))
        fwd, out = hold.get("views", {}).get(d, hold["arm"])
        p1[ak] = (fwd + a * hold["swing"], out)
        p1[ek] = hold["elbow"]
    return ang, sv, flip, p0, p1


def _cell(rig, fn, action, d, i, hold):
    side = hand_anchors.HANDS[hold["hand"]]
    ang, sv, flip, p0, p1 = _poses(rig, fn, action, d, i, hold)
    base, _, _ = _render(rig, ang, p0, sv, side, flip)
    comp, top, h = _render(rig, ang, p1, sv, side, flip)
    under = C._diff(base, comp)
    gone = ImageChops.subtract(base.split()[3], comp.split()[3]).point(lambda v: 255 if v else 0)
    if flip:
        under, gone, top = [im.transpose(Image.FLIP_LEFT_RIGHT) for im in (under, gone, top)]
        h = [-h[0], h[1], [-h[2][0], h[2][1], h[2][2]]]
    return under, gone, top, h


def _missing_arm(rig, fn, action, d, i, hold, off, cell):
    """Completa o braço da mão do item onde a folha do jogo o cortou (o cajado
    ficava solto no ar com o braço erguido). Só preenche pixel vazio."""
    side = hand_anchors.HANDS[hold["hand"]]
    ang, rig.side_view, rig.mirror, _, p = _poses(rig, fn, action, d, i, hold)
    flip = rig.mirror
    shapes = rig.build(ang, p)
    for s in shapes:
        s.outline = s.outline and not rig.o.get("flat")
    parts = {k % side for k in ("arm%d", "armsh%d", "hand%d")}
    arm = C._diff(C.render([s for s in shapes if s.group not in parts]), C.render(shapes))
    rig.mirror = False
    out = Image.new("RGBA", cell.size, (0, 0, 0, 0))
    out.paste(arm.transpose(Image.FLIP_LEFT_RIGHT) if flip else arm, off)
    out.paste(cell, (0, 0), cell.split()[3].point(lambda v: 255 if v else 0))
    return out


def _rows(m, actions):
    for action in actions:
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
    for action, d, row, r, n in _rows(m, hold["actions"]):
        if row not in hands:
            continue
        for i in range(n):
            under, gone, top, h = _cell(rig, fns[action], action, d, i, hold)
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
    for action, d, row, r, n in _rows(m, hold["also"]):
        for i in range(n):
            box = (i * cw, r * ch, (i + 1) * cw, (r + 1) * ch)
            sheet.paste(_missing_arm(rig, fns[action], action, d, i, hold, off, sheet.crop(box)), box[:2])
    for action, d, row, r, n in _rows(m, hold["actions"]):
        for i, h in enumerate(hands.get(row, [])):
            if isinstance(h[2], list):          # mão nova: frente = aparece na folha nova
                hands[row][i] = h[:2] + [_visible(sheet, m, row, i, h, skin)]
        if hold["hand_layer"] and row in hands:     # o item não pula de trás para a frente no meio da linha
            front = min(h[2] for h in hands[row])
            hands[row] = [h[:2] + [front] for h in hands[row]]
    out_id = f"{bid}_{pose}"
    out = dict(m, id=out_id, hands=all_hands, hold=pose,
               generated_by="tools/sprites/hold_arm.py (de %s.png)" % bid)
    if hold["hand_layer"]:      # camada comum: mesma grade, só as linhas da pose
        layer = {k: v for k, v in m.items() if k != "hands"}
        layer.update(id=out_id + "_mao", hold=pose, generated_by="tools/sprites/hold_arm.py",
                     anims={row: m["anims"][row] for _, _, row, _, _ in _rows(m, hold["actions"])})
        hand_sheet.save(os.path.join(C.OUT_DIR, out_id + "_mao.png"), optimize=True)
        with open(os.path.join(C.OUT_DIR, out_id + "_mao.json"), "w") as f:
            json.dump(layer, f, indent=1)
    sheet.save(os.path.join(C.OUT_DIR, out_id + ".png"), optimize=True)
    with open(os.path.join(C.OUT_DIR, out_id + ".json"), "w") as f:
        json.dump(out, f, indent=1)
    return True


# Acima de 0.0055 o cajado salta de lado na magia; abaixo de 0.005 o parado muda de giro.
HIDDEN = 0.0053   # peso de um pixel do item escondido atrás da cabeça, contra 1 à vista
STEADY = 4.0      # quanto pesa mudar o giro de um quadro para o outro, contra girar


def _row_angles(hits, loop):
    """Um giro por quadro, a linha toda junta: nenhum cruzando a cabeça, o menor
    giro e a menor mudança entre quadros (na linha em ciclo, também do último
    para o primeiro). hits[i][ângulo] = pixels do item na cabeça."""
    angs = sorted(same_hand.ANGLES)
    own = [[1000.0 * h[a] + abs(a) for a in angs] for h in hits]
    step = [[STEADY * abs(a - b) for a in angs] for b in angs]
    best = None
    for start in (range(len(angs)) if loop else [None]):
        cost = [c if start in (None, j) else math.inf for j, c in enumerate(own[0])]
        back = []
        for row in own[1:]:
            prev = [min(range(len(angs)), key=lambda k: cost[k] + step[j][k]) for j in range(len(angs))]
            cost = [cost[k] + step[j][k] + row[j] for j, k in enumerate(prev)]
            back.append(prev)
        if loop:
            cost = [c + step[j][start] for j, c in enumerate(cost)]
        j = min(range(len(angs)), key=cost.__getitem__)
        if best is None or cost[j] < best[0]:
            path = [j]
            for prev in reversed(back):
                path.append(prev[path[-1]])
            best = (cost[j], [angs[k] for k in reversed(path)])
    return best[1]


def _sheet(folder, sid_id):
    path = os.path.join(C.OUT_DIR, folder, sid_id)
    with open(path + ".json") as f:
        return json.load(f), Image.open(path + ".png").convert("RGBA")


def build_items(sid, spec, pose):
    """Camadas do item (e o brilho da magia) refeitas nas linhas da pose, desenhadas no
    rig de referência da espécie (o mesmo que chibi.py usa para as peças)."""
    hold = HOLDS[pose]
    if not hold["items"] or spec["elements"]:
        return []
    rig = spec["make"](1)
    flat = rig.o.get("flat")
    fns = {a: f for a, n, fps, loop, f in C.species_actions(spec)}
    draws = {k: it["draw"] for k, it in C.ITEMS.items() if it["kind"] == hold["items"] and sid in it["species"]}
    out = {k: ("equip", f"{k}_{sid}") for k in draws}
    if spec["magic"]:
        out.update({el: ("fx", f"cast_{el}_{sid}") for el in C.ELEMENTS})
    sheets = {k: _sheet(*v) for k, v in out.items()}
    # quem tem cabelo em folha à parte: ele conta como cabeça (nos povos já está no corpo)
    hair_m, hair = _sheet("equip", "hair_" + C.body_id(sid, 1, None)) if rig.o.get("hair_layer") else (None, None)
    m = next(iter(sheets.values()))[0]
    cw, ch = m["cell"]
    off = (m["anchor"][0] - C.FOOT_PX[0], m["anchor"][1] - C.FOOT_PX[1])
    for action, d, row, _, n in _rows(m, hold["actions"] + hold["also"]):
        cells, hits = [], []
        for i in range(n):
            ang, rig.side_view, rig.mirror, _, p = _poses(rig, fns[action], action, d, i, hold)
            flip = rig.mirror
            shapes = rig.build(ang, p)
            for s in shapes:
                s.outline = s.outline and not flat
            body = C.render(shapes)
            over = Image.new("RGBA", body.size, (0, 0, 0, 0))
            if hair:
                hr = hair_m["anims"][row]["row"]
                over.paste(hair.crop((i * cw, hr * ch, (i + 1) * cw, (hr + 1) * ch)), (-off[0], -off[1]))
            over = over.transpose(Image.FLIP_LEFT_RIGHT) if flip else over
            head = same_hand._head_mask(rig, Image.alpha_composite(body, over))
            # de costas (cima-esquerda) o item passa por trás da cabeça: cruzar custa pouco,
            # saltar de um lado para o outro do corpo no meio da linha custa mais
            hand = rig.hands[1]
            hidden = d in C.HAND_BEHIND and rig.depth(hand) < rig.depth((0.0, hand[1], 0.0))
            weight = HIDDEN if hidden else 1.0
            hits.append({a: weight * max(same_hand.crossing(same_hand.turned(rig, fn, p, a, flat), head) for fn in draws.values())
                         + same_hand.backward(rig, p, a)
                         for a in same_hand.ANGLES})
            cells.append((ang, p))
        turns = _row_angles(hits, m["anims"][row]["loop"])
        for i, (ang, p) in enumerate(cells):
            shapes = rig.build(ang, p)
            for s in shapes:
                s.outline = s.outline and not flat
            body = C.render(shapes)
            done = {k: same_hand.layered(rig, same_hand.turned(rig, fn, p, turns[i], flat), shapes, body)
                    for k, fn in draws.items()}
            if "cast" in p:
                shift = _tip_shift(rig, p, turns[i])
                for el in C.ELEMENTS:
                    proj = rig.P
                    rig.P = lambda q: tuple(a + b for a, b in zip(proj(q), shift))
                    ex = rig.draw(C.cast_glow(el), p)
                    del rig.P
                    for s in ex:
                        s.outline = s.outline and not flat
                    done[el] = C._diff(body, C.render(shapes + ex))
            for k, im in done.items():
                im = im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im
                t = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
                t.paste(im, off)
                sheets[k][1].paste(t, (i * cw, sheets[k][0]["anims"][row]["row"] * ch))
        rig.mirror = False
        print(f"  {sid} {row}: {turns}")
    for k, (folder, name) in out.items():
        path = os.path.join(C.OUT_DIR, folder, f"{name}_{pose}")
        sheets[k][1].save(path + ".png", optimize=True)
        with open(path + ".json", "w") as f:
            json.dump(dict(sheets[k][0], id=f"{name}_{pose}", hold=pose, generated_by="tools/sprites/hold_arm.py"), f, indent=1)
    return [f"{folder}/{name}_{pose}" for folder, name in out.values()]


def _tip_shift(rig, pose, ang):
    """Quanto a ponta do bastão andou na tela com o giro (o brilho da magia vai junto)."""
    hx, hy = rig.P(rig.hands[1])
    x, y = rig.P(C.staff_tip(rig, pose))
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return (hx + (x - hx) * c - (y - hy) * s - x, hy + (x - hx) * s + (y - hy) * c - y)


def main(poses, ids):
    for sid in ids:
        spec = C.SPECIES[sid]
        stages = spec.get("built_stages") or range(1, spec["stages"] + 1)
        elements = list(C.ELEMENTS) if spec["elements"] else [None]
        outfits = [None] + list(C.OUTFITS.get(sid, {}))
        for pose in poses:
            if not any(sid in it["species"] and (not HOLDS[pose]["items"] or it["kind"] == HOLDS[pose]["items"])
                       for it in C.ITEMS.values()):
                continue                  # espécie que não equipa (o item): sem corpo para ele
            for st in stages:
                for el in elements:
                    for of in outfits:
                        rig = spec["make"](st, el) if el else spec["make"](st)
                        if of:
                            C.OUTFITS[sid][of](rig)
                        bid = C.body_id(sid, st, el) + ("_" + of if of else "")
                        if not spec.get("keep_body") and os.path.exists(os.path.join(C.OUT_DIR, bid + ".json")) and build_body(rig, spec, bid, pose):
                            print(f"{bid}_{pose}")
            for out_id in build_items(sid, spec, pose):
                print(out_id)


if __name__ == "__main__":
    args = sys.argv[1:]
    poses = [a for a in args if a in HOLDS] or list(HOLDS)
    ids = [a for a in args if a not in HOLDS] or list(C.SPECIES)
    main(poses, ids)
