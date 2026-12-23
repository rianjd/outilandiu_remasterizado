#!/usr/bin/env python3
"""As pedras do Fluxo: menires brutos, tortos e gastos, muito mais velhos que qualquer vila.
Servem à sala da mina e aos totens das outras regiões.

  menir(T, r, x, y, larg, alto, ...)   pedra em pé numa tela de pack_modelos, base em (x, y)
  entalha(T, r, nome, x, y, ...)       símbolo de simbolos_fluxo.py aberto a talho: fundo, gasto, falhado
  deitado(T, r, ...)                   pedaço de menir caído

As duas primeiras devolvem a luz do Fluxo que escapa da pedra, em força 0..1 por pixel. Quem
desenha guarda duas camadas: dormindo (só o mais fundo das rachas) e tocado (tudo).
"""
import math

import numpy as np
from scipy import ndimage as nd

import pack_modelos as M
import ruinas as R
import simbolos_fluxo as S

# a pedra das ruínas do chão de pedra, mais fria e mais gasta
M.RAMPAS["pedra_antiga"] = [R.cor(c) for c in ("2c2933", "45414b", "625e66", "807b7e", "9d9791", "bab3a6")]
M.RAMPAS["terra_funda"] = [R.cor(c) for c in ("23222e", "33323f", "464450", "5a5660", "706a70")]      # terra e pó de debaixo da terra
M.RAMPAS["musgo_velho"] = [(36, 50, 50), (48, 68, 58), (66, 88, 62), (92, 110, 72)]
M.RAMPAS["raiz_velha"] = [(38, 30, 34), (56, 43, 44), (78, 60, 55), (102, 80, 68)]
FLUXO = np.array([(44, 74, 112), (62, 108, 146), (96, 152, 180), (152, 200, 210)])


def _torto(r, n, passo, forca):
    """linha quebrada de n px: vértices a cada `passo`, sem curva"""
    k = np.arange(0, n + passo * 2, passo) + r.uniform(-passo * .3, passo * .3, len(np.arange(0, n + passo * 2, passo)))
    return np.interp(np.arange(n), k, r.uniform(-forca, forca, len(k)))


def _racha(r, m, x, y, rumo, comp, evita):
    """caminho que quebra aos trancos dentro da máscara e contorna a face alisada"""
    out, a = [], rumo
    for i in range(comp):
        if i % 5 == 0:
            a = rumo + r.normal(0, .55)
        x, y = x + math.cos(a), y + math.sin(a)
        u, v = int(x), int(y)
        if 0 <= v < m.shape[0] and 0 <= u < m.shape[1] and evita[v, u]:
            linha = np.nonzero(evita[v])[0]
            x += 1.5 if u > linha.mean() else -1.5
            u = int(x)
        if not (0 <= v < m.shape[0] and 0 <= u < m.shape[1] and m[v, u]):
            break
        out.append((v, u))
    return out


