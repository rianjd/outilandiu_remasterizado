#!/usr/bin/env python3
"""As 15 espécies novas de monstros (docs/agentes/TAREFA_MONSTROS_20.md): uma receita por espécie.

Cada receita é uma função (b, p, c): b = Bicho (monstros_motor.py), p = pose, c = cores e detalhe da
subespécie. Os membros são separados e nascem do tronco; a pose mexe em `pes` (deslocamento de cada pé),
`cab` (cabeça), `sobe` (respiração do tronco), `boca`, `cauda`, `asa`. Subespécie = linha em ESPECIES.
O pé fica em (0, 0, 0). Prancha: python tools/sprites/monstros_prancha.py
"""
import math

import numpy as np

from monstros_motor import Bicho, Luz, Vapor, depois, giro, ik3

LADOS = (1, -1)

OSSO = ((226, 225, 182), (219, 204, 167), (180, 152, 122), (128, 100, 84))
PRETO = ((92, 84, 92), (61, 52, 60), (46, 34, 47), (36, 28, 40))
BOCA = ((150, 62, 58), (110, 39, 39), (61, 30, 33), (46, 24, 32))
OLHO_AMAR = ((245, 220, 149), (226, 170, 72), (46, 34, 47))
OLHO_RUBRO = ((240, 150, 110), (200, 62, 50), (46, 34, 47))
CASCO = ((104, 84, 78), (77, 60, 62), (54, 42, 50), (40, 30, 40))

# A magia de cada monstro (o bicho comum, em COMUNS, é a mesma receita sem ela)
L_OVO = Luz(((244, 250, 200), (186, 216, 122), (120, 160, 84)))
L_BRASA = Luz(((254, 236, 168), (246, 160, 74), (206, 88, 48)))
L_FOGO = Luz(((252, 226, 140), (232, 122, 58), (180, 60, 46)))
L_FATUO = Luz(((232, 252, 244), (130, 214, 206), (70, 150, 160)))
L_RUNA = Luz(((226, 250, 214), (120, 208, 150), (62, 140, 112)))
L_FRIO = Luz(((230, 246, 252), (130, 192, 232), (78, 128, 186)))
L_RAIO = Luz(((246, 246, 255), (176, 184, 246), (118, 120, 200)))
L_LANTERNA = Luz(((255, 246, 204), (248, 204, 110), (210, 142, 66)))
FUMO = Vapor(((86, 74, 92), (62, 52, 70), (46, 38, 54), (34, 28, 42)))
SEDA = ((206, 208, 150), (166, 164, 112), (120, 112, 88), (78, 70, 66))
VIDRO = ((255, 240, 198), (198, 128, 64), (136, 78, 50), (84, 48, 46))
CRISTAL = ((246, 222, 246), (196, 146, 212), (138, 96, 170), (90, 62, 124))
RUINA = ((196, 186, 164), (156, 144, 130), (112, 102, 102), (76, 68, 78))
MUSGO = ((150, 164, 80), (108, 128, 62), (74, 94, 54), (50, 66, 50))
RAIZ = ((156, 118, 82), (116, 84, 64), (82, 58, 52), (56, 40, 44))

# tronco/mundo = (pitch, roll, yaw, r, z, h): o tronco inclina em cima dos pés; o mundo leva o bicho inteiro (salto, queda).
# cab = o mesmo para a cabeça, na ordem (r, z, h, pitch, yaw, roll). luz: a magia acesa (preparo do especial); apaga: morrendo.
BASE = dict(pes=(), cab=(0, 0, 0), sobe=0.0, boca=0.0, cauda=0.0, asa=0.0, papo=0.0, lingua=0.0, fogo=1.0, onda=0.0, tronco=(0,) * 6, mundo=(0,) * 6, luz=0.0, apaga=0.0, fase=0.0, amassa=(1, 1, 1), salto=0.0,
            dobra=0.0, ponta=0.0, varre=0.0, ouvido=0.0, fumo=0.0, chato=0.0, garra=(0,) * 4, pinca=(0,) * 4, olhos=(0, 0), fecha=0.0, racha=0.0, ruina=0.0,
            cauda_h=0.0, crava=0.0, mato=0.0, vento=0.0, morto=0.0,
            abre=1.0, reto=0.0, bote=0.0, recua=0.0, buraco=1.0, rasto=0.0, voo=0.0, bate=0.0, dedo=0.0, isca=(0, 0, 0))
PEDRA_FRIA = ((168, 164, 158), (130, 126, 126), (96, 92, 100), (68, 64, 76))     # troll que voltou a ser pedra
SECO = ((150, 124, 84), (112, 88, 66), (80, 60, 54), (54, 40, 44))              # planta murcha
MORTO = ((150, 142, 146), (110, 102, 110), (78, 70, 82), (54, 46, 60))          # a magia que se apagou
L_ESPINHO = Luz(((255, 240, 200), (240, 150, 104), (190, 78, 66)))


def pe(p, i):
    return p["pes"][i] if i < len(p["pes"]) else (0, 0, 0)


def larga(p, *pares):
    """Perna de bicho morto: cada (ponto vivo, ponto largado) a caminho do segundo, conforme `morto`."""
    k = p["morto"]
    return [tuple(float(x + (y - x) * k) for x, y in zip(a, z)) if k else a for a, z in pares]


def longe(b, l):
    """De lado, o olho/orelha/joelho do lado de lá: fica mais para dentro, senão sobra acima da cabeça."""
    return l > 0 and b.vista == "left"


def tons(a, b, k):
    """Rampa a indo para b."""
    return tuple(tuple(int(x + (y - x) * k) for x, y in zip(p, q)) for p, q in zip(a, b))


def soma(a, b):
    return tuple(x + y for x, y in zip(a, b))


def perna(b, quadril, pisa, l1, l2, dobra, raios, mat, nome, **k):
    """Quadril dentro do tronco -> joelho -> tornozelo, com o comprimento de osso fixo."""
    joelho, torn = ik3(quadril, pisa, l1, l2, dobra)
    b.cadeia([tuple(quadril) + (raios[0],), joelho + (raios[1],), torn + (raios[2],)], mat, nome, liso=False, **k)
    return torn


def quadrupede(b, p, mat, frente, tras, raios, alto, pata):
    """Quatro pernas; `pata(b, tornozelo, i)` desenha o pé. frente/tras = (r, z, h) do quadril de cada par."""
    i = 0
    for (r, z, h), dobra in ((frente, (0, -0.6, 0)), (tras, (0, 1, 0))):
        for lado in LADOS:
            f = soma((r * lado, z, alto), pe(p, i))
            t = perna(b, (r * lado * 0.9, z, h + p["sobe"]), f, h * 0.55, h * 0.55, dobra, raios, mat, f"perna{i}")
            pata(b, t, i)
            if longe(b, lado):                                               # as duas de lá um tom abaixo
                b.dt[b.memb == b._id(b.nomes, f"perna{i}")] = 1
            i += 1


def inteiro(b, p, mat, dorso, frente, tras, casco=None, marcas=(), liso=2.4):
    """Tronco e pernas numa massa só ("corpo"): sem junta aparente, a luz corre da anca ao casco. `dorso` = a espinha,
    da garupa ao pescoço; frente/tras = a perna (r, z, h, raio) do ombro ao pé. As pernas de lá ficam atrás, um tom abaixo."""
    b.macio["corpo"], s, i = liso, p["sobe"], 0
    b.cadeia([(r, z, h + s, e) for r, z, h, e in dorso], mat, marcas=marcas)
    b.solta()
    for pts, joelho in ((frente, (0.35, 0.75)), (tras, (0.55, -0.55))):          # para onde cada junta vai quando a perna encolhe
        for lado in LADOS:
            m = f"longe{i}" if longe(b, lado) else "corpo"
            q = [np.array((r * lado, z, h), float) for r, z, h, e in pts]
            topo, chao = np.array(b.no_tronco(q[0] + (0, 0, s))) - q[0], np.array(pe(p, i), float)
            curta = max(0.0, np.linalg.norm(q[0] - q[-1]) - np.linalg.norm(q[0] + topo - q[-1] - chao))
            w = [(k[2] - q[-1][2]) / (q[0][2] - q[-1][2]) for k in q]
            q = [k + topo * a + chao * (1 - a) for k, a in zip(q, w)]
            for k, d in zip((1, 2), joelho):
                q[k][1] += curta * d
            b.cadeia([tuple(k) + (e[3],) for k, e in zip(q, pts)], mat, m, dt=1 if longe(b, lado) else 0)
            (r, z, h), e = q[-1], pts[-1][3]
            if callable(casco):
                casco(r, z, h - pts[-1][2], m, i)
            elif casco:
                b.osso((r, z, h - 0.6), (r, z + 0.5, h - pts[-1][2] + 0.8), e + 0.15, e + 0.45, casco, f"casco{i}")
            i += 1
    b.move()
    if b.frente() and p["apaga"] < 0.5:                                      # de frente a garupa recua para a sombra
        b.dt[(b.memb == b._id(b.nomes, "corpo")) & (b.T < dorso[-1][1] - 9)] = 1


# ─── Lote 1 ──────────────────────────────────────────────────────────────────

def javali(b, p, c):
    pelo, crina, s = c["pelo"], c["crina"], p["sobe"]
    inteiro(b, p, pelo, [(0, -12, 14.4, 5.8), (0, -6, 14.6, 6.9), (0, 1, 15.6, 8.3), (0, 6, 15.8, 8.0), (0, 11, 14.6, 6.2)],
            [(4.4, 5.4, 12.5, 4.8), (5.4, 6.0, 7.5, 3.0), (5.5, 6.0, 4.4, 2.1), (5.5, 6.2, 2.4, 1.8)],
            [(4.0, -10.0, 13, 5.2), (4.9, -9.6, 8.2, 3.4), (5.1, -11.0, 5.0, 2.1), (5.1, -10.4, 2.4, 1.8)], CASCO)
    b.cadeia([(0, -16.2, 15 + s, 1.0), (1.5, -19.2, 14 + s, 0.8), (2.5, -19.7, 10.5 + s, 1.1)], crina, "rabo")
    if c.get("comum"):
        for z in range(-12, 9, 2):
            for r in (-2.6, 0, 2.6):
                b.osso((r, z, 20.6 - max(0, -z) * 0.16 - abs(r) * 0.4 + s), (r * 1.3, z - 3, 23.4 - max(0, -z) * 0.24 - abs(r) * 0.5 + s), 1.6, 0.6, crina, "crina")
    for i, z in enumerate(() if c.get("comum") else (6.5, 3, -0.5, -4, -7.5, -11)):                  # espinhos em leque: base escura, ponta clara
        for k in range(-2, 3):
            a = (k + (0.5 if i % 2 else 0) - 0.12) * 0.40
            topo = 22.4 - max(0, -z) * 0.24 - max(0, z - 4) * 0.5 + s
            comp = ((8.5 if c.get("longo") else 6.5) - abs(k) * 0.9) * (1 + 0.75 * p["luz"])
            r, h = math.sin(a) * 7.0, topo - (1 - math.cos(a)) * 9
            a *= 1 + 0.45 * p["luz"]                                         # abertos (especial) ou murchos (morte)
            b.osso((r, z, h - 1), (r + math.sin(a) * comp, z - 3.4 + 2.4 * p["luz"] - 3.5 * p["apaga"], h + math.cos(a) * comp * (1 - 0.6 * p["apaga"])), 1.4, 0.45, crina, f"esp{i}{k}",
                   marcas=[(lambda u, v: u > 0.66, L_ESPINHO if p["luz"] > 0.5 else OSSO, 1)])
    b.move(*p["cab"], eixo=(0, 8, 15))
    b.cadeia([(0, 9, 15.2, 6.2), (0, 12.5, 13.8, 5.4), (0, 16, 11.4, 3.8), (0, 19.5, 9.8, 2.8)], pelo, "cabeca")
    b.massa((0, 20.4, 9.6), (3.0, 1.3, 2.7), c["focinho"], "focinho", pitch=-0.2)
    for l in LADOS:
        b.cadeia([(2.6 * l, 17.5, 8.8, 1.0), (4.8 * l, 18.5, 9.6, 1.0), (5.8 * l, 18.6, 14.4, 0.4)], OSSO, f"presa{l}")
        k = 0.5 if longe(b, l) else 1
        b.osso((4.6 * l * k, 10.5, 18.0), (10.0 * l * k, 9.5, 21.5), 2.5, 0.7, pelo, f"orelha{l}", b=3, dt=0 if b.frente() else 1)
        if b.frente():
            b.linha([(6.5 * l, 12.5, 18.8), (8.5 * l, 12.5, 20.2)], c["focinho"], 2, folga=9)
        if b.frente():
            b.px((1.5 * l, 21.6, 9.8), PRETO, 2)
            b.px((2.5 * l, 16.4, 16.2), OLHO_AMAR if p["apaga"] < 0.5 else PRETO, 1, folga=6)
            b.px((3.5 * l, 16.4, 16.2), PRETO, 2, folga=6)
            b.px((2.5 * l, 16.4, 17.2), crina, 2, folga=6)
            b.px((3.5 * l, 16.4, 18.2), crina, 2, folga=6)
    if not b.frente():
        b.px((-5.0, 14.0, 15.4), OLHO_AMAR if p["apaga"] < 0.5 else PRETO, 1, folga=6)
        b.px((-5.0, 14.0, 15.4), PRETO, 2, dx=1, folga=6)
        b.px((-5.0, 14.0, 16.4), crina, 2, folga=6)
        b.px((-5.0, 14.0, 16.4), crina, 2, dx=1, folga=6)
    b.move()


# a cauda do escorpião: 5 gomos, o bulbo e os 3 pontos do ferrão, em (r, z, h): recuada, armada (parado) e descida no golpe
CAUDA = (((0, -14, 6.5), (0, -20, 11), (0, -26, 17), (0, -29, 24), (0, -28, 31), (0, -24, 36), (0, -21.5, 37), (0, -17, 38), (0, -13, 35)),
         ((0, -13, 6.5), (0, -18.5, 10), (0, -21, 15.5), (0, -20, 21.5), (0, -15.5, 26), (0, -10.5, 27.5), (0, -8.5, 27.5), (0, -4, 26), (0, -2.5, 21.5)),
         ((0, -11, 9), (0, -9, 17), (0, -2, 23.5), (0, 7, 26), (0, 16, 23), (0, 23, 17.5), (0, 25, 15), (0, 29, 9), (0, 31, 2)),
         ((0, -13, 4.5), (3, -18, 3.5), (8, -21, 3), (13, -20, 2.8), (17, -16, 2.6), (19, -11, 3), (19, -9, 2.8), (17, -5, 2), (14, -3, 1.4)),
         ((-1, -13, 6.5), (-4, -18, 7.5), (-9, -21, 8), (-14, -20, 8), (-18, -16, 8), (-20, -11, 7.5), (-20, -9, 7.5), (-18, -5, 8.5), (-15, -3, 9)))


def rabo(k):
    """k: -1 recuada, 0 armada, 1 golpe, 2 mole no chão, 3 mole com o corpo de barriga para cima."""
    a, b, t = (CAUDA[0], CAUDA[1], k + 1) if k < 0 else (CAUDA[1], CAUDA[2], k) if k <= 1 else (CAUDA[1], CAUDA[3], k - 1) if k <= 2 else (CAUDA[1], CAUDA[4], k - 2)
    return [tuple(x + (y - x) * t for x, y in zip(p, q)) for p, q in zip(a, b)]


def escorpiao(b, p, c):
    casco, garra, s = c["casco"], c["garra"], p["sobe"]
    anel = lambda r, z, h: (((z * 3.1) % 1.4) < 0.40) & (h > -0.2)
    i = 0
    for z, zj, zp in ((5, 9, 12), (2.5, 3, 2), (0, -4, -9), (-2.5, -11, -20)):
        for l in LADOS:
            a = soma(((19 - abs(zp + 3) * 0.15) * l, zp, 0.6), pe(p, i))
            b.cadeia([(4 * l, z, 5 + s, 1.3), (12.5 * l, zj, 9.0 + s, 1.0), a + (0.6,)], c["perna"], f"perna{i}", liso=False,
                     marcas=[(lambda u, v: u > 0.8, None, 2)])
            i += 1
    b.massa((0, -5.5, 5.2 + s), (7.4, 9.0, 4.4), casco, marcas=[(anel, None, 3)])
    b.massa((0, 5, 5.0 + s), (6.0, 5.6, 3.8), casco, "torax")
    alvo = rabo(p["cauda"])
    g = c.get("cauda", 1.0)
    fio = [(0, -9, 5.5)] + alvo[:6]                                          # por dentro dos gomos, para a cauda esticada não se soltar
    b.cadeia([(r, z, h + s, 1.9 * g) for r, z, h in fio], casco, "cauda1")
    for k, ((r, z, h), e) in enumerate(zip(alvo, (3.6, 2.9, 2.8, 2.6, 2.4))):
        b.massa((r, z, h + s), (e * g, e * g, e * g * 1.05), casco, f"cauda{k % 2}")
    # cacos de areia fundida nas costas, na cauda e nas pinças
    voa = p["apaga"]
    for r, z, h, dr, dz, dh, e in ((-2.5, -9, 8, -3, -4, 8, 2.0), (3.0, -6, 8, 3.5, -2, 9.5, 2.3), (-3.5, -2, 7.5, -4, 0, 7.5, 2.0), (2.5, 2, 7.5, 2, 1, 6.5, 1.7),
                                   (0, alvo[2][1] - 0.5, alvo[2][2] - 2.5, 0, -6, 2.5, 1.6), (0, alvo[3][1] - 1.5, alvo[3][2] - 1.5, 0, -5, 4.5, 1.5)):
        b.osso((r, z, h + s), (r + dr * (1 - 0.7 * voa), z + dz, h + dh * (1 - 0.7 * voa) + s), e, 0.4, c.get("caco", VIDRO), f"caco{r}{z:.0f}{h:.0f}", dt=-1 if r < 0 else 0)
    ferrao = MORTO if voa > 0.5 else c["ferrao"]
    f = [(r, z, h + s) for r, z, h in alvo[5:]]
    e = g * (1 + 0.35 * p["luz"])
    b.massa(f[0], (3.0 * e, 3.6 * e, 3.0 * e), ferrao, "ferrao")
    b.cadeia([f[1] + (1.9 * e,), f[2] + (1.2 * e,), f[3] + (0.5,)], ferrao, "ferrao")
    for l in LADOS:                                                          # pinças
        b.move(*p["cab"][:3])
        ab = 1 + p["boca"]
        b.osso((13 * l, 17, 8 + s), (16 * l, 14, 13.5 + s), 1.7, 0.4, c.get("caco", VIDRO), f"cacop{l}", dt=-1 if l < 0 else 0)
        b.cadeia([(4.5 * l, 8 - max(0, p["cab"][1]), 5 + s, 1.8), (11 * l, 10.5 - max(0, p["cab"][1]) * 0.35, 6.5, 1.8), (11.5 * l, 15.5, 6, 2.0)], garra, f"braco{l}", liso=False)
        b.massa((11.2 * l, 19.5, 5.8), (3.9, 5.0, 3.4), garra, f"pinca{l}")
        b.cadeia([(13.0 * l, 22, 5.8, 2.0), (14.0 * l + ab * l, 26, 5.4, 1.4), (11.6 * l + ab * l, 30, 4.8, 0.5)], garra, f"pinca{l}")
        b.cadeia([(9.4 * l, 22, 5.8, 1.7), (7.8 * l, 25.5, 5.4, 1.2), (9.2 * l, 29, 4.8, 0.5)], garra, f"dedo{l}")
        b.move()
        b.px((1.5 * l, 8.6, 8.0 + s), c["olho"], 0, folga=5)
        b.px((3.5 * l, 9.0, 7.0 + s), c["olho"], 1, folga=5)
        b.osso((1.3 * l, 9.5, 4.5 + s), (1.2 * l, 12.0, 3.8 + s), 1.3, 0.7, garra, f"quelicera{l}")


CHAMA = Luz(((240, 146, 66), (206, 88, 48), (170, 60, 46)))
LINGUA = ((236, 138, 130), (206, 92, 96), (154, 62, 76), (104, 44, 60))
PAPO = ((190, 220, 186), (128, 168, 146), (88, 124, 118), (58, 84, 92))


