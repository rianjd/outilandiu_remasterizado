"""Humano desenhado à mão a partir da referência do usuário (2026-12-16,
assets_src/ref_humans.png): cabeça grande, olho de 2 px com brilho, cabelo
espetado, túnica com cinto e fivela, pés afastados. Sem contorno: a borda é o
tom de sombra da própria peça. ~30 px de altura (escala do mundo).

Cada vista é um mapa de letras; o cabelo sai numa camada à parte (o capacete
esconde). Esquerda = direita espelhada.

uso: python tools/sprites/ref_human.py [saida_preview.png]
"""
import sys
from PIL import Image

PAL = {
    "K": (240, 176, 150), "k": (206, 128, 112),             # pele
    "H": (150, 110, 96), "h": (108, 72, 70), "i": (184, 146, 128),   # cabelo
    "T": (168, 92, 72), "t": (124, 60, 56), "u": (196, 122, 92),     # túnica
    "P": (120, 64, 58), "p": (88, 44, 46),                  # calça
    "B": (92, 52, 48), "b": (64, 34, 38),                   # bota
    "L": (72, 38, 40), "W": (236, 222, 206),                # cinto, fivela
    "E": (52, 30, 40), "e": (250, 240, 230),                # olho, brilho
}
HAIR = set("Hhi")

DOWN = [
    ".....H....H.......",
    ".....HH..HiH..H...",
    "....HiiHHiiHHHH...",
    "...HiiiiiiiiiiHH..",
    "..HHiiiHHiiiiHHHh.",
    "..HHHHHHHHHHHHHHh.",
    "..HHHHKHHHHHKHHHh.",
    "..hKhhhKKKKhhhKKh.",
    ".kKKKeEKKKKeEKKKk.",
    ".kKKKEEKKKKEEKKKk.",
    "..kKKKKKKKKKKKKk..",
    "..kKKKKKKKKKKKKk..",
    "...kkKKKKKKKKkk...",
    "......tTTTTt......",
    "...uuTTTTTTTTuu...",
    ".uuTTTTTTTTTTTTuu.",
    ".TTtTTTTTtTTTTtTT.",
    ".TTtTTTTTtTTTTtTT.",
    ".ttTtTTTTtTTTTtTt.",
    ".ttLLLLLWWLLLLLtt.",
    ".KKTTTTTtTTTTTTKK.",
    ".kkTTTTTtTTTTTTkk.",
    "...tTTTTtTTTTTt...",
    "...tttttttttttt...",
    "....PPPP..PPPP....",
    "....PPPp..PPPp....",
    "....pPPp..pPPp....",
    "...BBBBb..BBBBb...",
    "...BBBBb..BBBBb...",
    "...bbbbb..bbbbb...",
]

UP = [
    ".....H....H.......",
    ".....HH..HiH..H...",
    "....HiiHHiiHHHH...",
    "...HiiiiiiiiiiHH..",
    "..HHiiiHHiiiiHHHh.",
    "..HHHHHHHHHHHHHHh.",
    "..HHHHHHHHHHHHHHh.",
    "..HHHHHHHHHHHHHHh.",
    ".kHHHHHHHHHHHHHHk.",
    ".kHHHHHHHHHHHHHHk.",
    "..hHHHHHHHHHHHHh..",
    "..hhHHHHHHHHHHhh..",
    "...kkhhhhhhhhkk...",
    "......tTTTTt......",
    "...uuTTTTTTTTuu...",
    ".uuTTTTTTTTTTTTuu.",
    ".TTtTTTTTTTTTTtTT.",
    ".TTtTTTTTTTTTTtTT.",
    ".ttTtTTTTTTTTTtTt.",
    ".ttLLLLLLLLLLLLtt.",
    ".KKTTTTTTTTTTTTKK.",
    ".kkTTTTTTTTTTTTkk.",
    "...tTTTTTTTTTTt...",
    "...tttttttttttt...",
    "....PPPP..PPPP....",
    "....PPPp..PPPp....",
    "....pPPp..pPPp....",
    "...BBBBb..BBBBb...",
    "...BBBBb..BBBBb...",
    "...bbbbb..bbbbb...",
]