def menir(T, r, x, y, larg, alto, tomba=0, quebra=14, pe=1.08, rachas=3, musgo=.4, raizes=0, cor="pedra_antiga", calcario=0., lisos=()):
    """larg/alto em px; tomba = desvio do alto; quebra = quanto falta no topo; pe = largura da base.
    musgo e raizes só na superfície; debaixo da terra a idade é calcario (escorrido e pó).
    lisos = [(x, y, raio)]: onde a face foi alisada à mão para o entalhe, sem racha nem quina"""
    L, A = int(larg * .8 + abs(tomba)) + 8, int(alto) + 6
    yy, xx = np.mgrid[-A:6, -L:L + 1]
    h, w = yy.shape
    t = np.clip(-yy / alto, 0, 1)
    lin = np.arange(h)
    corpo = np.interp(t[:, 0], [0, .12, .45, .75, 1], [pe, 1.02, r.uniform(.92, 1.06), r.uniform(.84, .96), r.uniform(.6, .76)]) * larg / 2
    meio = tomba * t[:, 0] ** 1.2
    esq = meio - corpo + _torto(r, h, 23, larg * .075) + _torto(r, h, 6, .9)
    dir_ = meio + corpo + _torto(r, h, 19, larg * .085) + _torto(r, h, 6, .9)
    topo = alto - np.abs(_torto(r, w, max(6, int(larg / 3)), quebra)) - np.abs(_torto(r, w, 4, 1.2))
    m = (xx >= esq[:, None]) & (xx <= dir_[:, None]) & (-yy <= topo[None])
    m = nd.binary_opening(m, np.hypot(*np.mgrid[-3:4, -3:4]) < 3.3)            # ponta fina já caiu há muito tempo
    # mordidas na beira: lasca que saltou
    fresca = np.zeros_like(m)
    for _ in range(int(alto / 24)):
        k, lado = int(r.integers(int(h * .1), int(h * .85))), r.random() < .5
        cx, raio = (esq if lado else dir_)[k], r.uniform(2., 2.4 + larg * .07)
        q = np.hypot((xx - cx) * r.uniform(.8, 1.3), lin[:, None] - k) < raio
        fresca |= nd.binary_dilation(q, iterations=2) & m
        m &= ~q
    lab, _n = nd.label(m)
    m = lab == lab[h - 12, L] if lab[h - 12, L] else m
    fresca &= m
    # planos: lascas largas viradas cada uma para um lado, a face da esquerda na luz, a direita na sombra
    fa, fb = M.facetas(xx + 900. + _torto(r, h, 9, 3)[:, None], yy + 900., larg * .5, int(r.integers(1, 80)), .55)
    v = (np.sin(fa * 78.2) * 43758.5) % 1
    quina = (esq + (dir_ - esq) * .3 + _torto(r, h, 13, larg * .09))[:, None]
    sombra = (dir_ - (dir_ - esq) * .24 + _torto(r, h, 11, larg * .08))[:, None]
    n = 3 + (v > .76) * 1 - (v < .24) * 1 + (xx < quina) * 1 - (xx > sombra) * 1
    n = n - ((fb < 1.1) & (v < .6)) * 1
    n = np.where(fresca, np.maximum(n, 4), n)
    plano = np.zeros((h, w), bool)
    for a, b, raio in lisos:
        plano |= np.hypot(xx - a, yy - b) + _torto(r, h, 5, 1.6)[:, None] < raio
    plano &= m
    n = np.where(plano, 3, n)
    fino, grosso = R.macio(r, (h, w), 3), R.macio(r, (h, w), 11)
    n = n - (fino < .07) * 1                                              # furinho de tempo
    n = n - ((grosso < .22) & (t < .55)) * 1                              # mancha de umidade
    bordo = m & ~np.roll(m, 1, 0)
    n = np.where(bordo | (m & ~np.roll(m, 2, 0) & (fino > .5)), 5, n)
    n = np.where(m & ~np.roll(m, -2, 1), n - 1, n)
    n = n - (t < .05) * 1
    luz = np.zeros((h, w))
    # rachas: do topo e das lascas para dentro; a mais funda é por onde o Fluxo escapa
    for i in range(rachas):
        linha = np.nonzero(m.any(0))[0]
        u = int(np.interp(r.uniform(.25, .8), [0, 1], [linha[0], linha[-1]]))
        coluna = np.nonzero(m[:, u])[0]
        if not len(coluna):
            continue
        y0 = coluna[0] if i == 0 else int(r.integers(coluna[0], coluna[0] + max(2, len(coluna) // 2)))
        c = _racha(r, m, u, y0, math.pi / 2 + r.uniform(-.5, .5), int(alto * (r.uniform(.5, .72) if i == 0 else r.uniform(.18, .4))), plano)
        for k, (a, b) in enumerate(c):
            n[a, b] = 0
            if b + 1 < w and m[a, b + 1]:
                n[a, b + 1] = max(n[a, b + 1], 4)
            largo = i == 0 and .1 < k / max(1, len(c)) < .75
            if largo and b > 0 and m[a, b - 1]:
                n[a, b - 1] = 0
                luz[a, b - 1] = .5 * math.sin(k / len(c) * math.pi)
            luz[a, b] = (1. if i == 0 else .45) * math.sin((k + 1) / (len(c) + 1) * math.pi)
    cores = np.array(M.RAMPAS[cor])[np.clip(n, 0, 5)]
    if calcario:                                                          # calcário que escorreu da beira e das rachas
        n = _escorre(r, m & ~plano, n, calcario, larg, fino)
        cores = np.array(M.RAMPAS[cor])[np.clip(n, 0, 5)]
    verde = (musgo > 0) & (grosso * .6 + fino * .4 + np.where(t < .3, .30 - t, 0) + bordo * .1 > 1.02 - musgo * .62) & (luz == 0) & (xx < sombra + larg * .1)
    mv = np.array(M.RAMPAS["musgo_velho"])
    cores[verde] = mv[np.clip(n - 2 + (fino > .7), 0, 3)[verde]]
    Y, X = yy[m] + int(y) + M.OY, xx[m] + int(x) + M.OX
    T[Y, X, :3], T[Y, X, 3] = cores[m], 255
    cheia = np.zeros(T.shape[:2])
    cheia[Y, X] = luz[m]
    for i in range(raizes):                                                # raiz que desceu do teto, correu pela face e entrou no chão
        s_ = r.choice([-1, 1])
        a, z, p = x + s_ * larg * r.uniform(.1, .42), 0., []
        fim = alto * r.uniform(.18, .62)
        while z < fim:
            p.append([a, y + 3 - z, 1.9 - 1.3 * z / fim])
            z += r.uniform(5, 9)
            a += r.uniform(-4.5, 4.5) - s_ * .6
        if len(p) > 2:
            M.raiz(T, [[p[0][0] + s_ * r.uniform(8, 18), y + r.uniform(3, 7), 1.2], *p], "casca", "raiz_velha", 2)
    vista = (T[..., :3] == 0).all(-1)
    return np.where(vista, 0, cheia)


def _escorre(r, m, n, forca, larg, fino):
    """fio de calcário: desce, engorda e afina, com a borda da direita na sombra; e pó no que olha para cima"""
    h, w = m.shape
    n = n.copy()
    fontes = np.argwhere(m & (~np.roll(m, 1, 0) | (n == 0)))
    for k in r.integers(0, len(fontes), int(larg * forca * .5)):
        y, x = fontes[k]
        comp, meia, u = int(r.uniform(9, 30)), r.uniform(.4, 1.5), float(x)
        for i in range(comp):
            u += r.normal(0, .22)
            g = meia * (1 - (i / comp) ** 3) + .3 * math.sin(i * .7)
            for a in range(int(round(u - g)), int(round(u + g)) + 1):
                if y + i < h and 0 <= a < w and m[y + i, a]:
                    n[y + i, a] = 4 if a < u + g - .6 else 3
    po = m & (np.roll(m, 1, 0)) & ~np.roll(m, 4, 0) & (fino > .38)
    n[po] = 4
    return n


def estalagmite(T, r, x, y, h, b, cor):
    """pingo de pedra: cone gordo e torto, de ponta rombuda, com os anéis do que foi escorrendo"""
    yy, xx = np.mgrid[-int(h) - 1:4, -int(b * 2) - 3:int(b * 2) + 4].astype(float)
    t = np.clip(-yy / h, 0, 1)
    anel = .5 * np.sin(-yy * r.uniform(.5, .7) + r.uniform(0, 6))
    larg = b * ((1 - t) ** 1.25 * .82 + .18 * (t < .97)) + anel * (1 - t)
    u = xx - r.uniform(-.16, .16) * h * t ** 1.5
    m = (np.abs(u) < larg) & (-yy < h) & (yy < 2.4 - np.abs(xx) / b * 1.6)
    n = np.where(u < -larg * .35, 4, np.where(u > larg * .3, 2, 3)) - (yy > 0) * 1 - ((anel > .36) & (u > -larg * .2)) * 1
    n = np.where((u < -larg * .35) & (t > .8), 5, n)
    Y, X = (yy[m] + int(y) + M.OY).astype(int), (xx[m] + int(x) + M.OX).astype(int)
    T[Y, X, :3], T[Y, X, 3] = np.array(M.RAMPAS[cor])[np.clip(n[m], 0, 5)], 255


def entalha(T, r, nome, x, y, tam=1.25, gasto=.35, giro=0., vivo=0.):
    """símbolo aberto a talho na pedra já desenhada: sulco fundo e irregular, lábio de baixo claro.
    gasto = parte que o tempo comeu; vivo = força da luz lá dentro"""
    s = S.simbolo(nome)
    lado = int(13 * tam) + 4
    yy, xx = np.mgrid[-lado // 2:lado // 2 + 1, -lado // 2:lado // 2 + 1].astype(float)
    mexe = lambda: (R.macio(r, (lado + 1 + lado % 2, lado + 1 + lado % 2), 4)[:yy.shape[0], :yy.shape[1]] - .5) * 2.3      # mão, não régua
    a, b = xx + mexe(), yy + mexe()
    u, v = (a * math.cos(giro) + b * math.sin(giro)) / tam + 6, (-a * math.sin(giro) + b * math.cos(giro)) / tam + 6
    dentro = (u > -.5) & (u < 12.5) & (v > -.5) & (v < 12.5)
    m = dentro & s[np.clip(np.round(v), 0, 12).astype(int), np.clip(np.round(u), 0, 12).astype(int)]
    fica = R.macio(r, (40, 40), 5)[:yy.shape[0], :yy.shape[1]] > gasto
    fundo = R.macio(r, (40, 40), 4)[:yy.shape[0], :yy.shape[1]]
    m |= np.roll(m, 1, 1) & dentro & (fundo > 1.72 - tam * .8)                # onde o talho entrou mais, o sulco é largo
    m &= fica
    Y, X = (yy + y + M.OY).astype(int), (xx + x + M.OX).astype(int)
    ha = T[Y, X, 3] > 0
    m &= ha
    pedra = np.array(M.RAMPAS["pedra_antiga"])
    labio = np.roll(np.roll(m, 1, 0), 1, 1) & ~m & ha
    T[Y[labio], X[labio], :3] = pedra[4]
    T[Y[m], X[m], :3] = pedra[0]
    alto = m & np.roll(m, -1, 0)
    T[Y[alto], X[alto], :3] = pedra[1]
    cheia = np.zeros(T.shape[:2])
    cheia[Y[m], X[m]] = vivo * np.clip((fundo[m] - .3) * 2.2, 0, 1)
    return cheia


def deitado(T, r, x, y, comp, larg, giro, musgo=.5, calcario=0.):
    """menir tombado: a mesma pedra, desenhada em pé e deitada, com a sombra do volume embaixo"""
    from PIL import Image
    antes = (M.LADO, M.OX, M.OY, M.NOITE, M.PORTA)
    Q = M.tela(260, 130, 200)
    luz = menir(Q, r, 0, 0, larg, comp, 2, larg * .35, .9, 1, musgo, 0, "pedra_antiga", calcario)
    im = Image.fromarray(Q).rotate(giro, resample=0, center=(130, 200 - comp / 2))
    M.LADO, M.OX, M.OY, M.NOITE, M.PORTA = antes
    q = np.array(im)
    ys, xs = np.nonzero(q[..., 3])
    y1 = ys.max()
    X, Y = xs - 130 + int(x) + M.OX, ys - y1 + int(y) + M.OY
    c = q[ys, xs, :3].astype(float)
    baixo = np.array([(q[a + 1:a + 5, b, 3] == 0).any() for a, b in zip(ys, xs)])
    cima = np.array([(q[max(0, a - 3):a, b, 3] == 0).any() for a, b in zip(ys, xs)])
    c = np.where(baixo[:, None], c * .62, np.where(cima[:, None], np.minimum(c * 1.18, 255), c * .92))
    T[Y, X, :3], T[Y, X, 3] = c.astype(np.uint8), 255
    return np.zeros(T.shape[:2]) + 0 * luz.max()


def acende(T, forca, tocado):
    """camada RGBA da luz: dormindo mostra só o fundo das rachas; tocado, o sulco inteiro"""
    v = np.zeros(T.shape[:2] + (4,), np.uint8)
    k = np.clip(forca * (1. if tocado else .62) - (0 if tocado else .22), 0, 1)
    m = (k > .04) & (T[..., 3] > 0)
    n = np.clip((k * (3.6 if tocado else 2.4)).astype(int), 0, 3)
    v[m, :3], v[m, 3] = FLUXO[n[m]], (90 + 150 * k[m]).astype(np.uint8)
    return v
