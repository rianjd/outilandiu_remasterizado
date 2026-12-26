#!/usr/bin/env python3
"""A morte e o desmaio dos outros povos e dos goblins, pela tabela aprovada (o corpo solto é o de mortes.py, a classe Povo é a de mortes_povos.py).

As quedas partem dos mesmos quadros-chave (K), vistos de lado; cada povo troca o tempo, a pose final e a matéria do corpo.
"""
import math

import chibi
import mortes as M
from chibi import Capsule, Dots, Ellipse, Poly, Tube
from mortes import LADO_, Mundo, Quadro
from mortes_povos import Povo, cor, muda_formas

e = lambda t, base=None, **k: (t, dict(base or {}, **k))

# ─── Quadros-chave, da vista de lado (cai para a esquerda da tela) ───────────
K = dict(
    golpe=dict(bacia=(0.5, 4.7, -0.2), cima=(0.26, 1, -0.10), cab=(-14, 0, 0), md=(-3.6, 8.0, -2.0), me=(4.6, 6.8, 2.6), gume=(-0.7, 0.8, 0.1), luz=0.45),
    dobra=dict(luz=0, bacia=(0.3, 4.5, 0), cima=(-0.22, 1, 0.10), cab=(4, 0, 0), me=(-2.0, 6.4, 2.6), md=(-4.4, 5.0, -1.6), pe=(1.9, 1.2, 1.1), pd=(-1.7, 1.2, -1.0), gume=(-0.75, -0.6, 0.1)),
    cede=dict(bacia=(0.4, 3.7, 0), cima=(-0.28, 1, 0.12), cab=(6, 0, 0), md=(-4.8, 4.0, -1.4), pd=(-0.6, 1.2, -1.0), pe=(2.6, 1.2, 1.1), gume=(-0.85, -0.5, 0.1)),
    joelhos=dict(bacia=(0.4, 2.8, 0), cima=(-0.14, 1, 0.07), cab=(10, 0, 0), me=(-1.6, 3.6, 3.2), md=(-3.8, 3.2, -1.6), pd=(2.6, 0.9, -1.2), pe=(3.0, 0.9, 1.2), arma=(-7.6, 0.6, 8.4), gume=(0.95, 0.03, 0.20), po=(-0.4, 0.6, 0.7)),
    # dos joelhos para o lado, de rosto para quem olha
    pende=dict(bacia=(0.3, 2.7, 0), cima=(-0.66, 0.78, 0.0), frente=(-0.5, -0.3, 0.8), cab=(18, 6, 0), me=(-3.6, 2.0, 3.8), md=(-5.0, 2.0, -1.8), chao=0.5),
    lado=dict(bacia=(0.0, 2.4, 0), cima=(-0.99, 0.04, 0.06), frente=(-0.1, -0.1, 1), cab=(6, 10, 0), me=(-4.6, 2.6, 4.6), md=(-6.4, 0.8, 4.0), pd=(4.2, 0.9, 0.6), pe=(4.0, 2.4, 1.6), jd=(-0.4, 0, 1), je=(-0.4, 0.4, 1), chao=1.0, olhos=0, po=(-6, 0.8, 1.0)),
    lado_quica=dict(bacia=(0.0, 2.5, 0), cima=(-0.99, 0.11, 0.06), cab=(2, 4, 0)),
    lado_solta=dict(bacia=(0.0, 2.3, 0), cima=(-0.99, 0.03, 0.06), cab=(4, 10, 0), me=(-3.6, 0.9, 5.8), pd=(6.0, 0.9, -0.8), pe=(4.8, 1.0, 4.0), largada=0.2),
    lado_fim=dict(me=(-3.0, 0.8, 6.4), pd=(6.6, 0.9, -1.2), pe=(5.2, 0.9, 4.4)),
    # dos joelhos para a frente, de peito no chão
    vai=dict(bacia=(0.2, 2.8, 0), cima=(-0.70, 0.75, 0.10), frente=(-0.7, -0.5, 0.5), cab=(-4, 0, 0), me=(-7.4, 1.8, 2.8), md=(-7.4, 2.6, -1.0), cd=(0.2, 0.6, -1), ce=(0.2, 0.6, 1), chao=0.5),
    chega=dict(bacia=(-0.2, 2.7, 0), cima=(-0.92, 0.40, 0.12), frente=(-0.4, -0.9, 0.35), cab=(-10, 0, 0), me=(-8.6, 0.9, 3.8), md=(-8.0, 0.9, -2.8), pd=(3.0, 1.0, -1.4), pe=(3.2, 1.0, 1.4), chao=0.8),
    peito=dict(bacia=(-0.6, 2.4, 0), cima=(-0.99, 0.02, 0.14), frente=(0, -0.92, 0.40), cab=(-14, 0, -16), me=(-9.6, 0.8, 4.6), md=(-8.4, 0.8, -4.0), pd=(2.6, 1.8, -1.2), pe=(2.9, 1.6, 1.5), jd=(0, -1, 0), je=(0, -1, 0.2), chao=1.0, olhos=0, po=(-7, 0.6, 1.2)),
    peito_quica=dict(cima=(-0.99, 0.09, 0.14), cab=(-14, 0, -30)),
    peito_solta=dict(bacia=(-0.4, 2.2, 0), cima=(-0.99, 0.0, 0.14), cab=(-6, 0, -42), me=(-6.0, 0.8, 7.0), md=(-10.0, 0.8, -4.6), pd=(6.6, 1.0, -2.8), pe=(5.4, 1.0, 4.0), jd=(0, 0.3, -1), je=(0, 0.3, 1), largada=0.3),
    peito_fim=dict(cab=(-8, 0, -48), me=(-5.0, 0.7, 7.4), pd=(7.6, 0.9, -3.4), pe=(6.2, 0.9, 4.8)),
    # para trás, de costas no chão e a cabeça à direita
    recua=dict(luz=0, bacia=(0.6, 4.5, 0), cima=(0.24, 1, -0.08), cab=(-6, 0, 0), me=(-1.4, 7.0, 3.6), md=(-3.4, 6.6, -2.2), pd=(-1.8, 1.2, -1.0), pe=(1.4, 1.2, 1.1), gume=(-0.7, 0.4, 0.1)),
    falta=dict(bacia=(1.4, 3.5, 0), cima=(0.36, 0.95, -0.08), cab=(6, 0, 0), me=(1.4, 5.0, 4.0), md=(0.0, 5.2, -3.0), pd=(-2.4, 1.1, -1.1), pe=(-0.4, 1.1, 1.2), jd=(-0.7, 1, 0), je=(-0.7, 1, 0.2), arma=(-7.0, 2.0, 8.0), gume=(0.95, 0.2, 0.2), chao=0.2),
    senta=dict(bacia=(1.6, 2.4, 0), cima=(0.60, 0.82, -0.04), cab=(12, 0, 0), me=(5.4, 1.4, 4.0), md=(4.6, 1.4, -3.2), pd=(-3.0, 1.0, -1.2), pe=(-2.4, 1.0, 1.4), arma=(-8.0, 0.5, 9.0), gume=(0.98, 0.03, 0.15), chao=0.6, po=(1.6, 0.8, 0.8)),
    deita=dict(bacia=(0.8, 2.3, 0), cima=(0.93, 0.34, 0.04), frente=(-0.3, 0.9, 0.3), cab=(16, 0, 0), me=(5.0, 1.0, 5.4), md=(5.4, 1.0, -4.6), pd=(-4.0, 1.0, -1.4), pe=(-3.4, 1.0, 2.0), chao=0.9),
    costas=dict(bacia=(0.4, 2.2, 0), cima=(0.995, 0.0, 0.08), frente=(0, 0.86, 0.5), cab=(0, 0, 0), me=(4.6, 0.8, 6.4), md=(6.0, 0.8, -5.0), pd=(-5.0, 1.0, -1.8), pe=(-4.4, 1.0, 2.6), jd=(0, 1, 0), je=(0, 1, 0.3), chao=1.0, olhos=0, po=(7, 0.6, 1.0)),
    costas_quica=dict(cima=(0.99, 0.08, 0.08), cab=(8, 0, 0)),
    costas_solta=dict(cima=(0.995, 0.0, 0.08), cab=(0, 0, 14), me=(3.6, 0.8, 7.2), pd=(-6.6, 0.9, -2.4), pe=(-5.8, 0.9, 3.4), largada=0.3),
    costas_fim=dict(cab=(-2, 0, 20), me=(3.2, 0.7, 7.6), pd=(-7.4, 0.9, -2.8), pe=(-6.4, 0.9, 4.0)),
    # desmaio: dobra sobre os braços
    enrola1=dict(bacia=(0.9, 2.7, 0), cima=(-0.62, 0.80, 0.16), cab=(10, 0, 0), me=(-5.2, 1.6, 3.2), md=(-6.0, 1.6, -1.6), chao=0.5, saia=30),
    enrola2=dict(bacia=(1.8, 2.5, -0.6), cima=(-0.95, 0.24, 0.10), frente=(-0.2, -0.1, 1), cab=(16, 0, 0), me=(-4.6, 1.4, 4.4), md=(-5.6, 0.8, 4.4), pd=(2.0, 0.9, 2.8), pe=(2.6, 1.6, 2.4), jd=(-1, 0, 1), je=(-1, 0.2, 1), chao=1.0, olhos=0, saia=74, po=(-5, 0.8, 0.6)),
    enrola3=dict(bacia=(1.8, 2.4, -0.6), cima=(-0.97, 0.15, 0.12), cab=(14, 0, -14), pd=(0.6, 0.9, 4.0), pe=(1.2, 1.8, 3.6), saia=92),
)
SUAVE = dict(po=None)
JOELHOS = [e(1.0, K["golpe"]), e(1.2, K["dobra"]), e(1.0, K["cede"]), e(1.6, K["joelhos"])]
DE_LADO = [e(0.9, K["pende"]), e(0.7, K["lado"]), e(0.9, K["lado_quica"]), e(1.4, K["lado_solta"]), e(6.0, K["lado_fim"])]
DE_PEITO = [e(0.8, K["vai"]), e(0.9, K["chega"]), e(0.7, K["peito"]), e(0.9, K["peito_quica"]), e(1.2, K["peito_solta"]), e(6.0, K["peito_fim"])]
DE_COSTAS = [e(1.0, K["golpe"]), e(1.2, K["recua"]), e(1.0, K["falta"]), e(0.9, K["senta"]), e(0.8, K["deita"]), e(0.7, K["costas"]), e(0.9, K["costas_quica"]), e(1.2, K["costas_solta"]), e(6.0, K["costas_fim"])]
ENROLA = [e(1.0, K["enrola1"]), e(1.0, K["enrola2"]), e(1.6, K["enrola3"])]


