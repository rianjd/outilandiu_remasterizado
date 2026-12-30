#!/usr/bin/env python3
"""Margot, a dragão da Amanda (docs/agentes/missoes/ficha_amanda.md). Esculpida no motor dos monstros, do tamanho do galpão.
Deitada em roda ela cabe na cama queimada (tools/world/pecas_amanda_campo.py, marca()): meio do corpo a .655 do raio 142x106,
cabeça no sudeste e cauda por fora dela. (0, 0) da folha = meio da cama."""
import math

import numpy as np

from margot_motor import Grande, giro

# tons: 0 luz de borda, 1 luz, 2 a cor da peça, 3 sombra, 4 e 5 fundo. Placa preta, fresta e osso em ouro velho, brasa por dentro
PELE = ((104, 90, 66), (52, 52, 65), (35, 35, 46), (23, 23, 32), (16, 16, 23), (13, 13, 19))
VENTRE = ((112, 96, 70), (64, 60, 68), (47, 44, 53), (32, 30, 39), (22, 21, 29), (16, 16, 23))
COURO = ((126, 104, 66), (62, 52, 58), (46, 38, 46), (33, 28, 36), (23, 20, 28), (17, 15, 22))
CHIFRE = ((172, 142, 84), (82, 74, 72), (56, 51, 57), (37, 34, 42), (26, 24, 31), (19, 18, 24))
OURO = ((178, 144, 78), (136, 107, 60), (94, 74, 48), (66, 53, 41), (46, 38, 35), (32, 28, 30))
FOGO = ((255, 138, 70), (222, 58, 42), (156, 32, 36), (102, 24, 32), (58, 20, 29))
OLHO = ((255, 200, 120), (255, 132, 62), (236, 58, 40), (156, 30, 36), (92, 22, 30), (50, 18, 26))
PRETO = ((20, 16, 22), (15, 13, 19), (12, 11, 17), (11, 10, 15), (11, 10, 15), (11, 10, 15))
BRILHO = ((255, 226, 170),) * 6
BOCA = ((255, 138, 70), (222, 58, 42), (156, 32, 36), (102, 24, 32), (58, 20, 29), (40, 16, 24))
FERRO = ((150, 146, 144), (112, 108, 112), (82, 79, 88), (58, 56, 66), (41, 39, 50), (28, 26, 37))
GEADA = (186, 204, 212)
LADOS = (-1, 1)
W, H, OX, OY = 370, 310, 185, 180
PROF, RX, RY, DESCE = 0.70, 142, 106, 9

BASE = dict(ar=0.0, cab=(28, 61, 22), yaw=1.02, pitch=-0.05, roll=0.0, olho=0.0, boca=0.0, orelha=0.0, mira=0.0, brasa=.30, fumo=0.0, cauda=0.0, corrente=0, geada=0.0, pesc=None, vini=.20, peito=0.0)


def volta(v):
    """Ponto no chão da roda (x, y de tela a partir do meio da cama), igual ao de marca()."""
    t = min(max((v - .52) / .61, 0), 1)
    t = t * t * (3 - 2 * t)
    r, a = .655 + .215 * t - max(0, raio(v) - 31) / 142 * .9, .75 + 2 * math.pi * v
    return math.cos(a) * r * RX, math.sin(a) * r * RY


RAIOS = ((.12, 15), (.17, 18), (.22, 24), (.28, 32), (.34, 35.5), (.42, 36), (.52, 36), (.60, 35), (.67, 34), (.73, 30), (.78, 22), (.84, 16), (.92, 11.5), (1.0, 8), (1.08, 5), (1.13, 3))


def raio(v, ar=0.0):
    r = float(np.interp(v, *zip(*RAIOS)))
    return r * (1 + .035 * ar * math.exp(-((v - .43) / .17) ** 2))


def no_corpo(v, a, folga=0.0, ar=0.0):
    """Ponto na superfície da roda: a = 0 no dorso, + para fora, - para dentro."""
    x, y = volta(v)
    x2, y2 = volta(v + .01)
    r = raio(v, ar)
    f = np.array([(y2 - y) / PROF, -(x2 - x)])                             # para fora
    f = f / np.linalg.norm(f)
    if f @ np.array([x, y / PROF]) < 0:
        f = -f
    k = r + folga
    return (x + f[0] * math.sin(a) * k, (y + DESCE) / PROF + f[1] * math.sin(a) * k, r * .93 + math.cos(a) * k)


K = 1.42
# meio de cada placa da cabeça (lado, frente, alto): a mesma rachadura dos dois lados
TESTA = ((0, -8, 14), (0, 10, 11), (0, 32, 4), (0, 46, 0), (9, 20, 6), (11, 4, 11), (14, -4, 0), (12, 14, -3), (8, 34, -3))


