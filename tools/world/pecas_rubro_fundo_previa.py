#!/usr/bin/env python3
"""Prancha do fundo da missão de Forte Rubro: cada peça no chão do lugar dela, ao lado de gente. Uso: ... pecas_rubro_fundo_previa.py <pasta> [pasta com trouxa_antes.png e caderno_antes.png]"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import pack_ruas as R
import pack_vila as V
import objetos_chao_previa as Q

sys.path.insert(0, os.path.join(R.ROOT, "tools/sprites"))
import ossel_sentado as O  # noqa: E402

K, LARG, ALTO = 5, 112, 78
ler = lambda *c: Image.open(os.path.join(R.ROOT, "images", *c)).convert("RGBA")
FOLHAS = {s: (ler("pack", s + ".png"), {v["id"]: v for v in json.load(open(os.path.join(R.PACK, s + ".json")))["variants"]}) for s in ("rubro_fundo", "roda_rubro")}


def troca(q):
    a = np.array(q)
    for de, para in O.TROCA.items():
        a[(a[..., :3] == list(bytes.fromhex(de))).all(-1), :3] = list(bytes.fromhex(para))
    return Image.fromarray(a)


def captura(qual):
    """o chão de verdade, recortado das mesmas capturas do jogo que objetos_chao_previa.py usa"""
    prev = os.path.expanduser("~/.cache/outilandiu-agentes/previas")
    if qual == "mina":
        q = Q.nativo(prev + "/mina_eter/jogo/1_laje_aberta.png", 1.6, 1.5 + 60 % 1.6 - 1.6, 1.5 + 100 % 1.6 - 1.6)[78:78 + ALTO, 78:78 + LARG]
    else:
        q = Q.nativo(prev + "/niveis/niveis.png", 1.645, .2 + 100 % 1.645 - 1.645, 1.3 + 350 % 1.645 - 1.645)[262:262 + ALTO, 95:95 + LARG]
    return Image.fromarray(np.uint8(q)).convert("RGBA")


def sombra(t, x, y, rx=9, ry=3):
    m = Image.new("RGBA", t.size)
    for i in range(-rx, rx + 1):
        for k in range(-ry, ry + 1):
            if (i / rx) ** 2 + (k / ry) ** 2 <= 1:
                m.putpixel((x + i, y + k), V.SOMBRA)
    t.alpha_composite(m)


def poe(t, nome, x, y, quadro=0):
    if ":" in nome:
        s, anim = nome.split(":")
        im, j = ler("sprites", s + ".png"), json.load(open(os.path.join(R.ROOT, "images/sprites", s + ".json")))
        (w, h), a, b = j["cell"], j["anims"][anim], j["anchor"]
        q = im.crop((quadro * w, a["row"] * h, (quadro + 1) * w, (a["row"] + 1) * h))
        sombra(t, x, y, *((11, 4) if "sit" in anim else (9, 3)))
        peca = {"vultari": "crista_vultari_penacho", "dude": "hair_dude"}.get(s)
        if peca:                                                          # como está hoje no jogo: Ossel com a crista penacho e as cores dele
            m, jm = ler("sprites/equip", peca + ".png"), json.load(open(os.path.join(R.ROOT, "images/sprites/equip", peca + ".json")))
            (mw, mh), a, bm = jm["cell"], jm["anims"][anim], jm["anchor"]
            c, l = divmod(a["cells"][0], jm["cols"])[::-1] if "cells" in a else (0, a["row"])
            corpo, crista = Image.new("RGBA", (120, 120)), Image.new("RGBA", (120, 120))
            corpo.paste(q, (60 - b[0], 90 - b[1]))
            crista.paste(m.crop((c * mw, l * mh, (c + 1) * mw, (l + 1) * mh)), (60 - bm[0], 90 - bm[1]))
            corpo.alpha_composite(crista)
            q, b = corpo, (60, 90)
            q = troca(q) if s == "vultari" else q
    elif nome.endswith(".png"):
        q = Image.open(nome if os.path.isabs(nome) else os.path.join(R.ROOT, "images/world/chao", nome)).convert("RGBA")
        b = (q.width // 2, q.height - 2)
    else:
        f, v = next((f, vs[nome]) for f, vs in FOLHAS.values() if nome in vs)
        r, b = v["rect"], v["base"]
        q = f.crop((r[0], r[1], r[0] + r[2], r[1] + r[3]))
    caixa = Image.new("RGBA", t.size)
    caixa.paste(q, (x - b[0], y - b[1]))
    t.alpha_composite(caixa)
    if nome == "roda_fogo":
        a = v["anim"]
        r = a["rect"]
        caixa = Image.new("RGBA", t.size)
        caixa.paste(f.crop((r[0] + quadro * r[2], r[1], r[0] + (quadro + 1) * r[2], r[1] + r[3])), (x + a["at"][0], y + a["at"][1]))
        t.alpha_composite(caixa)


def cena(piso, canto, coisas, quadro=0):
    t = captura(piso) if canto is None else ler("pack", "piso_%s.png" % piso).crop((*canto, canto[0] + LARG, canto[1] + ALTO))
    for nome, x, y in coisas:
        poe(t, nome, x, y, quadro if "sit" in nome or nome == "roda_fogo" else 0)
    return t


RUBRO, FER = ("sangue", (1030, 40)), "ferano:idle_down"


def main(pasta, antes):
    A = lambda n: os.path.join(os.path.abspath(antes), n)
    G = [("Ossel sentado / em pé, hoje", *RUBRO, [("ferano:idle_right", 18, 60), ("ossel_sentado:sit_down", 54, 60), ("vultari:idle_down", 92, 60)]),
         ("Ossel: as outras vistas", *RUBRO, [("ossel_sentado:sit_down_left", 18, 58), ("ossel_sentado:sit_left", 46, 58), ("ossel_sentado:sit_up", 72, 58), ("ossel_sentado:sit_right", 94, 58)]),
         ("Tigela cheia com colher", *RUBRO, [(FER, 34, 58), ("tigela_cheia", 62, 58), ("tigela_virada", 92, 58)]),
         ("Punho com a costura aberta (no suporte)", *RUBRO, [("lanca_hurko", 22, 64), (FER, 56, 64), ("lanca_aberta", 88, 64)]),
         ("Punho aberto (deitada no chão)", *RUBRO, [(FER, 22, 60), ("punho_aberto", 72, 58)]),
         ("Canto do Lobato sozinho", *RUBRO, [("canto_pele", 34, 44), ("canto_toco", 68, 52), ("ferano:idle_left", 96, 62)]),
         ("Trouxa no campo: antes / depois", "campo", None, [(A("trouxa_antes.png"), 22, 58), ("dude:idle_down", 54, 58), ("trouxa.png", 84, 58)]),
         ("Caderno coberto na mina: antes / depois", "mina", None, [(A("caderno_antes.png"), 22, 58), ("dude:idle_down", 54, 58), ("caderno_coberto.png", 84, 58)]),
         ("Trouxa e caderno entre as aprovadas", "campo", None, [("folha.png", 16, 58), ("caderno.png", 38, 58), ("trouxa.png", 62, 58), ("caderno_coberto.png", 84, 58), ("caneca.png", 102, 58)])]
    fonte, rod = ImageFont.truetype("DejaVuSans.ttf", 18), 30
    P = Image.new("RGB", (3 * LARG * K + 20, 3 * (ALTO * K + rod) + 5), (30, 26, 32))
    d = ImageDraw.Draw(P)
    for i, (nome, piso, canto, coisas) in enumerate(G):
        x, y = 5 + i % 3 * (LARG * K + 5), 5 + i // 3 * (ALTO * K + rod)
        P.paste(cena(piso, canto, coisas).convert("RGB").resize((LARG * K, ALTO * K), Image.NEAREST), (x, y))
        d.text((x + 6, y + ALTO * K + 2), nome, (232, 222, 200), fonte)
    P.save(os.path.join(pasta, "prancha.png"))
    qs = [cena(*RUBRO, [("tronco_pele", 84, 34), ("ferano:idle_right", 20, 62), ("ossel_sentado:sit_down", 52, 60), ("tigela_cheia", 76, 64)], i).convert("RGB").resize((LARG * 5, ALTO * 5), Image.NEAREST) for i in range(4)]
    j = json.load(open(os.path.join(R.ROOT, "images/sprites/ossel_sentado.json")))["anims"]["sit_down"]
    qs[0].save(os.path.join(pasta, "ossel.gif"), save_all=True, append_images=qs[1:], duration=[round(1000 * t / j["fps"]) for t in j["times"]], loop=0)


if __name__ == "__main__":
    main(*sys.argv[1:])
