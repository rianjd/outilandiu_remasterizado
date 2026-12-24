"""Grava em cada images/sprites/<corpo>.json o olho fechado: "lids": [[x, y, cor], ...],
os pixels que cobrem o olho aberto no 1º quadro de idle_down (x/y a partir do pé).
O olho é achado na própria folha: duas colunas iguais de 2 px, na mesma linha, com a
pele dos dois lados. A pálpebra é a pele vizinha, com um traço da sombra dessa pele.
Não toca nas folhas. Corpo sem olho legível fica sem "lids" (dorme só de frente).
Uso: .venv/bin/python tools/sprites/eye_anchors.py"""
import glob
import json
import os

import numpy as np
from PIL import Image

DIR = os.path.join(os.path.dirname(__file__), "..", "..", "images", "sprites")
ESPECIES = json.load(open(os.path.join(DIR, "..", "..", "data", "world", "especies.json"), encoding="utf-8"))["especies"]
LUZ = np.array([.299, .587, .114])


def olhos(q, claros=()):
    """(linha de baixo, coluna esquerda, coluna direita, pele) do par mais afastado do topo; `claros`: cores de olho mais claras que a pele"""
    h, w = q.shape[:2]
    ig = lambda a, b: (q[a] == q[b]).all()
    for y in range(h - 1, 3, -1):
        for a in range(2, w - 6):
            for b in range(a + 4, min(a + 11, w - 2)):
                pele = q[y, a - 1]
                if pele[3] == 255 and all(ig((y, a - 1), p) for p in ((y, a + 1), (y, b - 1), (y, b + 1), (y - 1, a + 1), (y - 1, b - 1))) \
                        and ig((y, a), (y, b)) and ig((y - 1, a), (y - 1, b)) and not ig((y - 1, a), (y, a)) \
                        and all(q[p][:3] @ LUZ < pele[:3] @ LUZ - 12 or q[p][0] > pele[0] or tuple(q[p][:3]) in claros for p in ((y, a), (y - 1, a))):
                    return y, a, b, pele


def palpebras(m, im):
    (w, h), (ax, ay), alto = m["cell"], m["anchor"], m["body_height"]
    y0, x0 = m["anims"]["idle_down"]["row"] * h + ay - alto - 1, ax - 12
    q = im[y0:y0 + int(alto * .75), x0:x0 + 24].astype(int)
    do_olho = ESPECIES.get(m.get("species"), {}).get("varia", {}).get("olhos", {})      # uma cor por elemento (draco)
    achou = olhos(q, {tuple(bytes.fromhex(c)) for r in do_olho["de"] for c in r} if do_olho.get("estagios") else ())
    if not achou:
        return []
    y, a, b, pele = achou
    rosto = q[:y + 3, a - 2:b + 3]
    cores = [c for c in np.unique(rosto[rosto[..., 3] == 255][:, :3], axis=0)
             if .6 < (c @ LUZ) / (pele[:3] @ LUZ) < .9 and np.abs(c / c.sum() - pele[:3] / pele[:3].sum()).max() < .06]
    sombra = min(cores, key=lambda c: c @ LUZ, default=pele[:3] * .78)
    cor = lambda c: "%02x%02x%02x" % tuple(int(v) for v in c[:3])
    traco = q[y, a, :3]                                              # cor do olho: o cílio usa a mesma
    px = {}
    for x, fora in ((a, -1), (b, 1)):
        px[x, y] = pele
        if (q[y - 2, [x - 1, x + 1]] == pele).all():                 # olho de 3 linhas
            px[x, y - 2] = pele
        for c in ((x + fora, y - 1), (x + fora, y - 2)):
            if (q[c[1], c[0], :3] == traco).all():
                px[c] = pele
        for d in (-1, 0, 1):
            px[x + d, y - 1] = sombra
    return [[x + x0 - ax, y - alto - 1, cor(c)] for (x, y), c in sorted(px.items())]


def pela_cor(m, im):
    """Rosto de mais de uma cor (máscara, focinho): o olho é achado pela cor dele em
    especies.json ([olho, brilho]); fecha com a cor de cima e um traço da sombra da pele"""
    varia = ESPECIES.get(m.get("species"), {}).get("varia", {})
    (w, h), (ax, ay) = m["cell"], m["anchor"]
    y0 = m["anims"]["idle_down"]["row"] * h
    q = im[y0:y0 + h, :w]
    hexa = np.array([["%02x%02x%02x" % tuple(c[:3]) for c in linha] for linha in q])
    peles, olhos = [[r for r in varia.get(t, {}).get("de", []) if len(r) > 1] for t in ("pele", "olhos")]
    if not peles or not olhos:
        return []
    pele = peles[0]
    if any("corpo" in t for t in varia.values()):       # animal do ferano: o olho e a pele que esta folha tem
        pele = max(peles, key=lambda r: (hexa == r[0]).sum())
    else:
        olhos = olhos[:1]
    px = {}
    for rampa in olhos:
        for y, x in zip(*np.where(hexa == rampa[0])):
            if hexa[y - 1, x] == rampa[1] and not px.get((x, y)):
                px[x, y - 1] = hexa[y - 2, x]
                px[x, y] = px[x + (1 if x > ax else -1), y] = pele[1]
    return [[int(x) - ax, int(y) - ay, str(c)] for (x, y), c in sorted(px.items())]


def inteiro(m, im):
    """A folha com a 1ª opção da peça da espécie por cima (estilos_grava.py), como o jogo mostra"""
    x0, y0 = m["anchor"]
    for t, v in ESPECIES.get(m.get("species"), {}).get("varia", {}).items():
        pose = "_" + m["hold"] if "hold" in m else ""
        p = os.path.join(DIR, "equip", "%s_%s_%s" % (t, m["id"].removesuffix(pose), v["opcoes"][0][0])) if "peca" in v else ""
        p += pose if os.path.exists(p + pose + ".json") else ""
        if os.path.exists(p + ".json"):
            c = json.load(open(p + ".json"))
            (w, h), (ax, ay), a = c["cell"], c["anchor"], c["anims"].get("idle_down")
            if a:
                x, y = a["cells"][0] % c["cols"] * w, a["cells"][0] // c["cols"] * h
                peca = Image.open(p + ".png").convert("RGBA").crop((x, y, x + w, y + h))
                im.alpha_composite(peca, (x0 - ax, m["anims"]["idle_down"]["row"] * m["cell"][1] + y0 - ay))
    return np.array(im)


def main():
    com, sem = 0, []
    for f in sorted(glob.glob(os.path.join(DIR, "*.json"))):
        m = json.load(open(f))
        if m.get("kind", "body") != "body" or "body_height" not in m or "idle_down" not in m.get("anims", {}) or m.get("res", 1) != 1:
            continue
        im = inteiro(m, Image.open(f[:-5] + ".png").convert("RGBA"))
        l = palpebras(m, im) or pela_cor(m, im)
        com, sem = com + bool(l), sem + ([] if l else [m["id"]])
        if l != m.get("lids", []):
            m["lids"] = l
            json.dump(m, open(f, "w"), indent=1)
    print("com olho fechado:", com, "sem:", sem)


if __name__ == "__main__":
    main()