def cabeca(b, p):
    """Focinho comprido em cunha, crista do focinho à nuca, chifres e espinhos para trás, orelha de barbatana que cai quando ela está triste."""
    x, y, h = p["cab"]
    base = giro(p["pitch"], p["yaw"], p["roll"], (0, 0, 0), (x, y / PROF, h))
    e = lambda *q: tuple(v * K for v in q)
    tubo = lambda pts, mat, m, **k: b.cadeia([e(*q) for q in pts], mat, m, **k)
    bola = lambda q, r, mat, m, **k: b.massa(e(*q), e(*r), mat, m, **k)
    b.G, b.g = base
    b.sementes["cabeca"] = (*base, K, TESTA)
    b.macio["cabeca"] = 2.0
    k = p["boca"]
    bola((0, -1, 1), (13.5, 16, 12), PELE, "cabeca", dt=-1)
    tubo([(0, 5, 1.0, 11.6), (0, 18, -0.6, 8.8), (0, 32, -2.6, 6.8), (0, 45, -3.6, 5.6)], PELE, "cabeca", dt=-1)
    for l in LADOS:
        bola((8.0 * l, 2, -3), (6.6, 10.5, 7.2), PELE, "cabeca", dt=-1)            # maxilar
        bola((3.4 * l, 46, -1.0), (3.2, 4.4, 3.2), PELE, "cabeca", dt=-1)          # venta
        tubo([(12.5 * l, -13, 10.5, 0.8), (11.0 * l, -1, 9.0, 4.0), (8.4 * l, 11, 8.2, 3.4), (4.6 * l, 23, 4.6, 1.4)], PELE, f"palpebra{l}")
    if k:                                                                   # goela: do céu da boca até a língua
        tubo([(0, 8, -6 - 6 * k, 6 + 4 * k), (0, 22, -6 - 9 * k, 5.0 + 3 * k), (0, 36, -6.5 - 12 * k, 4.0)], BOCA, "goela", dt=-1)
    b.boca = [round(float(v), 1) for v in b.tela(e(0, 46, -7 - 6 * k))[:2]]     # de onde sai o fogo, em px a partir do pé
    b.venta = b.tela(e(4, 50, 1))[:2]
    b.junta((0, 2, -6), pitch=-k)
    tubo([(0, 1, -8.6, 8.6), (0, 18, -8.6, 6.6), (0, 41, -8.0 + k, 4.6 - k)], VENTRE, "queixo")
    b.G, b.g = base
    for i, (z, alto, t) in enumerate(((35, 2.5, 3), (28, 4.2, 5), (20, 7.0, 7), (11, 10.0, 9.5), (1, 12.0, 12), (-9, 10.5, 13))):
        b.osso(e(0, z + 1.5, alto - 1.5), e(0, z - t * .8, alto + t), (1.3 + t * .20) * K, .5, CHIFRE, f"topete{i}")
    for l in LADOS:
        o = p["orelha"]
        tubo([(8.5 * l, -8, 8, 5.2), (13 * l, -22, 15, 4.0), (16.5 * l, -38, 19, 2.6), (18 * l, -54, 21, 0.6)], CHIFRE, f"chifre{l}", dt=-1, marcas=[(lambda S, A, R: S % 10 < 1.2, None, 1)])
        for n, (u, v, r) in enumerate((((12, -5, -2), (21, -20, -3), 3.0), ((11, -4, -8), (16, -18, -12), 2.6), ((9, 6, -11), (13, -4, -17), 2.0))):
            b.osso(e(u[0] * l, *u[1:]), e(v[0] * l, *v[1:]), r * K, .5, CHIFRE, f"farpa{l}{n}")
        raiz, fim = np.array((12.0 * l, -4, 4)), np.array(((35 - 7 * o) * l, -14 - 3 * o, 14 - 23 * o))
        baixo = np.array(((24 - 4 * o) * l, -15 - 4 * o, -7 - 9 * o))
        g = [[e(*(raiz + (0, -2 * t, 1) + (fim - raiz) * u + (baixo - fim) * u * t * (1 - .34 * (1 - abs(2 * (t * 2 % 1) - 1))))) for t in np.linspace(0, 1, 9)] for u in np.linspace(0, 1, 6)]
        b.malha(g, COURO, f"orelha{l}", lambda U, V_: np.where(V_ * 2 % 1 < .30, 1, 0))
        tubo([tuple(raiz) + (2.8,), tuple((raiz + fim) / 2 + (0, 0, 1.5)) + (1.8,), tuple(fim) + (0.6,)], OURO, f"dedo{l}", dt=0)
        if p["olho"] > .05:                                                 # brasa acesa, fenda estreita, pálpebra caída para fora: assusta de longe, de perto é mansa
            ab, olha = p["olho"], np.array((.40 * l + p["mira"], .86, .22))
            olha, tomba = olha / np.linalg.norm(olha), .26 + .30 * p["orelha"]
            lado = np.cross(olha, (0, 0, 1.0))
            ve = lambda r, z, h: r * olha[0] + z * olha[1] + h * olha[2]
            de = lambda r, z, h: np.abs(r * lado[0] + z * lado[1])
            bola((9.6 * l, 12.5, 2.6), (4.4, 6.2, 5.0), OLHO, f"olho{l}", b=1.0, marcas=[
                (lambda r, z, h: ve(r, z, h) > -9, None, 2), (lambda r, z, h: ve(r, z, h) > .86, None, 1), (lambda r, z, h: (ve(r, z, h) > .45) & (de(r, z, h) < .24), PRETO, 1),
                (lambda r, z, h: (ve(r, z, h) > .5) & (h > .22) & (h < .60) & (de(r, z, h) > .20) & (de(r, z, h) < .50) & (z < .8), BRILHO, 0),
                (lambda r, z, h: h - tomba * z > -1 + 1.70 * ab, PELE, 1), (lambda r, z, h: (h - tomba * z > -1.18 + 1.70 * ab) & (h - tomba * z <= -1 + 1.70 * ab), PRETO, 2)])
        else:
            q = [e(*v) for v in ((14.2 * l, 5.0, 4.0), (14.8 * l, 8, 0.9), (13.4 * l, 12.5, -0.4), (11.4 * l, 16.5, 0.6), (9.8 * l, 19.0, 2.8))]
            b.linha(q, OURO, 0, folga=8, inteira=True)
            b.linha([(x, y, h - 1.1) for x, y, h in q], PRETO, 1, folga=8, inteira=True)
        b.px(e(4.4 * l, 49.6, -0.4), FOGO, 2, folga=4)
        b.linha([e(*v) for v in ((2.4 * l, 50, -6.0), (5.6 * l, 42, -6.6), (7.6 * l, 28, -7.0), (10.4 * l, 14, -7.4), (13.5 * l, 5, -5.0))], PRETO, 1, folga=6, inteira=True)
    b.G, b.g = giro()


