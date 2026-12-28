#!/usr/bin/env python3
"""Peças da missão "Pedra em branco", no cemitério de Ravendell: cova aberta e fechada, pedra lisa e
riscada, trouxa do morto e pá. Tudo com as texturas do projeto:
  terra    grão de images/farm/soil*.png nos tons da terra gasta do bioma (pontos.TERRA)
  pedra    a lápide da cidade (ruas_modelos.json), sem a inscrição e sem o arbusto
  trouxa   saco da vila em tom de pano velho; o casaco é o pano do varal da vila
  pá       cabo (trave) e chapa das picaretas de Nerath

Uso: python3 tools/world/pecas_ravendell.py images/pack  -> cova_ravendell.png/_night.png/.json (formato de rua_*.json)
"""
import copy
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

import pack_modelos as M
import pack_ruas as R
import pack_vila as V
import pontos as P
import ruinas

BIOMA = "darkwood"
TERRA = P.rampa([*P.TERRA[BIOMA], "7a6a5c"]).astype(np.uint8)            # o último tom é a quina que pega luz
FUNDO = P.rampa(["17151b", "211e24", "2b272b"])                          # dentro da cova: a terra sem luz
COVA = (52, 58, 20, 46)                                                   # tela (larg, alt) e base (x, y), igual nas duas
M.RAMPAS["terra_cova"] = [tuple(int(v) for v in c) for c in TERRA]


