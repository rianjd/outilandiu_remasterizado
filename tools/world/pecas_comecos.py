#!/usr/bin/env python3
"""Peças paradas dos começos (Brasa, Nerath, Maré, Brisa): composição do que o jogo já tem, 1 px de arte = 1 px do mundo.
  cesto_peixes     cesto em torno (pack_modelos) com trama de vime; peixes = ícone peixe sem contorno, reduzido
  bigorna_antiga   a bigorna da praça de Nerath (vila.png, praca_rocha) gasta: ferrugem, beirada lascada, pedra trincada
  barco_seco/_molhado   feitio da canoa de rua_mare, meio sem tábuas, nas pedras do Props.png; água de water_fm, tufos do pack
  remo_encostado, remos_chao   os remos de rua_mare, velhos
  muda_reta/_torta a mudinha de Plants.png, encurtada, na terra revolvida
  laco             corda fina torcida em laço, presa na estaca (feita à mão, na rampa dos gravetos)
Guilda de Tharion e encosta de Brisa:
  encosta_queimada terra_gasta (a falha de grama e os tufos do jogo) com a terra trocada por carvão e cinza velha
  toco_queimado, tronco_queimado, tora_queimada   toco e tronco das árvores do jogo (queda_arvore.corte) lidos em carvão; a tora é a casca do pack deitada
  rede_rasgada     a malha, a beira e as boias da rede de pecas_rua, deitada; a plaquinha é da rampa chapa + oxido
  placa_guilda     a placa de loja (pack_modelos.placa), com cintas de ferro; símbolo feito à mão
  quadro_nomes     tábuas e moldura de muro(); giz, riscos e papel feitos à mão
  fiapo_saco       galho das raízes do pack; pano nas cores dos sacos da mina do lago
Saída: images/world/comecos/<peça>.png e pecas.json {peça: {"base": [x, y], "foot": [larg, fundo]}}
Uso: cd tools/world && ../../.venv/bin/python pecas_comecos.py [prancha.png]"""
import json
import os
import sys

import numpy as np

import pack_modelos as M
import pack_vila as V
import pecas_cova as K
import pecas_rua as P
from pack_modelos import RAMPAS, grava, raiz, ruido, torno, trave

SAIDA = os.path.join(V.ROOT, "images/world/comecos")
CHAO = {"brasa": {"monte": "barro_cru", "alto": 1, "tufo": "palha", "denso": 0}, "nerath": {"monte": "rocha_cinza", "alto": 2, "tufo": "capim", "denso": .14},
        "mare": {"monte": "mangue", "alto": 2, "tufo": "junco", "denso": .12}, "brisa": {"monte": "barro_cru", "alto": 2, "tufo": "capim", "denso": .4}}
mistura = lambda a, b, k: [tuple(int(round(p + (q - p) * k)) for p, q in zip(s, t)) for s, t in zip(RAMPAS[a], RAMPAS[b])]
RAMPAS["remo_velho"] = mistura("gravetos", "rocha_cinza", .25)               # madeira que apanhou sol e água
RAMPAS["tabua_nova"] = mistura("barco", "gravetos", .5)[1:] + [RAMPAS["talo"][2]]
RAMPAS["tabua_molhada"] = [tuple(int(c * .72) for c in t) for t in RAMPAS["barco"]]
RAMPAS["terra"] = mistura("barro_cru", "madeira_escura", .35)
RAMPAS["corda_laco"] = mistura("gravetos", "talo", .45)
RAMPAS["agua_suja"] = [tuple(int(a * .34 + b * .66) for a, b in zip(s, RAMPAS["mangue"][min(k + 1, 3)])) for k, s in enumerate(V.AGUA)]


