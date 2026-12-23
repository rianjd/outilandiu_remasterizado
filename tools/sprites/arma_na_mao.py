#!/usr/bin/env python3
"""Arma presa à mão dos bichos grandes, com o método dos humanoides (hand_anchors.py / hold_arm.py):
- o corpo é desenhado sem arma e devolve as âncoras das duas mãos (main = arma, off = a outra):
  ponto do punho, ângulo do antebraço e se a mão está à vista;
- a arma é uma peça só, de tamanho fixo, posta pela âncora no ponto do cabo e com um ângulo de tela;
- ordem: de costas atrás do corpo; de frente e de lado na frente, com o punho por cima do cabo;
- a arma é sempre da mão direita dele: a vista "right" é o esqueleto espelhado desenhado e virado;
- gira em volta da mão o mínimo para não tocar a cabeça; `medidas` guarda a prova de cada quadro."""
import math

import numpy as np
from PIL import Image

import escultor
from escultor import Tela, poeira

TROCA = {"fr": "fl", "fl": "fr", "hr": "hl", "hl": "hr"}


def espelha(q):
    """Esqueleto espelhado: direita vira esquerda (a vista "right" é esta, vista da esquerda e virada)."""
    neg = lambda v: (-v[0],) + tuple(v[1:])
    out = {}
    for k, v in q.items():
        if k in TROCA:
            out[TROCA[k]] = neg(v)
        elif k == "head":
            out[k] = neg(v)
        elif k in ("sway", "twist", "rabo"):
            out[k] = -v
        elif k == "dust":
            out[k] = [(neg(p), i, f) for p, i, f in v]
        else:
            out[k] = v
    return out


def anota(t, nome, cotovelo, punho, raio, grupo, longe=False):
    """Âncora de uma mão, já na tela (vale também com o corpo girado no tombo)."""
    c, s, dx, dy = t.giro
    gira = lambda p: (p[0] * c - p[1] * s + dx, p[0] * s + p[1] * c + dy)
    a, b = gira(cotovelo), gira(punho)
    if not hasattr(t, "ancoras"):
        t.ancoras = {}
    t.ancoras[nome] = dict(x=b[0], y=b[1], ang=math.degrees(math.atan2(a[1] - b[1], b[0] - a[0])) % 360, raio=raio, grupo=grupo, longe=longe)


def punho(t, nome):
    """Pixels do punho (palma e dedos) que ficaram à vista."""
    a = t.ancoras[nome]
    X, Y = t.xx - t.ox + 0.5, t.yy - t.oy + 0.5
    perto = (X - a["x"]) ** 2 + (Y - a["y"]) ** 2 <= (a["raio"] + 0.6) ** 2
    return perto & ((t.part == a["grupo"]) | ((t.part == -1) & (t.mat > 0)))


def _camada(t, desenha, ang, gume):
    c = Tela(t.w, t.h, t.ox, t.oy)
    a = t.ancoras["main"]
    # ponto inteiro: a peça é a mesma, pixel por pixel, enquanto o ângulo não muda
    desenha(c, math.floor(a["x"]) + 0.5, math.floor(a["y"]) + 0.5, math.radians(ang), gume)
    c.limpa()
    c.contato()
    return c


def _ligada(pontas, base):
    """Só os pixels de `pontas` que chegam até `base` sem falha (sobra do cabo solta do punho some)."""
    ve = base.copy()
    while True:
        mais = ve.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            mais |= np.roll(ve, (dy, dx), (0, 1)) & pontas
        if (mais == ve).all():
            return ve & pontas
        ve = mais


def monta(t, vista, desenha, ang, cabeca, gume=1, fixo=False, atras=False):
    """Junta corpo e arma. Devolve (imagem RGBA, ângulo usado, medidas)."""
    a, mao = t.ancoras["main"], punho(t, "main")
    X, Y = t.xx - t.ox + 0.5 - a["x"], t.yy - t.oy + 0.5 - a["y"]
    braco = np.isin(t.part, getattr(t, "partes_braco", []))

    def tenta(g):
        """(peça, onde ela aparece, posição ao longo do cabo: < 0 = ponta de baixo) no ângulo g."""
        c, r = _camada(t, desenha, g, gume), math.radians(g)
        m, ao_longo = c.mat > 0, X * math.cos(r) - Y * math.sin(r)
        if vista == "up":                                  # atrás do corpo; só a sobra do cabo passa na frente da coxa
            ve = m & ((t.mat == 0) | ((ao_longo < 0) & ~mao & ~braco & (not atras)))
        else:
            cruza = abs((g - a["ang"] + 180) % 360 - 180)         # cabo quase na linha do braço: a sobra fica por trás dele
            ve = m & ~mao & ~((ao_longo < 0) & braco & (cruza < 30))
            if vista == "left" and t.ancoras["main"]["longe"]:      # mão do outro lado: cabeça e juba cobrem a arma
                perto = np.zeros_like(t.cobre)                       # a sobra do cabo não encosta no rosto
                baixa = a["y"] > (t.yy[t.cabeca].mean() - t.oy)       # mão abaixo do rosto: a sobra passa na frente da juba
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        perto |= np.roll(t.cabeca if baixa else t.cobre, (dy, dx), (0, 1))
                ve &= ~(t.cobre & ~((ao_longo < 0) & baixa)) & ~((ao_longo < 0) & perto)
        if (mao & (t.mat > 0)).any():
            sobra = ve & (ao_longo < 0)
            ve &= ~sobra | _ligada(sobra, mao)
        return c, ve, ao_longo
    c, ve, ao_longo = tenta(ang)
    usado = ang
    if (ve & cabeca).any() and not fixo:
        for d in range(4, 80, 4):
            for s in (gume, -gume):
                x = tenta(ang + s * d)
                if not (x[1] & cabeca).any():
                    (c, ve, ao_longo), usado = x, ang + s * d
                    break
            if usado != ang:
                break
    corpo, arma = t.imagem(), c.imagem()
    out = corpo.copy()
    out[ve] = arma[ve]
    ys, xs = np.nonzero(c.cabo)
    dist = float(np.hypot(xs - t.ox + 0.5 - a["x"], ys - t.oy + 0.5 - a["y"]).min())
    baixo = ve & (ao_longo < -a["raio"] + 0.5) & (np.hypot(X, Y) < 16)
    ponta = np.nonzero(c.mat > 0)
    longe = ao_longo[ponta] > ao_longo[ponta].max() - 9    # cabeça da arma
    med = dict(cabo_mao=round(dist, 2), cabeca=int((ve & cabeca).sum()), corpo=int((ve & (t.mat > 0) & ~braco & ~mao).sum()),
               punho=int(mao.sum()), giro=usado - ang,
               sobra=round(float(-ao_longo[baixo].min() - a["raio"]), 1) if baixo.any() else 0,
               pega=round(abs((usado - a["ang"] + 180) % 360 - 180)), mao_x=round(a["x"], 1),
               arma_x=round(float(X[ponta][longe].mean() + a["x"]), 1), arma_y=int((ponta[0] - t.oy).max()))
    return out, usado, med


