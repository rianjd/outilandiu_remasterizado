"""Confere cada lugar do continente: casas próprias, um bioma só, sem pico nem lava,
sem água sob construção, longe do terreno vizinho e dentro do mapa.
O gerador chama check() no fim; sozinho (python check_places.py) roda só o relevo,
e mostra a tabela de biomas e a área de cada região."""
import json
import sys
from collections import Counter

import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree

GAP = 25          # tiles livres entre dois terrenos
DEPTH = 4         # tiles de fundo de uma construção
WET = 0.20        # parte do terreno que rio, lago e praia podem ocupar
SHORE_WET = 0.50  # idem, em vila de porto (tem rua "shore")


def table(c, names):
    """[(id, {bioma: %}, % de água, folga até o terreno mais perto, vizinho)]"""
    ter = {s["id"]: c.terrain(s) for s in c.sites}
    edge = {k: cKDTree(np.argwhere(t & ~nd.binary_erosion(t))) for k, t in ter.items()}
    out = []
    for k, t in ter.items():
        own = t & ~getattr(c, "oasis", np.False_)          # a beira do oásis é verde de propósito
        n = np.bincount(c.biome[own], minlength=len(names))
        near = min((float(edge[o].query(edge[k].data)[0].min()), o) for o in ter if o != k)
        touch = (t & ter[near[1]]).any()
        out.append((k, {names[i]: 100.0 * float(n[i]) / own.sum() for i in np.argsort(-n) if n[i]},
                    100.0 * (t & c.wet).sum() / t.sum(), 0 if touch else near[0], near[1]))
    return out


def houses(c):
    """construções com água, pico ou lava embaixo (largura do desenho, DEPTH tiles para trás da base)"""
    import gen_continent as g
    folhas = {o["v"]: o["s"] for lista in c.objs.values() for o in lista if o["kind"] == "house"} if hasattr(c, "objs") else {}
    bad = []
    for b in (b for lista in getattr(c, "buildings", {}).values() for b in lista):
        left, w, _up = g.sprite_span(g.sheet_meta(folhas[b["v"]])[b["v"]])
        x, y = b["base"][0] - left, b["base"][1]
        box = slice(y // 16 - DEPTH, y // 16 + 1), slice(x // 16, (x + w) // 16 + 1)
        if (c.wet | c.peak | c.lava)[box].any():
            bad.append(b["id"])
    return bad


def stubs(c):
    """rios que entram num terreno e param nele: só uma saída e nenhum mar ou lago onde acabar"""
    lab, _ = nd.label(nd.binary_dilation(c.river, iterations=7))      # o vau de uma estrada não corta o rio
    pool = nd.binary_dilation((~c.landmask | c.lake), iterations=4)
    out = []
    for s in c.sites:
        box = c._around(s, 10)
        inside = c.terrain(s)[box]
        ids = np.unique(lab[box][inside & c.river[box]])
        for i in ids[ids > 0]:
            piece = (lab[box] == i) & c.river[box]
            ring = nd.binary_dilation(inside, iterations=2) & ~inside
            _, sides = nd.label(nd.binary_dilation(piece & ring, iterations=3))
            if sides < 2 and not (piece & pool[box]).any():
                out.append("%s (%d saídas)" % (s["id"], sides))
    return out


def check(c, names):
    errs = ["construção sobre água ou pico: " + b for b in houses(c)] + ["rio que para no meio de " + r for r in stubs(c)]
    folhas = Counter(s["style"] for s in c.sites)
    errs += ["casas de %s em %d cidades (máximo 2)" % (k, n) for k, n in folhas.items() if n > 2]
    porto = {s["id"] for s in c.sites if any("shore" in st for st in s["streets"])}
    for k, bio, wet, gap, near in table(c, names):
        if len(bio) > 1:
            errs.append("%s em %d biomas: %s" % (k, len(bio), {b: round(v, 1) for b, v in bio.items()}))
        if gap < GAP:
            errs.append("%s a %d tiles do terreno de %s (mínimo %d)" % (k, gap, near, GAP))
        if wet > 100 * (SHORE_WET if k in porto else WET):
            errs.append("%s com %.0f%% do terreno na água" % (k, wet))
    if errs:
        raise SystemExit("LUGARES COM ERRO:\n  " + "\n  ".join(errs))


def main():
    import gen_continent as g
    c = g.Continent(json.load(open(g.CFG)))
    for step in (c.land, c.places, c.regions, c.elevation, c.rivers, c.lakes, c.water, c.settlements, c.roads, c.biomes, c.points_of_interest):
        step()
    for k, bio, wet, gap, near in table(c, g.BIOMES):
        print("%-11s %-46s água %2.0f%%  vizinho %s a %d" % (k, " ".join("%s %.0f" % (b, v) for b, v in bio.items()), wet, near, gap))
    land = c.landmask
    for i, r in enumerate(c.cfg["regions"]):
        a, b = ((m == i) & land for m in (c.reg_free, c.reg))
        print("região %-12s %7d -> %7d tiles (%+.0f%%)" % (r["id"], a.sum(), b.sum(), 100.0 * b.sum() / max(1, a.sum()) - 100))
    if len(sys.argv) > 1:        # campos para desenhar o mapa
        np.savez_compressed(sys.argv[1], biome=c.biome, wet=c.wet, reg=c.reg, road=c.road > 0.3)
        json.dump({"roads": c.road_lines, "pois": c.pois, "bridges": c.bridges}, open(sys.argv[1] + ".json", "w"))
    check(c, g.BIOMES)
    print("lugares OK")


if __name__ == "__main__":
    main()