def brasa(b, forca):
    """A brasa sobe pela garganta e pelo peito: forte debaixo do queixo, some no ombro."""
    c = np.isin(b.memb, [b.nomes.index("corpo")])
    longe = b.S - min(q[0] for q in b.perfil["corpo"])
    w = np.where(c, np.clip(1.45 - longe / 95, 0, 1) * np.clip((np.abs(b.A) - .55) / .8, 0, 1), 0)
    if "queixo" in b.nomes:
        w = np.where(b.memb == b.nomes.index("queixo"), .5, w)
    return w * forca


def fumaca(im, x, y, fase=0.0, forca=1.0):
    """Um fio que sai da venta: tufos que se juntam, engordam e somem encolhendo (nunca só clareando)."""
    yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]]
    corpo, claro = np.zeros(im.shape[:2], bool), np.zeros(im.shape[:2], bool)
    for i in range(11):
        t = (i / 11 + fase) % 1
        r = forca * (1.2 + 4.6 * math.sin(math.pi * t ** .75) * (.70 + .30 * math.sin(i * 2.3)))
        cx, cy = x + 2 + 5 * math.sin(t * 4.6) * t + 34 * t ** .8 + 1.6 * math.sin(i * 4.1), y - 50 * t ** .9
        corpo |= np.hypot((xx - cx) * .92, yy - cy) < r
        claro |= np.hypot(xx - cx + r * .30, yy - cy + r * .35) < r * .55
    for m, cor, a in ((corpo, (118, 112, 128), .42), (claro & corpo, (150, 145, 160), .40)):
        velho = im[..., 3:] / 255.0
        novo = np.where(m[..., None], a, 0)
        sai = novo + velho * (1 - novo)
        im[..., :3] = np.where(sai > 0, (np.array(cor) * novo + im[..., :3] * velho * (1 - novo)) / np.maximum(sai, 1e-6), 0).astype(np.uint8)
        im[..., 3:] = (sai * 255).astype(np.uint8)
    return im


