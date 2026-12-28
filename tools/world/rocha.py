#!/usr/bin/env python3
"""Face de rocha viva: blocos irregulares empilhados, no lugar de colunas retas.

  blocos(mascara, rampa, semente, tam, relevo, em_pe) -> imagem RGBA com a máscara cheia de pedras
  refaz(ponto, ceu, camadas, rampa, semente, tam)   troca, nas camadas que Ponto.pinta() devolve,
      a face da rocha por blocos. Vale para a pedreira de pontos.py e para a mina.
  riscos(imagem, mascara) -> medida das bordas verticais seguidas

Cada bloco é um sólido de planos: em cima claro, frente no meio-tom, direita e pé na sombra,
com uma ou duas quinas cortadas. São postos de trás para a frente, e o de baixo apoia o de cima;
a junta é só o encontro de duas pedras, por isso nunca corre reta por várias.
"""
import numpy as np
from scipy import ndimage as nd

import ruinas as R

LUZ = np.array([-.5, -.86])              # de onde vem a luz no desenho: de cima e da esquerda


def _pedra(r, w, h, em_pe):
    """(quem é pedra, degrau da rampa) numa caixa com o meio no centro; em_pe = 0 pedra solta de
    topo largo, 1 pedra de paredão, quase só frente"""
    a, b = int(w * .75) + 2, int(h * .75) + 2
    yy, xx = np.mgrid[-b:b + 1, -a:a + 1].astype(float)
    x, y = xx / (w / 2), yy / (h / 2)
    n = int(r.integers(6, 9))
    ang = (np.arange(n) + r.uniform(-.34, .34, n)) * 2 * np.pi / n + r.uniform(0, 7)
    # frente: o plano maior, meio tombado; os outros descem dela para a beira
    planos = [(r.uniform(.42, .55) - .2 * em_pe + x * r.uniform(-.12, .12) + y * r.uniform(-.1, .16), 3 - (r.random() < .14))]
    for g in ang:
        d = np.array([np.cos(g), np.sin(g)])
        claro = float(d @ LUZ)
        cai = r.uniform(.62, .9) + .3 * em_pe if claro > .35 else r.uniform(1.1, 2.1)          # o topo é largo, o resto é chanfro
        planos.append(((r.uniform(.74, 1.02) - x * d[0] - y * d[1]) * cai, 5 if claro > .72 else 4 if claro > .1 else 2 if claro > -.62 else 1))
    for _ in range(int(r.integers(1, 3))):                                     # quina quebrada
        g = r.uniform(0, 2 * np.pi)
        d = np.array([np.cos(g), np.sin(g)])
        planos.append(((r.uniform(.62, .8) - x * d[0] - y * d[1]) * r.uniform(1.2, 2.4), 4 if d @ LUZ > .1 else 2))
    z = np.array([p[0] for p in planos])
    return z.min(0) > 0, np.array([p[1] for p in planos])[z.argmin(0)]


def blocos(mascara, rampa, semente, tam, relevo, em_pe):
    r = np.random.default_rng(semente)
    H, W = mascara.shape
    junta = R.macio(r, (H, W), 34)                                             # trechos de pedra graúda e de miúda
    ys, xs = np.nonzero(nd.binary_dilation(mascara, iterations=5))
    out = np.zeros((H, W, 4), np.uint8)
    if not len(ys):
        return out
    pedras, cheio = [], np.zeros((H, W), bool)
    for k in r.permutation(len(ys)):
        y, x = ys[k], xs[k]
        if cheio[y, x]:
            continue
        w = tam[0] + (tam[1] - tam[0]) * np.clip(junta[y, x] * .75 + r.uniform(-.25, .45), 0, 1)
        h = w * r.uniform(.62, 1.12)
        a, b = int(w * (.33 + .07 * em_pe)), int(h * (.31 + .08 * em_pe))
        cheio[max(0, y - b):y + b + 1, max(0, x - a):x + a + 1] = True
        pedras.append((y + h * .5, y, x, w, h))
    tom = np.full((H, W), 1)
    for _, y, x, w, h in (sorted(pedras) if not em_pe else pedras):
        m, t = _pedra(r, w, h, em_pe)
        a, b = m.shape[1] // 2, m.shape[0] // 2
        y0, x0 = max(0, y - b), max(0, x - a)
        q = np.s_[y0:min(H, y + b + 1), x0:min(W, x + a + 1)]
        s = np.s_[y0 - y + b:q[0].stop - y + b, x0 - x + a:q[1].stop - x + a]
        clareia = int(relevo[y, x])
        tom[q] = np.where(m[s], t[s] + clareia, tom[q])
    out[mascara, :3], out[mascara, 3] = np.asarray(rampa, np.uint8)[np.clip(tom, 0, len(rampa) - 1)[mascara]], 255
    return out


