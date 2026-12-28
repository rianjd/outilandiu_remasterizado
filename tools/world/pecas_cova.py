#!/usr/bin/env python3
"""Peças da missão "Pedra em branco" refeita: acampamento de Tadeu, tábua solta do Murk e as pedras trocadas.
Tudo com o que o projeto já tem:
  fogueira  pedras, toras e brasa da roda_fogo (pecas_forte_rubro) em ponto pequeno; chama da lareira
  chaleira  o caldeirao de Velmora (torno de chapa), com bico e alça
  mochila, carta, saquinho   ícones do inventário, sem o contorno e com menos tons
  canecas   redesenhadas ponto a ponto pelo ícone caneca_madeira (reduzido, perdia a asa); boné, moedas e cordas também à mão
  manta     trama do varal da vila
  tábua     recorte do chão de Ravendell (images/interior/cascas.png)
  pedras    a pedra_branco de pecas_ravendell, na mesma tela e base
O toco é o roda_rubro:toco e a pedra de espiar é a fm:pedra_darkwood0: já estão no jogo.

Uso: cd tools/world && python3 pecas_cova.py ../../images/pack [previa.png]   -> cova_acampamento.png/_night.png/.json
"""
import json
import os
import sys

import numpy as np
from PIL import Image

import pack_modelos as M
import pack_ruas as R
import pack_vila as V
import pecas_forte_rubro as F
import pecas_ravendell as C

p, torno, raiz = F.p, F.torno, F.raiz
TERRA = {"monte": "terra_cova", "alto": 2, "tufo": "musgo", "denso": 0}
CORES = {k: np.array(v, np.uint8) for k, v in M.RAMPAS.items()}


