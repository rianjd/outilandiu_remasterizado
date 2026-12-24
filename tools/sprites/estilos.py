"""Estilos da peça que define cada povo (chifre, brânquia, galhada, asa...), em camada
separada do corpo. PECAS é a tabela: que funções do corpo são a peça (sai) e as opções dela;
a 1ª opção é a da folha de hoje. O resto do arquivo é o desenho de cada opção.
A camada é o que muda no boneco pronto quando a peça entra, como o cabelo do humano; no jogo
ela é um traço com "peca" em data/world/especies.json (Aparencia.pecas).
Uso: python tools/sprites/estilos.py <saída> [povo ...]   só a prévia (povo: as medidas; ferano: a folha dos
animais dele); nada é gravado no jogo"""
import colorsys
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi as C  # noqa: E402
from chibi import _lerp, _norm, add, feather, leaf, mul, placa, shard, swing  # noqa: E402

LARGO = 1.5      # as peças chapadas passam disto da medida em raios: são vistas de frente, sem perspectiva


# ─── Ferramentas: pontos em raios da cabeça (x para o lado, y para cima, z para a frente) ───

def cab(rig):
    return rig.o["head_r"], rig.head_c[1], rig.o["pal"], rig.o.get("peca", 1.0)


def pt(rig, p, raiz=None):
    """Ponto da cabeça; com raiz, a distância até ela cresce com o tamanho da peça."""
    r, hy, _, k = cab(rig)
    if raiz:
        p = tuple(a + (b - a) * k for a, b in zip(raiz, p))
    return (p[0] * r, hy + p[1] * r, p[2] * r)


def suave(pts, n=3):
    """Curva que passa pelos pontos (Catmull-Rom)."""
    q = [pts[0], *pts, pts[-1]]
    out = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        for i in range(n):
            t = i / n
            out.append(tuple(0.5 * (2 * v1 + (v2 - v0) * t + (2 * v0 - 5 * v1 + 4 * v2 - v3) * t * t + (3 * v1 - v0 - 3 * v2 + v3) * t ** 3)
                             for v0, v1, v2, v3 in zip(a, b, c, d)))
    return out + [pts[-1]]


def tubo(rig, pose, pts, raios, cor, grupo, off=0.22, solto=0.0, **kw):
    """Tubo curvo preso na cabeça pelo 1º ponto; solto = quanto a ponta se atrasa do corpo."""
    n = len(pts)
    curva = suave([pt(rig, p, pts[0]) for p in pts])
    rad = [raios[0] + (raios[1] - raios[0]) * 2 * t if t < 0.5 else raios[1] + (raios[2] - raios[1]) * (2 * t - 1) for t in (i / (len(curva) - 1) for i in range(len(curva)))]
    if solto:
        sw = swing(rig, pose, 0.06, solto)
        curva = [add(p, mul(sw, i / (3 * n - 3))) for i, p in enumerate(curva)]
    for sh, a, b in zip(rig.tube(curva, rad, cor, group=grupo, **kw), curva, curva[1:]):
        rig.on_head(sh, _lerp(a, b, 0.5), off)


def par(rig, pose, pts, raios, cor, grupo, **kw):
    for s in (-1, 1):
        tubo(rig, pose, [(s * x, y, z) for x, y, z in pts], raios, cor, "%s%d" % (grupo, s), **kw)


def chapa(rig, pts, cor, grupo, off=0.12, raiz=None, sw=(0, 0, 0), peso=lambda p: 0.0):
    """Polígono chapado na cabeça."""
    return rig.poly([add(pt(rig, p, raiz), mul(sw, peso(p))) for p in pts], (cor, cor), head_off=off, group=grupo, shade=False)


def raio(rig, a, b, cor, grupo, r=0.34, off=0.13):
    rig.capsule(pt(rig, a), pt(rig, b), r, (cor, cor), head_off=off, group=grupo, shade=False)


def junto(*fns):
    """Várias funções como uma peça só."""
    def fn(rig, pose):
        for f in fns:
            f(rig, pose)
    return fn


def polar(graus, d, z=0.0):
    """Ponto a d raios do centro da cabeça; 0 grau = para cima."""
    t = math.radians(graus)
    return (math.sin(t) * d, math.cos(t) * d, z)


# ─── Fada: asas (grupo "wing": o cabelo passa por cima) ───

def asas_fada(lobos, cor, borda, enfeite=None):
    """lobos = [(contorno, raiz)] em unidades, à direita; asa inteira na cor, borda por baixo."""
    def fn(rig, pose):
        flap, st = pose.get("flap", 0.0), rig.o["fstage"]
        lag = pose.get("flap_prev", flap) - flap
        wb = -3.0 if rig.facing_cam((0, 0, 1)) > 0.2 else 0.0
        k = (1.1, 1.4, 1.75)[st - 1]
        c, b = cor(rig.o["pal"]), borda(rig.o["pal"])
        for s in (-1, 1):
            raiz = (s * 0.7, rig.o["shoulder"][1] + 0.6, -1.6)

            def at(u, v):
                a = math.radians(10 + flap + lag * 0.8 * min(1.0, u / 8.0))
                return add(raiz, mul((s * math.cos(a), 0.0, -math.sin(a)), u * k), (0, v * k, 0))
            xs = [rig.P(at(u, v))[0] for pts in lobos for u, v in pts]
            if max(xs) - min(xs) < 3.0:                        # de perfil a asa vira um fio
                continue
            for i, pts in enumerate(lobos):
                m = tuple(sum(v) / len(pts) for v in zip(*pts))
                fora = rig.poly([at(u, v) for u, v in pts], (b, b), bias=-0.62 + wb - 0.04 * i, group="wing%d" % s, shade=False)
                rig.poly([at(m[0] + (u - m[0]) * 0.76, m[1] + (v - m[1]) * 0.76) for u, v in pts], (c[i % len(c)],) * 2, group="wing%d" % s, shade=False).depth = fora.depth + 0.02
            for tipo, p, q, tom in (enfeite(rig.o["pal"]) if enfeite else ()):
                if tipo == "olho":
                    rig.ellipsoid(at(*p), (q, q, q), (tom, tom), bias=-0.4 + wb, group="wing%d" % s, shade=False)
                else:
                    rig.capsule(at(*p), at(*q), 0.3, (tom, tom), bias=-0.45 + wb, group="wing%d" % s, shade=False)
    return fn


PENA = C.FAIRY_FEATHER
AZUL = [c[:3] for c in C.FAIRY_WING[2]]
BORBOLETA = [((0.4, 0.4), (1.6, 4.4), (4.4, 7.4), (7.4, 7.0), (8.0, 4.4), (6.2, 1.6), (3.0, 0.0)), ((0.6, -0.2), (3.8, -0.2), (6.0, -1.6), (6.0, -4.0), (4.0, -5.4), (2.0, -3.4))]
MARIPOSA = [((0.4, 1.0), (3.4, 3.2), (7.4, 3.0), (8.8, 0.8), (7.2, -0.6), (3.4, -0.8)), ((0.4, 0.2), (4.6, -0.2), (6.4, -2.4), (5.6, -5.2), (4.2, -8.6), (3.0, -4.6), (1.4, -2.4))]
FOLHAS = [((0.4, 0.8), (1.4, 4.0), (4.6, 7.2), (9.0, 9.4), (8.0, 5.0), (5.0, 1.6)), ((0.4, -0.2), (3.4, 0.6), (6.6, -0.6), (9.2, -3.6), (5.6, -4.0), (2.4, -2.4))]
borboleta = asas_fada(BORBOLETA, lambda p: (AZUL[0], AZUL[2]), lambda p: C.FAIRY_CLOTH[1][1],
                      lambda p: (("olho", (5.6, 5.0), 1.1, PENA[0]), ("olho", (4.4, -2.9), 0.9, PENA[0])))
mariposa = asas_fada(MARIPOSA, lambda p: (PENA[0], PENA[1]), lambda p: PENA[1],
                     lambda p: (("olho", (6.0, 1.3), 1.0, p["hair"][1]), ("olho", (4.4, -3.0), 0.9, p["hair"][1])))
folha_asa = asas_fada(FOLHAS, lambda p: (C.FAIRY_CLOTH[1][0], C.FAIRY_CLOTH[1][2]), lambda p: C.FAIRY_CLOTH[1][1],
                      lambda p: (("veio", (1.2, 1.6), (7.4, 7.8), C.FAIRY_CLOTH[1][1]), ("veio", (1.4, -0.6), (7.4, -2.8), C.FAIRY_CLOTH[1][1])))


# ─── Draco: chifre em todo estágio e, do 2º em diante, a asa ───

def draco_estilo(chifre, corte):
    def fn(rig, pose):
        chifre(rig, pose)
        if "evo" in rig.o:
            C.draco_asas(rig, pose, corte)
    return fn


def _cresce(rig):
    return (1.0, 1.25, 1.5)[rig.o.get("evo", {}).get("horn_ext", 0)]


def carneiro(rig, pose):
    k, cor = 0.85 + 0.15 * _cresce(rig), rig.o["pal"]["horn"]
    par(rig, pose, [(0.4, 0.78, 0.0), (0.85, 1.2 * k, -0.25), (1.35 * k, 0.95, -0.3), (1.5 * k, 0.3, 0.0), (1.2 * k, -0.12, 0.3), (0.98 * k, 0.22, 0.4)], (1.3, 1.15, 0.55), cor, "horn", off=0.24)


def lanca(rig, pose):
    k, cor = _cresce(rig), rig.o["pal"]["horn"]
    par(rig, pose, [(0.36, 0.78, 0.1), (0.5, 0.8 + 0.75 * k, -0.35), (0.72, 0.8 + 1.4 * k, -0.95)], (1.05, 0.8, 0.4), cor, "horn", off=0.22)


def coroa_espinhos(rig, pose):
    k, cor = 0.75 + 0.25 * _cresce(rig), rig.o["pal"]["horn"]
    for i, (g, L) in enumerate(((0, 0.78), (-32, 0.66), (32, 0.66), (-64, 0.6), (64, 0.6))):
        tubo(rig, pose, [polar(g, 0.86, -0.05), polar(g, 0.86 + 0.5 * L * k, -0.12), polar(g, 0.86 + L * k, -0.3)], (1.15, 0.85, 0.35), cor, "horn%d" % i, off=0.22)


ASA_LARGA = ((4.4, 5.4), ((10.6, 8.6), (13.4, 1.6), (9.4, -5.4)), ((11.0, 4.4), (10.2, -1.9), (5.2, -4.0)))
ASA_LAMINA = ((5.6, 5.8), ((15.5, 10.0), (10.0, 1.6), (5.6, -2.2)), ((9.4, 4.8), (6.4, 1.0), (3.0, -0.6)))
ASA_RASGADA = ((5.0, 3.6), ((11.5, 7.8), (13.0, -0.6), (9.0, -6.6)), ((6.8, 2.2), (6.6, -1.0), (3.4, -1.2)))


# ─── Ribeirino: brânquias ───

