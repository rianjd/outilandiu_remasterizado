#!/usr/bin/env python3
"""A casa da Amanda (missão casa_amanda): casa torta da maga. O resto do campo está em pecas_amanda_campo.py.
Composta com o que o projeto já tem, lido nas rampas do pack (pack_modelos):
  paredes      tábuas do píer do pack (material "tabua"), em pé na torre e deitadas no corpo do meio; pedra da muralha no rodapé
  telhados     fiadas de telha das casas do pack (M.telha)
  porta        folha dupla do chalé do pack, na rampa vermelha; vidro das janelas nos tons GLASS do pack (acendem à noite)
  chaminé      M.chamine; escoras e vigas M.trave; lenha e vasos de images/pack/vila.png; lanterna, hera e floreira do pack
Inventado: a forma (torre facetada, chapéu torto, janela saliente), as rampas azul e vermelho gastos e a colher gigante.
Cada corpo é montado reto e depois entortado por deslocamento de linhas e colunas inteiras (o pixel continua inteiro).

Uso: cd tools/world && ../../.venv/bin/python -B pecas_amanda.py   -> images/pack/casa_amanda.png/_night.png/.json
"""
import json
import os

import numpy as np
from PIL import Image

import pack_modelos as M
import pack_ruas as R
import pack_vila as V
from pack_houses import GLASS

M.RAMPAS.update({
    "azul_gasto": [(38, 44, 60), (48, 60, 78), (60, 78, 98), (76, 98, 116), (98, 120, 132), (128, 146, 150)],
    "vermelho_gasto": [(56, 28, 34), (80, 37, 42), (108, 48, 50), (134, 62, 58), (158, 82, 73), (184, 114, 96)],
    "telha_torta": [(36, 33, 40), (50, 47, 54), (68, 64, 70), (86, 81, 85), (106, 100, 101), (130, 124, 122)],
})
for _r in M.RAMPAS.values():
    for _a, _b in zip(_r, _r[1:]):
        M._ABAIXO.setdefault(_b, _a)
APAGADO = [(r, g, b + 1) for r, g, b in GLASS]                    # mesmo vidro, fora da lista que acende
grava, trave, ruido, suave = M.grava, M.trave, M.ruido, M.ruido_suave


# ─── entortar ────────────────────────────────────────────────────────────────

def entorta(T, em, kx=0., ky=0., curva=0., cai=lambda x: 0 * x):
    """desloca linhas (kx por px de altura, curva por px²) e colunas (ky por px, mais cai(x)) em volta de em"""
    out, L = V.novo(M.LADO, M.LADO), np.arange(M.LADO)
    h = M.OY + em[1] - L
    dx = np.round(kx * h + curva * np.maximum(h, 0) ** 2).astype(int)
    for y in L:
        out[y] = np.roll(T[y], dx[y], 0)
    a = out.copy()
    dy = np.round(ky * (L - M.OX - em[0]) + cai(L - M.OX - em[0])).astype(int)
    for x in L:
        a[:, x] = np.roll(out[:, x], dy[x], 0)
    return a


def junta(T, C):
    m = C[..., 3] == 255
    T[m] = C[m]


def sombreia(T, C, dx, dy, passos=1):
    """sombra do corpo C no que já está em T"""
    m = np.roll(np.roll(C[..., 3] == 255, dy, 0), dx, 1) & (T[..., 3] == 255)
    for _ in range(passos):
        M.escurece(T, m)


# ─── peças ───────────────────────────────────────────────────────────────────