def pata(b, q, yaw, nome, k=1.0):
    """Pé pousado com quatro dedos e unha escura; q = calcanhar no chão."""
    b.G, b.g = giro(0, yaw, 0, (0, 0, 0), (q[0], q[1] / PROF, 0))
    b.massa((0, 3 * k, 5.5 * k), (8.5 * k, 9 * k, 6 * k), PELE, nome)
    for i, a in enumerate((-.62, -.2, .2, .62)):
        s, c = math.sin(a), math.cos(a)
        r = 17 * k * (1 - .12 * (i in (0, 3)))
        b.cadeia([(s * 7 * k, 5 * k * c, 5.5 * k, 3.9 * k), (s * r * .75, r * .75 * c, 5.6 * k, 3.6 * k), (s * r, r * c, 3.4 * k, 3.0 * k)], PELE, f"{nome}d{i}")
        b.osso((s * (r + 1), (r + 1) * c, 3.6 * k), (s * (r + 9 * k), (r + 9 * k) * c, 1.0), 2.0 * k, .6, OURO, f"{nome}u{i}", dt=-1)
    b.G, b.g = giro()


def asa_fechada(b, lado, ar, a0, a1, v0=.27, v1=.665, nome="asa"):
    """Asa dobrada em cima do flanco: punho alto junto do ombro, dedos correndo para trás e a beira em festão."""
    nv, na = 26, 25
    dedos = 4
    g = []
    for i in range(nv + 1):
        u = i / nv
        fila = []
        for j in range(na + 1):
            t = j / na
            fim = v1 - .055 * t - (.050 * (1 - abs(2 * (t * dedos % 1) - 1)) ** .7)        # festão entre os dedos
            v = v0 + (fim - v0) * u
            a = a0 + (a1 - a0) * t * (.12 + .88 * min(1, u * 1.5) ** .8)
            f = 3.0 + 3.2 * math.sin(math.pi * min(1, u * 1.1)) + 1.6 * abs(math.sin(math.pi * t * dedos)) * -1 + 5 * (1 - u) ** 3
            fila.append(no_corpo(v, a * lado, f, ar))
        g.append(fila)
    b.malha(g, COURO, nome, lambda U, V_: np.where(U > .97, 1, 0) + 1.0 * ((V_ * dedos % 1) < .34))
    for d in range(dedos + 1):
        j = round(d * na / dedos)
        pts = [tuple(g[i][j]) for i in range(0, nv + 1, 2)]
        pts = [(x, z, h + .6, (4.8 if d == 0 else 1.5) * (1 - .6 * k / (len(pts) - 1)) + .3) for k, (x, z, h) in enumerate(pts)]
        b.cadeia(pts, PELE if d == 0 else OURO, f"{nome}o{d}", n=2, dt=0)
    x, z, h = g[0][0]                                                       # punho com a unha para cima
    b.massa((x, z, h), (6.5, 6.5, 6.5), PELE, f"{nome}o0")
    b.cadeia([(x, z, h + 3, 3.2), (x - 2, z + 4, h + 13, 2.4), (x + 2, z + 8, h + 22, .6)], CHIFRE, f"{nome}unha")
    return g


ARGOLAS = ((-158, 62), (160, 8), (58, -118))                             # oeste, leste, norte: no chão, a partir do meio da cama


def elos(b, pts, nome):
    """Corrente grossa: um elo deitado, um em pé, pousada no chão com folga."""
    from monstros_motor import curva
    q = np.array(curva([tuple(v) + (0,) for v in pts], 14))[:, :3]
    c = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    for i, s in enumerate(np.arange(0, c[-1], 9.0)):
        o, d = (np.array([np.interp(s + e, c, q[:, k]) for k in range(3)]) for e in (0, 1))
        a = math.atan2(d[0] - o[0], d[1] - o[1])
        if i % 2:
            b.massa(o, (2.0, 6.6, 3.4), FERRO, f"{nome}{i}", yaw=a)
        else:
            b.massa(o, (5.0, 7.0, 2.2), FERRO, f"{nome}{i}", yaw=a, marcas=[(lambda r, z, h: (r / .45) ** 2 + (z / .55) ** 2 < 1, None, 5)])


def argola(b, x, y):
    for i in range(4):
        b.massa((x, y / PROF, 1), (8, 8, 2.2), FERRO, "chapa", yaw=i * .8, dt=1)
    q = [(x + math.cos(t) * 6.5, y / PROF + 1, 6 + math.sin(t) * 6.5, 1.8) for t in np.linspace(0, math.tau, 12)]
    b.cadeia(q, FERRO, "argola", liso=False)


def anel(b, c, eixo, r, nome):
    """Ferro fechado em volta do pescoço ou da canela."""
    e = np.array(eixo, float) / np.linalg.norm(eixo)
    u = np.cross(e, (0, 0, 1.0))
    u = u / np.linalg.norm(u)
    w = np.cross(u, e)
    for k in (-1.6, 1.6):
        b.cadeia([tuple(np.array(c) + e * k + (u * math.cos(t) + w * math.sin(t)) * r) + (2.6,) for t in np.linspace(0, math.tau, 25)], FERRO, nome, liso=False)


