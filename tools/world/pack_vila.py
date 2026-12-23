#!/usr/bin/env python3
"""Peças de vila (o que fica ENTRE as casas): pontes, píer, cerca, mureta, portões,
rua viva, centros de praça por povo e calçamentos -> images/pack/vila.png/json
(formato do PackSprite: rect, base no pé, foot = área sólida acima da base).

Nada desenhado do zero: cada peça é recorte/composição de arte do projeto, com as
cores trocadas pelas rampas do pack (docs/ARTE.md). Origem de cada uma no comentário
da função. Extras do json, além do formato dos props:
  "mod"   módulos que se repetem: {"set", "papel", "passo": [dx, dy]} (passo = de
          quanto em quanto o vizinho encaixa, em px)
  "feet"  colisão em vários retângulos [x, y, w, h] relativos à base (ponte: só os
          parapeitos; o tabuleiro fica livre)
  "parts" o mesmo desenho partido para o y-sort (tabuleiro sempre atrás de quem
          passa, parapeito da frente por cima)
  "piso"  calçamento: rect é o ladrilho que se repete
  "lights" luz da noite (NightLights)

Uso: .venv/bin/python tools/world/pack_vila.py
"""
import json
import os

import numpy as np
from PIL import Image

from town_styles import _fill_from_neighbors

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PACK = os.path.join(ROOT, "images", "pack")
FONTES = {
    "wall": "images/pack/Wall.png", "props": "images/pack/Props.png", "casas": "images/pack/houses.png",
    "plantas": "images/pack/Plants.png", "arvores": "images/pack/trees.png", "fazenda": "images/pack/farm.png",
    "epic": "images/pack/epic.png", "epic_chao": "images/pack/epic_terrain.png", "portas": "images/pack/doors.png",
    "fm": "assets_src/forgotten_memories/TileSet.png", "fm_props": "assets_src/forgotten_memories/Props.png",
    "sala": "images/interior/room_common.png", "icones": "assets_src/icons32/Icons32x32.png",
    "maga": "images/TilesetGrass/magecity.png", "roca": "images/TilesetGrass/tileset2.png",
    "masmorra": "images/game_sprites.png", "serra": "images/mountain_landscape.png",
    "agua": "images/TilesetGrass/water_fm.png",
}

# rampas do pack, do escuro para o claro (houses.png, Props.png, Wall.png, farm.png)
MADEIRA = [(77, 52, 46), (99, 66, 56), (106, 80, 68), (133, 101, 85), (157, 128, 104), (180, 152, 122)]
PEDRA = [(99, 54, 52), (133, 101, 85), (157, 135, 112), (180, 159, 125), (189, 177, 138), (206, 194, 156)]
VAO = [(40, 26, 43), (46, 34, 47), (62, 53, 70), (98, 85, 101)]
FERRO = [(40, 44, 58), (48, 54, 64), (66, 72, 84), (92, 98, 110), (110, 120, 134), (138, 150, 168)]
BARRO = [(77, 38, 38), (108, 58, 55), (138, 80, 74), (164, 106, 92), (178, 112, 96)]
PALHA = [(110, 86, 52), (145, 124, 68), (167, 150, 90), (190, 176, 118)]
NEVE = [(110, 120, 134), (138, 150, 168), (186, 196, 210), (214, 222, 230), (238, 242, 246)]
ARDOSIA = [(52, 46, 56), (72, 62, 76), (94, 82, 96), (120, 108, 118)]
VERDE = [(83, 116, 68), (90, 123, 80), (118, 143, 93), (150, 158, 96)]
REBOCO = [(143, 134, 104), (160, 144, 114), (189, 177, 138), (206, 194, 156)]
SOMBRA = (44, 33, 51, 125)                 # sombra solta no chão/água: a do Forgotten Memories

_folhas = {}


def corta(folha, x0, y0, x1, y1):
    if folha not in _folhas:
        _folhas[folha] = np.array(Image.open(os.path.join(ROOT, FONTES[folha])).convert("RGBA"))
    return _folhas[folha][y0:y1, x0:x1].copy()


def novo(w, h):
    return np.zeros((h, w, 4), np.uint8)


def poe(dst, im, x, y):
    """cola im em (x, y): pixel cheio cobre, sombra (alfa parcial) só entra no vazio"""
    H, W = dst.shape[:2]
    h, w = im.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return dst
    s = im[y0 - y:y1 - y, x0 - x:x1 - x]
    d = dst[y0:y1, x0:x1]
    m = (s[..., 3] == 255) | ((s[..., 3] > 0) & (d[..., 3] == 0))
    d[m] = s[m]
    return dst


def cheio(im, x0, y0, x1, y1, cor):
    im[max(y0, 0):y1, max(x0, 0):x1] = tuple(cor) + ((255,) if len(cor) == 3 else ())
    return im


def troca(im, de_para):
    """cores exatas -> cores do pack"""
    out = im.copy()
    for a, b in de_para.items():
        out[(im[..., :3] == a).all(-1) & (im[..., 3] == 255), :3] = b
    return out


def luz(im):
    return im[..., :3] @ np.array([0.299, 0.587, 0.114])


def rampa(im, cores, cortes=None):
    """luz de cada pixel -> degrau da rampa. cortes: limites entre os degraus;
    sem cortes, os degraus dividem por igual a faixa de luz do recorte."""
    out = im.copy()
    m = im[..., 3] > 0
    v = luz(im)
    if cortes is None:
        lo, hi = np.percentile(v[m], (3, 97))
        cortes = np.linspace(lo, hi, len(cores) + 1)[1:-1]
    out[m, :3] = np.array(cores, np.uint8)[np.searchsorted(cortes, v[m])]
    return out


def solido(im):
    """tira a sombra solta (alfa parcial): fica só o objeto"""
    out = im.copy()
    out[im[..., 3] < 255] = 0
    return out


def vira(im):
    return im[:, ::-1].copy()


def deita(im):
    """troca x por y (tábua deitada vira tábua em pé, com a luz ainda em cima/esquerda)"""
    return im.transpose(1, 0, 2).copy()