def grao(w, h, semente=0):
    """-1, 0 ou +1 por ponto: o grão da terra arada da roça"""
    im = np.array(Image.open(os.path.join(R.ROOT, "images/farm/soil1.png")).convert("RGB")).astype(float).mean(-1)
    im = im[:min(im.shape), :min(im.shape)]
    im = im + im.T                                                       # cruzado: some o sulco do arado, fica só o grão
    im = im - nd.gaussian_filter(im, 2.5, mode="wrap")
    im = im - im.mean(1, keepdims=True) - im.mean(0, keepdims=True)
    im = np.roll(im, semente * 5, (0, 1))
    n = (im > np.percentile(im, 80)) * 1 - (im < np.percentile(im, 22)) * 1
    return np.tile(n, (h // n.shape[0] + 1, w // n.shape[1] + 1))[:h, :w]


def monte(T, alto, semente=1):
    """terra amontoada vista em 3/4: alto = altura em px de cada ponto do chão; o da frente cobre o de trás"""
    H, W = alto.shape
    g, r = grao(W, H, semente), np.random.default_rng(semente)
    ru = lambda k: nd.gaussian_filter(r.normal(size=(H, W)), k) * k * 3.5  # ruído com torrão de k px, desvio 1
    z = np.where(alto > 0, np.maximum(alto + (ru(1.) * .7 + ru(2.2) * .9) * (alto / alto.max()) ** .8, .6), 0)
    # torrões que rolaram: no pé do monte e um pouco fora
    pe = (alto < 2.5) & nd.binary_dilation(alto > 0, iterations=3)
    ys, xs = np.nonzero(pe)
    yy, xx = np.mgrid[0:H, 0:W]
    for i in r.choice(len(ys), 16, False):
        z = np.maximum(z, (1 - ((xx - xs[i]) / 1.9) ** 2 - ((yy - ys[i]) / 1.4) ** 2) * r.uniform(1.4, 3))
    dy, dx = np.gradient(nd.gaussian_filter(z, .7))
    luz = (dx * .75 + dy * .45)                                          # sobe para a direita/baixo = virado para a luz
    chao = T.copy()
    # sombra no chão, para a direita e para baixo
    for y, x in zip(*np.nonzero(z > 1.5)):
        for k in range(1, int(z[y, x] * .6) + 2):
            Y, X = y + k // 2, x + k
            if Y < H and X < W and z[Y, X] <= 0:
                T[Y, X] = (TERRA[0] * .8).astype(np.uint8).tolist() + [255] if chao[Y, X, 3] == 255 else M.SOMBRA
    for y in range(H):
        for x in np.nonzero(z[y] > 0)[0]:
            t = int(round(z[y, x]))
            for Y in range(max(0, y - t), y + 1):                       # o grão é o do ponto na tela: a frente não escorre
                T[Y, x] = (*TERRA[int(np.clip(round(2.1 + luz[y, x] * 1.25 + g[Y, x] * .6 - (Y - y + t > 3) * .5), 0, 4))], 255)


def solta(T, m, semente, forca=.8):
    """terra derramada em volta: cheia dentro da máscara, em grumos na beira"""
    r = np.random.default_rng(semente)
    H, W = m.shape
    d = nd.distance_transform_edt(m) - nd.distance_transform_edt(~m)
    v = d / 3 + (nd.gaussian_filter(r.random((H, W)), 1) - .5) * 9 * forca
    g = grao(W, H, semente)
    for y, x in zip(*np.nonzero(v > 0)):
        T[y, x] = (*TERRA[int(np.clip((v[y, x] > .8) + (v[y, x] > 2) * .5 + g[y, x] * .7 + .3, 0, 2))], 255)


def tufos(T, lugares, semente=1):
    r = np.random.default_rng(semente)
    cor = P.rampa(ruinas.CFG["biomas"][BIOMA]["mato"])
    for x, y in lugares:
        q = ruinas.TUFOS[int(r.integers(len(ruinas.TUFOS)))]
        q = q[int(q.shape[0] * .3):, :int(r.integers(6, 10))]
        h, l = q.shape
        for b, a in zip(*np.nonzero(q >= 0)):
            Y, X = y - h + 1 + b, x - l // 2 + a
            if 0 <= Y < T.shape[0] and 0 <= X < T.shape[1] and not (b == h - 1 and a % 3 == 1):
                T[Y, X] = (*cor[min(q[b, a], len(cor) - 1)], 255)


def elipse(yy, xx, cx, cy, rx, ry, e=2.):
    return 1 - (np.abs((xx - cx) / rx) ** e + np.abs((yy - cy) / ry) ** e)


def cova(aberta):
    W, H, bx, by = COVA
    T = V.novo(W, H)
    yy, xx = np.mgrid[0:H, 0:W]
    x0, x1, y0, y1 = bx - 10, bx + 10, by - 34, by                        # a boca da cova
    r = np.random.default_rng(5)
    beira = nd.gaussian_filter(r.random((H, W)), 1.4) * 8 - 4
    if not aberta:
        solta(T, elipse(yy, xx, bx + 1, by - 16, 15, 21, 3) > 0, 3)
        solta(T, elipse(yy, xx, bx + 19, by - 14, 5, 12) > 0, 4, 1.3)    # o que sobrou de onde estava o monte
        q = np.clip(elipse(yy, xx, bx, by - 15, 11.5, 18.5, 2.6) + beira * .03, 0, 1)
        monte(T, q ** .5 * 4.2, 2)
        tufos(T, [(bx - 13, by + 2), (bx + 25, by - 1), (bx + 13, by + 5)], 3)
        return T
    solta(T, elipse(yy, xx, bx + 1, by - 16, 15, 21, 4) > 0, 3)
    solta(T, elipse(yy, xx, bx + 19, by - 15, 9, 19) > 0, 4)
    g = grao(W, H, 2)
    m = elipse(yy, xx, (x0 + x1) / 2 - .5, (y0 + y1) / 2, 10.3, 17.5, 6) + beira * .13 > 0
    m = nd.binary_opening(m, iterations=1)
    topo = np.where(m.any(0), m.argmax(0), H)
    prof = yy - topo[None]                                               # quanto abaixo da beira de trás
    esq = np.cumsum(m, 1) - 1
    dir_ = np.cumsum(m[:, ::-1], 1)[:, ::-1] - 1
    # parede do fundo: camadas de terra que escurecem para baixo; dos lados, a direita pega luz
    n = np.select([prof < 2 + beira * .5, prof < 6 + beira, prof < 11 + beira], [2, 1, 0], -1)
    cor = np.where(n[..., None] >= 0, TERRA[np.clip(n + g * (n > 0), 0, 3)], FUNDO[np.clip(1 + g, 0, 2)])
    lado = (prof >= 3) & (dir_ < 2 + (beira > .2)) & (yy < y1 - 6)
    cor = np.where(lado[..., None], TERRA[np.clip(1 - (dir_ == 2) + (g > 0) * (dir_ < 2), 0, 2)], cor)
    escuro = (prof >= 3) & (esq < 3)
    cor = np.where(escuro[..., None], FUNDO[0], cor)
    T[m, :3], T[m, 3] = cor[m], 255
    # quina: a beira de baixo e a da esquerda acendem, a terra está virada para cima
    quina = ~m & np.roll(m, 1, 0) & (beira > -.5)
    T[quina, :3], T[quina, 3] = TERRA[np.clip(3 + g[quina], 2, 4)], 255
    q = np.clip(elipse(yy, xx, bx + 20, by - 13, 8.5, 17, 2) + beira * .05, 0, 1)
    monte(T, q ** .7 * 11, 12)
    tufos(T, [(bx - 13, by + 2), (bx + 25, by + 6), (bx - 14, by - 29)], 3)
    return T


def risca(T):
    """nome riscado à mão com ponta de ferro: traços tortos, que não formam letra: sulco escuro, lasca clara em cima"""
    clara, funda = M.RAMPAS["rocha_cinza"][3], M.RAMPAS["pedra_escura"][1]
    for a, b in RISCOS:
        n = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
        for i in range(n + 1):
            x, y = (M.OX + round(a[0] + (b[0] - a[0]) * i / n), M.OY + round(a[1] + (b[1] - a[1]) * i / n))
            T[y, x, :3] = funda
            if i % 3 == 0 and tuple(T[y, x - 1, :3]) != funda:
                T[y, x - 1, :3] = clara


RISCOS = [((-5, -24), (-5, -20)), ((-3, -23), (-4, -20)), ((-2, -21), (0, -23)), ((1, -23), (2, -20)), ((4, -24), (4, -21)), ((5, -21), (7, -22)),
          ((-4, -16), (-3, -14)), ((-1, -16), (-1, -15)), ((1, -15), (4, -16)), ((5, -17), (5, -14))]


def lapide(riscada):
    o = copy.deepcopy(next(p for p in json.load(open(R.TABELA))["ravendell"]["pecas"] if p["id"] == "lapide"))
    o["pecas"] = [dict(p, base=4) for p in o["pecas"] if p["peca"] == "poligono"]      # pedra nova: um tom acima
    if riscada:
        M.PECAS["risca"] = lambda T: risca(T)
        o["pecas"].append({"peca": "risca"})
    return objeto(o, {"monte": "terra_cova", "alto": 3, "tufo": "musgo", "denso": .1})


def objeto(o, chao):
    im, _, v = R.objeto(o, chao)
    return im, v["base"], o["foot"]


# casaco dobrado visto em 3/4: em cima a gola aberta, na frente as duas camadas
DOBRA = ["22400042222", "22240422222", "22224222222", "22222222221", "00000000000", "12222222211", "00000000000"]


def trouxa():
    v = json.load(open(os.path.join(R.PACK, "vila.json")))["variants"]
    f = np.array(Image.open(os.path.join(R.PACK, "vila.png")).convert("RGBA"))

    def corta(id, a, b, c, d):
        x, y = next(q["rect"] for q in v if q["id"] == id)[:2]
        return f[y + b:y + d, x + a:x + c].copy()

    def monta(T):
        saco = V.solido(corta("sacos", 0, 0, 17, 22))                    # trouxa amarrada: o saco da vila, de pano velho
        saco = np.concatenate([saco[:4], saco[8:]])                      # pescoço curto
        saco = M.encolhe(V.rampa(saco, [M.RAMPAS["osso"][k] for k in (0, 1, 1, 2, 3)]), 15)
        M.cola(T, saco, -8, -saco.shape[0] + 1)
        trama = V.luz(V.solido(corta("varal", 22, 12, 33, 19)))          # casaco dobrado: a trama do varal em duas camadas
        n = np.array([[int(c) for c in l] for l in DOBRA]) + (trama > np.percentile(trama, 75)) * 1
        casaco = np.dstack([np.array(M.RAMPAS["telha_ardosia"], np.uint8)[np.clip(n, 0, 4)], np.full(n.shape, 255, np.uint8)])
        casaco[[0, 0, -1], [0, -1, -1]] = 0
        M.cola(T, casaco, -2, -casaco.shape[0] + 3)
    M.PECAS["trouxa_morto"] = monta
    return objeto({"id": "trouxa_morto", "foot": [12, 5], "pecas": [{"peca": "trouxa_morto"}]},
                  {"monte": "terra_cova", "alto": 0, "tufo": "musgo", "denso": 0})


def pa():
    pecas = [{"peca": "poligono", "pontos": [[-4, 0], [-4, -7], [-2, -10], [3, -10], [5, -7], [5, 0]], "cor": "chapa", "base": 3},
             {"peca": "trave", "a": [0, -6], "b": [2, -28], "larg": 2, "cor": "gravetos", "base": 3},
             {"peca": "trave", "a": [-1, -28], "b": [6, -28], "larg": 2, "cor": "gravetos", "base": 4}]
    return objeto({"id": "pa", "foot": [8, 4], "pecas": pecas}, {"monte": "terra_cova", "alto": 3, "tufo": "musgo", "denso": 0})


def todas():
    W, H, bx, by = COVA
    sai = {"cova_aberta": (cova(True), [bx, by], [20, 34]), "cova_fechada": (cova(False), [bx, by], [0, 0])}
    sai.update(pedra_branco=lapide(False), pedra_branco_riscada=lapide(True), trouxa_morto=trouxa(), pa=pa())
    return sai


def main(pasta):
    feitas = todas()
    f = V.novo(sum(im.shape[1] + 2 for im, *_ in feitas.values()), max(im.shape[0] for im, *_ in feitas.values()))
    x, vs = 0, []
    for id, (im, base, foot) in feitas.items():
        h, w = im.shape[:2]
        f[:h, x:x + w] = im
        vs.append({"id": id, "width": w, "rect": [x, 0, w, h], "base": base, "foot": foot, "door": [0, 0], "lights": []})
        x += w + 2
    img = Image.fromarray(f)
    img.save(os.path.join(pasta, "cova_ravendell.png"))
    R.night_overlay(img).save(os.path.join(pasta, "cova_ravendell_night.png"))      # como em pack_ruas.folha_rua
    json.dump({"res": 1, "sheet": "cova_ravendell.png", "night": "cova_ravendell_night.png", "variants": vs}, open(os.path.join(pasta, "cova_ravendell.json"), "w"), ensure_ascii=False, indent=1)
    print([(v["id"], v["rect"][2:], v["base"]) for v in vs])


if __name__ == "__main__":
    main(sys.argv[1])
