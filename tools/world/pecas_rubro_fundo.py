#!/usr/bin/env python3
"""Peças do fundo da missão de Forte Rubro, com as funções e os tons da roda aprovada (pecas_forte_rubro.py):
  tigela_cheia     a tigela de barro virada para cima, com o caldo e os pedaços da panela e uma colher de pau
  lanca_aberta     a lança do Hurko no suporte, com o couro do punho descosturado e a tira à mostra
  punho_aberto     a mesma lança deitada no chão, para quem a tirou do suporte
  canto_pele       pele gasta, menor que a da roda (chão); canto_toco: toco com a tigela raspada e um osso roído ao pé
Uso: cd tools/world && ../../.venv/bin/python pecas_rubro_fundo.py   -> images/pack/rubro_fundo.png/_night.png/.json
"""
import json
import os

import numpy as np
from PIL import Image

import pack_modelos as M
import pack_ruas as R
import pack_vila as V
import pecas_forte_rubro as F
from pecas_forte_rubro import p

TOM = {**{str(n): M.RAMPAS["gravetos"][n] for n in range(6)}, **{k: M.RAMPAS["couro"][n] for n, k in enumerate("abcde")}, "v": M.RAMPAS["talo"][3], "w": M.RAMPAS["talo"][5], "u": M.RAMPAS["talo"][1],
       "o": M.RAMPAS["osso"][5], "s": M.RAMPAS["osso"][3], "q": M.RAMPAS["osso"][2], "#": V.VAO[0], "h": M.RAMPAS["chapa"][4], "i": M.RAMPAS["chapa"][3], "j": M.RAMPAS["chapa"][2], "k": M.RAMPAS["cal"][3], "l": M.RAMPAS["cal"][1]}


def mapa(T, em, linhas):
    """pixels à mão, só com tons das rampas; "." não pinta"""
    for y, l in enumerate(linhas):
        for x, c in enumerate(l):
            if c != ".":
                T[M.OY + em[1] + y, M.OX + em[0] + x] = (*[int(v) for v in TOM[c][:3]], 255)


def tigela(T, em, r=8.4, cheia=True, colher=1):
    """a emborcada() ao contrário: pé, bojo que abre, beiço, e dentro o caldo da panela"""
    c, caldo = np.array(M.RAMPAS["barro_cru"], np.uint8), np.array(M.RAMPAS["oxido"], np.uint8)
    k = r / 8.4
    rodelas = [[4.2, 0, 0, 1], [4.6, 1, 1, 1], [6.2, 2, 2, 1], [7.3, 3, 2, 1], [8.0, 4, 2, 1], [8.4, 5, 3, 1], [8.4, 6, 4, 0], [7.2, 6, 0, 0]]
    for raio, h, n, vira in rodelas:
        raio, h = raio * k, round(h * k)
        for y in range(-5, 6):
            for x in range(-9, 10):
                if (x / raio) ** 2 + (y / (raio * .4 + .2)) ** 2 <= 1:
                    t = n + vira * ((x < -raio * .35) * 1 - (x > raio * .45) * 1)
                    T[M.OY + em[1] + y - h, M.OX + em[0] + x] = (*c[np.clip(t, 0, 4)], 255)
    if not cheia:
        return
    topo, rc = em[1] - round(6 * k), 6.8 * k
    for y in range(-3, 4):                                                # o caldo, um pouco abaixo do beiço: a parede de trás faz sombra nele
        for x in range(-8, 9):
            if (x / rc) ** 2 + ((y - .4) / (rc * .38)) ** 2 <= 1:
                T[M.OY + topo + y, M.OX + em[0] + x] = (*caldo[2 if y < -1 else 3 if (x + 2 * y) % 5 else 4], 255)
    mapa(T, (em[0] - 5, topo - 1), ["..dd.", ".dedc", ".ccb."])             # carne
    mapa(T, (em[0] - 1, topo + 1), ["os", "sq"])                            # raiz clara
    if colher:                                                            # cabo para fora, apoiado no beiço
        mapa(T, (em[0] + 1, topo - 6), [".........55", "........544", ".......543.", "......543..", ".....543...", "...4543....", "..4332.....", "..332......"])


