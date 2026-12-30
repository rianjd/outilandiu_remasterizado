#!/usr/bin/env python3
"""Carroça das 18h puxada por um boi -> images/pack/carroca_boi.png/json e carroca_boi_sombra.png.

Origem de cada parte:
  tábuas, varas, palha e cubo: as mesmas peças da `carroca` de pack_vila.py (sala, cerca do Forgotten Memories, chalé)
  roda: aro nos tons da roda() de pack_vila.py, só com a cruz dela (os raios em X eram acréscimo), redesenhada a cada ângulo
  boi: a receita da vaca de animais.py, sem úbere, castanho, 1,1x; canga, canzis, varais e cordas na rampa da madeira do pack
O assento sai vazio: o json diz onde pôr os pés do carroceiro e a linha "frente_*" é o que passa por cima dele.
Uso: .venv/bin/python tools/sprites/carroca_boi.py      prévia: carroca_boi_previa.py
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path += [AQUI, os.path.join(AQUI, "..", "world")]
import animais as N
import monstros as M
import pack_vila as V
from monstros_anim import PI2, ciclo, cos, monte, pousa, sen
from pack_farm import fringe, hay_pile
from pack_vila import MADEIRA, PACK, SOMBRA, VAO, novo, poe, tabuas, tom, vara, viga

W, H, OX, OY = 144, 120, 72, 82          # célula; (OX, OY) = chão na frente do lastro, no meio da largura
VEL = 65.0                               # px/s no jogo (data/world/carroca.json "vel_a_pe"): boi a passo
R = 10                                   # raio da roda
QUADROS = 8
CICLO = PI2 * R * 270 / 360              # px por ciclo: 3/4 de volta, e a cruz da roda emenda
ESC, DUTY = 1.1, 0.55                     # passo de quatro tempos (mais da metade no chão)
COMP, LARG, PROF = 56, 26, 0.42          # lastro: comprimento, largura e quanto a profundidade encurta
EIXOS = (12, 42)                         # px da frente do lastro até cada eixo
BOI_LADO, BOI_LONGE, BOI_CIMA = 28, 24, 35  # do lastro ao meio do boi, na tela: de lado, de frente e de costas (mais à frente, fora do carroceiro)

CASTANHO = dict(pelo=((172, 118, 84), (136, 88, 66), (100, 62, 54), (70, 42, 47)), malha=((154, 103, 76), (120, 76, 60), (88, 54, 51), (60, 36, 44)),
                testa=((190, 142, 104), (156, 108, 80), (116, 76, 64), (82, 52, 52)), focinho=((150, 112, 104), (116, 82, 82), (84, 58, 64), (58, 40, 48)))
PAU = tuple(MADEIRA[i] for i in (4, 3, 1, 0))
CORDA = ((190, 176, 118), (167, 150, 90), (145, 124, 68), (110, 86, 52))


def boi(b, p, c):
    """a vaca sem úbere, com a canga no cangote e os dois varais que vêm do lastro"""
    massa = b.massa
    b.massa = lambda *a, **k: None if "ubere" in a else massa(*a, **k)
    N.vaca(b, p, c)
    b.massa, s, longe = massa, p["sobe"], b.vista in ("down", "up")
    atras = -({"down": BOI_LONGE, "up": BOI_CIMA}[b.vista] / PROF if longe else BOI_LADO) / ESC
    pisa = list(b.pisa)                                                      # a madeira não entra na sombra do boi
    b.move()
    b.osso((-9.6, 8.6, 27.2 + s), (9.6, 8.6, 27.2 + s), 1.7, 1.7, PAU, "canga")
    for l in (-1, 1):
        b.cadeia([(5.6 * l, 9.8, 27 + s, .7), (6.4 * l, 11, 20 + s, .7), (3.0 * l, 12.5, 14.4 + s, .7)], PAU, "canzil")
        ponta, laco = b.no_tronco((9.6 * l, 10, 17 + s)), b.no_tronco((9.6 * l, 9.6, 27 + s))
        b.solta()
        b.osso((9.6 * l, atras, 14 / ESC), ponta, 1.35, 1.15, PAU, f"varal{l}")
        b.osso(laco, ponta, .6, .6, CORDA, f"corda{l}")
        b.move()
    b.pisa = pisa


M.ESPECIES["boi"] = dict(N.ANIMAIS["vaca"], nome="Boi", fn=boi, subs={"castanho": CASTANHO})
M.COMUNS["boi"] = dict(esc=ESC)


def passo():
    """O passo da vaca (animais.anda4), com a passada medida: a pata no chão recua os mesmos px que a carroça anda."""
    A = CICLO * DUTY / (2 * ESC)
    qs = N.anda4(A, 3.0, 0.5, 0.06, n=QUADROS, duty=DUTY, orelha=lambda t: (0, 0, 0.15 + 0.12 * cos(2 * PI2 * (t - 0.45))))
    return [{k: v for k, v in p.items() if k != "solto"} for _, p in qs]


def parado(vista):
    base = N.ANIMAIS["vaca"]["base"] if vista == "right" else ((0, 0, 0),) * 4
    return [dict(pes=base, sobe=0.9 * (0.5 - 0.5 * cos(PI2 * k / 8)), gola=-0.05 + 0.03 * sen(PI2 * (k / 8 - 0.2)), rabo=(0.35 * sen(PI2 * k / 8), 0),
                 orelha=(0, 0.5 * monte(k / 8, 0.6, 0.2), 0)) for k in range(8)]


def bicho(vista, pose):
    x, y = {"right": (BOI_LADO, 0), "down": (0, BOI_LONGE), "up": (0, -BOI_CIMA)}[vista]
    ox = OX + x if vista != "right" else W - OX - x                          # a vista da direita sai espelhada
    b = M.monta("boi", vista, None, True, tela=(W, H, ox, OY + y), **pose)
    a = b.fim().copy()
    sx, sy, r, q, ang, _ = b.sombra()
    return a, (sx + x, sy + y, r, q, ang)


# ─── Roda ────────────────────────────────────────────────────────────────────
def roda(ang, n=0):
    """de lado: aro de 2 px com a luz de cima, cruz girada de `ang` e cubo"""
    k = 2 * R + 1
    yy, xx = np.mgrid[0:k, 0:k] - R
    d, im = np.hypot(xx, yy), novo(k, k)
    for cor, dy in ((1, 1), (4, 0)):                                          # raio de 1 px sem falha e a sombra logo embaixo
        for a in (ang, ang + math.pi / 2):
            c, v = math.cos(a), math.sin(a)
            for u in np.arange(-R + 1, R):
                x, y = (u, u * v / c) if abs(c) >= abs(v) else (u * c / v, u)
                if math.hypot(x, y) < R - 1:
                    x, y = int(round(x + 1e-6)) + (dy if abs(c) < abs(v) else 0), int(round(y + 1e-6)) + (dy if abs(c) >= abs(v) else 0)
                    im[R + y, R + x] = MADEIRA[cor] + (255,)
    aro, luz = (d <= R + .3) & (d > R - 2.0), (-xx - 1.6 * yy) / (d + .1)
    for cor, m in ((2, aro), (3, aro & (luz > -.5)), (4, aro & (luz > .9)), (1, aro & (luz < -1.3))):
        im[m] = MADEIRA[cor] + (255,)
    im[d <= 2.3] = MADEIRA[3] + (255,)
    im[d <= 1.1] = MADEIRA[5] + (255,)
    im[(d <= 2.3) & (d > 1.1) & (yy > 0)] = MADEIRA[1] + (255,)
    return tom(im, n) if n else im


def roda_fina(ang, desce, lado, n=0):
    """de frente ou de costas: a banda da roda; as emendas do aro correm com o giro"""
    h = 2 * R + 2
    im = novo(5, h)
    for y in range(h):
        s = (y + .5 - h / 2) / (h / 2)                                        # -1 em cima, 1 no chão
        t = 4 if s < -.55 else 3 if s < .45 else 2
        for x, dt in ((0, 0), (1, 0), (2, -1), (3, -2)):
            im[y, x + (lado > 0)] = MADEIRA[max(t + dt, 0)] + (255,)
    for i in range(4):                                                       # quatro emendas; aparecem as da metade virada para cá
        a = (ang + i * math.pi / 2) % PI2
        if a < math.pi:
            y = int(round(h / 2 - .5 - math.cos(a) * (h / 2 - 1)))
            y = y if desce else h - 1 - y
            im[y, (lado > 0):4 + (lado > 0)] = MADEIRA[0] + (255,)
            if 0 < y:
                im[y - 1, (lado > 0):3 + (lado > 0)] = MADEIRA[5] + (255,)
    for y, (a, z) in {0: (1, 3), 1: (0, 3), h - 2: (0, 3), h - 1: (1, 3)}.items():   # redonda nas pontas
        im[y, (lado > 0) + np.array([x for x in range(4) if not a <= x < z], int)] = 0
    if n:
        im = tom(im, n)
    x = 0 if lado < 0 else 4                                                 # cubo do eixo, do lado de fora
    im[h // 2 - 2:h // 2 + 2, x] = MADEIRA[3] + (255,)
    im[h // 2 + 1, x] = MADEIRA[1] + (255,)
    return im


# ─── Lastro ──────────────────────────────────────────────────────────────────
def tabua_gasta(w, fila):
    """duas tábuas do lastro: quina de cima acesa, pé escuro, uma mais nova (remendo) e uma lasca faltando"""
    t = tabuas(w, 2, fila)
    t[0] = MADEIRA[5] + (255,)
    t[15] = MADEIRA[0] + (255,)
    a, z = int(w * .60), int(w * .60) + max(6, w // 5)
    t[8:15, a:z] = tom(t[8:15, a:z], 1)
    t[9:14, [a, z - 1]] = MADEIRA[1] + (255,)
    t[[10, 12], a + 2] = t[[10, 12], z - 3] = MADEIRA[0] + (255,)
    x = int(w * .30)
    t[0, x:x + 4] = 0
    t[1, x:x + 4] = MADEIRA[4] + (255,)
    return t


def lado(ang, corpo, carga):
    """indo para a direita; (fundo, frente): a frente é o que passa por cima do carroceiro"""
    f, g, x0 = novo(W, H), novo(W, H), OX - COMP
    perto, longe = OY + 5, OY - 6                                            # linha do chão das rodas de cá e de lá
    borda = perto - 28 - corpo                                               # topo da tábua de cá
    for e in EIXOS:
        poe(f, roda(ang, -2), OX - e - R, longe - 2 * R)
    f[borda + 14:borda + 19, x0 + 3:OX - 3] = VAO[1] + (255,)
    f[borda + 19:borda + 20, x0 + 3:OX - 3] = VAO[0] + (255,)
    poe(f, tom(tabuas(COMP, 2, 9), -2), x0, borda - 11)                      # a tábua de lá, por dentro
    f[borda - 11, x0:OX] = MADEIRA[3] + (255,)
    for x in (x0, OX - 2):                                                   # as duas cabeceiras, de quina
        f[borda - 11:borda, x:x + 2] = MADEIRA[3] + (255,)
        f[borda - 11:borda, x + 1] = MADEIRA[1] + (255,)
    for x in (x0, OX - 3):
        poe(f, tom(vara(5), -1), x, borda - 14)
    b = novo(10, 11)                                                         # banco: uma tábua atravessada
    b[:] = MADEIRA[4] + (255,)
    b[:, 0], b[:, 4], b[:, 9] = MADEIRA[5] + (255,), MADEIRA[3] + (255,), MADEIRA[2] + (255,)
    b[[2, 8], 2] = b[[2, 8], 7] = MADEIRA[2] + (255,)
    poe(f, b, OX - 15, borda - 11)
    f[borda - 10:borda, OX - 5:OX - 2] = VAO[1] + (255,)
    poe(f, np.array(hay_pile(37, 16, 7, .35)), x0 - 2, borda + 3 - 22 - carga)
    poe(g, tabua_gasta(COMP, 9), x0, borda)
    for x in (x0, x0 + 26, OX - 3):
        poe(g, tom(vara(20), -1), x, borda - 3)
    p = Image.fromarray(g)
    for semente, ate in ((21, 7), (4, 5)):
        fringe(p, x0 + 2, x0 + 38, borda - 1, semente, ate)
    g = np.array(p)
    for e in EIXOS:
        poe(g, roda(ang), OX - e - R, perto - 2 * R)
    return f, g


def ponta(ang, corpo, carga, desce):
    """de frente (vem para cá) ou de costas; (fundo, frente)"""
    f, g, x0 = novo(W, H), novo(W, H), OX - LARG // 2
    fundo = int(COMP * PROF)                                                 # o comprimento na tela
    pe = OY if desce else OY + fundo                                         # chão da cabeceira de cá
    borda = pe - 28 - corpo
    ys = [pe - int(e * PROF) for e in (EIXOS if desce else tuple(COMP - e for e in EIXOS))]
    for y in sorted(ys)[:1]:
        for l, x in ((-1, x0 - 5), (1, x0 + LARG)):
            poe(f, roda_fina(ang, desce, l, -1), x, y - 2 * R)
    f[borda - fundo:borda + 20, x0:x0 + LARG] = VAO[1] + (255,)
    poe(f, tom(tabuas(LARG, 2, 5), -2), x0, borda - fundo)                   # cabeceira de lá, por dentro
    f[borda - fundo, x0:x0 + LARG] = MADEIRA[3] + (255,)
    f[borda - fundo:borda, x0:x0 + 2] = MADEIRA[4] + (255,)                  # quinas de cima dos dois lados
    f[borda - fundo:borda, x0 + LARG - 2:x0 + LARG] = MADEIRA[3] + (255,)
    f[borda - fundo + 1:borda, x0 + 2] = MADEIRA[0] + (255,)
    f[borda - fundo + 1:borda, x0 + LARG - 3] = MADEIRA[2] + (255,)
    for x in (x0, x0 + LARG - 3):
        poe(f, tom(vara(5), -1), x, borda - fundo - 3)
    b = novo(LARG - 2, 6)
    b[:4], b[0], b[4:] = MADEIRA[4] + (255,), MADEIRA[5] + (255,), MADEIRA[1] + (255,)
    b[2, 3:-4] = MADEIRA[3] + (255,)
    poe(f, b, x0 + 1, borda - 6 if desce else borda - fundo + 2)
    palha = np.array(hay_pile(LARG - 5, 18, 11, .55))
    onde = (f, borda - 9) if desce else (g, borda + 2)
    poe(onde[0], palha, x0 - 1, onde[1] - palha.shape[0] + 4 - carga)
    poe(g, tabua_gasta(LARG, 3), x0, borda)
    g[borda + 16:borda + 18, x0 + 2:x0 + LARG - 2] = VAO[1] + (255,)
    for x in (x0, x0 + LARG - 3):
        poe(g, tom(vara(20), -1), x, borda - 3)
    if not desce:
        p = Image.fromarray(g)
        fringe(p, x0 + 2, x0 + LARG - 3, borda - 1, 21, 6)
        g = np.array(p)
    for l, x in ((-1, x0 - 5), (1, x0 + LARG)):
        poe(g, roda_fina(ang, desce, l), x, max(ys) - 2 * R + 1)
    return f, g


def chao(vista, s):
    """a sombra: debaixo do lastro inteiro e a elipse do boi, num tom só"""
    im = novo(W, H)
    yy, xx = np.mgrid[0:H, 0:W] + .5
    xx, yy = xx - OX, yy - OY
    fundo = int(COMP * PROF)
    x0, x1, y0, y1 = {"right": (-COMP - 1, 3, -5, 9), "down": (-17, 20, -fundo, 3), "up": (-17, 20, 0, fundo + 3)}[vista]
    cx, cy, a, b = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    m = np.abs((xx - cx) / a) ** 4 + np.abs((yy - cy) / b) ** 4 <= 1
    sx, sy, r, q, ang = s
    u, v = (xx - sx) * math.cos(ang) + (yy - sy) * math.sin(ang), -(xx - sx) * math.sin(ang) + (yy - sy) * math.cos(ang)
    im[m | ((u / r) ** 2 + (v / q) ** 2 <= 1)] = SOMBRA
    return im


def quadro(vista, k, anda, pose):
    ang = PI2 * .75 * k / QUADROS if anda else 0.0
    corpo = 1 if anda and k in (3, 4) else 0
    carga = 1 if anda and k in (4, 5) else 0                                 # a palha atrasa em relação à tábua
    f, g = lado(ang, corpo, carga) if vista == "right" else ponta(ang + .4, corpo, carga, vista == "down")
    a, s = bicho(vista, pose)
    tudo = novo(W, H)
    for camada in ((f, a, g) if vista == "up" else (f, g, a)):
        poe(tudo, camada, 0, 0)
    if vista != "up":
        g = np.where((a[..., 3:] > 0) & (g[..., 3:] > 0), a, g)              # o que o boi tapa da frente continua tapado
    return tudo, g, chao(vista, s)


NOME = {"right": "lado", "down": "baixo", "up": "cima"}
ASSENTO = {"right": (-10, -20), "down": (0, -25), "up": (0, -13)}            # pés do carroceiro, a partir da base
OLHA = {"right": "right", "down": "down", "up": "up"}


def folha():
    linhas, sombras, anims = [], [], {}
    for acao in ("parada", "andando"):
        for v in ("right", "down", "up"):
            qs = [quadro(v, k, acao == "andando", p) for k, p in enumerate(passo() if acao == "andando" else parado(v))]
            for nome, i in ((f"{acao}_{NOME[v]}", 0), (f"frente_{acao}_{NOME[v]}", 1)):
                anims[nome] = dict(row=len(linhas), frames=len(qs), fps=round(VEL / CICLO * QUADROS, 2) if acao == "andando" else 5, loop=True)
                linhas.append(np.concatenate([q[i] for q in qs], 1))
                sombras.append(np.concatenate([q[2] if i == 0 else novo(W, H) for q in qs], 1))
    return np.concatenate(linhas), np.concatenate(sombras), anims


def grava():
    im, so, anims = folha()
    Image.fromarray(im).save(os.path.join(PACK, "carroca_boi.png"))
    Image.fromarray(so).save(os.path.join(PACK, "carroca_boi_sombra.png"))
    j = dict(sheet="carroca_boi.png", shadow="carroca_boi_sombra.png", cell=[W, H], anchor=[OX, OY], passada=VEL, olha=1,
             assento={NOME[v]: list(p) for v, p in ASSENTO.items()}, assento_sobe=[3, 4], ordem=dict(lado=5, baixo=BOI_LONGE + 4, cima=int(COMP * PROF)),
             pe=dict(lado=[-58, -8, 116, 16], baixo=[-18, -24, 36, 54], cima=[-18, -BOI_CIMA - 10, 36, BOI_CIMA + 34]), anims=anims, generated_by="tools/sprites/carroca_boi.py")
    json.dump(j, open(os.path.join(PACK, "carroca_boi.json"), "w"), indent=1)
    return im, so, j


if __name__ == "__main__":
    im, so, j = grava()
    print(im.shape, {k: v["fps"] for k, v in j["anims"].items()})
