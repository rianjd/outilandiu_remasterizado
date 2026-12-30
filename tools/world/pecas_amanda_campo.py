#!/usr/bin/env python3
"""O campo em volta da casa da Amanda (missão casa_amanda): galpão, canteiro, cama queimada, sulcos de trenó, escamas, riscos e panela.
Composto com o que o projeto já tem:
  galpão     tábuas do píer do pack na frente (pecas_amanda.pano), chapas da forja no teto, palha dos feixes do pack no chão
  canteiro   tufos e flores vermelhas de images/pack/Grass 2 layer.png, terra de RAMPAS
  marca      a grama do prado (biomes_world.png) lida nos tons de carvão: é chão queimado, não buraco; relevo por luz de cima/esquerda
  sulcos     terra batida nas rampas do pack e neve; geada da rampa "gelo"
  panela     o torno de chapa do caldeirão de Velmora; mingau na rampa "talo"
Inventado: a forma da marca (corpo em roda, cauda por cima), a das escamas (à mão) e os riscos.
Os dois sulcos usam o mesmo afastamento (PAR) nos três ângulos: qualquer trecho emenda em qualquer outro.

Uso: cd tools/world && ../../.venv/bin/python -B pecas_amanda_campo.py   -> images/pack/campo_amanda.* e images/items/icons/escama_dragao.png
"""
import os

import numpy as np
from PIL import Image
from scipy import ndimage as nd

import pack_modelos as M
import pack_ruas as R
import pack_vila as V
import pecas_amanda as A
from pecas_cova import desenho

grava, trave, ruido, suave = M.grava, M.trave, M.ruido, M.ruido_suave
M.RAMPAS.update({
    "carvao": [(38, 34, 37), (52, 46, 47), (67, 60, 57), (84, 75, 68), (104, 94, 83), (130, 119, 102)],
    "capim_seco": [(84, 82, 56), (112, 104, 66), (138, 126, 78), (150, 158, 96)],
    "terra_batida": [(77, 62, 52), (99, 80, 64), (122, 100, 78), (142, 120, 94), (160, 140, 110)],
    "escama_preta": [(15, 15, 22), (24, 24, 33), (38, 38, 50), (62, 61, 76), (122, 125, 134), (92, 95, 107), (62, 61, 76)],      # 4: a fresta clara; 5 e 6: a raiz, cinza
})
# prado: mostrador do chão do jogo (biomes_world.png, coluna 0)
PRADO = np.array(Image.open(os.path.join(R.ROOT, "images/TilesetGrass/biomes_world.png")).convert("RGB").crop((0, 0, 512, 512)))


def pelicula(T, m, cor, a):
    """véu por cima: no chão vazio deixa ver a grama do jogo, no que já foi pintado mistura. a = alfa por ponto"""
    Y, X = np.nonzero(m)
    a = np.broadcast_to(a, m.shape)[Y, X].astype(float)
    v = T[Y, X].astype(float)
    cheio = v[:, 3] > 0
    k = (a / 255)[:, None]
    v[cheio, :3] = (v[cheio, :3] * (1 - k[cheio]) + np.array(cor) * k[cheio])
    v[~cheio, :3], v[~cheio, 3] = cor, a[~cheio]
    T[Y, X] = np.round(v).astype(np.uint8)


GEADA = (212, 218, 204)                                            # película fina: só clareia o que está embaixo


# ─── galpão ──────────────────────────────────────────────────────────────────

