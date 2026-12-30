"""Margot em traços limpos: python3 -B tools/sprites/margot_tracos.py <pasta dos moldes> <prancha.png>
Cada parte é um polígono de poucos vértices riscado em cima do molde do usuário (coordenadas = quadradinhos do molde, ver
margot_molde.molde(); com px=True, pixel da prova 4) e desenhado direto no pixel do jogo, no tamanho ESCALA: nada é reduzido
depois. As poses aceitam q = o que muda no quadro (margot_anima.py); sem nada, saem paradas. Vértice (x, y) = quina; (x, y, 1) = curva. O contorno é limpo; por dentro, um tom de base, sombra em bloco de beira
quebrada (mancha), luz só em pedaços pequenos, poucas escamas em meia-lua e a sombra dura (cai) de uma parte sobre a de trás.
Luz do alto à esquerda."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from margot_rosto import ROSTO
hx = lambda s: [[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in s.split()]
COR = {"preto": hx("0a0b0e 16171b 23252a 383b43 4d515a"), "asa": hx("1f2023 2f3034 414347 53555a 67696e"),
       "ventre": hx("33353c 50535b 6c6f77 878a91 a2a5aa"), "chifre": hx("6b6862 97938a bfbbaf dedacd f1eee4"),
       "garra": hx("4a4d55 696c74 8a8d94 a9acb1 c2c4c8"), "olho": hx("0b0e0c 1f6b34 3fae4b 7fe066 d6ffb4")}
MAT = list(COR); F = 8; ESCALA = .7      # 1 = tamanho da prova 4


def curva(p, fechada=True, n=12):
    p = [(q[0], q[1], len(q) > 2) for q in p]; N = len(p); o = []
    v = [np.array(q[:2], float) for q in p]
    for i in range(N if fechada else N - 1):
        a, b, j = v[i], v[(i + 1) % N], (i + 1) % N; L = np.hypot(*(b - a))
        def tg(k):
            if not p[k][2] or (not fechada and k in (0, N - 1)): return None
            d = v[(k + 1) % N] - v[k - 1]; return d / (np.hypot(*d) + 1e-9) * L
        ta, tb = tg(i), tg(j)
        if ta is None and tb is None: o.append(a); continue
        if ta is None: ta = 2 * (b - a) - tb
        if tb is None: tb = 2 * (b - a) - ta
        for t in np.arange(n) / n:
            o.append((2*t**3-3*t*t+1)*a + (t**3-2*t*t+t)*ta + (3*t*t-2*t**3)*b + (t**3-t*t)*tb)
    if not fechada: o.append(v[-1])
    return np.array(o)


class Tela:
    segue = None
    def __init__(s, w, h, sx, sy, folga=(0, 0, 0, 0), margem=(0, 0, 0, 0)):      # folga: esquerda, alto, direita, baixo, em pixel da prova 4; margem: idem, no pixel do jogo
        s.e, s.sx, s.sy, s.ox, s.oy = ESCALA, sx, sy, *folga[:2]; s.w, s.h = round((w * sx + s.ox + folga[2]) * s.e), round((h * sy + s.oy + folga[3]) * s.e)
        s.campo, s.so, s.mg, s.base = None, None, margem, (s.h, s.w); s.w += margem[0] + margem[2]; s.h += margem[1] + margem[3]; f = (s.h, s.w)       # campo: para onde vai cada ponto riscado; so: recorte do que se risca
        s.P, s.M, s.T, s.nomes = np.zeros(f, int), np.zeros(f, int), np.zeros(f, int), [""]
    def id(s, *n): return np.isin(s.P, [s.nomes.index(k) for k in n if k in s.nomes])
    def em(s, x, y, px): return tuple(v + m for v, m in zip(s.em0(x, y, px), s.mg))
    def em0(s, x, y, px):           # sem a margem
        k = (1, 1) if px else (s.sx, s.sy); p = (x * k[0] + s.ox) * s.e, (y * k[1] + s.oy) * s.e
        return s.campo(*p) if s.campo else p
    def ondula(s, d):       # move o que já está desenhado em pixels inteiros: d(x, y) = quanto sobe cada ponto (borda e pintura seguem limpas)
        y, x = np.indices(s.P.shape); v = y + np.rint(d(x - s.mg[0], y - s.mg[1])).astype(int); ok = (v >= 0) & (v < s.h); v = v.clip(0, s.h - 1)
        s.P, s.M, s.T = [np.where(ok, k[v, x], 0) for k in (s.P, s.M, s.T)]
    def risca(s, pts, px=False):
        q = [s.em0(x, y, px) for x, y in curva(pts)]; (h, w), (a, b, c, d) = s.base, s.mg
        def z(w, h, a, b): im = Image.new("L", (w * F, h * F)); ImageDraw.Draw(im).polygon([((x + a) * F, (y + b) * F) for x, y in q], fill=255); return np.asarray(im.resize((w, h), Image.BOX)) >= 128
        dentro = z(w, h, 0, 0)      # dentro da pose a conta não leva a margem: o quadro parado sai igual, pixel por pixel, ao desenho aprovado
        if not any(s.mg): return dentro
        o = z(s.w, s.h, a, b) if any(not (0 < x < w and 0 < y < h) for x, y in q) else np.zeros((s.h, s.w), bool); o[b:b + h, a:a + w] = dentro; return o
    def tira(s, pts, l0, l1, px=False):      # fita que afina (osso, prega)
        c = curva([q if px else (q[0] * s.sx, q[1] * s.sy, *q[2:]) for q in pts], False); d = np.gradient(c, axis=0); d /= np.hypot(*d.T)[:, None]
        n = np.stack([-d[:, 1], d[:, 0]], 1) * np.linspace(l0, l1, len(c))[:, None] / 2
        return s.risca([tuple(q) for q in np.vstack([c + n, (c - n)[::-1]])], True)
    def parte(s, nome, mat, tom, pts, *planos, px=False, cai=None, livre=()):   # livre: partes de trás que não levam a sombra
        z = pts if isinstance(pts, np.ndarray) else s.risca(pts, px)
        if s.so is not None: z = z & s.so
        if cai: q = np.roll(z, [round(v * s.e) for v in cai[::-1]], (0, 1)) & (s.P > 0) & ~z & ~s.id(*livre); s.T[q] = np.maximum(s.T[q] - 1, 0)
        if nome not in s.nomes: s.nomes.append(nome)
        s.P[z], s.M[z], s.T[z] = s.nomes.index(nome), MAT.index(mat), tom
        for q in planos: s.plano(z, *q, px=px)
        return z
    def plano(s, z, tom, pts, mat=None, px=False):
        q = z & (pts if isinstance(pts, np.ndarray) else s.risca(pts, px)); s.T[q] = tom
        if mat: s.M[q] = MAT.index(mat)
    def mancha(s, nome, tom, pts, em="preto", px=False):     # bloco de tom com a beira em degraus curtos, só por dentro da parte
        r = np.random.default_rng(7); H, W = s.base; a = s.mg; g = lambda: np.pad(np.kron(r.integers(-1, 2, (H // 3 + 1, W // 4 + 1)), np.ones((3, 4), int))[:H, :W], ((a[1], a[3]), (a[0], a[2])), "wrap")
        m = s.risca(pts, px); y, x = np.indices(m.shape); gy, gx = g(), g()
        if s.segue is not None:              # na animação os degraus da beira andam com a parte, em vez de ficar presos na tela
            c = np.mean([q[:2] for q in pts], 0); f, s.campo = s.campo, None; o = s.em0(*c, px); s.campo = f; w = s.segue(*o) if callable(s.segue) else s.segue; d = [round(float(u - v + w)) for u, v, w in zip(s.em0(*c, px), o, w)][::-1]; gy, gx = np.roll(gy, d, (0, 1)), np.roll(gx, d, (0, 1))
        m = m[(y + gy).clip(0, s.h - 1), (x + gx).clip(0, s.w - 1)]
        for v in (True, False):              # sem migalha solta nem furo
            l, k = nd.label(m == v); t = nd.sum(m == v, l, range(k + 1)); m = np.where((l > 0) & (t[l] < 10), not v, m)
        s.T[m & s.id(nome) & (s.M == MAT.index(em))] = tom
    def linha(s, pts, px=False, w=1):
        im = Image.new("L", (s.w, s.h)); ImageDraw.Draw(im).line([tuple(int(v + .001) + m for v, m in zip(s.em0(x, y, px), s.mg)) for x, y in curva(pts, False)], fill=1, width=w); return np.asarray(im) > 0
    def fio(s, z, tom, pts, mat=None, px=False, w=1): s.plano(z, tom, s.linha(pts, px, w), mat)   # linha de um pixel, contínua
    def faixas(s, z, linhas):           # barriga: cada emenda é um tracinho curto, ora de um lado, ora do outro
        m = np.zeros_like(z)
        for i, q in enumerate(linhas):
            a, b, c = [np.array(p[:2], float) for p in q]
            for u0, u1 in (((.12, .52),), ((.42, .85),), ((.1, .3), (.55, .9)))[i % 3]: m |= s.linha([tuple((1-t)**2*a + 2*t*(1-t)*b + t*t*c) for t in np.linspace(u0, u1, 6)])
        s.T[m & z] = np.maximum(s.T[m & z] - 1, 0)
    def escamas(s, nome, pts):          # meia-lua chapada, só onde a pele está no tom de base
        for x, y in pts:
            x, y = [int(v) for v in s.em(x, y, False)]; ok = s.id(nome) & (s.T == 2)
            q = [(x + i, y + j) for j, l in enumerate((3, 3, 2, 1)) for i in range(-l, l + 1)]
            if all(0 <= a < s.w and 0 <= b < s.h and ok[b, a] for a, b in q):
                for a, b in q: s.T[b, a] = 3
    def crista(s, nome, pts, n, h0, h1, tom=3, deita=.9, mat="preto"):  # triângulos iguais, de espaço regular
        c = curva([(q[0] * s.sx, q[1] * s.sy, *q[2:]) for q in pts], False, 30); u = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
        e = lambda t: np.array([np.interp(t * u[-1], u, c[:, 0]), np.interp(t * u[-1], u, c[:, 1])])
        for i in range(n):
            a, b = e(i / n), e((i + .95) / n); d = (b - a) / np.hypot(*(b - a)); m = np.array([d[1], -d[0]]); h = h0 + (h1 - h0) * i / max(n - 1, 1)
            s.parte(nome, mat, tom, [tuple(a - m * 3), tuple(a), tuple(b + m * h + d * h * deita * .5), tuple(b), tuple(b - m * 3)], px=True)
    def pata_lado(s, k, tip, y, a0, a1, tom=2, n=3, sp=13.5, alto=26):
        """Pata virada para a esquerda, em pixel da prova 4: tip = ponta do primeiro dedo, y = chão, a0 e a1 = tornozelo. Peito do
        pé, n dedos separados por um vinco e a garra saindo da ponta de cada um até o chão."""
        nome = "pata_" + k; s.parte(nome, "preto", tom, [(a0, y - alto), (a0 - 3, y - 19, 1), (tip + 14, y - 13, 1), (tip + 5, y - 6), (tip + 5, y), (a1 + 3, y), (a1 + 5, y - 5, 1), (a1 + 1.6, y - 14, 1), (a1, y - alto)], px=True)
        for i in range(n):
            x = tip + i * sp; d = s.risca([(x + 16, y - 10), (x + 11, y - 14.5, 1), (x + 4, y - 12.5, 1), (x + .2, y - 6.5, 1), (x + 1, y), (x + 16, y)], True)
            if i: s.T[(np.roll(d, -1, 1) | np.roll(d, -1, 0)) & ~d & s.id(nome) & s.risca([(x - 4, y - 17), (x + 8, y - 17), (x + 8, y + 1), (x - 4, y + 1)], True)] = max(tom - 2, 0)
            s.parte(nome, "preto", tom, d); s.plano(d, tom + 1, [(x - 1, y - 16), (x + 11, y - 16), (x + 9, y - 11), (x + 4, y - 9), (x - 1, y - 6)], px=True)
        s.plano(s.id(nome), max(tom - 1, 0), [(tip + (n - 1) * sp + 9, y - 2.4), (a1 + 6, y - 5), (a1 + 6, y + 1), (tip, y + 1), (tip, y - 1.6)], px=True)
        for i in range(n):
            x = tip + i * sp; s.parte("garras_" + k, "garra", 1 + tom, [(x + 5, y - 6.6), (x + .5, y - 6.6, 1), (x - 3.2, y - 3, 1), (x - 5, y + 1.6), (x + .6, y - .6, 1), (x + 5, y - 2.4)],
                              (tom, [(x + 5, y - 3.6), (x - 1, y - 2.6), (x - 5, y + 1.8), (x + 5, y + 1)]), px=True)
    def pata_frente(s, k, c, y0, w, a0, a1, tom=2, n=3, alto=30):
        """Pata vista de frente: c = meio, w = largura; dedos lado a lado, garra curta nascendo dentro da ponta do dedo."""
        nome = "pata_" + k; l = c - w / 2; q = w / n; y = y0
        s.parte(nome, "preto", tom, [(a0, y - alto), (a0 - 1, y - 23, 1), (l + 2, y - 15, 1), (l, y - 8), (l + 1, y - 3), (l + w - 1, y - 3), (l + w, y - 8), (l + w - 2, y - 15, 1), (a1 + 1, y - 23, 1), (a1, y - alto)], px=True)
        for i in range(n):
            x, y = l + i * q, y0 - 2 * abs(i - (n - 1) / 2); d = s.risca([(x, y - 9), (x + q * .3, y - 16, 1), (x + q * .7, y - 16, 1), (x + q, y - 9), (x + q, y - 2.5), (x + q * .72, y), (x + q * .28, y), (x, y - 2.5)], True); s.parte(nome, "preto", tom, d)
            s.plano(d, tom + 1, [(x, y - 17), (x + q * .74, y - 17), (x + q * .6, y - 11), (x, y - 9)], px=True)
        for i in range(1, n): s.fio(s.id(nome), 0, [(l + i * q, y - 13), (l + i * q, y + 1)], px=True)
        for i in range(n):          # garra em pixel do jogo: base de 3, afina para a ponta
            x, b = [int(v) + m for v, m in zip(s.em0(l + (i + .5) * q, y0 - 2 * abs(i - (n - 1) / 2), True), s.mg)]
            for j, (u, v) in enumerate(((0, 0), (-1, 1), (-1, 1), (-1, 1), (-1, 0), (-1, -1))):
                g = np.zeros_like(s.P, bool); g[b - 4 + j, x + u:x + v + 1] = True; s.parte("garras_" + k, "garra", 1 + tom, g); g[:, :x + 1] = False; s.T[g] = tom
    def imagem(s):
        l, k = nd.label(s.P == 0); t = nd.sum(s.P == 0, l, range(k + 1)); furo = (l > 0) & (t[l] < 8)     # furo de emenda: copia o vizinho
        i = tuple(nd.distance_transform_edt(s.P == 0, return_distances=False, return_indices=True)); s.P, s.M, s.T = [np.where(furo, v[i], v) for v in (s.P, s.M, s.T)]
        o = np.zeros((s.h, s.w, 4), np.uint8); z = s.P > 0; o[z, :3] = np.array([COR[m] for m in MAT], np.uint8)[s.M[z], s.T[z]]; o[z, 3] = 255; return o


def cresce(p, c, k=1.2): return [(c[0] + (q[0] - c[0]) * k, c[1] + (q[1] - c[1]) * k, *q[2:]) for q in p]


def gira(de, para, graus, k=1):       # campo: o ponto "de" vai para "para" e tudo gira em volta dele (graus > 0 levanta o focinho); k = tamanho
    c, z = k * np.cos(np.radians(graus)), k * np.sin(np.radians(graus)); return lambda x, y: ((x - de[0]) * c - (y - de[1]) * z + para[0], (x - de[0]) * z + (y - de[1]) * c + para[1])


def chifre(t, nome, tons, cima, baixo, couro=None):
    """Chifre liso que sai do crânio: cima e baixo = as duas beiras, da raiz à ponta. couro = tom da pele que cobre a raiz; embaixo dela, uma sombra curta."""
    a, b = curva(cima, False, 16), curva(baixo, False, 16); m = [tuple(v) for v in a * .4 + b * .6]; z = t.parte(nome, "chifre", tons[0], [tuple(v) for v in a] + [tuple(v) for v in b[-2::-1]], (tons[1], m + [tuple(v) for v in b[::-1]]))
    if couro is None: return
    k = np.array([t.sx, t.sy]); p, q = a[0] * k, b[0] * k; f = (a[8] + b[8]) / 2 * k - (p + q) / 2; f /= np.hypot(*f); l = (q - p) / np.hypot(*(q - p)); e = lambda v, x, y: tuple(v + f * x + l * y)
    y, x = np.indices(z.shape); cx, cy = [v + g for v, g in zip((t.campo or (lambda *v: v))(*(q * t.e + np.array([t.ox, t.oy]) * t.e)), t.mg)]; h = np.roll(z, (2, 1), (0, 1)) & ~z & (t.M == 0) & (t.P > 0) & (np.hypot(x - cx, y - cy) < 11); t.T[h] = 0
    t.parte("couro", "preto", couro, [e(p, 2, -2.4), (*e((p + q) / 2, 4.4, 0), 1), e(q, 2, 2.4), e(q, -3, 1.4), (*e((p + q) / 2, -3.4, 0), 1), e(p, -3, -1.4)], (max(couro - 1, 0), [e((p + q) / 2, 7, 0), e(q, 7, 4), e(q, -6, 4), e((p + q) / 2, -6, 0)]), px=True)


def cabeca_lado(t, olho=0, queixo=1, alto=1, mira=0, boca=0):
    """O rosto que manda (o da que dorme, prova 5), nas medidas da pose deitada; as outras poses giram os pontos pelo campo e
    riscam de novo no pixel final. olho: 0 fechado, 1 aberto; mira: a fenda anda para a frente (-) ou para trás (+); queixo e alto = comprimento do chifre menor e dos grandes;
    boca = graus que a mandíbula abre (0 = o desenho aprovado)."""
    sx, sy, t.sx, t.sy, pt = t.sx, t.sy, 2.85, 2.55, t.parte
    def cq(p, c, k): return [(c[0] + (x - c[0]) * k, c[1] + (y - c[1]) * k, *r) if i else (x, y, *r) for i, (x, y, *r) in enumerate(p)]
    chifre(t, "chifre_longe", (2, 1), cq([(22.4, 20), (25.4, 13.6, 1), (30, 9, 1), (37.6, 6)], (25, 22), alto), cq([(27.4, 24), (29.6, 18, 1), (32.8, 12.4, 1), (37.6, 6)], (25, 22), alto))      # nasce atrás do crânio, paralelo ao de perto
    for q in ([(15, 26), (29, 10.6), (25, 22)], [(22, 22), (36.4, 11.6) if t.campo is None else (32, 17), (33, 21)]): pt("crista_cabeca", "preto", 3, q, (1, [(16, 28), (30, 13), (38, 11), (36, 26)]))
    if boca:            # a mandíbula gira no canto; entre as duas, vão aberto na frente e a bochecha em cinza liso, sem preto, fechando em ponta no canto
        f = t.campo or (lambda *p: p); canto = (26.4, 39.8); h = [(v * k + o) * t.e for v, k, o in ((canto[0], t.sx, t.ox), (canto[1], t.sy, t.oy))]; g = gira(h, h, -boca); fora = (lambda x, y: f(*g(x, y)))
        lab = lambda p, c: [(*[v / t.e - o for v, o in zip(c((x * t.sx + t.ox) * t.e, (y * t.sy + t.oy) * t.e), (t.ox, t.oy))], *r) for x, y, *r in p]
        vol = t.campo; t.campo = None; z = pt("boca", "ventre", 1, (e := lab([(11.4, 44.4), (18, 41), (25, 38.6), canto], f)) + (i := lab([(24, 41), (18, 44), (12.4, 46.6)], fora)) + [(*[(3.6 * a + 3.6 * b + 2.8 * c) / 10 for a, b, c in zip(e[0], i[-1], e[3])], 1)], px=True)
        t.plano(z, 0, lab([(18, 40), canto], f) + lab([(18, 45)], fora), px=True)       # mais fundo perto do canto
        t.boca = [tuple((v + o) * t.e for v, o in zip(q, (t.ox, t.oy))) for q in (lab([(8, 47.8)], f)[0], lab([(9.4, 47)], fora)[0], lab([canto], f)[0])]; t.campo = fora      # beiço de cima, de baixo e o canto (de onde sai o fogo)
        pt("mandibula", "ventre", 2, [(8.8, 48.4), (9.6, 46.8), (17, 42.8), (25, 39.8), (31, 38.6), (33, 41), (28, 46), (19, 48.8), (11.4, 50.6)], (3, [(7, 48), (9.6, 46), (17, 42), (25, 39), (31, 37), (31, 40.4), (25, 42), (17.6, 45.4), (9.4, 49.4)])); t.campo = vol
    else: pt("mandibula", "ventre", 2, [(8.4, 48.8), (9.4, 46), (17, 41.6), (25, 39), (29, 41), (22, 43.4), (16.6, 46.4), (12, 50.2)], (3, [(8, 48.8), (9, 46), (17, 41.6), (25, 39), (25, 40.6), (17, 43.8), (10, 48.6)]))
    c = pt("cabeca", "preto", 2, [(8, 47.8), (6.2, 46), (6.6, 42), (9.6, 36.6), (12, 30), (17, 24.6, 1), (25, 20.4, 1), (35, 18), (35, 30), (31, 40), (25, 40.4), (16.6, 43.2)],
           (3, [(8, 47.8), (6.2, 46), (6.6, 42), (9.6, 36.6), (13, 37.6), (21, 33.6), (23, 38), (16.6, 43)]), (4, [(6.2, 45), (6.6, 42), (9.6, 36.6), (12, 37.6), (9, 43)]), (3, [(9, 36), (11, 29), (16, 23.4), (25, 19), (21, 26), (16, 31)]),
           (4, [(10.6, 35.6), (13, 32.6), (19.6, 29.6), (22, 30.4), (18, 33), (12.6, 36.4)]), (2 if boca else 1, [(23, 32), (30, 20), (37, 17), (37, 34), (32, 42), (24, 40)]))
    if olho > 0:         # a cova escura abre para baixo da arcada; dentro, a fresta verde
        b = 4.2 * olho; t.plano(c, 0, [(33, 98), (41, 91, 1), (57, 84), (57, 88 + b * .6), (49, 93 + b, 1), (39, 97 + b)], px=True)
        z = t.parte("olho", "olho", 3, [(38, 96.6), (45, 91.6, 1), (54.6, 87.6), (52.6, 88 + b * .7), (46, 92 + b, 1), (40, 95.6 + b * .6)], (2, [(36, 97 + b * .3), (54, 87.6 + b * .5), (54, 104), (38, 106)]), px=True)
        t.fio(z, 0, [(46.4 + 2.2 * mira, 84), (47.6 + 2.2 * mira, 106)], px=True)
    else: t.fio(c, 0, [(35, 97), (42, 92, 1), (55, 86)], px=True, w=2)
    t.plano(c, 0, [(20, 110), (24, 106), (24, 110), (21, 113)], px=True)
    c |= (t.P == t.nomes.index("mandibula")) & (not boca); t.fio(c, 0, [(23, 120.5), (47, 108), (72, 100)], "preto", px=True)
    chifre(t, "chifre_queixo", (3, 1), cq([(25.6, 34), (30.6, 30.4, 1), (38.4, 27.4)], (26.7, 36), queixo), cq([(27.8, 38), (32.6, 34, 1), (38.4, 27.4)], (26.7, 36), queixo), 2)
    chifre(t, "chifre_perto", (3, 1), cq([(23.6, 24.4), (26.8, 18, 1), (31.8, 13.4, 1), (39.8, 10.4)], (26, 26.6), alto), cq([(28.2, 28.8), (31, 22.8, 1), (34.4, 17, 1), (39.8, 10.4)], (26, 26.6), alto), 3); t.sx, t.sy = sx, sy


AS = lambda p: cresce(p, (57, 58))          # asa de lado, 1,2 vez
def tela_lado(margem=(6, 0, 0, 0)): return Tela(170, 107, 2.26, 2.51, (0, 30, 46, 0), margem)
def _ventre(t, z): return z & (t.M == MAT.index("ventre"))


# a pose de lado em pedaços, para as outras poses usarem as mesmas partes (margot_poses2.py)
def lado_longe(t):
    # pernas de longe: um tom abaixo, nascem de trás do peito e da barriga
    t.parte("perna_tras_longe", "preto", 1, [(56, 72), (57.5, 80, 1), (61, 86, 1), (64.6, 90, 1), (64.4, 95.5), (71.8, 95.5), (73.4, 90.5, 1), (72.6, 86, 1), (74, 80, 1), (78, 72)])
    t.pata_lado("tras_longe", 126, 249, 146, 163, 1, sp=12)
    t.parte("perna_frente_longe", "preto", 1, [(20.6, 62), (19.6, 72, 1), (17, 80, 1), (13, 86.5, 1), (11.4, 92.5), (19.6, 92.5), (22, 88, 1), (28, 82.6, 1), (36, 78), (36, 62)])
    t.pata_lado("frente_longe", 4, 249, 27, 45, 1)


def lado_cauda(t):
    barriga = lambda z: _ventre(t, z)
    cima = [(88, 58), (100, 64.5, 1), (112, 73, 1), (124, 81, 1), (136, 87.5, 1), (146, 90, 1), (153, 87.5, 1), (156, 82, 1), (153.5, 76.5, 1), (148, 73.8, 1), (142, 73.2, 1), (135, 75)]
    t.crista("crista_cauda", cima[:6], 9, 11, 7)
    z = t.parte("cauda", "preto", 2, cima + [(142, 70.8, 1), (151, 70.8, 1), (158.5, 74.5, 1), (162.5, 82, 1), (159.5, 91, 1), (150, 96.8, 1), (140, 98, 1), (128, 95.5, 1), (114, 88.5, 1), (102, 82, 1), (90, 78)])
    t.plano(z, 2, [(90, 72.5), (102, 77.5, 1), (114, 84.3, 1), (128, 91.5, 1), (140, 94.3, 1), (149, 93.3, 1), (156.5, 88.5, 1), (161, 80), (168, 84), (160, 100), (140, 104), (110, 94), (88, 84)], "ventre")
    t.mancha("cauda", 1, [(88, 56), (99, 62), (105, 72), (103, 82), (88, 80)]); t.mancha("cauda", 1, [(108, 78), (124, 86.6), (140, 92), (152, 90), (150, 97), (126, 94), (106, 82)])
    t.mancha("cauda", 1, [(153, 80), (158, 80), (166, 74), (150, 66), (130, 72), (136, 76), (148, 73.5)])
    t.faixas(barriga(z), [((95.4 + i * 7, 73 + i * 4), (94.4 + i * 7, 78 + i * 3.8), (92 + i * 7, 84 + i * 3.7)) for i in range(5)] + [((x, 90), (x - .6, 94), (x - 1.6, 99)) for x in (130, 137, 144)] + [((151, 89), (153, 94), (156, 98))])
    t.escamas("cauda", [(107, 73.6), (112, 78), (123, 84), (128.6, 87)])


def lado_tronco(t):
    barriga = lambda z: _ventre(t, z)
    z = t.parte("tronco", "preto", 2, [(54, 57), (62, 55.5, 1), (74, 55, 1), (84, 56, 1), (93, 60), (93, 74), (76, 74), (68, 78.5, 1), (56, 81)])
    t.plano(z, 2, [(56, 78), (62, 76, 1), (69, 72.6, 1), (77, 70.4), (77, 76), (68, 81), (56, 84)], "ventre"); t.faixas(barriga(z), [((64, 72), (64.6, 76), (65.6, 81)), ((69.6, 69), (70, 74), (71, 79))])
    t.mancha("tronco", 1, [(54, 73), (66, 69), (78, 65.5), (80, 76), (56, 80)]); t.escamas("tronco", [(65.6, 63), (70.6, 65)])


def lado_peito(t, depois=None):         # depois: campo aplicado por cima (dobrar o pescoço, baixar o corpo)
    barriga = lambda z: _ventre(t, z)
    # pescoço e peito: o arco do molde (prova 5), da nuca ao peito uns 12% mais curto; a base e a largura não mudam
    yb = (58 * t.sy + t.oy) * t.e; f = depois or (lambda x, y: (x, y)); t.campo = lambda x, y: f(x, max(y, yb - (yb - y) * .86))
    t.crista("crista_pescoco", [(39, 17), (46, 19, 1), (52, 24.4, 1), (56, 32, 1), (56.8, 40, 1), (54, 47)], 6, 14, 10)
    frente = [(30, 30), (33.4, 34, 1), (33.4, 39, 1), (30, 44, 1), (24.5, 50, 1), (20.6, 57.5, 1), (20.4, 65, 1), (24, 74, 1), (31, 80.5, 1), (40, 83.5)]
    z = t.parte("pescoco", "preto", 2, [(30, 18), (38, 16.4, 1), (46, 18.8, 1), (52, 24.2, 1), (56, 32, 1), (56.8, 40, 1), (54, 47, 1), (56, 51), (57, 58), (50, 84)] + frente[::-1], cai=(3, 5), livre=("perna_frente_longe", "perna_tras_longe"))
    t.plano(z, 3, frente[1:] + [(48, 84), (47.5, 79), (39, 73, 1), (35.5, 65, 1), (37.5, 55, 1), (42, 46, 1), (43.6, 38, 1), (40, 30), (32, 28)], "ventre")
    t.mancha("pescoco", 1, [(26, 10), (44, 10), (47, 26), (45, 33), (38, 34), (28, 32)]); t.mancha("pescoco", 1, [(60, 26), (54.5, 32), (55, 40), (51.5, 47), (48, 53), (47, 60), (60, 60)])
    t.mancha("pescoco", 2, [(38, 28), (45, 28), (45, 34), (38, 35.4), (30, 34), (30, 28)], "ventre")
    t.mancha("pescoco", 2, [(42, 36), (46, 38), (44, 47), (39, 56), (37, 65), (40, 73), (50, 80), (34, 88), (22, 76), (30, 74), (33, 64), (34, 55), (39, 46)], "ventre"); t.mancha("pescoco", 1, [(24, 79), (34, 77), (42, 74), (52, 80), (48, 90), (24, 86)], "ventre")
    t.faixas(barriga(z), [((31, 40), (36, 42), (45, 39.5)), ((27, 45.6), (33, 48.4), (43, 46.6)), ((22, 51.4), (29, 55), (41, 53)), ((19, 57.4), (27, 61.6), (39, 59)), ((18.6, 64), (27, 68), (38, 65)), ((20, 70.4), (28, 74.6), (40, 71)), ((24, 76), (32, 80), (43, 76))])
    t.escamas("pescoco", [(49, 33), (47.4, 37.6), (44.4, 49), (41.6, 54)])
    t.campo = None


def lado_perna_tras(t):
    # perna de trás: coxa, canela, jarrete e pata num traço só
    t.parte("perna_tras", "preto", 2, [(84, 56.6, 1), (77.5, 61.5, 1), (73.6, 69, 1), (73.4, 76.5, 1), (78, 82.4, 1), (86, 86.4, 1), (91, 90, 1), (91, 95), (99.8, 95), (102.4, 90, 1), (101, 85, 1), (96.6, 79, 1), (94.6, 71, 1), (93.4, 63, 1), (90, 58, 1)], cai=(5, 3))
    t.pata_lado("tras", 182, 256, 206, 226)
    t.mancha("perna_tras", 3, [(76, 65), (80, 59), (86, 56.6), (88, 59.6), (82.6, 63.6), (79, 68)])
    t.mancha("perna_tras", 1, [(98, 58), (91.4, 62), (91, 72), (88.6, 78), (92, 83), (96.6, 88), (96.6, 95.4), (106, 95.4), (104, 82)]); t.mancha("perna_tras", 1, [(75, 78), (81, 80.4), (88, 77), (93, 84), (85, 83.4), (78, 82.4)])
    t.escamas("perna_tras", [(82, 70), (87, 68), (84.6, 74)])


def lado_asa(t):
    A = AS
    t.parte("asa_membrana", "asa", 2, A([(68, 4), (95, 5), (120, 12), (148, 22), (158, 31), (164, 42), (167, 57), (162.5, 48, 1), (155.5, 42, 1), (147, 39, 1), (138.5, 38.4, 1), (131.5, 42, 1), (128, 49.5, 1), (129, 67), (120, 53.5, 1), (110, 48.5, 1), (98, 46.3, 1), (87.5, 49.5, 1), (79.5, 59.5), (58, 58), (62, 50), (72, 46), (80, 43), (73, 30), (69, 14)]),
            (3, A([(71, 9), (98, 47), (87, 49), (79, 62), (56, 60), (60, 50), (72, 44)])), cai=(4, 7), livre=("cauda", "crista_cauda"))
    def osso(p, a, b): t.parte("asa_dedo", "garra", 1, t.tira(A(p), a, b)); t.plano(t.id("asa_dedo"), 2, t.tira(A([(x + .2, y - .5, *r) for x, y, *r in p[:-2]]), a * .5, 1))
    osso([(70, 5), (88, 20.5, 1), (108, 39.4, 1), (121, 53.6, 1), (129.3, 68)], 5, 2)
    t.parte("asa_borda", "preto", 2, A([(64, 3.2), (70, .8, 1), (84, .9, 1), (100, 3.4, 1), (118, 8.3, 1), (134, 14.4, 1), (148, 22, 1), (158, 31, 1), (164.3, 42, 1), (168, 61), (163, 48.5, 1), (155.5, 36.8, 1), (145, 27, 1), (130, 18.7, 1), (114, 12.7, 1), (96, 8.1, 1), (80, 6, 1), (70, 6.6)]), cai=(1, 4))
    osso([(68, 4), (82, 4.6, 1), (97, 6.6, 1), (115, 11.2, 1), (131, 17.2, 1), (146, 25.6, 1), (156.4, 35.4, 1), (163.6, 47.4, 1), (168, 61)], 4, 1.6)
    t.parte("asa_polegar", "chifre", 3, A([(63, 3), (57.5, 3, 1), (53.5, 6.5, 1), (51, 12.3), (56, 9, 1), (63, 8.6)]), (1, A([(51, 13), (54, 8.4), (58, 6), (64, 5.8), (64, 12), (52, 14)])))
    t.parte("asa_braco", "preto", 2, A([(60.5, 4), (66.5, 1.8), (72, 5.5), (70.6, 14, 1), (71.6, 24, 1), (75, 33, 1), (82, 41), (82, 45.2), (72, 49, 1), (64, 53.5, 1), (59, 60), (50, 66), (43, 62), (45.5, 54.6, 1), (54, 50, 1), (63, 46, 1), (68.6, 41, 1), (70, 34, 1), (69, 24, 1), (66.2, 14, 1), (61.5, 8)]), cai=(4, 4), livre=("pescoco",))
    t.mancha("asa_braco", 1, A([(70.4, 6), (74, 6), (74, 30), (84, 42), (84, 46), (64, 55), (56, 66), (55, 60), (62, 51.5), (76, 45), (72, 36), (69.6, 24), (68.6, 12)])); t.mancha("asa_braco", 3, A([(60, 3), (66, 2), (69.4, 13), (69.4, 22), (66, 14)]))


def lado_perna_frente(t):
    # perna da frente: ombro, cotovelo, antebraço, tornozelo e pata num traço só
    t.parte("perna_frente", "preto", 2, [(47, 54.6, 1), (40, 59, 1), (37, 66.5, 1), (39.4, 74.5, 1), (43.6, 81, 1), (44.4, 88, 1), (42.6, 95), (51.4, 95), (53, 88.6, 1), (57.4, 81.6, 1), (61.4, 74.5), (59, 69, 1), (58.8, 61.6, 1), (54.6, 55.6, 1)], cai=(5, 3), livre=("asa_braco",))
    t.pata_lado("frente", 71, 256, 97.6, 117)
    t.mancha("perna_frente", 3, [(38, 65), (41, 58.6), (47, 54), (53, 55.4), (50, 60), (44, 62), (40.6, 67)])
    t.mancha("perna_frente", 1, [(60, 56), (56, 62), (56, 70), (53.6, 78), (49.4, 86), (48.8, 95.4), (56, 95.4), (64, 80), (64, 60)])
    t.escamas("perna_frente", [(45.4, 68), (50.6, 66), (48.4, 72)])


def lado():
    t = tela_lado(); lado_longe(t); lado_cauda(t); lado_tronco(t); lado_peito(t); lado_perna_tras(t); lado_asa(t); lado_perna_frente(t)
    t.campo = gira((62, 53), (52, 59), 8, .8); cabeca_lado(t, 1, .72, 1.3); t.campo = None
    return t


def esp(p): return [(92 - q[0], *q[1:]) for q in p]


def sentada(q={}):
    """q: margem; sopro = px que o peito, a cabeça e as asas sobem; cab = px que a cabeça sobe a mais; asa = (perto do ombro, na ponta) px que a asa sobe; cauda = graus de cada trecho, da base à ponta (onda); olho = 1 aberto a 0."""
    t = Tela(93, 114, 2.85, 2.55, (22, 14, 22, 4), q.get("margem", (0, 0, 0, 0))); C = 131.1; A = lambda p: cresce(p, (36, 46))
    def par(nome, mat, tom, pts, *planos, **k):    # as duas metades são espelho; a luz não
        t.parte(nome + "_e", mat, tom, pts, *planos, **k); t.parte(nome + "_d", mat, tom, esp(pts), *[(a, esp(p)) for a, p in planos], **k)
    par("asa_membrana", "asa", 2, A([(23, 11), (20, 14), (12, 38, 1), (5.5, 62, 1), (4.6, 86), (7, 74.5, 1), (11, 67.6, 1), (15.5, 65, 1), (19.3, 67, 1), (21.6, 73), (24.4, 66, 1), (28.4, 63.4, 1), (32, 66), (36, 50), (28, 44), (24, 38)]), (3, A([(22, 12), (26.4, 64), (32, 68), (38, 60), (38, 44), (26, 40)])))
    par("asa_borda", "preto", 2, A([(20, 9), (24, 10), (23, 17, 1), (16, 33, 1), (10, 48, 1), (6.4, 62, 1), (5.2, 76, 1), (5.6, 89), (2.4, 78, 1), (.6, 64, 1), (2, 50, 1), (7.4, 37, 1), (13.4, 25.6), (10.6, 22.4), (16.6, 18)]), cai=(3, 3))
    for k, f in (("_e", lambda p: p), ("_d", esp)):
        for p, a, b in (([(22, 11), (20.4, 40, 1), (20.6, 60, 1), (21.7, 73.4)], 4.4, 2), ([(22, 11), (20.4, 20, 1), (14.4, 34, 1), (8.4, 49, 1), (5, 63, 1), (4.2, 76, 1), (5.4, 88.6)], 4, 1.8)):
            t.parte("asa_dedo" + k, "garra", 1, t.tira(f(A(p)), a, b)); t.plano(t.id("asa_dedo" + k), 2, t.tira([(x - .3, *r) for x, *r in f(A(p))[:-1]], a * .4, 1))
    par("asa_braco", "preto", 2, A([(21, 9.5), (24.6, 9), (25.2, 20, 1), (26.8, 31, 1), (31, 39, 1), (40, 43), (40, 52), (30, 47.4, 1), (24.4, 42), (23.2, 30, 1), (22, 18, 1)]), cai=(3, 5), livre=("asa_dedo_e", "asa_dedo_d"))
    t.mancha("asa_braco_e", 1, A([(24, 30), (27, 42), (40, 48), (40, 56), (22, 46)])); t.mancha("asa_braco_d", 1, A([(68, 30), (65, 42), (50, 48), (50, 56), (72, 46)]))
    par("asa_polegar", "chifre", 3, A([(19.6, 10.6), (21.4, 7, 1), (27.6, 4), (26, 8, 1), (24.8, 11.6)]), (1, A([(19, 12), (22.6, 9), (27.6, 4), (27, 12)])))
    if np.any(q.get("asa", 0)): t.ondula(lambda x, y: np.interp(abs(x - 107), [22, 52, 92], [0, *q["asa"]]))
    if np.any(q.get("cauda", 0)): t.campo = onda([(x * 1.995 + 15.4, y * 1.785 + 9.8) for x, y in ((30, 90), (20, 91.5), (13, 95.5), (10.5, 100.5), (12.5, 104.5), (18.5, 107.7), (28.5, 109.1), (37, 113.4))], q["cauda"])
    # cauda
    t.crista("crista_cauda", [(8, 95), (12, 90, 1), (17, 86.5, 1), (25, 83)], 4, 9, 9)
    z = t.parte("cauda", "preto", 2, [(28, 82), (17, 86.5, 1), (9.5, 93, 1), (6.2, 100, 1), (8.6, 106, 1), (16, 109.8, 1), (27, 110.4, 1), (37, 113.4), (30, 107.6, 1), (20.5, 105.6, 1), (15, 102, 1), (15.6, 98.6, 1), (22, 97, 1), (32, 98)])
    t.plano(z, 2, [(4, 101), (8.4, 101.4), (10.6, 104.6, 1), (17, 107.8, 1), (27, 108.6, 1), (37, 113.4), (20, 116), (4, 110)], "ventre")
    t.mancha("cauda", 1, [(26, 82), (23, 88), (17, 93), (13, 99), (15, 104), (24, 107), (24, 104), (17, 99), (34, 100), (34, 82)])
    t.faixas(z & (t.M == MAT.index("ventre")), [((8.6, 101), (7, 103), (4.6, 104)), ((11, 104), (9.6, 106), (8, 109))] + [((x, 105), (x - .4, 108), (x - 1, 113)) for x in (15, 20, 25)]); t.escamas("cauda", [(15, 91.4), (11.4, 96.4)])
    t.campo = None
    # quadril, coxas dobradas e pés de trás
    t.parte("quadril", "preto", 1, [(33, 58), (29, 67), (27, 80), (28, 99), (64, 99), (65, 80), (63, 67), (59, 58)])
    c = [(31, 67.4, 1), (26.4, 70, 1), (23.2, 77, 1), (22.8, 85, 1), (24.4, 89, 1), (25.4, 95), (32.4, 95), (35, 90, 1), (39, 85), (39, 76), (36, 69.6, 1)]
    for k, f, x in (("e", lambda p: p, 79), ("d", esp, 2 * C - 79)):
        t.parte("perna_tras_" + k, "preto", 2, f(c), cai=(3, 2) if k == "e" else None); a = [q[0] * 2.85 for q in f([(25.2, 0), (32.8, 0)])]; t.pata_frente("tras_" + k, x, 256, 33, min(a), max(a))
    t.mancha("perna_tras_e", 3, [(23, 78), (26, 70), (32, 67), (33, 70.4), (28, 74), (25.4, 80)]); t.mancha("perna_tras_e", 1, [(40, 68), (34.6, 73), (34.6, 84), (31, 89), (26, 89.6), (31, 93), (32, 97), (40, 97)]); t.escamas("perna_tras_e", [(30, 79), (27.4, 84)])
    t.mancha("perna_tras_d", 3, [(56, 71), (60, 66), (66, 69), (64, 72.4), (58, 74)]); t.mancha("perna_tras_d", 1, [(72, 72), (66.6, 78), (66, 86), (62, 90), (59, 91.4), (63, 93), (64, 97), (72, 97)]); t.escamas("perna_tras_d", [(63, 78), (61, 83)])
    # pescoço e peito
    for f in (lambda p: p, esp):
        for a, b, c2 in (((40, 28), (33.8, 32.4), (40, 33.6)), ((40, 33.4), (33, 38), (39, 39.4))): t.parte("crista_pescoco", "preto", 2, f([a, b, c2]))
    z = t.parte("pescoco", "preto", 2, [(38.2, 26), (37.8, 33, 1), (36.2, 39.6, 1), (32.6, 45, 1), (30, 50), (41, 62), (43.4, 80), (44.6, 98), (47.4, 98), (48.6, 80), (51, 62), (62, 50), (59.4, 45, 1), (55.8, 39.6, 1), (54.2, 33, 1), (53.8, 26)], cai=(3, 4))
    t.plano(z, 3, [(41, 28), (51, 28), (51.4, 42, 1), (51.6, 56, 1), (50, 68, 1), (48, 84, 1), (46, 94), (44, 84, 1), (42, 68, 1), (40.4, 56, 1), (40.6, 42, 1)], "ventre")
    t.mancha("pescoco", 1, [(36, 26), (58, 26), (58, 39), (56, 44), (62, 52), (50, 56), (51.6, 36), (36, 34.6)]); t.mancha("pescoco", 2, [(48.6, 30), (48.4, 58), (46, 68), (38, 71), (38, 98), (54, 98), (54, 30)], "ventre"); t.mancha("pescoco", 1, [(38, 80), (46, 79), (54, 76), (54, 98), (38, 98)], "ventre")
    t.faixas(z & (t.M == MAT.index("ventre")), [((39.6, a), (46, a + 3), (52.4, a)) for a in [43 + i * 4.6 for i in range(9)]]); t.mancha("pescoco", 1, [(38, 28), (54, 28), (54, 40), (46, 42.6), (38, 40)], "ventre")     # sombra do queixo
    # pernas da frente, um traço só do ombro à pata
    p = [(38.6, 44), (34.6, 48.6, 1), (32.4, 56, 1), (33.4, 65, 1), (36.4, 75, 1), (37.6, 85, 1), (37, 94.6), (43.6, 94.6), (44.6, 86, 1), (43.8, 76, 1), (41.8, 63, 1), (41.4, 50, 1)]
    for k, f, x in (("e", lambda p: p, 108.6), ("d", esp, 2 * C - 108.6)):
        t.parte("perna_frente_" + k, "preto", 2, f(p), cai=(4, 3), livre=("asa_braco_e", "asa_braco_d", "perna_frente_e", "pata_frente_e")); a = [q[0] * 2.85 for q in f([(37, 0), (43.6, 0)])]; t.pata_frente("frente_" + k, x, 265, 34, min(a), max(a))
    t.mancha("perna_frente_e", 3, [(32, 56), (34, 49), (39, 44), (40, 49), (36.6, 52), (35, 58)]); t.mancha("perna_frente_e", 1, [(44, 50), (40, 54), (39.8, 66), (41.4, 76), (42.4, 95.4), (47, 95.4), (47, 60)]); t.escamas("perna_frente_e", [(36.6, 60), (38, 66)])
    t.mancha("perna_frente_d", 3, [(52, 52), (53, 44), (57, 47), (58.6, 51), (55, 52.6), (52.6, 57)]); t.mancha("perna_frente_d", 1, [(62, 52), (58, 58), (56, 68), (53.2, 78), (51.8, 95.4), (56, 95.4), (62, 70)]); t.escamas("perna_frente_d", [(54.6, 60), (53, 66)])
    if q.get("sopro"): t.ondula(lambda x, y: q["sopro"] * (1 - liso(y, 92, 168)))
    cabeca_frente(t, 107, -int(q.get("cab", 0)), q.get("olho", 1))
    return t


TOM = {**{k: ("cabeca", "preto", int(k)) for k in "01234"}, "6": ("mandibula", "ventre", 2), "7": ("mandibula", "ventre", 3), "b": ("chifre", "chifre", 1), "d": ("chifre", "chifre", 3), **{k: ("olho", "olho", i + 1) for i, k in enumerate("FGH")}}


def cabeca_frente(t, cx, y0, olho=1):
    """O rosto que o usuário desenhou (margot_rosto.py), pixel por pixel: cx = coluna do meio, y0 = linha da ponta dos chifres."""
    n = len(ROSTO[0]) - 1; olhos = [j for j, l in enumerate(ROSTO) if "G" in l]; fecha = olhos[0] + round((1 - olho) * len(olhos))
    for j, l in enumerate(ROSTO):
        for i, k in enumerate(l):
            for x, lado in ((cx - n + i, "_e"), (cx + n - i, "_d")):
                if k == ".": continue
                nome, mat, tom = TOM["3" if j < fecha and j in olhos and (k in "FGH" or i == 19) else k]
                if lado == "_d" and j >= 50 and i >= 18 and k == "4": tom = 2          # a luz vem da esquerda: focinho partido no meio
                nome += {"chifre": ("_alto" if j < 36 else "_baixo") + lado, "olho": lado}.get(nome, "")
                if nome not in t.nomes: t.nomes.append(nome)
                p = y0 + j + t.mg[1], x + t.mg[0]; t.P[p], t.M[p], t.T[p] = t.nomes.index(nome), MAT.index(mat), tom


def liso(v, a, b): u = np.clip((v - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)


def onda(eixo, graus, ate=1):
    """Campo da cauda: eixo = linha central da cauda parada, da base à ponta (pixel do jogo, vira curva de muitos pontos); graus = quanto cada
    trecho gira (base ... ponta, positivo = relógio). A linha nova é somada passo a passo, então o comprimento não muda; cada ponto do
    desenho guarda a distância até a linha, então grossura, espinhos e faixa clara acompanham. Antes da base nada mexe.
    ate = só procura a linha até essa fração (os espinhos do meio ficam perto da ponta enrolada e não podem seguir a ponta)."""
    c = curva([(x, y, 1) for x, y in eixo], False, 24); u = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; s = np.arange(0, u[-1], .5); c = np.stack([np.interp(s, u, c[:, i]) for i in (0, 1)], 1)
    d = np.gradient(c, axis=0); d /= np.hypot(*d.T)[:, None]; k = np.linspace(0, s[-1], len(graus)); a = np.interp(s, k, graus); a = np.radians(np.convolve(np.pad(a, 12, "edge"), np.ones(25) / 25, "valid")); a -= a[0] * np.exp(-s / 6)
    e = np.stack([d[:, 0] * np.cos(a) - d[:, 1] * np.sin(a), d[:, 0] * np.sin(a) + d[:, 1] * np.cos(a)], 1); z = np.vstack([c[:1], c[:1] + np.cumsum((e[1:] + e[:-1]) / 4, 0)]) + 0.
    m = int(len(c) * ate)
    def f(x, y):
        i = int(((c[:m] - (x, y)) ** 2).sum(1).argmin()); q = np.array([x, y]) - c[i]
        if i == 0: return x, y
        t, n = q @ d[i], q[1] * d[i][0] - q[0] * d[i][1]; return z[i][0] + t * e[i][0] - n * e[i][1], z[i][1] + t * e[i][1] + n * e[i][0]
    return f


DOBRADO = [(74, 90), (89, 75, 1), (97, 53, 1), (89, 34, 1), (74, 30, 1), (62, 46)]        # linha do pescoço, do peito à nuca (pixel do jogo): dormindo
ERGUIDO = [(78, 92), (70, 68, 1), (75, 43, 1), (79, 20, 1), (72, 3, 1), (54, -3)]         # e de cabeça alta (só a forma: o comprimento é o de DOBRADO)
NP = 160


def rumo(p):                          # comprimento e o rumo de cada um dos NP passos iguais da linha
    c = curva(p, False, 40); u = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; s = np.linspace(0, u[-1], NP + 1); d = np.diff(np.stack([np.interp(s, u, c[:, i]) for i in (0, 1)], 1), axis=0); return u[-1], np.unwrap(np.arctan2(d[:, 1], d[:, 0]))


def linha_pescoco(k, verga=0):
    """O pescoço é um só: k = 0 dobrado a 1 erguido. Os passos têm sempre o mesmo tamanho e só o rumo muda, da base para a nuca, então
    ele desdobra sem crescer. verga = graus a mais na ponta (baixa o focinho). A nuca é o último ponto, e leva a cabeça."""
    L, a = rumo(DOBRADO); _, b = rumo(ERGUIDO); u = (np.arange(NP) + .5) / NP; q = k + .18 * np.sin(np.pi * np.clip(k, 0, 1)) * (1 - 2 * u); t = a + (b - a) * q - np.radians(verga) * liso(u, .35, 1)
    return np.array(DOBRADO[0][:2]) + np.r_[[(0, 0)], np.cumsum(np.stack([np.cos(t), np.sin(t)], 1), 0)] * L / NP


def pescoco(t, k, c):
    """Pinta o pescoço em volta da linha c: cada pixel sabe em que altura (u) e de que lado (v, 1 = garganta) está."""
    y, x = np.indices(t.P.shape) + .5; x, y = x - t.mg[0], y - t.mg[1]; perto = (x > c[:, 0].min() - 24) & (x < c[:, 0].max() + 24) & (y > c[:, 1].min() - 24) & (y < c[:, 1].max() + 24)
    d = np.gradient(c, axis=0); d /= np.hypot(*d.T)[:, None]; n = np.stack([d[:, 1], -d[:, 0]], 1); u = np.linspace(0, 1, len(c)); w = np.interp(u, [0, .25, .5, .8, 1], [22, 21, 16, 14, 15])
    X, Y = x[perto], y[perto]; i = ((X[:, None] - c[:, 0]) ** 2 + (Y[:, None] - c[:, 1]) ** 2).argmin(1); U, Vv = np.zeros(t.P.shape), np.full(t.P.shape, 9.)
    dx, dy = X - c[i, 0], Y - c[i, 1]; U[perto] = u[i]; Vv[perto] = np.hypot(dx, dy) * np.sign(dx * n[i, 0] + dy * n[i, 1]) / w[i]
    un = lambda p: [(x / t.e - t.ox, y / t.e - t.oy, *r) for x, y, *r in p]; p = lambda j, v: tuple(c[j] + n[j] * w[j] * v); N = NP
    alto = float(liso(k, .02, .45))
    for j in range(4 if alto else 0):            # crista da nuca; dobrada, fica deitada atrás dos chifres e da asa
        i0, i1 = int(N * (.62 + j * .09)), int(N * (.7 + j * .09)); m = c[i0] - n[i0] * (w[i0] - 3 + 11 * alto) - d[i0] * 4
        t.parte("crista_pescoco", "preto", 3, un([p(i0, -.7), tuple(m), p(i1, -.7)]), px=True)
    z = t.parte("pescoco", "preto", 2, (np.abs(Vv) <= 1) & (y < 88), cai=(3, 4)); t.plano(z, 1, Vv < -.45); g = Vv > .12 + (.2 + .75 * liso(U, .3, .62)) * (1 - liso(k, 0, .75))      # dobrado, a garganta se fecha na dobra e só a ponta de baixo aparece
    t.plano(z, 2, g, "ventre"); luz = .3 + .42 * liso(k, .1, 1)      # a luz desce pela garganta conforme ela abre; perto do queixo, sombra
    t.plano(z, 3, g & (Vv > .42) & (U > .3) & (U < luz)); t.plano(z, 1, g & (U > .74 - .3 * (1 - liso(k, 0, .8))))
    q = z & (t.M == MAT.index("ventre"))
    for j, i in enumerate(range(int(N * .16), int(N * (.5 + .36 * liso(k, 0, .8))), 8)): a, b = ((.95, .5), (.6, .2), (.95, .7))[j % 3]; m = t.linha(un([p(i, a), p(i, b)]), True) & q; t.T[m] = np.maximum(t.T[m] - 1, 0)
    t.escamas("pescoco", [((x / t.e - t.ox) / t.sx, (y / t.e - t.oy) / t.sy) for x, y in (p(int(N * v), -.16) for v in (.38, .54, .7))])


def asa_recolhida(t):
    t.parte("asa_membrana", "asa", 2, [(42, 9), (62, 5), (80, 7), (90, 13), (96, 24), (98.6, 38), (95, 32, 1), (88, 27, 1), (79, 24.6), (70, 20.6, 1), (58, 15, 1), (47, 11.6)], (3, [(44, 11), (62, 12), (76, 17), (84, 27), (60, 18)]), cai=(1, 6))
    def osso(p, a, b): t.parte("asa_dedo", "garra", 1, t.tira(p, a, b)); t.plano(t.id("asa_dedo"), 2, t.tira([(x, y - .4, *r) for x, y, *r in p[:-1]], a * .45, 1))
    osso([(44, 9.4), (62, 11.6, 1), (77, 17.4, 1), (89, 25, 1), (98.4, 37.6)], 3.6, 1.8)
    for j in ([(41, 5), (50, -.2), (47, 4.4)], [(56, 4), (64, 1), (62, 4.4)], [(71, 4.6), (80, 2.4), (77, 6)]): t.parte("crista_asa", "preto", 3, j)
    t.parte("asa_borda", "preto", 2, [(32.6, 12.4), (35.6, 7, 1), (42, 4.2, 1), (56, 3, 1), (70, 3.6, 1), (80, 5.8, 1), (87.4, 10.4, 1), (93, 17, 1), (97.4, 26), (91, 19.6, 1), (84, 13.6, 1), (77, 10, 1), (62, 7.8, 1), (50, 8.8, 1), (41, 11.4)], cai=(1, 3))
    osso([(38, 8.6), (50, 6.6, 1), (62, 6, 1), (77, 8, 1), (85, 11.6, 1), (92, 18.2, 1), (97.2, 25.6)], 3, 1.6); t.mancha("asa_borda", 3, [(33, 11), (35, 6), (42, 3.4), (48, 3.4), (42, 6.4), (36, 9.6)])


def dormindo(q={}):
    """q: margem; sopro = px que o dorso sobe; cauda = graus de cada trecho, da base à ponta (onda); gir = graus a mais da cabeça; verga = o pescoço baixa a ponta; ergue = 0 deitada a 1 de cabeça alta; cab = (x, y) a mais da cabeça; olho; mira; asa = função que risca outra asa."""
    t = Tela(106, 60, 2.85, 2.55, (0, 0, 0, 14), q.get("margem", (0, 0, 0, 0))); k = q.get("ergue", 0); sopro = q.get("sopro", 0); cx, cy = q.get("cab", (0, 0)); gir, rabo = q.get("gir", 0), np.any(q.get("cauda", 0))
    c = linha_pescoco(k, q.get("verga", 0)); solta = k or cx or cy or gir or q.get("verga")
    cab = gira(linha_pescoco(0)[-1], c[-1] + (cx, cy), 16 * k + gir) if solta else None
    t.parte("perna_frente_longe", "preto", 1, [(12, 47.6), (13, 45), (17, 44, 1), (24, 42.6, 1), (32, 38), (34, 50), (20, 52.4), (15, 50)])       # antebraço que o queixo escondia
    t.pata_lado("frente_longe", 19, 134, 38, 56, 1, alto=16)
    # cauda
    def cauda():
        z = t.parte("cauda", "preto", 2, [(78, 22), (90, 28.6, 1), (97.2, 35, 1), (99.6, 42, 1), (97, 50, 1), (90, 54.5, 1), (80, 57.8, 1), (66, 58.8, 1), (54, 59.6, 1), (44, 61.4, 1), (35, 64.6), (42, 58.6, 1), (53, 54, 1), (66, 50, 1), (80, 49.6, 1), (90, 47, 1), (92, 42, 1), (88, 36), (78, 34)])
        t.plano(z, 2, [(101, 41), (97, 41.6), (94.4, 47, 1), (88.6, 51.6, 1), (80, 54.6, 1), (66, 55.8, 1), (54, 57, 1), (44, 60), (35, 64.6), (46, 68), (101, 68)], "ventre")
        t.mancha("cauda", 1, [(84, 26), (90, 34), (93, 42), (91, 49), (76, 52), (76, 46), (84, 40)])
        t.faixas(z & (t.M == MAT.index("ventre")), [((x, 52), (x - .4, 57), (x - 1, 61)) for x in (58, 64, 70, 76, 82, 88)] + [((93, 47), (95, 50), (98, 53))]); t.escamas("cauda", [(95, 37.4)])
    if rabo: t.campo = onda([(191, 66), (190, 78), (185, 88), (175, 93), (160, 95.7), (132, 97), (108, 101.5), (88, 107), (70, 115.3)], q["cauda"])
    cauda(); cc, t.campo = t.campo, None
    # tronco
    t.parte("tronco", "preto", 2, [(46, 12), (70, 15), (88, 24), (96.4, 34), (94, 44), (88, 49), (48, 49), (46, 42)], cai=(3, 4))
    t.mancha("tronco", 3, [(57, 15), (66, 15), (72, 18), (66, 22), (60, 21)]); t.mancha("tronco", 1, [(46, 45), (94, 43), (94, 52), (44, 52)]); t.escamas("tronco", [(62.6, 27), (61.4, 32.6), (62, 38)])
    v = min(k * 1.6, 1); p = lambda x, y, u, w, *r: (x + (u - x) * v, y + (w - y) * v, *r)          # o peito se recolhe quando a cabeça sai
    t.parte("pescoco", "preto", 2, [p(29, 15, 38, 15), (38, 10.6, 1), (48, 10), (53, 18), (50, 30), (50, 46), (34, 50), p(20, 50, 28, 50), p(18, 42, 27, 45), p(26, 38, 31, 38)])
    t.mancha("pescoco", 1, [(44, 24), (41, 32), (36, 38), (26, 42), (20, 50), (50, 50), (52, 22)])
    pescoco(t, k, c)
    # perna de trás: coxa dobrada, o joelho à frente e o pé estendido no chão, um contorno só
    t.parte("perna_tras", "preto", 2, [(75, 22.6, 1), (68.4, 26, 1), (64, 33, 1), (63.4, 39.4, 1), (65, 43.4), (62, 45), (62, 50.6), (84, 50.6, 1), (89, 47, 1), (89, 40, 1), (86, 31, 1), (81, 24.6, 1)], cai=(4, 3), livre=("cauda",))
    t.mancha("perna_tras", 3, [(65, 33), (69, 26), (75, 22), (79, 24), (74, 27.6), (69, 32)]); t.escamas("perna_tras", [(72, 33.6), (77.4, 34.6), (74, 38.6)])
    t.mancha("perna_tras", 1, [(83, 25), (83.6, 36), (80, 41), (72, 43.6), (64, 42), (64, 45.4), (76, 46.4), (84, 44.4), (90, 48), (92, 30)])
    t.pata_lado("tras", 163, 131, 188, 203, alto=17)
    # braço dobrado: ombro, cotovelo no chão atrás, antebraço para a frente e a pata sob o queixo
    braco = [(48, 11), (57, 13), (60.6, 19, 1), (58.4, 26, 1), (55, 32, 1), (55.6, 39, 1), (57.6, 46, 1), (54, 53, 1), (47, 55.2), (28, 55.2), (28, 48.4), (36, 45.4, 1), (43.4, 42.6, 1), (43.6, 36.6, 1), (44, 30, 1), (47.6, 23, 1), (48, 17, 1)]; t.parte("perna_frente", "preto", 2, braco, cai=(-3, 1)); t.parte("perna_frente", "preto", 2, braco, cai=(4, 3), livre=("cauda", "pescoco"))      # vinco escuro entre o pescoço e o braço
    t.mancha("perna_frente", 3, [(45, 29), (48.4, 22), (50, 17), (55, 17), (53, 23), (48.4, 28)]); t.mancha("perna_frente", 3, [(45, 37), (47, 37), (47.4, 43), (42, 46.6), (34, 48), (36, 45), (44, 42)]); t.escamas("perna_frente", [(50.4, 32), (50.4, 38)])
    t.mancha("perna_frente", 1, [(62, 20), (56.6, 24), (53, 31), (53.4, 39), (55, 45), (50, 50.6), (34, 52), (26, 53), (26, 58), (62, 58)])
    t.pata_lado("frente", 49, 141, 74, 90, alto=18)
    # asa recolhida
    if q.get("asa"): q["asa"](t)
    else: asa_recolhida(t)
    if sopro: t.ondula(lambda x, y: sopro * (1 - liso(y, 40, 92)) * liso(x, 34 + 56 * min(k, 1), 84 + 40 * min(k, 1)) * (1 - liso(x, 160, 207)))
    if cc:          # a ponta erguida passa à frente das patas, com luz no dorso e sombra no corpo
        t.campo = cc; t.so = np.indices(t.P.shape)[1] < 118 + t.mg[0]; cauda(); z = t.id("cauda") & t.so; t.so = None
        if max(q["cauda"]) > 9: luz = z & ~np.roll(z, 2, 0) & (t.M == 0) & (np.roll(t.P, 4, 0) > 0); escuro = (np.roll(z, 3, 0) | np.roll(z, 2, 0)) & ~z & (t.P > 0) & (t.M == 0); t.T[luz] = 3; t.T[escuro] = 0
    t.campo = cab; cabeca_lado(t, q.get("olho", 0), mira=q.get("mira", 0)); t.campo = None
    return t


POSES = {"lado": lado, "sentada": sentada, "dormindo": dormindo}
if __name__ == "__main__":
    import margot_molde as M
    M.prancha(sys.argv[2], sys.modules[__name__])
