#!/usr/bin/env python3
"""Moradores escritos à mão, num formato curto, viram os JSON do jogo.

    python3 tools/gen_moradores.py            # só acrescenta quem ainda não existe
    python3 tools/gen_moradores.py --refaz    # reescreve os que vieram de tools/moradores/

tools/moradores/<cidade>.txt:
  @casa;nome;sexo;idade;espécie;papel;ofício;jeito;tipo da fala     casa = 1..16 ou F (roça)
  >o que o preocupa hoje        1 pergunta = o que ele sabe        2 pergunta = por onde ele desvia
  !o que ele não conta (nota: o jogo não lê)
  casal|filho|irmao|amigo|ex|rival A+B anos        viuvo A
  %id;título;temas;tipo   f fato   >o que se comenta   1 2 reações   ? pergunta   papel: resposta   *: resposta   + fala = resposta
Sai em data/npcs/<cidade>.json, data/world/lacos.json e data/dialogue (historias, assuntos, facts).
Cada um conta só a história dele: as de ofício, iguais em todo lugar, não valem nestas cidades."""
import json
import os
import random
import re
import sys

import gen_npcs as G
from npc_gente import FEMININO

ROOT = os.path.realpath(G.ROOT)
FONTE = os.path.join(ROOT, "tools", "moradores")
DLG = os.path.join(ROOT, "data", "dialogue")
LACOS = os.path.join(ROOT, "data", "world", "lacos.json")
REFAZ = "--refaz" in sys.argv
CIDADES = {"nerath": "terra", "velmora": "ar", "ravendell": "agua", "sangue": "terra", "kragdor": "terra", "boreal": "ar",
           "drakthar": "fogo", "azhara": "agua", "cinzas": "fogo", "eterna": "terra"}
JEITO = {"f": ("sociability", .82), "c": ("sociability", .27), "b": ("temper", .75), "h": ("humor", .82), "m": ("courage", .24),
         "k": ("courage", .84), "g": ("generosity", .84), "s": ("generosity", .24), "e": ("honesty", .3)}
SOBRE = {"farmer": "roca", "guard": "guarda", "merchant": "comercio", "innkeeper": "estalagem", "blacksmith": "forja", "healer": "doenca",
         "leader": "vila"}
# Morador sem ofício fala de alguma coisa: a palavra mais repetida na história dele diz do quê
PALAVRAS = {"agua": r"água|rio|lago|fonte|poço|barco|canal|chuva|nascente|maré|molha", "bicho": r"cachorr|cobra|corvo|coelho|abelha|gat[oa]|caval|pássaro|lob[oa]|bicho|galinha|cabra|águia|lagart",
            "pedra": r"pedra|rocha|vulcão|cristal|estátua|coluna|mármore", "comida": r"pão|sopa|cozinh|comida|queijo|jant|panela|doce|assad|sal\b",
            "estrada": r"estrada|caminho|viaj|carroça|mapa", "noite": r"noite|escuro|madrugada|estrela|lua\b", "familia": r"filh[oa]|avô|avó|\bmãe|\bpai\b|marido|mulher|irmã", "passado": r"livro|antig|morto|morr|cemitério|túmulo|memória",
            "casa": r"casa|telhado|parede|porta\b|tijolo", "trabalho": r"trabalh|ofício|costur|tec[eo]|tinta|martelo|couro|conserto|lenha|carvão|vend", "musica": r"cant(?:a|ar|o|ou|am|ava|oria|iga)\b|canção|música|tambor|flauta|sino|toca\b"}


def assunto_de(h):
    t = json.dumps(h["capitulos"], ensure_ascii=False).lower()
    vezes = {k: len(re.findall(r"\b(?:%s)" % p, t)) for k, p in PALAVRAS.items()}
    return max(vezes, key=vezes.get) if any(vezes.values()) else "trabalho"


SERVE = {"merchant": "shop", "innkeeper": "inn", "healer": "clinic", "blacksmith": "forge"}
KIND = {"irmao": "irmão"}
N_MEM = {"casal": 3}
BRANCO = [0.82, 0.82, 0.84]


def le(p):
    return json.load(open(p, encoding="utf-8"))


def par(l):
    a, b = l[2:].split(" = ", 1)
    return a.strip(), b.strip()


