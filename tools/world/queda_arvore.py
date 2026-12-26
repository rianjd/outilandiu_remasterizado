#!/usr/bin/env python3
"""Corte e queda das árvores do pack (images/pack/trees.png), por regra, para todas as variantes.

corte(id): acha o tronco no próprio desenho, corta na altura do machado e devolve as duas metades da MESMA árvore:
o toco (raiz e pé do tronco, com a face da madeira) e o tronco que cai (com a boca do corte).
quadro(corte, estado): o que cai numa pose. O desenho não é girado: o eixo do tronco se curva (a copa atrasa), a copa
amassa no chão, a largura vira profundidade e a luz é refeita, sempre de cima, nas cores da própria árvore.
Tudo é conta por pixel a partir de poucos números (ângulo, curva, amassado): no jogo pode ser um shader só.
"""
import json
import math
import os

import numpy as np
from PIL import Image
from scipy import ndimage as nd

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FOLHA = Image.open(os.path.join(ROOT, "images/pack/trees.png")).convert("RGBA")
VARS = {v["id"]: v for v in json.load(open(os.path.join(ROOT, "images/pack/trees.json"), encoding="utf8"))["variants"]}
ALTURA = (7, 19)                      # faixa em que o machado corta, em px acima do pé
LUM = np.array([0.299, 0.587, 0.114])

# As cinco que a conta não resolve (tronco rasteiro que sai de lado da raiz, saia até o chão, raiz solta no ar, tronco escondido pela copa):
# altura do corte e, a partir do pé, começo e fim do tronco ali e o que é do toco acima de `raso` px do chão
NA_MAO = {
    "cursed_tree0": (19, -10, 9, -12, 26, 8),
    "cursed_tree2": (21, -8, 17, -10, 18, 14),
    "desert_tree1": (15, -6, 6, -30, 8, 9),
    "willow_tree0": (10, -17, 19, -99, 99, 0),
    "rock_pine1": (9, -5, 6, -5, 6, -9),
}

# Jeito de cada família: curva = quanto a ponta atrasa (graus); chato = quanto a copa fecha em cima e embaixo; quica = px; dura = segundos da queda
FAMILIAS = {
    "larga": dict(curva=20, chato=(0.76, 0.56), quica=4.0, dura=1.00),
    "chorão": dict(curva=34, chato=(0.56, 0.46), quica=2.0, dura=1.20),
    "pinheiro": dict(curva=5, chato=(0.84, 0.66), quica=5.0, dura=0.80),
    "seca": dict(curva=3, chato=(0.36, 0.42), quica=6.0, dura=0.72),
}


def familia(v):
    return "seca" if not v["leaf"] else "pinheiro" if v["kind"] == "pine" else "chorão" if v["rect"][2] > 150 else "larga"


def recorte(r):
    return np.asarray(FOLHA.crop((r[0], r[1], r[0] + r[2], r[1] + r[3])))


def trechos(linha):
    d = np.diff(np.concatenate([[0], linha.astype(int), [0]]))
    return list(zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]))


def paleta(cores, n=12):
    """Até n cores reais do desenho, da escura para a clara."""
    c, q = np.unique(cores.reshape(-1, 3), axis=0, return_counts=True)
    c = c[np.argsort(-q)][:64].astype(float)
    c = c[np.argsort(c @ LUM)]
    if len(c) > n:
        c = c[np.linspace(0, len(c) - 1, n).round().astype(int)]
    return c


