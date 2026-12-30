#!/usr/bin/env python3
"""Os 8 animais comuns (docs/agentes/TAREFA_ANIMAIS.md): receita, ações e folha, em 8 direções, no motor dos monstros.

O desenho é o das pranchas 2 e 3 aprovadas; aqui ele ganhou pescoço que dobra, orelha, rabo, asa e pernas de osso com
comprimento fixo. Os pés de uma pose somam com a base de lado do bicho (`lado`), menos nos ciclos de passo (`solto`).
Uso: python tools/sprites/animais.py <pasta> [id | id:pelagem ...]     prévia: animais_gif.py
"""
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
from scipy import ndimage as nd

import monstros as M
import monstros_anim as A
from monstros import CASCO, LADOS, OSSO, PRETO, ROSA, longe, pe, perna, soma
from monstros_anim import PI2, ciclo, cos, monte, pousa, sen, vai
from monstros_motor import giro

# gola/vira = o pescoço dobra (para cima, para a direita do bicho); estica = quanto ele cresce; orelha = (direita, esquerda, para trás);
# rabo = (para o lado, para trás); asa = aberta (0..1), bate = para cima ou para baixo; nado = sem pés e cortado na linha da água.
M.BASE.update(gola=0.0, vira=0.0, estica=0.0, orelha=(0, 0, 0), rabo=(0, 0), bate=0.0, nado=0.0, solto=0.0, pisca=0.0, tufo=0.0, arco=0.0)


# ─── Peças comuns ────────────────────────────────────────────────────────────
def pescoco(p, pts):
    """Dobra o pescoço (pontos da base à nuca) aos poucos, sem quina; devolve os pontos e o movimento da cabeça."""
    q = [np.array(k[:3], float) for k in pts]
    n, novo = len(q) - 1, [q[0]]
    for i in range(n):
        f = 0.55 + 0.45 * (i + 1) / n
        R, _ = giro(p["gola"] * f, p["vira"] * f)
        novo.append(novo[-1] + R @ (q[i + 1] - q[i]) * (1 + p["estica"]))
    r, z, h, pt, yw, rl = (tuple(p["cab"]) + (0,) * 6)[:6]
    d = novo[-1] - q[-1]
    return [tuple(k) + tuple(o[3:]) for k, o in zip(novo, pts)], dict(r=d[0] + r, z=d[1] + z, h=d[2] + h, pitch=p["gola"] + pt, yaw=p["vira"] + yw, roll=rl, eixo=tuple(q[-1]))


def fechado(p):
    return p["apaga"] > 0.5 or p["pisca"] > 0.5


def olho(b, p, q, cor, tom=2, alto=1, folga=9):
    """Olho de `alto` px; fechado vira um traço no tom fundo do pelo."""
    if fechado(p):
        b.px(q, cor, 3, folga=folga)
        b.px(q, cor, 3, dx=1, folga=folga)
        return
    for k in range(alto):
        b.px(q, PRETO, tom, dy=k, folga=folga)


def orelha(b, p, l, raiz, ponta, r0, r1, mat, **k):
    """A orelha gira na raiz: sobe (cada uma a sua) ou deita para trás."""
    a, t = p["orelha"][0 if l > 0 else 1], p["orelha"][2]
    antes = b.junta(raiz, roll=-a * l, yaw=-t * l)
    b.osso(raiz, ponta, r0, r1, mat, f"orelha{l}", **k)
    b.G, b.g = antes


def dobra(q, comp, joelho):
    """Perna encolhida: as juntas saem para o lado delas até o osso voltar ao comprimento."""
    def mede(s):
        w = [k.copy() for k in q]
        w[1][1] += s * joelho[0]
        w[2][1] += s * joelho[1]
        return w, sum(np.linalg.norm(b - a) for a, b in zip(w[:-1], w[1:]))
    a, z = 0.0, comp * 0.45
    if mede(0)[1] >= comp:
        return q
    for _ in range(9):
        m = (a + z) / 2
        a, z = (a, m) if mede(m)[1] > comp else (m, z)
    return mede((a + z) / 2 * 0.85)[0]


def inteiro(b, p, mat, dorso, frente, tras, casco=CASCO, marcas=(), liso=2.4):
    """Tronco, pescoço e pernas numa massa só, como o inteiro() dos monstros; aqui a perna dobra sem encolher o osso."""
    b.macio["corpo"], s, i = liso, p["sobe"], 0
    no_dorso = []
    m = b.cadeia([(r, z, h + s, e) for r, z, h, e in dorso], mat, marcas=[(lambda u, v: (no_dorso.append(u), v > 9)[1], None, None)])
    cima = b.N @ (b.V @ b.G)[:, 2]                                          # o lombo e a barriga são do corpo, não de quem olha: caído, vão com ele
    for fn, cor, tom in marcas:
        b.mat[m & fn(no_dorso[0], cima)] = b._id(b.mats, cor)
    b.solta()
    for pts, joelho in ((frente, (0.15, 0.80)), (tras, (0.60, -0.60))):
        for lado in LADOS:
            m = f"longe{i}" if longe(b, lado) else "corpo"
            q = [np.array((r * lado, z, h), float) for r, z, h, e in pts]
            comp = sum(np.linalg.norm(v - u) for u, v in zip(q[:-1], q[1:]))
            topo, chao = np.array(b.no_tronco(q[0] + (0, 0, s))) - q[0], np.array(pe(p, i), float)
            w = [(k[2] - q[-1][2]) / (q[0][2] - q[-1][2]) for k in q]
            q = dobra([k + topo * a + chao * (1 - a) for k, a in zip(q, w)], comp, joelho)
            b.cadeia([tuple(k) + (e[3],) for k, e in zip(q, pts)], mat, m, dt=1 if longe(b, lado) else 0)
            (r, z, h), e, ar = q[-1], pts[-1][3], min(1.0, max(0.0, chao[2]) / 3) * (1 - p["apaga"])
            b.osso((r, z, h - 0.6), (r, z + 0.5 - 1.9 * ar, h - pts[-1][2] + 0.8 + 0.5 * ar), e + 0.15, e + 0.45, casco, f"casco{i}", dt=1 if longe(b, lado) else 0)
            i += 1
    b.move()
    if b.frente() and p["apaga"] < 0.3:                                      # de frente a garupa recua para a sombra
        b.dt[(b.memb == b._id(b.nomes, "corpo")) & (b.T < dorso[-1][1] - 9)] = 1


def pernas(b, p, mat, frente, tras, raios, alto, casco):
    """Quatro pernas curtas que saem de baixo do corpo (porco, ovelha), com o pé no chão do mundo."""
    i = 0
    for (r, z, h), dob in ((frente, (0, -0.6, 0)), (tras, (0, 1, 0))):
        for lado in LADOS:
            quadril = b.no_tronco((r * lado * 0.9, z, h + p["sobe"]))
            b.solta()
            t = perna(b, quadril, soma((r * lado, z, alto), pe(p, i)), h * 0.55, h * 0.55, dob, raios, mat, f"perna{i}")
            ar = min(1.0, max(0.0, pe(p, i)[2]) / 3) * (1 - p["apaga"])
            e = raios[2] * 0.98
            b.osso((t[0], t[1] - 0.4 * ar, t[2] - 0.45), (t[0], t[1] + 0.4 - 1.4 * ar, t[2] - 1.0), e, e, casco, f"casco{i}")
            b.move()
            if longe(b, lado):
                b.dt[b.memb == b._id(b.nomes, f"perna{i}")] = 1
            i += 1


def rabo(b, p, raiz):
    return b.junta(raiz, roll=p["rabo"][0], pitch=p["rabo"][1])


# ─── Os 8 ────────────────────────────────────────────────────────────────────
def vaca(b, p, c):
    pelo, s = c["pelo"], p["sobe"]
    gola, cab = pescoco(p, [(0, 6, 18.6, 7.4), (0, 11, 21.2, 5.8), (0, 15.5, 23.4, 4.4)])
    inteiro(b, p, pelo, [(0, -14.5, 18.2, 6.2), (0, -10, 18.0, 7.4), (0, -2, 17.6, 8.0)] + gola,
            [(4.4, 7.5, 16, 4.6), (5.6, 7.8, 10, 3.0), (5.8, 7.6, 5.5, 2.2), (5.8, 7.8, 2.4, 2.0)],
            [(3.8, -12, 17.5, 5.6), (5.0, -11.5, 11, 3.9), (5.4, -13.2, 6.5, 2.3), (5.4, -12.6, 2.4, 2.0)])
    b.mancha([(-8, 2.5, 20.0 + s, 7, 4.6, 5.6), (-8, -12.0, 19.4 + s, 6, 4.6, 6.4), (-7, -4.4, 24.6 + s, 4, 2.0, 1.8),
              (8, 6.0, 18.0 + s, 5, 5.0, 6.0), (8, -9.0, 20.0 + s, 5, 5.0, 5.0)], c["malha"])
    b.massa((0, -9.5, 10.6 + s), (3.8, 3.6, 2.6), c["focinho"], "ubere")
    antes = rabo(b, p, (0, -16.5, 23 + s))
    x = p["rabo"][0] * 4                                                     # a ponta atrasa
    b.cadeia([(0, -16.5, 23 + s, 1.2), (-1.0, -21.6, 18 + s, 0.9), (-1.0 - x, -21.8, 10 + s, 0.9)], pelo, "rabo", dt=1)
    b.massa((-1.0 - x * 1.3, -21.8, 8.6 + s), (1.5, 1.4, 2.2), c["malha"], "tufo")
    b.G, b.g = antes
    b.move(**cab)
    b.massa((0, 17.5, 24 + s), (4.6, 5.0, 4.8), c["malha"], "cabeca", marcas=[(lambda r, z, h: (abs(r) < 0.34) & (z > -0.1), c.get("testa", pelo), None)])
    b.osso((0, 19.0, 22.0 + s), (0, 23.0, 19.0 + s), 3.8, 3.2, c.get("testa", pelo), "cabeca")
    b.massa((0, 24.2, 18.4 + s), (3.6, 2.4, 2.7), c["focinho"], "focinho")
    if p["boca"]:
        b.osso((0, 20.5, 17.8 - p["boca"] + s), (0.8 * p["boca"], 23.4, 16.2 - 1.4 * p["boca"] + s), 2.4, 2.0, c["focinho"], "queixo", dt=1)
    for l in LADOS:
        k = 0.45 if longe(b, l) else 1
        orelha(b, p, l, (4.0 * l * k, 16.0, 25.5 + s), (9.2 * l * k, 15.2, 24.6 + s), 1.8, 1.2, c["malha"])
        b.cadeia([(2.8 * l * k, 16.5, 27.6 + s, 1.3), (5.2 * l * k, 16.8, 29.4 + s, 1.1), (5.4 * l * k, 17.4, 32.0 + s, 0.4)], OSSO, f"chifre{l}")
        if b.frente():
            olho(b, p, (3.5 * l, 21.0, 25.4 + s), c["malha"], alto=2)
            b.px((1.5 * l, 26.4, 19.0 + s), c["focinho"], 3, folga=9)
        elif l < 0:
            olho(b, p, (-4.4, 19.5, 25.4 + s), c["malha"], alto=2)
            b.px((-2.6, 26.0, 19.0 + s), c["focinho"], 3, folga=9)
    b.move()


def porco(b, p, c):
    pelo, s, fundo = c["pelo"], p["sobe"], 1 if b.frente() else 0
    pernas(b, p, pelo, (4.0, 5.0, 7.5), (4.0, -7.0, 7.5), (3.0, 2.0, 1.6), 1.9, c["casco"])
    b.massa((0, -1.5, 10.4 + s), (6.8, 10.6, 6.2), pelo, dt=fundo)
    if p["mundo"][1]:                                                        # rolando, a barriga clara diz que ele está de lado
        b.mancha([(0, -1.2, 5.6 + s, 4.6, 7.6, 3.4)], (pelo[0],) + tuple(pelo[:-1]))
    antes = rabo(b, p, (0, -11.0, 12 + s))
    b.cadeia([(0, -11.6, 12 + s, 0.8), (1.0, -13.4, 13.6 + s, 0.7), (-1.0, -13.8, 14.8 + s, 0.7), (-0.6, -13.0, 12.6 + s, 0.6)], pelo, "rabo")
    b.G, b.g = antes
    gola, cab = pescoco(p, [(0, 2.5, 10.8), (0, 6.5, 11.0)])
    if p["gola"] or p["vira"] or p["estica"]:                               # a papada que liga a cabeça quando ela sai do lugar
        b.cadeia([(0, 1.5, 10.6 + s, 5.8), tuple(gola[1][:2]) + (gola[1][2] + s, 5.0)], pelo, "corpo", dt=fundo)
    b.move(**cab)
    b.massa((0, 8.5, 11.2 + s), (5.2, 5.0, 5.0), pelo, "cabeca")
    b.osso((0, 11.5, 9.8 + s), (0, 14.6, 9.0 + s), 3.4, 2.7, pelo, "cabeca")
    b.massa((0, 16.6, 8.8 + s), (3.0, 1.1, 2.4), c["focinho"], "focinho", dt=fundo)
    if p["boca"]:
        b.osso((0, 11.5, 7.6 + s), (0, 14.4, 6.6 - 1.6 * p["boca"] + s), 2.2, 1.5, c["focinho"], "queixo", dt=1)
    for l in LADOS:
        k = 0.4 if longe(b, l) else 1
        a = p["orelha"][0 if l > 0 else 1]                                   # a aba levanta
        b.plano([(1.6 * l * k, 9.5, 15.6 + s), (5.4 * l * k, 8.5, 14.8 + s), (5.8 * l * k, 12.0 - a * 1.5 - 5 * p["orelha"][2], 11.6 + 4.5 * a + s)], c["focinho"], 1 if l > 0 else 2, f"orelha{l}", b=3)
        if b.frente():
            olho(b, p, (2.5 * l, 13.0, 12.0 + s), pelo)
        elif l < 0:
            olho(b, p, (-3.4, 12.6, 11.4 + s), pelo)
    if b.frente():
        b.desenho((0, 17.0, 8.8 + s), (".aaaa.", "abbbbb", "bnbbnb", "dbbbbd", ".dddd."), dict(a=(c["focinho"], 0), b=(c["focinho"], 1), n=(PRETO, 2), d=(c["focinho"], 2)), folga=20)
    b.move()


