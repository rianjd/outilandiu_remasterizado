#!/usr/bin/env python3
"""Efeitos dos especiais, esculpidos com o mesmo motor e as mesmas cores dos bichos.

Cada efeito devolve [(duração em quadros, imagem)], com o chão em (OX, OY). `volta` = quadros que repetem enquanto dura.
Uso: python tools/sprites/monstros_fx.py <pasta>
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image

import monstros as M
from monstros_motor import Bicho

W, H, OX, OY = 96, 80, 48, 54
sen, cos = math.sin, math.cos
BRASEIRO = ((96, 62, 60), (68, 44, 50), (48, 32, 42), (36, 26, 36))


def tela():
    b = Bicho("down", 0.6, W, H, OX, OY)
    b.macio = {}
    return b


def lingua(b, x, z, alto, larg, mat, nome, t, h0=0.0, tomba=0.0):
    """Língua de fogo: base larga e calma, ponta que torce."""
    v = 0.9 * sen(t * 2 * math.pi + x)
    b.cadeia([(x, z, h0, larg), (x + tomba * 0.4 + v * 0.4, z, h0 + alto * 0.45, larg * 0.72), (x + tomba + v, z, h0 + alto, 0.35)], mat, nome)


def brasa():
    """Rastro da salamandra: o chão pega fogo, arde e esfria até virar mancha de cinza."""
    rng, out = random.Random(4), []
    carvao = [(rng.uniform(-7, 7), rng.uniform(-5, 5), rng.uniform(1.4, 2.6)) for _ in range(9)]
    for k in range(12):
        b, t = tela(), k / 6
        vivo = 1.0 if k < 8 else 1 - (k - 7) / 4.5                            # 0-1 acende, 2-7 arde (volta), 8-11 esfria
        nasce = (0.5, 0.85)[k] if k < 2 else 1
        for i, (x, z, e) in enumerate(carvao):
            e *= nasce * (1 if k < 9 else 0.82 if k < 11 else 0.6)
            aceso = (i * 0.37 + 0.15 * sen(2 * math.pi * t + i)) % 1 < 0.62 * vivo
            b.massa((x, z, 0.2), (e, e, 0.9), M.L_FOGO if aceso else BRASEIRO, f"c{i % 3}")
        for i, (x, z, a) in enumerate(((-4.5, 1, 8), (0.5, -2, 12), (4.5, 1.5, 9), (-1, 3.5, 7))):
            a *= nasce * vivo * (1 + 0.28 * sen(2 * math.pi * t + i * 2.1))
            if a > 2.5:
                lingua(b, x, z, a, 1.9 * (0.6 + 0.4 * vivo), M.CHAMA, f"f{i}", t + i * 0.3)
                b.cadeia([(x, z + 0.5, 0.6, 1.0), (x + 0.3, z + 0.5, a * 0.4, 0.5)], M.L_FOGO, f"m{i}", b=1)
        out.append((1, b))
    return out, (2, 7), 10


def fatuo():
    """O que o sapo cospe: bola de fogo-fátuo com a cauda para cima, sempre mexendo. Quica no chão."""
    out = []
    for k in range(6):
        b, t = tela(), k / 6
        e = 1 + 0.10 * sen(2 * math.pi * t)
        b.massa((0, 0, 7), (4.6 * e, 4.6, 4.4 / e), M.L_FATUO, "bola")
        for i, x in enumerate((-2.4, 0.2, 2.6)):
            lingua(b, x, 0, (5, 9, 6)[i] * (1 + 0.3 * sen(2 * math.pi * t + i * 2.2)), 1.9, M.L_FATUO, "bola", t + i * 0.33, 8.0, x * 0.4)
        b.px((1.5, 5, 7), M.PRETO, 1, folga=20)                                # dois vãos escuros: quase uma cara
        b.px((-1.5, 5, 7), M.PRETO, 1, folga=20)
        out.append((1, b))
    return out, (0, 5), 12


def fatuo_estoura():
    """Bate e se parte em fogos menores que se arrastam pelo chão (o alvo fica lento)."""
    out = []
    for k in range(7):
        b, t = tela(), k / 7.5
        r = 13 * (1 - (1 - t) ** 2.2)
        n = 7
        if k == 0:
            b.massa((0, 0, 4), (8, 6, 6.5), M.L_FATUO, "clarao")
        for i in range(n):
            a = 2 * math.pi * i / n + 0.3
            e = (2.6 + (i % 3) * 0.5) * (1 - t) ** 0.6 * (0.8 if k == 0 else 1)
            if e < 0.5:
                continue
            x, z, h = cos(a) * r, sen(a) * r, 5.0 * sen(math.pi * min(1, t * 1.6)) * (1 if i % 2 else 0.6)
            b.massa((x, z, h + e), (e, e, e), M.L_FATUO, f"g{i}")
            lingua(b, x, z, e * 2.3, e * 0.8, M.L_FATUO, f"g{i}", t + i * 0.2, h + e, cos(a) * -2)
        out.append((1, b))
    return out, None, 14



def cristal(var=0):
    """Cristal que o urso arranca do chão: a terra racha acesa, a lança passa do ponto, segura, apaga e se esfarela."""
    rng = random.Random(11 + var)
    lancas = [(0, 0, 1.0, 21, 3.4)] + [(rng.choice((-1, 1)) * rng.uniform(3.5, 5.5), rng.uniform(-2, 3), 1, rng.uniform(9, 14), rng.uniform(2.0, 2.7)) for _ in range(3)]
    out = []
    #        racha  sobe   passa  assenta segura segura apaga  racha  cai    pó
    fases = ((0.0, 1), (0.6, 1), (1.18, 1), (1.0, 1), (1.0, 1), (1.0, 0.6), (0.98, 0), (0.70, 0), (0.38, 0), (0.0, 0))
    for k, (g, luz) in enumerate(fases):
        b = tela()
        mat = M.L_CRISTAL_CHEIO if luz == 1 else M.CRISTAL if luz else M.tons(M.CRISTAL, M.MORTO, 0.55)
        for i, (x, z, _, alto, e) in enumerate(lancas):
            d = 0.16 * (1 if x > 0 else -1 if x else (0.4 if var else -0.4))
            if g:
                b.osso((x, z, -1), (x + alto * g * d * (1.6 if i else 0.5), z, alto * g), e * (0.7 + 0.3 * min(1, g)), 0.45, mat, f"l{i}")
                b.macio[f"l{i}"] = 0
        for i in range(7):                                                   # torrões e lascas em volta
            a = 2 * math.pi * i / 7 + var
            r = 6.5 + (i % 3) * 1.4 + (0 if k < 7 else (k - 6) * 1.2)
            e = (1.6 if i % 2 else 1.2) * (0.7 if k == 0 else 1 if k < 8 else 0.75 if k == 8 else 0.55)
            b.massa((cos(a) * r, sen(a) * r * 0.8, 0.3 + (3.0 if k == 1 else 1.5 if k == 2 else 0) * (i % 2)), (e, e, e * 0.8), M.MORTO if k > 6 and i % 2 else BRASEIRO, f"t{i % 3}")
        if k == 0:
            b.linha([(-7, 1, 0.4), (-3, -1, 0.4), (0, 1, 0.4), (4, -1, 0.4), (7, 1, 0.4)], M.L_CRISTAL, 0, folga=20)
        out.append(((1, 0.7, 1, 1.2, 3, 2, 1.4, 1, 1, 1.4)[k], b))
    return out, None, 12


def ferroada():
    """O ferrão crava: estrela de luz no chão, fagulhas que saltam e a areia vira vidro quente que esfria."""
    out = []
    for k in range(8):
        b, t = tela(), k / 7
        poca = (0.5, 1, 1, 0.95, 0.9, 0.85, 0.75, 0.6)[k]
        b.massa((0, 0, 0.1), (8.5 * poca, 7.0 * poca, 0.7), M.L_BRASA if k < 3 else M.L_FOGO if k < 5 else BRASEIRO, "poca")
        if k in (5, 6):
            b.massa((0.5, 0.5, 0.2), (4.0 - (k - 5) * 1.6, 3.2 - (k - 5) * 1.3, 0.9), M.L_FOGO, "miolo")
        if k < 3:                                                            # um quadro de estrela, dois de labareda
            for i in range(8):
                a = 2 * math.pi * i / 8 + (0.2 if k else 0)
                r = ((13, 9)[i % 2] if k == 0 else (9, 12)[i % 2] * (1 - k * 0.15))
                b.osso((cos(a) * 2, sen(a) * 2, 1.5), (cos(a) * r, sen(a) * r * 0.8, 1.5 + (5 + i % 3 * 2) * k), 1.9 - k * 0.4, 0.35, M.L_BRASA, f"r{i}")
        for i in range(9):                                                   # fagulhas com peso
            a, v, sobe = 2 * math.pi * i / 9, 13 + i % 4 * 3, 24 + i % 3 * 8
            h = 1 + sobe * t - 34 * t * t
            if 0 < k < 7 and h > 0:
                b.px((cos(a) * v * t + 0.5, sen(a) * v * t, h), M.L_BRASA if k < 4 else M.L_FOGO, 0 if k < 4 else 1, folga=30)
        out.append(((0.8, 1, 1, 1, 1.4, 1.8, 2, 2)[k], b))
    return out, None, 14


def casulo():
    """O fio da aranha no alvo: dá a volta de baixo para cima, aperta, a luz corre enquanto prende (volta) e arrebenta."""
    out = []
    voltas = ((2.5, 6.6, 1.0), (5.5, 6.4, -1.6), (8.0, 6.2, 1.8), (11.5, 6.0, -1.8), (14.0, 5.8, 1.2))          # (altura, raio, inclinação); só a metade da frente aparece
    for k in range(12):
        b = tela()
        abre = 0 if k < 9 else k - 8                                         # 9-11: arrebenta, as pontas saltam e somem
        aperta = 1 + (0.35, 0.15)[k] if k < 2 else 1 + 0.04 * sen(math.pi * (k - 3) / 3)
        for i, (h, r, d) in enumerate(voltas[:(2, 4)[k] if k < 2 else 5]):
            r *= aperta + abre * 0.30
            arco = [(cos(math.pi * u) * r, sen(math.pi * u) * r * 0.55, h + d * cos(math.pi * u) - abre * abre * 0.6) for u in np.linspace(0.02, 0.98, 9)]
            for j in range(8):
                if not abre or (j + i) % 4 >= abre:
                    b.linha(arco[j:j + 2], M.L_OVO, 0 if not abre and (j + i * 3 - k * 2) % 12 < 3 else 1, folga=30)
        out.append(((0.7, 0.8, 1, 1, 1, 1, 1, 1, 1, 0.8, 0.8, 0.8)[k], b))
    return out, (3, 8), 12


def amarra():
    """Quatro fios retesados do casulo até o chão: nascem quando o arrasto acaba, tremem e arrebentam junto com ele."""
    out = []
    for k in range(8):
        b = tela()
        for i, (x, z, h) in enumerate(((18, 0, 8), (11, 9, 4), (-12, 8, 4), (-18, -1, 8))):
            de, ate_ = np.array((x * 0.42, z * 0.38, h)), np.array((x, z, 0.3))
            if k < 1:
                ate_ = de + (ate_ - de) * 0.55
            if k > 5:                                                        # rompe no meio: sobra a ponta no chão
                de = de + (ate_ - de) * (0.55 if k == 6 else 0.8)
            else:
                b.px(tuple(ate_ + (1 if x > 0 else -1, 0, 0)), M.L_OVO, 1, folga=30)
            b.linha([tuple(de), tuple(ate_)], M.L_OVO, 0 if (k + i) % 4 == 0 and 0 < k < 6 else 1, folga=30, inteira=True)
        out.append((1, b))
    return out, (2, 5), 12


def runa_estoura():
    """A runa do caranguejo estoura: um anel de luz corre pelo chão e empurra; os traços da runa voam para fora, viram e apagam."""
    out = []
    for k in range(9):
        b, t = tela(), (k + 1) / 9
        r = 42 * (1 - (1 - t) ** 2.4)
        g = 3.6 * (1 - t) ** 1.2                                             # a onda afina até sumir
        n = 34
        for i in range(n):
            a, a2 = math.tau * i / n, math.tau * (i + 1) / n
            if k > 4 and (i * 7 + 3) % 9 < (k - 4) * 2:                       # e se parte em pedaços
                continue
            e = max(0.45, g * (0.75 + 0.25 * (i % 2)))
            b.osso((cos(a) * r, sen(a) * r, 0.4 + e * 0.5), (cos(a2) * r, sen(a2) * r, 0.4 + e * 0.5), e, e, M.L_RUNA, f"anel{i % 2}")
        for i in range(8):                                                   # os traços: riscos curtos que sobem girando
            a = math.tau * i / 8 + 0.25
            d, h = r * (0.72 + 0.10 * (i % 3)), 5 + 26 * t - 25 * t * t + (i % 3) * 2
            c, giro_, l = np.array((cos(a) * d, sen(a) * d, h)), a + 5 * t + i, 2.6 * (1 - t) ** 0.7
            if 0 < k < 8 and l > 0.6:
                v = np.array((cos(giro_) * l, 0, sen(giro_) * l))
                b.linha([tuple(c - v), tuple(c + v)], M.L_RUNA, 0 if k < 5 else 1, folga=40, inteira=True)
                if i % 2:
                    b.linha([tuple(c), tuple(c + (-v[2] * 0.8, 0, v[0] * 0.8))], M.L_RUNA, 0 if k < 5 else 1, folga=40, inteira=True)
        out.append(((0.7, 0.8, 1, 1, 1, 1.1, 1.1, 1.2, 1.2)[k], b))
    return out, None, 18


def raizes(frente):
    """As raízes do jacaré no alvo: a terra racha, elas estouram para cima, passam do ponto, se curvam e apertam (volta); depois murcham para dentro do chão.
    frente = a metade que passa na frente do alvo; a outra se desenha atrás dele."""
    #        ângulo do pé, altura, grossura, para que lado a ponta enrosca, atraso do tremor: cada raiz é uma
    todas = [(0.05, 9, 1.4, 1, 0.1), (0.75, 13, 1.7, -1, 0.6), (1.45, 7, 1.2, 1, 0.3), (2.15, 9.5, 1.5, 1, 0.8), (2.95, 16, 1.9, -1, 0.0), (3.9, 18, 1.6, 1, 0.5), (4.7, 13, 1.3, -1, 0.2), (5.6, 20, 1.9, -1, 0.9)]
    out = []
    #        sobe  fecha
    fases = ((0.10, 0.0), (0.75, 0.0), (1.15, 0.15), (1.0, 0.85), (1.0, 1.0), (1.0, 1.06), (1.0, 1.0), (1.0, 0.94), (0.8, 0.9), (0.5, 0.8), (0.22, 0.6))
    for k, (g, fecha) in enumerate(fases):
        b = tela()
        for i, (a, alto, e, lado, fs) in enumerate(todas):
            x, z = cos(a) * 11.5, sen(a) * 7.5
            if (z > 0) != frente:
                continue
            h, treme = alto * g, 0.5 * sen(math.tau * (k / 5 + fs)) if 3 <= k < 8 else 0
            mat = M.RAIZ if k < 9 else M.tons(M.RAIZ, M.MORTO, 0.5)
            tx, tz = -sen(a) * lado, cos(a) * lado * 0.65                     # de lado, no rumo em que ela enrosca
            P = lambda perto, torce, alt, e: (x * perto + tx * torce + treme * alt, z * perto + tz * torce, h * alt, e)
            pts = [P(1.10, 0, -0.05, e * 1.2), P(1.22, -1.8, 0.30, e), P(1.05 - 0.15 * fecha, 0.8, 0.62, e * 0.85), P(0.95 - 0.40 * fecha, 3.5 * fecha, 0.95, e * 0.6), P(0.85 - 0.45 * fecha, 8.5 * fecha, 1.0 - 0.22 * fecha, e * 0.45), P(0.95 - 0.45 * fecha, 11 * fecha, 1.0 - 0.45 * fecha, 0.4)]
            if g > 0.2:
                b.cadeia(pts, mat, f"r{i}")
                b.macio[f"r{i}"] = 0.8
                b.cadeia([pts[2][:3] + (e * 0.6,), P(1.35, 2.5 * lado, 0.85, e * 0.4), P(1.45, 4.0 * lado, 1.10, 0.35)], mat, f"r{i}")      # um ramo solto para fora
                if 1 < k < 9:
                    for q, l in ((np.array(pts[3][:3]), 3.2 * lado), (np.array(P(1.45, 4.0 * lado, 1.10, 0)[:3]), 2.8 * (1 if x > 0 else -1)))[:1 + i % 2]:
                        b.plano([tuple(q), tuple(q + (l * 0.6, 1, 2.0)), tuple(q + (l, 1, 0.2)), tuple(q + (l * 0.5, 0, -1.0))], M.MUSGO, 0 if i % 2 else 1, f"f{i}", b=1)
            for j in range(3):                                               # torrões em volta do pé
                t = a + (j - 1) * 0.5
                d = 1.0 + 0.10 * j + (0.12 if k > 7 else 0)
                b.massa((cos(t) * 12.5 * d, sen(t) * 8.5 * d, 0.3 + (3.5 * (1 + j % 2) if k == 1 else 1.5 if k == 2 else 0)), (1.5, 1.4, 1.1), BRASEIRO, f"t{j}")
            if k < 3:
                b.linha([(x * 0.6, z * 0.6, 0.3), (x, z, 0.3), (x * 1.25, z * 1.3, 0.3)], M.L_OVO, 1, folga=20)
        out.append(((0.8, 0.8, 1, 1, 1, 1, 1, 1, 1.2, 1.2, 1.2)[k], b))
    return out, (4, 7), 14


def raiz_curta():
    """O caminho até o alvo: uma raiz pequena rompe a terra e torna a entrar."""
    out = []
    for k, g in enumerate((0.0, 0.7, 1.1, 1.0, 0.8, 0.4, 0.0)):
        b = tela()
        if g:
            b.cadeia([(-3.5, 0, -1, 1.8), (-2.0, 0, 6.5 * g, 1.5), (2.0, 0.5, 7.0 * g, 1.1), (4.5, 1, 1.5 * g, 0.6)], M.RAIZ, "r")
            b.cadeia([(1.5, 2, -1, 1.2), (0.5, 2.5, 4.5 * g, 0.9), (-2.0, 3, 6.0 * g, 0.5)], M.RAIZ, "s")
        else:
            b.linha([(-5, 1, 0.3), (-1, 0, 0.3), (2, 1, 0.3), (5, 0, 0.3)], M.L_OVO if k == 0 else BRASEIRO, 1, folga=20)
        for i in range(5):
            a = math.tau * i / 5
            b.massa((cos(a) * 5.5, sen(a) * 3.5, 0.3 + (3.0 * (i % 2 + 0.5) if k == 1 else 0)), (1.3, 1.2, 0.9), BRASEIRO, "t")
        out.append(((0.7, 0.8, 1, 1.2, 1.2, 1, 1.5)[k], b))
    return out, None, 14


def fio(im, a, c, t, folga=0.0):
    """O fio esticado de a (fiandeira) até c (alvo), 1 px com halo; `folga` = px de barriga; contas de luz correm para a aranha. O jogo desenha igual."""
    (xa, ya), (xc, yc) = a, c
    n = int(max(abs(xc - xa), abs(yc - ya), 1))
    nucleo, halo = {}, set()
    for i in range(n + 1):
        u = i / n
        x, y = int(math.floor(xa + (xc - xa) * u)), int(math.floor(ya + (yc - ya) * u + folga * 4 * u * (1 - u)))
        nucleo[x, y] = M.L_OVO[0] if (i + t * 150) % 17 < 4 else M.L_OVO[1]
        halo |= {(x + dx, y + dy) for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0))}
    veu = Image.new("RGBA", im.size)
    for q, cor in [(q, M.L_OVO[2] + (105,)) for q in halo - set(nucleo)] + [(q, v + (255,)) for q, v in nucleo.items()]:
        if 0 <= q[0] < im.width and 0 <= q[1] < im.height:
            veu.putpixel(q, cor)
    im.alpha_composite(veu)


# Partículas que faltam em data/world/efeitos.json (mesmo formato): a sombra_some nas cores da fumaça do morcego.
PARTICULAS = {
    "fumo_some": {"particulas": [{"tipo": "nuvem", "cor": ["#56485c", "#352b3e"], "n": 14, "tam": [4, 8], "vel": [10, 50], "leque": 360, "vida": [0.35, 0.65], "sobe": [6, 18], "freio": 4, "larg": [7, 9], "alt": 0.7}]},
    "fumo_chamine": {"particulas": [{"tipo": "nuvem", "cor": ["#8c8288", "#5e565e"], "n": 3, "tam": [1.5, 3], "vel": [2, 10], "leque": 360, "vida": [0.5, 0.9], "sobe": [14, 26], "freio": 3, "larg": [6, 1], "alt": 1.0}]},
}
FX = dict(brasa=brasa, fatuo=fatuo, fatuo_estoura=fatuo_estoura, cristal=cristal, cristal_b=lambda: cristal(1), ferroada=ferroada, casulo=casulo, amarra=amarra, runa_estoura=runa_estoura, raizes=lambda: raizes(True), raizes_tras=lambda: raizes(False), raiz_curta=raiz_curta)


def pronto(nome):
    q, volta, fps = FX[nome]()
    return [(d, Image.fromarray(b.fim())) for d, b in q], volta, fps


if __name__ == "__main__":
    pasta = sys.argv[1]
    os.makedirs(pasta, exist_ok=True)
    todos = {n: pronto(n) for n in FX}
    col = max(len(q) for q, _, _ in todos.values())
    im, anims = Image.new("RGBA", (W * col, H * len(todos))), {}
    for r, (n, (q, volta, fps)) in enumerate(todos.items()):
        for k, (_, i) in enumerate(q):
            im.paste(i, (W * k, H * r))
        anims[n] = dict(row=r, frames=len(q), fps=fps, loop=volta == (0, len(q) - 1), times=[d for d, _ in q], **({"volta": volta} if volta else {}))
    im.save(os.path.join(pasta, "fx_lote1.png"), optimize=True)
    json.dump(dict(id="fx_lote1", cell=[W, H], anchor=[OX, OY], anims=anims, generated_by="tools/sprites/monstros_fx.py"), open(os.path.join(pasta, "fx_lote1.json"), "w"))
