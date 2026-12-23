#!/usr/bin/env python3
"""Mina velha (missão sombras_mina): monta a arte do local e a máscara da mancha no rio.

Tudo sai de peças que já existem no pack (regra: nada desenhado do zero):
  - penhasco/rochas: images/pack/Wall.png (bloco de pedras), só recolorido para cinza
  - buraco: miolo escuro do arco do Wall.png, recortado seguindo pedras inteiras
  - entulho, pedras soltas, lajes da trilha: images/pack/Props.png
  - sombrinha elíptica: mesma receita de ChoppableTree._shadow_texture()

Saídas da arte (main):
  images/world/mina/mina_aberta.png   monte (camadas de trás + frente + pedras em volta)
  images/world/mina/mina_selada.png   igual, com o buraco tapado de entulho
  images/world/mina/mina_chao.png     trilha antiga, pedras longe, sombra grande (abaixo de tudo)
Saídas do lugar (place, chamada por gen_continent.py com a água já gravada):
  images/world/mina/mina_mancha.png   filete escuro da mina até o rio (some com a mancha)
  images/world/mina/mancha_rio.png    máscara (L8) da mancha no rio até Brasa, 4 px por texel
  images/world/mina/mina.json         origem, boca, área limpa e retângulo da mancha (px do mundo);
                                      colisão relativa à origem

O canto do recorte no mundo é o "mine" de tools/world/continent.json.
Mudou a arte: python3 tools/world/mina_site.py e depois gen_continent.py.
"""
import colorsys
import json
import os

import numpy as np
from PIL import Image
from scipy import ndimage as nd

import grids

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "images", "world", "mina")
WORLD = os.path.join(ROOT, "world_data", "continent")

CANVAS = (600, 462)
EX, EY = 300, 40            # canto da peça da entrada dentro do recorte
HOLE = (EX + 130, EY + 236)  # a boca, a partir do canto do recorte
TOWN = "brasa"
STAIN_RES = 4               # px do mundo por texel da máscara

W = Image.open(os.path.join(ROOT, "images/pack/Wall.png")).convert("RGBA")
PR = Image.open(os.path.join(ROOT, "images/pack/Props.png")).convert("RGBA")


def nofringe(im):
    a = np.array(im)
    m = a[..., 3] > 0
    w = m.sum(1)
    ys = [y for y in range(len(w)) if w[y] >= 0.85 * w.max()]
    a[ys[-1] + 1:] = 0
    return Image.fromarray(a)


def recolor(im, hue=0.07, sk=0.55, vk=0.78):
    """Areia do pack -> pedra cinza. Musgo e o escuro roxo do buraco ficam."""
    a = np.array(im).astype(float) / 255
    o = a.copy()
    h, w = a.shape[:2]
    for y in range(h):
        for x in range(w):
            if a[y, x, 3] == 0:
                continue
            r, g, b = a[y, x, :3]
            _, s, v = colorsys.rgb_to_hsv(r, g, b)
            if g > r + 0.03 and g > b:
                continue
            if v < 0.35:
                if b > r:
                    continue
                o[y, x, :3] = colorsys.hsv_to_rgb(hue, s * sk, min(1, v * vk + 0.16))
                continue
            o[y, x, :3] = colorsys.hsv_to_rgb(hue, s * sk, v * vk)
    return Image.fromarray((o * 255).astype(np.uint8))


def natural(im, seed=7, edge=False):
    """Tira o aro quadrado do bloco e arredonda os cantos removendo pedras inteiras."""
    a = np.array(im)
    al = a[..., 3] > 0
    lum = a[..., :3].astype(int).sum(-1)
    lab, n = nd.label((lum >= 420) & al)
    idx = nd.distance_transform_edt(lab == 0, return_distances=False, return_indices=True)
    rk = np.where(al, lab[idx[0], idx[1]], 0)
    wd = lum.shape[1]
    for i in range(1, n + 1):
        m = rk == i
        if not m.any():
            continue
        ys, xs = np.nonzero(m)
        cy, cx = ys.mean(), xs.mean()
        if cy < 126:
            a[m] = 0
        else:
            ex, ey = (cx - 128) / 128, (cy - 252) / 122
            if ex * ex + ey * ey > 1.0 or (edge and (xs.min() < 3 or xs.max() > wd - 4)):
                a[m] = 0
    al = a[..., 3] > 0
    lb, k = nd.label(al)
    for j, sz in enumerate(nd.sum(al, lb, range(1, k + 1)), 1):
        if sz < 25:
            a[lb == j] = 0
    return Image.fromarray(a)


