#!/usr/bin/env python3
"""Goblin Pack #1 (assets_src/goblin): os .gif vêm ampliados 8x e com fundo preto.

Gera assets_src/goblin/strips/<id>.png: quadros no tamanho nativo, lado a lado,
fundo transparente, todos com a mesma caixa (união dos recortes). Os quadros
0-5 são "parado"; o resto é o ataque (tags dos .aseprite). Só olham para a
direita: build_sprites.py espelha para a esquerda e deriva andar/dano/morte.
"""
import os

from PIL import Image, ImageSequence

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "assets_src", "goblin")
OUT = os.path.join(SRC, "strips")
GOBLINS = {"goblin_warrior": "GoblinWarrior", "goblin_hunter": "GoblinHunter", "goblin_rogue": "GoblinRogue",
           "goblin_poison": "GoblinRoguePoison", "goblin_barbarian": "GoblinBarbarian", "goblin_king": "GoblinKingB"}
SCALE = 8


def frames(name):
    im = Image.open(os.path.join(SRC, name + ".gif"))
    out = []
    for f in ImageSequence.Iterator(im):
        f = f.convert("RGBA")
        f = f.resize((f.width // SCALE, f.height // SCALE), Image.Resampling.NEAREST)
        f.putdata([(0, 0, 0, 0) if p[:3] == (0, 0, 0) else p for p in f.getdata()])
        out.append(f)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    for gid, name in GOBLINS.items():
        fr = frames(name)
        bbs = [f.getbbox() for f in fr if f.getbbox()]
        x0, y0 = min(b[0] for b in bbs), min(b[1] for b in bbs)
        x1, y1 = max(b[2] for b in bbs), max(b[3] for b in bbs)
        w, h = x1 - x0 + 2, y1 - y0 + 1      # 1 px de folga dos lados
        sheet = Image.new("RGBA", (w * len(fr), h), (0, 0, 0, 0))
        for i, f in enumerate(fr):
            sheet.alpha_composite(f.crop((x0 - 1, y0, x1 + 1, y1)), (i * w, 0))
        sheet.save(os.path.join(OUT, gid + ".png"))
        print(f"{gid}: {len(fr)} quadros de {w}x{h}")


if __name__ == "__main__":
    main()
