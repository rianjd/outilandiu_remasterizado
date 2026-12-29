"""Interiores das construções (scenes/interior/Interior.gd lê tudo daqui):
  images/interior/room_common.png/json   sala comum, de reserva (também é a madeira de pack_vila)
  images/interior/cascas.png/json        parede, chão e topo de cada vila: o material das casas dela
  images/pack/furniture.png/json         móveis (PackSprite), cada um com a sua colisão, pontos e luz
  images/interior/room_<use>[_<kind>].json  salas: onde fica cada móvel, sem imagem própria

Nada desenhado do zero: móveis são recorte/composição de magecity, Wall.png, houses.png,
ícones e das peças de pack_vila/pack_modelos, nas rampas do pack (docs/ARTE.md).
Rodar: .venv/bin/python tools/world/pack_interior.py [prévia.png]"""
import json
import random
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
WOOD = [(77, 52, 46), (99, 66, 56), (106, 80, 68), (133, 101, 85), (157, 128, 104)]
STONE = [(133, 101, 85), (157, 135, 112), (180, 159, 125), (189, 177, 138)]
RED = [(77, 38, 38), (108, 58, 55), (138, 80, 74), (164, 106, 92)]

TILES_W, TILES_H = 15, 9          # piso em tiles de 16 px
SIDE = 16                          # topo das paredes laterais
WALL = 56                          # parede do fundo (vista de frente)
BOTTOM = 12                        # topo da parede da frente
DOOR_W = 32