def repete(im, w, h):
    ih, iw = im.shape[:2]
    return np.tile(im, (-(-h // ih), -(-w // iw), 1))[:h, :w].copy()


_DEGRAU = {}
for _r in (MADEIRA, PEDRA[1:], BARRO, PALHA, NEVE, FERRO, ARDOSIA, REBOCO, VERDE, VAO):
    for _i, _c in enumerate(_r):
        _DEGRAU.setdefault(_c, (_r, _i))


def tom(im, n, onde=None):
    """n degraus na rampa do próprio material (negativo = sombra)"""
    out = im.copy()
    m = im[..., 3] == 255
    if onde is not None:
        m = m & onde
    for c in np.unique(im[m][:, :3], axis=0):
        r, i = _DEGRAU.get(tuple(int(v) for v in c), (None, 0))
        if r:
            out[m & (im[..., :3] == c).all(-1), :3] = r[min(max(i + n, 0), len(r) - 1)]
    return out


# ─── madeira: toras e varas da cerca do Forgotten Memories, tábuas do interior ──

TORA = {(77, 54, 51): MADEIRA[0], (71, 49, 53): MADEIRA[0], (96, 63, 54): MADEIRA[1], (107, 74, 71): MADEIRA[2],
        (134, 94, 81): MADEIRA[3], (165, 118, 96): MADEIRA[4], (166, 124, 103): MADEIRA[4]}
# para onde sai vara em cada módulo da cerca (o poste fica no meio da célula de 32)
CERCA = {"h_ini": "L", "h_fim": "O", "h_meio": "OL", "v_ini": "S", "v_fim": "N", "v_meio": "NS",
         "canto_no": "LS", "canto_ne": "OS", "canto_so": "LN", "canto_se": "ON", "poste": ""}
# colunas do poste de 13 px que ficam no poste fino
FINO = {7: [0, 1, 4, 6, 9, 11, 12], 9: [0, 1, 3, 4, 6, 8, 9, 11, 12]}


def tora(linha, coluna):
    """célula 32x32 da cerca do Forgotten Memories: linha 5 = poste solto, varas, vara em pé"""
    return solido(troca(corta("fm", 1824 + coluna * 32, linha * 32, 1856 + coluna * 32, linha * 32 + 32), TORA))


def poste(larg=7):
    """poste da cerca afinado (o original tem 13 px, quase o corpo do humano)"""
    p = tora(5, 0)[2:26, 9:22]
    linhas = [0, 2, 4, 6, 7] if larg == 7 else [0, 2, 3, 4, 5, 6, 7]
    return p[linhas + list(range(8, 24))][:, FINO[larg]]


def cerca(papel):
    im, varas, em_pe = novo(32, 32), tora(5, 1), tora(5, 2)
    lados = CERCA[papel]
    if "N" in lados:
        poe(im, em_pe[:12], 0, 0)
    if "O" in lados:
        poe(im, varas[:, :15], 0, 0)
    if "L" in lados:
        poe(im, varas[:, 15:], 15, 0)
    p = poste()
    poe(im, p, 12, 26 - p.shape[0])
    if "S" in lados:
        poe(im, em_pe[12:], 0, 12)
    return im


def tabuas(w, n, fila=0, junta=False):
    """n tábuas deitadas de 8 px, w de largura: piso do interior (room_common.png)"""
    t = corta("sala", 16, 64 + fila * 8, 256, 64 + (fila + n) * 8)
    if not junta:
        m = (t[..., :3] == MADEIRA[1]).all(-1)
        t[m, :3] = MADEIRA[3]
    return t[:, :w]


def deque_v(w, n, fila):
    """tabuleiro de tábuas atravessadas, com dois pregos em cada ponta"""
    t = tabuas(w, n, fila)
    for i in range(n):
        for x in (4, w - 5):
            t[i * 8 + 3, x, :3] = MADEIRA[1]
            t[i * 8 + 5, x, :3] = MADEIRA[1]
    return t


def viga(w):
    """viga deitada de 5 px: vara da cerca"""
    return repete(tora(5, 1)[10:15], w, 5)


def estaca(h, larg=7):
    """tronco descendo para a água: casca do poste, mais escura no pé molhado"""
    im = repete(poste(larg)[-12:-4], larg, h)
    im[h - 4:] = tom(im, -1)[h - 4:]
    im[h - 1, [0, -1]] = 0
    return im


def sombra(w, h):
    im = novo(w, h)
    im[:] = SOMBRA
    return im


# ─── água ───────────────────────────────────────────────────────────────────

LARG_MAD = 50                       # tabuleiro de madeira (estrada tem ~54 px)


# pedras soltas inteiras do Props.png (x, y, largura, altura), da maior para a menor
PEDRAS = {"g": (0, 482, 33, 30), "m": (66, 480, 31, 16), "p": (96, 481, 17, 14), "c": (67, 498, 29, 14)}


def pedra(nome):
    x, y, w, h = PEDRAS[nome]
    return corta("props", x, y, x + w, y + h)


def ponte_madeira_h(papel):
    """travessia leste-oeste: tábuas em pé, guarda-corpo de toras atrás e na frente,
    estacas na água. O da frente é parte separada (cobre quem passa)."""
    W, H = 32, 90
    chao, frente = novo(W, H), novo(W, H)
    x0, x1 = (6, W) if papel == "ini" else (0, W - 6) if papel == "fim" else (0, W)
    d = deita(deque_v(LARG_MAD, 4, {"ini": 0, "meio": 4, "fim": 8}[papel]))
    chao[20:20 + LARG_MAD, x0:x1] = d[:, x0:x1]
    cheio(chao, x0, 70, x1, 71, MADEIRA[4])                       # topo da viga da frente
    chao[71:76, x0:x1] = tom(viga(W), -1)[:, x0:x1]
    chao[20:22, x0:x1] = tom(chao, -1)[20:22, x0:x1]
    if papel == "meio":
        chao[76:88] = SOMBRA
        chao[86:88:1, 1::3] = 0
        poe(chao, estaca(14), 12, 74)
    else:
        sol = deita(viga(56))                                     # soleira no chão da margem
        chao[18:74, x0 if papel == "ini" else x1 - 5:(x0 + 5) if papel == "ini" else x1] = sol
        poe(chao, pedra("p"), 14 if papel == "ini" else 1, 74)   # encontro com a margem
    poe(chao, cerca("h_" + papel), 0, 0)
    poe(frente, cerca("h_" + papel), 0, 47)
    return chao, frente


def ponte_madeira_v(papel):
    """travessia norte-sul: tábuas atravessadas, corrimão de toras dos dois lados"""
    W, H = 66, 32
    chao, lados = novo(W, H), novo(W, H)
    y0, y1 = (9, H) if papel == "ini" else (0, 27) if papel == "fim" else (0, H)
    chao[y0:y1, 8:58] = deque_v(LARG_MAD, 4, {"ini": 2, "meio": 6, "fim": 10}[papel])[y0:y1]
    cheio(chao, 6, y0, 8, y1, MADEIRA[1])
    cheio(chao, 58, y0, 60, y1, MADEIRA[0])
    if papel == "meio":
        chao[:, 60:64] = SOMBRA
    elif papel == "ini":
        chao[y0:y0 + 5, 4:62] = viga(58)
    else:
        chao[y1 - 5:y1, 4:62] = viga(58)
    for x in (-7, 42):
        poe(lados, cerca("v_" + papel), x, 0)
    return chao, lados


# ponte de pedra: parapeito = muro baixo do Wall.png (tampo + face), arco com o vão
# escuro do Wall.png, piso = placas do EPIC nas cores da pedra do pack
LARG_PED = 56
LAJE = {(213, 199, 142): PEDRA[3], (208, 194, 137): PEDRA[3], (205, 190, 122): PEDRA[2], (179, 173, 110): PEDRA[1]}


def lajes(w, h, claras=()):
    """placas do EPIC. claras = placas (dono no desenho original, contadas de cima) um tom acima"""
    from scipy.ndimage import label
    cru = corta("epic_chao", 736, 384, 800, 448)
    alta, _ = label((cru[..., :3] == (208, 194, 137)).all(-1))
    im = troca(cru, LAJE)
    for k in claras:
        im[alta == k, :3] = PEDRA[4]
    return repete(im, w, h)


def pilar(alt=46):
    """pilar almofadado do Wall.png, encurtado no meio do painel"""
    p = corta("wall", 928, 96, 944, 160)
    return np.concatenate([p[:alt - 14], p[50:]])


def sem_musgo(im):
    """musgo e mato colados na pedra saem: pixel verde vira a pedra vizinha (town_styles)"""
    r, g, b = (im[..., i].astype(int) for i in range(3))
    return _fill_from_neighbors(im, (g > r) & (g > b) & (im[..., 3] > 0))


def no_escuro(im):
    """vão do arco (roxos escuros do pack)"""
    return np.isin(im[..., :3].reshape(-1, 3) @ np.array([65536, 256, 1]),
                   [r * 65536 + g * 256 + b for r, g, b in VAO]).reshape(im.shape[:2]) & (im[..., 3] == 255)


def arco():
    """arco do Wall.png até a linha d'água: o vão escurece em cima e deixa ver a água embaixo"""
    a = sem_musgo(corta("wall", 448, 896, 512, 932))
    yy, xx = np.mgrid[0:36, 0:64]
    v = no_escuro(a)
    a[v] = VAO[1] + (255,)
    a[v & ((yy >= 21) | ((yy >= 17) & ((xx + yy) % 2 == 0)))] = SOMBRA
    a[33:] = tom(a, -1)[33:]
    return a


def agua_sombra(w, h):
    """sombra na água na frente da ponte, desfeita em pontilhado"""
    im = sombra(w, h)
    yy, xx = np.mgrid[0:h, 0:w]
    im[(yy >= h - 3) & ((xx + yy) % 2 == 0)] = 0
    im[yy >= h - 1] = 0
    return im


# meios que se alternam: qual placa clara aparece em cada um (nenhuma no primeiro)
MEIOS = {"meio": (), "meio_b": (2,), "meio_c": (1,)}


def ponte_pedra_h(papel):
    """travessia leste-oeste; o meio é um arco (64 px)"""
    claras, papel, T = MEIOS.get(papel, ()), papel[:4], 20            # T: folga para o pilar de trás
    W, H = (64 if papel == "meio" else 40), 126 + T
    x0, x1 = (8, W) if papel == "ini" else (0, W - 8) if papel == "fim" else (0, W)
    muro = corta("wall", 449, 320, 513, 352)
    chao, frente = novo(W, H), novo(W, H)
    c, y = T + 18, T + 18 + LARG_PED                               # topo do piso, topo do parapeito da frente
    chao[c:y + 4, x0:x1] = lajes(W, LARG_PED + 4, claras)[:, x0:x1]
    poe(chao, muro[8:26, x0:x1], x0, T)                            # parapeito de trás: tampo e face de dentro
    chao[c:c + 2, x0:x1] = tom(chao, -1)[c:c + 2, x0:x1]
    poe(frente, muro[7:22, x0:x1], x0, y)                          # parapeito da frente: tampo e começo da face
    if papel == "meio":
        poe(frente, arco(), 0, y + 14)
        poe(chao, agua_sombra(W, 8), 0, y + 48)
    else:
        ini = papel == "ini"
        poe(frente, muro[16:32, x0:x1], x0, y + 8)
        perna = sem_musgo(corta("wall", 448, 896, 456, 928) if ini else corta("wall", 504, 896, 512, 928))
        poe(frente, perna, W - 8 if ini else 0, y + 14)             # encontro: a perna do arco vizinho
        poe(frente, pedra("p"), W - 24 if ini else 5, y + 30)       # pedras inteiras na margem
        px = 0 if ini else W - 16
        poe(chao, pilar(), px, c - 38)
        poe(frente, pilar(), px, y - 15)
    return chao, frente


def ponte_pedra_v(papel):
    """travessia norte-sul: parapeitos vistos de cima (lateral do muro do Wall.png)"""
    claras, papel, B = MEIOS.get(papel, ()), papel[:4], 12
    W, H = LARG_PED + 2 * B, 32
    chao, lados = novo(W, H + 20), novo(W, H + 20)
    y0, y1 = (8, H) if papel == "ini" else (0, 26) if papel == "fim" else (0, H)
    chao[y0:y1, B:W - B] = lajes(LARG_PED, H, claras)[y0:y1]
    muro = corta("wall", 450, 137, 462, 169)
    for x in (0, W - B):
        lados[y0:y1, x:x + B] = muro[y0:y1]
    lados[y0:y1, B - 1, :3] = PEDRA[2]                             # quina de dentro
    lados[y0:y1, W - 1, :3] = PEDRA[2]
    chao[y0:y1, B:B + 3] = tom(chao, -1)[y0:y1, B:B + 3]           # sombra do parapeito no piso
    if papel == "ini":
        chao[y0:y0 + 3, B:W - B, :3] = PEDRA[4]
        chao[y0 + 3, B:W - B, :3] = PEDRA[2]
        for x in (-2, W - 14):
            poe(lados, pilar()[:20], x, 0)
    elif papel == "fim":
        chao[y1 - 4:y1 - 1, B:W - B, :3] = PEDRA[4]
        chao[y1 - 1:y1 + 2, B:W - B] = PEDRA[2] + (255,)
        for x in (-2, W - 14):
            poe(lados, pilar(), x, y1 - 34)
    return chao, lados


# píer: tabuleiro de tábuas em nove partes (canto, beirada, miolo), estacas nas beiradas de água

PIER = {"no": (0, 0), "n": (0, 1), "ne": (0, 2), "o": (1, 0), "c": (1, 1), "l": (1, 2), "so": (2, 0), "s": (2, 1),
        "se": (2, 2)}


def pier(papel):
    r, c = PIER[papel]
    M = 8                                                          # folga em volta da célula de 32
    im, post = novo(32 + 2 * M, 32 + M + 18), novo(32 + 2 * M, 32 + M + 18)
    im[M:M + 32, M:M + 32] = tabuas(240, 4, 4 * r + 2)[:, 34 * c:34 * c + 32]
    fundo = M + 32
    if r == 0:                                                     # soleira na praia
        im[M:M + 5, M:M + 32] = viga(32)
    if r == 2:
        im[fundo:fundo + 5, M:M + 32] = tom(viga(32), -1)
        im[fundo - 1, M:M + 32] = MADEIRA[4] + (255,)
        im[fundo + 5:fundo + 14, M:M + 32] = agua_sombra(32, 9)
    if c == 0:
        cheio(im, M, M, M + 2, fundo + (5 if r == 2 else 0), MADEIRA[1])
    if c == 2:
        cheio(im, M + 30, M, M + 32, fundo + (5 if r == 2 else 0), MADEIRA[0])
        if r:
            im[M:fundo + (9 if r == 2 else 0), M + 32:M + 36] = SOMBRA
    if c != 1 or r == 2:
        x = {0: M, 1: M + 16, 2: M + 32}[c] - 4
        y = fundo + 4 if r == 2 else M + 20                        # pé da estaca
        p = poste(9)
        poe(post, p, x, y + 1 - p.shape[0])
        if r == 2:
            poe(im, estaca(12, 9), x, y - 1)
    return im, post, M


# ─── folha ──────────────────────────────────────────────────────────────────

PECAS = []            # (id, imagem, dados)


def peca(pid, im, base=None, foot=(0, 0), partes=None, **extra):
    """guarda a peça, aparada; base = (x, y) no desenho (padrão: meio do pé).
    partes: [(imagem do mesmo tamanho, y do y-sort)]"""
    ys, xs = np.nonzero(im[..., 3])
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    if base is None:
        base = ((x0 + x1) // 2, y1 - 1)
    d = {"base": [int(base[0] - x0), int(base[1] - y0)], "foot": [int(v) for v in foot]}
    d.update(extra)
    ps = []
    for p, sy in partes or []:
        py, px = np.nonzero(p[..., 3])
        a, b, c, e = px.min(), py.min(), px.max() + 1, py.max() + 1
        ps.append((p[b:e, a:c], [int(a - base[0]), int(b - base[1])], [0, int(sy - base[1])]))
    PECAS.append((pid, im[y0:y1, x0:x1], d, ps))


def modulo(conjunto, papel, im, passo, **k):
    peca("%s_%s" % (conjunto, papel), im, mod={"set": conjunto, "papel": papel, "passo": list(passo)}, **k)


def agua():
    for papel in ("ini", "meio", "fim"):
        chao, frente = ponte_madeira_h(papel)
        im = poe(chao.copy(), frente, 0, 0)
        modulo("ponte_madeira_h", papel, im, (32, 0), base=(16, 72), foot=(32, 6),
               feet=[[-16, -6, 32, 6], [-16, -54, 32, 6]], partes=[(chao, 20), (frente, 72)])
    for papel in ("ini", "meio", "fim"):
        chao, lados = ponte_madeira_v(papel)
        im = poe(chao.copy(), lados, 0, 0)
        modulo("ponte_madeira_v", papel, im, (0, 32), base=(33, 31), foot=(0, 0),
               feet=[[-32, -32, 14, 32], [18, -32, 14, 32]], partes=[(chao, 0), (lados, 25)])


    for papel in ("ini", *MEIOS, "fim"):
        chao, frente = ponte_pedra_h(papel)
        im = poe(chao.copy(), frente, 0, 0)
        w = im.shape[1]
        # base na emenda: x 0 do vizinho da direita = x 0 deste + passo
        modulo("ponte_pedra_h", papel, im, (w, 0), base=(w // 2, 108), foot=(w, 8),
               feet=[[-w // 2, -14, w, 14], [-w // 2, -88, w, 18]], partes=[(chao, 37), (frente, 108)])
    for papel in ("ini", *MEIOS, "fim"):
        chao, lados = ponte_pedra_v(papel)
        im = poe(chao.copy(), lados, 0, 0)
        w = im.shape[1]
        modulo("ponte_pedra_v", papel, im, (0, 32), base=(w // 2, 31),
               feet=[[-w // 2, -32, 12, 32], [w // 2 - 12, -32, 12, 32]], partes=[(chao, 0), (lados, 31)])
    for papel in PIER:
        im, post, m = pier(papel)
        junto = poe(im.copy(), post, 0, 0)
        partes = [(im, m), (post, m + (36 if papel in ("so", "s", "se") else 20))] if post.any() else None
        modulo("pier", papel, junto, (32, 32), base=(m + 16, m + 31), partes=partes)


# ─── divisas ────────────────────────────────────────────────────────────────

# muro baixo do Wall.png (anel 672..864 x 32..160): tampo de 14 px e face com o pé roído
MURO = {"h_meio": (677, 130, 709, 160), "h_meio_b": (738, 130, 770, 160), "canto_no": (672, 32, 696, 64),
        "canto_ne": (840, 32, 864, 64), "canto_so": (672, 128, 696, 160), "canto_se": (840, 128, 864, 160),
        "v_meio": (448, 40, 464, 72)}


def mureta(papel):
    """célula de 32: muro deitado com o tampo em y 18-32 e a face até 46; em pé, x 8-24"""
    im = novo(32, 48)
    if papel in ("h_ini", "h_fim"):
        m = corta("wall", *MURO["h_meio"])
        im[18:48, 8 if papel == "h_ini" else 0:32 if papel == "h_ini" else 24] = \
            m[:, 8 if papel == "h_ini" else 0:32 if papel == "h_ini" else 24]
        poe(im, pilar(), 4 if papel == "h_ini" else 12, 2)
    elif papel.startswith("h_"):
        im[18:48] = corta("wall", *MURO[papel])
    elif papel.startswith("canto"):
        c = corta("wall", *MURO[papel])
        x = 8 if papel[-1] == "o" else 0
        im[48 - c.shape[0]:48, x:x + 24] = c
    elif papel == "pilar":
        poe(im, pilar(), 8, 2)
    else:
        im[16:48, 8:24] = corta("wall", *MURO["v_meio"])
        if papel == "v_ini":
            im[:22] = 0
            poe(im, pilar()[:20], 8, 14)
        if papel == "v_fim":
            im[36:] = 0
            poe(im, pilar(), 8, 2)
    return im


FERRAGEM = {(148, 157, 168): FERRO[4], (180, 190, 194): FERRO[5]}


def porteira(aberta):
    """portãozinho de uma célula da cerca (Forgotten Memories, direto na grade de 32)"""
    y = 160 if aberta else 128
    return solido(troca(corta("fm", 2016, y, 2048, y + 32), {**TORA, **FERRAGEM}))


def folha_portao():
    """folha de 32 px para rua: estacas da porteira, mais altas, subindo para o meio"""
    g = porteira(False)[:, 13:17]                                  # vão de 1 px + estaca de 3
    t = g[[5, 6, 7, 8, 9, 10, 11, 9, 10, 9, 10] + [12, 13, 14] + [15, 16, 17, 18] * 2 + [19, 20, 21, 22, 23, 24]]
    im = novo(32, 32)
    for i in range(8):
        q = (7 - i) // 2
        im[4 + q:8 + q, i * 4:i * 4 + 4] = t[:4]
        im[8 + q:32, i * 4:i * 4 + 4] = t[4 + q:28]
    return im


def lanterna():
    """cabeça do poste de luz da vila (houses.png)"""
    return corta("casas", 1958, 378, 1970, 396)


def portao(aberto):
    """portão de rua: vão de 64 px entre dois pilares do Wall.png com lanterna"""
    im = novo(96, 88)
    fe = folha_portao()
    if aberto:                                                     # folhas viradas para trás, vistas de quina
        ponta = porteira(True)[7:25, 0:5]
        for x in (16, 75):
            topo = troca(np.tile(porteira(True)[1:5, 2:5], (8, 1, 1)), {MADEIRA[0]: MADEIRA[1], MADEIRA[1]: MADEIRA[2]})
            poe(im, topo, x + 1, 28)
            poe(im, np.concatenate([ponta[:9], ponta[5:9], ponta[5:18]]), x, 56)
    else:
        poe(im, fe, 16, 50)
        poe(im, vira(fe), 48, 50)
    for x in (0, 80):
        poe(im, pilar(60), x, 26)
        poe(im, lanterna(), x + 2, 10)
    return im


def divisas():
    for papel in ("h_ini", "h_meio", "h_fim", "v_ini", "v_meio", "v_fim", "canto_no", "canto_ne", "canto_so",
                  "canto_se", "poste"):
        im = cerca(papel)
        modulo("cerca", papel, im, (32, 32), base=(16, 24), foot=(14 if "v_" in papel or papel == "poste" else 32, 6))


    for papel in ("h_ini", "h_meio", "h_meio_b", "h_fim", "v_ini", "v_meio", "v_fim", "canto_no", "canto_ne",
                  "canto_so", "canto_se", "pilar"):
        modulo("mureta", papel, mureta(papel), (32, 32), base=(16, 46),
               foot=(16 if papel[0] in "vp" else 32, 12))


    for nome, ab in (("fechada", False), ("aberta", True)):
        modulo("porteira", nome, porteira(ab), (32, 32), base=(16, 24), foot=(0, 0) if ab else (32, 6),
               feet=[[-16, -6, 5, 6], [11, -6, 5, 6]] if ab else [[-16, -6, 32, 6]])
    for nome, ab in (("fechado", False), ("aberto", True)):
        peca("portao_vila_" + nome, portao(ab), base=(48, 85), foot=(0, 0) if ab else (96, 10),
             feet=[[-48, -10, 20, 10], [28, -10, 20, 10]] if ab else [[-48, -10, 96, 10]],
             lights=[["lamp", [-40, -66]], ["lamp", [40, -66]]])


# ─── rua viva ───────────────────────────────────────────────────────────────

def descasca(im, limite, vezes=1):
    """tira o anel de contorno: pixel escuro encostado no vazio"""
    im = im.copy()
    im[im[..., 3] < 200] = 0
    for _ in range(vezes):
        m = np.pad(im[..., 3] > 0, 1)
        borda = ~(m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:])
        im[borda & (luz(im) < limite)] = 0
    return im


def pano(w, h, cores):
    """tecido: trama do tapete da sala (room_common.png); cores = (base, claro)"""
    t = corta("sala", 124, 187, 148, 195)
    return repete(troca(t, {BARRO[2]: cores[0], BARRO[3]: cores[1]}), w, h)


def vara(h, larg=3):
    return repete(tora(5, 2)[:, 14:14 + larg], larg, h)


def toldo(listra, claro):
    """toldo de feira 68x27: faixas de 8 px, aba recortada em meia-lua"""
    im = novo(68, 27)
    for i, x in enumerate(range(0, 68, 8)):
        c = listra if i % 2 == 0 else claro
        f = pano(min(8, 68 - x), 27, c)
        f[:, -1, :3] = c[2]                                        # dobra entre as faixas
        f[17:19, :, :3] = c[2]                                     # quina da aba
        f[0:2, :, :3] = c[1]
        for y, corte in ((24, 1), (25, 2), (26, 3)):
            f[y, :corte] = 0
            f[y, f.shape[1] - corte:] = 0
        im[:, x:x + f.shape[1]] = f
    return im


def abobora():
    a = descasca(corta("maga", 199, 1035, 217, 1051), 85)
    a[:3] = 0                                                      # gavinha solta
    return troca(a, {(114, 67, 49): BARRO[1], (154, 102, 71): BARRO[2], (132, 168, 68): VERDE[2],
                     (192, 145, 92): (187, 133, 91)})


def pao():
    return rampa(descasca(corta("roca", 545, 228, 561, 238), 60), [PALHA[0], (187, 133, 91), PALHA[3]], (90, 130))


def repolho():
    """bola de folhas: pedaço cheio da copa de um arbusto do Plants.png"""
    t = corta("plantas", 905, 50, 915, 59)
    yy, xx = np.mgrid[0:9, 0:10]
    t[((xx - 4.5) / 5) ** 2 + ((yy - 4) / 4.5) ** 2 > 1] = 0
    return t


def balcao(w):
    """tampo e frente de tábuas"""
    im = novo(w, 27)
    im[0:11] = tom(tabuas(w, 2, 3), 1)[2:13]
    im[11:13, :, :] = MADEIRA[2] + (255,)
    im[13:27] = deita(tabuas(14, -(-w // 8), 7))[:, :w]
    im[25:27] = tom(im, -1)[25:27]
    return im


def banca(listra, claro, itens):
    im = novo(68, 66)
    for x in (3, 62):
        im[14:62, x:x + 3] = tom(vara(48), -1)
    poe(im, balcao(60), 4, 37)
    im[37:40, 7:62] = tom(im, -1)[37:40, 7:62]                     # sombra do toldo no tampo
    for q, x in itens:
        poe(im, q, x, 47 - q.shape[0])
    for x in (1, 64):
        im[20:65, x:x + 3] = vara(45)
    return poe(im, toldo(listra, claro), 0, 0)


def fogueira():
    """fogueira apagada: roda de pedrinhas do EPIC RPG, brasa morta e toras cruzadas"""
    im = novo(40, 30)
    yy, xx = np.mgrid[0:30, 0:40]
    d = ((xx - 19.5) / 15) ** 2 + ((yy - 16) / 9) ** 2
    im[d < 1] = VAO[2] + (255,)
    im[d < .45] = VAO[1] + (255,)
    epic = {v["id"]: v["rect"] for v in json.load(open(os.path.join(PACK, "epic.json")))["variants"]}
    seixo = [solido(corta("epic", x, y, x + w, y + h)) for x, y, w, h in (epic["pebble_" + c] for c in "cib")]
    for k in sorted(range(11), key=lambda k: np.sin(k * 2 * np.pi / 11)):
        a = k * 2 * np.pi / 11
        q = seixo[k % 3]
        poe(im, q, int(20 + 14 * np.cos(a)) - q.shape[1] // 2, int(17 + 8.5 * np.sin(a)) - q.shape[0] // 2)
    for k in range(18):                                            # duas toras em X
        poe(im, vara(4, 4), 11 + k, 10 + k // 3)
        poe(im, tom(vara(4, 4), -1), 25 - k, 9 + k // 2)
    return im


def cilindro(rx, ry, alt, borda, linha=480):
    """poço/canteiro redondo: tijolo do Wall.png enrolado, tampo claro, miolo vazio.
    Devolve (imagem, máscara do miolo)."""
    W, H = 2 * rx + 1, 2 * ry + 1 + alt
    im = novo(W, H)
    tij = sem_musgo(corta("wall", 448, linha, 608, linha + alt))
    yy, xx = np.mgrid[0:H, 0:W]
    dx, dy = (xx - rx) / (rx + .3), (yy - ry) / (ry + .3)
    for x in range(W):
        t = (x - rx) / (rx + .3)
        y0 = int(round(ry + ry * (1 - t * t) ** .5))
        u = int(80 + np.arcsin(t) * rx) % 160
        im[y0:y0 + alt, x] = tij[:H - y0, u]
        if t > .55:
            im[y0:y0 + alt, x:x + 1] = tom(im[y0:y0 + alt, x:x + 1], -1)
    tampo = dx ** 2 + dy ** 2 <= 1
    ix, iy = (xx - rx) / (rx - borda + .3), (yy - ry) / (ry - borda * .65 + .3)
    miolo = ix ** 2 + iy ** 2 <= 1
    im[tampo] = PEDRA[4] + (255,)
    ang = np.degrees(np.arctan2(dy, dx)) % 360
    im[tampo & ((ang % 36) < 100 / rx)] = PEDRA[2] + (255,)        # juntas do tampo
    im[miolo] = 0
    return im, miolo


AGUA = [(76, 131, 148), (76, 141, 157), (91, 153, 166), (107, 162, 175)]   # water_fm.png, a água do jogo


def telhadinho(meia, grossura):
    """duas águas vistas de frente: cumeeira do chalé (houses.png) com a tábua do beiral"""
    t = corta("casas", 98 - meia, 26, 98 + meia, 26 + 100)
    out = novo(2 * meia, 100)
    for x in range(2 * meia):
        q = int(abs(x - meia + .5) * .69)
        out[q:q + grossura, x] = t[q + 1:q + 1 + grossura, x]
        out[q, x] = BARRO[0] + (255,)
        for k, c in enumerate((MADEIRA[4], MADEIRA[3], MADEIRA[1], MADEIRA[1], MADEIRA[0])):
            out[q + grossura + k, x] = c + (255,)
    return out[:int(meia * .69) + grossura + 5]


def balde(agua=False):
    x = 448 if agua else 432
    b = rampa(descasca(corta("roca", x, 240, x + 16, 256), 62, 2), MADEIRA[1:5])
    return b


def poco():
    im = novo(64, 92)
    anel, miolo = cilindro(25, 11, 17, 6)
    fundo = novo(*anel.shape[1::-1])
    fundo[miolo] = VAO[1] + (255,)
    ag = repete(corta("agua", 0, 0, 32, 32), anel.shape[1], anel.shape[0])
    yy = np.mgrid[0:anel.shape[0], 0:anel.shape[1]][0]
    fundo[miolo & (yy > 10)] = ag[miolo & (yy > 10)]
    poe(fundo, anel, 0, 0)
    y = 50
    poe(im, fundo, 6, y)
    for x in (8, 52):                                              # esteios saindo do tampo
        im[26:y + 13, x:x + 4] = np.concatenate([vara(37), tom(vara(37), -2)[:, :1]], 1)
    im[34:37, 12:52] = viga(40)[:3]                                # eixo da corda
    im[37:y + 9, 31] = MADEIRA[5] + (255,)
    poe(im, telhadinho(30, 13), 2, 0)
    poe(im, balde(), 26, y + 2)
    return im


def roda():
    """janela redonda do chalé (houses.png): aro e cruz, sem o vidro; raios em X acrescentados"""
    r = corta("casas", 89, 148, 108, 165)
    ok = np.isin(r[..., 0], (99, 133)) & (r[..., 0] != r[..., 2])
    yy, xx = np.mgrid[0:17, 0:19]
    cx, cy = 98 - 89, 8
    d = (xx - cx) ** 2 + (yy - cy) ** 2
    r[~ok | (d > 74)] = 0
    r[(np.abs(xx - cx) == np.abs(yy - cy)) & (d < 45)] = MADEIRA[1] + (255,)
    r[d <= 3] = MADEIRA[4] + (255,)
    return r


def carroca():
    im = novo(78, 52)
    im[26:44, 10:52] = VAO[2] + (255,)                             # sombra debaixo do lastro
    im[34:44, 10:52] = SOMBRA
    from pack_farm import fringe, hay_pile
    poe(im, np.array(hay_pile(54, 17, 7, .45)), 0, -5)
    im[17:33, 3:59] = tabuas(56, 2, 9)
    im[17, 3:59] = MADEIRA[5] + (255,)
    im[32, 3:59] = MADEIRA[0] + (255,)
    for x in (3, 30, 56):
        im[14:34, x:x + 3] = tom(vara(20), -1)
    im[30:33, 59:77] = viga(18)[:3]                                # varal de puxar
    p = Image.fromarray(im)                                        # palha caindo por cima da tábua
    for semente, ate in ((21, 9), (4, 7), (13, 4)):
        fringe(p, 4, 58, 16, semente, ate)
    im = np.array(p)
    im[33:43, 74:76] = tom(vara(10), -1)[:, :2]
    for x in (7, 37):
        poe(im, roda(), x, 28)
    return im


def tronco(im, x, y, r, desenho, corte=0):
    """ponta redonda de um tronco deitado: anéis do toco serrado (Forgotten Memories)
    girados por `desenho`; corte 1 = rachado ao meio (só a metade de cima), 2 = fenda"""
    t = corta("fm_props", 272, 138, 306, 160)
    h, w = t.shape[:2]
    n = int(r + 1)
    for j in range(-n, n + 1):
        for i in range(-n, n + 1):
            d = np.hypot(i, j)
            if d > r or (corte == 1 and j > i * .2 + 2):
                continue
            a = np.arctan2(j, i) + desenho * 2.1
            q = t[int(h / 2 + d / r * (h / 2 - 1) * np.sin(a)), int(w / 2 + d / r * (w / 2 - 1) * np.cos(a))]
            k = int(np.searchsorted((72, 98, 118, 134), luz(q[None, None])[0, 0])) + 1
            k = 1 if d > r - 1.2 else max(k, 4) if d > r - 2.6 else max(k, 2)    # casca e o anel claro junto dela
            k -= i + j > r * .95                                        # lado de baixo na sombra
            im[y + j, x + i] = MADEIRA[max(k, 0)] + (255,)
    if corte == 1:
        for i in range(-n, n + 1):                                 # lasca clara na quina rachada
            j = int(np.floor(i * .2 + 2))
            if np.hypot(i, j) <= r:
                im[y + j, x + i] = MADEIRA[5] + (255,)
    if corte == 2:
        for k in range(int(r)):
            im[y - k + (k > 2), x + (k + 1) // 2] = MADEIRA[0] + (255,)


def lenha():
    """pilha de troncos deitados de ponta para quem olha: cada um no vão dos dois de
    baixo, casca atrás seguindo a curva, vão escuro e duas estacas escorando os lados"""
    chao, toras = 47, []                                           # (x, y, raio, desenho, corte)
    x = 9.
    for r in (7.2, 6, 7.6, 6.4):
        x += r
        toras.append((x, chao - r, r))
        x += r - .4
    fila = toras[:]
    for raios in ((6.4, 7, 6), (6.8, 5.6)):
        nova = []
        for (xa, ya, ra), (xb, yb, rb), r in zip(fila, fila[1:], raios):     # encostado nos dois de baixo
            d = np.hypot(xb - xa, yb - ya)
            a, b = ra + r - .3, rb + r - .3
            p = (a * a - b * b + d * d) / (2 * d)
            q = np.sqrt(max(a * a - p * p, 0))
            ux, uy = (xb - xa) / d, (yb - ya) / d
            nova.append((xa + ux * p + uy * q, ya + uy * p - ux * q, r))
        toras += nova
        fila = nova
    x, y, r = toras[7]
    toras[7] = (x, y + 4, r)                                       # meia tora: desce até encostar nas de baixo
    im = novo(74, 54)
    for y in range(chao - 3, chao + 3):                            # sombra no chão
        im[y, 10 + abs(y - chao):70 - abs(y - chao - 1)] = SOMBRA
    yy, xx = np.mgrid[0:54, 0:74]
    casca = poste(7)[-12:-4]
    escuro = np.zeros((54, 74), bool)
    for i, (x, y, r) in enumerate(toras):
        for k in range(6, 0, -1):                                  # casca vista por cima, some para trás
            m = (xx - x) ** 2 + (yy - y + k) ** 2 <= (r - k * .12) ** 2
            m &= (i != 7) | (yy - y + k <= (xx - x) * .2 + 2)      # a rachada pousa com o corte para baixo
            c = casca[(xx[m] * 0 + k + i * 3) % 8, (xx[m] - int(x - r) + i) % 7]
            im[m] = tom(c[None], -int(k > 4) - 1)[0]
            borda = m & ((xx - x) * .5 + (yy - y + k) < -r * .86)
            im[borda] = MADEIRA[3 if k < 5 else 2] + (255,)
        escuro |= (xx - x) ** 2 + (yy - y) ** 2 <= (r + 1.6) ** 2
    base = toras[0][1]
    miolo = np.zeros_like(escuro)
    for (xa, ya, _), (xb, yb, _) in zip(toras[:7], toras[1:7]):
        if abs(ya - yb) < 6 and ya > base - 20:
            for v in np.linspace(0, 1, 30):
                miolo |= (xx - xa - (xb - xa) * v) ** 2 + (yy - ya - (yb - ya) * v) ** 2 <= 9
    for f in (0, 1, 2, 4, 5):                                      # triângulo entre um e os dois de baixo
        ps = [toras[f], toras[f + 1], toras[(f + 4) if f < 3 else (f + 3)]]
        (x1, y1), (x2, y2), (x3, y3) = [q[:2] for q in ps]
        den = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
        a = ((y2 - y3) * (xx - x3) + (x3 - x2) * (yy - y3)) / den
        b = ((y3 - y1) * (xx - x3) + (x1 - x3) * (yy - y3)) / den
        miolo |= (a >= 0) & (b >= 0) & (a + b <= 1)
    im[miolo] = VAO[1] + (255,)
    for i, (x, y, r) in enumerate(toras):
        tronco(im, int(round(x)), int(round(y)), r, i % 3 + i * .3, {7: 1, 2: 2, 4: 2}.get(i, 0))
    v = vara(30)
    for x, passo in ((7, -1), (61, 1)):                            # estacas inclinadas para fora
        for k in range(30):
            dx = passo * (k // 9)
            im[chao + 1 - k, x + dx:x + dx + 3] = v[k]
        im[chao + 1 - 30, x + dx:x + dx + 3] = tom(v[:1], 1)[0]
        im[chao + 1:chao + 3, x + 2:x + 6] = np.where(im[chao + 1:chao + 3, x + 2:x + 6, 3:] > 200, im[chao + 1:chao + 3, x + 2:x + 6], np.array(SOMBRA, np.uint8))
    for x, y, w in ((17, chao + 2, 3), (31, chao + 3, 2), (44, chao + 1, 4), (57, chao + 3, 2), (38, chao + 3, 1)):   # lascas
        im[y, x:x + w] = MADEIRA[4 + (w > 2)] + (255,)
    for x, h in ((3, 4), (6, 3), (8, 5), (24, 3), (26, 4), (50, 3), (64, 3), (69, 5), (71, 3)):                         # capim no pé
        for k in range(h):
            im[chao + 2 - k, x + (k > 2)] = VERDE[min(k, 2)] + (255,)
    return im


def caixote(qual=0):
    x, y = ((109, 146), (131, 130))[qual]
    c = corta("masmorra", x, y, x + 21, y + (26 if qual == 0 else 42))
    return rampa(descasca(c, 50), MADEIRA[1:5], (66, 78, 92))


def caixotes():
    im = novo(50, 58)
    poe(im, caixote(1), 26, 14)
    poe(im, caixote(0), 4, 31)
    return im


def saco(folha, limites):
    """saco dos ícones, sem o anel e na cor do reboco"""
    if folha == "aberto":
        s = descasca(corta("icones", 192, 192, 224, 224), 60)
        out = rampa(s, [MADEIRA[3], REBOCO[1], REBOCO[2], REBOCO[3], (214, 217, 221)], limites)
    else:
        s = descasca(corta("icones", 96, 352, 128, 384), 60)
        out = rampa(s, [MADEIRA[3], REBOCO[0], REBOCO[1], REBOCO[2], REBOCO[3]], limites)
    return out


def sacos():
    im = novo(62, 42)
    f, a = saco("fechado", (70, 80, 90, 105)), saco("aberto", (90, 120, 160, 215))
    poe(im, f, -4, 4)
    poe(im, vira(f), 30, 3)
    poe(im, a, 14, 10)
    return im


def vaso(qual):
    if qual == "urna":
        u = solido(corta("maga", 0, 64, 31, 128))
        folhas = np.zeros(u.shape[:2], bool)
        folhas[:30] = True
        folhas[22:30, 9:22] = False
        folhas |= (u[..., :3] == (64, 74, 0)).all(-1)
        de = ((64, 74, 0), (103, 104, 74), (139, 135, 103), (175, 165, 127))
        verde = troca(u, dict(zip(de, VERDE)))
        out = troca(u, dict(zip(de, PEDRA[1:5])))
        out[folhas] = verde[folhas]
        return out
    v = solido(corta("maga", 96, 64, 128, 126))
    de = ((57, 61, 65), (99, 68, 35), (127, 96, 70), (140, 140, 57))
    out = troca(v, dict(zip(de, BARRO[:4])))
    out[:33] = troca(v, dict(zip(de, ((67, 103, 77), (67, 103, 77), MADEIRA[3], VERDE[2]))))[:33]
    return descasca(out, 47)


def varal():
    im = novo(84, 44)
    for x in (2, 78):
        im[3:43, x:x + 3] = vara(40)
        im[6:9, x - 2:x + 5] = viga(7)[:3]
    y_de = lambda x: 8 + int(round(5 * (1 - ((x - 41) / 38) ** 2)))
    for x in range(4, 80):
        im[y_de(x), x] = MADEIRA[5] + (255,)
    for x, w, h, c in ((9, 14, 18, LINHO), (25, 11, 13, TELHA), (38, 17, 21, LINHO), (57, 9, 12, ARDO), (68, 8, 15, TELHA)):
        p = pano(w, h, c)
        p[:, -1, :3] = c[2]
        p[h - 2:, :, :3] = c[2]
        p[:, w // 2, :3] = c[2]                                    # prega
        p[0:2, :, :3] = c[1]
        for i in range(w):
            im[y_de(x + i):y_de(x + i) + h, x + i] = p[:, i]
    return im


LINHO = ((189, 177, 138), (206, 194, 156), (160, 144, 114))
TELHA = (BARRO[2], BARRO[3], BARRO[1])
ARDO = (ARDOSIA[2], ARDOSIA[3], ARDOSIA[1])
PALHAS = (PALHA[2], PALHA[3], PALHA[1])


def seta(w, dir_):
    """tábua de placa com a ponta em seta (tábua do piso)"""
    t = tom(tabuas(w, 1, 12), 1)
    for y in range(8):
        k = abs(y - 3.5) + .5
        t[y, w - int(k):] = 0
    t[2:4, 4:w - 8:3, :3] = MADEIRA[1]                             # letreiro: risquinhos
    t[4, 5:w - 9:4, :3] = MADEIRA[1]
    return t if dir_ > 0 else vira(t)


def placa():
    im = novo(40, 46)
    im[2:45, 18:21] = vara(43)
    im[2:45, 21] = MADEIRA[0] + (255,)
    poe(im, seta(28, 1), 11, 6)
    poe(im, seta(25, -1), 3, 17)
    poe(im, pedra("p"), 11, 33)
    return im


def bebedouro():
    """cocho de tora escavada: casca do poste deitada, água do jogo no vão"""
    im = novo(56, 30)
    for x in (8, 40):
        poe(im, estaca(10), x, 18)
    tronco = deita(repete(tora(5, 0)[14:22, 9:22], 13, 52))
    im[3:9, 2:54] = tom(tronco, 1)[0:6]
    im[9:23, 2:54] = np.concatenate([tronco[2:8], tronco[6:13], tronco[12:13]])
    im[4:9, 5:51] = MADEIRA[0] + (255,)
    im[5:10, 6:50] = corta("agua", 0, 20, 32, 25)[:, np.arange(44) % 32]
    im[10, 3:53] = MADEIRA[4] + (255,)
    for x in (2, 53):
        im[3, x] = im[22, x] = 0
    return im


def rua():
    peca("banca_barro", banca(TELHA, LINHO, [(abobora(), 6), (abobora(), 21), (repolho(), 38), (repolho(), 47)]),
         base=(34, 63), foot=(64, 24))
    peca("banca_palha", banca(PALHAS, (MADEIRA[4], MADEIRA[5], MADEIRA[3]), [(pao(), 7), (pao(), 22), (abobora(), 42)]),
         base=(34, 63), foot=(64, 24))
    peca("fogueira", fogueira(), foot=(28, 14))
    peca("poco", poco(), foot=(50, 24))
    peca("carroca", carroca(), base=(32, 43), foot=(54, 14))
    peca("lenha", lenha(), foot=(56, 14))
    peca("caixotes", caixotes(), foot=(40, 14))
    peca("sacos", sacos(), foot=(34, 10))
    peca("vaso_urna", vaso("urna"), foot=(22, 10))
    peca("vaso_barro", vaso("barro"), foot=(24, 10))
    peca("varal", varal(), foot=(78, 4))
    peca("placa_rua", placa(), foot=(12, 6))
    peca("bebedouro", bebedouro(), foot=(50, 12))


# ─── centro de praça por povo ───────────────────────────────────────────────
# Todos em cima do mesmo disco de pedra do pack (Props.png, o do coreto) e com o mesmo
# pé (74x30): qualquer um entra no lugar do coreto ("plaza" no continent.json). A pedra
# do disco e do objeto é a das casas do estilo (houses.png -> houses_<estilo>.png).

_estilos = {}


def do_estilo(im, estilo):
    """cor do pack -> cor que o mesmo pixel tem na folha de casas do estilo"""
    if estilo not in _estilos:
        base = corta("casas", 0, 0, 2048, 784)
        novo_ = np.array(Image.open(os.path.join(PACK, "houses_%s.png" % estilo)).convert("RGBA"))[:784]
        m = base[..., 3] == 255
        k = base[m][:, :3].astype(int) @ [65536, 256, 1]
        u, i = np.unique(k, return_index=True)
        _estilos[estilo] = (base[m][i][:, :3].astype(int), novo_[m][i][:, :3])
    de, para = _estilos[estilo]
    out = im.copy()
    m = im[..., 3] == 255
    def cor(c):
        return para[((de - np.array(c, int)) ** 2).sum(1).argmin()]
    for c in np.unique(im[m][:, :3], axis=0):
        # tampo claro: na casa essa cor é reboco; aqui é pedra, um tom acima da face
        claro = {PEDRA[4]: 1.10, PEDRA[5]: 1.22}.get(tuple(int(v) for v in c))
        claro = claro if tuple(cor(PEDRA[3])) != PEDRA[3] else None      # estilo que não muda a pedra
        novo_c = np.minimum(cor(PEDRA[3]) * claro, 240) if claro else cor(c)
        out[m & (im[..., :3] == c).all(-1), :3] = novo_c
    return out


GELO = dict(zip(PEDRA, (NEVE[0], NEVE[0], NEVE[1], (163, 172, 184), NEVE[2], NEVE[3])))
GELO[(138, 113, 105)] = NEVE[0]


def praca(alt, estilo, *camadas):
    """disco do pack + camadas (imagem, x do centro, y do pé contado do meio do disco)"""
    W, cy = 112, alt + 6
    im = novo(W, cy + 20)
    chao = solido(corta("props", 234, 261, 316, 299))
    poe(im, troca(chao, GELO) if estilo == "neve" else do_estilo(chao, estilo), 15, cy - 17)
    for c, x, y in camadas:
        poe(im, c, W // 2 + x - c.shape[1] // 2, cy + y - c.shape[0])
    return im


def altar():
    """pedestal do EPIC (plaque) na pedra do pack"""
    a = corta("epic", 128, 193, 183, 237)
    return rampa(solido(a), PEDRA[1:5], (95, 130, 175))


def bigorna():
    """silhueta da bigorna da placa da forja (farm.png), refeita grande; ferro do pack"""
    im = novo(66, 40)
    F = FERRO
    for x in range(2, 64):                                         # mesa: bico à esquerda, talão à direita
        bico = max(0, 16 - x)
        a, b = 3 + bico // 5, 10
        cheio(im, x, a, x + 1, b, F[5] if x > 15 else F[4])        # tampo (luz)
        cheio(im, x, b, x + 1, max(b + 1, 20 - bico * 9 // 14), F[3] if x < 50 else F[2])
    cheio(im, 16, 10, 17, 20, F[4])
    cheio(im, 55, 4, 59, 7, F[2])                                  # furo do talão
    for y in range(20, 29):                                        # cintura
        k = (0, 3, 5, 6, 6, 6, 5, 3, 1)[y - 20]
        cheio(im, 20 + k, y, 52 - k, y + 1, F[2])
        cheio(im, 20 + k, y, 24 + k, y + 1, F[3])
        cheio(im, 46 - k, y, 52 - k, y + 1, F[1])
    im[20:22] = tom(im, -1)[20:22]
    cheio(im, 13, 29, 59, 31, F[4])                                # sapata
    cheio(im, 13, 31, 59, 38, F[2])
    cheio(im, 13, 31, 17, 38, F[3])
    cheio(im, 52, 31, 59, 38, F[1])
    cheio(im, 13, 37, 59, 38, F[0])
    return im


def martelo():
    m = corta("masmorra", 325, 13, 342, 66)
    m = descasca(m, 48)
    cabo, cab = rampa(m, MADEIRA[1:5]), rampa(m, FERRO[1:6])
    cabo[:12] = cab[:12]
    return cabo


def anjo():
    """anjo do Props.png sem o pedestal de tijolo"""
    a = corta("props", 204, 12, 256, 116)
    a[84:, :13] = 0
    a[84:, 46:] = 0
    a[98:, :14] = 0
    a = troca(sem_musgo(a), GELO)
    op = a[..., 3] > 0                                             # neve parada em cima
    topo = op & ~np.pad(op, ((2, 0), (0, 0)))[:-2]
    a[topo] = NEVE[4] + (255,)
    return a


def icone(x, y, cores, limite=60, cortes=None):
    im = rampa(descasca(corta("icones", x, y, x + 32, y + 32), limite), cores, cortes)
    ys, xs = np.nonzero(im[..., 3])
    return im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


OSSO = [(133, 101, 85), (157, 135, 112), (180, 159, 125), (206, 194, 156)]


def totem():
    """tronco da cerca engrossado, três carrancas dos ícones (caveira, elmo de chifre), galhada"""
    im = novo(60, 104)
    casca = tora(5, 0)[14:22, 9:22]
    t = repete(np.concatenate([casca[:, :3], casca[:, 3:6], casca[:, 3:10], casca[:, 4:10], casca[:, 10:]], 1), 22, 74)
    poe(im, t, 19, 28)
    for y in (46, 70, 94):                                         # faixas pintadas de barro
        im[y:y + 4, 19:41] = troca(im[y:y + 4, 19:41], {MADEIRA[1]: BARRO[1], MADEIRA[2]: BARRO[2], MADEIRA[0]: BARRO[0]})
        im[y, 19:41] = MADEIRA[0] + (255,)
    galho = icone(128, 256, [MADEIRA[2], MADEIRA[3], MADEIRA[4], MADEIRA[5]])
    cav = icone(32, 256, OSSO)
    elmo = icone(96, 256, OSSO)
    poe(im, galho, 30 - galho.shape[1] // 2, 2)
    poe(im, cav, 30 - cav.shape[1] // 2, 20)
    mad = icone(32, 256, MADEIRA[1:5])
    poe(im, mad, 30 - mad.shape[1] // 2, 50)
    poe(im, elmo, 30 - elmo.shape[1] // 2, 73)
    for x, tab in ((3, vira), (41, lambda a: a)):                  # asas: tábuas em leque
        for i, w in enumerate((16, 13, 9)):
            q = tom(tabuas(w, 1, i), -1 if i == 1 else 0)[:7]
            q[5:, -2:] = 0
            q = tab(q)
            poe(im, q, 41 if x == 41 else 19 - w, 36 + i * 7)
    return im


CHAMA = [(138, 80, 74), (182, 108, 54), (200, 140, 70), (244, 184, 94), (255, 224, 158), (253, 240, 220)]


def braseiro():
    im = novo(60, 92)
    a = altar()
    poe(im, a, 30 - a.shape[1] // 2, 92 - a.shape[0])
    c, miolo = cilindro(20, 7, 14, 4, 488)
    for y in range(14, 29):                                        # bacia: afina para baixo
        k = max(0, (y - 14) * 2 // 3)
        c[y, :k] = 0
        c[y, 41 - k:] = 0
    im = do_estilo(im, "cinzas")
    c = do_estilo(c, "cinzas")
    c[miolo] = VAO[1] + (255,)
    poe(im, c, 10, 36)
    brasa = icone(128, 128, [ARDOSIA[0], ARDOSIA[1], ARDOSIA[2]], 45)
    poe(im, brasa[:11], 30 - brasa.shape[1] // 2, 35)
    f = corta("serra", 146, 230, 178, 280)
    f[f[..., 3] < 150] = 0
    v = f[..., :3].max(-1)
    f[v < 110] = 0
    from scipy.ndimage import label
    l, n = label(f[..., 3] > 0, np.ones((3, 3)))
    f[l != np.bincount(l[l > 0]).argmax()] = 0
    f[f[..., 3] > 0, 3] = 255
    poe(im, rampa(f, CHAMA, (105, 135, 165, 200, 235)), 13, -2)
    return im


# cabeça de serpente de lado (inventada; tons da pedra): focinho à esquerda, olho fundo
CABECA = ("....33333...", "..344444433.", ".34414444332", "344444443332", "222224443332", "..3333333322", "...22222222.")


def serpentes():
    """tronco trançado do magecity virado pedra: sem as raízes e os galhos, com escamas e
    duas cabeças olhando para fora"""
    t = solido(corta("maga", 0, 394, 32, 484))
    t = rampa(t, PEDRA[1:5], (90, 118, 145))
    t[:20] = 0
    t[71:] = 0
    yy, xx = np.mgrid[0:t.shape[0], 0:t.shape[1]]
    esc = (yy % 4 == 0) & ((xx + yy // 4 * 2) % 4 < 2)
    t = tom(t, -1, esc)
    im = novo(46, 76)
    poe(im, t, 7, 0)
    cab = novo(12, 7)
    for y, l in enumerate(CABECA):
        for x, c in enumerate(l):
            if c != ".":
                cab[y, x] = PEDRA[int(c)] + (255,)
    op = im[18:24, :, 3] > 0
    xs = np.nonzero(op.any(0))[0]
    poe(im, cab, xs.min() - 7, 14)
    poe(im, vira(cab), xs.max() - 4, 14)
    return do_estilo(im[12:71], "costa")


def aro():
    """aro negro do portal (Props.png)"""
    a = corta("props", 62, 155, 130, 228)
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    cy, cx = 191.5 - 155, 95.5 - 62
    r = np.hypot(yy - cy, xx - cx)
    ok = np.isin(a[..., :3].reshape(-1, 3) @ np.array([65536, 256, 1]),
                 [q[0] * 65536 + q[1] * 256 + q[2] for q in VAO]).reshape(r.shape)
    a[~ok | (r > 33.5)] = 0
    return a


def arvore_santuario():
    """árvore do pack com o santuário do Props.png no pé e lanternas da vila na copa"""
    d = json.load(open(os.path.join(PACK, "trees.json")))
    x, y, w, h = [v for v in d["variants"] if v["id"] == "green_tree2"][0]["rect"]
    im = novo(w + 8, h + 6)
    poe(im, solido(corta("arvores", x, y, x + w, y + h)), 4, 0)
    for lx, ly in ((14, 66), (64, 62), (40, 72)):
        im[ly - 6:ly, lx + 5] = MADEIRA[1] + (255,)
        poe(im, lanterna()[2:15], lx, ly)
    s = corta("props", 208, 198, 239, 244)
    poe(im, s, (w + 8) // 2 - 16, h + 6 - 46)
    return im


CRISTAL = [(65, 55, 79), (72, 76, 105), (110, 120, 134), (138, 150, 168), (186, 196, 210), (214, 222, 230)]


def lasca(w, h, tomba=0):
    """cristal de três faces chapadas e ponta em bico (forma inventada a partir da druza dos
    ícones; tons do vidro e da neve do pack)"""
    im = novo(w + abs(tomba), h)
    bico = w * 3 // 4
    for y in range(h):
        k = max(0, (bico - y) * (w / 2) / bico)
        d = round(tomba * (h - 1 - y) / h) if tomba > 0 else round(-tomba * y / h)
        a, b = k * .8, w - k * 1.2
        q1, q2 = a + (b - a) * .3, a + (b - a) * .68
        for x in range(int(round(a)), int(round(b))):
            c = 4 if x < q1 else 3 if x < q2 else 1
            if y < bico:
                c = 5 if x < q2 else 2                             # facetas da ponta
            if x == int(q1) and y >= bico:
                c = 5
            if y > h - min(h // 4, 9) and c > 1:
                c -= 1                                             # escurece para o pé
            im[y, x + d] = CRISTAL[c] + (255,)
    return im


def cristais():
    im = novo(80, 84)
    for w, h, t, x, y in ((13, 44, -7, 6, 32), (14, 48, 8, 50, 28), (19, 72, 0, 30, 4), (12, 34, -4, 20, 46),
                          (13, 38, 5, 44, 44)):
        poe(im, lasca(w, h, t), x, y)
    d = icone(0, 160, CRISTAL)
    poe(im, d[:-5], 2, 62)
    poe(im, vira(d)[:-5], 56, 62)
    poe(im, d[8:-5], 30, 70)
    return im


def identidade():
    def centro(povo, im, luzes=()):
        W, H = im.shape[1], int(np.nonzero(im[..., 3].any(1))[0].max()) + 1
        peca("praca_" + povo, im, base=(W // 2, H - 1), foot=(74, 30),
             **({"lights": [[k, [x, y]] for k, x, y in luzes]} if luzes else {}))
    rocha = lambda q: do_estilo(q, "rocha")
    centro("rocha", praca(76, "rocha", (rocha(altar()), 0, 11), (bigorna(), 0, -13), (martelo(), 33, 9)))
    centro("neve", praca(98, "neve", (anjo(), 0, 6)))
    centro("rubra", praca(98, "rubra", (totem(), 0, 6)))
    centro("cinzas", praca(84, "cinzas", (braseiro(), 0, 9)), [("fire", 0, -78)])
    centro("costa", praca(78, "costa", (do_estilo(altar(), "costa"), 0, 11), (serpentes(), 0, -14)))
    centro("sombria", praca(66, "sombria", (aro(), 0, 4)))
    centro("floresta", praca(124, "floresta", (arvore_santuario(), 0, 11)),
           [("lamp", -22, -78), ("lamp", 28, -82), ("lamp", 4, -72)])
    centro("prado", praca(76, "prado", (cristais(), 0, 11)))


# ─── calçamentos ────────────────────────────────────────────────────────────

TERRA = {(152, 115, 76): MADEIRA[4], (130, 94, 72): MADEIRA[3], (147, 109, 83): MADEIRA[3], (167, 140, 97): PEDRA[3]}


def piso_barro():
    """barro com pedra do Forgotten Memories: as quatro células com mais pedra"""
    c = [troca(corta("fm", 1440 + x * 32, 576 + y * 32, 1472 + x * 32, 608 + y * 32), TERRA)
         for x, y in ((2, 3), (0, 0), (3, 1), (0, 3))]
    return np.concatenate([np.concatenate(c[:2], 1), np.concatenate(c[2:], 1)])


def piso_tabua():
    """piso do interior, com as juntas arrumadas para fechar em 64 px"""
    t = tabuas(64, 8, 3)
    for i, x in enumerate((9, 41, 25, 57, 14, 46, 30, 4)):
        t[i * 8 + 2:i * 8 + 7, x, :3] = MADEIRA[1]
        t[i * 8 + 4, [(x - 3) % 64, (x + 3) % 64], :3] = MADEIRA[1]
    return t


def piso_lajes(cores, junta, mancha):
    """lajes soltas do Forgotten Memories (1312..1470 x 130..290) reassentadas num
    ladrilho de 64 que dá a volta: cada laje entra no primeiro lugar livre"""
    from scipy.ndimage import binary_dilation, label
    f = corta("fm", 1312, 130, 1470, 290)
    mato = (f[..., :3] == (178, 159, 83)).all(-1)
    lab, n = label((f[..., 3] > 0) & ~mato)
    pecas_ = []
    for k in range(1, n + 1):
        ys, xs = np.nonzero(lab == k)
        if 40 <= len(ys) <= 380:
            q = f[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
            q[lab[ys.min():ys.max() + 1, xs.min():xs.max() + 1] != k] = 0
            pecas_.append((len(ys), k, q))
    pecas_.sort(key=lambda t: (-t[0], t[1]))
    T = 64
    im = novo(T, T)
    im[:] = junta + (255,)
    cheio_ = np.zeros((T, T), bool)
    for volta in range(3):
        for _, _, q in pecas_:
            yy, xx = np.nonzero(q[..., 3])
            gordo = np.pad(q[..., 3] > 0, 1)
            gy, gx = np.nonzero(binary_dilation(gordo, np.ones((3, 3))))
            achou = next(((y, x) for y in range(0, T) for x in range(0, T)
                          if not cheio_[(yy + y) % T, (xx + x) % T].any()
                          and not cheio_[(gy + y - 1) % T, (gx + x - 1) % T].any()), None)
            if achou:
                y, x = achou
                im[(yy + y) % T, (xx + x) % T] = q[yy, xx]
                cheio_[(yy + y) % T, (xx + x) % T] = True
    return troca(im, dict(zip(((192, 175, 131), (167, 140, 97), (147, 109, 83)), cores)) | {(178, 159, 83): mancha})


def pisos():
    basalto = [tuple(int(v) for v in do_estilo(np.array([[c + (255,)]], np.uint8), "cinzas")[0, 0, :3]) for c in PEDRA]
    for nome, im in (("barro", piso_barro()), ("tabua", piso_tabua()),
                     ("laje_neve", piso_lajes((NEVE[3], NEVE[2], NEVE[1]), (163, 172, 184), NEVE[4])),
                     ("laje_cinza", piso_lajes((basalto[3], basalto[2], basalto[1]), ARDOSIA[0], basalto[4]))):
        peca("piso_" + nome, im, base=(32, 63), piso=[64, 64])


def escreve():
    """prateleiras de 512 px, 2 px de folga"""
    itens = []
    for pid, im, d, ps in PECAS:
        itens.append((pid, None, im))
        itens += [(pid, i, p[0]) for i, p in enumerate(ps)]
    LARG, folga = 512, 2
    x = y = alto = 0
    onde = {}
    for pid, i, im in sorted(itens, key=lambda t: -t[2].shape[0]):
        h, w = im.shape[:2]
        if x + w > LARG:
            x, y, alto = 0, y + alto + folga, 0
        onde[pid, i] = (x, y)
        x += w + folga
        alto = max(alto, h)
    folha = novo(LARG, y + alto)
    for pid, i, im in itens:
        px, py = onde[pid, i]
        folha[py:py + im.shape[0], px:px + im.shape[1]] = im
    var = []
    for pid, im, d, ps in PECAS:
        v = {"id": pid, "rect": [*onde[pid, None], im.shape[1], im.shape[0]], **d}
        if ps:
            v["parts"] = [{"rect": [*onde[pid, i], p.shape[1], p.shape[0]], "origin": o, "sort": s}
                          for i, (p, o, s) in enumerate(ps)]
        var.append(v)
    Image.fromarray(folha).save(os.path.join(PACK, "vila.png"), optimize=True)
    with open(os.path.join(PACK, "vila.json"), "w") as f:
        json.dump({"res": 1, "sheet": "vila.png", "source": "tools/world/pack_vila.py", "variants": var}, f, indent=1)
    print("vila: %d variantes, folha %dx%d" % (len(var), LARG, folha.shape[0]))


def main():
    agua()
    divisas()
    rua()
    identidade()
    pisos()
    escreve()


if __name__ == "__main__":
    main()
