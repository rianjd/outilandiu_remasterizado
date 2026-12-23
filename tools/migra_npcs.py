#!/usr/bin/env python3
"""Passa NPC escrito no formato antigo para o de agora (data/README.md). Pode rodar quantas vezes quiser:
o que já está no formato novo fica como está.
  python3 tools/migra_npcs.py [gente.json]
- "bonds" dentro do NPC vira laço em data/world/lacos.json
- "places" (coordenadas) dá lugar a "casa" e "trabalho": as construções onde o jogo já punha a pessoa,
  lidas de gente.json (tests/Gente.tscn no formato antigo); sem ele, o jogo escolhe pela vaga
- coordenada solta de missão ("x", "y") vira {"at": lugar mais perto, "off": [dx, dy]}"""
import glob
import json
import os
import re
import sys

from gen_familias import LACOS, ROOT, salva
from npc_gente import acerta, arquivos, grava

MUNDO = json.load(open(os.path.join(ROOT, "world_data", "continent", "world.json"), encoding="utf-8"))
# laço sem lembranças: o que um acha do outro -> o que o outro acha dele ("" = de um lado só)
SIMPLES = {"confia": "confia", "protege": "confia", "consulta": "respeita", "respeita": "confia", "ajuda na roça": "ajuda na roça",
           "aprendiz": "mestra", "amigo de infância": "amigo de infância", "amiga de infância": "amiga de infância", "acha que ela exagera": "confia"}


def lacos(npcs):
    doc = json.load(open(LACOS, encoding="utf-8"))
    simples = doc.setdefault("simples", dict(SIMPLES))
    tem = {frozenset((l["a"], l["b"])) for l in doc["lacos"]}
    soltos = {n["id"]: {j: k for j, k in n["bonds"].items() if frozenset((n["id"], j)) not in tem} for n in npcs if "bonds" in n}
    novos = []
    while any(soltos.values()):
        # primeiro o par que está na frente da lista dos dois: a ordem dos laços de cada um não muda
        pares = [(i, next(iter(js))) for i, js in soltos.items() if js]
        a, b = next(((i, j) for i, j in pares if next(iter(soltos.get(j) or {i: 0})) == i), pares[0])
        ida, volta = soltos[a].pop(b), soltos.get(b, {}).pop(a, "")
        if simples.get(ida) != volta and simples.get(volta) == ida:
            a, b, ida, volta = b, a, volta, ida
        if simples.get(ida, volta) != volta:
            raise SystemExit("%s -> %s: '%s' volta '%s'; escreva o tipo em \"simples\" de lacos.json" % (a, b, ida, volta))
        simples.setdefault(ida, volta)
        novos.append({"a": a, "b": b, "kind": ida})
    for n in npcs:
        n.pop("bonds", None)
    doc["lacos"] = novos + doc["lacos"]
    salva(LACOS, doc)
    return len(novos)


def lugares(docs, gente):
    """a barraca e o portão são o posto do mapa que tem exatamente os pontos dela"""
    postos = {json.dumps(p["pts"]): i for v in MUNDO["villages"].values() for i, p in v["lugares"].get("postos", {}).items()}
    n_ = 0
    for d in docs.values():
        d.pop("village_center", None)
        for n in d.get("npcs", []):
            if "places" not in n:
                continue
            g = gente.get(n["id"], {})
            pontos = n.pop("places")
            posto = [postos[json.dumps(p)] for p in pontos.values() if json.dumps(p) in postos]
            for k, v in (("casa", g.get("casa")), ("trabalho", g.get("trabalho") or (posto + [""])[0])):
                if v:
                    n[k] = v
            n.pop("shop", None)
            n.pop("stall", None)
            n_ += 1
    return n_


def missoes():
    """troca só o texto do par x, y: o resto do arquivo fica como foi escrito"""
    velho = MUNDO["moved"]["1"]
    n = 0

    def troca(m):
        nonlocal n
        x, y = float(m[1]), float(m[3])
        perto = min(velho["places"], key=lambda k: (velho["places"][k][0] - x) ** 2 + (velho["places"][k][1] - y) ** 2)
        off = [int(x - velho["places"][perto][0]), int(y - velho["places"][perto][1])]
        n += 1
        return '"at": "%s"' % {"mina": "mina_velha"}.get(perto, perto) + (m[2] + '"off": [%d, %d]' % tuple(off) if any(off) else "")
    for f in glob.glob(os.path.join(ROOT, "data", "quests", "*.json")):
        antes = open(f, encoding="utf-8").read()
        agora = re.sub(r'"x": (-?[\d.]+)(,\s*)"y": (-?[\d.]+)', troca, antes)
        if agora != antes:
            open(f, "w", encoding="utf-8").write(agora)
    return n


def main():
    docs = arquivos()
    gente = {g["id"]: g for g in json.load(open(sys.argv[1], encoding="utf-8"))} if len(sys.argv) > 1 else {}
    npcs = [n for d in docs.values() for n in d.get("npcs", [])]
    print(lacos(npcs), "laços novos")
    print(lugares(docs, gente), "NPCs e", missoes(), "pontos de missão com o lugar pelo nome")
    grava(docs)
    acerta()


if __name__ == "__main__":
    main()
