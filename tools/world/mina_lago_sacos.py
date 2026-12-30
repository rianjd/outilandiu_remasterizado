#!/usr/bin/env python3
"""Sacos do paço (mina do lago): pano grosso cheio de pó, costurado em cima, tombado ou empilhado, com a torre pintada no pano.
Usados na frente da mina (mina_lago.py) e dentro dela (mina_lago_dentro.py). Cores: o reboco dos sacos de pack_vila."""
import numpy as np
from scipy import ndimage as nd

PANO = np.array([(96, 72, 66), (126, 104, 90), (152, 131, 110), (176, 157, 131), (196, 180, 152), (212, 200, 174)], float)
TINTA = (112, 50, 56)
SELO = ["..#####..", ".#.....#.", "#...#...#", "#..###..#", "#..###..#", "#..###..#", "#..#.#..#", ".#.....#.", "..#####.."]      # carimbo redondo: a torre do paço, de telhado em ponta


def saco(jeito="deitado", semente=0, selo=True, k=1.):
    """(imagem, base): saco cheio; a base é o meio do pé. jeito: deitado (de lado, no chão) ou sentado (de pé, barrigudo)"""
    r = np.random.default_rng(semente)
    larg, alto = ((30, 16), (21, 23))[jeito == "sentado"]
    larg, alto = int(larg * k), int(alto * k)
    h, w = alto + 8, larg + 10
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    u, v = (xx - w / 2 + .5) / (larg / 2), (yy - h / 2 + .5) / (alto / 2)
    if jeito == "sentado":
        meia = np.interp(v, [-1, -.72, -.3, .45, .85, 1], [.60, .62, .84, 1., .96, .80])        # estreita na costura, cai na barriga
        meia = meia + .04 * np.sin(v * 7 + semente)
        m = (np.abs(u + .07 * np.sin(v * 2 + semente)) < meia) & (np.abs(v) < 1)
        orelha = (np.abs(np.abs(u) - .62) < .13) & (v > -1.16) & (v < -.8)                       # as duas pontas do pano
    else:
        topo = -.92 + .62 * np.abs(u + .1) ** 2.6 + .12 * np.sin(u * 3.1 + semente * 1.7)                          # pano frouxo em cima, chato no chão
        m = (np.abs(u) < 1 - .16 * np.abs(v) ** 2.4) & (v > topo) & (v < .94 - .42 * np.abs(u + .08) ** 4)
        orelha = (np.abs(u - 1.03) < .10) & ((np.abs(v + .34) < .22) | (np.abs(v - .52) < .22))
    d = nd.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1]
    z = nd.gaussian_filter(np.sqrt(np.clip(d, 0, alto * .42)), 1.1)
    gy, gx = np.gradient(z)
    luz = 2.7 + (gy * 1.25 + gx * .6) * 2.6 - np.clip((yy - h * .62) / h, 0, 1) * 2.4
    if jeito == "sentado":
        dobra = (v < -.42) & (np.sin(xx * 1.7 + semente) > .35)
    else:
        dobra = (u > .62) & (np.sin(yy * 1.6 + semente) > .3)                                      # franzido perto da costura
    luz = luz - dobra * .9 + (nd.gaussian_filter(r.normal(size=m.shape), .9) * .7)
    n = np.clip(np.round(luz), 0, 5).astype(int)
    im = np.zeros((h, w, 4), np.uint8)
    im[orelha] = (*PANO[2], 255)
    im[orelha & ~np.roll(orelha, 1, 0)] = (*PANO[4], 255)
    im[m, :3], im[m, 3] = PANO[n[m]], 255
    cost = m & ((np.abs(v + .80) < .06) if jeito == "sentado" else (np.abs(u - .86) < .035))           # a linha da costura
    im[cost & (((xx + yy).astype(int) % 3) > 0), :3] = PANO[0]
    if selo:
        x, y = (w // 2 - 4, int(h * .46)) if jeito == "sentado" else (w // 2 - 7, h // 2 - 4)
        for j, l in enumerate(SELO):
            for i, c in enumerate(l):
                if c == "#" and m[y + j, x + i] and ((i * 5 + j * 3 + semente) % 9 or 1 < i < 7):
                    im[y + j, x + i, :3] = im[y + j, x + i, :3] * .38 + np.array(TINTA) * .62
    ys, _ = np.nonzero(im[..., 3])
    return im[:ys.max() + 1], (w // 2, int(ys.max()))


def junta(lista, w=120, h=64):
    """pilha: (jeito, x, y do pé, semente, selo, espelha), de trás para a frente; devolve (imagem, base no meio do pé)"""
    t = np.zeros((h, w, 4), np.uint8)
    for jeito, x, y, s, selo, vira in lista:
        im, (bx, by) = saco(jeito, s, selo)
        if vira:
            cheio = saco(jeito, s, False)[0][:, ::-1]                                              # o selo não sai ao contrário
            if selo:
                a = saco(jeito, s, False)[0]
                dif = (a != im).any(-1)
                cheio[dif] = im[dif]
            im, bx = cheio, im.shape[1] - 1 - bx
        X, Y = w // 2 + x - bx, h - 4 + y - by
        c = t[Y:Y + im.shape[0], X:X + im.shape[1]]
        v = im[..., 3] > 0
        sombra = np.roll(np.roll(v, 2, 0), 1, 1) & ~v & (c[..., 3] > 0)                            # um pesa no outro
        c[sombra, :3] = c[sombra, :3] * .72
        c[v] = im[v]
    ys, xs = np.nonzero(t[..., 3])
    x0, y0 = xs.min(), ys.min()
    return t[y0:ys.max() + 1, x0:xs.max() + 1].copy(), (w // 2 - x0, h - 4 - y0)


PILHA = [("deitado", -15, -5, 3, True, False), ("deitado", 15, -4, 5, False, True), ("deitado", 1, -14, 8, True, False), ("sentado", 31, 1, 2, True, False), ("deitado", -4, 3, 11, True, True)]
PAR = [("sentado", -10, -2, 4, True, False), ("deitado", 9, 2, 6, True, False)]
