"""Draco a partir das referências do usuário (assets_src/draco_ref, 2026-12-16).

Vistas (pixels da referência vistas.png reduzidos a 1:1 e postos na paleta limpa
do estágio): v_{estágio}_{baixo|cima|diag_frente|diag_costas}.png.
  baixo = down, cima = up, diag_frente olha para baixo-esquerda,
  diag_costas olha para cima-direita; os lados usam a diagonal de frente
  (3/4, "meio de frente") e o resto sai espelhado.

Movimento: o boneco é cortado em partes (cabeça, tronco, pernas, asas/cauda) e
cada parte anda seguindo as poses do boneco antigo (chibi.py): passada com pé
erguido e corpo subindo, respiração, garra com recuo/avanço, recuo de dano,
queda na morte.

Escreve images/sprites/dragon_{estágio}_{elemento}.png/json (formato do chibi.py).
uso: python tools/sprites/draco_ref.py [--strips pasta]
"""
import colorsys
import glob
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

sys.path.insert(0, os.path.dirname(__file__))
import chibi  # noqa: E402  (dissolve, white_flash, DEATH_STEPS, CAST_FRAMES)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "assets_src", "draco_ref")
OUT = os.path.join(ROOT, "images", "sprites")

CELL = (84, 57)
ANCHOR = (42, 43)            # pé dentro da célula (o mesmo das folhas antigas)
HEAD_FRAC = 0.47             # a cabeça (com chifres) ocupa ~47% da altura

ELEMENTS = {
    "fogo":  dict(hue=None, glow=((232, 96, 60), (255, 214, 140))),
    "agua":  dict(hue=0.60, sat=0.95, lum=0.02, glow=((70, 140, 230), (190, 230, 255))),
    "terra": dict(hue=0.30, sat=0.70, lum=0.00, glow=((110, 176, 80), (214, 240, 160))),
    "ar":    dict(hue=0.50, sat=0.35, lum=0.08, glow=((170, 214, 226), (246, 252, 255))),
}

# direção -> (vista, espelhar?, vetor na tela, costas?)
DIRS = {
    "down": ("baixo", False, (0, 1), False),
    "up": ("cima", False, (0, -1), True),
    "down_left": ("diag_frente", False, (-1, 1), False),
    "down_right": ("diag_frente", True, (1, 1), False),
    "left": ("diag_frente", False, (-1, 0), False),
    "right": ("diag_frente", True, (1, 0), False),
    "up_right": ("diag_costas", False, (1, -1), True),
    "up_left": ("diag_costas", True, (-1, -1), True),
}
# andar desenhado pelo usuário (só estágio 1): direção -> (folha, espelhar?)
WALK_SHEET = {
    "down": ("frente", False), "up": ("costas", False),
    "down_left": ("diag_frente", True), "down_right": ("diag_frente", False),
    "left": ("lado", True), "right": ("lado", False),
    "up_right": ("diag_costas", False), "up_left": ("diag_costas", True),
}
ORDER = ["down", "down_left", "left", "up_left", "up", "up_right", "right", "down_right"]


# ─── cor ─────────────────────────────────────────────────────────────────────
def recolor(a, el):
    e = ELEMENTS[el]
    if e["hue"] is None:
        return a.copy()
    out = a.copy()
    for y, x in zip(*np.nonzero(a[..., 3])):
        r, g, b = (int(v) for v in a[y, x, :3])
        if r - max(g, b) < 30:
            continue
        _, ll, ss = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        rr, gg, bb = colorsys.hls_to_rgb(e["hue"], min(1, ll + e["lum"]), min(1, ss * e["sat"]))
        out[y, x, :3] = (int(rr * 255), int(gg * 255), int(bb * 255))
    return out


