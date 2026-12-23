"""Comércio da cidade murada: uma tabela só (tipo de loja -> quem atende e o
ícone) e a arte da barraca, composta de peças do jogo. As placas são a folha
images/pack/placas.png (tools/world/pack_modelos.py).
O que cada tipo vende está em configs/ShopConfig.gd (mesmos nomes de tipo).

  barraca: água de telhado do casarão (houses.png), montantes do sobrado,
           balcão de tábuas do piso (room_common.png), mercadoria = ícones.

    .venv/bin/python tools/world/shops.py previa.png
"""
import colorsys
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ITEMS = os.path.join(ROOT, "images", "items")

# tipo -> (papel de quem atende, ícone da placa, mercadoria na barraca)
KINDS = {
    "merchant": ("merchant", "icons/bolsa", ("icons/tocha", "icons/mapa", "icons/bolsa")),
    "blacksmith": ("blacksmith", "icons/lingote_ferro", ()),
    "armas": ("blacksmith", "equip/espada_ferro", ()),
    "armaduras": ("blacksmith", "equip/elmo_cavaleiro", ()),
    "arcos": ("merchant", "equip/arco_curto", ()),
    "magia": ("merchant", "icons/grimorio_agua", ()),
    "roupas": ("merchant", "icons/tecido_vermelho", ()),
    "ferramentas": ("merchant", "equip/machado", ()),
    "healer": ("healer", "icons/coracao", ()),
    "pocoes": ("healer", "icons/pocao_azul", ()),
    "innkeeper": ("innkeeper", "icons/caneca_cerveja", ()),
    "peixaria": ("merchant", "icons/peixe", ("icons/peixe", "icons/peixe_assado", "icons/peixe")),
    "verduras": ("merchant", "icons/nabo", ("icons/nabo", "icons/trigo", "icons/nabo")),
    "sementes": ("merchant", "icons/algibeira", ("icons/algibeira", "icons/trigo", "icons/algibeira")),
    "ervas": ("merchant", "icons/erva", ("icons/erva", "icons/cogumelo_azul", "icons/mandragora")),
    "couros": ("merchant", "icons/couro", ("icons/couro", "icons/tora", "icons/osso")),
}
USE = {"merchant": "shop", "innkeeper": "inn", "healer": "clinic", "blacksmith": "forge"}   # NpcManager.WORK_USE
STALL_W = 80
TONES = ("barro", "madeira", "ardosia")


def _icon(name):
    """ícone recortado, sem o contorno escuro"""
    a = np.array(Image.open(os.path.join(ITEMS, name + ".png")).convert("RGBA"))
    for _ in range(2):
        on = np.pad(a[..., 3] > 0, 1)
        edge = ~(on[:-2, 1:-1] & on[2:, 1:-1] & on[1:-1, :-2] & on[1:-1, 2:])
        a[edge & (a[..., :3].astype(int).sum(2) < 170)] = 0
    im = Image.fromarray(a)
    return im.crop(im.getbbox())


def _over(o, im, cx, foot):
    o.alpha_composite(im, (int(cx - im.width // 2), int(foot - im.height)))


def _front(w, tone):
    """água da frente do casarão (grand_red): só telha inteira repetida (60 px = 5 telhas), no tom"""
    import tharion as T
    day, _, meta, _ = T.TS.build_base()
    T.TS.STYLES["_tharion"] = dict(T.TS.STYLES["capital"], roof=T.TONES[tone], shutter=T.TONES[tone])
    x, y, rw, rh = next(v for v in meta["variants"] if v["id"] == "grand_red")["parts"][0]["rect"]
    a = T.TS.recolor(day[y:y + rh, x:x + rw], "_tharion")[0][:142]
    o = np.concatenate([a[:, 130:190]] * (w // 60 + 1), 1)[:, :w]
    # filetes que o recolor deixou cor de barro: mesmo claro/escuro, no tom da telha
    h0, s0, _, _ = T.TONES[tone]
    for y, x in zip(*np.nonzero((o[..., 3] > 0) & (o[..., 0].astype(int) - o[..., 2] > 14))):
        o[y, x, :3] = [round(v * 255) for v in colorsys.hls_to_rgb(h0 / 360, colorsys.rgb_to_hls(*(o[y, x, :3] / 255))[1], s0)]
    return o


def stall(kind, tone):
    """barraca 80x72: telhado, dois montantes e balcão; o vão mostra quem atende"""
    import tharion as T
    a = T._source(tone)[0]
    post = a[np.r_[219:260, 219:260], 80:85]
    floor = np.array(Image.open(os.path.join(ROOT, "images", "interior", "room_common.png")).convert("RGBA"))[84:98, 40:40 + STALL_W - 8]
    roof = _front(STALL_W, tone)
    roof = roof[np.flatnonzero(roof[..., 3].all(1))[-1] - 24:][:25]
    o = np.zeros((72, STALL_W, 4), np.uint8)
    for x in (3, STALL_W - 8):
        o[20:72, x:x + 5] = post[:52]
    o[56:70, 4:STALL_W - 4] = floor
    o[54:56, 2:STALL_W - 2] = a[232, 55]                  # tampo claro (madeira da janela)
    o[54:55, 2:STALL_W - 2] = a[230, 30]
    o[:25] = roof
    o[25:28] = a[216, 30]                                  # viga do beiral
    im = Image.fromarray(o)
    for i, n in enumerate(KINDS[kind][2]):
        ic = _icon(n)
        _over(im, ic, 16 + 24 * i, 66)
    return im


if __name__ == "__main__":
    cv = Image.new("RGBA", (620, 90), (88, 120, 64, 255))
    for i, k in enumerate(k for k in KINDS if KINDS[k][2]):
        cv.alpha_composite(stall(k, TONES[i % 3]), (10 + 100 * i, 10))
    cv.resize((1240, 180), 0).convert("RGB").save(sys.argv[1])
