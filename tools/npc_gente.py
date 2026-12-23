#!/usr/bin/env python3
"""Acerta a gente das vilas em data/npcs/*.json, por regra e sem mudar nenhum id:
nome de gente (sem pedaço da espécie colado), único na vila, ofício no gênero da pessoa,
vila com o id do mapa e texto que só interessa a quem escreve com "_" na frente.
Pode rodar quantas vezes quiser; os geradores de NPC chamam no fim."""
import glob
import json
import os
import re
import zlib

from gen_npcs import OUT, SURNAMES

FEMININO = {"lavrador": "lavradora", "mercador": "mercadora", "pescador": "pescadora", "ferreiro": "ferreira",
            "curandeiro": "curandeira", "estalajadeiro": "estalajadeira", "aldeão": "aldeã", "minerador": "mineradora"}

VILA = {"vale": "vale_lua", "porto": "porto_sal"}        # apelido que ficou dos primeiros arquivos -> id em world.json
NOTAS = ("story", "secret")                               # o jogo não lê


def nome_de(n):
    """O nome colado ("LiaHuma", "Eldaorbren") volta a ser o do id (brasa_villager_lia -> Lia)."""
    nome = re.sub(r" \d+$", "", n["display_name"])
    if nome.lower().endswith(n["species"][:4]) and nome.lower() != n["species"][:4]:
        nome = n["id"].rsplit("_", 1)[-1].capitalize()
    return nome


def arquivos():
    return {f: json.load(open(f, encoding="utf-8")) for f in sorted(glob.glob(os.path.join(OUT, "*.json")))}


def grava(docs):
    """cada arquivo mantém o recuo e o fim que tinha; o que não mudou não é tocado"""
    for f, d in docs.items():
        antes = open(f, encoding="utf-8").read()
        recuo = len(re.match(r"\{\n( *)", antes)[1])
        agora = json.dumps(d, ensure_ascii=False, indent=recuo) + ("\n" if antes.endswith("\n") else "")
        if agora != antes:
            open(f, "w", encoding="utf-8").write(agora)


def acerta():
    docs = arquivos()
    gente = [n for d in docs.values() for n in d.get("npcs", [])]
    for n in gente:
        n["village"] = VILA.get(n["village"], n["village"])
        for k in NOTAS:
            if k in n:
                n["_" + k] = n.pop(k)
    usados = set()
    # quem já tem nome bom fica com ele; só o repetido, o consertado ou o que chegou depois ganha sobrenome
    for n in sorted(gente, key=lambda n: ("mora_com" in n, nome_de(n) != n["display_name"], n["id"])):
        base = nome = nome_de(n)
        k = zlib.crc32(n["id"].encode())
        while (n["village"], nome) in usados:
            nome = base.split(" ")[0] + " " + SURNAMES[k % len(SURNAMES)]
            k += 1
        usados.add((n["village"], nome))
        n["display_name"] = nome
        if n["sex"] == "f":
            n["role_label"] = FEMININO.get(n["role_label"], n["role_label"])
    grava(docs)
    return gente


if __name__ == "__main__":
    print(len(acerta()), "NPCs")
