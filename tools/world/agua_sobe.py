#!/usr/bin/env python3
"""A água que sobe (missão comeco_brasa): leira na beira do córrego, o fio d'água que sai dela
e vira morro acima, a correnteza do trecho, o limo das pedras e a terra molhada da estrada.

De onde sai cada coisa:
  - leira: images/farm/soil*.png e sprout*.png (os canteiros do jogo), com a borda comida
  - água: os tons que o chão do jogo dá a este córrego (raso, cáustica e espuma)
  - pedras: images/pack/fm.png, "pedra_swamp*"; o limo é o tom do musgo delas
  - folha: laranja da árvore de outono do pack (no shader)
Inventado aqui: o caminho do fio, as mechas de limo e o risco de terra molhada.

Saídas em images/world/agua_sobe/ (posições no agua_sobe.json, em px a partir do centro da vila):
  leira.png, fio.png (folha de quadros), corrente.png (mapa lido por shaders/corrente.gdshader),
  limo.png (pedras), limo_agua.png (mechas dentro d'água), estrada.png
Uso: python3 tools/world/agua_sobe.py
"""
import json
import os

import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree

import grids

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "images", "world", "agua_sobe")
WORLD = os.path.join(ROOT, "world_data", "continent")
T = 16

LEIRA = (-642, -510)                 # canto da leira (64x32)
FPS, QUADROS, COLUNAS = 12, 56, 8
# fio: da beira da leira ao córrego; os pontos de dentro d'água seguem o leito para cima
TERRA = [(-641, -497), (-647, -500), (-654, -496), (-662, -499), (-669, -504), (-677, -505), (-685, -510), (-693, -512)]
AGUA = [(-699, -518), (-701, -527), (-702, -542), (-701, -557), (-696, -570), (-687, -584), (-678, -598), (-667, -612),
        (-657, -625)]
ESTRADA = [(47, 1290), (49, 1330), (45, 1372), (48, 1410), (44, 1445), (47, 1480), (43, 1520), (46, 1560), (44, 1600)]

LUZ = np.array((196, 234, 232))      # espuma da beira, puxada para o frio (o pôr do sol a deixa bege)
CLARO = np.array((152, 206, 204))    # cáustica
MEIO = np.array((113, 161, 146))     # o córrego
FUNDO = np.array((78, 122, 118))
LIMO = [np.array(c) for c in ((57, 78, 48), (78, 111, 56), (108, 143, 72))]


def ruido(x, y, k=0):
    v = np.sin(np.asarray(x) * 127.1 + np.asarray(y) * 311.7 + k * 74.7) * 43758.5453
    return v - np.floor(v)