def geada(b, forca):
    """Véu de geada onde o corpo olha para cima: mancha quebrada pela escama, nunca chapa branca."""
    rng = np.random.default_rng(7)
    vao = np.maximum(np.round(2 * np.pi * np.maximum(b.R, 3) / 9), 5)
    S = np.floor(b.S / 8) * 8                                                # a escama inteira gela ou não gela
    A = np.floor(b.A / (2 * np.pi) * vao + .5 * (np.floor(b.S / 8) % 2)) / vao * 2 * np.pi * np.maximum(b.R, 6)
    n = sum(math.pow(.6, i) * np.sin(S / (17 / f) + g) * np.sin(A / (12 / f) + h) for i, (f, g, h) in enumerate(zip((1, 1.9, 3.7), rng.random(3) * 6, rng.random(3) * 6)))
    onde = np.isin(b.memb, [b.nomes.index(k) for k in ("corpo", "coxa") if k in b.nomes]) & (np.abs(b.A) < 1.25)
    alto = np.clip(b.N[..., 2] * 1.5 - .55, 0, 1)
    q = np.where(onde, alto + n * .55, -1)
    asas = np.isin(b.memb, [i for i, k in enumerate(b.nomes) if k and k.startswith("asa")])
    q = np.where(asas, b.N[..., 2] * 1.2 - .75 + .30 * np.sin(b.X / 5.0) * np.sin(b.Y / 4.0 + 1), q)
    return forca * ((q > .70) * .22 + (q > 1.0) * .14)


