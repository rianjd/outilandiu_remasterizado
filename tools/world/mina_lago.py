#!/usr/bin/env python3
"""Mina do lago (missão mina_do_lago) por fora: a mina do velho rei, na margem leste do lago de Tharion.
Mesma máquina da mina de Brasa (mina_fora.py), com outro morro (baixo, comprido, com mato), boca de
cantaria no lugar da escora de madeira, bueiro de onde sai o córrego e carga do castelo na frente.

Origem das partes: rocha, terra gasta, candeeiro e mato de mina_fora/ruinas; arco e hera de pack_modelos;
carroça e caixotes de images/pack/vila; sacos de mina_lago_sacos.py. Inventado aqui: só a marca da torre.

  python3 mina_lago.py                    grava images/world/mina_lago (chão, pedaços das duas versões, mina.json)
  python3 mina_lago.py prancha.png [selada]   só mostra
  python3 mina_lago.py mundo              escreve o córrego em world_data/continent/water.bin e a mancha
                                          (images/world/mina_lago/mancha_lago.png). SÓ para a prévia: no
                                          jogo quem grava as duas é gen_continent.py
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

import mina_fora as F
import mina_lago_sacos as Z
import pack_modelos as M
import pontos as P
import ruinas as R

OUT = os.path.join(R.ROOT if hasattr(R, "ROOT") else os.path.join(os.path.dirname(__file__), "..", ".."), "images", "world", "mina_lago")
TELA = F.TELA
BOCA = (352, 291)
BUEIRO = (262, 297)
CENTRO = (37448, 27688)                                              # "tharion" em world.json
ORIGEM = (CENTRO[0] + 4330 - BOCA[0], CENTRO[1] - 540 - BOCA[1])     # canto do recorte no mundo
PEDRA = ["454250", "5c5963", "767278", "908b8c", "aaa5a1", "c4beb5"]  # a rocha cinza do pack, um pouco mais fria que a de Brasa
# morro baixo e comprido: [x, altura no meio, onde encosta no chão ao sul, ao norte]
PERFIL = np.array([[130, 6, 262, 236], [148, 34, 278, 206], [168, 58, 284, 184], [200, 76, 284, 172], [238, 92, 288, 160], [276, 86, 290, 154], [318, 104, 290, 146],
                   [356, 112, 290, 140], [398, 100, 289, 146], [436, 72, 288, 158], [470, 78, 290, 168], [508, 58, 286, 186], [546, 34, 278, 208], [576, 6, 262, 236]], float)
RODADO = [(352, 300), (350, 326), (338, 350), (330, 378), (342, 408), (368, 434), (404, 462)]      # por onde a carroça vem
SACAS = [(300, 318), (286, 328), (272, 332)]                          # do carregamento até a água: pó derramado
CINZA = (150, 148, 150)


def selo(im, x, y, cor):
    """o carimbo redondo do paço, queimado na tábua ou na pedra; falha onde rasparam"""
    d = Z.SELO
    for j, l in enumerate(d):
        for i, c in enumerate(l):
            if c == "#" and im[y + j, x + i, 3] == 255 and ((i * 7 + j * 3) % 11 or 1 < i < 7):
                im[y + j, x + i, :3] = (np.array(cor) * .8 + im[y + j, x + i, :3] * .2).astype(np.uint8)


def recorte(folha, vid):
    j = json.load(open(os.path.join(M.PACK, folha + ".json")))
    v = next(q for q in j["variants"] if q["id"] == vid)
    x, y, w, h = v["rect"]
    return np.array(Image.open(os.path.join(M.PACK, folha + ".png")).convert("RGBA"))[y:y + h, x:x + w].copy(), v["base"]


def empoa(im, forca=.5, topo=.5):
    """pó cinza assentado na metade de cima da peça"""
    h, w = im.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    v = (im[..., 3] == 255) & (M.ruido(xx, yy, 2) * .5 + forca - yy / h * topo > .1)
    lum = im[..., :3].astype(float).mean(-1, keepdims=True)
    im[..., :3] = np.where(v[..., None], im[..., :3] * .45 + (lum * .75 + np.array(CINZA) * .25) * .55, im[..., :3]).astype(np.uint8)
    return im


class Lago(F.Mina):
    batido = P.Ponto.batido
    faixa = 92, 580                                                # começa antes do morro: sem semente ali a pedra da ponta estica

    def poe(self, x, y, im, base, pe=6):
        self.monta(x - R.MARGEM, y - R.MARGEM, lambda T: M.cola(T, im, -base[0], -base[1]), pe)

    def boca(self):
        """portal de cantaria do velho rei: arco de pedra, pilares, degrau, hera; duas escoras novas dentro"""
        sel = self.selada

        def f(T):
            t = lambda a, b, l, c="madeira", n=2: P.trave(T, a, b, l, c, n)
            M.muro(T, -40, 41, -70, 0, "tijolo", "pedra_igreja", 2, 0, 3, 1)
            yy, xx = np.mgrid[-58:1, -24:25]
            vao = M.moldura(T, (0, 0), 48, 56, "redondo", "pedra_igreja", 2, 5, 4)
            yy, xx = np.mgrid[-56:0, -24:24]
            fundo = np.where(yy < -26, 0, np.where(yy < -9, 0, 1))
            M.grava(T, 0, 0, xx, yy, vao, "basalto", fundo)
            M.grava(T, 0, 0, xx, yy, vao & (yy > -10 + np.abs(xx) * .22), "terra_morta", yy * 0)
            M.grava(T, 0, 0, xx, yy, vao & (yy > -5 + np.abs(xx) * .12), "terra_morta", yy * 0 + 1)
            for a, b in (((-15, -40), (-16, -5)), ((15, -40), (16, -5)), ((-19, -41), (19, -40))):       # escora nova, na sombra
                t(a, b, 4, "madeira_escura", 1)
            if sel:
                for a, b, k, c in ((-13, -26, 1, 1), (12, -23, 2, 1), (0, -20, 0, 1), (-16, -11, 3, 1), (15, -10, 0, 1), (1, -7, 1, 2), (-10, 0, 2, 2), (11, 1, 3, 2)):
                    M.pedras(T, [[a, b, k]], "mina_funda" if c == 1 else "mina")
                t((-23, -34), (22, -19), 6, "madeira", 2); t((-22, -15), (23, -30), 6, "madeira", 1)
            for s in (-1, 1):
                M.pilastra(T, s * 37, -72, 1, 9, "pedra_igreja")
            M.cornija(T, -46, 47, -78, 6, "pedra_igreja")
            M.muro(T, -7, 8, -76, -58, "liso", "pedra_igreja", 4, borda=2)                                 # fecho do arco com a torre
            selo(T, M.OX - 4, M.OY - 71, M.RAMPAS["pedra_igreja"][0])
            M.hera(T, 20, 46, -76, -16, 3)
            M.hera(T, -46, -30, -78, -44, 7)
            M.muro(T, -31, 32, 0, 4, "liso", "pedra_igreja", 3, borda=1)                                  # soleira gasta
        self.monta(*[v - R.MARGEM for v in BOCA], f, 12)

        def g(T):                                                    # bueiro: a água da galeria sai por aqui
            M.muro(T, -19, 20, -27, 0, "tijolo", "pedra_igreja", 1, 0, 5, 1)
            vao = M.moldura(T, (0, 0), 20, 18, "redondo", "pedra_igreja", 1, 4, 3)
            yy, xx = np.mgrid[-18:0, -10:10]
            M.grava(T, 0, 0, xx, yy, vao, "basalto", yy * 0)
            agua = vao & (yy > -8)
            T[M.OY + yy[agua], M.OX + xx[agua]] = [*(96, 112, 122), 255]
            fio = agua & ((xx + yy // 3) % 7 < 2)
            T[M.OY + yy[fio], M.OX + xx[fio]] = [*(146, 158, 162), 255]
            M.hera(T, 13, 21, -28, -10, 9)
        self.monta(BUEIRO[0] - R.MARGEM, BUEIRO[1] - R.MARGEM, g, 8)

    def carga(self):
        """o que o castelo deixa na porta: caixotes e sacos marcados com a torre, tudo com pó"""
        cx, bx = recorte("vila", "caixotes")
        for x, y in ((5, 25), (28, 12), (28, 25)):
            selo(cx, x + 2, y + 2, (52, 34, 30))
        sc, bs = Z.junta(Z.PILHA)
        self.poe(424, 322, empoa(cx, .30, .7), bx)
        self.poe(468, 340, empoa(sc, .12, .6), bs)
        ca, bc = recorte("vila", "carroca")
        A = 22
        topo = np.zeros((ca.shape[0] + A, ca.shape[1], 4), np.uint8)
        topo[A:] = ca
        yy, xx = np.mgrid[0:topo.shape[0], 0:topo.shape[1]]
        palha = (topo[..., 3] == 255) & (yy < A + 26) & (topo[..., 0].astype(int) - topo[..., 2] > 40) & (topo[..., 1].astype(int) - topo[..., 2] > 26)      # tira o feno: vai saco
        topo[palha] = 0
        topo[palha & (yy >= A + 20)] = [*np.median(ca[24:30, 8:50].reshape(-1, 4), 0).astype(int)]              # a tábua que o feno cobria
        frente = topo.copy()
        frente[:A + 14] = 0                                          # a tábua da frente cobre o pé dos sacos
        fundo = np.zeros_like(topo)
        fundo[A + 10:A + 18, 2:54] = [*M.RAMPAS["madeira_escura"][1], 255]
        carga = Z.junta([("deitado", -13, -6, 3, False, False), ("deitado", 13, -6, 5, False, True), ("deitado", 0, -15, 8, True, False), ("deitado", -12, 0, 6, True, True), ("deitado", 12, 0, 9, True, False)])[0]
        carga = empoa(carga, .12, .6)
        y, x = A + 24 - carga.shape[0], 28 - carga.shape[1] // 2
        q = fundo[y:y + carga.shape[0], x:x + carga.shape[1]]
        q[carga[..., 3] > 0] = carga[carga[..., 3] > 0]
        fundo[A + 22:] = 0
        v = frente[..., 3] > 0
        fundo[v] = frente[v]
        self.poe(404, 398, fundo, (bc[0], bc[1] + A), 8)

    def lajes(self, chao, rampa_, mato, limpa, capas):
        super(F.Mina, self).lajes(chao, rampa_, mato, limpa, capas)
        tr = M.curva([[a, b, 0] for a, b in RODADO], 1.)[:, :2]
        pisado = [(*BOCA, 34), (440, 338, 20)] + [(*q, 12) for q in tr[::9]]
        g = F.G.terra_gasta(self.gasto, self.bioma, 6, pisado)
        v = (g[..., 3] > 0) & (chao[..., 3] < 255)
        chao[v] = np.where((chao[v][:, 3:] > 0) & [True, True, True, False], g[v] * .72, g[v]).astype(np.uint8)
        yy, xx = np.mgrid[0:chao.shape[0], 0:chao.shape[1]].astype(float)
        # rodas: dois sulcos rasos e o capim deitado entre eles, em véu, que falham e pegam a cor do chão
        d, p, comp = F.beirada(RODADO, xx, yy)
        some = np.clip((comp - p) / 90, 0, 1) * np.clip(p / 14, 0, 1) * (R.macio(self.rng, chao.shape[:2], 13) > .3)
        fino = R.macio(self.rng, chao.shape[:2], 3) - .5
        for s in (-1, 1):
            e = d - s * 12 + fino * 1.6
            veu(chao, np.abs(e) < 2.4, (56, 44, 40), 92 * some)
            veu(chao, (e > 2.4) & (e < 3.6), (206, 190, 140), 46 * some)
        veu(chao, (np.abs(d) < 8) & (fino > .1), (44, 58, 40), 34 * some)
        # pó derramado: da pilha de sacos e da soleira até a beira do córrego
        dd, _p, _c = F.beirada(SACAS, xx, yy)
        po = np.maximum(np.clip(1 - np.abs(dd) / 15, 0, 1), np.clip(1 - np.hypot((xx - 455) / 44, (yy - 342) / 15), 0, 1))
        po = np.maximum(po, np.clip(1 - np.hypot((xx - 330) / 40, (yy - 312) / 13), 0, 1) * .9)
        po = np.maximum(po, np.clip(1 - np.hypot((xx - 404) / 44, (yy - 402) / 11), 0, 1) * .6)
        po = po * 1.3 + (R.macio(self.rng, po.shape, 7) - .5) * .9 + fino * .5
        for corte, a in ((.42, 70), (.68, 72), (.95, 60)):
            veu(chao, po > corte, (166, 163, 164), a)


def veu(im, m, cor, a):
    a = np.broadcast_to(a, m.shape)
    m = m & (a > 4)
    k = (a[m] / 255)[:, None]
    v = im[m].astype(float)
    cheio = v[:, 3:] > 0
    im[m] = np.round(np.where(cheio, np.c_[v[:, :3] * (1 - k) + np.array(cor) * k, v[:, 3:]], np.c_[np.tile(cor, (len(v), 1)), a[m]])).astype(np.uint8)


def _planta(r):
    m = R.MARGEM
    tr = M.curva([[a, b, 0] for a, b in RODADO], 1.)[:, :2]
    p = [("encosta",), ("batido", BOCA[0] - m, BOCA[1] + 20 - m, 62, 26, 1.1), ("batido", 440 - m, 338 - m, 56, 18, .95)]
    p += [("batido", tr[k][0] - m, tr[k][1] - m, 28 - k * .05, 13 - k * .02, 1.05 - k / len(tr) * .72) for k in range(0, len(tr), 12)]
    p += [("sopé", [(178, 292, 26, 6, 11, 10), (214, 296, 10, 5, 5, 7), (412, 294, 12, 4, 5, 7), (500, 298, 22, 6, 13, 10), (560, 286, 10, 8, 7, 9), (146, 268, 9, 10, 6, 8),
                    (340, 142, 70, 6, 9, 9), (584, 246, 5, 12, 5, 7), (232, 322, 26, 8, 8, 4.5), (500, 372, 34, 16, 7, 4)])]
    p += [("boca",), ("carga",), ("candeeiro", 306, 316),
          ("peca", 142 - m, 298 - m, "fm", "bush_green2"), ("peca", 536 - m, 304 - m, "fm", "bush_green1"), ("peca", 200 - m, 306 - m, "fm", "bush_green1")]
    return TELA[0] - 2 * m, TELA[1] - 2 * m, p


def pinta(selada=False, bioma="grass", semente=23):
    """o mesmo caminho de mina_fora.pinta, com o morro, a boca e a pedra daqui"""
    b, antes = R.CFG["biomas"][bioma], dict(R.CFG["biomas"][bioma])
    guarda = F.PERFIL, F.BOCA
    F.PERFIL, F.BOCA = PERFIL, BOCA
    b.update(cor=PEDRA, capa={"musgo": .5, "areia": .001})
    M.RAMPAS["mina"] = [R.cor(c) for c in PEDRA]
    M.RAMPAS["mina_funda"] = [R.cor(c) for c in ["2a2a34", "3b3a44", "4f4d57", "66636a", "7e7a7e", "969192"]]
    P.PONTOS["mina"] = _planta
    try:
        m = type("LagoX", (Lago,), {"selada": selada})("mina", bioma, semente)
        CEU, camadas = m.pinta()
        F.rocha.refaz(m, CEU, camadas, np.array([R.cor(c) for c in PEDRA], np.uint8), 4, (24, 52))
        barra = m.barra()
    finally:
        b.clear(); b.update(antes)
        F.PERFIL, F.BOCA = guarda
    corta = lambda im: im[CEU:CEU + TELA[1]]
    return {"chao": corta(camadas[0][1]), "camadas": [(int(q), corta(im)) for q, im in camadas[1:]], "barra": barra, "vidro": m.vidro}


def monte(e):
    im = np.zeros((TELA[1], TELA[0], 4), np.uint8)
    for _b, c in e["camadas"]:
        v = c[..., 3] > 0
        im[v] = c[v]
    return im


def exporta():
    from mina_site import collision_rects
    os.makedirs(OUT, exist_ok=True)
    for nome in ("aberta", "selada"):
        e = pinta(nome == "selada")
        os.makedirs(os.path.join(OUT, "pecas_" + nome), exist_ok=True)
        lista, vidro, (lx, ly) = [], 0, np.mean(e["vidro"], 0)
        for p, im in F.pedacos(e["camadas"]):
            p["file"] = "%03d.png" % len(lista)
            Image.fromarray(im).save(os.path.join(OUT, "pecas_" + nome, p["file"]), optimize=True)
            v = int(ly) - p["y"], int(lx) - p["x"]
            if 0 <= v[0] < im.shape[0] and 0 <= v[1] < im.shape[1] and im[v][3] == 255:
                vidro = len(lista)                             # o da frente ganha o candeeiro
            p["lights"] = []
            lista.append(p)
        if nome == "aberta":                                   # só há fogo com a mina aberta
            lista[vidro]["lights"] = [["lamp", float(lx), float(ly)]]
        json.dump(lista, open(os.path.join(OUT, "pecas_%s.json" % nome), "w"))
        print(nome, len(lista), "pedaços")
        if nome == "aberta":
            Image.fromarray(e["chao"]).save(os.path.join(OUT, "mina_chao.png"), optimize=True)
            lx, ly = np.mean(e["vidro"], 0)
            json.dump({"origin": ORIGEM, "size": TELA, "base_y": 302, "hole": [ORIGEM[0] + BOCA[0], ORIGEM[1] + BOCA[1]], "bueiro": [ORIGEM[0] + BUEIRO[0], ORIGEM[1] + BUEIRO[1]],
                       "clear": [ORIGEM[0] + 80, ORIGEM[1] + 90, 510, 450], "lamp": [float(lx), float(ly)], "solid": collision_rects(e["barra"]),
                       "stain_rect": STAIN, "corrego": CORREGO}, open(os.path.join(OUT, "mina.json"), "w"))


# ─── água: córrego e mancha ──────────────────────────────────────────────────
_o = lambda pts: [(ORIGEM[0] + x, ORIGEM[1] + y) for x, y in pts]
CORREGO = _o([(262, 302), (257, 324), (226, 338), (176, 336), (128, 352), (74, 384), (30, 390), (-30, 402), (-90, 420), (-150, 432)])
STAIN = [CENTRO[0] + 2560, CENTRO[1] - 1240, 1800, 1520]              # x, y, largura, altura (px do mundo)


def curva_corrego(linha=None):
    return M.curva([[a_, b_, 0] for a_, b_ in (linha or CORREGO)], 2.)[:, :2]


def mancha(val):
    """a mancha no lago, com a água já posta (val: distância com sinal, tiles); chamada por gen_continent.py"""
    p = curva_corrego()
    # mancha, 4 px por ponto: cheia no córrego, abre em leque no lago e some ao longe, com beirada em fiapos
    h, l = STAIN[3] // 4, STAIN[2] // 4
    gy, gx = np.mgrid[0:h, 0:l]
    px, py = gx * 4. + STAIN[0], gy * 4. + STAIN[1]
    dc, _ = F.cKDTree(p).query(np.c_[px.ravel(), py.ravel()])
    dc = dc.reshape(px.shape)
    foz = CORREGO[-1]
    r = np.random.default_rng(8)
    nuvem = R.macio(r, px.shape, 34) * .6 + R.macio(r, px.shape, 13) * .28 + R.macio(r, px.shape, 5) * .12 - .5
    # a corrente leva o pó pela margem sul até a saída do lago
    sai = np.array(M.curva([[*foz, 0], [foz[0] - 170, foz[1] + 90, 0], [foz[0] - 500, foz[1] + 270, 0], [foz[0] - 740, foz[1] + 400, 0], [foz[0] - 1080, foz[1] + 520, 0], [foz[0] - 1300, foz[1] + 640, 0]], 4.))[:, :2]
    ds, k = F.cKDTree(sai).query(np.c_[px.ravel(), py.ravel()])
    ds, k = ds.reshape(px.shape), k.reshape(px.shape) / len(sai)
    leque = np.clip(1 - np.hypot(px - foz[0], (py - foz[1]) * 1.15) / 420, 0, 1)
    faixa = np.clip(1 - ds / (110 + 170 * np.sin(np.clip(k, 0, 1) * 2.4)), 0, 1) ** .7 * (.92 - .62 * k)
    f = np.maximum(leque ** .8 * 1.05, faixa) + nuvem * .75 * np.clip(np.maximum(leque, faixa) * 3, 0, 1)
    f = np.maximum(f, np.clip(1.25 - dc / 60, 0, 1) * (px > foz[0] - 40) * .85 + nuvem * .2 * (dc < 50))
    prof = nd.map_coordinates(val, [(py + 2) / 16 - .5, (px + 2) / 16 - .5], order=1)      # como o shader lê
    f = np.clip(f, 0, 1) * np.clip(1.1 - prof * 1.6 + nuvem * 1.2, 0, 1)      # na água e, mais fraco, na beira molhada
    Image.fromarray((f * 255).astype(np.uint8)).save(os.path.join(OUT, "mancha_lago.png"))
    print("água e mancha", f.shape, round(float((f > .2).mean()), 3))


def mundo():
    import gen_continent as C
    import grids
    w = json.load(open(os.path.join(C.OUT, "world.json")))
    val = grids.load(C.OUT, "water", w).astype(float) * (C.WATER_MAX - C.WATER_MIN) / 255 + C.WATER_MIN
    val = np.minimum(val, C._corrego(val.shape[1], val.shape[0], CORREGO))
    grids.save(C.OUT, water=np.clip((val - C.WATER_MIN) * 255 / (C.WATER_MAX - C.WATER_MIN), 0, 255).astype(np.uint8))
    mancha(val)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        exporta()
    elif sys.argv[1] == "mundo":
        mundo()
    else:
        s = pinta("selada" in sys.argv)
        o = Image.new("RGBA", TELA, (112, 144, 92, 255))
        for k in (s["chao"], monte(s)):
            o.alpha_composite(Image.fromarray(k))
        o.resize((TELA[0] * 2, TELA[1] * 2), 0).save(sys.argv[1])
