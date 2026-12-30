"""Margot, segundo lote de poses paradas: .venv/bin/python -B tools/sprites/margot_poses2.py <pasta previas/amanda> <prancha.png>
Usa os pedaços da pose de lado e da deitada (margot_tracos.py). Aqui tudo é em pixel da prova 4 (px=True; o pixel do jogo é
x * ESCALA). Pescoço e cauda são os aprovados, dobrados pela linha do meio (rumos), então o comprimento não muda. A asa é a
aprovada, presa em cinco juntas: S ombro, E cotovelo, W pulso, T1 e T2 pontas das varas; ver asa()."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import margot_tracos as T
from margot_tracos import AS, curva, onda, gira
E, OY = T.ESCALA, 30
px = lambda p: [(x * 2.26, y * 2.51, *r) for x, y, *r in p]                    # molde de lado -> pixel da prova 4
jogo = lambda p: [(x * E, (y + OY) * E, *r) for x, y, *r in p]                 # prova 4 -> pixel do jogo
MARGEM = (100, 200, 130, 170)


def rumos(eixo, alvo, n=13, ate=1):
    """Campo que põe a linha do meio nos rumos pedidos (graus na tela: 0 = direita, 90 = baixo, -90 = alto), da base à ponta."""
    c = curva([(x, y, 1) for x, y, *_ in eixo], False, 24); u = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; k = np.linspace(0, u[-1], n)
    d = np.stack([np.interp(np.clip(k + v, 0, u[-1]), u, c[:, i]) for v in (4, -4) for i in (0, 1)], 1); r = np.degrees(np.unwrap(np.arctan2(d[:, 1] - d[:, 3], d[:, 0] - d[:, 2])))
    a = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(alvo)), alvo); g = a - r; return onda(eixo, g - 360 * np.round(g[0] / 360), ate)


CAUDA = jogo(px([(88, 68), (101, 73.5), (113, 81), (126, 88.3), (138, 93), (148, 93.5), (156, 89.5), (160, 82), (157, 75.5), (151, 72), (143, 71.8), (135, 75)]))
_yb = (58 * 2.51 + OY) * E; NUCA = (52, 59)
PESCOCO = [(x, max(y, _yb - (_yb - y) * .86)) for x, y in jogo(px([(45, 72), (45, 62), (47, 52), (50, 42), (49.6, 32), (44, 24.6), (36, 24)]))]


def cauda(t, alvo, dx=0, dy=0):           # a cauda aprovada nos rumos pedidos
    f, g, crista = rumos(CAUDA, alvo), rumos(CAUDA, alvo, ate=.6), t.crista; leva = lambda f: (lambda x, y: (lambda a, b: (a + dx, b + dy))(*f(x, y)))
    def curta(*a, **k): v, t.campo = t.campo, leva(g); crista(*a, **k); t.campo = v
    t.crista, t.campo = curta, leva(f); T.lado_cauda(t); t.campo = None; del t.crista


def quadro(p0, p1, q0, q1, arco=1):
    """Leva a vara p0-p1 para q0-q1; arco negativo põe a barriga da curva do outro lado."""
    p0, p1, q0, q1 = [np.array(v[:2], float) for v in (p0, p1, q0, q1)]; a, b = np.hypot(*(p1 - p0)), np.hypot(*(q1 - q0)); e, f = (p1 - p0) / a, (q1 - q0) / b
    def g(x, y): d = np.array([x, y]) - p0; u, v = d @ e, d[1] * e[0] - d[0] * e[1]; return tuple(q0 + f * u * b / a + np.array([-f[1], f[0]]) * v * arco)
    return g


W0, T10, T20, N0 = [px(AS([p]))[0] for p in ((67.6, 5), (168, 61), (129.3, 68), (79.5, 59.5))]
JUNTAS = {"S": (110, 152), "E": (186, 97), "W": W0, "T1": T10, "T2": T20, "N": N0, "B": (142, 146), "arco": 1}     # as da pose aprovada


def rosa(S, e, w, t1, t2, k=(1, 1, 1, 1)):
    """Juntas pelos rumos (0 = trás, 90 = alto) das quatro varas; k = quanto de cada vara se vê (1 = de lado)."""
    p = lambda a, g, l: (a[0] + l * np.cos(np.radians(g)), a[1] - l * np.sin(np.radians(g))); E_ = p(S, e, 94 * k[0]); W = p(E_, w, 113 * k[1]); return {"S": S, "E": E_, "W": W, "T1": p(W, t1, 323 * k[2]), "T2": p(W, t2, 254 * k[3])}


def asa(t, j, longe=0, livre=()):
    """Asa inteira nas juntas j. longe = 1: a asa do outro lado, um tom abaixo."""
    j = {**JUNTAS, **j}; S, Ec, W, T1, T2, N, B, arco = [j[k] for k in ("S", "E", "W", "T1", "T2", "N", "B", "arco")]; s = "_longe" if longe else ""; J = lambda *p: jogo(p)
    mao, dedo = quadro(*J(W0, T10, W, T1), arco), quadro(*J(W0, T20, W, T2), arco); un = lambda p: [(x / E, y / E - OY) for x, y in p]
    lev = lambda f, p: un([f(*q[:2]) for q in jogo(curva(px(AS(p)), False))])
    r1 = r2 = 1
    if j.get("justa"):       # na animação, a barriga da pele diminui quando as varas se juntam: não passa por cima da vara
        an = lambda c, p, q: abs((np.degrees(np.arctan2(p[1] - c[1], p[0] - c[0]) - np.arctan2(q[1] - c[1], q[0] - c[0])) + 180) % 360 - 180); r1, r2 = min(1, an(T1, W, T2) / an(T10, W0, T20)), min(1, an(T2, W, N) / an(T20, W0, N0))
    beira = lev(mao, [(68, 3), (82, 3, 1), (97, 5, 1), (115, 10, 1), (131, 16.4, 1), (146, 24.6, 1), (156.4, 34.4, 1), (163.6, 46.4, 1), (168, 61)])
    v1 = lev(quadro(*J(T10, T20, T1, T2), arco * r1), [(168, 60), (162.5, 48, 1), (155.5, 42, 1), (147, 39, 1), (138.5, 38.4, 1), (131.5, 42, 1), (128, 49.5, 1), (129.3, 68)])
    v2 = lev(quadro(*J(T20, N0, T2, N), arco * r2), [(129.3, 68), (120, 53.5, 1), (110, 48.5, 1), (98, 46.3, 1), (87.5, 49.5, 1), (79.5, 59.5)])
    m = v2[len(v2) // 2 + 4]
    pele = beira + v1 + v2 + [N, B, S, Ec, W]
    if j.get("justa"):       # com as varas quase juntas a mão e o braço da asa se cruzam: pinta os dois pedaços, sem furo no cruzamento
        ded = lev(dedo, [(68, 5), (88, 21.5, 1), (108, 40.4, 1), (121, 54.6, 1), (129.3, 68)]); pele = t.risca(pele, True) | t.risca(beira + v1 + ded[::-1], True) | t.risca(ded + v2 + [N, B, S, Ec, W], True)
    t.parte("asa_membrana" + s, "asa", 2 - longe, pele, (3 - longe, [W, tuple(m), *v2[len(v2) // 2 + 4:], N, B, S, Ec]), px=True, cai=None if longe else (4, 7), livre=("cauda", "crista_cauda", *livre))
    def osso(f, p, a, b):
        t.campo = f; n = "asa_dedo" + s; z = t.tira(px(AS(p)), a, b, True); t.parte(n, "garra", 1 - longe, z); t.plano(z, 2 - longe, t.tira(px(AS([(x + .2, y - .5, *r) for x, y, *r in p[:-2]])), a * .5, 1, True)); t.campo = None
    osso(dedo, [(68, 5), (88, 21.5, 1), (108, 40.4, 1), (121, 54.6, 1), (129.3, 68)], 5, 2)
    t.campo = mao; t.parte("asa_borda" + s, "preto", 2 - longe, px(AS([(64, 3.2), (70, .8, 1), (84, .9, 1), (100, 3.4, 1), (118, 8.3, 1), (134, 14.4, 1), (148, 22, 1), (158, 31, 1), (164.3, 42, 1), (168, 61), (163, 48.5, 1), (155.5, 36.8, 1), (145, 27, 1), (130, 18.7, 1), (114, 12.7, 1), (96, 8.1, 1), (80, 6, 1), (70, 6.6)])), px=True, cai=(1, 4))
    osso(mao, [(68, 4), (82, 4.6, 1), (97, 6.6, 1), (115, 11.2, 1), (131, 17.2, 1), (146, 25.6, 1), (156.4, 35.4, 1), (163.6, 47.4, 1), (168, 61)], 4, 1.6)
    # braço: ombro largo, cotovelo em quina, pulso
    S, Ec, W = [np.array(v, float) for v in (S, Ec, W)]; a, b = (Ec - S) / np.hypot(*(Ec - S)), (W - Ec) / np.hypot(*(W - Ec)); na, nb = np.array([a[1], -a[0]]), np.array([b[1], -b[0]]); vira = np.sign(a[0] * b[1] - a[1] * b[0]) or -1
    q = lambda c, n, l, d=0, u=a: tuple(c + n * l * vira + u * d); c = lambda p: (*p, 1); dobra = min(1, abs(np.degrees(np.arccos(np.clip(a @ b, -1, 1)))) / 90)
    fora = [c(q(S, na, 14)), c(q(S, na, 11, 46)), q(Ec, na, 9, 9 * dobra), q(Ec, nb, 10, 9, b), c(q(Ec, nb, 7, 50, b)), q(W, nb, 11, 4, b)]; dentro = [q(W, nb, -10, 6, b), c(q(Ec, nb, -8, 56, b)), c(q(Ec, (na + nb) / 1.6, -11)), c(q(S, na, -13, 40)), c(q(S, na, -18, 2)), q(S, na, -14, -22), q(S, na, 12, -20)]
    t.parte("asa_braco" + s, "preto", 2 - longe, fora + dentro, px=True, cai=None if longe else (4, 4), livre=("pescoco",))
    if not longe:
        t.mancha("asa_braco", 1, [q(S, na, 18), q(S, na, 2, 20), q(Ec, na, 0, -6), q(Ec, nb, 1, 20, b), q(W, nb, 2, -8, b), q(W, nb, 16, 0, b), q(Ec, na, 20, 16)], px=True); t.mancha("asa_braco", 3, [q(W, nb, -14, 6, b), q(W, nb, -14, -50, b), q(W, nb, -4, -40, b), q(W, nb, 0, 6, b)], px=True)
    t.campo = mao; t.parte("asa_polegar" + s, "chifre", 3 - longe, px(AS([(66, 1.6), (57.5, 3, 1), (53.5, 6.5, 1), (51, 12.3), (56, 9, 1), (65, 9)])), (1, px(AS([(51, 13), (54, 8.4), (58, 6), (66, 5.8), (66, 12), (52, 14)]))), px=True)
    t.parte("asa_pulso" + s, "preto", 2 - longe, px(AS([(61.6, 3.6), (66.5, 1.4), (72, 4.4), (71.4, 9.4), (62.4, 8.6)])), px=True); t.campo = None


def cabeca(t, fim, graus, **k):          # fim = campo do pescoço: a cabeça segue a nuca
    corta, garg = k.pop("corta", 0), k.pop("garg", 1); nx, ny = NUCA; x, y = fim(nx, ny); g = gira((62, 53), (x, y), graus, .8); pe = lambda p: [(a / E, b / E - OY) for a, b in (fim(u, max(v, _yb - (_yb - v) * .86)) for u, v in jogo(px(p)))]; ca = lambda p: [(a / E, b / E - OY) for a, b in (g(u * 2.85 * E, v * 2.55 * E) for u, v in p)]
    t.cab = g(21 * 2.85 * E, 33 * 2.55 * E); t.campo = None; ab = min(k.get("boca", 0) / 20, 1); en = lambda u, v: tuple(a + (b - a) * ab for a, b in zip(u, v)); q, w = ca([en((23, 42.4), (15, 47)), (30, 40.6), (31, 30)]), pe([(29.4, 45), (38, 44.4), (45, 39), (45, 30)]); m = pe([(33.2, 38)])[0]; a = ca([en((28, 43.6), (24, 47))])[0]
    if garg < 1: junta = lambda l: [(*(pe([(31, 45)])[0][i] * (1 - garg) + v[i] * garg for i in (0, 1)), *v[2:]) for v in l]; q, w = junta(q), junta(w); m, a = junta([m])[0], junta([a])[0]
    z = t.parte("pescoco", "ventre", 2, [q[0], (*[(u + v) / 2 for u, v in zip(m, a)], 1), *w, *q[:0:-1]], px=True)       # a garganta, do queixo ao pescoço
    if k.get("boca") or corta:        # a beira antiga da garganta, que ficava embaixo do queixo, sobrava para a frente
        o = t.risca(pe([(29.4, 45), (12, 47), (12, 22), (38, 22), (38, 34)]), True) & t.id("pescoco") & ~z; t.P[o] = t.M[o] = t.T[o] = 0
        for u, i, f in ((.42, .1, .5), (.62, .4, .85), (.82, .12, .6)): a, b = [np.array(v[0][:2]) * (1 - u) + np.array(v[1][:2]) * u for v in ((q[0], w[0]), (q[1], w[1]))]; t.fio(z, 1, [tuple(a + (b - a) * i), tuple(a + (b - a) * f)], px=True)
    t.campo = g; T.cabeca_lado(t, k.pop("olho", 1), .72, 1.3, **k); t.campo = None


def limpa(t):           # migalha: resto de parte que sobrou aparecendo por trás de outra
    for i in range(1, len(t.nomes)):
        l, k = nd.label(t.P == i, np.ones((3, 3))); n = nd.sum(l > 0, l, range(k + 1)); t.P[(l > 0) & (n[l] < 9)] = 0
    t.M[t.P == 0] = 0; return t


def tela(): return T.tela_lado(MARGEM)


def fogo(soprando):
    t = tela(); peito = rumos(PESCOCO, [-100, -100, -84, -62, -54, -62, -84, -106] if soprando else [-86, -90, -74, -56, -56, -76, -104, -126])
    if soprando: j = rosa((112, 150), 40, 98, -8, -32); jl = rosa((106, 146), 44, 101, 12, 0)
    else: j = rosa((112, 150), 34, 104, -26, -44); jl = rosa((112, 146), 42, 104, 0, -16)
    asa(t, {**jl, "N": (180, 150), "B": (140, 146)}, 1); T.lado_longe(t); T.lado_cauda(t); T.lado_tronco(t); T.lado_peito(t, peito); T.lado_perna_tras(t); asa(t, j); T.lado_perna_frente(t)
    cabeca(t, peito, 114 if soprando else 64, boca=38 if soprando else 20); return t


def fita(t, nome, linha, cima, baixo, crista=()):
    """Corpo e pescoço num traço só em volta da linha do meio; cima e baixo = meia largura ao longo dela."""
    c = curva([(*p[:2], 1) for p in linha], False, 24); u = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; v = np.linspace(0, u[-1], 90); c = np.stack([np.interp(v, u, c[:, i]) for i in (0, 1)], 1); v /= v[-1]
    d = np.gradient(c, axis=0); d /= np.hypot(*d.T)[:, None]; n = np.stack([-d[:, 1], d[:, 0]], 1); f = lambda w: np.interp(v, np.linspace(0, 1, len(w)), w)[:, None]; cm, bx = f(cima), f(baixo)
    p = lambda k, a: tuple((c + n * np.where(a > 0, cm, bx) * a)[int(k * 89)]); return c, n, cm, bx, p


def corpo_voo(t, c0, pescoco):
    """Tronco esticado e o pescoço à frente. pescoco = rumos do peito à nuca; o comprimento é o do aprovado."""
    L = 152; r = np.radians(np.interp(np.linspace(0, 1, 60), np.linspace(0, 1, len(pescoco)), pescoco)); peito = np.array([112., 166.]) + c0; ne = peito + np.cumsum(np.stack([np.cos(r), np.sin(r)], 1), 0) * L / 60
    linha = [(212 + c0[0], 170 + c0[1]), (180 + c0[0], 167 + c0[1]), (146 + c0[0], 165 + c0[1]), tuple(peito)] + [tuple(q) for q in ne[7::8]]
    c, n, cm, bx, p = fita(t, "tronco", linha, [29, 30, 30, 31, 31, 28, 24, 20, 17, 16], [22, 26, 34, 42, 43, 36, 27, 21, 17, 15]); 
    cr = [p(k, 1) for k in np.linspace(.98, .5, 12)]; t.crista("crista_pescoco", [(x, y, 1) for x, y in cr], 7, 12, 11)
    z = t.parte("tronco", "preto", 2, [tuple(q) for q in np.vstack([c + n * cm, (c - n * bx)[::-1]])], px=True)
    ks = np.linspace(0, 1, 40); borda = np.interp(ks, [0, .2, .45, .7, 1], [-.62, -.55, -.3, -.12, -.05]); t.plano(z, 2, [p(k, b) for k, b in zip(ks, borda)] + [p(k, -1.4) for k in ks[::-1]], "ventre", px=True)
    vt = z & (t.M == T.MAT.index("ventre")); t.mancha("tronco", 3, [p(k, -.3) for k in np.linspace(.46, .8, 8)] + [p(k, -.74) for k in np.linspace(.8, .46, 8)], "ventre", px=True); t.mancha("tronco", 1, [p(k, -.02) for k in np.linspace(.86, 1, 5)] + [p(k, -1.4) for k in np.linspace(1, .86, 5)], "ventre", px=True); t.mancha("tronco", 1, [p(k, -.86) for k in np.linspace(.02, .5, 9)] + [p(k, -1.4) for k in np.linspace(.5, .02, 9)], "ventre", px=True)
    t.mancha("tronco", 1, [p(k, -.1 + .3 * k) for k in np.linspace(0, .42, 8)] + [p(k, -1) for k in np.linspace(.42, 0, 8)], px=True); t.mancha("tronco", 1, [p(k, .2) for k in np.linspace(.8, 1, 5)] + [p(k, 1.4) for k in np.linspace(1, .8, 5)], px=True)
    t.faixas(vt, [(p(k, float(np.interp(k, ks, borda))), p(k - .012, -.7), p(k + .004, -1)) for k in np.linspace(.1, .9, 15)])
    t.escamas("tronco", [(x, y) for x, y in (p(k, a) for k, a in ((.3, .5), (.37, .1), (.42, .55), (.62, .45), (.7, .3), (.55, .2)))])
    return ne[-1]


def voo(k):
    """k: 0 asa em cima, 1 no meio, 2 embaixo. O corpo sobe um pouco quando a asa desce."""
    t = T.Tela(385, 269, 1, 1, (0, OY, 46, 0), MARGEM); dy = (8, 0, -8)[k]; c0 = np.array([0, dy - 10.]); d = lambda p: [(x, y + c0[1], *r) for x, y, *r in p]
    ombro, atras = (120, (150, 150, 158)[k] + c0[1]), {"N": (206, 156 + c0[1]), "B": (150, 146 + c0[1])}
    pose = [(62, 96, 34, 6, (1, 1, 1, 1), 1), (22, 52, -2, -22, (1, 1, 1, 1), 1), (-62, -118, -30, -4, (1, 1, 1, 1), -1)][k]
    lng = [(74, 106, 48, 22, (1, 1, 1, 1), 1), (40, 70, 14, -4, (1, 1, 1, 1), 1), None][k]
    if lng: asa(t, {**rosa((104, 146 + c0[1]), *lng[:5]), **atras, "arco": lng[5]}, 1)      # embaixo, a de longe fica escondida pela de perto
    # patas de longe
    pata = lambda nome, tornozelo, graus, tom, tip=182: (setattr(t, "campo", gira(jogo([(216, 230)])[0], jogo([(tornozelo[0], tornozelo[1] + c0[1])])[0], graus, .92)), t.pata_lado(nome, tip, 256, 206, 226, tom), setattr(t, "campo", None))
    t.parte("perna_tras_longe", "preto", 1, d([(190, 160), (152, 180), (144, 196), (148, 210), (178, 236), (177, 217), (188, 204), (214, 176)]), px=True); pata("tras_longe", (177, 226), -96, 1)
    t.parte("perna_frente_longe", "preto", 1, d([(84, 166), (92, 184), (66, 188, 1), (46, 189.6), (35, 204.4), (66, 207, 1), (104, 204), (122, 196), (126, 172)]), px=True); pata("frente_longe", (40, 197), -46, 1)
    t.sx, t.sy = 2.26, 2.51; cauda(t, [4, 8, 8, 4, -2, -8, -12, -12, -6, 4, 12], 4 * E, (c0[1] + 2) * E); t.sx = t.sy = 1
    nuca = corpo_voo(t, c0, [186, 196, 212, 222, 218, 204, 188, 176])
    t.parte("perna_tras", "preto", 2, d([(206, 147, 1), (184, 155, 1), (168, 173, 1), (158, 192), (160, 206), (172, 217), (192, 230, 1), (213.6, 241.4), (211, 222.4), (203, 211, 1), (204, 200), (216, 184, 1), (230, 168, 1), (223, 152, 1)]), px=True, cai=(5, 3)); pata("tras", (212, 232), -100, 2)
    t.mancha("perna_tras", 3, d([(166, 180), (182, 156), (200, 146), (206, 152), (188, 164), (176, 186)]), px=True); t.mancha("perna_tras", 1, d([(234, 150), (216, 164), (206, 190), (196, 206), (172, 206), (170, 218), (212, 246), (240, 230)]), px=True); t.escamas("perna_tras", d([(192, 176), (182, 190), (204, 164)]))
    braco = lambda: (t.parte("perna_frente", "preto", 2, d([(116, 134, 1), (101, 145, 1), (95, 162, 1), (106, 180, 1), (126, 200), (112, 210, 1), (99, 217.6), (90, 234.4), (120, 231, 1), (146, 220), (156, 209), (156, 198), (145, 180, 1), (141, 160, 1), (134, 142, 1)]), px=True, cai=(5, 3), livre=("asa_braco",)), pata("frente", (94, 226), -52, 2),
        t.mancha("perna_frente", 3, d([(94, 166), (102, 146), (116, 136), (126, 140), (112, 152), (104, 172)]), px=True), t.mancha("perna_frente", 1, d([(146, 140), (130, 160), (130, 186), (130, 206), (116, 222), (96, 228), (94, 242), (150, 236), (160, 190)]), px=True), t.escamas("perna_frente", d([(114, 172), (122, 190)])))
    braco(); asa(t, {**rosa(ombro, *pose[:5]), **atras, "arco": pose[5]})
    t.campo = gira((62, 53), jogo([(nuca[0] + 13, nuca[1] + 1)])[0], 2, .8); T.cabeca_lado(t, 1, .72, 1.3); t.campo = None; return t


def decola():
    """Agachada: o corpo baixa, as pernas dobram, as patas ficam no mesmo lugar do chão da pose de lado."""
    t = tela(); D = 30 * E; baixo = lambda x, y: (x, y + D); q = lambda p: [(x, y, *r) for x, y, *r in p]
    dj = lambda j: {k: (v[0], v[1] + 30) for k, v in j.items()}; fim = {"N": (204, 180), "B": (142, 174)}
    asa(t, {**dj(rosa((98, 146), 70, 104, 44, 18)), **fim}, 1)
    t.parte("perna_tras_longe", "preto", 1, q([(150, 196), (138, 214, 1), (142, 226, 1), (150, 232), (146, 242), (163, 242), (172, 226, 1), (180, 196)]), px=True); t.pata_lado("tras_longe", 126, 249, 146, 163, 1, sp=12)
    t.parte("perna_frente_longe", "preto", 1, q([(50, 176), (46, 200, 1), (40, 214, 1), (28, 224, 1), (26, 234), (45, 234), (58, 222, 1), (78, 208, 1), (90, 196)]), px=True); t.pata_lado("frente_longe", 4, 249, 27, 45, 1)
    cauda(t, [14, 24, 20, 8, 0, -4, -14, -34, -60, -80, -90], 0, D); t.campo = baixo; T.lado_tronco(t); t.campo = None
    g = rumos(PESCOCO, [-98, -106, -104, -104, -112, -128, -148, -170]); peito = lambda x, y: baixo(*g(x, y)); T.lado_peito(t, peito)
    t.parte("perna_tras", "preto", 2, q([(196, 168, 1), (172, 178, 1), (152, 196, 1), (146, 214, 1), (156, 228, 1), (184, 232, 1), (204, 236), (206, 242), (226, 242), (234, 228, 1), (224, 216, 1), (226, 196, 1), (216, 176, 1)]), px=True, cai=(5, 3)); t.pata_lado("tras", 182, 256, 206, 226)
    t.mancha("perna_tras", 3, q([(150, 202), (166, 182), (190, 170), (200, 176), (176, 188), (162, 208)]), px=True); t.mancha("perna_tras", 1, q([(222, 172), (208, 192), (206, 210), (190, 220), (160, 218), (158, 230), (206, 240), (216, 244), (240, 240), (236, 200)]), px=True)
    t.sx = t.sy = 1; t.escamas("perna_tras", [(186, 192), (176, 206), (194, 208)]); t.sx, t.sy = 2.26, 2.51
    asa(t, {**dj(rosa((112, 150), 58, 94, 30, 2)), **fim})
    t.parte("perna_frente", "preto", 2, q([(108, 164, 1), (92, 174, 1), (84, 192, 1), (92, 208, 1), (108, 220, 1), (100, 230, 1), (97, 240), (117, 240), (128, 230, 1), (142, 218, 1), (144, 208, 1), (134, 194, 1), (134, 178, 1), (124, 166, 1)]), px=True, cai=(5, 3), livre=("asa_braco",)); t.pata_lado("frente", 71, 256, 97.6, 117)
    t.mancha("perna_frente", 3, q([(86, 192), (94, 174), (108, 164), (120, 168), (106, 180), (96, 198)]), px=True); t.mancha("perna_frente", 1, q([(138, 168), (126, 184), (126, 200), (126, 214), (114, 226), (112, 244), (150, 240), (152, 204)]), px=True)
    t.sx = t.sy = 1; t.escamas("perna_frente", [(106, 194), (116, 202)]); t.sx, t.sy = 2.26, 2.51
    cabeca(t, peito, 10); return t


def asa_caida(t):           # deitada: a asa escorrega pelo flanco, varas quase juntas, a ponta no chão
    for a, b, h in (((55, 12.6), (61, 13.4), 5), ((64, 14), (70, 15.4), 5), ((73, 16.6), (78, 19.4), 4.6), ((81, 21), (85.4, 24), 4)): t.parte("crista_dorso", "preto", 3, [a, (b[0] + 1.4, b[1] - h), b])
    t.parte("asa_membrana", "asa", 2, [(38, 10), (56, 14), (72, 22), (84, 33), (92, 53), (84, 46.6, 1), (76, 43.6, 1), (70, 45), (66, 37.6, 1), (59, 31.6, 1), (52, 30), (46, 20)], (3, [(40, 12), (56, 18), (68, 28), (70, 46), (50, 34), (44, 20)]), (1, [(60, 17), (74, 25), (84, 36), (92, 54), (80, 36), (70, 27)]), cai=(1, 6))
    def osso(p, a, b): z = t.tira(p, a, b); t.parte("asa_dedo", "garra", 1, z); t.plano(z, 2, t.tira([(x, y - .4, *r) for x, y, *r in p[:-1]], a * .45, 1))
    osso([(43, 11.4), (54, 18, 1), (63, 28.6, 1), (70, 44.6)], 3.4, 1.8); osso([(43, 10.6), (59, 17.6, 1), (74, 29, 1), (84, 41, 1), (91.6, 52.6)], 3.6, 1.8)
    t.parte("asa_borda", "preto", 2, [(32.6, 13), (35.2, 8, 1), (41, 5.8, 1), (52, 8, 1), (65, 13.4, 1), (77, 22, 1), (86, 33, 1), (91, 43, 1), (93, 54.6), (87.4, 43.6, 1), (79, 32.4, 1), (68, 22.4, 1), (56, 15.4, 1), (46, 12, 1), (40, 12.6)], cai=(1, 3))
    osso([(38, 9.4), (50, 10.4, 1), (63, 15.6, 1), (75, 23.8, 1), (84.4, 34.6, 1), (90, 45, 1), (92.8, 54)], 3, 1.6); t.mancha("asa_borda", 3, [(33, 11), (35, 7), (41, 4.8), (48, 6), (42, 8.4), (36, 11)])


def triste(): return T.dormindo({"margem": (24, 0, 0, 40), "olho": .5, "asa": asa_caida, "cauda": [0, 0, 1, 2, 2, 3, 5, 8, 10, 12, 14, 16]})


POSES = {"triste": triste, "fogo_enche": lambda: fogo(0), "fogo_sopra": lambda: fogo(1), "decola": decola, "voo_cima": lambda: voo(0), "voo_meio": lambda: voo(1), "voo_baixo": lambda: voo(2)}


# ---- ferro e fogo: peças à parte
FERRO = T.hx("15161a 2b2d34 484b55 6d717d 9a9ea8"); FOGO = T.hx("8e2a1c c9481f ec8a2c f7c64e fdf0b4")


def mascara(w, h, pts, furo=None):
    im = Image.new("L", (w * 8, h * 8)); d = ImageDraw.Draw(im); d.polygon([(x * 8, y * 8) for x, y in pts], fill=255)
    if furo: d.polygon([(x * 8, y * 8) for x, y in furo], fill=0)
    return np.asarray(im.resize((w, h), Image.BOX)) >= 128


def ferro(o, m, tom=2):
    l, c = m & ~np.roll(m, (1, 1), (0, 1)), m & ~np.roll(m, (-1, -1), (0, 1)); o[m] = [*FERRO[tom], 255]; o[c] = [*FERRO[tom - 1], 255]; o[l] = [*FERRO[tom + 1], 255]


def elo(o, x, y, g, aberto=0, deitado=1):
    """Elo de ferro grosso (22 x 14): deitado = se vê o furo; de quina = barra. aberto = arrebentado numa ponta."""
    h, w = o.shape[:2]; c, z = np.cos(g), np.sin(g); f = lambda p: [(x + a * c - b * z, y + a * z + b * c) for a, b in p]; oval = lambda a, b: [(np.sign(np.cos(v)) * a * abs(np.cos(v)) ** .75, np.sign(np.sin(v)) * b * abs(np.sin(v)) ** .75) for v in np.linspace(0, 2 * np.pi, 32, False)]
    m = mascara(w, h, f(oval(11, 7)), f(oval(6.6, 2.7))) if deitado else mascara(w, h, f([(-9.4, -2), (-7.4, -3.6), (7.4, -3.6), (9.4, -2), (9.4, 2), (7.4, 3.6), (-7.4, 3.6), (-9.4, 2)]))
    if aberto: m &= ~mascara(w, h, f([(5, -1.6), (14, -6), (14, 7), (7, 4), (4, 1.4)]))
    ferro(o, m, 2)


def corrente(w, h, dx, dy, partida=0, ergue=0):
    """No mesmo quadro da pose triste: (dx, dy) = margem. Devolve argola da pata, corrente e argola do chão, cada uma na sua folha."""
    novo = lambda: np.zeros((h, w, 4), np.uint8); a, c, g = novo(), novo(), novo()
    P = lambda p: [(x + dx, y + dy) for x, y in p]; cor = lambda o, x, y, n, t: o.__setitem__((slice(dy + y, dy + y + n), slice(dx + x, dx + x + n)), [*FERRO[t], 255])
    ferro(a, mascara(w, h, P([(63, 84), (66, 81.6), (74, 81.6), (77, 84), (78, 93), (77, 101), (74, 103.6), (66, 103.6), (63, 101), (62, 93)]))); m = mascara(w, h, P([(68, 82), (72, 82), (72, 103), (68, 103)])); a[m] = [*FERRO[1], 255]
    for x in (64, 73):
        for y in (85, 92, 99): cor(a, x, y, 2, 4)
    # argola do chão: chapa cravada na pedra e o aro
    ferro(g, mascara(w, h, P([(-16, 134), (-9, 129), (15, 129), (22, 134), (22, 141), (15, 146), (-9, 146), (-16, 141)])), 2)
    for x, y in ((-12, 136), (16, 136)): cor(g, x, y, 3, 4); cor(g, x + 1, y + 1, 2, 1)
    ov = lambda a, b: [(3 + a * np.cos(v), 128 + b * np.sin(v)) for v in np.linspace(0, 2 * np.pi, 36, False)]; ferro(g, mascara(w, h, P(ov(13, 11)), P(ov(8, 6.2))), 2)
    l = curva([(70, 104), (79, 114, 1), (77, 126, 1), (62, 133, 1), (44, 130, 1), (28, 126, 1), (12, 130)], False, 20); u = np.r_[0, np.cumsum(np.hypot(*np.diff(l, axis=0).T))]; n = 8; v = np.linspace(3, u[-1] - 1, n); X, Y = [np.interp(v, u, l[:, i]) + k for i, k in ((0, dx), (1, dy))]; ang = np.arctan2(np.gradient(Y), np.gradient(X))
    Y[0] -= ergue           # o elo preso na pata sobe com a respiração
    ordem = [i for i in range(n) if i % 2 == 0] + [i for i in range(n) if i % 2]
    if partida:         # três elos arrebentados no meio: um aberto em cada ponta, um solto no chão
        for i in (0, 1): elo(c, X[i], Y[i], ang[i], 0, i % 2 == 0)
        elo(c, X[2] + 2, Y[2] + 2, ang[2] + .2, 1); elo(c, X[6], Y[6], ang[6]); elo(c, X[7], Y[7], ang[7], 0, 0); elo(c, X[5] + 1, Y[5] + 1, np.pi + ang[5] - .3, 1); elo(c, dx + 54, dy + 143, 2.6, 1)
        for x, y in ((60, 128), (66, 137), (44, 137)): ferro(c, mascara(w, h, P([(x, y), (x + 3, y - 1), (x + 4, y + 1.6), (x + 1, y + 3)])))
    else:
        for i in ordem: elo(c, X[i], Y[i], ang[i], 0, i % 2 == 0)
    return a, c, g


def chama(w, h, x, y, graus, k=1):
    """Fogo chapado em quatro blocos de cor, saindo de (x, y) no rumo graus (90 = alto)."""
    o = np.zeros((h, w, 4), np.uint8); a = np.radians(graus); c, z = np.cos(a), -np.sin(a)
    fora = [(-14, 0), (2, -4), (34, -10, 1), (62, -21, 1), (86, -40), (84, -24, 1), (108, -27, 1), (138, -40), (132, -20), (152, -14), (186, -8), (160, 5), (146, 12), (164, 30), (134, 22, 1), (118, 24, 1), (112, 42), (98, 25, 1), (72, 20, 1), (36, 10, 1), (2, 4)]
    meio = [(-13, 0), (2, -3), (34, -7, 1), (60, -14, 1), (78, -26), (80, -13, 1), (104, -14, 1), (126, -24), (122, -8), (152, -3), (128, 6), (134, 20), (108, 13, 1), (92, 16, 1), (90, 28), (76, 15, 1), (36, 7, 1), (2, 3)]
    claro = [(-12, 0), (2, -2), (32, -4.4, 1), (60, -8, 1), (92, -14), (88, -4), (118, 2), (86, 6), (74, 17), (60, 8, 1), (32, 4.4, 1), (2, 2)]; miolo = [(-8, 0), (2, -1.2), (30, -2.4, 1), (54, -4, 1), (74, -1), (54, 3.6, 1), (30, 2.4, 1), (2, 1.2)]
    f = lambda p: [(x + (u * c - v * z * -1 * -1) * k, y + (u * z + v * c) * k) for u, v in curva(p)]
    for tom, p in zip((1, 2, 3, 4), (fora, meio, claro, miolo)): o[mascara(w, h, f(p))] = [*FOGO[tom], 255]
    for u, v, l, tom in ((150, -30, 3, 1), (176, 16, 4, 1), (196, -4, 3, 2), (100, -46, 3, 2), (128, 44, 2, 1), (172, -26, 2, 2)):
        X, Y = [int(q) for q in f([(u, v), (u, v), (u, v)])[0]]; o[max(Y, 0):Y + l, X:X + l] = [*FOGO[tom], 255]
    return o


def prancha(pasta, saida):
    import margot_previa as V
    from PIL import ImageFont
    fonte = ImageFont.truetype("DejaVuSans.ttf", 26); Z = 2; W, H = 1200, 1236; c = V.fundo(W, H); ds = os.path.join(pasta, "margot_poses2"); os.makedirs(ds, exist_ok=True); mx, my = MARGEM[0], MARGEM[1]; textos = []
    salva = lambda n, a: (Image.fromarray(a).save(os.path.join(ds, n + ".png")), Image.fromarray(a))[1]; telas = {n: limpa(f()) for n, f in POSES.items()}; im = {n: salva(n, t.imagem()) for n, t in telas.items()}
    def sombra(*q):
        s = Image.new("L", (W, H))
        for x, y, a, b in q: ImageDraw.Draw(s).ellipse((x - a, y - b, x + a, y + b), fill=90)
        c.paste((24, 26, 40, 255), (0, 0), s)
    def poe(i, x, y, texto=None):             # corta o que passar da prancha (é tudo vazio)
        f = Image.new("RGBA", (W, H)); f.paste(i, (x, y)); c.alpha_composite(f)
        if texto: textos.append(texto)
    # deitadas
    lw, lh = im["triste"].size; pecas = {n: [salva(f"{q}_{n}", a) for q, a in zip(("argola_pata", "corrente", "argola_chao"), corrente(lw, lh, 24, 0, n == "partida"))] for n in ("inteira", "partida")}
    for x, n, tx in ((60, None, "triste"), (330, "inteira", "triste e acorrentada"), (600, "partida", "corrente partida")):
        sombra((x + 109, 72 + 98, 92, 11)); poe(im["triste"], x - 20, 72, (x - 10, 14, tx))
        for i in pecas.get(n, ()): poe(i, x - 20, 72)
    x = 868; sombra((x + 96, 216, 82, 10), (x + 234, 210, 44, 5)); poe(Image.fromarray(T.lado().imagem()), x, 20, (x + 6, 14, "de lado, aprovada")); V.gente(c, 842, 222)
    # no chão: (0, 0) da pose de lado no mesmo lugar em todas
    base = 400
    for x, n, tx in ((20, "fogo_enche", "enchendo o peito"), (420, "fogo_sopra", "soprando"), (840, "decola", "decolando")):
        sombra((x + 90, base + 196, 82, 10), (x + 234, base + 190, 44, 5))
        if n == "fogo_sopra":
            a, b, q = telas[n].boca; bx, by = [(a[i] * .28 + b[i] * .22 + q[i] * .5) for i in (0, 1)]; g = 90; w, h = im[n].size; print("boca", round(bx), round(by), "rumo", round(g)); fg = chama(w, h, bx + mx, by + my, g); fg[(telas[n].P > 0) & ~telas[n].id("boca")] = 0; salva("fogo_exemplo", fg); fogo_em = (x - mx, base - my);
        poe(im[n], x - mx, base - my, (x + (120 if n == "fogo_sopra" else -6), 250, tx))
        if n == "fogo_sopra": poe(Image.fromarray(fg), *fogo_em)
    base = 856
    for x, n, tx in ((60, "voo_cima", "voando: asa em cima"), (444, "voo_meio", "asa no meio"), (866, "voo_baixo", "asa embaixo")): poe(im[n], x - mx, base - my, (x - 40, 640, tx))
    V.gente(c, 420, 1150); o = c.convert("RGB").resize((W * Z, H * Z), 0); d = ImageDraw.Draw(o)
    for x, y, tx in textos: d.text((x * Z, y * Z), tx, fill=(250, 248, 238), font=fonte, stroke_width=3, stroke_fill=(30, 30, 36))
    k, lad = 6, 74; f = Image.new("RGB", (W * Z, H * Z + lad * k + 60), (30, 30, 36)); f.paste(o, (0, 0)); d = ImageDraw.Draw(f); lado = Image.fromarray(T.lado().imagem())
    meio = lambda n: [(telas[n].boca[0][i] + telas[n].boca[2][i]) / 2 + (mx, my)[i] + (4, -4)[i] for i in (0, 1)]; aceso = im["fogo_sopra"].copy(); aceso.alpha_composite(Image.fromarray(fg))
    for i, (tx, m, (cx, cy)) in enumerate((("a boca de perto: fechada", lado, (38, 72)), ("enchendo o peito", im["fogo_enche"], meio("fogo_enche")), ("soprando, sem o fogo", im["fogo_sopra"], meio("fogo_sopra")), ("soprando", aceso, meio("fogo_sopra")))):
        q = Image.new("RGBA", (lad, lad), (118, 144, 94, 255)); r = m.crop((round(cx) - lad // 2, round(cy) - lad // 2, round(cx) + lad // 2, round(cy) + lad // 2)); q.alpha_composite(r); f.paste(q.convert("RGB").resize((lad * k, lad * k), 0), (40 + i * 590, H * Z + 48)); d.text((44 + i * 590, H * Z + 8), tx, fill=(250, 248, 238), font=fonte)
    f.save(saida); print(f.size)


if __name__ == "__main__": prancha(*sys.argv[1:3])
