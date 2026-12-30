"""Prova da gente da missão da Amanda: gente.png e gente.gif, com as cores do look trocadas como o jogo troca.
Uso: .venv/bin/python -B tools/sprites/amanda_gente_previa.py <pasta>"""
import colorsys
import json
import os
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
sys.path[:0] = [os.path.join(RAIZ, "tools/world")]
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
import amanda_dentro_previa as P  # noqa: E402

ESP = json.load(open(os.path.join(RAIZ, "data/world/especies.json")))
OITO = ("down", "down_left", "left", "up_left", "up", "up_right", "right", "down_right")
GELO = "equip/gelo_glaciani_"
AMANDA = dict(pele="clara", olhos="avela", cor_roupa="azul_cinza", rgb=[0.40, 0.31, 0.24])
ORLA = dict(pele="escuro", cor_crista="acinzentado", olhos="azul")
TEO = dict(pele="vivo", cor_crista="vivo", olhos="preto")
NIVE = dict(pele="natural", cor_crista="claro", olhos="preto")
QUEM = {
    "amanda": ("mage", AMANDA, ["mage_1", "equip/hair_mage_1_longo", "equip/xale_vermelho_mage"]),
    "ajoelhada": ("mage", AMANDA, ["amanda_ajoelhada"]),
    "maga": ("mage", dict(pele="rosada", rgb=[0.4, 0.4, 0.42]), ["mage_1", "equip/hair_mage_1_chanel"]),
    "orla": ("glaciani", ORLA, ["glaciani_f", GELO + "f_lanca", "equip/gibao_couro_glaciani"]),
    "teo": ("glaciani", TEO, ["glaciani_cajado", GELO + "ourico", "equip/lanca_vigia_glaciani_cajado"]),
    "teo_cai": ("glaciani", TEO, ["morte/glaciani", "morte/gelo_glaciani_ourico", "morte/lanca_vigia_glaciani"]),
    "nive": ("glaciani", NIVE, ["glaciani_crianca"]),
    "comum": ("glaciani", {}, ["glaciani_f", GELO + "f_leque"]),
}


def tabela(especie, look):
    """Aparencia.tabela: cor da folha -> cor nova."""
    hexa = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    out = {}
    for t, d in ESP["especies"][especie]["varia"].items():
        op = {o[0]: o[2] for o in d.get("opcoes", ESP["tons"]) if len(o) > 2}
        rgb = look.get("rgb") if t == "cor_cabelo" else None
        if not d["de"] or not (rgb or look.get(t) in op):
            continue
        for rampa in d["de"]:
            base = hexa((rampa if d.get("estagios") else d["de"][0])[0])
            for c in map(hexa, rampa):
                v = op.get(look.get(t))
                if rgb:
                    n = [a * f * 1.6 for a, f in zip(c, rgb)]
                elif isinstance(v, str):
                    n = [a * p / max(b, 1) for a, p, b in zip(c, hexa(v), base)]
                else:
                    h, s, b = colorsys.rgb_to_hsv(*(x / 255 for x in c))
                    n = [255 * x for x in colorsys.hsv_to_rgb(h, min(s * v[0], 1), min(b * v[1], 1))]
                out[c] = tuple(min(255, round(x)) for x in n)
    return out


