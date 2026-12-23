#!/usr/bin/env python3
"""Liga a gente das vilas: casais, famílias, amigos, sócios, rivais e viúvos.

    ARQ=gente.json <godot> res://tests/Gente.tscn    # quem existe e onde mora, visto pelo jogo
    python3 tools/gen_familias.py gente.json

Escreve data/world/lacos.json (um registro por laço, vale nos dois sentidos) e
data/npcs/familias.json (quem veio morar com alguém). O que já está escrito fica:
rodar de novo só completa quem é novo. Nenhum id de NPC muda.
"""
import collections
import json
import os
import random
import sys

import gen_npcs as G
from npc_gente import FEMININO, acerta

ROOT = G.ROOT
LACOS = os.path.join(ROOT, "data", "world", "lacos.json")
GENTE = os.path.join(G.OUT, "familias.json")
MEM = json.load(open(os.path.join(ROOT, "data", "dialogue", "lacos.json"), encoding="utf-8"))["lembrancas"]

ADULTO = 20
CASAR = 18             # ninguém namorou nem casou antes disto
CASAL = 0.5            # quantos dos adultos vivem com alguém
VAGAS = 0.5            # quanto das vagas livres das casas os recém-chegados podem usar
VIUVO, IRMAO, FILHO, AMIGO = 0.08, 0.16, 0.12, 0.7
LONGE = 0.4            # irmãos e filhos: chance de morar em outra vila
N_MEM = {"casal": 3, "ex": 2, "rival": 2, "sócio": 2}
COMERCIO = ("merchant", "innkeeper", "blacksmith")


def le(p, vazio):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else vazio


def dados():
    """id -> registro do arquivo, com a vila como está escrita nele"""
    out = {}
    for f in sorted(os.listdir(G.OUT)):
        if f.endswith(".json") and f not in ("index.json", "familias.json"):
            d = le(os.path.join(G.OUT, f), {})
            for n in d.get("npcs", []):
                out[n["id"]] = dict(n, village=n.get("village", d.get("village_id", "")), a_mao=f == "brasa.json")
    return out


