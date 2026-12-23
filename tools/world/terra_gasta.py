#!/usr/bin/env python3
"""Mancha de terra gasta no chão de qualquer bioma: a vegetação do lugar invade a terra.

  terra_gasta(mascara, bioma, semente, pisado) -> imagem RGBA do tamanho da máscara
    mascara  bool (a mancha) ou 0..1 (quanto a terra está gasta em cada ponto)
    bioma    nome do bioma; cor da terra: pontos.TERRA; capim: "mato" de ruinas.json
    semente  a mesma semente dá sempre a mesma mancha
    pisado   [(x, y, raio)] em px: porta, trilha, trilho, roda de fogo. Perto deles a terra é limpa

Onde não há terra o resultado é transparente: a falha de grama é o próprio chão do mapa.
"""
import numpy as np
from scipy import ndimage as nd

import pack_ruas
import pontos as P
import ruinas as R


VERDE = .35                              # quanto o fiapo puxa para a cor do chão em volta


def _gasto(mascara, pisado):
    """(força da terra 0..1, quanto se pisa 0..1)"""
    v = np.asarray(mascara)
    if v.dtype == bool:
        v = np.clip(.35 + (nd.distance_transform_edt(v) - nd.distance_transform_edt(~v)) / 34, 0, 1)
    yy, xx = np.mgrid[0:v.shape[0], 0:v.shape[1]]
    pe = np.zeros(v.shape)
    for x, y, raio in pisado:
        pe = np.maximum(pe, np.clip(1.5 - np.hypot(xx - x, (yy - y) * 1.25) / raio, 0, 1))
    return v.astype(float), pe


def terra_gasta(mascara, bioma, semente=1, pisado=()):
    r = np.random.default_rng(semente)
    forca, pe = _gasto(mascara, pisado)
    H, W = forca.shape
    n = lambda k: R.macio(r, (H, W), k) - .5
    # lâmina: ruído estreito e alto, para a beira terminar em pontas de capim e não em curva lisa
    col = np.repeat(np.arange(W // 2 + 1), 2)[:W]                       # cada coluna começa numa altura própria: sem grade
    alto = r.integers(3, 7, W // 2 + 1)[col]
    lin = (np.mgrid[0:H, 0:W][0] + r.integers(0, 60, W // 2 + 1)[col]) // alto
    lamina = r.random((H + 90, W // 2 + 1))[lin, col[None]] - .5
    viva = forca * (1 + pe * .5) + n(30) * .5 + n(11) * .34 + lamina * .16
    falha = np.clip(n(15) + n(6) * .5 - .16, 0, 1) * 2.6 * (1 - pe)      # grama que voltou no meio
    viva -= falha + np.clip(.34 - forca, 0, 1) * 1.7                    # fora da mancha o ruído sozinho não faz terra
    # cores: a terra do bioma, e dois tons em que o chão ainda aparece por baixo
    terra = P.rampa(P.TERRA[bioma])[1:].astype(float)
    chao = np.median(pack_ruas.chao_bioma(bioma).reshape(-1, 3), axis=0)
    tom = np.clip(np.round(1 + n(24) * 1.5 + n(7) * .7 + pe * .4), 0, 2).astype(int)
    cor = terra[tom]
    rala = np.select([viva > .62, viva > .5], [0, .34], .62)[..., None]
    cor = cor * (1 - rala) + chao * rala
    out = np.zeros((H, W, 4), np.uint8)
    m = (viva > .4) & (forca > .1)
    out[m, :3], out[m, 3] = cor[m], 255
    # marca de grama: fiapos rentes, soltos sobre a terra, onde quase não se pisa
    capim = P.rampa(R.CFG["biomas"][bioma]["mato"])
    chance = m * (1 - pe) ** 2 * (.012 + .03 * (n(13) + .5) + .02 * (viva < .62))
    ys, xs = np.nonzero(r.random((H, W)) < chance)
    for y, x, k in zip(ys, xs, r.integers(0, 48, len(ys))):               # 2 a 4 px, reto ou tombado para um lado
        tomba = k % 3 - 1
        for z in range(2 + k % 3 + (k > 40)):
            Y, X = y - z, x + tomba * (z // 2)
            if Y >= 0 and 0 <= X < W and m[Y, X]:
                out[Y, X, :3] = capim[min(3, k // 24 + (z > 1))] * (1 - VERDE) + chao * VERDE
    _tufos(out, r, bioma, forca, viva, pe, n(20) + .5)
    return out


def _tufos(out, r, bioma, forca, viva, pe, junto):
    """tufos do pack na cor do capim do bioma: moitas na beira, soltos no meio, raros onde se pisa"""
    H, W = viva.shape
    mato = P.rampa(R.CFG["biomas"][bioma]["mato"])
    beira = np.exp(-((viva - .45) / .16) ** 2)
    meio = (viva > .55) * .16
    peso = (beira * junto ** 2 * 1.5 + meio * (junto > .45)) * (1 - pe) ** 2 * (forca > .06)
    ys, xs = np.nonzero(r.random((H, W)) < peso * .02)
    postos = np.zeros((H, W), bool)
    for y, x in zip(ys, xs):
        # moita: de 1 a 4 tufos encostados, cada um de um tamanho
        for _ in range(1 + int(r.integers(0, 3) * junto[y, x])):
            q = R.TUFOS[int(r.integers(len(R.TUFOS)))]
            q = q[:, ::-1] if r.random() < .5 else q
            q = q[:, :max(4, int(q.shape[1] * r.uniform(.3, .85)))]
            q = q[int(q.shape[0] * r.uniform(0, .4)):]                     # lâmina mais curta ou mais longa
            h, w = q.shape
            Y, X = y + int(r.integers(-3, 4)) - h, x + int(r.integers(-9, 10)) - w // 2
            if Y < 0 or X < 0 or Y + h >= H or X + w >= W or postos[Y + h // 2, X + w // 2]:
                continue
            m = q >= 0
            pe_ = np.zeros_like(m); pe_[-2:] = m[-2:]
            sombra = np.roll(pe_, 1, 1) & ~m
            a = out[Y:Y + h, X:X + w]
            v = sombra & (a[..., 3] == 255)
            a[v, :3] = (a[v, :3] * .8).astype(np.uint8)
            a[m, :3], a[m, 3] = mato[np.minimum(q[m], len(mato) - 1)], 255
            postos[Y + h // 2 - 1:Y + h // 2 + 2, X + w // 2 - 2:X + w // 2 + 3] = True
