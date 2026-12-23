"""Diagnóstico das mãos quadro a quadro (não grava nada no jogo).
Para cada corpo jogável e cada item de mão: compõe corpo + camada do item,
marca a âncora "main" (vermelho) e "off" (azul) e mede:
  - pega:  distância da âncora da mão do item ao pixel do item mais perto
           (item na mão certa = perto da sua mão, longe da outra)
  - cabeça: pixels do item por cima do círculo da cabeça
  - lado:  em que lado da tela fica a mão main em cada direção (a mão de
           verdade tem de ser a mesma: direita do boneco)
Uso: .venv/bin/python tools/sprites/hand_check.py [saida_dir] [espécie ...]
Gera <saida>/maos_<espécie>.png (folha) e imprime o resumo."""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import chibi as C  # noqa: E402
import hand_anchors as H  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
SP = os.path.join(ROOT, "images", "sprites")
ITEMS = {"main": ["espada_ferro", "machado", "adaga_ferro", "cajado_carvalho", "arco_curto"],
         "off": ["escudo_madeira"]}
ACTIONS = ("idle", "walk", "run", "attack_sword", "attack_staff", "attack_bow", "cast")
DIRS = ["down", "down_left", "left", "up_left", "up", "up_right", "right", "down_right"]
BODIES = {"dude": "dude", "anao": "anao", "mage": "mage_1"}


def load(path):
    m = json.load(open(path + ".json"))
    return m, Image.open(path + ".png").convert("RGBA")


def cell(m, im, row, f):
    cw, ch = m["cell"]
    r = m["anims"][row]["row"]
    f = min(f, m["anims"][row]["frames"] - 1)
    return im.crop((f * cw, r * ch, (f + 1) * cw, (r + 1) * ch))


def check(sid, out_dir):
    spec = C.SPECIES[sid]
    rig = spec["make"](1)
    bid = BODIES[sid]
    bm, bim = load(os.path.join(SP, bid))
    heads = H.rows_for(rig, spec, 1)       # [x, y, [hx, hy, hr]] por quadro
    hands = bm.get("hands", {})
    ax, ay = bm["anchor"]
    report, tiles = [], []
    for hand, arts in ITEMS.items():
        for art in arts:
            p = os.path.join(SP, "equip", f"{art}_{sid}")
            if not os.path.exists(p + ".json"):
                continue
            im_, iim = load(p)
            for action in ACTIONS:
                for d in DIRS:
                    row = f"{action}_{d}"
                    if row not in bm["anims"] or row not in im_["anims"] or row not in hands.get(hand, {}):
                        continue
                    for f in range(bm["anims"][row]["frames"]):
                        body, item = cell(bm, bim, row, f), cell(im_, iim, row, f)
                        pts = [(x, y) for y in range(item.height) for x in range(item.width) if item.getpixel((x, y))[3]]
                        if not pts:
                            continue
                        def near(side):
                            h = hands[side][row][f]
                            hx, hy = ax + h[0], ay + h[1]
                            return min(math.hypot(x - hx, y - hy) for x, y in pts)
                        dm, do = near(hand), near("off" if hand == "main" else "main")
                        hd = heads.get(row, [None] * 99)[f] if row in heads else None
                        over = 0
                        if hd:
                            cx, cy, r = ax + hd[2][0], ay + hd[2][1], hd[2][2]
                            over = sum(1 for x, y in pts if (x - cx) ** 2 + (y - cy) ** 2 <= (r - 1) ** 2)
                        bad = dm > 3.5 or dm > do or over > 0
                        report.append((art, row, f, round(dm, 1), round(do, 1), over, bad))
                        if f == 0 or bad:
                            t = body.copy()
                            t.alpha_composite(item)
                            dr = ImageDraw.Draw(t)
                            for side, col in (("main", (255, 40, 40, 255)), ("off", (60, 120, 255, 255))):
                                h = hands[side][row][f]
                                dr.point((ax + h[0], ay + h[1]), fill=col)
                            tiles.append((f"{art[:7]} {row} {f}" + (" X" if bad else ""), t, bad))
    # lado da mão main por direção (quadro 0 do idle)
    sides = {}
    for d in DIRS:
        h = hands.get("main", {}).get(f"idle_{d}")
        if h:
            sides[d] = ("esq" if h[0][0] < 0 else "dir") + (" frente" if h[0][2] else " atrás")
    # folha: só os ruins + amostra
    shown = [t for t in tiles if t[2]][:120] + [t for t in tiles if not t[2]][:24]
    if shown:
        Z, cw, ch = 3, bm["cell"][0], bm["cell"][1]
        cols = 8
        rows = (len(shown) + cols - 1) // cols
        sheet = Image.new("RGBA", (cols * (cw * Z + 6), rows * (ch * Z + 14)), (40, 40, 48, 255))
        dr = ImageDraw.Draw(sheet)
        for i, (lab, t, bad) in enumerate(shown):
            x, y = (i % cols) * (cw * Z + 6), (i // cols) * (ch * Z + 14)
            dr.text((x + 2, y), lab, fill=(255, 120, 120) if bad else (200, 200, 200))
            sheet.alpha_composite(t.resize((cw * Z, ch * Z), Image.NEAREST), (x, y + 12))
        sheet.save(os.path.join(out_dir, f"maos_{sid}.png"))
    return report, sides


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    for sid in sys.argv[2:] or list(BODIES):
        rep, sides = check(sid, out)
        bad = [r for r in rep if r[6]]
        print(f"== {sid}: {len(rep)} quadros, {len(bad)} ruins | lado da main: {sides}")
        by = {}
        for art, row, f, dm, do, over, b in bad:
            k = (art, row.rsplit("_", 1)[0] if row.split("_")[-1] in ("down", "up", "left", "right") else row)
            by.setdefault((art, row), []).append((f, dm, do, over))
        for (art, row), fs in sorted(by.items()):
            print(f"  {art:16s} {row:24s} " + " ".join(f"q{f}:m{dm}/o{do}/cab{ov}" for f, dm, do, ov in fs))


if __name__ == "__main__":
    main()
