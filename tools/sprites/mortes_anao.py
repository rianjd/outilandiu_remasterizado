#!/usr/bin/env python3
"""Morte e desmaio do anão: o corpo dele é ajustado à mão, então nada é desenhado de novo. Cada quadro é um quadro que já existe
(corpo e camadas, das folhas do jogo) inclinado em volta do pé: planta o joelho, tenta erguer-se uma vez e cai de bruços, com a barba espalhada.
"""
import json
import os

import numpy as np
from PIL import Image

import chibi

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "images", "sprites")
PE, LADO = chibi.FOOT_PX, round(chibi.CANVAS * chibi.RES)
# (tempo, animação de onde sai o corpo, quadro, graus para a frente, x para a frente, y para baixo, o que mais acontece)
MORTE = [(1.0, "hurt", 1, -9, -1, 0, {}), (1.4, "idle", 0, 9, 0, 0, {}), (1.2, "plant", 0, 8, 0, 1, dict(po=(0, 0.8, 0.8))), (2.0, "plant", 0, 14, 0, 2, {}),
         (1.6, "idle", 0, 7, 0, 2, {}), (1.4, "idle", 1, 3, 0, 1, {}), (1.0, "plant", 0, 16, 1, 2, dict(arma=1, po=(0, 0.8, 0.6))), (0.8, "plant", 0, 48, 1, -1, dict(arma=1, chao=0.5)),
         (0.8, "idle", 0, 92, -8, -4, dict(arma=1, chao=1.0, po=(-7, 0.8, 1.6), treme=1)), (0.8, "idle", 0, 86, -8, -5, dict(arma=1, chao=1.0)), (1.2, "idle", 0, 90, -8, -4, dict(arma=1, chao=1.0, barba=1)), (6.0, "idle", 0, 90, -8, -4, dict(arma=1, chao=1.0, barba=2))]
DESMAIO = [*MORTE[1:4], (1.0, "plant", 0, 30, 0, 1, dict(arma=1, chao=0.4)), (0.9, "plant", 0, 74, -6, -3, dict(arma=1, chao=1.0, po=(-5, 0.8, 1.0))),
           *[(t, "plant", 0, 82, -6, -2, dict(arma=1, chao=1.0, folego=f)) for t, f in ((1.6, 0), (2.0, 0.5), (3.0, 1.0), (2.0, 0.5), (3.0, 0.0))]]
# de frente e de costas ele tomba de quina: a queda usa o boneco virado três quartos
VIRA = {"down": "down_left", "up": "up_left"}
PASSO = 0.11
OLHO, PALPEBRA = (34, 30, 44), (184, 132, 106)
_folhas = {}


def folha(nome):
    if nome not in _folhas:
        with open(os.path.join(DIR, nome + ".json"), encoding="utf-8") as f:
            m = json.load(f)
        with Image.open(os.path.join(DIR, nome + ".png")) as im:
            _folhas[nome] = m, np.array(im.convert("RGBA"))
    return _folhas[nome]


def recorte(nome, anim, vista, i):
    """O quadro da folha na tela comum; None = a camada não tem essa animação."""
    m, tela = folha(nome)
    a = m["anims"].get("%s_%s" % (anim, vista))
    if not a:
        return None
    (w, h), (ax, ay), i = m["cell"], m["anchor"], min(i, a["frames"] - 1)
    out = np.zeros((LADO, LADO, 4), np.uint8)
    y, x = PE[1] - ay, PE[0] - ax
    c = tela[a["row"] * h:(a["row"] + 1) * h, i * w:(i + 1) * w]
    alto = min(h, out.shape[0] - y)
    out[y:y + alto, x:x + w] = c[:alto]
    out[out[..., 3] == 0] = 0
    return out


def dobro(a):
    """Scale2x: aumenta sem inventar cor."""
    n = np.pad(a, ((1, 1), (1, 1), (0, 0)), "edge").astype(np.int64)
    v = n[..., 0] << 24 | n[..., 1] << 16 | n[..., 2] << 8 | n[..., 3]
    c, b, d, f, h = v[1:-1, 1:-1], v[:-2, 1:-1], v[1:-1, :-2], v[1:-1, 2:], v[2:, 1:-1]
    ok = (b != h) & (d != f)
    out = np.empty((c.shape[0] * 2, c.shape[1] * 2), np.int64)
    out[::2, ::2] = np.where(ok & (d == b), d, c)
    out[::2, 1::2] = np.where(ok & (b == f), f, c)
    out[1::2, ::2] = np.where(ok & (d == h), d, c)
    out[1::2, 1::2] = np.where(ok & (h == f), f, c)
    return np.stack([out >> 24 & 255, out >> 16 & 255, out >> 8 & 255, out & 255], -1).astype(np.uint8)


