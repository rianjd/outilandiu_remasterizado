#!/usr/bin/env python3
"""Ogro: corpo (42 px, largo) montado pelo escultor para a borda sair limpa; as animações são as
do humano aprovado (chibi.py, via pose_humana.py), com o peso do ogro.

Uso: .venv/bin/python tools/sprites/criaturas.py ogre"""
import math

import numpy as np

import build_sprites as B
import chibi
from escultor import Boneco, Tela, ik3, poeira
from arma_na_mao import Armado, anota
from pose_humana import Corpo, andar, leva, mistura

PELE = ((177, 176, 104), (158, 159, 89), (117, 121, 52), (82, 87, 38))     # luz, base, sombra; o último só em traço do rosto
PANO = ((198, 109, 82), (168, 72, 44), (127, 48, 49), (77, 38, 38))
PAU = ((149, 113, 83), (128, 81, 71), (83, 56, 58), (61, 41, 36))
OSSO = ((226, 225, 182), (219, 204, 167), (180, 152, 122))
OLHO = ((245, 220, 149), (46, 34, 47))
BOCA = ((110, 39, 39), (61, 30, 33))
TERRA = ((219, 204, 167), (180, 152, 122))

BASE = dict(sink=0, sway=0, lean=0, twist=0, head=(0, 0, 0), side=0,
            fr=(5.4, 1.5, 0), fl=(-5.4, -1.5, 0),                    # pés
            hr=(15.5, 3, 13), hl=(-15, 0.5, 12.5),                  # mãos
            armada=1, estica=1.0, cot=(0.7, -0.9, -0.25), solto=1.4, boca=0, dust=(), tomba=None)