TUFOS = ((-6, 5, 13, 3.4), (-6.8, 0, 11, 3.6), (-6.4, -5.5, 13, 3.4), (-4.5, 2.5, 17, 3.5), (-4.5, -3.5, 17, 3.5), (0, -9.5, 14, 3.8), (0, 5.5, 17.0, 3.6), (0, -0.5, 18.6, 3.6), (0, -6.5, 17.6, 3.4),
         (6, 5, 13, 3.4), (6.8, 0, 11, 3.6), (6.4, -5.5, 13, 3.4), (4.5, 2.5, 17, 3.5), (4.5, -3.5, 17, 3.5), (-3.4, 8, 12, 3.2), (3.4, 8, 12, 3.2), (-5, -7.5, 9.5, 3.0), (5, -7.5, 9.5, 3.0))


def ovelha(b, p, c):
    la, rosto, s, fundo = c["la"], c["rosto"], p["sobe"], 1 if b.frente() else 0
    pernas(b, p, rosto, (3.8, 4.5, 8), (3.8, -6.5, 8), (2.0, 1.5, 1.3), 1.8, CASCO)
    b.massa((0, -1, 12.6 + s), (7.2, 9.6, 6.6), la, dt=fundo)
    for k, (r, z, h, e) in enumerate(TUFOS):                                 # a lã balança: os de cima atrasam
        t = p["tufo"] * (h - 9) / 10
        b.massa((r, z - 0.6 * t, h + 0.7 * t + s), (e, e, e * 0.92), la, f"la{k % 3}", dt=fundo)
    antes = rabo(b, p, (0, -10.5, 13.5 + s))
    b.massa((0, -12, 12 + s), (1.8, 2.4, 2.2), la, "rabo")
    b.G, b.g = antes
    gola, cab = pescoco(p, [(0, 5.0, 13.0, 4.6), (0, 7.5, 14.6, 4.2), (0, 9.6, 16.0, 3.0)])
    if p["gola"] or p["vira"] or p["estica"]:
        b.cadeia([(r, z, h + s, e) for r, z, h, e in gola], la, "la0", dt=fundo)
    b.move(**cab)
    b.massa((0, 10.5, 16.0 + s), (3.2, 3.8, 3.8), rosto, "cabeca", pitch=-0.4)
    b.osso((0, 12.5, 14.8 + s), (0, 15.0, 12.8 + s), 2.7, 2.1, rosto, "cabeca")
    if p["boca"]:
        b.osso((0, 12.8, 12.6 + s), (0.5 * p["boca"], 14.6, 11.4 - p["boca"] + s), 1.5, 1.2, rosto, "queixo", dt=1)
    b.massa((0, 9.4, 19.4 + s), (3.6, 3.2, 2.6), la, "topete")
    for l in LADOS:
        k = 0.4 if longe(b, l) else 1
        orelha(b, p, l, (2.8 * l * k, 9.8, 17.4 + s), (6.6 * l * k, 9.4, 15.8 + s), 1.5, 0.9, rosto)
        if fechado(p):
            if b.frente() or l < 0:
                b.px((2.5 * l, 13.6, 16.4 + s) if b.frente() else (-2.8, 12.6, 16.0 + s), rosto, 3, folga=9)
        elif b.frente():
            b.px((2.5 * l, 13.6, 16.4 + s), c["olho"], 0, folga=9)
            b.px((1.5 * l, 13.6, 16.4 + s), PRETO, 3, folga=9)
        elif l < 0:
            b.px((-2.8, 12.6, 16.0 + s), c["olho"], 0, folga=9)
            b.px((-2.8, 12.6, 16.0 + s), PRETO, 3, dx=-1, folga=9)
    b.move()


def cabra(b, p, c):
    pelo, s = c["pelo"], p["sobe"]
    gola, cab = pescoco(p, [(0, 5, 15.4, 4.3), (0, 8, 19.4, 3.1), (0, 9.4, 22.4, 2.7)])
    inteiro(b, p, pelo, [(0, -8.5, 14.8 - 0.5 * p["arco"], 3.9), (0, -4, 14.0 + p["arco"], 4.9), (0, 1, 13.8, 5.0)] + gola,
            [(2.6, 4.6, 12.5, 3.0), (3.2, 5.0, 8, 1.9), (3.3, 4.8, 4.6, 1.45), (3.3, 5.0, 2.0, 1.3)],
            [(2.4, -6.6, 13.2, 3.7), (3.1, -6.2, 8.6, 2.4), (3.3, -7.8, 5.2, 1.5), (3.3, -7.2, 2.0, 1.3)], marcas=[(lambda u, v: (v > 0.66) & (u < 0.62), c["dorso"], None)])
    antes = rabo(b, p, (0, -9.5, 16.5 + s))
    b.osso((0, -9.5, 16.5 + s), (0, -11.6, 19.4 + s), 1.4, 0.8, c["dorso"], "rabo")
    b.G, b.g = antes
    b.move(**cab)
    b.massa((0, 10.8, 23.0 + s), (2.9, 3.6, 2.9), pelo, "cabeca")
    b.osso((0, 12.0, 22.2 + s), (0, 15.6, 20.2 + s), 2.5, 1.7, pelo, "cabeca")
    if p["boca"]:
        b.osso((0, 12.4, 20.0 + s), (0.5 * p["boca"], 14.8, 18.8 - 1.4 * p["boca"] + s), 1.5, 1.1, pelo, "queixo", dt=1)
    b.osso((0, 14.4, 18.8 + s), (0, 13.6 + 1.2 * p["boca"], 15.2 + s), 1.3, 0.5, c["dorso"], "barba")
    for l in LADOS:
        k = 0.4 if longe(b, l) else 1
        b.cadeia([(1.5 * l, 9.8, 25.2 + s, 1.4), (2.8 * l, 7.6, 29.0 + s, 1.1), (4.0 * l, 3.6, 30.0 + s, 0.4)], c["chifre"], f"chifre{l}")
        orelha(b, p, l, (2.6 * l * k, 9.8, 23.4 + s), (6.4 * l * k, 9.2, 21.6 + s), 1.3, 0.8, c["dorso"])
        if b.frente():
            olho(b, p, (2.5 * l, 13.4, 23.4 + s), pelo)
        elif l < 0:
            olho(b, p, (-2.6, 12.6, 23.0 + s), pelo)
    b.px((0, 17.4, 20.6 + s), CASCO, 2, folga=9)
    b.move()


PINTAS = ((-9.5, 22.0), (-5.6, 22.6), (-1.6, 22.4), (2.4, 22.8), (-7.6, 19.4), (-3.4, 19.8), (0.6, 19.6), (-10.4, 17.6), (-5.4, 17.0))


def veado(b, p, c):
    pelo, claro, s = c["pelo"], c["claro"], p["sobe"]
    gola, cab = pescoco(p, [(0, 6, 20.0, 4.6), (0, 9, 24.4, 3.3), (0, 11, 29.4, 2.6)])
    inteiro(b, p, pelo, [(0, -10.5, 19.8 - 0.5 * p["arco"], 4.3), (0, -5, 18.8 + p["arco"], 5.0), (0, 1, 18.2, 5.3)] + gola,
            [(2.6, 5.4, 17, 3.4), (3.2, 5.8, 11, 1.9), (3.3, 5.6, 6.5, 1.35), (3.3, 5.8, 2.4, 1.15)],
            [(1.9, -8.4, 18.2, 4.1), (3.0, -7.6, 12.4, 2.7), (3.3, -9.6, 7.6, 1.5), (3.3, -8.8, 2.4, 1.15)], marcas=[(lambda u, v: v < -0.62 - 3.0 * np.maximum(0, abs(u - 0.27) - 0.14), claro, None)])
    b.mancha([(0, -15.6, 18.8 + s, 7, 3.6, 4.4)], claro)                    # a anca clara
    if not b.frente():
        for z, h in PINTAS:
            x, y, _ = b.tela((-5.2, z, h + s))
            if b.mat[int(math.floor(y)) + b.oy, int(math.floor(x)) + b.ox]:  # caído, a pinta da beira não fica no ar
                b.px((-5.2, z, h + s), claro, 0, folga=1.5 if p["mundo"][1] else 9)
    antes = rabo(b, p, (0, -12.6, 21.4 + s))
    b.osso((0, -12.6, 21.4 + s), (0, -14.4, 19.0 + s), 1.4, 0.9, claro if p["rabo"][1] < -0.8 else pelo, "rabo")      # erguido, mostra o branco
    b.G, b.g = antes
    b.move(**cab)
    b.massa((0, 12.4, 30.6 + s), (3.2, 3.4, 3.0), pelo, "cabeca")
    b.osso((0, 13.6, 29.6 + s), (0, 17.4, 27.4 + s), 2.2, 1.6, pelo, "cabeca", marcas=[(lambda u, v: (v < -0.15) | ((u > 0.80) & (not b.frente())), claro, None)])
    if p["boca"]:
        b.osso((0, 13.8, 27.6 + s), (0.4 * p["boca"], 16.6, 26.0 - 1.2 * p["boca"] + s), 1.3, 1.0, claro, "queixo", dt=1)
    if b.frente():
        b.desenho((0, 19.0, 26.6 + s), ("cnnc", "cccc", ".dd."), dict(n=(PRETO, 2), c=(claro, 0), d=(claro, 2)), folga=20)
    else:
        b.px((0, 19.0, 28.0 + s), PRETO, 2, folga=9)
    for l in LADOS:
        k = 0.4 if longe(b, l) else 1
        orelha(b, p, l, (2.4 * l * k, 11.0, 31.6 + s), (6.6 * l * k, 9.6, 32.4 + s), 1.6, 0.7, pelo)
        if c["galhada"]:
            b.cadeia([(1.4 * l, 11.4, 32.6 + s, 0.9), (4.2 * l, 9.0, 37.0 + s, 0.8), (6.8 * l, 8.6, 41.0 + s, 0.7), (6.0 * l, 10.4, 45.0 + s, 0.4)], c["galhada"], f"galho{l}")
            b.osso((3.4 * l, 9.8, 35.8 + s), (3.4 * l, 13.6, 39.0 + s), 0.7, 0.4, c["galhada"], f"galho{l}")
            b.osso((6.4 * l, 8.8, 40.0 + s), (9.0 * l, 6.4, 43.0 + s), 0.7, 0.4, c["galhada"], f"galho{l}")
        if b.frente():
            olho(b, p, (2.5 * l, 14.6, 30.4 + s), pelo, 3, folga=20)
        elif l < 0:
            olho(b, p, (-2.6, 14.0, 30.6 + s), pelo)
    b.move()


def pes_de_ave(b, p, r, h, cor, dedo=2.0):
    """Coxa curta, canela e três dedos: linha de 1 px que dobra para trás quando o pé sobe."""
    for i, l in enumerate(LADOS):
        topo = b.no_tronco((r * l, 0.2, h + p["sobe"]))
        b.solta()
        d = pe(p, i)
        q = np.array((r * l + d[0], 0.6 + d[1], 0.2 + d[2]))
        ar = min(1.0, max(0.0, d[2]) / 2)
        meio = (np.array(topo) + q) / 2 + (0, -1.4 * ar - 0.3, 0.2)
        b.linha([topo, tuple(meio), tuple(q)], cor, 1, folga=9, inteira=True)
        for k in range(1, 3 if dedo > 1.5 else 2):
            b.px((q[0], q[1] + k * (1 - 0.6 * ar), q[2] + 0.2 - k * 0.9 * ar), cor, 1, folga=9)
        b.move()