def sapo(b, p, c):
    pele, barriga, s = c["pele"], c["barriga"], p["sobe"]
    papo = 1 + p["papo"]
    fatuo = MORTO if p["apaga"] > 0.5 else L_FATUO
    pontos = [(0.45, -0.1, 0.8), (-0.5, -0.25, 0.75), (0.05, -0.55, 0.8), (0.7, -0.45, 0.5), (-0.75, -0.55, 0.4), (-0.1, 0.1, 0.98)]

    def verruga(r, z, h):
        m = r * 0 > 1
        for a, d, e in pontos:
            m |= (r - a) ** 2 + (z - d) ** 2 + (h - e) ** 2 < 0.05
        return m
    verr = L_FATUO if p["luz"] > 0.4 else c["verruga"]                       # carregando, as verrugas das costas acendem: o especial se lê por trás
    for l, i in ((1, 2), (-1, 3)):                                           # patas de trás dobradas
        d = pe(p, i)
        if p["salto"] and longe(b, l):                                       # o joelho de lá não sobra por cima das costas
            d = (min(d[0], 0) - 3, d[1], d[2])
        if p["salto"]:                                                       # coxa, canela e pé com quina: o pé rola do calcanhar aos dedos quando a perna estica
            b.solta()
            osso = 7.6 + 4.2 * min(1, p["salto"] * 1.4)                      # dobrada, metade da coxa some dentro do corpo
            a, ponta = 2.6 * p["salto"], soma((12.5 * l, 4.0, 1.0), d)
            v = np.array((0.12 * l, math.cos(a), -math.sin(a))) * 8.0
            quadril = np.array(b.no_tronco((7.5 * l, -8.5, 7.0 + s)))
            joelho, torn = ik3(tuple(quadril), tuple(np.array(ponta) - v), osso, osso, (0.1, 0.4, -0.5) if longe(b, l) else (l, 0.55, 0.05 + 0.4 * p["salto"]))
            f = tuple(np.array(torn) + v)
            b.cadeia([tuple(quadril) + (5.4,), tuple(joelho) + (3.9,)], pele, f"coxa{l}", liso=False)
            b.cadeia([tuple(joelho) + (3.4,), tuple(torn) + (2.1,)], pele, f"canela{l}", liso=False)
            b.cadeia([tuple(torn) + (2.1,), f + (1.8,)], pele, f"perna{i}", liso=False)
            for k in (-0.6, 0.0, 0.6):                                       # dedos em leque
                b.osso(f, (f[0] + math.sin(k + 0.25 * l) * 5.0, f[1] + v[1] / 8 * math.cos(k) * 4.6, max(0.8, f[2] + v[2] / 8 * 4.0) if p["mundo"][5] < 1 else f[2] + v[2] / 8 * 4.0), 1.3, 0.8, pele, f"perna{i}")
            b.move()
            continue
        f = soma((12.5 * l, -1.0, 1.2), d)
        b.massa((10.5 * l, -7.5 + d[1] * 0.3, 6 + s * 0.5 + d[2] * 0.3), (4.8 - min(0, d[1]) * -0.06, 7.2, 5.4 + min(0, d[1]) * 0.1), pele, f"coxa{l}", yaw=0.35 * l, pitch=0.25 - 0.04 * min(0, d[1]) * -1)
        b.osso((12.5 * l + d[0] * 0.4, -10 + d[1] * 0.45, 3 + d[2] * 0.4), f, 2.4, 1.6, pele, f"perna{i}")
        for k in (-0.55, 0.05, 0.6):
            b.osso(f, (f[0] + math.sin(k + 0.35 * l) * 6, f[1] + math.cos(k) * 5.6, 0.8), 1.4, 0.9, pele, f"perna{i}")
    b.massa((0, -4, 9 + s), (11.0, 11, 8.2), pele, pitch=0.28, marcas=[(verruga, verr, None)])
    sobe = 4.5                                      # o papo cheio empurra a cabeça para cima
    cab = tuple(p["cab"]) + (0,) * (6 - len(p["cab"]))
    cab = dict(r=cab[0], z=cab[1], h=cab[2] + sobe, pitch=cab[3], yaw=cab[4], roll=cab[5], eixo=(0, -2, 9))
    b.move(**cab)
    b.massa((0, 5, 11.0 + s), (11.2, 7.6, 6.2), pele, "cabeca", pitch=0.05)
    b.move()
    # papo cheio e transparente, com o que ele engoliu aceso
    fogos = ((-0.42, 0.50, 0.30, 0.24), (0.36, 0.60, -0.08, 0.28), (-0.10, 0.90, -0.40, 0.20), (-0.86, 0.10, -0.10, 0.28), (0.80, 0.1, 0.35, 0.2), (-0.62, -0.5, -0.4, 0.22))

    def fogo(r, z, h):
        m = r * 0 > 1
        for a, d, e, t in fogos:                                         # gota com a ponta para cima
            n = math.sqrt(a * a + d * d + e * e)
            a, d, e = a / n, d / n, e / n
            m |= ((r - a) ** 2 + (z - d) ** 2 + (h - e) ** 2 < t * t) | ((abs(r - a) + abs(z - d) < t * 0.62) & (h > e) & (h < e + t * 2.0))
        return m
    b.massa((0, 8.6, 6.9 + s), (11.4 * papo, 7.4 * papo, 6.6), PAPO, "papo", marcas=[(fogo, fatuo, None)] if p["papo"] > -0.45 else [])
    b.move(**cab)
    if p["boca"]:
        k = p["boca"]
        b.massa((0, 9.0, 8.6 - 0.8 * k + s), (8.6, 5.0, 0.8 + 2.6 * k), BOCA, "boca", dt=1, b=1.2)
        b.massa((0, 8.0, 7.4 - 3.0 * k + s), (9.0, 5.4, 1.4), pele, "queixo", b=1.4)
    if p["lingua"]:
        k = p["lingua"]
        b.cadeia([(0, 11, 8.4 + s, 1.7), (0, 12 + k * 0.5, 8.6 + s, 1.3), (0, 12 + k, 6.6 + s, 1.5)], LINGUA, "lingua", b=2)
        b.massa((0, 13 + k, 6.4 + s), (2.7, 2.7, 2.2), LINGUA, "lingua", b=2)
    if p["boca"]:
        pass
    elif b.frente():                                                         # boca larga
        b.linha([(r, 13 - abs(r) * 0.25, 8.8 + s + (abs(r) ** 2) * 0.022) for r in (-10.5, -6, 0, 6, 10.5)], BOCA, 1, folga=9)
        for l in LADOS:
            b.px((1.5 * l, 13, 13 + s), pele, 3, folga=9)
    else:
        b.linha([(0, 12.8, 9.4 + s), (-6, 11.5, 8.0 + s), (-9.5, 8, 7.4 + s), (-11, 3.5, 8.4 + s), (-11.0, 1.5, 9.8 + s)], BOCA, 1, folga=9)
        b.px((-3, 12.6, 13 + s), pele, 3, folga=9)
    for l, i in ((1, 0), (-1, 1)):
        b.move()
        f = soma((12.5 * l, 9.5, 1.0), pe(p, i))
        if p["salto"]:
            ombro = np.array(b.no_tronco((8.4 * l, 4, 6 + s)))
            b.solta()
            osso = min(7.0, np.linalg.norm(np.array(f) - ombro) * 0.5 + 1.6)     # sem isso o cotovelo salta para o lado da cabeça quando o corpo achata
            cotovelo, f = ik3(tuple(ombro), f, osso, osso, (0.8 * l, -0.7, 0.2))
            f = tuple(f)
            b.cadeia([tuple(ombro) + (2.9,), tuple(cotovelo) + (2.2,), f + (1.5,)], pele, f"braco{l}", liso=False)
        else:
            b.cadeia([(8.4 * l, 4, 6 + s, 2.9), (10.6 * l, 7, 4, 2.2), f + (1.5,)], pele, f"braco{l}", liso=False)
        for k in (-0.7, 0, 0.7):
            b.osso(f, (f[0] + math.sin(k) * 3.4, f[1] + math.cos(k) * 3.0, 0.7), 1.1, 0.8, pele, f"braco{l}")
        b.move(**cab)
        if longe(b, l):
            b.massa((2.2, 8.0, 15.2 + s), (2.6, 3.0, 2.8), pele, "olho1")
        else:
            b.massa((5.4 * l, 5.5, 16.8 + s), (3.5, 3.5, 3.5), pele, f"olho{l}")
        if p["apaga"] > 0.5:                                                 # pálpebra fechada
            if l < 0 or b.frente():
                b.linha([(4.2 * l, 8.6, 17.4 + s), (6.6 * l, 7.8, 17.4 + s)] if b.frente() else [(-8.0, 9.4, 17.4 + s), (-8.0, 6.6, 17.4 + s)], pele, 3, folga=9)
        elif b.frente():
            for dx in (-1, 0, 1):
                for dy in (0, 1):
                    b.px((5.5 * l, 8.9, 18.4 + s), OLHO_AMAR, 0 if dy == 0 and dx < 1 else 1, dx, dy, folga=6)
            b.px((5.5 * l, 8.9, 18.4 + s), PRETO, 2, 0, 1, folga=6)
            b.px((5.5 * l, 8.9, 18.4 + s), PRETO, 2, l * -1, 1, folga=6)
        elif l < 0:
            for dx in (-1, 0, 1):
                for dy in (0, 1):
                    b.px((-8.0, 8.2, 17.8 + s), OLHO_AMAR, dy, dx, dy, folga=6)
            b.px((-8.0, 8.2, 17.8 + s), PRETO, 2, -1, 1, folga=6)
            b.px((-8.0, 8.2, 17.8 + s), PRETO, 2, 0, 1, folga=6)
    b.move()
    if c.get("crista"):                                                      # venenoso: glândulas atrás dos olhos
        for l in LADOS:
            b.massa((7.0 * l, -2.5, 16.0 + s), (2.8, 5.0, 2.4), c["verruga"], f"glandula{l}", yaw=0.3 * l)


def salamandra(b, p, c):
    s, q, fogo = p["sobe"], p["cauda"], p["fogo"]
    pele, brasa = tons(c["pele"], CINZA, p["apaga"]), c["brasa"] if p["apaga"] < 0.7 else tons(c["pele"], CINZA, 1)
    ond = lambda z: p["onda"] * math.sin(p["fase"] * 2 * math.pi + (z + 9) * 0.11) * (1 + max(0, -z - 9) * 0.06)       # o corpo serpenteia
    dorso = [(r + ond(z), z, h, e) for r, z, h, e in ((0, 11, 5.0 + s, 3.9), (0.8, 5, 5.4 + s, 4.6), (0.2, -3, 5.2 + s, 4.8), (-1.2, -10, 4.6, 4.0), (-1.5, -17, 3.6, 3.0),
             (1.5 + q, -24, 2.8, 2.2), (6 + q * 2, -30, 2.2, 1.4), (9.5 + q * 2, -33, 1.8, 0.7))]
    mancha = lambda u, v: (v > (0.965 if b.ponta() else 0.70)) & (((u * 7.4 + 0.15) % 1.0) < 0.56) & (u < 0.93)
    i = 0
    for z, zc, zp in ((8.5, 9.5, 14), (-9, -9.5, -5)):
        for l in LADOS:
            d = pe(p, i)
            f = soma((11.5 * l, zp, 0.8), d)
            k = (6.0 * l, zc, 3.2) if longe(b, l) else (9.0 * l, zc + d[1] * 0.35, 4.6 + d[2] * 0.5)
            b.cadeia([(2.5 * l + ond(z), z, 4.2 + s, 2.4), k + (2.0,), f + (1.4,)], pele, f"perna{i}", liso=False)
            for k in (-0.5, 0.2, 0.9):
                b.osso(f, (f[0] + math.sin(k) * 3.6 * l, f[1] + math.cos(k) * 3.6, max(0.6, f[2] - 0.2)), 0.9, 0.6, pele, f"perna{i}")
            i += 1
    b.cadeia(dorso, pele, marcas=[(mancha, brasa, None)])
    cab = tuple(p["cab"]) + (0,) * (6 - len(p["cab"]))
    b.move(cab[0] + ond(14), *cab[1:], eixo=(0, 11, 5))
    k = p["boca"]
    b.massa((0, 16.5, 5.2 + s), (5.8, 6.2, 3.6), pele, "cabeca")
    if k:                                                                    # a queixada desce e o fundo da goela é brasa
        b.massa((0, 19.5, 4.4 - k + s), (4.6, 4.4, 1.0 + 1.6 * k), brasa, "goela")
        b.massa((0, 18.5, 3.2 - 2.0 * k + s), (4.6, 5.0, 1.5), pele, "queixo", pitch=-0.3 * k)
    b.massa((0, 20.5, 4.6 + 1.2 * k + s), (4.6, 4.0, 2.8 - 0.9 * k), pele, "cabeca")
    for l in LADOS:
        if longe(b, l):
            b.massa((2.6, 17.5, 7.0 + s), (1.6, 2.0, 1.7), pele, "olho1")
            continue
        b.massa((4.2 * l, 16.8, 7.4 + s), (1.9, 2.1, 1.8), pele, f"olho{l}")
        b.px((4.5 * l, 18.6, 8.0 + s), OLHO_AMAR if p["apaga"] < 0.5 else pele, 0, folga=6)
        b.px((4.5 * l, 18.6, 8.0 + s), PRETO, 2, dy=1, folga=6)
        if b.frente():
            b.px((1.5 * l, 23.6, 6.2 + s), PRETO, 2, folga=6)
    if k:
        pass
    elif b.frente():
        b.linha([(-4.5, 22, 3.6 + s), (-2, 24, 3.2 + s), (2, 24, 3.2 + s), (4.5, 22, 3.6 + s)], brasa, 1, folga=8)
    else:
        b.linha([(-1, 24.5, 3.6 + s), (-4.5, 21, 3.4 + s), (-5.6, 16.5, 4.2 + s)], brasa, 1, folga=8)
    b.move()
    lambe = lambda k: 1 + 0.22 * math.sin(p["fase"] * 2 * math.pi + k * 2.4)     # cada língua de fogo no seu tempo
    torce = lambda k: 0.8 * math.sin(p["fase"] * 2 * math.pi + k * 1.7)
    if fogo and b.ponta():                                                   # de frente e de costas o fogo abre para os flancos e o dorso em brasa aparece
        for k, (l, z, h, t) in enumerate(((-1, 4.5, 6.6, 5.5), (1, -0.5, 6.8, 7.5), (-1, -7, 6.2, 7), (1, -13, 5.0, 6))):
            x, t = (dorso[1][0] if z > 0 else -0.8 + ond(z)), t * fogo * lambe(k)
            b.cadeia([(x + 3.4 * l, z, h - 1.6 + s, 1.7), (x + 6.0 * l, z - 0.8, h + t * 0.35 + s, 1.4), (x + 6.2 * l + torce(k), z - 2, h + t + s, 0.4)], CHAMA, f"chama{k}")
            b.osso((x + 4.0 * l, z + 0.6, h - 1.0 + s), (x + 5.6 * l, z, h + t * 0.25 + s), 0.8, 0.6, brasa, f"miolo{k}", b=1.5)
    elif fogo:
        for k, (r, z, h, t) in enumerate(((0.4, 9, 7.5, 6), (0.7, 4.0, 8.6, 9), (0.4, -1.5, 9.0, 13), (0.2, -7, 8.4, 9), (-1.0, -13, 6.6, 9), (-0.8, -19, 5.0, 5))):
            r, t, v = r + ond(z), t * fogo * lambe(k), (3.4 if k % 2 else -3.0) * 0.6
            b.cadeia([(r, z, h - 1.5 + s, 2.5), (r + v, z - 1.4, h + t * 0.45 + s, 1.8), (r + v * 0.5, z - 3.8 + torce(k), h + t + s, 0.4)], CHAMA, f"chama{k}")
            b.cadeia([(r, z + 0.6, h - 1.0 + s, 1.3), (r + v * 0.6, z - 0.4, h + t * 0.4 + s, 0.8)], brasa, f"miolo{k}", b=1.5)
    if c.get("crista"):
        for k, (r, z, h) in enumerate(((0.6, 7, 9.5), (0.6, 3, 10.2), (0.3, -1, 10.2), (-0.2, -5, 9.6), (-0.8, -9, 8.8), (-1.2, -13, 7.4))):
            b.osso((r + ond(z), z, h - 1 + s), (r + ond(z), z - 3, h + 3.4 + s), 1.3, 0.4, brasa, f"crista{k}")


CINZA = ((132, 124, 124), (94, 86, 92), (66, 58, 68), (46, 38, 50))
CARNE = ((150, 74, 78), (112, 50, 62), (74, 34, 50), (50, 26, 42))
L_CRISTAL = Luz(((250, 232, 252), (206, 150, 226), (146, 98, 184)))
L_CRISTAL_CHEIO = Luz(((238, 200, 248), (192, 130, 224), (142, 92, 186)))   # o cristal inteiro aceso


def urso(b, p, c):
    pelo, s = c["pelo"], p["sobe"]
    cristal = L_CRISTAL_CHEIO if p["luz"] > 0.5 else tons(CRISTAL, MORTO, p["apaga"])
    luz = MORTO if p["apaga"] > 0.5 else L_CRISTAL

    def pata(r, z, h, m, i):
        b.massa((r, z + 2.0, h + 2.4), (4.4, 5.2, 2.7), pelo, m, dt=1 if m != "corpo" else 0)
        if p["apaga"] > 0.55:                                               # caído, as garras empilhadas virariam pontinhos soltos: fica uma unha só, no fim da pata
            b.px((r, z + 6.9, h + 1.2), OSSO, 1, folga=1.5)
            b.px((r, z + 6.9, h + 1.2), OSSO, 2, dy=1, folga=1.5)
            return
        for k in (-2.5, -0.5, 1.5):
            b.px((r + k + 0.5, z + 6.9, h + 1.4), OSSO, 0, folga=4)
            b.px((r + k + 0.5, z + 6.9, h + 0.4), OSSO, 2, folga=4)
    inteiro(b, p, pelo, [(0, -17, 18.0, 8.4), (0, -9, 18.8, 9.8), (0, 0, 19.8, 10.8), (0, 7, 21.0, 10.4), (0, 14, 22.0, 8.4)],
            [(6.0, 6.5, 16, 6.6), (6.8, 7.6, 9, 4.8), (7.0, 7.6, 4, 4.0)], [(5.6, -14, 16, 7.4), (6.6, -13, 9, 5.2), (7.0, -13.4, 4, 4.0)], pata)
    if not c.get("comum") and not (b.frente() and p["apaga"] > 0.5):         # caído de frente, o rasgo escuro partiria o corpo em dois
        b.mancha([(-11, -7, 18.6 + s, 9, 6.6, 5.6)], CARNE, 3)                  # o flanco aberto
    b.massa((0, -21, 20 + s), (2.4, 2.4, 2.4), pelo, "rabo")
    if not c.get("comum"):
        for r, z, h, dr, dz, dh, e in ((-6.5, 4, 25, -6, -2, 13, 3.0), (-3.5, 0, 27, -2.5, -3, 15, 3.2), (-8.5, 0, 23, -8.5, -3, 7.5, 2.6), (-6.0, 8, 25, -5, 3.5, 8, 2.3),
                                       (-4, -6, 26, -3, -5, 9, 2.4), (1.5, 3, 28, 1.5, -1, 8, 2.1)):
            g = 1 + 0.55 * p["luz"] - 0.35 * p["apaga"]
            b.osso((r, z, h + s), (r + dr * g, z + dz * g, h + dh * g + s), e, 0.5, cristal, f"cristal{z}{dr}")
            b.macio[f"cristal{z}{dr}"] = 0
        for q in ((-6, 5, 29.5), (-3.0, -3, 30)) if b.frente() else ((-8.5, 2.5, 28), (-6, 5, 29.5), (-9.0, -1.5, 26.5), (-3.0, -3, 30)):       # a luz sai da raiz do cristal
            b.px((q[0], q[1], q[2] + s), luz, 0, folga=6)
        if not b.frente():                                                   # costelas à mostra no rasgo do flanco, cristal por dentro
            for z in (-2.2, -7.0, -11.8):
                b.linha([(-10.6, z, 25.0 + s), (-11.8, z + 0.6, 20.5 + s), (-10.6, z + 1.8, 15.0 + s)], OSSO, 0 if z > -9 else 1, folga=9)
            for z in (-4.4, -9.2):
                b.linha([(-11.6, z, 21.5 + s), (-11.6, z + 0.5, 19.0 + s)], luz, 0, folga=9)
    b.move(*p["cab"], eixo=(0, 11, 22))
    b.massa((0, 19.5, 24.1 + s), (7.8, 7.4, 7.0), pelo, "cabeca")
    for l in LADOS:
        b.osso((6.6 * l, 18, 25.6 + s), (7.4 * l, 15.6, 19.6 + s), 3.4, 1.4, pelo, "cabeca")
        r, h = (2.6, 30.6) if longe(b, l) else (6.6 * l, 32.2)
        b.massa((r, 17, h + s), (3.1, 1.8, 3.1), pelo, f"orelha{l}", dt=-1)
        b.massa((r, 18.2, h - 0.4 + s), (1.7, 1.2, 1.7), c["focinho"], f"orelha{l}", dt=2)
    b.massa((0, 26.0, 21.6 + s), (4.2, 5.4, 3.6), c["focinho"], "focinho", pitch=-0.1)
    if p["boca"]:
        b.massa((0, 26.0, 18.6 + s), (3.2, 4.4, 1.0 + 1.6 * p["boca"]), BOCA, "boca", dt=1)
        for l in LADOS:
            b.px((1.5 * l, 30.0, 19.2 + s), OSSO, 0, folga=4)
    b.massa((0, 24.5 - p["boca"], 18.6 - 3.4 * p["boca"] + s), (3.4, 4.8, 1.8), pelo, "queixo", dt=1)
    b.massa((0, 30.8, 23.0 + s), (2.2, 1.4, 1.5), PRETO, "nariz")
    if b.frente():
        if not p["boca"]:
            b.linha([(0.5, 31.2, 20.6 + s), (0.5, 31.0, 19.4 + s)], PRETO, 2, folga=9)
            b.linha([(-2.5, 30, 18.8 + s), (2.5, 30, 18.8 + s)], PRETO, 2, folga=9)
        for l in LADOS:
            b.px((3.5 * l, 26.6, 27.0 + s), PRETO, 2, folga=9)
            b.px((3.5 * l, 26.6, 27.0 + s), c.get("olho", OLHO_AMAR) if p["apaga"] < 0.5 else pelo, 1, dx=0, dy=1, folga=9)
            b.px((4.5 * l, 26.6, 28.0 + s), pelo, 3, folga=9)
            b.px((2.5 * l, 26.6, 27.0 + s), pelo, 3, folga=9)
    else:
        b.linha([(-3.2, 29, 20.4 + s), (-4.2, 24.0, 20.0 + s)], PRETO, 2, folga=9)
        b.px((-6.6, 24.4, 26.4 + s), PRETO, 2, folga=9)
        b.px((-6.6, 24.4, 26.4 + s), c.get("olho", OLHO_AMAR) if p["apaga"] < 0.5 else pelo, 1, dx=1, folga=9)
        b.px((-6.6, 24.4, 27.4 + s), pelo, 3, folga=9)
        b.px((-6.6, 24.4, 27.4 + s), pelo, 3, dx=1, folga=9)
    b.move()


# ─── Lote 2 ──────────────────────────────────────────────────────────────────

PATAS = ((3.5, 11, 18, 12.5), (1.5, 2, 1, 18), (0, -6, -10, 17.5), (-1.5, -13, -21, 13))      # aranha: (z do quadril, z do joelho, z do pé, r do pé), da frente para trás


