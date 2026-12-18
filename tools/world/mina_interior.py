#!/usr/bin/env python3
"""Interior da mina velha (missão sombras_mina): corredores longos, escuro e molhado.

Nada desenhado do zero:
  - rocha das paredes: bloco de pedras do images/pack/Wall.png, com o mesmo
    recolor cinza da mina de fora (tools/world/mina_site.py), escurecido
  - chão: manchas do images/pack/Grass.png remapeadas para os roxos escuros do
    buraco do arco do Wall.png; as manchas viram poças (borda de cima com brilho)
  - pedrinhas soltas: images/pack/Props.png, recolor cinza

Saídas:
  images/interior/mina_interior.json   grade (0 rocha, 1 chão), CELL, entrada e pontos
  images/interior/mina_interior.png    só com --write (prévia vai para --out)

Uso: python3 tools/world/mina_interior.py [--write] [--out prévia.png]
"""
import json
import os
import random
import sys
from collections import deque

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mina_site import W as WALL, PR, recolor, nofringe  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "images", "interior")
CELL = 32
GW, GH = 64, 48
SEED = 11

DARK = [(46, 34, 47), (62, 53, 70), (98, 85, 101)]     # buraco do arco (Wall.png)


# ─── grade ───────────────────────────────────────────────────────────────────
def carve_layout():
    r = random.Random(SEED)
    g = np.zeros((GH, GW), np.uint8)
    ex = GW // 2 - 1

    def cut(x, y):
        if 2 <= x < GW - 4 and 2 <= y < GH - 3:
            g[y:y + 3, x:x + 3] = 1
            return True
        return False

    for y in range(GH - 9, GH):              # boca: sobe da borda de baixo
        g[y, ex:ex + 3] = 1
    dirs = [(0, -1), (1, 0), (0, 1), (-1, 0)]
    agents = [(ex, GH - 8, 0, 0)]
    segs = 0
    while agents and segs < 80:
        x, y, d, depth = agents.pop(0)
        for _ in range(r.randint(2, 4)):
            n = r.randint(7, 16)
            dx, dy = dirs[d]
            for _ in range(n):
                if not cut(x + dx, y + dy):
                    break
                x, y = x + dx, y + dy
            segs += 1
            if depth < 4 and r.random() < 0.7:
                agents.append((x, y, (d + r.choice([1, 3])) % 4, depth + 1))
            d = (d + r.choice([1, 3, 1, 3, 0])) % 4
            if d == 2 and y > GH - 12:       # não volta para a boca
                d = 0
    return g, (ex, GH - 1)


def bfs(g, start):
    dist = np.full(g.shape, -1, int)
    q = deque([start])
    dist[start[1], start[0]] = 0
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < GW and 0 <= ny < GH and g[ny, nx] and dist[ny, nx] < 0:
                dist[ny, nx] = dist[y, x] + 1
                q.append((nx, ny))
    return dist


def chamber(g, cx, cy, rw, rh):
    for y in range(max(2, cy - rh), min(GH - 2, cy + rh + 1)):
        for x in range(max(2, cx - rw), min(GW - 2, cx + rw + 1)):
            g[y, x] = 1