def contato(T, alto=3, lado=3, a=95):
    """sombra de contato de coisa baixa: só o pé, para a direita e para baixo"""
    m = T[..., 3] > 0
    pe = m & ~np.roll(m, -alto, 0)
    s = np.zeros_like(m)
    for k in range(1, lado + 1):
        s |= np.roll(np.roll(pe, k, 1), (k + 1) // 2, 0)
    T[s & ~m] = (*V.SOMBRA[:3], a)


def tufos(T, lista, cor="capim"):
    """hastes do pack [[x, pé, coluna do tufo, larg], ...]: uma fatia estreita, para não virar moita"""
    ts, c = M._tufos(), RAMPAS[cor]
    for x, y, k, larg in lista:
        q = ts[k % len(ts)]
        q = q[:, max(0, q.shape[1] // 2 - larg // 2):][:, :larg]
        q = q[(q != M.VAZIO).any(1)][-7:]
        for b, a in zip(*np.nonzero(q != M.VAZIO)):
            if abs(a - larg / 2 + .5) / larg * 9 + (q.shape[0] - b) * .5 < 5.2 + ruido(a + x, 9, 1) * 3:
                T[M.OY + y - q.shape[0] + 1 + b, M.OX + x - larg // 2 + a] = (*c[min(q[b, a], len(c) - 1)], 255)


def peixe(lado, giro=0, espelho=False):
    V.FONTES.setdefault("ic_peixe", P.ICONES % "peixe")
    im = V.solido(V.descasca(V.corta("ic_peixe", 0, 0, 32, 32), 60, 1))
    ys, xs = np.nonzero(im[..., 3])
    im = M.encolhe(im[ys.min():ys.max() + 1, xs.min():xs.max() + 1], lado)
    im = np.rot90(im, giro)
    return V.vira(im) if espelho else im


def cesto(T):
    rb, ra, alto = 11.6, 5.4, 12                                          # boca e altura
    torno(T, (0, 0), [[8, 0], [10.4, 4], [11.4, 9], [11.4, alto]], "liso", "gravetos", 3)
    yy, xx = np.mgrid[-22:5, -14:15]
    cheio = T[M.OY + yy, M.OX + xx, 3] > 0
    u = np.arcsin(np.clip(xx / 12.2, -1, 1)) * 9                         # a trama acompanha a volta do cesto
    v = yy - np.round(4 * np.sqrt(np.clip(1 - (xx / 12.2) ** 2, 0, 1)))
    par = (np.floor(u / 2.6) + np.floor(v / 2)) % 2
    n = 3 + par * 1 - (v % 2 == 1) * 1 - (xx > 5) * 1 - (xx > 9) * 1 + (xx < -5) * par
    grava(T, 0, 0, xx, yy, cheio, "gravetos", n.astype(int))
    boca = (xx / rb) ** 2 + ((yy + alto) / ra) ** 2
    grava(T, 0, 0, xx, yy, boca <= 1, "gravetos", 0 * xx)
    def enche(lugares):
        for x, y, lado, g, e in lugares:
            q = peixe(lado, g, e)
            x, y = x - q.shape[1] // 2, y - q.shape[0] // 2
            for b, a in zip(*np.nonzero(np.pad(q[..., 3] > 0, ((0, 1), (0, 1))))):   # cada peixe escurece o que está embaixo
                p = T[M.OY + y + b + 1, M.OX + x + a]
                p[:3] = (p[:3] * .66).astype(np.uint8)
            M.cola(T, q, x, y)
    enche(((-2, -17, 15, 0, 1), (5, -18, 15, 1, 1), (1, -13, 17, 0, 0)))
    aro = (boca > .70) & (boca <= 1.2) & (yy + alto > 1)                  # beira trançada passa na frente dos peixes
    t = (np.round(np.arctan2(yy + alto, xx) * 8) % 2).astype(int)
    grava(T, 0, 0, xx, yy, aro, "gravetos", 4 + t - (boca > 1.0) * 2 - (xx > 6) * 1)
    enche(((6, -14, 17, 0, 1), (-6, -12, 18, 0, 0)))                      # os de cima, com a cabeça por fora da beira
    for s in (-1, 1):                                                     # alças
        raiz(T, [[s * 11, -12, 1], [s * 14.5, -14.5, 1], [s * 14.5, -9, 1], [s * 11.5, -7, 1]], "liso", "gravetos", 4 - (s > 0))


def bigorna(T):
    M.pecapack(T, (0, 0), "vila", "praca_rocha")
    A = T[..., :3].astype(int)
    ferro = (T[..., 3] > 200) & (A[..., 2] - A[..., 0] > 12)
    ferro[:, M.OX + 31:] = False                                          # o martelo ainda é usado
    yy, xx = np.mgrid[:M.LADO, :M.LADO]
    fundo = yy - np.where(ferro.any(0), ferro.argmax(0), 0)[None]
    k = np.clip((A.sum(-1) - 130) // 62, 0, 4)
    man = M.ruido_suave(xx + 40, yy * 2 + 11, 5) * .7 + ruido(xx, yy, 2) * .55
    for lim, peso in ((.10, .35), (.27, .6)):                             # encardido, e ferrugem só onde ele é mais fundo
        m = ferro & (man > lim) & (fundo > 6)
        T[m, :3] = np.array(mistura("chapa", "oxido", peso))[k][m]
    g = ferro & (fundo < 6) & (ruido(xx // 3, yy, 2) > .30)               # golpes no tampo
    T[g, :3] = np.array(V.FERRO[4])
    topo = ferro & (fundo == 0) & np.isin(xx - M.OX, (-9, -8, 3, 4, 5, 17, 18, 24))
    T[topo] = 0                                                           # beirada lascada
    T[np.roll(topo, 1, 0), :3] = V.FERRO[3]


def barco(T, molhado=False):
    """casco de rio pela metade: proa à direita, cavernas à mostra onde faltam tábuas"""
    sobe, L, alto = 9, 78, 11                                             # quanto as pedras o erguem; comprimento; costado
    yy, xx = np.mgrid[-3:4, -34:33]                                       # sombra do casco no chão, entre as pedras
    m = (xx / 33.) ** 2 + (yy / 3.6) ** 2 <= 1
    T[M.OY + yy[m], M.OX + xx[m]] = V.SOMBRA
    for x, y, q in ((-25, 1, "m"), (22, 1, "m"), (-16, 3, "p"), (29, 3, "p")):
        im = M.degrau_pedra(V.pedra(q), "pedra_brejo")
        M.cola(T, im, x - im.shape[1] // 2, y - im.shape[0])
    dentro_, fora = ("tabua_molhada" if molhado else "barco"), "barco"
    falta = lambda i: -12 <= i <= 21                                      # onde a tábua de cima ainda não entrou
    agua = []
    for i in range(-L // 2, L // 2 + 1):
        v = i / (L / 2)
        w = 13 * (max(0, 1 - abs(v) ** (2.1 if v > 0 else 5)) ** (.8 if v > 0 else .5))
        ergue = 8 * max(0, v) ** 3 + 2 * max(0, -v) ** 3
        meio = -sobe - alto - ergue
        cima, beira = int(round(meio - w * .95)), int(round(meio + w * .5))
        quilha = int(round(-sobe - (9 * max(0, v) ** 4 + 3 * max(0, -v) ** 5) + 1))
        costela = (i + 40) % 9 in (0, 1)
        r = lambda c, n: (*RAMPAS[c][int(np.clip(n, 0, len(RAMPAS[c]) - 1))], 255)
        pe = lambda Y: (M.OY + Y, M.OX + i)
        for Y in range(cima, beira):                                      # o vão
            f = (Y - cima) / max(1, beira - cima)
            n = 1 + (f > .55) - (f < .2) + (ruido(i, Y, 2) > .36)
            T[pe(Y)] = r(dentro_, n)
            if costela and w > 3:
                T[pe(Y)] = r("tabua_nova" if not molhado or f < .35 else "tabua_molhada", (4 if (i + 40) % 9 == 0 else 2) - (f > .6))
            if molhado and w > 6 and ((i - 2) / 26) ** 2 + ((f - .60) / .27) ** 2 + ruido(i // 2, Y, 2) * .3 < 1 and not costela:
                agua.append((i, Y))
        corte = beira + (5 if falta(i) else 0)
        for Y in range(beira, corte):                                     # falta a tábua: aparece o lado de dentro
            T[pe(Y)] = r(dentro_, 0 + (Y > corte - 2))
            if costela:
                T[pe(Y)] = r("tabua_nova", 4 if (i + 40) % 9 == 0 else 2)
        for Y in range(corte, quilha + 1):                                # costado
            d = Y - beira
            n = 5 if Y == corte else (4 if d < 5 else 3) - (d % 5 == 4) - (i > 24) - (Y > quilha - 2) - (Y > quilha - 4)
            n -= (ruido(i // 5, Y, 2) > .33) * (d % 5 != 4)
            T[pe(Y)] = r("tabua_nova" if d < 5 else fora, n)
        if w > 1:                                                         # borda de trás; as cavernas passam dela
            T[pe(cima)] = r(fora, 5)
            T[pe(cima + 1)] = r(fora, 3)
        if costela and -24 < i < 26:
            for k in range(1, 5):
                T[pe(cima - k)] = r("tabua_nova", (5 if k == 4 else 4) if (i + 40) % 9 == 0 else 2)
            if falta(i):
                for k in range(0, 3):
                    T[pe(beira - k)] = r("tabua_nova", (5 if k == 2 else 4) if (i + 40) % 9 == 0 else 2)
    trave(T, (-20, -sobe - alto - 11), (-19, -sobe - alto + 6), 5, "tabua_nova", 3)            # travessa única, a outra ainda não veio
    for i, Y in agua:
        n = 0 + (ruido(i // 4, Y, 2) > .05) + (ruido(i // 3, Y + 50, 1) > .36) * 2
        T[M.OY + Y, M.OX + i] = (*RAMPAS["agua_suja"][min(n, 3)], 255)
    if molhado:
        tufos(T, [(-28, -17, 3, 7), (-9, -16, 5, 6), (6, -15, 9, 8), (22, -20, 2, 6)], "capim")
        for x, y0, c in ((-21, -14, 6), (-20, -14, 9), (9, -13, 5), (25, -18, 6)):       # escorrido por fora
            for k in range(c):
                q = T[M.OY + y0 + k, M.OX + x]
                if q[3] == 255:
                    q[:3] = (q[:3] * .78).astype(np.uint8)


def remo(T, a, b, cor="remo_velho", lasca=1, pa=17, meia=4.2, chata=False):
    """cabo de a até b, com a pá em b: reta e comprida, gasta na ponta, com uma racha fina; chata = pá de tábua,
    larga e de ponta reta, com o cabo correndo até o meio dela"""
    a, b = np.array(a, float), np.array(b, float)
    u = (b - a) / np.hypot(*(b - a))
    trave(T, a.astype(int).tolist(), np.round(b - u * (pa - 4)).astype(int).tolist(), 3, cor, 3)
    x0, y0 = np.minimum(b - u * pa, b) - 8
    x1, y1 = np.maximum(b - u * pa, b) + 8
    yy, xx = np.mgrid[int(y0):int(y1), int(x0):int(x1)]
    p = (xx - b[0]) * u[0] + (yy - b[1]) * u[1] + pa                      # 0 no ombro, pa na ponta
    d = (xx - b[0]) * -u[1] + (yy - b[1]) * u[0]
    d = -d if .5 * u[1] - .85 * u[0] > 0 else d                          # negativo = lado da luz (cima/esquerda)
    larg = np.interp(p, [0, 3, 5, pa - 3, pa], [1.4, 3.2, meia, meia, meia - 2])
    m = (p >= 0) & (p < pa) & (np.abs(d) < larg) & ~((p > pa - 5) & (d * lasca > meia - 2.4 - (p - pa + 5) * .5))
    n = 4 + (d < -larg + 1.4) - (d > larg - 1.5) - ((np.abs(d - .8) < .55) & (p > pa * .62)) * 1 - (ruido(xx, yy, 2) > .36)
    if chata:
        larg = np.interp(p, [0, 4, pa], [1.4, meia, meia + .6])
        canto = (p > pa - 1.5) & (np.abs(d) > larg - 1.2)
        m = (p >= 0) & (p < pa) & (np.abs(d) < larg) & ~canto
        espinha = (np.abs(d) < 1.1) & (p < pa * .6)
        n = 4 + (d < -larg + 1.3) - (d > larg - 1.4) + espinha * (d < 0) - espinha * (d >= 0) - (p > pa - 1.6)
    grava(T, 0, 0, xx, yy, m, cor, n.astype(int))


def sombra_atras(T, dx=2, dy=1, a=90):
    """sombra na parede: a silhueta deslocada"""
    m = T[..., 3] > 0
    s = np.roll(np.roll(m, dx, 1), dy, 0) | np.roll(m, 1, 1)
    T[s & ~m] = (*V.SOMBRA[:3], a)


def muda(T, torta=False):
    """a copa da mudinha de Plants.png, menor, em cima do caule dela; torta = as linhas escorregam para o lado, cada vez mais"""
    yy, xx = np.mgrid[-4:5, -11:12]                                       # cova de terra revolvida
    e = (xx / 9.) ** 2 + (yy / 3.8) ** 2 + ruido(xx, yy, 2) * .35
    grava(T, 0, 0, xx, yy, e <= 1, "terra", (2 - (yy > 1) + (yy < -1) + (ruido(xx, yy, 2) > .25) - (ruido(xx + 9, yy, 2) > .36)).astype(int))
    contato(T, 2, 3)
    f = V.corta("plantas", *MUDA)
    ys, xs = np.nonzero(f[..., 3])
    copa = M.encolhe(f[ys.min():ys.min() + 36, xs.min():xs.max() + 1], 20)
    alto = 10
    lado = (lambda h: 15 * (h / 29.) ** 1.5) if torta else (lambda h: 0)
    for h in range(0, alto + 7):                                          # caule
        x = int(round(lado(h)))
        for k, n in ((0, 3), (1, 1)):
            T[M.OY - h, M.OX + x + k] = (*RAMPAS["casca"][n], 255)
    H, L = copa.shape[:2]
    for b in range(H):
        h = alto + H - 1 - b
        x = int(round(lado(h)))
        for a in range(L):
            if copa[b, a, 3] > 128:
                d = int(round((a - L / 2) * .45)) if torta else 0         # a copa pende para o lado do tombo
                T[M.OY - h + d, M.OX + x + a - L // 2 + 1] = (*copa[b, a, :3], 255)
    for _ in range(2 * torta):                                            # a inclinação abre furos: fecha com a folha vizinha
        m = T[..., 3] == 255
        furo = ~m & (sum(np.roll(m, k, e).astype(int) for k in (1, -1) for e in (0, 1)) >= 3)
        furo[M.OY - alto + 2:] = False
        T[furo] = np.where(np.roll(m, 1, 1)[furo][:, None], np.roll(T, 1, 1)[furo], np.roll(T, -1, 1)[furo])


def fio(T, pontos, cor="corda_laco"):
    """corda fina torcida: dois px, um claro e um escuro que se revezam a cada volta"""
    c = M.curva(pontos, .25)
    corre = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
    for (x, y), s in zip(c, corre):
        X, Y, v = M.OX + int(round(x)), M.OY + int(round(y)), int(s / 1.6) % 2
        T[Y + 1, X] = (*RAMPAS[cor][1 + v], 255)
    for (x, y), s in zip(c, corre):
        X, Y, v = M.OX + int(round(x)), M.OY + int(round(y)), int(s / 1.6) % 2
        T[Y, X] = (*RAMPAS[cor][4 - v], 255)


def laco(T):
    a = np.linspace(0, 2 * np.pi, 15)
    fio(T, [[-2 + 14 * np.cos(t), 6.5 * np.sin(t)] for t in a])
    trave(T, (29, 3), (30, -10), 4, "casca", 3)                       # estaca fincada, cortada na ponta, com o entalhe do gatilho
    K.ponto(T, 28, -11, "gravetos", 5), K.ponto(T, 29, -11, "gravetos", 5)
    trave(T, (23, -7), (30, -8), 2, "gravetos", 4)
    fio(T, [[13, 0], [18, -1.5], [24, -5.5]])
    for y in (-6, -4):                                                    # voltas da corda na estaca
        fio(T, [[28, y], [31, y]])
    for x, y, n in ((11, -2, 4), (12, -2, 5), (13, -2, 4), (11, -1, 3), (12, -1, 4), (13, -1, 3), (14, -1, 2), (11, 0, 4), (12, 0, 3), (13, 0, 2), (12, 1, 2), (13, 1, 1), (11, 2, 3), (10, 3, 2)):
        K.ponto(T, x, y, "corda_laco", n)                                 # o nó corrediço e a pontinha solta


# ─── encosta queimada (Brisa) ────────────────────────────────────────────────
RAMPAS["carvao"] = [(27, 24, 30), (39, 35, 41), (54, 48, 53), (74, 67, 68), (102, 94, 90), (138, 130, 120)]     # madeira que queimou
RAMPAS["queimada"] = [(58, 51, 51), (78, 69, 64), (93, 83, 74), (108, 98, 85), (126, 116, 101), (143, 134, 118)]  # chão: carvão lavado até cinza velha


def encosta(T):
    import pontos
    from ruinas import macio
    from terra_gasta import terra_gasta
    H, W = 136, 204
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    bola = lambda x, y, a, b: 1 - np.hypot((xx - x) / a, (yy - y) / b)
    f = np.clip(.42 + 1.1 * np.maximum(np.maximum(bola(86, 74, 74, 46), bola(132, 58, 58, 40)), bola(60, 54, 44, 32)), 0, 1)
    guarda = pontos.TERRA["meadow"]                                       # a mesma terra gasta do jogo, com a cor do que queimou
    pontos.TERRA["meadow"] = ["%02x%02x%02x" % RAMPAS["queimada"][k] for k in (0, 1, 2, 3)]
    try:
        g = terra_gasta(f, "meadow", 12, [(84, 72, 26), (136, 58, 20)])
    finally:
        pontos.TERRA["meadow"] = guarda
    r = np.random.default_rng(5)
    chao = (g[..., 3] > 0) & (g[..., 1].astype(int) - g[..., 0] < 3)
    n = lambda k: macio(r, (H, W), k) - .5
    larga, fina = n(13), n(4)
    for m, k in ((larga + fina * .8 < -.17, 1), (larga + fina * .9 < -.27, 0), (larga + fina * 1.3 + r.random((H, W)) * .16 > .30, 4), (larga + fina * 1.3 + r.random((H, W)) * .2 > .46, 5)):
        m = m & chao & (f > .55)
        g[m, :3] = RAMPAS["queimada"][k]
    alto = chao & (r.random((H, W)) < .012)                                # lascas de carvão, com a luz em cima
    g[alto, :3] = RAMPAS["carvao"][0]
    g[np.roll(alto, -1, 0) & chao, :3] = RAMPAS["queimada"][4]
    sobe = np.repeat(r.integers(0, 6, W // 2 + 1), 2)[:W]                 # beirada: o escuro rareia por cima da grama, em pontas de capim
    ruim = n(12) * .9 + n(4) * .7
    ruim = ruim[np.clip(yy.astype(int) + sobe, 0, H - 1), xx.astype(int)]
    for corte, a in ((.30, 40), (.44, 38)):
        fora = (g[..., 3] < 255) & (f > .14) & (f * .9 + ruim > corte)
        g[fora] = (*RAMPAS["queimada"][0], a + (g[fora][:, 3].max(initial=0) if corte > .4 else 0))
    M.cola(T, g, -W // 2, -H // 2)
    for a, b, l in (((-44, 16), (-28, 11), 3), ((-34, 9), (-31, 15), 2), ((34, 20), (47, 23), 2), ((6, -26), (20, -30), 3), ((14, -28), (17, -23), 2)):
        U = np.zeros_like(T)                                              # galhos que caíram e ficaram
        trave(U, a, b, l, "carvao", 2), contato(U, 1, 1, 80)
        v = U[..., 3] > 0
        T[v] = np.where(U[v][:, 3:] == 255, U[v], np.c_[(T[v][:, :3] * .72).astype(np.uint8), T[v][:, 3:]])


def queima(im, limites=(44, 58, 74, 92, 118)):
    """madeira do jogo lida em carvão: o mesmo desenho, com a cinza onde batia a luz; a folha do pé vira capim novo"""
    A = im[..., :3].astype(int)
    v = im[..., 3] > 0
    folha = v & (A[..., 1] >= A[..., 0])
    k = np.searchsorted(limites, A @ np.array([.3, .59, .11]))
    out = im.copy()
    out[v, :3] = np.array(RAMPAS["carvao"])[np.clip(k, 0, 5)][v]
    return out, folha


def madeira_queimada(T, vid, alto, semente):
    """o pé e o tronco da árvore do jogo, partido na altura `alto`, com a ponta em lascas"""
    import queda_arvore as Q
    c = Q.corte(vid)
    a = c["cai"].copy()
    a[~c["madeira"]] = 0
    t = c["toco"]
    v = t[..., 3] > 0
    a[:t.shape[0]][v] = t[v]
    a[a[..., 3] < 200] = 0
    bx, by = c["base"]
    H, W = a.shape[:2]
    q, folha = queima(a)
    for x in range(W):                                                    # lasca alta num lado, baixa no outro
        corte = alto + int(round(5 * ruido(x // 2, semente, 1) + 9 * ruido(x // 5, semente + 9, 1)))
        fim = max(0, by - corte)
        q[:fim, x] = 0
    from scipy import ndimage as nd
    rot, _ = nd.label(q[..., 3] > 0, np.ones((3, 3)))
    tam = np.bincount(rot.ravel())
    tam[0] = 0
    q[rot != tam.argmax()] = 0
    topo = (q[..., 3] > 0) & ~np.roll(q[..., 3] > 0, 1, 0)
    topo &= np.mgrid[:H, :W][0] < by - alto + 12
    q[topo, :3] = RAMPAS["carvao"][5]                                     # cinza na quina partida
    q[np.roll(topo, 1, 0) & (q[..., 3] > 0), :3] = RAMPAS["carvao"][3]
    f = folha & (q[..., 3] > 0)
    f[:by - 9] = False
    q[f, :3] = np.array(RAMPAS["capim"])[np.clip(q[f][:, :1].astype(int).ravel() // 30, 0, 2)]
    M.cola(T, q, -bx, -by)


def toco_q(T):
    import queda_arvore as Q
    c = Q.corte("green_tree1")
    im, (bx, by) = Q.toco(c, 1)
    im[im[..., 3] < 200] = 0
    q, folha = queima(im)
    yy, xx = np.mgrid[:im.shape[0], :im.shape[1]]
    cx, cy = c["x0"] + 4 + c["w"] / 2, c["y"] + 4.5
    e = ((xx + .5 - cx) / (c["w"] / 2)) ** 2 + ((yy + .5 - cy) / (c["w"] * .23)) ** 2
    q[e <= 1, :3] = RAMPAS["carvao"][4]                                   # a boca: beirada de cinza, oca e preta no meio
    q[(e <= 1) & (yy < cy - 1.5), :3] = RAMPAS["carvao"][5]
    q[e <= .5, :3] = RAMPAS["carvao"][0]
    q[(e <= .5) & (yy > cy + .6), :3] = RAMPAS["carvao"][2]
    f = folha & (yy > by - 5) & (e > 1)
    q[f, :3] = np.array(RAMPAS["capim"])[np.clip(im[f][:, 1].astype(int) // 45 - 1, 0, 2)]
    M.cola(T, q, -bx, -by)


def tora_q(T):
    raiz(T, [[8, -7, 2.4], [13, -13, 2], [20, -17, 1.1]], "casca", "carvao", 2)
    raiz(T, [[-25, -3, 5.6], [-8, -4.5, 5.4], [10, -5, 4.8], [25, -3.5, 3.2], [32, -3, 1]], "casca", "carvao", 2)
    yy, xx = np.mgrid[-14:6, -36:-16]                                     # a ponta serrada pelo fogo: cinza em volta, oca
    e = ((xx + 25.5) / 3.6) ** 2 + ((yy + 3) / 5.8) ** 2
    grava(T, 0, 0, xx, yy, e <= 1, "carvao", np.where(e > .55, 4 + (yy < -4), 0 + (yy > 0) * 2))
    for x, n in ((-14, 5), (-13, 5), (-12, 4), (-3, 5), (-2, 4), (6, 5), (7, 5)):
        K.ponto(T, x, -9, "carvao", n)


# ─── guilda de Tharion ───────────────────────────────────────────────────────

def rede_chao(T):
    """malha deitada: os nós de um losango em (u, v), amarrotados; três rasgos; a beira grossa com as boias"""
    nu, nv, r = 27, 13, np.random.default_rng(3)
    def lugar(u, v):
        x = (u - nu / 2) * 2.9 + 3.2 * np.sin(v * .55 + 1) + 2.0 * np.sin(u * .5 + v * .3)
        y = (v - nv / 2) * 2.5 + 2.6 * np.sin(u * .33 + .6) + 1.5 * np.sin(u * .9 + v * .5)
        return x * (1 - .012 * v), y
    furo = lambda u, v: ((u - 8) / 3.4) ** 2 + ((v - 8.5) / 2.6) ** 2 < 1 or ((u - 19) / 2.5) ** 2 + ((v - 11) / 3.6) ** 2 < 1 or (u > 23 and v > 8 - (u - 23))
    linhas = []
    for u in range(nu):
        for v in range(nv):
            if (u + v) % 2 or furo(u, v):
                continue
            for du in (-1, 1):
                if 0 <= u + du < nu and v + 1 < nv:
                    b = lugar(u + du, v + 1) if not furo(u + du, v + 1) else None
                    a = lugar(u, v)
                    if b is None:                                         # fio solto na boca do rasgo
                        b = (a[0] + du * 1.5 + r.uniform(-1, 1), a[1] + r.uniform(1, 3))
                    linhas.append((a, b, du))
    def risca(a, b, cor, n, desce=0):
        k = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
        for t in np.linspace(0, 1, k + 1):
            X, Y = int(round(a[0] + (b[0] - a[0]) * t)), int(round(a[1] + (b[1] - a[1]) * t)) + desce
            if cor is None:
                if T[M.OY + Y, M.OX + X, 3] == 0:
                    T[M.OY + Y, M.OX + X] = (*V.SOMBRA[:3], 105)
            else:
                K.ponto(T, X, Y, cor, n)
    for a, b, du in linhas:
        risca(a, b, None, 0, 1)
    for a, b, du in linhas:
        risca(a, b, "corda_laco", 4 if du > 0 else 3)
    beira = [lugar(u, 0) for u in np.arange(0, nu - .9, .5)]
    U = np.zeros_like(T)
    fio(U, [[x, y] for x, y in beira] + [[43, -19], [48, -14], [45, -10]]), contato(U, 1, 1, 105)
    m = (U[..., 3] == 255) | ((U[..., 3] > 0) & (T[..., 3] == 0))
    T[m] = U[m]
    for k in range(2, len(beira), 7):                                     # boias de cortiça
        x, y = (int(round(q)) for q in beira[k])
        for j, l in enumerate(("454.", "4443", "3332", ".22.")):
            for i, q in enumerate(l):
                if q != ".":
                    K.ponto(T, x - 1 + i, y - 2 + j, "carapaca", int(q))
        for i in range(4):
            if T[M.OY + y + 2, M.OX + x + i, 3] < 255:
                T[M.OY + y + 2, M.OX + x + i] = (*V.SOMBRA[:3], 115)
    PLACA = ("..3443.3.", ".35665443", "345665432", "35544o432", "344oo4321", ".33o43321", "..232221.", "...11.1..")      # roída em volta; o = ferrugem
    for j, l in enumerate(PLACA):
        for i, q in enumerate(l):
            if q != ".":
                K.ponto(T, 3 + i, -2 + j, "oxido" if q == "o" else "chapa", 3 if q == "o" else min(int(q), 5))
    for x, y, c in ((6, -1, (238, 242, 246)), (7, -1, (238, 242, 246)), (6, 0, (238, 242, 246)), (7, 0, (214, 222, 230)), (5, 0, (214, 222, 230)), (6, 1, (186, 196, 210))):
        T[M.OY + y, M.OX + x] = (*c, 255)                                 # o brilho
    for a, b in (((1, 1), (6, 6)), ((12, -2), (8, 5))):                   # a malha passa por cima e a segura
        risca(a, b, "corda_laco", 3)
    for i in range(3, 12):
        q = T[M.OY + 6, M.OX + i]
        if q[3] < 255:
            T[M.OY + 6, M.OX + i] = (*V.SOMBRA[:3], 120)


def placa_g(T):
    M.placa(T, (0, 0), "icons/peixe")
    M.muro(T, 3, 25, 8, 30, "tabua", "madeira_escura", 3, borda=1)
    for y in (9, 27):                                                     # cintas de ferro com cravos
        M.muro(T, 1, 27, y, y + 3, "metal", "chapa", 2, borda=1)
        for x in (3, 13, 24):
            K.ponto(T, x, y + 1, "chapa", 5)
    # um quadrinho claro com dois nomes em traço, e o talho da faca atravessando o de baixo
    M.muro(T, 6, 22, 13, 26, "liso", "madeira", 4, borda=1)
    for y, tr in ((16, (8, 9, 10, 12, 13, 15, 16, 17, 19)), (21, (8, 9, 11, 12, 13, 15, 16, 18, 19))):
        for i, x in enumerate(tr):
            K.ponto(T, x, y - (i % 3 == 1), "viga_escura", 0), K.ponto(T, x, y + 1 - (i % 3 == 1), "viga_escura", 1)
    for x in range(5, 24):
        y = int(round(23.5 - (x - 5) * .28))
        K.ponto(T, x, y, "viga_escura", 0), K.ponto(T, x, y + 1, "cal", 3)


def quadro(T):
    L, A = 54, 38
    M.muro(T, -L // 2, L // 2, -A, 0, "tabua", "madeira", 2, borda=1)     # moldura
    M.muro(T, -L // 2 + 3, L // 2 - 3, -A + 3, -3, "liso", "viga_escura", 1, borda=0)
    yy, xx = np.mgrid[-A + 3:-3, -L // 2 + 3:L // 2 - 3]
    fila = (yy + A - 3) // 8                                              # quatro tábuas deitadas
    n = 1 + ((yy + A - 3) % 8 == 0) - ((yy + A - 3) % 8 == 7) + (ruido(xx // 7 + fila * 9, yy, 1) > .36) * 1
    grava(T, 0, 0, xx, yy, xx < 99, "viga_escura", n)
    for X in range(-L // 2 + 3, L // 2 - 3):                              # a moldura de cima faz sombra na tábua
        K.ponto(T, X, -A + 3, "viga_escura", 0)
    for x, y in ((-26, -37), (24, -37), (-26, -3), (24, -3)):             # cantoneiras
        for i, j, q in ((0, 0, 5), (1, 0, 4), (0, 1, 3), (1, 1, 2)):
            K.ponto(T, x + i, y + j, "chapa", q)
    r = np.random.default_rng(11)
    giz = [(196, 190, 176), (164, 156, 146)]
    def nome(x, y, comp, fraco=0):
        """letra corrida que não se lê: sobe e desce, com vãos"""
        v, k, ult = 0, 0, -9
        while k < comp:
            if r.random() < .16 and 2 < k < comp - 2:
                k += 2
            v = int(np.clip(v + r.integers(-1, 2), -1, 1))
            T[M.OY + y + v, M.OX + x + k] = (*giz[fraco], 255)
            if k - ult > 2 and (k in (0, comp // 2) or r.random() < .3):                   # haste
                for h in (1, 2):
                    T[M.OY + y + v - h, M.OX + x + k] = (*giz[fraco], 255)
                ult = k
            k += 1
    def faca(x, y, comp, cai):
        for k in range(comp):
            Y = y + int(round(cai * k / comp))
            K.ponto(T, x + k, Y, "madeira", 5 if 1 < k < comp - 2 else 4), K.ponto(T, x + k, Y + 1, "viga_escura", 0)
    for x, y, c, f in ((-21, -30, 16, 0), (-21, -24, 12, 1), (-21, -18, 17, 0), (-21, -12, 14, 0), (-21, -6, 11, 1), (1, -18, 15, 0), (1, -12, 18, 1), (1, -6, 13, 0), (1, -24, 8, 0)):
        nome(x, y, c, f)
    faca(-23, -24, 17, -2), faca(-23, -12, 19, -2), faca(-22, -14, 15, 3), faca(-1, -13, 22, 1)
    papel = ["4444444444444", "4555555555553", "4522525225253", "4555555555553", "4525225225553", "4555555555553", "4522522525253", "4555555555553", "4525252255533", "4555555555332", ".455555553320", "..4444433220."]
    for j, l in enumerate(papel):                                         # papel preso por um prego, com a ponta virada
        for i, q in enumerate(l):
            X, Y = 11 + i + (j > 7), -36 + j + (i > 6)
            if q != ".":
                K.ponto(T, X, Y, "osso", int(q))
    for i in range(1, 15):
        q = T[M.OY - 23, M.OX + 11 + i]
        q[:3] = (q[:3] * .6).astype(np.uint8)
    for x, y, q in ((17, -35, 5), (18, -35, 3), (17, -34, 2), (18, -34, 1)):
        K.ponto(T, x, y, "chapa", q)


def fiapo(T):
    raiz(T, [[0, 1, 2.4], [-1, -8, 1.9], [3, -17, 1.6], [7, -27, 1.1]], "casca", "casca", 3)
    raiz(T, [[0, -9, 1.5], [-6, -15, 1.3], [-10, -23, 1.1]], "casca", "casca", 3)
    def ramo():
        trave(T, (2, -14), (13, -20), 2, "casca", 3), trave(T, (12, -20), (18, -21), 1, "casca", 3)
    ramo()
    pano = ["..44....", ".4554...", "455543..", "4555433.", ".4554432", ".4r54332", "..rr5432", "..4r4432", "...55432", "...45332", "....5432", "....4.32", "....4..2", ".......2"]
    for j, l in enumerate(pano):                                          # tira do saco: presa na ponta, pendurada; r = pedaço do selo da torre
        for i, q in enumerate(l):
            if q != ".":
                cor = (126, 72, 60) if q == "r" else PANO[int(q) - 2]
                T[M.OY - 21 + j, M.OX + 9 + i + (j > 8)] = (*cor, 255)
    for x, y in ((10, -17), (11, -18), (12, -18), (13, -19)):                # o ramo fura o pano: é ele que segura
        K.ponto(T, x, y, "casca", 3), K.ponto(T, x, y + 1, "casca", 1)


PANO = [(143, 134, 104), (160, 144, 114), (189, 177, 138), (206, 194, 156)]      # o reboco dos sacos (mina_lago_sacos)
MUDA = (793, 926, 826, 974)
V.FONTES.setdefault("plantas", "images/pack/Plants.png")


def pecas():
    def f_cesto(T):
        cesto(T), M.assenta(T, casa("cesto", 24, 9), CHAO["brasa"])

    def f_barco(molhado):
        def d(T):
            barco(T, molhado), M.assenta(T, casa("barco", 76, 14), CHAO["mare"])
        return d

    def f_enc(T):
        remo(T, (-3, 0), (2, -46), pa=20, meia=4.2), sombra_atras(T, 3, 1)
        tufos(T, [(-5, 2, 1, 6), (1, 2, 8, 5)], "junco")

    def f_chao(T):
        for a, b, l in (((26, -11), (-25, -5), 1), ((-27, 1), (25, 8), -1)):
            U = np.zeros_like(T)
            remo(U, a, b, lasca=l, pa=21, meia=4.6, chata=True), contato(U, 2, 2)
            m = (U[..., 3] > 0) & ~((U[..., 3] < 255) & (T[..., 3] == 255))
            T[m] = U[m]
        tufos(T, [(-8, 7, 2, 6), (13, -7, 8, 6)], "mata")

    def f_muda(torta):
        def d(T):
            muda(T, torta)
            tufos(T, [(-8, 3, 1, 5), (8, 4, 8, 6)], "capim")
        return d

    def f_laco(T):
        laco(T), contato(T, 2, 2, 110)
        tufos(T, [(-13, 6, 1, 6), (-4, -4, 9, 5), (5, 8, 8, 6), (26, 4, 8, 5), (33, 4, 2, 6)], "capim")

    def f_big(T):
        bigorna(T)

    def f_toco(d, lista):
        def g(T):
            d(T), contato(T, 3, 5, 110), tufos(T, lista, "capim")
        return g

    def f_tronco(T):
        madeira_queimada(T, "green_tree1", 52, 4)

    def f_rede(T):
        rede_chao(T), tufos(T, [(-36, 9, 1, 6), (-14, 12, 8, 6), (22, 13, 2, 7), (-30, -12, 9, 5)], "capim")

    def f_placa(T):
        placa_g(T), sombra_atras(T, 3, 2, 80)

    def f_quadro(T):
        quadro(T), sombra_atras(T, 2, 2, 95)

    def f_fiapo(T):
        fiapo(T), contato(T, 2, 4, 100), tufos(T, [(-5, 2, 1, 6), (4, 3, 8, 7)], "capim")
    guilda = {"encosta_queimada": (encosta, [0, 0]), "toco_queimado": (f_toco(toco_q, [(-13, 3, 1, 6), (12, 3, 8, 5)]), [26, 10]), "tronco_queimado": (f_toco(f_tronco, [(-9, 3, 8, 6), (10, 2, 2, 5)]), [18, 8]),
              "tora_queimada": (f_toco(tora_q, [(-18, 5, 2, 6), (4, 5, 8, 7), (22, 3, 1, 5)]), [58, 8]), "rede_rasgada": (f_rede, [0, 0]), "placa_guilda": (f_placa, [0, 0]), "quadro_nomes": (f_quadro, [0, 0]), "fiapo_saco": (f_fiapo, [6, 4])}
    return {**guilda, "cesto_peixes": (f_cesto, [24, 9]), "bigorna_antiga": (f_big, [78, 34]), "barco_seco": (f_barco(False), [76, 14]), "barco_molhado": (f_barco(True), [76, 14]),
            "remo_encostado": (f_enc, [8, 4]), "remos_chao": (f_chao, [0, 0]), "muda_reta": (f_muda(False), [6, 4]), "muda_torta": (f_muda(True), [6, 4]), "laco": (f_laco, [0, 0])}


def casa(id, larg, fundo):
    return {"id": id, "foot": [larg, fundo], "door": [-999, 0]}


def main(prancha=None):
    os.makedirs(SAIDA, exist_ok=True)
    dados = {}
    for id, (desenha, foot) in pecas().items():
        T = V.novo(M.LADO, M.LADO)
        desenha(T)
        ys, xs = np.nonzero(T[..., 3])
        x0, y0 = xs.min(), ys.min()
        V.Image.fromarray(T[y0:ys.max() + 1, x0:xs.max() + 1]).save(os.path.join(SAIDA, id + ".png"))
        dados[id] = {"base": [int(M.OX - x0), int(M.OY - y0)], "foot": foot}
    json.dump(dados, open(os.path.join(SAIDA, "pecas.json"), "w"), indent=1)
    if prancha:
        import pecas_comecos_previa
        pecas_comecos_previa.main(prancha)


if __name__ == "__main__":
    main(*sys.argv[1:2])
