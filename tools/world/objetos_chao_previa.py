#!/usr/bin/env python3
"""Prévia antes/depois de objetos_chao.py: as capturas do próprio jogo (previas/cova, niveis, mina_eter) como fundo.
Uso: cd tools/world && ../../.venv/bin/python objetos_chao.py <pasta previas/>"""
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import objetos_chao as O

ICONE = os.path.join(O.ROOT, "images/items/icons")
W, H, Z, G = 130, 84, 4, 1.6


def nativo(f, esc, ox, oy):
    """captura ampliada pela câmera -> 1 px por px do mundo"""
    a = np.array(Image.open(f).convert("RGB"))
    ix = np.floor(np.arange((a.shape[1] - ox - 1) / esc) * esc + ox + esc / 2).astype(int)
    iy = np.floor(np.arange((a.shape[0] - oy - 1) / esc) * esc + oy + esc / 2).astype(int)
    return a[iy[iy < a.shape[0]]][:, ix[ix < a.shape[1]]]


def mostra(chao, luz, coisas, z, antes):
    """coisas = [ícone de hoje, peça nova, x, y]; o ícone entra a 0,5 px do mundo, como o jogo faz"""
    h, w = chao.shape[:2]
    im = Image.fromarray(chao).resize((round(w * z), round(h * z)), Image.NEAREST)
    for ic, peca, x, y in coisas:
        nome, k = (os.path.join(ICONE, ic + ".png") if ic else None, None) if antes else (os.path.join(O.SAIDA, peca + ".png") if peca else None, 1)
        if not nome:
            continue
        s = np.array(Image.open(nome).convert("RGBA"))
        k = k or 16 / s.shape[1]
        s[..., :3] = np.clip(s[..., :3] * luz[min(y, h - 1), min(x, w - 1)], 0, 255)
        g = Image.fromarray(s).resize((max(1, round(s.shape[1] * k * z)), max(1, round(s.shape[0] * k * z))), Image.NEAREST)
        base = y + 4 if antes else y + O.SOBRA
        im.paste(g, (round((x - s.shape[1] * k / 2) * z), round(base * z) - g.height), g)
    return im


def assoalho(n):
    """acha a fase do chão de Ravendell na captura e devolve (chão limpo do tamanho dela, luz, y da fiada)"""
    c = json.load(open(os.path.join(O.ROOT, "images/interior/cascas.json")))["ravendell"]["chao"]
    t = np.array(Image.open(os.path.join(O.ROOT, "images/interior/cascas.png")).convert("RGB").crop((c[0], c[1], c[0] + c[2], c[1] + c[3]))).astype(float)
    x0, y0, w, h = 330, 285, 45, 24                                       # pedaço sem móvel
    p = n[y0:y0 + h, x0:x0 + w].astype(float)
    luz = np.median(p, (0, 1)) / np.median(t, (0, 1))
    tt = np.tile(t, (3, 3, 1)) * luz
    _, fy, fx = min((np.abs(tt[a:a + h, b:b + w] - p).mean(), a, b) for a in range(c[3]) for b in range(c[2]))
    yy, xx = np.mgrid[:n.shape[0], :n.shape[1]]
    print("assoalho: erro %.1f, luz %s, fase %d,%d" % (_, luz.round(2), fx, fy))
    return np.clip(t[(yy - y0 + fy) % c[3], (xx - x0 + fx) % c[2]] * luz, 0, 255).astype(np.uint8), luz, (y0 - fy) % 8


