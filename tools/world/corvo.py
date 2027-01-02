#!/usr/bin/env python3
"""Corvo de Ravendell, animado. Parte do corvo parado de `poste_corvo` (images/pack/rua_ravendell.png): postura, cinzas e bico claro.
A batida de asa segue a conta da asa do projeto (raiz no ombro, punho e ponta, a ponta atrasa). Olha para a direita; a esquerda é espelho.
Uso: cd tools/world && ../../.venv/bin/python -B corvo.py   (prévia: corvo_previa.py)"""
import json
import os
from math import cos, pi, radians, sin

from PIL import Image, ImageDraw

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAIDA = os.path.join(RAIZ, "images", "world", "comecos")
CEL, PE = (40, 40), (19, 27)        # PE = ponto do chão (linha logo abaixo dos dedos), no meio dos pés

# cinzas do corvo de rua_ravendell um degrau mais escuros e frios (o piso da vila tem o cinza dele) e luz do capuz do cinzento; bico do corvo de rua_ravendell
COR = {"s": (30, 27, 39), "b": (38, 37, 48), "m": (50, 52, 63), "l": (74, 80, 94), "e": (98, 108, 125), "r": (124, 137, 155),
       "K": (196, 188, 172), "k": (144, 136, 128), "o": (222, 217, 204), "v": (99, 66, 56), "p": (58, 47, 41), "q": (77, 68, 66)}
# maiúsculas = pontas de pena: pena comum ou com geada
PONTA = {"T": "l", "U": "m", "N": "r", "W": "l"}
GEADA = {"T": (196, 208, 216), "U": (148, 164, 180), "N": (196, 208, 216), "W": (164, 180, 194)}

CORPO = ["....rNlmmbb...",
         "...rlmmmmbbb..",
         "..rlmlmmbbbb..",
         ".WlmmmbmbbbB..",
         ".UmlbbbbbbS...",
         "TmUbbsbbs.....",
         "TU............"]
CORPO_CHEIO = [CORPO[0], "...rlmmmmbbbb.", "..rlmlmmbbbbb."] + CORPO[3:]
PES = ["......p.q.",
       "......pqpq"]

CAB = {
    "lado":   (0, [".rrl....", "rlmob...", "lmmmbKK.", "mmmbbkkK", "lmmbb..."]),
    "meia":   (0, [".rrl....", "rlmobKK.", "lmmmbvkK", "mmmbbkk.", "lmmbb..."]),
    "aberta": (0, [".rrl..KK", "rlmobKK.", "lmmmbvv.", "mmmbbkkk", "lmmbb..."]),
    "baixa":  (0, [".rrl....", "rlmmb...", "lmmob...", "mmmbbKK.", "lmmbb.kK"]),
    "baixa_ab": (0, [".rrl....", "rlmmb...", "lmmobKK.", "mmmbbvkK", "lmmbbkk."]),
    "vira1":  (0, [".rrl..", "rlmob.", "lmmmKK", "mmmbbk", "lmmbb."]),
    "vira2":  (-1, ["..rrl.", ".romlb", "KKlmmb", "kmmmbb", ".lmmbb"]),
    "tras":   (-3, ["....rrl.", "...romlb", ".KKlmmmb", "Kkkmmmbb", "...lmmbb"]),
}


def poe(t, mapa, x, y):
    for j, lin in enumerate(mapa):
        for i, c in enumerate(lin):
            if c != "." and 0 <= x + i < CEL[0] and 0 <= y + j < CEL[1]:
                t[x + i, y + j] = c.lower() if c in "BS" else c


def pousado(cab, sobe=0, frente=0, cheio=False, agacha=0):
    """Pés e cauda não saem do lugar; só o peito, o pescoço e a cabeça."""
    t = {}
    x, y = PE[0] - 7, PE[1] - 8
    poe(t, PES, x, PE[1] - 2)
    poe(t, CORPO_CHEIO if cheio else CORPO, x, y + agacha)
    dx, m = CAB[cab]
    poe(t, m, x + 6 + dx + frente, y - 4 + agacha - sobe)
    if sobe:                            # o pescoço estica: a linha de baixo da cabeça repete
        poe(t, [m[-1]], x + 6 + dx + frente, y + 1 + agacha - sobe)
    return t


