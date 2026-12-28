#!/usr/bin/env python3
"""Peças da missão de Forte Rubro: roda do fogo com panela (inteira e partida), assentos, tigela virada
com papel e a lança do Hurko no suporte. Tudo com o que o projeto já tem:
  roda      pedras, toras e brasa da fogueira_cla (rua_sangue); chama da lareira (furniture.png)
  panela    o caldeirao de Velmora, menor e pendurado
  assentos  tronco do banco_pele, anéis do toco serrado (pack_vila.tronco) e a pele do ícone couro
  tigela    madeira do pack; papel do ícone papel
  lança     haste e ponta das lanças de Drakthar em madeira; pena do clã (estaca_cla)

Uso: python3 tools/world/pecas_forte_rubro.py images/pack        -> roda_rubro.png/_night.png/.json
     python3 tools/world/pecas_forte_rubro.py images/pack previa.png   (também monta a cena da prévia)
"""
import json
import os
import sys

import numpy as np
from PIL import Image

import pack_modelos as M
import pack_ruas as R
import pack_vila as V
from pecas_rua import dentro

CHAO = dict(json.load(open(R.TABELA))["sangue"]["chao"], alto=2, denso=0)   # chão pisado: pouca terra e nenhum mato no pé
LISO = dict(CHAO, alto=0)                                                # só a sombra


def p(peca, **k):
    return dict(peca=peca, **k)


def torno(em, perfil, cor, base, reto=False, **k):
    return p("torno", em=em, mat="liso", cor=cor, base=base, perfil=perfil, reto=reto, **k)


def raiz(pontos, cor="casca", base=2):
    return p("raiz", pontos=pontos, mat="casca" if cor == "casca" else "liso", cor=cor, base=base)


def pedra(x, y, k=0):
    """a pedra da fogueira do clã, em três tamanhos"""
    return torno([x, y], [[[4, 0], [5, 3], [3, 6], [0, 7]], [[4, 0], [6, 3], [4, 6], [0, 7]], [[3, 0], [4, 2], [3, 5], [0, 5]]][k % 3], "pedra_rubra", 2 + (k % 4 == 1))


def anel(tras, fora=()):
    """pedras em volta do fogo, só as de trás ou só as da frente; fora = as que saíram do lugar"""
    q = []
    for k in range(12):
        a = k * 2 * np.pi / 12 + .26
        x, y = round(20 * np.cos(a)), round(-6 + 9 * np.sin(a))
        if k not in fora and (np.sin(a) < 0) == tras:
            q.append((y, x, k))
    return [pedra(x, y, k) for y, x, k in sorted(q)]


# ─── peças próprias ──────────────────────────────────────────────────────────

def cinza(T, em, rx, ry, ate):
    """cinza fria no lado apagado do fogo: grão em três tons, falhando na divisa com a brasa"""
    r = np.random.default_rng(4)
    for y in range(-ry, ry + 1):
        for x in range(-rx, rx + 1):
            if (x / rx) ** 2 + (y / ry) ** 2 <= 1 and x < ate + r.integers(-2, 3):
                n = int(r.choice([1, 2, 2, 3])) if (x + 4) ** 2 + (y * 2) ** 2 < 60 else int(r.choice([0, 1, 1, 2]))
                T[M.OY + em[1] + y, M.OX + em[0] + x] = (*M.RAMPAS["pedra_salao"][n], 255)