def branquia_leque(rig, pose):
    pal, sw = rig.o["pal"], swing(rig, pose, 0.06, 1.0)
    for s in (-1, 1):
        raiz = (s * 0.84, 0.0, -0.2)
        pontas = [(s * x, y, -0.35) for x, y in ((1.35, 1.3), (1.95, 0.8), (2.15, 0.05), (1.8, -0.7))]
        dobras = [_lerp(_lerp(a, b, 0.5), raiz, 0.14) for a, b in zip(pontas, pontas[1:])]
        g, peso = "gill%d" % s, lambda p: abs(p[0]) - 0.8
        aba = chapa(rig, [(s * 0.7, 0.62, -0.2), pontas[0], dobras[0], pontas[1], dobras[1], pontas[2], dobras[2], pontas[3], (s * 0.8, -0.5, -0.2)], pal["gill"][0], g, -0.1, raiz, sw, peso)
        for p in dobras:
            rig.capsule(pt(rig, raiz), add(pt(rig, _lerp(raiz, p, 0.9), raiz), mul(sw, peso(p))), 0.34, (pal["gill"][1],) * 2, group=g, shade=False).depth = aba.depth + 0.01


def branquia_pendente(rig, pose):
    cor = rig.o["pal"]["gill"]
    for i, (y, x, fim) in enumerate(((0.45, 1.62, -0.75), (0.15, 1.3, -1.35), (-0.15, 1.0, -1.05))):
        for s in (-1, 1):
            tubo(rig, pose, [(s * 0.86, y, -0.15), (s * (x - 0.05), y + 0.16, -0.2), (s * (x + 0.1), (y + fim) / 2, -0.15), (s * x, fim, 0.0)], (0.75, 0.62, 1.05), (cor[i % 2],) * 2, "gill%d%d" % (s, i), off=0.1, solto=1.4)


def branquia_coroa(rig, pose):
    cor = rig.o["pal"]["gill"]
    for i, (g, L) in enumerate(((0, 1.1), (-34, 1.0), (34, 1.0), (-68, 0.9), (68, 0.9))):
        tubo(rig, pose, [polar(g, 0.86, -0.1), polar(g * 1.06, 0.86 + L * 0.5, -0.25), polar(g * 1.18, 0.86 + L, -0.6)], (0.62, 1.2, 0.5), cor, "gill%d" % i, off=0.12, solto=1.0)


# ─── Salino: barbatana da cabeça ───

def peixe_leao(rig, pose):
    r, hy, pal, k = cab(rig)
    fin, sw = pal["fin"], swing(rig, pose, 0.05, 0.9)
    angs = (0, -27, 27, -54, 54, -82, 82, -110, 110)
    ordem = sorted(angs)
    base = [polar(g, 1.28 if i % 2 else 1.42, -0.3) for i, g in enumerate(ordem)]
    chapa(rig, [polar(-112, 0.8, -0.2), *base, polar(112, 0.8, -0.2)], fin[1], "leao", -0.1)
    for i, g in enumerate(angs):
        L = (2.05, 1.95, 1.95, 1.85, 1.85, 1.8, 1.8, 1.55, 1.55)[i]
        a, b = pt(rig, polar(g, 0.8, -0.25)), add(pt(rig, polar(g, L, -0.55), polar(g, 0.8, -0.25)), sw)
        rig.capsule(a, b, 0.52, (fin[0],) * 2, head_off=-0.05, group="leaor%d" % i, shade=False)


def martelo(rig, pose):
    r, hy, pal, k = cab(rig)
    for s in (-1, 1):
        tubo(rig, pose, [(s * 0.3, 0.52, 0.15), (s * 1.1, 0.62, 0.15), (s * 1.75, 0.5, 0.1)], (1.7, 1.55, 1.75), pal["skin"], "mart%d" % s, off=0.14)
        a = pt(rig, (s * 1.86, 0.5, 0.12), (s * 0.3, 0.52, 0.15))
        rig.capsule(add(a, (0, 1.3, 0)), add(a, (0, -1.3, 0)), 0.55, (pal["fin"][0],) * 2, head_off=0.2, group="martp%d" % s, shade=False)
    chapa(rig, [(-0.3, 0.75, 0), (0.0, 1.62, -0.25), (0.3, 0.75, 0)], pal["fin"][0], "dorsal", 0.1, (0, 0.75, 0))
    chapa(rig, [(0, 0.7, 0.55), (0, 1.62, -0.35), (0, 1.0, -0.6), (0, 0.6, -0.85)], pal["fin"][0], "dorsal", 0.11, (0, 0.75, 0))


def nadadeira_veu(rig, pose):
    r, hy, pal, k = cab(rig)
    fin, sw = pal["fin"], swing(rig, pose, 0.08, 1.8)
    for s in (-1, 1):
        raiz = (s * 0.7, 0.5, -0.1)
        pts = [(s * 0.35, 0.95, 0.1), (s * 1.1, 1.55, -0.45), (s * 1.75, 1.3, -0.9), (s * 1.62, 0.5, -1.1), (s * 1.95, -0.35, -1.2), (s * 1.5, -0.75, -1.1), (s * 1.42, -1.5, -1.0), (s * 1.0, -0.6, -0.6), (s * 0.85, 0.0, -0.1)]
        g = "veu%d" % s
        pano = chapa(rig, pts, fin[0], g, -0.02, raiz, sw, lambda p: max(0.0, 0.9 - p[1]) * 0.6)
        for q in (pts[2], pts[4], pts[6]):
            rig.capsule(pt(rig, raiz), add(pt(rig, _lerp(raiz, q, 0.86), raiz), mul(sw, max(0.0, 0.9 - q[1]) * 0.5)), 0.36, (fin[1],) * 2, group=g, shade=False).depth = pano.depth + 0.01


# ─── Cauri: chifre de besouro ───

def pinca(rig, pose):
    cor = rig.o["pal"]["horn"]
    par(rig, pose, [(0.5, 0.78, 0.35), (1.1, 1.2, 0.45), (1.2, 1.85, 0.35), (0.62, 2.35, 0.25)], (1.25, 1.0, 0.45), cor, "horn", off=0.28)
    par(rig, pose, [(1.12, 1.5, 0.42), (0.86, 1.58, 0.42), (0.64, 1.72, 0.42)], (0.7, 0.55, 0.35), cor, "dente", off=0.27)


def hercules(rig, pose):
    cor = rig.o["pal"]["horn"]
    tubo(rig, pose, [(0, 0.95, -0.1), (0, 1.75, 0.1), (0, 2.2, 0.75), (0, 2.1, 1.5)], (1.35, 1.0, 0.7), cor, "horn", off=0.3)
    par(rig, pose, [(0.0, 2.12, 0.7), (0.24, 2.5, 0.9), (0.42, 2.82, 0.95)], (0.7, 0.6, 0.38), cor, "garfo", off=0.32)
    tubo(rig, pose, [(0, 0.45, 0.85), (0, 0.72, 1.5), (0, 1.3, 1.75)], (0.95, 0.75, 0.38), (cor[1], cor[1]), "hornb", off=0.34)


def touro(rig, pose):
    par(rig, pose, [(0.55, 0.78, 0.2), (1.3, 0.92, 0.2), (1.85, 0.45, 0.35), (2.25, 0.72, 0.5)], (1.5, 1.15, 0.42), rig.o["pal"]["horn"], "horn", off=0.28)


# ─── Verdanos: galhada ───

def ramo_reto(rig, pose):
    r, hy, pal, k = cab(rig)
    sw = swing(rig, pose, 0.05, 0.6)
    for s in (-1, 1):
        raiz = (s * 0.36, 0.8, 0.1)
        tubo(rig, pose, [raiz, (s * 0.52, 1.7, 0.0), (s * 0.78, 2.75, -0.1)], (0.95, 0.8, 0.55), pal["horn"], "ramo%d" % s, off=0.24)
        for i, (y, d, L) in enumerate(((1.45, 1, 0.62), (2.1, -1, 0.5), (2.6, 0.7, 0.55))):
            a = pt(rig, (s * (0.4 + 0.18 * (y - 0.8)), y, 0.0), raiz)
            leaf(rig, a, add(a, (s * d * L * r, 0.4 * r, 0), sw), 1.0, pal["mantle" if i % 2 else "leaf2"], group="fl%d%d" % (s, i), head_off=0.3)


def raiz_enrolada(rig, pose):
    r, hy, pal, k = cab(rig)
    par(rig, pose, [(0.4, 0.86, 0.1), (0.95, 1.3, -0.1), (1.55, 1.15, -0.1), (1.75, 0.55, 0.05), (1.4, 0.18, 0.2), (1.12, 0.45, 0.3), (1.3, 0.72, 0.3)], (1.1, 0.95, 0.5), pal["horn"], "raiz", off=0.26)
    for s in (-1, 1):
        a = pt(rig, (s * 1.5, 1.2, 0.0), (s * 0.4, 0.86, 0.1))
        leaf(rig, a, add(a, (s * 0.7 * r, 0.7 * r, 0), swing(rig, pose, 0.05, 0.6)), 1.4, pal["leaf"], group="rf%d" % s, head_off=0.3)


def copa(rig, pose):
    r, hy, pal, k = cab(rig)
    sw = swing(rig, pose, 0.06, 1.0)
    for i, (g, L) in enumerate(((-74, 1.2), (74, 1.2), (-37, 1.5), (37, 1.5), (0, 1.75))):
        a, b = polar(g, 0.8, -0.15), polar(g, 0.8 + L * k, -0.3)
        cor = pal["leaf2" if 2 <= i < 4 else "mantle"]
        leaf(rig, pt(rig, a), add(pt(rig, b), sw), 1.75, cor, group="copa%d" % i, head_off=0.2 + 0.02 * i)
        rig.capsule(pt(rig, a), add(pt(rig, _lerp(a, b, 0.7)), mul(sw, 0.7)), 0.34, (pal["leaf"][0] if cor is pal["leaf2"] else pal["leaf2"][0],) * 2, head_off=0.21 + 0.02 * i, group="copa%d" % i, shade=False)


# ─── Âmbaro: resina ───

GOTA_CURTA = ((-28, 0.46), (-88, 0.0), (90, -0.15), (-128, -0.1), (126, -0.3), (180, -0.2))


def resina_bolha(rig, pose):
    r, hy, pal, k = cab(rig)
    C.resin_hair(rig, pose, gotas=GOTA_CURTA, broto=False)
    c = add(pt(rig, (0, 1.95, -0.1), (0, 0.9, -0.1)), mul(swing(rig, pose, 0.07, 1.2), 0.6))
    R = 0.92 * r * (0.5 + 0.5 * k)
    rig.capsule(pt(rig, (0, 1.0, -0.1)), c, 1.9, pal["resin"], head_off=0.2, group="bolha")
    rig.ellipsoid(c, (R, R, R), pal["resin"], head_off=0.24, group="bolha")
    leaf(rig, add(c, (0.1, -2.3, 0)), add(c, (2.0, 1.1, 0)), 0.75, pal["leaf2"], group="preso", head_off=0.3)      # uma folha presa na gota
    rig.ellipsoid(add(c, (-R * 0.42, R * 0.45, 0)), (1.3, 1.0, 1.0), (pal["shine"][0],) * 2, head_off=0.32, group="bolha", shade=False)