PUNHO = ["..eddcb..",      # o couro ainda costurado em cima: ponto claro nas beiradas
         "..seddsb.",
         "..eddccb.",
         "..seddsb.",
         ".eed##cb.",      # daqui para baixo a costura abriu: aba dobrada para cada lado, o oco e, dentro, a tira
         "eec#wv#cb",
         "sdc#wv#cs",
         "dcb##wv#c",
         ".cb##uwv.",
         "..c#4.uwv",
         "..seddsuv",
         "..edccba."]


def punho(T, em):
    mapa(T, em, PUNHO)


# deitada: ponta à esquerda; o couro no meio, as abas caídas para fora e a tira clara de couro cru saindo do oco
DEITADA = [".......................edededed......eee.edededed.............",
           "..jii..................dsdsdsde...eedd..dsdsdsds.............",
           "jihhhhi555555555555555edddddddde.eddc##.edddddddd555555555554",
           "ihhhiij444444444444444dccccccc####wwv##uwcccccccc444444444443",
           "..jjj..323232233232332cccccccc##wwvu##wwvcccccccc323323323232",
           ".......................bsbsbsbc##uu##.wv.bsbsbsbs............",
           ".......................abababab.eccb..wvu.abababa............",
           "................................eddccb.wwv...................",
           ".................................bbb.....vv.................."]


def pena_solta(T, em):
    """a pena do clã, presa no mesmo anel da lança em pé"""
    mapa(T, em, ["kk....", ".kkkl.", "..lkkl", "....ll"])


M.PECAS.update(mapa=mapa, tigela=tigela, punho=punho, pena_solta=pena_solta)

CHEIA = {"id": "tigela_cheia", "foot": [0, 0], "assenta": False, "pecas": [p("tigela", em=[0, -2]), p("sombra_pe", alto=3, comp=3)]}
ABERTA = dict(F.LANCA, id="lanca_aberta", pecas=F.LANCA["pecas"] + [p("punho", em=[-4, -17])])
PUNHO_CHAO = {"id": "punho_aberto", "foot": [0, 0], "assenta": False, "pecas": [p("mapa", em=[-30, -8], linhas=DEITADA), p("pena_solta", em=[-16, -3]), p("sombra_pe", alto=8, comp=2)]}
CANTO_PELE = {"id": "canto_pele", "foot": [0, 0], "assenta": False, "pecas": [p("pele", em=[0, 5], larg=28, alto=17, cor="couro_escuro", inteira=True)]}
CANTO_TOCO = {"id": "canto_toco", "foot": [18, 12], "assenta": False,
              "pecas": F.TOCO["pecas"][:-1] + [p("tigela", em=[-15, 2], r=6, cheia=False), p("sombra_pe"), p("mapa", em=[-26, 3], linhas=["o.....o", "sosssos", "q....qs"])]}


def main():
    feitas = [R.objeto(o, chao) for o, chao in ((CHEIA, F.LISO), (ABERTA, F.CHAO), (PUNHO_CHAO, F.LISO), (CANTO_PELE, F.LISO), (CANTO_TOCO, F.CHAO))]
    f = V.novo(sum(im.shape[1] + 2 for im, *_ in feitas), max(im.shape[0] for im, *_ in feitas))
    brilho, x, vs = f.copy(), 0, []
    for im, noite, v in feitas:
        h, w = im.shape[:2]
        f[:h, x:x + w], brilho[:h, x:x + w] = im, noite
        vs.append({"id": v.pop("id"), "width": w, "rect": [x, 0, w, h], **v})
        x += w + 2
    img = Image.fromarray(f)
    img.save(os.path.join(R.PACK, "rubro_fundo.png"))
    escuro = R.night_overlay(img)
    escuro.alpha_composite(Image.fromarray(brilho))
    escuro.save(os.path.join(R.PACK, "rubro_fundo_night.png"))
    json.dump({"res": 1, "sheet": "rubro_fundo.png", "night": "rubro_fundo_night.png", "variants": vs}, open(os.path.join(R.PACK, "rubro_fundo.json"), "w"), ensure_ascii=False, indent=1)
    for v in vs:
        print(v["id"], v["rect"][2:], "base", v["base"], "foot", v["foot"])


if __name__ == "__main__":
    main()