VOO = ["..........rrl....",
       ".....rrrrrlmob...",
       ".rrllmmmmmmmbKKK",
       "Tlmmmmmmmbbbbbkk.",
       "UUmmbbbbbbbbb....",
       ".....sbbbss......"]
SUBINDO = [".........rrl....",
           "........rlmob...",
           "......rrlmmmbKKK",
           "....rrlmmmbbbkk.",
           "..rllmmmmbbbb...",
           ".rlmmmmbbbbb....",
           "Tlmbbbbbbbs.....",
           "TUm.ss.p.p......",
           "U.....p.p......."]


def asa(t, ombro, ti, to, dobra, perto):
    """Asa de perto ou de longe. ti/to = graus do braço e da mão acima do horizonte; dobra = quanto a mão recolhe na subida.
    Vista 3/4 do alto: a asa de perto aberta desce na tela, a de longe sobe."""
    lado = 0.3 if perto else -0.3
    alt = lambda c, g: c * (cos(radians(g)) * lado - sin(radians(g)))
    px, py = ombro
    punho = (px + 1.5, py + alt(5.0, ti))
    vai = lambda f, r: (punho[0] - r - 3.0 * dobra * f, punho[1] + alt((7.5 - 2.5 * dobra) * f, to))
    # quatro penas da mão abertas em leque e a borda de trás larga
    dedos = [vai(1.0, 2.3), vai(0.76, 2.9), vai(0.95, 4.2), vai(0.64, 4.6), vai(0.78, 6.3), vai(0.35, 5.8)]
    alto = max(0.0, sin(radians(ti)))   # erguidas, abrem em V (a de perto para trás, a de longe para a frente): as duas se leem
    abre = -4.0 * alto if perto else 1.0 + 3.0 * alto
    dedos = [(a + abre, b) for a, b in dedos]
    punho = (punho[0] + abre * 0.35, punho[1])
    ponta = dedos[0]
    borda, tras = (px - 6.0, py + alt(3.4, ti)), (px - 6.0, py + 0.6)
    Z = 8
    im = Image.new("L", (CEL[0] * Z, CEL[1] * Z))
    ImageDraw.Draw(im).polygon([((a + 0.5) * Z, (b + 0.5) * Z) for a, b in (ombro, punho, *dedos, borda, tras)], fill=255)
    peq = im.resize(CEL, Image.BOX)
    M = {(i, j) for i in range(CEL[0]) for j in range(CEL[1]) if peq.getpixel((i, j)) > 110}
    # a raiz sempre dentro do corpo
    M |= {(int(round(px)) - i, int(round(py))) for i in range(6)}
    baixo = perto and ti > 20           # asa de perto erguida mostra o avesso
    for i, j in M:
        d = ((i - punho[0]) ** 2 + (j - punho[1]) ** 2) ** 0.5
        c = ("m" if d < 3 else "b") if perto and not baixo else ("m" if not perto and d < 4 else "b")
        erguida = ponta[1] < py
        frente = (i + 1, j) not in M    # borda de ataque
        solta = (i - 1, j) not in M
        if erguida and (i, j - 1) not in M and j < py - 2 or frente and abs(j - py) > 1:
            c = "r" if perto else "e"      # clara: de noite, sobre o piso, é ela que mostra a asa
        elif erguida and solta and j < py - 3:
            c = "e" if perto else "l"
        elif not erguida and (i, j + 1) not in M and j > py + 2:
            c = "e"                     # pontas dos dedos
        t[i, j] = c