def asa(b, p, l, raiz, raios, mat, dt, comp):
    """Fechada, é a massa colada no flanco; aberta, sai do ombro para o lado e bate."""
    k = p["asa"]
    r, z, h = raiz
    if k < 0.15:
        b.massa((r * l, z, h), raios, mat, f"asa{l}", pitch=0.25, dt=dt)
        return
    ang, a = p["bate"], comp * k                                             # bate > 0 = para cima
    ponta = ((r + a * cos(ang)) * l, z - 0.8 - 1.2 * k, h + 0.6 + a * sen(ang))
    meio = ((r + a * 0.55 * cos(ang * 0.7)) * l, z + 0.8, h + 1.4 + a * 0.55 * sen(ang * 0.7))
    fio = lambda f, dz: ((r + a * f * cos(ang)) * l, z - dz, h - 1.6 + a * f * sen(ang))      # as penas de voo pendem atrás: de frente a asa tem corpo
    t = 1 if l < 0 else 2
    b.plano([(r * l * 0.5, z + 2.0, h + 1.2), meio, ponta, fio(0.85, 2.6), fio(0.5, 3.4), (r * l * 0.5, z - 3.0, h - 1.2)], mat, t, f"asa{l}", b=0.6)
    b.linha([(r * l * 0.7, z + 1.6, h + 1.2), meio, ponta], mat, t - 1, folga=3, inteira=True)


def galinha(b, p, c):
    pena, s = c["pena"], p["sobe"]
    pes_de_ave(b, p, 1.4, 3.2, c["bico"])
    b.massa((0, -0.4, 6.0 + s), (3.5, 4.8, 3.5), pena, pitch=0.2)
    antes = rabo(b, p, (0, -3.6, 7.4 + s))
    for r in (-1.2, 0, 1.2):
        b.osso((r * 0.6, -3.6, 7.4 + s), (r * (1.2 if b.frente() else 1), -6.8, (8.2 if b.frente() else 11.0) + s), 1.6, 0.9, c["cauda"], "rabo")
    b.G, b.g = antes
    for l in LADOS:
        asa(b, p, l, (3.0, -0.8, 6.4 + s), (1.2, 3.2, 2.2), pena, 1, 5.4)
    gola, cab = pescoco(p, [(0, 2.6, 7.6, 2.4), (0, 3.8, 10.4, 1.8), (0, 4.2, 12.0, 1.8)])
    b.cadeia([(r, z, h + s, e) for r, z, h, e in gola], pena, "cabeca")
    b.move(**cab)
    b.osso((0, 5.8, 11.8 + s), (0, 7.8, 11.2 + s), 0.9, 0.5, c["bico"], "bico", b=1)
    if p["boca"]:
        b.osso((0, 5.6, 10.8 + s), (0, 7.2, 9.8 + s), 0.6, 0.4, c["bico"], "bico", dt=1, b=1)
    for z, h in ((4.0, 14.6),) if b.frente() else ((5.0, 14.4), (3.8, 14.8), (2.6, 14.2)):
        b.osso((0, z, 13.0 + s), (0, z, h + s), 0.8, 0.6, c["crista"], "crista", b=1.2 if b.costas else 0)
    b.px((0, 6.0, 9.8 + s), c["crista"], 1, folga=9)
    for l in LADOS:
        if b.frente() or l < 0:
            q = (1.5 * l, 5.4, 12.6 + s) if b.frente() else (-1.6, 5.0, 12.4 + s)
            b.px(q, pena if fechado(p) else PRETO, 3 if fechado(p) else 2, folga=9)
    b.move()


def pato(b, p, c):
    pena, s = c["pena"], p["sobe"]
    if p["nado"]:
        b.solo = 0.0
    else:
        for i, l in enumerate(LADOS):
            topo, d = b.no_tronco((1.5 * l, 0.2, 2.4 + s)), pe(p, i)
            b.solta()
            q = (1.6 * l + d[0], 0.6 + d[1], 0.5 + d[2])
            ar = min(1.0, max(0.0, d[2]) / 2)
            b.osso(topo, q, 0.8, 0.8, c["bico"], f"pe{l}")
            b.osso(q, (q[0], q[1] + 1.6 - 0.8 * ar, q[2] - 0.8 * ar), 0.7, 0.9, c["bico"], f"pe{l}")
            b.move()
    b.massa((0, -0.8, 4.8 + s), (3.5, 5.8, 3.3), pena, marcas=[(lambda r, z, h: z > 0.62, c["peito"], None)])
    antes = rabo(b, p, (0, -5.0, 5.6 + s))
    b.osso((0, -5.0, 5.6 + s), (0, -7.8, 7.6 + s), 1.9, 0.7, c["asa"], "rabo")
    b.G, b.g = antes
    for l in LADOS:
        asa(b, p, l, (2.9, -1.6, 5.6 + s), (1.3, 4.0, 2.0), c["asa"], 0, 6.4)
    gola, cab = pescoco(p, [(0, 2.6, 5.4, 2.2), (0, 3.4, 6.8, 1.9), (0, 4.2, 9.4, 1.6)])
    b.cadeia([(r, z, h + s, e) for r, z, h, e in gola], c["colar"], "pescoco")
    b.move(**cab)
    b.massa((0, 4.8, 11.2 + s), (2.2, 2.4, 2.2), c["cabeca"], "cabeca")
    b.osso((0, 6.8, 10.8 + s), (0, 8.6 if b.frente() else 9.6, 10.2 + s), 1.2, 1.1, c["bico"], "bico", b=1)
    if p["boca"]:
        b.osso((0, 6.4, 9.6 + s), (0, 8.4, 8.4 + s), 0.8, 0.8, c["bico"], "bico", dt=1, b=1)
    for l in LADOS:
        if b.frente() or l < 0:
            q = (1.5 * l, 6.4, 12.0 + s) if b.frente() else (-2.0, 5.8, 11.8 + s)
            b.px(q, c["cabeca"] if fechado(p) else PRETO, 0 if fechado(p) else 3, folga=9)
    b.move()


def coelho(b, p, c):
    pelo, claro, s = c["pelo"], c["claro"], p["sobe"]
    for i, l in enumerate(LADOS):
        ombro, d = b.no_tronco((1.6 * l, 2.6, 2.6 + s)), pe(p, i)
        ancas, t = b.no_tronco((2.3 * l, -2.2, 2.6 + s * 0.5)), pe(p, i + 2)
        b.solta()
        b.osso(ombro if any(d) or p["tronco"][0] else (1.6 * l, 2.6, 2.0), (1.7 * l + d[0], 3.8 + d[1], 0.7 + d[2]), 1.0, 0.9, claro, f"mao{l}", marcas=[(lambda u, v: u < 0.5, pelo, None)] if any(d) else ())
        if any(t) or p["tronco"][0]:                                         # o pé comprido de trás só aparece fora do lugar
            q = (2.3 * l + t[0], -1.6 + t[1], 0.9 + t[2])
            b.osso(ancas, q, 1.7, 1.0, pelo, f"coxa{l}")
            b.osso(q, (q[0], q[1] + 1.6, q[2] - 0.2), 0.9, 0.8, claro, f"pe{l}")
        b.move()
        b.massa((2.3 * l, -2.2, 2.6 + s * 0.5), (1.6, 3.0, 2.4), pelo, f"coxa{l}")
    b.massa((0, -1.0, 4.2 + s), (3.1, 4.4, 3.6), pelo, pitch=0.2)
    if p["apaga"] > 0.5 or p["tronco"][0] > 0.6:                             # a barriga clara, à vista em pé e caído
        b.massa((0, 0.2, 3.5 + s), (2.3, 4.0, 3.2), claro, "barriga", pitch=0.2, dt=1)
    b.massa((0, -5.4, 4.2 + s), (1.6, 1.5, 1.6), claro, "rabo", dt=-1)
    b.move(*(tuple(p["cab"]) + (0,) * 6)[:6], eixo=(0, 1.8, 6.0))
    b.massa((0, 3.4, 7.4 + s), (2.5, 2.9, 2.4), pelo, "cabeca")
    b.massa((0, 5.6, 6.6 + s), (1.5, 1.2, 1.2), claro, "focinho")
    for i, l in enumerate(LADOS):
        k = 0.7 if longe(b, l) else 1
        antes = b.junta((1.2 * l * k, 2.6, 9.0 + s), pitch=p["orelha"][2] + p["orelha"][i], roll=-0.25 * l * p["orelha"][i])
        b.cadeia([(1.2 * l * k, 2.6, 9.0 + s, 1.0), (1.7 * l * k, 1.6, 11.6 + s, 1.1), (2.0 * l * k, 0.6, 14.2 + s, 0.5)], pelo, f"orelha{l}", dt=1 if longe(b, l) else 0)
        if b.frente() and p["orelha"][2] < 0.8:
            b.px((1.6 * l, 2.6, 11.4 + s), c["orelha"], 1, folga=9)
            b.px((1.6 * l, 2.6, 12.4 + s), c["orelha"], 1, folga=9)
        b.G, b.g = antes
        if b.frente():
            b.px((1.5 * l, 5.6, 8.2 + s), pelo if fechado(p) else PRETO, 3, folga=9)
        elif l < 0:
            b.px((-2.2, 4.6, 8.0 + s), pelo if fechado(p) else PRETO, 3, folga=9)
    b.px((0, 7.0, 7.2 + s), c["orelha"], 1, folga=9)
    b.move()


# ─── Pelagens (dado) ─────────────────────────────────────────────────────────
_v = {k: next(iter(e["subs"].values())) for k, e in M.ANIMAIS.items()}       # as cores aprovadas
ANIMAIS = {
    "galinha": dict(nome="Galinha", fn=galinha, prof=0.42, bioma="grass", garupa=(0, 0, 3.4), tomba=(3.2, 0, 0), subs={
        "branca": _v["galinha"],
        "ruiva": dict(_v["galinha"], pena=((212, 140, 88), (176, 100, 64), (128, 68, 54), (86, 46, 48)), cauda=((112, 82, 80), (80, 56, 62), (58, 42, 52), (42, 32, 42)))}),
    "porco": dict(nome="Porco", fn=porco, prof=0.44, nuca=(0.7, -1.0), bioma="grass", garupa=(0, -6, 7), tomba=(6.6, 0, 0), base=((0, 1, 0), (0, 0, 0), (0, 3, 0), (0, -1, 0)), subs={"rosado": _v["porco"]}),
    "ovelha": dict(nome="Ovelha", fn=ovelha, prof=0.44, bioma="grass", garupa=(0, -6, 8), tomba=(8.2, 0, 0), base=((0, 1, 0), (0, 0, 0), (0, 3, 0), (0, -1, 0)), subs={
        "branca": _v["ovelha"],
        "escura": dict(la=((142, 122, 114), (108, 88, 86), (80, 64, 68), (58, 46, 54)), rosto=((92, 76, 76), (64, 52, 58), (48, 38, 46), (36, 28, 38)), olho=OSSO)}),
    "vaca": dict(nome="Vaca", fn=vaca, prof=0.42, nuca=(0.75, -1.25), bioma="grass", garupa=(0, -12, 15), tomba=(8.4, 0, 0), base=((0, 1, 0), (0, 0, 0), (-2.5, 2, 0), (0, -1, 0)), subs={
        "malhada": _v["vaca"],
        "parda": dict(pelo=((210, 156, 108), (174, 118, 82), (130, 82, 66), (90, 56, 54)), malha=((178, 122, 86), (142, 90, 68), (104, 64, 58), (72, 44, 48)), testa=((232, 200, 158), (206, 168, 128), (158, 120, 100), (112, 82, 78)), focinho=ROSA)}),
    "cabra": dict(nome="Cabra", fn=cabra, prof=0.42, nuca=(0.0, -1.8), bioma="hills", garupa=(0, -7, 12), tomba=(5.2, 0, 0), base=((0, 1, 0), (0, 0, 0), (-2.0, 3.4, 0), (0, -1, 0)), subs={"parda": _v["cabra"]}),
    "pato": dict(nome="Pato", fn=pato, prof=0.42, bioma="grass", garupa=(0, 0, 2.6), tomba=(3.4, 0, 0), subs={
        "macho": _v["pato"],
        "femea": dict(_v["pato"], pena=((196, 164, 126), (160, 126, 98), (118, 90, 78), (80, 60, 60)), asa=((156, 120, 90), (120, 88, 70), (86, 62, 58), (60, 44, 48)), peito=((184, 148, 110), (148, 112, 86), (108, 80, 70), (74, 54, 54)),
                      colar=((206, 176, 138), (172, 138, 108), (128, 98, 84), (88, 66, 64)), cabeca=((172, 136, 100), (134, 100, 78), (98, 72, 64), (68, 50, 52)), bico=((214, 164, 94), (180, 124, 68), (130, 86, 58)))}),
    "coelho": dict(nome="Coelho", fn=coelho, prof=0.42, bioma="grass", garupa=(0, -3.5, 2.0), tomba=(3.0, 0, 0), subs={"do mato": _v["coelho"]}),
    "veado": dict(nome="Veado", fn=veado, prof=0.40, nuca=(0.0, -1.8), bioma="forest", garupa=(0, -8, 17), tomba=(5.4, 0, 0), base=((0, 1, 0), (0, 0, 0), (-2.5, 1.5, 0), (0, -1.5, 0)), subs={
        "macho": _v["veado"],
        "femea": dict(_v["veado"], galhada=None)}),
}
M.ESPECIES.update(ANIMAIS)