def tira(quem, acao, k=0, tam=(96, 84), pe=16):
    esp, look, folhas = QUEM[quem]
    t = Image.new("RGBA", tam)
    for f in folhas:
        if acao not in json.load(open(os.path.join(P.SPR, f + ".json")))["anims"]:
            continue
        im, a, _q = P.quadro(f, acao, k)
        c = Image.new("RGBA", tam)
        c.paste(im, (tam[0] // 2 - a[0], tam[1] - pe - a[1]))
        t.alpha_composite(c)
    v = np.array(t)
    n = v.copy()
    for de, para in tabela(esp, look).items():
        n[(v[..., :3] == de).all(-1) & (v[..., 3] > 0), :3] = para
    return Image.fromarray(n)


def poe(t, quem, acao, x, y, k=0, a=8):
    P.sombra(t, x, y, a, 3)
    im = tira(quem, acao, k)
    t.alpha_composite(im, (x - 48, y - 68))


def grama(w, h):
    g = Image.open(os.path.join(RAIZ, "images/pack/Grass.png")).convert("RGBA")
    c = np.array(g)[..., :3].reshape(-1, 3)[np.array(g)[..., 3].reshape(-1) == 255]
    cor = np.median(c, 0)
    r = np.random.default_rng(4).normal(0, 1, (h // 2 + 1, w // 2 + 1)).repeat(2, 0).repeat(2, 1)[:h, :w]
    return Image.fromarray(np.dstack([np.clip(cor * (1 + 0.035 * np.round(r)[..., None]), 0, 255), np.full((h, w), 255)]).astype(np.uint8))


def campo(k=0, acao="chora_down_right", w=360, h=250):
    t = grama(w, h)
    m = json.load(open(os.path.join(RAIZ, "images/pack/campo_amanda.json")))["variants"]
    v = next(x for x in m if x["id"] == "marca_queimada")
    x, y, a, b = v["rect"]
    t.alpha_composite(Image.open(os.path.join(RAIZ, "images/pack/campo_amanda.png")).convert("RGBA").crop((x, y, x + a, y + b)), (18, 14))
    poe(t, "ajoelhada", acao, 92, 122, k, 11)
    return t


def morna():
    import amanda_dentro as D
    s = D.exporta()[0]                                     # grava de novo as mesmas folhas dos interiores
    t = P.monta(D, s)
    poe(t, "orla", "idle_down_left", 400, 238)
    poe(t, "comum", "idle_right", 318, 224)
    poe(t, "teo", "idle_down_left", 594, 184)
    poe(t, "nive", "idle_right", 468, 206, 0, 6)
    P.sombra(t, 540, 232, 15, 4)
    t.alpha_composite(tira("teo_cai", "desmaio_left", 6), (540 - 48, 232 - 68))
    return t


def main(pasta):
    fonte = ImageFont.truetype("DejaVuSans.ttf", 22)
    W, z = 1960, 3
    o = Image.new("RGB", (W, 2490), (30, 30, 38))
    d = ImageDraw.Draw(o)
    diz = lambda x, y, tx: d.text((x, y), tx, fill=(240, 238, 230), font=fonte)
    chao = (132, 146, 96, 255), (150, 160, 176, 255)

    def fila(y, tx, itens, cor, passo=72, x=10):
        diz(x, y, tx)
        f = Image.new("RGBA", (passo * len(itens), 78), chao[cor])
        for i, (q, a, k) in enumerate(itens):
            poe(f, q, a, passo * i + passo // 2, 68, k, 6 if q == "nive" else 13 if q == "teo_cai" else 8)
        o.paste(f.convert("RGB").resize((f.width * z, f.height * z), 0), (x, y + 30))
    pe = lambda q: [(q, "idle_" + v, 0) for v in OITO]
    fila(4, "Amanda, e uma maga comum ao lado", pe("amanda") + [("maga", "idle_down", 0)], 0)
    fila(276, "Amanda chorando (8 direções) e um puxão de ar", [("ajoelhada", "chora_" + v, 0) for v in OITO] + [("ajoelhada", "chora_down", 4)], 0)
    fila(548, "Amanda levantando", [("ajoelhada", "levanta_" + v, k) for v in ("down",) for k in range(8)], 0)
    fila(820, "Orla, e uma glaciani comum ao lado", pe("orla") + [("comum", "idle_down", 0)], 1)
    fila(1092, "Teo com a lança", pe("teo") + [("comum", "idle_down", 0)], 1)
    fila(1364, "Teo desmaiando (levantar é a mesma, de trás para a frente)", [("teo_cai", "desmaio_left", k) for k in range(7)] + [("teo_cai", "desmaio_right", 6), ("teo_cai", "desmaio_down", 6)], 1)
    fila(1636, "Nive, 7 anos, ao lado de uma adulta", pe("nive") + [("comum", "idle_down", 0)], 1)
    a = campo().convert("RGB")
    b = morna().crop((230, 60, 710, 330)).convert("RGB")
    diz(10, 1908, "Na marca do campo e na Casa Morna")
    o.paste(a.resize((a.width * 2, a.height * 2), 0), (10, 1940))
    o.paste(b.resize((b.width * 2, b.height * 2), 0), (760, 1940))
    o.save(os.path.join(pasta, "gente.png"))

    ims = []
    n = {q: P.quadro(f, a)[2] for q, f, a in (("chora", "amanda_ajoelhada", "chora_down_left"), ("lev", "amanda_ajoelhada", "levanta_down_right"), ("cai", "morte/glaciani", "desmaio_left"))}
    linha = lambda a: [k for k, t in enumerate(a.get("times") or [1] * a["frames"]) for _ in range(max(1, round(t * 20 / a["fps"])))]
    ch, lv, ca = linha(n["chora"]), linha(n["lev"]), linha(n["cai"])
    am = [("chora", k) for k in ch * 2] + [("levanta", k) for k in lv] + [("levanta", 7)] * 14
    te = [("desmaio", k) for k in ca] + [("desmaio", 6)] * 24 + [("desmaio", k) for k in ca[::-1]] + [("desmaio", 0)] * 10
    fc = {}
    for i in range(len(am)):
        t = Image.new("RGBA", (460, 170), chao[1])
        if am[i] not in fc:
            fc[am[i]] = campo(am[i][1], am[i][0] + "_down_right").crop((8, 40, 168, 180))
        t.paste(fc[am[i]], (4, 15))
        for j, v in enumerate(("down", "left", "up_left")):
            poe(t, "nive", "walk_" + v, 200 + 48 * j, 80, int(i * 8 / 20) % 6, 6)
        poe(t, "comum", "walk_left", 350, 80, int(i * 8 / 20) % 6)
        q, k = te[i % len(te)]
        poe(t, "teo_cai", q + "_left", 250, 152, k, 13)
        poe(t, "orla", "idle_down", 360, 152, int(i / 10) % 2)
        ims.append(t.convert("RGB").resize((1380, 510), 0))

    ims = [im.quantize(255, dither=0) for im in ims]
    ims[0].save(os.path.join(pasta, "gente.gif"), save_all=True, append_images=ims[1:], duration=50, loop=0)
    print(o.size, len(ims))


if __name__ == "__main__":
    main(sys.argv[1])
