#!/usr/bin/env python3
"""A laje rachada do corredor da mina e o fio de água escura que sai de baixo dela (missão sombras_mina).

Pedra: o mesmo menir da sala do fundo (pedra_fluxo.py), mais largo e baixo, com os entalhes de simbolos_fluxo.py, partido ao
meio. As duas metades são sempre as mesmas; o que muda é a distância entre elas. Luz e água nas cores do monolito e das poças.
Nada das folhas mina_* atuais é gravado aqui.

python3 mina_laje.py [pasta]      grava mina_laje(.png, _brilho.png, .json) e mina_fio(.png, _brilho.png); sem pasta, images/interior
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

import mina_dentro as D
import pack_modelos as M
import pedra_fluxo as PF
import ruinas as R

INTERIOR = os.path.join(os.path.dirname(M.PACK), "interior")
LUGAR = (2144, 1194)                    # o pé da laje no mapa da mina, encostada na parede do norte
BEBE = (2108, 1209)                     # a poça onde o morcego bebe
FIO = [(2146, 1195), (2134, 1202), (2119, 1207), (2108, 1209), (2095, 1213), (2086, 1222), (2078, 1236), (2062, 1245), (2040, 1243), (2018, 1246), (1998, 1237), (1980, 1240)]
LUZ = np.vstack([PF.FLUXO[1:], [(212, 238, 238)]])
FORCA = np.array([80, 140, 200, 240])
W, H, OX, OY = 96, 78, 48, 66            # a célula, com o pé da laje em (OX, OY)
FOLGA = [10, 8.6, 6.4, 4.2, 2.2, 0.8, 0]        # o vão ao fechar; o último é o estado final
APAGA = [1, 0.88, 0.70, 0.50, 0.30, 0.12, 0]    # e a luz que sobra em cada um
VIVA = 6                                 # aberta: a luz respira
PULSO = 8                                # a luz sobe pela rachadura e corre pela água até o morcego


def pedra():
    r = np.random.default_rng(12)
    T = M.tela(420, 210, 300)
    talhos = ((-15, -29, "fonte", 1.35, .22, 0), (15, -30, "rede", 1.3, .28, 0))
    PF.menir(T, r, 0, 0, 64, 55, 0, 9, 1.0, 2, 0, 0, "pedra_antiga", .4, [(x + 1, y, 6.6 * k) for x, y, _n, k, _g, _f in talhos])
    for x, y, nome, tam, gasto, vivo in talhos:
        PF.entalha(T, r, nome, x, y, tam, gasto, r.uniform(-.1, .1), vivo)
    p = np.zeros((H, W, 4), np.uint8)
    q = T[M.OY - OY:M.OY - OY + H, M.OX - OX:M.OX - OX + W]
    p[:] = q
    fria = p[..., :3] * .55 + np.array([R.cor(D.PAREDE[2][k]) for k in np.clip((p[..., :3].mean(-1) / 34).astype(int), 0, 5).ravel()], float).reshape(H, W, 3) * .45      # assenta na parede do corredor
    p[..., :3] = np.where(p[..., 3:] > 0, fria, 0)
    for y in range(OY - 4, H):                                                # sem a risca reta do pé do menir
        p[y, p[y, :, 3] > 0, :3] = p[OY - 5 - (y - OY + 4) % 4, p[y, :, 3] > 0, :3]
    come = 2 + nd.gaussian_filter1d(PF._torto(r, W, 13, 3.6), 1.5) + np.clip(np.abs(np.arange(W) - OX) - 24, 0, 9) * .55     # o pé afunda no chão, sem linha reta
    yy = np.mgrid[0:H, 0:W][0]
    baixo = OY + 5 - come[None]
    p[yy > baixo] = 0
    p[(yy > baixo - 3) & (p[..., 3] > 0), :3] = (p[(yy > baixo - 3) & (p[..., 3] > 0), :3] * .66).astype(np.uint8)
    return p


def racha():
    """x da rachadura em cada linha: desce aos trancos, igual às rachas do menir"""
    r = np.random.default_rng(5)
    return OX - 1 + np.round(PF._torto(r, H, 9, 4.2) + PF._torto(r, H, 4, 1.1))


PEDRA, RACHA = pedra(), racha()


def pinta(campo):
    n = np.digitize(campo, (.10, .34, .60, .84)) - 1
    v = np.zeros(campo.shape + (4,), np.uint8)
    m = n >= 0
    v[m, :3], v[m, 3] = LUZ[n[m]], FORCA[n[m]]
    return v


def quadro(folga, luz, onda=0., sobe=None):
    """(arte, brilho): folga = px entre as metades no pé; luz = 0 apagada; onda = respiro; sobe = altura (0..1) da luz que está passando"""
    a, yy, xx = np.zeros((H, W, 4), np.uint8), *np.mgrid[0:H, 0:W]
    vao = np.zeros((H, W), bool)
    for y in range(H):
        t = np.clip((OY - y) / 55, 0, 1)
        f = folga * (1 - .45 * t)                                             # abriu mais no pé, por onde a carroça passava
        e, d = int(round(f / 2)), int(round(f - round(f / 2)))
        esq, dir_ = PEDRA[y].copy(), PEDRA[y].copy()
        c = int(RACHA[y])
        esq[c + 1:], dir_[:c + 1] = 0, 0
        esq, dir_ = np.roll(esq, -e, 0), np.roll(dir_, d, 0)
        a[y] = np.where(esq[:, 3:] > 0, esq, dir_)
        if (PEDRA[y, c - 2:c + 4, 3] > 0).all():
            vao[y, c - e + 1:c + d + 1] = True
    a[vao] = (*D.ESCURO, 255)
    dentro = nd.binary_dilation(vao, np.ones((1, 3))) & ~vao & (a[..., 3] > 0)
    a[dentro & (xx < OX), :3] = (a[dentro & (xx < OX), :3] * .62).astype(np.uint8)       # a quina do corte: sombra na metade da esquerda, luz na da direita
    a[dentro & (xx >= OX), :3] = np.minimum(a[dentro & (xx >= OX), :3] * 1.14, 255).astype(np.uint8)
    if folga < 1:                                                              # fechou: fica a cicatriz, um risco escuro de um pixel
        for y in range(H):
            c = int(RACHA[y])
            if a[y, c, 3] and y % 11 != 4:
                a[y, c, :3] = (a[y, c, :3] * .5).astype(np.uint8)
                a[y, c + 1, :3] = np.minimum(a[y, c + 1, :3] * 1.1, 255).astype(np.uint8)
    pedra_ = a[..., 3] > 0
    sombra = nd.binary_dilation(pedra_, np.ones((5, 7))) & ~pedra_ & (yy > OY - 4)
    a[sombra] = (*D.ESCURO, 96)
    if luz <= 0:
        return a, np.zeros_like(a)
    alt = np.clip((OY - yy) / 55, 0, 1)
    largo = np.maximum(vao.sum(1), 1)[:, None]
    fora = nd.distance_transform_edt(~vao) if vao.any() else np.abs(xx - RACHA[:, None]) + 20 * ~pedra_
    borda = nd.distance_transform_edt(vao)
    treme = .10 * np.sin(yy * .55 + onda * 2 * math.pi) + .06 * np.sin(yy * .23 - onda * 2 * math.pi)
    k = np.where(vao, .52 + .55 * borda / (largo / 2 + .5) - .30 * alt + treme, 0)
    k = np.maximum(k, np.clip(.46 - fora * .085 - .12 * alt + treme * .6, 0, 1) * pedra_)       # o clarão na quina das duas metades
    chao = np.hypot((xx - OX) / (17 + folga), (yy - OY - 1) / 7.5)                                       # e no chão da frente
    k = np.maximum(k, np.where(~pedra_ & (yy >= OY - 2), np.clip(.62 - chao * .55 + treme * .4, 0, 1) * (chao < 1), 0))
    k = k * (.25 + .75 * luz) if luz < 1 else k
    if sobe is not None:
        k = np.maximum(k, np.clip(1 - np.abs(alt - sobe) / .22, 0, 1) * np.where(vao, 1.05, np.clip(.7 - fora * .07, 0, 1) * pedra_))
    return a, pinta(np.clip(k - (1 - luz) * .12, 0, 1))


def fio():
    """o fio d'água no chão (para pôr por baixo de tudo) e a luz que corre por ele: (arte, [brilho parado, pulso...], canto no mapa)"""
    chao = np.array(Image.open(os.path.join(INTERIOR, "mina_interior.png")).convert("RGB")).astype(int)
    p = np.array(FIO, float)
    x0, y0, x1, y1 = int(p[:, 0].min()) - 10, int(p[:, 1].min()) - 8, int(p[:, 0].max()) + 10, int(p[:, 1].max()) + 10
    yy, xx = np.mgrid[y0:y1, x0:x1]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    u = np.arange(0, s[-1], .5)
    cx, cy = nd.gaussian_filter1d(np.interp(u, s, p[:, 0]), 6), nd.gaussian_filter1d(np.interp(u, s, p[:, 1]), 6)
    r = np.random.default_rng(8)
    raio = 2.6 + 1.1 * PF._torto(r, len(u), 24, 1) - 1.6 * (u / s[-1]) ** 2                       # afina até sumir nas frestas
    raio = raio + 4.2 * np.exp(-((np.hypot(cx - BEBE[0], cy - BEBE[1])) / 6) ** 2)               # a poça
    d = np.hypot(xx[..., None] - cx, (yy[..., None] - cy) * 1.5) - raio
    perto, qual = d.min(-1), u[d.argmin(-1)] / s[-1]
    n = R.macio(r, (yy.shape[0], yy.shape[1]), 5)[:yy.shape[0], :yy.shape[1]] - .5
    c = chao[y0:y1, x0:x1]
    trilho = nd.binary_dilation(c[..., 0] > c[..., 2] + 6)                                       # ferro e dormente ficam por cima da água
    barra = np.zeros((D.H, D.W), bool)
    for a, b, w, h in json.load(open(os.path.join(INTERIOR, "mina_interior.json")))["solid"]:
        barra[b:b + h, a:a + w] = True
    rocha_ = barra[y0:y1, x0:x1]
    livre = ~trilho & ~rocha_
    agua = (perto + n * 1.6 < 0) & livre
    beira = (perto + n * 3 < 3.2) & livre & ~agua
    im = np.zeros(yy.shape + (4,), np.uint8)
    im[beira] = (*D.ESCURO, 62)
    im[agua] = (*D.AGUA[0], 255)
    im[agua & (perto < -1.2)] = (*D.AGUA[1], 255)
    im[agua & ~np.roll(agua, 1, 0)] = (*[int(v * .7) for v in D.AGUA[0]], 255)
    brilho = agua & (np.sin(yy * 1.7 + n * 9) > .45) & (perto < -1.2)
    im[nd.binary_opening(brilho, np.ones((1, 3)))] = (*D.AGUA[2], 255)
    bebe = float(qual[BEBE[1] - y0, BEBE[0] - x0])
    luzes = []
    for q in [None] + list(range(PULSO)):
        base = np.where(agua, np.clip(.42 - qual * 1.5, 0, 1), 0)
        if q is not None:
            frente = min(1, q / (PULSO - 3)) * bebe                                              # corre até onde o morcego bebe e para ali
            base = np.maximum(base, np.where(agua, np.clip(1 - np.abs(qual - frente) / .10, 0, 1) * (1, 1, 1, 1, 1, 1, .7, .4)[q], 0))
        luzes.append(pinta(base))
    return im, luzes, (x0, y0)