def pano(T, x0, x1, y0, y1, cor="azul_gasto", base=3, deitada=False, sobe=(0, 0), esc=1., semente=1, gasto=.30, por_baixo="barco", emenda=54, quina=True):
    """parede de tábuas do pack, em qualquer face: sobe = px que cada ponta sobe (face de lado), esc = encurtamento.
    gasto = onde a tinta caiu e aparece a madeira (mais perto do pé da parede)"""
    t = M.material("tabua")
    yy, xx = np.mgrid[y0 - max(sobe) - 1:y1 + 1, x0:x1]
    v = yy + np.round(np.interp(xx, [x0, x1 - 1], sobe)).astype(int)
    u = np.floor((xx - x0) * esc).astype(int)
    a, b = (v - y0, u + 400) if deitada else (u, v - y0 + 400)
    a = a + semente * 8 * 5
    k = a // 8
    tom = ruido(k * 3 + 50 * semente, k * 0 + 7)
    n = base + t[b % t.shape[0], a % t.shape[1]] + (tom > .22) - (tom < -.26)
    if deitada:                                                    # tábua sobre tábua: beira de baixo na sombra
        n = base + (tom > .3) - (tom < -.3) + (a % 8 == 0) - 2 * (a % 8 == 7) - (ruido(b // 5, a, 1) > .43)
    e = (b + (ruido(k * 3, k * 0 + 31 * semente) * 900).astype(int)) % emenda
    n = n - 2 * (e == 0) - 2 * ((np.abs(e - 3) < 1) & (a % 8 == 3))
    alto = (v - y0) / max(1, y1 - y0)
    q = suave(a * 1.3 + 300, b * .30 + 90 * semente, 7) + ruido(k * 3 + 11, k * 0 + 3 * semente) * .35 + alto * .22
    m = (v >= y0) & (v < y1)
    if quina:
        n = n + (xx < x0 + 2) - (xx >= x1 - 2)
    n = n - (v >= y1 - 4) - (v < y0 + 3)
    grava(T, 0, 0, xx, yy, m, cor, n)
    if gasto:
        grava(T, 0, 0, xx, yy, m & (q > 1 - gasto * 2), por_baixo, n - 1)


def janela(T, x, y, w, h, vaos=(2, 2), acesa=True, trelica=False, peitoril=True, sobe=0, cor="vermelho_gasto", arco=False):
    """janela de caixilho vermelho com o vidro do pack; (x, y) = pé no meio, w x h com a moldura"""
    M.sombra(T, caixa=[x - w // 2 + 2, y, x - w // 2 + w + 2, y + 3])
    M.sombra(T, caixa=[x - w // 2 + w, y - h + 2, x - w // 2 + w + 2, y])
    yy, xx = np.mgrid[0:h, 0:w]
    f = 3
    M_ = M.arco_mascara(w, h) if arco else np.ones((h, w), bool)
    d = np.zeros((h, w), bool)
    d[f:h - f, f:w - f] = M.arco_mascara(w - 2 * f, h - 2 * f) if arco else True
    n = 3 + ((yy == 0) | (xx == 0)) * 1 - ((xx == w - 1) | (yy == h - 1)) * 1 - ((xx == f - 1) & (yy >= f)) * 1 - ((yy == f - 1) & (xx >= f)) * 1
    if arco:
        n = np.where(yy < w // 2, 3 + (xx < w // 2) * 1 - (xx > w * .7) * 1, n)
    grava(T, x - w // 2, y - h, xx, yy, M_ & ~d, cor, n)
    vidro = np.array(GLASS if acesa else APAGADO, np.uint8)
    q = np.where(yy < f + 3, 0, 1)
    r = (xx - f) + (yy - f)
    q = np.where((r > 5) & (r < 9) & (yy > f + 2) & (xx < w // 2), 2, q)
    Y, X = M.OY + y - h + yy[d], M.OX + x - w // 2 + xx[d]
    T[Y, X, :3], T[Y, X, 3] = vidro[q[d]], 255
    if trelica:
        c = d & (((xx + yy) % 6 == 0) | ((xx - yy) % 6 == 0))
    else:
        c = np.zeros((h, w), bool)
        for i in range(1, vaos[0]):
            c[:, round(f + (w - 2 * f) * i / vaos[0] - .5)] = True
        for i in range(1, vaos[1]):
            c[round(f + (h - 2 * f) * i / vaos[1] - .5)] = True
        c &= d
    grava(T, x - w // 2, y - h, xx, yy, c, cor, 2 + 0 * xx)
    if peitoril:
        trave(T, (x - w // 2 - 2, y + 1), (x - w // 2 + w + 2, y + 1), 3, cor, 3)


def chapeu(T, x, y, meia, alto, bico=0, curva=0, topo=0, faces=(.62, .56), sobe=9, cor="telha_torta", base=3, p=1.22):
    """telhado de ponta em cima de planta de quina cortada: aba que abre, face de frente e as duas de lado.
    bico = para onde a ponta cai; topo = meia largura no alto"""
    yy, xx = np.mgrid[-alto:8, -meia - 30:meia + 31]
    t = np.clip(-yy / alto, 0, 1)
    def forma(t):
        w = topo + (meia - topo) * ((1 - t) ** p * .86 + .14 * (1 - t) ** 7) + .8
        c = curva * np.sin(t * np.pi) + bico * t ** 3
        return w, c
    w, c = forma(t)
    s = (xx - c) / w
    lado = np.where(s < 0, np.clip((-s - faces[0]) / (1 - faces[0]), 0, 1.2), np.clip((s - faces[1]) / (1 - faces[1]), 0, 1.2))
    v = yy + lado * sobe * (1 - t)                                 # a aba das faces de lado sobe
    t = np.clip(-v / alto, 0, 1)
    w, c = forma(t)
    s = (xx - c) / w
    e, d = s < -faces[0], s > faces[1]
    u = (xx - c) * np.where(e | d, 1.7, 1) + e * 37 + d * 71 + 600
    k = np.floor(v * 1.12) + 640
    n = base + M.telha(u, k) + e * 1 - d * 2 - (v >= 2) * 2
    n = n + (np.abs(xx - c + faces[0] * w) < .8) + (np.abs(xx - c - faces[1] * w) < .8) * 1
    beira = v < 3 + (M.telha(u, u * 0 + 2) >= 0) * 2
    m = (np.abs(s) <= 1) & beira
    grava(T, x, y, xx, yy, m, cor, n)


def remendo(T, x, y, w, h=6, inclina=.0, n=2, semente=1, cor="barco"):
    """tábuas pregadas por cima, cada uma num ângulo"""
    r = np.random.default_rng(semente)
    for i in range(n):
        a, dx = inclina + r.uniform(-.10, .10), int(r.integers(-3, 4))
        x0, x1, ym = x - w // 2 + dx, x + w // 2 + dx, y + i * (h + 1)
        A, B = (x0, round(ym - a * w / 2)), (x1, round(ym + a * w / 2))
        M.sombra(T, caixa=[x0 + 1, ym + h // 2, x1 + 1, ym + h // 2 + 2])
        trave(T, A, B, h, cor, 3)
        for px in (x0 + 2, x1 - 4):
            T[M.OY + round(ym + a * (px - (x0 + x1) / 2)), M.OX + px, :3] = M.RAMPAS[cor][0]


def porta(T, x, y, w=26, h=42):
    """a folha do chalé do pack, vermelha, com moldura de tábua"""
    f = M.folhas(w, h)
    # o arco do chalé que sobrou no canto vira a tábua de baixo
    f[:16] = f[16:17]
    ferro, puxa = (f[..., 2] > f[..., 0]), (f[..., 0] > 200)
    q = V.rampa(f, M.RAMPAS["vermelho_gasto"][0:5])
    q[ferro | puxa] = f[ferro | puxa]
    M.muro(T, x - w // 2 - 4, x + w // 2 + 4, y - h - 4, y, "liso", "vermelho_gasto", 4, borda=1)
    M.cola(T, q, x - w // 2, y - h)
    M.sombra(T, caixa=[x - w // 2, y - h, x + w // 2, y - h + 3])
    M.cola(T, V.repete(V.corta("casas", 80, 258, 116, 262), w + 12, 4), x - (w + 12) // 2, y - 1)


def saliente(T, x, y, w, h):
    """janela saliente (bay): caixa pendurada na parede, com telhadinho e mãos-francesas; (x, y) = pé no meio"""
    for i, larg in enumerate((w - 2, w - 6, w - 12, w - 18)):      # o apoio afunila para baixo
        M.muro(T, x - larg // 2, x + larg // 2, y + i * 2, y + i * 2 + 2, "lamela", "viga_escura", 3 - i, borda=1)
    pano(T, x - w // 2, x + w // 2, y - h, y, gasto=.1, semente=4, cor="vermelho_gasto", base=2)
    janela(T, x, y - 4, w - 2, h - 5, (3, 2), True, peitoril=False)
    chapeu(T, x, y - h + 1, w // 2 + 4, 13, topo=w // 2 - 5, faces=(.8, .8), sobe=3)


def agua_furtada(T, x, y, w, h, acesa=True, cor="azul_gasto"):
    """trapeira: frente com janela e telhado de duas águas que entra no telhado de trás"""
    M.sombra(T, caixa=[x + w // 2, y - h + 4, x + w // 2 + 6, y + 2])
    pano(T, x - w // 2, x + w // 2, y - h, y, cor=cor, semente=3, gasto=.15)
    M.cobertura(T, [x, y - h + 1], [[-w // 2 - 5, -4], [0, w // 2 + 3], [w // 2 + 5, -4]], 14, "telha_torta", 3, "viga_escura", {"mat": "liso", "cor": cor, "base": 2}, 4)
    janela(T, x, y - 3, w - 8, h - 1, (2, 2), acesa)


def colher(T, em, alto=58, k=.24):
    """colher de mexer mingau de dragão, encostada na parede: cabo de tora fina e concha para cima"""
    x, y = em
    b = (round(x + k * alto), y - alto)
    M.sombra(T, caixa=[x + 4, y - 40, x + 9, y])
    trave(T, (x, y), b, 4, "barco", 3)
    yy, xx = np.mgrid[-14:15, -10:11]
    s = xx - k * -yy * .8
    r = (s / 7.6) ** 2 + (yy / 11.5) ** 2
    n = 4 - (s > 3) - (yy > 7)
    r2 = (s / 5.2) ** 2 + ((yy + .5) / 8.8) ** 2
    n = np.where(r2 <= 1, 1 + (s > 0) + (yy > 3), n)
    grava(T, b[0] + 2, b[1] - 8, xx, yy, r <= 1, "barco", n)


def vaso(T, x, y, r, h, flores="vermelha"):
    """vaso de barro com a moita e a flor do pack"""
    yy, xx = np.mgrid[-3:4, -r - 2:r + 6]
    m = (xx / (r + 4.)) ** 2 + (yy / 3.) ** 2 <= 1
    v = T[M.OY + y + yy[m], M.OX + x + 2 + xx[m]]
    v[v[:, 3] < 255] = V.SOMBRA
    T[M.OY + y + yy[m], M.OX + x + 2 + xx[m]] = v
    M.torno(T, (x, y), [[r * .62, 0], [r * .86, h * .6], [r, h * .8], [r + 1, h * .85], [r + 1, h]], "liso", "telha_barro", 3)
    q = V.solido(V.corta("plantas", 706, 48, 738, 74) if r < 7 else V.corta("plantas", 768, 44, 806, 76))
    ys, xs = np.nonzero(q[..., 3])
    q = q[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    q = M.encolhe(q, 2 * r + 9)
    for c in GLASS:                                                # a moita tem um tom igual ao do vidro: não pode acender
        q[(q[..., :3] == c).all(-1), 2] += 1
    a, b = x - q.shape[1] // 2, y - h - q.shape[0] + 5
    M.cola(T, q, a, b)
    g = np.random.default_rng(x + 500)
    for _ in range(r):
        i, j = int(g.integers(2, q.shape[1] - 3)), int(g.integers(1, q.shape[0] - 7))
        if q[j, i, 3]:
            Y, X = M.OY + b + j, M.OX + a + i
            T[Y:Y + 2, X:X + 2, :3], T[Y, X, :3] = M.FLORES[flores][0], M.FLORES[flores][1]


# ─── a casa ──────────────────────────────────────────────────────────────────

def casa():
    T = M.tela(640, 320, 560)
    nova = lambda: V.novo(M.LADO, M.LADO)
    TELHA = dict(cor="telha_torta", base=3)

    # chaminé: alta, sai de trás do corpo do meio, com um joelho no meio
    C = nova()
    M.muro(C, 38, 60, -262, -190, "tijolo", "pedra_roca", 2, borda=3)
    M.muro(C, 41, 57, -328, -262, "tijolo", "pedra_roca", 2, borda=3)
    M.muro(C, 38, 60, -266, -260, "liso", "pedra_roca", 3, borda=2)
    M.muro(C, 38, 60, -334, -327, "liso", "pedra_roca", 3, borda=2)
    M.sombra(C, caixa=[41, -327, 57, -323])
    for x, h in ((43, 9), (51, 12)):
        M.muro(C, x, x + 6, -333 - h, -332, "liso", "telha_barro", 3, borda=2)
        M.muro(C, x + 1, x + 5, -333 - h, -331 - h, "liso", "viga_escura", 0, borda=0)
    junta(T, entorta(C, (49, -190), kx=.02, ky=.05, curva=.0011))

    # térreo: rodapé de pedra, tábuas, porta e janelas desencontradas
    pano(T, -112, 112, -60, 0, semente=2, gasto=.34, base=2)
    M.muro(T, -112, 112, -9, 0, "tijolo", "pedra_cidade", 3, borda=3)
    for x in (-110, -56, 84, 110):
        trave(T, (x, -60), (x, 0), 5, "viga_escura", 3)
    porta(T, -24, 0)
    janela(T, -83, -13, 28, 23, (3, 2))
    janela(T, 25, -15, 18, 22, (2, 3), False, trelica=True)
    janela(T, 58, -13, 34, 24, (4, 2))
    remendo(T, -83, -9, 30, 5, .06, 1, 3)

    # telhado de baixo: água grande, cumeeira selada e pontas que levantam
    C = nova()
    M.aguas(C, -134, 134, -46, 80, 68, 24, **TELHA)
    C = entorta(C, (0, -46), cai=lambda x: 3 * np.cos(x / 134 * np.pi / 2) - 6 * (np.abs(x) / 134) ** 5)
    sombreia(T, C, 0, 5)
    junta(T, C)
    remendo(T, 92, -64, 22, 6, .3, 2, 5)
    agua_furtada(T, -97, -58, 24, 18)

    # corpo do meio, tombado para a direita
    C = nova()
    pano(C, 2, 86, -178, -88, deitada=True, semente=3, gasto=.26)
    for x in (4, 84):
        trave(C, (x, -178), (x, -88), 5, "viga_escura", 3)
    trave(C, (2, -90), (86, -90), 5, "viga_escura", 3)
    janela(C, 27, -132, 18, 32, (2, 3), False)
    janela(C, 60, -100, 34, 44, (3, 3))
    janela(C, 27, -102, 20, 18, (2, 2), trelica=True)
    M.aguas(C, -6, 96, -172, 46, 26, 16, **TELHA)
    remendo(C, 70, -194, 18, 6, -.3, 2, 8)
    C = entorta(C, (44, -88), kx=.05, ky=.045)
    sombreia(T, C, 2, 4)
    sombreia(T, C, 7, 5)
    junta(T, C)

    # escoras da torre em cima do telhado, com a sombra da torre nele
    M.sombra(T, caixa=[-88, -142, 4, -108], passos=1)
    M.sombra(T, caixa=[-88, -142, 4, -124], passos=1)
    for a, b, l in (((-54, -112), (-60, -150), 5), ((-20, -112), (-26, -150), 5)):
        trave(T, a, b, l, "viga_escura", 1)
    for a, b, l in (((-76, -84), (-70, -150), 7), ((-8, -82), (-12, -150), 7), ((-72, -110), (-46, -146), 4), ((-12, -106), (-38, -146), 4)):
        trave(T, a, b, l, "barco", 3)
    for x, y in ((-76, -82), (-8, -80)):
        M.muro(T, x - 6, x + 7, y - 3, y + 1, "liso", "viga_escura", 3, borda=1)

    # torre: planta de quina cortada, maior que o que tem embaixo
    C = nova()
    pano(C, -90, -76, -262, -142, sobe=(7, 0), esc=1.6, base=4, semente=5, quina=False)
    pano(C, -8, 12, -262, -142, sobe=(0, 9), esc=1.5, base=2, semente=6, quina=False)
    pano(C, -76, -8, -262, -142, semente=1, gasto=.36)
    trave(C, (-76, -141), (-8, -141), 6, "viga_escura", 3)
    trave(C, (-90, -148), (-76, -141), 6, "viga_escura", 4)
    trave(C, (-8, -141), (12, -150), 6, "viga_escura", 2)
    for x in range(-72, -8, 9):                                    # pontas dos barrotes do piso
        M.muro(C, x, x + 4, -139, -135, "liso", "viga_escura", 3, borda=1)
    remendo(C, -52, -156, 40, 6, .07, 2, 2, "azul_gasto")
    remendo(C, -26, -178, 22, 6, -.18, 2, 9)
    janela(C, -58, -214, 14, 30, (2, 3), True, trelica=True)
    janela(C, -26, -194, 20, 28, (2, 3), False, trelica=True)
    saliente(C, -56, -170, 32, 24)
    # sacada com porta em arco
    janela(C, -23, -226, 18, 27, (2, 2), True, arco=True, peitoril=False)
    M.sacada(C, -38, -8, -226, 11, "vermelho_gasto", 3)
    # chapéu
    chapeu(C, -39, -258, 66, 104, bico=-15, curva=5)
    agua_furtada(C, -46, -276, 22, 20)
    trave(C, (-53, -372), (-53, -358), 2, "viga_escura", 3)
    M.muro(C, -55, -51, -374, -370, "liso", "ouro", 3, borda=1)
    C = entorta(C, (-39, -142), kx=.085, ky=.06)
    sombreia(T, C, 9, 6)
    junta(T, C)

    # quem mora: lanterna, hera, floreiras, a colher; vasos e lenha por cima do assento no chão
    M.lanterna(T, [-49, -34])
    M.hera(T, 88, 112, -58, 0, 3)
    M.floreira(T, (58, -9), 32, "vermelha")
    colher(T, (0, 3), 58, .14)
    M.assenta(T, {"id": "casa_amanda", "foot": FOOT, "door": [-24, 0], "soleira": 20}, CHAO)
    M.pecapack(T, [112, 8], "vila", "lenha")
    vaso(T, -112, 7, 8, 13, "vermelha")
    vaso(T, -96, 10, 6, 9, "branca")
    vaso(T, 32, 9, 6, 9, "branca")
    return T


FOOT = [224, 46]
CHAO = {"monte": "capim", "alto": 3, "tufo": "capim", "denso": .5}
M.FLORES["vermelha"] = [(146, 54, 62), (197, 80, 86)]


def fecha(T, id, foot, luzes=(), extra=None):
    """recorta a tela na peça e escreve os dados no formato de images/pack"""
    ys, xs = np.nonzero(T[..., 3])
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    return id, T[y0:y1, x0:x1], M.NOITE[y0:y1, x0:x1].copy(), {"base": [int(M.OX - x0), int(M.OY - y0)], "foot": list(foot), "door": [0, 0], "lights": [list(l) for l in luzes], **(extra or {})}


def folha(nome, feitas, larg=1024):
    x = y = alto = 0
    lugar = []
    for _, im, _, _ in feitas:
        h, w = im.shape[:2]
        if x + w > larg:
            x, y, alto = 0, y + alto + 2, 0
        lugar.append((x, y))
        x, alto = x + w + 2, max(alto, h)
    W = max(a + q[1].shape[1] for (a, _), q in zip(lugar, feitas))
    f, brilho, vs = V.novo(W, y + alto), V.novo(W, y + alto), []
    for (x, y), (id, im, nt, v) in zip(lugar, feitas):
        h, w = im.shape[:2]
        f[y:y + h, x:x + w], brilho[y:y + h, x:x + w] = im, nt
        vs.append({"id": id, "width": w, "rect": [x, y, w, h], **v})
    img = Image.fromarray(f)
    img.save(os.path.join(R.PACK, nome + ".png"))
    noite = R.night_overlay(img)
    noite.alpha_composite(Image.fromarray(brilho))
    noite.save(os.path.join(R.PACK, nome + "_night.png"))
    json.dump({"res": 1, "sheet": nome + ".png", "night": nome + "_night.png", "variants": vs},
              open(os.path.join(R.PACK, nome + ".json"), "w"), ensure_ascii=False, indent=1)
    print(nome, img.size, [(v["id"], v["rect"][2:], v["base"]) for v in vs])


if __name__ == "__main__":
    folha("casa_amanda", [fecha(casa(), "casa_torta", FOOT, [["lamp", [-49, -25]], ["lamp", [-40, -200]], ["lamp", [64, -118]]])])
