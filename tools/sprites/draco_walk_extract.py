"""Extrai o ciclo de andar do draco (estágio 1) das folhas do usuário.

Entrada: assets_src/draco_ref/andar_{frente,costas,diag_frente,diag_costas,lado}.*
(6 quadros lado a lado, pixel art ampliada). Saída: assets_src/draco_ref/
w_1_{vista}_{0..5}.png no tamanho do jogo, cores da paleta do estágio 1, todos com
o pé na mesma linha e o tronco na mesma coluna (célula comum por vista).
"""
import glob
import os

import numpy as np
from PIL import Image
from scipy import ndimage as nd

SRC = os.path.join(os.path.dirname(__file__), "..", "..", "assets_src", "draco_ref")
# tamanho do pixel de cada folha (busca de grade + altura igual à das vistas)
SCALE = {"frente": 5.4, "costas": 8.4, "diag_costas": 7.3, "lado": 7.4, "diag_frente": 6.8}


def palette():
    cols = set()
    for f in glob.glob(os.path.join(SRC, "v_1_*.png")):
        a = np.asarray(Image.open(f).convert("RGBA"))
        cols |= {tuple(int(v) for v in c[:3]) for c in a[a[..., 3] > 0]}
    return np.array(sorted(cols), float)


def grid_err(a, p, ox, oy):
    H, W = a.shape[:2]
    e = c = 0
    for y in np.arange(oy, H - p, p):
        for x in np.arange(ox, W - p, p):
            blk = a[int(y) + 1:int(y + p) - 1, int(x) + 1:int(x + p) - 1]
            if blk.size == 0 or blk[..., 3].mean() < 128:
                continue
            e += blk[..., :3].reshape(-1, 3).std(0).sum()
            c += 1
    return e / max(c, 1)


def sample(a, p, ox, oy, pal):
    H, W = a.shape[:2]
    ny, nx = int((H - oy) // p), int((W - ox) // p)
    out = np.zeros((ny, nx, 4), np.uint8)
    q = max(1, int(p * 0.25))
    for j in range(ny):
        for i in range(nx):
            cy, cx = int(oy + (j + 0.5) * p), int(ox + (i + 0.5) * p)
            blk = a[cy - q:cy + q + 1, cx - q:cx + q + 1].reshape(-1, 4)
            if blk[:, 3].mean() < 128:
                continue
            c = np.median(blk[blk[:, 3] >= 128, :3], 0)
            k = ((pal - c) ** 2).sum(1).argmin()
            out[j, i, :3] = pal[k]
            out[j, i, 3] = 255
    return out


def clean(a):
    """Tira cisco solto (< 3 px) e tapa furo interno pequeno (<= 3 px)."""
    lab, n = nd.label(a[..., 3] > 0, structure=np.ones((3, 3)))
    for k in range(1, n + 1):
        if (lab == k).sum() < 3:
            a[lab == k] = 0
    lab, n = nd.label(a[..., 3] == 0)
    edge = set(lab[0]) | set(lab[-1]) | set(lab[:, 0]) | set(lab[:, -1])
    for k in range(1, n + 1):
        if k in edge or (lab == k).sum() > 3:
            continue
        for y, x in zip(*np.nonzero(lab == k)):
            nb = [tuple(a[yy, xx]) for yy in (y - 1, y, y + 1) for xx in (x - 1, x, x + 1)
                  if a[yy, xx, 3] > 0]
            if nb:
                a[y, x] = max(set(nb), key=nb.count)
    return a


def frames_of(path):
    a = np.asarray(Image.open(path).convert("RGBA")).astype(float)
    cols = (a[..., 3] > 128).any(0)
    lab, _ = nd.label(cols)
    sl = [s[0] for s in nd.find_objects(lab) if s[0].stop - s[0].start > 20]
    return a, sl


def extract(view, pal):
    path = glob.glob(os.path.join(SRC, f"andar_{view}.*"))[0]
    a, sl = frames_of(path)
    p = SCALE[view]
    rows = np.nonzero((a[..., 3] > 128).any(1))[0]
    y0 = max(0, rows.min() - 4)
    base = rows.max()                                # chão comum da folha
    outs = []
    for s in sl:
        crop = a[y0:base + 6, max(0, s.start - 4):s.stop + 4]
        best = min((grid_err(crop, p, ox, oy), ox, oy)
                   for ox in np.arange(0, p, p / 6) for oy in np.arange(0, p, p / 6))
        img = clean(sample(crop, p, best[1], best[2], pal))
        m = img[..., 3] > 0
        ys = np.nonzero(m.any(1))[0]
        # deslocamento do pé em relação ao chão da folha (pulo do passo)
        foot_src = np.nonzero((crop[..., 3] > 128).any(1))[0].max() + y0
        lift = int(round((base - foot_src) / p))
        # coluna do tronco: média das colunas na faixa do meio do corpo
        mid = m[ys.min() + (ys.max() - ys.min()) // 2: ys.max() - 3]
        cx = int(round(np.nonzero(mid)[1].mean()))
        outs.append((img, ys.max(), lift, cx))
    W = max(max(cx, o[0].shape[1] - cx) for o in outs for cx in [o[3]]) * 2 + 4
    Ht = max(o[1] for o in outs) + 2
    for i, (img, foot, lift, cx) in enumerate(outs):
        cell = np.zeros((Ht + 1, W, 4), np.uint8)
        dy = Ht - lift - foot
        dx = W // 2 - cx
        img = img[:foot + 1]
        h, w = img.shape[:2]
        cell[dy:dy + h, dx:dx + w] = img
        Image.fromarray(cell).save(os.path.join(SRC, f"w_1_{view}_{i}.png"))
    return len(outs)


if __name__ == "__main__":
    pal = palette()
    for v in SCALE:
        print(v, extract(v, pal))