def rastro(t, img, pts, rampa, grosso):
    """Rastro da ponta da arma entre dois quadros: engrossa até a ponta, só em pixel vazio."""
    c = Tela(t.w, t.h, t.ox, t.oy)
    n = len(pts) - 1
    for i in range(n):
        c.osso(pts[i], pts[i + 1], 0.6 + grosso * i / n, 0.6 + grosso * (i + 1) / n, rampa, g=1, min_tom=1, max_tom=1)
    m = (c.mat > 0) & (img[..., 3] == 0)
    img[m] = c.imagem()[m]


def caminho(a, b, comp, n=8):
    """Pontos da ponta da arma entre dois quadros: (x, y, ângulo) de cada um."""
    out = []
    for k in range(n + 1):
        t = k / n
        x, y, g = (p + (q - p) * t for p, q in zip(a, b))
        out.append((x + math.cos(math.radians(g)) * comp, y - math.sin(math.radians(g)) * comp))
    return out


class Armado:
    """Base dos bichos armados: `corpo(vista, **pose)` desenha sem arma, `arma(...)` é a peça,
    COMP o alcance da ponta, TERRA o pó, ACO a cor do rastro."""
    side = None                              # as quatro vistas são próprias (nada de espelhar a folha)
    GROSSO, MEIA = 3.0, 9.0

    def __init__(self):
        self.medidas, self.ancoras = {}, {}

    def linha(self, nome, vista, poses):
        """Desenha uma linha inteira; cada pose traz `ang` (ângulo da arma na tela da vista)."""
        dir_ = vista == "right"
        v = "left" if dir_ else vista
        quadros, antes = [], None
        for i, p in enumerate(poses):
            p = dict(p)
            ang, corta, bate = p.pop("ang"), p.pop("corta", False), p.pop("bate", None)
            atras = p.pop("atras", False)
            luz = escultor.LUZ.copy()
            if dir_:                         # virada no fim: a luz tem que nascer do outro lado
                p = dict(espelha(p), armada=-1)
                escultor.LUZ[0] = -luz[0]
            try:
                t = self.corpo(v, **p)
                gume = -1 if v == "up" else 1
                img, usado, med = monta(t, v, self.arma, ang, t.cabeca, gume, atras=atras)
            finally:
                escultor.LUZ[:] = luz
            a = t.ancoras["main"]
            agora = (a["x"], a["y"], usado)
            if corta and antes:
                volta = (usado - antes[2]) % 360                 # o golpe desce sempre para o lado do fio (de costas, por cima)
                antes = (antes[0], antes[1], usado - volta)
                rastro(t, img, caminho(antes, agora, self.COMP), self.RASTRO, self.GROSSO)
            if bate is not None:             # pó onde a ponta da arma bate no chão
                if bate == 0:
                    self.ponto = (0, -9) if v == "up" else caminho(agora, agora, self.COMP, 1)[0]
                c = Tela(t.w, t.h, t.ox, t.oy)
                c.mat[img[..., 3] > 0] = c.material(((0, 0, 0),))
                # de costas a pancada é à frente dele: o pó sai por trás do corpo, dos dois lados
                poeira(c, self.ponto[0], self.ponto[1] + 2, bate, self.TERRA, self.MEIA if v == "up" else 3.2, 2.0 if v == "up" else 1.6)
                m = (c.mat > 1)
                img[m] = c.imagem()[m]
            antes = agora
            im, s = Image.fromarray(img), 1
            ox = t.ox
            if dir_:
                im, s, ox = im.transpose(Image.FLIP_LEFT_RIGHT), -1, t.w - t.ox
            quadros.append((im, (ox, t.oy)))
            med["ang"] = usado
            self.medidas[(nome, i)] = med
            self.ancoras.setdefault("main", {}).setdefault(nome, []).append([round(s * a["x"], 1), round(a["y"], 1), 0 if v == "up" else 1, round(a["ang"] if s > 0 else (180 - a["ang"]) % 360)])
            o = t.ancoras["off"]
            self.ancoras.setdefault("off", {}).setdefault(nome, []).append([round(s * o["x"], 1), round(o["y"], 1), int(punho(t, "off").sum() > 5), round(o["ang"] if s > 0 else (180 - o["ang"]) % 360)])
        return quadros