def monta(esp, vista, sub=None, tela=None, **pose):
    """M.monta com os pés da pose somados à `base` do bicho (menos nos ciclos de passo, que já dizem onde o pé está)."""
    base, dados, k = ANIMAIS[esp].get("base", ()) if vista not in ("down", "up") else (), pose.get("pes", ()), 1 - pose.get("solto", 0.0)
    g = pose.get("mundo", (0, 0))[1]
    if "up" in vista and g > 1.2 and "nuca" in ANIMAIS[esp]:                 # caído de costas para quem olha: o pescoço arqueia para trás (na diagonal, dobra para as patas), senão o corpo tapa a cabeça
        k2 = min(1.0, (g - 1.2) / 0.4)
        pose = dict(pose, vira=pose.get("vira", 0) * (1 - k2), gola=pose.get("gola", 0) * (1 - k2) + ANIMAIS[esp]["nuca"][vista != "up"] * k2, estica=0.1 * k2, cab=(0, 0, 0, -0.3 * k2, 0, 0))
    junta = lambda l, i: l[i] if i < len(l) else (0, 0, 0)
    return M.monta(esp, vista, sub, tela=tela, **{**pose, "pes": [soma(junta(dados, i), tuple(v * k for v in junta(base, i))) for i in range(4)]})


# ─── Ações ───────────────────────────────────────────────────────────────────
def folego(alto, n=6, **leva):
    """Parado: 6 quadros de respiração; leva = {parte: função(fase) -> valor}."""
    return [(1, dict(sobe=alto * (0.5 - 0.5 * cos(PI2 * k / n)), **{a: f(k / n) for a, f in leva.items()})) for k in range(n)]


def anda4(A_, alto, bob=0.4, gola=0.05, n=8, duty=0.66, **mais):
    """Passo de quatro tempos: trás esquerda, frente esquerda, trás direita, frente direita. A cabeça acompanha."""
    f = (0.75, 0.25, 0.5, 0.0)
    return ciclo(n, lambda t: dict(pes=[pousa(t, k, duty, A_, alto) for k in f], solto=1, sobe=bob * cos(2 * PI2 * t + 0.6), gola=gola * cos(2 * PI2 * (t - 0.06)),
                                   tronco=(0, 0.03 * sen(PI2 * t), 0.03 * sen(PI2 * t), 0, 0, 0), rabo=(0.22 * sen(PI2 * (t - 0.15)), 0), **{a: g(t) for a, g in mais.items()}))


def galopa(A_, alto, pulo, pitch, f=(0.52, 0.42, 0.10, 0.0), duty=0.30, n=8, gola=0.0, baixa=-0.6, atraso=0.12, abre=0.0, **mais):
    """Trás, trás, frente, frente; recolhe no ar. O pescoço compensa o tronco e chega depois."""
    def q(t):
        g, d = pitch * sen(PI2 * (t - 0.08)), pitch * sen(PI2 * (t - 0.08 - atraso))
        ar = pulo * (monte(t, 0.90, 0.16) + 0.45 * monte(t, 0.36, 0.12))
        return dict(pes=[soma(pousa(t, k, duty, A_, alto), (0, abre if i < 2 else -abre, 0)) for i, k in enumerate(f)], solto=1, mundo=(0, 0, 0, 0, 0, ar), tronco=(g, 0, 0, 0, 0, baixa), gola=gola - d * 1.1, **{a: h(t) for a, h in mais.items()})
    return ciclo(n, q)