def barril(T, x, y, raio, alto, fundo, cor="chapa", base=3):
    """teto curvo de chapa ondulada: o arco da frente repetido para trás (para cima na tela)"""
    yy, xx = np.mgrid[-alto - fundo - 1:1, -raio:raio + 1]
    f = alto * np.sqrt(np.clip(1 - (xx / (raio + .5)) ** 2, 0, 1)) ** .92
    d = -yy - f
    ang = np.arcsin(np.clip(xx / (raio + .5), -1, 1))
    arco = np.round(ang * raio * .95).astype(int)
    k = np.floor(d + 200).astype(int)
    lum = np.cos(ang + .62) + suave(xx + 60, yy + 300, 9) * .30 + ruido(xx, yy, 2) * .08
    n = base - 2 + np.searchsorted((.0, .42, .80, .96), lum)
    n = n + np.array([1, 0, 0, -1])[k % 4]                         # ondas da chapa
    junta_ = (arco + 300 + (k // 16) * 23) % 46
    n = n - (junta_ == 0) * 1 - (k % 16 == 0) * 1
    n = n - ((junta_ == 3) & (k % 16 == 4)) * 2
    m = (d >= 0) & (d <= fundo) & (yy <= 0)
    grava(T, x, y, xx, yy, m, cor, n)
    fer = suave(arco * .8 + 900, k * 1.1 + 40, 11) + suave(arco + 90, k * .4 + 7, 5) * .5
    grava(T, x, y, xx, yy, m & (fer > .34), "oxido", n)
    grava(T, x, y, xx, yy, m & (d < 3), "madeira", 3 + (xx < 0) - (d >= 2) * 2)       # testeira de tábua


def galpao():
    T = M.tela(420, 210, 300)
    raio, alto = 84, 72
    C = V.novo(M.LADO, M.LADO)
    A.pano(C, -raio, raio, -alto - 2, 0, cor="vermelho_gasto", base=2, semente=3, gasto=.36)
    # a porta: larga e alta demais, com o alto serrado para caber quem cresceu
    x0, x1, h = -46, 48, 55
    M.muro(C, x0, x1, -h, 0, "liso", "madeira_escura", 0, borda=0)
    M.muro(C, x0 + 3, x1 - 3, -h, -18, "liso", "madeira_escura", 0, borda=0)
    yy, xx = np.mgrid[-15:0, x0:x1]
    q = M.feixes(xx + 90, yy * 1 + 40)
    grava(C, 0, 0, xx, yy, (yy > -9 + ruido(xx, xx * 0, 5) * 9), "palha", 1 + q - (yy < -8) + (yy > -5))
    # folha da esquerda no lugar; a da direita saiu da dobradiça de baixo
    F = V.novo(M.LADO, M.LADO)
    A.pano(F, x0, x0 + 40, -h, 0, cor="azul_gasto", base=2, semente=8, gasto=.32)
    for y in (-h + 7, -9):
        trave(F, (x0, y), (x0 + 40, y), 5, "barco", 3)
    trave(F, (x0 + 3, -11), (x0 + 37, -h + 10), 5, "barco", 3)
    A.junta(C, F)
    F = V.novo(M.LADO, M.LADO)
    A.pano(F, x1 - 36, x1, -h, 0, cor="azul_gasto", base=2, semente=11, gasto=.38)
    for y in (-h + 7, -9):
        trave(F, (x1 - 36, y), (x1, y), 5, "barco", 3)
    trave(F, (x1 - 3, -11), (x1 - 33, -h + 10), 5, "barco", 3)
    F = A.entorta(F, (x1, -h), kx=-.10, ky=-.09)
    F[M.OY + 3:] = 0
    A.sombreia(C, F, -4, 2)
    A.junta(C, F)
    # batentes estufados para fora, com lascas claras; verga nova pregada em cima do corte
    for s, xb in ((-1, x0 - 3), (1, x1 + 3)):
        for y in range(-h, 1):
            b = int(round(4 * np.sin(np.pi * -y / h)))
            trave(C, (xb + s * b, y), (xb + s * b, y + 1), 7, "madeira", 3)
        for y in (-34, -28, -22):
            trave(C, (xb + s * 6, y), (xb + s * 1, y + 5), 1, "palha", 4)
    A.remendo(C, 1, -h - 3, 108, 8, .0, 1, 4)
    # riscos de garra nas tábuas
    for x, y in ((-66, -30), (66, -26)):
        for i in range(3):
            trave(C, (x + i * 4, y - i * 2), (x + i * 4 - 5, y + 14 - i * 2), 2, "barco", 4)
            trave(C, (x + i * 4 + 1, y - i * 2), (x + i * 4 - 4, y + 14 - i * 2), 1, "vermelho_gasto", 0)
    # fuligem acima da porta: respirava ali
    yy, xx = np.mgrid[0:M.LADO, 0:M.LADO]
    e = ((xx - M.OX - 6) / 40.) ** 2 + ((yy - M.OY + h + 4) / 15.) ** 2 + ruido(xx, yy, 2) * .35
    M.escurece(C, (e < 1) & (yy < M.OY - h) & (C[..., 3] == 255))
    # corta no arco
    f = alto * np.sqrt(np.clip(1 - ((xx - M.OX) / (raio + .5)) ** 2, 0, 1)) ** .92
    barril(T, 0, 0, raio, alto, 54)
    m = (C[..., 3] == 255) & (M.OY - yy <= f)
    T[m] = C[m]
    e = m & (M.OY - yy > f - 4)
    M.escurece(T, e)                                               # sombra da testeira
    M.assenta(T, {"id": "galpao_margot", "foot": [168, 40], "door": [1, 0], "soleira": 44, "raso": 8}, A.CHAO)
    # palha arrastada para fora
    g = np.random.default_rng(4)
    for _ in range(46):
        x, y = int(g.normal(2, 22)), int(abs(g.normal(0, 4)))
        dx = int(g.integers(-3, 4))
        trave(T, (x, y), (x + dx + (dx == 0), y + int(g.integers(0, 2))), 1, "palha", int(g.integers(1, 5)))
    return A.fecha(T, "galpao_margot", (168, 44))


# ─── canteiro ────────────────────────────────────────────────────────────────

def _flores():
    """as flores vermelhas do pack, uma a uma (Grass 2 layer)"""
    q = V.corta("capim", 96, 0, 128, 256)
    lab, n = nd.label(q[..., 3] > 0, np.ones((3, 3)))
    f = [q[s] for s in nd.find_objects(lab)]
    return [a for a in f if a.shape[0] >= 6]


MOD = 64


def canteiro(id, semente, ini=False, fim=False):
    """um módulo de 64 px; o que cruza a emenda vem de uma semente só, igual em todos"""
    T = M.tela(300, 110, 150)
    FUNDO = 24
    tuf, flor = M._tufos(), _flores()
    yy, xx = np.mgrid[-FUNDO:2, 0:MOD]
    redondo = np.zeros(xx.shape)
    for liga, d in ((ini, 10 - xx), (fim, xx - MOD + 11)):
        if liga:
            redondo = np.maximum(redondo, np.clip(d, 0, 99) / 10.)
    m = redondo ** 2 + (np.abs(yy + FUNDO / 2) / (FUNDO / 2 + 1)) ** 2 * (redondo > 0) <= 1 + ruido(xx, yy, 2) * .3
    beira = (yy > -1 + ruido(xx % MOD, yy, 3) * 3) | (yy < -FUNDO + 1 + ruido(xx % MOD, yy, 3) * 3)
    grava(T, 0, 0, xx, yy, m & ~beira, "terra_batida", 1 - (yy > -3) + (ruido(xx % MOD, yy, 2) > .3))
    itens = []
    def planta(g, x, y):
        q = tuf[g.integers(len(tuf))]
        itens.append((y, x, q, flor[g.integers(len(flor))], int(g.integers(5, 13)), g.random() < .62, int(g.integers(0, 2))))
    g = np.random.default_rng(77)
    for x in (0, MOD):                                             # os da emenda: iguais nos dois lados
        g = np.random.default_rng(77)
        if (x == 0 and ini) or (x == MOD and fim):
            continue
        for _ in range(15):
            dx, y = int(g.integers(-7, 8)), int(g.integers(-FUNDO + 3, 1))
            planta(g, x + dx, y)
    g = np.random.default_rng(semente)
    for i in range(62):
        x, y = int(g.integers(10, MOD - 9)), int(g.integers(-FUNDO + 3, 1))
        planta(g, x, y)
    verde = np.array(M.RAMPAS["folha_viva"][:4], np.uint8)
    verde2 = np.array(M.RAMPAS["capim"], np.uint8)
    for y, x, q, f, talo, tem, tom in sorted(itens, key=lambda i: i[:2]):
        h, l = q.shape
        r = (verde, verde2)[tom]
        for b, a in zip(*np.nonzero(q != M.VAZIO)):
            T[M.OY + y - h + 1 + b, M.OX + x - l // 2 + a] = (*r[min(int(q[b, a]), 3)], 255)
        if tem:
            for k in range(talo):
                T[M.OY + y - h // 2 - k, M.OX + x] = (*verde[1], 255)
            a = f.shape[0]
            Y, X = M.OY + y - h // 2 - talo - a // 2, M.OX + x - a // 2
            s = f[..., 3] > 0
            T[Y + 2:Y + 2 + a, X:X + f.shape[1]][s & (T[Y + 2:Y + 2 + a, X:X + f.shape[1], 3] > 0)] = (*verde[0], 255)
            T[Y:Y + a, X:X + f.shape[1]][s] = f[s]
    esq, dir_ = M.OX - (9 if ini else 0), M.OX + MOD + (9 if fim else 0)
    T[:, :esq] = T[:, dir_:] = 0
    ys, xs = np.nonzero(T[..., 3])
    return A.fecha(T, id, (MOD, 26), extra={"passo": MOD})


# ─── a cama queimada ─────────────────────────────────────────────────────────

RX, RY = 142, 106


def marca(geada=False):
    """onde o dragão dorme em roda: beirada de terra empurrada, a vala do corpo, a cauda por cima, o miolo quase inteiro"""
    T = M.tela(420, 210, 210)
    yy, xx = np.mgrid[-190:190, -205:205].astype(float)
    ang = np.arctan2(yy / RY, xx / RX)                            # 0 = leste, + = para baixo
    r = np.hypot(xx / RX, yy / RY)
    r = r + .012 * np.sin(3 * ang + 1) + .010 * np.sin(5 * ang + 2.2) + .007 * np.sin(11 * ang)
    volta = ((ang - .75) % (2 * np.pi)) / (2 * np.pi)              # 0..1 dando a volta: do focinho até a ponta da cauda
    def volta_(v):
        """a roda numa volta v (0 a 1,13): distância ao meio do corpo, em larguras"""
        t = np.clip((v - .52) / .61, 0, 1)
        t = t * t * (3 - 2 * t)                                    # a cauda abre para fora e afina
        focinho = np.sqrt(np.clip(1 - np.clip(1 - v / .085, 0, 1) ** 2, 0, 1)) * (.62 + .38 * np.clip(v / .2, 0, 1))
        return (r - (.655 + .215 * t)) / np.maximum(.225 * focinho * (1 - t * .93), .004)
    q1, q2 = volta_(volta), volta_(volta + 1)
    corpo = np.abs(q1) < 1 + ruido(xx, yy, 3) * .08
    cauda = (volta < .13) & (np.abs(q2) < 1)
    cama = corpo | cauda
    q = np.where(cauda, q2, q1)
    # relevo: a cama é rasa; só a beirada empurrada e as placas da barriga pegam luz
    alt = 2.6 * np.exp(-((r - .945) / .035) ** 2) - 7.5 * np.clip(1 - r / .52, 0, 1) ** 1.4 - 1.5 * nd.gaussian_filter(cama.astype(float), 1.6)
    gy, gx = np.gradient(nd.gaussian_filter(alt, .7))
    luz = (gx + gy) * .8                                           # sobe para baixo/direita = virado para a luz
    # a grama do prado nos tons de carvão, em manchas; onde ele deitava a cinza está socada e clara
    p = PRADO[(yy.astype(int) + 200) % 512, (xx.astype(int) + 230) % 512]
    tufo = np.abs(p.astype(int) - np.median(PRADO.reshape(-1, 3), 0)).sum(-1) > 14
    n = 1.45 + suave(xx + 700, yy * 1.5 + 700, 12) * 1.1 + tufo * .7
    placa = (volta * 74 + np.abs(q) ** 2 * .55) % 1                # placas da barriga, curvas, atravessando a roda
    pisada = suave(xx + 400, yy * 1.2 + 90, 23) + suave(xx + 20, yy + 333, 9) * .4 > .02      # a marca das placas só ficou em parte
    n = np.where(cama, 3.3 + suave(xx + 90, yy * 1.4 + 50, 11) * 1.0 - (placa < .17) * 1.25 * pisada + ((placa > .17) & (placa < .34)) * .5 * pisada
                 - (np.abs(q) > .86) * 1.0, n)
    # o miolo, mais fundo, é cinza escura e fofa: terra preta com placas de cinza clara soltas
    miolo = np.clip((.50 - r) / .30, 0, 1) * ~cama
    n = n - miolo * 1.1 + miolo * (suave(xx + 60, yy * 1.6 + 20, 5) > .20) * 1.3
    n = n + np.clip(luz * 2.6, -1.4, 1.9) + (ruido(xx, yy, 2) > .43) * .8 - (ruido(xx + 50, yy, 2) > .45) * .8
    dentro = r < .985 + ruido(xx, yy, 2) * .022
    grava(T, 0, 0, xx.astype(int), yy.astype(int), dentro, "carvao", np.round(n).astype(int))
    # fora da beirada: capim chamuscado rareando, sem halo
    fora = ~dentro & (r < 1.13)
    q = suave(xx * 1.2 + 40, yy * 1.6 + 11, 5) + .5 - (r - .985) * 5.5
    grava(T, 0, 0, xx.astype(int), yy.astype(int), fora & (q > .32) & (ruido(xx, yy, 1) > -.28), "capim_seco", np.round(1.2 + ruido(xx, yy, 2) * 2).astype(int))
    grava(T, 0, 0, xx.astype(int), yy.astype(int), fora & (r < 1.03) & (q > .52), "carvao", np.round(2 + ruido(xx, yy, 1) * 2).astype(int))
    # garras que afofavam a cama: quatro riscos junto do focinho
    for i in range(4):
        a, b = (56 + i * 7, 38 + i * 2), (66 + i * 7, 24 + i * 2)
        trave(T, a, b, 2, "carvao", 0)
        trave(T, (a[0], a[1] + 1), (b[0], b[1] + 1), 1, "carvao", 5)
    if geada:
        c = np.hypot((xx - 104) / 84, (yy + 66) / 56)              # canto nordeste: dali saiu o trenó
        g = 1 - c + suave(xx * .8 + 300, yy + 20, 10) * 1.0 + suave(xx + 5, yy + 77, 4) * .6
        onde = (r < 1.10) & (g > .50) & (suave(xx * 1.3 + 40, yy + 8, 4) + ruido(xx, yy, 1) * .25 > .12)      # quebrada em pontos
        a_ = 34 + 26 * np.clip((g - .50) * 2, 0, 1)
        yi, xi = M.OY + yy.astype(int), M.OX + xx.astype(int)
        V_ = np.zeros((M.LADO, M.LADO))
        V_[yi, xi] = np.where(onde, a_, 0)
        pelicula(T, V_ > 0, GEADA, V_)
    return A.fecha(T, "marca_geada" if geada else "marca_queimada", (0, 0), extra={"chao": True})


# ─── sulcos do trenó ─────────────────────────────────────────────────────────

PAR = (17, 12)                                                      # do meio até cada patim: igual em todo ângulo
RUMO = {"l": (64, 0), "ne": (64, -64), "n": (0, -64)}


def sulco(qual):
    T = M.tela(300, 110, 180)
    fx, fy = RUMO[qual]
    c = np.hypot(fx, fy)
    ux, uy = fx / c, fy / c
    yy, xx = np.mgrid[-100:40, -40:110]
    def faixa(ox, oy):
        a, b = xx - ox, yy - oy
        return a * ux + b * uy, -a * uy + b * ux                   # ao longo, para o lado (+ = direita de quem vai)
    yi, xi = M.OY + yy, M.OX + xx
    def veu(m, cor, a):
        V_ = np.zeros((M.LADO, M.LADO))
        V_[yi, xi] = np.where(m, a, 0)
        pelicula(T, V_ > 0, cor, V_)
    ESCURO, CLARO, TERRA = (44, 58, 40), (226, 226, 170), (104, 84, 62)
    # capim deitado entre os patins: riscos raros no rumo do trenó
    t, s = faixa(0, 0)
    meia = abs(PAR[0] * -uy + PAR[1] * ux)
    veu((t >= 0) & (t < c) & (np.abs(s) < meia - 4) & (ruido(t // 5, s, 1) > .36), ESCURO, 38)
    for sg in (-1, 1):
        t, s = faixa(sg * PAR[0], sg * PAR[1])
        claro = uy * s - ux * s                                    # > 0: lado de cima/esquerda da vala
        some = suave(xx + 33 * sg + 90, yy + 210, 15) + suave(xx + 9, yy + 50 * sg, 5) * .35      # há trechos em que o capim já levantou
        m = (t >= 0) & (t < c) & (some < .12)
        fraco = np.where(some > -.02, .55, 1.)
        largo = 2.6 + ruido(xx, yy, 2) * 1.6
        dentro = m & (np.abs(s) < largo)
        veu(dentro, ESCURO, np.where(claro > 0, 90, 56) * fraco)
        veu(dentro & (some < -.12) & (ruido(xx, yy, 2) > -.1), TERRA, 120)
        veu(m & (claro < -largo) & (claro > -largo - 1.4) & (ruido(xx, yy, 2) > -.1), CLARO, 40 * fraco)
        # geada: só uns pontos na parede que o sol não pega
        g = suave(xx * 1.1 + 500 + 60 * sg, yy * 1.1 + 400, 9)
        veu(m & (claro > .4) & (claro < 3) & (g > .16) & (ruido(xx, yy, 1) > -.2), GEADA, 62)
    return A.fecha(T, "sulco_" + qual, (0, 0), extra={"chao": True, "rumo": [fx, fy]})


def caminho():
    """lajes soltas do pack (Grass 2 layer) da porta ao canteiro, afundadas na grama"""
    T = M.tela(260, 130, 60)
    pos = [((10, 2), (0, 0)), ((11, 5), (5, 22)), ((10, 14), (-5, 43)), ((11, 2), (1, 64)), ((10, 8), (-14, 82)), ((11, 13), (12, 86))]
    for (c, l), (x, y) in pos:
        q = V.corta("capim", c * 32, l * 32, c * 32 + 32, l * 32 + 32)
        ys, xs = np.nonzero(q[..., 3])
        q = M.encolhe(q[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 26)
        M.cola(T, q, x - q.shape[1] // 2, y - q.shape[0] // 2)
    yy, xx = np.mgrid[0:M.LADO, 0:M.LADO]
    m = T[..., 3] == 255
    beira = m & ~nd.binary_erosion(m, iterations=2)
    T[beira & (ruido(xx, yy, 2) > .12)] = 0                         # a grama come a beirada
    M.escurece(T, (T[..., 3] == 255) & (ruido(xx, yy, 1) > .42))
    return A.fecha(T, "pedras_caminho", (0, 0), extra={"chao": True})


# ─── escama ──────────────────────────────────────────────────────────────────

ESCAMAS = {                                                        # algarismo = tom de escama_preta: placa quebrada, de quina
    "escama_chao_a": ["....655..",
                      "..3336524",
                      ".33322242",
                      "333224422",
                      "322442221",
                      "24422211.",
                      ".222111..",
                      "..11....."],
    "escama_chao_b": ["..5533....",
                      ".65333332.",
                      "6322442222",
                      "3244224421",
                      ".222221111",
                      "...1111..."],
    "escama_chao_c": ["...55..",
                      "..3654.",
                      ".333242",
                      "3332422",
                      "3324221",
                      ".242211",
                      ".22211.",
                      "..211..",
                      "...1..."]}


def escama(id):
    """deitada na grama: sombra de contato e um fio de capim por cima da beirada"""
    T = M.tela(120, 60, 60)
    l = ESCAMAS[id]
    h, w = len(l), max(map(len, l))
    m = np.array([[c != "." for c in q.ljust(w, ".")] for q in l])
    for dx, dy in ((1, 1), (2, 1), (1, 2)):
        v = T[M.OY - h + dy:M.OY + dy, M.OX - w // 2 + dx:M.OX - w // 2 + dx + w]
        v[m] = V.SOMBRA
    desenho(T, [-(w // 2), -h], l, "escama_preta")
    for i, x in enumerate((-w // 2 + 1, w // 2 - 2)):
        for k in range(2 + i):
            T[M.OY - k, M.OX + x + (k > 1)] = (*M.RAMPAS["capim"][2 + (k > 0)], 255)
    return A.fecha(T, id, (0, 0), extra={"chao": True})


def icone():
    """32x32, com contorno escuro como os outros ícones do inventário"""
    im = np.zeros((32, 32, 4), np.uint8)
    yy, xx = np.mgrid[0:32, 0:32].astype(float)
    a = np.radians(-28)
    X, Y = xx - 15.5, yy - 15.5
    u, v = X * np.cos(a) + Y * np.sin(a), -X * np.sin(a) + Y * np.cos(a)       # v: da raiz (-) à ponta (+)
    quinas = [(-4, -12.5), (5, -11.5), (9.5, -4), (8, 5), (1.5, 13), (-6, 7.5), (-9.5, -2)]      # placa de sete lados
    m = np.ones(u.shape, bool)
    fora = np.full(u.shape, 99.0)
    for (x0, y0), (x1, y1) in zip(quinas, quinas[1:] + quinas[:1]):
        d = ((x1 - x0) * (v - y0) - (y1 - y0) * (u - x0)) / np.hypot(x1 - x0, y1 - y0)
        m, fora = m & (d > 0), np.minimum(fora, d)
    risco = lambda p, q: np.abs((q[0] - p[0]) * (v - p[1]) - (q[1] - p[1]) * (u - p[0])) / np.hypot(q[0] - p[0], q[1] - p[1]) < .62
    meio = (-.5, 1.5)                                              # três facetas, com a fresta de ouro entre elas
    n = np.where(v < 1.5 + (u + .5) * -.35, 2, 1)
    n = np.where((u < -.5) & (v > -6) & (v < 5), 3, n)
    n = np.where((risco(meio, quinas[6]) & (u < meio[0])) | (risco(meio, quinas[3]) & (u > meio[0])) | (risco(meio, (0, -12)) & (v < meio[1])), 4, n)
    n = np.where((v < -7.5) & (n != 4), 6, n)                      # raiz em brasa fraca
    n = np.where((v < -9.8) & (fora > 1.2), 5, n)
    r = np.array(M.RAMPAS["escama_preta"], np.uint8)
    im[..., :3] = r[np.clip(n, 0, 6).astype(int)]
    im[~m] = 0
    im[m, 3] = 255
    b = nd.binary_dilation(m) & ~m
    im[b] = (12, 11, 18, 255)
    return Image.fromarray(im)


# ─── riscos no batente, panela ───────────────────────────────────────────────

def riscos():
    """a tábua do batente onde ela media o bicho: riscos cada vez mais altos, os anos em pontinhos; passou do alto, pregou mais tábua"""
    T = M.tela(260, 130, 200)
    A.pano(T, -10, 10, -78, 0, cor="barco", base=3, semente=2, gasto=0, emenda=400)
    A.pano(T, -8, 9, -122, -70, cor="gravetos", base=3, semente=6, gasto=0, emenda=400)
    for x, y in ((-5, -73), (5, -74), (-4, -119), (5, -118)):
        T[M.OY + y:M.OY + y + 2, M.OX + x:M.OX + x + 2, :3] = M.RAMPAS["viga_escura"][0]
    M.sombra(T, caixa=[-10, -70, 10, -68])
    for i, y in enumerate((-9, -15, -24, -36, -50, -65, -84, -112)):
        w = 5 + i
        x0 = -8 if y > -70 else -6
        a, b = (x0, y), (min(x0 + w, 8), y - 1 - i // 3)
        trave(T, a, b, 2 if i < 5 else 3, "viga_escura", 0)
        trave(T, (a[0], a[1] + (2 if i < 5 else 3) - 1), (b[0], b[1] + (2 if i < 5 else 3) - 1), 1, "palha", 4)
        for k in range(i + 1):                                     # anos: um pontinho cada, em duas filas
            X, Y = M.OX + x0 + 1 + (k % 4) * 3, M.OY + y + 4 + (k // 4) * 2
            if y < -14:
                T[Y, X, :3] = M.RAMPAS["viga_escura"][1]
    # uma florzinha do canteiro riscada em giz vermelho ao lado das medidas: quem cresceu aqui foi uma menina
    for x, y, g in ((5, -40, 0), (4, -94, 1), (4, -116, 1)):
        for dx, dy, c in ((0, 0, ("talo", 5)), (-1, 0, 0), (1, 0, 0), (0, -1, 0), (0, 1, 0)) + (((0, 2, ("folha_viva", 1)), (1, 3, ("folha_viva", 1))) if g else ()):
            T[M.OY + y + dy, M.OX + x + dx, :3] = M.RAMPAS[c[0]][c[1]] if c else (164, 62, 66)
    M.assenta(T, {"id": "batente_riscos", "foot": [20, 6], "door": [-9999, 0], "raso": 8}, A.CHAO)
    return A.fecha(T, "batente_riscos", (20, 8))


def panela():
    """panela de mingau para vinte: ferro da forja, crosta seca no fundo e escorrida na borda"""
    T = M.tela(260, 130, 180)
    M.torno(T, (0, 0), [[11, 0], [19, 4], [23, 12], [23, 20], [20, 25], [21, 27], [22, 28]], "metal", "chapa", 2)
    yy, xx = np.mgrid[-12:13, -23:24]
    e = (xx / 22.) ** 2 + (yy / 11.) ** 2
    grava(T, 0, -28, xx, yy, e <= 1, "chapa", 3 + (xx < 0) * 1 - (yy > 6) * 0)
    grava(T, 0, -28, xx, yy, (xx / 19.) ** 2 + (yy / 8.6) ** 2 <= 1, "chapa", 0 + 0 * xx)
    mi = (xx / 18.) ** 2 + ((yy - 2.2) / 6.6) ** 2 + ruido(xx, yy, 3) * .16
    n = 3 + suave(xx + 60, yy * 2 + 60, 6) * 2.4 + (yy > 4) * .6 - (yy < -2) * 1
    grava(T, 0, -28, xx, yy, (mi <= 1), "talo", np.round(n).astype(int))
    racha = np.abs(suave(xx + 200, yy * 1.8 + 90, 7)) < .035
    grava(T, 0, -28, xx, yy, (mi <= .8) & racha, "talo", 1 + 0 * xx)
    for x, h in ((-15, 9), (-12, 5), (6, 7), (9, 12), (12, 6)):    # escorridos
        y0 = round(-28 + 11 * np.sqrt(1 - (x / 22.) ** 2))
        trave(T, (x, y0 - 1), (x, y0 + h), 3, "talo", 3)
    for s in (-1, 1):                                              # alças
        trave(T, (s * 22, -20), (s * 28, -20), 3, "chapa", 3)
        trave(T, (s * 28, -21), (s * 28, -13), 3, "chapa", 2)
        trave(T, (s * 22, -13), (s * 28, -13), 3, "chapa", 2)
    M.assenta(T, {"id": "panela_mingau", "foot": [44, 16], "door": [-9999, 0], "raso": 4}, dict(A.CHAO, alto=1, denso=.15))
    return A.fecha(T, "panela_mingau", (46, 32))


if __name__ == "__main__":
    A.folha("campo_amanda", [
        marca(), marca(True), galpao(), caminho(), riscos(), panela(),
        canteiro("canteiro_ini", 11, ini=True), canteiro("canteiro_a", 21), canteiro("canteiro_b", 32), canteiro("canteiro_fim", 43, fim=True),
        *[sulco(q) for q in RUMO], *[escama(e) for e in ESCAMAS]], 660)
    icone().save(os.path.join(R.ROOT, "images/items/icons/escama_dragao.png"))