def corte(vid):
    v = VARS[vid]
    a = recorte(v["rect"])
    H, W = a.shape[:2]
    rgb, cheio = a[..., :3].astype(float), a[..., 3] >= 200
    bx, by = v["base"]
    by = min(by, H - 1)
    toco = recorte(v["stump"]["rect"])
    tc = toco[toco[..., 3] >= 200][:, :3].astype(float)
    # madeira ou folha: pela cor. A madeira é a do pé do tronco e do toco do pack; a folha, a do alto da copa
    pe = cheio.copy()
    pe[:max(0, by - 8)] = False
    pe[:, :max(0, bx - 14)] = pe[:, bx + 15:] = False
    mad = paleta(np.concatenate([rgb[pe], tc]) if v["leaf"] else rgb[cheio], 40)
    longe = lambda p: np.sqrt(((rgb[:, :, None] - p) ** 2).sum(-1)).min(-1)
    madeira = cheio.copy()
    if v["leaf"]:
        alto = cheio.copy()
        alto[int(min(v["canopy_y"], by) * 0.72):] = False
        madeira &= longe(mad) <= longe(paleta(rgb[alto], 24))
    # segue o tronco do pé para cima, sempre pelo trecho que mais encosta no de baixo
    tronco, y = {}, by
    ts = trechos(cheio[y])
    ant = min(ts, key=lambda t: abs((t[0] + t[1]) / 2 - bx)) if ts else (bx - 3, bx + 3)
    tronco[y] = ant
    while y > max(1, by - 40):
        y -= 1
        ts = [t for t in trechos(nd.binary_closing(madeira[y] | (cheio[y] & (y > by - 5)), iterations=1)) if min(t[1], ant[1]) - max(t[0], ant[0]) > 0]
        if not ts:
            break
        ant = max(ts, key=lambda t: min(t[1], ant[1]) - max(t[0], ant[0]))
        tronco[y] = ant
    larg = lambda y: tronco[y][1] - tronco[y][0]
    # sobe até onde ainda é tronco: para quando a saia do pinheiro abre ou quando some de repente (forquilha, topo da raiz)
    menor, vale = 999, [by]
    for y in range(by - 1, min(tronco) - 1, -1):
        w = larg(y)
        if by - y > 2 and ((v["kind"] == "pine" and w > menor * 1.6 + 2) or (by - y > 5 and w < larg(y + 1) * 0.70)):
            break
        menor = min(menor, w)
        vale.append(y)
    teto = ALTURA[1] + (6 if max(larg(y) for y in vale) > 30 else 0)      # raiz grande: o machado entra mais alto, onde a raiz já virou tronco
    faixa = [y for y in vale if ALTURA[0] <= by - y <= teto] or vale[-2:]
    yc = min(faixa, key=lambda y: (larg(y) + 0.35 * abs(by - y - 10) + 0.6 * max(0, by - y - ALTURA[1]), y))
    x0, x1 = tronco[yc]
    mao = NA_MAO.get(vid)
    if mao:
        yc, x0, x1 = by - mao[0], bx + mao[1], bx + mao[2]
    w = x1 - x0
    # o toco: a madeira ligada ao pé, do corte para baixo; o resto (copa que desce) cai com a árvore
    perto = np.zeros_like(cheio)
    perto[yc:, :] = madeira[yc:, :]
    if v["leaf"]:
        perto[max(yc, by - 6):, max(0, bx - w):bx + w] |= cheio[max(yc, by - 6):, max(0, bx - w):bx + w]
        for y in range(yc, by + 1):
            t = tronco.get(y)
            if t:
                perto[y, t[0]:t[1]] |= cheio[y, t[0]:t[1]]
    else:
        perto[yc:] = cheio[yc:]
    if mao:
        perto[:by - mao[5], :max(0, bx + mao[3])] = perto[:by - mao[5], bx + mao[4]:] = False
    rot, _ = nd.label(perto)
    ids = set(rot[yc, x0:x1]) - {0}
    baixo = np.isin(rot, list(ids))
    sombra = (a[..., 3] > 0) & (a[..., 3] < 200)                          # sombra da copa desenhada na folha: some com a copa
    # tons da madeira cortada: os claros do toco do pack desta cor
    topo = toco[:max(8, toco.shape[0] // 2)]
    claro = topo[topo[..., 3] >= 200][:, :3].astype(float)
    claro = claro[np.argsort(claro @ LUM)]
    casca = rgb[yc, x0:x1]
    nucleo = claro[int(len(claro) * 0.92)] if len(claro) else casca.mean(0) + 60
    if v["snow"] or (nucleo @ LUM) > 215 or (nucleo @ LUM) < (casca @ LUM).mean() + 34:      # neve em cima do toco, ou madeira tão escura quanto a casca
        nucleo = np.array([196, 152, 108.0]) * 0.6 + casca.mean(0) * 0.4
    escuro = casca[np.argsort(casca @ LUM)][max(0, len(casca) // 6)] * 0.8
    so_casca = None
    if v["snow"]:                                                         # neve e pinheirinho grudados no tronco não são casca: sem eles o tronco caído sai na cor do toco
        pt = np.concatenate([rgb[y, t[0]:t[1]][cheio[y, t[0]:t[1]]] for y, t in tronco.items()])
        pt = pt[(pt @ LUM < 150) & (pt[:, 0] > pt[:, 1] + 8)]
        so_casca = paleta(pt) if len(pt) > 20 else None
    tons = [np.clip(nucleo * 1.08, 0, 235), nucleo, nucleo * 0.72 + escuro * 0.28, escuro]
    t, c = np.zeros_like(a), a.copy()
    t[baixo] = a[baixo]
    c[baixo | sombra] = 0
    rot, n = nd.label(c[..., 3] > 0, np.ones((3, 3)))                     # lasca de raiz ou folha que o corte deixou solta no ar
    if n > 1:
        tam = np.bincount(rot.ravel())
        c[(rot > 0) & (tam[rot] < max(12, 0.08 * tam[1:].max()))] = 0
    # inclinação natural da árvore: da boca do corte ao meio do que cai
    ys, xs = np.nonzero(c[..., 3])
    cx = (x0 + x1) / 2
    lado = math.degrees(math.atan2(xs.mean() - cx, max(1.0, yc - ys.mean()))) if len(xs) else 0.0
    return dict(id=vid, v=v, fam=familia(v), toco=t, cai=c, y=yc, x0=x0, x1=x1, w=w, base=(bx, by), tons=tons, pend=lado, alto=yc - ys.min() if len(ys) else 0, casca=so_casca,
                madeira=madeira & (c[..., 3] > 0), copa=max(1, yc - min(v["canopy_y"], yc)) if v["leaf"] else 0)


def _face(im, cx, cy, rx, ry, ang, tons, lascas=0, semente=0):
    """A madeira cortada: elipse com casca em volta, anel e miolo; lascas de pé do lado em que rachou (+1 direita, -1 esquerda)."""
    H, W = im.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    dx, dy = xx + 0.5 - cx, yy + 0.5 - cy
    c, s = math.cos(ang), math.sin(ang)
    u, v = (dx * c + dy * s) / max(rx, 0.6), (-dx * s + dy * c) / max(ry, 0.6)
    q = np.hypot(u, v)
    for r, k in ((1.0, 2), (0.84, 1), (0.50, 2), (0.34, 0)) if min(rx, ry) >= 3.0 else ((1.0, 2), (0.86, 1), (0.42, 0)) if min(rx, ry) >= 1.6 else ((1.0, 1),):
        im[q <= r] = (*tons[k].astype(int), 255)
    if lascas:
        rnd = np.random.default_rng(semente)
        for x in range(int(cx), int(cx + lascas * rx) + lascas, lascas):
            h = int(rnd.integers(0, 4))
            yb = int(cy - ry * math.sqrt(max(0, 1 - ((x - cx) / rx) ** 2)))
            for k in range(h):
                if 0 <= x < W and 0 <= yb - k < H:
                    im[yb - k, x] = (*tons[1 if k < h - 1 else 0].astype(int), 255)


def toco(c, lado=1):
    """O toco com a face do corte; lado = para onde a árvore caiu (é ali que a madeira rasga)."""
    pad = 4
    im = np.pad(c["toco"], ((pad, pad), (pad, pad), (0, 0)))
    rx = c["w"] / 2
    _face(im, c["x0"] + pad + rx, c["y"] + pad + 0.5, rx, max(1.5, rx * 0.46), 0, c["tons"], lado if c["w"] > 5 else 0, len(c["id"]))
    return im, (c["base"][0] + pad, c["base"][1] + pad)


def talho(c, lado, n):
    """A árvore em pé com o talho das machadadas (n = 1, 2): cunha clara que cresce, do lado do machado (oposto à queda)."""
    a = recorte(c["v"]["rect"]).copy()
    fundo = [0, 0.32, 0.58][n] * c["w"]
    alt = [0, 1.6, 2.8][n] + c["w"] * 0.05
    for y in range(int(c["y"] - alt), int(c["y"] + alt) + 1):
        k = 1 - abs(y - c["y"]) / (alt + 0.6)
        for i in range(max(1, int(round(fundo * k)))):
            x = c["x0"] + i if lado > 0 else c["x1"] - 1 - i
            if 0 <= x < a.shape[1] and 0 <= y < a.shape[0] and a[y, x, 3]:
                a[y, x, :3] = c["tons"][3 if y < c["y"] - alt * 0.45 else 0 if y > c["y"] else 1]
    return a, c["base"]


def quadro(c, ang, lado=1, curva=0.0, chato=(1, 1), solta=0.0, sobe=0.0, some=0.0, quebra=0.0, semente=3):
    """O que cai, numa tela com a origem no pé da árvore. ang = graus desde a vertical; solta 0..1 = a boca escorrega do toco ao chão.
    Devolve (imagem, (x do pé, y do pé), pontos da boca e da ponta em relação ao pé)."""
    a, esp = c["cai"], lado < 0
    mad, x0, x1 = c["madeira"], c["x0"], c["x1"]
    if esp:
        a, mad = a[:, ::-1], mad[:, ::-1]
        x0, x1 = a.shape[1] - x1, a.shape[1] - x0
    bx = a.shape[1] - 1 - c["base"][0] if esp else c["base"][0]
    H, W = a.shape[:2]
    L = max(c["alto"], 8)
    M = int(L + W * 0.8) + 24
    yy, xx = np.mgrid[-M:int(W * 0.6) + 26, -M:M]
    # a dobradiça é a beira do toco do lado da queda; depois a boca escorrega e assenta no chão
    r = c["w"] / 2
    hx = (x1 - bx) - r * 0.25 + solta * (r * 0.6 + 3)
    hy = -(c["base"][1] - c["y"]) + solta * (c["base"][1] - c["y"] - r * 0.62) - sobe
    X, Y = xx + 0.5 - hx, yy + 0.5 - hy
    dist = np.hypot(X, Y)
    th = np.radians(ang - curva * np.clip(dist / L, 0, 1.3) ** 1.6)
    cs, sn = np.cos(th), np.sin(th)
    s = X * sn - Y * cs                                                   # ao longo do tronco, da boca para a ponta
    b = X * cs + Y * sn                                                   # atravessado: > 0 = lado de baixo quando deitada
    b = b + r * 0.75                                                      # a dobradiça fica na beira; o eixo do tronco, meia largura para dentro
    racha = np.zeros(s.shape, bool)
    if quebra > 0:                                                        # madeira seca parte no baque: cada pedaço escorrega e torce um pouco, com a ponta lascada
        for onde, vao, torce in ((0.40, 5, -9), (0.68, 5, 13)):
            q0, g, t1 = L * onde, vao * quebra, math.radians(torce * quebra)
            s1 = (s - q0 - g) * math.cos(t1) + b * math.sin(t1) + q0
            b1 = b * math.cos(t1) - (s - q0 - g) * math.sin(t1)
            dente = np.abs(np.floor(b1 * 1.0) % 5 - 2) - 1
            fora, dentro = s >= q0 + dente, s1 >= q0 + dente
            racha |= (dentro & (s1 < q0 + dente + 1.6)) | (~fora & (s > q0 + dente - 1.6))
            s, b = np.where(dentro, s1, np.where(fora, -1e3, s)), np.where(dentro, b1, b)
    k = np.clip((s - c["copa"] * 0.75) / max(6.0, L * 0.12), 0, 1) if c["fam"] != "seca" else np.clip((s - 6) / 14, 0, 1)
    b = np.where(b < 0, b / (1 + (chato[0] - 1) * k), b / (1 + (chato[1] - 1) * k))
    u, v = np.floor((x0 + x1) / 2 + b).astype(int), np.floor(c["y"] - s).astype(int)
    ok = (u >= 0) & (u < W) & (v >= 0) & (v < H)
    ok[ok] &= a[v[ok], u[ok], 3] > 0
    out = np.zeros(xx.shape + (4,), np.uint8)
    if not ok.any():
        return out, (M, M), {}
    out[ok] = a[v[ok], u[ok]]
    em = np.zeros(ok.shape, bool)
    em[ok] = mad[v[ok], u[ok]]
    if c["casca"] is not None:                                            # neve, folha e fiapo de galho perdido na copa não são tronco
        q = out[..., :3].astype(float)
        em = ok & (np.sqrt(((q[:, :, None] - c["casca"]) ** 2).sum(-1)).min(-1) < 22) & (q[..., 0] > q[..., 1] + 8)
        rot, n = nd.label(em, np.ones((3, 3)))
        if n > 1:
            tam = np.bincount(rot.ravel())
            em &= tam[rot] >= 0.15 * tam[1:].max()
    # luz refeita: de cima e da esquerda, na forma nova, só com as cores que a árvore já tem
    f = math.sin(math.radians(min(ang, 90)))
    if f > 0.05:
        lum = out[..., :3].astype(float) @ LUM
        for m, forca, macio in ((ok & ~em, 34.0, 9.0), (ok & em, 40.0, 2.0)):
            if m.sum() < 8:
                continue
            pal = c["casca"] if forca == 40.0 and c["casca"] is not None else paleta(out[m][:, :3], 24)
            d = nd.gaussian_filter(np.where(m, 1.0, 0.0), macio)
            gy, gx = np.gradient(d)
            n = np.hypot(gx, gy).max() + 1e-6
            luz = (gy * 0.85 + gx * 0.35 * lado) / n                      # beira de cima clara, a de baixo escura (a imagem é espelhada quando lado = -1)
            velha = nd.gaussian_filter(np.where(m, lum, 0), macio * 0.8) / np.maximum(nd.gaussian_filter(m.astype(float), macio * 0.8), 1e-3)
            nova = lum + f * (luz * forca - (velha - lum[m].mean()) * 0.75)
            cor = out[m][:, :3].astype(float)
            matiz = lambda q: q - (q @ LUM)[..., None]                    # muda o claro-escuro sem trocar verde por casca
            i = (np.abs(nova[m][:, None] - pal @ LUM) + 1.1 * np.sqrt(((matiz(cor)[:, None] - matiz(pal)) ** 2).sum(-1))).argmin(1)
            out[m, :3] = pal[i].astype(int)
    out[ok & racha, :3] = c["tons"][1].astype(int)
    # a boca do corte: a mesma largura do toco, vista quase de perfil
    if ang > 14:
        t0 = math.radians(ang)
        cx, cy = hx - r * 0.75 * math.cos(t0), hy - r * 0.75 * math.sin(t0)
        _face(out, cx + M, cy + M, r, max(1.4, r * 0.52 * f), t0, c["tons"])
    if some > 0:                                                          # vira folha e madeira: a copa se desfaz da ponta para a boca
        rnd = nd.uniform_filter(np.random.default_rng(semente).random(ok.shape), 3)
        rnd = (rnd - rnd.min()) / (rnd.max() - rnd.min())
        out[(rnd * 0.6 + np.clip(1 - s / L, 0, 1) * 0.4) < some] = 0
    ponta = (hx + L * math.sin(math.radians(ang - curva)), hy - L * math.cos(math.radians(ang - curva)))
    return out, (M, M), {"boca": (hx, hy), "ponta": ponta}


def solo(c, lado):
    """Ângulo em que esta árvore assenta: a que já nasce inclinada para o lado da queda gira menos."""
    p = c["pend"] * lado
    return min(104.0, max(40.0, 91.0 - (p if c["fam"] == "seca" else 0.5 * p)))


def para_onde(c, lado):
    """Longe do machado; mas quem já nasce muito torta cai para onde pende."""
    return (1 if c["pend"] > 0 else -1) if abs(c["pend"]) > 24 else lado


def roteiro(c, lado=1, fps=25):
    """A queda quadro a quadro: [(estado de quadro(), marca)]. marca: "estala", "bate", "assenta", "some" ou None."""
    F, fim, out, seca = FAMILIAS[c["fam"]], solo(c, lado), [], c["fam"] == "seca" and c["alto"] >= 60 and abs(c["pend"]) < 30
    for k in range(int(0.34 * fps)):                                      # estala e inclina, segurando pela lasca
        t = k / (0.34 * fps)
        out.append((dict(ang=1.0 + 4.0 * t + 0.8 * math.sin(k * 2.4) * (1 - t)), "estala" if k == 0 else None))
    n = max(6, int(F["dura"] * fps))
    for k in range(1, n + 1):                                             # cai acelerando, a copa atrás
        t = k / n
        ang = 5 + (fim + 3 - 5) * t ** 2.5
        out.append((dict(ang=ang, curva=F["curva"] * math.sin(math.pi * min(1, t * 1.02)) ** 0.8 * (0.35 + 0.65 * t), solta=max(0, (t - 0.72) / 0.28) ** 1.5,
                         chato=tuple(1 + (q - 1) * 0.55 * t ** 3 for q in F["chato"])), None))
    m = int(0.52 * fps)
    for k in range(m):                                                    # bate, amassa mais do que fica, quica de leve e assenta
        t = k / m
        aperta = 1 + (0.10 if c["fam"] == "seca" else 0.30) * math.exp(-5 * t) * math.cos(9 * t)
        out.append((dict(ang=fim + 3 * math.exp(-6 * t) * math.cos(10 * t), curva=-F["curva"] * 0.35 * math.exp(-5 * t) * math.cos(11 * t), solta=1.0,
                         quebra=min(1, 0.35 + 1.6 * t) if seca else 0.0, sobe=F["quica"] * max(0, math.sin(math.pi * min(1, t / 0.55))) * (1 if t < 0.55 else 0), chato=tuple(max(0.2, 1 - (1 - q) * aperta) for q in F["chato"])),
                    "bate" if k == 0 else "assenta" if k == int(m * 0.55) else None))
    para = dict(ang=fim, solta=1.0, chato=F["chato"], quebra=1.0 if seca else 0.0)
    out += [(para, None)] * int(1.0 * fps)
    for k in range(1, int(0.5 * fps) + 1):
        out.append((dict(para, some=min(1.01, k / (0.5 * fps) * 1.02)), "some" if k == 1 else None))
    return out