def resina_chifres(rig, pose):
    pal = rig.o["pal"]
    C.resin_hair(rig, pose, gotas=GOTA_CURTA, broto=False)
    par(rig, pose, [(0.5, 0.95, -0.05), (1.15, 1.25, -0.05), (1.4, 1.85, 0.0), (1.12, 2.45, 0.05)], (1.9, 1.35, 0.5), pal["resin"], "resc", off=0.24)
    for s in (-1, 1):
        rig.ellipsoid(pt(rig, (s * 1.12, 1.5, 0.1), (s * 0.5, 0.95, 0)), (0.65, 0.9, 0.6), (pal["shine"][0],) * 2, head_off=0.32, group="resc%d" % s, shade=False)


def resina_respingo(rig, pose):
    pal = rig.o["pal"]
    C.resin_hair(rig, pose, gotas=GOTA_CURTA, broto=False)
    for i, (g, L) in enumerate(((-76, 0.75), (76, 0.75), (-46, 0.95), (46, 0.95), (-15, 1.15), (17, 0.95))):
        fim = polar(g, 0.9 + L, -0.2)
        tubo(rig, pose, [polar(g, 0.85, -0.1), polar(g, 0.9 + L * 0.6, -0.15), fim], (1.35, 0.62, 0.55), pal["resin"], "resp%d" % i, off=0.2)
        rig.ellipsoid(pt(rig, fim, polar(g, 0.85, -0.1)), (1.1, 1.1, 1.1), (pal["resin"][0],) * 2, head_off=0.24, group="resp%d" % i, shade=False)


# ─── Cinzento: orelha de morcego ───

def orelhas(contorno, raiz, miolo=0.62):
    """Orelha chapada dos dois lados: contorno à direita, em raios da cabeça."""
    def fn(rig, pose):
        r, hy, pal, k = cab(rig)
        sw, frente = swing(rig, pose, 0.05, 0.9), rig.facing_cam((0, 0, 1)) > 0
        for s in (-1, 1):
            for t, z, cor, off in ((1.0, -0.09, pal["skin"][0 if frente else 1], -0.1), (miolo, 0.02, pal["ear"][0], -0.05))[:2 if frente else 1]:
                pts = [(s * (raiz[0] + (x - raiz[0]) * t * k), raiz[1] + (y - raiz[1]) * t * k, z) for x, y in contorno]
                longe = lambda p: math.dist(p[:2], (s * raiz[0], raiz[1])) * 0.6
                chapa(rig, pts, cor, "bear%d" % s, off, None, sw, longe)
    return fn


orelha_comprida = orelhas(((0.2, 0.7), (0.28, 1.5), (0.52, 2.3), (0.86, 2.75), (1.06, 2.1), (1.08, 1.3), (0.92, 0.45)), (0.6, 0.7))
orelha_caida = orelhas(((0.55, 0.78), (1.1, 1.05), (1.8, 0.72), (2.2, 0.0), (2.15, -0.72), (1.7, -0.35), (1.2, -0.1), (0.88, -0.05)), (0.9, 0.35))
orelha_redonda = orelhas(((0.4, 0.85), (0.5, 1.45), (0.88, 1.86), (1.4, 1.86), (1.78, 1.5), (1.84, 0.98), (1.56, 0.54), (1.0, 0.25)), (0.8, 0.65), 0.6)


# ─── Glaciani: gelo da cabeça ───

def lasca(rig, a, b, w, grupo, key="ice", off=0.24, raiz=None):
    p = {"ice": rig.o["pal"][key]}
    shard(rig, pt(rig, a), pt(rig, b, raiz or a), w, p, head_off=off, group=grupo)


def gelo_lanca(rig, pose):
    lasca(rig, (0, 0.62, 0.3), (0, 2.75, 0.1), 2.15, "ice0")
    for s in (-1, 1):
        lasca(rig, (s * 0.5, 0.62, 0.2), (s * 0.85, 1.5, 0.0), 1.2, "ice%d" % s, off=0.22)
    lasca(rig, (0, 0.5, -0.8), (0, -0.2, -1.7), 1.6, "iceb", off=0.12)


def gelo_chifres(rig, pose):
    for s in (-1, 1):
        lasca(rig, (s * 0.55, 0.62, 0.1), (s * 1.75, 0.95, 0.0), 1.45, "ice%d" % s)
        lasca(rig, (s * 1.45, 0.72, 0.05), (s * 1.95, 2.15, 0.0), 1.35, "icep%d" % s, off=0.26, raiz=(s * 0.55, 0.62, 0.1))
        lasca(rig, (s * 0.95, 0.8, 0.05), (s * 1.05, 1.6, 0.1), 0.9, "icem%d" % s, off=0.25)


def gelo_ourico(rig, pose):
    for i, (g, L) in enumerate(((0, 1.3), (-28, 1.15), (28, 1.25), (-56, 1.3), (56, 1.15), (-84, 1.1), (84, 1.25), (-112, 1.05), (112, 1.0))):
        lasca(rig, polar(g, 0.8, -0.2), polar(g + (3 if i % 2 else -3), 0.95 + L, -0.5), 0.95, "our%d" % i, off=0.02 * i - 0.12)
    for i, (x, y) in enumerate(((-0.4, 0.5), (0.45, 0.35), (0.0, -0.05))):          # e para trás
        lasca(rig, (x, y, -0.85), (x * 1.8, y + 0.35, -2.1), 1.1, "ourt%d" % i, off=0.15)


# ─── Lunari: a lua que paira ───

def lua(discos):
    """discos = [(x, y, raio, recorte)], em raios da cabeça a partir do alto; recorte = (dx, dy, fração) da sombra."""
    def fn(rig, pose):
        r, hy, pal, k = cab(rig)
        base = add((0, hy + r * (1.28 + 0.78 * k), 0), swing(rig, pose, 0.1, 1.6), (0, 0.35 * math.cos(pose.get("breath", 0.0)), 0))
        x0, y0 = rig.P(base)
        for i, (x, y, q, corte) in enumerate(discos):
            m = rig.ellipsoid(base, (q * r * k,) * 3, (pal["moon"][0],) * 2, head_off=0.3 + 0.01 * i, group="moon%d" % i, shade=False)
            m.c = (x0 + x * r * k * LARGO, y0 - y * r * k * LARGO)
            m.ry = m.rx
            if corte:
                m.minus = ((m.c[0] + corte[0] * m.rx, m.c[1] - corte[1] * m.rx), m.rx * corte[2], m.rx * corte[2])
    return fn


lua_berco = lua(((0, 0, 1.0, (0, 0.5, 0.86)), (0, 0.28, 0.26, None)))
lua_eclipse = lua(((0, 0.0, 0.95, (0, 0, 0.66)),))
lua_fases = lua(((0, 0.16, 0.52, None), (-1.2, -0.12, 0.46, (0.5, 0.0, 0.9)), (1.2, -0.12, 0.46, (-0.5, 0.0, 0.9))))


# ─── Vultari: crista de pena ───

def pena(rig, a, b, w, i, grupo, off, escura=0.68):
    pal = rig.o["pal"]
    n = len(rig.out)
    feather(rig, a, b, w, pal["wing"][i % 2], pal, 0.0, grupo, dark=escura, bar=0.18)
    for sh in rig.out[n:]:
        rig.on_head(sh, _lerp(a, b, 0.5), off)


def penacho(rig, pose):
    pal = rig.o["pal"]
    for i, (x, q) in enumerate(((0.16, 0.62), (-0.16, 0.8), (0.0, 1.0))):          # três penas na mesma curva, uma maior que a outra
        L = 9.6 * q
        tubo(rig, pose, [(x, 0.75, 0.15), (x, 0.8 + 0.85 * q, -0.45), (x, 0.8 + 1.0 * q, -1.35 * q - 0.2), (x * 1.5, 0.75 + 0.2 * q, -2.6 * q)], (1.0, 1.35, 0.6), (pal["wing"][i % 2],) * 2, "pen%d" % i,
             off=0.25 + 0.02 * i, solto=2.0 * q, bands=[(99, 99, L * 0.72, pal["bar"], False), (99, 99, L * 0.88, pal["tip"], False)])


def tufos(rig, pose):
    r, hy, pal, k = cab(rig)
    sw = swing(rig, pose, 0.05, 0.6)
    for s in (-1, 1):
        for i, (x, y) in enumerate(((1.72, 1.25), (1.42, 1.95), (0.92, 2.15))):
            a = (s * (0.42 + 0.12 * (2 - i)), 0.62, 0.15)
            pena(rig, pt(rig, a), add(pt(rig, (s * x, y, 0.0), a), sw), 1.45, i, "tuf%d%d" % (s, i), 0.24 + 0.02 * i)