def com(lista, *mudas):
    """A lista de passos com o que cada um tem a mais: None = igual; número = outro tempo; dict = mudanças ("t" = tempo)."""
    out = []
    for (t, q), m in zip(lista, (*mudas, *(None,) * len(lista))):
        m = {"t": m} if isinstance(m, (int, float)) else dict(m or {})
        out.append((m.pop("t", t), dict(q, **m)))
    return out


def tabua(graus, y=0.0, x=0.0, mao=((-2.9, 5.5, -2.4), (2.6, 5.5, 2.7)), cab=(0, 0, 0), chao=None, rola=0.0, pe=1.2):
    """O corpo duro, inteiro, girado em volta do pé: graus > 0 = para a direita da tela. rola = quanto já virou o peito para quem olha."""
    a = math.radians(graus)
    c, s = math.cos(a), math.sin(a)
    v = lambda p: (p[0] * c + p[1] * s + x, max(0.9, p[1] * c - p[0] * s + y), p[2])
    f = (-0.707 * (1 - rola), 0, 0.707 + 0.3 * rola)
    g = lambda p: (p[0] * c + p[1] * s, p[1] * c - p[0] * s, p[2])
    return dict(bacia=v((0, 4.8, 0)), cima=g((0, 1, 0)), frente=g(f), pd=v((-1.06 * (1 - rola), pe, -1.06)), pe=v((1.06 * (1 - rola), pe, 1.06)), md=v(mao[0]), me=v(mao[1]), cab=cab,
                jd=g((-1, 0, 0.5)), je=g((-1, 0, 0.8)), cd=g((0.6, 0, -1)), ce=g((1, 0, 0.2)), chao=min(1.0, abs(graus) / 80) if chao is None else chao)


def ponto(rig, p):
    return rig.P(Mundo(p))


def bola(rig, p, rx, ry, tons, grupo, d=0.0, chato=False):
    """Coisa pequena no chão, fora do corpo."""
    s = Ellipse(ponto(rig, p), rx, ry, tons if len(tons) > 1 else tons * 2, rig.depth(Mundo(p)) + d, group=grupo, shade=not chato)
    s.outline = False
    return s


def cai_formas(rig, formas, u, para, achata=1.0, cresce=1.0):
    """Leva um grupo de formas da tela, do lugar delas (u=0) até o ponto `para` do chão (u=1), caindo com aceleração."""
    if not formas or u <= 0:
        return formas
    xs, ys = zip(*(p for f in formas for p in pontos(f)))
    c = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
    x, y = ponto(rig, para)
    k, kx = 1 + (achata - 1) * u, 1 + (cresce - 1) * u
    muda_formas(formas, lambda p: (c[0] + (x - c[0]) * u + (p[0] - c[0]) * kx, c[1] + (y - c[1]) * u * u + (p[1] - c[1]) * k), kx, k)
    if u > 0.6:
        for f in formas:
            f.depth = rig.depth(Mundo(para)) + 0.01 * formas.index(f) + 3
    return formas


def pontos(f):
    if isinstance(f, Ellipse):
        return [(f.c[0] - f.rx, f.c[1] - f.ry), (f.c[0] + f.rx, f.c[1] + f.ry)]
    if isinstance(f, Capsule):
        return [f.a, f.b]
    return f.pts


def por_grupo(formas):
    out = {}
    for f in formas:
        out.setdefault(str(f.group), []).append(f)
    return out


# ─── Os povos ────────────────────────────────────────────────────────────────

class Mago(Povo):
    """Agarra-se ao cajado e desce por ele."""
    passo, arma, igual = 0.115, "cajado_carvalho", 4
    base = dict(LADO_, md=(-4.6, 6.6, -1.6), gume=(0.05, 1, 0))
    morte = [e(1.0, K["golpe"], md=(-3.4, 7.2, -2.0), gume=(0.2, 1, 0)), e(1.3, K["dobra"], md=(-4.4, 8.0, -1.4), me=(-3.6, 6.6, 1.0), gume=(-0.05, 1, 0)),
             e(1.4, K["cede"], md=(-4.4, 7.4, -1.2), me=(-3.8, 5.8, 0.8), gume=(-0.08, 1, 0)), e(2.0, K["joelhos"], md=(-4.2, 6.8, -1.0), me=(-3.8, 5.0, 0.8), cab=(18, 0, 0), arma=None, gume=(-0.10, 1, 0)),
             e(1.3, cab=(26, 0, 0), md=(-4.2, 5.4, -1.0), me=(-3.2, 3.6, 1.6), arma=(-5.6, 4.0, 6.0), gume=(0.25, 1, 0.1)),
             *com(DE_LADO, dict(arma=(-6.4, 2.0, 8.0), gume=(0.8, 0.5, 0.2)), dict(arma=(-7.6, 0.5, 9.4), gume=(0.98, 0.03, 0.12), pd=(3.4, 0.9, 1.4), pe=(3.0, 2.2, 2.2), saia=40),
                  dict(saia=46), dict(pd=(4.0, 0.9, 1.2), pe=(3.2, 1.4, 3.4), saia=50), dict(pd=(4.2, 0.9, 1.0), pe=(3.4, 1.2, 3.6)))]
    desmaio = com(ENROLA, dict(arma=(-7.0, 1.6, 8.0), gume=(0.8, 0.4, 0.2)), dict(arma=(-9.0, 0.5, 9.6), gume=(0.98, 0.03, 0.12)))


