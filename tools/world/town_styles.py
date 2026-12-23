"""Estilos de arquitetura por cidade: cada estilo é uma cópia recolorida da folha
de casas do pack (images/pack/houses.png -> houses_<estilo>.png, e a noturna).
Arte só a partir do existente: o desenho é o mesmo, muda o material.

Regra única: cada pixel da folha tem um material (telhado, madeira, reboco,
pedra, musgo, veneziana, vidro), achado pela cor. O estilo dá para cada
material um tom (matiz, saturação, luz); o pixel guarda a sua distância da
luz média do material de origem (o relevo, as telhas, as juntas ficam).
Musgo desligado vira a cor do vizinho.
O estilo de cada lugar fica em tools/world/continent.json ("style").

Uso: .venv/bin/python tools/world/town_styles.py [--preview saida.png] [estilo ...]"""
import colorsys
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PACK = os.path.join(ROOT, "images", "pack")

# material de cada cor do pack (pela matiz/sat/luz da cor)
def material(rgb):
    h, l, s = colorsys.rgb_to_hls(*[c / 255 for c in rgb])
    h *= 360
    if 85 <= h <= 110:
        return "moss"
    if 140 <= h <= 155:
        return "shutter"
    if 155 < h <= 195:
        return "roof_teal"
    if 270 <= h <= 315:
        return "roof_slate"
    if 205 <= h <= 235:
        return "glass" if l < 0.36 else "roof_snow"
    if h <= 7 and s > 0.29:
        return "roof_red"
    if 8 <= h <= 20:
        return "timber"
    if 40 <= h <= 48 and s >= 0.29 and l < 0.55:
        return "roof_straw"
    if 43 <= h <= 49 and s >= 0.27 and l >= 0.55:
        return "plaster"
    if 25 <= h <= 50:
        return "stone"
    return None


ROOFS = ("roof_red", "roof_straw", "roof_teal", "roof_slate", "roof_snow")

# tom alvo por material: (matiz, saturação, luz média, contraste)
# None = material fica como está. "moss": False tira o musgo.
STYLES = {
    # chave por material; "roof_<família>" vale só para aquela família de telhado do pack
    "rural":     dict(roof_teal=(6, 0.28, 0.33, 1.0), roof_slate=(22, 0.20, 0.30, 1.0)),
    "capital":   dict(roof=(6, 0.30, 0.34, 1.0), plaster=(42, 0.18, 0.78, 1.0), stone=(36, 0.10, 0.62, 1.0),
                      timber=(14, 0.28, 0.27, 1.0), moss=False, brick=True),
    "rocha":     dict(roof=(215, 0.05, 0.30, 1.0), stone=(30, 0.05, 0.52, 1.1), timber=(20, 0.18, 0.22, 1.0),
                      shutter=(210, 0.12, 0.35, 1.0)),
    "sombria":   dict(roof=(25, 0.08, 0.20, 0.9), plaster=(45, 0.14, 0.62, 1.0), stone=(30, 0.06, 0.45, 1.0),
                      timber=(10, 0.15, 0.17, 1.0), shutter=(150, 0.10, 0.28, 1.0)),
    "floresta":  dict(roof=(28, 0.22, 0.30, 1.0), timber=(20, 0.30, 0.25, 1.0), shutter=(30, 0.35, 0.35, 1.0)),
    "prado":     dict(roof=(10, 0.30, 0.38, 1.0), plaster=(48, 0.35, 0.80, 1.0),
                      shutter=(150, 0.17, 0.40, 1.0)),
    "costa":     dict(roof=(30, 0.06, 0.40, 1.0), plaster=(45, 0.08, 0.78, 1.0),
                      timber=(25, 0.12, 0.32, 1.0), shutter=(30, 0.15, 0.34, 1.0)),
    "deserto":   dict(roof=(18, 0.30, 0.40, 0.8), plaster=(42, 0.30, 0.76, 1.0),
                      timber=(22, 0.30, 0.28, 1.0), shutter=(10, 0.30, 0.36, 1.0), moss=False),
    "rubra":     dict(roof=(5, 0.22, 0.24, 1.0), stone=(30, 0.06, 0.50, 1.0),
                      timber=(0, 0.18, 0.18, 1.0), shutter=(0, 0.30, 0.30, 1.0), moss=False),
    "cinzas":    dict(roof=(0, 0.04, 0.17, 1.0), plaster=(40, 0.06, 0.66, 1.0), stone=(20, 0.04, 0.36, 1.1),
                      timber=(10, 0.20, 0.15, 1.0), shutter=(15, 0.35, 0.30, 1.0), moss=False),
}
# estilos que usam a folha original como está
ORIGINAL = ("rural", "neve")


