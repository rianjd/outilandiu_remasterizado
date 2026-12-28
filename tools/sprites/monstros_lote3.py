#!/usr/bin/env python3
"""Imagem única do lote 3: os 5 ao lado do humano e do ogro, ampliados e em 1x, e em 1x junto dos do lote 1.
Uso: python tools/sprites/monstros_lote3.py <arquivo.png>"""
import sys

from PIL import Image

import monstros as M
import monstros_prancha as P

IDS = ("verme", "grifo", "troll", "espectro", "planta")
LOTE1 = ("urso", "javali", "jacare", "salamandra", "escorpiao")
Z, L, H = 4, 2040, 98


def dupla(i):
    return (P.sprite(i, "left"), P.sprite(i, "down")) if i in IDS else (P.pronto(i, "idle_left"), P.pronto(i))


def linha(ids):
    """Humano e ogro à esquerda; cada monstro de lado e de frente, no chão do seu bioma."""
    larg, r = L // Z, 104
    f, W, y = P.chao("grass", larg, H), (larg - r) // len(ids), H - 22
    for k, i in enumerate(ids):
        f.paste(P.chao(M.ESPECIES[i]["bioma"], W, H), (r + W * k, 0))
    P.cola(f, P.pronto("dude"), 20, y)
    P.cola(f, P.pronto("ogre"), 72, y)
    for k, i in enumerate(ids):
        P.par(f, *dupla(i), r + W * k + W // 2, y, 8, M.ESPECIES[i].get("voa"))
    g = f.resize((L, H * Z), 0)
    for x, t in ((20, "Humano"), (72, "Ogro")):
        P.letreiro(g, x * Z, (H - 11) * Z, t, 20)
    for k, i in enumerate(ids):
        P.letreiro(g, (r + W * k + W // 2) * Z, (H - 11) * Z, M.ESPECIES[i]["nome"])
    return g


refs = [(t, "grass", [dupla(n)]) for n, t in P.REFS]
item = lambda i: (M.ESPECIES[i]["nome"], M.ESPECIES[i]["bioma"], [dupla(i)])
partes = [P.titulo(L, "LOTE 3 AO LADO DO HUMANO E DO OGRO"), linha(IDS[:3]), linha(IDS[3:]),
          P.titulo(L, "Tamanho real no jogo (1x)"), P.faixa(L, refs + [item(i) for i in IDS], 122),
          P.titulo(L, "Os do lote 1, já no jogo, na mesma escala (1x)"), P.faixa(L, refs + [item(i) for i in LOTE1], 122)]
out, y = Image.new("RGBA", (L, sum(p.height for p in partes))), 0
for p in partes:
    out.paste(p, (0, y))
    y += p.height
out.convert("RGB").save(sys.argv[1])
