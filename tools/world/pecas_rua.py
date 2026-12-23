"""Peças de rua que as casas não tinham (móvel, pano, barco, trilho...), no mesmo jogo de
rampas e materiais de pack_modelos. Ao importar, entram em pack_modelos.PECAS."""
import os

import numpy as np

import pack_modelos as M
import pack_vila as V
from pack_modelos import RAMPAS, grava, material, raiz, ruido, trave

ICONES = "images/items/icons/%s.png"


def dentro(xx, yy, pontos):
    """quem está dentro do polígono (par ou ímpar de cruzamentos)"""
    m = np.zeros(xx.shape, bool)
    for (xa, ya), (xb, yb) in zip(pontos, pontos[1:] + pontos[:1]):
        cruza = (ya > yy) != (yb > yy)
        m ^= cruza & (xx < (xb - xa) * (yy - ya) / ((yb - ya) or 1e-9) + xa)
    return m


def poligono(T, pontos, cor, base=2, mat="liso", espessura=0, suave=False, torto=0.):
    """chapa de qualquer feitio: luz na beira de cima/esquerda, sombra na outra; espessura = lado visto embaixo"""
    p = [tuple(q) for q in (M.curva([*pontos, pontos[0]], 1.) if suave else np.array(pontos, float))]
    x0, y0 = (int(min(v)) - 3 for v in zip(*p))
    x1, y1 = (int(max(v)) + 4 for v in zip(*p))
    yy, xx = np.mgrid[y0:y1 + espessura, x0:x1]
    m = dentro(xx + .5 + ruido(xx, yy, 3) * torto, yy + .5 + ruido(xx + 70, yy, 3) * torto, p)
    if espessura:
        baixo = np.zeros_like(m)
        for k in range(1, espessura + 1):
            baixo |= np.roll(m, k, 0)
        lado = baixo & ~m
        grava(T, 0, 0, xx, yy, lado, cor, base - 1 - 1 * ~np.roll(baixo, -1, 0))
    t = material(mat)
    n = base + t[(yy - y0) % t.shape[0], (xx - x0) % t.shape[1]]
    n = n + (~np.roll(m, 1, 0) | ~np.roll(m, 1, 1)) * 1 - (~np.roll(m, -1, 0) | ~np.roll(m, -1, 1)) * 1
    grava(T, 0, 0, xx, yy, m, cor, n)


def bloco(T, em, larg, fundo, alto, cor="madeira", base=3, mat="tabua", tampo="liso", falha=0.):
    """caixa vista em 3/4 (banco, mesa, pedestal, laje): tampo claro e frente; em = meio do pé da frente"""
    x, y = em[0] - larg // 2, em[1]
    for y0, y1, qual, b in ((y - alto - fundo, y - alto, tampo, base + 1), (y - alto, y, mat, base)):
        yy, xx = np.mgrid[y0:y1, x:x + larg]
        t = material(qual)
        n = b + t[(yy - y1) % t.shape[0], (xx - x) % t.shape[1]] + (xx == x) * 1 - (xx >= x + larg - 2) * 1
        n = n + (qual == tampo) * ((yy == y1 - 1) * 1) - (b == base) * ((yy >= y1 - 2) * 1)
        m = (np.minimum(xx - x, x + larg - 1 - xx) + (yy - y0) * (b > base) > 0) & (ruido(xx, yy, 3) + .5 >= falha * ((yy < y0 + 3) & (b > base)))
        grava(T, 0, 0, xx, yy, m, cor, n)


