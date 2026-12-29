#!/usr/bin/env python3
"""Objetos soltos no chão, como peça de cenário: deitados, 1 px de arte = 1 px do mundo, sem contorno, com sombra de contato.
  folha, carta, caderno   mapa de pixels à mão (10 a 13 px), nos tons do pack (rampas de pack_modelos), pelos ícones papel, carta e livro
  coberta                 a mesma peça com a beirada comida: ali aparece o chão de verdade, seja qual for
  trouxa                  mapa de pixels à mão: pano amarrado em nó, na rampa de pano do pack; caneca: a caneca_tadeu de cova_acampamento
  tábua                   recorte do assoalho de Ravendell (images/interior/cascas.png)
  itens caídos            todo ícone de item (images/items/icons, equip e os que ItemConfig apontar) por um tratamento só (item()) -> images/world/chao/itens/
A base de cada PNG (última linha do objeto, sem contar a sombra) fica SOBRA px acima do fim da imagem.

Uso: cd tools/world && ../../.venv/bin/python objetos_chao.py [pasta das prévias]
"""
import glob
import os
import re
import sys

import numpy as np
from PIL import Image

import pack_modelos as M
import pack_vila as V
import pecas_cova as K

ROOT = K.R.ROOT
SAIDA = os.path.join(ROOT, "images/world/chao")
SOBRA = 2
COR = {k: [tuple(int(c) for c in t[:3]) for t in v] for k, v in M.RAMPAS.items()}

# algarismo = tom do papel (talo); letra = outra rampa
TINTA = {**{str(n): COR["talo"][n] for n in range(6)},
         "t": COR["gravetos"][3], "a": COR["couro_escuro"][1], "b": COR["couro_escuro"][2], "c": COR["couro_escuro"][3], "d": COR["couro_escuro"][4],
         "e": COR["couro_escuro"][0], "v": COR["vinho"][2], "w": COR["vinho"][3], "f": COR["gravetos"][2]}

PANO = {str(n): t for n, t in enumerate(COR["oxido"])}

PECAS = {
    "folha": ["....44444444.",
              "...441111422.",
              "...4444433322",
              "..4411113133.",
              "..444433333..",
              ".4411131133..",
              ".443333333...",
              "4433333333...",
              "222222222...."],
    "folha_dobrada": ["....44443...",
                      "...444433222",
                      "..441143222.",
                      "..444332212.",
                      ".441133222..",
                      ".443332222..",
                      "433333221...",
                      "22222......."],
    "folha_amassada": ["..44..33.",
                       ".44334332",
                       "444323321",
                       "343244322",
                       ".33422211",
                       "..321.21."],
    "carta": ["...44444444",
              "..434444343",
              "..44344343.",
              ".4444ww333.",
              ".4343vw343.",
              "4344333333.",
              "2222222222."],
    "caderno": ["....ddddddddd",
                "....cccccccca",
                "...dccbbbccca",
                "...ccccccccb.",
                "..dcccccccca.",
                "..ccccccccb2.",
                ".ddccccccca1.",
                ".bbbbbbbbb2..",
                ".a33233323a..",
                ".aaaaaaaaa..."],
    "caderno_aberto": ["...4444443.4444444.",
                       "...4411143.4411144.",
                       "..b444443344444443b",
                       "..b411143344111143b",
                       ".b4444433344444333.",
                       ".b4111433341113333.",
                       "b444433323333333b..",
                       "b333332212222222b..",
                       "aabbbbbaabbbbbba..."],
}
# beirada comida pelo capim ou pela poeira ("#" some): buraco em dente, para a peça parecer enfiada no chão
COBERTA = {"folha": [".............",
                     ".............",
                     ".............",
                     ".............",
                     "...........#.",
                     ".#...........",
                     "###.#....#...",
                     "#####.#.##...",
                     "#########...."],
           "caderno": ["...........##",
                       "............#",
                       ".............",
                       ".............",
                       ".............",
                       "..#..........",
                       ".##..........",
                       ".####........",
                       ".####.#......",
                       ".######......"]}
TROUXA = ["......44...55...",                                                  # as pontas do nó, o nó e o pano em gomos
          "......344.554...",
          ".......23342....",
          ".....44.12.33...",
          "...4443213223...",
          "..444432313222..",
          ".44443324332221.",
          ".44433233433221.",
          ".43433233332211.",
          ".33332332322211.",
          "..322223222111..",
          "....1111110....."]


