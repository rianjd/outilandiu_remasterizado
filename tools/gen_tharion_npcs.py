#!/usr/bin/env python3
# Moradores de Tharion (data/npcs/tharion.json), a capital: todas as raças menos
# dragão. Casa e trabalho são ids do mapa gerado (world.json): construções e
# postos (barracas da feira, portões). Primeiro as vagas (um comerciante por loja
# e por barraca, guardas nos portões), o resto é o que o sorteio de gen_npcs der.
# Quem já está escrito fica: rodar de novo só preenche o que falta.
import collections, json, os, random, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "world"))
import gen_npcs as G
from npc_gente import acerta      # noqa: E402
from shops import KINDS   # noqa: E402

VID = "tharion"
ARQ = os.path.join(ROOT, "data", "npcs", VID + ".json")
PER_HOME = 2              # moradores por casa
GUARDS_PER_GATE = 3


def main():
    v = json.load(open(os.path.join(ROOT, "world_data", "continent", "world.json"), encoding="utf-8"))["villages"][VID]
    postos = v["lugares"]["postos"]
    onde = {b["id"]: b["door"] for b in v["buildings"]}
    onde.update({i: p["pts"][0] for i, p in postos.items()})
    vagas = [(KINDS[b["shop"]][0], b["id"]) for b in v["buildings"] if b.get("shop")]
    vagas += [(KINDS[p["shop"]][0], i) for i, p in postos.items() if p.get("shop")]
    vagas += [("guard", i) for i, p in postos.items() if p["loc"] == "gate" for _ in range(GUARDS_PER_GATE)]
    doc = json.load(open(ARQ, encoding="utf-8")) if os.path.exists(ARQ) else {
        "version": 1, "village_id": VID, "description": "Moradores da capital Tharion (tools/gen_tharion_npcs.py): todas as raças menos dragão.", "npcs": []}
    npcs = doc["npcs"]
    ja = collections.Counter(n.get("trabalho") for n in npcs)
    falta = []
    for role, i in vagas:
        if ja[i] > 0:
            ja[i] -= 1
        else:
            falta.append((role, i))
    mora = collections.Counter(n.get("casa") for n in npcs)
    casas = [b["id"] for b in v["buildings"] if b["use"] == "house"]
    village = {"id": VID, "biome": "grass", "bias": [r for r in G.RACE_IDS if r != "dragon"]}
    antes = len(npcs)
    while len(npcs) < len(casas) * PER_HOME or falta:
        i = len(npcs) + 1
        rng = random.Random("npc-tharion-%d" % i)
        n = G.make_npc(village, i, rng)
        while n["species"] == "dragon":
            n = G.make_npc(village, i, rng)
        role, trabalho = falta.pop(0) if falta else ("villager", "")
        if role != n["role"]:
            for k, table in (("role_label", G.ROLE_LABEL), ("values", G.VALUES), ("knowledge", G.KNOWLEDGE), ("limits", G.LIMITS)):
                n[k] = table[role]
            n["seed_phrases"] = G.SEEDS_BY_ROLE[role][:2]
            n["look"]["equip"] = dict(G.EQUIP.get(role, {}))
            n["role"] = role
            n["id"] = "%s_%s_%04d_%s" % (VID, role, i, n["id"].rsplit("_", 1)[-1])
        # mora na casa mais perto do trabalho que ainda tem vaga
        x, y = onde.get(trabalho, v["center"])
        n["casa"] = min(casas, key=lambda c: (mora[c] >= PER_HOME, (onde[c][0] - x) ** 2 + (onde[c][1] - y) ** 2))
        mora[n["casa"]] += 1
        if trabalho:
            n["trabalho"] = trabalho
        npcs.append(n)
    if len(npcs) > antes:
        json.dump(doc, open(ARQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        acerta()
    print("tharion: %d npcs (%d novos), %d raças" % (len(npcs), len(npcs) - antes, len({n["species"] for n in npcs})))


if __name__ == "__main__":
    main()