def icone(T, em, nome, cor=None, espelho=False, claro=60, lado=0):
    """objeto do projeto (images/items/icons) sem o contorno; em = pé no meio; lado = maior lado em px"""
    V.FONTES.setdefault("ic_" + nome, ICONES % nome)
    im = V.solido(V.descasca(V.corta("ic_" + nome, 0, 0, 32, 32), claro, 1))
    ys, xs = np.nonzero(im[..., 3])
    im = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    im = V.rampa(im, RAMPAS[cor]) if cor else im
    im = M.encolhe(im, lado) if lado else im
    im = V.vira(im) if espelho else im
    M.cola(T, im, em[0] - im.shape[1] // 2, em[1] - im.shape[0])


def flamula(T, em, comp, alto, cor="vinho", lado=1, ponta=.5, cor2=None):
    """bandeira tocada pelo vento, presa em em (alto do mastro): ondas que crescem até a ponta"""
    xx = np.arange(comp)
    for i in xx:
        v = i / comp
        h = alto * (1 - ponta * v)
        y = em[1] + alto * ponta * v * .5 + np.sin(i * 2 * np.pi / 17 + .6) * (1 + 2.6 * v) + v * 3
        decl = np.cos(i * 2 * np.pi / 17 + .6)
        for k in range(int(round(h))):
            c = cor2 if cor2 and alto * .34 < k < alto * .62 else cor
            r = RAMPAS[c]
            n = len(r) // 2 + (decl < -.45) * 1 - (decl > .5) * 1 - (k > h - 2) * 1
            Y, X = M.OY + int(round(y)) + k, M.OX + em[0] + lado * i
            T[Y, X] = tuple(r[int(np.clip(n, 0, len(r) - 1))]) + (255,)


def canoa(T, em, comp, cor="barco", boca=.17, alto=9, sobe=7):
    """canoa vista de lado e de cima: costado, borda clara, vão escuro com travessas; pontas erguidas"""
    x, y = em
    xx = np.arange(-comp // 2, comp // 2 + 1)
    r = np.array(RAMPAS[cor], np.uint8)
    for i in xx:
        v = abs(i) / (comp / 2)
        w = comp * boca * np.sqrt(max(0, 1 - v ** 2.6))              # meia boca, já achatada
        y0 = y - alto - w - sobe * v ** 3 - 1
        ys = np.arange(int(round(y0 - w * .55)), int(round(y - alto * .3 * v - (sobe + 3) * v ** 5)) + 1)
        cima, meio = int(round(y0 - w * .55)), int(round(y0 + w * .62))
        for Y in ys:
            if Y < meio:
                n = 4 if Y == cima else (0 if Y < cima + max(2, w * .5) else 1)
                n = 3 if (Y > cima and Y < meio - 1 and abs((i + comp // 6) % (comp // 3) - 2) < 3) else n
            else:
                n = 5 if Y == meio else (3 if (Y - meio) % 5 != 4 else 2) - (i > comp * .3) * 1 - (Y > y - alto * .3 * v - (sobe + 3) * v ** 5 - 2) * 1
            T[M.OY + Y, M.OX + x + i] = tuple(int(c) for c in r[max(0, min(n, len(r) - 1))]) + (255,)


def rede(T, x0, x1, y0, alto, cor="junco", barriga=7, malha=6):
    """rede de pesca secando entre duas varas: malha em losango, barriga, boias de cortiça"""
    w = x1 - x0
    r = RAMPAS[cor]
    for i in range(w):
        v = i / (w - 1)
        q = barriga * 4 * v * (1 - v)
        for k in range(int(alto + q * .6)):
            Y = int(round(y0 + q + k))
            borda = k < 1 or k >= int(alto + q * .6) - 1
            a, b = (i + k) % malha, (i - k) % malha
            if borda or a == 0 or b == 0:
                T[M.OY + Y, M.OX + x0 + i] = tuple(r[3 if borda else 2 + (a == 0 and b == 0) - (v > .6)]) + (255,)
        if i % 13 == 6:
            for a, b in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 0), (2, 1)):
                T[M.OY + int(y0 + q) - 1 + b, M.OX + x0 + i + a] = tuple(RAMPAS["carapaca"][4 - b]) + (255,)


def trilho(T, em, comp, ns=False, larg=16, fim=False):
    """trilho de mina embutido na laje: dormentes gastos e dois ferros; comp múltiplo de 16 emenda"""
    x, y = em
    n = comp // 8 if ns else comp // 10
    for i in range(n):
        p = int((i + .5) * comp / n)
        if ruido(i * 3 + 90, comp, 1) > .42:
            continue
        a, b = ((x - larg // 2 - 3, y - comp + p), (x + larg // 2 + 4, y - comp + p)) if ns else ((x - comp // 2 + p, y - larg - 2), (x - comp // 2 + p, y + 3))
        trave(T, a, b, 4, "madeira_escura", 3 + (i * 7 % 3 == 0))
    for q in (0, 1):
        a, b = ((x + (q * 2 - 1) * larg // 2, y - comp), (x + (q * 2 - 1) * larg // 2, y - fim * 6)) if ns else ((x - comp // 2, y - larg * (1 - q)), (x + comp // 2 - fim * 6 * (q + 1), y - larg * (1 - q)))
        trave(T, a, b, 3, "chapa", 3)


def tabuado(T, em, comp, ns=False, larg=26, cor="madeira_escura", base=3, neve=0., corda=True, semente=1):
    """passarela rasa no chão: tábuas desencontradas, corda correndo nas duas pontas, neve por cima"""
    x, y = em
    g = np.random.default_rng(semente)
    p = 0
    while p < comp - 5:
        w, s, l = int(g.integers(6, 10)), int(g.integers(-3, 4)), larg + int(g.integers(-4, 5))
        w = min(w, comp - p)
        a, b = -l // 2 + s, l // 2 + s
        yy, xx = np.mgrid[a:b, 0:w - 1]                            # comprimento da tábua x largura
        n = base + int(g.integers(-1, 2)) + (xx == 0) * 1 - (xx == w - 2) * 1 - (ruido(xx * 3 + p, (yy + 90) // 7, 1) > .34) * 1
        lasca = ruido(xx + p, 0 * xx + 5, 1) * 4
        m = (yy > a + 1 + lasca) & (yy < b - 2 + lasca)
        X, Y = (yy + x, xx + y - comp + p) if ns else (xx + x - comp // 2 + p, yy + y - larg // 2)
        grava(T, 0, 0, X, Y, m, cor, n)
        p += w
    if corda:
        for q in (-1, 1):
            k = q * (larg // 2 - 4)
            pts = [[x + k + (i % 2) * 1.4, y - comp + i * comp / 6, 1.2] if ns else [x - comp / 2 + i * comp / 6, y - larg / 2 + k + (i % 2) * 1.4, 1.2] for i in range(7)]
            raiz(T, pts, "liso", "junco", 2)
    if neve:
        yy, xx = np.mgrid[0:M.LADO, 0:M.LADO]
        m = (M.ruido_suave(xx + semente * 40, yy, 13) + ruido(xx, yy, 2) * .1 > .5 - neve) & (T[..., 3] == 255)
        beira = m & ~np.roll(m, -1, 0)
        T[m, :3] = RAMPAS["neve"][2]
        T[beira, :3] = RAMPAS["neve"][1]


def concha(T, em, r, cor="carapaca", base=3, gomos=9, abre=2.5, tomba=0.):
    """concha em leque de pé: gomos que saem do umbigo, beira ondulada, faixas de crescimento"""
    n = int(r + 4)
    yy, xx = np.mgrid[-n:3, -n:n + 1]
    a, d = np.arctan2(xx - yy * tomba, -yy + .01), np.hypot(xx - yy * tomba, yy * 1.08)
    g = a / abre * gomos
    fora = r * (1 - .10 * np.abs(a / (abre / 2)) ** 3) + np.cos(g * 2 * np.pi) * 1.6
    m = (np.abs(a) < abre / 2) & (d <= fora)
    n_ = base + (np.cos(g * 2 * np.pi) > .35) * 1 - (np.cos(g * 2 * np.pi) < -.6) * 1
    n_ = n_ - (np.abs((d / r * 4) % 1 - .5) < .1) * 1 + (a < -.5) * 1 - (a > .7) * 1 + (d > fora - 1.5) * 1
    grava(T, em[0], em[1], xx, yy, m, cor, n_)


def pena(T, em, comp, ang=0., cor="cal", base=2):
    """pena solta ou espetada: haste clara, barba dos dois lados com talho"""
    x, y = em
    ux, uy = np.sin(ang), -np.cos(ang)
    n = int(comp + 3)
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    p, q = xx * ux + yy * uy, xx * -uy + yy * ux
    v = p / comp
    w = np.where((v > .22) & (v < 1), 3.4 * np.sqrt(np.clip(np.sin(np.clip((v - .22) / .78, 0, 1) ** .8 * np.pi), 0, 1)) * comp / 15, 0)
    m = ((np.abs(q) <= w) | ((np.abs(q) < .7) & (v >= 0) & (v < 1))) & ~((np.floor(p + np.abs(q)) % 6 == 0) & (np.abs(q) > w * .55) & (w > 1))
    grava(T, x, y, xx, yy, m, cor, base + (np.abs(q) < .7) * 1 - (q * (1 if ux * .5 - uy > 0 else -1) > 1) * 1 - (v > .82) * 1)


def folhao_(T, em, comp, larg, ang=0., cor="folha_viva", base=2, espessura=2):
    """folha grande deitada (assento, telhadinho): nervura no meio e nas laterais"""
    x, y = em
    n = int(comp)
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    ca, sa = np.cos(ang), np.sin(ang)
    p, q = (xx * ca + yy * sa) / comp + .5, (-xx * sa + yy * ca) / larg * 2
    w = np.sin(np.clip(p, 0, 1) ** .8 * np.pi) ** .8
    m = (p > 0) & (p < 1) & (np.abs(q) < w)
    lado = np.zeros_like(m)
    for k in range(1, espessura + 1):
        lado |= np.roll(m, k, 0)
    grava(T, x, y, xx, yy, lado & ~m, cor, np.full(xx.shape, base - 2))
    veia = np.abs(((p * comp - np.abs(q) * larg * .35) % 7) - 3.5) > 2.9
    grava(T, x, y, xx, yy, m, cor, base + (q < -.12) * 1 - (q > .5) * 1 - veia * 1 + (np.abs(q) < .11) * 2)


def lume(T, em, r, cor="ambar", miolo=None):
    """luz redonda (vidro, esfera, chapéu de cogumelo): clara no alto à esquerda, inteira acesa à noite"""
    n = int(r + 2)
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    d, q = np.hypot(xx, yy) / r, np.hypot(xx + r * .3, yy + r * .35) / r
    m = d <= 1
    rr = RAMPAS[cor]
    k = len(rr) - 1 - np.floor(np.clip(q * .72, 0, .99) * len(rr)).astype(int)
    grava(T, em[0], em[1], xx, yy, m, cor, k)
    Y, X = M.OY + em[1] + yy[m], M.OX + em[0] + xx[m]
    M.NOITE[Y, X, :3], M.NOITE[Y, X, 3] = np.array(rr, np.uint8)[np.clip(k[m] + 1, 0, len(rr) - 1)], 255


def pano(T, em, larg, alto, cor="couro", torto=2.5, semente=1, mat="couro", listra=None):
    """pele ou pano pendurado pelo alto: beira de baixo irregular, prega e sombra no que está atrás"""
    g = np.random.default_rng(semente)
    yy, xx = np.mgrid[0:alto + 6, 0:larg]
    fim = alto + np.round(np.interp(np.arange(larg), np.linspace(0, larg, 6), g.uniform(-torto, torto, 6)))
    lado = np.round(np.interp(yy, [0, alto * .3, alto * .7, alto + 6], [0, *g.uniform(0, torto, 2), 0]))
    m = (yy < fim) & (xx >= lado) & (xx < larg - lado)
    t = material(mat)
    n = len(RAMPAS[cor]) // 2 + t[yy % t.shape[0], (xx + semente * 13) % t.shape[1]] + (np.sin(xx * .8 + semente) > .7) * 1 - (yy >= fim - 2) * 1 - (xx > larg - lado - 3) * 1
    grava(T, em[0] - larg // 2, em[1], xx, yy, m, cor, n)
    if listra:
        grava(T, em[0] - larg // 2, em[1], xx, yy, m & (yy % 8 < 3), listra, len(RAMPAS[listra]) // 2 - (yy >= fim - 2) * 1)


def espelho(T, em, rx, ry, cor=((48, 74, 88), (62, 94, 106), (84, 120, 128), (126, 160, 160))):
    """água parada dentro de cuba, cocho ou poço: fundo escuro no alto, reflexos curtos"""
    yy, xx = np.mgrid[-ry:ry + 1, -rx:rx + 1]
    m = (xx / rx) ** 2 + (yy / ry) ** 2 <= 1
    n = 1 - (yy < -ry * .3) * 1 + ((ruido(xx // 4 + 40, yy + 40, 1) > .34) & (yy > -ry * .2)) * 1 + (ruido(xx // 3 + 80, yy + 7, 1) > .47) * 2
    Y, X = M.OY + em[1] + yy[m], M.OX + em[0] + xx[m]
    T[Y, X, :3], T[Y, X, 3] = np.array(cor, np.uint8)[np.clip(n[m], 0, 3)], 255


M.PECAS.update({"poligono": poligono, "bloco": bloco, "icone": icone, "flamula": flamula, "canoa": canoa, "rede": rede, "trilho": trilho,
                "tabuado": tabuado, "concha": concha, "pena": pena, "folha": folhao_, "lume": lume, "pano": pano, "espelho": espelho})