# ─── partes ──────────────────────────────────────────────────────────────────
class Body:
    """Uma vista cortada em partes. Coordenadas da própria imagem."""

    def __init__(self, img):
        self.img = img
        m = img[..., 3] > 0
        h, w = m.shape
        ys = np.nonzero(m.any(1))[0]
        top, foot = ys.min(), ys.max()
        self.foot = foot
        xs = np.nonzero(m[foot - 3:foot + 1].any(0))[0]
        cx = int(round(xs.mean()))
        band = (max(0, cx - 7), min(w, cx + 8))
        # topo das pernas: subindo do pé, enquanto a faixa central tiver vão entre as pernas
        leg_top = foot
        for y in range(foot, top + (foot - top) // 2, -1):
            _, n = nd.label(m[y, band[0]:band[1]])
            if n >= 2:
                leg_top = y
            elif y < foot - 1:
                break
        leg_top = min(leg_top, foot - 2)
        self.leg_top = leg_top
        legs = np.zeros_like(m)
        legs[leg_top:, band[0]:band[1]] = m[leg_top:, band[0]:band[1]]
        # o vão entre as pernas (coluna vazia mais perto do centro) separa esquerda/direita
        gap = [x for x in range(band[0], band[1]) if not m[leg_top:foot + 1, x].any()]
        split = min(gap, key=lambda x: abs(x - cx)) if gap else cx
        self.cx = split
        self.leg_l = legs.copy()
        self.leg_l[:, split:] = False
        self.leg_r = legs.copy()
        self.leg_r[:, :split] = False
        # tronco: largura logo acima das pernas
        runs = np.nonzero(m[max(0, leg_top - 2)])[0]
        near = runs[np.abs(runs - split) <= 9] if len(runs) else runs
        tl, tr = (near.min(), near.max()) if len(near) else (split - 5, split + 5)
        neck = top + int(round((foot - top + 1) * HEAD_FRAC))
        self.neck = neck
        side = np.zeros_like(m)
        side[neck - 2:, :max(0, tl - 1)] = True
        side[neck - 2:, tr + 2:] = True
        side &= m & ~legs
        self.side = side                       # asas, cauda
        head = m.copy()
        head[neck:] = False
        head &= ~side
        self.head = head
        self.torso = m & ~head & ~side & ~legs

    def part(self, mask):
        return (self.img * mask[..., None]).astype(np.uint8)


def shift(a, dx, dy):
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = a[ys, xs]
    return out


def over(dst, src):
    m = src[..., 3] > 0
    dst = dst.copy()
    dst[m] = src[m]
    return dst


def pose(b, back, body=(0, 0), head=(0, 0), leg_l=(0, 0), leg_r=(0, 0), side=(0, 0)):
    """Monta um quadro movendo as partes (dx, dy). body move tronco+cabeça+asas;
    head/side somam a isso. Perna que ficou abaixo do corpo estica até ele."""
    bx, by = body
    legs = []
    for m, d in ((b.leg_l, leg_l), (b.leg_r, leg_r)):
        L = shift(b.part(m), d[0], d[1])
        top = b.leg_top + d[1]
        for k in range(1, d[1] - by + 1):     # o corpo subiu mais que a perna: estica
            y = top - k
            if 0 <= y and 0 <= top < L.shape[0]:
                L[y] = np.where(L[top][:, 3:4] > 0, L[top], L[y])
        legs.append(L)
    torso = shift(b.part(b.torso), bx, by)
    hd = shift(b.part(b.head), bx + head[0], by + head[1])
    sd = shift(b.part(b.side), bx + side[0], by + side[1])
    out = np.zeros_like(b.img)
    order = [legs[0], legs[1], torso, hd, sd] if back else [sd, legs[0], legs[1], torso, hd]
    for layer in order:
        out = over(out, layer)
    return out


# ─── efeitos ─────────────────────────────────────────────────────────────────
def disc(shape, c, r, cols):
    out = np.zeros(shape, np.uint8)
    h, w = shape[:2]
    for y in range(int(c[1] - r - 1), int(c[1] + r + 2)):
        for x in range(int(c[0] - r - 1), int(c[0] + r + 2)):
            if 0 <= x < w and 0 <= y < h:
                d = ((x - c[0]) ** 2 + (y - c[1]) ** 2) ** 0.5
                if d <= r:
                    out[y, x] = (cols[1] if d <= r * 0.5 else cols[0]) + (255,)
    return out


def claws(shape, c, vec, cols, k):
    out = np.zeros(shape, np.uint8)
    h, w = shape[:2]
    sx = -1 if vec[0] < 0 else 1          # três riscos diagonais, abertos para o lado do golpe
    for j in (-3, 0, 3):
        for t in range(-2, 3):
            x, y = int(c[0] + j + sx * t), int(c[1] + t)
            if 0 <= x < w and 0 <= y < h:
                out[y, x] = (cols[1] if (abs(t) < 2 and k == 0) else cols[0]) + (255,)
    return out


def pad(a, cx, foot):
    """Recorta a célula com o pé (cx, foot) no ANCHOR."""
    cell = np.zeros((CELL[1], CELL[0], 4), np.uint8)
    ox, oy = ANCHOR[0] - cx, ANCHOR[1] - 1 - foot
    h, w = a.shape[:2]
    y0, y1 = max(0, -oy), min(h, CELL[1] - oy)
    x0, x1 = max(0, -ox), min(w, CELL[0] - ox)
    cell[y0 + oy:y1 + oy, x0 + ox:x1 + ox] = a[y0:y1, x0:x1]
    return cell


# ─── animações (ritmo do chibi.py) ───────────────────────────────────────────
def step(vec, k):
    """Passada de tamanho k: de frente/costas o pé da frente desce na tela;
    nas diagonais e de lado anda na horizontal."""
    if vec[0] == 0:
        return (0, k)
    return (k * (1 if vec[0] > 0 else -1), 0)


def anim_rows(b, back, vec, glow):
    rows = {}
    fx_behind = vec[1] < 0
    fwd = (int(np.sign(vec[0])), int(np.sign(vec[1])))
    bk = (-fwd[0], -fwd[1])
    # parado (pose_idle): respira, o corpo desce 1 e asas/cauda sobem 1
    rows["idle"] = ([pose(b, back), pose(b, back, body=(0, 1), side=(0, -1))], 2, True)
    # andar (chibi WALK): passada, passagem com o pé direito no ar e corpo em cima,
    # passada invertida, passagem com o pé esquerdo no ar
    # andar em 6 quadros (padrão da receita): passada em cosseno, a perna que
    # vai à frente sobe 1 na passagem e o corpo sobe junto
    WL = (1, 1, 0, -1, -1, 0)
    walk = []
    for i in range(6):
        l, r = WL[i], -WL[i]
        up = i in (2, 5)
        walk.append(pose(b, back, body=(0, -1 if up else 0), head=(0, 1 if up else 0),
                         leg_l=(step(vec, l)[0], step(vec, l)[1] - (1 if i == 5 else 0)),
                         leg_r=(step(vec, r)[0], step(vec, r)[1] - (1 if i == 2 else 0)),
                         side=(-fwd[0] * l, 1 if up else 0)))
    rows["walk"] = (walk, 8, True)
    # correr em 6 quadros: passada maior, corpo e cabeça 1 px à frente,
    # asas/cauda para trás, perna que avança erguida, corpo sobe no meio
    RL = (2, 1, -1, -2, -1, 1)
    run = []
    for i in range(6):
        l, r = RL[i], -RL[i]
        up = i in (1, 4)
        run.append(pose(b, back, body=(fwd[0], -1 if up else 0), head=(fwd[0], 1 if up else 0),
                        leg_l=(step(vec, l)[0], step(vec, l)[1] - (1 if i in (4, 5) else 0)),
                        leg_r=(step(vec, r)[0], step(vec, r)[1] - (1 if i in (1, 2) else 0)),
                        side=(-fwd[0], -1)))
    rows["run"] = (run, 12, True)
    # garra (pose_claw): recua, avança soltando os riscos, avança mais, volta
    att = []
    steps = ((bk, None), (fwd, 0), ((2 * fwd[0], 2 * fwd[1]), 1), ((fwd[0], 0), None))
    for i, (lean, k) in enumerate(steps):
        fr = pose(b, back, body=lean, head=(fwd[0] if i == 2 else 0, 0), side=(-fwd[0], -1 if i == 0 else 0),
                  leg_l=step(vec, 1), leg_r=step(vec, -1))
        if k is not None:
            c = (b.cx + fwd[0] * 12 + lean[0], b.neck + 6 + fwd[1] * 4 + lean[1])
            fx = claws(fr.shape, c, vec, glow, k)
            fr = over(fx, fr) if fx_behind else over(fr, fx)
        att.append(fr)
    rows["attack"] = (att, 12, False)
    # magia: junta energia à frente do peito (o corpo sobe 1, asas abrem), solta no quadro 6
    cast = []
    radii = [1, 1.5, 2, 2.5, 3, 3.5, 4.5, 2]
    for i in range(chibi.CAST_FRAMES):
        up = -1 if 2 <= i <= 6 else 0
        fr = pose(b, back, body=(0, up), side=(0, -1 if i >= 3 else 0))
        c = (b.cx + fwd[0] * 8, b.neck + 4 + fwd[1] * 4 + up)
        fx = disc(fr.shape, c, radii[i], glow)
        cast.append(over(fx, fr) if fx_behind else over(fr, fx))
    rows["cast"] = (cast, 12, False)
    # dano (pose_hurt): clarão com a cabeça jogada para trás, depois recuo
    h0 = np.asarray(chibi.white_flash(Image.fromarray(pose(b, back, body=bk, head=bk))))
    rows["hurt"] = ([h0, pose(b, back, body=bk)], 10, False)
    # dash (F): corpo e cabeça bem à frente, asas/cauda para trás, passada aberta
    f2 = (2 * fwd[0], fwd[1])
    rows["dash"] = ([pose(b, back, body=fwd, head=fwd, side=(-fwd[0], -1), leg_l=step(vec, 2), leg_r=step(vec, -1)),
                     pose(b, back, body=f2, head=fwd, side=(-2 * fwd[0], -1), leg_l=step(vec, 2), leg_r=step(vec, -2))],
                    12, False)
    return rows


def run_frames(walk, vec):
    """Correr (Shift): os quadros de andar desenhados, com a parte de cima do
    corpo 1 px à frente (tronco inclinado) e o corpo subindo no meio do passo."""
    fx = int(np.sign(vec[0]))
    out = []
    for i, f in enumerate(walk):
        a = np.asarray(f, np.uint8).copy()
        ys = np.nonzero(a[..., 3].any(1))[0]
        if len(ys) and fx:
            cut = ys.min() + (ys.max() - ys.min()) * 55 // 100
            a[:cut] = shift(a[:cut], fx, 0)
        if i % (len(walk) // 2) == 1:
            a = shift(a, 0, -1)
        out.append(a)
    return out


def death_rows(b, glow):
    """pose_death: clarão, tomba 45°, deita (90°); depois se desfaz. Devolve
    quadros já com o pé em (b.cx, b.foot)."""
    R = 60                                       # tela grande em volta do pé para girar sem cortar

    def around_foot(img):
        big = np.zeros((2 * R, 2 * R, 4), np.uint8)
        h, w = img.shape[:2]
        oy, ox = R - b.foot, R - b.cx
        ys, xs = slice(max(0, -oy), min(h, 2 * R - oy)), slice(max(0, -ox), min(w, 2 * R - ox))
        big[ys.start + oy:ys.stop + oy, xs.start + ox:xs.stop + ox] = img[ys, xs]
        return Image.fromarray(big)

    def back_to(im, dx=0):
        out = np.zeros_like(b.img)
        a = np.asarray(im)
        h, w = out.shape[:2]
        for y, x in zip(*np.nonzero(a[..., 3])):
            ty, tx = y - R + b.foot, x - R + b.cx + dx
            if 0 <= ty < h and 0 <= tx < w:
                out[ty, tx] = a[y, x]
        return out

    body = around_foot(pose(b, False))
    flash = np.asarray(chibi.white_flash(Image.fromarray(pose(b, False, head=(-1, 0)))))
    tilt = body.rotate(-45, resample=Image.Resampling.NEAREST, center=(R, R))
    lie = body.rotate(-90, resample=Image.Resampling.NEAREST, center=(R, R))
    half = (b.foot - np.nonzero(b.img[..., 3].any(1))[0].min()) // 2
    lie_a = back_to(lie, -half)                  # deitado e centrado no lugar onde estava
    frames = [flash, back_to(tilt, -half // 3), lie_a]
    lie_img = Image.fromarray(lie_a)
    frames += [np.asarray(chibi.dissolve(lie_img, f, rise, 5 + k, glow[1]).convert("RGBA"))
               for k, (f, rise) in enumerate(chibi.DEATH_STEPS)]
    return frames


def load_view(st, name, el):
    a = np.asarray(Image.open(os.path.join(SRC, f"v_{st}_{name}.png")).convert("RGBA"))
    big = np.zeros((a.shape[0] + 24, a.shape[1] + 80, 4), np.uint8)   # margem para mover/tombar
    big[12:12 + a.shape[0], 40:40 + a.shape[1]] = a
    return recolor(big, el)


def walk_frames(st, d, el):
    """Quadros de andar desenhados (w_{st}_{folha}_{i}.png, de draco_walk_extract.py),
    já na célula; o pé fica na última linha, no meio."""
    sheet, mirror = WALK_SHEET[d]
    files = sorted(glob.glob(os.path.join(SRC, f"w_{st}_{sheet}_*.png")))
    out = []
    for f in files:
        a = recolor(np.asarray(Image.open(f).convert("RGBA")), el)
        if mirror:
            a = a[:, ::-1].copy()
        w = a.shape[1]
        cx = w - 1 - w // 2 if mirror else w // 2
        out.append(pad(a, cx, a.shape[0] - 1))
    return out


def build(st, el):
    glow = ELEMENTS[el]["glow"]
    cache, rows = {}, {}
    for d in ORDER:
        view, mirror, vec, back = DIRS[d]
        if (view, mirror) not in cache:
            a = load_view(st, view, el)
            cache[(view, mirror)] = Body(a[:, ::-1].copy() if mirror else a)
        b = cache[(view, mirror)]
        for action, (frames, fps, loop) in anim_rows(b, back, vec, glow).items():
            rows[f"{action}_{d}"] = ([pad(f, b.cx, b.foot) for f in frames], fps, loop)
    b = cache[("baixo", False)]
    rows["death"] = ([pad(f, b.cx, b.foot) for f in death_rows(b, glow)], 8, False)
    return rows


def write(bid, st, rows):
    cw, ch = CELL
    names = list(rows)
    cols = max(len(v[0]) for v in rows.values())
    sheet = Image.new("RGBA", (cw * cols, ch * len(names)), (0, 0, 0, 0))
    anims = {}
    for r, n in enumerate(names):
        imgs, fps, loop = rows[n]
        for c, im in enumerate(imgs):
            sheet.alpha_composite(Image.fromarray(np.asarray(im, np.uint8)), (c * cw, r * ch))
        anims[n] = {"row": r, "frames": len(imgs), "fps": fps, "loop": loop}
    idle = Image.fromarray(np.asarray(rows["idle_down"][0][0], np.uint8)).getbbox()
    sheet.save(os.path.join(OUT, bid + ".png"), optimize=True)
    man = {"id": bid, "cell": [cw, ch], "anchor": list(ANCHOR), "anims": anims,
           "generated_by": "tools/sprites/draco_ref.py", "species": "dragon", "stage": st,
           "body_height": ANCHOR[1] - idle[1], "kind": "body"}
    with open(os.path.join(OUT, bid + ".json"), "w") as f:
        json.dump(man, f, indent=1)
    return sheet


def strips(path, rows, only=None):
    """Conferência: uma linha por ação × direção, quadro a quadro, 3×."""
    names = [n for n in rows if only is None or any(n.startswith(o) for o in only)]
    out = Image.new("RGBA", (8 * 46, len(names) * 50), (124, 90, 90, 255))
    for r, n in enumerate(names):
        for c, im in enumerate(rows[n][0]):
            out.alpha_composite(Image.fromarray(np.asarray(im, np.uint8)).crop((19, 2, 65, 52)), (c * 46, r * 50))
    out.resize((out.width * 3, out.height * 3), Image.Resampling.NEAREST).save(path)


if __name__ == "__main__":
    sdir = sys.argv[sys.argv.index("--strips") + 1] if "--strips" in sys.argv else None
    for st in (2, 3):   # estágio 1: draco novo no Rig (tools/sprites/chibi.py dragon)
        for el in ELEMENTS:
            bid = f"dragon_{st}_{el}"
            rows = build(st, el)
            write(bid, st, rows)
            if sdir and el == "fogo":
                strips(os.path.join(sdir, f"{bid}.png"), rows)
            print(bid)