def leitura(v):
    gente, lacos, assuntos, alvo = [], [], [], None
    for l in open(os.path.join(FONTE, v + ".txt"), encoding="utf-8").read().splitlines():
        c = l[:1]
        if c == "@":
            casa, nome, sexo, idade, esp, papel, rotulo, jeito, tipo = l[1:].split(";")
            alvo = {"casa": casa, "nome": nome, "sexo": sexo, "idade": int(idade), "especie": esp, "papel": papel, "rotulo": rotulo, "jeito": jeito, "tipo": tipo, "ops": []}
            gente.append(alvo)
        elif c == "%":
            i, titulo, temas, tipo = l[1:].split(";")
            alvo = {"id": "%s_%s" % (v, i), "titulo": titulo, "sobre": temas.split(), "tipo": tipo, "ops": [], "r": [], "mais": []}
            assuntos.append(alvo)
        elif c == ">":
            alvo["abre"] = l[1:].strip()
        elif c == "!":
            alvo["segredo"] = l[1:].strip()
        elif c in "12" and l[1:2] == " ":
            alvo["ops"].append(par(l))
        elif c == "?":
            alvo["pergunta"] = l[2:].strip()
        elif c == "+":
            alvo["mais"].append(par(l))
        elif l.startswith("f "):
            alvo["fato"] = l[2:]
        elif re.match(r"(\w+|\*): ", l):
            alvo["r"].append(l.split(": ", 1))
        elif l.strip():
            kind, resto = l.split(" ", 1)
            m = re.match(r"(.+?)(?:\+(.+?))?(?: (\d+))?$", resto)
            lacos.append((KIND.get(kind, kind), m[1], m[2], int(m[3] or 0)))
    return gente, lacos, assuntos


def aparencia(g, moldes, r):
    """Corpo, cabelo e roupa de alguém do mesmo povo; o equipamento é o do ofício"""
    m = r.choice([n for n in moldes if n["species"] == g["especie"] and n["sex"] == g["sexo"]] or [n for n in moldes if n["species"] == g["especie"]])
    cabelo = m["look"]["hair"]
    return dict(m["look"], equip=dict(G.EQUIP.get(g["papel"], {"armor": 115})), hair=BRANCO if g["idade"] >= 60 and g["especie"] in ("human", "mage", "dwarf", "marechal") else cabelo)


def pessoa(v, i, g, predios, moldes):
    r = random.Random("%s-%s" % (v, g["nome"]))
    p = {k: round(.5 + r.uniform(-.07, .07), 2) for k in ("courage", "humor", "sociability", "honesty", "temper", "generosity")}
    p.update(JEITO[j] for j in g["jeito"])
    papel = g["papel"]
    n = {"id": v + "_lider" if papel == "leader" else "%s_%s_%02d_%s" % (v, papel, i, G.slug(g["nome"])),
         "display_name": g["nome"], "role": papel, "role_label": FEMININO.get(g["rotulo"], g["rotulo"]) if g["sexo"] == "f" else g["rotulo"],
         "species": g["especie"], "sex": g["sexo"], "age": g["idade"], "personality": p,
         "values": G.VALUES.get(papel, ["cidade", "palavra", "paz"])[:], "knowledge": G.KNOWLEDGE.get(papel, ["village_affairs", "vizinhos", "rotas"])[:],
         "limits": G.LIMITS.get(papel, ["não abandona a cidade"])[:], "seed_phrases": [g["abre"]],
         "look": aparencia(g, moldes, r), "village": v, "_secret": g["segredo"],
         "casa": predios["farmhouse"][0] if g["casa"] == "F" else predios["house"][int(g["casa"]) - 1]}
    if papel in SERVE:
        n["trabalho"] = predios[SERVE[papel]][0]
    return n


def historia(n, g):
    h = {"id": "m_" + n["id"], "grupo": "oficio", "quem": {"npc_id": [n["id"]]},
            "capitulos": [{"abre": [g["abre"]], "tipo": g["tipo"], "next": [
                {"id": i, "fala": f, "r": [{"text": t, "tipo": tipo}]} for (f, t), i, tipo in zip(g["ops"], ("sabe", "cala"), ("conta", "fecha"))]}],
            "sobre": [SOBRE.get(n["role"])], "tipo_depois": "conta"}
    return h if n["role"] in SOBRE else dict(h, sobre=[assunto_de(h)])


def assunto(v, a):
    r = [{"text": t, "tipo": "conta"} if quem == "*" else {"when": {"role": [quem]}, "text": t, "tipo": "conta"} for quem, t in a["r"]]
    op = lambda l, tipo: [{"fala": f, "r": [{"text": t, "tipo": tipo}]} for f, t in l]
    return {"id": a["id"], "vila": v, "boato": {}, "puxa": [a["abre"]], "reage": op(a["ops"], "conta"),
            "camadas": [{"pergunta": a["pergunta"], "r": r, "next": op(a["mais"], "fecha")}], "sobre": a["sobre"], "tipo": a["tipo"]}