class Ribeirino(Povo):
    """Amolece como peixe fora d'água: escorrega de lado, sem baque, e as brânquias param."""
    passo, arma, igual = 0.115, "espada_ferro", 3
    base = dict(LADO_, murcho=1.0)
    morte = [e(1.0, K["golpe"], cab=(-16, 6, 0)), e(1.4, K["dobra"], cima=(-0.16, 1, 0.08), cab=(10, -8, 0)), e(1.4, K["cede"], cima=(-0.10, 1, 0.10), cab=(16, 8, 0), murcho=0.9, me=(-1.2, 4.4, 3.2), md=(-4.0, 3.6, -2.0)),
             e(1.4, bacia=(0.2, 2.8, 0.2), cima=(-0.36, 0.95, 0.12), cab=(18, 14, 0), me=(-2.0, 2.6, 4.0), md=(-4.8, 2.4, -2.0), pd=(2.2, 0.9, -0.6), pe=(2.6, 0.9, 1.6), arma=(-7.6, 0.6, 8.4), gume=(0.95, 0.03, 0.2), murcho=0.8, chao=0.25),
             e(1.2, K["pende"], cab=(14, 16, 0), chao=0.6, murcho=0.7), e(1.2, K["lado"], po=None, cima=(-0.97, 0.18, 0.08), cab=(0, 14, 0), murcho=0.62),
             e(1.4, K["lado_solta"], cab=(-4, 12, 0), murcho=0.55, largada=0.4, pd=(6.6, 0.9, -0.4), pe=(5.6, 0.9, 3.6)), e(1.4, K["lado_fim"], murcho=0.5, largada=0.5, me=(-4.6, 0.7, 6.6), pd=(7.6, 0.9, -0.8), pe=(6.4, 0.9, 3.8)), e(6.0, murcho=0.5)]
    desmaio = com(DE_LADO[:1] + ENROLA[1:], dict(cima=(-0.5, 0.86, 0.1), murcho=0.85), dict(murcho=0.8, po=None), dict(murcho=0.8))

    def traco(self, rig, est, formas):
        k = est["murcho"] + 0.12 * est["folego"]                # as plumas caem para a nuca e encolhem
        for g, fs in por_grupo(formas).items():
            raiz = pontos(fs[0])[0]
            muda_formas(fs, lambda p: (raiz[0] + (p[0] - raiz[0]) * k, raiz[1] + (p[1] - raiz[1]) * k + (1 - k) * 0.9 * abs(p[0] - raiz[0])), k, k)
        return formas


class Salino(Povo):
    """Cai de costas, devagar, como maré baixando; o corpo seca e fica o sal em volta."""
    passo, arma, igual = 0.13, "espada_ferro", 2
    base = dict(LADO_, sal=0.0, seco=0.0)
    morte = com(DE_COSTAS, None, 1.4, 1.3, dict(t=1.2, po=None), 1.1, dict(po=(7, 0.6, 0.5), sal=0.25, seco=0.34), dict(sal=0.5, seco=0.34), dict(sal=0.8, seco=0.67), dict(sal=1.0, seco=1.0))
    desmaio = [e(1.2, K["cede"]), e(1.4, K["joelhos"]), *ENROLA]

    def pecas(self, rig, est):
        for k in ("skin", "boots"):
            self.tinge(rig, k, (198, 206, 204), 0.36 * est["seco"])
        return super().pecas(rig, est)

    def extra(self, rig, est):
        n, out = est["sal"], []
        if not n:
            return out
        for j in range(26):                                     # crosta em roda do corpo, mais larga do lado da cabeça
            t = math.tau * j / 26 + 0.35 * math.sin(j * 2.3)
            if (j * 7) % 26 / 26 > n:
                continue
            x, z = 2.6 + math.cos(t) * (10.6 + 0.9 * math.sin(j * 1.7)), 0.8 + math.sin(t) * (7.6 + 0.8 * math.cos(j * 2.9))
            out.append(bola(rig, self.no_chao(est, (x, 0.0, z)), 1.5 + 0.6 * math.sin(j * 1.3), 0.62, ((240, 242, 240), (240, 242, 240)) if j % 3 else ((206, 214, 220),) * 2, "sal", d=-20, chato=True))
        return out


class Cauri(Povo):
    """As pernas falham, fecha os braços; a carapaça bate e balança uma vez."""
    passo, arma, igual = 0.11, "machado", 4
    morte = JOELHOS + com(DE_PEITO, dict(me=(-3.4, 2.2, 3.0), md=(-4.0, 2.2, -1.6)), dict(me=(-4.6, 1.2, 2.6), md=(-5.0, 1.2, -1.8)),
                          dict(me=(-5.0, 0.9, 2.4), md=(-5.4, 0.9, -1.8), cab=(6, 0, -8), po=(-4, 0.8, 1.8), treme=1, pd=(2.2, 1.0, -1.0), pe=(2.4, 1.0, 1.3)),
                          dict(cima=(-0.98, 0.10, 0.14), frente=(0.0, -0.8, 0.62), cab=(8, 0, -10)), dict(cima=(-0.99, 0.0, 0.14), frente=(0, -0.99, 0.10), me=(-5.4, 0.8, 2.8), md=(-5.8, 0.8, -2.2), cab=(12, 0, -10), pd=(3.4, 0.9, -1.2), pe=(3.2, 0.9, 1.8), largada=0.0),
                          dict(frente=(0, -0.94, 0.34), me=(-5.4, 0.8, 3.0), md=(-5.8, 0.8, -2.2), cab=(12, 0, -12), pd=(3.6, 0.9, -1.4), pe=(3.4, 0.9, 2.0)))
    desmaio = com(ENROLA, dict(chao=0.5), dict(po=(-4, 0.8, 1.2)))