def pinta(linhas, tinta=TINTA):
    q = V.novo(max(map(len, linhas)), len(linhas))
    for y, l in enumerate(linhas):
        for x, c in enumerate(l):
            if c != ".":
                q[y, x] = (*tinta[c], 255)
    return q


def enterrada(q, mapa):
    """meio coberta: a terra fecha por cima da peça sem sombra na divisa, e os grãos soltos deixam ver o chão"""
    f = np.array([[c == "#" for c in l] for l in mapa])
    T, S = com_sombra(coberta(q, mapa)), com_sombra(q)
    h, w = f.shape
    T[:h, :w][f] = 0
    T[(S[..., 3] > 0) & (S[..., 3] < 255) & (np.arange(S.shape[1]) < np.nonzero(f[-1])[0].max() + 2)[None]] = 0      # sem sombra onde está enterrada
    T[(T[..., 3] > 0) & (T[..., 3] < 255) & (S[..., 3] == 255)] = 0
    return T


def com_sombra(q, alto=1, lado=1):
    """sombra de contato: a própria forma, escorrida para baixo e para a direita; nada de elipse solta"""
    h, w = q.shape[:2]
    T = V.novo(w + 3, h + SOBRA)
    T[:h, :w] = q
    m = T[..., 3] > 0
    s = np.zeros_like(m)
    for k in range(1, max(alto, lado) + 1):
        d = np.zeros_like(m)
        a, b = min(k, alto), min(k, lado)
        d[a:, b:] = m[:T.shape[0] - a, :T.shape[1] - b]
        s |= d
    T[s & ~m] = V.SOMBRA
    return T


def coberta(q, mapa):
    q = q.copy()
    f = np.array([[c == "#" for c in l] for l in mapa])
    q[f] = 0
    h, w = f.shape                                                        # logo acima do que cobre, a peça escurece
    perto = np.zeros_like(f)
    perto[:-1] |= f[1:]
    perto[:, 1:] |= f[:, :-1]
    m = perto & (q[..., 3] > 0)
    q[m, :3] = (q[m, :3] * .72 + np.array(V.SOMBRA[:3]) * .12).astype(np.uint8)
    return q


# ─── tábua ───────────────────────────────────────────────────────────────────

TAB = 40


def tabua(solta):
    """uma fiada do assoalho (8 px): solta, a ponta direita sobe 3 px e a carta aparece por baixo; baixada, só a fresta e os furos"""
    esc = COR["madeira_escura"]
    t = K.tabuas(TAB, 8)
    t[(t[..., :3] == esc[1]).all(-1), :3] = esc[3]                        # sem a emenda do chão no meio
    K.pontas(t)
    for x in (3, TAB - 4):
        K.prego(t, x, 3, True)
    topo = 4
    T = V.novo(TAB + 4, topo + 8 + 4)
    if not solta:
        T[topo:topo + 8, 1:TAB + 1] = t
        T[topo:topo + 8, [0, TAB + 1]] = (*esc[0], 255)
        T[topo + 7, 1:TAB + 1, :3] = esc[1]
        return T
    T[topo:topo + 8, 0:TAB + 2] = (*esc[0], 255)                          # o vão
    for x in range(TAB):
        d = max(0, x - 6) * 4 // (TAB - 6)                                # 0 a 3 px de altura
        c = t[:, x].copy()
        c[0, :3] = esc[5] if d else c[0, :3]                              # a quina de cima pega luz onde a tábua sobe
        T[topo - d:topo - d + 8, x + 1] = c
        if d:
            T[topo - d + 8, x + 1] = (*esc[1], 255)                       # grossura
        for s in range(d):                                                # sombra na tábua de baixo
            if T[topo + 8 + s, x + 2, 3] == 0:
                T[topo + 8 + s, x + 2] = V.SOMBRA
    for y, l in enumerate(["4444444444.", ".4441111443", ".3444444433", "..222222222"]):       # a ponta da carta
        for x, c in enumerate(l):
            if c != ".":
                T[topo + 6 + y, 25 + x] = (*TINTA[c], 255)
    return T


# ─── itens caídos ────────────────────────────────────────────────────────────

LADO = 14
PACK = np.array(sorted({c for r in COR.values() for c in r}))             # todos os tons do pack


def croma(c):
    """luz e, com mais peso, a cor: senão a carne crua cai no marrom da assada"""
    l = c @ [.3, .59, .11]
    return np.stack([l, 1.3 * (c[:, 0] - l), 1.3 * (c[:, 2] - l)], 1)