def ogro(vista, **pose):
    q = dict(BASE, **pose)
    b = Boneco(vista, Tela(220, 150, 110, 115))
    b.t.lisos = (PELE,)
    t, s = b.t, q["side"]
    hip = 13.0 - q["sink"]
    quad = lambda r, z, h: (r + s, z, h)
    # peito: balança para o lado, inclina para a frente e torce
    peito = lambda r, z, h: b.vira((r + s + q["sway"], z + q["lean"] * (h - 13) / 14, h - q["sink"]), q["twist"], (s, 0))
    perto = b.fundo

    # pernas
    for lado, pe in ((1, q["fr"]), (-1, q["fl"])):
        coxa = quad(5.0 * lado, 0, hip)
        alvo = (pe[0] + 0.0, pe[1], pe[2] + 3.2)
        joelho, tornozelo = ik3(coxa, alvo, 5.7, 5.5, (0.35 * lado, 1, 0.2))
        longe = -0.22 if perto(coxa) < -1 else 0.0

        def perna(coxa=coxa, joelho=joelho, tornozelo=tornozelo, lado=lado, longe=longe):
            g = t.novo()
            t.osso(b.p(joelho), b.p(tornozelo), 3.7, 3.2, PELE, luz=longe - 0.05, g=g)
            x, y = b.p((tornozelo[0], tornozelo[1] + 1.6, tornozelo[2] - 1.5))
            t.elipse(x, y, b.largo(3.9, 4.8), 2.4, PELE, luz=longe - 0.05, g=g)
            t.osso(b.p(coxa), b.p(joelho), 4.7, 4.0, PELE, luz=longe)
            if b.vista != "up":                                 # unhas
                for k in ((-2.2, 0, 2.2) if b.vista == "down" else (0.6, -1.6)):
                    ux, uy = b.p((tornozelo[0] + k, tornozelo[1] + 5.2, tornozelo[2] - 3.2))
                    t.px(ux, uy - 1.6 + (0.5 if b.vista == "down" else 0), OSSO, 1)
        b.parte(-6 + perto(coxa) * 0.1 + perto(tornozelo) * 0.05, perna, f"perna{lado}")

    # quadril e tanga
    def tanga():
        g = t.novo()
        b.massa(quad(0, 0, hip + 1.5), 9.4, 7.6, 5.0, PELE, luz=-0.1, g=g)
        t.agora = "pano"
        f = quad(0, 0, hip)
        x, y = b.p(f)
        w = b.largo(9.6, 7.4)
        if b.vista == "left":
            t.poli([(x - w, y - 2), (x + 1.5, y - 2), (x + 0.5, y + 4.5), (x - 2.5, y + 6.5), (x - w - 0.5, y + 4.5)], PANO, 1)
            t.linha([(x - w, y - 2), (x + 1, y - 2)], PANO, 0)
            t.linha([(x - 3.5, y - 1), (x - 4, y + 4)], PANO, 2, PANO)
            t.linha([(x + 1, y - 1), (x, y + 4)], PANO, 2, PANO)
        else:
            t.poli([(x - 6.5, y - 2), (x + 6.5, y - 2), (x + 5.8, y + 5), (x + 3, y + 7.5), (x, y + 6), (x - 3.5, y + 7.5), (x - 6, y + 4)], PANO, 1)
            t.linha([(x - 6, y - 2), (x + 5, y - 2)], PANO, 0)
            t.linha([(x + 1.5, y), (x + 1.5, y + 6)], PANO, 2, PANO)
            t.linha([(x - 3, y), (x - 3.5, y + 4)], PANO, 2, PANO)
            t.linha([(x + 4.6, y - 1), (x + 4, y + 3)], PANO, 2, PANO)
    b.parte(-3, tanga, "tronco")

    # tronco
    def trapezio():
        """Desce do pescoço até o ombro, sem degrau (o ombro fica abaixo da orelha)."""
        for lado in (1, -1):
            t.osso(b.p(peito(3.0 * lado, -0.5, 29.0)), b.p(peito(10.5 * lado, 0, 25.6)), 3.0, 4.0, PELE)

    def tronco():
        if b.vista == "up":
            b.massa(peito(0, 0, 19.5), 10.4, 8, 7.0, PELE, luz=-0.12)
            b.massa(peito(0, 0, 23.8), 12.6, 8, 7.0, PELE)
            trapezio()
            for lado in (1, -1):                                # omoplatas e a coluna no meio
                x, y = b.p(peito(5.2 * lado, 0, 24.2))
                t.elipse(x, y, 5.0, 5.2, PELE, ang=0.35 * lado, luz=0.08)
            x, y = b.p(peito(0, 0, 17.5))
            t.linha([(x, y - 6), (x, y + 1)], PELE, 2, PELE)
        else:
            g = t.novo()
            b.massa(peito(0, 0, 23.2), 12.2, 8.0, 6.6, PELE, luz=-0.1, g=g, chato=0.85)
            trapezio()
            b.massa(peito(0, 1.2, 19.2), 10.6, 8.6, 6.6, PELE, luz=0.02, chato=0.9)
            for lado in (-1, 1) if b.vista == "down" else (1, -1):
                b.massa(peito(5.0 * lado, 4.0, 25.6), 5.8, 4.4, 4.0, PELE, luz=0.04, chato=0.9)
            for lado in (-1, 1) if b.vista == "down" else (-1,):  # peito e dobra da barriga: um traço cada
                t.linha([b.p(peito(k * lado, 9, h)) for k, h in ((1.0, 24.0), (4.5, 22.8), (8.0, 24.4))], PELE, 2, PELE)
            x, y = b.p(peito(0, 9, 17.6))
            t.px(x, y, PELE, 2)
    b.parte(0, tronco, "tronco")

    # cabeça (as massas dela ficam marcadas: a arma não pode passar por cima)
    faixa = []
    hx = q["head"]
    cab = lambda r, z, h: peito(r + hx[0], z + hx[1] + 3.0, h + hx[2])

    def cabeca():
        for lado in sorted((1, -1), key=lambda l: perto(cab(6 * l, 0, 36))):      # orelhas em chifre
            a, m, c = (b.p(cab(r * lado, -1, h)) for r, h in ((5.4, 34.5), (8.6, 36.4), (9.6, 41.0)))
            t.agora = f"orelha{lado}"
            g = t.novo()
            t.osso(a, m, 2.8, 2.1, PELE, luz=-0.35, g=g)
            t.osso(m, c, 2.1, 0.8, PELE, luz=-0.2, g=g)
        t.agora = "cabeca"
        g = t.novo()
        b.massa(cab(0, 0, 34.0), 6.9, 6.4, 5.6, PELE, luz=0.1, g=g)
        if b.vista == "up":
            b.massa(cab(0, 0, 30.6), 6.6, 6.0, 3.6, PELE, luz=-0.3)
            return
        b.massa(cab(0, 1.6, 30.0), 7.2, 6.2, 4.3, PELE, luz=0.0)                 # queixada
        frente = b.vista == "down"
        # boca com as presas para cima
        aberta = q["boca"]
        if frente:
            x, y = b.p(cab(0, 7, 28.4))
            x, y = round(x), math.floor(y)
            par = lambda k: ((x + k, 1), (x - k - 1, -1))           # pixels espelhados no meio do rosto
            for k in range(4):
                for px, _ in par(k):
                    t.px(px, y, BOCA, 0)
                    for i in range(aberta if k < 3 else 0):
                        t.px(px, y + 1 + i, BOCA, 1)
            for px, _ in par(3):
                t.px(px, y, OSSO, 1)
                t.px(px, y - 1, OSSO, 0)
                t.px(px, y - 2, OSSO, 0)
            t.elipse(x, y - 3.2, 2.0, 1.6, PELE, luz=0.1)            # nariz
            for px, _ in par(1):
                t.px(px, y - 2, PELE, 3)
            for px, d in par(2):
                t.px(px, y - 5, OLHO, 1)
                t.px(px + d, y - 5, OLHO, 0)
                t.px(px - d, y - 6, PELE, 3)
                t.px(px, y - 6, PELE, 3)
                t.px(px + d, y - 7, PELE, 3)
                t.px(px + 2 * d, y - 7, PELE, 2)
        else:
            x, y = b.p(cab(0, 7, 31.4))
            t.elipse(x - 0.4, y - 0.2, 1.8, 1.6, PELE, luz=0.2)                  # nariz sai da silhueta
            t.px(x - 0.4, y + 1, PELE, 3)
            t.linha([(x, y + 3), (x + 5, y + 3)], BOCA, 0)
            for i in range(aberta):
                t.linha([(x + 0.5, y + 4 + i), (x + 4, y + 4 + i)], BOCA, 1 if i else 0)
            t.px(x + 1, y + 2, OSSO, 0)
            t.px(x + 1, y + 1, OSSO, 0)
            t.px(x + 5, y + 2, OSSO, 1)
            t.px(x + 3, y - 2, OLHO, 0)
            t.px(x + 2, y - 2, OLHO, 1)
            t.linha([(x + 4, y - 4), (x + 3, y - 3)], PELE, 3)
            t.px(x + 2, y - 3, PELE, 3)
            t.px(x + 1, y - 3, PELE, 3)
    def cabeca_():
        antes = t.n
        cabeca()
        faixa.extend(range(antes + 1, t.n + 1))
    b.parte(2 if b.vista != "up" else -1, cabeca_, "cabeca")

    # braços
    do_braco = []
    for lado, mao in ((1, q["hr"]), (-1, q["hl"])):
        sobe = min(max((mao[2] - 25) / 12, 0), 1) * 2.5                      # braço erguido levanta o ombro
        ombro = peito(11.6 * lado, 0, 25.0 + sobe)
        cotovelo, punho = ik3(ombro, (mao[0] + s + q["sway"], mao[1] + q["lean"], mao[2] - q["sink"] + sobe * q["solto"]),
                              *(k * (q["estica"] if lado == q["armada"] else 1) for k in (8.2, 7.6)), (q["cot"][0] * lado,) + q["cot"][1:])
        longe = -0.22 if perto(ombro) < -2 else 0.0

        def braco(ombro=ombro, cotovelo=cotovelo, longe=longe):
            do_braco.append(t.osso(b.p(ombro), b.p(cotovelo), 4.1, 3.4, PELE, luz=longe - 0.02))
            x, y = b.p(ombro)
            t.agora = "tronco"                                   # ombro emendado no tronco
            do_braco.append(t.elipse(x, y + 0.4, 4.9, 4.7, PELE, luz=longe + 0.08))

        def mao_(cotovelo=cotovelo, punho=punho, lado=lado, longe=longe):
            do_braco.append(t.osso(b.p(cotovelo), b.p(punho), 3.5, 2.9, PELE, luz=longe + 0.02))
            g = t.novo()
            x, y = b.p(punho)
            t.elipse(x, y, 3.3, 3.1, PELE, luz=longe + 0.1, g=g)
            for k in (-1, 1):                                   # dedos fechados
                t.px(x + k, y + 1, PELE, 2)
            anota(t, "main" if lado == q["armada"] else "off", b.p(cotovelo), (x, y), 3.3, g, lado == 1 and vista == "left")
        ko, km = perto(ombro), (perto(cotovelo) + perto(punho)) / 2
        b.parte(1 + ko * 0.2 if ko > -2 else -2 + ko * 0.05, braco, f"braco{lado}")
        b.parte(3 + km * 0.2 if km > -1.5 else -1.5 + km * 0.02, mao_, f"braco{lado}")

    if q["tomba"]:                                          # cai de lado, em volta do pé
        t.gira(-math.radians(q["tomba"][0]), *q["tomba"][1:])
    b.fim()
    longe = ("braco1", "perna1") if vista == "left" else ()
    t.alisa({"tronco": 3, "cabeca": 2, "orelha1": 1, "orelha-1": 1}, {"tronco": 7, "cabeca": 5},
            [("braco1", "tronco"), ("braco-1", "tronco"), ("perna1", "tronco"), ("perna-1", "tronco"), ("tronco", "perna1"), ("tronco", "perna-1"),
             ("orelha1", "cabeca"), ("orelha-1", "cabeca"), ("cabeca", "orelha1"), ("cabeca", "orelha-1")], longe)
    t.gira(0)
    t.partes_braco = do_braco
    t.cabeca = np.isin(t.part, faixa) | rosto(t, b, cab, faixa)
    t.cobre = t.cabeca
    for (r, z), k, forca in q["dust"]:
        x, y = b.p((r, z, 0))
        poeira(t, x, y + 0.5, k, TERRA, 3.4 * forca ** 0.5, forca)
    return t


