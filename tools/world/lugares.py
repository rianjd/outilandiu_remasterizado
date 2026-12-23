#!/usr/bin/env python3
"""Onde se fica em cada cidade, por nome: world.json villages.<cidade>.lugares (px do mundo).
  village   praça          passeio   voltas longe da praça       market   feira
  gate      portões        postos    um lugar para cada um: {id: {"loc": lugar da rotina, "pts": [...], "shop": tipo}}
O NPC só diz o nome (data/README.md); quem lê é scripts/world/WorldPlaces.gd. Os pontos vêm da
planta (Tharion), de lugares.json ou da rua (as outras). gen_continent.py chama no fim; sozinho refaz
só este pedaço do world.json, sem mexer no mapa:  .venv/bin/python tools/world/lugares.py"""
import json
import os

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
FIXOS = {k: v for k, v in json.load(open(os.path.join(ROOT, "tools", "world", "lugares.json"), encoding="utf-8")).items() if k[0] != "_"}
T = 16
PORTAO = (-28, 28)        # os guardas ficam dos dois lados da passagem


def reservado(vila):
    """tiles (a partir do centro) que nada sólido pode ocupar"""
    return {(0, 0)} | {tuple(p) for l in FIXOS[vila].values() for p in l} if vila in FIXOS else set()


def _caixas(v):
    """px cobertos pelo desenho de cada construção, com 8 de folga"""
    import tharion as TH
    from gen_continent import sprite_span
    out = []
    for b in v["buildings"]:
        l, w, t = sprite_span(TH.house_of(b["v"])[1])
        out.append((b["base"][0] - l - 8, b["base"][1] - t - 8, b["base"][0] - l + w + 8, b["base"][1] + 8))
    return out


def _livre(caixas, x, y):
    return not any(x0 < x < x1 and y0 < y < y1 for x0, y0, x1, y1 in caixas)


def tharion(v):
    import tharion as TH
    tx0, ty0 = TH.origin(*((c - 8) // T for c in v["center"]))
    caixas = _caixas(v)

    def at(x, y):
        """tile da planta -> px do mundo; se uma construção cobre o lugar, o tile livre mais perto"""
        px, py = TH.at((x, y))
        px, py = tx0 * T + px, ty0 * T + py
        perto = sorted((i * i + j * j, px + i * T, py + j * T) for i in range(-9, 10) for j in range(-9, 10))
        return next([a, b] for _, a, b in perto if _livre(caixas, a, b))
    # de dentro de cada portão, na calçada
    portoes = [at(x, y - h) for (x, y), h in [(g, 21) for g in TH.GATES_OUT] + [(TH.GATES_INN[0], -5)]]
    postos = {"tharion_portao_%d" % (i + 1): {"loc": "gate", "pts": [[x + dx, y] for dx in PORTAO]} for i, (x, y) in enumerate(portoes)}
    postos.update({"tharion_barraca_%d" % (i + 1): {"loc": "market", "pts": [[tx0 * T + x, ty0 * T + y - 18]], "shop": kind}
                   for i, (kind, x, y) in enumerate(TH.stall_spots())})
    return {"village": [at(-30, 12), at(16, 10), at(-22, 18), at(3, 20)],           # praça do rei, catedral, rua comercial, feira
            "passeio": [at(-30, 54), at(20, 54), at(-36, 63), at(-60, -50), at(60, -20), at(65, 71), at(-93, 5)],
            "market": [at(-36, 63), at(20, 54)], "gate": portoes, "postos": postos}


def _espalha(pts, n, folga, perto):
    """até n pontos com `folga` px entre si, do mais perto de `perto` para fora"""
    out = []
    for p in sorted(pts, key=lambda p: (p[0] - perto[0]) ** 2 + (p[1] - perto[1]) ** 2):
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 >= folga ** 2 for q in out):
            out.append(p)
            if len(out) == n:
                break
    return out


def da_rua(vid, v, rua, estradas):
    """Cidade sem lista: tudo cai no meio da rua calçada (casa nunca fica sobre a rua)"""
    cx, cy = v["center"]
    m = v["ruas"]
    x0, y0 = m["x"] // T, m["y"] // T
    ys, xs = np.nonzero(rua[y0:y0 + m["h"] * m["cell"] // T, x0:x0 + m["w"] * m["cell"] // T])
    chao = [[int(x + x0) * T + 8, int(y + y0) * T + 8] for y, x in zip(ys, xs)]
    chao = [p for p in chao if all(rua[p[1] // T + j, p[0] // T + i] for i in (-1, 0, 1) for j in (-1, 0, 1))]

    def longe(p):
        return ((p[0] - cx) ** 2 + (p[1] - cy) ** 2) ** 0.5
    pontas = [pts[0 if a == vid else -1] for a, b, pts in estradas if vid in (a, b)]      # onde a estrada do mundo entra
    lojas = [b["door"] for b in v["buildings"] if b["use"] == "shop"]
    return {"village": _espalha([p for p in chao if longe(p) < 260], 12, 56, [cx, cy]),
            "passeio": _espalha([p for p in chao if longe(p) > 400], 8, 240, [cx, cy]),
            "market": [_espalha(chao, 1, 0, [x, y + 40])[0] for x, y in lojas],
            "gate": [_espalha([p for p in chao if longe(p) > 0.45 * max(v["radius"])], 1, 0, e)[0] for e in pontas]}


def grava(pasta):
    import ruas
    arq = os.path.join(pasta, "world.json")
    mundo = json.load(open(arq, encoding="utf-8"))
    rua = ruas.carrega(pasta, mundo)
    estradas = [(r["a"], r["b"], r["pts"]) for r in mundo["roads"]]
    for vid, v in mundo["villages"].items():
        if vid == "tharion":
            v["lugares"] = tharion(v)
        elif vid in FIXOS:
            v["lugares"] = {k: [[v["center"][0] + x * T, v["center"][1] + y * T] for x, y in l] for k, l in FIXOS[vid].items()}
        else:
            v["lugares"] = da_rua(vid, v, rua, estradas)
    with open(arq, "w", encoding="utf-8") as f:
        json.dump(mundo, f, ensure_ascii=False, separators=(",", ":"))
    return mundo


if __name__ == "__main__":
    for vid, v in grava(os.path.join(ROOT, "world_data", "continent"))["villages"].items():
        print("%-11s" % vid, {k: len(l) for k, l in v["lugares"].items()})