def item(im, lado=LADO):
    """ícone do inventário -> peça de chão: sem contorno, 1:1, só tons do pack, quina de baixo escura e sombra encostada"""
    q = V.descasca(V.solido(im), 80, 1)
    ys, xs = np.nonzero(q[..., 3])
    if not len(ys):
        return None
    q = q[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    k = im.shape[0]                                                       # ícone de 32 (ou maior): ocupa na terra o que ocupa no quadro
    q = M.encolhe(q, max(7, round(lado * max(q.shape[:2]) / (k * .84))))
    if q.shape[0] > .9 * q.shape[1]:                                      # deitado: o que era alto encurta
        q = np.array(Image.fromarray(q).resize((q.shape[1], round(q.shape[0] * .8)), Image.NEAREST))
    m = q[..., 3] > 0
    c = q[..., :3].astype(float)
    l = c @ [.3, .59, .11]
    c = l[..., None] + (c - l[..., None]) * .85                           # menos saturado
    c = 8 + c * .86                                                       # sem branco nem preto puros
    p = np.pad(m, 1)
    fim = m & ~(p[2:, 1:-1] & p[1:-1, 2:])                                # quina de baixo e da direita
    topo = m & ~p[:-2, 1:-1]
    c[fim] *= .84
    c[topo & ~fim] *= 1.08
    c = np.clip(c, 0, 225)[m]
    q[m, :3] = PACK[((croma(c)[:, None] - croma(PACK)[None]) ** 2).sum(-1).argmin(1)]
    return com_sombra(q)


def icones():
    """um ícone por nome: os das pastas de ícones e, na frente, os que ItemConfig aponta fora delas"""
    with open(os.path.join(ROOT, "configs/ItemConfig.gd"), encoding="utf-8") as fonte:
        por_nome = {os.path.basename(p): os.path.join(ROOT, p) for p in re.findall(r'"icon": "res://([^"]+)"', fonte.read())}
    for pasta in ("icons", "equip"):
        for f in glob.glob(os.path.join(ROOT, "images/items", pasta, "*.png")):
            por_nome.setdefault(os.path.basename(f), f)
    return [por_nome[n] for n in sorted(por_nome)]


# louça da estalagem, no tamanho das canecas da mesa; i, o, u = o que se vê pela boca, do fundo para a frente
XICARA = ["..LLLLLLL.....", ".LiiiiiiiL....", ".LoooooooL....", ".LuuuuuuuLMM..", ".MLLLLLLLS.M..", ".LMMMMMMSS.M..", "..LMMMMMSMS...", "LLLMMMMSSLLM..", ".MMMSSSSMMMS..", "...SSSSSSS....", ".............."]
LOUCA = {"L": (206, 194, 156), "M": (189, 177, 138), "S": (138, 118, 94)}
CHA, CHA_LUZ, PELE, RUGA = (99, 58, 44), (150, 96, 62), (157, 128, 104), (120, 86, 70)
GELO = (198, 208, 212)
DENTRO, FUNDO = (99, 80, 66), (138, 118, 94)
BOCAS = {                                                                 # 7 px de cada fileira e a cor da borda
    "vapor": ([CHA] * 7, [CHA, CHA_LUZ, CHA_LUZ, CHA, CHA, CHA, CHA], [CHA] * 7, None),
    "vazia": ([DENTRO] * 7, [DENTRO] + [FUNDO] * 5 + [DENTRO], [FUNDO, FUNDO, CHA_LUZ, CHA_LUZ, FUNDO, FUNDO, FUNDO], None),
    "cheia": ([CHA] * 7, [CHA, GELO, GELO, CHA, CHA, CHA, CHA], [CHA, CHA, CHA, CHA, CHA, GELO, CHA], GELO),
    "pele": ([CHA] + [PELE] * 5 + [CHA], [CHA, PELE, RUGA, PELE, PELE, PELE, CHA], [CHA, PELE, PELE, RUGA, RUGA, PELE, CHA], None),
}
VAPOR = (12, 6)                                                           # altura e quadros: sobe reto, 1 px por quadro, e emenda


def xicara(estado):
    *boca, borda = BOCAS[estado]
    q = V.novo(14, len(XICARA))
    for y, linha in enumerate(XICARA):
        for x, l in enumerate(linha):
            if l != ".":
                c = boca["iou".index(l)][x - 2] if l in "iou" else borda if borda and l == "L" and y < 5 else LOUCA[l]
                q[y, x] = (*c, 255)
    pe = np.zeros(q.shape[:2], bool)                                      # sombra encostada no tampo
    pe[-3:, 1:] = q[-4:-1, :-1, 3] == 255
    q[pe & (q[..., 3] == 0)] = (44, 33, 51, 125)
    if estado != "vapor":
        return q
    alto, n = VAPOR
    tira = V.novo(14 * n, len(XICARA) + alto)
    for f in range(n):
        V.poe(tira, q, 14 * f, alto)
        for y in range(alto + 1):
            onda = (y + f) % n                                            # dois fios desencontrados, mais ralos em cima
            for x, fase in ((4, 0), (6, 3)):
                if (onda + fase) % n < 4:
                    tira[y, 14 * f + x + ((y + f + fase) // 3 % 2)] = (*LOUCA["L"], int(20 + 120 * y / alto))
    return tira


def riscos():
    """unha na tábua: dois grupos de cinco gastos e um novo, de madeira clara, sem fechar"""
    q = V.novo(29, 4)
    for x0, n, cor in ((0, 5, (77, 52, 46, 190)), (12, 5, (77, 52, 46, 190)), (24, 3, (232, 200, 150, 255))):
        for i in range(n):
            q[i % 2 == 1:3 + (i % 3 > 0), x0 + 2 * i] = cor
    return q


def pires_vela():
    """o pires da xícara com o toco da vela; a cera correu para o lado da porta (para baixo)"""
    q = V.novo(13, 10)
    aba, meio, fundo = (157, 135, 112, 255), (133, 110, 88, 255), (104, 82, 70, 255)
    for y, (a, b) in enumerate([(3, 10), (1, 12), (0, 13), (0, 13), (1, 12), (3, 10)], 3):
        q[y, a:b] = fundo if y == 8 else meio
        q[y, a], q[y, b - 1] = aba, meio
    q[3, 3:10] = aba
    q[4, 3:10] = fundo
    cera, sombra = (218, 200, 152, 255), (176, 150, 108, 255)
    q[2:6, 4:7], q[3:6, 7] = cera, sombra                                 # o toco
    q[1:3, 5] = (47, 31, 27, 255)
    q[6, 4:9], q[7, 5:8], q[8, 6:8], q[9, 6] = cera, cera, sombra, sombra  # a cera passa da aba
    return q


def main(previas=None):
    os.makedirs(SAIDA + "/itens", exist_ok=True)

    def grava(nome, q):
        Image.fromarray(q).save(os.path.join(SAIDA, nome + ".png"))
    for nome, linhas in PECAS.items():
        q = pinta(linhas)
        grava(nome, com_sombra(q))
        if nome in COBERTA:
            grava(*{"folha": ("folha_coberta", com_sombra(coberta(q, COBERTA[nome])))}.get(nome, (nome + "_coberto", enterrada(q, COBERTA[nome]))))
    grava("trouxa", com_sombra(pinta(TROUXA, PANO), 2, 2))
    j = K.json.load(open(os.path.join(K.R.PACK, "cova_acampamento.json")))
    r = next(v for v in j["variants"] if v["id"] == "caneca_tadeu")["rect"]
    grava("caneca", np.array(Image.open(os.path.join(K.R.PACK, "cova_acampamento.png")).convert("RGBA").crop((r[0], r[1], r[0] + r[2], r[1] + r[3]))))
    grava("tabua_solta_ravendell", tabua(True))
    grava("tabua_baixada_ravendell", tabua(False))
    for e in BOCAS:
        grava("xicara_" + e, xicara(e))
    grava("riscos_mesa", riscos())
    grava("pires_vela", com_sombra(pires_vela()))
    # brilho de "olhe aqui": 5 quadros de 5x5, uma vez a cada 6 a 9 s
    b = V.novo(25, 5)
    claro, meio = (*COR["pedra_nobre"][5], 230), (*COR["ouro"][4], 150)
    for f, (pts, cor) in enumerate([([(2, 2)], meio), ([(2, 2)], claro), ([(2, 1), (2, 3), (1, 2), (3, 2)], meio), ([(2, 0), (2, 4), (0, 2), (4, 2)], meio), ([(2, 2)], meio)]):
        for x, y in pts:
            b[y, f * 5 + x] = cor
        if f in (2, 3):
            b[2, f * 5 + 2] = claro
    grava("brilho", b)
    n = 0
    for f in icones():
        q = item(np.array(Image.open(f).convert("RGBA")))
        if q is not None:
            grava("itens/" + os.path.basename(f)[:-4], q)
            n += 1
    print(len(glob.glob(SAIDA + "/*.png")), "peças,", n, "itens")
    if previas:
        import objetos_chao_previa
        objetos_chao_previa.main(previas)


if __name__ == "__main__":
    main(*sys.argv[1:])