def rosto(t, b, cab, faixa):
    """Olhos, boca e presas (pixels soltos) dentro do contorno da cabeça também contam como cabeça."""
    x, y = b.p(cab(0, 2, 32))
    c, s, dx, dy = t.giro
    return (t.part == -1) & (np.hypot(t.xx - t.ox + 0.5 - x, t.yy - t.oy + 0.5 - y) < 9)


def porrete(t, x, y, ang, gume=1, comp=17.0):
    """A peça: cabo na mão (x, y), engrossa até a cabeça, com cintas de couro e lasca na madeira."""
    ux, uy = math.cos(ang), -math.sin(ang)
    pt, g = lambda d, n=0.0: (x + ux * d - uy * n, y + uy * d + ux * n), t.novo()
    t.osso(pt(-7), pt(5), 1.6, 1.9, PAU, luz=-0.1, g=g)
    t.cabo = t.mat > 0
    t.osso(pt(4), pt(comp - 4), 2.0, 4.0, PAU, g=g)
    t.elipse(*pt(comp - 3.6), 4.2, 4.2, PAU, g=g)
    for d, w in ((8.0, 2.4), (11.5, 3.2)):
        t.linha([pt(d, -w), pt(d, w)], PAU, 3, PAU)


# ─── Animações: as poses são as do humano (pose_humana.py); do ogro são o corpo e o peso ───