def layout():
    g, mouth = carve_layout()
    dist = bfs(g, mouth)
    far = np.unravel_index(dist.argmax(), dist.shape)
    fundo = (int(far[1]), int(far[0]))
    chamber(g, fundo[0], fundo[1], 3, 2)
    # caixas: ponta sem saída no meio do caminho (ou a célula a ~45% da distância)
    dead = []
    for y in range(GH):
        for x in range(GW):
            if g[y, x] and dist[y, x] > 0:
                nb = sum(g[y + dy, x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                         if 0 <= x + dx < GW and 0 <= y + dy < GH)
                if nb <= 2 and abs(x - fundo[0]) + abs(y - fundo[1]) > 14:
                    dead.append((abs(dist[y, x] - dist.max() * 0.45), x, y))
    if not dead:                             # sem ponta: célula no meio do caminho
        dead = [(abs(dist[y, x] - dist.max() * 0.45), x, y) for y in range(GH) for x in range(GW)
                if g[y, x] and abs(x - fundo[0]) + abs(y - fundo[1]) > 14]
    dead.sort()
    caixas = (dead[0][1], dead[0][2])
    chamber(g, caixas[0], caixas[1], 2, 1)
    dist = bfs(g, mouth)
    return g, mouth, caixas, fundo, dist


# ─── arte ────────────────────────────────────────────────────────────────────
def rock_tex():
    from scipy import ndimage as nd
    a = np.array(recolor(WALL.crop((1126, 205, 1370, 312)))).astype(float)
    hole = a[..., 3] == 0                    # frestas entre pedras: cor da pedra vizinha, mais escura
    idx = nd.distance_transform_edt(hole, return_distances=False, return_indices=True)
    a[hole, :3] = a[idx[0], idx[1], :3][hole] * 0.55
    a[..., 3] = 255
    return a


def floor_tex(rock):
    """Chão = a própria rocha bem escura (pedra gasta); poças = manchas do Grass."""
    from scipy import ndimage as nd
    G = Image.open(os.path.join(ROOT, "images/pack/Grass.png")).convert("RGBA")
    a = np.array(G.crop((32, 0, 448, 64)))
    lum = a[..., :3].astype(int).sum(-1)
    wet = nd.gaussian_filter((lum < 390).astype(float), 2.0) > 0.8    # poça pequena e redonda
    wet[:, ::2] &= True
    h, w = wet.shape
    ys, xs = np.mgrid[0:h, 0:w]
    rh, rw = rock.shape[:2]
    base = np.array(DARK[1], float) * 0.55 + np.array((70, 66, 62), float) * 0.45
    o = base * 0.85 + rock[ys % rh, xs % rw, :3] * 0.4 * 0.15     # pedra gasta, pouco contraste
    o[wet] = DARK[0]
    edge = wet & ~np.roll(wet, 1, 0)         # borda de cima da poça: brilho
    o[edge] = DARK[2]
    o[wet & ~edge & ~np.roll(wet, 2, 0)] = DARK[1]
    dry = rock[ys % rh, xs % rw, :3] * 0.0 + base * 0.85 + rock[ys % rh, xs % rw, :3] * 0.06
    return o, dry, wet


def render(g, caixas, fundo):
    H, Wd = GH * CELL, GW * CELL
    img = np.zeros((H, Wd, 3), float)
    rt = rock_tex()
    wet, dry, wmask = floor_tex(rt)
    fh, fw = wet.shape[:2]
    rh, rw = rt.shape[:2]
    ys, xs = np.mgrid[0:H, 0:Wd]
    floor = np.kron(g, np.ones((CELL, CELL), np.uint8)).astype(bool)
    # cada bloco de 64 px pega um pedaço sorteado do chão; só ~1/3 tem poça
    by, bx = ys // 64, xs // 64
    hsh = (bx * 73856093) ^ (by * 19349663) ^ SEED
    fx = (xs % 64 + hsh % fw) % fw
    fy = ys % fh
    img[:] = dry[fy, fx]                     # chão em tudo; rocha cobre
    # poças: manchas inteiras do Grass carimbadas soltas no chão
    from scipy import ndimage as nd
    wm = wmask                               # a poça é a máscara, não a diferença de cor
    pl, pn = nd.label(wm)
    H0, W0 = wm.shape                      # só mancha inteira: a que encosta na borda da textura sai cortada (quadrada)
    stamps = [sl for sl in nd.find_objects(pl) if (pl[sl] > 0).sum() > 40
              and sl[0].start > 0 and sl[1].start > 0 and sl[0].stop < H0 and sl[1].stop < W0]
    rp = random.Random(SEED)
    cells = [(x, y) for y in range(GH) for x in range(GW) if g[y, x]]
    for x, y in rp.sample(cells, len(cells) // 14):
        sl = stamps[rp.randrange(len(stamps))]
        k = pl[sl] == pl[sl][pl[sl] > 0][0]
        tex = wet[sl]
        if rp.random() < 0.5:                 # espelhada ao acaso: as poças não se repetem iguais
            k, tex = k[:, ::-1], tex[:, ::-1]
        h, w = k.shape
        px, py = x * CELL + rp.randint(0, 8), y * CELL + rp.randint(0, 8)
        sub_ok = floor[py:py + h, px:px + w]
        if sub_ok.shape != k.shape or not sub_ok[k].all():
            continue
        img[py:py + h, px:px + w][k] = tex[k]
    from scipy import ndimage as nd
    cell_rock = ~floor
    # pedras inteiras do bloco: rótulos na textura já repetida, então a pedra que
    # cruza a emenda continua uma pedra só (não sai cortada)
    rgb = rt[ys % rh, xs % rw, :3].copy()
    lum = rgb.sum(-1)
    labf, _ = nd.label(lum >= lum.mean() * 1.02)
    ids = np.unique(labf[labf > 0])
    cy = np.asarray(nd.mean(ys, labf, ids))
    cx = np.asarray(nd.mean(xs, labf, ids))
    # como o monte de fora: a pedra é da parede se o centro cai em célula de rocha
    keep = g[np.clip((cy // CELL).astype(int), 0, GH - 1), np.clip((cx // CELL).astype(int), 0, GW - 1)] == 0
    # trilha livre no meio: pedra que encosta nela sai inteira (sem corte reto)
    trail = nd.binary_erosion(~cell_rock, iterations=30)
    hit = np.unique(labf[trail & (labf > 0)])
    keep &= ~np.isin(ids, hit)
    lut = np.zeros(labf.max() + 1, bool)
    lut[ids[keep]] = True
    stones = lut[labf]
    d_in = nd.distance_transform_edt(cell_rock)
    # fresta (fora de pedra) só vira parede entre pedras da parede ou no miolo
    gaps = (labf == 0) & (nd.binary_closing(stones, iterations=3) | (cell_rock & (d_in > 30)))
    rock = nd.binary_fill_holes((stones | gaps) & ~trail)   # sem furo de chão dentro da parede
    floor = ~rock
    d = nd.distance_transform_edt(rock)
    k = np.clip(1.15 - d / 140.0, 0.32, 1.0)            # borda na cor do monte de fora; miolo escurece
    img[rock] = rgb[rock] * k[rock][:, None]
    # pedrinhas soltas do Props.png, inteiras (só tira a grama), poucas e pequenas
    from mina_site import tree_shadow
    pa = np.array(PR.crop((0, 448, 224, 512)))
    grass = (pa[..., 1].astype(int) > pa[..., 0].astype(int) + 8) & (pa[..., 1] > pa[..., 2])
    pa[grass] = 0
    pl, _ = nd.label(pa[..., 3] > 0)
    pool = []
    for sl in nd.find_objects(pl):
        sub = pa[sl].copy()
        n = (sub[..., 3] > 0).sum()
        if 25 <= n <= 220 and sub.shape[1] <= 20:
            pool.append(recolor(Image.fromarray(sub)))
    d_wall = nd.distance_transform_edt(~rock)
    pil = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")
    rp = np.random.default_rng(SEED + 1)
    fy, fx = np.nonzero(floor & ~trail & (d_wall > 2) & (d_wall < 26))
    placed, stamps = [], []
    for j in rp.permutation(len(fy))[:3000]:
        y, x = fy[j], fx[j]
        if rp.random() > np.exp(-d_wall[y, x] / 7.0):
            continue
        if any((y - py) ** 2 + (x - px) ** 2 < 30 ** 2 for py, px in placed):
            continue
        im = pool[rp.integers(len(pool))]
        ia = np.array(im).astype(float)
        im = Image.fromarray(ia.astype(np.uint8))
        qx, qy = int(x - im.width / 2), int(y - im.height * 0.7)
        stamps.append((im, qx, qy))
        if im.width >= 12:                                  # colisão só nas maiores
            rock[max(0, qy + im.height // 2):max(0, qy + im.height), max(0, qx + 2):max(0, qx + im.width - 2)] = True
        placed.append((y, x))
        if len(placed) > 260:
            break
    # sombra única para toda pedra (parede e pedrinha): a silhueta caída 4 px
    # para baixo, da cor do chão
    solid_px = rock.copy()
    for im, qx, qy in stamps:
        a = np.array(im)[..., 3] > 0
        sub = solid_px[qy:qy + a.shape[0], qx:qx + a.shape[1]]
        sub |= a[:sub.shape[0], :sub.shape[1]]
    cast = np.zeros_like(solid_px)
    for dy in range(1, 5):
        cast |= np.roll(solid_px, dy, 0)
    cast &= ~solid_px
    base = np.array(pil).astype(float)
    base[cast, :3] *= 0.62                               # o próprio chão, mais escuro
    pil = Image.fromarray(base.astype(np.uint8))
    for im, qx, qy in stamps:
        pil.alpha_composite(im, (qx, qy))
    img = np.array(pil)[..., :3].astype(float)
    return np.clip(img, 0, 255).astype(np.uint8), rock


def solid_rects(rock, step=8):
    """Colisão: máscara da rocha em blocos de 8 px, juntada em faixas por linha."""
    h, w = rock.shape[0] // step, rock.shape[1] // step
    m = rock[:h * step, :w * step].reshape(h, step, w, step).mean((1, 3)) > 0.5
    out = []
    for y in range(h):
        x = 0
        while x < w:
            if m[y, x]:
                x0 = x
                while x < w and m[y, x]:
                    x += 1
                out.append([x0 * step, y * step, (x - x0) * step, step])
            else:
                x += 1
    return out


def preview(img, g, mouth, caixas, fundo, path):
    """Mapa inteiro reduzido + recorte 1x e 2x com o escuro do jogo simulado."""
    full = Image.fromarray(img)
    small = full.resize((full.width // 4, full.height // 4), Image.NEAREST)
    cx, cy = mouth[0] * CELL + CELL, mouth[1] * CELL - 120
    crop = img[cy - 180:cy + 180, cx - 320:cx + 320].astype(float)
    yy, xx = np.mgrid[0:crop.shape[0], 0:crop.shape[1]]
    dd = np.hypot(xx - 320, yy - 180)
    lit = np.clip(1.15 - dd / 190.0, 0.12, 1.0)
    dark = Image.fromarray(np.clip(crop * lit[..., None], 0, 255).astype(np.uint8))
    raw = Image.fromarray(crop.astype(np.uint8))
    W2 = max(small.width, raw.width * 2)
    sheet = Image.new("RGB", (W2, small.height + raw.height * 2 + dark.height + 12), (20, 20, 24))
    sheet.paste(small, (0, 0))
    sheet.paste(raw.resize((raw.width * 2, raw.height * 2), Image.NEAREST), (0, small.height + 4))
    sheet.paste(dark, (0, small.height + raw.height * 2 + 8))
    sheet.save(path)


# Pontos nomeados dos corredores (canto de cima/esquerda do corredor de 3 células);
# a missão usa no "spot" de inimigos e objetos.
EXTRA_SPOTS = {"entrada": [31, 39], "curva": [24, 25], "poco_oeste": [2, 40], "galeria": [9, 5],
               "canto_no": [2, 2], "topo": [21, 2], "ponte": [30, 14], "poco_leste": [59, 10],
               "descida": [56, 28]}

def main():
    g, mouth, caixas, fundo, dist = layout()
    img, rock = render(g, caixas, fundo)
    os.makedirs(OUT, exist_ok=True)
    meta = {"cell": CELL, "size": [GW * CELL, GH * CELL], "grid": ["".join(map(str, r)) for r in g],
            "mouth": list(mouth), "spots": {"caixas": list(caixas), "fundo": list(fundo), **EXTRA_SPOTS},
            "solid": solid_rects(rock)}
    json.dump(meta, open(os.path.join(OUT, "mina_interior.json"), "w"), indent=0)
    if "--write" in sys.argv:
        Image.fromarray(img).save(os.path.join(OUT, "mina_interior.png"))
    if "--out" in sys.argv:
        preview(img, g, mouth, caixas, fundo, sys.argv[sys.argv.index("--out") + 1])
    print("chão %.0f%%  caminho até o fundo: %d células" % (g.mean() * 100, dist[fundo[1], fundo[0]]))


if __name__ == "__main__":
    main()