def inclina(a, graus, dx, dy):
    """Gira em volta do pé (graus > 0: anti-horário) sem borrar: só cores que já estavam lá."""
    g = a
    for _ in range(3):
        g = dobro(g)
    h, w = a.shape[:2]
    t = np.radians(graus)
    y, x = np.mgrid[0:h, 0:w]
    X, Y = x + 0.5 - PE[0] - dx, y + 0.5 - PE[1] - dy
    sx, sy = PE[0] + X * np.cos(t) - Y * np.sin(t), PE[1] + X * np.sin(t) + Y * np.cos(t)
    ix, iy = np.floor(sx * 8).astype(int), np.floor(sy * 8).astype(int)
    ok = (ix >= 0) & (iy >= 0) & (ix < w * 8) & (iy < h * 8)
    out = np.zeros_like(a)
    out[ok] = g[iy[ok], ix[ok]]
    out[out[..., 3] == 0] = 0
    return out


def respira(a, n):
    """As costas sobem 1 px: a parte de cima do que está no chão anda, o resto espera."""
    ys = np.nonzero(a[..., 3])[0]
    if n < 0.4 or not len(ys):
        return a
    corte = PE[1] - (4 if n < 0.9 else 1)
    out = a.copy()
    out[:corte - 1] = a[1:corte]
    return out


def espalha(a, n):
    """A barba e o cabelo escorrem no chão: a borda de baixo desce n pixels, com a cor que já tem."""
    for k in range(n):
        desce = np.zeros_like(a)
        desce[1:] = a[:-1]
        desce[:, ::2 + k] = 0                               # em mechas
        vazio = a[..., 3] == 0
        a = np.where(vazio[..., None], desce, a)
    return a


def passos(vista, desmaio):
    lado = 1 if "right" in vista else -1
    out = []
    for t, anim, i, g, dx, dy, mais in (DESMAIO if desmaio else MORTE):
        v = VIRA.get(vista, vista) if mais.get("chao", 0) or g > 20 else vista
        est = dict(chao=0.0, po=None, fx=None, treme=0, folego=0, barba=0, arma=0)
        est.update(mais)
        if est["po"]:
            est["po"] = (est["po"][0] * -lado, *est["po"][1:])
        de_lado = v not in ("down", "up")
        out.append((t, (anim, v, i), (-lado * g if de_lado else 0), lado * dx if de_lado else 0, dy + (abs(g) // 8 if not de_lado and g > 0 else 0) + (2 if vista == "down" and est["chao"] == 1 else -2 if vista == "up" and est["chao"] == 1 else 0), est))
    return out


def quadros(vista, desmaio, camada=None, arma=None):
    """[(tempo, imagem, estado)] do corpo, ou só da camada (folha de equip/). arma: função que desenha o item, para quando ele está no chão."""
    out = []
    for t, (anim, v, i), g, dx, dy, est in passos(vista, desmaio):
        if arma and est["arma"]:
            im = no_chao(arma, vista)
        else:
            nome = "equip/" + camada if camada else "anao"
            a = recorte(nome, anim, v, i)
            desce = 0
            if a is None:                                   # a camada só tem o parado: desce junto com o corpo agachado
                a, desce = recorte(nome, "idle", v, 0), 4 if anim == "plant" else 0
            a = np.zeros((LADO, LADO, 4), np.uint8) if a is None else a
            if desce:
                a = np.concatenate([np.zeros_like(a[:desce]), a[:-desce]])
            if not camada and est["chao"] == 1:              # olhos fechados
                a[(a[..., :3] == OLHO).all(-1) & (a[..., 3] > 0), :3] = PALPEBRA
            a = inclina(a, g, dx, dy)
            if camada and camada.startswith("hair"):
                a = espalha(a, est["barba"])
            im = Image.fromarray(respira(a, est["folego"]))
        out.append((t, im, est))
    return out


def no_chao(arma, vista):
    """O item sozinho no chão, à frente dele."""
    import mortes as M
    r = chibi.SPECIES["anao"]["make"](1)
    lado = 1 if "right" in vista else -1
    q = dict(M.QUEDAS["left"][0], cab=(0, 0, 0), arma=(-9.0 * -lado, 0.6, 8.0), gume=(0.95 * -lado, 0.03, 0.2), chao=1.0, olhos=0, luz=0, po=None, largada=0, saia=0, folego=0)
    M.solta(r)
    r.build(chibi.DIRS["left"], {"queda": q, "cloth": (0.05, 0, 0.05, 0)})
    f = lambda rig, pose: arma(rig, pose)
    f.arma, f.cabeca, f.arco = True, False, "draw_bow" in arma.__qualname__
    return chibi.render([M.sem(s) for s in r.draw(f, {"queda": q, "cloth": (0.05, 0, 0.05, 0)})])
