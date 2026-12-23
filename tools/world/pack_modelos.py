#!/usr/bin/env python3
"""Modelos de casa por cidade: ESPÉCIE moradora + BIOMA (tabela aprovada em 22/12).
A receita de cada casa está em tools/world/modelos.json; aqui só ficam as peças
que as receitas chamam. Saída no formato de pack_houses.py:
  images/pack/houses_<cidade>.png + .json + _night.png

Nada desenhado do zero: toda superfície é textura do projeto (MATERIAIS) lida como
degraus da rampa do material, enrolada na forma, e a luz (de cima/esquerda) só sobe
ou desce degraus da mesma rampa (docs/ARTE.md).
Origem das receitas: (0, 0) = base (chão no meio da frente), y negativo = para cima.

Uso: .venv/bin/python tools/world/pack_modelos.py [cidade ...]
"""
import json
import os
import sys

import numpy as np
from scipy import ndimage as nd
from PIL import Image

import pack_vila as V
from pack_doors import open_door
from pack_farm import fringe, hay_pile
from pack_houses import GLASS, night_overlay
from pack_vila import BARRO, MADEIRA, PACK, PALHA, PEDRA, REBOCO, SOMBRA, VERDE, corta, novo, poe, tom

RECEITAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "modelos.json")
TELA = LADO, OX, OY = 560, 280, 470      # tela de montagem e onde fica a base
FUNDURA = .5                             # quanto a profundidade encurta na vista 3/4
LUZ = np.array([-.52, .30, .80])         # x, para a frente, para cima
DEGRAUS = (-.10, .28, .62, .90)          # limites de luz: -2, -1, 0, +1, +2

V.FONTES.update({"vila": "images/pack/vila.png", "capim": "images/pack/Grass 2 layer.png",
                 "cog_vermelho": "images/items/icons/cogumelo_vermelho.png", "cog_marrom": "images/items/icons/cogumelo_marrom.png",
                 "cog_branco": "images/items/icons/cogumelo_branco.png", "cog_laranja": "images/items/icons/cogumelo_laranja.png", "chifres": "images/items/icons/chifres.png"})

RAMPAS = {
    "madeira": MADEIRA, "pedra": PEDRA, "barro": BARRO, "palha": PALHA, "reboco": REBOCO,
    "casca": [(58, 47, 41), (77, 52, 46), (99, 66, 56), (133, 101, 85), (157, 128, 104)],
    "musgo": [(55, 80, 79), (67, 103, 77), (83, 116, 68), (90, 123, 80), (118, 143, 93), (150, 158, 96)],
    "chapeu": [(77, 38, 38), (108, 58, 55), (138, 80, 74), (164, 106, 92), (178, 112, 96)],
    "chapeu_ocre": [(108, 58, 55), (131, 96, 66), (155, 116, 77), (186, 139, 94), (206, 176, 122)],
    "talo": [(133, 101, 85), (157, 135, 112), (180, 159, 125), (189, 177, 138), (206, 194, 156), (222, 214, 186)],
    "carapaca": [(77, 52, 46), (108, 58, 55), (131, 96, 66), (155, 116, 77), (186, 139, 94), (206, 176, 122)],
    "barro_cru": [(77, 52, 46), (99, 66, 56), (129, 87, 69), (155, 116, 77), (186, 139, 94)],
    "capim": [(52, 80, 58), (74, 104, 68), (92, 118, 72), (118, 143, 93)],
    "junco": [(70, 80, 54), (110, 114, 62), (145, 124, 68), (167, 150, 90)],
    "areia": [(212, 164, 102), (222, 176, 112), (229, 185, 120), (235, 194, 130), (242, 207, 146)],
    "terra_morta": [(58, 47, 64), (72, 60, 78), (88, 75, 92), (102, 88, 104)],
    # rampas de seis tons, na ordem de PEDRA (a pedra do pack troca de cor degrau a degrau)
    "telha_barro": [(77, 38, 38), (108, 58, 55), (138, 80, 74), (152, 92, 82), (178, 112, 96)],
    "telha_ardosia": [(46, 48, 56), (64, 67, 74), (84, 88, 94), (100, 104, 108), (124, 128, 130)],
    "telha_madeira": [(58, 44, 40), (77, 58, 50), (99, 74, 62), (114, 88, 72), (138, 110, 88)],
    "viga_escura": [(47, 31, 27), (68, 45, 38), (88, 58, 48), (108, 72, 61), (128, 90, 74)],
    "cal": [(150, 141, 127), (180, 172, 156), (209, 203, 188), (222, 217, 204)],
    "cal_rosa": [(148, 122, 108), (176, 148, 130), (202, 176, 154), (216, 194, 172)],
    "cal_ocre": [(143, 124, 92), (170, 150, 112), (196, 176, 134), (210, 193, 152)],
    "taipa": [(129, 87, 69), (155, 116, 77), (180, 144, 98), (194, 162, 114)],
    "pedra_cidade": [(108, 72, 61), (132, 118, 108), (156, 148, 134), (176, 169, 159), (194, 187, 174), (212, 205, 190)],
    "pedra_roca": [(99, 66, 56), (126, 104, 86), (150, 128, 104), (168, 148, 122), (184, 166, 138), (200, 184, 154)],
    "pedra_salao": [(58, 48, 50), (88, 76, 72), (116, 102, 92), (142, 128, 112), (166, 152, 132), (190, 178, 156)],
    "rocha_cinza": [(52, 46, 58), (76, 72, 82), (100, 96, 104), (124, 120, 124), (146, 142, 142), (170, 166, 162)],
    "pedra_neve": [(66, 72, 90), (92, 100, 118), (120, 130, 146), (146, 156, 170), (172, 182, 194), (198, 206, 214)],
    "pedra_clara": [(84, 80, 98), (122, 118, 132), (158, 154, 160), (190, 186, 184), (214, 211, 202), (234, 232, 220)],
    "pedra_escura": [(26, 24, 32), (40, 38, 48), (56, 54, 64), (74, 72, 80), (94, 92, 96), (116, 112, 112)],
    "madeira_escura": [(34, 28, 34), (48, 40, 44), (64, 54, 56), (82, 70, 68), (102, 88, 82), (122, 108, 98)],
    "telha_escura": [(26, 24, 32), (38, 36, 44), (52, 50, 56), (68, 65, 68), (86, 82, 82)],
    "telha_neve": [(110, 120, 134), (138, 150, 168), (186, 196, 210), (214, 222, 230), (238, 242, 246)],
    "gelo": [(92, 116, 140), (128, 156, 178), (166, 192, 208), (200, 220, 230), (236, 244, 248)],
    "pedra_nobre": [(120, 108, 108), (146, 136, 130), (172, 163, 152), (196, 188, 174), (214, 207, 192), (230, 225, 211)],
    "pedra_igreja": [(92, 84, 92), (122, 113, 116), (150, 141, 138), (174, 166, 158), (196, 189, 178), (216, 210, 198)],
    "ambar": [(122, 66, 34), (166, 96, 42), (206, 134, 58), (232, 172, 84), (248, 212, 136)],
    "cobre": [(44, 58, 60), (55, 80, 79), (68, 101, 92), (88, 125, 106), (122, 156, 130)],
    "folha_viva": [(48, 74, 50), (64, 96, 56), (84, 120, 62), (110, 146, 72), (146, 176, 88)],
    "pedra_brejo": [(50, 56, 52), (74, 80, 68), (100, 104, 86), (126, 128, 104), (152, 152, 124), (178, 176, 148)],
    "serpente": [(34, 52, 46), (48, 74, 58), (66, 98, 66), (96, 124, 74), (140, 152, 90), (186, 184, 122)],
    "barco": [(58, 47, 41), (84, 66, 54), (112, 88, 70), (140, 112, 88), (166, 138, 110), (190, 166, 136)],
    "ouro": [(110, 86, 52), (145, 124, 68), (186, 158, 78), (214, 190, 116), (236, 218, 158)],
    "vinho": [(58, 28, 38), (84, 36, 44), (112, 46, 52), (138, 62, 62), (164, 86, 78)],
    "gravetos": [(62, 46, 42), (86, 64, 54), (112, 86, 68), (138, 110, 84), (164, 136, 104), (186, 162, 128)],
    "neve": [(138, 150, 168), (186, 196, 210), (214, 222, 230), (238, 242, 246)],
    "ferrugem": [(77, 38, 38), (108, 58, 55), (138, 80, 74), (164, 106, 92), (178, 112, 96), (180, 152, 122)],
    # lote 2, leva 2: ferro das forjas, couro e osso dos clãs, pedra rubra, basalto e brasa
    "chapa": [(40, 42, 50), (58, 60, 68), (80, 82, 88), (104, 106, 110), (132, 132, 132), (162, 160, 154)],
    "oxido": [(62, 36, 32), (92, 52, 40), (126, 72, 50), (156, 96, 62), (182, 124, 84), (200, 152, 112)],
    "couro": [(77, 48, 40), (108, 70, 54), (138, 94, 68), (164, 118, 84), (188, 146, 106), (206, 172, 132)],
    "couro_escuro": [(58, 38, 36), (80, 54, 46), (104, 72, 58), (128, 92, 72), (152, 114, 88), (174, 138, 108)],
    "osso": [(92, 72, 66), (138, 118, 102), (176, 158, 132), (204, 190, 162), (226, 216, 192), (240, 234, 216)],
    "pedra_rubra": [(82, 42, 40), (114, 58, 48), (146, 78, 60), (174, 100, 74), (198, 128, 96), (218, 158, 124)],
    "basalto": [(18, 17, 22), (28, 27, 33), (41, 39, 46), (55, 53, 60), (74, 71, 77), (99, 96, 100)],
    "brasa": [(30, 24, 32), (52, 32, 38), (84, 42, 42), (126, 54, 44), (172, 78, 48), (214, 118, 62), (238, 172, 100)],
    "pedra_quente": [(32, 22, 30), (50, 34, 40), (70, 46, 50), (88, 60, 62), (106, 80, 80), (126, 104, 104)],
    "mangue": [(44, 52, 44), (54, 56, 44), (67, 69, 51), (80, 86, 58)],
    "mata": [(50, 78, 54), (62, 90, 60), (72, 101, 65), (82, 111, 69)],
    "cinza_chao": [(44, 40, 42), (58, 53, 54), (72, 67, 67), (88, 82, 80)],
    "terra_rubra": [(122, 68, 48), (146, 82, 58), (160, 94, 66), (174, 108, 76)],
}


# ─── materiais: recorte -> degraus (inteiros) que se repetem ─────────────────

def degraus(im, cortes):
    return np.searchsorted(cortes, V.luz(im)).astype(int)


def espelha(t, eixos=(0, 1)):
    for e in eixos:
        t = np.concatenate([t, np.flip(t, e)], e)
    return t


def _liso():
    """reboco das casas: pintas claras raras"""
    t = degraus(corta("casas", 62, 178, 92, 190), (150, 185))
    return espelha(np.where(t > 1, 1, 0))


def _casca():
    """cordões da raiz do toco grande (Forgotten Memories)"""
    t = degraus(corta("fm_props", 267, 158, 311, 176), (52, 66, 88)) - 1
    v = t[:, ::-1]                                                 # fiadas desencontradas: sem desenho repetido
    return np.concatenate([np.roll(np.concatenate([a, b], 1), d, 1) for a, b, d in ((t, v, 0), (v, t, 13), (t, v, 31), (v, t, 58))])


def _folhas():
    """hera do muro (magecity)"""
    return espelha(degraus(corta("maga", 97, 834, 125, 894), (70, 95, 130)), (1,)) - 2


def _copa():
    """tufos do arbusto do pack"""
    return espelha(degraus(corta("plantas", 834, 50, 866, 74), (70, 95, 125))) - 2


def _placa():
    """anel de blocos da torre do pack (Wall.png): quina clara, junta, fio escuro"""
    t = degraus(V.sem_musgo(corta("wall", 733, 497, 829, 529)), (90, 125, 150, 170))
    return np.array([-4, -3, -2, 0, 1])[t]


def _lamela():
    t = np.zeros((1, 6), int)
    t[0] = (0, 0, -1, 0, 0, -2)
    return t


def _tijolo():
    """fiadas da muralha do pack (Wall.png), sem as manchas"""
    return degraus(V.sem_musgo(corta("wall", 40, 449, 320, 497)), (90, 125, 150, 170)) - 3


def _telha():
    """fiadas do telhado de quatro águas das casas do pack"""
    t = degraus(corta("casas", 1560, 470, 1608, 502), (170, 210)) - 1
    return t


def _escama():
    """uma telha só do mesmo telhado, para girar no torno"""
    return material("telha")[6:14, 7:19]


def _gravetos():
    """a casca do pack deitada: feixes de galho trançados"""
    t = _casca().T
    return np.concatenate([t, np.roll(t, 7, 1)], 0)


SALGUEIRO = {(150, 131, 37): 2, (111, 114, 39): 1, (82, 87, 38): 0, (94, 100, 49): 0}
VAZIO = -99


def _cortina():
    """folhagem caída do salgueiro grande (Forgotten Memories): cortina de pontas soltas"""
    c = corta("fm_props", 418, 118, 474, 172)
    n = np.full(c.shape[:2], VAZIO)
    for k, v in SALGUEIRO.items():
        n[(c[..., :3] == k).all(-1) & (c[..., 3] == 255)] = v
    return np.concatenate([n, n[:, ::-1]], 1)


# linhas do pé que ficam inteiras quando a fiada é mais curta que o recorte
PE = {"escama": 1, "folhao": 1, "placa": 5, "cortina": 24, "tijolo": 1, "telha": 1}
def _tabua():
    """tábuas em pé do píer"""
    t = V.deita(V.tabuas(240, 12))
    l = V.luz(t)
    return np.searchsorted(np.quantile(l, (.12, .45)), l) - 1


def _folhao():
    """folhas grandes sobrepostas: ponta para baixo, nervura clara, vão na sombra"""
    yy, xx = np.mgrid[0:14, 0:16]
    d, meia = np.abs(xx - 7.5), 8 * np.sqrt(np.clip(1 - (yy / 13.5) ** 2, 0, 1))
    return np.where(d > meia, -2, np.where(d > meia - 1.4, -1, (d < 1) * 1)) + (yy < 2) * -1


def _cobra():
    """couro de serpente: losangos"""
    yy, xx = np.mgrid[0:10, 0:10]
    a, b = (xx + yy) % 10, (xx - yy) % 10
    return np.where((a < 2) | (b < 2), -1, np.where((a == 6) & (b > 3), 1, 0))