def donos(ponto, ceu, mat=R.ROCHA):
    """por pixel da tela: fileira do y-sort de quem se vê ali (-1 = ninguém) e o que é do material
    pedido: 1 = topo, 2 = face, 0 = outra coisa"""
    H, W = ponto.alt.shape
    fila, tipo = np.full((H + ceu, W), -1), np.zeros((H + ceu, W), np.int8)
    sul = np.where(ponto.furo1 > 0, ponto.furo0, ponto.alt)
    sul = np.roll(sul, -1, 0); sul[-1] = 0
    Y = np.arange(H + ceu)[:, None]
    for y in range(H):
        h, d = ponto.alt[y], np.maximum(sul[y], 0)
        topo, face = Y == ceu + y - h, (Y > ceu + y - h) & (Y <= ceu + y - np.minimum(h, d))
        v = (h > 0) & (topo | face)
        fila[v] = y // R.ORDEM
        tipo[v] = np.where(ponto.mat[y] == mat, np.where(topo | (h - d <= 3), 1, 2), 0)[v]
    return fila, tipo


def refaz(ponto, ceu, camadas, rampa, semente=1, tam=(18, 40), mat=R.ROCHA):
    """paredão (ROCHA): só a face vira bloco, o topo dos patamares fica. Monte de entulho (MONTE):
    tudo vira pedra miúda, com a luz que o monte já tinha"""
    fila, tipo = donos(ponto, ceu, mat)
    em_pe = mat == R.ROCHA
    # topo de 1 a 3 px entre duas faces é lasca da própria pedra, não um patamar
    m = nd.binary_closing(tipo == 2, iterations=2) & (tipo > 0) if em_pe else tipo > 0
    relevo = np.full(m.shape, -1)                                              # face em pé recebe menos luz que o patamar
    cores = np.asarray(rampa, int) @ [65536, 256, 1]
    onde = [(im, m & (fila == (base + 1) // R.ORDEM - 1) & (im[..., 3] == 255) & np.isin(im[..., :3].astype(int) @ [65536, 256, 1], cores))
            for base, im in camadas[1:]]                                       # musgo e neve por cima ficam
    if not em_pe:
        luz = np.zeros(m.shape)
        for im, q in onde:
            luz[q] = im[q][:, :3].sum(1)
        peso = nd.gaussian_filter((luz > 0) * 1., 4) + 1e-6
        luz = nd.gaussian_filter(luz, 4) / peso
        relevo = np.digitize(luz, np.percentile(luz[m], (30, 75))) - 2
    novo = blocos(m, rampa, semente, tam, relevo, em_pe)
    for im, q in onde:
        im[q] = novo[q]


def riscos(im, mascara, minimo=8):
    """bordas verticais seguidas (até ~10 graus: anda 1 px de lado a cada 6): (quantas com `minimo` px
    ou mais, a mais comprida, px de risco por 1000 px de face)"""
    lum = np.asarray(im)[..., :3].astype(int).sum(-1)
    e = (np.abs(np.diff(lum, axis=1)) > 24) & mascara[:, 1:] & mascara[:, :-1]
    vivos, fim = {}, []
    for y in range(e.shape[0] + 1):
        novos = {}
        linha = set(np.nonzero(e[y])[0]) if y < e.shape[0] else set()
        for x, (n, reto) in vivos.items():
            alvo = next((q for q, ok in ((x, True), (x - 1, reto >= 6), (x + 1, reto >= 6)) if ok and q in linha and q not in novos), None)
            if alvo is None:
                fim.append(n)
            else:
                novos[alvo] = (n + 1, reto + 1 if alvo == x else 1)
        for x in linha - set(novos):
            novos[x] = (1, 1)
        vivos = novos
    fim = np.array([n for n in fim if n >= minimo] or [0])
    return int((fim > 0).sum()), int(fim.max()), round(float(fim.sum() / max(1, mascara.sum()) * 1000), 1)
