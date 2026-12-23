"""Leva para as folhas do jogo só o que o gerador mudou desde outra versão:
desenha corpo, cabelos e roupas de vestir com o chibi.py antigo (do git) e com o
atual, e troca na folha apenas os pixels em que os dois diferem. O resto, com os
ajustes feitos à mão, fica. Espécie com keep_body (ajustada à mão): o corpo não
é tocado, e o cabelo em down_right é o down_left da própria folha, espelhado.
Depois rode hand_anchors.py, hold_arm.py e same_hand.items (itens na mão).
Uso: .venv/bin/python tools/sprites/repaint.py <versão do git> <espécie ...>
Saída por folha: pixels trocados, e quantos deles não eram os do gerador antigo."""
import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chibi as C  # noqa: E402
from PIL import Image  # noqa: E402

WORN = ("armor", "helmet")      # o que vai na mão é refeito inteiro por same_hand/hold_arm


def old_chibi(ref):
    """chibi.py da versão pedida, como outro módulo."""
    src = subprocess.run(["git", "-C", HERE, "show", ref + ":./chibi.py"], check=True, capture_output=True).stdout
    path = os.path.join(tempfile.mkdtemp(), "chibi_antigo.py")
    with open(path, "wb") as f:
        f.write(src)
    sys.path.insert(0, os.path.dirname(path))
    import chibi_antigo
    return chibi_antigo


def mirror_hair(path):
    with open(path + ".json") as f:
        m = json.load(f)
    sheet = Image.open(path + ".png").convert("RGBA")
    (cw, ch), ax = m["cell"], m["anchor"][0]
    for row, a in m["anims"].items():
        src = m["anims"].get(row.replace("down_right", "down_left"))
        for i in range(a["frames"] if row.endswith("down_right") and src else 0):
            cell = sheet.crop((i * cw, src["row"] * ch, (i + 1) * cw, (src["row"] + 1) * ch))
            t = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            t.paste(cell.transpose(Image.FLIP_LEFT_RIGHT), (2 * ax - cw, 0))
            sheet.paste(t, (i * cw, a["row"] * ch))
    sheet.save(path + ".png", optimize=True)


def sheets_of(sid, spec=None):
    """(rótulo do rig, folha, camada) de tudo que se redesenha na espécie."""
    spec = spec or C.SPECIES[sid]
    for st in spec.get("built_stages") or range(1, spec["stages"] + 1):
        for of in [None] + list(C.OUTFITS.get(sid, {})):
            bid = C.body_id(sid, st, None) + ("_" + of if of else "")
            if not os.path.exists(os.path.join(C.OUT_DIR, bid + ".json")):
                continue
            out = {} if spec.get("keep_body") else {bid: ("body", "")}
            for path in glob.glob(os.path.join(C.OUT_DIR, "equip", f"hair_{bid}*.json")):
                with open(path) as f:
                    style = json.load(f).get("style", "")
                if os.path.basename(path) == f"hair_{bid}{'_' + style if style else ''}.json":
                    out["equip/" + os.path.basename(path)[:-5]] = ("hair", style)
            if spec.get("keep_body"):
                out = {k: v for k, v in out.items() if v[0] != "hair"}
            if st == 1 and not of:
                out.update({f"equip/{k}_{sid}": ("item", k) for k, it in C.ITEMS.items()
                            if it["kind"] in WORN and sid in it["species"]})
            yield st, of, out


def draw(M, sid, st, of, sheets, acts=None):
    """{camada: linhas}; acts = só estas ações (e a morte), para não encher a memória."""
    spec = M.SPECIES[sid]
    rig = spec["make"](st)
    if of:
        M.OUTFITS[sid][of](rig)
    fn = {"body": lambda _: None, "item": lambda k: M.ITEMS[k]["draw"],
          "hair": lambda s: M.hair_style_fn(s) if s else M.draw_hair}
    layers = {("hair:" if kind == "hair" else "") + name: fn[kind](arg) for name, (kind, arg) in sheets.items()}
    todas = M.species_actions
    M.species_actions = lambda sp: [a for a in todas(sp) if not acts or a[0] in acts]
    try:
        return M._frames_for(rig, spec, layers)
    finally:
        M.species_actions = todas


def main(ref, ids):
    old = old_chibi(ref)
    for sid in ids:
        if C.SPECIES[sid].get("keep_body"):
            mirror_hair(os.path.join(C.OUT_DIR, "equip", "hair_" + sid))
        for st, of, sheets in sheets_of(sid):
            a, b = draw(old, sid, st, of, sheets), draw(C, sid, st, of, sheets)
            for key in b:
                name = key.removeprefix("hair:")
                path = os.path.join(C.OUT_DIR, name)
                with open(path + ".json") as f:
                    m = json.load(f)
                sheet = Image.open(path + ".png").convert("RGBA")
                px, (cw, ch) = sheet.load(), m["cell"]
                ox, oy = m["anchor"][0] - C.FOOT_PX[0], m["anchor"][1] - C.FOOT_PX[1]
                n = hand = 0
                rows = set()
                for row in set(a[key]) & set(b[key]) & set(m["anims"]):
                    for i, (p, q) in enumerate(zip(a[key][row][0], b[key][row][0])):
                        if p.tobytes() == q.tobytes():
                            continue
                        p, q = p.load(), q.load()
                        for y in range(max(0, -oy), C.CANVAS_PX):
                            for x in range(max(0, -ox), C.CANVAS_PX):
                                if p[x, y] == q[x, y] or x + ox >= cw or y + oy >= ch:
                                    continue
                                at = (i * cw + x + ox, m["anims"][row]["row"] * ch + y + oy)
                                if px[at] != q[x, y]:
                                    n, hand = n + 1, hand + (px[at] != p[x, y])
                                    px[at] = q[x, y]
                                    rows.add(row)
                if n:
                    sheet.save(path + ".png", optimize=True)
                print(f"{name}: {n} px, {hand} fora do gerador antigo; {' '.join(sorted(rows))}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