def aranha(b, p, c):
    """pes = 8 pés no chão do mundo (direita, esquerda, da frente para trás); cauda = o abdômen dobra para baixo do corpo;
    papo = ele incha; onda = vida (ovos piscando em turnos, o fio balança na fase); lingua = comprimento do fio (-1 recolhido); asa = o fio arrasta atrás."""
    corpo, perna_, s = c["corpo"], c["perna"], p["sobe"]
    g, morre, vida = c.get("abdome", 1.0) * (1 + p["papo"]), p["apaga"], p["onda"]
    b.solta()                                                                # o pé é do chão; só o quadril vai com o corpo
    for i in range(8):
        (z, zj, zp, rp), l = PATAS[i // 2], LADOS[i % 2]
        q, j, f = (np.array(v, float) for v in ((3 * l, z, 6.5), (rp * 0.68 * l, zj, 14.5), (rp * l, zp, 0.4)))
        quadril = b.no_tronco((3 * l, z, 6.5 + s))
        dobra = j - q - (f - q) * ((j - q) @ (f - q)) / ((f - q) @ (f - q))
        dobra = dobra + (np.array((9 * l, (7, 2, -3, -7)[i // 2], -4)) - dobra) * min(1, 1.6 * morre)       # morta, o joelho cai para o lado da barriga
        joelho, pisa = ik3(quadril, tuple(f + pe(p, i)), np.linalg.norm(j - q), np.linalg.norm(f - j), tuple(dobra))
        b.cadeia([tuple(quadril) + (1.5,), joelho + (1.25,), pisa + (0.6,)], perna_, f"perna{i}", liso=False,
                 marcas=[(lambda u, v: abs(u - 0.46) < 0.07, c["anel"], 1), (lambda u, v: abs(u - 0.8) < 0.05, c["anel"], 2)])
    b.move()
    ovos = [(math.cos(t) * math.cos(f), math.sin(t) * math.cos(f), math.sin(f)) for f, n, d in ((0.05, 7, 0.2), (0.72, 5, 0.6), (1.45, 1, 0), (-0.75, 5, 0.5)) for t in [d + k * math.tau / n for k in range(n)]]
    vivos = [(k * 0.37 + 0.1) % 1 >= morre for k in range(len(ovos))]        # morrendo, os ovos se apagam um a um
    pulsa = [(1 + 0.20 * vida * math.sin(math.tau * (p["fase"] + k * 0.37)) + 0.22 * p["luz"]) * (1 if o[2] > 0 else min(1, max(0, p["cauda"]))) for k, o in enumerate(ovos)]    # os de baixo só aparecem quando o abdômen dobra

    def perto(t, x=0.0, y=0.0, vivo=True):                                   # x, y: passo na tela, para o filhote enrolado ficar fora do centro
        dr, dz = (-x, 0) if b.frente() else (0, -x)
        return lambda r, z, h: sum(((r - a - dr) ** 2 + (z - d - dz) ** 2 + (h - e - y) ** 2 < (t * m) ** 2).astype(int) for (a, d, e), m, v in zip(ovos, pulsa, vivos) if v == vivo) > 0
    pino = (0, -3, 8 + s)
    b.move(pitch=p["cauda"], eixo=pino)
    seda = tons(SEDA, MORTO, 0.55 * morre) if morre else SEDA
    b.massa((0, -12.5, 13.5 + s), (10.4 * g, 11.6 * g, 9.8 * g), seda, "abdome", pitch=-0.12,
            marcas=[(perto(0.27), L_OVO, 1), (perto(0.17, -0.07, 0.09), L_OVO, 0), (perto(0.10, 0.12, -0.10), corpo, 3)] + ([(perto(0.24, vivo=False), corpo, 2)] if morre else []))
    bico = (0, -12.5 - 11.0 * g, 12.6 + s)                                   # a fiandeira: de onde sai o fio (o jogo prende o fio do especial aqui)
    x, y, _ = b.tela(bico)
    b.fio = (x * (-1 if b.espelha else 1), y)
    if p["luz"] > 0.3:
        b.massa(bico, (2.6 * p["luz"],) * 3, L_OVO, "gota")
    raiz = b.G @ np.array((0, -23, 13 + s)) + b.g if not b.frente() else b.G @ np.array((-8, -18, 13 + s)) + b.g
    b.solta()
    raiz = b.G.T @ (raiz - b.g)                                              # o fio nasce no abdômen e o resto cai no chão
    if p["lingua"] > -1 and morre < 0.6:
        fio = [(-8, -18, 13 + s), (-13, -23, 10 + s), (-18, -25, 4.5), (-21, -28, 0.5), (-25, -29, 0.3)] if b.frente() else [(0, -23, 13 + s), (0, -28, 9 + s), (0, -31, 3), (0, -35, 0.5), (0, -40, 0.3)]
        if b.frente():                                                       # parada ou andando, ele fica atrás e do mesmo lado; o passo só o estica
            fio = [tuple(x + (y - x) * p["asa"] for x, y in zip(q, v)) for q, v in zip(fio, ((-7, -19, 13 + s), (-12, -25, 10 + s), (-16, -31, 4.5), (-20, -36, 0.5), (-22, -42, 0.3)))]
        anda, fio = raiz - np.array(fio[0], float), [np.array(q, float) for q in fio]
        fio = [q + anda * (1, 1, (1, 0.6, 0.15, 0, 0)[k]) for k, q in enumerate(fio)]
        for k in range(1, 5):                                                # cada pedaço atrasa em relação ao de antes
            v = vida * (0, 0.8, 2.0, 3.0, 3.8)[k] * math.sin(math.tau * (p["fase"] - k * 0.24))
            fio[k] = fio[0] + (fio[k] - fio[0]) * (1 + p["lingua"] * k / 4) + ((0, v, 0) if b.frente() else (v, 0, 0)) + (0, 0, abs(v) * 0.4 + max(0, p["lingua"]) * k * 0.9)
        b.linha([tuple(q) for q in fio], L_OVO, 1, folga=14, inteira=True)
    b.move()
    b.massa((0, 3, 7.4 + s), (5.6, 6.6, 4.8), corpo, "torax")
    b.massa((0, 7.6, 7.0 + s), (4.4, 4.0, 4.0), corpo, "torax")
    ab = p["boca"]
    for l in LADOS:
        b.osso((1.9 * l, 9.0, 5.6 + s), ((1.9 + ab * 0.9) * l, 12.6 + ab, 4.4 + s), 1.9, 1.6, corpo, "torax")
        b.osso(((1.6 + ab * 0.9) * l, 12.6 + ab, 4.0 + s), ((1.2 + ab * 1.3) * l, 13.0 + ab * 2.4, 1.0 + s - ab * 0.4), 1.0 + ab * 0.15, 0.4, OSSO, f"presa{l}")
    olho = (CASCO[1], CASCO[2]) if morre > 0.8 else c["olho"]
    if b.frente():
        b.desenho((0, 10.6, 9.4 + s), ("a.b..b.a", ".bB..Bb.", ".bb..bb."), {"a": (olho, 1), "b": (olho, 1), "B": (olho, 0)}, folga=9)
    elif not b.costas:
        b.desenho((-3.6, 9.4, 8.8 + s), (".a.a.", ".Bb.b", ".bb.b"), {"a": (olho, 1), "b": (olho, 1), "B": (olho, 0)}, folga=9)
    b.move(pitch=p["cauda"], eixo=pino)
    for r, z, h, dr, dz, dh, e in c.get("cristais", ()):
        b.osso((r, z, h + s), (r + dr, z + dz, h + dh + s), e, 0.4, c["marca"], f"cristal{r}{z}")
    b.move()


def morcego(b, p, c):
    """asa = altura da batida (-1 embaixo, 1 em cima); ponta = a mão da asa atrasa em relação ao braço; dobra = o punho fecha; varre = a asa vai para
    a frente (+) ou para trás; chato = morta, ela se abre no chão. cauda = o rastro deita para trás; onda = a fumaça ferve na `fase`; fumo = quanto do corpo já é nuvem (papo = tamanho dela,
    lingua = o quanto ela se estica no caminho)."""
    pelo, couro, h = c["pelo"], c["couro"], 19 + p["sobe"]
    a, f, vivo = p["asa"], p["fumo"], 1 - p["apaga"]
    ferve = lambda i, k=0.24: 1 + k * p["onda"] * math.sin(math.tau * (p["fase"] + i * 0.29))
    nuvem = lambda q, e, m, i=0: b.massa(q, (e, e, e * 0.9), FUMO, m) if e > 0.45 else None
    corpo = 1 - f                                                            # o corpo encolhe para dentro da nuvem
    if f < 0.75:
        b.massa((0, 0, h), (4.4 * corpo ** 0.4, 3.8 * corpo ** 0.4, 5.6 * corpo ** 0.4), pelo, marcas=[(lambda r, z, k: (z > 0.45) & (abs(r) < 0.6), c["peito"], None)])
        for l in LADOS:
            def P(r, z, k):
                u, t = max(r - 3, 0) * (1 - 0.6 * f), min(1, max(0, (r - 9) / 10.5))
                u *= 1 - 0.13 * max(0, abs(a) - 1) - 0.55 * p["dobra"] * (0.35 + 0.65 * t)
                return ((min(r, 3) + u) * l, z * (1 - p["chato"]) + p["chato"] * k * (0.55 if b.vista in ("down", "down_left") else -0.55) + p["varre"] * u * 0.55, h + k * (1 - 0.3 * p["dobra"] * t) + a * (r - 3) * 0.45 + t * (8 * p["ponta"] - 4 * p["dobra"]))
            punho, ponta = P(9.0, -2.5, 9.0), P(19.5, -10, 7.5)
            dedos = [ponta, P(16.0, -13, -2.5), P(9.8, -12, -6.5)]
            fundo = [ponta, P(16.6, -11, 2.2), dedos[1], P(12.2, -11.5, -1.6), dedos[2], P(6.0, -8, -2.8), P(2.6, -3, -4.5)]
            b.plano([P(2.6, 0, 3.0), punho] + fundo, couro, 1, f"asa{l}")
            b.plano([punho, P(14.0, -6, 9.6), ponta, dedos[1]], couro, 2 if l < 0 else 1, f"asa{l}", b=0.1)
            for d in dedos[1:]:
                b.linha([punho, d], couro, 3, folga=4)
            b.cadeia([P(2.6, 0, 3.4) + (1.3,), punho + (1.0,), P(14.5, -6.5, 9.8) + (0.8,), ponta + (0.5,)], pelo, f"braco{l}")
            for i, (r, z, k, e) in enumerate(((18.5, -11, 3.5, 2.4), (16.8, -12.5, -1.0, 2.9), (13.0, -12, -3.2, 2.6), (10.0, -12, -6.4, 3.0), (6.2, -8.5, -4.6, 2.6),          # a beira da asa ferve
                                              (21.6, -12, 0.4, 1.7), (18.8, -14, -5.0, 1.8), (13.6, -13.5, -8.0, 1.9), (22.6, -13, -4.0, 0.9), (16.0, -15, -10.5, 1.0))):
                nuvem(P(r, z, k), e * vivo * ferve(i), f"fumo{l}")
    # do peito para baixo já é fumaça, afinando para trás
    for i, (r, z, k, e) in enumerate(((0, -0.5, -4.5, 4.6), (-1.4, -2.5, -9.0, 3.7), (1.4, -5.0, -13.0, 2.8), (-1.2, -8.0, -16.6, 2.0), (1.2, -11.5, -19.6, 1.4), (-0.6, -14.5, -22.4, 0.9))):
        v, d = p["onda"] * i * 0.55 * math.sin(math.tau * (p["fase"] - i * 0.17)), p["cauda"]
        nuvem((r + v, z + (k * 0.95 + 1 - z) * d, h + k * (1 - 0.72 * d) + (0 if b.ponta() else v * 0.5 * d)), e * vivo * ferve(i, 0.12) * (1 - f), "rastro")
    if f:                                                                    # a nuvem: bolas que rolam, a da frente leva os olhos
        g, b.macio["nuvem"] = p["papo"], 1.0
        nuvem((0, 2.0 * g, h + 2 * g), 4.6 * g * f, "nuvem")
        for i in range(17):
            t, y = i * 2.4 + p["fase"] * 1.6, 1 - 2 * (i + 0.5) / 17
            rr = math.sqrt(1 - y * y) * (8.5 + i * 5 % 4) * g
            q = (math.cos(t) * rr, math.sin(t) * rr * (1 + 0.4 * p["lingua"]) - p["lingua"] * (3 + i % 5 * 5.0), h + 1 + y * 8.0 * g * (1 - 0.35 * p["lingua"]))
            nuvem(q, (4.7 - 0.7 * (i % 4) - 0.42 * p["lingua"] * (i % 5)) * g * f * ferve(i, 0.16), "nuvem")
    if f >= 0.75:
        if p["luz"] > 0 and not b.costas:                                    # os olhos são a última coisa a sumir
            q, x = b.face((0, 2 * p["papo"], h + 2 * p["papo"]), 4.0 * p["papo"], 0 if b.frente() else -1.5), 3 if b.frente() else 2
            for dx in (-x, x - 1 if b.frente() else x - 2):
                b.px(q, c["olho"], 0, dx=dx, folga=30)
                b.px(q, c["olho"], 1, dx=dx + (1 if dx < 0 else -1), dy=0, folga=30)
        return
    b.move(*p["cab"], eixo=(0, 1.5, h + 4))
    ab, olho, arde = p["boca"], c["olho"] if p["apaga"] < 0.8 else (CASCO[1], CASCO[2]), p["luz"] > 0.6
    b.massa((0, 2.2, h + 7.2), (4.8, 4.4, 4.4), pelo, "cabeca")
    for l in LADOS:
        b.plano([(0.6 * l, 2.4, h + 9.5), (5.4 * l, 2.0, h + 7.6), (6.6 * l, 1.0 - 5 * p["ouvido"], h + 16.6 - 4 * p["ouvido"])], pelo, 0 if l > 0 else 1, f"orelha{l}", b=0.5)
        b.plano([(2.2 * l, 2.8, h + 10.4), (4.2 * l, 2.4, h + 9.6), (5.6 * l, 1.4 - 5 * p["ouvido"], h + 14.6 - 4 * p["ouvido"])], c["peito"], 2, f"orelha{l}", b=1.2)
    if b.frente():
        cara = ("eE..Ee", "EEnnEE" if arde else "e.nn.e") + (("......", ".t..t.", ".t..t.") if ab < 0.35 else (".tbbt.", ".tBBt.", ".bBBb.", "..bb.."))
        b.desenho((0, 6.4, h + 7.6 - (0.5 if ab >= 0.35 else 0)), cara, {"e": (olho, 1), "E": (olho, 0), "n": (PRETO, 1), "t": (OSSO, 0), "b": (BOCA, 2), "B": (BOCA, 0)}, folga=9)
        if ab < 0.35:
            b.linha([(-2.5, 6, h + 5.4), (2.5, 6, h + 5.4)], BOCA, 2, folga=9)
    elif not b.costas or not b.ponta():
        b.osso((0, 5.0, h + 6.2), (0, 7.4, h + 5.8), 2.4, 1.5, c["peito"], "focinho")
        if ab >= 0.35:
            b.osso((0, 4.0, h + 4.4), (0, 6.6, h + 4.2 - 1.6 * ab), 1.6, 1.0, BOCA, "goela")
            b.osso((0, 3.5, h + 3.4), (0, 7.0, h + 3.4 - 3.2 * ab), 1.5, 0.9, pelo, "queixo")
        b.px((0, 9.0, h + 6.6), PRETO, 2, folga=9)
        b.desenho(b.adiante((-3.0, 5.0, h + 8.2), 28 if b.costas and p["apaga"] < 0.8 else 0), ("EEe", "EE.") if arde else ("Ee", "e."), {"e": (olho, 1), "E": (olho, 0)}, folga=9)
        b.px((-1.0, 7.0, h + 3.8), OSSO, 0, folga=9)
        b.px((-1.0, 7.0, h + 2.8), OSSO, 0, folga=9)
    b.move()


def caranguejo(b, p, c):
    """pes = 6 pés (direita, esquerda, da frente para trás). garra = (r para fora, z, h, pitch) das duas pinças, pinca = o mesmo só da grande.
    fecha = recolhe-se debaixo do casco; racha = as pedras se soltam com a runa por dentro; ruina = as de cima já caíram (morte)."""
    casco, s, fecha, magia = c["casco"], p["sobe"] - 8.0 * p["fecha"], p["fecha"], not c.get("comum")
    i = 0
    b.solta()
    for z, zj, zp, rp in ((4, 7, 10, 18), (1, 0, 0, 22), (-3, -7, -9, 21)):
        for l in LADOS:
            f = soma((rp * l * (1 - 0.52 * fecha), zp * (1 - 0.45 * fecha), 0.4), pe(p, i))
            q, m = np.array(b.no_tronco((8 * l, z, 6 + s))), pe(p, i)
            j = np.array((rp * 0.78 * l * (1 - 0.45 * fecha), zj * (1 - 0.4 * fecha), 9.5 + s * 0.8)) + (q - (8 * l, z, 6 + s)) * 0.6 + np.array(m, float) * (0.55, 0.55, 0.8)
            # morto: esparramadas no chão; o comum, de costas, fecha-as em cima da barriga
            j, f = larga(p, (j, (13.5 * l, zj * 1.2, 2.4) if magia else (15.0 * l, zj, 4.5)), (f, ((20.5 + abs(z - 1) * 0.2) * l, zj * 1.9, 0.5) if magia else (6.0 * l, zj * 0.6, 0.0)))
            b.cadeia([tuple(q) + (1.9,), tuple(j) + (1.6,), f + (0.6,)], casco, f"perna{i}", liso=False, dt=1)
            i += 1
    b.move()
    pintas = lambda r, z, h: ((r / 0.13) ** 2 + ((z + 0.05) / 0.13) ** 2 < 1) | (((abs(r) - 0.45) / 0.12) ** 2 + ((z - 0.05) / 0.15) ** 2 < 1) \
        | (((abs(r) - 0.28) / 0.10) ** 2 + ((z + 0.55) / 0.12) ** 2 < 1)
    b.massa((0, -1.5 * fecha, 6.5 + s + 7 * fecha), (11.0 - 2 * fecha, 8.6 - 1.5 * fecha, 4.6), c["ventre"], "ventre")
    if magia:                                                                # um pedaço de parede no lugar do casco
        x, treme = p["racha"], 1.3 * p["luz"] * math.sin(math.tau * 3 * p["fase"])
        cai, junta = p["ruina"], (L_RUNA, 0) if p["luz"] > 0.75 or x > 0.2 else (RUINA, 3)
        if x > 0.15:                                                         # a runa por dentro, à vista nas frestas
            b.massa((0, -3, 17 + s + 3 * x), (9.5, 7.0, 4.0 + 5 * x), L_RUNA, "miolo", b=-2)
        base = b.bloco((treme, -2.5, 14.0 + s + 1.2 * x), (12.0, 8.5, 5.6), RUINA, "pedra", roll=0.10 * (1 - fecha), b=1)
        T = lambda q, fim: tuple(u + (v - u) * cai for u, v in zip(q, fim))  # morta, as pedras de cima escorregam para o chão
        topo = b.bloco(T((-3.6 - 2.5 * x - treme, -4.0, 22.5 + s + 8.0 * x), (-21.5, 9.0, 4.4)), (6.8, 6.0, 4.2), RUINA, "pedra", yaw=0.12 + 0.35 * x + 0.75 * cai, roll=0.10 - 0.30 * x - 1.5 * cai, b=1)
        b.bloco(T((8.0 + 5.0 * x, -5.0, 20.8 + s + 6.5 * x + treme), (18.5, 7.5, 2.6)), (2.8, 3.6, 2.4), RUINA, "pedra", yaw=-0.3 - 0.6 * x, roll=0.25 + 0.7 * x + 1.3 * cai, b=1)
        for P, us in ((base, (-0.45, 0.42)), (topo, (0.15,))):               # juntas das pedras
            b.linha([P(-1, 1, 0.0), P(1, 1, 0.0)], *junta, folga=4)
            b.linha([P(-1, -1, 0.0), P(-1, 1, 0.0)], *junta, folga=4)
            for k, u in enumerate(us):
                b.linha([P(u, 1, 0.0), P(u, 1, 1 if k % 2 else -1)], *junta, folga=4)
                b.linha([P(-1, u, 0.0), P(-1, u, 1 if k % 2 else -1)], *junta, folga=4)
        for q, e in ((base(0.8, 0.9, 1), 2.2), (base(0.55, 0.95, 0.95), 1.7), (topo(-0.8, 0.7, 1), 2.0), (topo(-0.95, 0.2, 0.9), 1.6), (base(-1, -0.6, 0.8), 1.8)):
            b.massa(q, (e, e, e * 0.7), MUSGO, "musgo", b=1)
        runa = ("..R..", ".R.R.", "R.R.R", "..R..", ".RRR.", "..R..")
        acesa = ("...R...", "..RRR..", ".RR.RR.", "RR.R.RR", "...R...", ".RRRRR.", "...R...") if p["luz"] > 0.4 else runa
        b.desenho(base(-0.02, 1, 0.16) if b.frente() else base(-1, 0.02, 0.16), acesa if p["apaga"] < 0.6 else runa, {"R": (L_RUNA, 0) if p["apaga"] < 0.6 else (RUINA, 3)}, folga=9)
    else:
        b.massa((0, -1, 9.2 + s), (12.8, 9.4, 5.0), casco, marcas=[(lambda r, z, h: (h > 0.3) & pintas(r, z, h), c["pinta"], None), (lambda r, z, h: h < -0.12, None, 3)])
    for l in LADOS:                                                          # serrilha da beira
        if fecha < 0.6:
            for r, z in ((12.0, 2.0), (10.2, 5.4)):
                b.osso((r * l, z, 9 + s), ((r + 2.0) * l, z + 1.6, 9.6 + s), 1.6, 0.5, casco, "beira")
            o, mole = np.array((3.4 * l, 6, 11 + s)), p["apaga"]             # o olho murcha quando ele morre e entra no casco quando se fecha
            olho = o + (np.array((4.2 * l, 7.8, 21.4 + s)) - o) * (1 - 1.2 * fecha) * (1 - 0.35 * mole) + (mole * 2.5 * l + p["olhos"][0], mole * 2 + p["olhos"][1], -3 * mole)
            b.osso(tuple(o), tuple(olho - (0, 0.4, 1.4)), 1.3, 1.1, casco, f"talo{l}", dt=1)
            b.massa(tuple(olho), (1.9, 1.9, 2.0), PRETO, f"olho{l}")
            if mole < 0.8:
                b.px((olho[0] - 0.7, olho[1] + 1.8, olho[2] + 1.2), OSSO, 0, folga=6)
        e = 1.25 if l > 0 else 0.85                                          # uma pinça maior que a outra
        dr, dz, dh = (0, 0, 0) if b.frente() else (-6, 6, -4) if l > 0 else (3, 3, -4)      # de lado as duas vão para a frente
        g = np.array(p["garra"][:4], float) * (l, 1, 1, 1) + (np.array(p["pinca"][:4], float) if l > 0 else 0)
        abre, g = g[3], g[:3]
        punho = np.array((17.0 * l + dr, 10 + dz, 14 + dh + s)) + g
        b.move(*p["cab"])
        b.cadeia([(9 * l, 5, 8 + s, 2.0), tuple(np.array((17.0 * l + dr, 8.0 + dz * 0.8, 10.0 + dh * 0.5 + s)) + g * 0.55) + (2.0,), tuple(punho) + (1.8,)], casco, f"braco{l}", liso=False, dt=1)
        q = (p["cab"][0] + dr + g[0], p["cab"][1] + dz + g[1], p["cab"][2] + 6.5 + dh + s + g[2])
        b.move(*q, pitch=abre, eixo=(17.0 * l, 10, 9))
        if p["morto"] and not magia:                                         # de costas, a pinça cai aberta para o lado
            b.junta((17.0 * l, 10, 9), 0.0, 0.0, 1.35 * l * p["morto"])
        b.massa((18.0 * l, 11.0, 13.0), (4.0 * e, 3.4 * e, 4.4 * e), casco, f"pinca{l}")
        ab = p["boca"] * 1.5
        b.cadeia([(19.6 * l, 12.5, 15.5, 2.8 * e), (19.4 * l + ab * l, 13, 20.6, 2.1 * e), (16.0 * l + ab * l, 13.6, 24.6, 0.6)], casco, f"pinca{l}",
                 marcas=[(lambda u, v: u > 0.76, OSSO, 1)])
        b.cadeia([(15.4 * l, 13.0, 15.0, 2.0 * e), (13.2 * l - ab * 0.4 * l, 13.6, 18.4, 1.4 * e), (13.8 * l - ab * 0.7 * l, 14, 21.6, 0.5)], casco, f"dedo{l}",
                 marcas=[(lambda u, v: u > 0.70, OSSO, 1)])
        b.move()
    if b.frente() and fecha < 0.5:
        b.linha([(-2.5, 9, 6.6 + s), (2.5, 9, 6.6 + s)], BOCA, 1, folga=9)
        b.linha([(-1.5, 9, 5.6 + s), (1.5, 9, 5.6 + s)], BOCA, 2, folga=9)
    for r, z, h, dr, dz, dh, e in c.get("coral", ()):
        b.osso((r, z, h + s), (r + dr, z + dz, h + dh + s), e, e * 0.7, c["pinta"], f"coral{r}")
        b.osso((r + dr * 0.5, z + dz * 0.5, h + dh * 0.5 + s), (r + dr * 0.5 + (2.6 if r < 1 else -2.6), z, h + dh * 0.95 + s), e * 0.7, e * 0.6, c["pinta"], f"coral{r}")


def jacare(b, p, c):
    """pes = 4 pés (direita, esquerda; frente, trás). cauda = para que lado o rabo dobra, cauda_h = o quanto ele levanta; onda = o corpo serpenteia na `fase`.
    boca = graus de verdade na dobradiça (1 = escancarada). mato = o que cresce no dorso balança; crava = as raízes do flanco entram no chão."""
    couro, s, q, w = c["couro"], p["sobe"], p["cauda"], p["onda"]
    escama = lambda r, z, h: (h > 0.1) & (((z * 5.0) % 1.0) < 0.42) & (((abs(r) * 3.4 + 0.42) % 1.0) < 0.6) & (abs(r) < 0.8)
    viva = 1 - p["apaga"]
    verde, casca = (tons(MUSGO, ((132, 112, 82), (102, 84, 68), (76, 60, 58), (54, 42, 48)), 0.75 * p["apaga"]), tons(RAIZ, MORTO, 0.35 * p["apaga"])) if p["apaga"] else (MUSGO, RAIZ)
    sai = lambda k: w * math.sin(math.tau * (p["fase"] - k))                 # a onda corre da cabeça para a ponta do rabo
    i = 0
    b.solta()
    alto = max(0.0, p["tronco"][5] + s)                                      # erguido, o joelho sobe e entra para baixo do corpo
    for z, zc, zp in ((7, 7, 11), (-9, -10, -7)):
        for l in LADOS:
            m = np.array(pe(p, i), float)
            f = soma((12.5 * l, zp, 0.8), m)
            k = np.array((6.5 * l, zc, 3.4) if longe(b, l) else (11 * l, zc, 5.0))
            h = np.array((4 * l, z, 5 + s))
            quadril = np.array(b.no_tronco(tuple(h)))
            k = k + (quadril - (4 * l, z, 5)) * 0.62 + m * (0.5, 0.5, 0.75) - (0.18 * alto * l, 0, 0)
            tras = 0 if z > 0 else 1                                         # morto: as patas escorregam para fora e ficam deitadas ao longo do corpo
            k, f = larga(p, (tuple(k), ((11.5 * l, 4 + 2 * l, 2.0), (11.0 * l, -13, 2.0))[tras]), (f, ((15.5 * l, -3 + 5 * l, 0.8), (14.5 * l, -20 + 2 * l, 0.8))[tras]))
            b.cadeia([tuple(quadril) + (3.0,), tuple(k) + (2.5,), f + (1.8,)], couro, f"perna{i}", liso=False)
            for a in np.array((-0.4, 0.3, 1.0)) + 1.6 * p["morto"]:
                b.osso(f, (f[0] + math.sin(a) * 3.8 * l, f[1] + math.cos(a) * 3.8, max(0.6, f[2] - 0.4)), 1.1, 0.6, couro, f"perna{i}")
            i += 1
    b.move()
    ergue = p["cauda_h"]
    rabo = [(0, -13, 5.4 + s, 5.2), (1.5 + q * 0.5, -21, 4.4 + s * 0.8, 4.0), (-1 + q, -29, 3.4 + s * 0.5, 2.8), (-5 + q * 2, -36, 2.4 + s * 0.3, 1.7), (-10 + q * 2.5, -40, 1.6 + s * 0.2, 0.7)]
    R = [(r + sai(0.10 + 0.13 * k) * (0, 1.6, 3.4, 5.4, 7.0)[k], z, h + ergue * (0, 0.8, 2.6, 5.0, 7.0)[k], e) for k, (r, z, h, e) in enumerate(rabo)]
    b.cadeia(R, couro)
    b.massa((0, -3, 5.4 + s), (9.0, 14.5, 5.2), couro, yaw=0.030 * sai(0.05), marcas=[(escama, None, 3), (lambda r, z, h: h < -0.25, c["ventre"], None)])
    if not c.get("comum"):
        for r, z, h, x, y, e in ((0, -2, 10, 8.6, 9.5, 5.0), (-1.5, -10, 9.6, 7.0, 6.0, 4.2), (2, 5, 9.4, 6.5, 5.5, 4.0), (0, -18, 7.4, 4.6, 5.5, 3.2)):
            b.massa((r, z, h + s), (x, y, e), verde, "musgo")
        g, v = p["crava"], p["mato"]
        chao_ = lambda q: tuple(b.G.T @ (np.array(b.mundo[0] @ np.array(q, float) + b.mundo[1]) - b.g))      # um ponto do chão do bicho, nos eixos do tronco
        for l in LADOS:                                                      # raízes que abraçam o corpo e pegam no chão
            for z, dz in ((4.5, 3), (-8.0, -3.5)):
                ponta = np.array((13.8 * l, z + dz * 1.0, 0.6)) + (g * 5 * l, g * dz * 0.8, 0)
                pega = max(0.0, 1 - alto / 3) if g < 0.1 else 1.0            # de pé, a ponta solta do chão e fica pendurada
                ponta = np.array(chao_(ponta)) * pega + (ponta + (-1.5 * l, 0, s)) * (1 - pega)
                ponta = ponta + (np.array((8.6 * l, z + dz * 1.2, 4.6 + s)) - ponta) * p["morto"]       # murcha, a raiz solta do chão e gruda no flanco
                b.cadeia([(1.5 * l, z, 13.6 + s, 1.3), (6.0 * l, z + dz * 1.1, 12.6 + s, 1.2), (9.8 * l + g * l - 1.4 * l * p["morto"], z - dz * 0.3, 8.0 + s + 2 * g, 1.0 + 0.3 * g), (11.2 * l + 2.5 * g * l - 2.4 * l * p["morto"], z + dz * 1.3, 4.0 + s + g + 1.6 * p["morto"], 0.9 + 0.4 * g), tuple(ponta) + (0.6 + 0.5 * g,)], casca, f"raiz{l}{z}")
        murcha = 1 - 0.55 * p["apaga"] - 0.12 * p["morto"]
        for r, z, h, t, dr, dz in ((-2, -5, 13, 14, -2.5, 2), (1.5, -7.5, 13, 18, 1.5, -3), (-3.5, -10, 12, 11, -3, -5)):       # taboa
            x, y, t = dr + v * t * 0.10 * math.sin(math.tau * (p["fase"] + r * 0.05)) + 5 * p["apaga"] * (1 if r > 0 else -1), dz - p["vento"] * t * 0.45, t * murcha
            b.cadeia([(r, z, h + s, 0.8), (r + x * 0.4, z + y * 0.4, h + t * 0.6 + s, 0.7), (r + x, z + y, h + t + s, 0.5)], verde, f"talo{r}")
            b.osso((r + x * 0.8, z + y * 0.8, h + t * 0.72 + s), (r + x * 0.95, z + y * 0.95, h + t * 0.92 + s), 1.2, 1.1, casca, f"taboa{r}")
        for r, z, h, dr, dz, dh in ((-5, 2, 13, -6, 3, 4), (5, 1, 13, 6, 3, 4), (-4.5, -13, 11, -5.5, -3, 4), (4.5, -13, 11, 5.5, -3, 4), (0, 8, 12.5, 1, 5, 5)):   # folhas
            dh = dh * (1 - 1.3 * p["apaga"]) + v * 1.2 * math.sin(math.tau * (p["fase"] + z * 0.06))
            b.plano([(r - 1.2, z, h + s), (r + dr * 0.5 - 1.0, z + dz * 0.5, h + dh + 1.2 + s), (r + dr, z + dz, h + dh * 0.7 + s), (r + dr * 0.5 + 1.2, z + dz * 0.5 + 1, h + dh * 0.6 + s)], verde, 0 if r <= 0 else 1, f"folha{r}{z}")
        for r, z, h in ((-6.4, -6, 12.4), (-5.2, -3.4, 13.2), (3.4, 4.5, 13.6)):                                              # cogumelos acesos
            e = 1.5 + 1.0 * p["luz"]
            b.osso((r, z, h - 1 + s), (r, z, h + 1.6 + s), 0.7, 0.6, OSSO, f"cogu{r}")
            b.massa((r, z, h + 2.6 + s), (e, e, 1.0 + 0.6 * p["luz"]), L_OVO if viva > 0.45 else MORTO, f"cogu{r}")
    for k, (z, r, h) in enumerate(((-14, 0.4, 10.2), (-18, 1.0, 9.2), (-22, 1.2, 8.0), (-26, 0.3, 6.8), (-30, -1.6, 5.4))):
        u = (-z - 13) / 8
        j = min(3, int(u))
        x = sum((R[n][0] - rabo[n][0]) * m for n, m in ((j, 1 - (u - j)), (j + 1, u - j)))
        d = sum((R[n][2] - (5.4, 4.4, 3.4, 2.4, 1.6)[n]) * m for n, m in ((j, 1 - (u - j)), (j + 1, u - j)))
        b.osso((r + q * 0.5 + x, z, h - 1 + d), (r + q * 0.5 + x, z - 2.4, h + 2.0 + d), 1.5, 0.5, couro, "crista", dt=1)
    b.move(*p["cab"], eixo=(0, 6, 5))
    ab, dobra = p["boca"], (0, 13, 5 + s)                                    # a dobradiça da boca, atrás dos olhos
    b.massa((0, 10.5, 6.0 + s), (7.0, 6.5, 4.8), couro, "cabeca")
    antes = b.junta(dobra, -0.32 * ab)
    b.massa((0, 21, 3.0 + s), (4.6, 9.4, 1.9), c["ventre"], "queixo")
    if ab > 0.15:
        b.massa((0, 20.5, 4.4 + s), (3.8, 8.2, 1.0), BOCA, "goela", dt=-1)
        for l in LADOS:
            for z, r in ((28.5, 3.0), (25.0, 4.0), (21.5, 4.4), (18.5, 4.5)):
                b.osso((r * l, z, 4.0 + s), (r * l, z, 6.2 + s), 0.75, 0.3, OSSO, f"dentes{l}")
    b.G, b.g = antes
    b.junta(dobra, 0.42 * ab)
    b.massa((0, 16, 6.0 + s), (5.6, 6.0, 3.6), couro, "cabeca")
    b.massa((0, 22, 5.6 + s), (4.2, 8.6, 2.5), couro, "cabeca", pitch=0.04)
    b.massa((0, 28.6, 6.2 + s), (3.5, 2.6, 2.4), couro, "cabeca")
    if ab > 0.15:
        b.massa((0, 20.5, 3.8 + s), (4.0, 8.4, 1.5), BOCA, "ceu")
    fechado = c["olho"] if p["apaga"] < 0.8 else (CASCO[1], CASCO[2], CASCO[2])
    for l in LADOS:
        b.massa((3.9 * l, 14, 10.0 + s), (2.3, 2.6, 2.4), couro, f"olho{l}")
        b.px((1.5 * l, 29.0, 8.8 + s), PRETO, 2, folga=6)
        for z, r in ((29.5, 3.3), (26.5, 4.3), (23.5, 4.5), (20.5, 4.9)):
            if ab > 0.15:
                b.osso((r * l * 0.92, z, 4.4 + s), (r * l * 0.92, z, 2.0 + s), 0.75, 0.3, OSSO, f"dentes{l}")
            elif l < 0 or b.frente():
                b.px((r * l, z, 4.2 + s), OSSO, 0, folga=6)
                b.px((r * l, z, 3.2 + s), OSSO, 1, folga=6)
        if b.frente():
            b.px((3.5 * l, 16.4, 11.0 + s), fechado, 0, folga=6)
            b.px((3.5 * l, 16.4, 10.0 + s), fechado, 1, folga=6)
            b.px((3.5 * l + l, 16.4, 11.0 + s), fechado, 1, folga=6)
    if not b.frente():
        b.px((-5.6, 15.4, 10.6 + s), fechado, 0, folga=6)
        b.px((-5.6, 15.4, 10.6 + s), PRETO, 2, dx=1, folga=6)
    b.move()


def besouro(b, p, c):
    """pes = 6 pés (direita, esquerda, da frente para trás). racha = a couraça abre em duas tampas e mostra a fornalha; luz = ela acesa (fenda, grades e
    chaminés); apaga = esfria até virar ferro velho; boca = mandíbulas."""
    ferro, s, x, luz, frio = c["ferro"], p["sobe"], p["racha"], p["luz"], p["apaga"]
    brasa = L_BRASA if frio < 0.45 else L_FOGO if frio < 0.70 else ((150, 70, 50), (112, 52, 46), (76, 40, 44)) if frio < 0.90 else (CASCO[1], CASCO[2], CASCO[3])
    i, lado = 0, min(1.0, abs(p["mundo"][1]))                                 # lado = o quanto ele está tombado
    b.solta()
    for z, zj, zp in ((7, 11, 14), (0, 0, -1), (-7, -12, -16)):
        for l in LADOS:
            m = np.array(pe(p, i), float)
            f = soma((15.5 * l, zp, 0.6), m)
            q = np.array(b.no_tronco((6 * l, z, 6 + s)))
            j = np.array((13.5 * l, zj, 8.0 + s)) + (q - (6 * l, z, 6 + s)) * 0.55 + m * (0.5, 0.5, 0.8)
            j, f = larga(p, (j, (14.5 * l - 2.5 * lado * l, zj * 0.8, 2.6 - 1.6 * lado)), (f, (7.5 * l - 3.5 * lado * l, zj * 0.5, 0.6 - 5.6 * lado)))     # morto: dobradas para dentro
            b.cadeia([tuple(q) + (2.3,), tuple(j) + (1.9,), f + (0.9,)], PRETO, f"perna{i}", liso=False)
            b.osso(f, (f[0] + 1.6 * l, f[1] + 2.4, f[2] - 0.2), 1.1, 0.6, PRETO, f"perna{i}")
            i += 1
    b.move()
    fenda = lambda r, z, h: (abs(r) < 0.04 + (0.08 + 0.09 * luz + 0.55 * x) * (0.75 - z).clip(0, 1)) & (h > 0) & (z < 0.80)
    grade = lambda r, z, h: (abs(r) > 0.62) & (h > 0.12) & (h < 0.56) & (((z * 2.0 + 0.3) % 1.0) < 0.34 + 0.16 * luz) & (abs(z) < 0.72)
    sulco = lambda r, z, h: (abs(abs(r) - 0.5) < 0.05) & (h > 0.1) & (z < 0.62) & (z > -0.75)
    beira = lambda r, z, h: (h < 0.02) & (h > -0.22)
    barriga = (lambda r, z, h: h <= -0.22, PRETO, None)
    if x < 0.34:
        b.massa((0, -5.5, 8.6 + s), (11.4, 12.6, 8.6), ferro, marcas=[(sulco, *c["sulco"]), (grade, brasa, None), (fenda, brasa, None), (beira, c["filete"], None), barriga])
    else:                                                                    # as tampas giram no ombro, para fora e para cima
        b.massa((0, -6.0, 7.6 + s), (9.2, 11.6, 7.0), brasa, "fornalha", marcas=[(lambda r, z, h: h <= -0.05, PRETO, 2), (lambda r, z, h: (((z * 2.4 + 0.2) % 1.0) < 0.22) & (h > -0.05), PRETO, 1)])
        for l in LADOS:
            antes = b.junta((2.0 * l, 4.5, 11 + s), -0.30 * x, -0.34 * x * l, 0.30 * x * l)
            b.massa((3.6 * l, -5.5, 8.8 + s), (7.9, 12.6, 8.5), ferro, f"tampa{l}", marcas=[(lambda r, z, h: (abs(r * l - 0.25) < 0.06) & (h > 0.1) & (z < 0.62) & (z > -0.75), *c["sulco"]), (lambda r, z, h: (r * l > 0.52) & (h > 0.12) & (h < 0.56) & (((z * 2.0 + 0.3) % 1.0) < 0.45) & (abs(z) < 0.72), brasa, None),
                                                                              (lambda r, z, h: (r * l < -0.12) & (h > -0.1), c["filete"], 1), (lambda r, z, h: (r * l < -0.24) & (h > -0.2), brasa, None), (lambda r, z, h: (r * l < -0.24) & (h > -0.2) & (((z * 2.4 + 0.2) % 1.0) < 0.20), PRETO, 1), (beira, c["filete"], None), barriga])
            b.G, b.g = antes
    b.massa((0, 7.4, 8.6 + s), (9.8, 6.2, 6.4), ferro, "peito", marcas=[(lambda r, z, h: (z < -0.35) & (z > -0.62), c["filete"], None), (lambda r, z, h: h < -0.4, PRETO, None)])
    gira = x if x >= 0.34 else 0                                             # com a couraça fechada as chaminés não saem do lugar
    # duas chaminés no fim da couraça
    for l in LADOS:
        antes = b.junta((2.0 * l, 4.5, 11 + s), -0.30 * gira, -0.34 * gira * l, 0.30 * gira * l)
        if p["morto"]:                                                       # a chaminé quebra no pé e tomba para fora
            k = max(0.0, (p["morto"] - 0.6) / 0.4)
            b.junta((5.6 * l, -11.5, 13 + s), 1.1 * k, 0.0, 1.6 * l * k)
        b.osso((5.6 * l, -11.5, 13 + s), (7.0 * l, -13.5, 22.5 + s), 2.4, 2.2, ferro, f"chamine{l}", dt=1)
        b.osso((6.8 * l, -13.2, 21.0 + s), (7.0 * l, -13.5, 22.8 + s), 2.9, 2.9, ferro, f"chamine{l}", dt=1)
        if luz > 0.45:                                                       # a fornalha transborda pela chaminé
            v = 0.8 * math.sin(math.tau * (3 * p["fase"] + 0.3 * l))
            b.cadeia([(7.0 * l, -13.5, 23.5 + s, 1.9), (7.2 * l + v * 0.4, -14.0, 26 + 2 * luz + s, 1.4), (7.4 * l + v, -14.5, 27.5 + 4.5 * luz + s, 0.4)], CHAMA if frio < 0.45 else brasa, f"fogo{l}")
        b.px((7.0 * l, -13.5, 25.4 + s), brasa, 0, folga=9)
        b.px((7.0 * l, -13.5, 25.4 + s), brasa, 0, dx=-1, folga=9)
        b.G, b.g = antes
    b.move(*p["cab"], eixo=(0, 10, 7))
    b.massa((0, 13.4, 6.4 + s), (5.4, 4.4, 4.2), ferro, "cabeca", dt=1)
    b.cadeia([(0, 15.0, 7.5 + s, 2.8), (0, 21.5, 9.0 + s, 2.2), (0, 23.5, 15.0 + s, 1.7), (0, 21.0, 20.5 + s, 1.3)], c["filete"], "chifre")
    ab = p["boca"]
    for l in LADOS:
        b.osso((0, 21.0, 20.2 + s), (4.6 * l, 18.0 + l, 24.0 + s), 1.4, 0.6, c["filete"], "chifre")
        if not longe(b, l):
            b.massa((4.8 * l, 14.0, 8.4 + s), (1.5, 1.5, 1.5), c["olho"] if frio < 0.70 else CASCO, f"olho{l}")
        b.cadeia([(1.8 * l, 16.0, 4.4 + s, 1.3), ((3.6 + 1.6 * ab) * l, 18.6, 3.8 + s, 1.0), ((1.4 + 2.8 * ab) * l, 20.8, 3.6 + s, 0.5)], PRETO, f"mandibula{l}")
    if ab > 0.4 and luz > 0.4:                                               # a boca da fornalha
        b.massa((0, 16.6, 4.6 + s), (2.6, 1.6, 1.8), brasa, "goela")
    b.move()


# ─── Lote 3 ──────────────────────────────────────────────────────────────────

# Verme: a espinha em cada extremo do movimento = 5 pontos (r, z, h) da raiz ao pescoço, a boca (r, z, h) e para onde ela vira (pitch, yaw).
ESPINHAS = {
    "recua": (((0, -3, -6), (0, -7, 9), (0, -13, 21), (0, -15, 32), (0, -10.5, 40)), (0, -4.5, 43), (0.30, 0)),      # armado, para trás
    "bote": (((0, -3, -6), (0, -2, 10), (0, 5, 21), (0, 16, 23), (0, 24, 16)), (0, 28.5, 11.5), (-0.62, 0)),        # despenca na frente
    "reto": (((0, -3, -6), (0, -3, 10), (0, -3, 22), (0, -3, 31), (0, -3, 37)), (0, -3, 41), (1.18, 0)),            # sai do chão de boca para o céu
    "morto": (((0, -3, -6), (2, -1, 4), (8, 4, 6.5), (16, 9, 6), (23, 13, 5.5)), (28.5, 16, 6.5), (-0.02, 1.02)),    # largado na areia
}


def verme(b, p, c):
    couro, s, q = tons(c["couro"], MORTO, 0.45 * p["apaga"]), p["sobe"], p["cauda"]
    b.solo = 0.0
    if p["rasto"]:
        return verme_enterrado(b, p, c)
    anel = lambda u, v: ((u * 8.5) % 1.0) < 0.24
    dobra = lambda u, v: (((u * 8.5) % 1.0) > 0.24) & (((u * 8.5) % 1.0) < 0.46)
    esp = np.array(((0, -3, -6), (q * .3, -5, 8 + s), (q * .8, -6.5, 20 + s), (q, -4, 30 + s), (q, 0.5, 36 + s)), float)
    boca, vira = np.array((q, 6, 37 + s), float), np.array((-0.22, 0.0))
    base = esp.copy(), boca.copy(), vira.copy()
    for nome, (e, m, v) in ESPINHAS.items():
        k, e, m, v = p[nome], np.array(e, float), np.array(m, float), np.array(v, float)
        if b.vista == "up_left":                                             # indo para o fundo, tomba para o lado que se vê
            e[:, 0], m[0], v[1] = -e[:, 0], -m[0], -v[1]
        esp, boca, vira = esp + k * (e - base[0]), boca + k * (m - base[1]), vira + k * (v - base[2])
    cab = np.array(p["cab"][:3], float)
    onda = lambda i: p["onda"] * math.sin(math.tau * (p["fase"] - 0.16 * i)) * (0, 0.45, 0.9, 1.0, 0.8, 0.7)[i]      # o corpo ondula da raiz para a boca
    esp = [q_ + cab * w + (onda(i), 0, 0) for i, (q_, w) in enumerate(zip(esp, (0, 0.10, 0.42, 0.80, 1.0)))]
    boca = boca + cab + (onda(5), 0, 0)
    b.cadeia([tuple(q_) + (r,) for q_, r in zip(esp, (9.6, 9.4, 9.0, 8.6, 7.4))], couro, marcas=[(anel, None, 3), (dobra, None, 0 if c.get("brilho") else 1)])
    b.move(*boca, yaw=vira[1] + (p["cab"][4] if len(p["cab"]) > 4 else 0), roll=p["cab"][5] if len(p["cab"]) > 5 else 0)         # boca redonda, virada para a frente e um pouco para baixo
    a, ab, fe = vira[0] + (p["cab"][3] if len(p["cab"]) > 3 else 0), max(p["boca"], 0), max(-p["boca"], 0)
    Q = lambda r, y, k: (r, y * math.cos(a) - k * math.sin(a), y * math.sin(a) + k * math.cos(a))
    g = 1 + 0.10 * ab - 0.10 * fe
    b.massa(Q(0, 0, 0), (10.0 * g, 4.0, 10.0 * g), couro, "beico", pitch=a, dt=-1)
    b.massa(Q(0, 2.6, 0), (7.8 * g, 2.4, 7.8 * g), BOCA, "goela", pitch=a, dt=1)
    b.massa(Q(0, 4.6, 0), (4.4 * g, 0.9, 4.4 * g), BOCA, "fundo", pitch=a, dt=2)
    if fe < 0.6:
        l = 1 + 0.6 * p["luz"]
        b.massa(Q(0, 5.4, -0.6), (1.8 * l, 0.6, 1.3 * l), CHAMA if p["apaga"] < 0.6 else MORTO, "brilho", pitch=a, b=0.5)
    for k in range(10):
        t = (k + 0.5) / 10 * math.tau
        d = 3.9 * (1 + 0.45 * ab - 0.85 * fe)
        b.osso(Q(math.sin(t) * 7.2 * g, 3.6, math.cos(t) * 7.2 * g), Q(math.sin(t) * d, 5.6 + 1.2 * ab, math.cos(t) * d), 1.35, 0.45, OSSO, f"dente{k}")
    for t in (1.95, -1.95):                                                  # um par de presas curvas, dos lados da boca
        l, k = math.copysign(1, t), 1 + 0.34 * ab - 0.45 * fe
        b.cadeia([Q(8.6 * l, 0, -3) + (2.8,), Q(13.6 * l * (1 + 0.3 * (k - 1)), 5, -4.5) + (2.3,), Q(13.2 * l * k, 10, -9.5 + 3 * ab) + (1.4,), Q(9.4 * l * (2 * k - 1 if k > 1 else k ** 2), 13, -12.5 + 6 * ab) + (0.4,)], c["gancho"], f"gancho{t}")
    verme_terra(b, p, c)


def verme_terra(b, p, c):
    """Terra levantada em volta do buraco; `buraco` 0 = fechado, só um montinho; `mato` = quanto ela treme e salta."""
    b.solta()
    bu, tr = p["buraco"], p["mato"]
    for k in range(11):
        t = k / 11 * math.tau
        e = 1 + 0.35 * math.sin(k * 2.4)
        d = 0.42 + 0.58 * bu
        salta = tr * 2.2 * abs(math.sin(math.tau * p["fase"] + k * 2.1))
        b.massa((math.sin(t) * 13.5 * d, -3 + math.cos(t) * 11.5 * d, salta * 0.5), (5.4 * e, 5.0 * e, 3.6 * e + salta * 0.6), c["terra"], "terra")
    if bu < 0.6:
        b.massa((0, -3, 0), (9, 8, 5.5 * (1 - bu)), c["terra"], "terra")
    for i, (r, z, e) in enumerate(((-19, 4, 1.7), (18.5, 7, 1.4), (20, -7, 1.8), (-17.5, -11, 1.4), (8, 14, 1.5))):
        b.massa((r, z, 0.6 + tr * 4 * abs(math.sin(math.tau * p["fase"] + i * 1.7))), (e, e, e), c["terra"], "torrao", dt=1)
    b.move()


def verme_enterrado(b, p, c):
    """Debaixo da areia. rasto 1: a crista de terra que corre, com o lombo aflorando; 2 (correndo): o corpo mergulha e volta
    como serpente no mar: os arcos ficam parados no chão enquanto ele passa por dentro. `onda` = altura, `vento` = px entre um arco e outro."""
    t, L, forte = p["fase"], p["vento"], p["rasto"] - 1
    b.solta()
    alto = lambda z: math.sin(math.tau * (z / L + t))
    claro = 0 if c.get("brilho") else 1

    def aneis(pts):
        """Os anéis são do corpo: contados em px a partir da frente, não dançam quando a curva muda."""
        n = sum(math.dist(x, y) for x, y in zip(pts[:-1], pts[1:])) / 5.4
        return [(lambda u, v: ((u * n) % 1.0) < 0.20, None, 3), (lambda u, v: (((u * n) % 1.0) > 0.20) & (((u * n) % 1.0) < 0.44), None, claro)]
    if forte > 0.5:
        env = lambda z: max(0.0, min(1.0, (24 - z) / 12)) * max(0.0, min(1.0, (z + 40) / 22))
        zs = np.arange(24, -41, -1.5)
        h = [-8 + (4 + p["onda"] * (0.5 + 0.5 * alto(z))) * env(z) for z in zs]
        r = [4.0 + 3.6 * max(0.0, min(1.0, (z + 40) / 34)) for z in zs]
        b.cadeia([(0, z, k, e) for z, k, e in zip(zs, h, r)], c["couro"], marcas=aneis([(z, k) for z, k in zip(zs, h)]), liso=False)
        for z in np.arange(-34, 24, 2.0):                                    # areia empurrada onde o corpo entra e sai
            k = alto(z)
            if abs(k) < 0.42 and env(z) > 0.25:
                for l in LADOS:
                    e = 0.75 + 0.35 * math.sin(z * 1.9 + l)
                    b.massa((7.6 * l, z, 0), (4.2 * e, 3.6 * e, 3.4 * e * env(z)), c["terra"], "terra")
    # a proa: a terra que ele empurra na frente
    pr = 1 + 0.10 * math.sin(math.tau * t)
    z0 = 20 if forte > 0.5 else 9
    b.macio["terra"] = 0.8
    for i, (r, z, e, alt) in enumerate(((0, 0, 7.5, 7.0), (-6.5, -1, 5.0, 5.2), (6.0, 0.5, 5.2, 5.6), (-3.5, 5, 4.8, 4.6), (3.8, 6, 4.4, 4.0), (0.5, 9, 3.6, 2.8), (-9.5, -5, 3.6, 3.2), (9.5, -4, 3.8, 3.4))):      # torrões que se empurram, cada um no seu tempo
        k = 1 + 0.13 * math.sin(math.tau * (t * (1 + i % 2) + i * 0.29))
        b.massa((r, z0 + z, 0), (e * pr, e * 0.95, (alt + 1.6 * forte) * k), c["terra"], f"terra{i % 3}")
    if forte < 0.5:
        passo, fundo = L / 2, tuple(c["terra"][1:]) + (tons(c["terra"][3:], ((60, 40, 48),), 0.35)[0],)          # terra revirada, um tom abaixo da de cima
        for i in range(8):                                                   # as leivas ficam no chão: recuam na velocidade dele e vão assentando
            z = 12 - (i + (t * 2) % 1) * passo
            k = max(0.0, min(1.0, (z + 38) / 34)) * max(0.0, min(1.0, (13 - z) / 5))
            if k > 0.10:
                n = (i - math.floor(t * 2)) % 2                              # cada leiva tem a sua cara e a leva até o fim
                for l in LADOS:
                    e = 1 + 0.22 * math.sin(n * 2.1 + l)
                    b.massa((8.6 * l * (1.12 - 0.25 * k), z, 0), (5.0 * k ** 0.6 * e, 4.8 * k ** 0.6, 5.2 * k * e), c["terra"] if n else fundo, f"leiva{n}")
                b.massa((0, z - 3, 0), (7.0 * k ** 0.5, 5.0, 2.6 * k), fundo, "sulco", dt=1)
        lombo = lambda z: 1.0 + p["onda"] * 1.1 * math.sin(math.tau * (z / 30 + t))          # o lombo aflora e a onda corre para trás
        esp = [(0, 10, -4, 6.0), (0, 4, 1.5 + lombo(4), 7.2), (0, -3, 2.0 + lombo(-3), 7.2), (0, -10, 0.5 + lombo(-10), 6.2), (0, -17, -4, 5)]
        b.cadeia(esp, c["couro"], "corpo", marcas=aneis([(z, h) for _, z, h, _ in esp]))
    for i in range(9):                                                       # torrões que saltam da proa e caem atrás
        u = (t + i * 0.37) % 1
        a = (i / 8 - 0.5) * 2.6
        d = 9 + 9 * u
        e = (1.8, 1.3, 1.5)[i % 3] * (1 - 0.35 * u)
        b.massa((math.sin(a) * d * 1.15, z0 - 2 + math.cos(a) * d * 0.55 - 8 * u, 1 + (17 + 9 * forte) * u * (1 - u) * (0.6 + 0.4 * (i % 2))), (e, e, e), c["terra"], "torrao", dt=1)
    b.move()


def asa_grifo(b, p, l, s):
    """(ombro, punho, raiz e ponta de cada pena longa) de uma asa: a de repouso, a caminho da aberta em voo (`voo` 1) ou da fechada no flanco (-1),
    depois girada no ombro (`bate`: 1 para cima, -1 para baixo), com a ponta atrasada (`ponta`) e recolhida na subida (`dobra`)."""
    A, v, f = p["asa"], max(p["voo"], 0), max(-p["voo"], 0)
    S = np.array((5.5 * l, 1, 24 + s))
    W = np.array(((13 + A * 4) * l, -3, 38 + s - max(0, -A) * 10))
    Wv, Wf = np.array((17.5 * l, 3.5, 27 + s)), np.array((8.6 * l, 3.5, 27.5 + s))
    W = W + (Wv - W) * v + (Wf - W) * f
    penas = []
    for k in range(8):
        u = k / 7
        o = S + (W - S) * (0.15 + 0.85 * u)
        ang, comp = -0.62 + u * 1.25, 13 + 9 * u
        d = o + ((0.18 + 0.44 * u) * comp * l, -math.cos(ang) * comp * 0.78, math.sin(ang) * comp * 0.72)
        if b.frente():                                                       # de frente o leque abre para fora
            t = 0.10 + 1.95 * u
            d = o + (math.sin(t) * comp * 0.8 * l, -5, -math.cos(t) * comp * 0.8)
        t = 0.12 + 1.22 * u * (1 - 0.75 * p["dobra"])
        fr = b.frente()
        dv = o + (math.sin(t) * comp * l, -math.cos(t) * comp * (0.25 if fr else 1), -math.cos(t) * comp * (0.95 if fr else 0.10))          # de frente a asa mostra a face de baixo, senão vira um risco
        df = np.array(((7.0 + 1.4 * u) * l, -5 - 17 * u, 15.5 + 6.0 * u + s))
        penas.append([o, d + (dv - d) * v + (df - d) * f])

    def gira(q):
        e = q - S
        a = p["bate"] + p["ponta"] * min(1.2, np.linalg.norm(e) / 30)
        e = e * (1 - 0.30 * p["dobra"] * v, 1, 1)
        return S + (e[0] * math.cos(a) - e[2] * math.sin(a) * l, e[1] + p["varre"] * 0.45 * abs(e[0]), e[0] * l * math.sin(a) + e[2] * math.cos(a))
    if p["bate"] or p["ponta"] or p["dobra"] or p["varre"]:
        W, penas = gira(W), [[gira(o), gira(d)] for o, d in penas]
    return S, W, penas


def grifo(b, p, c):
    leao, pena, cab, ouro, s = c["leao"], c["pena"], c["cabeca"], c["ouro"], p["sobe"]
    i = 0
    for r, z, h, dobra in ((5.0, 6.5, 14, (0, -0.4, 0)), (8.4 if b.frente() else 5.4, -13, 13, (0, 1, 0))):
        for l in LADOS:
            frente = z > 0
            f = soma((r * l * 1.1, z + (2 if frente else 0), 2.4), pe(p, i))
            b.solta()                                                        # o pé é do chão; o quadril vai com o tronco
            t = perna(b, b.no_tronco((r * l * 0.9, z, h + s)), f, h * 0.52, h * 0.52, dobra, (3.6, 1.9, 1.5) if frente else (4.6, 2.9, 2.0), ouro if frente else leao, f"perna{i}")
            if frente:                                                       # garra de águia na frente, pata de leão atrás
                b.osso(b.no_tronco((r * l * 0.9, z, h + 1 + s)), soma(b.no_tronco((r * l * 1.0, z - 0.6, h - 5 + s)), tuple(v * 0.35 for v in pe(p, i))), 4.0, 2.4, pena, f"calca{i}")
                g = p["dedo"]                                                # garras à frente e abertas (0 = pousadas no chão)
                for k in (-0.75, 0, 0.75):
                    d = (t[0] + math.sin(k) * 4.2 * (1 + 0.3 * g), t[1] + math.cos(k) * 4.2, t[2] - 1.5 + 0.0 + 2.2 * g * (1 - abs(k)))
                    b.osso((t[0], t[1], t[2] - 0.8), d, 1.4, 1.0, ouro, f"garra{i}")
                    b.px((d[0], d[1] + 0.8, d[2] - 0.5 - g), PRETO, 2, folga=4)
            else:
                b.massa((t[0], t[1] + 1.4, t[2] - 0.6), (2.9, 3.7, 2.0), leao, f"perna{i}")
            b.move()
            i += 1
    b.massa((0, -7.5, 16.5 + s), (6.6, 11.5, 6.6), leao)
    q, qh = p["cauda"], p["cauda_h"]
    k, h = (15, -8) if b.frente() else (5, 0)                                # de frente a ponta sai ao lado da coxa
    k, h = k * (1 - 0.6 * p["voo"] * (p["voo"] > 0)), h + qh
    b.cadeia([(0, -18, 17 + s, 1.6), (k * 0.4 + q, -23, 13 + qh * 0.3 + s, 1.3), (k * 0.8 + q * 2, -28, 15 + h * 0.6 + s, 1.2), (k + q * 3, -30, 21 + h + s, 1.2)], leao, "rabo")
    b.massa((k + q * 3, -30, 23.5 + h + s), (2.4, 2.4, 3.4), pena, "tufo", dt=1)
    b.massa((0, 4, 18.5 + s), (8.0, 8.0, 9.0), pena, "peito")
    faisca = int(p["fase"] * 8 + 0.5) % 8
    for l in LADOS:                                                          # asa: braço e leque de penas longas
        S, W, penas = asa_grifo(b, p, l, s)
        for k, (o, d) in enumerate(penas):
            b.cadeia([tuple(o) + (1.9,), tuple((o + d) / 2 + (0, 0, 0.8)) + (2.1,), tuple(d) + (0.7,)], c["remige"], f"pena{l}{k % 2}", dt=k % 2)
        for k, (o, d) in enumerate(penas):                                   # faísca que salta das pontas das penas: muda de forma e de pena, nunca some de todas
            acesa = k in (3, 7) or (p["luz"] > 0.3 and k in (1, 5)) or (p["luz"] > 0.8 and k % 2 == 0 and (k + faisca) % 4 < 2)
            if acesa and p["apaga"] < 0.3 and (p["luz"] > 0.3 or (faisca + k * (1 if l > 0 else 3)) % 8 not in (2, 4)):
                v = (d - o) / np.linalg.norm(d - o)
                g, z = (0.95 + 0.25 * (k == 7)) * (1 + 0.45 * p["luz"]) * (1, 0.8, 1.15, 0.9)[faisca % 4], 1.3 * (-1 if faisca % 2 else 1)
                z1, z2, z3 = [tuple(d + v * t * g + (0, 0, u)) for t, u in ((2.4, z), (3.4, -z), (6.4, 0.6))]
                b.linha([tuple(d), z1, z2, z3], L_RAIO, 0, folga=30)
        b.cadeia([tuple(S) + (3.2,), tuple((S + W) / 2 + (0, 0, 1.0)) + (3.1,), tuple(W) + (2.3,)], pena, f"asa{l}")
    olho = c["olho"] if p["apaga"] < 0.5 else (cab[3], cab[3])                # morto, o olho fecha
    b.move(*p["cab"], eixo=(0, 6, 25))
    b.cadeia([(0, 5, 23 + s, 6.8), (0, 9, 28 + s, 5.8), (0, 11.5, 32.5 + s, 5.2)], cab, "pescoco", dt=1)
    b.massa((0, 13.5, 34.5 + s), (5.5, 6.2, 5.2), cab, "cabeca")
    for l in LADOS:
        for z, h in ((9.5, 22), (6, 20)):                                    # gola de penas
            b.osso(((z * 0.6 - 1) * l, z, h + 4 + s), ((z * 0.75) * l, z + 0.8, h - 1 + s), 2.4, 0.6, cab, "pescoco")
        e = c.get("orelha", 1.0)
        b.osso((3.6 * l, 11.5, 37.5 + s), (5.8 * l, 8.5, 37.5 + 5.6 * e + s), 1.9, 0.5, cab, f"orelha{l}", dt=1)
    b.cadeia([(0, 17.5, 34.6 + s, 3.0), (0, 21.6, 34.0 + s, 2.3), (0, 23.2, 30.4 + s, 0.6)], ouro, "bico")
    b.osso((0, 18, 31.8 + s - p["boca"]), (0, 20.8, 31.2 + s - p["boca"]), 1.7, 0.8, ouro, "bico", dt=1)
    if b.frente():
        for l in LADOS:
            b.px((3.5 * l, 18.0, 36.4 + s), olho, 1, folga=9)
            b.px((2.5 * l, 18.0, 36.4 + s), PRETO, 2, folga=9)
            b.px((3.5 * l, 18.0, 37.4 + s), cab, 3, folga=9)
            b.px((2.5 * l, 18.0, 37.4 + s), cab, 3, folga=9)
            b.px((4.5 * l, 18.0, 38.4 + s), cab, 3, folga=9)
    else:
        b.desenho((-4.8, 17.0, 36.6 + s), ("ss..", ".ps.", ".o.."), {"s": (cab, 3), "p": (PRETO, 2), "o": (olho, 1)}, folga=9)
    b.move()


def troll(b, p, c):
    pedra, s = c["pedra"], p["sobe"]
    pele, musgo = tons(c["pele"], PEDRA_FRIA, p["apaga"]), tons(c["musgo"], SECO, 0.7 * p["apaga"])          # morrendo, vira pedra
    for i, l in ((2, 1), (3, -1)):
        f = soma((7.5 * l, 1, 3.2), pe(p, i))
        b.solta()                                                            # pé e punho são do chão; quadril e ombro vão com o tronco
        t = perna(b, b.no_tronco((6.0 * l, -2, 14.5 + s)), f, 7.0, 6.6, (0.5 * l, 1, 0), (5.4, 4.6, 4.0), pele, f"perna{i}")
        sola = 2.2 if t[2] < 4.4 else t[2] - 1.0
        b.massa((t[0], t[1] + 2.4, sola), (4.6, 5.8, 2.4), pele, f"perna{i}", pitch=-0.05 * (sola - 2.2))
        for k in (-2.5, -0.5, 1.5):
            b.px((t[0] + k + 0.5, t[1] + 8.0, sola - 0.8), OSSO, 1, folga=4)
        b.move()
    lado = 0 if b.frente() else 1                                            # de lado o tronco escurece, para o braço de cá se destacar
    b.massa((0, -2, 16.5 + s), (9.0, 7.4, 6.0), pele, "tronco", dt=lado)
    b.massa((0, 1, 24 + s), (10.4, 8.6, 9.0), pele, "tronco", dt=lado)
    b.massa((0, -1, 33 + s), (13.4, 9.4, 8.6), pele, "tronco", dt=lado)
    for k in range(9):                                                       # saiote de musgo
        t = (k + 0.5) / 9 * math.tau
        v = p["vento"] * (1 + 0.3 * math.sin(k * 2.3))                       # atrasa em relação ao corpo
        b.osso((math.sin(t) * 8.4, -1.5 + math.cos(t) * 7.4, 17 + s), (math.sin(t) * 9.6 + p["varre"], -1.5 + math.cos(t) * 8.4 - v, 9.5 + (k % 3) * 1.2 + abs(v) * 0.25 + s), 3.0, 0.8, musgo, f"saia{k % 2}", dt=k % 2)
    bracos = {}
    for i, l in ((0, 1), (1, -1)):                                           # braços até o chão
        m = soma((17.5 * l, 6.5, 7.0), pe(p, i))
        b.solta()
        o = b.no_tronco((13.0 * l, 0.5, 34 + s))
        cot, pun = bracos[l] = ik3(o, m, 15.0, 14.6, (0.8 * l, -0.8, 0))
        b.osso(o, cot, 5.2, 3.7, pele, f"braco{l}")
        b.osso(cot, pun, 3.8, 4.6, pele, f"braco{l}")
        d = (np.array(pun) - cot) / max(np.linalg.norm(np.array(pun) - cot), 1e-3)          # o punho segue o antebraço
        ergue = max(0.0, min(1.0, (m[2] - 13) / 8))
        mao = np.array(pun) + np.array((0, 1, -2)) * (1 - ergue) + d * 2.2 * ergue
        b.massa(tuple(mao), (5.0, 4.6, 4.6), pele, f"mao{l}")
        for k in (-3, -1, 1):
            if ergue < 0.5:
                b.px(soma(pun, (k + 0.5, 5.6, -5.0)), pele, 3, folga=5)
                b.px(soma(pun, (k + 0.5, 5.6, -4.0)), pele, 3, folga=5)
        b.move()
        for r, z, h, e in ((13.5, -1.0, 39.5, 4.6), (9.0, -6, 41.0, 4.0), (17.0, -1.5, 35.5, 3.4)):    # pedra ou gelo nos ombros
            if c.get("gelo"):
                b.osso((r * l, z, h - 2 + s), ((r + 2.5) * l, z - 3, h + e * 1.9 + s), e * 0.62, 0.5, pedra, f"pedra{r}{l}")
            else:
                b.massa((r * l, z, h + s), (e, e * 0.9, e * 0.72), pedra, f"pedra{r}{l}", roll=0.5 * l, pitch=0.3)
    if c.get("runa"):
        R = c["runa"] if p["apaga"] < 0.45 or (p["apaga"] < 0.7 and int(p["fase"] * 8) % 2) else MORTO          # pisca antes de apagar
        cheia = p["luz"] > 0.5
        for j, (l, r, z, t, giro_, cai) in enumerate(((1, 11.5, -4, 8.5, 0.22, (25, 3, 1.5)), (-1, 12.5, -3, 10.5, 0.30, (-26, -2, 1.45)), (-1, 5.0, -7, 8.0, 0.08, None))):      # marcos de pedra fincados nos ombros
            k = max(0.0, min(1.0, p["ruina"] * 1.7 - 0.5 * j)) if cai else 0
            q, roll = (r * l, z, 40 + t * 0.6 + s), giro_ * l
            if k:                                                            # solta-se do ombro, cai e fica deitado ao lado
                b.solta()
                q0 = b.no_tronco(q)
                q = (q0[0] + (cai[0] - q0[0]) * k ** 0.7, q0[1] + (cai[1] - q0[1]) * k, q0[2] + (2.6 - q0[2]) * k * k)
                roll += (cai[2] * l - roll) * k
            P = b.bloco(q, (3.3, 2.4, t), pedra, f"marco{r}{l}", roll=roll, b=2)
            for q in ([P(0, 1, 0.75), P(0, 1, -0.05)], [P(0.0, 1, 0.42), P(0.55, 1, 0.62)], [P(0, 1, 0.2), P(-0.55, 1, 0.4)]) if b.frente() else ([P(-1, 0, 0.75), P(-1, 0, -0.05)],):
                b.linha(q, R, 0, folga=6)
            if cheia and not b.frente():
                b.linha([P(-1, 0, 0.75), P(-1, 0, -0.55)], R, 0, folga=6)
            b.move()
        if b.frente():
            b.linha([(-6.5, 9, 24.5 + s), (-3, 10, 22 + s), (0, 10, 24 + s), (3, 10, 21.5 + s), (6.5, 9, 23.5 + s)], R, 0, folga=9)
        b.solta()
        for l in LADOS:                                                      # e o traço aceso desce pelo braço
            cot, pun = bracos[l]
            for u in ((-0.05, 0.5), (0.25, -1.2), (0.42, 1.2), (0.8, 0.0)),:
                b.linha([b.face([cot[j] + (pun[j] - cot[j]) * v for j in range(3)], 4.2, x) for v, x in u], R, 0, folga=6)
            if cheia:                                                        # aceso, sobe até o ombro e abre um galho no punho
                o = b.no_tronco((13.0 * l, 0.5, 34 + s))
                b.linha([b.face([cot[j] + (o[j] - cot[j]) * v for j in range(3)], 4.6, x) for v, x in ((0.05, 0.5), (0.35, -1.4), (0.6, 1.2))], R, 0, folga=6)
                b.linha([b.face([cot[j] + (pun[j] - cot[j]) * v for j in range(3)], 4.4, x) for v, x in ((0.42, 1.2), (0.75, 3.0))], R, 0, folga=6)
        b.move()
    b.move(*p["cab"], eixo=(0, 4, 34))
    olho = c["olho"] if p["apaga"] < 0.5 else (pele[3], pele[3])
    b.massa((0, 9, 35.5 + s), (6.6, 6.6, 6.6), pele, "cabeca")
    if p["boca"] > 0.15:                                                     # urro: a goela escura entre o focinho e o queixo que desce
        b.massa((0, 12.6, 30.0 + s - p["boca"]), (5.2, 5.0, 1.2 + 2.0 * p["boca"]), BOCA, "goela", dt=2)
    b.massa((0, 11.5 - 0.6 * p["boca"], 31.6 + s - 3.0 * p["boca"]), (6.6, 5.6, 4.2 - 1.5 * min(1, p["boca"])), pele, "cabeca")
    for l in LADOS:
        b.cadeia([(5.6 * l, 8, 35.5 + s, 2.3), (10.0 * l, 7, 35.0 + s, 1.8), (13.6 * l, 5.5, 32.0 + s, 0.6)], pele, f"orelha{l}", dt=-1)
    for k in range(7):                                                       # cabelo de musgo caindo dos lados
        t = -1.35 + k * 0.45
        r = math.sin(t) * 6.2
        b.osso((r * 0.7, 7.5, 41.6 + s - abs(r) * 0.25), (r * 1.25, 9.5 - abs(k - 3) * 0.5, 37.6 + s - abs(k - 3) * 1.9), 2.8, 0.8, musgo, f"cabelo{k % 2}", dt=k % 2)
    b.cadeia([(0, 14.5, 36.2 + s, 2.0), (0, 18.6, 34.4 + s, 2.6), (0, 20.6, 30.8 + s, 2.3)], pele, "nariz", dt=-1)
    if b.frente():
        for l in LADOS:
            b.px((3.5 * l, 15.4, 36.0 + s), olho, 0, folga=9)
            b.px((4.5 * l, 15.4, 36.0 + s), olho, 1, folga=9)
            b.px((3.5 * l, 15.4, 37.0 + s), pele, 3, folga=9)
            b.px((4.5 * l, 15.4, 37.0 + s), pele, 3, folga=9)
            b.px((3.5 * l, 17.2, 30.8 + s), OSSO, 0, folga=9)
            b.px((3.5 * l, 17.2, 31.8 + s), OSSO, 0, folga=9)
        if p["boca"] < 0.3:
            b.linha([(-4.5, 17.2, 29.8 + s), (4.5, 17.2, 29.8 + s)], BOCA, 2, folga=9)
    else:
        b.desenho((-5.6, 13.6, 36.0 + s), ("sss", "oE."), {"s": (pele, 3), "o": (olho, 0), "E": (olho, 1)}, folga=9)
        if p["boca"] < 0.3:
            b.linha([(-1.5, 17.4, 29.6 + s), (-6.4, 13.0, 29.8 + s)], BOCA, 2, folga=9)
        b.px((-4.0, 16.0, 30.8 + s), OSSO, 0, folga=9)
        b.px((-4.0, 16.0, 31.8 + s), OSSO, 0, folga=9)
    b.move()


def espectro(b, p, c):
    veu, s, q = c["veu"], 4 + p["sobe"], p["cauda"]
    k0, vt, on, mo = p["mundo"][5] - 0.75 * max(0, -p["tronco"][0]) * 14, p["vento"], p["onda"], p["morto"]
    b.some = (1.5 + k0 - 24 * mo, 15.0 + k0 - 24 * mo)                         # a barra some no ar; o pano caído é inteiro
    b.veu = 1 - 0.62 * p["fumo"]
    vivo = p["apaga"] < 0.5
    mu = 1 - 0.48 * mo                                                       # o pano vazio não tem volume
    olho = Luz(tuple(c["olho"][:2]) + (tons((c["olho"][1],), ((40, 40, 60),), 0.35)[0],)) if p["luz"] > 0.4 and vivo else c["olho"]
    for k in range(12):                                                      # barra rasgada: tiras de comprimento diferente
        t = (k + 0.5) / 12 * math.tau
        r, z = math.sin(t), math.cos(t)
        fim = (0.0, 4.5, 1.5, 6.5, 2.5, 5.5, 0.5, 4.0, 2.0, 6.0, 1.0, 5.0)[k] + s - 4
        o1, o2 = (on * math.sin(math.tau * (p["fase"] - f + k * 0.21)) for f in (0.12, 0.32))          # cada tira ondula no seu tempo, a ponta atrasada
        b.cadeia([(r * 5.6, z * 4.6 - 1, 21 + s, 3.4), (r * (7.0 + 0.3 * o1) + 0.5 * o1, z * 5.8 - 2 - 3.5 * vt, 12 + s + 1.0 * vt, 2.9),
                  (r * 8.2 * (1 - 0.25 * min(1, vt)) + q * 2 + 1.5 * o2, z * 6.6 * (1 - 0.3 * min(1, vt)) - 5 - 10 * vt + 0.6 * o1, fim + 0.8 * o2 + (3.0 + (k % 3) * 1.5) * vt, 0.6)], veu, f"tira{k % 2}", dt=k % 2)
    b.cadeia([(0, -1, 11 + s, 6.4 * mu), (0, -0.5, 18 + s, 6.6 * mu), (0, 0, 24 + s, 6.4 * mu)], veu)
    b.massa((0, 0, 23.5 + s), (9.0, 5.4, 4.6), veu)
    for i, l in ((0, 1), (1, -1)):                                           # mangas compridas e dedos de osso
        m = soma((12.0 * l, 9, 19 + s), pe(p, i))
        g, d0 = p["garra"][0], p["dedo"]                                     # garra: dedos mais longos; dedo: de caídos (0) a apontados para a frente (1) e para cima (2)
        cot = soma((12.0 * l, 1.5, 19.5 + s), tuple(v * 0.45 for v in pe(p, i)))
        b.cadeia([(8.0 * l, 0, 25 + s, 3.2 * mu), cot + (2.9 * mu,), m + (3.2 * mu,)], veu, f"manga{l}")
        b.cadeia([soma(m, (0, -3, 0)) + (2.8,), soma(m, (0.6 * l, -3.5, -5)) + (2.0,), soma(m, (1.2 * l, -5, -10)) + (0.5,)], veu, f"trapo{l}")
        for k in (-1, 0, 1):
            ang, c1 = d0 * 1.35, 1 + g
            v1, v2 = (4.6 - abs(k) * 0.6, -1.0), (0.8, -4.0)
            v1, v2 = [(v[0] * math.cos(ang) - v[1] * math.sin(ang), v[0] * math.sin(ang) + v[1] * math.cos(ang)) for v in (v1, v2)]
            d = soma(m, ((k * 2.0 - 0.4 * l) * (1 + 0.5 * g), v1[0] * c1, v1[1] * c1))
            b.cadeia([soma(m, (k * 1.0, 1.6, 0)) + (0.9,), d + (0.8,), soma(d, (k * 0.8 * g, v2[0] * c1, v2[1] * c1)) + (0.4,)], OSSO, f"dedo{l}{k}")
    b.move(*p["cab"], eixo=(0, -1, 26))
    b.cadeia([(0, -1, 25 + s, 6.2 * mu), (0, 0, 30 + s, 6.6 * mu), (0, -1.5, 35 + s, 5.0 * mu), (0, -6.5, 38.5 + s, 1.6)], veu, "capuz")
    b.massa((0, 3.6, 29.8 + s - 0.8 * p["boca"]), (4.7, 4.2, 5.4 + 1.2 * p["boca"]), c["vazio"], "rosto", dt=1)
    for l in LADOS:
        if c.get("galhada"):
            b.cadeia([(3.8 * l, 0, 35 + s, 1.5), (7.5 * l, -1, 39 + s, 1.2), (7.0 * l, -2, 45 + s, 0.5)], OSSO, f"galho{l}", dt=1)
            b.osso((7.2 * l, -1, 39.5 + s), (11.0 * l, -1, 42.5 + s), 1.0, 0.5, OSSO, f"galho{l}", dt=1)
    grita = int(round(2 * p["boca"]))                                        # a boca é um traço que se rasga para baixo
    boca_f, boca_l = ("..mm..",) * (2 + grita), ("..m..",) * (2 + grita)
    if not vivo:
        pass
    elif b.frente():
        b.desenho((0, 7.8, 30.4 + s - (grita + 1) // 2 * 1.0), ("oO..Oo", ".o..o.", "......") + boca_f, {"o": (olho, 1), "O": (olho, 0), "m": (c["olho"], 2)}, folga=9)
    else:
        b.desenho((-1.6, 7.4, 30.4 + s - (grita + 1) // 2 * 1.0), (".O.oO", ".o..o", ".....") + boca_l, {"o": (olho, 1), "O": (olho, 0), "m": (c["olho"], 2)}, folga=9)
    b.move()


def planta(b, p, c):
    ap, s = p["apaga"], p["sobe"]
    verde, carne = tons(c["verde"], SECO, 0.85 * ap), tons(c["carne"], SECO, 0.6 * ap)
    cr, cz, ch = p["cab"][:3]
    ch += 11 * p["bote"] * (b.vista == "up")                                 # indo para o fundo, o bote sobe na tela: senão some atrás das folhas
    gira = tuple(p["cab"][3:]) + (0,) * (6 - len(p["cab"]))                  # a cabeça: pitch, yaw, roll em volta do pescoço
    for k in range(9):                                                       # roseta de folhas no chão
        t = k / 9 * math.tau + 0.35
        comp = 15 + 2.5 * math.sin(k * 2.1)
        ma = p["mato"] * (0.8 + 0.4 * math.sin(k * 1.7))                      # as folhas se levantam (armando) ou murcham no chão (< 0)
        S = lambda d, w, h: (math.sin(t) * d * comp * (1 - 0.22 * max(0, ma)) + math.cos(t) * w, -2 + math.cos(t) * d * comp * (1 - 0.22 * max(0, ma)) - math.sin(t) * w, max(0.4, h * (1 + 0.7 * min(0, ma)) + 9 * max(0, ma) * d * d))
        b.plano([S(0.1, 0, 3), S(0.42, 3.4, 5.5), S(0.75, 2.8, 4), S(1.0, 0, 1), S(0.75, -0.2, 4.6), S(0.42, 0, 6.2)], verde, 1 if math.sin(t) < 0.2 else 2, f"folha{k}")
        b.plano([S(0.1, 0, 3), S(0.42, -3.4, 5.5), S(0.75, -2.8, 4), S(1.0, 0, 1), S(0.75, 0.2, 4.6), S(0.42, 0, 6.2)], verde, 2 if math.sin(t) < 0.2 else 3, f"folha{k}")
    on = p["onda"] * math.sin(math.tau * p["fase"])
    b.cadeia([(0, -3, 0, 3.2), (3.0 + cr * 0.12, -5 + cz * 0.10, max(3, 9 + ch * 0.22), 2.8), (1.0 + cr * 0.5 + on * 0.6, -5 + cz * 0.48 - p["recua"] * 5, max(3, 17 + s + ch * 0.62 + p["bote"] * 5), 2.5), (cr + on, -2.5 + cz, max(3, 25 + s + ch), 3.0)], verde, "caule",
             marcas=[(lambda u, v: ((u * 6) % 1.0) < 0.16, None, 3)])
    for l, z, h in ((1, 2, 13), (-1, 0, 11)):                                # gavinhas enroladas
        g, mu = p["cauda"] * l, 1 - 0.75 * p["morto"]
        z += 6 * p["vento"]
        b.cadeia([(1.5 * l, -4, 7 * mu, 1.3), (9 * l + g * 0.4, z, (h + 1) * mu, 1.0), (13.5 * l + g, z + 2, (h + 5) * mu, 0.8), (11.5 * l + g * 1.2, z + 2, (h + 8) * mu, 0.7), (10.0 * l + g * 1.1, z + 2, (h + 5.6) * mu, 0.6)], verde, f"gavinha{l}")
    ab = 0.45 + p["boca"] * 0.3
    gz, gh = -1.5 + cz, 29 + s + ch
    antes = b.junta((cr + on, gz, gh), gira[0], gira[1], gira[2])
    lobos = [(ab + 0.18, 9.4, 1), (-ab + 0.05, 9.0, -1)]
    b.massa((cr + on, gz + 3.6, gh), (6.4, 4.4, 4.6), carne, "goela", dt=2)
    b.massa((cr + on, gz + 0.4, gh), (6.6, 4.6, 5.0), verde, "caule")
    pinta = lambda r, z, h: (((r * 3.1 + z * 1.3) % 1.0) < 0.34) & (((z * 3.3 - r * 0.7) % 1.0) < 0.36)
    for a, comp, cima in lobos:
        G = lambda r, y, k: (r + cr + on, gz + y * math.cos(a) - k * math.sin(a), gh + y * math.sin(a) + k * math.cos(a))
        dentro = lambda r, z, h: (h * cima < -0.05) & (r * r + z * z < 0.80)                # beira de folha em volta da carne
        fora = [(lambda r, z, h: (h * cima > 0.15) & pinta(r, z, h), c["pinta"], 1)] if c.get("pinta") else []
        b.massa(G(0, comp * 0.92, 0), (comp * 1.04, comp, 3.6), verde, f"lobo{cima}", pitch=a, marcas=[(dentro, carne, None)] + fora)
        for k in range(7):                                                   # cílios em dente na beira
            t = -1.5 + k * 0.5
            r, y = math.sin(t) * comp * 1.0, comp * 0.92 + math.cos(t) * comp * 0.96
            if longe(b, r - 2):                                              # de lado, os de lá embolam com os de cá
                continue
            b.osso(G(r, y, 0), G(r * 1.10, y + 1.8, -cima * 5.4), 1.15, 0.4, OSSO, f"dente{cima}{k}")
    b.G, b.g = antes
    # a isca: uma pessoinha de luz pendurada num fio de caule; balança solta, atrasada em relação ao pescoço
    ir, iz, ih = p["isca"][:3]
    k, fz = 29 + s + 26 + ch * 0.30 + ih, -4 + cz * 0.40
    b.cadeia([(cr * 0.9 + on, -4 + cz * 0.92, max(2, 24 + s + ch * 0.95), 1.5), (-4 + ir * 0.25 + cr * 0.6, fz - 4 + iz * 0.2, max(2, 40 + s + ch * 0.6 + ih * 0.5), 1.3), (-3.0 + ir * 0.5 + cr * 0.3, fz + 3 + iz * 0.5, max(1.5, k + 5), 1.1), (-0.5 + ir * 0.8, fz + 14 + iz * 0.8, max(1.2, k + 5.5), 0.9), (ir, fz + 19 + iz, max(1, k + 1.0), 0.7)], verde, "vara")
    gesto = int(p["pinca"][0])                                               # a pessoinha: 0 parada, 1 e 2 acenando
    isca = ((".LLL.", ".LLL.", "..L..", "LLLLL", "L.L.L", "L.L.L", ".L.L.", ".L.L.", ".L.L."),
            (".LLL.", ".LLL.", "..L.L", "LLLLL", "L.L..", "L.L..", ".L.L.", ".L.L.", ".L.L."),
            (".LLL.", ".LLL.", "L.L..", "LLLLL", "..L.L", "..L.L", ".L.L.", ".L.L.", "L...L"))[gesto % 3]
    luz = (tons(MORTO[:3], SECO[:3], 0.5),) if ap > 0.45 or p["pinca"][1] > 0.5 else (L_LANTERNA,)          # pinca[1]: apagada (pisca)
    if p["morto"] < 0.6:
        b.desenho((ir, fz + 19 + iz, k - 3.5), isca, {"L": (luz[0], 1 if luz[0] is not L_LANTERNA else -1)}, folga=99)
        if p["luz"] > 0.5 and luz[0] is L_LANTERNA:                          # clarão: raios curtos em volta dela
            for dx, dy in ((-6, -2), (6, -2), (-5, 5), (5, 5), (0, -9), (-7, 1), (7, 1)):
                b.px((ir, fz + 19 + iz, k - 3.5), L_LANTERNA, 1, dx, dy, folga=99)
    if c.get("broto"):
        b.cadeia([(-1, -4, 6, 1.8), (-9, 2, 12, 1.6), (-12, 5, 17, 1.6)], verde, "broto")
        b.massa((-12.5, 7, 19.5), (3.8, 4.4, 3.4), verde, "botao", pitch=0.4)
        b.linha([(-15.5, 9.6, 19.0), (-12.5, 11.4, 19.4), (-9.5, 9.6, 19.0)], carne, 1, folga=6)


def vaca(b, p, c):
    pelo, s = c["pelo"], p["sobe"]
    inteiro(b, p, pelo, [(0, -14.5, 18.2, 6.2), (0, -10, 18.0, 7.4), (0, -2, 17.6, 8.0), (0, 6, 18.6, 7.4), (0, 11, 21.2, 5.8), (0, 15.5, 23.4, 4.4)],
            [(4.4, 7.5, 16, 4.6), (5.6, 7.8, 10, 3.0), (5.8, 7.6, 5.5, 2.2), (5.8, 7.8, 2.4, 2.0)],
            [(3.8, -12, 17.5, 5.6), (5.0, -11.5, 11, 3.9), (5.4, -13.2, 6.5, 2.3), (5.4, -12.6, 2.4, 2.0)], CASCO)
    b.mancha([(-8, 2.5, 20.0 + s, 7, 4.6, 5.6), (-8, -12.0, 19.4 + s, 6, 4.6, 6.4), (-7, -4.4, 24.6 + s, 4, 2.0, 1.8),
              (8, 6.0, 18.0 + s, 5, 5.0, 6.0), (8, -9.0, 20.0 + s, 5, 5.0, 5.0)], c["malha"])
    b.massa((0, -9.5, 10.6 + s), (3.8, 3.6, 2.6), c["focinho"], "ubere")
    b.cadeia([(0, -16.5, 23 + s, 1.2), (-1.0, -21.6, 18 + s, 0.9), (-1.0, -21.8, 10 + s, 0.9)], pelo, "rabo", dt=1)
    b.massa((-1.0, -21.8, 8.6 + s), (1.5, 1.4, 2.2), c["malha"], "tufo")
    b.move(*p["cab"])
    b.massa((0, 17.5, 24 + s), (4.6, 5.0, 4.8), c["malha"], "cabeca", marcas=[(lambda r, z, h: (abs(r) < 0.34) & (z > -0.1), pelo, None)])
    b.osso((0, 19.0, 22.0 + s), (0, 23.0, 19.0 + s), 3.8, 3.2, pelo, "cabeca")
    b.massa((0, 24.2, 18.4 + s), (3.6, 2.4, 2.7), c["focinho"], "focinho")
    for l in LADOS:
        k = 0.45 if longe(b, l) else 1
        b.osso((4.0 * l * k, 16.0, 25.5 + s), (9.2 * l * k, 15.2, 24.6 + s), 1.8, 1.2, c["malha"], f"orelha{l}")
        b.cadeia([(2.8 * l * k, 16.5, 27.6 + s, 1.3), (5.2 * l * k, 16.8, 29.4 + s, 1.1), (5.4 * l * k, 17.4, 32.0 + s, 0.4)], OSSO, f"chifre{l}")
        if b.frente():
            b.px((3.5 * l, 21.0, 25.4 + s), PRETO, 2, folga=9)
            b.px((3.5 * l, 21.0, 24.4 + s), PRETO, 2, folga=9)
            b.px((1.5 * l, 26.4, 19.0 + s), c["focinho"], 3, folga=9)
        elif l < 0:
            b.px((-4.4, 19.5, 25.4 + s), PRETO, 2, folga=9)
            b.px((-4.4, 19.5, 24.4 + s), PRETO, 2, folga=9)
            b.px((-2.6, 26.0, 19.0 + s), c["focinho"], 3, folga=9)
    b.move()


def porco(b, p, c):
    pelo, s, fundo = c["pelo"], p["sobe"], 1 if b.frente() else 0

    def pata(b, t, i):
        b.osso((t[0], t[1], 1.5), (t[0], t[1] + 0.4, 0.9), 1.6, 1.6, c["casco"], f"casco{i}")
    quadrupede(b, p, pelo, (4.0, 5.0, 7.5), (4.0, -7.0, 7.5), (3.0, 2.0, 1.6), 1.9, pata)
    b.massa((0, -1.5, 10.4 + s), (6.8, 10.6, 6.2), pelo, dt=fundo)
    b.cadeia([(0, -11.6, 12 + s, 0.8), (1.0, -13.4, 13.6 + s, 0.7), (-1.0, -13.8, 14.8 + s, 0.7), (-0.6, -13.0, 12.6 + s, 0.6)], pelo, "rabo")
    b.move(*p["cab"])
    b.massa((0, 8.5, 11.2 + s), (5.2, 5.0, 5.0), pelo, "cabeca")
    b.osso((0, 11.5, 9.8 + s), (0, 14.6, 9.0 + s), 3.4, 2.7, pelo, "cabeca")
    b.massa((0, 16.6, 8.8 + s), (3.0, 1.1, 2.4), c["focinho"], "focinho", dt=fundo)
    for l in LADOS:
        k = 0.4 if longe(b, l) else 1
        b.plano([(1.6 * l * k, 9.5, 15.6 + s), (5.4 * l * k, 8.5, 14.8 + s), (5.8 * l * k, 12.0, 11.6 + s)], c["focinho"], 1 if l > 0 else 2, f"orelha{l}", b=3)
        if b.frente():
            b.px((2.5 * l, 13.0, 12.0 + s), PRETO, 2, folga=9)
        elif l < 0:
            b.px((-3.4, 12.6, 11.4 + s), PRETO, 2, folga=9)
    if b.frente():
        b.desenho((0, 17.0, 8.8 + s), (".aaaa.", "abbbbb", "bnbbnb", "dbbbbd", ".dddd."), dict(a=(c["focinho"], 0), b=(c["focinho"], 1), n=(PRETO, 2), d=(c["focinho"], 2)), folga=20)
    b.move()


def ovelha(b, p, c):
    la, rosto, s, fundo = c["la"], c["rosto"], p["sobe"], 1 if b.frente() else 0

    def pata(b, t, i):
        b.osso((t[0], t[1], 1.4), (t[0], t[1] + 0.4, 0.8), 1.4, 1.4, CASCO, f"casco{i}")
    quadrupede(b, p, rosto, (3.8, 4.5, 8), (3.8, -6.5, 8), (2.0, 1.5, 1.3), 1.8, pata)
    b.massa((0, -1, 12.6 + s), (7.2, 9.6, 6.6), la, dt=fundo)
    for k, (r, z, h, e) in enumerate(((-6, 5, 13, 3.4), (-6.8, 0, 11, 3.6), (-6.4, -5.5, 13, 3.4), (-4.5, 2.5, 17, 3.5), (-4.5, -3.5, 17, 3.5), (0, -9.5, 14, 3.8), (0, 5.5, 17.0, 3.6), (0, -0.5, 18.6, 3.6), (0, -6.5, 17.6, 3.4),
                                      (6, 5, 13, 3.4), (6.8, 0, 11, 3.6), (6.4, -5.5, 13, 3.4), (4.5, 2.5, 17, 3.5), (4.5, -3.5, 17, 3.5), (-3.4, 8, 12, 3.2), (3.4, 8, 12, 3.2), (-5, -7.5, 9.5, 3.0), (5, -7.5, 9.5, 3.0))):
        b.massa((r, z, h + s), (e, e, e * 0.92), la, f"la{k % 3}", dt=fundo)                # tufos
    b.massa((0, -12, 12 + s), (1.8, 2.4, 2.2), la, "rabo")
    b.move(*p["cab"])
    b.massa((0, 10.5, 16.0 + s), (3.2, 3.8, 3.8), rosto, "cabeca", pitch=-0.4)
    b.osso((0, 12.5, 14.8 + s), (0, 15.0, 12.8 + s), 2.7, 2.1, rosto, "cabeca")
    b.massa((0, 9.4, 19.4 + s), (3.6, 3.2, 2.6), la, "topete")
    for l in LADOS:
        k = 0.4 if longe(b, l) else 1
        b.osso((2.8 * l * k, 9.8, 17.4 + s), (6.6 * l * k, 9.4, 15.8 + s), 1.5, 0.9, rosto, f"orelha{l}")
        if b.frente():
            b.px((2.5 * l, 13.6, 16.4 + s), c["olho"], 0, folga=9)
            b.px((1.5 * l, 13.6, 16.4 + s), PRETO, 3, folga=9)
        elif l < 0:
            b.px((-2.8, 12.6, 16.0 + s), c["olho"], 0, folga=9)
            b.px((-2.8, 12.6, 16.0 + s), PRETO, 3, dx=-1, folga=9)
    b.move()


def cabra(b, p, c):
    pelo, s = c["pelo"], p["sobe"]
    inteiro(b, p, pelo, [(0, -8.5, 14.8, 3.9), (0, -4, 14.0, 4.9), (0, 1, 13.8, 5.0), (0, 5, 15.4, 4.3), (0, 8, 19.4, 3.1), (0, 9.4, 22.4, 2.7)],
            [(2.6, 4.6, 12.5, 3.0), (3.2, 5.0, 8, 1.9), (3.3, 4.8, 4.6, 1.45), (3.3, 5.0, 2.0, 1.3)],
            [(2.4, -6.6, 13.2, 3.7), (3.1, -6.2, 8.6, 2.4), (3.3, -7.8, 5.2, 1.5), (3.3, -7.2, 2.0, 1.3)], CASCO, [(lambda u, v: (v > 0.66) & (u < 0.62), c["dorso"], None)])
    b.osso((0, -9.5, 16.5 + s), (0, -11.6, 19.4 + s), 1.4, 0.8, c["dorso"], "rabo")
    b.move(*p["cab"])
    b.massa((0, 10.8, 23.0 + s), (2.9, 3.6, 2.9), pelo, "cabeca")
    b.osso((0, 12.0, 22.2 + s), (0, 15.6, 20.2 + s), 2.5, 1.7, pelo, "cabeca")
    b.osso((0, 14.4, 18.8 + s), (0, 13.6, 15.2 + s), 1.3, 0.5, c["dorso"], "barba")
    for l in LADOS:
        k = 0.4 if longe(b, l) else 1
        b.cadeia([(1.5 * l, 9.8, 25.2 + s, 1.4), (2.8 * l, 7.6, 29.0 + s, 1.1), (4.0 * l, 3.6, 30.0 + s, 0.4)], c["chifre"], f"chifre{l}")
        b.osso((2.6 * l * k, 9.8, 23.4 + s), (6.4 * l * k, 9.2, 21.6 + s), 1.3, 0.8, c["dorso"], f"orelha{l}")
        if b.frente():
            b.px((2.5 * l, 13.4, 23.4 + s), PRETO, 2, folga=9)
        elif l < 0:
            b.px((-2.6, 12.6, 23.0 + s), PRETO, 2, folga=9)
    b.px((0, 17.4, 20.6 + s), CASCO, 2, folga=9)
    b.move()


def veado(b, p, c):
    pelo, claro, s = c["pelo"], c["claro"], p["sobe"]
    inteiro(b, p, pelo, [(0, -10.5, 19.8, 4.3), (0, -5, 18.8, 5.0), (0, 1, 18.2, 5.3), (0, 6, 20.0, 4.6), (0, 9, 24.4, 3.3), (0, 11, 29.4, 2.6)],
            [(2.6, 5.4, 17, 3.4), (3.2, 5.8, 11, 1.9), (3.3, 5.6, 6.5, 1.35), (3.3, 5.8, 2.4, 1.15)],
            [(1.9, -8.4, 18.2, 4.1), (3.0, -7.6, 12.4, 2.7), (3.3, -9.6, 7.6, 1.5), (3.3, -8.8, 2.4, 1.15)], CASCO,
            [(lambda u, v: (v < -0.62) & (u < 0.55), claro, None)])
    b.mancha([(0, -15.6, 18.8 + s, 7, 3.6, 4.4)], claro)                    # a anca clara
    if not b.frente():
        for z, h in ((-9.5, 22.0), (-5.6, 22.6), (-1.6, 22.4), (2.4, 22.8), (-7.6, 19.4), (-3.4, 19.8), (0.6, 19.6), (-10.4, 17.6), (-5.4, 17.0)):
            b.px((-5.2, z, h + s), claro, 0, folga=9)
    b.osso((0, -12.6, 21.4 + s), (0, -14.4, 19.0 + s), 1.4, 0.9, pelo, "rabo")
    b.move(*p["cab"])
    b.massa((0, 12.4, 30.6 + s), (3.2, 3.4, 3.0), pelo, "cabeca")
    b.osso((0, 13.6, 29.6 + s), (0, 17.4, 27.4 + s), 2.2, 1.6, pelo, "cabeca", marcas=[(lambda u, v: (v < -0.15) | ((u > 0.80) & (not b.frente())), claro, None)])
    if b.frente():
        b.desenho((0, 19.0, 26.6 + s), ("cnnc", "cccc", ".dd."), dict(n=(PRETO, 2), c=(claro, 0), d=(claro, 2)), folga=20)
    else:
        b.px((0, 19.0, 28.0 + s), PRETO, 2, folga=9)
    for l in LADOS:
        k = 0.4 if longe(b, l) else 1
        b.osso((2.4 * l * k, 11.0, 31.6 + s), (6.6 * l * k, 9.6, 32.4 + s), 1.6, 0.7, pelo, f"orelha{l}")
        b.cadeia([(1.4 * l, 11.4, 32.6 + s, 0.9), (4.2 * l, 9.0, 37.0 + s, 0.8), (6.8 * l, 8.6, 41.0 + s, 0.7), (6.0 * l, 10.4, 45.0 + s, 0.4)], c["galhada"], f"galho{l}")
        b.osso((3.4 * l, 9.8, 35.8 + s), (3.4 * l, 13.6, 39.0 + s), 0.7, 0.4, c["galhada"], f"galho{l}")
        b.osso((6.4 * l, 8.8, 40.0 + s), (9.0 * l, 6.4, 43.0 + s), 0.7, 0.4, c["galhada"], f"galho{l}")
        if b.frente():
            b.px((2.5 * l, 14.6, 30.4 + s), PRETO, 3, folga=20)
        elif l < 0:
            b.px((-2.6, 14.0, 30.6 + s), PRETO, 2, folga=9)
    b.move()


def galinha(b, p, c):
    pena, s = c["pena"], p["sobe"]
    for l in LADOS:
        b.linha([(1.4 * l, 0.4, 3.2 + s), (1.4 * l, 0.6, 0.2)], c["bico"], 1, folga=9)
        b.px((1.4 * l, 2.4, 0.4), c["bico"], 1, folga=9)
    b.massa((0, -0.4, 6.0 + s), (3.5, 4.8, 3.5), pena, pitch=0.2)
    for r in (-1.2, 0, 1.2):
        b.osso((r * 0.6, -3.6, 7.4 + s), (r * (2 if b.frente() else 1), -6.8, (8.6 if b.frente() else 11.0) + s), 1.6, 0.9, c["cauda"], "rabo")
    for l in LADOS:
        b.massa((3.0 * l, -0.8, 6.4 + s), (1.2, 3.2, 2.2), pena, f"asa{l}", pitch=0.25, dt=1)
    b.move(*p["cab"])
    b.cadeia([(0, 2.6, 7.6 + s, 2.4), (0, 3.8, 10.4 + s, 1.8), (0, 4.2, 12.0 + s, 1.8)], pena, "cabeca")
    b.osso((0, 5.8, 11.8 + s), (0, 7.8, 11.2 + s), 0.9, 0.5, c["bico"], "bico", b=1)
    for z, h in ((4.0, 14.6),) if b.frente() else ((5.0, 14.4), (3.8, 14.8), (2.6, 14.2)):
        b.osso((0, z, 13.0 + s), (0, z, h + s), 0.8, 0.6, c["crista"], "crista")
    b.px((0, 6.0, 9.8 + s), c["crista"], 1, folga=9)
    for l in LADOS:
        if b.frente() or l < 0:
            b.px((1.5 * l, 5.4, 12.6 + s) if b.frente() else (-1.6, 5.0, 12.4 + s), PRETO, 2, folga=9)
    b.move()


def pato(b, p, c):
    pena, s = c["pena"], p["sobe"]
    for l in LADOS:
        b.osso((1.5 * l, 0.2, 2.0), (1.6 * l, 2.2, 0.5), 0.8, 0.9, c["bico"], f"pe{l}")
    b.massa((0, -0.8, 4.8 + s), (3.5, 5.8, 3.3), pena, marcas=[(lambda r, z, h: z > 0.62, c["peito"], None)])
    b.osso((0, -5.0, 5.6 + s), (0, -7.8, 7.6 + s), 1.9, 0.7, c["asa"], "rabo")
    for l in LADOS:
        b.massa((2.9 * l, -1.6, 5.6 + s), (1.3, 4.0, 2.0), c["asa"], f"asa{l}")
    b.move(*p["cab"])
    b.cadeia([(0, 3.4, 6.6 + s, 1.9), (0, 4.2, 9.4 + s, 1.6)], c["colar"], "pescoco")
    b.massa((0, 4.8, 11.2 + s), (2.2, 2.4, 2.2), c["cabeca"], "cabeca")
    b.osso((0, 6.8, 10.8 + s), (0, 8.6 if b.frente() else 9.6, 10.2 + s), 1.2, 1.1, c["bico"], "bico", b=1)
    for l in LADOS:
        if b.frente() or l < 0:
            b.px((1.5 * l, 6.4, 12.0 + s) if b.frente() else (-2.0, 5.8, 11.8 + s), PRETO, 3, folga=9)
    b.move()


def coelho(b, p, c):
    pelo, claro, s = c["pelo"], c["claro"], p["sobe"]
    for l in LADOS:
        b.osso((1.6 * l, 2.6, 2.0), (1.7 * l, 3.8, 0.7), 1.0, 0.9, claro, f"mao{l}")
        b.massa((2.3 * l, -2.2, 2.6), (1.6, 3.0, 2.4), pelo, f"coxa{l}")
    b.massa((0, -1.0, 4.2 + s), (3.1, 4.4, 3.6), pelo, pitch=0.2)
    b.massa((0, -5.4, 4.2 + s), (1.6, 1.5, 1.6), claro, "rabo", dt=-1)
    b.move(*p["cab"])
    b.massa((0, 3.4, 7.4 + s), (2.5, 2.9, 2.4), pelo, "cabeca")
    b.massa((0, 5.6, 6.6 + s), (1.5, 1.2, 1.2), claro, "focinho")
    for l in LADOS:
        k = 0.7 if longe(b, l) else 1
        b.cadeia([(1.2 * l * k, 2.6, 9.0 + s, 1.0), (1.7 * l * k, 1.6, 11.6 + s, 1.1), (2.0 * l * k, 0.6, 14.2 + s, 0.5)], pelo, f"orelha{l}", dt=1 if longe(b, l) else 0)
        if b.frente():
            b.px((1.6 * l, 2.6, 11.4 + s), c["orelha"], 1, folga=9)
            b.px((1.6 * l, 2.6, 12.4 + s), c["orelha"], 1, folga=9)
            b.px((1.5 * l, 5.6, 8.2 + s), PRETO, 3, folga=9)
        elif l < 0:
            b.px((-2.2, 4.6, 8.0 + s), PRETO, 3, folga=9)
    b.px((0, 7.0, 7.2 + s), c["orelha"], 1, folga=9)
    b.move()


def lobo(b, p, c):
    """Peito fundo, cintura fina, perna comprida; juba no pescoço, sela escura nas costas e cauda cheia e baixa."""
    pelo, sela, claro, s = c["pelo"], c["sela"], c["claro"], p["sobe"]
    atras, quina = b.vista == "up", b.vista == "up_left"
    if atras:                                                                    # de costas o corpo encurta: garupa larga na frente, o resto quase escondido por ela
        b.prof = 0.20 + 0.22 * min(1.0, p["apaga"] * 1.4)                        # caído, volta a mostrar o comprimento
        b.d = np.array([0, 1.0, b.prof])
    if (b.ponta() or quina) and p["apaga"] > 0.4:                                # cai atravessado: de frente e de costas o corpo morto também mostra o flanco
        g = (-1.2 if atras else -0.6 if quina else 1.05) * min(1.0, (p["apaga"] - 0.4) / 0.4)      # sempre com a barriga para quem olha: pata no chão, nunca para cima
        b.mundo = depois(giro(0, g), b.mundo)
        b.move()
    if quina:                                                                    # na diagonal as patas do par se cobrem: abre a passada
        p = dict(p, pes=[soma(pe(p, i), d) for i, d in enumerate(((0, 3.4, 0), (0, -1.6, 0), (0, 5.0, 0), (0, 0.6, 0)))])
    inteiro(b, p, pelo, [(0, -13.5, 17.0, 5.6), (0, -8, 16.8, 5.8), (0, -2, 16.2, 6.0), (0, 4.5, 16.0, 6.8), (0, 9, 17.4, 6.2), (0, 12.5, 19.6, 4.9)] if atras else
            [(0, -13.5, 17.4, 4.9), (0, -8, 17.4, 5.2), (0, -2, 17.0, 5.5), (0, 4.5, 16.6, 6.8), (0, 9, 18.6, 6.2), (0, 12.5, 21.6, 4.9)],
            [(2.6, 6.4, 15, 4.4), (3.3, 6.6, 9.6, 2.5), (3.4, 6.2, 5.0, 1.6), (3.4, 6.8, 1.9, 1.5)],
            [(3.6, -11.0, 15.4, 4.9), (4.6, -10.4, 10.4, 3.2), (4.7, -13.0, 6.2, 1.7), (4.7, -12.0, 1.9, 1.5)] if atras else
            [(3.4, -10.4, 14.4, 5.4), (4.0, -9.8, 10.2, 3.6), (3.8, -11.4, 6.2, 1.7), (3.6, -10.8, 1.9, 1.3)] if quina else
            [(2.7, -11.0, 16, 5.0), (3.4, -9.6, 10.6, 3.2), (3.7, -13.6, 6.2, 1.6), (3.7, -12.4, 1.9, 1.5)],
            lambda r, z, h, m, i: b.massa((r, z + 1.3, h + 1.5), (1.6, 2.0, 1.4) if quina else (2.0, 2.7, 1.5), c["pata"], m, dt=1 if m != "corpo" else 0))
    b.mancha([(0, -5, 22.4 + s, 4.6, 8.5, 3.0), (0, 4.5, 23.4 + s, 5.6, 7.0, 4.0)] if atras else [(0, -7, 23.4 + s, 6.0, 9.5, 4.4), (0, 4.5, 24.4 + s, 6.4, 7.0, 4.0)], sela)
    b.mancha([(0, 6.5, 9.4 + s, 5.0, 6.5, 3.6), (0, -5, 11.4 + s, 4.0, 7.0, 1.6)], claro)
    a, v = p["cauda"], p["varre"]                                                # cauda: levanta e varre
    pt = [(0, -16.5, 18.4 + s, 2.0), (v * 1.5, -20.5, 16.4 + a * 3 + s, 2.9), (v * 3.5, -23.4, 12.0 + a * 9 + s, 3.1), (v * 5, -24.6, 7.6 + a * 15 + s, 1.0)]
    if b.vista == "up":                                                          # de costas ela cai entre as pernas, sem passar do pé
        pt = [(0, -17.5, 19.0 + s, 1.6), (0.4 + v * 2, -20.0, 15.6 + a * 3 + s, 2.3), (0.8 + v * 4, -20.6, 10.8 + a * 8 + s, 2.6), (1.0 + v * 6, -20.2, 6.0 + a * 13 + s, 0.9)]
        b.mancha([(0, -18.0, 12.0 + s, 3.6, 5.0, 7.5)], pelo, 2)                 # o vão atrás da cauda, na sombra
    b.cadeia(pt, pelo, "cauda", dt=-1 if atras else 0 if b.costas else 1, marcas=[(lambda u, h: u > 0.66, sela, 2)])
    cab = list(p["cab"]) + [0] * (6 - len(p["cab"]))
    if b.costas:                                                                 # de costas a cabeça iria parar em cima do corpo: leva-a mais baixa
        cab = soma(cab, (0, -1.0, -3.6, 0, 0, 0) if atras else (0, -1.5, -3.4, 0, 0, 0))
    b.move(*cab, eixo=(0, 9, 18))
    b.cadeia([(0, 8.5, 18.0 + s, 6.2), (0, 12.0, 21.4 + s, 5.6), (0, 14.0, 24.0 + s, 4.4)], pelo, "juba")
    b.mancha([(0, 15.0, 16.5 + s, 5.0, 4.6, 5.0)], claro, m="juba")
    b.mancha([(0, 7.0, 26.0 + s, 5.0, 6.4, 3.6)], sela, m="juba")
    b.massa((0, 16.6, 25.4 + s), (4.7, 4.6, 4.3), pelo, "cabeca", dt=-1 if b.vista == "up" else 0)
    for l in LADOS:                                                             # bochecha peluda
        b.osso((3.4 * l, 16.6, 24.4 + s), (4.9 * l, 14.2, 21.6 + s), 2.3, 0.8, claro if not b.costas else pelo, "cabeca")
        k = 0.42 if longe(b, l) else 1
        z = 1.8 if longe(b, l) else 0
        b.osso((2.9 * l * k, 14.8 + z, 28.2 + s), ((3.7 + 1.6 * p["ouvido"]) * l * k, 13.8 + z - 1.8 * p["ouvido"], 32.6 - 0.7 * z - 2.6 * p["ouvido"] + s), 2.3, 0.7, pelo, f"orelha{l}", dt=-1 if l < 0 else 0)
        if b.vista == "up":
            b.osso((3.0 * l, 12.4, 27.4 + s), (4.4 * l, 12.0, 32.4 + s), 2.4, 0.6, sela, f"orelha{l}", dt=1)
        if b.frente():
            b.linha([(3.1 * l, 16.4, 28.8 + s), (3.5 * l, 15.8, 30.8 + s)], sela, 2, folga=9)
    b.osso((0, 19.0, 24.2 + s), (0, 25.0, 23.0 + s), 2.9, 1.8, claro, "focinho", marcas=[(lambda u, h: h > 0.62, pelo, None)])
    if p["boca"]:
        b.osso((0, 19.0, 22.2 + s), (0, 23.6 - p["boca"], 21.4 - 2.6 * p["boca"] + s), 1.9, 1.1, claro, "queixo", dt=1)
        b.linha([(0, 21.0, 21.4 + s), (0, 23.8, 21.4 - 0.8 * p["boca"] + s)], BOCA, 1, folga=9)
    b.massa((0, 26.4, 23.7 + s), (1.3, 1.0, 1.1), PRETO, "nariz")
    vivo = p["apaga"] < 0.5
    if b.frente():
        for l in LADOS:
            b.px((2.5 * l, 20.4, 26.4 + s), c["olho"] if vivo else PRETO, 1, folga=9)
            b.px((3.5 * l, 20.4, 27.4 + s), sela, 3, folga=9)
            b.px((2.5 * l, 20.4, 27.4 + s), sela, 3, folga=9)
        b.linha([(-0.9, 25.6, 21.4 + s), (0.9, 25.6, 21.4 + s)], PRETO, 2, folga=9)
    else:
        b.px((-4.2, 19.0, 26.4 + s), c["olho"] if vivo else PRETO, 1, folga=9)
        b.px((-4.2, 19.0, 26.4 + s), PRETO, 2, dx=1, folga=9)
        b.px((-4.2, 19.0, 27.4 + s), sela, 3, folga=9)
        b.px((-4.2, 19.0, 27.4 + s), sela, 3, dx=1, folga=9)
        b.linha([(-1.8, 25.0, 21.8 + s), (-2.6, 21.0, 21.8 + s)], PRETO, 2, folga=9)
    b.move()


# ─── Espécies e subespécies (dado) ───────────────────────────────────────────

PARDO = ((168, 124, 88), (134, 92, 66), (101, 67, 56), (70, 47, 48))
ROSA = ((214, 150, 128), (186, 112, 100), (140, 78, 78), (92, 52, 60))

ESPECIES = {
    "javali": dict(nome="Javali de espinho", lugar="campina, prado, colinas", bioma="grass", fn=javali, prof=0.45, altura=26, garupa=(0, -10, 13), tomba=(7, 0, 0), lado=dict(pes=((0, 1, 0), (0, -1, 0), (0, 4.5, 0), (0, -2, 0))), subs={
        "pardo": dict(pelo=PARDO, crina=((104, 82, 78), (77, 58, 60), (54, 42, 50), (40, 30, 40)), focinho=ROSA),
        "rubro": dict(pelo=((206, 112, 78), (168, 74, 54), (124, 50, 50), (82, 36, 44)), crina=((110, 60, 60), (77, 40, 48), (54, 30, 42), (40, 24, 36)),
                      focinho=ROSA, longo=1)}),
    "escorpiao": dict(nome="Escorpião", lugar="deserto, planície vermelha", bioma="desert", fn=escorpiao, prof=0.58, altura=36, tomba=(0, 0, 5), subs={
        "de vidro": dict(casco=((206, 128, 58), (146, 80, 44), (100, 52, 40), (64, 34, 38)), perna=((116, 62, 48), (84, 44, 42), (60, 32, 38), (44, 24, 34)), garra=((214, 142, 70), (150, 84, 48), (102, 54, 42), (66, 36, 40)),
                         ferrao=L_BRASA, olho=(PRETO[2], PRETO[2])),
        "negro": dict(caco=((226, 242, 232), (142, 176, 164), (86, 116, 120), (54, 70, 86)), casco=((116, 110, 128), (76, 70, 90), (54, 46, 66), (40, 32, 48)), perna=((104, 98, 118), (72, 66, 86), (52, 44, 62), (38, 30, 46)), garra=((132, 126, 142), (92, 84, 104), (64, 56, 76), (46, 38, 54)),
                      ferrao=((200, 206, 108), (150, 162, 70), (100, 112, 56), (66, 74, 48)), olho=OLHO_RUBRO, cauda=1.25)}),
    "sapo": dict(nome="Sapo do brejo", lugar="pântano", bioma="swamp", fn=sapo, prof=0.5, altura=21, subs={
        "do brejo": dict(pele=((176, 170, 92), (138, 138, 66), (98, 104, 52), (64, 72, 46)), barriga=((230, 214, 164), (212, 190, 138), (172, 146, 104), (124, 100, 80)),
                         verruga=((150, 120, 70), (116, 88, 56), (88, 64, 50), (64, 46, 44))),
        "venenoso": dict(pele=((128, 116, 156), (92, 80, 124), (66, 56, 94), (46, 38, 66)), barriga=((228, 196, 150), (206, 160, 112), (160, 112, 88), (112, 76, 72)),
                         verruga=((242, 178, 92), (222, 136, 62), (170, 88, 54), (112, 56, 52)), crista=1)}),
    "salamandra": dict(nome="Salamandra", lugar="cinzas, vulcões", bioma="ash", fn=salamandra, prof=0.6, altura=11, subs={
        "rubra": dict(pele=((142, 66, 62), (104, 44, 50), (72, 34, 46), (48, 27, 40)), brasa=L_FOGO),
        "azul": dict(pele=((92, 112, 150), (62, 78, 116), (46, 54, 86), (36, 38, 62)), brasa=((214, 240, 232), (136, 208, 214), (88, 156, 184), (62, 108, 148)), crista=1)}),
    "urso": dict(nome="Urso", lugar="floresta, neve", bioma="forest", fn=urso, prof=0.42, altura=34, garupa=(0, -14, 15), tomba=(9, 0, 0), pose=dict(sobe=1.8), lado=dict(pes=((0, 2, 0), (0, 2, 0), (-1.5, 4, 0), (0, -2.5, 0))), subs={
        "pardo": dict(pelo=((160, 112, 80), (124, 82, 62), (92, 60, 52), (62, 42, 46)), focinho=((206, 166, 124), (178, 134, 98), (138, 98, 78), (100, 70, 62))),
        "branco": dict(pelo=((240, 238, 226), (216, 216, 208), (170, 178, 186), (124, 134, 152)), focinho=((228, 220, 204), (200, 190, 178), (158, 152, 152), (120, 116, 126)),
                       corcova=0, olho=PRETO)}),
    "aranha": dict(nome="Aranha", lugar="mata escura, mina", bioma="darkwood", fn=aranha, prof=0.52, altura=18, garupa=(0, -1, 7), tomba=(0, 0, 8), subs={
        "parda": dict(corpo=((162, 122, 92), (124, 88, 70), (90, 62, 58), (60, 42, 48)), perna=((142, 106, 84), (106, 76, 66), (78, 54, 54), (54, 38, 46)),
                      anel=((206, 172, 122), (176, 138, 98), (132, 98, 78)), marca=((226, 200, 148), (200, 164, 112), (152, 116, 86), (104, 76, 66)), olho=OLHO_RUBRO),
        "viúva": dict(corpo=((112, 100, 124), (62, 52, 72), (44, 36, 54), (32, 26, 40)), perna=((92, 82, 104), (56, 48, 66), (42, 34, 50), (32, 26, 40)),
                      anel=((92, 82, 104), (56, 48, 66), (42, 34, 50)), marca=((226, 104, 84), (192, 56, 56), (140, 40, 50), (92, 32, 46)), olho=OLHO_RUBRO, abdome=1.18),
        "de cristal": dict(corpo=((156, 160, 176), (112, 116, 140), (80, 82, 108), (56, 54, 78)), perna=((140, 144, 164), (98, 102, 126), (70, 72, 96), (50, 48, 70)),
                           anel=((206, 238, 236), (150, 208, 216), (106, 160, 184)), marca=((226, 246, 242), (160, 216, 222), (106, 164, 190), (76, 116, 156)),
                           olho=((226, 246, 242), (150, 214, 220), (46, 34, 47)),
                           cristais=((0, -8, 15, 0, -2, 9, 2.4), (4.5, -10, 14, 3.5, -2, 6, 1.9), (-4.5, -10, 14, -3.5, -2, 6, 1.9), (2, -15, 13, 1.5, -5, 5, 1.8), (-2.5, -4, 14.5, -1.5, 1, 5, 1.6)))}),
    "morcego": dict(nome="Morcego", lugar="mina, ruínas, à noite", bioma="rock", fn=morcego, prof=0.4, altura=16, voa=1, garupa=(0, 0, 19), tomba=(0, 0, 19), pose=dict(asa=0.35), lado=dict(asa=0.95), subs={
        "de fumaça": dict(pelo=((104, 88, 104), (74, 60, 78), (54, 42, 60), (38, 29, 44)), couro=((96, 76, 94), (70, 54, 72), (52, 40, 57), (38, 29, 44)),
                          peito=((104, 88, 104), (74, 60, 78), (54, 42, 60), (38, 29, 44)), olho=L_BRASA),
        "de cinza": dict(pelo=((112, 106, 112), (80, 74, 84), (58, 52, 64), (42, 36, 48)), couro=((210, 112, 72), (164, 72, 56), (118, 50, 50), (76, 36, 44)),
                         peito=((156, 148, 148), (124, 116, 120), (90, 84, 92), (64, 58, 70)), olho=((252, 214, 122), (240, 150, 70), (46, 34, 47))),
        "branco": dict(pelo=((240, 236, 224), (212, 208, 204), (166, 166, 178), (120, 120, 142)), couro=((206, 170, 168), (176, 138, 144), (134, 104, 120), (96, 74, 96)),
                       peito=((244, 228, 206), (226, 200, 184), (184, 152, 150), (136, 110, 122)), olho=OLHO_RUBRO)}),
    "caranguejo": dict(nome="Caranguejo", lugar="litoral, mangue", bioma="desert", fn=caranguejo, prof=0.55, altura=20, tomba=(0, 0, 7), garupa=(0, 0, 6), subs={
        "da costa": dict(casco=((226, 132, 94), (190, 86, 66), (140, 56, 56), (92, 40, 50)), ventre=((230, 206, 164), (206, 172, 134), (160, 122, 104), (112, 82, 82)),
                         pinta=((240, 200, 144), (226, 166, 112), (180, 116, 86), (124, 76, 70))),
        "de coral": dict(casco=((116, 158, 160), (78, 118, 130), (56, 84, 104), (42, 56, 78)), ventre=((220, 214, 190), (190, 180, 162), (146, 134, 130), (102, 92, 102)),
                         pinta=((244, 186, 170), (222, 134, 130), (172, 90, 104), (118, 62, 84)),
                         coral=((-5, -3, 13, -2.5, 0, 8, 1.6), (4, -4, 13, 2, -1, 9.5, 1.8), (0, 2, 13.5, -0.5, 0, 5, 1.4)))}),
    "jacare": dict(nome="Jacaré", lugar="pântano, rios", bioma="swamp", fn=jacare, prof=0.6, altura=13, tomba=(0, 0, 6), garupa=(0, -8, 4), subs={
        "do mangue": dict(couro=((146, 152, 104), (108, 118, 80), (76, 88, 66), (50, 60, 54)), ventre=((224, 208, 158), (196, 176, 130), (150, 130, 102), (106, 90, 80)), olho=L_OVO),
        "pálido": dict(couro=((238, 230, 214), (210, 200, 188), (166, 156, 158), (120, 110, 124)), ventre=((244, 214, 194), (222, 180, 164), (176, 134, 130), (126, 94, 104)), olho=OLHO_RUBRO)}),
    "besouro": dict(nome="Besouro couraçado", lugar="planície vermelha, cinzas, mina", bioma="redland", fn=besouro, prof=0.56, altura=23, tomba=(0, 0, 6), garupa=(0, -3, 5), subs={
        "de ferro": dict(ferro=((190, 200, 208), (122, 134, 150), (84, 92, 112), (56, 58, 78)), filete=((236, 204, 140), (200, 150, 92), (148, 100, 72), (100, 66, 60)),
                         sulco=(None, 3), fenda=(None, 3), olho=OLHO_AMAR),
        "de brasa": dict(ferro=((130, 112, 118), (84, 70, 80), (60, 48, 60), (44, 34, 46)), filete=((240, 160, 96), (206, 100, 62), (150, 62, 54), (96, 42, 50)),
                         sulco=(((250, 200, 110), (236, 140, 66)), 1), fenda=(((252, 222, 140), (246, 178, 84)), 0), olho=((252, 222, 140), (240, 150, 70)))}),
    "verme": dict(nome="Verme da areia", lugar="deserto", bioma="desert", fn=verme, prof=0.42, garupa=(0, -3, 0), altura=46, subs={
        "da areia": dict(couro=((214, 160, 118), (178, 116, 88), (134, 78, 70), (90, 50, 56)), gancho=((150, 96, 78), (112, 66, 62), (80, 46, 52), (54, 32, 44)),
                         terra=((236, 200, 138), (214, 166, 108), (178, 130, 88), (134, 94, 72))),
        "das cinzas": dict(couro=((150, 140, 146), (108, 98, 108), (76, 66, 80), (212, 104, 52)), gancho=((236, 160, 90), (200, 98, 60), (140, 60, 52), (90, 42, 48)),
                           terra=((112, 102, 104), (82, 74, 78), (62, 54, 60), (46, 40, 46)), brilho=0)}),
    "grifo": dict(nome="Grifo", lugar="montanha, colinas", bioma="hills", fn=grifo, prof=0.42, altura=42, soma=1, garupa=(0, -12, 15), tomba=(0, -4, 14), lado=dict(pes=((0, 0, 0), (0, 0, 0), (0, 4, 0), (0, -2, 0))), subs={
        "dourado": dict(leao=((226, 180, 112), (194, 142, 82), (150, 102, 68), (104, 68, 58)), pena=((134, 138, 162), (94, 98, 128), (66, 70, 100), (46, 48, 74)),
                        remige=((98, 106, 142), (68, 74, 108), (50, 54, 82), (38, 40, 62)), cabeca=((244, 236, 214), (222, 206, 178), (180, 158, 138), (130, 108, 104)),
                        ouro=((244, 200, 104), (220, 158, 66), (166, 108, 56), (112, 70, 52)), olho=L_RAIO),
        "da neve": dict(leao=((226, 228, 232), (192, 196, 208), (146, 152, 174), (102, 106, 134)), pena=((176, 186, 206), (134, 146, 174), (98, 108, 140), (70, 76, 106)),
                        remige=((142, 154, 184), (102, 114, 148), (74, 82, 116), (54, 58, 88)), cabeca=((248, 248, 240), (226, 228, 228), (180, 188, 202), (130, 138, 162)),
                        ouro=((214, 190, 146), (178, 146, 106), (132, 102, 84), (92, 70, 68)), olho=((180, 232, 240), (110, 184, 214)), orelha=1.7)}),
    "troll": dict(nome="Troll", lugar="montanha, neve", bioma="rock", fn=troll, prof=0.32, altura=46, soma=1, garupa=(0, -2, 15), tomba=(0, 0, 0), lado=dict(pes=((0, 6, 0), (3, -13, 5), (0, 5, 0), (0, -3, 0))), subs={
        "de pedra": dict(pele=((164, 172, 176), (124, 134, 146), (88, 96, 116), (58, 62, 84)), musgo=((142, 152, 84), (104, 118, 62), (72, 86, 54), (50, 62, 50)),
                         pedra=((178, 168, 156), (138, 128, 124), (100, 92, 98), (70, 62, 74)), olho=L_FRIO, runa=L_FRIO),
        "de gelo": dict(pele=((186, 206, 222), (138, 164, 194), (98, 120, 158), (66, 80, 118)), musgo=((240, 242, 240), (208, 216, 222), (160, 174, 194), (114, 126, 156)),
                        pedra=((236, 250, 248), (176, 222, 232), (120, 172, 202), (84, 124, 164)), olho=((252, 222, 140), (232, 150, 84)), gelo=1)}),
    "espectro": dict(nome="Espectro", lugar="terras amaldiçoadas, à noite", bioma="cursed", fn=espectro, prof=0.36, altura=42, voa=1, garupa=(0, -1, 20), tomba=(0, 0, 20), subs={
        "pálido": dict(veu=((222, 230, 218), (178, 194, 190), (130, 148, 156), (90, 104, 122)), vazio=((64, 58, 78), (48, 42, 62), (36, 30, 48)),
                       olho=((236, 250, 214), (170, 214, 176), (28, 22, 38))),
        "sombrio": dict(veu=((112, 100, 134), (78, 68, 100), (56, 46, 76), (40, 32, 56)), vazio=((40, 30, 48), (30, 22, 40), (24, 18, 34)),
                        olho=((252, 170, 130), (220, 84, 70), (20, 14, 28)), galhada=1)}),
    "planta": dict(nome="Planta carnívora", lugar="floresta, pântano", bioma="forest", fn=planta, prof=0.45, altura=38, garupa=(0, -3, 0), subs={
        "verde": dict(verde=((168, 184, 92), (120, 148, 70), (80, 108, 60), (54, 76, 54)), carne=((226, 122, 106), (190, 74, 74), (134, 48, 60), (82, 34, 50))),
        "roxa": dict(verde=((164, 124, 168), (120, 84, 134), (84, 58, 102), (58, 42, 76)), carne=((240, 190, 110), (222, 144, 74), (164, 90, 60), (106, 54, 54)),
                     pinta=((226, 186, 200), (196, 144, 174), (150, 100, 140)), broto=1)}),
}


ANIMAIS = {
    "vaca": dict(nome="Vaca", fn=vaca, prof=0.42, lado=dict(pes=((0, 1, 0), (0, 0, 0), (-2.5, 2, 0), (0, -1, 0))), subs={
        "malhada": dict(pelo=((242, 234, 214), (220, 206, 184), (176, 158, 146), (128, 112, 114)), malha=((128, 90, 76), (92, 62, 58), (66, 44, 48), (46, 32, 40)), focinho=ROSA)}),
    "porco": dict(nome="Porco", fn=porco, prof=0.44, lado=dict(pes=((0, 1, 0), (0, 0, 0), (0, 3, 0), (0, -1, 0))), subs={
        "rosado": dict(pelo=((240, 190, 166), (220, 156, 138), (178, 112, 108), (128, 76, 84)), focinho=((224, 150, 138), (198, 118, 114), (152, 84, 90), (104, 58, 70)), casco=((140, 100, 92), (106, 74, 74), (76, 54, 60), (54, 40, 48)))}),
    "ovelha": dict(nome="Ovelha", fn=ovelha, prof=0.44, lado=dict(pes=((0, 1, 0), (0, 0, 0), (0, 3, 0), (0, -1, 0))), subs={
        "branca": dict(la=((246, 240, 222), (224, 214, 196), (182, 170, 164), (136, 126, 134)), rosto=((112, 92, 88), (80, 64, 66), (58, 46, 52), (42, 34, 42)), olho=OSSO)}),
    "cabra": dict(nome="Cabra", fn=cabra, prof=0.42, lado=dict(pes=((0, 1, 0), (0, 0, 0), (-2.0, 3.4, 0), (0, -1, 0))), subs={
        "parda": dict(pelo=((228, 200, 160), (200, 164, 124), (154, 118, 96), (108, 80, 76)), dorso=((136, 98, 78), (102, 70, 62), (74, 50, 52), (52, 36, 44)), chifre=((168, 150, 132), (130, 112, 104), (92, 78, 80), (64, 54, 60)))}),
    "veado": dict(nome="Veado", fn=veado, prof=0.40, lado=dict(pes=((0, 1, 0), (0, 0, 0), (-2.5, 1.5, 0), (0, -1.5, 0))), subs={
        "pintado": dict(pelo=((206, 142, 92), (172, 108, 70), (126, 76, 60), (86, 52, 52)), claro=((242, 226, 190), (220, 196, 158), (172, 146, 124), (120, 100, 96)), galhada=((214, 190, 150), (176, 148, 118), (130, 104, 92), (90, 70, 72)))}),
    "coelho": dict(nome="Coelho", fn=coelho, prof=0.42, subs={
        "do mato": dict(pelo=((182, 156, 130), (146, 120, 102), (106, 86, 80), (74, 60, 62)), claro=((240, 230, 210), (216, 200, 178), (168, 150, 140), (120, 106, 106)), orelha=ROSA)}),
    "lobo": dict(nome="Lobo", lugar="mata, mata escura, colinas, rocha, neve", bioma="forest", fn=lobo, prof=0.42, altura=30, garupa=(0, -11, 13), tomba=(4, 0, 0), lado=dict(pes=((0, 1, 0), (0, -0.5, 0), (-2.2, 3.6, 0), (0, -1.5, 0))), subs={
        "cinza": dict(pelo=((172, 166, 158), (132, 126, 124), (94, 88, 96), (62, 56, 70)), sela=((112, 104, 108), (82, 74, 82), (60, 52, 64), (42, 36, 48)),
                      claro=((226, 216, 196), (196, 184, 168), (148, 138, 134), (104, 94, 100)), pata=((206, 196, 178), (172, 162, 150), (126, 116, 118), (84, 76, 86)), olho=OLHO_AMAR),
        "branco": dict(pelo=((240, 238, 226), (216, 216, 208), (170, 178, 186), (124, 134, 152)), sela=((212, 210, 204), (186, 188, 188), (146, 154, 166), (106, 114, 134)),
                       claro=((246, 242, 230), (228, 224, 212), (184, 186, 188), (136, 142, 156)), pata=((236, 232, 220), (208, 208, 202), (162, 170, 180), (118, 126, 146)), olho=OLHO_AMAR),
        "negro": dict(pelo=((134, 126, 142), (90, 82, 98), (63, 55, 72), (44, 37, 54)), sela=((102, 94, 114), (68, 60, 78), (50, 42, 60), (36, 30, 46)),
                      claro=((158, 146, 150), (118, 107, 116), (82, 72, 86), (56, 48, 64)), pata=((122, 113, 128), (86, 77, 92), (61, 53, 69), (44, 37, 54)), olho=OLHO_AMAR)}),
    "galinha": dict(nome="Galinha", fn=galinha, prof=0.42, subs={
        "branca": dict(pena=((246, 238, 218), (226, 212, 188), (180, 162, 148), (130, 114, 114)), cauda=((224, 208, 184), (190, 170, 152), (144, 124, 120), (104, 88, 94)),
                       bico=((244, 200, 104), (224, 160, 66), (166, 108, 56)), crista=((222, 100, 82), (190, 62, 56), (134, 42, 50)))}),
    "pato": dict(nome="Pato", fn=pato, prof=0.42, subs={
        "de brejo": dict(pena=((214, 204, 188), (178, 166, 154), (132, 122, 120), (92, 84, 90)), asa=((158, 132, 112), (122, 98, 88), (88, 70, 70), (62, 50, 56)), peito=((158, 104, 78), (122, 76, 62), (88, 54, 52), (62, 40, 44)),
                         colar=((244, 238, 222), (222, 214, 198), (172, 164, 158), (124, 116, 120)), cabeca=((112, 152, 104), (70, 110, 82), (48, 78, 68), (36, 54, 56)), bico=((244, 200, 104), (224, 160, 66), (166, 108, 56)))}),
}


# Quem existe nas duas versões: a receita do monstro sem a magia (comum=1), em tamanho de bicho (esc).
COMUNS = {
    "javali": dict(nome="Javali", esc=0.80, lado=dict(pes=((0, 1, 0), (0, 0, 0), (-3.0, 2.5, 0), (0, -1, 0)))),
    "urso": dict(nome="Urso", esc=0.92, lado=dict(pes=((0, 1, 0), (0, 0, 0), (-4.0, 3.5, 0), (0, -1.5, 0)))),
    "jacare": dict(nome="Jacaré", esc=0.88, cor=dict(olho=OLHO_AMAR)),
    "caranguejo": dict(nome="Caranguejo", esc=0.40, pressa=1.6),              # bicho pequeno mexe as pernas mais depressa
}


def monta(especie, vista, sub=None, comum=False, tela=None, **pose):
    e = ESPECIES.get(especie) or ANIMAIS[especie]
    c = e["subs"][sub or next(iter(e["subs"]))]
    if comum:
        c = {**c, **COMUNS[especie].get("cor", {}), "comum": 1}
    b = Bicho(vista, e["prof"], *(tela or ()), esc=COMUNS[especie]["esc"] if comum else 1.0)
    lado = {} if vista in ("down", "up") else e.get("lado", {})               # de lado as pernas se abrem, para as quatro aparecerem
    if comum and lado:
        lado = COMUNS[especie].get("lado", lado)
    p = {**BASE, **e.get("pose", {}), **lado, **pose}
    if e.get("soma") and lado:                                               # a perna aberta de lado vale em toda pose (abre = quanto dela)
        q, a = pose.get("pes") or (), p["abre"]
        p["pes"] = tuple(tuple(x * a + y for x, y in zip(u, q[i] if i < len(q) else (0, 0, 0))) for i, u in enumerate(lado["pes"]))
    pr, rl, yw, *m = p["mundo"]
    tp, tr, ty, *t = p["tronco"]
    b.pose(giro(pr, yw, rl, e.get("tomba", (0, 0, 0)), m), giro(tp, ty, tr, e.get("garupa", (0, 0, 0)), t), p["amassa"][:3])
    e["fn"](b, p, c)
    return b