def main(arq):
    gente = {g["id"]: g for g in le(arq, [])}
    npcs = dados()
    doc = le(LACOS, {"simples": {}, "lacos": [], "viuvos": [], "vistos": []})
    novos = le(GENTE, {"version": 1, "description": "Quem mora com alguém que já existia (tools/gen_familias.py).", "npcs": []})
    lacos, viuvos, vistos = doc["lacos"], doc["viuvos"], set(doc["vistos"])      # visto = a vida dele já foi decidida
    # um laço que ficou sem uma das pontas não serve mais
    vivos = set(gente) | {n["id"] for n in novos["npcs"]}
    lacos[:] = [l for l in lacos if l["a"] in vivos and l["b"] in vivos]
    # personagem de missão: a família dele é assunto de quem escreve a missão
    fixos = {i for i, n in npcs.items() if n["a_mao"]}
    fixos |= {i for i in gente if i not in npcs}
    ja = collections.defaultdict(set)                       # id -> tipos de laço que já tem
    pares = set()
    usadas = collections.Counter()                         # (vila, tipo, lembrança)

    def rng(*k):
        return random.Random("lacos-" + "-".join(k))

    def liga(a, b, kind, desde, mora=False):
        if frozenset((a, b)) in pares:
            return False
        r = rng(a, b)
        v = gente[a]["vila"]
        op = sorted(MEM[kind], key=lambda m: (usadas[v, kind, m["id"]], r.random()))
        mem = [m["id"] for m in op[:N_MEM.get(kind, 2)]]
        lacos.append(dict({"a": a, "b": b, "kind": kind, "desde": desde, "mem": mem}, **({"mora": True} if mora else {})))
        conta(lacos[-1])
        return True

    def conta(l):
        pares.add(frozenset((l["a"], l["b"])))
        ja[l["a"]].add(l["kind"])
        ja[l["b"]].add("pai" if l["kind"] == "filho" else l["kind"])
        for i in l.get("mem", []):
            usadas[gente.get(l["a"], {}).get("vila", ""), l["kind"], i] += 1

    for n in novos["npcs"]:                                # quem já veio antes também é gente
        v = next((g["vila"] for g in gente.values() if g["id"] == n["mora_com"]), n["village"])
        gente.setdefault(n["id"], {"id": n["id"], "vila": v, "especie": n["species"], "sexo": n["sex"], "idade": n["age"], "oficio": n["role"], "vagas": 0, "casa": ""})
    for l in lacos:
        conta(l)

    livres = {}                                             # vila -> gente que ainda pode chegar
    for v in {g["vila"] for g in gente.values()}:
        casas = {b["id"]: b.get("cap", 4) for b in mundo(v) if b.get("use", "house") in ("house", "farmhouse")}
        livres[v] = int((sum(casas.values()) - sum(g["vila"] == v for g in gente.values())) * VAGAS)

    def adulto(g):
        return g["idade"] >= ADULTO and g["id"] not in fixos and g["oficio"] != "seer"

    def idades(a, b, folga):
        return abs(a["idade"] - b["idade"]) <= max(folga, 0.2 * min(a["idade"], b["idade"]))

    vilas = sorted({g["vila"] for g in gente.values()})
    for v in vilas:
        r = rng("vila", v)
        povo = sorted((g for g in gente.values() if g["vila"] == v and adulto(g)), key=lambda g: g["id"])
        # sem família ainda: é destes que saem os casais
        sos = [g for g in povo if not ja[g["id"]] & {"casal", "ex"} and g["id"] not in viuvos and g["id"] not in vistos]
        casados = sum("casal" in ja[g["id"]] for g in povo)
        falta = max(0, int(len(povo) * CASAL) - casados) // 2
        r.shuffle(sos)
        for g in list(sos):
            if falta <= 0:
                break
            if g not in sos:
                continue
            mesmo = r.random() < 0.08
            par = [h for h in sos if h is not g and g["sexo"] in "mf" and h["sexo"] in "mf" and (h["sexo"] == g["sexo"]) == mesmo and idades(g, h, 12)
                   and frozenset((g["id"], h["id"])) not in pares]
            par.sort(key=lambda h: (h["especie"] != g["especie"], abs(h["idade"] - g["idade"])))
            iguais = par and par[0]["especie"] == g["especie"]
            if g["sexo"] not in ("m", "f"):
                continue
            if livres[v] > 0 and not iguais:
                h = chega(g, npcs, novos, gente, mesmo, r)
                livres[v] -= 1
            elif par:
                h = par[0]
                sos.remove(h)
            else:
                continue
            sos.remove(g)
            falta -= 1
            liga(g["id"], h["id"], "casal", r.randint(2, min(min(g["idade"], h["idade"]) - CASAR, 45)), mora=True)
        r.shuffle(sos)
        for g in sos[:]:
            if g["idade"] >= 45 and r.random() < VIUVO * 3 and g["sexo"] in ("m", "f"):
                viuvos.append(g["id"])
                sos.remove(g)
        ex = [g for g in sos if g["sexo"] in ("m", "f") and g["idade"] >= 28]
        for g in ex:
            h = next((h for h in ex if h["sexo"] != g["sexo"] and idades(g, h, 10) and not (ja[g["id"]] | ja[h["id"]]) & {"ex"}), None)
            if h and r.random() < 0.25 and not any("ex" in ja[x["id"]] for x in povo):
                liga(g["id"], h["id"], "ex", r.randint(2, min(min(g["idade"], h["idade"]) - CASAR, 8)))
        # concorrência e sociedade são de quem vende
        loja = [g for g in povo if g["oficio"] in COMERCIO]
        for kind, cabe in (("rival", lambda a, b: a["oficio"] == b["oficio"]), ("sócio", lambda a, b: a["oficio"] != b["oficio"])):
            if any(kind in ja[g["id"]] for g in loja) or all(g["id"] in vistos for g in loja):
                continue
            op = [(a, b) for i, a in enumerate(loja) for b in loja[i + 1:] if cabe(a, b) and frozenset((a["id"], b["id"])) not in pares]
            if op:
                a, b = r.choice(op)
                liga(a["id"], b["id"], kind, r.randint(2, 15))

    # família de sangue: a mesma espécie, às vezes em outra vila
    todos = sorted((g for g in gente.values() if adulto(g)), key=lambda g: g["id"])
    r = rng("sangue")
    r.shuffle(todos)
    alvo = {"irmão": int(len(todos) * IRMAO / 2), "filho": int(len(todos) * FILHO / 2)}
    for kind in alvo:
        falta = alvo[kind] - sum(l["kind"] == kind for l in lacos)
        for a in todos:
            if falta <= 0:
                break
            if a["id"] in vistos or ja[a["id"]] & {"irmão", "filho", "pai"}:
                continue
            longe = r.random() < LONGE
            op = [b for b in todos if b is not a and b["especie"] == a["especie"] and (b["vila"] != a["vila"]) == longe
                  and not ja[b["id"]] & {"irmão", "filho", "pai"} and frozenset((a["id"], b["id"])) not in pares
                  and (abs(a["idade"] - b["idade"]) <= 14 if kind == "irmão" else 20 <= a["idade"] - b["idade"] <= 42)]
            if not op:
                continue
            b = min(op, key=lambda b: (longe and b["vila"] != "tharion" and r.random() < 0.6, r.random()))
            so = a["vila"] == b["vila"] and not (ja[a["id"]] | ja[b["id"]]) & {"casal"} and r.random() < 0.6
            liga(a["id"], b["id"], kind, min(a["idade"], b["idade"]), mora=so)
            falta -= 1

    # amizade: quem ainda não tem amigo
    for v in vilas:
        r = rng("amigos", v)
        povo = sorted((g for g in gente.values() if g["vila"] == v and adulto(g)), key=lambda g: g["id"])
        r.shuffle(povo)
        sem = [g for g in povo if "amigo" not in ja[g["id"]] and g["id"] not in vistos][: max(0, int(len(povo) * AMIGO) - sum("amigo" in ja[g["id"]] for g in povo))]
        for g in sem:
            if "amigo" in ja[g["id"]]:
                continue
            op = [h for h in povo if h is not g and frozenset((g["id"], h["id"])) not in pares and not ja[g["id"]] & ja[h["id"]] & {"rival"}]
            h = min(op, key=lambda h: ("amigo" in ja[h["id"]], abs(h["idade"] - g["idade"]) > 25, r.random()))
            liga(g["id"], h["id"], "amigo", r.randint(2, max(3, min(g["idade"], h["idade"], 60) - 12)))

    salva(LACOS, dict(doc, vistos=sorted(gente)))
    json.dump(novos, open(GENTE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    acerta()
    print(len(lacos), "laços", dict(collections.Counter(l["kind"] for l in lacos)), len(viuvos), "viúvos,", len(novos["npcs"]), "chegaram")


NOTA = ("Quem é ligado a quem (tools/gen_familias.py; pode completar à mão). Um registro por par. kind = o que b é de a ('filho': a criou b). "
        "Tipos com texto e lembranças: data/dialogue/lacos.json (desde = anos, mem = lembranças, mora = dividem a casa). "
        "simples = tipos só de nome: o que a acha de b -> o que b acha de a (\"\" = de um lado só).")


def salva(p, d):
    """um laço por linha: dá para ler e completar à mão"""
    linha = lambda l: ",\n".join("  " + json.dumps(x, ensure_ascii=False) for x in l)
    open(p, "w", encoding="utf-8").write('{\n "_nota": %s,\n "simples": %s,\n "lacos": [\n%s\n ],\n "viuvos": %s,\n "vistos": %s\n}\n' % (json.dumps(NOTA, ensure_ascii=False), json.dumps(d["simples"], ensure_ascii=False), linha(d["lacos"]), json.dumps(d["viuvos"], ensure_ascii=False), json.dumps(d["vistos"], ensure_ascii=False)))


def mundo(v, _w=[]):
    if not _w:
        _w.append(json.load(open(os.path.join(ROOT, "world_data", "continent", "world.json")))["villages"])
    return _w[0].get(v, {}).get("buildings", [])


def chega(g, npcs, novos, gente, mesmo, r):
    """Alguém para morar com g: corpo e roupa de um NPC parecido, o resto pelas tabelas de sempre"""
    base = npcs[g["id"]]
    sexo = g["sexo"] if mesmo else ("m" if g["sexo"] == "f" else "f")
    esp = g["especie"]
    oficios = [n["role"] for i, n in npcs.items() if i in gente and gente[i]["vila"] == g["vila"] and n["role"] in ("villager", "farmer", "fisher", "healer")]
    molde = [n for n in npcs.values() if n["species"] == esp and n["sex"] == sexo and n["age"] >= ADULTO] or [n for n in npcs.values() if n["sex"] == sexo and n["look"].get("body") == base["look"].get("body")]
    role = r.choice(oficios or ["villager"])
    m = r.choice([n for n in molde if n["role"] == role] or molde)
    usados = {n["display_name"].split(" ")[0] for i, n in npcs.items() if gente.get(i, {}).get("vila") == g["vila"]}
    nomes = [n for n in G.NAMES[esp][sexo] if n != base["display_name"].split(" ")[0]]
    nome = r.choice([n for n in nomes if n not in usados] or nomes)
    idade = max(ADULTO, g["idade"] + r.randint(-7, 7))
    rot = G.ROLE_LABEL[role]
    n = {"id": "%s_casa_%04d_%s" % (g["vila"], len(novos["npcs"]) + 1, G.slug(nome)), "display_name": nome, "role": role,
         "role_label": FEMININO.get(rot, rot) if sexo == "f" else rot, "species": esp, "sex": sexo, "age": idade,
         "personality": G.personality_for(role, esp, r), "values": G.VALUES[role][:], "knowledge": G.KNOWLEDGE[role][:],
         "limits": G.LIMITS[role][:], "seed_phrases": G.SEEDS_BY_ROLE[role][:2],
         "look": dict(m["look"], equip=dict(G.EQUIP.get(role, {}))),
         "village": base["village"], "casa": g["casa"], "mora_com": g["id"]}
    novos["npcs"].append(n)
    gente[n["id"]] = {"id": n["id"], "vila": g["vila"], "especie": esp, "sexo": sexo, "idade": idade, "oficio": role, "vagas": 0, "casa": g["casa"]}
    return gente[n["id"]]


if __name__ == "__main__":
    main(sys.argv[1])
