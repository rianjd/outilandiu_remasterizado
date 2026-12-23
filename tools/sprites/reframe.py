"""Muda a quantidade de quadros das linhas (golpe 4 -> 6, corrida 6 -> 8) sem
redesenhar o corpo: cada quadro novo é a CÓPIA de um quadro da folha do jogo em que
só mudam os pixels que o esqueleto mudou entre a pose de origem (gerador antigo) e a
nova. Tronco e cabeça da origem são os mesmos, então nas folhas ajustadas à mão só
braços e pernas andam.
  FROM: linha -> quadro de origem (ação, quadro) de cada quadro novo.
Faz corpo, cabelo, roupa de vestir, mãos do manifesto, itens de mão e as folhas
_tocha/_cajado. Depois: import e BakeBreath.tscn.
Uso: .venv/bin/python tools/sprites/reframe.py <versão do git> <espécie ...>
     (a versão é a do gerador que fez as folhas atuais; a espécie é obrigatória)"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi as C  # noqa: E402
import hand_anchors  # noqa: E402
import hold_arm  # noqa: E402
import repaint  # noqa: E402
import same_hand  # noqa: E402
from PIL import Image, ImageChops  # noqa: E402

STRIKE = [("idle", 0), (None, 0), (None, 1), (None, 2), (None, 3), ("idle", 0)]       # None = a própria linha
MORTE = (6, 8)        # quadros e fps da morte: 3 da queda e 3 se desfazendo
SO_BRACO = ("attack_bow",)      # tiro com arco: o corpo é o parado, só os braços mudam (_braco)
FROM = dict({a: STRIKE for a in C.TIMING}, attack_bow=[("idle", 0)] * 6, run=[(None, k) for k in (0, 1, 1, 2, 3, 4, 4, 5)],
            death=[(None, k) for k in range(MORTE[0])])
SEMPRE = ("death",)   # mesma quantidade de quadros: só leva o que o rig mudou


def _sheet(name):
    path = os.path.join(C.OUT_DIR, name)
    with open(path + ".json") as f:
        return json.load(f), Image.open(path + ".png").convert("RGBA")


def _save(name, m, sheet):
    path = os.path.join(C.OUT_DIR, name)
    sheet.save(path + ".png", optimize=True)
    with open(path + ".json", "w") as f:
        json.dump(m, f, indent=1)


def _cell(m, sheet, row, i):
    (cw, ch), r = m["cell"], m["anims"][row]["row"]
    return sheet.crop((i * cw, r * ch, (i + 1) * cw, (r + 1) * ch))


def _todo(m, spec):
    """linhas que ainda não têm a quantidade de quadros nova (e as de SEMPRE): linha -> (quadros, fps, origem)"""
    acts = {"death": MORTE, **{a: (n, fps) for a, n, fps, _, _ in C.species_actions(spec)}}
    out = {}
    for row, a in m["anims"].items():
        action = C.row_action(row)
        if action in FROM and action in acts and (action in SEMPRE or a["frames"] != acts[action][0]):
            d = row[len(action):]
            out[row] = acts[action] + ([((s + d) if s else row, k) for s, k in FROM[action]],)
    return out


def _widen(m, sheet, todo):
    """Folha com colunas para os quadros novos; as linhas de `todo` saem vazias e com o tempo novo."""
    cw, ch = m["cell"]
    cols = max([a["frames"] for r, a in m["anims"].items() if r not in todo] + [t[0] for t in todo.values()])
    out = Image.new("RGBA", (cols * cw, sheet.height), (0, 0, 0, 0))
    out.paste(sheet.crop((0, 0, min(sheet.width, out.width), sheet.height)), (0, 0))
    m = dict(m, anims={r: dict(a) for r, a in m["anims"].items()})
    for row, (n, fps, _) in todo.items():
        a = m["anims"][row]
        out.paste((0, 0, 0, 0), (0, a["row"] * ch, out.width, (a["row"] + 1) * ch))
        a.update(frames=n, fps=fps, **C.timing(row, n))
    return m, out


def _patch(cell, src, new, off):
    """cell com os pixels em que src e new (do rig) diferem trocados pelos de new"""
    mask = Image.new("L", cell.size, 0)
    put = Image.new("RGBA", cell.size, (0, 0, 0, 0))
    diff = ImageChops.difference(src, new).split()
    m = diff[0]
    for ch in diff[1:]:
        m = ImageChops.lighter(m, ch)
    mask.paste(m.point(lambda v: 255 if v else 0), off)
    put.paste(new, off)
    out = cell.copy()
    out.paste(put, (0, 0), mask)
    return out


def _braco(rig, fn, row, i, cell, src, new, off):
    """cell com os braços novos, sem tocar no resto do corpo ajustado à mão. Vale `new` (o rig) onde
    há braço novo, onde a folha ainda é a do gerador (src) e onde sobrou braço antigo: manga ou pele
    solta, fora da cabeça."""
    action, d = same_hand._dir_of(row)
    _, shapes, corpo, _ = same_hand._montado(rig, action, d, C.decorate(fn(i, rig), rig, action, i))
    braco = C._diff(C.render([s for s in shapes if str(s.group)[:3] not in ("arm", "han")]), corpo)
    hx, hy = (v * C.RES for v in rig.P(rig.head_c))
    if d == "right" and rig.side_view:
        braco, hx = braco.transpose(same_hand.FLIP), braco.width - hx
    rig.mirror = False
    pal, r = rig.o["pal"], rig.o["head_r"] * C.RES + 0.5
    roupa = {tuple(c) for k in pal if k not in ("skin", "sleeve") and isinstance(pal[k][0], tuple) for c in pal[k]}
    solta = {tuple(c) for k in ("skin", "sleeve") if k in pal for c in pal[k]} - roupa
    na_celula = lambda im: (lambda t: (t.paste(im, off), t)[1])(Image.new("RGBA", cell.size, (0, 0, 0, 0)))
    out = cell.copy()
    o, a, b, m = (im.load() for im in (out, na_celula(src), na_celula(new), na_celula(braco)))
    for y in range(cell.height):
        for x in range(cell.width):
            fora = (x - off[0] + 0.5 - hx) ** 2 + (y - off[1] + 0.5 - hy) ** 2 > r * r
            if m[x, y][3] or o[x, y] == a[x, y] or (o[x, y][3] and o[x, y][:3] in solta and fora):
                o[x, y] = b[x, y]
    return out


def _na_mao(sid):
    """(item, folha) do que a espécie segura"""
    return [(k, f"equip/{k}_{sid}") for k, it in C.ITEMS.items() if it["kind"] in same_hand.HAND_KINDS
            and sid in it["species"] and os.path.exists(os.path.join(C.OUT_DIR, f"equip/{k}_{sid}.json"))]


def _worn(old, sid):
    """Corpo, cabelo, roupa e itens: a folha nova sai da folha do jogo + a diferença do rig.
    Devolve as linhas que mudaram."""
    mudou = set()
    spec = dict(C.SPECIES[sid], keep_body=False)      # aqui o corpo feito à mão também ganha quadros
    for st, of, sheets in repaint.sheets_of(sid, spec):
        sheets = {**sheets, **({} if of or st > 1 else {n: ("item", k) for k, n in _na_mao(sid)})}
        linhas = {r for n in sheets for t in [_todo(_sheet(n)[0], spec)] for r, v in t.items() for r in (r, *[s for s, _ in v[2]])}
        acts = {C.row_action(r) for r in linhas}
        a, b = (repaint.draw(M, sid, st, of, sheets, acts) for M in (old, C))
        corpos = {n for n, (tipo, _) in sheets.items() if tipo == "body"}
        boneco, fns = spec["make"](st), {x: f for x, _, _, _, f in C.species_actions(spec)}
        if of:
            C.OUTFITS[sid][of](boneco)
        for key in b:
            name = key.removeprefix("hair:")
            m0, s0 = _sheet(name)
            todo = _todo(m0, spec)
            if not todo:
                continue
            mudou |= set(todo)
            m, s = _widen(m0, s0, todo)
            off = (m["anchor"][0] - C.FOOT_PX[0], m["anchor"][1] - C.FOOT_PX[1])
            blank = Image.new("RGBA", (C.CANVAS_PX, C.CANVAS_PX), (0, 0, 0, 0))
            rig = lambda sh, row, i: sh[key][row][0][i] if row in sh[key] else blank
            for row, (n, _, src) in todo.items():
                for i, (r0, k) in enumerate(src):
                    base = _cell(m0, s0, r0, k) if r0 in m0["anims"] else Image.new("RGBA", tuple(m["cell"]))
                    antes, depois = rig(a, r0, k), rig(b, row, i)
                    so_braco = name in corpos and C.row_action(row) in SO_BRACO
                    s.paste(_braco(boneco, fns[C.row_action(row)], row, i, base, antes, depois, off) if so_braco else _patch(base, antes, depois, off),
                            (i * m["cell"][0], m["anims"][row]["row"] * m["cell"][1]))
            if "death" in todo:
                _desfaz(m, s, C.SPECIES[sid]["make"](st).o["pal"]["shirt"])
            if "hands" in m:
                _hands(sid, st, of, m, s, todo)
            _save(name, m, s)
            print(name, len(todo), "linhas", flush=True)
    return mudou


def _desfaz(m, sheet, shirt):
    """Os quadros da morte que se desfazem saem do último da queda, já na folha."""
    (cw, _), n = m["cell"], MORTE[0] - len(C.DEATH_STEPS)
    y = m["anims"]["death"]["row"] * m["cell"][1]
    for i, im in enumerate(C.death_row([_cell(m, sheet, "death", n - 1)], shirt)[1:]):
        sheet.paste(im, ((n + i) * cw, y))


def _hands(sid, st, of, m, sheet, rows):
    spec = C.SPECIES[sid]
    rig = spec["make"](st)
    if of:
        C.OUTFITS[sid][of](rig)
    skin = {tuple(c) for c in rig.o["pal"]["skin"]}
    m["hands"] = {k: dict(v) for k, v in m["hands"].items()}
    for key, side in hand_anchors.HANDS.items():
        new = hand_anchors.rows_for(rig, spec, side)
        for row in set(rows) & set(new):
            m["hands"][key][row] = [h[:2] + [hand_anchors._visible(sheet, m, row, i, h, skin)]
                                    for i, h in enumerate(new[row])]


def _keep(sid):
    """Corpo à mão com item na mão: _cajado sai inteiro do corpo (hold_arm); em _tocha as
    linhas da tocha ficam como estão e o resto é o do corpo."""
    spec = C.SPECIES[sid]
    m, s = _sheet(sid)
    hold_arm.build_body(spec["make"](1), spec, sid, "cajado")
    t0, ts = _sheet(sid + "_tocha")
    out = s.copy()
    hands = {k: dict(v) for k, v in m["hands"].items()}
    for row, a in t0["anims"].items():
        if C.row_action(row) in hold_arm.HOLDS["tocha"]["actions"]:
            y, (cw, ch) = a["row"], t0["cell"]
            out.paste((0, 0, 0, 0), (0, y * ch, out.width, (y + 1) * ch))
            out.paste(ts.crop((0, y * ch, cw * a["frames"], (y + 1) * ch)), (0, y * ch))
            for k in hands:
                hands[k][row] = t0["hands"][k][row]
    _save(sid + "_tocha", dict(t0, anims=m["anims"], hands=hands), out)
    hold_arm.build_items(sid, spec, "cajado")


def main(ref, ids):
    old = repaint.old_chibi(ref)
    for sid in ids:
        linhas = _worn(old, sid)
        same_hand.items(sid, C.SPECIES[sid], linhas)      # na mão, o item destas linhas é inteiro do gerador (menos na morte)
        if C.SPECIES[sid].get("keep_body"):
            _keep(sid)
        else:
            hold_arm.main(list(hold_arm.HOLDS), [sid])


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])