def salta(A_, duty, n, pulo, arfa, chega, voo, alto, puxa, arco, gola=0.0, pescoco_=0.95, vezes=1, gingado=0.0, **mais):
    """Corrida aos saltos: `chega` = a fase em que cada pé toca o chão (frente, frente, trás, trás); `voo` = (sai, pousa, altura extra do repique).
    O pé só recua enquanto o corpo está no chão; no ar o corpo faz parábola e as patas recolhem (alto = quanto sobem, puxa = quanto vêm para
    baixo da barriga). `arco` = o lombo arredonda recolhido e estica no impulso. vezes = saltos por ciclo, com o gingado trocando de lado."""
    sai, cai_, rep = voo

    def pe_(t, i):
        u = (t - chega[i]) % 1
        if u < duty:
            return (0, A_ * (1 - 2 * u / duty), 0)
        w = (u - duty) / (1 - duty)
        return (0, -A_ + 2 * A_ * w * w * (3 - 2 * w) + puxa[i // 2] * sen(math.pi * w), alto[i // 2] * sen(math.pi * w) ** 0.6)

    def q(T):
        t, lado = (T * vezes) % 1, 1 if int(T * vezes) % 2 == 0 else -1
        w = (t - sai) / (cai_ - sai)
        ar = pulo * 4 * w * (1 - w) if 0 < w < 1 else 0.0
        v = (t - cai_ - duty) / max(0.01, 1 - cai_ - duty)
        ar += rep * 4 * v * (1 - v) if 0 < v < 1 else 0.0
        meio = (sai + cai_) / 2
        g, d = [arfa * cos(PI2 * (t - meio + 0.25 - k)) for k in (0.0, 0.07)]
        a = 0.0 if not 0 < w < 1 else sen(math.pi * w)
        return dict(pes=[pe_(t, i) for i in range(4)], solto=1, mundo=(0, 0, 0, 0, 0, ar), tronco=(g, gingado * lado * a, 0.6 * gingado * lado * a, 0, 0, -0.8 * (1 - a)),
                    gola=gola - d * pescoco_, arco=arco * a - 0.4 * arco * (1 - a), **{k: h(t) for k, h in mais.items()})
    return ciclo(n, q)


def freia(k=1.0, gola=0.15):
    f = dict(tronco=(0.07 * k, 0, 0, 0, -3.6 * k, -1.8 * k), gola=gola, pes=[(1, 6 * k, 0), (-1, 5 * k, 0), (0, 4 * k, 0), (0, 5 * k, 0)], orelha=(0.2, 0.2, -0.3))
    s = dict(tronco=(-0.05 * k, 0, 0, 0, 1.2 * k, -0.8), gola=-gola * 0.8, pes=[(0, 2 * k, 0), (0, 2 * k, 0), (0, 1 * k, 0), (0, 2 * k, 0)])
    return [(1, vai({}, f, 0.7)), (1.6, f), (1, vai(f, s, 0.6)), (1.2, s), (1, vai(s, {}, 0.6))]


def volta(quadros):
    """A mesma transição de trás para a frente."""
    return [(d, p) for d, p in quadros[::-1]]


def sustos(d, tempos=(1, 1.4, 1.2)):
    return [(tempos[0], d), (tempos[1], vai(d, {}, 0.3)), (tempos[2], vai(d, {}, 0.72))]


def apoia(g, beira, meio, raio):
    """Quanto o corpo sobe para rolar em cima do chão, e não para dentro dele (beira = r do eixo; meio = altura do centro)."""
    return max(0.0, raio - (beira * sen(g) + meio * cos(g)))


def deita(alto, fundo, enc, sol, corpo, inclina=0.0, chato=0.80):
    """Queda de lado: cai(g, u, v, go, dh, a). O corpo já baixou `fundo` e rola g para a direita dele; u leva os pés de encolhidos (enc) a
    largados (sol), para a frente e para trás, fora do chão: bicho caído não pode parecer em pé. v = a cabeça desce até o chão.
    As patas de cima (as da esquerda) caem até o chão, com r > 0: apontadas para quem olha, viravam bolas em cima do corpo.
    chato = quanto da largura sobra quando o corpo solta o peso; inclina = de frente baixa (ajoelhado) ou alta (sentado), como estava antes de rolar."""
    def cai(g, u, v=0.0, go=0.0, dh=0.0, a=1.0, **m):
        k = 1 + (chato - 1) * u
        ps = [tuple(x + (y - x) * u for x, y in zip(p, q)) for p, q in zip(enc, sol)]
        return dict(dict(mundo=(0, g, 0, -alto * sen(min(g, 1.57)), 0, dh + apoia(g, corpo[0] * k, *corpo[1:])), tronco=(inclina * (1 - u) ** 2, 0, 0, 0, 0, -fundo), pes=ps, vira=v, gola=go, cab=(0, 0, 0, 0, -v * 0.75, 0), apaga=a, boca=0.35 * a, amassa=(k, 1 + 0.06 * u, 1)), **m)
    return cai


def vaca_():
    come = dict(gola=-1.18, estica=0.10, tronco=(-0.05, 0, 0, 0, 0, -0.5), pes=[(0, 3.5, 0), (0, -1.5, 0), (0, 0, 0), (0, 0, 0)], cab=(0, 0, 0, 0.10, 0, 0))
    puxa = lambda t: dict(come, gola=-1.18 + 0.05 * sen(PI2 * t), cab=(0.5 * sen(PI2 * t), 0, 0, 0.10 + 0.10 * sen(PI2 * t), 0.10 * sen(PI2 * t), 0), boca=0.5 + 0.5 * cos(2 * PI2 * t), rabo=(0.5 * sen(PI2 * (t - 0.2)), 0), orelha=(0, 0.6 * monte(t, 0.5, 0.15), 0))
    dor = dict(tronco=(0.10, 0.07, 0, 0, -2.5, 0), gola=0.35, vira=0.35, boca=1.0, rabo=(0.6, -0.5), orelha=(0.4, 0.4, 0.6))
    joelho = dict(tronco=(-0.30, 0.03, 0, 0, 2, -4.5), gola=-0.30, boca=0.4, apaga=0.2, pes=[(0, -4, 1.2), (0, -5, 1.0), (0, 1, 0), (0, 1, 0)])
    peito = dict(tronco=(-0.10, 0.06, 0, 0, 1, -9.0), gola=-0.10, apaga=0.3, pes=[(1, -3, 0.8), (-1, -4, 0.8), (1, 3, 0), (-1, 4, 0)])
    cai = deita(8, 9.0, [(1, -3, 0.8), (-1, -4, 0.8), (1, 3, 0), (-1, 4, 0)], [(0, 5.0, -6.0), (5.0, 12.0, -2.0), (0, -5.0, -6.0), (5.0, -12.0, -2.0)], (8.4, 9, 8.2), -0.10)
    mexe = dict(gola=0.10, rabo=(-1.0, -0.35))
    return dict(
        idle=(5, True, folego(0.9, 8, rabo=lambda t: (0.35 * sen(PI2 * t), 0), gola=lambda t: 0.03 * sen(PI2 * (t - 0.2)))),
        gesto=(8, False, [(1, dict(rabo=(0.5, -0.1))), (1, dict(rabo=(1.0, -0.3), orelha=(0, 0.5, 0), vira=-0.10)), (1, dict(rabo=(0.2, -0.45), orelha=(0, -0.3, 0.3), vira=-0.25)), (1, dict(mexe, vira=-0.38, orelha=(0, 0.5, 0))), (1.6, dict(mexe, vira=-0.42, rabo=(-0.7, -0.5), boca=0.5)),
                          (1, dict(vira=-0.38, rabo=(0.4, -0.3), gola=0.10, orelha=(0, 0.6, 0))), (1, dict(vira=-0.25, rabo=(0.9, 0), boca=0.5)), (1, dict(vira=-0.08, rabo=(0.3, 0))), (1, dict(rabo=(-0.3, 0)))]),
        baixa=(9, False, [(1, vai({}, come, 0.2)), (1, vai({}, come, 0.55)), (1, vai({}, come, 0.88))]),
        come=(6, True, ciclo(8, puxa)),
        levanta=(9, False, volta([(1, vai({}, come, 0.15)), (1, vai({}, come, 0.5)), (1, vai({}, come, 0.85))])),
        walk=(9, True, anda4(6.0, 3.0, 0.5, 0.06), (6.0, 0.66)),
        run=(13, True, galopa(8.6, 4.6, 2.2, 0.12, duty=0.32, gola=-0.22, rabo=lambda t: (0.3 * sen(PI2 * t), -1.1 + 0.25 * sen(PI2 * (t - 0.25))), orelha=lambda t: (0.2, 0.2, 0.5)), (8.6, 0.32)),
        freia=(10, False, freia(1.0)),
        hurt=(10, False, sustos(dict(tronco=(0.08, 0.09, 0.08, 0, -3.0, -0.6), gola=0.28, vira=0.35, boca=1.0, rabo=(0.8, -0.4), orelha=(0.4, 0.4, 0.5), pes=[(0, -1, 0), (0, 2, 1.5), (0, -2, 0), (0, -2, 0)]))),
        death=(8, False, [(1.3, dor), (0.9, vai(dor, joelho, 0.55)), (1.5, joelho), (0.9, vai(joelho, peito, 0.6)), (1.8, peito), (0.8, cai(0.40, 0.1, a=0.5)), (0.7, cai(1.05, 0.12, -0.20, 0.10, a=0.6)), (1.3, cai(1.75, 1.0, -0.25, 0.15)), (1, cai(1.52, 0.9, 0.05, 0.05, 0.7)),
                          (1.2, cai(1.66, 1.0, 0.45)), (5, cai(1.62, 1.0, 0.60, -0.05))]))


def porco_():
    come = dict(gola=-0.50, tronco=(-0.10, 0, 0, 0, 0.5, -0.8), estica=0.12)
    fuca = lambda t: dict(come, gola=-0.50 + 0.18 * monte(t, 0.40, 0.30), cab=(0, 1.6 * monte(t, 0.40, 0.30), 0, 0.30 * monte(t, 0.42, 0.22), 0.18 * sen(PI2 * t), 0), orelha=(0.4 * monte(t, 0.55, 0.2), 0.4 * monte(t, 0.5, 0.2), 0), rabo=(0.7 * sen(2 * PI2 * t), 0), boca=0.6 * monte(t, 0.8, 0.25))
    grito = dict(tronco=(0.20, 0.10, 0.08, 0, -2, 0.4), gola=0.40, boca=1.3, orelha=(0.8, 0.8, 0.4), pes=[(0, 1, 2.5), (0, 2, 3.5), (0, 0, 0), (0, 0, 0)])
    senta = dict(tronco=(0.32, 0.05, 0, 0, -1, -3.0), gola=-0.05, boca=0.6, apaga=0.2, pes=[(0, 1, 0), (0, 2, 0), (1.5, 4, 0), (-1.5, 5, 0)])
    cai = deita(5, 2.2, [(0, 1, 0), (0, 2, 0), (1.5, 3, 0), (-1.5, 4, 0)], [(0, 5.0, -2.0), (4.0, 7.0, -1.0), (0, -5.0, -2.0), (4.0, -7.0, -1.0)], (6.6, 8.2, 6.2), 0.32)
    return dict(
        idle=(5, True, folego(0.7, 6, rabo=lambda t: (0.35 * sen(PI2 * t), 0), cab=lambda t: (0, 0, 0.3 * sen(PI2 * t), 0, 0, 0))),
        gesto=(9, False, [(1, dict(gola=0.14)), (1, dict(gola=0.26, cab=(0, 0, 0, 0.12, 0, 0), rabo=(0.8, 0))), (1, dict(gola=0.28, cab=(0, 0.7, 0.3, 0.16, -0.15, 0), rabo=(-0.8, 0))), (1, dict(gola=0.26, cab=(0, 0, 0, 0.10, -0.2, 0), orelha=(0.7, 0.7, 0), rabo=(0.8, 0))),
                          (1, dict(gola=0.28, cab=(0, 0.7, 0.3, 0.16, -0.1, 0), rabo=(-0.8, 0))), (1, dict(gola=0.24, orelha=(0.7, 0.7, 0), rabo=(0.8, 0))), (1.4, dict(gola=0.12, rabo=(-0.4, 0)))]),
        baixa=(10, False, [(1, vai({}, come, 0.35)), (1, vai({}, come, 0.8))]),
        come=(8, True, ciclo(8, fuca)),
        levanta=(10, False, [(1, vai({}, come, 0.7)), (1, vai({}, come, 0.25))]),
        walk=(12, True, anda4(4.0, 2.2, 0.4, 0.05, orelha=lambda t: (0.25 + 0.25 * sen(2 * PI2 * t),) * 2 + (0,)), (4.0, 0.66)),
        run=(17, True, galopa(6.4, 2.3, 2.0, 0.15, abre=1.2, gola=-0.05, orelha=lambda t: (0.5 + 0.5 * sen(PI2 * (t - 0.3)),) * 2 + (0.3,), rabo=lambda t: (0.6 * sen(2 * PI2 * t), 0.3)), (6.4, 0.30)),
        freia=(11, False, freia(0.8, 0.10)),
        hurt=(10, False, sustos(dict(grito, mundo=(0, 0, 0, 0, 0, 1.2)))),
        death=(9, False, [(1.2, grito), (0.8, vai(grito, senta, 0.6)), (1.8, senta), (0.8, cai(0.45, 0.2, a=0.5)), (0.7, cai(1.25, 0.7, a=0.6, dh=0.4)), (1.0, cai(1.90, 1.0, 0.1)), (0.8, cai(1.55, 0.6, 0.1, dh=1.6)),
                          (1.2, cai(1.78, 1.0, 0.25)), (1.0, cai(1.74, 0.8, 0.45)), (5, cai(1.72, 1.0, 0.60, -0.05))]))


def ovelha_():
    come = dict(gola=-1.55, estica=0.55, tronco=(-0.06, 0, 0, 0, 0, -0.4), cab=(0, 0, 0, 0.62, 0, 0), pes=[(0, 1.5, 0), (0, -1, 0), (0, 0, 0), (0, 0, 0)])
    puxa = lambda t: dict(come, cab=(0, 0.6 * sen(PI2 * t), 0, 0.62 + 0.10 * sen(PI2 * t), 0.12 * sen(PI2 * t), 0), boca=0.5 + 0.5 * cos(2 * PI2 * t), orelha=(0, 0.6 * monte(t, 0.6, 0.15), 0), rabo=(0.6 * monte(t, 0.25, 0.2) * sen(4 * PI2 * t), 0))
    dor = dict(tronco=(0.08, 0.10, 0.06, 0, -2, 0), gola=0.30, boca=1.2, orelha=(0.6, 0.6, 0.3), tufo=1.2, pes=[(0, 0, 0), (0, 2, 2), (0, 0, 0), (0, 0, 0)])
    barriga = dict(tronco=(-0.05, 0.04, 0, 0, 0.5, -5.8), gola=-0.35, cab=(0, 0, 0, -0.15, 0, 0), apaga=0.4, tufo=-1.2, pes=[(1.5, 2, 0), (-1.5, 2, 0), (1.5, 2, 0), (-1.5, 1, 0)])
    cai = deita(6, 5.0, [(1.5, 2, 0), (-1.5, 2, 0), (1.5, 2, 0), (-1.5, 1, 0)], [(0, 5.0, -3.0), (5.0, 10.0, 0), (0, -5.0, -3.0), (5.0, -10.0, 0)], (8.2, 7.6, 7.8))
    return dict(
        idle=(5, True, folego(0.8, 6, tufo=lambda t: 0.5 * sen(PI2 * (t - 0.2)), orelha=lambda t: (0, 0.5 * monte(t, 0.5, 0.12), 0))),
        gesto=(8, False, [(1, dict(gola=0.20, orelha=(0.4, 0.4, 0))), (1, dict(gola=0.30, vira=-0.15, orelha=(0.7, 0.2, 0))), (1.2, dict(gola=0.32, vira=-0.35, orelha=(0.2, 0.7, 0))), (1, dict(gola=0.34, vira=-0.35, boca=1.0, orelha=(0.4, 0.4, 0))), (1.4, dict(gola=0.32, vira=-0.35, boca=1.1, orelha=(0.4, 0.4, 0))),
                          (1, dict(gola=0.28, vira=-0.2, orelha=(0.2, 0.7, 0))), (1, dict(gola=0.12, rabo=(0.7, 0)))]),
        baixa=(9, False, [(1, vai({}, come, 0.3)), (1, vai({}, come, 0.75))]),
        come=(7, True, ciclo(8, puxa)),
        levanta=(9, False, [(1, vai({}, come, 0.7)), (1, vai({}, come, 0.25))]),
        walk=(10, True, anda4(4.0, 2.2, 0.4, 0.06, tufo=lambda t: 0.5 * sen(2 * PI2 * (t - 0.1))), (4.0, 0.66)),
        run=(16, True, galopa(6.2, 3.0, 3.0, 0.14, abre=1.0, gola=0.10, tufo=lambda t: -1.4 * sen(PI2 * (t - 0.15)), orelha=lambda t: (0.5 * sen(PI2 * (t - 0.3)),) * 2 + (0.4,)), (6.2, 0.30)),
        freia=(11, False, freia(0.8, 0.12)),
        hurt=(10, False, sustos(dor)),
        death=(9, False, [(1.2, dor), (0.9, vai(dor, barriga, 0.55)), (0.9, dict(barriga, tronco=(-0.10, 0.04, 0, 0, 0.5, -6.6))), (1.8, barriga), (0.8, cai(0.45, 0.2, a=0.6)), (0.7, cai(1.15, 0.6, dh=0.2, a=0.8, tufo=0.8)), (0.8, cai(1.95, 1.0, 0.15, tufo=-1.2)), (1.1, cai(1.52, 0.85, 0.20, dh=0.8, tufo=0.8)), (0.9, cai(1.78, 1.0, 0.40, tufo=-0.4)),
                          (1.2, cai(1.66, 0.95, 0.55)), (1.1, cai(1.71, 0.9, 0.55)), (5, cai(1.70, 1.0, 0.60, -0.05))]))


def cabra_():
    come = dict(gola=-1.42, estica=0.22, tronco=(-0.10, 0, 0, 0, 0.6, -0.8), cab=(0, 0, 0, 0.30, 0, 0), pes=[(0.4, 3.0, 0), (-0.4, -1.5, 0), (0, 0, 0), (0, 0, 0)])
    puxa = lambda t: dict(come, cab=(0, 0, 0, 0.30 + 0.16 * sen(PI2 * t), 0.14 * sen(PI2 * t), 0), gola=-1.42 + 0.06 * sen(PI2 * t), boca=0.5 + 0.5 * cos(2 * PI2 * t), rabo=(0.8 * monte(t, 0.5, 0.25) * sen(5 * PI2 * t), 0), orelha=(0, 0.6 * monte(t, 0.3, 0.12), 0))
    dor = dict(tronco=(0.12, 0.10, 0.08, 0, -2.5, 0), gola=0.30, vira=0.25, boca=1.2, orelha=(0.5, 0.5, 0.5), rabo=(0, 0.3), pes=[(0, 0, 0), (0, 2, 2), (0, -1, 0), (0, -1, 0)])
    # encurralada: recua, ergue o corpo nas patas de trás com a cabeça dobrada e cai com a testa em cima do alvo
    ei = ANIMAIS["cabra"]["garupa"]

    def ergue(ang, h=0.0, z=0.0, mao=(0, 0, 0)):
        R, t = giro(ang, 0, 0, ei, (0, z, h))
        ps = [tuple(R @ np.array(q) + t - q + np.array(mao)) for q in ((3.3, 5.0, 2.0), (-3.3, 5.0, 2.0))]
        return dict(tronco=(ang, 0, 0, 0, z, h), pes=ps + [(0, 2.0, 0), (0, 1.0, 0)])
    recua = dict(tronco=(-0.06, 0, 0, 0, -3.5, -1.0), gola=-0.45, cab=(0, 0, 0, -0.35, 0, 0), orelha=(0, 0, 0.8), rabo=(0, 0.4), pes=[(0, 1, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)])
    alto = dict(ergue(0.55, 0.8, -1.5, (0, 0.5, 1.5)), gola=-0.55, cab=(0, 0, 0, -0.55, 0, 0), orelha=(0, 0, 0.8), rabo=(0, 0.4))
    alto2 = dict(ergue(0.62, 1.0, -2.0, (0, 0, 2.5)), gola=-0.60, cab=(0, 0, 0, -0.65, 0, 0), orelha=(0, 0, 0.8), rabo=(0, 0.4))
    bate = dict(tronco=(-0.16, 0, 0, 0, 6.0, -1.4), gola=-0.85, estica=0.12, cab=(0, 1.5, 0, -0.45, 0, 0), orelha=(0, 0, 0.8), pes=[(0, 7.5, 0), (0, 5.5, 0), (0, -2, 0), (0, -3, 0)])
    # morte: endurece em pé, balança e tomba inteira, como tábua
    dura = [(0.5, 2.2, 0), (-0.5, 1.2, 0), (0.5, -1.8, 0), (-0.5, -2.6, 0)]
    rija = dict(tronco=(0.06, 0, 0, 0, -0.5, 0.6), gola=0.28, orelha=(0.7, 0.7, 0), pes=dura, rabo=(0, 0.2), boca=0.5)
    cai = deita(7, -0.6, dura, [(0, 6.0, 1.0), (3.0, 11.0, 4.0), (0, -6.0, 1.0), (3.0, -11.0, 4.0)], (5.2, 14.4, 4.8))
    return dict(
        idle=(5, True, folego(0.6, 6, boca=lambda t: 0.45 * monte(t, 0.3, 0.2) + 0.45 * monte(t, 0.7, 0.2), rabo=lambda t: (0.6 * monte(t, 0.5, 0.2) * sen(3 * PI2 * t), 0))),
        gesto=(9, False, [(1, dict(gola=0.12, orelha=(0.3, 0.3, 0))), (1.4, dict(gola=0.18, vira=-0.25, orelha=(0.7, 0.2, 0))), (1, dict(gola=0.18, vira=-0.30, cab=(0, 0, 0, 0, 0, 0.25), orelha=(0.1, 0.6, 0))), (1, dict(gola=0.05, vira=-0.1, cab=(0, 0, 0, -0.2, 0, -0.35), orelha=(0.8, -0.3, 0))), (1, dict(gola=0.05, cab=(0, 0, 0, -0.2, 0, 0.35), orelha=(-0.3, 0.8, 0))),
                          (1, dict(gola=0.05, cab=(0, 0, 0, -0.1, 0, -0.25), orelha=(0.8, -0.3, 0))), (1.4, dict(gola=0.08, rabo=(0.6, 0), orelha=(0.2, 0.2, 0)))]),
        baixa=(10, False, [(1, vai({}, come, 0.25)), (1, vai({}, come, 0.65)), (1, vai({}, come, 0.92))]),
        come=(7, True, ciclo(8, puxa)),
        levanta=(10, False, [(1, vai({}, come, 0.8)), (1, vai({}, come, 0.4)), (1, vai({}, come, 0.1))]),
        walk=(11, True, anda4(4.4, 2.8, 0.4, 0.07), (4.4, 0.66)),
        run=(18, True, salta(6.4, 0.32, 12, 7.5, 0.16, (0.04, 0.0, 0.10, 0.06), (0.36, 1.0, 0.0), (5.5, 4.5), (-1.5, -2.5), 1.0, gola=0.10, vezes=2, gingado=0.10,
                              rabo=lambda t: (0, 0.5), orelha=lambda t: (0.6 * sen(PI2 * (t - 0.3)),) * 2 + (0.3,)), (6.4, 0.32 / 2)),
        freia=(11, False, freia(0.9, 0.14)),
        attack=(12, False, [(1, vai({}, recua, 0.6)), (1.4, recua), (1, alto), (3.2, alto2), (0.7, vai(alto2, bate, 0.6)), (2.2, bate), (1.2, vai(bate, {}, 0.3)), (1.2, vai(bate, {}, 0.65)), (1, vai(bate, {}, 0.9))], 0, 5),
        hurt=(10, False, sustos(dor)),
        death=(9, False, [(1.1, dor), (0.9, vai(dor, rija, 0.7)), (2.4, rija), (1, dict(rija, mundo=(0, -0.10, 0, 0.6, 0, 0))), (1.0, cai(0.22, 0, 0, 0.28, a=0.2)), (0.8, cai(0.65, 0, 0, 0.28, a=0.4)), (0.7, cai(1.30, 0, 0, 0.28, a=0.6)), (1.2, cai(1.85, 0.45, -0.05, 0.28)), (0.9, cai(1.50, 0.5, 0, 0.28, 1.0)), (1.6, cai(1.74, 0.55, 0.05, 0.28)),
                          (1.2, cai(1.76, 0.85, 0.30, 0.10)), (5, cai(1.72, 1.0, 0.60, -0.05))]))


def veado_():
    come = dict(gola=-1.72, vira=-0.30, estica=0.20, tronco=(-0.20, 0, 0, 0, 0.5, -1.6), cab=(0, 0, 0, 0.72, 0, 0), pes=[(1.4, 5.0, 0), (-1.4, -1.0, 0), (0, 0, 0), (0, 0.5, 0)])
    puxa = lambda t: dict(come, cab=(0, 0, 0, 0.72 + 0.12 * sen(PI2 * t), 0.14 * sen(PI2 * t), 0), boca=0.5 + 0.5 * cos(2 * PI2 * t), rabo=(0.8 * monte(t, 0.4, 0.2) * sen(5 * PI2 * t), 0), orelha=(0.5 * monte(t, 0.7, 0.15), 0.5 * monte(t, 0.25, 0.15), 0.2))
    vigia = lambda v, o, alto=0.0: dict(gola=0.22, estica=0.06, vira=v, cab=(0, 0, 0, -0.22, 0, 0), orelha=o, tronco=(0.05, 0, 0, 0, -0.5, 0.5), pes=[(0, 0, 0), (0, 1.5 + alto * 0.4, alto), (0, 0, 0), (0, 0, 0)], rabo=(0, -0.5))
    dor = dict(tronco=(0.14, 0.09, 0.06, 0, -2.5, 0), gola=0.30, vira=0.30, boca=1.2, orelha=(0.4, 0.4, 0.8), rabo=(0, -1.6), pes=[(0, 1, 3), (0, 2, 4), (0, -1, 0), (0, -1, 0)])
    cruza = dict(tronco=(-0.06, 0.08, 0.05, 0, 1.5, -1.8), gola=-0.10, vira=-0.2, apaga=0.1, orelha=(-0.2, -0.2, 0.4), pes=[(-3.0, 3, 0), (3.0, 1, 0), (-1, 2, 0), (2, -1, 0)])
    joelho = dict(tronco=(-0.38, 0.05, 0, 0, 2, -6.0), gola=0.25, apaga=0.2, orelha=(-0.3, -0.3, 0.5), pes=[(0, -5, 1.2), (0, -6, 1.0), (0, 1, 0), (0, 0, 0)])
    cai = deita(9, 7.0, [(0, -4, 1.0), (0, -5, 1.0), (0, 1, 0), (0, 0, 0)], [(0, 6.0, -3.0), (4.0, 12.0, 1.0), (0, -6.0, -3.0), (4.0, -12.0, 1.0)], (5.4, 12, 5.2), -0.38)
    return dict(
        idle=(5, True, folego(0.7, 8, orelha=lambda t: (0.6 * monte(t, 0.75, 0.10), 0.6 * monte(t, 0.35, 0.10), 0.1), rabo=lambda t: (0.7 * monte(t, 0.55, 0.15) * sen(4 * PI2 * t), 0), gola=lambda t: 0.02 * sen(PI2 * t))),
        gesto=(8, False, [(1, dict(gola=0.05)), (1, dict(vira=-0.5, gola=0.0, orelha=(0.2, 0.2, 0.2))), (1.4, dict(vira=-0.95, gola=-0.05, orelha=(0.1, 0.5, 0.2))), (1, dict(vira=-1.05, gola=-0.12, cab=(0, 0, 0, -0.25, -0.3, 0), boca=0.5)), (1, dict(vira=-1.05, gola=-0.08, cab=(0, 0, 0, -0.10, -0.3, 0))), (1, dict(vira=-1.05, gola=-0.12, cab=(0, 0, 0, -0.25, -0.3, 0), boca=0.5)),
                          (1, dict(vira=-0.7, orelha=(0.5, 0.2, 0))), (1, dict(vira=-0.25, rabo=(0.6, 0)))]),
        vigia=(6, True, [(1.5, vigia(0, (0.7, 0.7, -0.4))), (1, vigia(0, (0.7, 0.1, 0.4))), (1.5, vigia(-0.35, (0.7, 0.7, -0.4), 2.5)), (2, vigia(-0.40, (0.7, 0.7, -0.4), 4.5)), (1, vigia(-0.40, (0.1, 0.7, 0.4), 4.5)), (1, vigia(-0.15, (0.7, 0.7, -0.4), 3.0)), (1.5, vigia(0.25, (0.7, 0.7, -0.4))), (1, vigia(0.12, (0.7, 0.4, 0.0)))]),
        baixa=(10, False, [(1, vai({}, come, 0.2)), (1, vai({}, come, 0.5)), (1, vai({}, come, 0.85))]),
        come=(7, True, ciclo(8, puxa)),
        levanta=(12, False, [(1, vai({}, come, 0.7)), (1, vai({}, come, 0.25))]),
        walk=(10, True, anda4(5.6, 3.8, 0.5, 0.07), (5.6, 0.66)),
        run=(22, True, salta(9.0, 0.17, 14, 13.0, 0.26, (0.70, 0.66, 0.04, 0.0), (0.21, 0.66, 2.0), (10.0, 9.0), (-3.0, 3.5), 1.6, gola=0.10, pescoco_=0.65,
                              rabo=lambda t: (0.2 * sen(PI2 * t), -2.0), orelha=lambda t: (0.1, 0.1, 0.7)), (9.0, 0.17)),
        freia=(12, False, freia(1.0, 0.14)),
        hurt=(11, False, sustos(dor)),
        death=(9, False, [(1.2, dor), (0.9, vai(dor, cruza, 0.6)), (1.4, cruza), (0.9, vai(cruza, joelho, 0.6)), (1.6, joelho), (0.8, cai(0.40, 0.05, -0.1, 0.18, a=0.5)), (0.7, cai(1.00, 0.45, -0.25, 0.15, a=0.6)), (1.1, cai(1.85, 1.0, -0.30, 0.25)),
                          (0.9, cai(1.66, 0.85, 0.0, 0.10, 0.8)), (1.1, cai(1.76, 1.0, 0.40)), (5, cai(1.72, 1.0, 0.60, -0.05))]))


def ave_anda(A_, alto, duty, n, balanco, **mais):
    """Dois pés. `balanco(t)` = o resto da pose."""
    return ciclo(n, lambda t: dict(pes=[pousa(t, 0.5, duty, A_, alto), pousa(t, 0.0, duty, A_, alto)], solto=1, **balanco(t), **{a: g(t) for a, g in mais.items()}))


def galinha_():
    def firme(t):
        """A cabeça fica parada no mundo enquanto o corpo passa e dispara para a frente: duas vezes por ciclo."""
        u = (2 * t) % 1
        return 1.5 * (1 - 2 * u / 0.7) if u < 0.7 else -1.5 + 3.0 * ((u - 0.7) / 0.3)
    bica = dict(tronco=(-0.62, 0, 0, 0, -0.6, 0.3), gola=-0.95, estica=0.12, cab=(0, 0, 0, 0.10, 0, 0), rabo=(0, 0.2))
    olha = dict(tronco=(-0.30, 0, 0, 0, -0.3, 0), gola=-0.35, cab=(0, 0, 0, 0.1, 0.4, 0))
    cisca = lambda k, dz, dh: dict(tronco=(-0.28, 0.06 * k, 0, 0.5 * k, 0, 0.2), gola=-0.20, pes=[(0, dz, dh), (0, 0, 0)] if k < 0 else [(0, 0, 0), (0, dz, dh)])
    voa = lambda b_, h, **m: dict(dict(asa=1.0, bate=b_, mundo=(0, 0, 0, 0, 0, h)), **m)
    cai = lambda g, h, **m: dict(dict(mundo=(0, g, 0, -1.6 * sen(g), 0, h + apoia(g, 3.2, 6.0, 3.4)), apaga=1.0), **m)
    mole = dict(gola=-0.15, estica=0.25, vira=0.45, asa=1.0, bate=0.55, pes=[(0.3, 0.6, 0.6), (-0.2, 1.8, 0.2)], rabo=(0, 0.2))      # de costas, asas largadas no chão e pés para cima
    return dict(
        idle=(6, True, folego(0.4, 8, cab=lambda t: (0, 0, 0, 0, -0.55 if 0.30 < t < 0.60 else 0.0, 0.15 if 0.45 < t < 0.60 else 0), rabo=lambda t: (0, 0.08 * sen(PI2 * t)))),
        gesto=(11, False, [(1, dict(tronco=(0.12, 0, 0, 0, 0, 0), gola=0.1)), (0.8, dict(voa(0.9, 0.3), tronco=(0.25, 0, 0, 0, 0, 0.4), gola=0.15)), (0.8, dict(voa(-0.3, 0.8), tronco=(0.25, 0, 0, 0, 0, 0.6), gola=0.15)), (0.8, dict(voa(0.9, 0.4), tronco=(0.28, 0, 0, 0, 0, 0.6), gola=0.15)), (0.8, dict(voa(-0.3, 0.8), tronco=(0.25, 0, 0, 0, 0, 0.5), gola=0.10)),
                           (0.8, dict(voa(0.7, 0), tronco=(0.18, 0, 0, 0, 0, 0.3))), (1, dict(sobe=0.5, rabo=(0.5, 0))), (1, dict(sobe=0.3, rabo=(-0.5, 0))), (1, dict(rabo=(0.3, 0)))]),
        come=(10, True, [(1, cisca(1, -2.5, 0.8)), (1, cisca(1, -3.0, 0)), (1, cisca(1, 1.0, 1.6)), (1, cisca(1, -3.0, 0.2)), (1.4, olha), (0.8, vai(olha, bica, 0.7)), (1, bica), (0.8, dict(bica, tronco=(-0.50, 0, 0, 0, -0.5, 0.2), gola=-0.75)), (1, dict(bica, vira=0.15)), (1, vai(bica, {}, 0.45)),
                         (1.6, dict(tronco=(0.05, 0, 0, 0, 0, 0), gola=0.10, cab=(0, 0, 0, 0, -0.5, 0)))]),
        walk=(13, True, ave_anda(2.4, 1.8, 0.60, 8, lambda t: dict(cab=(0, 0.0, 0), sobe=0.35 * cos(2 * PI2 * t), estica=0.05, gola=-0.05 - 0.10 * firme(t), rabo=(0.15 * sen(PI2 * t), 0), tronco=(0, 0.05 * sen(PI2 * t), 0, 0, 0, 0))), (2.4, 0.60)),
        run=(26, True, ave_anda(4.4, 2.6, 0.42, 8, lambda t: dict(tronco=(-0.30, 0.10 * sen(PI2 * t), 0.08 * sen(PI2 * t), 0, 0.5, 0.4), mundo=(0, 0, 0, 0, 0, 0.7 * abs(sen(PI2 * t))), gola=-0.05, estica=0.22, asa=0.62, bate=0.35 + 0.65 * sen(2 * PI2 * t), rabo=(0.2 * sen(PI2 * t), 0.35))), (4.4, 0.42)),
        freia=(12, False, [(1, dict(voa(0.9, 0.6), tronco=(0.35, 0, 0, 0, -1.2, 0), pes=[(0.4, 2.5, 0), (-0.4, 1.5, 0)])), (1.2, dict(voa(-0.2, 0), tronco=(0.22, 0, 0, 0, -0.8, 0), pes=[(0.4, 1.5, 0), (-0.4, 0.8, 0)])), (1, dict(tronco=(-0.08, 0, 0, 0, 0.3, 0))), (1, dict(sobe=0.3))]),
        hurt=(11, False, [(1, dict(voa(1.0, 2.0), tronco=(0.30, 0.15, 0, 0, -1.0, 0), gola=0.2, boca=1, pes=[(0, 1, 0), (0, -1, 0)])), (0.9, dict(voa(-0.4, 1.6), tronco=(0.18, 0.08, 0, 0, -0.6, 0), boca=1)), (1, dict(asa=0.6, bate=0.5, tronco=(0.05, 0, 0, 0, -0.3, 0))), (1, dict(sobe=0.3))]),
        death=(10, False, [(1, dict(voa(1.0, 3.5), tronco=(0.45, 0, 0, 0, -1, 0), gola=0.3, boca=1, pes=[(0, 1, -0.5), (0, -1, 0)])), (0.8, dict(voa(-0.6, 5.0), tronco=(0.25, 0.3, 0.6, 0, 0, 0), boca=1, pes=[(0, -1, -0.6), (0, 1, -0.6)])), (0.8, dict(voa(0.9, 3.5), tronco=(0, 0.3, 1.0, 0, 0, 0), boca=1)), (0.8, cai(0.7, 1.2, asa=1.0, bate=0.2, apaga=0.4, boca=1)),
                           (0.7, cai(1.7, 0.4, **dict(mole, bate=0.1))), (1, cai(2.75, 0, **mole)), (0.8, cai(2.45, 0.9, **dict(mole, bate=0.2))), (1.2, cai(2.6, 0, **mole)), (0.8, cai(2.6, 0, **dict(mole, pes=[(0.3, -0.6, 0.0), (-0.2, 1.2, 0.8)]))),
                           (6, cai(2.6, 0, **mole))]))


def pato_():
    ginga = lambda t: dict(tronco=(0, 0.16 * sen(PI2 * t), 0.14 * sen(PI2 * t), 0.5 * sen(PI2 * t), 0, 0.2), rabo=(-0.35 * sen(PI2 * t), 0), cab=(0, 0.5 * cos(2 * PI2 * t), 0, 0, -0.10 * sen(PI2 * t), 0), sobe=0.25 * cos(2 * PI2 * t))
    come = dict(tronco=(-0.34, 0, 0, 0, 0, 0.6), gola=-1.25, estica=0.10, cab=(0, 0, 0, 0.55, 0, 0), rabo=(0, -0.2))
    peneira = lambda t: dict(come, vira=0.35 * sen(PI2 * t), boca=float(sen(4 * PI2 * t) > 0), rabo=(0.5 * sen(2 * PI2 * t), -0.2), cab=(0, 0.4 * sen(2 * PI2 * t), 0, 0.55, 0, 0))
    voa = lambda b_, h, **m: dict(dict(asa=1.0, bate=b_, mundo=(0, 0, 0, 0, 0, h)), **m)
    # dentro da água o corpo assenta e o que passa da linha some; o jogo desenha a onda em volta
    boia = lambda **m: dict(dict(nado=1, tronco=(0, 0, 0, 0, 0, -2.2)), **m)
    rema = lambda t: boia(tronco=(0.03 * sen(2 * PI2 * t), 0.05 * sen(PI2 * t), 0.06 * sen(PI2 * t), 0, 0, -2.2), cab=(0, 0.7 * cos(2 * PI2 * t), 0, 0, 0, 0), rabo=(0.35 * sen(PI2 * t), 0), sobe=0.25 * sen(2 * PI2 * t))
    # morto: de bruços, pescoço esticado no chão e as asas abertas largadas
    mole = lambda b_=-0.22, w=1.0, v=0.35, h=0.0, **m: dict(dict(asa=w, bate=b_, tronco=(-0.10, 0.10, 0, 0, 0, -1.7 + h), gola=-0.95, estica=0.45, vira=v, cab=(0, 0, 0, 0.75, 0, 0.2), apaga=1.0, pes=[(1.2, -3.0, 0), (-0.6, -3.6, 0)]), **m)
    return dict(
        idle=(6, True, folego(0.4, 8, cab=lambda t: (0, 0, 0, 0, -0.45 if 0.35 < t < 0.70 else 0.0, 0), rabo=lambda t: (0.5 * monte(t, 0.85, 0.12) * sen(6 * PI2 * t), 0))),
        gesto=(11, False, [(1, dict(tronco=(0.20, 0, 0, 0, 0, 0.5), gola=0.10)), (0.8, dict(voa(0.8, 0), tronco=(0.45, 0, 0, 0, -0.5, 1.4), gola=0.15)), (0.8, dict(voa(-0.4, 0), tronco=(0.50, 0, 0, 0, -0.5, 1.8), gola=0.15)), (0.8, dict(voa(0.8, 0), tronco=(0.50, 0, 0, 0, -0.5, 1.8), gola=0.15)), (0.8, dict(voa(-0.4, 0), tronco=(0.45, 0, 0, 0, -0.5, 1.4), gola=0.10)),
                           (1, dict(tronco=(0.15, 0, 0, 0, 0, 0.4), rabo=(0.6, 0))), (0.8, dict(rabo=(-0.6, 0), tronco=(0, 0.08, 0, 0, 0, 0))), (0.8, dict(rabo=(0.6, 0), tronco=(0, -0.08, 0, 0, 0, 0))), (1, dict(rabo=(-0.4, 0)))]),
        come=(9, True, ciclo(8, peneira)),
        walk=(12, True, ave_anda(2.0, 1.5, 0.60, 8, ginga), (2.0, 0.60)),
        run=(24, True, ave_anda(3.4, 1.9, 0.46, 8, lambda t: dict(tronco=(0.10, 0.20 * sen(PI2 * t), 0.12 * sen(PI2 * t), 0, 0, 0.6), mundo=(0, 0, 0, 0, 0, 0.5 * abs(sen(PI2 * t))), gola=-0.40, estica=0.30, cab=(0, 0, 0, 0.35, 0, 0), asa=0.85, bate=0.35 + 0.75 * sen(2 * PI2 * t), boca=float(t < 0.5), rabo=(0, 0.2))), (3.4, 0.46)),
        freia=(12, False, [(1, dict(voa(0.8, 0.4), tronco=(0.35, 0, 0, 0, -1.0, 0.8), pes=[(0.3, 2, 0), (-0.3, 1.2, 0)])), (1.2, dict(asa=0.8, bate=-0.2, tronco=(0.15, 0, 0, 0, -0.6, 0.3), pes=[(0.3, 1, 0), (-0.3, 0.5, 0)])), (1, dict(tronco=(-0.06, 0, 0, 0, 0, 0), rabo=(0.5, 0))), (1, dict(rabo=(-0.4, 0)))]),
        boia=(5, True, [(1, boia(sobe=0.35 * sen(PI2 * k / 6), tronco=(0.02 * sen(PI2 * k / 6), 0.05 * cos(PI2 * k / 6), 0, 0, 0, -2.2), rabo=(0.5 * (k == 4) - 0.5 * (k == 5), 0), cab=(0, 0, 0, 0, -0.35 * (k in (2, 3)), 0))) for k in range(6)]),
        nada=(8, True, ciclo(8, rema), 17),
        nada_corre=(20, True, ciclo(6, lambda t: boia(tronco=(0.16 + 0.04 * sen(2 * PI2 * t), 0.08 * sen(PI2 * t), 0.06 * sen(PI2 * t), 0, 0, -1.4), gola=-0.30, estica=0.25, cab=(0, 0, 0, 0.2, 0, 0), asa=0.9, bate=0.30 + 0.8 * sen(PI2 * t), boca=float(t < 0.5))), 52),
        hurt=(11, False, [(1, dict(voa(0.9, 1.6), tronco=(0.25, 0.15, 0, 0, -1.0, 0), gola=0.1, estica=0.2, boca=1)), (0.9, dict(voa(-0.3, 1.0), tronco=(0.15, 0.08, 0, 0, -0.6, 0), estica=0.15, boca=1)), (1, dict(asa=0.6, bate=0.4, tronco=(0.05, 0, 0, 0, -0.3, 0))), (1, dict(rabo=(0.5, 0)))]),
        death=(10, False, [(1, dict(voa(1.0, 2.4), tronco=(0.40, 0, 0, 0, -1, 0), gola=0.1, estica=0.25, boca=1)), (0.8, dict(voa(-0.4, 3.0), tronco=(0.15, -0.3, 0, 0, 0, 0), estica=0.25, boca=1)), (0.8, dict(voa(0.9, 1.0), tronco=(-0.25, -0.2, 0, 0, 0, 0), gola=-0.2, boca=1, apaga=0.3)), (1.2, mole(0.1, 1.0, 0, gola=-0.3, apaga=0.4, pes=[(1, -1, 0), (-1, -1, 0)])), (0.8, mole(0.55, 1.0, 0.1, 0.9, gola=-0.1, apaga=0.4)), (1.0, mole(-0.15, 1.0, 0.2, 0, gola=-0.7)), (0.9, mole(0.30, 0.95, 0.3)), (1.2, mole(-0.10, 1.0)), (1.2, mole(-0.18, 1.0)), (5, mole())]))


def coelho_():
    def pulo(quadros):
        """[(tempo, corpo, (mãos z, h), (pés z, h), pose)]: posições no chão do mundo; o pé fincado não anda, o corpo é que passa."""
        out, px = [], []
        for i, (d, x, (mz, mh), (tz, th), p) in enumerate(quadros):
            out.append((d, dict(p, solto=1, pes=[(0, mz - x, mh), (0, mz - x + 0.3, mh), (0, tz - x, th), (0, tz - x, th)])))
            px.append(((quadros[i + 1][1] if i + 1 < len(quadros) else quadros[0][1] + 11) - x) * 0.95)
        return out, 0, None, px
    salto = pulo([(1.6, 0, (0, 0), (0, 0), dict()), (1, 0.6, (0.6, 0), (0, 0), dict(tronco=(-0.05, 0, 0, 0, -0.5, -0.6), orelha=(0, 0, 0.1))), (0.8, 3.0, (8.0, 1.8), (0, 0), dict(tronco=(0.28, 0, 0, 0, 0, 1.0), orelha=(0, 0, 0.35))), (0.8, 6.0, (10.4, 1.2), (0.6, 1.2), dict(mundo=(0, 0, 0, 0, 0, 1.6), tronco=(0.05, 0, 0, 0, 0, 0.6), orelha=(0, 0, 0.55))),
                  (0.8, 8.6, (11, 0), (7.0, 2.6), dict(tronco=(-0.22, 0, 0, 0, 0, 0.8), orelha=(0, 0, 0.30))), (1, 10.4, (11, 0), (11.6, 0), dict(tronco=(-0.10, 0, 0, 0, 0, 0.2), orelha=(0, 0, -0.10))), (1.2, 11, (11, 0), (11, 0), dict(tronco=(0, 0, 0, 0, 0, -0.4), orelha=(0, 0, -0.05))), (2.4, 11, (11, 0), (11, 0), dict(cab=(0, 0.3, 0.2, 0.08, 0, 0)))])

    def corre(t):
        """Disparada: os pés de trás caem na frente das mãos, o corpo dobra em arco e depois estica inteiro no ar."""
        arco = cos(PI2 * (t - 0.46))                                          # 1 = recolhido (os de trás passam), -1 = esticado
        ar = monte(t, 0.86, 0.24) + 0.5 * monte(t, 0.32, 0.16)
        f = (0.06, 0.0, 0.50, 0.54)
        ps = [pousa(t, k, 0.22, 4.6, 2.4) for k in f]
        ps = [(q[0], q[1] + (1.4 if i < 2 else -1.0) * max(0, -arco), q[2]) for i, q in enumerate(ps)]
        return dict(pes=ps, solto=1, amassa=(1, 1 - 0.12 * arco, 1 + 0.06 * arco), mundo=(0, 0, 0, 0, 0, 3.4 * ar), tronco=(0.22 * sen(PI2 * (t - 0.52)), 0, 0, 0, 0, 0.8), cab=(0, 0.5, -0.8, -0.16 * sen(PI2 * (t - 0.60)), 0, 0), orelha=(0, 0, 1.15 + 0.25 * sen(PI2 * (t - 0.75))))
    em_pe = lambda o=(0, 0, -0.10), y=0.0, h=0.0: dict(tronco=(0.95, 0, 0, 0, 0.4, 0.8 + h), cab=(0, 0.6, 1.2, -0.80, y, 0), orelha=o, pes=[(-0.5, -1.6, 5.0 + h), (0.5, -1.4, 5.0 + h), (0, 0.4, 0), (0, 0.4, 0)])
    lava = lambda k: dict(tronco=(0.42, 0, 0, 0, 0, 0.4), cab=(0, 0.4, 0.2, -0.55 - 0.18 * k, 0, 0.12 * k), pes=[(-0.7, 1.0, 5.2 + 1.2 * k), (0.7, 1.0, 5.2 - 1.2 * k), (0, 0.4, 0), (0, 0.4, 0)], orelha=(0, 0, 0.25 + 0.15 * k), pisca=1.0)
    masca = lambda k: dict(tronco=(-0.03, 0, 0, 0, 0, -0.3), cab=(0, 0.6, -2.6 + 0.5 * k, -0.35, 0, 0), orelha=(0, 0, 0.45 + 0.1 * k))
    cai = lambda g, h, **m: dict(dict(mundo=(0, g, 0, -2.0 * sen(min(g, 1.57)), 0, h + apoia(g, 3.0, 4.2, 3.0)), apaga=1.0, orelha=(0.25, -0.1, 0.30)), **m)
    estirado = dict(pes=[(0, 3.4, 0.2), (0.6, 1.6, -0.6), (0, -6.4, 0.4), (0.8, -4.6, -0.6)], amassa=(0.90, 1.22, 0.90), cab=(0.8, 1.4, -0.6, 0.15, 0.10, 0))
    return dict(
        idle=(6, True, folego(0.4, 8, cab=lambda t: (0, 0.25 * (round(t * 8) % 2), 0, 0, 0, 0), orelha=lambda t: (0.35 * monte(t, 0.70, 0.12), 0.35 * monte(t, 0.40, 0.12), 0))),
        gesto=(9, False, [(1, dict(tronco=(0.25, 0, 0, 0, 0, 0.3), cab=(0, 0.2, 0.2, -0.45, 0, 0), pes=[(0, 2, 3), (0, 2, 2.6), (0, 0.4, 0), (0, 0.4, 0)])), (1, lava(1)), (1, lava(-1)), (1, lava(1)), (1, lava(-1)), (1, lava(1)), (1, lava(-1)), (1, dict(tronco=(0.15, 0, 0, 0, 0, 0.2), pes=[(0, 1, 1.5), (0, 1, 1.0), (0, 0.2, 0), (0, 0.2, 0)]))]),
        vigia=(7, True, [(1, em_pe()), (1.4, em_pe((0, 0.35, -0.1))), (1.6, em_pe((0, 0, -0.1), -0.45, 0.3)), (1, em_pe((0.35, 0, -0.1), -0.45, 0.3)), (1.6, em_pe((0, 0, -0.1), -0.30)), (1.4, em_pe((0, 0, -0.1), 0.35)), (1, em_pe((0, 0.3, -0.1), 0.35))]),
        come=(8, True, [(1, masca(0)), (1, masca(1)), (1, masca(0)), (1, masca(1)), (1.2, dict(masca(0), cab=(0, 0.2, -1.0, -0.15, 0, 0), orelha=(0, 0, 0.1))), (1, dict(orelha=(0.3, 0, 0))), (1.2, dict(cab=(0, 0.25, 0))), (1, dict(masca(0), cab=(0, 0.4, -1.4, -0.2, 0, 0)))]),
        walk=(11, True, *salto),
        run=(25, True, ciclo(8, corre), (4.6, 0.22)),
        freia=(12, False, [(1, dict(tronco=(0.20, 0, 0, 0, -1.4, -0.4), pes=[(0.4, 2.2, 0), (-0.4, 2.0, 0), (0.4, 1.8, 0), (-0.4, 1.8, 0)], orelha=(0, 0, 0.9))), (1.2, dict(tronco=(0.08, 0, 0, 0, -0.6, -0.8), pes=[(0, 1.2, 0), (0, 1.0, 0), (0, 0.6, 0), (0, 0.6, 0)], orelha=(0, 0, -0.35))), (1, dict(orelha=(0, 0, -0.15), sobe=0.4)), (1, dict(orelha=(0, 0, 0.05)))]),
        hurt=(11, False, [(1, dict(mundo=(0, 0, 0, 0, 0, 2.4), tronco=(0.30, 0.25, 0, 0, -1.0, 0), orelha=(0, 0, 0.7), pes=[(0, 0.6, 0.6), (0, 1.2, 0), (0, -0.8, 0), (0, -1.2, 0.4)])), (1.2, dict(tronco=(0.06, 0.10, 0, 0, -0.8, -0.8), orelha=(0, 0, 1.0), pes=[(0.4, 0.4, 0), (-0.4, 0.4, 0), (0, 0, 0), (0, 0, 0)])), (1.2, dict(tronco=(0, 0, 0, 0, -0.2, -0.3), orelha=(0, 0, 0.4)))]),
        death=(10, False, [(1, dict(mundo=(0, 0, 0, 0, 0, 4.5), tronco=(0.55, 0.2, 0, 0, -1, 0), orelha=(0, 0, 0.9), pes=[(0, 0, -0.5), (0, 1, 0), (0, -1.5, -0.8), (0, -2.0, -0.4)])), (0.8, dict(mundo=(-0.7, 0.3, 0, 0, 1, 5.0), orelha=(0, 0, 0.4), pes=[(0, 0, 0), (0, 1, 0), (0, -2.0, 0.4), (0, -2.6, 0.8)])), (0.8, dict(mundo=(-0.6, 0.9, 0.2, 0, 1, 2.0), orelha=(0, 0, 0.2), apaga=0.4, pes=[(0, 1, 0), (0, 1, 0), (0, -2.0, 0), (0, -2.6, 0.4)])),
                           (1, cai(1.70, 0, **dict(estirado, amassa=(0.85, 1.16, 1.0)))), (0.8, cai(1.45, 1.2, **estirado)), (1.2, cai(1.30, 0, **estirado)), (0.8, cai(1.30, 0, **dict(estirado, pes=[(0, 1.6, 0.4), (0.6, 0.8, 0.4), (0, -2.0, 0.2), (0.4, -1.4, 0.2)]))), (6, cai(1.30, 0, **estirado))]))


ACOES = dict(galinha=galinha_, porco=porco_, ovelha=ovelha_, vaca=vaca_, cabra=cabra_, pato=pato_, coelho=coelho_, veado=veado_)
A.ACOES.update(ACOES)

# Poeira do jogo (data/world/efeitos.json); `poeirinha` (bicho pequeno), `cisca`, `penas` e `onda` são novos, só partículas (EFEITOS_NOVOS).
A.EVENTOS.update(
    vaca=dict(run={0: ("passo_pesado", 1.1, -8), 4: ("passo_pesado", 1.1, 9)}, freia={0: ("dash_para", 1.2, 9), 1: ("freia_trilha", 1.6, 6)}, death={2: ("passo_pesado", 0.9, 8), 4: ("passo_pesado", 1.1, 0), 7: ("pancada", 1.5, 0)}),
    porco=dict(come={3: ("corre", 0.5, 14)}, run={2: ("corre", 0.6, -6), 6: ("corre", 0.6, 4)}, freia={0: ("dash_para", 0.7, 6)}, death={2: ("corre", 0.8, -4), 5: ("passo_pesado", 1.1, 0)}),
    ovelha=dict(run={2: ("corre", 0.5, -6), 6: ("corre", 0.5, 4)}, freia={0: ("dash_para", 0.6, 6)}, death={2: ("corre", 0.7, 0), 6: ("passo_pesado", 1.0, 0)}),
    cabra=dict(run={0: ("corre", 0.5, 4), 2: ("corre", 0.5, -6), 6: ("corre", 0.5, 4), 8: ("corre", 0.5, -6)}, freia={0: ("dash_para", 0.6, 5)}, attack={5: ("passo_pesado", 0.6, 10)}, death={7: ("passo_pesado", 1.0, 0)}),
    veado=dict(run={2: ("corre", 0.9, -9), 9: ("corre", 0.8, 8)}, freia={0: ("dash_para", 0.9, 8), 1: ("freia_trilha", 1.0, 5)}, death={4: ("corre", 0.8, 8), 7: ("passo_pesado", 1.2, 0)}),
    coelho=dict(run={0: ("poeirinha", 1.0, 2), 4: ("poeirinha", 1.0, -2)}, freia={0: ("poeirinha", 1.0, 3)}, death={3: ("poeirinha", 1.0, 0)}),
    galinha=dict(come={1: ("cisca", 1.0, -2), 3: ("cisca", 1.0, -2)}, run={2: ("poeirinha", 1.0, -2), 6: ("poeirinha", 1.0, -2)}, freia={0: ("poeirinha", 1.0, 2)}, hurt={0: ("penas", 1.0, 0, 7)}, death={0: ("penas", 1.4, 0, 8), 4: ("poeirinha", 1.0, 0)}),
    pato=dict(run={2: ("poeirinha", 1.0, -2), 6: ("poeirinha", 1.0, -2)}, nada={0: ("onda", 1.0, 2), 4: ("onda", 1.0, 2)}, nada_corre={0: ("dash_agua_trilha", 1.0, 0), 3: ("onda", 1.0, 0)}, hurt={0: ("penas", 1.0, 0, 6)}, death={0: ("penas", 1.4, 0, 7), 5: ("poeirinha", 1.0, 0)}))

EFEITOS_NOVOS = {
    "poeirinha": {"particulas": [{"tipo": "nuvem", "cor": "chao", "n": 1, "tam": [1, 2], "vel": [4, 18], "rumo": 180, "leque": 80, "sobe": [3, 8], "larg": [2, 1], "freio": 5, "vida": [0.25, 0.4]}]},
    "cisca": {"particulas": [{"tipo": "lasca", "n": 3, "cor": "chao", "tam": 1, "vel": [15, 40], "rumo": 180, "leque": 70, "achata": 0.5, "sobe": [18, 40], "grav": 260, "vida": [0.2, 0.35]}]},
    "penas": {"particulas": [{"tipo": "lasca", "n": 5, "fixo": True, "cor": "pena", "tam": [1, 2], "vel": [12, 34], "leque": 360, "sobe": [14, 34], "grav": 46, "freio": 2.5, "vida": [0.6, 1.1]}]},
    "onda": {"particulas": [{"tipo": "anel", "n": 1, "fixo": True, "cor": ["#a9d8d6"], "tam": [4, 11], "oval": 0.42, "vida": 0.6, "a": 0.6}]},
}


# ─── Folha ───────────────────────────────────────────────────────────────────
def quadro(tarefa):
    esp, sub, dire, pose = tarefa
    b = monta(esp, dire, sub, tela=(A.W, A.H, A.OX, A.OY), **pose)
    a = b.fim().copy()
    ilha, n = nd.label(a[..., 3] > 0, np.ones((3, 3)))                       # ponta de galho ou de dedo que ficou longe do corpo
    for k in range(1, n + 1):
        if (ilha == k).sum() < 3:
            a[ilha == k] = 0
    return a, [round(v, 2) for v in b.sombra()]


def rende(pool, chave, dirs=A.DIRS, so=None):
    """{(ação, direção): [(imagem, sombra), ...]}; chave = id ou id:pelagem."""
    esp, _, sub = chave.partition(":")
    ac = A.acoes(esp)
    ids = [(a, d) for a in ac for d in dirs if not so or a in so]
    res = iter(pool.map(quadro, [(esp, sub or None, d, p) for a, d in ids for _, p in ac[a]["quadros"]], chunksize=8))
    return {(a, d): [next(res) for _ in ac[a]["quadros"]] for a, d in ids}


def grava(chave, res, pasta):
    """A.folha com o nome da pelagem no arquivo; a primeira pelagem é a folha do bicho."""
    esp, _, sub = chave.partition(":")
    r = A.folha(esp, res, pasta, sub or None)
    arq = os.path.join(pasta, esp + (f"_{sub}" if sub else "") + ".json")
    j = json.load(open(arq))
    j["generated_by"] = "tools/sprites/animais.py"
    json.dump(j, open(arq, "w"))
    return r


CHAVES = [e if i == 0 else f"{e}:{s}" for e, v in ANIMAIS.items() for i, s in enumerate(v["subs"])]

if __name__ == "__main__":
    pasta, ids = sys.argv[1], sys.argv[2:] or CHAVES
    with Pool(6) as pool:
        for i in ids:
            print(i, grava(i, rende(pool, i), pasta), flush=True)