HILL = natural(W.crop((1120, 64, 1376, 318)))
ARCH = W.crop((448, 896, 512, 958))


def entrance(sealed=False):
    oa = np.array(HILL).astype(int)
    ar = np.array(ARCH)
    dk = nd.binary_fill_holes((ar[..., :3].max(-1) < 110) & (ar[..., 3] > 0))
    lum = oa[..., :3].sum(-1)
    lab, n = nd.label((lum >= 420) & (oa[..., 3] > 0))
    body = (lum > 205) & (oa[..., 3] > 0)
    idx = nd.distance_transform_edt(lab == 0, return_distances=False, return_indices=True)
    rock = np.where(body, lab[idx[0], idx[1]], 0)
    R = (104, 192, 156, 256)
    full = np.zeros(lum.shape, bool)
    for i in range(1, n + 1):
        m = rock == i
        tot = m.sum()
        if tot >= 20 and m[R[1]:R[3], R[0]:R[2]].sum() / tot > 0.5:
            full |= m
    full = nd.binary_fill_holes(nd.binary_closing(full, iterations=2))
    gy = (ar[..., 3] > 0) & dk
    cols = [ar[y][gy[y]].mean(0) for y in range(ar.shape[0]) if gy[y].any()]
    ys, xs = np.nonzero(full)
    y0, y1 = ys.min(), ys.max()
    for y, x in zip(ys, xs):
        t = (y - y0) / max(1, y1 - y0)
        oa[y, x, :3] = cols[int(min(t, 0.7) * (len(cols) - 1))][:3]
        oa[y, x, 3] = 255
    # sombra suave saindo do buraco, aplicada depois da cor
    dist = nd.distance_transform_edt(~full)
    near = (oa[..., 3] > 0) & ~full
    sh = np.ones(lum.shape)
    sh[near & (dist < 14)] = 0.88
    sh[near & (dist < 9)] = 0.78
    sh[near & (dist < 4)] = 0.68
    o = recolor(Image.fromarray(oa.astype(np.uint8)))
    oa2 = np.array(o).astype(float)
    oa2[..., :3] *= sh[..., None]
    o = Image.fromarray(oa2.astype(np.uint8))
    if sealed:
        rects = [(2, 452, 30, 474), (32, 452, 60, 474), (2, 484, 30, 512), (34, 484, 62, 512),
                 (66, 452, 86, 470), (66, 488, 86, 506), (98, 452, 112, 468)]
        rks = [recolor(nofringe(PR.crop(r))) for r in rects]
        rng = np.random.default_rng(5)
        cov = np.zeros(full.shape, bool)
        lay = Image.new("RGBA", o.size)
        for it in range(200):
            un = full & ~cov
            if un.sum() <= 0.01 * full.sum():
                break
            uy, ux = np.nonzero(un)
            k = uy.argmin() if it % 2 else rng.integers(len(uy))
            r = rks[rng.integers(len(rks))]
            ra = np.array(r)[..., 3] > 0
            px, py = int(ux[k] - r.width // 2), int(uy[k] - r.height // 3)
            lay.alpha_composite(r, (px, py))
            sub = cov[py:py + ra.shape[0], px:px + ra.shape[1]]
            sub |= ra[:sub.shape[0], :sub.shape[1]]
        la = np.array(lay)
        la[~nd.binary_dilation(full, iterations=1)] = 0
        b2 = np.array(o)
        m = la[..., 3] > 0
        b2[m] = la[m]
        o = Image.fromarray(b2)
    return o


def comps(box, minpx=30):
    a = np.array(PR.crop(box))
    lab, _ = nd.label(a[..., 3] > 0)
    out = []
    for sl in nd.find_objects(lab):
        sub = a[sl].copy()
        if (sub[..., 3] > 0).sum() >= minpx:
            out.append(Image.fromarray(sub))
    return out


def tree_shadow(w):
    h = max(2, int(w * 0.32))
    a = np.zeros((h, int(w), 4), np.uint8)
    yy, xx = np.mgrid[0:h, 0:int(w)]
    d = np.hypot((xx - (w - 1) / 2) / (w / 2), (yy - (h - 1) / 2) / (h / 2))
    a[..., 0], a[..., 1], a[..., 2] = 31, 51, 31
    a[..., 3] = (np.clip((1 - d) * 2.2, 0, 1) * 0.32 * 255).astype(np.uint8)
    return Image.fromarray(a)


def load_water():
    w = json.load(open(os.path.join(WORLD, "world.json")))
    wm = w["water"]
    return w, wm["min"] + grids.load(WORLD, "water", w) * (wm["max"] - wm["min"]) / 255.0


def depth_px(depth, ts, x0, y0, w, h, step=1):
    """Profundidade (tiles) amostrada em pixels do mundo, bilinear como o jogo."""
    ys = (np.arange(y0, y0 + h, step) + 0.5) / ts - 0.5
    xs = (np.arange(x0, x0 + w, step) + 0.5) / ts - 0.5
    yi, xi = np.clip(np.floor(ys).astype(int), 0, depth.shape[0] - 2), np.clip(np.floor(xs).astype(int), 0, depth.shape[1] - 2)
    fy, fx = (ys - yi)[:, None], (xs - xi)[None, :]
    a = depth[yi][:, xi]
    b = depth[yi][:, xi + 1]
    c = depth[yi + 1][:, xi]
    d = depth[yi + 1][:, xi + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def trickle(world, depth, origin):
    """(filete da boca até a água mais próxima, ponto onde ele entra na água)"""
    cw, ch = CANVAS
    dpt = depth_px(depth, world["tile_size"], *origin, cw, ch)
    wat = dpt < 0.0
    yy, xx = np.mgrid[0:ch, 0:cw]
    src = (EX + 96, EY + 250)
    wy, wx = np.nonzero(wat)
    k = np.argmin((wy - src[1]) ** 2 + (wx - src[0]) ** 2)
    entry = (int(wx[k]), int(wy[k]))
    f = np.zeros((ch, cw))
    for i in range(61):
        t = i / 60
        cx = src[0] + (entry[0] - src[0]) * t + np.sin(t * 6.0) * 5
        cy = src[1] + (entry[1] - src[1]) * t + np.sin(t * 3.1) * 4
        r = 2.5 + 1.5 * t
        f = np.maximum(f, np.clip(1 - np.hypot(xx - cx, yy - cy) / r, 0, 1) * (0.6 - 0.15 * t))
    f[wat] = 0          # na água quem desenha é o shader do chão
    f = nd.gaussian_filter(f, 1.0)
    B = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    gx, gyy = xx + origin[0], yy + origin[1]
    lv = np.floor(f * 3 + B[gyy % 4, gx % 4] * 0.9 - 0.25).clip(0, 3)
    tr = np.zeros((ch, cw, 4), np.uint8)
    tr[..., 0], tr[..., 1], tr[..., 2] = 18, 22, 34
    tr[..., 3] = (lv * 0.13 * 255).astype(np.uint8)
    return Image.fromarray(tr), entry


def build_site(world, depth, origin):
    rng = np.random.default_rng(11)
    cw, ch = CANVAS
    dpt = depth_px(depth, world["tile_size"], *origin, cw, ch)
    flat = [f for f in comps((0, 250, 330, 400)) + comps((320, 380, 512, 512)) if f.width < 40 and f.height < 30]
    small = comps((0, 446, 226, 512), 20)
    ground = Image.new("RGBA", CANVAS)
    mount = Image.new("RGBA", CANVAS)
    ent_open, ent_sealed = entrance(False), entrance(True)

    # trilha antiga: lajes do Props apagadas na grama, com falhas
    pts = [(560, 470), (540, 440), (505, 410), (480, 385), (460, 360), (445, 335), (432, 305)]
    path = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        for t in np.linspace(0, 1, 4, endpoint=False):
            path.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    for x, y in path:
        if rng.random() < 0.45:
            continue
        st = recolor(flat[rng.integers(len(flat))])
        a = np.array(st).astype(float)
        a[..., :3] = a[..., :3] * 0.5 + np.array([96, 122, 68.0]) * 0.5
        ground.alpha_composite(Image.fromarray(a.astype(np.uint8)),
                               (int(x + rng.normal(0, 4) - st.width / 2), int(y + rng.normal(0, 3) - st.height / 2)))
    # pedras em pé (perto da trilha): camada ordenada pela base, não o chão
    strays = Image.new("RGBA", CANVAS)
    for _ in range(12):
        t = rng.random() ** 0.4
        x, y = path[int(t * (len(path) - 1))]
        x += rng.normal(0, 30)
        y += rng.normal(0, 18)
        strays.alpha_composite(recolor(small[rng.integers(len(small))]), (int(x), int(y)))

    back = natural(W.crop((1120, 64, 1376, 318)), seed=3, edge=True)
    b1 = recolor(back.transpose(Image.FLIP_LEFT_RIGHT))
    b2 = recolor(back)
    sw = int(300 * 0.62 * 1.25)
    shb = tree_shadow(sw)
    ground.alpha_composite(shb, (int(EX + 128 - sw / 2), int(EY + 252 - shb.height / 2)))
    places = ((b1, (EX + 8, EY - 72)), (b2, (EX - 20, EY - 35)))

    M = np.zeros((ch, cw), bool)
    for im, (ox, oy) in places + ((ent_open, (EX, EY)),):
        a = np.array(im)[..., 3] > 0
        h, w = a.shape
        M[max(0, oy):oy + h, max(0, ox):ox + w] |= a[max(0, -oy):, max(0, -ox):][:ch - max(0, oy), :cw - max(0, ox)]
    edge = M & ~nd.binary_erosion(M, iterations=2)
    ey, ex = np.nonzero(edge)
    dist = nd.distance_transform_edt(~M)
    gyd, gxd = np.gradient(dist)
    smalls = [nofringe(r) for r in small if r.width <= 24]
    cands = []
    for _ in range(200):
        k = rng.integers(len(ey))
        y, x = ey[k], ex[k]
        if y < EY + 140 and rng.random() < 0.75:
            continue
        if abs(x - (EX + 130)) < 48 and y > EY + 180:
            continue
        r = rng.exponential(13)
        g = np.array([gxd[y, x], gyd[y, x]])
        g = g / (np.linalg.norm(g) + 1e-6)
        if not g.any():
            g = np.array([0, 1.0])
        ang = np.arctan2(g[1], g[0]) + rng.normal(0, 0.6)
        px, py = x + np.cos(ang) * r, y + np.sin(ang) * r * 0.7
        if abs(px - (EX + 130)) < 44 and py > EY + 190:
            continue
        cands.append((py, px))
    wet = nd.binary_dilation(dpt < 1.0, iterations=10)     # rio e areia da margem
    far, tries = [], 0
    while len(far) < 18 and tries < 40000:
        tries += 1
        y, x = rng.integers(0, ch), rng.integers(0, cw)
        d = dist[y, x]
        if M[y, x] or d < 8 or d > 100 or wet[y, x]:
            continue
        if rng.random() > np.exp(-d / 160):
            continue
        if abs(x - (EX + 130)) < 40 and y > EY + 240:
            continue
        if any((y - fy) ** 2 + (x - fx) ** 2 < 48 ** 2 for fy, fx, _ in far):
            continue
        far.append((y + 0.0, x + 0.0, "big" if rng.random() < 0.35 else "small"))
    top_band = []
    for _ in range(400):
        k = rng.integers(len(ey))
        y, x = ey[k], ex[k]
        if y > EY + 150:
            continue
        r = rng.exponential(7)
        g = np.array([gxd[y, x], gyd[y, x]])
        n_ = np.linalg.norm(g)
        if n_ < 1e-6:
            continue
        g /= n_
        ang = np.arctan2(g[1], g[0]) + rng.normal(0, 0.5)
        top_band.append((y + np.sin(ang) * r, x + np.cos(ang) * r))
        if len(top_band) >= 45:
            break
    cands = [(y, x, "s") for y, x in cands + top_band] + far
    bigs = [b for b in [nofringe(r) for r in small if r.width > 24] + [nofringe(PR.crop((2, 376, 61, 446)))] if b.getbbox()]
    base_y = EY + 262                   # linha da base do monte (MineSite / mina.json)
    loose = Image.new("RGBA", CANVAS)
    for py, px, kind in sorted(cands):
        pool = bigs if kind == "big" else smalls
        im = pool[rng.integers(len(pool))]
        bb = im.getbbox()
        qx, qy = int(px - im.width / 2), int(py - im.height * 0.7)
        t = tree_shadow((bb[2] - bb[0]) * 0.9)
        # toda pedra em pé vai para a camada ordenada (mina_pecas.py corta cada
        # uma pela própria base); longe do monte, a sombra fica no chão
        (ground if py > base_y else loose).alpha_composite(
            t, (int(qx + (bb[0] + bb[2]) / 2 - t.width / 2), int(qy + bb[3] - t.height * 0.65)))
        loose.alpha_composite(recolor(im), (qx, qy))
    loose.alpha_composite(strays)
    tops = Image.new("RGBA", CANVAS)
    for dx, dy in [(60, 118), (150, 108), (205, 124), (30, 150), (226, 160)]:
        tops.alpha_composite(recolor(small[rng.integers(len(small))]), (EX + dx, EY + dy))
    sides = Image.new("RGBA", CANVAS)
    for (bx, by), box in [((EX - 40, EY + 190), (2, 376, 61, 446)), ((EX + 236, EY + 200), (113, 380, 172, 446))]:
        sides.alpha_composite(recolor(PR.crop(box)), (bx, by))

    def mountain(ent):
        o = Image.new("RGBA", CANVAS)
        for im, pos in places:
            o.alpha_composite(im, pos)
        o.alpha_composite(ent, (EX, EY))
        o.alpha_composite(loose)
        o.alpha_composite(tops)
        o.alpha_composite(sides)
        return o

    return {
        "aberta": mountain(ent_open), "selada": mountain(ent_sealed),
        "chao": ground, "base_y": base_y,
    }


def build_stain(world, depth, entry_world):
    """Máscara da mancha: segue a água da mina até o ponto do rio mais perto de Brasa."""
    v = world["villages"][TOWN]
    cx, cy = v["center"]
    rx, ry = v["radius"]
    ts = world["tile_size"]
    x0, y0 = int(min(entry_world[0], cx - rx) - 400), int(entry_world[1] - 200)
    x1, y1 = int(entry_world[0] + 400), int(cy + 200)
    w, h = (x1 - x0) // STAIN_RES, (y1 - y0) // STAIN_RES
    dp = depth_px(depth, ts, x0, y0, w * STAIN_RES, h * STAIN_RES, STAIN_RES)
    wat = dp < 0.0
    # estrada que cruza o rio vira vau de terra: para seguir a corrente, o vau conta como rio
    lab, _ = nd.label(nd.binary_closing(np.pad(wat, 16), iterations=14)[16:-16, 16:-16] | wat)
    ex, ey = (entry_world[0] - x0) // STAIN_RES, (entry_world[1] - y0) // STAIN_RES
    wy, wx = np.nonzero(wat)
    k = np.argmin((wy - ey) ** 2 + (wx - ex) ** 2)
    start = (wy[k], wx[k])
    river = lab == lab[start]
    shown = wat & river
    ry_, rx_ = np.nonzero(river)
    tx, ty = (cx - x0) / STAIN_RES, (cy - y0) / STAIN_RES
    k = np.argmin((ry_ - ty) ** 2 + (rx_ - tx) ** 2)
    goal = (ry_[k], rx_[k])

    def geo(seed):
        d = np.full(river.shape, np.inf)
        d[seed] = 0
        frontier = [seed]
        while frontier:
            nxt = []
            for y, x in frontier:
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < h and 0 <= xx < w and river[yy, xx] and d[yy, xx] == np.inf:
                        d[yy, xx] = d[y, x] + 1
                        nxt.append((yy, xx))
            frontier = nxt
        return d

    de, dg = geo(start), geo(goal)
    D = de[goal]
    on = river & (de + dg <= D + 12)
    t = np.clip(de / max(D, 1), 0, 1)
    gy, gx = np.mgrid[0:h, 0:w]
    wx_, wy_ = gx * STAIN_RES + x0, gy * STAIN_RES + y0
    in_town = ((wx_ - cx) / rx) ** 2 + ((wy_ - cy) / ry) ** 2 < 1.0
    # onde o rio entra na cidade a mancha começa a sumir até o ponto mais perto do centro
    t_in = t[on & in_town].min() if (on & in_town).any() else 0.85
    amp = np.where(t < t_in, 0.85 - 0.25 * t, (0.85 - 0.25 * t_in) * np.clip((1 - t) / max(1e-3, 1 - t_in), 0, 1))
    # fina: só uma faixa de sujeira colada na margem do lado da mina (leste), com falhas
    dl, (iy, ix) = nd.distance_transform_edt(shown, return_indices=True)
    east = ix > gx
    band = (dl >= 0.8) & (dl <= 2.2) & east
    rng = np.random.default_rng(4)
    patchy = nd.gaussian_filter(rng.random((h, w)), 2.0)
    patchy = np.clip((patchy - patchy.mean()) / (patchy.std() + 1e-6) * 0.35 + 0.75, 0.2, 1.0)
    f = np.where(on & band, amp * 0.62 * patchy, 0.0)
    # redemoinho curto rio acima da entrada
    up = shown & (de < 25 / STAIN_RES * 4) & ~on
    f = np.maximum(f, np.where(up & band, 0.3 * (1 - de / (25 / STAIN_RES * 4)), 0))
    f = nd.gaussian_filter(f, 0.6) * shown
    img = Image.fromarray((np.clip(f, 0, 1) * 255).astype(np.uint8))
    return img, [x0, y0, w * STAIN_RES, h * STAIN_RES]


# Colisão tirada da arte final (camada ordenada: monte + pedras em pé; o chão
# só tem trilha e sombras). Sombra (semitransparente) e grama não contam.
#   monte (o maior pedaço): a silhueta inteira bloqueia ("solid", px em faixas G)
#   pedra solta ou grupo de pedras: a silhueta inteira também bloqueia
#                ("rocks", px em faixas G; "rock_feet": centro de cada
#                pedaço, que sempre vira tile sólido, para pedra pequena não
#                ficar sem colisão)
# gen_continent.py converte tudo em tiles sólidos dos chunks.
G = 4

def opaque_mask(im):
    a = np.asarray(im.convert("RGBA")).astype(int)
    green = (a[..., 1] > a[..., 0] + 5) & (a[..., 1] > a[..., 2])
    return (a[..., 3] == 255) & ~green

def split_collision(im):
    m = nd.binary_fill_holes(opaque_mask(im))   # buracos entre as pedras do monte também
    lab, n = nd.label(m, structure=np.ones((3, 3)))
    mound = np.zeros_like(m)
    rocks = np.zeros_like(m)
    feet = []
    sizes = nd.sum(m, lab, range(1, n + 1))
    biggest = int(np.argmax(sizes)) + 1
    for i, sl in enumerate(nd.find_objects(lab), 1):
        comp = lab[sl] == i
        if i == biggest:
            mound[sl] |= comp
            continue
        if comp.sum() < 12:
            continue                    # lasca de poucos pixels
        rocks[sl] |= comp
        ys, xs = np.nonzero(comp)
        feet.append([int(sl[1].start + xs.mean()), int(sl[0].start + ys.mean())])
    return mound, rocks, feet

def collision_rects(sol):
    runs = {}
    for y in range(0, sol.shape[0], G):
        x = 0
        while x < sol.shape[1]:
            if sol[y:y + G, x:x + G].mean() > 0.5:
                x1 = x
                while x1 < sol.shape[1] and sol[y:y + G, x1:x1 + G].mean() > 0.5:
                    x1 += G
                runs.setdefault((x, x1), []).append(y)
                x = x1
            else:
                x += G
    rects = []                          # junta faixas iguais empilhadas
    for (x0, x1), rows in runs.items():
        start = prev = rows[0]
        for y in rows[1:] + [None]:
            if y != prev + G:
                rects.append([x0, start, x1 - x0, prev + G - start])
                start = y
            prev = y
    return rects

def place(world, depth, origin):
    """o que depende do lugar: filete, mancha no rio até a vila e posições de mina.json"""
    trick, entry = trickle(world, depth, origin)
    trick.save(os.path.join(OUT, "mina_mancha.png"))
    mask, rect = build_stain(world, depth, (origin[0] + entry[0], origin[1] + entry[1]))
    mask.save(os.path.join(OUT, "mancha_rio.png"))
    path = os.path.join(OUT, "mina.json")
    meta = json.load(open(path))
    meta.update(origin=list(origin), hole=[origin[0] + HOLE[0], origin[1] + HOLE[1]],
                clear=[origin[0] + 180, origin[1], CANVAS[0] - 180, CANVAS[1]], stain_rect=rect, town=TOWN)
    json.dump(meta, open(path, "w"), indent=1)


def main():
    origin = json.load(open(os.path.join(ROOT, "tools", "world", "continent.json")))["mine"]["origin"]
    world, depth = load_water()
    s = build_site(world, depth, origin)
    for k in ("aberta", "selada", "chao"):
        s[k].save(os.path.join(OUT, f"mina_{k}.png"))
    mound, rock_mask, feet = split_collision(s["aberta"])
    meta = {"size": list(CANVAS), "base_y": s["base_y"], "solid": collision_rects(mound), "rocks": collision_rects(rock_mask), "rock_feet": feet}
    json.dump(meta, open(os.path.join(OUT, "mina.json"), "w"), indent=1)
    place(world, depth, origin)
    print("ok", len(meta["solid"]), "retângulos do monte,", len(feet), "pedras soltas")


if __name__ == "__main__":
    main()