CORPO = Corpo(quadril=13.0, pe=5.4, ombro=(11.6, 25.0), braco=14.6, abre=5)
PESO = (1.2, 2.6, 2.4, 1.2, 0.2, 0.2)                 # bate, o peso cai, sobe na passagem
PESO_CORRE = (1.6, 2.6, -0.8)
# ângulo do porrete na tela de cada vista (graus, 90 = para cima); de costas é o espelho da frente
SEGURA = {"down": 125, "up": 55, "left": 150, "right": 136}
BRACO = {"down": (4, 19), "up": (4, 19), "left": (32, 24), "right": (66, 4)}      # de lado a mão vai à frente da barriga


def segura(p, vista, balanco=1.0):
    """Braço da arma: na marcha balança como o do humano, mas pouco (pesa)."""
    sw, out = BRACO[vista]
    p["hr"] = CORPO.mao((sw + balanco, out), 1, 30 if vista in ("left", "right") else 12)
    p["ang"] = SEGURA[vista]
    return p


def passo(i, vista, correr=False):
    """Quadro i (0..6) do andar/correr do humano, com a poeira do pé que bateu em i = 0 e i = 3."""
    p = andar(CORPO, i, PESO_CORRE if correr else PESO, ergue=1.4, correr=correr, inclina=1.2)
    idade, apoio = round((i % 3) * (1 if correr else 2)), p.pop("apoio")
    p["dust"] = [((apoio[0], apoio[1] + 1.6), idade, 1.4 if correr else 1.2)] if idade < 4 else ()
    return segura(p, vista, (14 if correr else 9) * math.cos(2 * math.pi * i / 6))