class Verdano(Povo):
    """Ajoelha e enrijece, como tronco; a galhada perde as folhas, que caem depois dele."""
    passo, arma, igual = 0.12, "cajado_carvalho", 4
    base = dict(LADO_, md=(-4.6, 6.6, -1.6), gume=(0.05, 1, 0), folhas=0.0)
    morte = [*com(JOELHOS, dict(gume=(0.2, 1, 0)), dict(gume=(-0.1, 1, 0)), dict(gume=(-0.3, 1, 0)), dict(t=1.8, cab=(4, 0, 0), arma=(-7.4, 1.4, 8.0))), e(1.8, cima=(-0.02, 1, 0.02), cab=(-6, 0, 0), me=(-1.0, 4.6, 3.4), md=(-3.0, 4.4, -2.2)),
             e(0.9, cima=(-0.46, 0.89, 0.02), bacia=(0.2, 2.8, 0), me=(-3.6, 3.6, 3.6), md=(-5.4, 3.2, -1.8), chao=0.4), e(0.6, cima=(-0.86, 0.50, 0.02), frente=(-0.5, -0.2, 0.86), bacia=(0.0, 2.7, 0), me=(-5.2, 2.4, 4.0), md=(-7.0, 1.6, -0.6), chao=0.8),
             e(0.8, K["lado"], cab=(-4, 4, 0), folhas=0.2, po=(-6, 0.8, 1.1), pd=(3.4, 0.9, -0.6), pe=(3.6, 2.2, 1.4)), e(0.9, K["lado_quica"], cab=(-6, 2, 0), folhas=0.45), e(1.4, K["lado"], po=None, cab=(-4, 5, 0), folhas=0.75, pd=(3.6, 0.9, -0.6), pe=(3.8, 1.8, 1.8)), e(6.0, folhas=1.0)]
    desmaio = com(ENROLA, dict(arma=(-8.6, 0.5, 9.0), gume=(0.98, 0.03, 0.12)), dict(arma=(-9.4, 0.5, 9.6)))

    def extra(self, rig, est):
        out, pal = [], rig.o["pal"]
        for j in range(round(11 * est["folhas"])):
            x, z = -8.5 + 11.0 * math.cos(j * 2.39), 2.4 + 7.4 * math.sin(j * 2.39)
            x, y = ponto(rig, self.no_chao(est, (x, 0.0, z)))
            v, d, tom = -1 if j % 2 else 1, 39 if z > 2 else -20, pal["leaf" if j % 3 else "mantle"]
            out += [Poly([(x - 1.8 * v, y + 0.5), (x - 0.3 * v, y - 0.8), (x + 1.8 * v, y - 0.3), (x + 0.3 * v, y + 0.9)], (tom[0],) * 2, d, group="solta%d" % j, shade=False),
                    Poly([(x - 0.3 * v, y - 0.1), (x + 1.8 * v, y - 0.3), (x + 0.3 * v, y + 0.9)], (tom[1],) * 2, d + 0.1, group="solta%d" % j, shade=False)]
        return out


class Ambaro(Povo):
    """De joelhos, com a mão no peito; a resina escorre e endurece em dourado."""
    passo, arma, igual = 0.13, "cajado_carvalho", 4
    base = dict(LADO_, md=(-4.6, 6.6, -1.6), gume=(0.05, 1, 0), ambar=0.0)
    morte = [*com(JOELHOS, dict(gume=(0.2, 1, 0)), dict(gume=(-0.1, 1, 0)), dict(gume=(-0.3, 1, 0)), dict(t=1.8, cab=(12, 0, 0), me=(-1.6, 7.0, 2.6), ambar=0.12)),
             e(1.4, bacia=(0.8, 2.4, 0), cima=(-0.24, 1, 0.08), cab=(20, 0, 0), me=(-1.8, 6.2, 2.8), md=(-3.0, 2.2, -2.0), ambar=0.25, chao=0.2), e(1.3, cima=(-0.50, 0.86, 0.10), cab=(26, 0, 0), me=(-3.2, 4.6, 3.0), md=(-4.6, 1.2, -2.2), ambar=0.4, olhos=0),
             e(0.9, bacia=(1.2, 2.3, 0), cima=(-0.78, 0.62, 0.12), cab=(24, 0, 6), me=(-5.4, 2.2, 3.6), md=(-6.4, 0.9, -2.6), ambar=0.55, chao=0.5), e(1.2, bacia=(1.4, 2.2, 0), cima=(-0.92, 0.36, 0.14), cab=(8, 0, 14), me=(-6.6, 1.0, 4.4), md=(-7.4, 0.9, -3.0), ambar=0.72, chao=0.7, po=(-6, 0.8, 0.8)),
             e(1.4, cima=(-0.95, 0.28, 0.14), cab=(8, 0, 20), ambar=0.9), e(6.0, ambar=1.0)]
    desmaio = com(ENROLA, dict(arma=(-8.6, 0.5, 9.0), gume=(0.98, 0.03, 0.12)), dict(arma=(-9.4, 0.5, 9.6)))

    def extra(self, rig, est):
        """A resina que desce do cabelo cobre ombro e colo, e faz poça em volta dos joelhos."""
        n, out, res, luz = est["ambar"], [], rig.o["pal"]["resin"], rig.o["pal"]["shine"][0]
        if not n:
            return out
        poca = min(1.0, n * 1.2)
        out.append(bola(rig, self.no_chao(est, (0.4, 0.3, 0.6)), 7.6 * poca, 3.2 * poca, (res[1], res[1]), "poca", d=-20, chato=True))
        out.append(bola(rig, self.no_chao(est, (0.2, 0.5, 0.4)), 6.8 * poca, 2.6 * poca, (res[0], res[0]), "poca", d=-19, chato=True))
        o, topo = rig.o, rig._no_mundo((0, rig.o["shoulder"][1] + 0.6, 0.4))
        for j, (lado, frente, fim) in enumerate(((-0.9, 0.5, 0.9), (0.9, 0.6, 1.0), (0.0, 1.0, 0.8), (-0.5, -0.8, 0.9), (0.6, -0.7, 0.75), (0.35, 1.0, 0.55))):
            desce = min(1.0, max(0.0, n * 1.5 - 0.10 * j)) * fim
            if desce <= 0.05:
                continue
            a = rig._no_mundo((lado * o["torso"][0] * 0.8, o["shoulder"][1] + 0.3, frente * o["torso"][2]))
            b = rig._no_mundo((lado * o["torso"][0] * 1.25, o["leg_top"] - 1.0, frente * o["torso"][2] * 1.5))
            q = Mundo(chibi._lerp(tuple(a), tuple(b), desce))
            d = rig.depth(Mundo(a)) + 3.0
            c = Capsule(rig.P(Mundo(a)), rig.P(q), 1.35, (res[0], res[1]), d, group="resina")
            g = Ellipse(rig.P(q), 1.75, 1.9, (res[0], res[1]), d + 0.05, group="resina")
            br = Ellipse(rig.P(Mundo(chibi._lerp(tuple(a), tuple(q), 0.7))), 0.6, 0.8, (luz, luz), d + 0.1, group="resina", shade=False)
            out += [c, g] + ([br] if n > 0.7 and j in (1, 2) else [])
        return out


class Cinzento(Povo):
    """Sem barulho e sem poeira: recua um passo, abaixa e se deita."""
    passo, arma, igual = 0.12, "adaga_ferro", 2
    base = dict(LADO_, baixa=0.0)
    morte = com([e(1.0, K["golpe"]), e(1.4, K["recua"]), e(1.4, K["cede"]), e(1.4, K["joelhos"]), *DE_LADO], None, dict(bacia=(1.4, 4.5, 0), pe=(3.0, 1.2, 1.1)), dict(bacia=(1.4, 3.6, 0), pe=(3.2, 1.2, 1.1), pd=(0.4, 1.2, -1.0), baixa=0.2), dict(po=None, bacia=(1.2, 2.8, 0), baixa=0.4, md=(-4.4, 1.4, -1.4)),
                dict(t=1.3, baixa=0.6, me=(-4.6, 1.2, 3.6), md=(-6.0, 1.0, -1.6)), dict(t=1.3, po=None, baixa=0.8, cima=(-0.97, 0.16, 0.06), pd=(2.8, 0.9, 1.6), pe=(2.8, 2.0, 2.4)), dict(cima=(-0.99, 0.05, 0.06), baixa=0.95, pd=(2.4, 0.9, 2.4), pe=(2.6, 1.8, 3.0)),
                dict(me=(-4.0, 1.0, 5.4), pd=(2.2, 0.9, 3.0), pe=(2.6, 1.6, 3.4), cab=(10, 8, 0), baixa=1.0, largada=0.0), dict(me=(-4.0, 0.9, 5.6), pd=(2.0, 0.9, 3.2), pe=(2.6, 1.4, 3.6)))
    desmaio = [e(1.2, K["cede"]), e(1.4, K["joelhos"], po=None), *com(ENROLA, None, dict(po=None))]

    def traco(self, rig, est, formas):
        return self.dobra_orelha(rig, est["baixa"] * 0.55, formas)