def suave(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def curva(pts, n=5):
    """Chaikin e depois um ponto a cada 1/4 px; devolve pontos e distância andada"""
    p = np.array(pts, float)
    for _ in range(n):
        q = np.empty((2 * len(p) - 2, 2))
        q[0::2], q[1::2] = p[:-1] * .75 + p[1:] * .25, p[:-1] * .25 + p[1:] * .75
        p = np.vstack([p[:1], q, p[-1:]])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    k = np.arange(0, s[-1], .25)
    return np.stack([np.interp(k, s, p[:, 0]), np.interp(k, s, p[:, 1])], 1), k


def perto(p, s, xs, ys):
    """para cada pixel: distância andada no ponto mais perto e distância com sinal (+ = direita)"""
    d, i = cKDTree(p).query(np.stack([xs.ravel() + .5, ys.ravel() + .5], 1))
    t = np.gradient(p, axis=0)[i]
    v = np.stack([xs.ravel() + .5, ys.ravel() + .5], 1) - p[i]
    lado = np.sign(t[:, 0] * v[:, 1] - t[:, 1] * v[:, 0])
    return s[i].reshape(xs.shape), (d * lado).reshape(xs.shape)


def poe(im, m, cor, a=255):
    """cor por cima, com alfa"""
    a = np.broadcast_to(np.asarray(a, float), m.shape)[m] / 255.
    cor = np.broadcast_to(cor, m.shape + (3,))[m]
    velho, va = im[m][:, :3], im[m][:, 3] / 255.
    na = a + va * (1 - a)
    im[m] = np.c_[(cor * a[:, None] + velho * (va * (1 - a))[:, None]) / np.maximum(na, 1e-6)[:, None], na * 255]


def salva(im, nome):
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(np.clip(im + .5, 0, 255).astype(np.uint8)).save(os.path.join(OUT, nome))


def leira():
    """dois canteiros do jogo emendados, com brotos murchos, a terra puxada para o tom da
    estrada de Brasa e o contorno torto. Devolve também onde há broto (a rega não o escurece)"""
    pega = lambda nome: np.concatenate([np.array(Image.open(os.path.join(ROOT, "images/farm/%s%d.png" % (nome, i))).convert("RGBA")) for i in (2, 1)], 1).astype(float)
    im, bro = pega("soil"), pega("sprout")
    h, w = im.shape[:2]
    y, x = np.mgrid[:h, :w]
    im[..., :3] = im[..., :3] * .72 + im[..., :3].mean(2, keepdims=True) / 95 * np.array((128, 104, 71)) * .28
    broto = (bro[..., 1] > bro[..., 0] * 1.05) & (ruido(x // 5, y // 8, 8) > .3)
    luz = bro[..., :3].mean(2, keepdims=True) / 115
    im[broto, :3] = (np.array((150, 158, 88)) * luz)[broto]       # murcho: o verde seco da grama
    onda = nd.gaussian_filter(ruido(x, y, 3), 2.2, mode="wrap")
    onda = (onda - onda.min()) / np.ptp(onda)
    cx, cy = (x - w / 2 + .5) / (w / 2), (y - h / 2 + .5) / (h / 2)
    fora = (np.abs(cx) ** 5 + np.abs(cy) ** 5) > 1.02 - onda * .55 + (ruido(x, y, 6) - .5) * .12
    im[fora], broto = 0, broto & ~fora
    m = im[..., 3] > 0
    beira = m & ~nd.binary_erosion(m, np.array([[0, 1, 0], [1, 1, 0], [0, 0, 0]], bool))
    im[beira & ~broto, :3] *= .82
    return im, broto


def fio(sol, broto):
    """a folha: rega, a água junta, corre, entra no córrego e vira morro acima"""
    p, s = curva(TERRA + AGUA)
    seco = curva(TERRA)[1][-1]                    # até aqui é terra
    x0, y0 = int(p[:, 0].min()) - 8, int(p[:, 1].min()) - 6
    x1, y1 = LEIRA[0] + sol.shape[1] + 2, LEIRA[1] + sol.shape[0] + 4
    ys, xs = np.mgrid[y0:y1, x0:x1]
    S, D = perto(p, s, xs, ys)
    A = np.abs(D)
    fim = s[-1]
    lx, ly = LEIRA[0] - x0, LEIRA[1] - y0
    H, W = sol.shape[:2]
    ty, tx = np.mgrid[:H, :W]
    tem = sol[..., 3] > 0
    grao = nd.gaussian_filter(ruido(tx, ty, 5), 1.6)
    grao = (grao - grao.min()) / np.ptp(grao)
    r = np.random.default_rng(4)
    sulco = [6, 13, 20, 27]
    gotas = [(float(r.uniform(6, W - 5)), sulco[i % 4] + int(r.integers(-1, 1)), r.uniform(.55, 1.05), int(r.integers(1, 4))) for i in range(26)]
    folha = np.zeros((-(-QUADROS // COLUNAS) * (y1 - y0), COLUNAS * (x1 - x0), 4))
    for q in range(QUADROS):
        t = q / FPS
        im = np.zeros((y1 - y0, x1 - x0, 4))
        # 1) terra molhada: abre em manchas e seca de leste para oeste, atrás da água que sai
        molha = suave(t, 0, .8) * 1.25 - np.hypot((tx - W * .55) / W, (ty - H / 2) / H) * .75 - grao * .35
        seca = 1.35 + 1.5 * (1 - tx / W) + grao * .55
        m = tem & ~broto & (molha > 0) & (t < seca)
        funda = m & (molha > .13) & (t < seca - .16)
        cor = np.where(funda[..., None], sol[..., :3] * (.58, .60, .68), sol[..., :3] * (.77, .78, .82))
        im[ly:ly + H, lx:lx + W][m] = np.concatenate([cor, np.full((H, W, 1), 255.)], 2)[m]
        # 2) gotas em cima da terra: não entram, tremem e escorrem pelo sulco até a ponta
        chegou = 0
        for gx, gy, nasce, tam in gotas:
            sai = 1.15 + .45 * gx / W
            anda = max(0., t - sai)
            x = gx - 62 * anda ** 1.7
            if t < nasce:
                continue
            if x < 3:
                chegou += 1
                continue
            y = gy + (13 - gy) * suave(x, 12, 2)
            comp = max(2, tam) + int(min(2, anda * 6))
            X, Y = lx + int(x), ly + int(y)
            im[Y, X:X + comp] = (*CLARO, 255)
            im[Y + 1, X:X + comp] = (*FUNDO, 255)
            im[Y, X if anda else X + (q // 3) % max(1, comp)] = (*LUZ, 255)
        # 3) o fio
        e = max(0., t - 1.55)
        cabeca = min(26 * e + 24 * e ** 2, fim + 40)
        c = max(0., t - 2.65)
        cauda = 34 * c + 46 * c ** 2
        terra = S < seco
        some = suave(t, 4.6, 3.7)
        if e > 0:
            # rastro úmido no chão, que seca depois
            rastro = terra & (S < cabeca) & (A < 2.7 + ruido(xs, ys, 1) * .9)
            idade = t - 3.05 - S / seco * .9
            rastro &= ruido(xs, ys, 2) > suave(idade, 0, .8)
            poe(im, rastro & (S > 1), np.array((58, 60, 48)), 88)
            corpo = (S > cauda) & (S < cabeca)
            larg = 1.25 + .45 * np.sin(S * .42 - t * 9) + 1.1 * suave(S, cabeca - 7, cabeca - 2)
            larg *= suave(S, cauda, cauda + 9) * .7 + .3
            m = corpo & terra & (A < larg)
            poe(im, m, MEIO)
            poe(im, m & (D > larg - 1.15), FUNDO)
            poe(im, m & (D < .1) & (D > -1.0) & (np.sin(S * .55 - t * 13 + 1) > -.35), LUZ)
            # dentro d'água: um cordão claro, que vai se abrindo em riscos
            longe = suave(S, seco, seco + 30)
            onda = D + longe * (1.9 * np.sin(S * .16 - t * 5) + .9 * np.sin(S * .37 - t * 7))
            m = corpo & ~terra & (np.abs(onda) < larg * (1.05 - .15 * longe))
            abre = suave(S, seco + 12, fim - 20)
            m &= ruido(np.floor(S / 7 - t * 4), 0, 6) > abre * .8
            fim_a = suave(S, fim, fim - 40) * some
            poe(im, m, CLARO, 235 * fim_a)
            poe(im, m & (np.abs(onda) < .7) & (np.sin(S * .3 - t * 6) > -.7), LUZ, 245 * fim_a)
            # poça que junta na ponta da leira
            if cauda < 6:
                raio = min(3.4, .8 + chegou * .16) * (1 - .8 * suave(cauda, 0, 6))
                d = np.hypot(xs + .5 - p[0, 0], (ys + .5 - p[0, 1]) * 1.4)
                poe(im, d < raio, MEIO)
                poe(im, (d < raio) & (ys > p[0, 1] + raio * .3), FUNDO)
                poe(im, (d < raio - 1) & (ys < p[0, 1]), LUZ)
        # 4) anéis onde entra
        for k in range(3):
            a = (t - 2.62 - k * .36) / .75
            if 0 < a < 1:
                cx, cy = p[np.searchsorted(s, seco + 5)]
                d = np.hypot(xs + .5 - cx, (ys + .5 - cy) * 1.7) - (2 + 8 * a)
                m = (np.abs(d) < .6) & ~terra & (ruido(np.floor(np.arctan2(ys - cy, xs - cx) * 3), k) > .25 + a * .4)
                poe(im, m, LUZ, 200 * (1 - a))
        im[..., 3] = np.where(im[..., 3] < 12, 0, im[..., 3])
        a, b = divmod(q, COLUNAS)
        folha[a * (y1 - y0):(a + 1) * (y1 - y0), b * (x1 - x0):(b + 1) * (x1 - x0)] = im
    entra = next(q for q in range(QUADROS) if 26 * max(0, q / FPS - 1.55) + 24 * max(0, q / FPS - 1.55) ** 2 >= seco)
    return folha, (x0, y0, x1 - x0, y1 - y0), entra


def corrente(centro, meia=520):
    """mapa do leito: px andados morro acima, px do meio, força"""
    cx, cy = centro
    mx, my = -640, -560                                   # meio do trecho
    ys, xs = np.mgrid[my - meia:my + meia, mx - meia:mx + meia]
    agua = grids.load(WORLD, "water").astype(float) / 255 * 20 - 16
    c0, l0 = (cx + mx - meia) // T - 2, (cy + my - meia) // T - 2
    rec = agua[l0:l0 + 2 * meia // T + 5, c0:c0 + 2 * meia // T + 5]
    prof = -nd.map_coordinates(rec, [(cy + ys + .5) / T - l0 - .5, (cx + xs + .5) / T - c0 - .5], order=1)
    # o meio do leito: em cada fatia atravessada (x - y = u), o centro da parte molhada
    u = xs - ys
    molhado = prof > 0
    rot, _ = nd.label(nd.binary_dilation(molhado, iterations=2))
    molhado &= rot == rot[-510 - 6 - (my - meia), -704 - (mx - meia)]
    pts = []
    for k in range(int(u[molhado].min()) + 30, int(u[molhado].max()) - 30, 12):
        f = molhado & (np.abs(u - k) < 4)
        if f.any():
            pts.append((xs[f].mean(), ys[f].mean()))
    pts = nd.gaussian_filter1d(np.array(pts), 1.5, axis=0, mode="nearest")
    p, s = curva(pts, 2)
    S, D = perto(p, s, xs, ys)
    forca = suave(prof, .12, .5) * suave(S, 4, 110) * suave(S, s[-1] - 4, s[-1] - 110) * molhado
    im = np.zeros(xs.shape + (4,))
    Si = np.floor(S)
    im[..., 0], im[..., 1] = Si % 256, Si // 256
    im[..., 2] = np.clip(np.round(D * 4) + 128, 0, 255)
    im[..., 3] = np.round(forca * 255)
    im[im[..., 3] < 6] = 0
    yy, xx = np.nonzero(im[..., 3])
    a, b, c, d = yy.min(), yy.max() + 1, xx.min(), xx.max() + 1
    return np.floor(im[a:b, c:d]), (int(xs[0, 0] + c), int(ys[0, 0] + a)), (p, s), float(s[-1])


def limo(leito):
    """pedras na beira do raso; o limo sai de trás de cada uma e deita dentro d'água, numa
    cabeleira só, para o lado de cima do morro (contra o que o córrego faria)"""
    fm = Image.open(os.path.join(ROOT, "images/pack/fm.png")).convert("RGBA")
    onde = {v["id"]: v["rect"] for v in json.load(open(os.path.join(ROOT, "images/pack/fm.json")))["variants"]}
    # peça, meio do pé, cabeleira: (meio da raiz a partir do pé, largura, comprimento)
    pecas = [("pedra_swamp5", -652, -597, (-3, -9, 17, 22)), ("pedra_swamp1", -649, -565, (-10, -14, 11, 22)),
             ("pedra_swamp4", -680, -554, (0, -7, 19, 31))]
    x0, y0, w, h = -712, -660, 110, 124
    ys, xs = np.mgrid[y0:y0 + h, x0:x0 + w]
    seca, mol = np.zeros((h, w, 4)), np.zeros((h, w, 4))
    p, s = leito
    S, L = perto(p, s, xs, ys)
    for q, (id, px, py, (mx, my, larg, comp)) in enumerate(pecas):
        a, b, c, d = onde[id]
        g = np.array(fm.crop((a, b, a + c, b + d))).astype(float)
        X, Y = px - c // 2 - x0, py - d - y0
        m = g[..., 3] > 0
        pe = np.zeros((h, w), bool)                        # sombra de contato: a própria pedra, 2 px abaixo
        pe[Y + 2:Y + d + 2, X + 1:X + c + 1] = m
        poe(mol, pe, np.array((40, 58, 56)), 70)
        # cabeleira, nas coordenadas do leito: F = quanto subiu, D = de lado
        F = S - S[py + my - y0, px + mx - x0]
        D = L - L[py + my - y0, px + mx - x0] + 1.7 * np.sin(F * .19 + q) * suave(F, 2, 14)
        D = D * (1 + .35 * suave(F, 0, comp))              # junta para a ponta
        mecha = np.floor(D / 2.6)
        ponta = comp * (.62 + .38 * ruido(mecha, q, 1)) * (1 - .45 * (np.abs(D) / (larg / 2)) ** 2)
        meio_mecha = np.abs(D - (mecha + .5) * 2.6)        # as mechas só se soltam perto da ponta
        corpo = (np.abs(D) < larg / 2) & (F > -5) & (ys < py - 3) & (F < ponta) & (meio_mecha < 1.35 - .85 * suave(F, ponta * .45, ponta))
        tom = np.where((ruido(mecha, q, 5) > .55)[..., None], LIMO[1], LIMO[0])
        tom = np.where(((D - mecha * 2.6 < 1) & (ruido(np.floor(F / 6), mecha, q) > .45))[..., None], LIMO[2], tom)
        f = .18 + .42 * suave(F, 0, comp)[..., None]       # some na água rumo à ponta
        poe(mol, corpo, tom * (1 - f) + FUNDO * f, 235 - 95 * suave(F, comp * .35, comp))
        seca[Y:Y + d, X:X + c][m] = g[m]
    return seca, mol, (x0, y0)


def estrada():
    """o fio de terra molhada: véu escuro por cima da estrada, com falhas"""
    p, s = curva(ESTRADA)
    x0, y0, w, h = 34, 1288, 26, 314
    ys, xs = np.mgrid[y0:y0 + h, x0:x0 + w]
    S, D = perto(p, s, xs, ys)
    torto = D + np.sin(S * .11) * 1.6 + np.sin(S * .043 + 2) * 2.2
    larg = 1.5 + .7 * np.sin(S * .07 + 1) + .5 * np.sin(S * .19)
    pontas = suave(S, 0, 70) * suave(S, s[-1], s[-1] - 70)
    falha = nd.gaussian_filter(ruido(xs, ys, 9), (3, 1.2))
    falha = (falha - falha.min()) / np.ptp(falha)
    vivo = falha < .22 + .5 * pontas * (.75 + .25 * np.sin(S * .09))
    im = np.zeros((h, w, 4))
    a = np.abs(torto)
    poe(im, vivo & (a < larg * pontas ** .5 + 1.3 + ruido(xs, ys, 4) * .8), np.array((66, 50, 36)), 66)
    poe(im, vivo & (a < larg * pontas ** .5), np.array((56, 45, 38)), 108)
    # um resto de brilho onde a terra ainda está encharcada
    poe(im, vivo & (np.abs(torto + .6) < .55) & (pontas > .8) & (ruido(np.floor(S / 4), 0, 12) > .8), np.array((150, 158, 146)), 120)
    return im, (x0, y0)


def main():
    v = json.load(open(os.path.join(WORLD, "world.json")))["villages"]["brasa"]
    sol, broto = leira()
    salva(sol, "leira.png")
    folha, (fx, fy, fw, fh), entra = fio(sol, broto)
    salva(folha, "fio.png")
    mapa, mo, leito, total = corrente(v["center"])
    salva(mapa, "corrente.png")
    seca, mol, lo = limo(leito)
    salva(seca, "limo.png")
    salva(mol, "limo_agua.png")
    est, eo = estrada()
    salva(est, "estrada.png")
    d = {"vila": "brasa",
         "leira": {"file": "leira.png", "off": LEIRA},
         "fio": {"file": "fio.png", "off": [fx, fy], "w": fw, "h": fh, "colunas": COLUNAS, "quadros": QUADROS, "fps": FPS,
                 "quadro_entra": entra},
         "corrente": {"file": "corrente.png", "off": mo, "shader": "res://shaders/corrente.gdshader", "volta": 10240,
                      "desce": -9, "sobe": 20},
         "limo_agua": {"file": "limo_agua.png", "off": lo}, "limo": {"file": "limo.png", "off": lo},
         "estrada": {"file": "estrada.png", "off": eo}}
    with open(os.path.join(OUT, "agua_sobe.json"), "w") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    print(json.dumps(d), "leito", round(total), mapa.shape, folha.shape)


if __name__ == "__main__":
    main()
