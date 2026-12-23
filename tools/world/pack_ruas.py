#!/usr/bin/env python3
"""Rua de cada cidade: piso, luz, praça, móveis e cerca, da tabela tools/world/ruas_modelos.json
({cidade: {"bioma", "chao", "piso", "luz", "centro", "cerca", "pecas"}}). Nenhuma cidade tem
código próprio: tudo é composto com as funções CAMADAS (piso) e com as peças das casas (pack_modelos).

Saída por cidade:
  images/pack/rua_<cidade>.png/_night.png/.json   objetos, no formato das folhas de casa
  images/pack/piso_<cidade>.png                   6 células de 256 px: CELULAS, periódicas; alfa 0 = o chão aparece
  (borda = fiada fina que acompanha a beira de qualquer rua, só entre o limiar e beira.teto)
  images/pack/piso_<cidade>_peca.png              mesma grade: r, g = 128 + distância (px) até o meio da pedra
                                                  ou tábua daquele ponto; b = limiar dela (0..255)
  data/world/ruas.json                            contrato com o gerador e o shader
No shader: o ponto p mostra o piso se a máscara da rua, lida em p + (r, g) - 128, passa de b. A pedra
inteira aparece ou some junto, então a beira se desfaz em peças e nunca corta uma ao meio.

Uso: .venv/bin/python tools/world/pack_ruas.py [cidade ...]
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import binary_closing, distance_transform_edt

import pack_modelos as M
import pecas_rua  # noqa: F401  (entra em M.PECAS)
from pack_modelos import RAMPAS, ruido
from pack_vila import PACK, ROOT, novo
from pack_houses import night_overlay

sys.path.insert(0, os.path.join(ROOT, "tools", "tiles"))
import biome_textures as B

S = B.SIZE = 256
TABELA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ruas_modelos.json")
CELULAS = ("principal_lo", "principal_ns", "ruela_lo", "ruela_ns", "praca", "borda")     # lo = rua leste-oeste, ns = norte-sul
YY, XX = np.mgrid[0:S, 0:S]


# ─── piso ────────────────────────────────────────────────────────────────────

def rampa_(r):
    """nome, lista de cores ou {"rampa", "chao", "quanto"}: a rampa puxada para a cor do chão do bioma"""
    if isinstance(r, str):
        return RAMPAS[r]
    if isinstance(r, dict):
        c = np.median(chao_bioma(r["chao"]).reshape(-1, 3), axis=0)
        tons = np.array(RAMPAS[r["rampa"]], float) * (1 - r["quanto"]) + c * r["quanto"]
        r = np.round(tons).astype(int).tolist()
    return RAMPAS.setdefault(str(r), [tuple(int(v) for v in q) for q in r])      # entra na lista: tom() sobe e desce nela


def chao_bioma(nome):
    folha = {"snow": "snow_world", "grass": "grass_world"}.get(nome, "biomes_world")
    im = np.array(Image.open(os.path.join(ROOT, "images", "TilesetGrass", folha + ".png")).convert("RGB"))
    i = list(B.BIOMES).index(nome) if folha == "biomes_world" else 0
    return im[i // 4 * 512:i // 4 * 512 + 512, i % 4 * 512:i % 4 * 512 + 512]


class Piso:
    """tela periódica de 256 px: cor, quem existe, meio da peça e limiar"""

    def __init__(self, ns=False):
        self.ns = ns                                               # rua norte-sul: tábua e tora viram
        self.cor = np.zeros((S, S, 3), np.uint8)
        self.tem = np.zeros((S, S), bool)
        self.dx, self.dy = np.zeros((S, S), int), np.zeros((S, S), int)
        self.lim = np.zeros((S, S))
        self.id = np.full((S, S), -1)

    def poe(self, m, rampa, nivel, dx, dy, lim, ids):
        r = np.array(rampa_(rampa), np.uint8)
        self.cor[m] = r[np.clip(nivel, 0, len(r) - 1).astype(int)[m]]
        self.tem |= m
        dx, dy = np.floor(np.asarray(dx) + .5), np.floor(np.asarray(dy) + .5)   # meio exato de laje par não pode alternar
        for a, v in ((self.dx, dx), (self.dy, dy), (self.lim, lim), (self.id, ids)):
            a[m] = np.broadcast_to(v, (S, S))[m]


def liso_(cells, semente):
    """ruído periódico sem grade, 0..1 por posto"""
    return B.faixa(B.torto(cells, np.random.default_rng(semente), 18))


def sorte(ids, k=0):
    """0..1 fixo por peça"""
    return ruido(ids * 3 + 900 + k * 71, ids * 0 + 900 + k * 37) + .5


def terra(P, cor, base=2, manchas=7, solta=.34, semente=1):
    """chão batido: some grão a grão na beira, como terra na terra"""
    n = base + (liso_(manchas, semente) > .72) * 1 - (liso_(manchas + 3, semente + 1) < .24) * 1
    n = n + (ruido(XX, YY, 2) > .46) * 1 - (ruido(XX + 50, YY, 2) < -.46) * 1
    lim = .5 + (liso_(16, semente + 2) - .5) * solta + ruido(XX, YY, 2) * .16
    P.poe(np.ones((S, S), bool), cor, n, 0, 0, lim, -1)


def _pontos(lado, r, achata, solto):
    nx, ny = max(2, round(S / lado)), max(2, round(S / lado * achata))
    gx, gy = np.meshgrid(np.arange(nx), np.arange(ny))
    px = (gx + .5 + (gy % 2) * .5 + (r.random(gx.shape) - .5) * solto) * S / nx
    py = (gy + .5 + (r.random(gx.shape) - .5) * solto) * S / ny
    return px.ravel(), py.ravel()


def _perto(px, py, achata, peso=None):
    """peça mais próxima: índice, folga até a divisa e o vetor até o meio dela"""
    d1, d2 = np.full((S, S), 1e9), np.full((S, S), 1e9)
    qual, vx, vy = np.zeros((S, S), int), np.zeros((S, S)), np.zeros((S, S))
    for i, (x, y) in enumerate(zip(px, py)):
        a, b = (x - XX + S / 2) % S - S / 2, (y - YY + S / 2) % S - S / 2
        d = np.hypot(a, b * achata) - (peso[i] if peso is not None else 0)
        m = d < d1
        d2 = np.where(m, d1, np.minimum(d2, d))
        qual, vx, vy, d1 = np.where(m, i, qual), np.where(m, a, vx), np.where(m, b, vy), np.where(m, d, d1)
    return qual, d2 - d1, vx, vy, d1


def relevo(m, ids, base, grosso=2, tons=.5, k=0, liso=False):
    """nível de cada ponto da peça: cor sorteada por peça, luz em cima/esquerda, espessura embaixo"""
    igual = lambda dy, dx: m & np.roll(m, (-dy, -dx), (0, 1)) & (np.roll(ids, (-dy, -dx), (0, 1)) == ids)
    s = sorte(ids, k)
    n = base + (s > 1 - tons * .4) * 1 - (s < tons * .4) * 1
    n = n + (~igual(-1, 0) | ~igual(0, -1)) * 1 - (~igual(0, 1)) * 1
    n = np.where(~igual(grosso, 0), base - 1, n)
    n = np.where(~igual(1, 0), base - 2, n)
    if not liso:
        g = B.torto(26, np.random.default_rng(k + 5), 10)
        g = B.faixa(g)
        n = n + ((g > .93) & igual(2, 0) & igual(-2, 0)) * 1 - ((g < .06) & igual(2, 0)) * 1
    return n


def pedras(P, lado, cor, base=3, junta=2., achata=1.25, solto=.8, peso=0, grosso=2, tons=.7, lim=(.36, .66), falta=0., semente=1, redonda=0., liso=False):
    """pedras de qualquer feitio: lascas (redonda 0), seixos (redonda = raio), grandes ou miúdas"""
    r = np.random.default_rng(semente)
    px, py = _pontos(lado, r, achata, solto)
    q, folga, vx, vy, d = _perto(px, py, achata, r.random(len(px)) * peso)
    torta = (B.torto(20, r, 12) - .5) * 5
    m = (folga > junta * 2 + torta * .5) if not redonda else (d + torta * .4 < redonda * (.8 + .4 * sorte(q, 3))) & (folga > junta)
    m &= sorte(q, 9) >= falta
    P.poe(m, cor, relevo(m, q, base, grosso, tons, semente, liso), vx, vy, lim[0] + sorte(q, 1) * (lim[1] - lim[0]), q + semente * 1000)


def lajes(P, alto, larg, cor, base=3, junta=1, grosso=2, tons=.7, torto=1.5, lim=(.36, .66), falta=0., semente=1, liso=False):
    """fiadas de lajes retas desencontradas, larguras sorteadas; torto = px que a quina foge da régua"""
    r = np.random.default_rng(semente)
    nf = max(2, round(S / alto))
    corte = np.round(np.arange(nf + 1) * S / nf + np.concatenate([[0], (r.random(nf - 1) - .5) * alto * .3, [0]])).astype(int)
    x, y = XX + np.round((B.torto(9, r, 10) - .5) * torto * 4).astype(int), YY + np.round((B.torto(9, r, 10) - .5) * torto * 4).astype(int)
    x, y = x % S, y % S
    f = np.searchsorted(corte, y, side="right") - 1
    ids, dx, dy, borda = np.zeros((S, S), int), np.zeros((S, S)), np.zeros((S, S)), np.zeros((S, S))
    for i in range(nf):
        nl = max(2, round(S / larg))
        c = np.sort((np.arange(nl) + .5 * (i % 2) + (r.random(nl) - .5) * .5) * S / nl)
        m = f == i
        k = np.searchsorted(c, x[m], side="right") - 1
        a, b = c[k], np.where(k == nl - 1, c[0] + S, c[(k + 1) % nl])
        a, b = np.where(k < 0, c[-1] - S, a), np.where(k < 0, c[0], b)
        ids[m] = i * 40 + k % nl
        dx[m], dy[m] = (a + b) / 2 - x[m], (corte[i] + corte[i + 1]) / 2 - y[m]
        borda[m] = np.minimum(np.minimum(x[m] - a, b - 1 - x[m]), np.minimum(y[m] - corte[i], corte[i + 1] - 1 - y[m]))
    m = (borda >= junta * .5) & (sorte(ids, 9) >= falta)
    P.poe(m, cor, relevo(m, ids, base, grosso, tons, semente, liso), dx, dy, lim[0] + sorte(ids, 1) * (lim[1] - lim[0]), ids + semente * 1000)


def escamas(P, larg, alto, cor, base=3, lim=(.34, .6), falta=0., semente=1, tons=.8):
    """pedra talhada em escama: fiadas que se cobrem, ponta redonda para baixo"""
    nx, ny = round(S / larg), 2 * round(S / alto / 2)
    lx, ly = S / nx, S / ny
    qual, vx, vy, borda = np.full((S, S), -1), np.zeros((S, S)), np.zeros((S, S)), np.zeros((S, S))
    for atras in (1, 0):                                           # a fiada de cima cobre a de baixo
        f = np.floor(YY / ly).astype(int) - atras
        d = f % 2 * .5
        c = np.floor(XX / lx - d)
        cx, cy = (c + d + .5) * lx, f * ly
        a, b = XX + .5 - cx, YY + .5 - cy
        r = np.hypot(a / (lx / 2), np.maximum(b, 0) / (ly * 1.75))
        m = (r < 1) & (qual < 0)
        qual, vx, vy, borda = np.where(m, (f % ny) * 60 + c.astype(int) % nx, qual), np.where(m, -a, vx), np.where(m, ly * .6 - b, vy), np.where(m, r, borda)
    s = sorte(qual, semente)
    n = base + (s > 1 - tons * .4) * 1 - (s < tons * .4) * 1 + ((borda > .74) & (borda < .88)) * 1 - (borda >= .9) * 2 - ((borda < .5) & (np.abs(vx) < 1)) * 1
    n = n - (ruido(XX, YY, 3) > .44) * 1
    P.poe((qual >= 0) & (sorte(qual, 9) >= falta), cor, n, vx, vy, lim[0] + sorte(qual, 1) * (lim[1] - lim[0]), qual + semente * 1000)


def tabuas(P, larg, cor, base=3, lim=(.34, .62), falta=0., semente=1, vao=1, prego=True, redonda=False, longe=0, torto=0, varia=0.):
    """tábuas (ou toras, redonda) atravessadas na rua: cada uma acaba num ponto, com a ponta lascada;
    longe > 0: uma a cada `longe` px, soltas no chão; torto = px que a raiz serpenteia; varia = quanto a grossura muda de uma para outra"""
    r = np.random.default_rng(semente)
    ao, atr = (YY, XX) if P.ns else (XX, YY)                       # ao longo da rua, atravessado
    passo = longe or larg
    n = round(S / passo)
    i = (ao * n // S) % n
    meio = (i + .5) * S / n + (sorte(i, 5) - .5) * (passo - larg) * .7
    meio = meio + np.round((B.manso(3, r) - .5) * (0 if not longe else 6))
    curva = np.sin(atr * 2 * np.pi / 128 + i * 2.1) * torto + np.sin(atr * 2 * np.pi / 256 * 5 + i * 1.3) * torto * .4
    v = np.round(ao + .5 - meio - curva)
    w = (larg / 2 - vao / 2 - (sorte(i, 6) > .7) * .6) * (1 + (sorte(i, 11) - .5) * 2 * varia)
    m = (np.abs(v) <= w) & (sorte(i, 9) >= falta)
    s = sorte(i, 2)
    veio = ruido(ao + i * 13 + 900, (atr + i * 37) // 9, 1)
    nv = base + (s > .72) * 1 - (s < .28) * 1 - (veio > .36) * 1
    if redonda:
        nv = base + np.where(v < -w * .35, 1, np.where(v > w * .4, -1, 0)) - (np.abs(v) > w - 1) * 1 - (veio > .3) * 1
    else:
        nv = nv + (v <= -w + 1) * 1 - (v >= w - 1) * 2
        nv = np.where(prego & np.isin((atr + (i % 3) * 5) % 64, (20, 21)) & (np.abs(v) < w - 1), base - 3, nv)
    lasca = ruido(ao + 900, i * 0 + i + 900, 1) * .06
    fim = lim[0] + sorte(i, 1) * (lim[1] - lim[0]) + lasca
    dx, dy = (0, -v) if P.ns else (-v, 0)
    P.poe(m, cor, nv, dx, dy, fim, i + semente * 1000)


def junta(P, cor, base=1, lim=.6, chance=1., semente=1):
    """o que enche o vão entre as peças (gelo, musgo, areia, terra); acompanha a peça mais perto,
    mas só no miolo da rua: a pedra da beira fica solta no chão. chance = quanto do vão"""
    m = ~P.tem & (liso_(9, semente + 40) < chance)
    volta = np.tile(P.tem, (3, 3))
    d, (iy, ix) = distance_transform_edt(~volta, return_indices=True)
    d, iy, ix = (q[S:2 * S, S:2 * S] for q in (d, iy, ix))
    dy, dx = iy - S - YY + P.dy[iy % S, ix % S], ix - S - XX + P.dx[iy % S, ix % S]
    n = base + (ruido(XX, YY, 2) > .3) * 1 - (ruido(XX + 9, YY, 3) < -.4) * 1
    P.poe(m & (d < 7), cor, n, dx, dy, np.maximum(P.lim[iy % S, ix % S], lim), -1)


def cobre(P, cor=None, quanto=.3, manchas=6, base=2, semente=1, franja=.05):
    """areia, neve ou musgo por cima do piso, em manchas; sem cor = o próprio chão do bioma aparece"""
    f = liso_(manchas, semente + 60) + ruido(XX, YY, 2) * franja
    m = f > 1 - quanto
    if cor is None:
        P.tem &= ~m
        return
    beira = f < 1 - quanto + .02
    P.poe(m & P.tem, cor, base - beira * 1 + (f > 1 - quanto * .45) * 1, P.dx, P.dy, P.lim, P.id)


def grava_(P, desenho, chance=.2, nivel=-1, semente=1):
    """entalhe no meio de algumas peças; desenho = linhas de texto, x = sulco, o = luz"""
    h, w = len(desenho), max(map(len, desenho))
    t = np.zeros((h, w), int)
    for j, l in enumerate(desenho):
        for i, c in enumerate(l):
            t[j, i] = {"x": 1, "o": 2}.get(c, 0)
    a, b = np.round(-P.dx + w / 2).astype(int), np.round(-P.dy + h / 2).astype(int)
    m = P.tem & (P.id >= 0) & (sorte(P.id, 20 + semente) < chance) & (a >= 0) & (a < w) & (b >= 0) & (b < h)
    v = np.zeros((S, S), int)
    v[m] = t[b[m], a[m]]
    tom(P, v == 1, nivel)
    tom(P, v == 2, 1)


def tom(P, m, n):
    """sobe ou desce degraus na rampa de quem já está desenhado"""
    m = m & P.tem
    for c in np.unique(P.cor[m], axis=0):
        k = tuple(int(v) for v in c)
        for r in RAMPAS.values():
            if k in r:
                P.cor[m & (P.cor == c).all(-1)] = r[int(np.clip(r.index(k) + n, 0, len(r) - 1))]
                break


def sulcos(P, nivel=-1, lados=(-22, 22), larg=5, semente=1):
    """marca de roda ao longo da rua, falhada"""
    ao, atr = (YY, XX) if P.ns else (XX, YY)
    onda = np.round((B.manso(3, np.random.default_rng(semente)) - .5) * 8)
    for a in range(0, S, 64):
        for l in lados:
            d = np.abs((atr + onda - a - 32 - l + S / 2) % S - S / 2)
            tom(P, (d < larg / 2) & (ruido(ao // 6 + 900, atr * 0 + a + l + 900) > -.3), nivel)


def rodelas(P, passo=3, casca=None, semente=1):
    """anéis de crescimento na tora fatiada; casca = rampa da beira do disco"""
    r = np.hypot(P.dx + (sorte(P.id, 4) - .5) * 3, P.dy * 1.2 + (sorte(P.id, 5) - .5) * 3) + (B.torto(16, np.random.default_rng(semente), 8) - .5) * 3
    tom(P, (r % passo < 1) & (P.id >= 0), -1)
    if casca:
        fora = P.tem & (distance_transform_edt(np.tile(P.tem, (3, 3)))[S:2 * S, S:2 * S] < 2.2)
        P.poe(fora, casca, 2 + (P.dy > 0) * 1 - (P.dy < -4) * 1, P.dx, P.dy, P.lim, P.id)


def brilho(P, quanto=.05, manchas=9, semente=1):
    """regra do calor das casas: a fresta funda guarda brasa em poucos pontos e esfria até o carvão"""
    f = liso_(manchas, semente + 80)
    volta = distance_transform_edt(~np.tile(P.id >= 0, (3, 3)))[S:2 * S, S:2 * S]
    q = np.clip((f - (1 - quanto)) / quanto, 0, 1)
    vao = binary_closing(np.tile(P.id >= 0, (3, 3)), iterations=2)[S:2 * S, S:2 * S]     # só fresta estreita, nunca buraco de pedra que falta
    m = (P.id < 0) & (q > 0) & vao
    n = np.clip(1 + q * 4 + (volta > 1.2) * 1 + (ruido(XX, YY, 2) > .3) * 1, 0, 5)
    P.poe(m, "brasa", n, P.dx, P.dy, np.maximum(P.lim, .6), P.id)


def enterra(P, de, quanto=.4, fundo=.6, manchas=14, trechos=.03, semente=1):
    """desenha a camada `de` e devolve o que havia embaixo em parte dela: quanto = parte das peças
    que afunda por um lado (até `fundo` do tamanho); trechos = parte da área que
    o chão cobre de vez (tora que some e volta)"""
    antes = {k: getattr(P, k).copy() for k in ("cor", "tem", "dx", "dy", "lim", "id")}
    k = dict(de)
    CAMADAS[k.pop("camada")](P, *k.pop("args", ()), **k)
    nova = P.tem & (P.id != antes["id"])
    ids, inv = np.unique(P.id, return_inverse=True)
    inv = inv.reshape(P.id.shape)
    a = sorte(P.id, 31) * 2 * np.pi
    p = -(P.dx * np.cos(a) + P.dy * np.sin(a))
    alto, baixo = np.full(len(ids), -1e9), np.full(len(ids), 1e9)
    np.maximum.at(alto, inv[nova], p[nova])
    np.minimum.at(baixo, inv[nova], p[nova])
    v = (p - baixo[inv]) / np.maximum(alto[inv] - baixo[inv], 1)     # 0..1 atravessando a peça
    some = np.where(sorte(P.id, 30) < quanto, fundo * (.35 + .65 * sorte(P.id, 32)), -.1)
    f = B.faixa(B.torto(manchas, np.random.default_rng(semente + 90), 10)) - .5
    m = nova & ((v > 1 - some - f * .5) | (f > .5 - trechos))
    for n, q in antes.items():
        getattr(P, n)[m] = q[m]


def marcas(P, nome, *args, semente=1):
    """marca solta da estrada de terra (tools/tiles/path_textures.py): pedrinhas, folhas, pegadas..."""
    import path_textures as T
    B.SIZE = S
    antes = P.cor.copy()
    getattr(T, nome)(P.cor, np.random.default_rng(semente), *args)
    P.cor[~P.tem] = antes[~P.tem]


CAMADAS = {"terra": terra, "pedras": pedras, "lajes": lajes, "tabuas": tabuas, "escamas": escamas, "junta": junta, "cobre": cobre, "grava": grava_,
           "sulcos": sulcos, "marcas": marcas, "rodelas": rodelas, "brilho": brilho, "enterra": enterra}


def piso(receita, celula):
    qual, ns = celula.split("_")[0], celula.endswith("_ns")
    P = Piso(ns)
    for passo in receita[qual]:
        k = dict(passo)
        nome, args = k.pop("camada"), k.pop("args", ())
        CAMADAS[nome](P, *args, **k)
    peca = np.zeros((S, S, 4), np.uint8)
    peca[..., 0], peca[..., 1] = np.clip(P.dx + 128, 0, 255), np.clip(P.dy + 128, 0, 255)
    peca[..., 2], peca[..., 3] = np.clip(P.lim * 255, 1, 255), 255
    return np.dstack([P.cor * P.tem[..., None], P.tem * 255]).astype(np.uint8), peca


def folha_piso(cidade, receita):
    receita = {"borda": [], **receita}                           # borda: fiada que acompanha a beira de qualquer rua
    a, b = zip(*(piso(receita, c) for c in CELULAS))
    Image.fromarray(np.concatenate(a, 1)).save(os.path.join(PACK, "piso_%s.png" % cidade), optimize=True)
    Image.fromarray(np.concatenate(b, 1)).save(os.path.join(PACK, "piso_%s_peca.png" % cidade), optimize=True)


# ─── objetos ─────────────────────────────────────────────────────────────────

def objeto(o, chao):
    """monta um objeto com as peças das casas e assenta no chão do bioma"""
    T = M.tela(*o.get("tela", (320, 160, 250)))
    for vez in (False, True):
        for passo in o["pecas"]:
            k = dict(passo)
            if k.pop("solto", False) == vez:
                M.PECAS[k.pop("peca")](T, **k)
        if not vez and o.get("assenta", True):
            M.assenta(T, {"id": o["id"], "foot": o["foot"], "door": [-9999, 0], "raso": o.get("raso", 8)}, dict(chao, **o.get("chao", {})))
    ys, xs = np.nonzero(T[..., 3])
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    return T[y0:y1, x0:x1], M.NOITE[y0:y1, x0:x1].copy(), {
        "id": o["id"], "base": [int(M.OX - x0), int(M.OY - y0)], "foot": o["foot"], "door": [0, 0],
        "lights": [["lamp", l] for l in o.get("luzes", [])]}


def folha_rua(cidade, receita):
    feitas = [objeto(o, receita["chao"]) for o in receita["pecas"]]
    x = y = alt = 0
    lugar = []
    for im, *_ in feitas:
        h, w = im.shape[:2]
        if x + w > 512:
            x, y, alt = 0, y + alt + 2, 0
        lugar.append((x, y))
        x, alt = x + w + 2, max(alt, h)
    W = max(a + im.shape[1] for (a, _), (im, *_) in zip(lugar, feitas))
    f, brilho, vs = novo(W, y + alt), novo(W, y + alt), []
    for (x, y), (im, nt, v) in zip(lugar, feitas):
        h, w = im.shape[:2]
        f[y:y + h, x:x + w], brilho[y:y + h, x:x + w] = im, nt
        vs.append({"id": v.pop("id"), "width": w, "rect": [x, y, w, h], **v})
    nome, img = "rua_" + cidade, Image.fromarray(f)
    img.save(os.path.join(PACK, nome + ".png"))
    noite = night_overlay(img)
    noite.alpha_composite(Image.fromarray(brilho))
    noite.save(os.path.join(PACK, nome + "_night.png"))
    json.dump({"res": 1, "sheet": nome + ".png", "night": nome + "_night.png", "variants": vs},
              open(os.path.join(PACK, nome + ".json"), "w"), ensure_ascii=False, indent=1)
    print(nome, img.size, [v["id"] for v in vs])


def contrato(receitas):
    out = {}
    for c, r in receitas.items():
        calcada = {"piso": {"folha": "images/pack/piso_%s.png" % c, "peca": "images/pack/piso_%s_peca.png" % c, "celula": S,
                           **{n: i for i, n in enumerate(CELULAS)}, "beira": r["piso"]["beira"]}} if "piso" in r else {}   # sem piso: fica o calçamento que a cidade já tem
        out[c] = {**calcada, "estrada": r["estrada"], "objetos": "rua_" + c, "luz": r["luz"], "centro": r["centro"], "cerca": r["cerca"],
                  **({"eixo": r["eixo"]} if "eixo" in r else {}),
                  "moveis": [{"id": o["id"], "peso": o["peso"], "onde": o["onde"]} for o in r["pecas"] if "onde" in o]}
    json.dump(out, open(os.path.join(ROOT, "data", "world", "ruas.json"), "w"), ensure_ascii=False, indent=1)


def main():
    B.load_stamps()
    receitas = json.load(open(TABELA))
    for c in sys.argv[1:] or receitas:
        if "piso" in receitas[c]:
            folha_piso(c, receitas[c]["piso"])
        folha_rua(c, receitas[c])
    contrato(receitas)


if __name__ == "__main__":
    main()