def chapa(u, v):
    """chapas de ferro rebitadas (24x16), cada fiada desencontrada; uma ou outra amassada"""
    u, v = np.floor(u).astype(int), np.floor(v).astype(int)
    f, k = v // 16, v % 16
    x = u + f % 2 * 12
    a = x % 24
    r = ruido(x // 24 * 5 + 700, f * 5 + 700)
    rebite = np.isin(a, (3, 11, 20)) & np.isin(k, (3, 13))
    return np.where((k == 15) | (a == 23), -2, np.where((k == 0) | (a == 0), 1, 0)) + rebite * 1 + (r > .3) * 1 - (r < -.3) * 1


def bloco(u, v):
    """cantaria de gigante: pedras de 18 px de alto e 24 a 40 de largo, quina clara e lascas"""
    u, v = np.floor(u).astype(int), np.floor(v).astype(int)
    f, k = v // 18, v % 18
    x = (u + f % 4 * 37) % 128
    q = np.searchsorted((0, 34, 58, 98), x, side="right") - 1
    a = x - np.array((0, 34, 58, 98))[q]
    fim = np.array((34, 24, 40, 30))[q] - 1
    r = ruido(q * 7 + 300, f % 4 * 9 + 300)
    g = ruido(u % 128, v % 72, 3)
    junta = (k == 17) | (a == fim) | ((k >= 16) & (a >= fim - 1)) | ((k == 0) & (a == 0))
    return np.where(junta, -2, (k == 0) * 1 + (a == 0) - (k == 16)) + (r > .22) - (r < -.22) + (~junta & (g > .475)) * 1 - (~junta & (g < -.475)) * 1


def couro(u, v):
    """peles costuradas: remendos de ~26 px com costura torta, pontos claros e pelo"""
    u, v = np.floor(u).astype(int), np.floor(v).astype(int)
    f0 = (v + np.round(2.2 * np.sin(u * 2 * np.pi / 32))).astype(int)
    f, k = f0 // 26, f0 % 26
    x = u + f * 11 + np.round(1.6 * np.sin(v * .5)).astype(int)
    a, q = x % 30, x // 30
    r = ruido(q * 5 + 400, f * 5 + 400)
    costura = (k == 0) | (a == 0)
    ponto = ((k <= 2) & (u % 5 == 0)) | ((a <= 2) & (v % 5 == 0))
    pelo = ruido(u * 3, v, 4) > .5
    return np.where(ponto, 1, np.where(costura, -2, 0)) + ((r > .2) * 1 - (r < -.2) * 1 - pelo * 1) * ~costura


def grade(f, w, h):
    """função (u, v) -> recorte que se repete"""
    return lambda: f(*np.meshgrid(np.arange(w), np.arange(h))).astype(int)


MATERIAIS = {"chapa": grade(chapa, 48, 32), "bloco": grade(bloco, 128, 72), "couro": grade(couro, 480, 104), "metal": lambda: np.zeros((1, 1), int), "folhao": _folhao, "cobra": _cobra, "tabua": _tabua, "escama": _escama, "cortina": _cortina, "liso": _liso, "casca": _casca, "folhas": _folhas, "copa": _copa, "placa": _placa, "lamela": _lamela, "tijolo": _tijolo, "telha": _telha, "gravetos": _gravetos}
_tex = {}


def material(nome):
    if nome not in _tex:
        _tex[nome] = MATERIAIS[nome]()
    return _tex[nome]


def ruido(a, b, k=3):
    """-0,5..0,5 fixo por célula de k px (borda de luz sem ficar de régua)"""
    a, b = np.floor(np.asarray(a) / k).astype(np.int64), np.floor(np.asarray(b) / k).astype(np.int64)
    n = (a * 374761393 + b * 668265263) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 1023) / 1023. - .5


def ruido_suave(a, b, k):
    """ruido sem quadrado: interpola as células de k px e quebra a beira com 1 px"""
    fa, fb = (np.asarray(a) / k) % 1, (np.asarray(b) / k) % 1
    fa, fb = fa * fa * (3 - 2 * fa), fb * fb * (3 - 2 * fb)
    return (ruido(a, b, k) * (1 - fa) + ruido(a + k, b, k) * fa) * (1 - fb) \
        + (ruido(a, b + k, k) * (1 - fa) + ruido(a + k, b + k, k) * fa) * fb + ruido(a, b, 1) * .12


def pinta(T, sx, sy, chave, cor, nivel):
    """pontos 3D já projetados: o mais perto de quem vê fica por cima"""
    o = np.argsort(chave, kind="stable")
    X, Y = OX + np.round(sx[o]).astype(int), OY + np.round(sy[o]).astype(int)
    r = np.array(cor, np.uint8)
    T[Y, X, :3] = r[np.clip(nivel[o], 0, len(r) - 1)]
    T[Y, X, 3] = 255


# ─── peças ───────────────────────────────────────────────────────────────────

def curva(pts, passo=.3):
    """pontos -> linha suave (Catmull-Rom) a cada ~passo px; todas as colunas acompanham"""
    p = np.array(pts, float)
    p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        n = max(2, int(np.hypot(*(c - b)[:2]) / passo))
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(out + [p[-2:-1]])


def torno(T, em, perfil, mat, cor, base, reto=False, fiada=0, larg=0, ondas=None, manchas=(), luz=0., giro=0, frente=False, corte=None, enterra=0., musgo="musgo"):
    """perfil [[raio, altura], ...] (de baixo para cima) girado em volta do eixo.
    fiada/larg: placas em anéis, cada anel com um número inteiro delas.
    ondas [n, força, altura]: raízes/gomos que somem até a altura.
    frente: só a metade virada para quem vê (anel em volta do que já está desenhado).
    corte [[x, altura], ...]: torre partida, nada passa desta linha (dentada em pedras de 8 px).
    enterra > 0: nasce de dentro do que já está desenhado (ver brota)."""
    if enterra:
        R = novo(LADO, LADO)
        torno(R, em, perfil, mat, cor, base, reto, fiada, larg, ondas, manchas, luz, giro, frente, corte)
        brota(T, R, enterra, musgo)
        return
    t = material(mat)
    p = curva(perfil) if not reto else np.concatenate(
        [np.linspace(a, b, max(2, int(np.hypot(b[0] - a[0], b[1] - a[1]) / .3)))
         for a, b in zip(np.array(perfil, float), np.array(perfil, float)[1:])])
    dr, dz = np.gradient(p[:, 0]), np.gradient(p[:, 1])
    n = np.hypot(dr, dz) + 1e-9
    v = np.concatenate([[0], np.cumsum(np.hypot(np.diff(p[:, 0]), np.diff(p[:, 1])))])
    rmax = p[:, 0].max()
    ang = np.linspace(0, 2 * np.pi, int(rmax * 2 * np.pi * 2.6), endpoint=False)
    A, R = np.meshgrid(ang, p[:, 0])
    Z, N1, N2, S = (np.broadcast_to(c[:, None], A.shape) for c in (p[:, 1], dz / n, -dr / n, v))
    rel = np.zeros_like(A)
    if ondas:
        k, forca, alt = ondas
        some = np.clip(1 - Z / alt, 0, 1) ** 1.6
        rel = np.cos(k * A + giro)
        R = R * (1 + forca * some * rel)
        rel = -k * forca * some * np.sin(k * A + giro)            # inclinação do gomo
    if fiada:
        pe = min(PE[mat], fiada - 1)
        t = np.concatenate([t[:fiada - pe], t[-pe:]]) if t.shape[0] > fiada else t
        q = np.floor(S / fiada).astype(int)
        raio = np.maximum.reduceat(p[:, 0], np.unique(q[:, 0], return_index=True)[1])[q - q.min()]
        quantas = np.maximum(np.round(2 * np.pi * raio / larg), 1)
        U = (A / (2 * np.pi) * quantas + .5 * (q % 2)) * larg
        VV = fiada - 1 - (S % fiada)
    else:
        U, VV = (A - np.pi / 2) * R, -S
    nivel = t[np.floor(VV).astype(int) % t.shape[0], np.floor(U).astype(int) % t.shape[1]]
    na = A - np.arctan(rel) if ondas else A
    lum = LUZ[0] * np.cos(na) * N1 + LUZ[1] * np.sin(na) * N1 + LUZ[2] * N2 + luz
    lum = lum + ruido(U, S) * .06
    cheio = (nivel != VAZIO) & (~np.array(frente) | (np.sin(A) >= 0))
    nivel = base + nivel + np.searchsorted(DEGRAUS, lum) - 2
    x, y = R * np.cos(A), R * np.sin(A)
    if corte:
        cx, cz = np.array(corte, float).T
        teto = np.floor(np.interp(np.floor(x / 9) * 9 + 4, cx, cz) / 8) * 8
        cheio = cheio & (Z <= teto)
        nivel = nivel + (Z > teto - 2) * 2
    pinta(T, em[0] + x[cheio], em[1] + (y * FUNDURA - Z)[cheio], (y + Z * FUNDURA)[cheio], RAMPAS[cor], nivel[cheio])
    for graus, frac, tam, mc, mb in manchas:
        i = int(frac * (len(p) - 1))
        g = np.radians(graus)
        c = np.array([p[i, 0] * np.cos(g), p[i, 0] * np.sin(g), p[i, 1]])
        d = np.sqrt((x - c[0]) ** 2 + (y - c[1]) ** 2 + (Z - c[2]) ** 2)
        d = d + ruido(U, S, 2) * 1.6
        m = d < tam
        nv = mb + np.searchsorted(DEGRAUS, lum[m]) - 2 - (d[m] > tam - 1.3)
        chave = y + Z * FUNDURA
        # só a face virada para quem vê
        frente = (np.sin(A) * N1 + N2 * FUNDURA)[m] > .02
        pinta(T, em[0] + x[m][frente], em[1] + (y * FUNDURA - Z)[m][frente], chave[m][frente], RAMPAS[mc], nv[frente])


def brota(T, R, enterra, musgo="musgo"):
    """cola em T o tronco R que nasce do musgo já desenhado: sombra no musgo e tufos que
    sobem pelo pé em alturas diferentes, mais altos nos lados que somem na curva do monte"""
    yy, xx = np.mgrid[0:LADO, 0:LADO]
    m, tinha = R[..., 3] > 0, T[..., 3] == 255
    pe = LADO - 1 - np.argmax(m[::-1], 0)                          # última linha do tronco em cada coluna
    x = xx[0]
    sobe = enterra * (9 + 9 * ruido(x, x * 0 + 7, 7) + 9 * ruido(x, x * 0 + 31, 2))
    alto = pe[None] - yy                                           # px acima do pé
    come = m & tinha & (alto < sobe)
    for dx, dy in ((3, 5), (2, 2)):
        escurece(T, np.roll(np.roll(m & ~come, dy, 0), dx, 1) & ~(m & ~come) & tinha)
    fica = m & ~come
    T[fica] = R[fica]
    escurece(T, fica & (alto < sobe + 2) & tinha)                  # contato do tufo na casca


def raiz(T, pontos, mat="casca", cor="casca", base=2, luz=0., enterra=0., musgo="musgo"):
    """tronco/raiz/galho: textura corrida ao longo de [[x, y, raio], ...].
    enterra > 0: a raiz sai de dentro do que já está desenhado: sombra no que está
    embaixo, beira comida pelo musgo e trechos cobertos por ele."""
    t = material(mat)
    p = curva(pontos, .4)
    d = np.gradient(p[:, :2], axis=0)
    d /= np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-9
    v = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))])
    R = novo(LADO, LADO)
    corre, lado = np.zeros((LADO, LADO)), np.full((LADO, LADO), 9.)
    for i in range(len(p)):
        r = max(p[i, 2], .6)
        r *= 1 + .16 * np.sin(v[i] * .21 + p[0, 0]) + .10 * np.sin(v[i] * .53)   # nós: a grossura varia
        o = np.arange(-r, r + .01, .4)
        nx, ny = -d[i, 1], d[i, 0]
        f = o / r
        alto = np.sqrt(np.clip(1 - f * f, 0, 1))
        lum = f * (nx * LUZ[0] - ny * -.75) + alto * .55 + luz
        nivel = base + t[int(v[i]) % t.shape[0], np.floor(o + 200).astype(int) % t.shape[1]] \
            + np.searchsorted(DEGRAUS, lum) - 2
        X = OX + np.round(p[i, 0] + o * nx).astype(int)
        Y = OY + np.round(p[i, 1] + o * ny).astype(int)
        R[Y, X, :3] = np.array(RAMPAS[cor], np.uint8)[np.clip(nivel, 0, len(RAMPAS[cor]) - 1)]
        R[Y, X, 3] = 255
        corre[Y, X], lado[Y, X] = v[i], np.abs(o)
        lado[Y, X] = r - lado[Y, X]                                # distância até a beira
    m = R[..., 3] > 0
    if enterra:
        tinha = T[..., 3] == 255
        yy, xx = np.mgrid[0:LADO, 0:LADO]
        for dx, dy in ((4, 5), (2, 3)):                            # sombra projetada, mais funda junto da raiz
            q = np.roll(np.roll(m, dy, 0), dx, 1) & ~m & tinha
            escurece(T, q)
        come = lado < 1.2 + 2.2 * (ruido(xx, yy, 3) + .5)          # beira irregular, mordida pelo musgo
        onda = np.sin(corre * .16 + p[0, 1]) * .5 + np.sin(corre * .067 + p[0, 0] * .3) * .5
        cobre = onda + ruido_suave(xx, yy, 6) * 1.1 > 1.25 - 1.5 * enterra
        m &= ~(tinha & (come | cobre))
        f = material("cortina")                                    # tufo que cai por cima da raiz
        g = np.array(RAMPAS[musgo], np.uint8)
        sobe = tinha & (R[..., 3] > 0) & cobre
        n = f[(yy * 1 + 20) % f.shape[0], (xx * 1) % f.shape[1]]
        n = np.where(n == VAZIO, 0, n) + 2
        T[sobe, :3] = g[np.clip(n[sobe], 0, len(g) - 1)]
        q = np.roll(sobe, 2, 0) & m & ~sobe                        # sombra do tufo na casca
        T[m] = R[m]
        escurece(T, q)
        return
    T[m] = R[m]


def arco_mascara(w, h):
    r = w / 2
    yy, xx = np.mgrid[0:h, 0:w]
    return (yy >= r) | ((xx + .5 - r) ** 2 + (yy + .5 - r) ** 2 <= r * r)