def icone(nome, lado, cor=None, limite=75, vezes=1):
    """ícone do inventário sem o contorno, do tamanho da peça e nos tons do pack"""
    V.FONTES["ic_" + nome] = "images/items/icons/%s.png" % nome
    q = V.solido(V.descasca(V.corta("ic_" + nome, 0, 0, 32, 32), limite, vezes))
    ys, xs = np.nonzero(q[..., 3])
    q = q[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return M.encolhe(V.rampa(q, cor) if cor else q, lado)


def ponto(T, x, y, cor, n):
    T[M.OY + y, M.OX + x] = (*M.RAMPAS[cor][n], 255)


def desenho(T, em, linhas, cor):
    """'.' vazio, algarismo = tom da rampa"""
    for b, l in enumerate(linhas):
        for a, c in enumerate(l):
            if c != ".":
                ponto(T, em[0] + a, em[1] + b, cor, int(c))


def do_icone(T, em, nome, lado, cor=None, **k):
    q = icone(nome, lado, cor, **k)
    M.cola(T, q, em[0] - q.shape[1] // 2, em[1] - q.shape[0] + 1)


# ─── acampamento ─────────────────────────────────────────────────────────────

def anel(tras):
    q = []
    for k in range(9):
        a = k * 2 * np.pi / 9 + .35
        x, y = round(12 * np.cos(a)), round(-4 + 5.5 * np.sin(a))
        if (np.sin(a) < 0) == tras:
            q.append((y, x, k))
    return [torno([x, y], [[[2.6, 0], [3.2, 2], [2, 4], [0, 4.4]], [[3, 0], [3.4, 2], [2.4, 3.6], [0, 4]]][k % 2], "rocha_cinza", 2 + k % 2) for y, x, k in sorted(q)]


CHALEIRA = [torno([0, -14], [[4.4, 0], [6.4, 2], [6.6, 4], [5, 7.4], [3.4, 8.4]], "chapa", 3),
            torno([0, -14], [[3.4, 8.4], [0, 9.6]], "chapa", 4),
            p("bico")]


def bico(T):
    """bico para a esquerda, alça em arco e o pegador da tampa"""
    desenho(T, [-12, -22], ["55....", "345...", ".345..", ".3444.", "..3344", "...333"], "chapa")
    ponto(T, 0, -24, "chapa", 5)
    ponto(T, 0, -25, "chapa", 4)
    for x, y in ((-5, -21), (-6, -22), (-6, -23), (-6, -24), (-5, -25), (-5, -26), (-4, -27), (-3, -28), (3, -28), (4, -27), (5, -26), (5, -25), (6, -24), (6, -23), (6, -22), (5, -21)):
        ponto(T, x, y, "osso", 3 if x < 0 else 1)
    for x in range(-2, 3):
        ponto(T, x, -29, "osso", 4)


TRIPE = [raiz([[-18, 1, 1.4], [-10, -19, 1.2], [1, -41, 1]], "gravetos", 3), raiz([[18, 1, 1.4], [10, -19, 1.2], [-1, -41, 1]], "gravetos", 2),
         p("trave", a=[0, -39], b=[0, -29], larg=1, cor="chapa", base=3)]
FOGO = {"id": "fogueira_chaleira", "foot": [28, 12], "luzes": [[0, -6]],
        "pecas": anel(True) + [p("brasas", em=[0, -3], r=9), raiz([[-8, -1, 1.7], [6, -6, 1.5]]), raiz([[8, -1, 1.7], [-6, -6, 1.5]])]
        + anel(False) + TRIPE + CHALEIRA}


def chama():
    """a língua baixa da lareira, já sem o que as pedras da frente e a chaleira tapam"""
    m = json.load(open(os.path.join(R.PACK, "furniture.json")))
    a = next(v for v in m["variants"] if v["id"] == "lareira")["anim"]
    x, y, w, h = a["rect"]
    f = np.array(Image.open(os.path.join(R.PACK, m["sheet"])).convert("RGBA"))
    qs = [np.concatenate([q[3:11], q[14:]])[:, 8:25] for q in (f[y:y + h, x + i * w:x + (i + 1) * w].copy() for i in range(a["n"]))]
    at = [-8, -15]
    im, _, v = R.objeto(dict(FOGO, assenta=False, pecas=anel(False) + TRIPE[:2] + CHALEIRA), TERRA)
    for q in qs:
        for b, c in zip(*np.nonzero(q[..., 3])):
            Y, X = v["base"][1] + at[1] + b, v["base"][0] + at[0] + c
            if 0 <= Y < im.shape[0] and 0 <= X < im.shape[1] and im[Y, X, 3] == 255:
                q[b, c] = 0
    return np.concatenate(qs, 1), {"n": a["n"], "fps": a["fps"], "at": at}


def manta(T, larg=36, alto=19):
    """lã listrada estendida, uma ponta dobrada e o rolo que serve de travesseiro; a trama é a do varal"""
    v = next(q["rect"] for q in json.load(open(os.path.join(R.PACK, "vila.json")))["variants"] if q["id"] == "varal")
    f = np.array(Image.open(os.path.join(R.PACK, "vila.png")).convert("RGBA"))
    t = V.luz(V.solido(f[v[1] + 12:v[1] + 24, v[0] + 40:v[0] + 52]))
    t = np.tile(t, (alto // t.shape[0] + 1, larg // t.shape[1] + 1))[:alto, :larg]
    g = (t > np.percentile(t, 80)) * 1 - (t < np.percentile(t, 4)) * 1
    x0, y0 = M.OX - larg // 2, M.OY - alto // 2
    for y in range(alto):
        for x in range(larg):
            X = x0 + x + (alto - y) // 5                                  # deitada um pouco de lado
            onda = int(round(np.sin(x * .5) * .7))
            if y + onda < 0 or y + onda >= alto or (y == alto - 1 and x % 3 == 1):
                continue
            lista = x % 12 in (8, 9, 10)
            cor, n = ("osso", 2) if lista else ("vinho", 3)
            n += g[y, x] - (y >= alto - 2) - (x == larg - 1) + (y == 0) - (np.sin(x * .28 + y * .22) < -.86)
            T[y0 + y + onda, X] = (*M.RAMPAS[cor][int(np.clip(n, 0, 4))], 255)
    for k in range(8):                                                    # canto dobrado: aparece o avesso
        for i in range(8 - k):
            X, Y = x0 + larg - 1 - i, y0 + alto - 1 - k
            T[Y, X] = (0, 0, 0, 0) if i + k < 4 else (*M.RAMPAS["couro"][4 if i + k < 7 else 1], 255)
    rolo = V.novo(M.LADO, M.LADO)
    M.raiz(rolo, [[-13, -7, 3.4], [-15, 0, 3.8], [-16, 7, 3.4]], mat="liso", cor="osso", base=2)
    m = rolo[..., 3] > 0
    T[m] = rolo[m]


BONE = [".....4444....", "...44444433..", "..4444444332.", "..4444443332.", "..3443333322.", "..1111111111.", "444443......", "3332........"]


def mochila(T, bone):
    do_icone(T, [0, 0], "mochila", 21, [M.RAMPAS["couro"][k] for k in (0, 1, 2, 3, 4)])
    if bone:
        desenho(T, [-6, -24], BONE, "cobre")


M.PECAS.update(bico=bico, manta=manta, mochila=mochila, desenho=desenho, do_icone=do_icone)
SOMBRA = p("sombra_pe", alto=3, comp=3)


def solta(id, *pecas, foot=(0, 0), sombra=SOMBRA):
    return {"id": id, "foot": list(foot), "assenta": False, "pecas": [*pecas, *([sombra] if sombra else [])]}


CANECA = [".mmmmmm...", "mvvvvvvm..", "mmmmmmmmaa", "clmmmmed.a", "ffffffff.a", "clmmmmedaa", "clmmmmed..", "ffffffff..", ".lmmmme..."]


def caneca(T, em, cor, menor=False):
    """a caneca de madeira do inventário, vista em 3/4: boca, aduelas, dois aros de ferro e a asa"""
    tom = {"m": (cor, 4), "l": (cor, 5), "c": (cor, 4), "e": (cor, 3), "d": (cor, 2), "a": (cor, 3), "v": ("viga_escura", 0), "f": ("chapa", 4)}
    linhas = [l[:3] + l[5:] for k, l in enumerate(CANECA) if k not in (6,)] if menor else CANECA
    for b, l in enumerate(linhas):
        for a, c in enumerate(l):
            if c != ".":
                r, n = tom[c]
                ponto(T, em[0] + a - 4, em[1] + b - len(linhas) + 1, r, n - (c == "f" and a > 5))


M.PECAS["caneca"] = caneca
OBJETOS = [
    FOGO,
    solta("caneca_tadeu", p("caneca", em=[0, 0], cor="gravetos")),
    solta("caneca_filho", p("caneca", em=[0, 0], cor="talo", menor=True)),
    solta("manta", p("manta"), sombra=p("sombra_pe", alto=2, comp=2)),
    solta("mochila", p("mochila", bone=False), foot=(16, 8), sombra=p("sombra_pe", alto=5, comp=5)),
    solta("mochila_bone", p("mochila", bone=True), foot=(16, 8), sombra=p("sombra_pe", alto=5, comp=5)),
    solta("bone_menino", p("desenho", em=[-6, -7], linhas=BONE, cor="cobre")),
]


# ─── quarto do Murk ──────────────────────────────────────────────────────────

VAO = (40, 16)                                                            # duas tábuas do chão


def tabuas(w, h, x=52, y=8):
    c = np.array(Image.open(os.path.join(R.ROOT, "images/interior/cascas.png")).convert("RGBA"))
    k = json.load(open(os.path.join(R.ROOT, "images/interior/cascas.json")))["ravendell"]["chao"]
    return c[k[1] + y:k[1] + y + h, k[0] + x:k[0] + x + w].copy()


def inclina(q, passo):
    """tábua torta no chão: cada `passo` colunas desce uma linha; 1 px de grossura embaixo"""
    h, w = q.shape[:2]
    s = V.novo(w, h + w // abs(passo) + 2)
    for x in range(w):
        d = x // passo if passo > 0 else (w - 1 - x) // -passo
        s[d:d + h, x] = q[:, x]
        s[d + h, x] = (*M.RAMPAS["madeira_escura"][1], 255)
    return s


def prego(q, x, y, solto=False):
    q[y, x, :3] = CORES["chapa"][4]
    q[y + 1, x, :3] = CORES["madeira_escura"][0]
    if solto:                                                             # buraco: o prego já foi
        q[y, x, :3] = CORES["madeira_escura"][0]


def pontas(q):
    """tábua serrada dos dois lados, com os furos do prego"""
    q[:, [0, -1], :3] = CORES["madeira_escura"][4]
    q[:, -1, :3] = CORES["madeira_escura"][1]
    return q


def tabua(levantada):
    w, h = VAO
    q = tabuas(w, h)
    q[(q[..., :3] == CORES["madeira_escura"][1]).all(-1), :3] = CORES["madeira_escura"][3]      # as emendas do chão não caem no meio dela
    par = [pontas(q[:8].copy()), pontas(q[8:].copy())]
    for k, t in enumerate(par):
        for x in (3, w - 4):
            prego(t, x, 3, levantada or (k == 1 and x == 3))
    if not levantada:
        T = V.novo(w + 2, h + 2)
        T[1:, :] = (*M.RAMPAS["madeira_escura"][0], 255)                  # fresta em volta
        T[1:9, 1:-1], T[9:17, 1:-1] = par[0], par[1]
        for x in range(1, 15):                                            # a de baixo não assenta: a ponta sobra para cima
            T[8:16, x], T[16, x] = par[1][:, x - 1], (*M.RAMPAS["madeira_escura"][0], 255)
        T[17, 1:-1] = (*M.RAMPAS["madeira_escura"][1], 255)
        return T, [w // 2 + 1, h + 1], [0, 0]
    T = V.novo(w + 22, h + 24)
    ox, oy = 8, 12
    fundo = T[oy:oy + h, ox:ox + w]
    g = C.grao(w, h, 3)
    fundo[..., :3], fundo[..., 3] = C.TERRA[np.clip(1 + g, 0, 2)], 255    # terra seca debaixo do assoalho
    fundo[:4, :, :3] = CORES["madeira_escura"][1]                         # a grossura do chão, na sombra
    fundo[0, :, :3] = CORES["madeira_escura"][0]
    fundo[4:6, :, :3] = C.FUNDO[1]
    fundo[:, :2, :3] = CORES["madeira_escura"][0]
    fundo[4:, -1, :3] = CORES["madeira_escura"][2]
    for t, passo, x, y in ((par[0], -9, 14, 0), (par[1], 12, 0, 29)):
        s = inclina(t, passo)[:T.shape[0] - y]
        a = T[y:y + s.shape[0], x:x + s.shape[1]]
        m = s[..., 3] > 0
        sombra = np.roll(m, (2, 2), (0, 1)) & ~m
        a[sombra & (a[..., 3] == 0)] = V.SOMBRA
        a[sombra & (a[..., 3] == 255), :3] = CORES["madeira_escura"][0]
        a[m] = s[m]
    return T, [ox + w // 2, oy + h], [0, 0]


def corda(T, pontos, fios=((-1, 0), (1, 0)), raio=1.3):
    """corda torcida, com as duas pontas desfiadas no corte"""
    M.raiz(T, [[*q, raio] for q in pontos], mat="liso", cor="talo", base=3)
    c = M.curva([[*q, raio] for q in pontos], .4)
    corre = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))])
    for k in range(1, int(corre[-1] / 2.6)):                              # a torção: um risco escuro a cada volta
        i = int(np.searchsorted(corre, k * 2.6))
        ponto(T, round(c[i, 0]), round(c[i, 1]), "talo", 1)
        ponto(T, round(c[i, 0]) + 1, round(c[i, 1]) - 1, "talo", 2)
    for (x, y), (dx, dy) in zip((pontos[0], pontos[-1]), fios):
        for k in (-1, 0, 1):
            ponto(T, x + dx * 2 + (k if dy else 0), y + dy * 2 + (k if dx else 0), "talo", 4 - (k == 0))
            ponto(T, x + dx * 3 + (k * 2 if dy else 0), y + dy * 3 + (k * 2 if dx else 0), "talo", 5 if k else 2)


def moedas(T, lugares):
    for x, y in lugares:
        desenho(T, [x, y], [".43.", "4321", ".10."], "ouro")


M.PECAS.update(corda=corda, moedas=moedas)
PERTO = p("sombra_pe", alto=2, comp=1)
OBJETOS += [
    solta("carta", p("do_icone", em=[0, 0], nome="carta", lado=13), sombra=PERTO),
    solta("corda_cortada", p("corda", pontos=[[-5, -4], [-2, -6], [0, -3], [2, 0], [5, -2]], fios=((-1, 0), (1, 0)), raio=1.1), sombra=PERTO),
    solta("saquinho_moedas", p("do_icone", em=[-2, 0], nome="bolsa", lado=12, cor=[M.RAMPAS["couro"][k] for k in (0, 1, 2, 3, 4)]),
          p("moedas", lugares=[[2, -2], [4, 0]]), sombra=PERTO),
]


# ─── pedras do cemitério: a pedra_branco mudada em cima, na mesma tela ───────

SULCO, LASCA = CORES["pedra_escura"][0], CORES["rocha_cinza"][4]


def grava(q, traco, grosso=1):
    (x0, y0), (x1, y1) = traco
    n = max(abs(x1 - x0), abs(y1 - y0))
    for i in range(n + 1):
        x, y = round(x0 + (x1 - x0) * i / max(n, 1)), round(y0 + (y1 - y0) * i / max(n, 1))
        q[y, x:x + grosso, :3] = SULCO
        if (q[y, x + grosso, :3] != SULCO).any():
            q[y, x + grosso, :3] = LASCA                                  # a quina da direita do sulco pega luz


NOMES = [((3, 7), (3, 10)), ((5, 6), (5, 8)), ((5, 10), (6, 10)), ((8, 7), (8, 9)), ((10, 8), (11, 8)), ((11, 10), (12, 10)), ((13, 6), (13, 9)),
         ((6, 13), (10, 13)),
         ((2, 17), (3, 17)), ((3, 19), (3, 20)), ((5, 16), (5, 20)), ((7, 18), (8, 18)), ((10, 16), (10, 18)), ((10, 20), (11, 20)), ((13, 17), (13, 20)), ((15, 16), (15, 18))]


def pedra(qual):
    q, base, foot = C.lapide(False)
    if qual == "pedra_dois_nomes":
        for t in NOMES:
            grava(q, t)
    if qual == "pedra_letra":
        grava(q, ((8, 9), (8, 18)), 2)
    if qual == "pedra_no_corda":
        T = M.tela(320, 160, 250)
        X, Y = -base[0], -base[1]
        for x in range(18):                                               # volta na pedra: cai no meio, dois fios torcidos
            y = Y + 9 + round(2.2 * (1 - ((x - 8.5) / 8.5) ** 2))
            for b in range(3):
                ponto(T, X + x, y + b, "talo", (2, 4, 0, 1)[(x + b) % 4] - (b == 2) * ((x + b) % 4 != 2) - (x > 14) * ((x + b) % 4 != 2))
        for x, y, n in ((6, 16, 8), (11, 16, 5)):                         # as duas pontas soltas
            for k in range(n):
                a = X + x + (k > 4) * (1 if x < 9 else -1)
                ponto(T, a, Y + y + k, "talo", (3, 4, 0)[k % 3])
                ponto(T, a + 1, Y + y + k, "talo", (3, 0, 2)[k % 3])
            for a in (-1, 2):
                ponto(T, X + x + a + (n > 5), Y + y + n, "talo", 3)
        desenho(T, [X + 6, Y + 10], [".3443.", "344200", "442034", "320344", "203441", ".0221."], "talo")
        r = T[M.OY + Y:M.OY + Y + q.shape[0], M.OX + X:M.OX + X + q.shape[1]]
        m = r[..., 3] == 255
        s = np.roll(m, (1, 1), (0, 1)) & ~m & (q[..., 3] == 255)
        M.escurece(q, s)
        dentro = nd_dilata(q[..., 3] == 255)
        q[m & dentro] = r[m & dentro]
    if qual == "pedra_partida":
        inteira = q.copy()
        yy, xx = np.mgrid[0:q.shape[0], 0:q.shape[1]]
        quebra = 15 - xx * .3 + np.array([0, 0, 1, 1, 0, -1, -1, 0, 2, 1, 1, 0])[xx % 12]
        cima = (yy < quebra) & (q[..., 3] == 255)
        q[cima] = 0
        for k, n in ((3, 3), (2, 4), (1, 5)):                             # a face quebrada, virada para cima, pega luz
            q[~cima & np.roll(cima, k, 0) & (q[..., 3] == 255), :3] = CORES["rocha_cinza"][n]
        t = V.novo(q.shape[1], q.shape[0])                                # o topo redondo caiu de frente, torto, ao pé dela
        for b, a in zip(*np.nonzero(cima)):
            Y, X = b + 17 + a // 5, a + 8
            if Y < t.shape[0] and X < t.shape[1]:
                t[Y, X] = inteira[b, a]
        m = t[..., 3] > 0
        fim = m & ~np.pad(m, ((0, 1), (0, 0)))[1:]
        t[m & ~np.pad(m, ((1, 0), (0, 0)))[:-1], :3] = CORES["rocha_cinza"][5]
        t[fim | (np.roll(fim, -1, 0) & m), :3] = CORES["rocha_cinza"][1]  # a grossura do pedaço, na sombra
        perto = nd_dilata(np.roll(m, -1, 0) | m) & ~m & (q[..., 3] == 255)
        q[perto, :3] = CORES["rocha_cinza"][0]                            # vão escuro entre os dois pedaços
        q[m] = t[m]
    return q, base, foot


def nd_dilata(m):
    f = np.pad(m, 1)
    return f[1:-1, 1:-1] | f[1:-1, :-2] | f[1:-1, 2:]


PEDRAS = ("pedra_no_corda", "pedra_partida", "pedra_dois_nomes", "pedra_letra")


def main(pasta, previa=None):
    feitas = []
    for o in OBJETOS:
        im, noite, v = R.objeto(o, TERRA)
        feitas.append((o["id"], im, noite, v["base"], v["foot"], v["lights"]))
    for id, (im, base, foot) in [("tabua_fechada", tabua(False)), ("tabua_levantada", tabua(True))] + [(k, pedra(k)) for k in PEDRAS]:
        feitas.append((id, im, V.novo(im.shape[1], im.shape[0]), base, foot, []))
    fogo, a = chama()
    alto = max(q[1].shape[0] for q in feitas)
    f = V.novo(sum(q[1].shape[1] + 2 for q in feitas), alto + 2 + fogo.shape[0])
    brilho, x, vs = f.copy(), 0, []
    f[alto + 2:, :fogo.shape[1]] = fogo
    for id, im, noite, base, foot, luzes in feitas:
        h, w = im.shape[:2]
        f[:h, x:x + w], brilho[:h, x:x + w] = im, noite
        vs.append({"id": id, "width": w, "rect": [x, 0, w, h], "base": base, "foot": foot, "door": [0, 0], "lights": luzes})
        x += w + 2
    vs[0]["anim"] = {"rect": [0, alto + 2, fogo.shape[1] // a["n"], fogo.shape[0]], **a}
    img = Image.fromarray(f)
    img.save(os.path.join(pasta, "cova_acampamento.png"))
    escuro = R.night_overlay(img)
    escuro.alpha_composite(Image.fromarray(brilho))
    escuro.save(os.path.join(pasta, "cova_acampamento_night.png"))
    json.dump({"res": 1, "sheet": "cova_acampamento.png", "night": "cova_acampamento_night.png", "variants": vs},
              open(os.path.join(pasta, "cova_acampamento.json"), "w"), ensure_ascii=False, indent=1)
    print([(v["id"], v["rect"][2:], v["base"]) for v in vs])
    if previa:
        cena(img, {v["id"]: v for v in vs}, previa)


# ─── prévia ──────────────────────────────────────────────────────────────────

def cena(folha, vs, saida):
    def pack(s):
        j = json.load(open(os.path.join(R.PACK, s + ".json")))
        return {v["id"]: (v, im) for im in [Image.open(os.path.join(R.PACK, s + ".png")).convert("RGBA")] for v in j["variants"] if "rect" in v}
    tudo = {**pack("fm"), **pack("roda_rubro"), **pack("cova_ravendell"), **{k: (v, folha) for k, v in vs.items()}}
    bioma = Image.open(os.path.join(R.ROOT, "images/TilesetGrass/biomes_world.png")).convert("RGBA").crop((3 * 512, 0, 4 * 512, 512))
    j = json.load(open(os.path.join(R.ROOT, "images/sprites/dude.json")))
    gente = Image.open(os.path.join(R.ROOT, "images/sprites/dude.png")).convert("RGBA")

    def poe(t, id, x, y):
        if id in j["anims"]:
            (w, h), k = j["cell"], j["anims"][id]["row"]
            s = Image.new("RGBA", t.size)
            for i in range(-7, 8):
                for b in range(-2, 3):
                    if (i / 7) ** 2 + (b / 2.4) ** 2 <= 1:
                        s.putpixel((x + i, y + b), V.SOMBRA)
            t.alpha_composite(s)
            t.alpha_composite(gente.crop((0, k * h, w, k * h + h)), (x - j["anchor"][0], y - j["anchor"][1]))
            return
        v, f = tudo[id]
        r = v["rect"]
        t.alpha_composite(f.crop((r[0], r[1], r[0] + r[2], r[1] + r[3])), (x - v["base"][0], y - v["base"][1]))
        if "anim" in v:
            r = v["anim"]["rect"]
            t.alpha_composite(f.crop((r[0], r[1], r[0] + r[2], r[1] + r[3])), (x + v["anim"]["at"][0], y + v["anim"]["at"][1]))

    LARG = 232
    t = Image.new("RGBA", (LARG, 250), (24, 22, 28, 255))
    a = bioma.crop((60, 190, 60 + LARG, 190 + 110))
    for q in [("pedra_darkwood0", 194, 84), ("dude_atras", 0, 0), ("manta", 58, 54), ("mochila_bone", 22, 72), ("fogueira_chaleira", 92, 80), ("toco", 124, 74),
              ("caneca_tadeu", 74, 92), ("caneca_filho", 86, 96), ("idle_down", 148, 86)]:
        if q[0] != "dude_atras":
            poe(a, *q)
    t.paste(a, (0, 0))
    c = json.load(open(os.path.join(R.ROOT, "images/interior/cascas.json")))["ravendell"]["chao"]
    piso = Image.open(os.path.join(R.ROOT, "images/interior/cascas.png")).convert("RGBA").crop((c[0], c[1], c[0] + LARG, c[1] + 72))
    poe(piso, "tabua_fechada", 40, 40)
    poe(piso, "tabua_levantada", 112, 40)
    for id, x in (("carta", 100), ("corda_cortada", 112), ("saquinho_moedas", 125)):
        poe(piso, id, x, 38)
    poe(piso, "tabua_levantada", 196, 40)
    poe(piso, "idle_down", 72, 56)
    t.paste(piso, (0, 113))
    b = bioma.crop((60, 330, 60 + LARG, 330 + 62))
    for k, id in enumerate(("pedra_branco", *PEDRAS)):
        poe(b, id, 22 + k * 44, 46)
    t.paste(b, (0, 188))
    t.convert("RGB").resize((t.width * 5, t.height * 5), Image.NEAREST).save(saida)


if __name__ == "__main__":
    main(*sys.argv[1:])