def _hls(a):
    """a: (N,3) uint8 -> h, l, s em 0..1"""
    f = a.astype(np.float32) / 255
    mx, mn = f.max(1), f.min(1)
    l = (mx + mn) / 2
    d = mx - mn
    s = np.where(d == 0, 0, d / np.where(l < 0.5, mx + mn, 2 - mx - mn + 1e-9))
    return l, s


def _rgb(h, s, l):
    return np.array([[round(c * 255) for c in colorsys.hls_to_rgb(h / 360, float(li), float(si))]
                     for li, si in zip(l, s)], np.uint8)


def recolor(day, style, night=None, keep=None):
    """day/night: arrays RGBA (H,W,4). keep: máscara de pixels que não mudam
    (vão escuro das peças). Devolve (dia, noite) recolorizados."""
    st = STYLES[style]
    out = day.copy()
    nout = None if night is None else night.copy()
    a = day[..., 3] > 0
    cols, inv = np.unique(day[a][:, :3], axis=0, return_inverse=True)
    mats = [material(tuple(int(v) for v in c)) for c in cols]
    l, s = _hls(cols)
    # luz média de cada material de origem (cada família de telhado em separado)
    mean = {}
    for m in set(mats):
        idx = [i for i, mm in enumerate(mats) if mm == m]
        w = np.bincount(inv, minlength=len(cols))[idx]
        mean[m] = float((l[idx] * w).sum() / w.sum())
    newc = cols.copy()
    for i, m in enumerate(mats):
        tgt = st.get(m) or st.get("roof" if m in ROOFS else m)
        if not tgt:
            continue
        h, sat, lum, k = tgt
        li = np.clip(lum + (l[i] - mean[m]) * k, 0.03, 0.97)
        newc[i] = _rgb(h, [sat], [li])[0]
    flat = out[a]
    flat[:, :3] = newc[inv]
    out[a] = flat
    if st.get("moss") is False:
        moss = np.zeros(day.shape[:2], bool)
        mi = np.array([m == "moss" for m in mats])
        moss[a] = mi[inv]
        out = _fill_from_neighbors(out, moss)
    if st.get("brick"):
        mat = np.full(a.shape, "", dtype=object)
        mat[a] = np.array([m or "" for m in mats], dtype=object)[inv]
        out = clean_bricks(out, mat)
    if keep is not None:
        out[keep] = day[keep]
    if night is not None:
        # noite: a mesma troca de cor, pixel a pixel (os vidros acesos ficam)
        same = (night[..., :3] == day[..., :3]).all(-1) & a
        nout[same] = out[same]
    return out, nout


