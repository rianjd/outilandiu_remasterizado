"""Mesma mão em todas as direções (regra global dos itens de mão).
A vista da direita das folhas é o espelho da esquerda; espelhar troca a mão.
Aqui a direita passa a ser a esquerda do esqueleto ESPELHADO (chibi.right_pose
+ rig.mirror), virada: o item fica sempre na mesma mão de verdade.
  - camadas de item de mão (equip/<arte>_<espécie>): todas as linhas são
    refeitas no rig de referência (a regra do cajado sem cruzar a cabeça vale
    em todas as direções); a morte fica como está;
  - corpos (ajustados à mão): só as linhas da direita fora da marcha, e só os
    pixels que o braço mudou (o resto da arte fica);
  - depois roda hand_anchors (âncoras main/off com a mesma regra).
Uso: .venv/bin/python tools/sprites/same_hand.py [espécie ...]"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import chibi as C  # noqa: E402
import hand_anchors  # noqa: E402
from PIL import Image, ImageChops  # noqa: E402

HAND_KINDS = ("sword", "dagger", "bow", "staff", "tool", "shield")
FLIP = Image.FLIP_LEFT_RIGHT


def _dir_of(row):
    act = C.row_action(row)
    return act, row[len(act) + 1:]


def _montado(rig, action, d, pose):
    """(pose, formas, corpo, sobra) na direção d, como chibi._frames_for, com a regra da direita."""
    ang, sv, mirror = C.DIRS.get(d, 0), False, False
    if rig.o.get("side_diag") and d in ("left", "right"):
        ang, sv = C.DIRS["down_left"], True
        if d == "right":
            pose, mirror = C.right_pose(pose, action), True
    if d in C.HAND_BEHIND:
        pose = C.item_ahead(pose)
    rig.side_view, rig.mirror = sv, mirror
    shapes = rig.build(ang, pose)
    flat = rig.o.get("flat")
    for s in shapes:
        s.outline = s.outline and not flat
    # golpe com rastro nas vistas em que a mão fica atrás: de pé e para trás ainda parece recuo
    return pose, shapes, C.render(shapes), 2 if d in C.HAND_BEHIND and pose.get("prev") else 0


def _render(rig, action, d, pose, item_fn=None, angs=None):
    """(corpo, item) na direção d; angs = giros que o item pode ter (sem eles, todos)."""
    pose, shapes, body, sobra = _montado(rig, action, d, pose)
    item = item_fn and _item(rig, item_fn, pose, shapes, body, rig.o.get("flat"), sobra, angs or ANGLES)
    rig.mirror = False
    if d == "right" and rig.side_view:
        body = body.transpose(FLIP)
        item = item.transpose(FLIP) if item else None
    return body, item


def giro_da_mira(rig, action, d, poses, item_fn):
    """O giro único dos quadros em que o arco mira: escolhido quadro a quadro, ele virava na mão."""
    soma = dict.fromkeys(ANGLES, 0.0)
    for p in poses:
        q, _, body, sobra = _montado(rig, action, d, p)
        head = _head_mask(rig, body)
        for ang in ANGLES:
            soma[ang] += _custo(rig, item_fn, q, body, head, ang, rig.o.get("flat"), sobra)[0]
    rig.mirror = False
    return min(ANGLES, key=soma.get)


def linha(rig, action, d, poses, item_fn):
    """[(corpo, item), ...] da linha: quem mira gira junto; os outros quadros, cada um por si."""
    mira = [p for p in poses if p.get("aim")]
    giro = mira and [giro_da_mira(rig, action, d, mira, item_fn)]
    return [_render(rig, action, d, p, item_fn, giro if p.get("aim") else None) for p in poses]


ANGLES = [0] + [s * k for k in range(6, 181, 6) for s in (1, -1)]


def lado(item_fn, pose):
    """A mão que segura o item neste quadro: 1 = a da arma, -1 = a do escudo e do arco abaixado."""
    return getattr(item_fn, "lado", lambda p: 1)(pose)


def _head_mask(rig, body):
    """Cabeça + cabelo/chapéu na tela: pixels do corpo dentro do círculo da cabeça (com folga)."""
    hx, hy = rig.P(rig.head_c)
    cx, cy, r = hx * C.RES, hy * C.RES, rig.o["head_r"] * C.RES * 1.1
    a = body.split()[3].load()
    return {(x, y) for y in range(max(0, int(cy - r - 1)), min(body.height, int(cy + r + 2)))
            for x in range(max(0, int(cx - r - 1)), min(body.width, int(cx + r + 2)))
            if a[x, y] and (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r}


def _custo(rig, item_fn, pose, body, head, ang, flat, upright):
    """(pixels em cima da cabeça com o item girado `ang`, formas)"""
    ex = turned(rig, item_fn, pose, ang, flat)
    hit = ex and crossing(ex, head) + backward(rig, pose, ang, upright)
    return hit and hit + abs(ang) * rig.turn_cost, ex


def _item(rig, item_fn, pose, shapes, body, flat, upright=0, angs=ANGLES):
    """Regra global dos itens de mão (arma e efeito):
    - na frente do corpo quando a mão está na frente do tronco (senão o corpo o cobre);
    - nunca por cima da cabeça/cabelo: gira o item em volta da mão, na tela, pelo
      menor ângulo que o tira dela, sem deitar o golpe para trás (backward)."""
    head = _head_mask(rig, body)
    best = None
    for ang in angs:
        hit, ex = _custo(rig, item_fn, pose, body, head, ang, flat, upright)
        if not ex:
            return Image.new("RGBA", body.size, (0, 0, 0, 0))
        if best is None or hit < best[0]:
            best = (hit, ex)
        if not hit:
            break
    return layered(rig, best[1], shapes, body, lado(item_fn, pose))


def turned(rig, item_fn, pose, ang, flat):
    """As formas do item giradas `ang` graus em volta da mão, na tela."""
    hx, hy = rig.P(rig.hands[lado(item_fn, pose)])
    proj = rig.P
    c, s_ = math.cos(math.radians(ang)), math.sin(math.radians(ang))

    def rot(p):
        x, y = proj(p)
        return (hx + (x - hx) * c - (y - hy) * s_, hy + (x - hx) * s_ + (y - hy) * c)
    rig.P, rig.aims, rig.turn_cost = rot, (), 0.0
    ex = rig.draw(item_fn, pose)
    del rig.P
    for sh in ex:
        sh.outline = sh.outline and not flat
    return ex


def backward(rig, pose, ang, upright=0):
    """Item que o golpe aponta para a frente não pode, girado, deitar para trás na
    tela: conta como se cruzasse a cabeça inteira. De pé, até 45 graus, conta `upright` pixels."""
    d = next((pose[k] for k in rig.aims if k in pose), None)
    if d is None or d[2] <= 0:
        return 0
    hand, a = rig.hands[1], math.radians(ang)
    (hx, hy), (x, y) = C.Rig.P(rig, hand), C.Rig.P(rig, d if "staff_to" in pose else C.add(hand, d))
    vx, vy = ((x - hx) * math.cos(a) - (y - hy) * math.sin(a), (x - hx) * math.sin(a) + (y - hy) * math.cos(a))
    if vx * rig.F.fwd[0] >= -1e-6:
        return 0
    return 999 if abs(vx) > abs(vy) else upright


def crossing(ex, head):
    """Pixels do item em cima da cabeça (atrás dela também conta: não pode cruzar)."""
    a = C.render(ex).split()[3].load()
    return sum(1 for x, y in head if a[x, y])


def layered(rig, ex, shapes, body, side=1):
    """O item na frente do corpo se a mão está na frente do tronco; senão o corpo o cobre."""
    hand = rig.hands[side]
    front = rig.depth(hand) >= rig.depth((0.0, hand[1], 0.0))
    return C.render(ex) if front else C._diff(body, C.render(shapes + ex))


def items(sid, spec):
    rig = spec["make"](1)
    fns = {a: f for a, n, fps, loop, f in C.species_actions(spec)}
    for key, it in C.ITEMS.items():
        if it["kind"] not in HAND_KINDS or sid not in it["species"]:
            continue
        path = os.path.join(C.OUT_DIR, "equip", f"{key}_{sid}.json")
        if not os.path.exists(path):
            continue
        m = json.load(open(path))
        sheet = Image.open(path[:-5] + ".png").convert("RGBA")
        cw, ch = m["cell"]
        off = (m["anchor"][0] - C.FOOT_PX[0], m["anchor"][1] - C.FOOT_PX[1])
        draw = C.DRAWERS[it["kind"]](it)
        for row, a in m["anims"].items():
            if row == "death":
                continue
            action, d = _dir_of(row)
            if action not in fns:
                continue
            poses = [C.decorate(fns[action](i, rig), rig, action, i) for i in range(a["frames"])]
            for i, (_, item) in enumerate(linha(rig, action, d, poses, draw)):
                t = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
                t.paste(item, off)
                sheet.paste(t, (i * cw, a["row"] * ch))
        sheet.save(path[:-5] + ".png", optimize=True)
        print("equip/" + key + "_" + sid)


def bodies(sid, spec):
    if spec.get("keep_body"):
        return
    fns = {a: f for a, n, fps, loop, f in C.species_actions(spec)}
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
                m = json.load(open(path))
                sheet = Image.open(path[:-5] + ".png").convert("RGBA")
                cw, ch = m["cell"]
                off = (m["anchor"][0] - C.FOOT_PX[0], m["anchor"][1] - C.FOOT_PX[1])
                n = 0
                for row, a in m["anims"].items():
                    action, d = _dir_of(row)
                    if d != "right" or action not in fns or action.startswith(C.GAIT):
                        continue
                    for i in range(a["frames"]):
                        pose = C.decorate(fns[action](i, rig), rig, action, i)
                        rig.side_view, rig.mirror = True, False
                        base = C.render(rig.build(C.DIRS["down_left"], pose)).transpose(FLIP)
                        comp, _ = _render(rig, action, "right", pose)
                        under = C._diff(base, comp)
                        gone = ImageChops.subtract(base.split()[3], comp.split()[3]).point(lambda v: 255 if v else 0)
                        if not under.getbbox() and not gone.getbbox():
                            continue
                        box = (i * cw, a["row"] * ch, (i + 1) * cw, (a["row"] + 1) * ch)
                        cell = sheet.crop(box)
                        g = Image.new("L", (cw, ch), 0)
                        g.paste(gone, off)
                        cell.paste((0, 0, 0, 0), (0, 0), g)
                        u = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
                        u.paste(under, off)
                        cell.alpha_composite(u)
                        sheet.paste(cell, box[:2])
                        n += 1
                sheet.save(path[:-5] + ".png", optimize=True)
                print(f"{bid}: {n} quadros da direita")


def main(ids):
    for sid in ids:
        spec = C.SPECIES[sid]
        if not spec.get("make") or not any(sid in it["species"] for it in C.ITEMS.values()):
            continue
        items(sid, spec)
        bodies(sid, spec)
    hand_anchors.main(ids)


if __name__ == "__main__":
    main(sys.argv[1:] or list(C.SPECIES))