def folhas(w, h):
    """folha dupla do chalé; vão maior que ele repete tábua (6 px) e o pano entre as ferragens"""
    f = corta("casas", 84, 211, 112, 256)
    n, k = max(0, w - 28) // 12, max(0, h - 45)
    f = np.concatenate([f[:, :1], np.tile(f[:, 1:7], (1, n, 1)), f[:, 1:27], np.tile(f[:, 21:27], (1, n, 1)), f[:, 27:]], 1)
    f = np.concatenate([f[:23], np.repeat(f[23:24], k, 0), f[23:]])
    c = f.shape[1]
    return np.concatenate([f[:, :w // 2], f[:, c - (w - w // 2):]], 1)[len(f) - h:].copy()


def porta(T, em, tam, moldura="casca", grossa=4, soleira=True, arco="redondo"):
    """folha dupla das casas do pack (tábuas, ferragem, puxador) num vão w x h"""
    w, h = tam
    f = folhas(w, h)
    m = ARCO[arco](w, h)
    # moldura do topo do chalé que sobrou no canto: vira tábua da mesma coluna
    claro = np.isin(np.arange(h), np.arange(0, w // 2 + 2))[:, None] & (V.luz(f) > 110)
    f[claro] = np.broadcast_to(f[w // 2 + 4][None], f.shape)[claro]
    f[~m] = 0
    x, y = em
    if moldura == "casca":
        r = w / 2 + grossa * .5
        pts = [[x - r, y, grossa * .8], [x - r, y - h + w * .55, grossa * .62], [x - r * .72, y - h + w * .13, grossa * .6],
               [x, y - h - grossa * .55, grossa * .62], [x + r * .72, y - h + w * .13, grossa * .6],
               [x + r, y - h + w * .55, grossa * .62], [x + r, y, grossa * .8]]
        cola(T, f, x - w // 2, y - h)
        raiz(T, pts, base=3)
    else:
        g = np.zeros((h + grossa, w + 2 * grossa, 4), np.uint8)
        M = ARCO[arco](w + 2 * grossa, h + grossa)
        yy, xx = np.mgrid[0:h + grossa, 0:w + 2 * grossa]
        ang = np.where(yy < w / 2 + grossa, np.degrees(np.arctan2(yy - w / 2 - grossa, xx - w / 2 - grossa + .5)) // 22,
                       (yy - w // 2) // 7)
        r = np.array(RAMPAS[moldura], np.uint8)
        g[..., :3] = r[np.where(ang % 2 == 0, len(r) - 2, len(r) - 3)]
        g[M, 3] = 255
        g[~M] = 0
        cola(T, g, x - w // 2 - grossa, y - h - grossa)
        cola(T, f, x - w // 2, y - h)
    cola(PORTA, f, x - w // 2, y - h)
    if soleira:
        s = V.repete(corta("casas", 80, 258, 116, 262), w + 12, 4)
        cola(T, s, x - (w + 12) // 2, y - 1)


def cola(T, im, x, y):
    poe(T, im, OX + int(round(x)), OY + int(round(y)))


def janela(T, em, tipo="redonda"):
    x, y = em
    if tipo == "redonda":                                          # olho do frontão do chalé
        im = corta("casas", 87, 145, 108, 168)
        h, w = im.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        im[(xx - 10) ** 2 + (yy - 11) ** 2 > 90] = 0
        cola(T, im, x - 10, y - 11)
    else:                                                          # vidraça das casas do pack
        cola(T, corta("casas", 702, 319, 722, 345), x - 10, y - 13)


def recorte(T, em, folha, caixa, cor=None, cortes=None, espelho=False, contorno=0, trocas=(), brilha=False, pedra=None, ate=256):
    """pedaço pronto do projeto; em = pé no meio; ate = joga fora o que for mais claro que isso"""
    im = corta(folha, *caixa)
    if contorno:
        im = V.descasca(im, contorno, 1)
    im = degrau_pedra(im, pedra) if pedra else V.solido(im)
    im[V.luz(im) > ate] = 0
    if cor:
        im = V.rampa(im, RAMPAS[cor] if isinstance(cor, str) else cor, cortes)
    im = V.troca(im, {tuple(a): tuple(b) for a, b in trocas})
    if espelho:
        im = V.vira(im)
    x, y = em[0] - im.shape[1] / 2, em[1] - im.shape[0]
    cola(T, im, x, y)
    if brilha:                                                     # brilho pequeno da noite: só a parte clara
        im[V.luz(im) < 90] = 0
        cola(NOITE, im, x, y)


NOITE = novo(LADO, LADO)
PORTA = novo(LADO, LADO)
_ABAIXO = {}
for _r in RAMPAS.values():
    for _a, _b in zip(_r, _r[1:]):
        _ABAIXO.setdefault(_b, _a)


def escurece(T, m):
    antes = T[..., :3].copy()
    for c in np.unique(antes[m], axis=0):
        T[m & (antes == c).all(-1), :3] = _ABAIXO.get(tuple(int(v) for v in c), tuple(c))


def sombra(T, elipse=None, caixa=None, passos=1):
    """um degrau abaixo na rampa de cada material, dentro da elipse [x, y, rx, ry]"""
    yy, xx = np.mgrid[0:LADO, 0:LADO]
    if elipse:
        x, y, rx, ry = elipse
        m = ((xx - OX - x) / rx) ** 2 + ((yy - OY - y) / ry) ** 2 + ruido(xx, yy, 2) * .10 <= 1
    else:
        x0, y0, x1, y1 = caixa
        m = (xx >= OX + x0) & (xx < OX + x1) & (yy >= OY + y0) & (yy < OY + y1)
    m &= T[..., 3] == 255
    for _ in range(passos):
        escurece(T, m)


def aneis(T, em, fiadas, mat="placa", cor="carapaca", base=3, larg=26, barriga=3, saia=4):
    """fiadas que se sobrepõem, de baixo para cima: [raio, altura] do pé e do topo.
    barriga = quanto a fiada estufa (borda recortada); saia = quanto desce sobre a de baixo."""
    for i, (r0, z0, r1, z1) in enumerate(fiadas):
        s = saia if i else 0
        c = np.hypot(r0 - r1, z1 - z0) + 1e-9
        nx, nz = (z1 - z0) / c, (r0 - r1) / c
        pe = [r0 + nz * s * .4 + 1, z0 - s]
        perfil = [pe] + [[r0 + (r1 - r0) * f + nx * barriga * g, z0 + (z1 - z0) * f + nz * barriga * g]
                         for f, g in ((.12, .75), (.45, 1), (.8, .5), (1, 0))]
        torno(T, em, perfil, mat, cor, base, fiada=int(c + s + barriga + 2), larg=larg, giro=0)


# madeira de rio e palha (palafita)

def estacas(T, xs, y0, y1, larg=7):
    for x in xs:
        cola(T, V.estaca(y1 - y0, larg), x - larg // 2, y0)


def deque(T, x0, x1, y0, y1, altura, vao=30):
    """tablado sobre estacas: tampo de y0 a y1 (tábuas do píer), viga e pés até o chão"""
    w, fundo = x1 - x0, y1 - y0
    cheio = novo(w, altura)
    cheio[:] = SOMBRA
    cheio[-3:, ::2] = 0
    cola(T, cheio, x0, y1)
    n = max(2, round((w - 7) / vao) + 1)
    pes = [int(round(v)) for v in np.linspace(x0 + 4, x1 - 5, n)]
    atras = tom(V.estaca(altura - 8, 7), -1)
    for a, b in zip(pes, pes[1:]):
        cola(T, atras, (a + b) // 2 - 3, y1)
    d = V.repete(V.deita(V.tabuas(min(fundo, 240), 16)), w, fundo)
    cola(T, d, x0, y0)
    cola(T, tom(V.viga(w), -1), x0, y1 + 1)
    faixa = novo(w, 1)
    faixa[:] = MADEIRA[4] + (255,)
    cola(T, faixa, x0, y1)
    for x in pes:
        cola(T, V.estaca(altura + 6), x - 3, y1 - 5)


def passarela(T, a, b, barriga=5, fundo=9):
    """ponte de corda entre dois pontos: tábuas do píer descendo no meio, corda em cima e embaixo"""
    (x0, y0), (x1, y1) = a, b
    w = x1 - x0
    t = V.repete(V.deita(V.tabuas(48, 16)), w, fundo)
    for i in range(w):
        v = i / (w - 1)
        y = int(round(y0 + (y1 - y0) * v + barriga * 4 * v * (1 - v)))
        cola(T, t[:, i:i + 1], x0 + i, y)
        cola(T, tom(t[-1:, i:i + 1], -2), x0 + i, y + fundo)
        cola(T, tom(t[:1, i:i + 1], -2), x0 + i, y - 11)
        if i % 12 == 3:
            cola(T, tom(np.repeat(t[:1, i:i + 1], 11, 0), -1), x0 + i, y - 11)


def parede(T, x0, x1, y0, y1, vigas=()):
    """tábuas em pé entre vigas de tora"""
    w, h = x1 - x0, y1 - y0
    t = tom(V.deita(V.tabuas(240, 12)), 1)
    cola(T, V.repete(t, w, h), x0, y0)
    cola(T, V.viga(w), x0, y1 - 4)
    for x in [x0, x1 - 7] + [x0 + v for v in vigas]:
        cola(T, V.repete(V.poste(7)[-12:-4], 7, h), x, y0)


def palha(T, em, canto, beiral, topo, alto, recuo=16, barco=6, fiada=13, cor="palha", base=1, pontas=(9, 5)):
    """telhado de quatro águas de feixes amarrados (fiadas da cortina do salgueiro).
    canto = metade da largura no canto da frente; beiral = no canto de trás, que fica
    `recuo` px mais alto; topo = metade da cumeeira, com as pontas `barco` px acima."""
    f = material("cortina")
    fh, fw = f.shape
    r = np.array(RAMPAS[cor], np.uint8)
    n, M = int(np.ceil(alto / fiada)), beiral + 2
    yy, xx = np.mgrid[-alto - barco - 2:12, -M:M + 1]
    ax = np.abs(xx)
    h = np.clip(-yy / alto, 0, 1)
    espigao = canto + (topo - canto) * h                           # linha entre a água da frente e a do lado
    fora = beiral + (topo - beiral) * np.clip((-yy - recuo) / (alto - recuo), 0, 1)
    lado = ax > espigao
    q = np.clip((ax - espigao) / (beiral - canto), 0, 2)
    t = np.round(-yy - np.where(lado, q * recuo, 0) + np.where(lado, 0, 3 * (1 - (xx / canto) ** 2) * (1 - h))).astype(int)
    niv, dono = np.full(t.shape, VAZIO), np.full(t.shape, -1)
    u = np.where(lado, np.sign(xx) * (canto + (ax - espigao) * 2), xx * canto / np.maximum(espigao, 1)).astype(int)
    for i in range(n + 1):
        k = t - i * fiada + 9
        ok = (k >= 0) & (k < fh)
        v = np.where(ok, f[np.clip(fh - 1 - k, 0, fh - 1), (u + M + i * 23) % fw], VAZIO)
        pinga = v != VAZIO
        niv, dono = np.where(pinga, np.maximum(v, 1), niv), np.where(pinga, i, dono)
    sob = np.zeros(t.shape, bool)                                  # sombra curta que cada fiada faz na de baixo
    for d in (1, 2):
        sob[d:] |= dono[:-d] > dono[d:]
    niv = np.where(sob, 0, niv) + base - 1 + ((h + ruido(xx, yy, 4) * .5 - xx / topo * .25 > .82) & ~lado) + (lado & (xx < 0) & ~sob)
    niv = np.where(lado & (xx > 0), np.minimum(niv, 1) - (h + ruido(xx, yy, 3) * .9 < .12), niv)
    niv = np.where(~lado & (h < .16) & (ruido(xx, yy, 2) > -.1), niv - 1, niv)   # beiral na sombra
    teto = alto + barco * np.clip(ax / np.maximum(topo, 1), 0, 1) ** 2
    ok = (dono >= 0) & (-yy <= teto) & (ax <= fora + ruido(yy + 500, xx * 0, 3) * 3)
    Y, X = OY + em[1] + yy[ok], OX + em[0] + xx[ok]
    T[Y, X, :3] = r[np.clip(niv[ok], 0, len(r) - 1)]
    T[Y, X, 3] = 255
    x, y = em
    pts = [[x - topo - pontas[0], y - alto - barco - pontas[1], 2.4], [x - topo * .5, y - alto - barco * .3, 3.6], [x, y - alto, 3.8],
           [x + topo * .5, y - alto - barco * .3, 3.6], [x + topo + pontas[0], y - alto - barco - pontas[1], 2.4]]
    raiz(T, pts)                                                   # tora da cumeeira, com as pontas para fora


def rampa_tabua(T, em, larg, alto):
    """rampa de tábuas do tablado ao chão, com viga dos dois lados"""
    x, y = em
    cola(T, V.deque_v(larg, -(-alto // 8), 2)[:alto], x - larg // 2, y - alto)
    v = V.deita(V.viga(alto))
    cola(T, v, x - larg // 2 - 4, y - alto)
    cola(T, tom(v, -1), x + larg // 2 - 1, y - alto)


def toldo(T, em, listra="barro", postes=30):
    """toldo de feira da vila (pack_vila) em duas varas"""
    x, y = em
    a, b = {"barro": ((BARRO[2], BARRO[3], BARRO[1]), (PEDRA[4], PEDRA[5], PEDRA[3])),
            "palha": ((PALHA[1], PALHA[2], PALHA[0]), (PEDRA[4], PEDRA[5], PEDRA[3]))}[listra]
    for k in (-32, 29):
        for d in range(6):                                         # sombra do pé da vara
            poe(T, V.sombra(2, 2), OX + x + k + d, OY + y - 2 + d // 3)
        cola(T, V.vara(postes), x + k, y - postes)
    im = V.toldo(a, b)
    cola(T, im, x - 34, y - postes - 20)


def vila(T, em, id):
    """peça pronta de images/pack/vila.png pela base"""
    m = json.load(open(os.path.join(PACK, "vila.json")))
    v = next(q for q in m["variants"] if q["id"] == id)
    x, y, w, h = v["rect"]
    im = np.array(Image.open(os.path.join(PACK, "vila.png")).convert("RGBA"))[y:y + h, x:x + w]
    cola(T, im, em[0] - v["base"][0], em[1] - v["base"][1])


def lanterna(T, em):
    im = V.lanterna()
    cola(T, im, em[0] - 6, em[1])
    im[V.luz(im) < 150] = 0                                        # vidro aceso
    cola(NOITE, im, em[0] - 6, em[1])


# pedra solta, penhasco, muro e telhado de duas águas

def degrau_pedra(im, cor):
    """pedra do pack -> a mesma pedra noutra rampa de seis tons (o musgo sai)"""
    im = V.solido(V.sem_musgo(im))
    n = np.searchsorted((90, 125, 150, 168, 184), V.luz(im))
    im[..., :3] = np.array(RAMPAS[cor], np.uint8)[np.clip(n, 0, len(RAMPAS[cor]) - 1)]
    return im


def capa(T, cor, alto, falha=.3, onde=None):
    """cobertura assentada em cima (neve, musgo, areia, cinza): desce mais onde a peça é
    larga, com beira irregular e um tom de sombra no fim"""
    r = RAMPAS[cor]
    cheio = (T[..., 3] > 0) if onde is None else onde
    fundo = np.cumsum(cheio, 0)                                    # px desde o alto da silhueta
    yy, xx = np.mgrid[0:T.shape[0], 0:T.shape[1]]
    n = ruido(xx[0], xx[0] * 0 + alto, 5) + ruido(xx[0], xx[0] * 0 + 40, 2) * .5
    corpo = np.minimum(cheio.sum(0) / 22, 1)
    desce = np.where(n + .5 > falha, alto * corpo * (.55 + n * .7), 0).astype(int)
    m = cheio & (fundo <= desce)
    tom_ = np.where(fundo >= desce, 0, np.where((fundo <= desce * .5) & (ruido(xx, yy, 2) > -.2), len(r) - 1, len(r) - 2))
    T[m, :3] = np.array(r, np.uint8)[tom_[m]]
    beira = cheio & (fundo == desce + 1) & (desce > 0)
    T[beira, :3] = (T[beira, :3] * .72).astype(np.uint8)


BLOCOS = [(1, 448, 32, 478), (34, 481, 65, 512), (0, 480, 33, 512), (33, 450, 64, 478)]


def penhasco(T, em, perfil, cor="rocha_cinza", semente=1, neve=0, fiada=74):
    """monte de rocha: fiadas do paredão do pack (Wall.png) recortadas pelo perfil
    [[x, altura], ...], com pedras inteiras fechando toda a beira"""
    r = np.random.default_rng(semente)
    x, y = em
    px, pz = np.array(perfil, float).T
    par = degrau_pedra(corta("wall", 1120, 192, 1376, 318), cor)
    M = novo(LADO, LADO)
    yy, xx = np.mgrid[0:LADO, 0:LADO]
    alto = np.interp(xx - OX - x, px, pz, left=0, right=0)
    dentro = (OY + y - yy <= alto - 5) & (alto > 0)
    topo = int(pz.max())
    for k in range(int(np.ceil(topo / fiada)), -1, -1):
        d = int(r.integers(0, 128))
        faixa = np.concatenate([par[:, d:], par, par[:, :d]], 1)[:, :int(px[-1] - px[0]) + 2]
        cola(M, faixa, x + px[0], y - k * fiada - 126 + 6)
    M[~dentro | (yy > OY + y)] = 0
    T[M[..., 3] > 0] = M[M[..., 3] > 0]
    # beira: pedras a cada ~13 px do contorno, de trás para a frente
    p = curva([[a, b, 0] for a, b in perfil], 1.)
    v = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))])
    pts = [p[np.searchsorted(v, q)] for q in np.arange(4, v[-1], 13)]
    for a, b, _ in sorted(pts, key=lambda q: -q[1]):
        im = degrau_pedra(corta("props", *BLOCOS[r.integers(4)]), cor)
        im = V.vira(im) if a > (px[0] + px[-1]) / 2 and r.random() < .3 else im
        if neve:
            capa(im, "neve", neve, -.1)
        cola(T, im, x + a - im.shape[1] / 2 + r.integers(-2, 3), y - b - im.shape[0] * .42 if b > 14 else y - im.shape[0] + 3)


def pedras(T, lista, cor="rocha_cinza", neve=0):
    """blocos soltos na base [[x, y, qual], ...]"""
    for a, b, k in lista:
        im = degrau_pedra(corta("props", *BLOCOS[k % 4]), cor)
        if neve:
            capa(im, "neve", neve, -.1)
        cola(T, im, a - im.shape[1] // 2, b - im.shape[0])


def muro(T, x0, x1, y0, y1, mat="tijolo", cor="pedra_escura", base=3, quebra=0, semente=1, borda=3):
    """pano reto de parede; quebra = até quantas fiadas de 8 px faltam no alto"""
    r = np.random.default_rng(semente)
    t = material(mat)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    n = base + t[(yy - y1) % t.shape[0], (xx - x0 + semente * 31) % t.shape[1]]
    n = n + (xx < x0 + borda) - (xx >= x1 - borda) - (yy > y1 - 5)
    falta = np.zeros(x1 - x0, int)
    if quebra:
        i, h = 0, int(r.integers(0, quebra + 1))
        while i < len(falta):
            w = int(r.integers(6, 15))
            falta[i:i + w] = h * 8
            i, h = i + w, int(np.clip(h + r.integers(-1, 2), 0, quebra))
    desde = yy - y0 - falta[None]
    n = np.where((desde >= 0) & (desde < 2) & (quebra > 0), base + 2, n)
    im = novo(x1 - x0, y1 - y0)
    im[..., :3] = np.array(RAMPAS[cor], np.uint8)[np.clip(n, 0, len(RAMPAS[cor]) - 1)]
    im[desde >= 0, 3] = 255
    cola(T, im, x0, y0)


def telhado(T, em, meia, alto, recuo, beira=6, cor="telha_neve", base=2, viga_="madeira", empena=None, meio=0, neve=0):
    """duas águas vistas de frente: empena no plano da frente e o telhado subindo `recuo`
    px para trás. em = meio do beiral; meio = quanto a cumeeira sai do centro.
    empena = {"mat","cor","base"} enche o triângulo."""
    x, y = em
    t, r = material("telha"), np.array(RAMPAS[cor], np.uint8)
    fw = np.array(RAMPAS[viga_], np.uint8)
    M = meia + beira
    yy, xx = np.mgrid[-alto - recuo - 8:beira + 8, -M:M + 1]
    esq = xx < meio
    lado = np.where(esq, meio + M, M - meio)                       # px do beiral até a cumeeira
    s_ = 1 - np.abs(xx - meio) / lado                              # 0 no beiral, 1 na cumeeira
    H = alto * M / meia
    frente = beira * alto / meia - s_ * H                          # linha da frente (y)
    d = frente - yy                                                # px para trás
    agua = (d >= 0) & (d <= recuo)
    L = np.hypot(lado, H)
    n = base + t[np.floor(s_ * L).astype(int) % t.shape[0], np.floor(d * 1.3 + 400).astype(int) % t.shape[1]]
    n = n + np.where(esq, 1, -1) + (d > recuo - 3) * 1 + ((np.abs(xx - meio) < 2)) * 1
    if empena:
        tr_ = (yy >= frente) & (yy <= 0) & (np.abs(xx) <= meia)
        q = material(empena["mat"])
        e = np.array(RAMPAS[empena["cor"]], np.uint8)
        k = empena["base"] + q[(yy + 640) % q.shape[0], (xx + 640) % q.shape[1]] - (yy - frente < 9) - (yy - frente < 5)
        Y, X = OY + y + yy[tr_], OX + x + xx[tr_]
        T[Y, X, :3], T[Y, X, 3] = e[np.clip(k[tr_], 0, len(e) - 1)], 255
    Y, X = OY + y + yy[agua], OX + x + xx[agua]
    T[Y, X, :3], T[Y, X, 3] = r[np.clip(n[agua], 0, len(r) - 1)], 255
    g = 5 + neve                                                   # tábua da beira, com a neve pousada nela
    beiral = (d < 0) & (d >= -g * np.hypot(1, H / lado))
    c = -d / np.hypot(1, H / lado)
    Y, X = OY + y + yy[beiral], OX + x + xx[beiral]
    T[Y, X, :3] = np.where((c < neve)[..., None], r[np.where(c < neve - 1.2, len(r) - 1, len(r) - 3)],
                           fw[np.where(c < neve + 1.2, 3, np.where(c < neve + 3.6, 2, 0)) + esq * (c < neve + 3.6)])[beiral]
    T[Y, X, 3] = 255


def ninho(T, em, raio, alto, cor="gravetos", semente=1, neve=0):
    """cesto de galhos: bojo trançado e pontas soltas na beira"""
    r = np.random.default_rng(semente)
    torno(T, em, [[raio * .45, 0], [raio * .8, alto * .22], [raio, alto * .6], [raio * .97, alto]], "gravetos", cor, 2)
    for i in range(int(raio * .9)):
        a = np.pi * (r.random() * 1.16 - .08)
        z, c = alto * (.12 + .9 * r.random()), 9 + r.random() * 12
        b = raio * (.62 + .4 * min(1, z / alto * 1.5))
        x0, y0 = em[0] + np.cos(a) * b, em[1] + np.sin(a) * b * FUNDURA - z
        g = (r.random() - .5) * .9 + (0 if np.cos(a) > 0 else np.pi)
        raiz(T, [[x0 - np.cos(g) * c * .6, y0 - np.sin(g) * c * .6, 1.3], [x0, y0 + 1, 1.5], [x0 + np.cos(g) * c * .7, y0 + np.sin(g) * c * .4 - 2, .8]],
             cor=cor, base=int(r.integers(2, 4)))


def coluna(T, em, alto, cor="pedra_clara", quebrada=False):
    """pilar da muralha do pack (Wall.png), com o fuste repetido até a altura"""
    im = degrau_pedra(corta("wall", 928, 16, 944, 76), cor)
    topo, fuste, pe = im[:16], im[20:36], im[44:60]
    h = alto - len(pe) - (0 if quebrada else len(topo))
    f = V.repete(fuste, 16, max(h, 1))
    c = np.concatenate(([] if quebrada else [topo]) + [f, pe])
    if quebrada:
        for i in range(16):
            c[:int(6 + 5 * np.sin(i * .5 + alto) + (i * 7) % 4), i] = 0
    cola(T, c, em[0] - 8, em[1] - len(c))


def onda(x, per, s=0):
    """ruído liso de -0,5 a 0,5: um valor a cada `per` px, ligado por curva"""
    i = np.floor(x / per)
    f = x / per - i
    a, b = ruido(i * 3 + 900, i * 0 + s * 3 + 900), ruido(i * 3 + 903, i * 0 + s * 3 + 900)
    return a + (b - a) * f * f * (3 - 2 * f)


def facetas(xx, yy, lado, semente=1, achata=1.):
    """pedra quebrada em lascas: cada ponto -> (qual lasca, distância até a divisa dela)"""
    gx, gy = np.floor(xx / lado), np.floor(yy * achata / lado)
    ds, ids = [], []
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            a, b = gx + i, gy + j
            px = (a + .5 + ruido(a * 3 + 900, b * 3 + semente * 21 + 900) * .9) * lado
            py = (b + .5 + ruido(a * 3 + 1500, b * 3 + semente * 21 + 900) * .9) * lado
            ds.append(np.hypot(xx - px, yy * achata - py))
            ids.append(a * 31 + b * 17)
    ds, ids = np.array(ds), np.array(ids)
    o = np.argsort(ds, 0)
    d = np.take_along_axis(ds, o[:2], 0)
    return np.take_along_axis(ids, o[:1], 0)[0], d[1] - d[0]


def oxida(T, caixa, cor="oxido", forca=.5, semente=1):
    """ferrugem que escorre: dentro da caixa, manchas compridas trocam a chapa pela rampa `cor`"""
    x0, y0, x1, y1 = caixa
    r = np.s_[OY + y0:OY + y1, OX + x0:OX + x1]
    yy, xx = np.mgrid[y0:y1, x0:x1]
    n = ruido(xx + semente * 91 + 900, (yy + 900) // 4, 5) + ruido(xx + 900, yy + semente * 57 + 900, 2) * .35
    m, antes = n > .75 - forca, T[r].copy()
    for a, b in zip(RAMPAS["chapa"], RAMPAS[cor]):
        T[r][m & (antes[..., :3] == a).all(-1) & (antes[..., 3] == 255)] = b + (255,)


def palicada(T, x0, x1, y, alto, semente=1, larg=9):
    """troncos em pé com ponta talhada, alturas desiguais; duas amarras de corda"""
    r = np.random.default_rng(semente)
    for x in range(x0, x1 - larg + 2, larg - 1):
        h = alto + int(r.integers(-5, 6))
        im = V.estaca(h, larg)
        a = np.abs(np.arange(larg) - larg // 2)
        for i in range(larg):
            q = a[i] * 2 + 1
            im[:q, i] = 0
            im[q:q + 5, i, :3] = MADEIRA[4 - (i > larg // 2) - (i == larg - 1)]     # talho claro
        cola(T, im, x, y - h)
    for h in (alto * .3, alto * .72):
        trave(T, (x0, int(y - h)), (x1, int(y - h)), 3, "junco", 2)


def engrenagem(T, em, r, dentes=10, cor="chapa", furo=.3, raios=4):
    """roda dentada de ferro encostada na parede, com sombra curta"""
    n = int(r + 5)
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    d, a = np.hypot(xx, yy), np.arctan2(yy, xx)
    fora = r + 3.4 * (np.cos(a * dentes) > .1)
    m = (d <= fora) & (d > r * furo) & ((d > r * .72) | (d < r * .46) | (np.abs(np.sin(a * raios / 2)) < 2.6 / np.maximum(d, 1)))
    T_ = novo(LADO, LADO)
    grava(T_, *em, xx, yy, m, cor, np.full(xx.shape, 3))
    q = np.roll(np.roll(T_[..., 3] > 0, 3, 0), 2, 1) & (T[..., 3] == 255)
    escurece(T, q)
    escurece(T, q)
    luz_ = -(xx + yy) / np.maximum(d, 1)
    beira = (d > fora - 1.5) | (np.abs(d - r * .72) < 1) | (np.abs(d - r * .46) < .8) | (d < r * furo + 1.3)
    grava(T, *em, xx, yy, m, cor, 3 + beira * np.where(luz_ > .3, 2, np.where(luz_ < -.3, -2, -1)))


def basalto(T, lista, cor="basalto"):
    """colunas de seis lados em pé [[x, y, altura, largura], ...]: tampa clara, face da
    esquerda na luz, a da direita na sombra; a rocha racha em gomos"""
    for x, y, h, w in sorted(lista, key=lambda q: q[1]):
        q, c = w // 4, w // 5 + 1                                  # faces dos lados e meia altura da tampa
        yy, xx = np.mgrid[-h - c:c + 1, 0:w]
        dobra = np.where(xx < q, (q - xx) * c / q, np.where(xx >= w - q, (xx - w + q + 1) * c / q, 0))
        baixo, topo = c - dobra, -h - c + dobra
        frente = -h + c - dobra
        n = np.where(xx < q, 4, np.where(xx < w - q, 3, 1)) + (ruido(xx + x * 7 + 900, (yy + x * 13 + 900) // 3, 3) > .42) * 1
        gomo = (yy + int(dobra.max()) + x * 5 - (baixo - c).astype(int)) % 23 == 0
        n = n - gomo * 1 - ((xx == q) | (xx == w - q)) * 1
        tampa = yy < frente
        n = np.where(tampa, 5 - (ruido(xx + x * 3 + 900, yy + 900, 2) > .35), n)
        n = np.where(tampa & (yy > frente - 1.5), 5, n)
        grava(T, x - w // 2, y, xx, yy, (yy >= topo) & (yy <= baixo), cor, n)


def monolito(T, x0, x1, y0, y1, cor="pedra_salao", base=3, semente=1, deitado=False):
    """pedra inteira de gigante: beira torta, lascas largas e fendas; deitado = tampa por cima"""
    yy, xx = np.mgrid[y0:y1, x0:x1]
    s = semente * 7
    e = xx - x0 - 3 - onda(yy, 19, s) * 6 - onda(yy, 6, s + 1) * 2
    d = x1 - 4 - xx - onda(yy, 23, s + 2) * 6 - onda(yy, 7, s + 3) * 2
    c = yy - y0 - 2 - onda(xx, 17, s + 4) * 5 - onda(xx, 6, s + 5) * 2
    m = (e >= 0) & (d >= 0) & (c >= 0) & (np.minimum(e, d) + c > 5)   # quinas do alto quebradas
    qual, divisa = facetas(xx + 900, yy + 900, 20, semente, .6)
    r = ruido(qual * 3 + 900, qual * 0 + 900)
    n = base + (r > .22) * 1 - (r < -.26) * 1 - ((divisa < 1.1) & (r < .1)) * 1
    n = n + (np.minimum(e, c) < 2) * 1 - (d < 5) * 1 - (d < 2) * 1 - (yy > y1 - 5) * 1
    if deitado:
        n = np.where(c < 8, base + 2 - (r < -.2), np.where(c < 9, base + 1, n))
    grava(T, 0, 0, xx, yy, m, cor, n)


def calor(T, m, quente):
    """regra única do fogo na pedra, de dia e de noite: calor de 0 a 1 vira degrau da rampa (carvão,
    pedra aquecida, brasa, miolo claro); a beira esfria sozinha, nunca tem linha em volta"""
    r = np.array(RAMPAS["brasa"], np.uint8)
    n = np.clip(np.floor(quente * len(r)), 0, len(r) - 1).astype(int)
    T[m, :3], T[m, 3] = r[n[m]], 255
    aceso = m & (n > 1)
    NOITE[aceso, :3], NOITE[aceso, 3] = r[np.minimum(n[aceso] + 1, len(r) - 1)], 255


def brasas(T, em, r, semente=1):
    """carvão no fundo da fornalha: pedaços escuros, fogo só nas frestas entre eles e no meio"""
    x, y = em
    yy, xx = np.mgrid[0:LADO, 0:LADO]
    a, b = xx - OX - x, yy - OY - y
    d = np.hypot(a / r, b / np.where(b < 0, r * .55, r * .4))
    qual, divisa = facetas(a + 900, b + 900, 5 + r * .1, semente, 1.7)
    q = ruido(qual * 3 + 900, qual * 0 + 900)
    calor(T, d <= 1, (1 - d) * 1.05 + np.where(divisa < 1.3, .24, q * .3 - .22))


def fresta(T, em, raio, semente=1):
    """calor que aparece só nas juntas da pedra já desenhada: mais claro no meio de raio [rx, ry],
    apagando para fora; a pedra encostada na junta quente fica um tom aquecida"""
    x, y = em
    yy, xx = np.mgrid[0:LADO, 0:LADO]
    a, b = xx - OX - x, yy - OY - y
    h = 1 - np.hypot(a / raio[0], b / raio[1]) + onda(a + 900, 9, semente) * .3 + onda(b + 900, 7, semente + 5) * .3
    grau = np.full((LADO, LADO), -9)
    for i, c in enumerate(RAMPAS["basalto"]):
        grau[(T[..., :3] == c).all(-1) & (T[..., 3] == 255)] = i
    sobe = lambda i, j: np.roll(grau, (i, j), (0, 1)) - grau        # quanto a vizinha é mais clara
    fina = [(np.minimum(p, q) >= 1) & (p + q >= 3) for p, q in ((sobe(0, 2), sobe(0, -2)), (sobe(2, 0), sobe(-2, 0)))]
    junta = (grau >= 0) & (h > .1) & (fina[0] | fina[1] | (sobe(0, -1) >= 3))   # vão estreito ou quina entre duas pedras
    lado = np.any([np.roll(np.roll(junta & (h > .3), i, 0), j, 1) for i, j in ((0, 1), (0, -1), (1, 0), (-1, 0))], 0)
    lado &= (grau >= 0) & ~junta
    T[lado, :3] = np.array(RAMPAS["pedra_quente"], np.uint8)[grau[lado]]
    calor(T, junta, .22 + h * .85)


def asa(T, em, lado=1, k=1., cor="pedra_escura", pele="vinho"):
    """asa de dragão aberta, de pedra e couro velho: braço, dedos e membrana recortada"""
    x, y = em
    P_ = lambda a, b: (x + lado * a * k, y - b * k)
    pulso, pontas = P_(30, 84), [P_(56, 122), P_(82, 92), P_(88, 52), P_(68, 18)]
    raiz_ = P_(0, 0)
    yy, xx = np.mgrid[0:LADO, 0:LADO]
    X, Y = xx - OX, yy - OY
    dentro, nivel = np.zeros((LADO, LADO), bool), np.zeros((LADO, LADO))
    cantos = pontas + [raiz_]
    for i, (a, b) in enumerate(zip(cantos, cantos[1:])):          # um gomo entre dois dedos, com a beira cavada
        den = (a[1] - b[1]) * (pulso[0] - b[0]) + (b[0] - a[0]) * (pulso[1] - b[1])
        p = ((a[1] - b[1]) * (X - b[0]) + (b[0] - a[0]) * (Y - b[1])) / den
        q = ((b[1] - pulso[1]) * (X - b[0]) + (pulso[0] - b[0]) * (Y - b[1])) / den
        s = 1 - p - q
        m = (p >= 0) & (q >= 0) & (s >= 0) & (p > q * s * 1.1)
        dentro |= m
        f = q / np.maximum(q + s, 1e-6)
        nivel[m] = np.where(f < .25, 1, np.where(f < .62, 2, 3))[m] if lado > 0 else np.where(f < .3, 3, np.where(f < .7, 2, 1))[m]
    r = np.array(RAMPAS[pele], np.uint8)
    T[dentro, :3], T[dentro, 3] = r[nivel[dentro].astype(int)], 255
    for a in pontas:
        raiz(T, [[*pulso, 2.6 * k], [(pulso[0] + a[0]) / 2, (pulso[1] + a[1]) / 2 - 3 * k, 2 * k], [*a, .8]], "liso", cor, 3)
    raiz(T, [[*raiz_, 5.5 * k], [*P_(10, 44), 4.6 * k], [*pulso, 3.6 * k], [*P_(27, 98), 1]], "liso", cor, 3)


def neva(T, alto=6, falha=0., cor="neve", acima=None):
    """neve no alto de tudo que já está montado (acima = só até esta altura do chão)"""
    m = T[..., 3] == 255
    if acima is not None:
        m &= np.arange(LADO)[:, None] < OY - acima
    capa(T, cor, alto, falha, m)


def pecapack(T, em, folha, id, cor=None):
    """objeto pronto de images/pack pela base, com a pedra na rampa pedida"""
    m = json.load(open(os.path.join(PACK, folha + ".json")))
    v = next(q for q in m["variants"] if q["id"] == id)
    x, y, w, h = v["rect"]
    im = np.array(Image.open(os.path.join(PACK, m["sheet"])).convert("RGBA"))[y:y + h, x:x + w]
    im = degrau_pedra(im, cor) if cor else im
    cola(T, im, em[0] - v["base"][0], em[1] - v["base"][1])


# ─── casas humanas: telha, enxaimel, sacada, chaminé, vida na fachada ────────

def telha(u, v):
    """fiadas de telha do pack (8 px) desencontradas, com uma telha ou outra mais clara ou mais gasta.
    u = ao longo da cumeeira, v = descendo a água (px)"""
    t = material("telha")
    u, v = np.floor(u).astype(int), np.floor(v).astype(int)
    k = (v - 6) // 8
    c = (u - np.where(k % 2 == 0, 7, 1)) // 12
    r = ruido(c * 3 + 900, k * 3 + 900)
    return t[v % t.shape[0], u % t.shape[1]] + (r > .40) * 1 - (r < -.36) * 1


def feixes(u, v):
    """fiadas de palha (pontas do salgueiro, 13 px); o vão entre as pontas é sombra"""
    t = material("cortina")
    u, v = np.floor(u).astype(int), np.floor(v).astype(int)
    n = t[len(t) - 14 + v % 13, (u + v // 13 * 23) % t.shape[1]]
    return np.where(n == VAZIO, -1, n)


def casco(u, v):
    """tábuas do costado de um barco virado (8 px), com emendas desencontradas e pregos"""
    u, v = np.floor(u).astype(int), np.floor(v).astype(int)
    f, k = v // 8, v % 8
    emenda = (u + f * 37) % 64
    r = ruido((u + f * 37) // 64 * 3 + 900, f * 3 + 900)
    return (k == 1) * 1 - (k == 0) * 2 - (k == 7) * 1 - (emenda == 0) * 1 + (r > .3) * 1 - (r < -.35) * 1 - ((emenda == 3) & (k == 4)) * 2


COBRE = {"telha": telha, "feixes": feixes, "casco": casco, "chapa": chapa, "bloco": bloco, "couro": couro}


def grava(T, x, y, xx, yy, m, cor, n):
    r = np.array(RAMPAS[cor], np.uint8)
    Y, X = OY + y + yy[m], OX + x + xx[m]
    T[Y, X, :3], T[Y, X, 3] = r[np.clip(n[m], 0, len(r) - 1)], 255


def trave(T, a, b, larg=4, cor="viga_escura", base=2):
    """viga reta de a até b: luz no lado de cima/esquerda"""
    (xa, ya), (xb, yb) = a, b
    M = larg + 2
    yy, xx = np.mgrid[min(ya, yb) - M:max(ya, yb) + M, min(xa, xb) - M:max(xa, xb) + M]
    c = np.hypot(xb - xa, yb - ya)
    ux, uy = (xb - xa) / c, (yb - ya) / c
    if ux < uy * .2:                                               # o lado de fora aponta para a luz
        ux, uy = -ux, -uy
    p = (xx - xa) * (xb - xa) / c + (yy - ya) * (yb - ya) / c
    d = (xx - xa) * uy - (yy - ya) * ux                            # + = para cima
    m = (p >= 0) & (p < c) & (d > -larg / 2) & (d <= larg / 2)
    grava(T, 0, 0, xx, yy, m, cor, base + (d > larg / 2 - 1) - (d <= 1 - larg / 2))


def enxaimel(T, x0, x1, y0, y1, postes=(), diag=(), cor="cal", viga_="viga_escura"):
    """andar de reboco entre vigas: montantes em x, escoras [[xa, ya, xb, yb]]"""
    muro(T, x0, x1, y0, y1, "liso", cor, 2, borda=0)
    for d in diag:
        trave(T, d[:2], d[2:], 4, viga_)
    for x in (x0 + 2, *postes, x1 - 2):
        trave(T, (x, y0), (x, y1), 4, viga_)
    for y in (y0 + 2, y1 - 2):
        trave(T, (x0, y), (x1, y), 4, viga_)


def cobertura(T, em, perfil, recuo, cor="telha_barro", base=2, viga_="viga_escura", empena=None, tabua=5, mat="telha", pe=26):
    """telhado de frente com qualquer perfil [[x, altura], ...] (duas águas, torto, quebrado),
    subindo `recuo` px para trás. empena = {"mat","cor","base"} enche a frente.
    pe = até onde a tábua da beira pode descer abaixo de em."""
    x, y = em
    px, ph = np.array(perfil, float).T
    yy, xx = np.mgrid[-int(ph.max()) - recuo - 4:26, int(px[0]):int(px[-1]) + 1]
    f = np.interp(xx, px, ph)
    pico = px[ph.argmax()]
    fino = np.arange(px[0], px[-1] + 1)
    arco = np.concatenate([[0], np.cumsum(np.hypot(1, np.diff(np.interp(fino, px, ph))))])
    v = np.abs(np.interp(xx, fino, arco) - np.interp(pico, fino, arco))
    incl = np.hypot(1, np.interp(xx, fino, np.gradient(np.interp(fino, px, ph))))
    d = -f - yy
    if empena:
        q = material(empena["mat"])
        k = empena["base"] + q[(yy + 640) % q.shape[0], (xx + 640) % q.shape[1]] - (d > -(tabua + 6) * incl)
        grava(T, x, y, xx, yy, (d <= 0) & (yy <= 0), empena["cor"], k)
    t = COBRE[mat](d * 1.3 + 400, v)
    n = base + t + np.where(xx < pico, 1, -1) + (d > recuo - 2) + (np.abs(xx - pico) < 2)
    grava(T, x, y, xx, yy, (d >= 0) & (d <= recuo), cor, n)
    c = -d / incl
    m = (c > 0) & (c <= tabua) & (yy < pe)
    grava(T, x, y, xx, yy, m, viga_, np.where(c < 1.3, 3, np.where(c < tabua - 1, 2, 0)) + (xx < pico) * (c < tabua - 1))


def aguas(T, x0, x1, y, alto, quadril=0, recuo=0, cor="telha_barro", base=2, beiral=6, cumeeira=True):
    """telhado de lado: a água da frente inteira; quadril = px que a cumeeira recua de cada
    ponta (as águas dos lados aparecem, com o canto de trás `recuo` px acima). Faz a sombra
    do beiral no que já está desenhado embaixo."""
    sombra(T, caixa=[x0, y, x1, y + beiral])
    yy, xx = np.mgrid[-alto:4, x0:x1]
    h = np.clip(-yy / alto, 0, 1)
    e, d = xx - x0, x1 - 1 - xx
    lado = np.minimum(e, d)
    sobe = np.clip((-yy - recuo) / max(alto - recuo, 1), 0, 1)
    dentro = lado >= quadril * sobe
    frente = lado >= quadril * h
    n = np.where(frente, telha(xx + 600, yy + 640), telha(yy + 640, lado * 1.4) + np.where(e < d, 1, -1))
    n = n + base - (yy >= 2) * 2 + (cumeeira & (yy < -alto + 3)) * 1 + (np.abs(lado - quadril * h) < 1) * (quadril > 0)
    fundo = yy < 2 + (telha(xx + 600, yy * 0 + 2) >= 0) * 2          # beirada recortada telha a telha
    grava(T, 0, y, xx, yy, dentro & fundo, cor, n)


def cachorros(T, x0, x1, y, n=4, cor="viga_escura"):
    """andar em balanço: mãos-francesas embaixo da viga e a sombra dele na parede"""
    sombra(T, caixa=[x0, y, x1, y + 6])
    for x in np.linspace(x0 + 4, x1 - 5, n):
        x = int(round(x))
        for k, h in ((-2, 9), (-1, 11), (0, 11), (1, 9), (2, 6)):
            muro(T, x + k, x + k + 1, y, y + h, "lamela", cor, 3 - (k > 0) - (k > 1), borda=0)


def sacada(T, x0, x1, y, alto=15, cor="madeira", pes=3):
    """varanda de madeira na altura y (piso), com guarda-corpo e apoio"""
    cachorros(T, x0 + 2, x1 - 2, y + 4, pes)
    trave(T, (x0 - 2, y + 2), (x1 + 2, y + 2), 5, cor, 3)
    for x in range(x0 + 4, x1 - 2, 5):
        trave(T, (x, y - alto + 2), (x, y), 2, cor, 2)
    for x in (x0, x1 - 1):
        trave(T, (x, y - alto - 2), (x, y), 4, cor, 3)
    trave(T, (x0 - 1, y - alto), (x1 + 1, y - alto), 3, cor, 4)


def veneziana(T, em, cor="telha_madeira", flores=None):
    """janela com venezianas do sobrado do pack; flores = cor da floreira no peitoril"""
    im = corta("casas", 640, 257, 674, 285)
    v = (im[..., 1].astype(int) > im[..., 0].astype(int) + 4) & (np.abs(np.arange(34) - 16.5) > 9)
    im[v] = V.rampa(im * v[..., None].astype(np.uint8), RAMPAS[cor][1:4])[v]
    im[(im[..., 1] > 125) & (im[..., 0] < 215)] = 0                # reboco da casa de onde ela saiu
    x, y = em
    cola(T, im, x - 17, y - 13)
    if flores:
        floreira(T, (x, y + 13), 22, flores)


FLORES = {"rosa": [(178, 112, 96), (207, 144, 126)], "ouro": [(186, 158, 78), (214, 190, 116)], "branca": [(206, 194, 156), (234, 232, 220)]}


def floreira(T, em, larg=22, flores="rosa"):
    """caixa de madeira com moita do pack e flor"""
    x, y = em
    q = corta("plantas", 836, 50, 836 + larg, 60)
    n = degraus(q, (70, 95, 125))
    r, f = np.array(RAMPAS["musgo"], np.uint8), FLORES[flores]
    im = novo(larg, 10)
    im[..., :3] = r[np.clip(n + 1, 0, 5)]
    topo = 3 + np.round(ruido(np.arange(larg), np.zeros(larg), 3) * 4).astype(int)
    im[..., 3] = np.where(np.arange(10)[:, None] >= topo, 255, 0)
    for i in range(2, larg - 2, 4):
        j = int(topo[i]) + 1 + (i // 4) % 3
        im[j:j + 2, i:i + 2, :3], im[j, i, :3] = f[0], f[1]
    cola(T, im, x - larg // 2, y - 8)
    trave(T, (x - larg // 2 - 1, y + 3), (x + larg // 2 + 1, y + 3), 5, "madeira", 2)


def hera(T, x0, x1, y0, y1, semente=1, cor="musgo"):
    """trepadeira na parede: sobe do chão em línguas, folha da hera do pack, sombra embaixo dela"""
    t = material("folhas")
    yy, xx = np.mgrid[y0:y1, x0:x1]
    meio, w = (x0 + x1) / 2, (x1 - x0) / 2
    borda = ruido(xx + semente * 97, yy, 4) + ruido(xx + semente * 31, yy, 2) * .6
    h = 1 - np.abs(xx - meio - np.sin(yy * .11 + semente) * w * .35) / w
    m = h * 1.5 + (yy - y0) / (y1 - y0) * .55 + borda * .55 > .82
    m &= T[OY + y0:OY + y1, OX + x0:OX + x1, 3] == 255
    M = np.zeros((LADO, LADO), bool)
    M[OY + y0:OY + y1, OX + x0:OX + x1] = m
    escurece(T, np.roll(np.roll(M, 2, 0), 1, 1) & ~M & (T[..., 3] == 255))
    beira = ~np.roll(m, -2, 0)
    grava(T, 0, 0, xx, yy, m, cor, 3 + t[(yy + 640) % t.shape[0], (xx + 640) % t.shape[1]] + (h > .6) - beira)


def chamine(T, x, y0, y1, larg=14, cor="pedra_cidade", ombro=0, alto_ombro=0):
    """chaminé de pedra de y1 (telhado ou chão) até y0; ombro = quanto alarga embaixo"""
    sombra(T, caixa=[x + larg // 2, y0 + 8, x + larg // 2 + 5, y1])
    a = larg // 2
    muro(T, x - a, x + a, y0, y1, "tijolo", cor, 3, borda=2)
    for i in range(ombro):
        muro(T, x - a - i - 1, x - a - i, y1 - alto_ombro + i * 2, y1, "tijolo", cor, 4, borda=0)
        muro(T, x + a + i, x + a + i + 1, y1 - alto_ombro + i * 2, y1, "tijolo", cor, 2, borda=0)
    muro(T, x - a - 2, x + a + 2, y0 - 4, y0 + 1, "liso", cor, 4, borda=2)
    muro(T, x - a + 2, x + a - 2, y0 - 4, y0 - 2, "lamela", "viga_escura", 1, borda=0)
    sombra(T, caixa=[x - a, y0 + 1, x + a, y0 + 4])


FERRO = [(48, 54, 64), (66, 72, 84), (92, 98, 110)]


def encolhe(im, lado):
    """reduz até caber em lado x lado: média da área, de volta às cores do próprio desenho"""
    h, w = im.shape[:2]
    k = min(1, lado / max(h, w))
    peso = im * np.where(im[..., 3:] > 0, 1, 0)
    q = np.array(Image.fromarray(peso.astype(np.uint8)).convert("RGBa").resize((round(w * k), round(h * k)), Image.BOX).convert("RGBA"))
    cores = np.unique(im[im[..., 3] > 0][:, :3], axis=0).astype(int)
    perto = ((q[:, :, None, :3].astype(int) - cores) ** 2).sum(-1).argmin(-1)
    q[..., :3], q[..., 3] = cores[perto], np.where(q[..., 3] > 127, 255, 0)
    return q


def placa(T, em, icone, lado=1):
    """placa de loja pendurada num braço de ferro preso na parede; em = onde o braço prende"""
    x, y = em
    def risco(xa, ya, xb, yb, k):
        q = novo(abs(xb - xa) + 1, abs(yb - ya) + 1)
        q[:] = FERRO[k] + (255,)
        cola(T, q, min(xa, xb), min(ya, yb))
    c = x + lado * 14                                              # meio da placa
    sombra(T, caixa=[c - 10, y + 8, c + 14, y + 34])
    risco(x, y - 4, x + lado, y + 7, 1)
    risco(x, y, x + lado * 26, y + 1, 1)
    risco(x, y, x + lado * 26, y, 2)
    for i in range(6):                                             # mão-francesa de ferro
        risco(x + lado * (1 + i), y + 6 - i, x + lado * (2 + i), y + 6 - i, 0)
    for k in (-8, 7):
        risco(c + k, y + 2, c + k, y + 6, 0)
    muro(T, c - 13, c + 13, y + 6, y + 32, "liso", "madeira", 2, borda=2)
    muro(T, c - 11, c + 11, y + 8, y + 30, "liso", "cal", 2, borda=0)
    a = np.array(Image.open(os.path.join(V.ROOT, "images", "items", icone + ".png")).convert("RGBA"))
    a = V.descasca(a, 170 / 3, 2)
    ys, xs = np.nonzero(a[..., 3])
    a = encolhe(a[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 20)   # 1 px de folga na moldura
    cola(T, a, c - a.shape[1] // 2, y + 19 - a.shape[0] // 2)


# ─── palácio e catedral ──────────────────────────────────────────────────────

def ogiva_mascara(w, h):
    """arco quebrado: dois círculos do tamanho do vão, um em cada ombreira"""
    yy, xx = np.mgrid[0:h, 0:w] + .5
    a = np.sqrt(3) / 2 * w
    return (yy >= a) | (((xx - w) ** 2 + (yy - a) ** 2 <= w * w) & (xx ** 2 + (yy - a) ** 2 <= w * w))


ARCO = {"redondo": arco_mascara, "ogiva": ogiva_mascara}
VITRAIS = {"rubi": [(98, 40, 50), (142, 56, 58)], "ambar": [(150, 104, 52), (196, 150, 74)], "folha": [(48, 80, 70), (76, 116, 84)],
           "anil": [(46, 58, 88), (70, 92, 124)], "lilas": [(78, 58, 92), (112, 84, 120)]}
ACESO = 1.55                                                       # vitral à noite: a mesma cor com luz atrás


def moldura(T, em, w, h, arco, cor, aneis_=1, grossa=4, base=3):
    """arcos de pedra um dentro do outro, cada vez mais fundos; devolve a máscara do vão"""
    x, y = em
    for i in range(aneis_ - 1, -1, -1):
        g = grossa * (i + 1)
        W, H = w + 2 * g, h + g
        M, dentro = ARCO[arco](W, H), np.zeros((H, W), bool)
        dentro[grossa:, grossa:-grossa] = ARCO[arco](W - 2 * grossa, H - grossa)
        yy, xx = np.mgrid[0:H, 0:W]
        ang = np.where(yy < W / 2, np.degrees(np.arctan2(yy - W / 2, xx - W / 2 + .5)) // (900 / W), (yy - W // 2) // 8)
        fundo = np.roll(np.roll(~M, 1, 0), 1, 1) | ~M                # quina de fora clara, de dentro na sombra
        quina = np.roll(np.roll(dentro, -1, 0), -1, 1) | np.roll(dentro, 1, 1)
        n = base - (aneis_ > 1) * (aneis_ - 1 - i) // 2 - (ang % 2 == 0) + fundo * 1 - quina * 1
        grava(T, x - W // 2, y - H, xx, yy, M & ~dentro, cor, n)
    return ARCO[arco](w, h)


def abertura(T, em, w, h, enche="vidro", arco="ogiva", cor="pedra_nobre", aneis_=1, grossa=3, semente=1, peitoril=True):
    """janela alta de pedra. enche: vidro (vidraça do pack), vitral (losangos de cor no chumbo) ou vao"""
    x, y = em
    m = moldura(T, em, w, h, arco, cor, aneis_, grossa)
    yy, xx = np.mgrid[0:h, 0:w]
    im, luz_ = novo(w, h), novo(w, h)
    meio = w // 2
    if enche == "vao":
        im[..., :3] = np.array(V.VAO, np.uint8)[np.clip((yy * 3.2 / h + ruido(xx, yy, 2) * .5).astype(int), 0, 2)]
    elif enche == "vidro":
        im[..., :3] = np.array(GLASS, np.uint8)[np.where(yy < h * .3, 0, 1)]
        im[((yy + xx) % 13 < 2) & (yy < h * .7) & (xx < meio), :3] = GLASS[-1]
        im[(np.abs(xx - (w - 1) / 2) < 1) | (yy % 11 == 5), :3] = RAMPAS["viga_escura"][1]
    else:
        nomes, r = list(VITRAIS), np.random.default_rng(semente)
        a, b = (xx + yy) // 7, (xx - yy + 700) // 7
        esp = np.minimum(xx, w - 1 - xx)                           # espelhado: um lado igual ao outro
        k = ((esp + yy) // 7 * 3 + (esp - yy + 700) // 7 * 5 + semente) % len(nomes)
        k = np.where(esp < 2, nomes.index("ambar"), k)
        tons = np.array([VITRAIS[n] for n in nomes], np.uint8)
        c = tons[k, ((xx + yy) % 7 < 3).astype(int)]
        chumbo = ((xx + yy) % 7 == 0) | ((xx - yy + 700) % 7 == 0) | (esp == 2) | (yy % 21 == 20)
        im[..., :3] = np.where(chumbo[..., None], np.array(V.VAO[0], np.uint8), c)
        luz_[..., :3] = np.clip(c * ACESO, 0, 255)
        luz_[..., 3] = np.where(chumbo, 0, 255)
    im[..., 3] = 255
    sob = ~np.roll(np.roll(m, 2, 0), 2, 1) & m                     # sombra da ombreira no vidro
    im[sob, :3] = (im[sob, :3] * .72).astype(np.uint8)
    im[~m] = luz_[~m] = 0
    cola(T, im, x - w // 2, y - h)
    cola(NOITE, luz_, x - w // 2, y - h)
    if peitoril:
        cornija(T, x - w // 2 - grossa - 1, x + w - w // 2 + grossa + 1, y, 3, cor)


def rosacea(T, em, r, cor="pedra_igreja", petalas=12):
    """janela redonda grande: anel de pedra, pétalas de vitral, miolo"""
    x, y = em
    yy, xx = np.mgrid[-r - 5:r + 6, -r - 5:r + 6]
    d, a = np.hypot(xx, yy), np.degrees(np.arctan2(yy, xx)) % 360
    lum = (-xx - yy) / (d + 1e-6)                                  # quina de cima/esquerda clara
    grava(T, x, y, xx, yy, d <= r + 4.5, cor, 3 + np.where(d > r + 2, lum > .3, lum < -.3) * 1 - (lum < -.5) * (d > r + 2) - (lum > .5) * (d <= r + 2))
    passo = 360 / petalas
    s = (a + passo / 2) % passo - passo / 2                        # ângulo dentro da pétala
    arco_ = d * np.radians(np.abs(s))
    fora = (d <= r) & (d > r * .42) & (arco_ < d * np.radians(passo / 2) - 1.1) & ~((d > r * .84) & (arco_ > (r - d) * 1.4))
    olhos = (d <= r - 1) & (np.hypot(d - r * .9, d * np.radians(passo / 2 - np.abs(s))) < r * .07)
    miolo = d < r * .34
    k = (a // passo).astype(int)
    nomes = ["rubi", "anil", "ambar", "folha"]
    c = np.array([VITRAIS[n] for n in nomes], np.uint8)
    cl = c[np.where(miolo, 2, np.where(olhos, 0, np.where(d > r * .66, k % 2, 2 + k % 2))), (((xx - yy) % 5) < 2).astype(int)]
    chumbo = (np.abs(d - r * .66) < .7) | (miolo & ((np.abs(d - r * .2) < .7) | ((np.abs(xx) < 1) | (np.abs(yy) < 1)) & (d > r * .2)))
    vidro = (fora | olhos | miolo)
    im, luz_ = novo(*xx.shape), novo(*xx.shape)
    im[..., :3] = np.where(chumbo[..., None], np.array(V.VAO[0], np.uint8), cl)
    luz_[..., :3] = np.clip(cl * ACESO, 0, 255)
    im[..., 3], luz_[..., 3] = np.where(vidro, 255, 0), np.where(vidro & ~chumbo, 255, 0)
    cola(T, im, x - r - 5, y - r - 5)
    cola(NOITE, luz_, x - r - 5, y - r - 5)


def cornija(T, x0, x1, y, alto=5, cor="pedra_nobre", dentes=0):
    """faixa de pedra saliente com a sombra dela embaixo; dentes = a cada quantos px"""
    sombra(T, caixa=[x0 + 1, y + alto, x1 + 1, y + alto + 3 + (dentes > 0) * 3])
    for x in range(x0 + 2, x1 - 3, dentes or x1 - x0 + 9):
        if dentes:
            muro(T, x, x + 4, y + alto, y + alto + 4, "liso", cor, 3, borda=1)
    muro(T, x0, x1, y, y + alto, "liso", cor, 4, borda=1)
    muro(T, x0, x1, y + alto - 1, y + alto, "liso", cor, 2, borda=0)


def pilastra(T, x, y0, y1, larg=9, cor="pedra_nobre"):
    """pilar chato na parede, com base e capitel"""
    a = larg // 2
    sombra(T, caixa=[x + a, y0, x + a + 4, y1])
    muro(T, x - a, x - a + larg, y0, y1, "liso", cor, 4, borda=2)
    for p, q in ((y0, y0 + 5), (y1 - 6, y1)):
        muro(T, x - a - 2, x - a + larg + 2, p, q, "liso", cor, 4, borda=2)


def contraforte(T, x, y0, y1, larg=14, cor="pedra_igreja", degraus_=2, pinaculo=26):
    """contraforte: degraus que alargam para baixo, com aba inclinada em cada um, e pináculo em cima"""
    h = (y1 - y0) // (degraus_ + 1)
    for i in range(degraus_ + 1):
        a = larg // 2 + i * 2
        t = y0 + i * h
        sombra(T, caixa=[x + a, t, x + a + 5, y1])
        muro(T, x - a, x + a, t, y1, "tijolo", cor, 3, borda=2)
        for j in range(6):
            muro(T, x - a + 2 - j // 3, x + a - 2 + j // 3, t - 5 + j, t - 4 + j, "liso", cor, 5 - j // 2, borda=1)
    if pinaculo:
        agulha(T, [x, y0 - 4], larg // 2 - 1, pinaculo, cor)


def agulha(T, em, raio, alto, cor="pedra_igreja"):
    """pináculo de pedra: fuste curto, gola e ponta"""
    x, y = em
    muro(T, x - raio, x + raio, y - alto // 3, y + 1, "liso", cor, 3, borda=2)
    muro(T, x - raio - 1, x + raio + 1, y - alto // 3 - 2, y - alto // 3 + 1, "liso", cor, 5, borda=2)
    torno(T, [x, y - alto // 3 - 1], [[raio, 0], [raio * .55, alto * .3], [.4, alto * .62]], "liso", cor, 3, reto=True)
    torno(T, [x, y - alto + 2], [[0, 0], [2, 1.6], [0, 3.6]], "liso", cor, 4)


def espigao(T, em, alto=16, cor="ouro", flamula=None):
    """ponta de metal do telhado, com bola; flamula = rampa do pano"""
    x, y = em
    if flamula:
        yy, xx = np.mgrid[0:11, 0:26]
        dobra = np.round(np.sin(xx * .42) * 1.4).astype(int)
        m = np.abs(yy - 5 - dobra * (xx > 4)) <= 4.2 * (1 - xx / 30)
        m &= ~((xx > 20) & (np.abs(yy - 5 - dobra) < (xx - 20) * .6))
        grava(T, x + 1, y - alto + 1, xx, yy, m, flamula, 2 + (np.cos(xx * .42) > .2) - (np.cos(xx * .42) < -.5))
    raiz(T, [[x, y + 1, 1.3], [x, y - alto, .8]], "metal", cor, 2)
    torno(T, [x, y - 4], [[0, 0], [3, 2.4], [0, 5.4]], "metal", cor, 2)


def balaustrada(T, x0, x1, y, alto=14, cor="pedra_nobre"):
    """guarda-corpo de pedra: balaústres entre o piso e o corrimão, pilarete nas pontas"""
    for x in range(x0 + 7, x1 - 6, 6):
        muro(T, x, x + 3, y - alto + 3, y - 2, "liso", cor, 3, borda=1)
        muro(T, x - 1, x + 4, y - alto // 2 - 1, y - 4, "liso", cor, 3, borda=1)
    muro(T, x0, x1, y - 2, y + 1, "liso", cor, 3, borda=1)
    muro(T, x0, x1, y - alto, y - alto + 3, "liso", cor, 5, borda=1)
    for x in (x0, x1 - 6):
        muro(T, x, x + 6, y - alto - 2, y + 1, "liso", cor, 4, borda=2)
        muro(T, x - 1, x + 7, y - alto - 4, y - alto - 1, "liso", cor, 5, borda=1)


def escadaria(T, x0, x1, y, n=5, abre=4, cor="pedra_nobre", tapete=None):
    """degraus de pedra que alargam para baixo; tapete = [meia largura, rampa]"""
    for i in range(n):
        a, t = i * abre, y - (n - i) * 5
        muro(T, x0 - a, x1 + a, t, t + 3, "liso", cor, 5, borda=1)
        muro(T, x0 - a, x1 + a, t + 3, t + 5, "liso", cor, 2, borda=1)
        if tapete:
            c, m = (x0 + x1) // 2, tapete[0]
            muro(T, c - m, c + m, t, t + 3, "liso", tapete[1], 3, borda=0)
            muro(T, c - m, c + m, t + 3, t + 5, "liso", tapete[1], 1, borda=0)
            for b in (c - m, c + m - 2):
                muro(T, b, b + 2, t, t + 5, "liso", "ouro", 2, borda=0)


def estandarte(T, em, larg=22, alto=60, cor="vinho", emblema=True):
    """pano pendurado num varão de ferro: trama do tapete da sala, barra de ouro, ponta em rabo de andorinha"""
    x, y = em
    a = larg // 2
    r = np.array(RAMPAS[cor], np.uint8)
    yy, xx = np.mgrid[0:alto, 0:larg]
    prega = np.sin(xx * 2 * np.pi / (larg / 2.5) + .8)
    t = V.luz(V.pano(larg, alto, ((90, 90, 90), (120, 120, 120)))) > 100
    n = 2 + (prega > .55) - (prega < -.6) + t * 0
    fim = alto - 1 - np.round((1 - np.abs(xx - (larg - 1) / 2) / (larg / 2)) * larg * .42).astype(int)
    m = yy <= fim
    M = np.zeros((LADO, LADO), bool)
    M[OY + y:OY + y + alto, OX + x - a:OX + x - a + larg] = m
    escurece(T, np.roll(np.roll(M, 3, 0), 3, 1) & ~M & (T[..., 3] == 255))
    grava(T, x - a, y, xx, yy, m, cor, n)
    barra = m & ((xx < 2) | (xx >= larg - 2) | (yy > fim - 2))
    grava(T, x - a, y, xx, yy, barra, "ouro", 2 + (prega > .55) - (prega < -.6))
    trave(T, (x - a - 3, y), (x + a + 3, y), 3, "ouro", 2)
    if emblema:
        coroa(T, [x, y + alto // 2 - 2], min(larg - 8, 16))


def coroa(T, em, larg=16):
    """coroa de ouro: aro com pedra e três pontas"""
    x, y = em
    yy, xx = np.mgrid[0:larg * 3 // 4, 0:larg]
    H, d = yy.shape[0], np.abs(xx - (larg - 1) / 2)
    aro, k = H - 3, larg / 2
    topo = np.minimum(d * 1.5, np.abs(d - (k - 1)) * 1.3 + 1)      # ponta do meio mais alta que as dos lados
    m = (yy >= np.minimum(topo, aro - 2)) & (d <= k - (yy > aro - 1) * 1)
    n = 3 - (yy == aro - 1) * 2 + (yy <= topo + 1) - (xx > larg * .7)
    grava(T, x - larg // 2, y - H // 2, xx, yy, m, "ouro", n)
    grava(T, x - larg // 2, y - H // 2, xx, yy, (yy == aro + 1) & (d < 1.1), "vinho", 4 * np.ones_like(yy))


def brasao(T, em, larg=30, cor="vinho"):
    """escudo de ferro do jogo (equip/escudo_ferro), crescido, em campo vinho com a coroa"""
    x, y = em
    a = np.array(Image.open(os.path.join(V.ROOT, "images", "items", "equip", "escudo_ferro.png")).convert("RGBA"))
    ys, xs = np.nonzero(a[..., 3] > 200)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h = larg * a.shape[0] // a.shape[1]
    a = np.array(Image.fromarray(a).resize((larg, h), Image.NEAREST))
    c = a[..., :3].astype(int)
    fora, campo = V.luz(a) < 30, (c[..., 2] - c[..., 0] > 40)
    yy, xx = np.mgrid[0:h, 0:larg]
    cheio = a[..., 3] > 200
    sombra(T, caixa=[x - larg // 2 + 3, y - h // 2 + 3, x + larg // 2 + 3, y + h // 2 - 4])
    grava(T, x - larg // 2, y - h // 2, xx, yy, cheio, "ouro", np.where(fora, 1, np.where(V.luz(a) > 190, 4, np.where(V.luz(a) > 150, 3, 2))))
    grava(T, x - larg // 2, y - h // 2, xx, yy, cheio & campo & ~fora, cor, 2 + (V.luz(a) > 115))
    coroa(T, [x, y - h // 8], larg // 2)


def sino(T, em, raio=13):
    """sino de bronze pendurado numa trave; em = boca do sino"""
    x, y = em
    h = round(raio * 1.9)
    trave(T, (x - raio - 7, y - h - 5), (x + raio + 7, y - h - 5), 5, "madeira", 2)
    raiz(T, [[x, y - h - 4, 1.6], [x, y - h + 1, 1.6]], "liso", "viga_escura", 2)
    torno(T, [x, y + 4], [[0, 0], [2.6, 2.6], [0, 6]], "liso", "viga_escura", 1)
    torno(T, em, [[raio, 0], [raio * .98, 2], [raio * .74, h * .22], [raio * .60, h * .5], [raio * .56, h * .74], [raio * .40, h * .92], [0, h]], "metal", "ouro", 1)
    for z, r in ((.12, .9), (.68, .59)):                           # frisos
        torno(T, em, [[raio * r, h * z], [raio * r + 1, h * z + 1], [raio * r, h * z + 2]], "metal", "ouro", 2, reto=True, frente=True)


def anjo(T, em, lado=1, cor="pedra_nobre", pe=22):
    """estátua do anjo do pack num pedestal baixo no chão"""
    x, y = em
    x0, a, b = (205, 215, 250) if lado > 0 else (303, 310, 348)   # recorte e onde o manto pisa
    im = degrau_pedra(corta("props", x0, 16, x0 + 51, 115), cor)
    fora = (np.arange(51) < a - x0) | (np.arange(51) >= b - x0)
    im[80:, fora] = 0                                              # laje do pack: sai, entra a do pedestal
    muro(T, x - 22, x + 23, y - pe, y, "tijolo", cor, 2, borda=2)
    muro(T, x - 23, x + 24, y - pe - 16, y - pe - 6, "liso", cor, 5, borda=1)
    cornija(T, x - 23, x + 24, y - pe - 7, 8, cor)
    cornija(T, x - 24, x + 25, y - 5, 5, cor)
    sombra(T, elipse=[x + 6, y - pe - 9, 20, 5])
    cola(T, im, x - (a + b) // 2 + x0, y - pe - 9 - im.shape[0])


def cristal(T, em, cor="gelo", espelho=False):
    """cristais do gelo da vila (Pedrafria) em qualquer rampa; acendem à noite"""
    caixa = (135, 290, 157, 345)
    antes = T.copy()
    recorte(T, em, "vila", caixa, cor=cor, espelho=espelho)
    m = (antes != T).any(-1)
    q = T * m[..., None]
    q[V.luz(q) < V.luz(np.array([[RAMPAS[cor][2] + (255,)]], np.uint8))[0, 0]] = 0
    NOITE[q[..., 3] > 0] = q[q[..., 3] > 0]


def acende(T, caixa, cor="ambar"):
    """dentro da caixa, tudo que é desta rampa brilha à noite"""
    x0, y0, x1, y1 = caixa
    r = np.s_[OY + y0:OY + y1, OX + x0:OX + x1]
    tons = [tuple(c) for c in RAMPAS[cor]]
    for k, c in enumerate(tons):
        NOITE[r][(T[r][..., :3] == c).all(-1)] = tons[min(k + 2, len(tons) - 1)] + (255,)


def estufa(T, x0, x1, y0, y1, alto=26, recuo=22, semente=1):
    """estufa: parede e telhado de vidro em caixilho de madeira, com as plantas do pack lá dentro"""
    w, h, meio = x1 - x0, y1 - y0, (x1 - x0) / 2
    r = np.random.default_rng(semente)
    yy, xx = np.mgrid[-alto - recuo:h, 0:w]
    topo = -alto * (1 - np.abs(xx - meio) / meio)
    d = topo - yy
    frente, teto = (d <= 0), (d > 0) & (d <= recuo)
    im = novo(w, h + alto + recuo)
    g = np.array(GLASS + [RAMPAS["gelo"][0]], np.uint8)
    reflexo = ((xx + yy) % 26 < 4) & (ruido(xx, yy, 7) > -.2)
    im[..., :3] = g[np.where(teto, np.where(xx < meio, 1, 0), np.where(yy < topo + 12, 0, 1))]
    im[(frente | teto) & reflexo, :3] = g[2]
    dentro = novo(*im.shape[1::-1])
    for i, x in enumerate(range(5, w - 4, 11)):                    # moitas encostadas no vidro, de alturas diferentes
        q = corta("plantas", 834, 50, 866, 74)[:, 4:28]
        n = np.clip(degraus(q, (70, 95, 125)), 0, 3)
        t = np.zeros_like(q)
        t[..., :3], t[..., 3] = np.array(RAMPAS["musgo"], np.uint8)[n], q[..., 3]
        a = int(r.integers(4, max(6, h // 2)))
        poe(dentro, t, x - 12, alto + recuo + h - 14 - a)
        poe(dentro, t, x - 12 + int(r.integers(-3, 4)), alto + recuo + h - 8)
    planta = (dentro[..., 3] > 0) & frente & ~reflexo & (yy > topo + 8)
    im[planta] = dentro[planta]
    im[frente | teto, 3] = 255
    im[~(frente | teto)] = 0
    cola(T, im, x0, y0 - alto - recuo)
    m = novo(*im.shape[1::-1])
    m[(im[..., 3] > 0) & ~planta & frente & (yy > topo + 8)] = (244, 184, 94, 90)
    cola(NOITE, m, x0, y0 - alto - recuo)
    c = (x0 + x1) // 2
    for t in np.linspace(.0, 1, 5):                                # caixilhos
        x = int(round(x0 + 1 + t * (w - 3)))
        z = int(round(-alto * (1 - abs(x - x0 - meio) / meio)))
        trave(T, (x, y0 + z), (x, y1), 3 if t in (0, 1) else 2, "madeira", 3)
        trave(T, (x, y0 + z - recuo), (x, y0 + z), 2, "madeira", 2)
    for y in range(y0, y1, 15):
        trave(T, (x0, y), (x1, y), 2, "madeira", 3)
    trave(T, (x0 - 3, y0 + 1), (c, y0 - alto), 4, "madeira", 3)
    trave(T, (c, y0 - alto), (x1 + 3, y0 + 1), 4, "madeira", 2)
    trave(T, (x0 - 1, y0 - recuo), (c, y0 - alto - recuo), 2, "madeira", 3)
    trave(T, (c, y0 - alto - recuo), (x1 + 1, y0 - recuo), 2, "madeira", 2)
    muro(T, x0 - 2, x1 + 2, y1 - 9, y1, "tijolo", "pedra_roca", 3)


def vela(T, em, w, h, cor="cal", lado=1):
    """vela latina recolhida no mastro: pano em gomos, costura e remendo"""
    x, y = em
    yy, xx = np.mgrid[0:h, 0:w]
    barriga = np.sin(np.pi * yy / h) * 3
    m = xx <= (yy / h) ** .85 * (w - 4) + barriga
    gomo = (xx * 7 // w + yy // 40) % 2
    n = 2 + gomo - (np.abs(xx * 7 % w) < 7) * 1 + (xx < 2) * 1
    rem = (np.abs(xx - w * .4) < 6) & (np.abs(yy - h * .68) < 7)
    n = np.where(rem, 1 + ((np.abs(xx - w * .4) > 5) | (np.abs(yy - h * .68) > 6)) * -1, n)
    M = np.zeros((LADO, LADO), bool)
    X = OX + x + (xx if lado > 0 else -xx)
    M[(OY + y + yy)[m], X[m]] = True
    escurece(T, np.roll(np.roll(M, 4, 0), 3, 1) & ~M & (T[..., 3] == 255))
    grava(T, x, y, xx * lado, yy, m, cor, n)
    trave(T, (x, y + h), (x + lado * w, y + h), 4, "madeira", 3)


def naja(T, em, k=1., cor="serpente"):
    """serpente de guarda: corpo enrolado, capelo aberto, cabeça de frente"""
    x, y = em
    torno(T, em, [[a * k, b * k] for a, b in ((17, 0), (22, 4), (18, 9), (15, 10), (18, 14), (14, 18), (10, 19), (12, 23), (8, 27))], "cobra", cor, 3)
    h, b = round(46 * k), round(20 * k)
    yy, xx = np.mgrid[-h:1, -b:b + 1]
    t = -yy / h
    w = k * (7 + 13 * np.sin(np.pi * np.clip(t, 0, 1) ** 1.5) ** 1.3)
    m = np.abs(xx) <= w
    esc = material("cobra")[(yy + 640) % 10, (xx + 640) % 10]
    n = 2 + esc + (xx < -w * .5) - (xx > w * .55) - (np.abs(xx) > w - 1.5)
    base = y - round(20 * k)
    sombra(T, caixa=[x - b + 5, base - h + 6, x + b + 4, base])
    grava(T, x, base, xx, yy, m, cor, n)
    ventre = np.abs(xx) <= k * 4.6
    grava(T, x, base, xx, yy, ventre, "junco", 3 - (yy % 4 == 0) * 2 - (xx > k * 2.5))
    r = round(9 * k)
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    m = (xx / (7.4 * k)) ** 2 + ((yy + np.abs(xx) * .15) / (6.6 * k)) ** 2 <= 1
    c = base - h + round(5 * k)
    sombra(T, elipse=[x + 1, c + 4, 9 * k, 6 * k])
    grava(T, x, c, xx, yy, m, cor, 3 + (yy < -2 * k) - (xx > 4 * k) - (yy > 4 * k))
    olho = (np.abs(np.abs(xx) - 4 * k) <= 1.2) & (np.abs(yy) <= 1.2)
    grava(T, x, c, xx, yy, olho, "ambar", 3 + (yy < 0))
    lingua = ((xx == 0) & (yy > 4 * k)) | ((np.abs(xx) == 1) & (yy == r))
    grava(T, x, c, xx, yy, lingua, "vinho", 4 * np.ones_like(yy))


def ervas(T, x0, x1, y, passo=11, semente=1):
    """maços de erva de cabeça para baixo secando num varal"""
    a = np.array(Image.open(os.path.join(V.ROOT, "images", "items", "icons", "erva.png")).convert("RGBA"))
    a = V.descasca(a, 170 / 3, 2)
    ys, xs = np.nonzero(a[..., 3])
    a = encolhe(a[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 15)
    cores = ("musgo", "junco", "folha_viva", "vinho")
    trave(T, (x0, y), (x1, y), 2, "viga_escura", 1)
    for i, x in enumerate(range(x0 + 6, x1 - 4, passo)):
        q = np.rot90(a, 1) if (i + semente) % 2 else np.rot90(a, 1)[:, ::-1]
        q = V.rampa(q.copy(), RAMPAS[cores[(i * 3 + semente) % 4]][:4])
        cola(T, q, x - q.shape[1] // 2, y + (i % 2) * 2)


def horta(T, x0, x1, y, fila=2):
    """canteiro de terra com repolhos da feira"""
    for f in range(fila):
        yb = y - (fila - 1 - f) * 13
        muro(T, x0, x1, yb - 6, yb + 1, "tabua", "barro_cru", 1, borda=1)
        for x in range(x0 + 7, x1 - 4, 14):
            q = V.repolho()
            cola(T, q, x - q.shape[1] / 2, yb - 2 - q.shape[0])


def feno(T, em, w, h, semente=1, chato=.4, franja=8):
    """monte de palha solta (pack_farm); em = linha em que ele pousa; franja = fios caindo dela"""
    im = hay_pile(w, h, semente, chato)
    x, y = em[0] - im.width // 2, em[1] - 6 - h
    cola(T, np.array(im), x, y)
    p = Image.new("RGBA", (w, franja + 2))
    for k in (1, 2):
        fringe(p, 0, w, 0, semente + k, franja // k)
    cola(T, np.array(p), em[0] - w // 2, em[1] - 1)


PECAS = {"moldura": moldura, "abertura": abertura, "rosacea": rosacea, "cornija": cornija, "pilastra": pilastra, "contraforte": contraforte,
         "agulha": agulha, "espigao": espigao, "balaustrada": balaustrada, "escadaria": escadaria, "estandarte": estandarte, "coroa": coroa,
         "cristal": cristal, "acende": acende, "vela": vela, "naja": naja, "estufa": estufa, "ervas": ervas, "brasao": brasao, "sino": sino, "anjo": anjo,
         "feno": feno, "enxaimel": enxaimel, "trave": trave, "cobertura": cobertura, "aguas": aguas, "cachorros": cachorros, "sacada": sacada,
         "veneziana": veneziana, "floreira": floreira, "hera": hera, "chamine": chamine, "placa": placa, "horta": horta,
         "penhasco": penhasco, "pedras": pedras, "muro": muro, "telhado": telhado, "ninho": ninho, "coluna": coluna, "neva": neva,
         "pecapack": pecapack, "torno": torno, "raiz": raiz, "porta": porta, "janela": janela, "recorte": recorte, "lanterna": lanterna,
         "sombra": sombra, "aneis": aneis, "estacas": estacas, "deque": deque, "passarela": passarela, "parede": parede, "palha": palha,
         "rampa": rampa_tabua, "oxida": oxida, "palicada": palicada, "engrenagem": engrenagem, "basalto": basalto,
         "monolito": monolito, "brasas": brasas, "fresta": fresta, "asa": asa,
         "toldo": toldo, "vila": vila}


# ─── assento: a casa nasce do chão do bioma ──────────────────────────────────

def _tufos():
    """tufos do pack (Grass 2 layer): altura de cada degrau, pé na última linha"""
    out = []
    for c in (4, 6, 8):
        for l in (0, 1, 2, 8, 9, 11, 14):
            q = corta("capim", c * 32, l * 32, c * 32 + 32, l * 32 + 32)
            ys, xs = np.nonzero(q[..., 3])
            q = q[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            yy = np.arange(q.shape[0])[:, None] / max(1, q.shape[0] - 1)
            out.append(np.where(q[..., 3] > 0, np.round(3 - 2.6 * yy).astype(int), VAZIO))
    return out


def pes(T, casa, alfa=255):
    """por coluna, a linha em que o desenho encosta no chão (-1: não encosta; aba e tablado não contam)"""
    cheio = T[..., 3] >= alfa
    pe = np.where(cheio.any(0), LADO - 1 - cheio[::-1].argmax(0), -1)
    return np.where(OY - pe <= casa.get("raso", casa["foot"][1] * .9), pe, -1)


def pedras_fora(T, casa, oy):
    """[[x, y, larg, fundo]] a partir da base: o que sai da pegada pelo lado, encosta no chão
    e tem altura para barrar o passo (pedra solta, lenha, carroça, contraforte)"""
    pe = pes(T, casa, 200)
    alto = np.array([p >= 11 and (T[p - 11:p + 1, X, 3] >= 200).all() for X, p in enumerate(pe)])
    alto = nd.binary_closing(alto, iterations=5)                    # vão entre toras ou rodas
    alto[OX - casa["foot"][0] // 2:OX + casa["foot"][0] // 2] = False
    lab, _n = nd.label(alto)
    return [[int(c.start - OX), int(pe[c].max() - 11 - oy), int(c.stop - c.start), 12] for c, in nd.find_objects(lab) if c.stop - c.start >= 4]


def assenta(T, casa, chao):
    """sombra de contato + o chão do bioma subindo na borda.
    chao: {"monte": rampa da terra/areia/musgo que encosta, "alto": px,
           "tufo": rampa do capim, "denso": 0..1}"""
    r = np.random.default_rng(len(casa["id"]) * 7 + 1)
    pe = pes(T, casa)
    toca = np.nonzero(pe >= 0)[0]
    # sombra: o contorno do pé, para a direita e para baixo (luz em cima/esquerda)
    for X in toca:
        for dx in range(0, 8):
            alt = 5 - abs(dx - 3) // 2
            Y0, Y1, Q = pe[X] - 3, pe[X] + alt, X + dx
            v = T[Y0:Y1, Q]
            v[v[:, 3] == 0] = SOMBRA
    porta = np.abs(np.arange(LADO) - OX - casa["door"][0]) < casa.get("soleira", 20)
    # monte de terra/areia/musgo encostado: sobe na parede e some no chão
    monte = np.array(RAMPAS[chao["monte"]], np.uint8)
    onda = np.zeros(LADO)
    for per, f in ((37, .5), (17, .3), (7, .2)):
        onda += f * (np.sin(np.arange(LADO) * 2 * np.pi / per + r.random() * 6) + 1) / 2
    for X in toca:
        if porta[X]:
            continue
        sobe, desce = int(round(onda[X] * chao["alto"])), 1 + int(onda[(X * 3) % LADO] * 3)
        for Y in range(pe[X] - sobe, pe[X] + desce + 1):
            k = len(monte) - 2 if Y == pe[X] - sobe else len(monte) - 3
            k -= int(Y > pe[X] + desce - 2) + int(ruido(X, Y, 2) > .34)
            if Y > pe[X] + desce - 1 and ruido(X, Y, 1) > 0:
                continue
            T[Y, X] = tuple(monte[max(k, 0)]) + (255,)
    tufos, cor = _tufos(), np.array(RAMPAS[chao["tufo"]], np.uint8)
    ordem = sorted((int(pe[X]), int(X)) for X in toca if not porta[X] and r.random() < chao["denso"] * .22)
    for Y, X in ordem:
        q = tufos[r.integers(len(tufos))]
        h, l = q.shape
        x0, y0 = X - l // 2, Y + 3 - h
        for b, a in zip(*np.nonzero(q != VAZIO)):
            if not porta[x0 + a]:
                T[y0 + b, x0 + a] = tuple(cor[min(q[b, a], len(cor) - 1)]) + (255,)


# ─── montagem e folha ────────────────────────────────────────────────────────

ABERTAS = {}


def tela(lado, ox, oy):
    """tamanho da montagem (prédio grande pede tela maior)"""
    global LADO, OX, OY, NOITE, PORTA
    LADO, OX, OY = lado, ox, oy
    NOITE, PORTA = novo(LADO, LADO), novo(LADO, LADO)
    return novo(LADO, LADO)


def monta(casa, chao):
    T = tela(*casa.get("tela", TELA))
    for vez in (False, True):                                      # "solto": por cima do assento (toldo)
        for passo in casa["pecas"]:
            k = dict(passo)
            if k.pop("solto", False) == vez:
                PECAS[k.pop("peca")](T, **k)
        if not vez:
            assenta(T, casa, chao)
    lote, oy = casa.get("lote"), OY
    if lote:                                                       # cidade planejada: nada passa do lote nem do pé
        T[:, :OX - lote // 2] = T[:, OX - lote // 2 + lote:] = 0
        oy = int(np.nonzero((T[..., 3] == 255).any(1))[0].max()) + 1
        T[oy:] = 0
    ys, xs = np.nonzero(T[..., 3])
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    ABERTAS[casa["id"]] = aberta(T, oy)
    v = {"id": casa["id"], "base": [int(OX - x0), int(oy - y0)], "foot": casa["foot"], "door": casa["door"],
         "lights": [["door", [casa["door"][0], 10]]]
         + [["lamp", [p["em"][0], p["em"][1] + 9 + OY - oy]] for p in casa["pecas"] if p["peca"] == "lanterna"]}
    fora = pedras_fora(T, casa, oy)
    if fora:
        v["solids"] = fora
    if "placa" in casa:                                            # onde o braço da placa prende e o lado dele
        x, y, lado = casa["placa"]                                 # 28 px do braço à ponta, sem passar do lote
        v["placa"] = [lado * min(lado * x, lote // 2 - 28), y + OY - oy, lado]
    return T[y0:y1, x0:x1], NOITE[y0:y1, x0:x1].copy(), v


def aberta(T, oy):
    """a mesma porta aberta, só onde a fechada aparece (toldo e moldura ficam por cima)"""
    ys, xs = np.nonzero(PORTA[..., 3])
    r = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return {"im": open_door((PORTA[r][..., 3] > 0) & (PORTA[r] == T[r]).all(-1)), "off": [int(xs.min() - OX), int(ys.min() - oy)]}


def portas(novas):
    """acrescenta as portas abertas em doors.png/json sem mexer nas que já estão lá"""
    dj, dp = os.path.join(PACK, "doors.json"), os.path.join(PACK, "doors.png")
    velhas, folha_ = json.load(open(dj)), Image.open(dp).convert("RGBA")
    todas = {k: {"im": folha_.crop((x, y, x + w, y + h)), "off": d["off"]}
             for k, d in velhas.items() for x, y, w, h in [d["rect"]]} | novas
    lugar, x = {}, 0                                               # desenhos iguais dividem o mesmo recorte
    for d in todas.values():
        k = (d["im"].size, d["im"].tobytes())
        if k not in lugar:
            lugar[k] = (x, d["im"])
            x += d["im"].width + 2
    img = Image.new("RGBA", (x, max(im.height for _, im in lugar.values())))
    for a, im in lugar.values():
        img.paste(im, (a, 0))
    img.save(dp)
    json.dump({k: {"rect": [lugar[(d["im"].size, d["im"].tobytes())][0], 0, *d["im"].size], "off": d["off"]}
               for k, d in todas.items()}, open(dj, "w"), indent=1)


def folha(cidade, receita):
    feitas = [monta(c, receita["chao"]) for c in receita["casas"]]
    x = y = alt = 0
    lugar = []
    for im, *_ in feitas:                                          # linhas de até 2048 px
        h, w = im.shape[:2]
        if x + w > 2048:
            x, y, alt = 0, y + alt + 2, 0
        lugar.append((x, y))
        x, alt = x + w + 2, max(alt, h)
    W = max(x + im.shape[1] + 2 for (x, _), (im, *_) in zip(lugar, feitas))
    f, brilho = novo(W, y + alt), novo(W, y + alt)
    vs = []
    for (x, y), (im, nt, v) in zip(lugar, feitas):
        h, w = im.shape[:2]
        f[y:y + h, x:x + w] = im
        brilho[y:y + h, x:x + w] = nt
        vs.append({"id": v.pop("id"), "width": w, "rect": [x, y, w, h], **v})
    nome = "houses_" + cidade
    img = Image.fromarray(f)
    img.save(os.path.join(PACK, nome + ".png"))
    noite = night_overlay(img)
    noite.alpha_composite(Image.fromarray(brilho))
    noite.save(os.path.join(PACK, nome + "_night.png"))
    json.dump({"res": 1, "sheet": nome + ".png", "night": nome + "_night.png", "variants": vs},
              open(os.path.join(PACK, nome + ".json"), "w"), ensure_ascii=False, indent=1)
    print(nome, [(v["id"], v["rect"][2:]) for v in vs])


def placas():
    """placas de loja penduradas (tools/world/placas.json: tipo -> ícone) numa folha só;
    a base é onde o braço prende: "placa" da casa em houses_<cidade>.json"""
    tipos = json.load(open(os.path.join(os.path.dirname(RECEITAS), "placas.json")))
    f, vs = novo(34 * len(tipos), 84), []
    for i, (tipo, icone) in enumerate(tipos.items()):
        for j, (lado, x, fim) in enumerate(((1, 2, ""), (-1, 29, "_e"))):    # _e: braço para a esquerda
            T = novo(LADO, LADO)
            placa(T, (0, 0), icone, lado)
            f[j * 42:j * 42 + 40, i * 34:i * 34 + 32] = T[OY - 5:OY + 35, OX - x:OX - x + 32]
            vs.append({"id": "sign_" + tipo + fim, "width": 32, "rect": [i * 34, j * 42, 32, 40], "base": [x, 5], "foot": [0, 0], "door": [0, 0]})
    Image.fromarray(f).save(os.path.join(PACK, "placas.png"))
    json.dump({"res": 1, "sheet": "placas.png", "variants": vs}, open(os.path.join(PACK, "placas.json"), "w"), indent=1)


def main():
    receitas = json.load(open(RECEITAS))
    ids = [c["id"] for r in receitas.values() for c in r["casas"]]
    assert len(ids) == len(set(ids)), "id repetido: doors.json guarda a porta só pelo id"
    for cidade in sys.argv[1:] or receitas:
        folha(cidade, receitas[cidade])
    portas(ABERTAS)
    placas()


if __name__ == "__main__":
    main()