def deitada(**pose):
    p = {**BASE, **pose}
    b = Grande(W, H, OX, OY, PROF)
    b.pele, b.ouro, b.fogo = (PELE,), OURO, FOGO
    ar = p["ar"]
    sobe = lambda v: p["cauda"] * (max(0, v - .86) / .25) ** 1.5              # a cauda levanta da ponta para a raiz
    vs = np.linspace(p["vini"], 1.11, 34)
    pts, cima = [], []
    for v in vs:
        r = raio(v, ar)
        c, d = np.array(no_corpo(v, 0, -r, ar)), np.array(no_corpo(v, .42 * min(1, (1.11 - v) * 6), 0, ar))
        pts.append((c[0], c[1], c[2] + sobe(v), r))
        cima.append(d - c)
    # pescoço: do peito até a nuca; pesc = pontos (x, y no chão, altura, raio) da nuca para o peito
    x, y, h = p["cab"]
    Rc = giro(p["pitch"], p["yaw"], p["roll"])[0]
    nuca = np.array((x, y / PROF, h)) + Rc @ np.array((0, -9, -1))
    if p["pesc"]:
        nuca = np.array((x, y / PROF, h)) + Rc @ np.array((0, -7, -7))
        pesc = [(q[0], q[1] / PROF, q[2], q[3] * (1 + p["peito"] * i / len(p["pesc"]))) for i, q in enumerate(p["pesc"])]
        costas = giro(0, p["yaw"], 0)[0] @ np.array((0, -1, .45))
        cm = [tuple(costas)] * (1 + len(pesc)) + cima
    else:
        pesc = [tuple(no_corpo(.135, 0, -15)) + (16.5,)]
        cm = [(0, 0, 1)] * (1 + len(pesc)) + cima
    todos = [tuple(nuca) + (13.5,)] + pesc + pts
    ventre = lambda S, A, R: np.abs(A) > 2.05
    placas = lambda S, A, R: (np.abs(A) > 2.05) & (S % 9 < 1.6)
    b.cadeia(todos, PELE, "corpo", cima=cm, u0=0, marcas=[(ventre, VENTRE, 0), (placas, OURO, 1)], n=3, do_fim=True)
    # crista do dorso
    for v in np.arange(p["vini"] + .015, .99, .024):
        a = .42 * min(1, (1.11 - v) * 6)
        q, e = np.array(no_corpo(v, a, -2, ar)), 9 + 7 * math.exp(-((v - .42) / .22) ** 2)
        q[2] += sobe(v)
        d = np.array(no_corpo(v + .02, a, e * .1, ar)) + (0, 0, e * 1.25)
        d[2] += sobe(v)
        b.osso(tuple(q), tuple(d), 1.6 + e * .17, .5, CHIFRE, f"crista{int(v * 1000)}")
    if p["pesc"]:
        from monstros_motor import curva
        q = np.array(curva(todos[:len(pesc) + 2], 6))
        for i in range(4, len(q) - 5, 3):
            t, cs = q[i + 1, :3] - q[i - 1, :3], costas / np.linalg.norm(costas)
            t = t / np.linalg.norm(t)
            n = cs - t * (cs @ t)
            n = n / np.linalg.norm(n)
            b.osso(tuple(q[i, :3] + n * (q[i, 3] - 2)), tuple(q[i, :3] + n * (q[i, 3] + 9) + t * 5), 3.4, .6, CHIFRE, f"nuca{i}")
        b.cadeia([(-46, 44 / PROF, 24, 17), (-28, 50 / PROF, 14, 13), (-4, 56 / PROF, 9, 10), (8, 57 / PROF, 8, 9)], PELE, "braco2", u0=1100)      # o outro braço, por dentro da roda
        pata(b, (12, 57), 1.1, "mao2", 1.12)
    # ponta da cauda em folha
    q = np.array(pts[-1][:3])
    e = np.array(pts[-1][:3]) - np.array(pts[-3][:3])
    e = e / np.linalg.norm(e)
    n = np.array((-e[1], e[0], 0))
    b.malha([[q - e * 4 + e * 26 * u + n * 9.5 * t * math.sin(math.pi * min(1, u * 1.02)) ** .7 * (1.25 - u) + (0, 0, 1.5 - abs(t)) for t in np.linspace(-1, 1, 7)] for u in np.linspace(0, 1, 9)], COURO, "folha", lambda U, V_: np.where(abs(V_ - .5) < .10, -1, 0))
    # coxa e pé de trás, por dentro da roda: a coxa nasce da anca, no mesmo couro
    c = no_corpo(.70, -.55, -20, ar)
    b.cadeia([(c[0] + 14, c[1] - 6, c[2] - 2, 22), (c[0] + 5, c[1] + 6, c[2] - 1, 25), (c[0] - 4, c[1] + 22, c[2] - 8, 21), (c[0] - 7, c[1] + 33, 14, 13)], PELE, "coxa", u0=700)
    b.cadeia([(c[0] + 4, c[1] + 34, 12, 12.5), (c[0] - 12, c[1] + 42, 10, 10), (c[0] - 27, c[1] + 43, 8, 8)], PELE, "coxa", u0=780)
    pata(b, (c[0] - 32, (c[1] + 43) * PROF), -1.25, "tras", 1.12)
    # braço de fora, dobrado rente ao peito: a mão fica debaixo do queixo
    o = no_corpo(.285, 1.0, -16, ar)
    b.cadeia([(o[0], o[1], o[2], 18), (-52, 70 / PROF, 15, 15), (-28, 82 / PROF, 10, 11.5), (-6, 86 / PROF, 8, 9.5)], PELE, "braco", u0=900)
    pata(b, (-4, 86), 1.25, "mao", 1.12)
    asa_fechada(b, -1, ar, -.05, 1.30, .33, .64, "asad")
    asa_fechada(b, 1, ar, .70, 1.95, .285, .60, "asae")
    cabeca(b, p)
    if p["corrente"]:
        b.G, b.g = giro()
        q = np.array(no_corpo(.20, 0, -raio(.20)))
        d = np.array(no_corpo(.185, 0, -raio(.185))) - q
        anel(b, q + (0, 0, -1), d, raio(.20) + 1.5, "coleira")
        for x, y in ARGOLAS:
            argola(b, x, y)
        elos(b, [(ARGOLAS[0][0] + 3, ARGOLAS[0][1] / PROF, 4), (-150, 84 / PROF, 2), (-118, 102 / PROF, 2), (-78, 104 / PROF, 3), (-56, 88 / PROF, 10)], "elo")
        elos(b, [(ARGOLAS[2][0] - 1, (ARGOLAS[2][1] + 4) / PROF, 3), (50, -100 / PROF, 2), (46, -80 / PROF, 4)], "elon")
        anel(b, (c[0] - 20, c[1] + 43, 9), (1, -.02, 0), 11.5, "grilhao")
        elos(b, [(c[0] - 18, c[1] + 56, 3), (c[0] + 8, c[1] + 66, 2), (96, 30 / PROF, 2), (128, 14 / PROF, 2), (ARGOLAS[1][0] - 3, ARGOLAS[1][1] / PROF, 4)], "eloc")
    b.veu_geada, b.fumo = p["geada"], p["fumo"]
    b.placas.update(corpo=(21, 1), coxa=(18, 2), braco=(15, 3), braco2=(15, 4))
    b.brasa = lambda q: brasa(q, p["brasa"])
    return b


def pinta(b):
    im = b.fim()
    if b.fumo:
        fumaca(im, OX + b.venta[0], OY + b.venta[1], 0.0, b.fumo)
    if b.veu_geada:
        a = geada(b, b.veu_geada)[..., None]
        im[..., :3] = np.where(im[..., 3:] > 0, im[..., :3] * (1 - a) + np.array(GEADA) * a, 0).astype(np.uint8)
    return im