def chave(p, **extra):
    return dict(CORPO.pose(p, inclina=1.5), **extra)


# Mão da arma no golpe de frente e de costas (r, z, h) e ângulo da arma: sai do lado, no alto, e termina no EIXO
# do corpo, na cintura, com a cabeça da arma no chão à frente dele (de costas, "à frente" é para cima na tela).
GOLPE = {
    "down": (((14, 4, 16), 140), ((18, 1, 29), 150), ((18, -1, 33), 152), ((12, 11, 24), 200), ((0, 10, 11), 268), ((8, 10, 13), 222)),
    "up": (((14, 4, 16), 40), ((18, 1, 29), 30), ((18, -1, 33), 28), ((9, 10, 34), 70), ((0, 10, 11), 92), ((9, 9, 19), 45))}
COTOVELO = ((0.4, -1, -0.25), (0.5, -0.4, -1), (0.5, -0.4, -1), (0.7, -0.9, -0.25), (0.7, -0.9, -0.25), (0.4, -1, -0.25))


def golpe_no_eixo(vista):
    """Golpe de frente e de costas: as poses da espada do humano; ergue ao lado, desce em diagonal, bate no centro, volta."""
    s, up = chibi.SWORD_STEPS, vista == "up"

    def k(pose, n, **e):
        mao, ang = GOLPE[vista][n]
        return dict(leva(chave(dict(s[pose]), cot=COTOVELO[n], solto=0, **e), mao), ang=ang, atras=up and n in (3, 4, 5))
    par = segura(chave(chibi.pose_idle(0)), vista)
    a0, a1 = k(0, 0, sink=0.8), k(0, 1, sink=0.2, boca=1)
    k0, k1 = k(0, 2, sink=1.2, boca=1, twist=-0.2), k(1, 3, sink=0.5, boca=2, twist=0.15, corta=True)
    fim = dict(boca=2, head=(0, 0, 0.5), twist=0.42, estica=1.1)
    k2, pesa, solta = k(2, 4, sink=4.0, **fim), k(2, 4, sink=4.6, **dict(fim, boca=1, head=(0, 0, 0))), k(2, 4, sink=4.0, **dict(fim, boca=0))
    k3 = k(3, 5, sink=2.2, head=(0, 0.5, -0.5), twist=0.2)
    return [mistura(par, a0, 0.6), a1, k0, dict(k(0, 2, sink=2.4, boca=1, twist=-0.26), ang=k0["ang"] + (4 if up else -4)),
            k1, dict(k2, corta=True, bate=0), dict(pesa, bate=1), dict(solta, bate=2), dict(k3, bate=3), dict(mistura(k3, par, 0.6), atras=False)]


def golpe(vista):
    """As poses da espada do humano: ergue, desce, embaixo, volta; a arma fica do lado da mão que a segura
    e nunca passa na frente do rosto. Peso: arma devagar, cai de uma vez, o porrete fica no chão."""
    if vista in GOLPE:
        return golpe_no_eixo(vista)
    s = chibi.SWORD_STEPS
    lado = vista in ("left", "right")
    br = [(100, 14), (158, 12), (206, 14), (120, 12), (58, 10), (52, 12)] if lado else [(95, 40), (128, 42), (150, 40), (112, 36), (50, 18), (36, 20)]
    an = [128, 98, 52, 150, 236, 200] if lado else [122, 114, 106, 168, 240, 200]
    if vista == "right":                                    # braço de perto: desce mais aberto, longe do rosto
        br[3], an[3] = (98, 6), 172
    if vista == "up":
        an = [180 - a for a in an]
    # só o cotovelo muda (baixo e atrás): o antebraço cruza o cabo e a sobra aparece dos dois lados do punho
    def k(pose, n, **e):
        p = chave(dict(s[pose], arm_r=br[n]), ang=an[n], cot=(0.2, -0.7, -1), **e)
        o = (CORPO.ombro[0], 0, CORPO.ombro[1])                  # mesmo arco, com o braço um pouco dobrado
        return dict(p, hr=tuple(a + (b - a) * (1 if vista == "right" and n == 1 else 0.8) for a, b in zip(o, p["hr"])))
    par = segura(chave(chibi.pose_idle(0)), vista)
    a0, a1 = k(0, 0, sink=0.8), k(0, 1, sink=0.2, boca=1, head=(0, -0.5, -1.5))
    k0, k1 = k(0, 2, sink=1.2, boca=1, head=(0, 0, -0.8)), k(1, 3, sink=0.5, boca=2, corta=True)
    k2, k3 = k(2, 4, sink=4.5, boca=2, head=(0, 1, -1)), k(3, 5, sink=2.2, head=(0, 0.5, -0.5))
    pesa = dict(k2, sink=5.0, head=(0, 1, -1.6), boca=1)
    dg = 4 if vista == "up" else -4
    return [dict(mistura(par, a0, 0.6)), a1, k0, dict(k0, sink=2.4, lean=k0["lean"] - 1, ang=k0["ang"] + dg, head=(0, 0, -1)),
            k1, dict(k2, corta=True, bate=0), dict(pesa, bate=1), dict(pesa, sink=4.4, boca=0, bate=2), dict(k3, bate=3), mistura(k3, par, 0.6)]