def clean_bricks(img, mat, period=8, edge=2):
    """Tijolo inteiro. mat: material de cada pixel na folha de origem.
    Em cada parede de pedra refaz o aparelho dos tijolos com as medidas dela:
    fiadas a cada `period` px na fase que a parede já tem, e as juntas de cada
    fiada copiadas da fiada mais completa da mesma paridade. Cunhais, arco e
    soco (até `edge` px da borda da parede) ficam como estão."""
    from scipy.ndimage import distance_transform_edt, label, binary_opening
    img = img.copy()
    a = img[..., 3] > 0
    stone = mat == "stone"
    mortar = mat == "timber"
    if not stone.any():
        return img
    u, n = np.unique(img[stone][:, :3], axis=0, return_counts=True)
    face = u[n.argmax()]
    um, nm = np.unique(img[mortar][:, :3], axis=0, return_counts=True)
    from scipy.ndimage import convolve
    # rejunte = traço fino entre pedras (cruzamentos têm pedra só nas diagonais)
    between = mortar & (convolve(stone.astype(int), np.ones((3, 3), int), mode="constant") >= 3)
    line = um[nm.argmax()] if len(um) else face
    # parede = tudo que não é madeira grossa, vidro, telhado ou janela (lascas e
    # manchas da pedra caem em outras faixas de cor e entram aqui também)
    other = np.isin(mat, ["", "glass", "shutter", "moss"] + list(ROOFS)) & ~a | np.isin(mat, ["glass", "shutter"] + list(ROOFS))
    wall = a & ~other & (~mortar | between)
    lab, k = label(wall, np.ones((3, 3)))
    # fica como está: perto do vazio (cunhais, soco) e da madeira grossa (arco da porta)
    wood = binary_opening(mortar, np.ones((3, 3)))   # madeira grossa: porta, viga
    inner = (distance_transform_edt(wall) > edge) & (distance_transform_edt(~wood) > 6) \
        & (distance_transform_edt(a) > 5)
    for c in range(1, k + 1):
        m = lab == c
        ys, xs = np.nonzero(m)
        if len(ys) < period * period * 4:
            continue
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        mm, bb = m[y0:y1, x0:x1], between[y0:y1, x0:x1]
        cov = bb.sum(1) / np.maximum(mm.sum(1), 1)
        rows = np.flatnonzero(cov >= 0.5)
        if len(rows) < 2:
            continue
        py = np.bincount(rows % period, minlength=period).argmax()
        # juntas por fiada: coluna com rejunte na maior parte da fiada
        tpl = {0: (0, []), 1: (0, [])}
        for top in range(py - period, y1 - y0, period):
            a0, a1 = max(top + 1, 0), min(top + period, y1 - y0)
            if a1 - a0 < period - 2:
                continue
            j = np.flatnonzero(bb[a0:a1].sum(0) >= (a1 - a0) * 0.85)
            par = (top // period) % 2
            if len(j) > tpl[par][0]:
                tpl[par] = (len(j), j)
        if not len(tpl[0][1]) or not len(tpl[1][1]):
            continue
        yy, xx = np.mgrid[0:y1 - y0, 0:x1 - x0]
        par = (((yy - py) // period) % 2 + ((py - period) // period) % 2 + 1) % 2
        par = ((yy - py + period) // period + (py - period) // period) % 2
        jm = np.zeros(mm.shape, bool)
        for p_ in (0, 1):
            cols = np.zeros(mm.shape[1], bool)
            cols[tpl[p_][1]] = True
            jm |= (par == p_) & cols[None, :]
        mortar_new = ((yy - py) % period == 0) | jm
        paint = mm & inner[y0:y1, x0:x1]
        sub = img[y0:y1, x0:x1]
        sub[paint & mortar_new, :3] = line
        sub[paint & ~mortar_new, :3] = face
    return img


def _fill_from_neighbors(img, mask):
    img = img.copy()
    mask = mask.copy()
    H, W = mask.shape
    for _ in range(12):
        if not mask.any():
            break
        ys, xs = np.nonzero(mask)
        done = []
        for y, x in zip(ys, xs):
            best = None
            for dy, dx in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and not mask[yy, xx] and img[yy, xx, 3]:
                    best = img[yy, xx]
                    break
            if best is not None:
                img[y, x, :3] = best[:3]
                done.append((y, x))
        for y, x in done:
            mask[y, x] = False
    return img


# ─── construções derivadas: casa do pack + peças do pack por cima ─────────
# Cada peça vai num lugar relativo à BASE da casa de origem, na parte "part"
# (casas compostas: parts do houses.json). A parte cresce para caber a peça;
# a noite apaga os vidros acesos que a peça cobre.
WALL = os.path.join(PACK, "Wall.png")
DOORS_PNG = os.path.join(PACK, "doors.png")


def _pieces():
    w = Image.open(WALL).convert("RGBA")
    arch = w.crop((448, 896, 512, 960))
    arcade = w.crop((224, 636, 224 + 328, 706))
    plank = Image.open(DOORS_PNG).convert("RGBA").crop((4, 14, 30, 26))
    sign = Image.new("RGBA", (plank.width, plank.height + 4), (0, 0, 0, 0))
    timber = (0x4d, 0x34, 0x2e, 255)
    for x in (5, plank.width - 6):
        for y in range(4):
            sign.putpixel((x, y), timber)
    sign.alpha_composite(plank, (0, 4))
    return {"arch": arch, "arcade": arcade, "sign": sign}


def _void(im):
    """vão escuro de uma peça (o interior do arco): matiz arroxeada, fica igual em todo estilo"""
    a = np.array(im)
    out = np.zeros(a.shape[:2], bool)
    for y, x in zip(*np.nonzero(a[..., 3])):
        h, l, s = colorsys.rgb_to_hls(*[c / 255 for c in a[y, x, :3]])
        out[y, x] = 260 <= h * 360 <= 300
    return out


DERIVED = {
    "noble":    dict(src="hall_teal", use="house", add=[("arcade", 0, (-164, -150))]),
    "shop":     dict(src="manor_red", use="shop", add=[("arch", None, (-20, -72)), ("arch", None, (44, -72)),
                                                       ("sign", None, (-60, -73))]),
    "shop_b":   dict(src="manor_slate", use="shop", add=[("arch", None, (-108, -72)), ("arch", None, (-44, -72)),
                                                         ("sign", None, (30, -73))]),
    "tavern":   dict(src="grand_red", use="inn", add=[("arch", 0, (-206, -72)), ("arch", 0, (-142, -72)),
                                                      ("sign", 1, (-15, -80))]),
    "tavern_b": dict(src="grand_slate", use="inn", add=[("arch", 0, (90, -72)), ("arch", 0, (152, -72)),
                                                        ("sign", 1, (-15, -80))]),
}


def build_base():
    """houses.png + derivadas -> (dia, noite, meta) da folha base (estilo rural)."""
    day = Image.open(os.path.join(PACK, "houses.png")).convert("RGBA")
    night = Image.open(os.path.join(PACK, "houses_night.png")).convert("RGBA")
    meta = json.load(open(os.path.join(PACK, "houses.json")))
    vs = {v["id"]: v for v in meta["variants"]}
    pc = _pieces()
    made = []          # (variant, [(img_dia, img_noite)] por parte)
    for vid, spec in DERIVED.items():
        src = vs[spec["src"]]
        parts = src.get("parts") or [{"rect": src["rect"], "origin": [-src["base"][0], -src["base"][1]],
                                       "sort": [0, 0]}]
        imgs = []
        for k, pt in enumerate(parts):
            r = pt["rect"]
            ox, oy = pt["origin"]                     # canto da parte em relação à base
            box = [ox, oy, ox + r[2], oy + r[3]]
            mine = [(pc[n], at) for n, part, at in spec["add"] if (part or 0) == k]
            for im, (ax, ay) in mine:
                box = [min(box[0], ax), min(box[1], ay), max(box[2], ax + im.width), max(box[3], ay + im.height)]
            d = Image.new("RGBA", (box[2] - box[0], box[3] - box[1]), (0, 0, 0, 0))
            n = d.copy()
            d.alpha_composite(day.crop((r[0], r[1], r[0] + r[2], r[1] + r[3])), (ox - box[0], oy - box[1]))
            n.alpha_composite(night.crop((r[0], r[1], r[0] + r[2], r[1] + r[3])), (ox - box[0], oy - box[1]))
            kp = np.zeros((d.height, d.width), bool)
            for im, (ax, ay) in mine:
                d.alpha_composite(im, (ax - box[0], ay - box[1]))
                kp[ay - box[1]:ay - box[1] + im.height, ax - box[0]:ax - box[0] + im.width] |= _void(im)
                cover = Image.new("RGBA", im.size, (0, 0, 0, 0))
                na = np.array(n)
                ia = np.array(im)[..., 3] > 0
                sub = na[ay - box[1]:ay - box[1] + im.height, ax - box[0]:ax - box[0] + im.width]
                sub[ia] = 0
                n = Image.fromarray(na)
            imgs.append((d, n, [box[0], box[1]], pt.get("sort", [0, 0]), kp))
        made.append((vid, src, imgs))
    # nova faixa embaixo da folha
    y0 = day.height + 2
    x = 0
    rowh = max(im[0].height for _, _, imgs in made for im in imgs)
    keep = np.zeros((day.height + 2 + rowh, day.width), bool)
    W = day.width
    newv = []
    out_d = Image.new("RGBA", (W, y0 + rowh), (0, 0, 0, 0))
    out_n = out_d.copy()
    out_d.alpha_composite(day, (0, 0))
    out_n.alpha_composite(night, (0, 0))
    for vid, src, imgs in made:
        rects = []
        for d, n, org, sort, kp in imgs:
            keep[y0:y0 + d.height, x:x + d.width] |= kp
            out_d.alpha_composite(d, (x, y0))
            out_n.alpha_composite(n, (x, y0))
            rects.append(([x, y0, d.width, d.height], org, sort))
            x += d.width + 2
        v = {k: src[k] for k in ("width", "foot", "door", "lights") if k in src}
        v["id"] = vid
        v["from"] = src["id"]
        v["use"] = DERIVED[vid]["use"]
        if src.get("parts"):
            v["parts"] = [{"rect": r, "origin": o, "sort": s} for r, o, s in rects]
            v["rect"] = rects[-1][0]
            v["base"] = [-rects[-1][1][0], -rects[-1][1][1]]
        else:
            r, o, _ = rects[0]
            v["rect"] = r
            v["base"] = [-o[0], -o[1]]
        newv.append(v)
    assert x <= W, "faixa das derivadas não cabe na folha"
    meta = dict(meta, variants=meta["variants"] + newv)
    return np.array(out_d), np.array(out_n), meta, keep


def write_all(styles):
    day, night, meta, keep = build_base()
    sheets = {}
    for st in styles:
        sheets[st] = recolor(day, st, night, keep)
    for st, (d, n) in sheets.items():
        Image.fromarray(d).save(os.path.join(PACK, "houses_%s.png" % st))
        Image.fromarray(n).save(os.path.join(PACK, "houses_%s_night.png" % st))
        m = dict(meta, sheet="houses_%s.png" % st, night="houses_%s_night.png" % st)
        json.dump(m, open(os.path.join(PACK, "houses_%s.json" % st), "w"), indent=1)
        print("houses_%s" % st)
    # porta aberta: a derivada usa a da casa de origem
    dp = os.path.join(PACK, "doors.json")
    doors = json.load(open(dp))
    for v in meta["variants"]:
        if v.get("from") in doors:
            doors[v["id"]] = doors[v["from"]]
    json.dump(doors, open(dp, "w"), indent=1)


def main():
    args = sys.argv[1:]
    preview = None
    if "--preview" in args:
        i = args.index("--preview")
        preview = args[i + 1]
        del args[i:i + 2]
    styles = args or list(STYLES)
    if not preview:
        write_all(styles)
        return
    day = np.array(Image.open(os.path.join(PACK, "houses.png")).convert("RGBA"))
    night = np.array(Image.open(os.path.join(PACK, "houses_night.png")).convert("RGBA"))
    meta = json.load(open(os.path.join(PACK, "houses.json")))
    rects = {v["id"]: v["rect"] for v in meta["variants"]}
    res = {}
    for st in styles:
        d, n = recolor(day, st, night)
        res[st] = d
        if not preview:
            Image.fromarray(d).save(os.path.join(PACK, "houses_%s.png" % st))
            Image.fromarray(n).save(os.path.join(PACK, "houses_night_%s.png" % st))
            print("houses_%s.png" % st)
    if preview:
        show = ["cottage_red", "manor_slate"]
        rows = [("rural", day)] + [(s, res[s]) for s in styles]
        cw = sum(rects[v][2] for v in show) + 10
        ch = max(rects[v][3] for v in show) + 14
        cols = 3
        sheet = Image.new("RGBA", (cw * cols, ch * -(-len(rows) // cols)), (58, 70, 52, 255))
        from PIL import ImageDraw
        dr = ImageDraw.Draw(sheet)
        for k, (name, img) in enumerate(rows):
            ox, oy = (k % cols) * cw, (k // cols) * ch
            x = ox
            for v in show:
                rx, ry, rw, rh = rects[v]
                part = Image.fromarray(img[ry:ry + rh, rx:rx + rw])
                sheet.alpha_composite(part, (x, oy + 14 + ch - 14 - rh))
                x += rw
            dr.text((ox + 4, oy + 2), name, fill=(255, 255, 255))
        sheet.save(preview)
        print(preview)


if __name__ == "__main__":
    main()