class Glaciani(Povo):
    """Trinca: as rachas sobem pelo corpo, a crista parte e ele cai duro, de uma vez."""
    passo, arma, igual = 0.1, "machado", 1
    MAO = ((-3.6, 7.0, -2.4), (3.4, 6.6, 2.7))
    base = dict(LADO_, trinca=0.0, parte=0.0)
    morte = [e(1.0, K["golpe"]), e(1.4, tabua(2, mao=MAO, cab=(-8, 0, 0)), luz=0, trinca=0.35, gume=(-0.7, 0.5, 0.1), fx=("lasca_gelo", -1, 10)), e(1.3, tabua(-1, mao=MAO, cab=(-8, 0, 0)), trinca=0.7, fx=("lasca_gelo", 1, 16)),
             e(1.2, tabua(4, mao=MAO, cab=(-8, 0, 0)), trinca=1.0, parte=0.3, fx=("lasca_gelo", 0, 30)), e(0.7, tabua(24, mao=MAO, cab=(-8, 0, 0)), parte=0.7, arma=(-6.4, 3.0, 6.0), gume=(-0.6, -0.2, 0.3)), e(0.6, tabua(56, mao=MAO, cab=(-8, 0, 0), rola=0.3), parte=1.0, arma=(-7.6, 0.6, 8.0), gume=(-0.95, 0.03, 0.2)),
             e(0.8, tabua(90, x=-4.4, y=2.2, mao=MAO, cab=(-6, 0, 0), rola=0.8), frente=(0, 0.7, 0.7), olhos=0, po=(5, 0.8, 1.8), treme=1, fx=("lasca_gelo", 6, 3), cacos=0.4), e(1.2, bacia=(0.4, 2.5, 0), cacos=0.8, fx=("nevoa_fria", 3, 2)), e(6.0, bacia=(0.4, 2.3, 0), cacos=1.0, fx=("nevoa_fria", 0, 2))]
    desmaio = [e(1.2, K["dobra"]), e(1.0, K["cede"]), e(1.4, K["joelhos"]), *ENROLA]
    LINHAS = ((((-0.4, -1.0, 0.8), (-0.1, -0.3, 1.02), (-0.4, 0.3, 0.95), (0.1, 0.9, 0.7)), ((-0.1, -0.3, 1.02), (0.5, 0.1, 0.9)), ((0.3, -0.9, -0.8), (0.0, 0.0, -1.05), (0.4, 0.8, -0.8))),
              (((0.1, -0.9, 0.7), (0.3, -0.45, 0.92), (0.05, -0.1, 1.0), (0.3, 0.3, 0.95)), ((-0.7, -0.5, 0.6), (-0.5, -0.1, 0.9)), ((0.0, -0.7, -0.8), (0.2, 0.1, -1.0), (-0.1, 0.5, -0.9))))

    def pecas(self, rig, est):
        k = est["trinca"]
        if not k:
            return super().pecas(rig, est)
        o = rig.o

        def fenda(linhas, cabeca):
            def fn(rig, pose):
                (tx, ty, tz), R, hy = o["torso"], o["head_r"], o["head_y"]
                for pts in linhas:
                    if rig.facing_cam(chibi._norm(pts[1])) < 0.1:
                        continue
                    q = [((x * R, hy + y * R, z * R) if cabeca else (x * tx, o["torso_y"] + y * ty, z * tz)) for x, y, z in pts]
                    q = q[:max(2, math.ceil(len(q) * k))]
                    for w, c in ((0.42, (92, 150, 168)),):
                        chibi.risco(rig, q, c, r=w, **({"head_off": 0.4 + (w < 0.5) * 0.05} if cabeca else {"bias": 3.0 + (w < 0.5) * 0.1}), group="trinca")
            return fn
        cab = fenda(self.LINHAS[1], True)
        from mortes_povos import na_cabeca
        return super().pecas(rig, est) + [fenda(self.LINHAS[0], False)] + ([na_cabeca(cab)] if k > 0.5 else [])

    def traco(self, rig, est, formas):
        n = est["parte"]                                        # as pontas de cima quebram e caem à frente dele
        for j, (g, fs) in enumerate(por_grupo(formas).items()):
            if j in (0, 2, 3):
                cai_formas(rig, fs, max(0.0, min(1.0, n * 1.3 - 0.12 * j)), self.no_chao(est, ((-2.0, -5.6, 3.0)[j // 2 if j else 0], 0.4, (6.8, 4.4, 7.6)[j // 2 if j else 0])), achata=0.8)
        return formas

    def extra(self, rig, est):
        n, out, ice = est.get("cacos", 0.0), [], rig.o["pal"]["ice"]
        for j in range(round(6 * n)):
            x, z = 1.0 + 13.0 * math.cos(j * 2.2 + 0.4), 1.6 + 7.4 * math.sin(j * 2.2 + 0.4)
            x, y = ponto(rig, self.no_chao(est, (x, 0.0, z)))
            k, v = 0.8 + 0.4 * (j % 3), -1 if j % 2 else 1
            out += [Poly([(x - 1.0 * k, y), (x, y - 1.3 * k), (x + 1.2 * k * v, y + 0.1), (x, y + 0.6 * k)], (ice[0],) * 2, 39 if z > 2 else -20, group="lasca%d" % j, shade=False),
                    Poly([(x, y - 1.3 * k), (x + 1.2 * k * v, y + 0.1), (x, y + 0.6 * k)], (ice[1],) * 2, 39.1 if z > 2 else -19.9, group="lasca%d" % j, shade=False)]
        return out


class Ferano(Povo):
    """Luta até o fim: cai de quatro, arranha o chão, a cabeça baixa por último."""
    passo, arma, igual = 0.115, "machado", 3
    QUATRO = dict(bacia=(2.0, 3.6, 0), cima=(-0.88, 0.48, 0.06), frente=(-0.5, -0.8, 0.35), cab=(-34, 0, 0), me=(-5.6, 0.9, 3.0), md=(-6.0, 0.9, -1.8), pd=(3.2, 0.9, -1.2), pe=(3.6, 0.9, 1.4), cd=(0.6, 0.4, -0.4), ce=(0.6, 0.4, 0.4), chao=0.45, arma=(-9.4, 0.6, 8.6), gume=(-0.95, 0.03, 0.2))
    DORME = dict(bacia=(1.6, 2.4, -0.4), cima=(-0.96, 0.12, 0.10), frente=(-0.2, 0.0, 1), cab=(18, 6, 0), me=(-3.4, 1.2, 4.8), md=(-4.6, 0.8, 4.6), pd=(0.4, 0.9, 3.6), pe=(1.0, 1.8, 3.4), jd=(-1, 0, 1), je=(-1, 0.3, 1), chao=1.0, saia=60)
    morte = [*JOELHOS[:3], e(1.2, QUATRO, po=(-4, 0.8, 0.9)), e(1.2, me=(-7.4, 0.9, 3.4), cab=(-40, 0, 0), bacia=(1.6, 3.3, 0)), e(1.0, me=(-5.0, 0.9, 3.2), md=(-7.6, 0.9, -1.4), bacia=(2.0, 3.0, 0), cima=(-0.92, 0.36, 0.06), po=(-6, 0.8, 0.6)),
             e(1.0, md=(-5.6, 0.9, -1.4), bacia=(1.8, 2.8, 0), cima=(-0.96, 0.22, 0.06), cab=(-30, 0, 0), chao=0.7), e(1.1, DORME, cab=(-26, 0, 0), po=(0, 0.8, 1.0)), e(1.3, cab=(-6, 4, 0)), e(1.2, cab=(18, 6, 0), olhos=0, cima=(-0.98, 0.08, 0.10)), e(6.0, bacia=(1.6, 2.3, -0.4))]
    desmaio = [e(1.2, QUATRO, cab=(-10, 0, 0), po=(-4, 0.8, 0.9)), *com(ENROLA, dict(cab=(20, 0, 0)))]


class Lunari(Povo):
    """Desce sem peso; a lua da cabeça mingua até apagar e cai a seu lado."""
    passo, arma, igual = 0.13, "cajado_carvalho", 2
    base = dict(LADO_, md=(-4.6, 6.6, -1.6), gume=(0.05, 1, 0), lua=1.0, luaz=0.0)
    morte = com(DE_COSTAS, dict(gume=(0.2, 1, 0)), dict(t=1.5, lua=0.86, gume=(-0.1, 1, 0)), dict(t=1.5, lua=0.7, bacia=(1.0, 4.6, 0), arma=None, gume=(-0.2, 1, 0)), dict(t=1.4, po=None, lua=0.55, bacia=(1.2, 4.2, 0), cima=(0.72, 0.70, -0.04), pd=(-3.4, 2.4, -1.2), pe=(-2.8, 2.2, 1.4), me=(3.0, 3.4, 4.4), md=(2.4, 3.4, -3.6), arma=(-7.0, 3.0, 8.0), gume=(0.8, 0.5, 0.2)),
                dict(t=1.3, lua=0.5, bacia=(0.8, 3.4, 0), pd=(-4.6, 2.0, -1.4), pe=(-4.0, 1.8, 1.8), arma=(-8.0, 0.5, 9.0), gume=(0.98, 0.03, 0.12)), dict(t=1.3, po=None, lua=0.45, cima=(0.99, 0.06, 0.08), luaz=0.5), dict(cima=(0.995, 0.0, 0.08), cab=(0, 0, 0), lua=0.4, luaz=1.0), dict(lua=0.3), dict(lua=0.24, pd=(-6.8, 0.9, -1.4), pe=(-6.6, 0.9, 1.8), me=(4.0, 0.7, 5.4)))
    desmaio = [e(1.4, K["cede"], arma=None, gume=(-0.2, 1, 0), lua=0.85), e(1.6, K["joelhos"], po=None, lua=0.7), *com(ENROLA, dict(lua=0.62), dict(po=None, lua=0.6), dict(lua=0.6))]

    def traco(self, rig, est, formas):
        """Só a luz mingua: a cor vai para a noite e o disco afina; no fim ela cai ao lado da cabeça."""
        pal, k = rig.o["pal"], est["lua"] + 0.15 * est["folego"]
        for f in formas:
            f.colors = tuple(self.apaga(c, pal, (92, 88, 116), 1 - k) for c in f.colors)
            if isinstance(f, Ellipse) and getattr(f, "minus", None) and f.rx > 1:
                (mx, my), rx, ry = f.minus
                u = (1 - k) * 0.3
                f.minus = ((mx + (f.c[0] - mx) * u * 0.8, my + (f.c[1] - my) * u * 0.8), rx, ry)
        return cai_formas(rig, formas, est["luaz"], self.no_chao(est, (18.0, 0.8, 2.6)), achata=0.9)


class Vultari(Povo):
    """Abre os braços para planar e não consegue; cai para a frente e as penas descem devagar."""
    passo, arma, igual = 0.115, "adaga_ferro", 3
    ASAS = dict(me=(-0.6, 9.4, 6.6), md=(-3.6, 9.4, -6.6), ce=(0, 1, 0.4), cd=(0, 1, -0.4))
    morte = [e(1.0, K["golpe"]), e(1.2, K["dobra"], cab=(0, 0, 0), **ASAS), e(1.2, K["cede"], bacia=(0.0, 4.4, 0), cima=(-0.40, 1, 0.10), me=(-1.6, 11.4, 6.0), md=(-4.4, 11.4, -6.0), cab=(-12, 0, 0), fx=("pena_solta", -3, 16)),
             e(0.9, bacia=(-0.4, 3.8, 0), cima=(-0.74, 0.70, 0.10), frente=(-0.7, -0.6, 0.4), cab=(-20, 0, 0), me=(-4.0, 8.4, 7.4), md=(-6.0, 8.0, -7.0), pd=(1.2, 1.2, -1.0), pe=(2.8, 1.2, 1.2), arma=(-7.0, 2.4, 8.0), gume=(0.8, 0.3, 0.2), chao=0.4),
             e(0.7, K["chega"], bacia=(-0.4, 2.9, 0), me=(-5.6, 4.0, 7.8), md=(-7.0, 3.6, -6.6), arma=(-9.4, 0.5, 9.4), gume=(0.95, 0.03, 0.1)), e(0.8, K["peito"], me=(-4.4, 0.9, 8.4), md=(-6.4, 0.9, -7.0), cab=(-10, 0, -20), fx=("pena_solta", -5, 6)),
             e(0.9, K["peito_quica"], me=(-4.2, 1.6, 8.4), md=(-6.2, 1.6, -7.0)), e(1.3, K["peito_solta"], me=(-3.0, 0.8, 8.4), md=(-6.0, 0.8, -7.0), largada=0.2, penas=0.6), e(6.0, K["peito_fim"], me=(-2.6, 0.7, 8.4), md=(-6.0, 0.7, -7.0), penas=1.0)]
    desmaio = [e(1.4, K["joelhos"]), *ENROLA]

    def extra(self, rig, est):
        out, w, pta = [], rig.o["pal"]["wing"], rig.o["pal"]["tip"]
        for j in range(round(5 * est.get("penas", 0))):
            x, z = -4.0 + 12.0 * math.cos(j * 2.5 + 1.0), 2.0 + 7.6 * math.sin(j * 2.5 + 1.0)
            x, y = ponto(rig, self.no_chao(est, (x, 0.0, z)))
            v = -1 if j % 2 else 1
            d = 39 if z > 2 else -20
            out += [Poly([(x - 1.9 * v, y + 0.7), (x - 0.4 * v, y - 0.7), (x + 1.2 * v, y - 0.7), (x + 0.4 * v, y + 0.5)], (w[j % 2],) * 2, d, group="pena%d" % j, shade=False),
                    Poly([(x + 0.6 * v, y - 0.8), (x + 2.2 * v, y - 1.0), (x + 0.7 * v, y + 0.4)], (pta[0],) * 2, d + 0.1, group="pena%d" % j, shade=False)]
        return out


class Musgari(Povo):
    """Senta-se e se curva para a terra; o musgo escurece e brotam cogumelos."""
    passo, arma, igual = 0.14, "cajado_carvalho", 4
    base = dict(LADO_, md=(-4.6, 6.6, -1.6), gume=(0.05, 1, 0), terra=0.0, broto=0.0)
    morte = [*com(JOELHOS, dict(gume=(0.2, 1, 0)), dict(gume=(-0.1, 1, 0)), dict(gume=(-0.3, 1, 0)), dict(t=1.6)), e(1.4, bacia=(0.8, 2.2, 0), cima=(-0.34, 0.95, 0.10), cab=(18, 0, 0), me=(-3.2, 1.8, 3.6), md=(-4.4, 1.6, -1.6), chao=0.3, terra=0.25),
             e(1.4, bacia=(0.8, 1.6, 0), cima=(-0.58, 0.82, 0.12), cab=(24, 0, 0), me=(-4.2, 0.9, 3.6), md=(-5.0, 0.9, -1.6), chao=0.5, olhos=0, terra=0.5), e(1.4, bacia=(0.8, 0.8, 0), cima=(-0.72, 0.68, 0.12), cab=(22, 0, 0), chao=0.7, terra=0.75), e(1.4, bacia=(0.8, 0.2, 0), cima=(-0.80, 0.58, 0.12), chao=0.85, terra=1.0, broto=0.35), e(1.4, broto=0.7), e(6.0, broto=1.0)]
    desmaio = com(ENROLA, dict(arma=(-8.6, 0.5, 9.0), gume=(0.98, 0.03, 0.12)), dict(arma=(-9.4, 0.5, 9.6)))

    def pecas(self, rig, est):
        for k in ("musgo", "broto", "skin"):
            self.tinge(rig, k, (52, 50, 42), 0.42 * est["terra"])
        return super().pecas(rig, est)

    def extra(self, rig, est):
        out, pal, n = [], rig.o["pal"], est["broto"]
        for j, (x, z, k) in enumerate(((-9.6, 5.6, 1.0), (4.6, 6.8, 0.8), (-6.4, 7.6, 0.7), (6.6, 3.4, 0.9), (-11.4, 3.2, 0.7))):
            h = min(1.0, max(0.0, n * 1.8 - 0.2 * j)) * k
            if h <= 0.1:
                continue
            p = self.no_chao(est, (x, 0, z))
            a, b = ponto(rig, p), ponto(rig, (p[0], 2.6 * h, p[2]))
            out += [Capsule(a, b, 0.55 * k + 0.2, (pal["talo"][0], pal["talo"][1]), 39 + 0.1 * j, group="cog%d" % j), Ellipse((b[0], b[1]), 1.9 * h, 1.15 * h, pal["chapeu"], 39.05 + 0.1 * j, group="cog%d" % j)]
        return out


GESTO = ((-4.6, 8.8, -2.6), (3.4, 5.8, 3.4))                 # os braços no instante em que ele trava


class Ferrugem(Povo):
    """Trava no meio do gesto, treme, os olhos apagam e tomba inteiro, duro."""
    passo, arma, igual = 0.1, "machado", 2
    base = dict(LADO_, luzes=1.0, parafuso=0.0)
    morte = [e(1.0, K["golpe"]), e(1.4, tabua(-6, mao=GESTO, cab=(8, 0, 0)), luz=0, gume=(-0.6, 0.6, 0.1), fx=("faisca", -2, 14)), *(e(0.5, tabua(-6, x=v, mao=GESTO, cab=(8, v * 6, 0)), luzes=u) for v, u in ((0.5, 1.0), (-0.4, 0.5), (0.4, 1.0), (-0.3, 0.3))), e(1.2, tabua(-7, mao=GESTO, cab=(8, 0, 0)), luzes=0.0, olhos=1),
             e(0.8, tabua(-24, mao=GESTO, cab=(8, 0, 0)), arma=(-9.0, 3.0, 5.4), gume=(-0.8, -0.2, 0.3)), e(0.6, tabua(-55, mao=GESTO, cab=(8, 0, 0), rola=0.3), arma=(-11.4, 0.6, 7.4), gume=(-0.95, 0.03, 0.2)),
             e(0.8, tabua(-90, x=3.8, y=2.4, mao=GESTO, cab=(8, 0, 0), rola=1.0), po=(-5, 0.8, 2.0), treme=1, parafuso=0.2, fx=("faisca", -5, 3)), e(0.8, bacia=(-1.0, 3.0, 0), parafuso=0.55), e(0.9, bacia=(-1.0, 2.5, 0), parafuso=0.85), e(6.0, parafuso=1.0)]
    desmaio = [e(1.4, K["cede"]), e(1.6, K["joelhos"], luzes=0.6), *com(ENROLA, dict(luzes=0.4), dict(luzes=0.3, olhos=1), dict(luzes=0.3))]

    def pecas(self, rig, est):
        k = min(1.0, est["luzes"] + 0.5 * est["folego"])
        if k < 1:
            rig.o["pal"] = dict(rig.o["pal"], eye=self.apaga(rig.o["pal"]["eye"], rig.o["pal"], (34, 40, 46), 1 - k))
        return super().pecas(rig, est)

    def extra(self, rig, est):
        u = est["parafuso"]
        if not u:
            return []
        x, y = ponto(rig, self.no_chao(est, (-7.0 - 8.0 * u, 0.0, 7.0 + 2.6 * u)))
        pal, v = rig.o["pal"]["latao"], round(u * 6) % 2
        return [Capsule((x - 1.0, y + 0.3 * v), (x + 0.9, y - 0.3 * v), 0.55, (pal[0], pal[1]), 40, group="paraf"), Ellipse((x - 1.2, y + 0.3 * v), 0.8, 0.95, (pal[1],) * 2, 40.1, group="paraf", shade=False)]


class Umbrali(Povo):
    """Os cacos param de girar e caem um a um; só depois ele cai."""
    passo, arma, igual = 0.12, "cajado_carvalho", 2
    base = dict(LADO_, md=(-4.6, 6.6, -1.6), gume=(0.05, 1, 0), cacos=0.0, luzes=1.0)
    morte = [e(1.0, K["golpe"], gume=(0.2, 1, 0)), e(1.4, K["dobra"], cab=(0, 0, 0), cima=(-0.08, 1, 0.04), gume=(-0.05, 1, 0)), e(1.0, cacos=0.2, luzes=0.85), e(1.0, cacos=0.4, luzes=0.7), e(1.0, cacos=0.62, luzes=0.55, cab=(12, 0, 0)), e(1.0, cacos=0.84, luzes=0.35), e(1.1, K["cede"], cacos=1.0, luzes=0.2, cab=(20, 0, 0), gume=(-0.3, 1, 0.1)),
             e(1.2, K["joelhos"], luzes=0.1, cab=(24, 0, 0)), *com(DE_LADO, None, dict(luzes=0.0))]
    desmaio = [e(1.4, K["cede"], gume=(-0.3, 1, 0.1), luzes=0.8), e(1.6, K["joelhos"], luzes=0.6), *com(ENROLA, dict(luzes=0.5, baixo=0.5), dict(luzes=0.45, baixo=1.0), dict(luzes=0.45))]

    def pecas(self, rig, est):
        k = min(1.0, est["luzes"] + 0.35 * est["folego"])
        for c in ("luz", "fenda"):
            self.tinge(rig, c, (78, 68, 92), 1 - k)
        rig.o["pal"]["eye"] = self.apaga(rig.o["pal"]["eye"], rig.o["pal"], (70, 60, 84), 1 - k)
        return super().pecas(rig, est)

    def traco(self, rig, est, formas):
        gs = list(por_grupo(formas).values())
        for j, fs in enumerate(gs):
            t = math.tau * j / len(gs) + 0.5
            u = min(1.0, max(0.0, (est["cacos"] * (len(gs) + 1.5) - j) / 1.5))
            cai_formas(rig, fs, u, self.no_chao(est, (-4.0 + 9.4 * math.cos(t), 0.6, 1.4 + 7.0 * math.sin(t))), achata=0.75)
        return formas


class Brennan(Povo):
    """O fardo o puxa: senta, encosta nele e a cabeça pende; o chapéu escorrega sobre o rosto."""
    passo, arma, igual = 0.125, "machado", 1
    base = dict(LADO_, chapeu=0.0)
    SENTA = dict(bacia=(1.0, 2.4, 0), cima=(0.52, 0.85, -0.04), frente=(-0.75, 0.3, 0.62), cab=(24, 0, 0), me=(0.6, 1.2, 5.0), md=(-1.0, 1.0, -3.4), pd=(-6.4, 1.0, -0.8), pe=(-5.6, 1.0, 3.0), jd=(-0.4, 1, 0), je=(-0.4, 1, 0.2), arma=(-8.0, 0.5, 8.6), gume=(-0.95, 0.03, 0.12), chao=0.35)
    morte = [e(1.0, K["golpe"]), e(1.4, K["recua"], me=(-1.8, 6.4, 3.0), cab=(4, 0, 0)), e(1.2, K["falta"], frente=(-0.75, 0, 0.62), cab=(10, 0, 0)), e(1.0, SENTA, cab=(8, 0, 0), bacia=(1.4, 2.4, 0), cima=(0.20, 1, -0.04), me=(0.6, 2.0, 4.6), po=(1.4, 0.8, 1.2)),
             e(1.4, cima=(0.56, 0.83, -0.04), cab=(4, 0, 0), me=(0.6, 1.2, 5.0)), e(1.3, cab=(16, 4, 0), chapeu=0.2), e(1.2, cima=(0.62, 0.78, 0.0), cab=(34, 3, -4), olhos=0, chapeu=0.5), e(1.2, cima=(0.72, 0.68, 0.03), cab=(56, 0, -8), chapeu=0.8), e(6.0, cima=(0.76, 0.62, 0.04), cab=(66, 0, -10), chapeu=1.0, pd=(-7.4, 0.9, -1.4), pe=(-6.4, 0.9, 3.8), largada=0.3)]
    desmaio = [e(1.4, K["cede"], luz=0), e(1.6, K["joelhos"]), *DE_LADO[:2], (1.6, dict(DE_LADO[3][1], largada=0.0))]

    def traco(self, rig, est, formas):
        n = est["chapeu"]
        if n:                                                   # desce pela testa, para onde o rosto aponta
            a, b = rig.P(rig.head_c), rig.P((0, rig.head_c[1], rig.o["head_r"]))
            s = 1 if b[0] > a[0] else -1
            muda_formas(formas, lambda p: (p[0] + s * 1.3 * n, p[1] + 1.9 * n), 1, 1)
        return formas


class Marechal(Povo):
    """Torre: um joelho, os dois, a mão no chão, e o corpo enorme vem inteiro."""
    passo, arma, igual = 0.13, "machado", 4
    morte = [e(1.2, K["golpe"]), e(1.4, K["dobra"]), e(1.4, K["cede"], bacia=(0.3, 3.3, 0), pd=(2.8, 0.9, -1.4), pe=(-2.0, 1.2, 1.4), jd=(-1, -0.2, 0), je=(-1, 0.4, 0.4), po=(1.6, -0.6, 1.4), treme=1), e(1.8, K["joelhos"], po=(-0.4, 0.8, 1.6), treme=1),
             e(1.6, bacia=(0.3, 2.9, 0), cima=(-0.44, 0.9, 0.10), cab=(6, 0, 0), me=(-6.0, 1.0, 3.0), md=(-4.4, 2.6, -2.0), chao=0.2), e(1.4, bacia=(0.3, 3.3, 0), cima=(-0.28, 1, 0.08), cab=(-10, 0, 0), me=(-5.6, 1.2, 3.0)),
             *com(DE_PEITO, 1.0, 0.9, dict(po=(-6.5, 0.8, 2.8), treme=2), None, None, None)]
    desmaio = com(ENROLA, dict(chao=0.4), dict(po=(-5, 0.8, 1.8), treme=1))


class Aurino(Povo):
    """De joelhos, de cabeça erguida; o aro de luz desce, pousa no chão e apaga."""
    passo, arma, igual = 0.13, "cajado_carvalho", 4
    base = dict(LADO_, md=(-4.6, 6.6, -1.6), gume=(0.05, 1, 0), aro=0.0, apaga=0.0)
    morte = [*com(JOELHOS, dict(gume=(0.2, 1, 0)), dict(gume=(-0.1, 1, 0), cab=(-4, 0, 0)), dict(gume=(-0.3, 1, 0), cab=(-8, 0, 0)), dict(t=1.6, cab=(-16, 0, 0), cima=(-0.02, 1, 0.02), me=(-1.0, 4.0, 3.4))),
             e(1.6, cab=(-20, 0, 0), aro=0.0), *com(DE_LADO, dict(t=1.1, cab=(-4, 4, 0), aro=0.3), dict(aro=0.6, po=(-6, 0.8, 0.7)), dict(aro=0.85), dict(aro=1.0, apaga=0.2), dict(t=1.4, apaga=0.5)), e(1.4, apaga=0.8), e(6.0, apaga=0.92)]
    desmaio = com(ENROLA, dict(arma=(-8.6, 0.5, 9.0), gume=(0.98, 0.03, 0.12), apaga=0.3), dict(arma=(-9.4, 0.5, 9.6), apaga=0.4), dict(apaga=0.4))

    def pecas(self, rig, est):
        self.tinge(rig, "marca", (150, 126, 96), est["apaga"])
        return super().pecas(rig, est)

    def traco(self, rig, est, formas):
        pal, k = rig.o["pal"], max(0.0, est["apaga"] - 0.3 * est["folego"])
        for f in formas:
            f.colors = tuple(self.apaga(c, pal, (150, 126, 96), k) for c in f.colors)
        cai_formas(rig, formas, est["aro"], self.no_chao(est, (-3.4, 0.4, 9.6)), achata=0.42, cresce=0.9)
        if est["aro"] > 0.6:
            for f in formas:
                f.depth = 38 + 0.01 * formas.index(f)
        return formas


class Goblin(Povo):
    """Tropeça, tenta sair de quatro e cai de cara; o chefe vem devagar e pesado."""
    passo, igual = 0.09, 3
    morte = [e(1.0, K["golpe"], cab=(-20, 0, 0)), e(1.0, K["dobra"], cima=(-0.34, 1, 0.1)), e(0.9, K["cede"], cima=(-0.46, 0.9, 0.12), pd=(-3.0, 1.2, -1.0), me=(-4.6, 4.4, 3.0)),
             e(1.0, bacia=(0.6, 3.2, 0), cima=(-0.82, 0.56, 0.08), frente=(-0.6, -0.7, 0.4), cab=(-24, 0, 0), me=(-6.4, 0.9, 3.0), md=(-6.8, 0.9, -1.8), pd=(1.6, 0.9, -1.2), pe=(3.2, 0.9, 1.2), arma=(-9.4, 0.8, 8.0), gume=(0.95, 0.03, 0.2), chao=0.4, po=(-3, 0.8, 0.7)),
             e(1.2, me=(-8.0, 0.9, 3.4), pd=(3.4, 0.9, -1.4), bacia=(-0.2, 3.0, 0), cab=(-30, 0, 0)), *com(DE_PEITO[1:], 0.8, dict(po=(-6, 0.7, 0.9)))]

    sai = ("orelhas_longas",)

    def traco(self, rig, est, formas):                          # no chão a orelha comprida deita também
        return self.dobra_orelha(rig, 0.6 * est["chao"], formas)


class Chefe(Goblin):
    passo = 0.12
    morte = [*com(JOELHOS, 1.2, 1.3, 1.2, dict(po=(-0.4, 0.7, 1.3), treme=1)), e(1.6, cima=(-0.05, 1, 0.03), cab=(-14, 0, 0), me=(-3.4, 6.0, 3.6)), *com(DE_PEITO, None, None, dict(po=(-6, 0.7, 2.0), treme=1))]


OUTROS = {"mage": Mago, "ribeirino": Ribeirino, "salino": Salino, "cauri": Cauri, "verdanos": Verdano, "ambaro": Ambaro, "cinzento": Cinzento, "glaciani": Glaciani, "ferano": Ferano, "lunari": Lunari,
          "vultari": Vultari, "musgari": Musgari, "ferrugem": Ferrugem, "umbrali": Umbrali, "brennan": Brennan, "marechal": Marechal, "aurino": Aurino,
          **{g: Chefe if g in ("goblin_king", "goblin_barbarian") else Goblin for g in chibi.GOBLINS}}