def folha(quadros):
    return Image.fromarray(np.hstack(quadros))


def grava(pasta):
    q = [(quadro(FOLGA[0], 1, k / VIVA)) for k in range(VIVA)]
    q += [quadro(FOLGA[0], 1, k / PULSO, -.25 + 1.5 * k / (PULSO - 1)) for k in range(PULSO)]
    q += [quadro(f, l, k * .17) for k, (f, l) in enumerate(zip(FOLGA, APAGA))]
    a, b = folha([k[0] for k in q]), folha([k[1] for k in q])
    a.save(os.path.join(pasta, "mina_laje.png"), optimize=True)
    b.save(os.path.join(pasta, "mina_laje_brilho.png"), optimize=True)
    im, luzes, canto = fio()
    Image.fromarray(im).save(os.path.join(pasta, "mina_fio.png"), optimize=True)
    corte = int(np.nonzero(np.any([k[..., 3] for k in luzes], 0).any(0))[0][0])                  # o brilho só vai até a poça: folha menor
    luzes = [k[:, corte:] for k in luzes]
    f = folha(luzes)
    f.save(os.path.join(pasta, "mina_fio_brilho.png"), optimize=True)
    n, fim = VIVA + PULSO, len(q) - 1
    json.dump({"cell": [W, H], "anchor": [OX, OY], "pos": list(LUGAR), "bebe": list(BEBE), "solid": [LUGAR[0] - 32, LUGAR[1] - 8, 64, 8],
               # fechada se o mundo tem uma destas flags (a 2ª cobre save de antes da 1ª)
               "fechada": ["mina_laje_fechada", "verdade_mina_revelada"],
               "morcego": {"raio": 80, "tag": "viu:mina_morcego"},
               "anims": {"aberta": {"from": 0, "frames": VIVA, "fps": 6, "loop": True}, "pulso": {"from": VIVA, "frames": PULSO, "fps": 12, "loop": False},
                         "fecha": {"from": n, "frames": len(FOLGA), "fps": 7, "loop": False, "times": [1.4, 1, 1, 1, 1.2, 1.6, 1]}, "fechada": {"from": fim, "frames": 1, "fps": 1, "loop": False}},
               "luz": {"cor": "fluxo", "raio": 74, "energia": [.55 * v for v in APAGA], "pos": [0, -14]},
               "fio": {"pos": list(canto), "size": [im.shape[1], im.shape[0]], "brilho": {"pos": [canto[0] + corte, canto[1]], "cell": [im.shape[1] - corte, im.shape[0]], "parado": 0, "pulso": [1, PULSO]}}, "generated_by": "tools/world/mina_laje.py"},
              open(os.path.join(pasta, "mina_laje.json"), "w"))
    print("laje", a.size, "fio", im.shape[1::-1], f.size, "MB", round((a.size[0] * a.size[1] * 8 + im.size + f.size[0] * f.size[1] * 4) / 2 ** 20, 2))


if __name__ == "__main__":
    grava(sys.argv[1] if len(sys.argv) > 1 else INTERIOR)
