#!/usr/bin/env python3
"""Grava o corte e a queda das árvores (queda_arvore.py) para o jogo (scenes/world/ChoppableTree.gd):
- images/pack/trees_corte.png/.json: de cada variante, o toco e o talho das duas primeiras machadadas, para os dois lados;
- images/pack/queda/<variante>.png/.json: os quadros da queda para a direita ("1") e para a esquerda ("-1").
Quadro da queda = [segundos, marca, quanto já deitou (0 a 1), pedaço]. Pedaço = [x, y, largura, altura, pé x, pé y]: onde está na folha e onde fica o pé da árvore nele.
Uso: python tools/world/queda_grava.py [variante ...]   (sem nada: todas)"""
import json
import math
import os
import sys
from multiprocessing import Pool

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sprites")]
import numpy as np  # noqa: E402
import queda_arvore as Q  # noqa: E402
from estilos_grava import _png  # noqa: E402

PACK = os.path.join(Q.ROOT, "images", "pack")
FPS = 25
CAI, DEITA, FICA, SOME = 9, 5, 0.45, 4         # quadros da queda, do baque, s deitado, quadros sumindo


def escolhe(c, lado):
    """[(estado, marca, segundos)]: do roteiro inteiro, os quadros que contam (na queda, em passos iguais de ângulo)."""
    r = Q.roteiro(c, lado, FPS)
    ini = int(0.34 * FPS)
    n = max(6, int(Q.FAMILIAS[c["fam"]]["dura"] * FPS))
    m = int(0.52 * FPS)
    angs = [q[0]["ang"] for q in r[ini:ini + n]]
    alvos = np.linspace(angs[0], angs[-1], CAI)
    cai = sorted({ini + min(range(n), key=lambda i: abs(angs[i] - a)) for a in alvos})
    quais = [0, ini // 2, ini - 2, *cai, *sorted({ini + n + round(k * (m - 1) / (DEITA - 1)) for k in range(DEITA)})]
    out = []
    for i, k in enumerate(quais):
        ate = quais[i + 1] if i + 1 < len(quais) else ini + n + m
        out.append((r[k][0], "bate" if k == ini + n else "estala" if k == 0 else "", (ate - k) / FPS))
    para = r[ini + n + m][0]
    out.append((para, "", FICA))
    return out + [(dict(para, some=min(1.0, (k + 1) / (SOME + 1))), "some" if k == 0 else "", 0.1) for k in range(SOME)]


def apara(im, pe):
    ys, xs = np.nonzero(im[..., 3])
    if not len(xs):
        return np.zeros((1, 1, 4), np.uint8), (0, 0)
    return im[ys.min():ys.max() + 1, xs.min():xs.max() + 1], (int(pe[0] - xs.min()), int(pe[1] - ys.min()))


def empilha(pecas, larg):
    """Prateleiras, das altas para as baixas: (folha, [x, y, w, h, pé x, pé y] de cada uma)."""
    onde, x, y, alto = [None] * len(pecas), 0, 0, 0
    for i in sorted(range(len(pecas)), key=lambda i: -pecas[i][0].shape[0]):
        h, w = pecas[i][0].shape[:2]
        if x + w > larg:
            x, y, alto = 0, y + alto, 0
        onde[i] = [x, y, w, h, *pecas[i][1]]
        x, alto = x + w, max(alto, h)
    out = np.zeros((y + alto, larg, 4), np.uint8)
    for (im, _), (x, y, w, h, *_) in zip(pecas, onde):
        out[y:y + h, x:x + w] = im
    return out, onde


def uma(vid):
    c = Q.corte(vid)
    peq, nomes = [], []
    for lado in (1, -1):
        peq.append(apara(*Q.toco(c, lado)))
        nomes.append(("toco", lado))
        em_pe = Q.recorte(c["v"]["rect"])
        for n in (1, 2):
            a, base = Q.talho(c, lado, n)
            a[(a == em_pe).all(-1)] = 0
            peq.append(apara(a, base))
            nomes.append(("talho", lado))
    pecas, linhas = [], {}
    for lado in (1, -1):
        linhas[str(lado)] = l = []
        for est, marca, s in escolhe(c, lado):
            im, pe, pts = Q.quadro(c, lado=lado, **est)
            if lado < 0:
                im, pe = im[:, ::-1], (im.shape[1] - pe[0], pe[1])
            pecas.append(apara(im, pe))
            fim = Q.solo(c, lado)
            l.append([round(s, 3), marca, round(min(1.0, max(0.0, (est["ang"] - 58) / (fim - 58))), 2)])
            if marca == "bate":                                 # o meio da copa deitada: de onde sobe a poeira
                xs = np.nonzero(im[..., 3])[1]
                meio = int((np.percentile(xs, 60 if lado > 0 else 40)) - pe[0])
        linhas["meio" + str(lado)] = meio
    area = sum(p[0].shape[0] * p[0].shape[1] for p in pecas)
    folha, onde = empilha(pecas, max(max(p[0].shape[1] for p in pecas), int(math.sqrt(area) * 1.08)))
    k = 0
    for lado in ("1", "-1"):
        for q in linhas[lado]:
            q.append(onde[k])
            k += 1
    p = os.path.join(PACK, "queda", vid)
    _png(folha, p + ".png")
    with open(p + ".json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(linhas, f, separators=(",", ":"))
    fixo = Q.para_onde(c, 1) if Q.para_onde(c, 1) == Q.para_onde(c, -1) else 0
    return vid, peq, nomes, fixo, c["fam"], int(c["base"][1] - c["y"]), os.path.getsize(p + ".png"), folha.shape


if __name__ == "__main__":
    os.makedirs(os.path.join(PACK, "queda"), exist_ok=True)
    quais = sys.argv[1:] or list(Q.VARS)
    with Pool(int(os.environ.get("PROCESSOS", 4))) as piscina:
        feitas = piscina.map(uma, quais, 1)
    print(len(feitas), "árvores,", round(sum(f[6] for f in feitas) / 1048576, 1), "MB; maior folha", max((f[7] for f in feitas), key=lambda s: s[0] * s[1]))
    if not sys.argv[1:]:
        folha, onde = empilha([p for f in feitas for p in f[1]], 1024)
        _png(folha, os.path.join(PACK, "trees_corte.png"))
        k, dados = 0, {}
        for vid, peq, nomes, fixo, fam, alt, *_ in feitas:
            d = dados[vid] = {"familia": fam, "alto": alt, "cai": fixo, "toco": {}, "talho": {"1": [], "-1": []}}
            for tipo, lado in nomes:
                if tipo == "toco":
                    d["toco"][str(lado)] = onde[k]
                else:
                    d["talho"][str(lado)].append(onde[k])
                k += 1
        with open(os.path.join(PACK, "trees_corte.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(dados, f, ensure_ascii=False, separators=(",", ":"))
        print("trees_corte", folha.shape)