# pescoço erguido: do peito, no sudoeste da roda, em S até a nuca
def erguida(x, y, h, yaw, **k):
    cx, cy = -48, 60
    return dict(cab=(x, y, h), yaw=yaw, vini=.265, olho=1.0, **{"brasa": .85, **{q: k.pop(q) for q in list(k) if q == "brasa"}}, pesc=((x * .75 + cx * .25 - 9 * math.sin(yaw), y - 13 * math.cos(yaw) - 2, h - 19, 14.5), (x * .35 + cx * .65 - 5 * math.sin(yaw), (y + cy) / 2 - 5, h * .55 + 2, 18.5), (cx - 2, cy - 2, 34, 25)), **k)


POSES = dict(dorme={}, baixo=erguida(-20, 62, 84, .10, pitch=.30), esq=erguida(-40, 60, 82, -.95, pitch=.12), dir=erguida(-14, 58, 82, .95, pitch=.12),
             sopro=erguida(-22, 58, 104, .55, pitch=1.0, boca=.42, peito=.22, orelha=.35),
             triste=dict(cab=(38, 66, 19), yaw=.72, pitch=-.06, olho=.55, orelha=1.0, brasa=.16, corrente=1, geada=1.0))


# ─── de pé e voando ──────────────────────────────────────────────────────────

VW, VH, VOX, VOY = 580, 540, 290, 340
VOO = dict(yaw=0.0, bate=0.0, ponta=0.0, abre=1.0, alto=0.0, pisa=0.0, agacha=0.0, cauda=0.0, onda=0.0, olho=1.0, boca=0.0, orelha=.25, pitch=.10, empina=0.0, mira=0.0, brasa=.8, sombra=False)
ALT = 58                                                                   # altura do meio do corpo na folha; o jogo soma o resto