def junta(velhos, novos):
    """Quem já existe fica como está (--refaz: vale o da fonte)"""
    por_id = {x["id"]: x for x in novos}
    tem = {x["id"] for x in velhos}
    return [por_id.get(x["id"], x) if REFAZ else x for x in velhos] + [x for x in novos if x["id"] not in tem]


def grava(p, d, lista, recuo, meus):
    """O que este script escreve vai um por linha, no fim da lista; o resto do arquivo fica como estava"""
    outros = [x for x in d[lista] if x["id"] not in meus]
    linhas = [" " * recuo * 2 + json.dumps(x, ensure_ascii=False) for x in d[lista] if x["id"] in meus]
    txt = json.dumps(dict(d, **{lista: outros}), ensure_ascii=False, indent=recuo)
    fim = "\n%s]\n}" % (" " * recuo)
    assert txt.endswith(fim), p
    open(p, "w", encoding="utf-8").write(txt[:-len(fim)] + ",\n" + ",\n".join(linhas) + fim + "\n")


def main():
    mundo = le(os.path.join(ROOT, "world_data", "continent", "world.json"))["villages"]
    moldes = [n for f in sorted(os.listdir(G.OUT)) if f[:-5] not in CIDADES for n in le(os.path.join(G.OUT, f)).get("npcs", [])]
    mem = le(os.path.join(DLG, "lacos.json"))["lembrancas"]
    doc = le(LACOS)
    pares = {frozenset((l["a"], l["b"])) for l in doc["lacos"]}
    hist, ass, fatos = [], [], []
    for v, elemento in CIDADES.items():
        gente, lacos, assuntos = leitura(v)
        predios = {}
        for b in sorted(mundo[v]["buildings"], key=lambda b: (-b.get("cap", 0) if b["use"] == "house" else 0, b["id"])):
            predios.setdefault(b["use"], []).append(b["id"])
        novos = [pessoa(v, i + 1, g, predios, moldes) for i, g in enumerate(gente)]
        por_nome = {n["display_name"]: n for n in novos}
        hist += [historia(n, g) for n, g in zip(novos, gente)]
        ass += [assunto(v, a) for a in assuntos]
        fatos += [{"id": a["id"], "title": a["titulo"], "text": a["fato"], "village": v} for a in assuntos]
        p = os.path.join(G.OUT, v + ".json")
        d = le(p) if os.path.exists(p) else {"version": 1, "village_id": v, "element": elemento, "npcs": []}
        d["npcs"] = junta(d["npcs"], novos)
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        usadas = {}
        for kind, a, b, anos in lacos:
            a, b = por_nome[a], por_nome.get(b)
            if kind == "viuvo":
                doc["viuvos"] += [a["id"]] if a["id"] not in doc["viuvos"] else []
                continue
            if frozenset((a["id"], b["id"])) in pares:
                continue
            r = random.Random("%s-%s" % (a["id"], b["id"]))
            op = sorted(mem[kind], key=lambda m: (usadas.get((kind, m["id"]), 0), r.random()))[:N_MEM.get(kind, 2)]
            for m in op:
                usadas[kind, m["id"]] = usadas.get((kind, m["id"]), 0) + 1
            l = {"a": a["id"], "b": b["id"], "kind": kind, "desde": anos or min(a["age"], b["age"]), "mem": [m["id"] for m in op]}
            doc["lacos"].append(dict(l, mora=True) if a["casa"] == b["casa"] else l)
        doc["vistos"] = sorted(set(doc["vistos"]) | {n["id"] for n in novos})
    from gen_familias import salva
    salva(LACOS, doc)
    for arq, lista, recuo, novos in (("historias", "historias", 1, hist), ("assuntos", "assuntos", 1, ass), ("facts", "facts", 2, fatos)):
        p = os.path.join(DLG, arq + ".json")
        d = le(p)
        d[lista] = junta(d[lista], novos)
        if arq == "historias":
            for h in d[lista]:
                if h["grupo"] == "oficio" and "npc_id" not in h["quem"]:
                    h["quem"]["not_village"] = list(CIDADES)
        grava(p, d, lista, recuo, {x["id"] for x in novos})
    print(len(hist), "moradores,", len(ass), "assuntos")


if __name__ == "__main__":
    main()
