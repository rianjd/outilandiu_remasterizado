#!/usr/bin/env python3
"""Pegada: onde cada peça encosta no chão, medida do DESENHO. Uma regra para todas.

Em cada faixa de PASSO px a peça toca o chão no último pixel cheio (sombra não conta).
Faixa muito acima da mais baixa está no ar (beiral, copa, braço de placa): passa-se
embaixo; dentro do "foot" da folha, vão mais baixo que uma pessoa barra (travessa de
cerca). O "foot" só diz quanto a peça entra no chão; largura e contorno são os pixels.
A borda de trás espelha a da frente (pedra e chafariz são redondos).

Escreve images/pack/pegadas.json: {"folha:peça": {"r": [[x, y, w, h]] em px a partir da
base, "s": linha do y-sort}}. Lido por gen_continent.py (colisão dos chunks e caminhos),
PackSprite.gd (ordem de desenho) e ChoppableTree.gd (tronco). gen_continent.py chama
grava() sozinho; depois de mudar uma folha, rodar ele. Quem confere: tests/colisao_regras.gd.
"""
import glob
import json
import os

import numpy as np
from PIL import Image

PACK = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "images", "pack"))
OUT = os.path.join(PACK, "pegadas.json")
PASSO = 4        # largura da faixa, px
CHEIO = 200      # alfa: abaixo disto é sombra
RASO = 8         # o que sobe menos que isto do pé é chão (tapete, seixo): não barra
NO_AR = 32       # px acima da faixa mais baixa em que nada mais encosta no chão
GENTE = 30       # altura de uma pessoa
PORTA = 14       # meia largura do vão da porta: o degrau é chão (quem entra pisa nele), a casa acaba na base
FINO = 6         # profundidade mínima: a do corpo do jogador
CORPO = (12, 6)  # corpo de quem anda (SpeciesConfig.DEFAULT_FOOTPRINT)
TRONCO = [12, 6]


def raso(v):
    """peça de chão: desenhada embaixo de quem pisa nela, não barra"""
    return bool(v.get("chao")) or v["foot"][0] > 0 and v["rect"][3] < GENTE and v["rect"][3] - v["foot"][1] < RASO


def mede(alfa, base, foot, no_ar=NO_AR, vao=GENTE, porta=None):
    """(retângulos, linha do y-sort) de um recorte; porta = x da porta de uma casa"""
    m, prof = alfa >= CHEIO, max(foot[1], FINO)
    faixas = []
    for x in range(0, m.shape[1], PASSO):
        f = m[:, x:x + PASSO]
        ys = np.nonzero(f.sum(1) * 2 >= f.shape[1])[0]
        if len(ys):
            faixas.append((x - base[0], f.shape[1], int(ys[-1]) + 1 - base[1], int(ys[0]) - base[1]))
    fundo, out = max(q[2] for q in faixas), []
    for x, w, y, alto in faixas:
        if fundo - y > min(max(prof, 8), no_ar):
            if abs(x + w / 2) > foot[0] / 2 or fundo - y > vao:
                continue
            y = fundo
        if porta is not None and abs(x + w / 2 - porta) < PORTA:
            y = min(y, 0)
        topo = min(max(2 * fundo - prof - y, alto), y - FINO)      # nunca acima do telhado: atrás dele é chão livre
        if out and out[-1][0] + out[-1][2] == x and abs(out[-1][1] - topo) < 2 and abs(out[-1][1] + out[-1][3] - y) < 2:
            out[-1][2] += w
        else:
            out.append([int(x), int(topo), int(w), int(y - topo)])
    # quem para atrás fica com o pé no topo do retângulo ou antes; quem para na frente,
    # CORPO px depois do fundo: a linha fica entre os dois, o mais perto da base que der
    atras, frente = max(r[1] for r in out), min(r[1] + r[3] for r in out) + CORPO[1] - 1
    return out, min(max(0, atras), frente)


def retangulos(mask, passo=PASSO):
    """máscara em px -> retângulos cheios de `passo` px"""
    h, w = mask.shape[0] // passo, mask.shape[1] // passo
    c = mask[:h * passo, :w * passo].reshape(h, passo, w, passo).mean((1, 3)) >= .5
    out = []
    for y, x in np.argwhere(c):
        if not c[y, x]:
            continue
        n, k = 1, 1
        while x + n < w and c[y, x + n]:
            n += 1
        while y + k < h and c[y + k, x:x + n].all():
            k += 1
        c[y:y + k, x:x + n] = False
        out.append([int(x) * passo, int(y) * passo, n * passo, k * passo])
    return out


def todas():
    out = {}
    for f in sorted(glob.glob(os.path.join(PACK, "*.json"))):
        j, nome = json.load(open(f)), os.path.basename(f)[:-5]
        if "variants" not in j:
            continue
        a = np.array(Image.open(os.path.join(PACK, j.get("sheet", nome + ".png"))).convert("RGBA"))[..., 3]
        for v in j["variants"]:
            if nome != "trees" and "foot" not in v:      # móvel: a colisão ("solid") é da própria sala
                continue
            x, y, w, h = v["rect"]
            if nome == "trees":
                r, s = mede(a[y:y + h, x:x + w], v["base"], TRONCO, 8, 0)
            elif "parts" in v or raso(v) or not v["foot"][0]:      # muro: por fatia; mato e chão: não barram
                continue
            else:
                r, s = mede(a[y:y + h, x:x + w], v["base"], v["foot"], porta=v["door"][0] if nome.startswith("houses") and "door" in v else None)
            out["%s:%s" % ("tree" if nome == "trees" else nome, v["id"])] = {"r": r, "s": s}
    return out


def grava():
    p = todas()
    with open(OUT, "w") as f:
        f.write("{\n" + ",\n".join('"%s": %s' % (k, json.dumps(v, separators=(",", ":"))) for k, v in p.items()) + "\n}\n")
    return p


if __name__ == "__main__":
    print("%d peças -> %s" % (len(grava()), OUT))