def voando(**pose):
    """yaw 0 = para quem olha, pi/2 = para a direita. bate = braço da asa (1 em cima, -1 embaixo), ponta = a mão atrasa, abre = 0 fechada a 1 aberta,
    pisa = 1 com os pés no chão."""
    p = {**VOO, **pose}
    b = Grande(VW, VH, VOX, VOY, PROF)
    b.pele, b.ouro, b.fogo = (PELE,), OURO, FOGO
    if p["sombra"]:
        b.V = np.diag([1.0, 1.0, 0.0])
    alt = ALT - 20 * p["agacha"]
    sobe = lambda z: alt + p["empina"] * (z + 45) * .55
    R = giro(0, p["yaw"], 0)[0]
    mundo = lambda q: R @ np.array(q, float)
    b.G, b.g = R, np.zeros(3)
    q, o = p["cauda"], p["onda"]
    cauda = [(q * 22 * t ** 1.5 + 9 * math.sin(o - t * 2.6) * t, -72 - 112 * t, max(4, sobe(-72) + 4 - t * (26 if p["pisa"] else 8) + 8 * math.sin(o - 1 - t * 2.4) * t), 18 * (1 - t) ** 1.1 + 2.5) for t in np.linspace(.12, 1, 8)]
    pts = [(0, 92, sobe(60) + 30, 13), (0, 72, sobe(55) + 18, 17), (0, 48, sobe(45) + 5, 24), (0, 22, sobe(20), 31), (0, -8, sobe(-8), 31), (0, -38, sobe(-38), 29), (0, -62, sobe(-62) + 2, 23)] + cauda
    ventre = lambda S, A, R_: np.abs(A) > 2.05
    b.cadeia(pts, PELE, "corpo", marcas=[(ventre, VENTRE, 0), (lambda S, A, R_: (np.abs(A) > 2.05) & (S % 9 < 1.6), OURO, 1)], n=4)
    from monstros_motor import curva
    qs = np.array(curva(pts, 5))
    for i in range(2, len(qs) - 6, 2):
        e = 7 + 6 * math.exp(-((i - 16) / 12) ** 2)
        b.osso((qs[i, 0], qs[i, 1], qs[i, 2] + qs[i, 3] - 2), (qs[i, 0], qs[i, 1] - 8, qs[i, 2] + qs[i, 3] + e), 2.2 + e * .2, .6, CHIFRE, f"crista{i}")
    e = np.array(pts[-1][:3]) - np.array(pts[-2][:3])
    e, k = e / np.linalg.norm(e), np.array(pts[-1][:3])
    n = np.array((-e[1], e[0], 0))
    b.malha([[k - e * 5 + e * 30 * u + n * 11 * t * math.sin(math.pi * min(1, u * 1.02)) ** .7 * (1.25 - u) for t in np.linspace(-1, 1, 7)] for u in np.linspace(0, 1, 9)], COURO, "folha")
    for l in LADOS:
        # pernas: no chão, de pé; no ar, as da frente dobram no peito e as de trás vão esticadas
        g = p["pisa"]
        for nome, qz, solo, ar_, r in (("frente", 26, (25, 34, 6), (19, 34, alt - 33), (15, 10, 7.5)), ("tras", -46, (29, -38, 6), (21, -88, alt - 20), (21, 13, 8.5))):
            quad = np.array((18.0 * l, qz, sobe(qz) - 6))
            pe = (np.array(solo) * g + np.array(ar_) * (1 - g)) * (l, 1, 1)
            joelho = (quad + pe) / 2 + np.array((7 * l, (-9 if nome == "frente" else 13), 4))
            b.cadeia([tuple(quad) + (r[0],), tuple(joelho) + (r[1],), tuple(pe + (0, 0, 2)) + (r[2],)], PELE, f"{nome}{l}", u0=700 + 90 * l)
            fz = 1 if g > .5 or nome == "frente" else -1
            for a in (-.55, 0, .55):
                d = pe + np.array((math.sin(a) * 13, math.cos(a) * 13 * fz, -1.5 if g > .5 else -5))
                b.osso(tuple(pe), tuple(d), 5.5, 3.6, PELE, f"{nome}{l}d{a}")
                b.osso(tuple(d), tuple(d + np.array((math.sin(a) * 6, math.cos(a) * 6 * fz, -2.0))), 2.2, .6, OURO, f"{nome}{l}u{a}", dt=-1)
        # asa: desenhada aberta no plano (r, z) e curvada pela batida; fechada, o leque recolhe para trás
        ab = p["abre"]
        def P(r, z):
            total, x, h, passos = max(r - 16, 0), min(r, 16), 0.0, 8
            for i in range(passos):
                u = (i + .5) / passos * total / 170
                a = 1.05 * p["bate"] + .85 * p["ponta"] * u ** 1.3 + .16 * math.sin(math.pi * u)
                x, h = x + math.cos(a) * total / passos * (.28 + .72 * ab), h + math.sin(a) * total / passos * (.45 + .55 * ab)
            return np.array((x * l, 24 + z - (1 - ab) * total * .75, sobe(24) + 17 + h))
        braco = ((14, 0), (62, 10), (98, 30), (140, 22), (182, -14))
        fundo = ((14, -78), (62, -92), (108, -86), (150, -62), (182, -14))
        g = []
        for i in range(33):
            u = i / 32 * 4
            j = min(int(u), 3)
            t = u - j
            c0 = np.array(curva([v + (0, 0) for v in braco], 8))[i][:2]
            c1 = np.array(fundo[j]) * (1 - t) + np.array(fundo[j + 1]) * t
            c1 = c1 + np.array((-.10, .62)) * 26 * math.sin(math.pi * t)          # festão
            g.append([P(*(c0 + (c1 - c0) * v)) for v in np.linspace(0, 1, 7)])
        tomasa = lambda U, V_: np.where(V_ > .955, 1, 0) + 1.0 * ((U * 4 % 1) < .30)
        b.malha(g, COURO, f"asa{l}", tomasa)
        punho = P(98, 30)
        for r, z in fundo[1:4]:
            v0 = (98, 30) if r > 70 else (62, 10)
            linha = [P(v0[0] + (r - v0[0]) * t, v0[1] + (z - v0[1]) * t) for t in np.linspace(0, 1, 7)]
            b.cadeia([tuple(v + (0, 0, .8)) + (2.8 - 1.8 * i / 6,) for i, v in enumerate(linha)], OURO, f"dedo{l}{r}", dt=0, n=2)
        bb = np.array(curva([v + (0, 0) for v in braco], 5))
        b.cadeia([tuple(P(v[0], v[1]) + (0, 0, 1)) + (10.5 - 9 * (i / (len(bb) - 1)) ** .7,) for i, v in enumerate(bb)], PELE, f"braco{l}", n=2)
        b.cadeia([tuple(punho) + (4,), tuple(punho + mundo((0, 0, 0)) + (0, 8, 6)) + (2.6,), tuple(punho + (0, 15, 5)) + (.6,)], CHIFRE, f"unha{l}")
    b.placas.update(corpo=(21, 1), frente1=(15, 3), tras1=(17, 2), **{"frente-1": (15, 4), "tras-1": (17, 5)})
    b.brasa = lambda q: brasa(q, p["brasa"])
    c = mundo((0, 106, sobe(60) + 36))
    if p["sombra"]:
        b.cadeia([(0, 100, 0, 17), (0, 124, 0, 14), (0, 146, 0, 11)], PELE, "cabeca")
        return b
    cabeca(b, {**BASE, **{k: p[k] for k in ("yaw", "pitch", "olho", "boca", "orelha", "mira")}, "cab": (c[0], c[1] * PROF, c[2])})
    return b


if __name__ == "__main__":
    import sys
    from PIL import Image
    Image.fromarray(deitada().fim()).save(sys.argv[1])
