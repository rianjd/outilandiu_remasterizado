#!/usr/bin/env python3
"""Os dois momentos do Éter que se mexem na mina de Brasa (docs/agentes/resumos/ficha_mina_eter.md):

  morcego   o bicho comum que bebe da água escura e vira o morcego de fumaça. É a receita `morcego` de monstros.py e o voo
            de monstros_anim.py; o que muda é o tamanho, a cor do pelo e quanto da fumaça já saiu. Nada das folhas atuais muda
  mao       o clarão que sobe do chão pelo braço e sai pela palma, por cima de qualquer corpo (âncora = a mão que o corpo já traz)

Uso: python3 tools/sprites/eter_fx.py [pasta]      (sem pasta, images/sprites/fx)
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

import monstros as M
import monstros_anim as A
from monstros_motor import Bicho, giro

AQUI = os.path.dirname(os.path.abspath(__file__))
FX = os.path.join(AQUI, "..", "..", "images", "sprites", "fx")
sen, cos, PI2, vai = math.sin, math.cos, 2 * math.pi, A.vai
W, H, OX, OY = 220, 190, 110, 130

# ─── O morcego ───────────────────────────────────────────────────────────────
FUMACA = M.ESPECIES["morcego"]["subs"]["de fumaça"]
PARDO = dict(pelo=((176, 142, 108), (138, 106, 82), (100, 74, 62), (66, 49, 47)), couro=((116, 86, 88), (88, 64, 70), (64, 47, 56), (44, 33, 42)),
             peito=((186, 156, 122), (150, 120, 96), (110, 84, 72), (76, 58, 56)))
OLHO = dict(preto=((210, 196, 176), (40, 30, 36), (30, 24, 30)), azul=M.L_FRIO)
VOO = A.ACOES["morcego"]()


def tinge(k):
    """a cor do pelo a caminho da fumaça"""
    return {q: tuple(tuple(int(round(a + (b - a) * k)) for a, b in zip(u, v)) for u, v in zip(PARDO[q], FUMACA[q])) for q in PARDO}


def morcego(vista, esc, cor, fumo, olho, **pose):
    """um quadro: esc = tamanho; cor = 0 pardo, 1 de fumaça; fumo = quanto da fumaça saiu; olho = preto, azul ou fechado"""
    e, c = M.ESPECIES["morcego"], tinge(cor)
    c["olho"] = OLHO.get(olho) or (c["pelo"][2],) * 3
    b = Bicho(vista, e["prof"], W, H, OX, OY, esc=esc)
    p = {**M.BASE, **e["pose"], **pose}
    pr, rl, yw, *m = p["mundo"]
    tp, tr, ty, *t = p["tronco"]
    b.pose(giro(pr, yw, rl, e["tomba"], m), giro(tp, ty, tr, e["garupa"], t), p["amassa"][:3])
    cheia = b.massa

    def massa(q, raio, mat, *a, **k):
        if mat is M.FUMO:
            raio = tuple(x * fumo for x in raio)
            if min(raio) < 0.45:
                return None
        return cheia(q, raio, mat, *a, **k)
    b.massa = massa
    for l in M.LADOS:                                                        # o pé miúdo, que a fumaça esconde no outro
        b.osso((1.8 * l, 0, 14.5 + p["sobe"]), (2.2 * l, 0.8, 11.2 + p["sobe"]), 1.0 * (1 - fumo * 0.9), 0.6, c["couro"], f"pe{l}")
    e["fn"](b, p, c)
    return b.fim().copy()


def roteiro():
    """[(duração, estado, x, y, vista, tamanho, cor, fumaça, olho, luz, pose)]: x, y em px da tela a partir da beira d'água; luz = por onde
    ela já passou no corpo (0 na cabeça, 1 na cauda)"""
    q = []
    bate = VOO["walk"][2]
    paira = VOO["idle"][2]
    chao = lambda u, h=0.0, **m: dict(dict(mundo=(-0.80 + 0.12 * u, 0.10 * sen(u * 5), 0, 0, 0, -12.6 + 0.7 * u + h), asa=0.1 - 1.3 * u, dobra=0.75 - 0.5 * u, varre=0.95 - 0.5 * u, ponta=-0.4,
                                           cab=(0, 0, 0, 0.42 - 0.28 * u, 0, 0), ouvido=0.05 + 0.15 * u), **m)
    # arrasta: estica o punho, segura e puxa o corpo; dois puxões, o último mais curto
    x = 30.0
    for passo in (12, 10):
        for u, k, d in ((0.45, 0.0, 1.6), (0.75, 0.45, 0.8), (1.2, 0.40, 1.0), (0.8, 0.15, 0.8)):
            x -= passo * k
            q.append((d, "arrasta", x, 0, "left", 0.86, 0, 0, "preto", None, chao(u)))
    # bebe: baixa a cabeça e engole duas vezes
    for d, c, e in ((1, -0.02, 0.1), (1.6, -0.34, 0.2), (1.2, -0.14, 0.1), (1.6, -0.38, 0.2), (1.4, -0.20, 0.1)):
        q.append((d, "bebe", x, 0, "left", 0.86, 0, 0, "preto", None, chao(1.0, cab=(0, 0.8, 0, c, 0, 0), ouvido=e)))
    # a luz passa por ele, da boca para a cauda: ergue-se num estremeço
    for k in range(5):
        t = k / 4
        q.append((1, "luz", x + (k % 2) * 0.8, 0, "left", 0.86 + 0.06 * t, 0.12 * t, 0.0, "preto", 0.05 + 0.95 * t,
                  chao(1.0 - 0.7 * t, 1.5 * t, cab=(0, 0, 0, 0.1 + 0.5 * t, 0, 0), ouvido=0.2 - 0.2 * t, asa=-1.1 + 1.6 * t, boca=0.9 * t, tronco=(0.15 * t, 0, 0, 0, 0, 0))))
    # incha: aos trancos, e a fumaça sai pelo couro antes de a cor virar
    for k, (d, v, e, cor, f, h, treme) in enumerate(((1, "left", 0.98, 0.22, 0.45, -10, 1), (0.8, "down_left", 0.92, 0.32, 0.75, -9, -1), (1, "down_left", 1.14, 0.52, 1.15, -7, 1),
                                                     (0.8, "down", 1.04, 0.66, 1.0, -6, -1), (1, "down", 1.26, 0.84, 1.35, -4, 1), (0.9, "down", 1.12, 0.95, 1.2, -3, -1))):
        c = k / 5
        q.append((d, "incha", x - 2 * c + treme, 0, v, e, cor, f, "fechado", None,
                  dict(mundo=(-0.35 * (1 - c), 0.10 * treme, 0, 0, 0, h), asa=0.2 + 0.25 * treme, dobra=0.75 - 0.25 * c, varre=0.8 - 0.4 * c, ponta=-0.3, cab=(0, 0, -1.0, -0.35 + 0.1 * treme, 0, 0),
                       ouvido=0.6 - 0.3 * c, onda=1.4, fase=k * 0.23, boca=0.2)))
    # abre os olhos: sobe um palmo, para no ar, de frente para quem olha
    for k, (d, h, a, olho, b) in enumerate(((1.2, 0, 1.3, "fechado", 0.0), (0.8, 2, 0.9, "azul", 0.2), (3.0, 3, 1.5, "azul", 1.1))):
        q.append((d, "olhos", x - 2, 0, "down", 1.08 - 0.03 * k, 1, 1.1, olho, None, dict(mundo=(0, 0, 0, 0, 0, h), asa=a, ponta=0.3, dobra=0.1, boca=b, onda=1.2, fase=k * 0.3, cauda=0.0)))
    for k in (3, 5, 7):
        q.append((0.8, "olhos", x - 2 + k * 0.6, 0, "down", 1.02, 1, 1, "azul", None, dict(paira[k][1], tronco=(0, 0.12 * (k - 5), 0, 0, 0, 0))))
    # voa torto: tomba de lado, sobe demais, bate na parede, cai um tanto e some corredor adentro
    voo = ((14, -3, .3, 0, 1), (27, -10, -.45, 1, 1), (37, -9, .5, 2, 1), (47, -19, -.35, 3, 1), (56, -29, .25, 4, 1))
    for bx, by, rola, k, d in voo:
        q.append((d, "voa", bx, by, "right", 1, 1, 1, "azul", None, dict(bate[(k * 2) % 8][1], mundo=(0, rola, 0, 0, 0, 10 - 2 * (k % 2)))))
    q.append((1.6, "bate", 60, -30, "right", 1, 1, 1.35, "azul", None, dict(mundo=(0.35, -0.5, 0, 0, 0, 9), asa=1.7, dobra=0.7, varre=0.9, ponta=-0.5, amassa=(1, 0.8, 1.08), ouvido=0.9, boca=0.8, onda=1.5)))
    q.append((1, "bate", 57, -21, "right", 1, 1, 1.2, "fechado", None, dict(mundo=(-0.2, 0.7, 0, 0, 0, 7), asa=-0.6, dobra=0.5, varre=0.4, ouvido=0.8, onda=1.4, fase=0.4)))
    for bx, by, rola, k in ((64, -12, -.4, 1), (76, -14, .35, 3), (91, -22, -.25, 5), (107, -20, .35, 7), (124, -27, -.25, 1), (142, -24, .2, 3)):
        q.append((1, "some", bx, by, "right", 1, 1, 1, "azul", None, dict(bate[k][1], mundo=(0, rola, 0, 0, 0, 10 + (k % 3)))))
    return q


ETER = np.array([(62, 108, 146), (96, 152, 180), (152, 200, 210), (212, 238, 238)])      # a luz do monolito (pedra_fluxo.FLUXO) e um tom acima
FORCA = np.array([70, 130, 195, 240])


def pinta_luz(campo):
    """campo 0..1 vira luz chapada em quatro degraus"""
    n = np.digitize(campo, (0.10, 0.34, 0.60, 0.84)) - 1
    im = np.zeros(campo.shape + (4,), np.uint8)
    m = n >= 0
    im[m, :3], im[m, 3] = ETER[n[m]], FORCA[n[m]]
    return im


def cena():
    """[(duração, estado, x, y, arte, brilho)]: o brilho é o que aparece sozinho no escuro (olhos e a luz que passa)"""
    out = []
    for d, estado, x, y, v, esc, cor, fumo, olho, luz, pose in roteiro():
        im = morcego(v, esc, cor, fumo, olho, **pose)
        br = np.zeros_like(im)
        if olho == "azul":
            sem = morcego(v, esc, cor, fumo, "fechado", **pose)
            m = (im != sem).any(-1)
            br[m] = im[m]
        if luz is not None:
            ys, xs = np.nonzero(im[..., 3])
            t = (xs - xs.min() + (ys - ys.mean()) * 0.5 + 2.2 * np.sin(ys * 0.9)) / max(1, np.ptp(xs))       # frente torta: acompanha o corpo
            tom = im[ys, xs, :3].mean(1) / im[ys, xs, :3].mean(1).max()                                     # o pelo claro acende mais que o vão
            campo = np.zeros(im.shape[:2])
            campo[ys, xs] = np.clip(1 - np.abs(t - luz) / np.where(t < luz, 0.62, 0.22), 0, 1) ** 0.8 * (0.35 + 0.62 * tom)
            br = pinta_luz(campo)
        out.append((d, estado, round(x), round(y), im, br))
    return out


# ─── O clarão na mão ─────────────────────────────────────────────────────────
MW, MH, MX, MY = 56, 48, 28, 26                                               # a célula, com a mão em (MX, MY)
# direção: que mão estica no `cast` (hands do JSON do corpo), onde ela fica a partir do pé (mediana dos 202 corpos), o ombro, para onde a luz sai
MAOS = {"down": ("main", (-6.4, -11.0), (-4.5, -14), (-0.35, 1)), "down_left": ("main", (-8.4, -12.5), (-1.5, -14), (-1, 0.45)), "left": ("main", (-8.4, -12.5), (-1.5, -14), (-1, 0)),
        "up_left": ("off", (-8.4, -12.1), (-1.5, -14), (-1, -0.45)), "up": ("main", (6.4, -13.6), (4.5, -14.5), (0.7, -1)), "up_right": ("main", (8.4, -12.1), (1.5, -14), (1, -0.45)),
        "right": ("off", (8.4, -12.5), (1.5, -14), (1, 0)), "down_right": ("off", (8.4, -12.5), (1.5, -14), (1, 0.45))}
CORPO = [0, 0, 1, 1, 2, 3, 4, 5, 5, 5, 6, 6, 6, 7, 7, 7]                       # quadro do `cast` em cada quadro do clarão
N = len(CORPO)


def fio(campo, pts, de, ate, raio, cx, cy):
    """fio de luz ao longo de pts, aceso entre `de` e `ate` (0..1 do caminho): a frente é cheia, o rabo afina até sumir"""
    p = np.array(pts, float)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    yy, xx = np.mgrid[0:campo.shape[0], 0:campo.shape[1]]
    for t in np.arange(max(0, de), min(1, ate), 0.02):
        k = ((t - de) / max(ate - de, 1e-6)) ** 0.8
        x, y = np.interp(t * s[-1], s, p[:, 0]) + cx, np.interp(t * s[-1], s, p[:, 1]) + cy
        r = raio * (0.35 + 0.65 * k)
        np.maximum(campo, np.clip(1.15 - np.hypot(xx - x, yy - y) / r, 0, 1) * (0.25 + 0.75 * k), out=campo)


def pinga(campo, x, y, r, forca=1.0, oval=1.0):
    if r > 0.4:
        yy, xx = np.mgrid[0:campo.shape[0], 0:campo.shape[1]]
        np.maximum(campo, np.clip(1.15 - np.hypot(xx - x, (yy - y) / oval) / r, 0, 1) * forca, out=campo)


def suave(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def clarao(dire):
    """sobe do pé ao ombro dando uma volta no corpo, corre pelo braço, enche a palma e escoa dela, sem pressa"""
    _, (mx, my), (ox, oy), (dx, dy) = MAOS[dire]
    lado = 1 if mx > 0 else -1
    rel = lambda x, y: (x - mx, y - my)
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n * 0.8
    sobe = [rel(-lado * 1.5, 0.5), rel(lado * 2.5, -2.5), rel(lado * 1.0, -6), rel(-lado * 1.8, -8.5), rel(-lado * 0.2, -11.5), rel(ox, oy), rel((ox + mx) / 2, (oy + my) / 2 - 0.3), (0, 0)]
    solta = [(0, 0)] + [(ux * a - uy * 2.2 * sen(a * 0.42), uy * a + ux * 1.6 * sen(a * 0.42)) for a in range(3, 22, 3)]
    out = []
    for k in range(N):
        c = np.zeros((MH, MW))
        frente = suave((k - 1) / 7.5)
        fio(c, sobe, max(0, suave((k - 4.5) / 6.5)), frente, 2.7, MX, MY)
        palma = suave((k - 7) / 2.5) * (1 - suave((k - 11) / 4))
        pinga(c, MX, MY, 4.6 * palma, 1.0)
        fio(c, solta, suave((k - 10.5) / 5), suave((k - 9) / 4.5), 2.9 * (1 - 0.55 * suave((k - 11) / 4)), MX, MY)
        for i in range(3):                                                    # gotas de luz que se soltam e somem encolhendo
            t = (k - 10 - i) / 4.5
            if 0 < t < 1:
                a = 7 + 11 * suave(t) + i * 2
                pinga(c, MX + ux * a - uy * (i - 1) * 4, MY + uy * a + ux * (i - 1) * 3 - 2.5 * t, 1.7 * (1 - t) + 0.3, 0.8)
        out.append(pinta_luz(c))
    return out


def chao():
    """no pé, a partir do chão: fios que vêm de fora, juntam-se debaixo do corpo e apagam quando a luz já subiu"""
    out = []
    raizes = [[(cos(a) * r + sen(a) * v, (sen(a) * r - cos(a) * v) * 0.45) for r, v in ((20, 7), (15, 4.5), (10, 0), (5, -2), (0, 0))] for a in (0.4, 2.3, 3.4, 5.6)]
    for k in range(N):
        c = np.zeros((MH, MW))
        for i, p in enumerate(raizes):
            fio(c, p, suave((k - 2.5 - i * 0.4) / 5), suave((k + 1 - i * 0.4) / 4.5), 1.9, MX, MY + 8)
        c *= 0.66
        poca = suave(k / 3) * (1 - suave((k - 5) / 6))
        pinga(c, MX, MY + 8, 11 * poca, 0.58, 0.42)
        pinga(c, MX, MY + 8, 6.5 * poca, 0.82, 0.42)
        out.append(pinta_luz(c))
    return out


# ─── Grava ───────────────────────────────────────────────────────────────────
def grade(quadros, col):
    h, w = quadros[0].shape[:2]
    f = np.zeros((h * math.ceil(len(quadros) / col), w * col, 4), np.uint8)
    for i, q in enumerate(quadros):
        f[i // col * h:(i // col + 1) * h, i % col * w:(i % col + 1) * w] = q
    f[f[..., 3] == 0] = 0
    return Image.fromarray(f)


def grava(pasta):
    q = cena()
    tudo = np.any([a[..., 3] | b[..., 3] for *_, a, b in q], 0)
    ys, xs = np.nonzero(tudo)
    assert xs.min() > 0 and ys.min() > 0 and xs.max() < W - 1 and ys.max() < H - 1, "morcego cortado na célula"
    c = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    acesos = [i for i, k in enumerate(q) if k[5][..., 3].any()]
    a, b = grade([k[4][c] for k in q], 8), grade([q[i][5][c] for i in acesos], 8)
    a.save(os.path.join(pasta, "mina_morcego.png"), optimize=True)
    b.save(os.path.join(pasta, "mina_morcego_brilho.png"), optimize=True)
    estados = {}
    for i, k in enumerate(q):
        estados.setdefault(k[1], [i, i])[1] = i
    json.dump({"id": "fx/mina_morcego", "cell": [int(np.ptp(xs)) + 1, int(np.ptp(ys)) + 1], "anchor": [int(OX - xs.min()), int(OY - ys.min())], "cols": 8, "frames": len(q), "fps": 12,
               "times": [k[0] for k in q], "caminho": [[k[2], k[3]] for k in q], "estados": estados, "brilho": acesos, "generated_by": "tools/sprites/eter_fx.py"},
              open(os.path.join(pasta, "mina_morcego.json"), "w"))
    linhas = {"chao": chao(), **{f"mao_{d}": clarao(d) for d in A.DIRS}}
    m = grade([k for li in linhas.values() for k in li], N)
    m.save(os.path.join(pasta, "eter_mao.png"), optimize=True)
    json.dump({"id": "fx/eter_mao", "cell": [MW, MH], "anchor": [MX, MY], "anchor_chao": [MX, MY + 8], "corpo": CORPO,
               "mao": {d: v[0] for d, v in MAOS.items()}, "sai": 10,
               "anims": {n: {"row": r, "frames": N, "fps": 12, "loop": False} for r, n in enumerate(linhas)}, "generated_by": "tools/sprites/eter_fx.py"},
              open(os.path.join(pasta, "eter_mao.json"), "w"))
    print("morcego", len(q), "quadros,", round(sum(k[0] for k in q) / 12, 2), "s;", a.size, b.size, "mao", m.size, "MB", round(sum(i.size[0] * i.size[1] * 4 for i in (a, b, m)) / 2 ** 20, 2))


if __name__ == "__main__":
    grava(sys.argv[1] if len(sys.argv) > 1 else FX)