def gola_harpia(rig, pose):
    r, hy, pal, k = cab(rig)
    sw = swing(rig, pose, 0.05, 0.7)
    tras = rig.facing_cam((0, 0, -1)) > 0
    for i, g in enumerate((-120, 120, -96, 96, -72, 72, -48, 48, -24, 24, 0)):
        a = polar(g, 0.7, -0.35)
        pena(rig, pt(rig, a), add(pt(rig, polar(g, 1.85, -0.75), a), mul(sw, 0.6)), 1.75, i // 2, "gola%d" % i, (0.1 if tras else -0.3) + 0.01 * i, escura=0.72)


# ─── Sibilantes: capuz, gola, chifre ───

def vibora(rig, pose):
    pal = rig.o["pal"]
    par(rig, pose, [(0.42, 0.72, 0.55), (0.66, 1.3, 0.55), (0.98, 1.95, 0.2)], (1.15, 0.85, 0.38), pal["belly"], "chifre", off=0.3)
    for i, (x, y, z) in enumerate(((0, 0.95, -0.35), (0, 0.55, -0.95), (0, -0.05, -1.12), (0, -0.65, -1.05))):     # escama levantada da testa à nuca
        if rig.facing_cam((0, 0.4, z)) > -0.2:
            chapa(rig, [(-0.34, y - 0.12, z), (0, y + 0.42, z - 0.25), (0.34, y - 0.12, z)], pal["mark"][0], "esc%d" % i, 0.16 + 0.01 * i)


def babado(rig, pose):
    r, hy, pal, k = cab(rig)
    w = max(0.75, min(1.15, 1.0 - 0.015 * pose.get("lean", 0.0))) * k
    frente = rig.facing_cam((0, 0, 1)) > 0
    volta = [polar(12 * i, (1.92 if i % 2 else 1.62) * w, -0.32) for i in range(30)]
    desce = lambda p: (p[0], p[1] - 0.28, p[2])
    chapa(rig, [desce(p) for p in volta], pal["skin"][0 if frente else 1], "babado", -0.35 if frente else 0.1)
    chapa(rig, [desce(polar(12 * i, 1.46 * w, -0.3)) for i in range(30)], pal["belly" if frente else "skin"][0], "babado", -0.33 if frente else 0.12)
    for g in range(-150, 180, 30):
        raio(rig, desce(polar(g, 0.5, -0.3)), desce(polar(g, 1.62 * w, -0.3)), pal["belly" if frente else "mark"][1 if frente else 0], "babado", 0.36, -0.31 if frente else 0.14)


def basilisco(rig, pose):
    r, hy, pal, k = cab(rig)
    sw = swing(rig, pose, 0.05, 0.8)
    raiz = (0, 0.6, -0.4)
    borda = [(0, 0.78, 0.75), (0, 1.55, 0.72), (0, 1.35, 0.3), (0, 2.05, -0.05), (0, 1.62, -0.5), (0, 1.9, -1.15), (0, 1.12, -1.2), (0, 1.0, -1.85), (0, 0.3, -1.5), (0, -0.1, -1.95), (0, -0.7, -1.2)]
    chapa(rig, [(-0.36, 0.7, 0.2), (-0.12, 1.75, -0.05), (0, 2.05, -0.05), (0.12, 1.75, -0.05), (0.36, 0.7, 0.2)], pal["mark"][0], "crista", 0.12, raiz, sw, lambda p: max(0, p[1] - 0.8))
    chapa(rig, borda + [(0, 0.0, -0.6)], pal["mark"][0], "crista", 0.13, raiz, sw, lambda p: max(0, p[1] - 0.8))
    for i in (3, 5, 7) if abs(rig.facing_cam((1, 0, 0))) > 0.4 else ():       # raios, só de lado
        rig.capsule(pt(rig, _lerp(raiz, borda[i], 0.55), raiz), add(pt(rig, borda[i], raiz), mul(sw, max(0, borda[i][1] - 0.8))), 0.42, (pal["belly"][0],) * 2, head_off=0.15, group="crista", shade=False)
    if rig.facing_cam((0, 0, -1)) > 0:                          # de costas ela é uma tira de escamas
        for i, y in enumerate((0.9, 0.35, -0.2, -0.75)):
            chapa(rig, [(-0.3, y, -1.1), (0, y + 0.5, -1.3), (0.3, y, -1.1), (0, y - 0.35, -1.1)], pal["belly"][1] if i % 2 else pal["mark"][0], "tira%d" % i, 0.2)


# ─── Musgari: o que brota no musgo ───

def chapelao(rig, pose):
    r, hy, pal, k = cab(rig)
    t = add(pt(rig, (0, 1.35, 0)), mul(swing(rig, pose, 0.07, 0.8), 0.4))
    w = 6.2 * (0.6 + 0.4 * k)
    rig.capsule(pt(rig, (0, 0.95, 0)), t, 2.6, pal["talo"], head_off=0.27, group="chapelao")
    baixo = rig.ellipsoid(add(t, (0, -0.35, 0)), (w * 0.9, 1.5, w * 0.8), (pal["talo"][1],) * 2, head_off=0.28, group="chapelao", shade=False)
    baixo.ry = 1.3 * LARGO
    cap = rig.ellipsoid(t, (w, 5.2, w), pal["chapeu"], head_off=0.3, group="chapelao")
    x0, y0 = rig.P(t)
    cap.rx, cap.ry = w * LARGO, 5.2 * LARGO
    cap.minus = ((x0, y0 + 7.4 * LARGO), w * 1.5 * LARGO, 7.2 * LARGO)
    for x, y, q in ((-0.55, 0.38, 0.85), (0.05, 0.72, 1.0), (0.55, 0.3, 0.75)):
        rig.ellipsoid(add(t, (x * w, y * 5.2, 0)), (q, q * 0.8, q), (pal["talo"][0],) * 2, head_off=0.32, group="chapelao", shade=False)


def orelha_de_pau(rig, pose):
    r, hy, pal, k = cab(rig)
    for i, (s, y, w, z) in enumerate(((-1, 0.8, 2.4, 0.0), (1, 0.95, 2.6, 0.0), (-1, -0.05, 2.7, 0.1), (1, 0.15, 2.2, 0.1))):
        c = pt(rig, (s * 1.4, y, z))
        w *= k
        for dy, cor, d in ((-0.5, (pal["talo"][0],) * 2, 0.24), (0.0, pal["chapeu"], 0.26)):        # prateleira: borda clara por baixo
            e = rig.ellipsoid(add(c, (0, dy, 0)), (w, 0.95, w * 0.8), cor, head_off=d + 0.01 * i, group="prat%d" % i, shade=dy == 0.0)
            e.rx, e.ry = w * LARGO, 1.05 * LARGO


def samambaia(rig, pose):
    r, hy, pal, k = cab(rig)
    for i, (g, L) in enumerate(((-78, 1.15), (78, 1.15), (-40, 1.4), (40, 1.4), (0, 1.55))):
        a, m, b = polar(g * 0.5, 0.95, -0.1), polar(g * 0.8, 1.0 + L * 0.62, -0.2), polar(g * 1.25, 0.98 + L * 0.9, -0.3)
        tubo(rig, pose, [a, m, b], (0.45, 0.42, 0.36), (pal["musgo"][1],) * 2, "fronde%d" % i, off=0.26, solto=1.2)
        for t in (0.35, 0.6, 0.85):
            p = _lerp(_lerp(a, m, t), _lerp(m, b, t), t)
            for s in (-1, 1):
                q = pt(rig, p, a)
                d = _norm((b[1] - a[1], -(b[0] - a[0]), 0))
                leaf(rig, q, add(q, mul(d, s * 2.4 * (1.15 - t * 0.6) * k), (0, 0.8, 0)), 0.8, pal["broto"], group="ff%d" % i, head_off=0.28)
        c = pt(rig, b, a)
        rig.ellipsoid(c, (1.0, 1.0, 1.0), (pal["chapeu"][0],) * 2, head_off=0.3, group="fronde%d" % i, shade=False)


# ─── Pedrino: cristal ───

def dorso(lista):
    """Cristais das costas: (x, y, para o lado, para cima)."""
    def fn(rig, pose):
        k, b = rig.o["peca"], 3.4 if rig.facing_cam((0, 0, -1)) > 0 else -1.5
        for i, (x, y, dx, dy) in enumerate(lista):
            a = (x * 4, y + pose.get("bob", 0.0), -rig.o["torso"][2] * 0.9)
            shard(rig, a, add(a, (dx * k, dy * k, -2.0)), 1.2, {"ice": rig.o["pal"]["cristal"]}, bias=b, group="crc%d" % i)
    return fn


def cristal_coroa(rig, pose):
    for i, (g, L) in enumerate(((-60, 0.75), (60, 0.75), (-32, 0.95), (32, 0.95), (0, 1.2))):
        lasca(rig, polar(g, 0.95, 0.1), polar(g * 0.8, 1.05 + L, 0.0), 1.35, "cri%d" % i, "cristal", 0.22 + 0.02 * i)


def cristal_obelisco(rig, pose):
    lasca(rig, (0.05, 0.85, 0.0), (0.2, 3.0, -0.1), 2.6, "cri0", "cristal", 0.28)
    lasca(rig, (-0.5, 0.95, 0.0), (-0.95, 1.75, 0.0), 1.3, "cri1", "cristal", 0.26)


def cristal_geodo(rig, pose):
    r, hy, pal, k = cab(rig)
    boca = [(-0.98, 0.82), (-0.62, 1.32), (-0.2, 1.12), (0.15, 1.4), (0.5, 1.14), (0.92, 1.18), (1.02, 0.72), (0.55, 0.5), (0.0, 0.62), (-0.55, 0.48)]
    c = (0, hy, 0)
    placa(rig, c, [(x * r, y * r) for x, y in boca], (pal["cristal"][1],), head_off=0.24, group="geodo")
    for i, (x, h) in enumerate(((-0.72, 0.42), (0.74, 0.4), (-0.38, 0.58), (0.38, 0.55), (0.0, 0.72))):
        lasca(rig, (x * 0.85, 0.68, 0.0), (x, 0.92 + h, 0.0), 0.95, "geo%d" % i, "cristal", 0.27 + 0.01 * i)
    for i, (s, y) in enumerate(((-1, 0.2), (1, -0.1))):       # veios que aparecem nos lados da pedra
        lasca(rig, (s * 0.9, y, 0.1), (s * 1.8, y + 0.42, 0.0), 1.3, "geov%d" % i, "cristal", 0.2)


# ─── Ignari: fogo da cabeça ───

def _dentro(pts, q, dy):
    x0, y0 = sum(p[0] for p in pts) / len(pts), min(p[1] for p in pts)
    return tuple((x0 + (x - x0) * q, y0 + dy + (y - y0) * q) for x, y in pts)


def fogo(*formas):
    """Cada forma é uma língua; o fogo e o miolo são ela mesma, menor."""
    def fn(rig, pose):
        for f in formas:
            C.chama(rig, pose, (f, _dentro(f, 0.7, 0.1), _dentro(f, 0.4, 0.2)))
    return fn


def arco_fogo(fora, base):
    """Fogo em volta do rosto: por dentro só a borda de fora encolhe."""
    dentro = lambda q: tuple((x * q, 0.45 + (y - 0.45) * q) for x, y in fora) + tuple((x * q, y) for x, y in base)
    return lambda rig, pose: C.chama(rig, pose, (tuple(fora) + base, dentro(0.8), dentro(0.62)))


fogo_vela = fogo(((-0.72, 0.42), (-0.86, 0.95), (-0.52, 1.55), (-0.42, 2.2), (-0.16, 2.7), (0.1, 3.25), (0.46, 2.6), (0.46, 1.9), (0.78, 1.3), (0.72, 0.42), (0.0, 0.55)))
fogo_chifres = fogo(*[tuple((s * x, y) for x, y in ((0.28, 0.72), (0.62, 1.1), (0.92, 1.6), (0.86, 2.15), (1.15, 2.75), (1.5, 2.1), (1.55, 1.45), (1.3, 0.85), (0.95, 0.4))) for s in (-1, 1)])
fogo_juba = arco_fogo(((-1.0, -0.35), (-1.75, 0.0), (-1.5, 0.35), (-2.1, 0.85), (-1.5, 0.95), (-1.62, 1.6), (-1.0, 1.32), (-0.55, 1.75), (0.0, 1.38), (0.55, 1.75), (1.0, 1.32), (1.62, 1.6), (1.5, 0.95), (2.1, 0.85), (1.5, 0.35), (1.75, 0.0), (1.0, -0.35)),
                      ((0.92, 0.45), (0.4, 0.66), (-0.4, 0.66), (-0.92, 0.45)))


# ─── Ferrugem: a máquina da cabeça ───

def chamine(rig, pose):
    r, hy, pal, k = cab(rig)
    for i, (x, h, w) in enumerate(((-0.28, 1.5, 1.5), (0.5, 0.95, 1.15))):
        a, b = pt(rig, (x, 0.85, -0.15)), pt(rig, (x, 0.95 + h, -0.15), (x, 0.85, -0.15))
        rig.capsule(a, b, w, pal["cano"], head_off=0.3 - 0.02 * i, group="cham%d" % i)
        for t, cor in ((0.35, pal["latao"]), (1.0, pal["oxido"])):
            c = _lerp(a, b, t)
            rig.capsule(add(c, (-w * 0.55, 0, 0)), add(c, (w * 0.55, 0, 0)), w * 0.62, cor, head_off=0.32 - 0.02 * i, group="cham%d" % i)


def lampada(rig, pose):
    """Lâmpada acesa no alto da cabeça, na cor dos olhos, com aro de latão."""
    r, hy, pal, k = cab(rig)
    luz, claro = pal["eye"], tuple(min(255, c + 70) for c in pal["eye"])
    raiz = (0, 0.9, -0.05)
    a, b, c, topo = (pt(rig, (0, y, -0.05), raiz) for y in (0.9, 1.12, 1.78, 2.42))
    R = r * 0.62 * k
    rig.capsule(add(a, (-1.1, 0, 0)), add(a, (1.1, 0, 0)), 1.2, pal["cano"], head_off=0.26, group="lamp")
    rig.capsule(add(b, (-1.0, 0, 0)), add(b, (1.0, 0, 0)), 0.9, pal["latao"], head_off=0.27, group="lamp")
    rig.ellipsoid(c, (R + 0.7, R * 1.12 + 0.7, R + 0.7), pal["latao"], head_off=0.275, group="lamp")
    rig.ellipsoid(c, (R, R * 1.12, R), (luz, luz), head_off=0.28, group="lampv", shade=False)
    e = rig.ellipsoid(c, (R * 0.55, R * 0.66, R * 0.55), (claro, claro), head_off=0.3, group="lampv", shade=False)
    e.c = (e.c[0] - R * 0.16, e.c[1] - R * 0.14)
    rig.capsule(add(topo, (-0.5, 0, 0)), add(topo, (0.5, 0, 0)), 0.8, pal["oxido"], head_off=0.34, group="lamp")
    for s in (-1, 1):                                           # tampa no lugar da orelha
        rig.ellipsoid(pt(rig, (s * 1.08, 0.1, 0)), (1.0, 1.5, 1.5), pal["latao"], head_off=0.24 if rig.facing_cam((s, 0, 0.15)) > 0 else -0.3, group="tampa%d" % s)


def antenas(rig, pose):
    r, hy, pal, k = cab(rig)
    for s in (-1, 1):
        raiz = (s * 1.05, 0.15, -0.05)
        off = 0.24 if rig.facing_cam((s, 0, 0.15)) > 0 else -0.2
        rig.ellipsoid(pt(rig, raiz), (1.2, 1.7, 1.7), pal["latao"], head_off=off, group="ant%d" % s)
        tubo(rig, pose, [raiz, (s * 1.42, 0.95, -0.1), (s * 1.3, 2.1, -0.15)], (0.6, 0.52, 0.5), pal["cano"], "ant%d" % s, off=off + 0.02, solto=0.8)
        p = add(pt(rig, (s * 1.3, 2.15, -0.15), raiz), swing(rig, pose, 0.06, 0.8))
        rig.ellipsoid(p, (1.5, 1.5, 1.5), pal["oxido"], head_off=off + 0.05, group="antb%d" % s)
        for y in (1.05, 1.5):                                  # aletas
            q = pt(rig, (s * 1.4, y, -0.1), raiz)
            rig.capsule(add(q, (-1.0, 0, 0)), add(q, (1.0, 0, 0)), 0.42, (pal["latao"][0],) * 2, head_off=off + 0.04, group="ant%d" % s, shade=False)


# ─── Umbrali: os cacos ───

CACO = ((-0.9, -0.9), (-0.8, 0.9), (0.4, 1.5), (1.1, 0.2), (0.4, -1.1))


def _caco(x, y, q, lado=1):
    return (x, y), tuple((lado * u * q, v * q) for u, v in CACO)


def cacos_chifre(rig, pose):
    C.cacos(rig, pose, [_caco(s * x, y, q, s) for s in (-1, 1) for x, y, q in ((0.86, 1.22, 1.35), (1.32, 1.72, 1.15), (1.42, 2.32, 0.85))])


def cacos_halo(rig, pose):
    C.cacos(rig, pose, [_caco(1.72 * math.sin(math.radians(g)), 0.35 + 1.55 * math.cos(math.radians(g)), 0.95, 1 if g >= 0 else -1) for g in (-105, -75, -45, -15, 15, 45, 75, 105)])


def cacos_coluna(rig, pose):
    C.cacos(rig, pose, [_caco(0.0, 1.55, 1.85), _caco(0.14, 2.5, 1.4, -1), _caco(-0.04, 3.2, 1.0)])


# ─── Velados: o que segura o véu ───

def _aba(rig, c, w, h, cor, d, **kw):
    """Aba ou copa por cima do véu, com a mesma largura de qualquer lado."""
    r = rig.o["head_r"]
    e = rig.ellipsoid(pt(rig, c), (w * r, h * r, w * r), cor, group="chapeu", **kw)
    e.ry = max(1.0, h * r * LARGO)
    e.depth = rig.head_depth + d
    return e


def veu_cone(rig, pose):
    r, hy, pal, k = cab(rig)
    _aba(rig, (0, 0.62, 0), 1.48 * k, 0.26, (pal["barra"][1],) * 2, 3.58, shade=False)
    sw = swing(rig, pose, 0.07, 0.8)
    a, b = pt(rig, (0, 0.8, 0)), add(pt(rig, (0, 2.9, -0.35), (0, 0.8, 0)), sw)
    for sh in rig.tube([a, _lerp(a, b, 0.5), b], [r * 1.12 * k, r * 0.62 * k, 0.5], pal["disco"], group="cone", bands=[(99, 1.6, 3.4, pal["barra"], False)]):
        sh.depth = rig.head_depth + 3.6


def veu_duas_pontas(rig, pose):
    r, hy, pal, k = cab(rig)
    _aba(rig, (0, 0.72, 0), 1.42, 0.5, pal["disco"], 3.6)
    sw = swing(rig, pose, 0.07, 0.8)
    for s in (-1, 1):
        a, m, b = pt(rig, (s * 0.55, 0.85, 0)), pt(rig, (s * 1.2, 1.45, 0), (s * 0.55, 0.85, 0)), add(pt(rig, (s * 1.75, 2.35, 0), (s * 0.55, 0.85, 0)), sw)
        for sh in rig.tube([a, m, b], [r * 0.62, r * 0.42, 0.55], pal["disco"], group="ponta%d" % s, bands=[(99, 1.4, 2.6, pal["barra"], False)]):
            sh.depth = rig.head_depth + 3.61
        e = rig.ellipsoid(b, (0.95, 0.95, 0.95), (pal["barra"][0],) * 2, group="ponta%d" % s, shade=False)
        e.depth = rig.head_depth + 3.65


def veu_sino(rig, pose):
    r, hy, pal, k = cab(rig)
    copa = _aba(rig, (0, 0.42, 0), 1.62 * k, 1.12 * k, pal["disco"], 3.6)
    x, y = copa.c
    copa.minus = ((x, y + 1.62 * r * LARGO), 3.0 * r * LARGO, 1.5 * r * LARGO)
    for i in range(7):                                          # contas penduradas na borda
        dx = (-1.3 + 2.6 * i / 6) * k * r
        q, w = x + dx, y + (1.62 - 1.5 * math.sqrt(1 - (dx / (3.0 * r * LARGO)) ** 2)) * r * LARGO      # a borda da copa ali
        for j in range(2):
            rig.out.append(C.Capsule((q, w + 1.6 * j), (q, w + 0.4 + 1.6 * j), 0.75, (pal["barra"][j % 2],) * 2, rig.head_depth + 3.62, group="conta", shade=False))
    no = rig.ellipsoid(pt(rig, (0, 1.6 * k, 0)), (1.0, 1.0, 1.0), (pal["barra"][0],) * 2, group="conta", shade=False)
    no.depth = rig.head_depth + 3.63


# ─── Brennan: chapéu de couro ───

def chapeu_vaqueiro(rig, pose):
    r, hy, pal, k = cab(rig)
    lados = [(-1.5, 0.98), (-1.24, 0.64), (-0.6, 0.48), (0.6, 0.48), (1.24, 0.64), (1.5, 0.98)]
    x0, y0 = rig.P(pt(rig, (0, 0, 0)))
    tela = [(x0 + x * r * LARGO, y0 - y * r * LARGO) for x, y in lados]
    d = rig.head_depth + 0.6
    for i, (a, b) in enumerate(zip(tela, tela[1:])):           # aba virada para cima dos dois lados
        rig.out.append(C.Capsule(a, b, 1.35, pal["couro"], d, group="aba", shade=0 < i < 4))
    for y, w, h, cor, dd in ((0.98, 0.8, 0.52, pal["couro"], 0.02), (0.72, 0.86, 0.22, (pal["costura"][0],) * 2, 0.03), (1.12, 0.78, 0.5, pal["couro"], 0.04)):
        rig.ellipsoid(pt(rig, (0, y, 0)), (w * r, h * r, w * r), cor, group="copa").depth = d + dd
    for s in (-1, 1):                                           # copa alta com o vinco no meio
        rig.ellipsoid(pt(rig, (s * 0.36, 1.62 * (0.7 + 0.3 * k), 0)), (0.42 * r, 0.34 * r, 0.5 * r), pal["couro"], group="copa").depth = d + 0.05
    risco_ = [pt(rig, (0, 1.72 * (0.7 + 0.3 * k), 0.1)), pt(rig, (0, 1.3, 0.3))]
    rig.capsule(*risco_, 0.4, (pal["couro"][1],) * 2, group="copa", shade=False)
    rig.out[-1].depth = d + 0.06


def gorro_orelheira(rig, pose):
    r, hy, pal, k = cab(rig)
    sw = swing(rig, pose, 0.06, 1.0)
    copa = rig.ellipsoid(pt(rig, (0, 0.62, -0.05)), (r * 1.14, r * 0.92, r * 1.12), pal["couro"], group="gorro")
    copa.depth = rig.head_depth + 0.5
    copa.minus = (rig.P(pt(rig, (0, -0.55, 0.62))), r * LARGO * 1.3, r * LARGO * 0.95)
    for i in range(9):                                          # barra de pele de carneiro
        g = -80 + 20 * i
        x, z = math.sin(math.radians(g)), math.cos(math.radians(g))
        for frente in (1, -1):
            rig.ellipsoid(pt(rig, (x * 1.08, 0.42, frente * z * 1.0)), (1.25, 1.05, 1.0), (pal["pena"][(i + 1) % 2 if i % 3 else 0],) * 2, group="pele", shade=False).depth = rig.head_depth + (0.6 if rig.facing_cam((x, 0, frente * z)) > 0 else -0.5)
    for s in (-1, 1):
        a = (s * 1.08, 0.3, 0.0)
        tubo(rig, pose, [a, (s * 1.22, -0.35, 0.05), (s * 1.16, -1.05, 0.15)], (1.35, 1.6, 1.25), pal["couro"], "orl%d" % s, off=0.62, solto=1.2)
        rig.ellipsoid(add(pt(rig, (s * 1.16, -1.1, 0.15), a), sw), (1.35, 0.9, 1.2), (pal["pena"][0],) * 2, head_off=0.66, group="orl%d" % s, shade=False)
    rig.ellipsoid(pt(rig, (0, 1.6, -0.05)), (1.5, 1.35, 1.5), (pal["pena"][0],) * 2, group="pele", shade=False).depth = rig.head_depth + 0.62


def capuz_couro(rig, pose):
    r, hy, pal, k = cab(rig)
    copa = rig.ellipsoid(pt(rig, (0, 0.28, -0.12)), (r * 1.26, r * 1.12, r * 1.2), pal["couro"], group="capuz")
    copa.depth = rig.head_depth + 0.5
    if rig._face_visible():
        copa.minus = (rig.P(pt(rig, (0, -0.28, 0.62))), r * LARGO * 0.92, r * LARGO * 0.86)
    tubo(rig, pose, [(0, 1.05, -0.2), (0.35, 1.75, -0.7), (1.0, 2.0, -1.1), (1.5, 1.5, -1.3)], (2.6, 1.6, 0.6), pal["couro"], "bico", off=0.45, solto=1.8)
    c = add(pt(rig, (1.52, 1.4, -1.3), (0, 1.05, -0.2)), swing(rig, pose, 0.06, 1.8))
    rig.ellipsoid(c, (1.15, 1.15, 1.15), (pal["costura"][0],) * 2, head_off=0.8, group="guizo", shade=False)
    if rig._face_visible():                                     # pesponto na borda
        for g in range(-60, 61, 20):
            x, y, _ = polar(g, 1.0)
            p = rig.P(pt(rig, (0, -0.28, 0.62)))
            q = (p[0] + x * 1.06 * r * LARGO, p[1] - y * r * LARGO)
            if math.hypot((q[0] - copa.c[0]) / copa.rx, (q[1] - copa.c[1]) / copa.ry) < 0.95:
                rig.out.append(C.Dots([q], pal["costura"][0], rig.head_depth + 0.56))


# ─── Marechal: a cabeça da pele que ele veste ───

def _focinho(rig, comprido, alto=0.86, largo=0.5):
    r, hy, pal, _ = cab(rig)
    if rig._face_visible():
        rig.ellipsoid(pt(rig, (0, alto, 0.86)), (r * largo, r * 0.32, r * 0.5), (pal["focinho"][0],) * 2, head_off=0.24, group="focinho", shade=False)
        rig.ellipsoid(pt(rig, (0, alto - 0.12 * comprido, 1.0 + 0.24 * comprido)), (r * largo * 0.72, r * 0.26, r * 0.4), (pal["focinho"][0],) * 2, head_off=0.26, group="focinho", shade=False)
        rig.ellipsoid(pt(rig, (0, alto + 0.12 - 0.22 * comprido, 1.24 + 0.3 * comprido)), (1.0, 0.62, 0.6), (pal["nariz"][0],) * 2, head_off=0.3, group="focinho", shade=False)
        for s in (-1, 1):
            rig.dots([pt(rig, (s * 0.58, 1.02, 0.74))], pal["nariz"][0], head_off=0.27)


def cara_lobo(rig, pose):
    r, hy, pal, k = cab(rig)
    p, frente = pal["pelo"], rig._face_visible()
    par(rig, pose, [(0.62, 0.95, -0.05), (0.8, 1.6, -0.1), (0.98, 2.3, -0.25)], (2.1, 1.35, 0.36), p, "orelha", off=0.17)
    _focinho(rig, 1.6, 0.92, 0.42)
    if frente:
        for s in (-1, 1):
            chapa(rig, [(s * 0.56, 1.25, 0.2), (s * 0.95, 1.22, 0.2), (s * 0.9, 1.85, 0.1)], pal["focinho"][1], "orelha%d" % s, 0.2, (s * 0.62, 0.95, 0))
            chapa(rig, [(s * 0.18, 0.62, 1.0), (s * 0.42, 0.62, 1.0), (s * 0.3, 0.26, 1.0)], pal["dente"][0], "dente%d" % s, 0.29)


def cara_javali(rig, pose):
    r, hy, pal, k = cab(rig)
    p = pal["pelo"]
    par(rig, pose, [(0.72, 1.05, -0.1), (0.98, 1.45, -0.1), (1.22, 1.72, -0.1)], (1.35, 1.05, 0.4), (p[1], p[1]), "orelha", off=0.16)
    for i, (z, L) in enumerate(((0.55, 0.5), (0.2, 0.75), (-0.2, 0.85), (-0.6, 0.8), (-0.95, 0.65))):       # cerdas do alto à nuca
        y = 1.36 * math.sqrt(max(0.1, 1 - (z * 0.72) ** 2))
        tubo(rig, pose, [(0, y - 0.35, z), (0, y + L * 0.4, z - 0.1), (0, y + L, z - 0.25)], (1.5, 1.0, 0.35), (p[i % 2],) * 2, "cerda%d" % i, off=0.16 + 0.01 * i)
    _focinho(rig, 0.4, 0.82, 0.6)
    if rig._face_visible():
        par(rig, pose, [(0.42, 0.6, 1.0), (0.78, 0.52, 1.0), (0.9, 1.05, 0.95)], (0.7, 0.72, 0.36), (pal["dente"][0],) * 2, "presa", off=0.32)


def cara_bisao(rig, pose):
    r, hy, pal, k = cab(rig)
    p = pal["pelo"]
    par(rig, pose, [(0.85, 0.75, 0.0), (1.55, 0.85, 0.05), (1.95, 1.35, 0.05), (1.72, 2.05, 0.0)], (1.55, 1.2, 0.4), pal["dente"], "chifre", off=0.2)
    for i, (x, y, z, w) in enumerate(((-0.42, 1.28, 0.25, 1.9), (0.42, 1.28, 0.25, 1.9), (0.0, 1.5, 0.05, 2.1), (0.0, 1.1, 0.65, 1.8), (0.0, 1.2, -0.6, 2.0))):       # topete de lã
        rig.ellipsoid(pt(rig, (x, y, z)), (w, w * 0.85, w), (p[i % 2],) * 2, head_off=0.2 + 0.01 * i, group="topete", shade=False)
    _focinho(rig, 0.2, 0.62, 0.62)


# ─── Aurino: a luz atrás da cabeça ───

def _centro_luz(rig, pose):
    r, hy, pal, k = cab(rig)
    return add((0, hy + r * 0.34, 0), swing(rig, pose, 0.09, 1.2), (0, 0.3 * math.cos(pose.get("breath", 0.0)), 0)), r, pal["aro"], k


def _anel(rig, c, R, esp, cor, d):
    e = rig.ellipsoid(c, (R, R, R), (cor, cor), head_off=-4.0 + d, group="aro", shade=False)
    e.rx = e.ry = R
    e.minus = (rig.P(c), e.rx - esp, e.ry - esp)


def luz_aneis(rig, pose):
    c, r, cor, k = _centro_luz(rig, pose)
    _anel(rig, c, r * 1.62 * k, 1.0, cor[0], 0.05)
    _anel(rig, c, r * 2.16 * k, 1.0, cor[1], 0.04)
    for g in (-90, -45, 0, 45, 90):                             # contas no anel de fora
        x, y, _ = polar(g, 2.1 * k)
        placa(rig, c, [(x * r + u, y * r + v) for u, v in ((-1.3, 0), (0, 1.3), (1.3, 0), (0, -1.3))], (cor[0],), head_off=-3.9, group="aro")


def luz_leque(rig, pose):
    c, r, cor, k = _centro_luz(rig, pose)
    for i, (g, L) in enumerate(((-78, 1.95), (78, 1.95), (-52, 2.25), (52, 2.25), (-26, 2.5), (26, 2.5), (0, 2.75))):
        d, n = polar(g, 1.0), polar(g + 90, 1.0)
        w = 0.26
        q = lambda a, b: ((d[0] * a + n[0] * b) * r * k, (d[1] * a + n[1] * b) * r * k)
        placa(rig, c, [q(0.9, w * 0.6), q(L * 0.72, w), q(L, 0), q(L * 0.72, -w), q(0.9, -w * 0.6)], (cor[i // 2 % 2],), head_off=-4.0 + 0.01 * i, group="aro")


def luz_estrela(rig, pose):
    c, r, cor, k = _centro_luz(rig, pose)
    for i, (g0, L, w) in enumerate(((45, 1.95, 0.62), (0, 2.75, 0.72))):
        pts = []
        for j in range(4):
            a, b = polar(g0 + 90 * j, L * k), polar(g0 + 45 + 90 * j, 1.15 * w * 1.6 * k)
            pts += [(a[0] * r, a[1] * r), (b[0] * r, b[1] * r)]
        placa(rig, c, pts, (cor[1 - i],), head_off=-4.0 + 0.05 * i, group="aro")


# ─── A tabela: um traço por povo ───
# sai = funções do corpo que são a peça; solta = paira de propósito (não encosta no corpo);
# estagio = o que a prévia mostra de quem evolui.
PECAS = {
    "fairy": dict(traco="asas", nome="Asas", sai=("fairy_wings",), estagio=2, elemento="terra",
                  opcoes=(("libelula", "Libélula", C.fairy_wings), ("borboleta", "Borboleta", borboleta), ("mariposa", "Mariposa", mariposa), ("folha", "Folha", folha_asa))),
    "dragon": dict(traco="chifres", nome="Chifres e asas", sai=("draco_chifres", "draco_chifre_longo", "draco_asas"), estagio=3, elemento="fogo",
                   opcoes=(("curvo", "Curvo", draco_estilo(lambda rig, pose: (C.draco_chifres(rig, pose), "evo" in rig.o and C.draco_chifre_longo(rig, pose)), C.ASA_MORCEGO)),
                           ("carneiro", "Carneiro", draco_estilo(carneiro, ASA_LARGA)), ("lanca", "Lança", draco_estilo(lanca, ASA_LAMINA)), ("coroa", "Coroa", draco_estilo(coroa_espinhos, ASA_RASGADA)))),
    "ribeirino": dict(traco="branquias", nome="Brânquias", sai=("newt_gills",),
                      opcoes=(("pluma", "Pluma", C.newt_gills), ("leque", "Leque", branquia_leque), ("pendente", "Pendente", branquia_pendente), ("coroa", "Coroa", branquia_coroa))),
    "salino": dict(traco="barbatana", nome="Barbatana", sai=("fin_ears", "sail_fin"),
                   opcoes=(("vela", "Vela", junto(C.fin_ears, C.sail_fin)), ("leao", "Peixe-leão", peixe_leao), ("martelo", "Martelo", martelo), ("veu", "Véu", nadadeira_veu))),
    "cauri": dict(traco="chifres", nome="Chifres", sai=("tres_chifres",),
                  opcoes=(("tres", "Três pontas", C.tres_chifres), ("pinca", "Pinça", pinca), ("hercules", "Hércules", hercules), ("touro", "Touro", touro))),
    "verdanos": dict(traco="galhada", nome="Galhada", sai=("antlers",),
                     opcoes=(("galhada", "Galhada", C.antlers), ("ramo", "Ramo reto", ramo_reto), ("raiz", "Raiz enrolada", raiz_enrolada), ("copa", "Copa", copa))),
    "ambaro": dict(traco="resina", nome="Resina", sai=("resin_hair",),
                   opcoes=(("gotas", "Gotas e broto", C.resin_hair), ("bolha", "Bolha", resina_bolha), ("chifres", "Chifres", resina_chifres), ("respingo", "Respingo", resina_respingo))),
    "cinzento": dict(traco="orelhas", nome="Orelhas", sai=("bat_ears",),
                     opcoes=(("abertas", "Abertas", C.bat_ears), ("compridas", "Compridas", orelha_comprida), ("caidas", "Caídas", orelha_caida), ("redondas", "Redondas", orelha_redonda))),
    "glaciani": dict(traco="gelo", nome="Gelo", sai=("ice_crown",),
                     opcoes=(("leque", "Leque", C.ice_crown), ("lanca", "Lança", gelo_lanca), ("chifres", "Chifres", gelo_chifres), ("ourico", "Ouriço", gelo_ourico))),
    "lunari": dict(traco="lua", nome="Lua", sai=("moon_crest",), solta=True,
                   opcoes=(("crescente", "Crescente", C.moon_crest), ("berco", "Berço e estrela", lua_berco), ("eclipse", "Eclipse", lua_eclipse), ("fases", "Três fases", lua_fases))),
    "vultari": dict(traco="crista", nome="Crista", sai=("crista_leque",),
                    opcoes=(("leque", "Leque", C.crista_leque), ("penacho", "Penacho", penacho), ("tufos", "Tufos", tufos), ("gola", "Gola", gola_harpia))),
    "sibilantes": dict(traco="capuz", nome="Capuz", sai=("cobra_hood",),
                       opcoes=(("naja", "Naja", C.cobra_hood), ("vibora", "Víbora", vibora), ("babado", "Babado", babado), ("basilisco", "Basilisco", basilisco))),
    "musgari": dict(traco="cogumelos", nome="O que brota", sai=("cogumelos",),
                    opcoes=(("trio", "Trio", C.cogumelos), ("chapelao", "Chapelão", chapelao), ("prateleira", "Orelha-de-pau", orelha_de_pau), ("samambaia", "Samambaia", samambaia))),
    "pedrino": dict(traco="cristal", nome="Cristal", sai=("cristais",),
                    opcoes=(("veio", "Veio torto", C.cristais), ("coroa", "Coroa", junto(cristal_coroa, dorso(((0.45, 10.0, 2.4, 2.8), (-0.45, 10.0, -2.4, 2.8), (0.0, 9.0, 0.0, 3.4))))),
                            ("obelisco", "Obelisco", junto(cristal_obelisco, dorso(((0.0, 9.4, 0.2, 4.6),)))), ("geodo", "Geodo", junto(cristal_geodo, dorso(((0.3, 9.2, 1.4, 1.8), (-0.3, 8.6, -1.4, 1.6), (0.1, 7.6, 0.3, 1.8))))))),
    "ignari": dict(traco="chama", nome="Chama", sai=("chama",),
                   opcoes=(("fogueira", "Fogueira", C.chama), ("vela", "Vela", fogo_vela), ("chifres", "Chifres", fogo_chifres), ("juba", "Juba", fogo_juba))),
    "ferrugem": dict(traco="engrenagem", nome="Máquina", sai=("canos", "engrenagens"),
                     opcoes=(("engrenagem", "Engrenagens", junto(C.canos, C.engrenagens)), ("chamine", "Chaminé", chamine), ("lampada", "Lâmpada", lampada), ("antenas", "Antenas", antenas))),
    "umbrali": dict(traco="cacos", nome="Cacos", sai=("cacos",), solta=True,
                    opcoes=(("soltos", "Soltos", C.cacos), ("chifres", "Chifres", cacos_chifre), ("halo", "Halo", cacos_halo), ("coluna", "Coluna", cacos_coluna))),
    "velados": dict(traco="chapeu", nome="Chapéu do véu", sai=("disco",),
                    opcoes=(("disco", "Disco", C.disco), ("cone", "Cone", veu_cone), ("pontas", "Duas pontas", veu_duas_pontas), ("sino", "Sino de contas", veu_sino))),
    "brennan": dict(traco="chapeu", nome="Chapéu de couro", sai=("chapeu_couro",),
                    opcoes=(("pena", "Aba com pena", C.chapeu_couro), ("vaqueiro", "Vaqueiro", chapeu_vaqueiro), ("orelheira", "Orelheira", gorro_orelheira), ("capuz", "Capuz de bico", capuz_couro))),
    "marechal": dict(traco="pele_bicho", nome="Pele de bicho", sai=("cara_urso",),
                     opcoes=(("urso", "Urso", C.cara_urso), ("lobo", "Lobo", cara_lobo), ("javali", "Javali", cara_javali), ("bisao", "Bisão", cara_bisao))),
    "aurino": dict(traco="aro", nome="Luz", sai=("aro",), solta=True,
                   opcoes=(("sol", "Sol", C.aro), ("aneis", "Anéis", luz_aneis), ("leque", "Leque", luz_leque), ("estrela", "Estrela", luz_estrela))),
}


# ─── Corpo sem a peça e a camada dela ───

def boneco(sid, sexo="m", estagio=None, elemento=None):
    """Rig do corpo da espécie sem a peça."""
    p, spec = PECAS[sid], C.SPECIES[sid]
    st = estagio or p.get("estagio", 1)
    rig = spec["make"](st, elemento or p["elemento"]) if spec["elements"] else spec["make"](st)
    if sexo == "f" and "f" in C.OUTFITS.get(sid, {}):
        C.OUTFITS[sid]["f"](rig)
    rig.o["extras"] = tuple(f for f in rig.o["extras"] if f.__name__ not in p["sai"])
    return rig


def _pronto(rig, formas):
    """O desenho com os acertos de pixel do corpo, na ordem de chibi._frames_for."""
    for s in formas:
        s.outline = s.outline and not rig.o.get("flat")
    im = C.render(formas)
    if rig.o.get("hair_front"):
        im = C.hair_front(formas, im, rig)
    if rig.o.get("round_shoulder"):
        im = C.round_shoulders(im.copy(), rig.o["pal"])
    for fx in rig.o.get("post") or ():
        im = fx(im.copy())
    return im


def cena(rig, spec, acao, d, i):
    """(ângulo, pose, de lado, espelhado) de um quadro, nas mesmas vistas de chibi._frames_for."""
    n, pose_de = {a: (n, f) for a, n, _, _, f in C.species_actions(spec)}[acao]
    i %= n
    pose = C.decorate(pose_de(i, rig), rig, acao, i)
    lado = bool(rig.o.get("side_diag") and d in ("left", "right"))
    if lado and d == "right":
        pose = C.right_pose(pose, acao)
    elif not lado and d in C.HAND_BEHIND:
        pose = C.item_ahead(pose)
    return C.DIRS["down_left"] if lado else C.DIRS[d], pose, lado, lado and d == "right"


def desenha(rig, ang, pose, lado, espelho, fns):
    """[corpo sem a peça, camada de cada peça de fns] de um quadro."""
    rig.side_view, rig.mirror = lado, espelho
    corpo = rig.build(ang, pose)
    base = _pronto(rig, corpo)
    ims = [base] + [C._diff(base, _pronto(rig, corpo + rig.draw(fn, pose))) for fn in fns]
    rig.mirror = False
    if pose.get("flash"):
        ims = [C.white_flash(im) for im in ims]
    return [im.transpose(Image.FLIP_LEFT_RIGHT) for im in ims] if espelho else ims


def quadro(rig, spec, acao, d, i, fn):
    """(corpo sem a peça, camada da peça) de um quadro."""
    return desenha(rig, *cena(rig, spec, acao, d, i), (fn,))


# ─── Prévia e medidas ───

NOMES = {"dude": "Humano", "anao": "Anão", "mage": "Mago", "fairy": "Fada", "dragon": "Draco", "ribeirino": "Ribeirino", "salino": "Salino", "cauri": "Cauri",
         "verdanos": "Verdanos", "ambaro": "Âmbaro", "cinzento": "Cinzento", "glaciani": "Glaciani", "ferano": "Ferano", "lunari": "Lunari", "vultari": "Vultari",
         "sibilantes": "Sibilante", "musgari": "Musgari", "pedrino": "Pedrino", "ignari": "Ignari", "ferrugem": "Ferrugem", "umbrali": "Umbrali", "velados": "Velado",
         "brennan": "Brennan", "marechal": "Marechal", "aurino": "Aurino"}
CABELO = {"dude": ("dude", ("curto", "Curto"), ("moicano", "Moicano"), ("cacheado", "Cacheado"), ("rabo", "Rabo de cavalo")),
          "anao": ("anao", ("", "Natural"), ("careca", "Careca")),
          "mage": ("mage_1", ("curto", "Curto"), ("longo_m", "Longo"), ("espetado", "Espetado"), ("coque", "Coque"))}
FOLHAS = (("dude", "anao", "mage", "fairy", "dragon", "ribeirino", "salino", "cauri"),
          ("verdanos", "ambaro", "cinzento", "glaciani", "lunari", "vultari", "sibilantes"),
          ("musgari", "pedrino", "ignari", "ferrugem", "umbrali", "velados", "brennan", "marechal", "aurino"))
CEL, PE, ZOOM, GRAMA = (44, 58), (22, 52), 3, (104, 140, 84, 255)       # chão de cada boneco; o pé cai em PE
FOLGA = 14                         # a asa que passa do próprio chão aparece por cima do vizinho
with open(os.path.join(C.ROOT, "data/world/especies.json"), encoding="utf-8") as _f:
    _DADOS = json.load(_f)


TOM_NOVO = {"anao": [["", "Escura (nova)", "6e4632"]]}         # proposta: o anão só tem quatro peles


def _hex(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _opcoes(traco):
    return traco.get("opcoes", _DADOS["tons_cinza" if traco.get("quase_cinza") else "tons"])


def tom(c, v, base):
    """A cor c na opção v (hex ou [saturação, brilho]), como Aparencia._nova."""
    if isinstance(v, str):
        return tuple(min(255, round(a * n / max(1, b))) for a, b, n in zip(c, base, _hex(v)))
    m, s, w = colorsys.rgb_to_hsv(*(q / 255 for q in c))
    return tuple(round(q * 255) for q in colorsys.hsv_to_rgb(m, min(1.0, s * v[0]), min(1.0, w * v[1])))


def tons(sid):
    """[(nome, {cor da folha: cor nova})]: as opções de "pele"; os outros traços (menos os olhos)
    acompanham quando têm a opção de mesmo id, e ficam naturais quando não."""
    varia = _DADOS["especies"][sid]["varia"]
    out, peles = [], _opcoes(varia["pele"]) + TOM_NOVO.get(sid, [])
    for oid, nome, valor in peles:
        tab = {}
        for t, x in varia.items():
            v = valor if t == "pele" else next((x[2] for x in _opcoes(x) if x[0] == oid), None)
            if t == "olhos" or v is None:
                continue
            base = _hex(x["de"][0][0])
            for rampa in x["de"]:
                for h in rampa:
                    tab[_hex(h)] = tom(_hex(h), v, base)
        out.append((nome.replace("Tom ", ""), tab))
    return out


def pinta(im, tab):
    im, px = im.copy(), None
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            c = px[x, y]
            if c[3]:
                px[x, y] = tab.get(c[:3], c[:3]) + (c[3],)
    return im


def _recorta(im, pe):
    x, y = pe
    return im.crop((x - PE[0] - FOLGA, y - PE[1], x - PE[0] + CEL[0] + FOLGA, y - PE[1] + CEL[1]))


def _folha_jogo(nome, linha):
    p = os.path.join(C.OUT_DIR, nome)
    with open(p + ".json", encoding="utf-8") as f:
        m = json.load(f)
    (cw, ch), r = m["cell"], m["anims"][linha]["row"]
    with Image.open(p + ".png") as im:
        return _recorta(im.convert("RGBA").crop((0, r * ch, cw, (r + 1) * ch)), m["anchor"])


def estilos_de(sid):
    """[(nome, frente, lado)]: cabelos de hoje para quem os mantém, peças para os outros."""
    out = []
    if sid in CABELO:
        corpo, *cortes = CABELO[sid]
        for c, nome in cortes:
            vistas = []
            for d in ("down", "left"):
                im = _folha_jogo(corpo, "idle_" + d)
                if c != "careca":
                    im.alpha_composite(_folha_jogo("equip/hair_" + corpo + ("_" + c if c else ""), "idle_" + d))
                vistas.append(im)
            out.append((nome, *vistas))
        return out
    rig = boneco(sid)
    for _, nome, fn in PECAS[sid]["opcoes"]:
        vistas = []
        for d in ("down", "left"):
            a, b = quadro(rig, C.SPECIES[sid], "idle", d, 0, fn)
            a.alpha_composite(b)
            vistas.append(_recorta(a, C.FOOT_PX))
        out.append((nome, *vistas))
    return out


def _fonte(n):
    try:
        return ImageFont.truetype("arial.ttf", n)
    except OSError:
        return ImageFont.load_default(n)


def folha(ids, arquivo):
    """Por povo: em cima os estilos (frente e lado), embaixo os tons."""
    cw, ch, vao = CEL[0] * ZOOM, CEL[1] * ZOOM, 8
    larg, passo = 8 * cw + 5 * vao, 54 + ch + 38 + ch + 38 + 26
    o = Image.new("RGB", (larg, passo * len(ids)), (24, 24, 30))
    dr = ImageDraw.Draw(o)

    def cola(x, y, *ims):
        t = Image.new("RGBA", (CEL[0] * len(ims) + 2 * FOLGA, CEL[1]), GRAMA)
        for j, im in enumerate(ims):
            t.alpha_composite(im, (j * CEL[0], 0))
        t = t.crop((FOLGA, 0, t.width - FOLGA, CEL[1])).convert("RGB")
        o.paste(t.resize((t.width * ZOOM, ch), 0), (x, y))

    def rotulo(txt, x, y, w, cor=(232, 232, 232)):
        f = _fonte(26)
        dr.text((x + (w - dr.textlength(txt, font=f)) / 2, y), txt, font=f, fill=cor)
    for n, sid in enumerate(ids):
        y, lista = n * passo, estilos_de(sid)
        dr.text((10, y + 8), NOMES[sid], font=_fonte(36), fill=(246, 226, 180))
        dr.text((22 + dr.textlength(NOMES[sid], font=_fonte(36)), y + 17), "Cabelo: fica o de hoje" if sid in CABELO else PECAS[sid]["nome"], font=_fonte(26), fill=(170, 176, 186))
        y += 54
        for i, (nome, frente, lado) in enumerate(lista):
            x = vao + i * (2 * cw + vao)
            cola(x, y, frente, lado)
            rotulo(nome, x, y + ch + 3, 2 * cw)
        y += ch + 38
        ts = tons(sid)
        # frente dos tons; quem tem mais de um estilo mostra o 1º
        w = (larg - vao) // len(ts)
        for i, (nome, tab) in enumerate(ts):
            cola(vao + i * w + (w - vao - cw) // 2, y, pinta(lista[0][1], tab))
            rotulo(nome, vao + i * w, y + ch + 3, w - vao, (200, 206, 214))
    o.save(arquivo, optimize=True)


ANIMAIS = (("", "Lobo (o de hoje)"), ("felino", "Felino"), ("cervo", "Cervo"), ("javali", "Javali"), ("urso", "Urso"), ("raposa", "Raposa"))


def ferano(animal, sexo):
    rig = C.SPECIES["ferano"]["make"](1)
    of = "_".join(q for q in ("f" if sexo == "f" else "", animal) if q)
    if of:
        C.OUTFITS["ferano"][of](rig)
    return rig


def folha_feranos(saida):
    """feranos.png: cada animal nas 8 direções (m e f) e nos 5 tons, e a máquina do Ferrugem; feranos.gif: andando."""
    vazio, spec, z, (w, h), vao = lambda rig, pose: None, C.SPECIES["ferano"], ZOOM, (44, 54), 8
    dirs = ("down", "down_left", "left", "up_left", "up", "up_right", "right", "down_right")
    larg = 8 * w * z + 2 * vao

    def cela(ims, corte=(w, h)):
        t = Image.new("RGBA", (corte[0] * len(ims), corte[1]), GRAMA)
        for i, im in enumerate(ims):
            x, y = C.FOOT_PX
            t.alpha_composite(im.crop((x - corte[0] // 2, y - corte[1] + 5, x + corte[0] // 2, y + 5)), (i * corte[0], 0))
        return t.convert("RGB").resize((t.width * z, t.height * z), 0)

    faixas = []                                                 # (altura, título, [(x, imagem, rótulo)])
    for animal, nome in ANIMAIS:
        m = ferano(animal, "m")
        for sexo, rig in (("Macho", m), ("Fêmea", ferano(animal, "f"))):
            faixas.append((nome if sexo == "Macho" else "", [(vao, cela([quadro(rig, spec, "idle", d, 0, vazio)[0] for d in dirs]), sexo)]))
        pele = [c for k in C.TRACOS["ferano"]["pele"] for c in m.o["pal"][k]]
        frente, passo = quadro(m, spec, "idle", "down", 0, vazio)[0], (larg - vao) // 5
        faixas.append(("", [(vao + i * passo, cela([pinta(frente, {c: tom(c, v, c) for c in pele})]), rot.replace("Tom ", "")) for i, (_, rot, v) in enumerate(_opcoes(_DADOS["especies"]["ferano"]["varia"]["pele"]))]))
    rig, vistas = boneco("ferrugem"), ("down", "left", "up")
    for i, (_, nome, fn) in enumerate(PECAS["ferrugem"]["opcoes"]):
        pares = [quadro(rig, C.SPECIES["ferrugem"], "idle", d, 0, fn) for d in vistas]
        im = cela([Image.alpha_composite(a, b) for a, b in pares])
        if i % 2 == 0:
            faixas.append(("" if i else "Ferrugem: Lâmpada no lugar da Chave de corda", []))
        faixas[-1][1].append((vao + (i % 2) * (im.width + 2 * w * z), im, nome))
    o = Image.new("RGB", (larg, sum(h * z + 38 + (52 if t else 0) for t, _ in faixas)), (24, 24, 30))
    dr, y = ImageDraw.Draw(o), 0
    for titulo, ims in faixas:
        if titulo:
            dr.text((10, y + 6), titulo, font=_fonte(36), fill=(246, 226, 180))
            y += 52
        for x, im, rot in ims:
            o.paste(im, (x, y))
            dr.text((x + (min(im.width, larg) - dr.textlength(rot, font=_fonte(26))) / 2, y + h * z + 2), rot, font=_fonte(26), fill=(220, 224, 230))
        y += h * z + 38
    o.save(os.path.join(saida, "feranos.png"), optimize=True)
    n, fps = next((n, f) for a, n, f, _, _ in C.species_actions(spec) if a == "walk")
    rigs, quadros = [ferano(a, "mf"[i % 2]) for i, (a, _) in enumerate(ANIMAIS)], []
    for i in range(n):
        q = Image.new("RGB", (6 * w * z, 3 * h * z))
        for j, d in enumerate(("down", "left", "up_right")):
            q.paste(cela([quadro(r, spec, "walk", d, i, vazio)[0] for r in rigs]), (0, j * h * z))
        quadros.append(q.quantize(128, dither=0))
    quadros[0].save(os.path.join(saida, "feranos.gif"), save_all=True, append_images=quadros[1:], duration=round(1000 / fps), loop=0)


def _ilhas(a, b):
    """Pixels da peça em pedaços que não encostam no corpo (nem, por outro pedaço, nele)."""
    pa, pb, (w, h) = a.load(), b.load(), a.size
    resto = {(x, y) for x in range(w) for y in range(h) if pb[x, y][3]}
    corpo = {(x, y) for x in range(w) for y in range(h) if pa[x, y][3]}
    solto = 0
    while resto:
        fila, bloco = [resto.pop()], []
        while fila:
            x, y = fila.pop()
            bloco.append((x, y))
            for q in ((x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                if q in resto:
                    resto.remove(q)
                    fila.append(q)
        if not any((x + i, y + j) in corpo for x, y in bloco for i in (-1, 0, 1) for j in (-1, 0, 1)):
            solto += len(bloco)
    return solto


ACOES = (("idle", (0,)), ("walk", (1, 4)), ("run", (0, 2)), ("attack", (2, 3)))


def mede(sid):
    """Igual à folha de hoje na 1ª opção; peça presa nas 8 direções; estilos diferentes entre si; cores da espécie."""
    p, spec, pior, ruim = PECAS[sid], C.SPECIES[sid], [], 0
    for sexo in ("m", "f") if "f" in C.OUTFITS.get(sid, {}) else ("m",):
        for st in range(1, spec["stages"] + 1):
            rig = boneco(sid, sexo, st)
            cheio = spec["make"](st, p["elemento"]) if spec["elements"] else spec["make"](st)
            if sexo == "f":
                C.OUTFITS[sid]["f"](cheio)
            antes = {}
            for oid, nome, fn in p["opcoes"]:
                sil = {}
                for d in C.DIRS:
                    for acao, qs in ACOES:
                        for i in qs:
                            a, b = quadro(rig, spec, acao, d, i, fn)
                            t = a.copy()
                            t.alpha_composite(b)
                            if oid == p["opcoes"][0][0]:
                                q, _ = quadro(cheio, spec, acao, d, i, lambda rig, pose: None)
                                antes[acao, d, i] = sum(u != v for u, v in zip(q.getdata(), t.getdata()))
                            solto = _ilhas(a, b)
                            if solto and not p.get("solta"):
                                pior.append((solto, f"{sexo}{st} {nome} {acao}_{d} {i}"))
                            if not b.getbbox() and not p.get("solta"):
                                pior.append((99, f"{sexo}{st} {nome} {acao}_{d} {i} SUMIU"))
                            if acao == "idle" and d in ("down", "left"):
                                sil[d] = {k for k, v in enumerate(t.getdata()) if v[3]}
                p.setdefault("_sil", {})[sexo, st, nome] = sil
            ruim += sum(antes.values())
    dif = []
    chaves = list(p["_sil"])
    for i, a in enumerate(chaves):
        for b in chaves[i + 1:]:
            if a[:2] == b[:2]:
                dif += [(len(p["_sil"][a][d] ^ p["_sil"][b][d]), f"{a[2]} x {b[2]} {d} {a[0]}{a[1]}") for d in ("down", "left")]
    pior.sort(reverse=True)
    print(f"{sid}: 1ª opção difere de hoje em {ruim} px; pedaço solto em {len(pior)} quadros {pior[:4]}; silhuetas mais parecidas {sorted(dif)[:2]}", flush=True)


def main(saida, ids):
    os.makedirs(saida, exist_ok=True)
    if ids:
        for sid in ids:
            folha_feranos(saida) if sid == "ferano" else mede(sid)
        return
    for n, grupo in enumerate(FOLHAS):
        folha(grupo, os.path.join(saida, f"estilos_25_{n + 1}.png"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