def voando(f, n=8):
    """f = quadro do ciclo (o 0 já vem descendo, para emendar na decolagem). Desce rápido e aberto, sobe recolhido; o corpo responde ao contrário da asa."""
    f = (f + 3) % n
    u = f / n
    ti, to = 18 + 50 * cos(2 * pi * u), 12 + 62 * cos(2 * pi * (u - 0.11))
    dobra = max(0.0, -sin(2 * pi * (u - 0.06)))
    dy = [1, 1, 0, -1, -1, 0, 0, 1][f % 8]
    t, x, y = {}, PE[0] - 8, PE[1] - 9 + dy
    asa(t, (x + 11, y + 2), ti, to, dobra, False)
    poe(t, VOO, x, y)
    asa(t, (x + 10, y + 3), ti, to, dobra, True)
    return t


def decola(f):
    """agacha, estica com as asas abertas no alto, empurra; o quadro seguinte é o 2 do voo"""
    if f == 0:
        return pousado("lado", agacha=1)
    if f == 1:
        return pousado("baixa", agacha=1, frente=1)
    ti, to, dobra, dy = [(40, 5, 0.7, 0), (66, 60, 0.0, -1), (20, 45, 0.0, -2)][f - 2]
    t, x, y = {}, PE[0] - 8, PE[1] - 9 + dy
    asa(t, (x + 10, y + 3), ti, to, dobra, False)
    poe(t, SUBINDO, x, y)
    asa(t, (x + 9, y + 4), ti, to, dobra, True)
    return t


P = pousado
ANIMS = {       # quadro, ms
    "parado": (True, [(P("lado"), 620), (P("lado", 1, cheio=True), 500), (P("lado"), 620), (P("lado", 1, cheio=True), 500), (P("lado"), 300),
                      (P("vira1"), 50), (P("vira2"), 50), (P("tras"), 720), (P("tras", 1, cheio=True), 500), (P("tras"), 240),
                      (P("vira2"), 50), (P("vira1"), 50), (P("lado"), 300), (P("baixa"), 500)]),
    "fala": (True, [(P("lado"), 180), (P("meia"), 80), (P("aberta", 1, 1, True), 190), (P("meia", 0, 1), 90), (P("baixa"), 170), (P("baixa_ab"), 130),
                    (P("baixa"), 100), (P("meia"), 80), (P("aberta", 1, 0, True), 150), (P("meia"), 80)]),
    "decola": (False, [(decola(f), ms) for f, ms in enumerate((90, 130, 60, 80, 60))]),
    "voa": (True, [(voando(f), ms) for f, ms in enumerate((55, 70, 60, 55, 60, 70, 55, 50))]),
}


def pinta(t, geada=False):
    im = Image.new("RGBA", CEL)
    for (x, y), c in t.items():
        if 0 <= x < CEL[0] and 0 <= y < CEL[1]:
            im.putpixel((x, y), (*(GEADA[c] if geada and c in GEADA else COR[PONTA.get(c, c)]), 255))
    return im


def faz():
    linhas = [(n, lp, [pinta(t) for t, _ in q], [ms for _, ms in q]) for n, (lp, q) in ANIMS.items()]
    linhas += [(n + "_geada", ANIMS[n][0], [pinta(t, True) for t, _ in ANIMS[n][1]], [ms for _, ms in ANIMS[n][1]]) for n in ("parado", "fala")]
    return linhas


if __name__ == "__main__":
    L = faz()
    folha = Image.new("RGBA", (CEL[0] * max(len(q) for _, _, q, _ in L), CEL[1] * len(L)))
    for j, (_, _, q, _) in enumerate(L):
        for i, im in enumerate(q):
            folha.paste(im, (i * CEL[0], j * CEL[1]))
    folha.save(os.path.join(SAIDA, "corvo.png"))
    json.dump({"id": "corvo", "cell": CEL, "anchor": PE, "olha": "direita",
               # no ombro, pés em relação à base de quem carrega, por lado dele: [x, y, atrás, espelhado]
               "ombro": {"right": [-6, -16, False, False], "left": [6, -16, False, True], "down": [7, -16, True, False], "up": [-7, -16, False, False]}, "generated_by": "tools/world/corvo.py",
               "anims": {n: {"row": j, "frames": len(q), "loop": lp, "ms": ms} for j, (n, lp, q, ms) in enumerate(L)}},
              open(os.path.join(SAIDA, "corvo.json"), "w"), indent=1)