def comum():
    r = random.Random(3)
    fw, fh = TILES_W * 16, TILES_H * 16
    W, H = fw + SIDE * 2, WALL + fh + BOTTOM
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    put = lambda x, y, c: im.putpixel((x, y), c + (255,))

    # piso: tábuas horizontais de 8 px, emendas desencontradas, veio leve
    for y in range(WALL, WALL + fh):
        row = (y - WALL) // 8
        ry = (y - WALL) % 8
        off = (row * 37) % 48
        for x in range(SIDE, SIDE + fw):
            c = WOOD[3]
            if ry == 0:
                c = WOOD[4]                       # luz na borda de cima
            elif ry == 7:
                c = WOOD[2]                       # sombra embaixo
            elif r.random() < 0.04:
                c = WOOD[2]
            if (x - SIDE + off) % 48 == 0 and ry != 0:
                c = WOOD[1]                       # emenda
            put(x, y, c)
    # sombra da parede no piso
    for y in range(WALL, WALL + 5):
        for x in range(SIDE, SIDE + fw):
            put(x, y, WOOD[2] if y < WALL + 3 else WOOD[3])

    # parede do fundo: viga em cima, tijolos, rodapé
    for y in range(WALL):
        for x in range(SIDE, SIDE + fw):
            if y < 8:
                c = WOOD[1] if y < 7 else WOOD[0]
                if y == 0:
                    c = WOOD[2]
            elif y >= WALL - 8:
                yy = y - (WALL - 8)
                c = WOOD[4] if yy == 0 else WOOD[1] if yy == 7 else WOOD[3]
            else:
                by = (y - 8) // 8
                bx = (x - SIDE + (8 if by % 2 else 0)) // 16
                in_y = (y - 8) % 8
                in_x = (x - SIDE + (8 if by % 2 else 0)) % 16
                if in_y == 7 or in_x == 15:
                    c = STONE[1]                  # junta
                elif in_y == 0:
                    c = STONE[3]
                else:
                    c = STONE[2] if (bx + by) % 5 else STONE[1]
                    if r.random() < 0.06:
                        c = STONE[3]
            put(x, y, c)

    # topos das paredes laterais e da frente (madeira escura, borda interna clara)
    def wall_top(x0, y0, w, h, inner):
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                c = WOOD[0]
                if inner == "right" and x == x0 + w - 1:
                    c = WOOD[2]
                if inner == "left" and x == x0:
                    c = WOOD[2]
                if inner == "top" and y == y0:
                    c = WOOD[2]
                if c == WOOD[0] and r.random() < 0.1:
                    c = WOOD[1]
                put(x, y, c)
    wall_top(0, 0, SIDE, H, "right")
    wall_top(W - SIDE, 0, SIDE, H, "left")
    door_x = W // 2 - DOOR_W // 2
    wall_top(SIDE, H - BOTTOM, door_x - SIDE, BOTTOM, "top")
    wall_top(door_x + DOOR_W, H - BOTTOM, W - SIDE - door_x - DOOR_W, BOTTOM, "top")
    # soleira na abertura da porta
    for y in range(H - BOTTOM, H):
        for x in range(door_x, door_x + DOOR_W):
            put(x, y, STONE[2] if y > H - BOTTOM else STONE[3])
    # tapete na entrada
    for y in range(H - BOTTOM - 14, H - BOTTOM - 2):
        for x in range(door_x + 2, door_x + DOOR_W - 2):
            edge = y in (H - BOTTOM - 14, H - BOTTOM - 3) or x in (door_x + 2, door_x + DOOR_W - 3)
            c = RED[1] if edge else (RED[2] if (x + y) % 4 else RED[3])
            put(x, y, c)

    out = ROOT / "images/interior"
    out.mkdir(parents=True, exist_ok=True)
    im.save(out / "room_common.png")
    # sem móveis: quem trabalha aqui atende em fila, encostado na parede do fundo
    spots = {"": [[W // 2, WALL + 16, "down"]], "leader": [[W // 2, WALL + 34, "down"]],
             "work": [[W // 2 + 24 * k, WALL + 16, "down"] for k in (-1, 1, -2, 2, -3, 3, -4, 4)]}
    json.dump({"size": [W, H], "side": SIDE, "wall": WALL, "bottom": BOTTOM,
               "door": [door_x, DOOR_W], "spots": spots}, open(out / "room_common.json", "w"))
    print("ok", W, H)


# ─── cascas: parede e chão de cada vila, com o material das casas dela ───────

import sys                                                          # noqa: E402

import numpy as np                                                  # noqa: E402

import pack_modelos as M                                            # noqa: E402
import pack_vila as V                                               # noqa: E402
from pack_vila import (BARRO, CHAMA, FERRO, MADEIRA, PALHA, PEDRA, REBOCO, VAO, VERDE, cheio, corta,   # noqa: E402
                       deita, descasca, novo, pano, poe, rampa, repete, solido, tabuas, tom, troca, vira)

LADO, PAREDE, FRENTE = 16, 64, 12
# vila: parede (textura, rampa, degrau), madeira dos caibros, chão (textura, rampa, degrau), topo dos muros
CASCAS = {
    "":           (("liso", "taipa", 2), "madeira", ("tabua", "madeira", 0), "casca"),
    "brasa":      (("liso", "taipa", 2), "madeira", ("tabua", "madeira", 0), "casca"),
    "tharion":    (("liso", "cal", 2), "viga_escura", ("tabua", "madeira", 0), "viga_escura"),
    "nobre":      (("tijolo", "pedra_nobre", 4), "pedra_nobre", ("laje", "pedra_igreja", 3), "pedra_igreja"),
    "igreja":     (("tijolo", "pedra_igreja", 4), "pedra_igreja", ("laje", "rocha_cinza", 3), "pedra_igreja"),
    "pedrafria":  (("tijolo", "pedra_neve", 4), "madeira", ("tabua", "gravetos", 0), "pedra_neve"),
    "vale_lua":   (("tijolo", "pedra_clara", 3), "madeira_escura", ("tabua", "madeira_escura", 1), "pedra_clara"),
    "raiz":       (("casca", "casca", 3), "casca", ("tabua", "casca", 0), "casca"),
    "brisa":      (("casca", "gravetos", 3), "gravetos", ("tabua", "barco", 0), "casca"),
    "mare":       (("tabua", "barco", 4), "barco", ("tabua", "gravetos", 0), "barco"),
    "limoeiro":   (("liso", "cal_ocre", 2), "madeira", ("laje", "cal_ocre", 1), "casca"),
    "areal":      (("liso", "reboco", 2), "barro_cru", ("laje", "pedra_roca", 3), "barro_cru"),
    "forjapreta": (("chapa", "chapa", 3), "oxido", ("laje", "pedra_quente", 3), "basalto"),
    "porto_sal":  (("tijolo", "pedra_roca", 4), "barco", ("tabua", "barco", 0), "barco"),
    "nerath":     (("bloco", "pedra_salao", 4), "pedra_salao", ("laje", "rocha_cinza", 2), "pedra_salao"),
    "boreal":     (("bloco", "pedra_neve", 4), "madeira", ("tabua", "madeira", 0), "pedra_neve"),
    "kragdor":    (("bloco", "pedra_rubra", 3), "couro_escuro", ("laje", "pedra_salao", 2), "couro_escuro"),
    "drakthar":   (("tijolo", "pedra_escura", 5), "pedra_escura", ("laje", "pedra_salao", 1), "pedra_escura"),
    "azhara":     (("tijolo", "pedra_brejo", 4), "pedra_brejo", ("laje", "pedra_brejo", 2), "pedra_brejo"),
    "sangue":     (("couro", "couro", 3), "couro_escuro", ("tabua", "couro_escuro", 0), "couro_escuro"),
    "cinzas":     (("tijolo", "basalto", 4), "ferrugem", ("laje", "cinza_chao", 2), "basalto"),
    "ravendell":  (("tabua", "madeira_escura", 4), "madeira_escura", ("tabua", "madeira_escura", 0), "madeira_escura"),
    "eterna":     (("lamela", "talo", 4), "casca", ("tabua", "talo", -1), "casca"),
    "velmora":    (("liso", "cal", 2), "pedra_igreja", ("tabua", "viga_escura", 0), "pedra_igreja"),
}


def cor(nome, i):
    r = M.RAMPAS[nome]
    return r[min(max(i, 0), len(r) - 1)]


def parede(mat, cores, base, madeira):
    """fundo da sala, 64 de alto: viga, material da casa, rodapé"""
    t = M.material(mat)
    t = repete(t[..., None], t.shape[1] * -(-96 // t.shape[1]), PAREDE)[..., 0]
    r = np.array(M.RAMPAS[cores], np.uint8)
    im = novo(t.shape[1], PAREDE)
    im[..., :3], im[..., 3] = r[np.clip(base + t, 0, len(r) - 1)], 255
    im[7:10] = np.dstack([r[np.clip(base - 1 + t[7:10], 0, len(r) - 1)], im[7:10, :, 3]])      # sombra da viga
    for y, d in enumerate((3, 2, 2, 2, 1, 1, 0)):
        im[y] = cor(madeira, d) + (255,)
    for y, d in enumerate((4, 3, 3, 2, 2, 1)):
        im[PAREDE - 6 + y] = cor(madeira, d) + (255,)
    return im


def chao(tipo, cores, base):
    if tipo == "tabua":                                              # tábuas da sala comum
        return troca(tabuas(240, 12, junta=True), {MADEIRA[i]: cor(cores, base + i) for i in range(1, 5)})
    # piso de laje limpo do EPIC RPG: base = degrau da pedra, junta e lasca um abaixo
    t = corta("epic_chao", 736, 384, 800, 448)
    v = V.luz(t)
    corte = np.unique(v)
    im = novo(64, 64)
    im[..., :3] = np.array([cor(cores, base - 1), cor(cores, base)], np.uint8)[(v > corte[len(corte) // 3]).astype(int)]
    im[..., 3] = 255
    return im


def topo(cores, w, h, luz_em):
    """corte do muro visto de cima; a quina de dentro pega a luz"""
    im = novo(w, h)
    im[:] = cor(cores, 0) + (255,)
    r = np.random.default_rng(3)
    im[r.random((h, w)) < .08] = cor(cores, 1) + (255,)
    im[luz_em] = cor(cores, 2) + (255,)
    return im


def cascas():
    pecas = {}
    for vila, (p, madeira, c, t) in CASCAS.items():
        x = np.s_
        pecas[vila] = {"parede": parede(*p, madeira), "chao": chao(*c),
                       "lado_e": topo(t, LADO, 96, x[:, -1]), "lado_d": topo(t, LADO, 96, x[:, 0]),
                       "frente": topo(t, 96, FRENTE, x[0]), "soleira": chao(*c)[8:8 + FRENTE, :32]}
        pecas[vila]["soleira"][0] = cor(t, 2) + (255,)
    ims, vistos = [], {}
    for v in pecas.values():
        for k, im in v.items():
            chave = im.tobytes()
            if chave not in vistos:
                vistos[chave] = len(ims)
                ims.append(im)
            v[k] = vistos[chave]
    folha, onde = estante(ims, 720)
    Image.fromarray(folha).save(ROOT / "images/interior/cascas.png")
    json.dump({v: {k: onde[i] for k, i in q.items()} for v, q in pecas.items()},
              open(ROOT / "images/interior/cascas.json", "w"), separators=(",", ":"))
    return pecas


def estante(ims, larg, vao=2):
    """põe os recortes em prateleiras, do mais alto para o mais baixo -> folha, [x, y, w, h]"""
    onde, x, y, h = [None] * len(ims), 0, 0, 0
    for i in sorted(range(len(ims)), key=lambda i: (-ims[i].shape[0], -ims[i].shape[1], i)):
        ih, iw = ims[i].shape[:2]
        if x + iw > larg:
            x, y, h = 0, y + h + vao, 0
        onde[i], x, h = [x, y, iw, ih], x + iw + vao, max(h, ih)
    folha = novo(larg, y + h)
    for im, (a, b, w, k) in zip(ims, onde):
        folha[b:b + k, a:a + w] = im
    return folha, onde


# ─── móveis ──────────────────────────────────────────────────────────────────
# (0, 0) do móvel = meio da frente, no chão. solid e spots são medidos daí.

MOVEIS = {}
SOMBRA = V.SOMBRA
# madeira encerada: mais quente que as tábuas do chão, para o móvel não sumir nele
MOVEL = [(77, 52, 46), (99, 66, 56), (129, 87, 69), (155, 116, 77), (186, 139, 94), (206, 164, 116)]
ENCERA = dict(zip(MADEIRA, MOVEL))


def movel(pid, im, base=None, solid=(), spots=None, partes=None, luz=(), anim=None):
    """partes: [(imagem, x, y do canto em relação à base, y da ordem), ...]; anim: (quadros, fps, x, y)"""
    assenta = lambda i: com_sombra(troca(i, ENCERA)) if solid else troca(i, ENCERA)
    if im is not None:
        base = base or (im.shape[1] // 2, im.shape[0])
        im = assenta(im)
    if partes:
        partes = [(troca(partes[0][0], ENCERA), *partes[0][1:]), (assenta(partes[1][0]), *partes[1][1:])]
    MOVEIS[pid] = {"im": im, "base": base, "solid": [list(r) for r in solid],
                   "spots": spots or {}, "partes": partes, "luz": [[k, list(p)] for k, p in luz], "anim": anim}


def com_sombra(im, larg=4):
    """sombra chapada à direita do pé do móvel (luz de cima/esquerda, como no pack)"""
    h, w = im.shape[:2]
    out = novo(w + larg, h)
    pe = np.zeros((h, w + larg), bool)
    for d in range(1, larg + 1):
        q = im[..., 3] == 255
        pe[max(0, h - 14):, d:d + w] |= q[max(0, h - 14):]
    out[pe] = SOMBRA
    return poe(out, im, 0, 0)


def icone(nome, lado=14, cores=None, cortes=None):
    """ícone de item reduzido, sem o anel escuro"""
    im = apaga(descasca(np.array(Image.open(ROOT / f"images/items/icons/{nome}.png").convert("RGBA")), 75))
    im = M.encolhe(aperta(im), lado)
    return rampa(im, cores, cortes) if cores else im


def apaga(im, k=.3):
    """puxa a cor viva do ícone para o cinza dela (o pack não tem cor pura)"""
    f = im[..., :3].astype(float)
    im[..., :3] = f + (V.luz(im)[..., None] - f) * k
    return im


def aperta(im):
    ys, xs = np.nonzero(im[..., 3])
    return im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def do_modelo(f, *a, **k):
    """peça de pack_modelos num recorte só"""
    t = M.tela(560, 280, 470)
    f(t, *a, **k)
    return aperta(t)


def sombreia(im, x0, y0, x1, y1):
    """sombra chapada no chão, só onde não há móvel"""
    q = im[y0:y1, x0:x1]
    q[q[..., 3] == 0] = SOMBRA
    return im


def estica(im, x0, x1, w):
    """tira ou repete as colunas do meio [x0, x1) até a largura w"""
    meio = im[:, x0:x1]
    falta = w - (im.shape[1] - meio.shape[1])
    return np.concatenate([im[:, :x0], repete(meio, falta, im.shape[0]), im[:, x1:]], 1)


def mesa(w=58, fundo=33):
    """mesa do magecity na madeira do pack; w e fundo tiram tábuas do meio"""
    m = rampa(solido(corta("maga", 163, 18, 221, 63)), MADEIRA[0:5], (52, 72, 92, 108))
    m = estica(m, 14, 44, w)
    return np.concatenate([m[:fundo - 5], m[28:]])


def banco():
    return rampa(solido(corta("maga", 226, 33, 250, 56)), MADEIRA[0:5], (52, 72, 92, 108))


def cadeira(lado):
    """o banco estreitado, com encosto da mesma tábua: "mesa" = de lado, virada para a esquerda; "porta" = de frente"""
    b = estica(banco(), 8, 16, 16)
    b = np.concatenate([b[:10], b[12:]])
    im = novo(16, b.shape[0] + 11)
    poe(im, b, 0, 11)
    claro, meio, escuro, fundo = (MADEIRA[i] + (255,) for i in (5, 3, 1, 0))
    if lado == "porta":                                              # duas ripas entre dois montantes, atrás do assento
        for y in (1, 6):
            poe(im, banco()[1:5, 4:18], 1, y)
            im[y, 1:15], im[y + 3, 1:15] = claro, escuro
        for x in (1, 13):
            im[0:12, x], im[0:12, x + 1] = claro, meio
        im[11, 3:13] = fundo
    else:                                                            # o encosto de quina: o topo corre para o fundo, a ponta desce até o pé
        im[1:11, 13], im[1:11, 14:16] = claro, meio
        im[11:21, 13], im[11:21, 14], im[11:21, 15] = meio, escuro, escuro
        im[1, 13:16], im[10, 13:16] = claro, claro
        im[12:21, 12] = fundo
    return im


def tecido(w, h, cores, dobra=True):
    """pano da sala comum com a beira clara e a dobra escura"""
    im = pano(w, h, cores)
    if dobra:
        im[0], im[-1] = cores[1] + (255,), cores[2] + (255,)
        im[:, 0], im[:, -1] = cores[1] + (255,), cores[2] + (255,)
    return im


VERMELHO, AZUL, LINHO = (BARRO[1], BARRO[2], BARRO[0]), ((55, 80, 79), (68, 101, 92), (44, 58, 60)), (REBOCO[2], REBOCO[3], REBOCO[0])
LENCOL = ((206, 194, 156), (222, 214, 186), (180, 159, 125))


def cama(w, cores, n=1, cabeceira=True):
    """estrado de tábuas do pack; travesseiro e colcha do pano da sala. A coberta e o pé
    da cama são a parte da frente: quem dorme fica entre as duas."""
    h = 52
    fundo = novo(w, h)
    if cabeceira:
        poe(fundo, tom(deita(tabuas(13, w // 8 + 1, 3))[:, :w], 0), 0, 0)
        fundo[0] = MADEIRA[4] + (255,)
        fundo[1] = MADEIRA[3] + (255,)
    cheio(fundo, 0, 11, w, h - 4, MADEIRA[1])                         # lateral
    poe(fundo, tecido(w - 4, h - 16, LENCOL), 2, 11)
    fundo[11, 2:w - 2] = LENCOL[2] + (255,)
    lw = (w - 4) // n
    for i in range(n):
        poe(fundo, tecido(lw - 6, 8, (LENCOL[1], (234, 232, 220), LENCOL[2])), 5 + i * lw, 14)
    frente = novo(w, 31)
    poe(frente, tecido(w - 2, 24, cores), 1, 0)
    frente[0:3, 1:w - 1] = LENCOL[1] + (255,)                         # vira do lençol
    frente[3, 1:w - 1] = cores[2] + (255,)
    poe(frente, tabuas(w, 1, 2), 0, 22)
    frente[22] = MADEIRA[4] + (255,)
    cheio(frente, 0, 30, 3, 31, MADEIRA[0])
    cheio(frente, w - 3, 30, w, 31, MADEIRA[0])
    return fundo, frente


def poe_cama(pid, w, cores, n=1, cabeceira=True, ponto="bed"):
    fundo, frente = cama(w, cores, n, cabeceira)
    x = -(w // 2)
    lugar = [x + 2 + (w - 4) // n * i + (w - 4) // n // 2 for i in range(n)]
    movel(pid, None, solid=[(x + 1, -42, w - 2, 41)], spots={ponto: [[a, 9, "down", a, -16] for a in lugar]},
          partes=[(fundo, x, -52, -40), (frente, x, -31, 0)])


def chama(n, passo=8):
    """n chamas da tocha de mão lado a lado, cada uma num quadro do ciclo -> 6 quadros"""
    f = np.array(Image.open(ROOT / "images/sprites/held/tocha.png").convert("RGBA"))[0:13]
    q = [rampa(f[:, i * 16:i * 16 + 16], CHAMA[1:6], (120, 150, 190, 235)) for i in range(6)]
    out = []
    for k in range(6):
        im = novo(16 + (n - 1) * passo, 20)
        for i in range(n - 1):                                        # fileira de trás, mais alta
            poe(im, q[(k + i * 2 + 3) % 6], i * passo + passo // 2, 0)
            poe(im, q[(k + i * 2 + 3) % 6][6:], i * passo + passo // 2, 8)
        for i in range(n):
            poe(im, q[(k + i * 2) % 6], i * passo, 7)
        out.append(im)
    return out


def boca(cores, larg=48, alto=40):
    """vão em arco do Wall.png (sem musgo), na pedra pedida, com o fundo escuro"""
    a = V.sem_musgo(corta("wall", 448, 896, 512, 960))
    r = M.RAMPAS[cores]
    t = dict(zip(PEDRA[1:], r[1:6])) | {PEDRA[0]: r[0]}
    a = troca(a, t)
    ys = list(range(0, 32)) + list(range(64 - (alto - 32), 64))
    a = a[ys]
    vao = V.luz(a) < 80
    a[vao & (a[..., 3] > 0), :3] = VAO[0]
    return a


def lareira(cores="pedra_roca"):
    im = novo(64, 74)
    poe(im, boca(cores, alto=42), 0, 30)
    peito = V.sem_musgo(corta("wall", 40, 449, 90, 471))
    poe(im, rampa(peito, M.RAMPAS[cores][2:6]), 7, 0)                 # peito da chaminé
    v = np.concatenate([tabuas(64, 1, 4)[1:7]])
    poe(im, rampa(np.concatenate([V.sem_musgo(corta("wall", 40, 449, 90, 457))]), M.RAMPAS[cores][2:6]), 7, 20)
    poe(im, tom(v, 1), 0, 27)                                         # console
    im[33, 2:62] = M.RAMPAS[cores][1] + (255,)
    lenha = np.concatenate([V.vara(26, 4).transpose(1, 0, 2)] * 1)
    poe(im, tom(lenha, -1), 19, 65)
    poe(im, lenha, 22, 61)
    return im


def fornalha():
    im = novo(64, 78)
    poe(im, boca("pedra_salao", alto=54), 0, 24)
    peito = V.sem_musgo(corta("wall", 40, 449, 96, 473))
    poe(im, rampa(peito, M.RAMPAS["pedra_salao"][1:5]), 4, 0)
    b = do_modelo(M.brasas, (0, 0), 14)
    poe(im, b, 32 - b.shape[1] // 2, 64)
    return im


def prateleira(larg, itens, fundo=VAO[1]):
    """estante do magecity na madeira do pack, com mercadoria nas três tábuas"""
    caixa = (144, 224, 208, 274) if larg == 64 else (224, 224, 256, 274)
    im = rampa(solido(corta("maga", *caixa)), MADEIRA[0:5], (58, 84, 112, 150) if larg == 64 else (72, 92, 112, 140))
    for i, fila in enumerate(itens):
        x = 5
        for q in fila:
            poe(im, q, x, 13 + i * 16 - q.shape[0] + 1)
            x += q.shape[1] + 2
    return im


def frasco(x, y, cores):
    """frasco da masmorra, sem o anel"""
    f = Image.open(ROOT / "images/dungeontileset.png").convert("RGBA").crop((x, y, x + 16, y + 16))
    return apaga(aperta(descasca(np.array(f), 75)))


def arma(nome):
    im = np.array(Image.open(ROOT / f"images/items/equip/{nome}.png").convert("RGBA"))
    im[im[..., :3].max(-1) < 70] = 0                                  # todo o traço azul-escuro
    return apaga(aperta(im), .35)


def barril():
    b = solido(corta("maga", 129, 74, 160, 118))
    return M.encolhe(aperta(rampa(b, MADEIRA[0:5], (58, 78, 98, 118))), 28)


def balcao(w):
    im = repete(V.balcao(64), w, 27)
    im[0] = MADEIRA[5] + (255,)
    return im


def tapete(w, h, cores, franja=PALHA[3]):
    im = tecido(w, h, cores)
    cheio(im, 3, 3, w - 3, 4, cores[1])
    cheio(im, 3, h - 4, w - 3, h - 3, cores[1])
    cheio(im, 3, 3, 4, h - 3, cores[1])
    cheio(im, w - 4, 3, w - 3, h - 3, cores[1])
    for y in range(1, h - 1, 3):
        im[y, 0] = im[y, w - 1] = franja + (255,)
    return im


def em_cima(im, itens):
    """[(recorte, x, y do pé), ...] sobre o tampo, com 1 px de sombra embaixo"""
    for q, x, y in itens:
        s = im[y:y + 1, x:x + q.shape[1]]
        s[:] = tom(s, -1)
        poe(im, q, x, y - q.shape[0])
    return im


def moveis():
    # moradia
    poe_cama("cama", 28, AZUL)
    poe_cama("cama_casal", 46, VERMELHO, 2)
    movel("mesa", em_cima(mesa(), [(icone("pao"), 12, 16), (icone("queijo", 12), 31, 14), (icone("caneca_cerveja", 11), 22, 27), (icone("caneca_cerveja", 11), 41, 26)]),
          (29, 44), [(-28, -33, 56, 32)])
    b = banco()
    movel("banco_n", b, (12, 13), spots={"seat": [[0, 1, "down"]]})
    movel("banco_s", b, (12, 23), spots={"seat": [[0, 1, "up"]]})
    movel("lareira", lareira(), (32, 74), [(-31, -14, 62, 14)], {"fire": [[0, 9, "up"]]},
          luz=[("fire", (0, -14))], anim=(chama(3), 7, -16, -29))
    movel("janela", do_modelo(M.janela, (0, 0), "quadrada"))
    movel("barril", barril(), solid=[(-10, -11, 20, 10)])
    movel("caixotes", V.caixotes()[14:57, 3:48], solid=[(-21, -13, 42, 12)])
    movel("sacos", V.sacos()[5:40, 0:58], solid=[(-26, -13, 52, 12)])
    le = V.lenha()
    le[le[..., 1] > le[..., 0]] = 0                                   # sem o capim do pé
    movel("lenha", aperta(np.where(le[..., 3:] == 255, le, 0))[:, 8:62], solid=[(-25, -13, 50, 12)])
    movel("capacho", tapete(28, 12, VERMELHO), (14, 0))
    movel("tapete", tapete(96, 48, VERMELHO), (48, 0))
    movel("passadeira", tapete(40, 112, (BARRO[1], BARRO[2], BARRO[0]), M.RAMPAS["ouro"][3]), (20, 0))
    ervas = do_modelo(M.ervas, -22, 22, 0)
    movel("ervas", ervas)

    # ofícios: um canto de caixote ou mesinha com as coisas dele
    def canto(*itens):
        im = novo(30, 36)
        poe(im, mesa(30, 20), 0, 36 - mesa(30, 20).shape[0])
        return em_cima(im, itens)
    for papel, itens in {
        "farmer": [(icone("trigo", 15), 1, 20), (icone("nabo", 13), 15, 21)], "fisher": [(icone("peixe", 15), 2, 17), (icone("corda", 13), 15, 22)],
        "merchant": [(icone("algibeira", 14), 2, 20), (icone("moeda_ouro", 8), 17, 17), (icone("papel", 10), 16, 24)],
        "blacksmith": [(icone("lingote_ferro", 13), 2, 17), (icone("tenaz", 13), 15, 22)], "healer": [(icone("pilao", 13), 2, 19), (icone("erva", 14), 15, 21)],
        "guard": [(M.encolhe(arma("elmo_ferro"), 16), 7, 21)], "innkeeper": [(icone("caneca_madeira", 13), 2, 19), (icone("queijo", 13), 15, 21)],
        "seer": [(icone("cristal", 14), 2, 20), (icone("pergaminho", 12), 16, 22)], "leader": [(icone("livro", 14), 2, 20), (icone("pena", 11), 17, 21)],
    }.items():
        movel("oficio_" + papel, canto(*itens), solid=[(-14, -13, 28, 12)])

    # loja
    for w in (64, 96, 160):
        movel(f"balcao_{w}", balcao(w), solid=[(-w // 2, -14, w, 13)])
    c = balcao(160)
    movel("balcao_loja", em_cima(np.concatenate([novo(160, 14), c]), [(icone("tecido", 13), 6, 23), (icone("tecido_vermelho", 13), 21, 23), (icone("moeda_ouro", 7), 66, 24),
          (icone("papel", 10), 88, 24), (icone("pao", 13), 128, 23), (icone("queijo", 13), 143, 23)]), solid=[(-80, -14, 160, 13)],
          spots={"counter": [[x, -17, "down"] for x in (0, -26, 26, -52, 52)]})
    P = lambda n, k=12: icone(n, k)
    movel("estante_a", prateleira(64, [[P("pocao_azul", 11), P("ambar", 10), P("pocao_azul", 11), P("cristal", 11)], [P("livro"), P("pergaminho", 11), P("livro"), P("papel", 11)],
                                       [P("tecido", 13), P("tecido_vermelho", 13), P("la")]]), solid=[(-31, -13, 62, 12)])
    movel("estante_b", prateleira(64, [[P("pao"), P("pao"), P("queijo"), P("ovo", 9)], [P("maca", 10), P("maca", 10), P("nabo", 11), P("cogumelo_marrom", 11)],
                                       [P("saco_farinha", 13), P("trigo", 13), P("saco_farinha", 13)]]), solid=[(-31, -13, 62, 12)])
    movel("estante_c", prateleira(64, [[P("caneca_madeira", 11), P("corda", 11), P("tocha", 11), P("algibeira", 11)], [P("couro"), P("la"), P("couro"), P("osso", 11)],
                                       [P("lingote_ferro", 13), P("tecido", 13), P("lingote_cobre", 13)]]), solid=[(-31, -13, 62, 12)])
    movel("estante_d", prateleira(64, [[P("cogumelo_vermelho", 11), P("erva"), P("cogumelo_branco", 10), P("erva")], [P("peixe"), P("peixe"), P("bife_cru"), P("ovo", 9)],
                                       [P("caneca_madeira", 13), P("caneca_madeira", 13), P("trigo", 13)]]), solid=[(-31, -13, 62, 12)])
    movel("estante_p", prateleira(32, [[P("caneca_madeira", 11), P("caneca_madeira", 11)], [P("corda", 11), P("tocha", 11)], [P("algibeira", 11), P("mochila", 11)]]), solid=[(-15, -13, 30, 12)])
    d = mesa(58, 26)
    pano_ = tecido(58, 21, LINHO)
    d[0:21] = np.where(pano_[..., 3:] > 0, pano_, d[0:21])
    movel("mostra", em_cima(d, [(P("maca", 10), 5, 13), (P("maca", 10), 16, 13), (P("nabo", 11), 28, 13), (P("nabo", 11), 40, 13), (P("maca", 10), 10, 20), (P("cogumelo_marrom", 11), 33, 20)]),
          (29, d.shape[0] - 1), [(-28, -26, 56, 25)])

    # estalagem
    movel("balcao_bar", em_cima(np.concatenate([novo(96, 14), balcao(96)]), [(P("caneca_cerveja", 11), 8, 24), (P("caneca_cerveja", 11), 22, 22), (P("frango_assado"), 60, 23), (P("pao"), 76, 24)]),
          solid=[(-48, -14, 96, 13)], spots={"counter": [[x, -17, "down"] for x in (0, -26, 26)]})
    m = em_cima(mesa(), [(P("caneca_cerveja", 11), 8, 15), (P("caneca_cerveja", 11), 39, 14), (P("frango_assado", 13), 23, 20), (P("caneca_cerveja", 11), 40, 27)])
    movel("mesa_bar", m, (29, 44), [(-28, -33, 56, 32)], {"riscos": [[0, 9, "up", -5, -18]]})
    m = mesa(30, 20)                                                 # a do morto (cova de Ravendell): a xícara fica em cima
    movel("mesinha", m, (15, m.shape[0] - 1), [(-14, -20, 28, 19)], {"xicara": [[0, 9, "up", 0, -18]]})
    for lado in ("mesa", "porta"):
        movel("cadeira_" + lado, cadeira(lado), solid=[(-7, -12, 14, 11)])
    movel("tonel", barril(), solid=[(-10, -11, 20, 10)])

    # tabique: meia-parede de tábua entre os quartos e o salão, vista de topo e de frente
    t = novo(8, 68)
    poe(t, repete(tabuas(8, 2, 2), 8, 46), 0, 0)
    t[:46, 0], t[:46, -1] = MADEIRA[4] + (255,), MADEIRA[1] + (255,)
    poe(t, deita(tabuas(22, 1, 3)), 0, 46)
    t[46] = MADEIRA[5] + (255,)
    movel("tabique", t, solid=[(-4, -48, 8, 47)])

    # forja
    movel("fornalha", fornalha(), (32, 78), [(-31, -14, 62, 14)], {"fire": [[0, 9, "up"]]}, luz=[("fire", (0, -12))], anim=(chama(3), 8, -16, -33))
    big = M.encolhe(V.bigorna(), 34)
    toco = rampa(np.concatenate([V.poste(9)[-12:-2]] * 1), MADEIRA[0:4])
    im = novo(34, 32)
    poe(im, np.concatenate([toco, toco, toco[:, :4]], 1), 6, 21)
    poe(im, big, 0, 1)
    movel("bigorna", im, solid=[(-15, -11, 30, 10)], spots={"anvil": [[0, 9, "up"]]})
    t = V.bebedouro()
    movel("tina", t, solid=[(-t.shape[1] // 2 + 1, -13, t.shape[1] - 2, 12)])
    carv = np.concatenate([novo(44, 16), balcao(44)[8:27]])
    for x in (2, 15, 28):
        poe(carv, icone("carvao", 14), x, 6)
    for x in (8, 21):
        poe(carv, icone("carvao", 14), x, 9)
    movel("carvao", carv, solid=[(-21, -13, 42, 12)])
    movel("balcao_forja", em_cima(np.concatenate([novo(96, 14), balcao(96)]), [(arma("adaga_ferro"), 8, 24), (P("lingote_ferro"), 34, 24), (P("lingote_cobre"), 50, 24), (M.encolhe(arma("elmo_ferro"), 15), 72, 24)]),
          solid=[(-48, -14, 96, 13)], spots={"counter": [[x, -17, "down"] for x in (0, -26, 26)]})

    # armas na parede: tábua com pinos
    def painel(*nomes):
        q = [arma(n) for n in nomes]
        w = sum(a.shape[1] + 3 for a in q) + 5
        im = novo(w, 30)
        for y in (2, 20):
            poe(im, tabuas(w, 1, 1), 0, y)
        x = 4
        for a in q:
            poe(im, a, x, 15 - a.shape[0] // 2)
            x += a.shape[1] + 3
        return im
    movel("painel_forja", painel("machado", "adaga_ferro", "machado_lenhador"))
    movel("painel_a", painel("espada_ferro", "escudo_ferro", "machado"))
    movel("painel_b", painel("arco_curto", "escudo_madeira", "espada_ferro"))

    # quartel
    e = em_cima(mesa(58, 26), [(M.encolhe(icone("mapa", 26), 18), 8, 19), (P("livro"), 32, 14), (P("pena", 9), 45, 16), (P("velas", 11), 44, 24)])
    movel("escrivaninha", e, (29, e.shape[0] - 1), [(-28, -26, 56, 25)], {"leader": [[0, -33, "down"]], "desk": [[-14, 9, "up"]]}, luz=[("candle", (20, -28))])
    poe_cama("catre", 28, LINHO, cabeceira=False)
    movel("estandarte", do_modelo(M.estandarte, (0, 0), 20, 44))
    grade_ = novo(96, 44)                                              # cela: varas de ferro da grade da vila
    v = rampa(V.vara(44), FERRO[1:5])
    for x in range(0, 96, 8):
        if not 40 <= x < 64:
            poe(grade_, v, x, 0)
    for y in (3, 36):
        faixa = rampa(np.concatenate([tabuas(96, 1, 2)[1:4]]), FERRO[2:5])
        poe(grade_, faixa[:, :40], 0, y) if y > 3 else poe(grade_, faixa, 0, y)
        if y > 3:
            poe(grade_, faixa[:, :32], 64, y)
    movel("cela", grade_, solid=[(-48, -5, 38, 4), (15, -5, 33, 4)])

    lado = novo(4, 92)                                                 # a grade que fecha o lado, vista de topo
    lado[:48] = rampa(repete(V.vara(48), 4, 48), FERRO[2:5])
    lado[48:] = v[:, :1].repeat(4, 1)
    movel("cela_lado", lado, (2, 92), solid=[(-2, -50, 4, 49)])

    # clínica
    poe_cama("maca", 28, ((222, 214, 186), (234, 232, 220), (180, 159, 125)), cabeceira=False, ponto="leito")
    MOVEIS["maca"]["spots"]["patient"] = [[0, 9, "up"]]
    MOVEIS["maca"]["spots"].pop("leito")
    vidro = [frasco(x, y, None) for y in (208, 224, 240, 256) for x in (288, 304, 320, 336)]
    movel("estante_f", prateleira(64, [vidro[0:5], vidro[5:10], [P("erva"), vidro[11], P("cogumelo_branco", 10), vidro[13]]]), solid=[(-31, -13, 62, 12)])
    movel("balcao_clinica", em_cima(np.concatenate([novo(96, 14), balcao(96)]), [(P("pilao", 13), 8, 24), (vidro[1], 26, 23), (vidro[6], 38, 24), (P("erva"), 58, 23), (P("papel", 10), 78, 24)]),
          solid=[(-48, -14, 96, 13)], spots={"counter": [[x, -17, "down"] for x in (0, -26, 26)]})
    b = novo(30, 40)                                                   # biombo: pano esticado entre varas
    for x in (0, 13, 27):
        poe(b, V.vara(40), x, 0)
    for x in (3, 16):
        poe(b, tecido(10 if x == 3 else 11, 30, LINHO), x, 3)
    movel("biombo", b, solid=[(-15, -5, 30, 4)])
    m = em_cima(mesa(58, 26), [(P("erva"), 6, 14), (P("pilao", 13), 22, 18), (vidro[8], 38, 14), (vidro[2], 46, 20), (P("cogumelo_marrom", 11), 8, 23)])
    movel("mesa_ervas", m, (29, m.shape[0] - 1), [(-28, -26, 56, 25)], {"desk": [[0, 9, "up"]]})

    # roça
    movel("feno", solido(corta("fazenda", 130, 0, 166, 28)), solid=[(-17, -13, 34, 12)])
    f = novo(74, 30)                                                   # ferramentas e colheita penduradas na tábua
    poe(f, tabuas(74, 1, 1), 0, 2)
    for q, x in ((arma("machado_lenhador"), 4), (icone("trigo", 18), 28), (icone("corda", 14), 50)):
        poe(f, q, x, 6)
    movel("painel_roca", f)

    # quarto
    a = novo(40, 50)                                                   # guarda-roupa: duas portas de tábua em pé
    poe(a, deita(tabuas(42, 5, 2)), 0, 6)
    poe(a, tabuas(40, 1, 4), 0, 0)
    a[0] = MADEIRA[5] + (255,)
    a[8] = MADEIRA[1] + (255,)
    cheio(a, 19, 9, 21, 47, MADEIRA[0])
    for x in (16, 23):
        cheio(a, x, 27, x + 1, 30, FERRO[4])
    cheio(a, 0, 47, 40, 50, MADEIRA[1])
    movel("armario", a, solid=[(-19, -13, 38, 12)])

    # catedral
    n = novo(96, 20)                                                   # banco visto por trás, virado para o altar
    poe(n, tom(tabuas(96, 1, 3), 1)[2:8], 0, 0)
    poe(n, balcao(96)[13:27], 0, 6)
    movel("banco_nave", n, solid=[(-47, -13, 94, 12)])
    al = novo(72, 40)
    poe(al, do_modelo(M.muro, -34, 34, -20, 0, "liso", "pedra_igreja", 4), 2, 20)
    toalha = tecido(72, 15, LENCOL)
    poe(al, toalha, 0, 9)
    poe(al, tecido(20, 27, VERMELHO), 26, 9)
    em_cima(al, [(P("velas", 13), 6, 20), (P("velas", 13), 54, 20), (P("livro"), 30, 18)])
    movel("altar", al, solid=[(-35, -18, 70, 17)], spots={"work": [[0, -23, "down"]]}, luz=[("candle", (-24, -28)), ("candle", (24, -28))])
    movel("rosacea", do_modelo(M.rosacea, (0, 0), 24))
    movel("coluna_igreja", do_modelo(M.coluna, (0, 0), 76, "pedra_igreja"), solid=[(-9, -9, 18, 8)])
    can = novo(14, 40)                                                 # castiçal de pé
    poe(can, rampa(V.vara(26), FERRO[1:5]), 6, 12)
    cheio(can, 3, 37, 12, 40, FERRO[2])
    poe(can, P("velas", 13), 1, 0)
    movel("castical", can, solid=[(-5, -5, 10, 4)], luz=[("candle", (0, -32))])

    bt = novo(20, 40)                                                  # batente de madeira do vão entre dois cômodos
    poe(bt, deita(tabuas(33, 2, 2)), 2, 7)
    poe(bt, tabuas(20, 1, 4), 0, 0)
    bt[8] = MADEIRA[1] + (255,)
    movel("batente", bt)

    # casa do rei
    e = MOVEIS["escrivaninha"]
    MOVEIS["mesa_mapas"] = e | {"spots": {"desk": [[0, 9, "up"]]}}
    movel("balaustrada", do_modelo(M.balaustrada, -28, 28, 0), solid=[(-28, -6, 56, 5)])
    tr = novo(40, 58)
    poe(tr, tom(deita(tabuas(46, 5, 1)), -1), 0, 8)
    poe(tr, tecido(30, 32, VERMELHO), 5, 12)
    poe(tr, tecido(32, 9, VERMELHO), 4, 36)
    poe(tr, tabuas(40, 1, 2), 0, 45)
    poe(tr, tom(deita(tabuas(6, 5, 1)), -1), 0, 52)
    for x in (0, 36):
        cheio(tr, x, 6, x + 4, 54, M.RAMPAS["ouro"][2])
        cheio(tr, x, 6, x + 1, 54, M.RAMPAS["ouro"][3])
    cheio(tr, 0, 6, 40, 9, M.RAMPAS["ouro"][3])
    co = do_modelo(M.coroa, (0, 0))
    poe(tr, co, 20 - co.shape[1] // 2, 0)
    movel("trono", tr, solid=[(-19, -16, 38, 14)], spots={"leader": [[0, 9, "down"]]})
    cl = do_modelo(M.coluna, (0, 0), 60, "pedra_nobre")
    movel("coluna", cl, solid=[(-9, -9, 18, 8)])
    an = do_modelo(M.anjo, (0, 0))
    movel("estatua", an, solid=[(-22, -16, 44, 14)])
    movel("vitral", do_modelo(M.abertura, (0, 0), 20, 40, "vitral"))
    movel("vaso", V.vaso("barro"), (16, 60), [(-12, -12, 24, 11)])
    f = np.array(V.lanterna())
    movel("lampiao", f, luz=[("lamp", (0, -8)), ("door", (0, 44))])      # o clarão que cai no chão junto da parede
    g = em_cima(mesa(106), [(P("frango_assado", 14), 46, 20), (P("pao"), 20, 15), (P("queijo", 13), 74, 15), (P("caneca_madeira", 11), 34, 27), (P("caneca_madeira", 11), 66, 27), (P("maca", 10), 88, 24), (P("velas", 11), 60, 14)])
    movel("mesa_longa", g, (53, 44), [(-52, -33, 104, 32)], luz=[("candle", (13, -34))])


# ─── salas ───────────────────────────────────────────────────────────────────
# (tiles de largura, tiles de fundo, tile da porta) e os móveis, pela base

def dois(x, y0, y1, h):
    """divisória em pé na coluna x com vão de y0 a y1 -> muros"""
    fim = PAREDE + h * 16 + FRENTE
    return [[x, 0, 16, y0, 40], [x, y1, 16, fim - y1, 0]]


def sala(w, h, pecas, vagas=None, porta=None, casca=None, spots=None, muros=None):
    W, H = LADO * 2 + w * 16, PAREDE + h * 16 + FRENTE
    d = (W // 2 if porta is None else porta) - 16
    out = {"size": [W, H], "side": LADO, "wall": PAREDE, "bottom": FRENTE, "door": [d, 32],
           "pieces": [["capacho", d + 16, H - FRENTE - 14]] + pecas, "spots": {"": [[d + 16, H - FRENTE - 40, "down"]]} | (spots or {})}
    if vagas:
        out["vagas"] = vagas
    if casca:
        out["casca"] = casca
    if muros:                                                        # um cômodo de cada lado; o vão fica com o da porta
        x = muros[0][0] + 16
        out["muros"], out["comodos"] = muros, [[0, 0, x - 16, H], [x, 0, W - x, H]]
    return out


def fila(x, n):
    """n camas encostadas na parede do fundo, uma ao lado da outra a partir de x"""
    return [[x + 48 * i, 112] for i in range(n)]


def em_volta(x, y, pares=((-14, 14)), n=True, s=True):
    """bancos em volta de uma mesa com a base em (x, y)"""
    return [[x + dx, y - 38, "_n"] for dx in pares if n] + [[x + dx, y + 9, "_s"] for dx in pares if s]


def bancos(*a, **k):
    return [["banco" + p, x, y] for x, y, p in em_volta(*a, **k)]


SALAS = {
    "house_cottage": lambda: sala(17, 9, [["lareira", 248, 80], ["lampiao", 64, 34], ["janela", 112, 44], ["janela", 160, 44], ["mesa", 240, 160], ["ervas", 202, 26], ["barril", 32, 208]],
                                  {"cama": fila(40, 4), "banco": em_volta(240, 160), "oficio": [[264, 208], [88, 208]]}),
    "shop": lambda: sala(20, 11, [["estante_a", 64, 80], ["estante_b", 134, 80], ["estante_c", 218, 80], ["estante_d", 288, 80], ["janela", 176, 42],
                                  ["balcao_loja", 176, 144], ["tapete", 176, 168], ["mostra", 64, 192], ["mostra", 288, 192], ["caixotes", 44, 240], ["sacos", 302, 240], ["barril", 244, 240], ["barril", 100, 240],
                                  ["lampiao", 100, 34], ["lampiao", 252, 34]]),
    "inn": lambda: sala(24, 13, [["lareira", 208, 80], ["balcao_bar", 88, 144], ["estante_p", 48, 80], ["tonel", 80, 80], ["tonel", 104, 80], ["tonel", 128, 80], ["janela", 160, 42], ["janela", 256, 42],
                                 ["catre", 308, 112], ["catre", 348, 112], ["catre", 384, 112], ["tabique", 280, 128], ["tapete", 208, 96], ["mesa_bar", 80, 224], ["mesa_bar", 192, 192], ["mesa_bar", 336, 224], ["ervas", 92, 24]]
                        + bancos(80, 224) + bancos(192, 192) + bancos(336, 224) + [["barril", 32, 272], ["lampiao", 284, 34], ["caixotes", 372, 272], ["mesinha", 256, 216], ["cadeira_mesa", 283, 218]],
                        spots={"tabua": [[304, 152, "up"]], "vela": [[328, 121, "up", 328, 104]]}),
    "forge": lambda: sala(17, 10, [["fornalha", 72, 80], ["carvao", 128, 80], ["painel_forja", 200, 48], ["bigorna", 80, 144], ["tina", 128, 176],
                                   ["balcao_forja", 240, 144], ["caixotes", 40, 224], ["barril", 272, 80], ["lenha", 252, 224]]),
    "barracks": lambda: sala(22, 11, [["painel_a", 60, 50], ["estandarte", 118, 52], ["painel_b", 176, 50], ["escrivaninha", 112, 128], ["catre", 32, 208], ["catre", 72, 208], ["catre", 112, 208],
                                      ["cela", 316, 144], ["cela_lado", 272, 144], ["catre", 348, 112], ["mesa", 256, 208], ["barril", 248, 80], ["caixotes", 340, 240], ["lampiao", 240, 34]]
                             + bancos(256, 208, (-14, 14)), spots={"cell": [[312, 104, "down"]]}),
    # quarto da família real à direita, com porta para a sala do trono
    "hall": lambda: sala(40, 14, [["vitral", 150, 54], ["estandarte", 114, 50], ["trono", 224, 96], ["estandarte", 334, 50], ["vitral", 298, 54], ["vaso", 176, 288], ["vaso", 272, 288], ["passadeira", 224, 112],
                                  ["coluna", 168, 144], ["coluna", 280, 144], ["coluna", 168, 208], ["coluna", 280, 208], ["mesa_longa", 88, 224], ["lareira", 64, 80],
                                  ["vaso", 188, 80], ["vaso", 260, 80], ["estante_a", 388, 80], ["mesa_mapas", 364, 256], ["tapete", 364, 200], ["batente", 440, 160], ["capacho", 440, 170],
                                  ["vitral", 504, 54], ["vitral", 600, 54], ["estandarte", 552, 50], ["tapete", 552, 176], ["armario", 476, 288], ["vaso", 636, 288], ["armario", 560, 288], ["lampiao", 466, 34], ["lampiao", 646, 34]],
                         {"cama": fila(480, 4), "banco": em_volta(88, 224, (-34, 0, 34)), "oficio": [[40, 288]]},
                         porta=224, casca="nobre", muros=dois(432, 160, 192, 14)),
    # casarão: sala e quarto
    "house": lambda: sala(34, 10, [["lareira", 72, 80], ["estante_p", 128, 80], ["janela", 176, 44], ["ervas", 224, 26], ["mesa_longa", 184, 160], ["barril", 32, 224],
                                   ["lampiao", 320, 34], ["janela", 368, 44], ["lampiao", 416, 34], ["janela", 464, 44], ["lampiao", 512, 34], ["tapete", 416, 160], ["armario", 304, 224], ["armario", 528, 224], ["batente", 264, 144], ["capacho", 264, 154]],
                          {"cama": fila(296, 6), "banco": em_volta(184, 160, (-34, 0, 34)), "oficio": [[216, 224], [64, 176]]},
                          porta=128, muros=dois(256, 144, 176, 10)),
    "farmhouse": lambda: sala(17, 10, [["lareira", 248, 80], ["lampiao", 64, 34], ["janela", 96, 44], ["painel_roca", 150, 50], ["mesa", 232, 176], ["feno", 268, 224], ["sacos", 208, 224], ["barril", 104, 224]],
                              {"cama": fila(40, 4), "banco": em_volta(232, 176), "oficio": [[72, 224], [272, 128]]}),
    "clinic": lambda: sala(20, 11, [["maca", 40, 112], ["biombo", 72, 112], ["maca", 104, 112], ["maca", 40, 208], ["biombo", 72, 208], ["maca", 104, 208], ["lareira", 164, 80], ["ervas", 60, 26], ["janela", 112, 44],
                                    ["estante_f", 236, 80], ["estante_f", 302, 80], ["balcao_clinica", 280, 144], ["mesa_ervas", 264, 208], ["lampiao", 269, 34], ["barril", 324, 240]]),
    "clinic_cottage": lambda: sala(14, 9, [["maca", 36, 112], ["biombo", 64, 112], ["maca", 92, 112], ["janela", 64, 44], ["estante_f", 192, 80], ["balcao_clinica", 184, 144], ["ervas", 108, 26],
                                            ["mesa_ervas", 56, 192], ["barril", 224, 208], ["lampiao", 146, 34]]),
    "church": lambda: sala(24, 15, [["rosacea", 208, 56], ["vitral", 152, 54], ["vitral", 264, 54], ["vitral", 72, 54], ["vitral", 344, 54], ["altar", 208, 128], ["castical", 160, 112], ["castical", 256, 112],
                                    ["estatua", 112, 144], ["estatua", 304, 144], ["passadeira", 208, 136], ["passadeira", 208, 184]]
                           + [["coluna_igreja", x, y] for y in (160, 256) for x in (32, 384)] + [["banco_nave", x, y] for y in (192, 224, 256, 288) for x in (112, 304)], casca="igreja"),
    "shop_cottage": lambda: sala(14, 9, [["estante_a", 56, 80], ["estante_b", 200, 80], ["janela", 128, 44], ["balcao_loja", 128, 144], ["mostra", 56, 192], ["sacos", 200, 208], ["lampiao", 100, 34], ["lampiao", 156, 34]]),
    "inn_cottage": lambda: sala(16, 10, [["balcao_bar", 80, 144], ["estante_p", 40, 80], ["tonel", 72, 80], ["tonel", 96, 80], ["lareira", 152, 80], ["tabique", 196, 128], ["catre", 220, 112], ["catre", 256, 112],
                                         ["mesa_bar", 64, 208], ["mesa_bar", 216, 192], ["ervas", 82, 24], ["barril", 260, 224], ["lampiao", 236, 34], ["mesinha", 144, 144], ["cadeira_mesa", 171, 146]] + bancos(64, 208) + bancos(216, 192),
                                 spots={"tabua": [[238, 148, "up"]], "vela": [[238, 121, "up", 238, 104]]}),
    "forge_cottage": lambda: sala(13, 9, [["fornalha", 56, 80], ["carvao", 112, 80], ["bigorna", 56, 144], ["balcao_forja", 176, 144], ["painel_forja", 180, 48], ["tina", 56, 192], ["caixotes", 196, 208]]),
    "barracks_cottage": lambda: sala(15, 9, [["painel_a", 60, 50], ["estandarte", 122, 52], ["escrivaninha", 80, 128], ["catre", 32, 192], ["catre", 72, 192], ["cela", 208, 144], ["cela_lado", 164, 144], ["catre", 240, 112],
                                             ["barril", 240, 208], ["lampiao", 148, 34]], spots={"cell": [[200, 104, "down"]]}),
}


def confere(nome, sala_, extras):
    """mesma regra do NavService.setup_room: tile livre = centro fora de todo móvel (+5 px);
    todo ponto em tile livre, com os pés fora dos móveis e alcançável da porta"""
    W, H = sala_["size"]
    solidos, pontos = [], [(k, *p[:2]) for k, ps in sala_["spots"].items() for p in ps]
    solidos += [(x, y, x + w, y + h) for x, y, w, h, _ in sala_.get("muros", [])]
    for pid, x, y in sala_["pieces"] + extras:
        m = MOVEIS[pid]
        solidos += [(x + a, y + b, x + a + w, y + b + h) for a, b, w, h in m["solid"]]
        pontos += [(k, x + p[0], y + p[1]) for k, ps in m["spots"].items() for p in ps]
    livre = lambda i, j: LADO <= i * 16 < W - LADO and PAREDE <= j * 16 < H - FRENTE and not any(
        a - 5 < i * 16 + 8 < c + 5 and b - 5 < j * 16 + 8 < d + 5 for a, b, c, d in solidos)
    x0, y0 = sala_["door"][0] + 16, H - FRENTE - 22
    visto, fila = set(), [(x0 // 16, y0 // 16)]
    while fila:
        i, j = fila.pop()
        if (i, j) in visto or not livre(i, j):
            continue
        visto.add((i, j))
        fila += [(i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)]
    ruins = [(k, x, y) for k, x, y in pontos if (int(x // 16), int(y // 16)) not in visto
             or any(a < x + 6 and c > x - 6 and b < y and d > y - 6 for a, b, c, d in solidos)]
    if ruins:
        print("PONTO RUIM", nome, ruins)
    return not ruins


def escreve():
    """furniture.png/json e as salas"""
    ims, vai = [], []
    for pid, m in MOVEIS.items():
        for im in [m["im"]] if m["partes"] is None else [p[0] for p in m["partes"]]:
            vai.append((pid, "peca")), ims.append(im)
        if m["anim"]:
            vai.append((pid, "anim")), ims.append(np.concatenate(m["anim"][0], 1))
    folha, onde = estante(ims, 512)
    Image.fromarray(folha).save(ROOT / "images/pack/furniture.png")
    variantes = []
    for pid, m in MOVEIS.items():
        rs = [r for (p, t), r in zip(vai, onde) if p == pid and t == "peca"]
        v = {"id": pid}
        if m["partes"] is None:
            v |= {"rect": rs[0], "base": list(m["base"])}
        else:
            v["parts"] = [{"rect": r, "origin": [x, y], "sort": [0, s]} for r, (_, x, y, s) in zip(rs, m["partes"])]
        v |= {k: m[k] for k in ("solid", "spots") if m[k]}
        if m["luz"]:
            v["lights"] = m["luz"]
        if m["anim"]:
            r = next(r for (p, t), r in zip(vai, onde) if p == pid and t == "anim")
            v["anim"] = {"rect": [r[0], r[1], r[2] // 6, r[3]], "n": 6, "fps": m["anim"][1], "at": list(m["anim"][2:])}
        variantes.append(v)
    json.dump({"sheet": "furniture.png", "variants": variantes}, open(ROOT / "images/pack/furniture.json", "w"), separators=(",", ":"))
    for nome, f in SALAS.items():
        s = f()
        vagas = s.get("vagas", {})
        cheia = [["cama_casal", *p] for p in vagas.get("cama", [])] + [["oficio_guard", *p] for p in vagas.get("oficio", [])] + [["banco" + p[2], *p[:2]] for p in vagas.get("banco", [])]
        confere(nome, s, cheia)
        json.dump(s, open(ROOT / f"images/interior/room_{nome}.json", "w"), separators=(",", ":"))
    print("móveis", len(MOVEIS), folha.shape[:2], "salas", len(SALAS), "cascas", len(CASCAS))


def main():
    comum()
    cascas()
    moveis()
    escreve()


if __name__ == "__main__":
    main()