RIGHT = [
    "......H..H........",
    ".....HiHHiH.......",
    "....HiiiiiiH......",
    "...HiiiiiiiiH.....",
    "..HHiiiiiiiiiH....",
    "..HHHHHHHHHHHHH...",
    "..HHHHHHHHKHHKKH..",
    "..hHHHHHKKKKhhhK..",
    "..hHHkkKKKKKeEKK..",
    "..hHHkkKKKKKEEKK..",
    "..hHHKKKKKKKKKKK..",
    "...hKKKKKKKKKKk...",
    "....kkKKKKKKkk....",
    ".......tTTt.......",
    "......uTTTTTu.....",
    ".....tttTTTTT.....",
    ".....ttTTTTTTT....",
    ".....ttTTTtTTT....",
    ".....ttTTTtTTt....",
    ".....LLTTTtLLL....",
    ".....ttKKKtTTt....",
    ".....tTkkktTTt....",
    ".....tTTTTTTTt....",
    ".....ttttttttt....",
    "......PPP.PPP.....",
    "......PPp.pPP.....",
    "......pPp.pPP.....",
    ".....BBBb.BBBB....",
    ".....BBBb.BBBBB...",
    ".....bbbb.bbbbb...",
]

VIEWS = {"down": DOWN, "up": UP, "right": RIGHT}
LEG_TOP = 24          # linhas daqui para baixo são pernas
W, H = 18, 30


def _check():
    for name, rows in VIEWS.items():
        assert len(rows) == H, (name, len(rows))
        for y, r in enumerate(rows):
            assert len(r) == W, (name, y, len(r), r)


def grid_img(rows, hair):
    """hair=True: só o cabelo; False: o corpo (cabelo vira couro cabeludo onde
    cobre a cabeça, some onde é só espeto)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch == ".":
                continue
            if (ch in HAIR) != hair:
                continue
            px[x, y] = PAL[ch] + (255,)
    if not hair:          # couro cabeludo sob o cabelo (capacete cobre)
        for y, r in enumerate(rows[:LEG_TOP]):
            for x, ch in enumerate(r):
                if ch in HAIR and y >= 3 and 3 <= x <= W - 4:
                    px[x, y] = PAL["K" if y >= 5 else "k"] + (255,)
    return img


def walk_frame(img, view, i):
    """4 quadros: 0 e 2 neutros; 1 e 3 um pé erguido / passo e o corpo desce 1 px."""
    if i % 2 == 0:
        return img
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    top = img.crop((0, 0, W, LEG_TOP))
    legs = img.crop((0, LEG_TOP, W, H))
    if view == "right":
        a = legs.crop((0, 0, 9, H - LEG_TOP))       # perna de trás
        b = legs.crop((9, 0, W, H - LEG_TOP))       # perna da frente
        da, db = (-1, 1) if i == 1 else (1, -1)
        out.alpha_composite(a, (max(0, da), LEG_TOP))
        out.alpha_composite(b, (9 + db, LEG_TOP))
    else:
        left = legs.crop((0, 0, 9, H - LEG_TOP))
        right = legs.crop((9, 0, W, H - LEG_TOP))
        up_l = i == 1
        out.alpha_composite(left, (0, LEG_TOP - (1 if up_l else 0)))
        out.alpha_composite(right, (9, LEG_TOP - (0 if up_l else 1)))
    out.alpha_composite(top, (0, 1))
    return out


def frames(view, hair):
    rows = VIEWS["right" if view == "left" else view]
    base = grid_img(rows, hair)
    fr = [walk_frame(base, "right" if view in ("left", "right") else view, i) for i in range(4)]
    if view == "left":
        fr = [f.transpose(Image.Transpose.FLIP_LEFT_RIGHT) for f in fr]
    return fr


def preview(path):
    z, pad = 5, 4
    dirs = ["down", "right", "up", "left"]
    cw, chh = W + pad * 2, H + pad * 2
    out = Image.new("RGBA", (cw * 4 * z, chh * 4 * z), (118, 150, 92, 255))
    for r, d in enumerate(dirs):
        body, hair = frames(d, False), frames(d, True)
        for c in range(4):
            cell = Image.new("RGBA", (cw, chh), (0, 0, 0, 0))
            cell.alpha_composite(body[c], (pad, pad))
            cell.alpha_composite(hair[c], (pad, pad))
            out.alpha_composite(cell.resize((cw * z, chh * z), Image.Resampling.NEAREST), (c * cw * z, r * chh * z))
    out.save(path)


if __name__ == "__main__":
    _check()
    preview(sys.argv[1] if len(sys.argv) > 1 else "ref_human_preview.png")