def main(prev):
    um = np.ones((H, W, 3))
    q = nativo(prev + "/cova/quarto.png", 1.6, .7 + 150 % 1.6 - 1.6, .7 + 350 % 1.6 - 1.6)
    limpo, luz, fase = assoalho(q)
    q[205:226, 362:392] = np.where((np.abs(q[205:226, 362:392].astype(int) - limpo[205:226, 362:392]).sum(-1) > 12)[..., None], limpo[205:226, 362:392], q[205:226, 362:392])
    cx, cy = 312, 180
    y8 = 24 + (fase - cy) % 8                                            # base da fiada
    y8 += 8 * ((221 - cy - y8) // 8)
    quarto = q[cy:cy + H, cx:cx + W]
    m = nativo(prev + "/mina_eter/jogo/1_laje_aberta.png", 1.6, 1.5 + 60 % 1.6 - 1.6, 1.5 + 100 % 1.6 - 1.6)[78:78 + H, 78:78 + W]
    b = np.array(Image.fromarray(m).resize((13, 8), Image.BOX).resize((W, H), Image.BICUBIC)).astype(float)
    lm = np.clip(b / np.array([92, 80, 78.]), 0, 1.1)
    r = nativo(prev + "/cova/no_jogo.png", 1.645, .7 + 300 % 1.645 - 1.645, .7 + 400 % 1.645 - 1.645)[262:262 + H, 238:238 + W]
    v = nativo(prev + "/niveis/niveis.png", 1.645, .2 + 100 % 1.645 - 1.645, 1.3 + 350 % 1.645 - 1.645)[262:262 + H, 95:95 + W]
    cenas = [("Assoalho da estalagem: tábua solta com a carta, caderno, folha amassada", quarto, um * luz,
              [("papel", "tabua_solta_ravendell", 60, y8 + 2), ("livro", "caderno", 28, 58), ("papel", "folha_amassada", 100, 30)]),
             ("Mina, luz da tocha: bilhete e caderno", m, lm, [("papel", "folha", 88, 44), ("livro", "caderno_coberto", 48, 38)]),
             ("Ravendell: folha no mato, trouxa, couro e osso caídos", r, um,
              [("papel", "folha_coberta", 28, 30), ("trouxa", "trouxa", 58, 58), ("couro", "itens/couro", 88, 34), ("osso", "itens/osso", 104, 62)]),
             ("Grama clara: carta, carne, couro, tora e osso caídos", v, um,
              [("carta", "carta", 22, 24), ("carne_crua", "itens/carne_crua", 52, 40), ("couro", "itens/couro", 80, 26), ("tora", "itens/tora", 106, 44), ("osso", "itens/osso", 76, 64)])]
    gw = round(W * G)
    T = Image.new("RGB", (W * Z * 2 + gw + 40, (H * Z + 30) * 4 + 210), (24, 22, 28))
    d = ImageDraw.Draw(T)
    d.font = ImageFont.truetype("DejaVuSans.ttf", 12)
    for k, (nome, chao, lz, coisas) in enumerate(cenas):
        y = k * (H * Z + 30) + 22
        d.text((10, y - 18), "ANTES   " + nome, fill=(230, 214, 170))
        d.text((W * Z + 20, y - 18), "DEPOIS", fill=(230, 214, 170))
        d.text((W * Z * 2 + 30, y - 18), "tamanho no jogo: antes / depois", fill=(230, 214, 170))
        for a in (0, 1):
            T.paste(mostra(chao, lz, coisas, Z, not a), (10 + a * (W * Z + 10), y))
            T.paste(mostra(chao, lz, coisas, G, not a), (W * Z * 2 + 30, y + a * (round(H * G) + 10)))
    y = 4 * (H * Z + 30) + 22                                             # todas as peças no assoalho
    d.text((10, y - 18), "Todas as peças novas; tábua solta e, depois de lida, baixada; os quadros do brilho raro", fill=(230, 214, 170))
    faixa = np.tile(limpo[y8 + cy:y8 + cy + 44, 0:320], (1, 1, 1))
    ids = ["folha", "folha_dobrada", "folha_amassada", "folha_coberta", "carta", "caderno", "caderno_aberto", "caderno_coberto", "trouxa", "caneca"]
    f = mostra(faixa, np.ones((44, 320, 3)) * luz, [(None, i, 14 + n * 20, 14 if n % 2 else 13) for n, i in enumerate(ids)]
               + [(None, "tabua_solta_ravendell", 235, 18), (None, "tabua_baixada_ravendell", 290, 18), (None, "brilho", 30, 34)], Z, False)
    T.paste(f.crop((0, 0, T.width - 20, 176)), (10, y))
    os.makedirs(prev + "/objetos_chao", exist_ok=True)
    T.save(prev + "/objetos_chao/antes_depois.png")