def dano(vista):
    a, b = (chave(chibi.pose_hurt(i, None), boca=1) for i in (0, 1))
    for q, g in ((a, 14), (b, 7)):
        segura(q, vista, -6)
        q["ang"] += -g if vista == "up" else g
    return [a, dict(a, sink=1.6), dict(b, sink=1.0, boca=0)]


def morte():
    """Como o humano: leva o golpe, tomba de lado, fica deitado e some; pesado: treme o chão ao cair."""
    a, b, c = (chave(p) for p in (dict(chibi.pose_hurt(0, None)), chibi.pose_death(1, None), dict(chibi.pose_death(2, None), arm_l=(62, 12))))
    a.update(boca=2, ang=139)
    b.update(tomba=(45, 3, 0), boca=2, ang=172)
    c.update(tomba=(88, 14, -6), boca=1, ang=183)
    pe = lambda k: [((x, 21), k, 1.5) for x in (24, -12)]
    return [a, b, dict(c, dust=pe(0)), dict(c, dust=pe(1)), dict(c, dust=pe(2)), c]


class Ogro(Armado):
    MEIA = 10.0
    body_height, COMP, RASTRO, TERRA = 42, 14.0, PAU, TERRA
    corpo, arma = staticmethod(ogro), staticmethod(porrete)

    def rows(self):
        out, f = [], self.linha
        for d in ("down", "left", "right", "up"):
            ar = [segura(chave(chibi.pose_idle(0), sink=s, head=(0, 0, h)), d) for s, h in ((0, 0), (0.6, -0.2), (1.2, -0.5), (0.6, -0.4))]
            out.append((f"idle_{d}", f(f"idle_{d}", d, ar), 4, True, {"times": [2, 1, 1.5, 1]}))
            # andar: 6 poses do humano + 1 quadro entre cada uma, porque o ciclo é mais lento
            out.append((f"walk_{d}", f(f"walk_{d}", d, [passo(k / 2, d) for k in range(12)]), 10, True, {"times": [1, 1.2, 1.2, 1, 1, 1] * 2}))
            out.append((f"run_{d}", f(f"run_{d}", d, [passo(k, d, True) for k in range(6)]), 8, True, {"times": [1, 1.2, 1] * 2}))
            out.append((f"attack_{d}", f(f"attack_{d}", d, golpe(d)), 10, False, {"times": [1, 1, 1.5, 3, 0.7, 1, 2, 2, 1.5, 1], "hit": 5}))
            h = f(f"hurt_{d}", d, dano(d))
            out.append((f"hurt_{d}", [B.fx_flash(h[0], 0.4)] + h[1:], 10, False, {}))
        *m, fim = f("death", "down", morte())
        cor = PELE[1]
        out.append(("death", [B.fx_flash(m[0], 0.4)] + m[1:] + [B.fx_dissolve(fim, q, n, 3 + n, cor) for q, n in ((0.35, 2), (0.65, 5), (0.9, 9))],
                    8, False, {"times": [1.5, 1, 1, 1, 3, 1, 1, 1]}))
        return out