def topo(T, em, r, achata=1., desenho=1):
    """corte do tronco: os anéis do toco serrado do pack; achata < 1 = visto de cima"""
    n = int(r + 2)
    q = V.novo(2 * n + 1, 2 * n + 1)
    V.tronco(q, n, n, r, desenho)
    if achata < 1:
        q = np.array(Image.fromarray(q).resize((q.shape[1], round(q.shape[0] * achata)), Image.NEAREST))
    M.cola(T, q, em[0] - q.shape[1] // 2, em[1] - q.shape[0] // 2)


PELE_FEITIO = [(0, .4), (.08, .28), (.14, .26), (.12, .08), (.2, 0), (.3, .06), (.36, .14), (.62, .12), (.7, .04), (.82, 0), (.9, .1), (.86, .28), (.9, .42), (1, .46),
               (1, .56), (.9, .6), (.87, .74), (.92, .9), (.82, 1), (.7, .95), (.62, .87), (.36, .88), (.28, .95), (.18, 1), (.1, .9), (.13, .74), (.08, .7), (0, .6)]


def pele(T, em, larg, alto, cor="couro", inteira=False, cai=0):
    """o pelo do ícone couro, com poucos tons; inteira = estendida no chão, com pescoço e pernas;
    cai = linhas de baixo que viram a frente do tronco (um tom abaixo)"""
    V.FONTES["ic_couro"] = "images/items/icons/couro.png"
    q = V.solido(V.descasca(V.corta("ic_couro", 0, 0, 32, 32), 60, 1))
    ys, xs = np.nonzero(q[..., 3])
    q = V.luz(q[ys.min() + 3:ys.max() - 2, xs.min() + 3:xs.max() - 2])    # só o miolo: o pelo
    q = np.rot90(q) if inteira else q
    q = np.tile(np.concatenate([q, q[:, ::-1]], 1), (3, 3))[:alto, :larg]
    ordem = (q + np.arange(q.size).reshape(q.shape) * 1e-6).ravel().argsort().argsort().reshape(q.shape) / q.size
    n = 3 + (ordem > .8) * 1 - (ordem < .3) * 1
    yy, xx = np.mgrid[0:alto, 0:larg]
    if inteira:
        m = dentro((xx + .5) / larg, (yy + .5) / alto, PELE_FEITIO)
        n = n + (np.abs(yy - alto * .5) < 1.5) * (xx > larg * .15)        # lombo mais claro
    else:
        m = (yy < alto - (np.arange(larg) * 7 % 5 < 2)[None]) & ~((xx % (larg - 1) == 0) & (yy % 5 == 2))
    f = np.pad(m, 1)
    n = np.where(~(f[2:, 1:-1] & f[1:-1, 2:]), 1, n) - (yy >= alto - cai)  # grossura do couro, só embaixo e à direita
    c = np.array(M.RAMPAS[cor], np.uint8)[np.clip(n, 0, 5)]
    M.cola(T, np.dstack([c, np.where(m, 255, 0).astype(np.uint8)]), em[0] - larg // 2, em[1] - alto + 1)


def papel(T, em):
    """ponta do papel do ícone, saindo de baixo da tigela"""
    V.FONTES["ic_papel"] = "images/items/icons/papel.png"
    q = V.solido(V.descasca(V.corta("ic_papel", 0, 0, 32, 32), 90, 1))
    ys, xs = np.nonzero(q[..., 3])
    q = q[ys.max() - 7:ys.max() + 1, xs.max() - 9:xs.max() + 1]
    q = V.rampa(q, M.RAMPAS["osso"][2:])
    M.cola(T, q, *em)


def talho(T, em):
    """golpe no cabo: falta um pedaço da madeira e a fibra clara aparece em volta do corte"""
    x, y = M.OX + em[0], M.OY + em[1]
    c = M.RAMPAS["gravetos"]
    luz, corte = M.RAMPAS["talo"][5], V.VAO[0]
    xs = [k for k in range(x - 1, x + 3) if T[y, k, 3] == 255]
    a, b = min(xs), max(xs)                                               # a..b = largura do cabo
    T[y - 1:y + 2, b] = 0
    T[y, b - 1] = 0
    T[y - 2, b, :3] = T[y - 1, b - 1, :3] = luz
    T[y - 1, a, :3] = T[y, a, :3] = corte
    T[y + 1, b - 1, :3] = T[y + 2, b, :3] = luz
    T[y + 1, a, :3] = c[5]


def tora(T, a, b, raio, base=2, cor="casca"):
    """tronco deitado de a até b (mesmo y): o do banco_pele, virado para a luz ficar em cima"""
    q, y = V.novo(M.LADO, M.LADO), a[1]
    M.raiz(q, [[*a, raio], [(a[0] + b[0]) / 2, y, raio * 1.05], [*b, raio]], cor=cor, base=base)
    q[:, M.OX + b[0] + 1:] = 0
    for k, c in ((0, .3), (1, .12)):                                      # quina do corte de trás arredondada
        ys = np.nonzero(q[:, M.OX + b[0] - k, 3])[0]
        n = round(len(ys) * c)
        q[[*ys[:n], *ys[len(ys) - n:]], M.OX + b[0] - k] = 0
    ys, xs = np.nonzero(q[..., 3])
    T[2 * (M.OY + y) - ys, xs] = q[ys, xs]


def sombra_pe(T, alto=6, comp=5):
    """sombra solta no chão, para a direita e para baixo, do pé do que já está desenhado"""
    m = T[..., 3] == 255
    fim = np.nonzero(m.any(1))[0].max()
    m[:fim - alto] = False
    s = np.any([np.roll(m, (max(k // 3, 0), k), (0, 1)) for k in range(1, comp + 1)], 0)
    T[s & (T[..., 3] == 0)] = V.SOMBRA


def emborcada(T, em, cor="barro_cru"):
    """tigela de boca para baixo, em rodelas do chão para cima: beiço saliente, bojo que afina, anel do pé oco.
    cada rodela = [raio, altura, tom, vira com a luz?]"""
    c = np.array(M.RAMPAS[cor], np.uint8)
    rodelas = [[8.4, 0, 0, 1], [8.4, 1, 4, 0], [7.8, 2, 1, 1], [7.4, 2, 2, 1], [6.6, 3, 2, 1], [5.6, 4, 3, 1], [4.6, 4, 3, 1], [3.6, 4, 1, 0], [3.3, 5, 2, 1], [3.3, 6, 4, 0], [1.9, 6, 1, 0]]
    for r, h, n, vira in rodelas:
        for y in range(-4, 5):
            for x in range(-9, 10):
                if (x / r) ** 2 + (y / (r * .4 + .2)) ** 2 <= 1:
                    k = n + vira * ((x < -r * .35) * 1 - (x > r * .45) * 1)
                    T[M.OY + em[1] + y - h, M.OX + em[0] + x] = (*c[np.clip(k, 0, 4)], 255)


M.PECAS.update(emborcada=emborcada, tora=tora, sombra_pe=sombra_pe, cinza=cinza, topo=topo, pele=pele, papel=papel, talho=talho)


# ─── receitas ────────────────────────────────────────────────────────────────

ARMACAO = [raiz([[-27, 1, 2], [-25, -20, 1.8], [-24, -41, 1.4]]), raiz([[27, 1, 2], [25, -20, 1.8], [24, -41, 1.4]]),
           p("tora", a=[-28, -37], b=[27, -37], raio=1.9)]


def panela(cheia=True):
    x, y = 0, -17
    q = [p("trave", a=[x, y - 20], b=[x - 8, y - 13], larg=1, cor="chapa", base=2),
         p("trave", a=[x, y - 20], b=[x + 8, y - 13], larg=1, cor="chapa", base=2),
         torno([x, y], [[4, 0], [9, 3], [10, 7], [8, 12], [9.4, 14]], "telha_escura", 3),
         torno([x, y], [[7.6, 13], [0, 13.2]], "oxido" if cheia else "telha_escura", 2 if cheia else 0, True)]
    return q + ([torno([x + a, y - b], [[1, 0], [1.8, 1], [0, 2]], c, 4) for a, b, c in ((-4, 12, "couro"), (2, 14, "osso"), (4, 11, "oxido"))] if cheia else [])


BRASA = p("brasas", em=[0, -5], r=13)
TORAS = [raiz([[-13, -1, 2.4], [9, -9, 2.2]]), raiz([[13, -1, 2.4], [-9, -9, 2.2]])]
RODA = {"id": "roda_fogo", "foot": [48, 20], "luzes": [[0, -8]],
        "pecas": anel(True) + [BRASA] + TORAS + anel(False) + ARMACAO + panela()}
FORA = (2, 3, 5)                                                          # pedras chutadas para longe do anel
PARTIDA = {"id": "roda_partida", "foot": [48, 20], "luzes": [[7, -7]],
           "pecas": anel(True, FORA) + [BRASA, p("cinza", em=[0, -5], rx=14, ry=6, ate=0), raiz([[13, -1, 2.4], [2, -7, 2.2]]),
                                        raiz([[-14, -2, 2.2], [-3, -6, 1.8]], "madeira_escura", 1)]
           + anel(False, FORA) + [pedra(13, 11, 2), pedra(-34, 4, 0), pedra(-13, 12, 0)] + ARMACAO + panela(False)}

TRONCO = [p("tora", a=[-19, -6], b=[20, -6], raio=6.2), p("topo", em=[-20, -6], r=6.6)]
TRONCO_PELE = {"id": "tronco_pele", "foot": [44, 12], "assenta": False, "pecas": TRONCO + [p("pele", em=[4, -1], larg=17, alto=12, cai=5), p("sombra_pe")]}
TOCO = {"id": "toco", "foot": [18, 12], "assenta": False, "pecas": [torno([0, -2], [[8.5, 0], [7.6, 4], [7.6, 9]], "casca", 2), p("topo", em=[0, -11], r=7.8, achata=.62), p("sombra_pe")]}
TOCO["pecas"][0]["mat"] = "casca"
PELE = {"id": "pele_chao", "foot": [0, 0], "assenta": False, "pecas": [p("pele", em=[0, 5], larg=34, alto=20, cor="couro", inteira=True)]}
TOMBADO = {"id": "toco_tombado", "foot": [24, 12], "assenta": False,     # o toco deitado, o assento virado para quem vê
           "pecas": [p("tora", a=[-5, -7], b=[11, -7], raio=7.4), p("topo", em=[-6, -7], r=7.6, desenho=2), p("sombra_pe")]}

TIGELA = {"id": "tigela_virada", "foot": [0, 0], "assenta": False,       # a boca no chão; em cima, o pé da tigela
          "pecas": [p("papel", em=[3, -4]), p("emborcada", em=[-1, -3]), p("sombra_pe", alto=3, comp=3)]}

SUPORTE = [torno([0, -1], [[8, 0], [8, 4]], "pedra_rubra", 2, True), torno([0, -1], [[7.6, 4], [0, 4.2]], "pedra_rubra", 3, True),
           raiz([[0, -4, 2.6], [0, -21, 2.2]]), raiz([[-6, -23, 1.5], [0, -20, 1.8], [6, -23, 1.5]], "osso", 3),
           torno([0, -11], [[3, 0], [3, 3]], "vinho", 2, True)]
HASTE = [p("trave", a=[0, -4], b=[0, -38], larg=3, cor="gravetos", base=3),
         p("poligono", pontos=[[-3, -37], [-3.6, -41], [0, -49], [3.6, -41], [3, -37]], cor="chapa", base=4),
         torno([0, -35], [[2.2, 0], [2.2, 3]], "vinho", 3, True),
         torno([0, -19], [[2.6, 0], [2.6, 2]], "vinho", 3, True),        # amarra que prende a lança ao braço de osso
         p("pena", em=[-3, -34], comp=8, ang=3.4, cor="cal", base=2),
         p("talho", em=[0, -27])]
LANCA = {"id": "lanca_hurko", "foot": [16, 10], "pecas": SUPORTE + HASTE}
VAZIO = {"id": "suporte_vazio", "foot": [16, 10], "pecas": SUPORTE}


def chama(o, meia):
    """quadros da chama da lareira, já sem o que a panela e as pedras da frente tapam"""
    m = json.load(open(os.path.join(R.PACK, "furniture.json")))
    a = next(v for v in m["variants"] if v["id"] == "lareira")["anim"]
    x, y, w, h = a["rect"]
    f = np.array(Image.open(os.path.join(R.PACK, m["sheet"])).convert("RGBA"))
    qs = [f[y:y + h, x + i * w:x + (i + 1) * w].copy() for i in range(a["n"])]
    at = [-16, -22]
    if meia:                                                              # só uma língua baixa, do lado que ainda queima
        qs, at = [np.concatenate([q[4:11], q[14:]])[:, 17:] for q in qs], [2, -16]
    capa = dict(o, assenta=False, pecas=[q for q in o["pecas"] if q in panela(not meia) or q in anel(False)])
    im, _, v = R.objeto(capa, CHAO)
    for q in qs:
        for b, c in zip(*np.nonzero(q[..., 3])):
            Y, X = v["base"][1] + at[1] + b, v["base"][0] + at[0] + c
            if 0 <= Y < im.shape[0] and 0 <= X < im.shape[1] and im[Y, X, 3] == 255:
                q[b, c] = 0
    return np.concatenate(qs, 1), {"n": a["n"], "fps": a["fps"], "at": at}


def main(pasta, previa=None):
    feitas = []
    for o, chao in ((RODA, CHAO), (PARTIDA, CHAO), (TRONCO_PELE, CHAO), (TOCO, CHAO), (TOMBADO, CHAO), (PELE, LISO), (TIGELA, LISO), (LANCA, CHAO), (VAZIO, CHAO)):
        im, noite, v = R.objeto(o, chao)
        feitas.append((im, noite, v, chama(o, o is PARTIDA) if o in (RODA, PARTIDA) else None))
    alto = max(im.shape[0] for im, *_ in feitas)
    fogos = [c for *_, c in feitas if c]
    W = max(sum(im.shape[1] + 2 for im, *_ in feitas), sum(c[0].shape[1] + 2 for c in fogos))
    f = V.novo(W, alto + 2 + max(c[0].shape[0] for c in fogos))
    brilho = f.copy()
    x, xf, vs = 0, 0, []
    for im, noite, v, fogo in feitas:
        h, w = im.shape[:2]
        f[:h, x:x + w], brilho[:h, x:x + w] = im, noite
        q = {"id": v.pop("id"), "width": w, "rect": [x, 0, w, h], **v}
        if fogo:
            c, a = fogo
            f[alto + 2:alto + 2 + c.shape[0], xf:xf + c.shape[1]] = c
            q["anim"] = {"rect": [xf, alto + 2, c.shape[1] // a["n"], c.shape[0]], **a}
            xf += c.shape[1] + 2
        vs.append(q)
        x += w + 2
    img = Image.fromarray(f)
    img.save(os.path.join(pasta, "roda_rubro.png"))
    escuro = R.night_overlay(img)
    escuro.alpha_composite(Image.fromarray(brilho))
    escuro.save(os.path.join(pasta, "roda_rubro_night.png"))
    json.dump({"res": 1, "sheet": "roda_rubro.png", "night": "roda_rubro_night.png", "variants": vs},
              open(os.path.join(pasta, "roda_rubro.json"), "w"), ensure_ascii=False, indent=1)
    for v in vs:
        print(v["id"], v["rect"][2:], "base", v["base"], "foot", v["foot"])
    if previa:
        cena(img, {v["id"]: v for v in vs}, previa)


# ─── prévia ──────────────────────────────────────────────────────────────────

LARG, ALTO = 208, 168


def cena(folha, vs, saida):
    pack = lambda s: (json.load(open(os.path.join(R.PACK, s + ".json"))), Image.open(os.path.join(R.PACK, s + ".png")).convert("RGBA"))
    m, rua = pack("rua_sangue")
    outros = {v["id"]: v for v in m["variants"]}
    piso = Image.open(os.path.join(R.PACK, "piso_sangue.png")).convert("RGBA")

    def gente(nome, anim, quadro=0):
        im = Image.open(os.path.join(R.ROOT, "images/sprites", nome + ".png")).convert("RGBA")
        j = json.load(open(os.path.join(R.ROOT, "images/sprites", nome + ".json")))
        (w, h), a = j["cell"], j["anims"][anim]
        return im.crop((quadro * w, a["row"] * h, (quadro + 1) * w, (a["row"] + 1) * h)), j["anchor"]

    def monta(lista):
        t = piso.crop((1030, 40, 1030 + LARG, 40 + ALTO))
        for nome, x, y, *z in sorted(lista, key=lambda q: (q[0] != "pele_chao", q[2])):
            if ":" in nome:
                im, b = gente(*nome.split(":"))
                M_ = Image.new("RGBA", t.size)
                for i in range(-9, 10):                                   # sombra do pé, como a do jogo
                    for k in range(-3, 4):
                        if (i / 9) ** 2 + (k / 3) ** 2 <= 1:
                            M_.putpixel((x + i, y + k), V.SOMBRA)
                t.alpha_composite(M_)
            else:
                v, f = (vs[nome], folha) if nome in vs else (outros[nome], rua)
                r = v["rect"]
                im, b = f.crop((r[0], r[1], r[0] + r[2], r[1] + r[3])), v["base"]
            t.alpha_composite(im, (x - b[0], y - b[1]))
            if nome in vs and "anim" in vs[nome]:
                a = vs[nome]["anim"]
                r = a["rect"]
                t.alpha_composite(folha.crop((r[0], r[1], r[0] + r[2], r[1] + r[3])), (x + a["at"][0], y + a["at"][1]))
        return t

    antes = monta([("roda_fogo", 92, 92), ("tronco_pele", 92, 44), ("toco", 38, 82), ("toco", 146, 80), ("pele_chao", 52, 118), ("tronco_pele", 104, 134),
                   ("tigela_virada", 134, 112), ("lanca_hurko", 184, 68), ("ferano:idle_right", 26, 122), ("vultari:idle_left", 166, 122)])
    depois = monta([("roda_partida", 92, 92), ("tronco_pele", 34, 56), ("toco", 24, 86), ("pele_chao", 30, 112), ("toco_tombado", 128, 134),
                    ("tronco_pele", 166, 104), ("toco", 156, 66), ("suporte_vazio", 184, 68), ("ferano:idle_left", 50, 138), ("vultari:idle_right", 176, 138)])
    t = Image.new("RGBA", (2 * LARG + 4, ALTO), (30, 26, 32, 255))
    t.paste(antes, (0, 0))
    t.paste(depois, (LARG + 4, 0))
    t.convert("RGB").resize((t.width * 4, t.height * 4), Image.NEAREST).save(saida)


if __name__ == "__main__":
    main(*sys.argv[1:])
