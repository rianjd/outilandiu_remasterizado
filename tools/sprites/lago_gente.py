"""Gente da missão mina_do_lago, do boneco do jogo (chibi.py). Nada muda nas folhas que já existem: só camadas novas
da vaga "armor", na célula do humano, feitas das roupas que o gerador já tem (capa aberta, xale, tiara).
  capa_simples    equip/capa_simples_dude: a capa aberta de lã com que o príncipe anda escondido
  capa_principe   equip/capa_principe_dude: a mesma capa, em vinho, com barra e fecho de ouro
  xale_rainha     equip/xale_rainha_dude: xale de lã clara sobre os ombros e os braços
  aro_rainha      equip/aro_rainha_dude: diadema fino, por cima do cabelo (vaga "helmet")
Uso: .venv/bin/python -B tools/sprites/lago_gente.py [nomes]          grava as folhas
     .venv/bin/python -B tools/sprites/lago_gente.py previa <png>     monta a prancha pelo que está em events.json"""
import json
import math
import os
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
sys.path[:0] = [os.path.join(RAIZ, "tools/sprites"), os.path.join(RAIZ, "tools/world")]
import numpy as np  # noqa: E402
import chibi as C  # noqa: E402
import amanda_gente as A  # noqa: E402

LA = C.ramp((112, 98, 82), (80, 68, 62), (134, 118, 98))
VINHO = C.ramp((122, 50, 58), (86, 36, 48), (146, 68, 70))
OURO = C.ramp((196, 158, 84), (146, 108, 62), (222, 194, 124))
LILAS = C.ramp((186, 176, 178), (146, 134, 146), (208, 200, 198))


def capa(cor, fecho, barra=None):
    def fn(rig, pose):
        C._cloth(rig, pose, {"kind": "capuz_aberto", "colors": cor, "hem": .5, "arm_fold": False}, "capa")
        sx, sy = rig.o["shoulder"][:2]
        y, z = sy + pose.get("bob", 0.0) - .9, rig.o["torso"][2] + .7
        if barra:                                                     # galão na beira da capinha
            for s in (-1, 1):
                rig.capsule((s * .9, y, z), (s * (sx * .8), y - 1.5, z * .8), .34, barra, bias=1.5, group="galao", shade=False)
        rig.ellipsoid((0, y + .1, z + .1), (.75, .7, .5), fecho, bias=1.6, group="fecho", shade=False)
    return fn


def rainha(rig, pose):
    """xale de lã clara caído dos ombros até o cotovelo, fechado no peito, e um aro fino de ouro por cima do coque"""
    (sx, sy), (_, _, tz) = rig.o["shoulder"][:2], rig.o["torso"]
    y, w = sy + pose.get("bob", 0.0), C.hair_wind(pose)
    rig.ellipsoid((0, y - 1.1, -0.1), (sx + 1.5, 1.8, tz + 0.7), LILAS, bias=2.3, group="xale")
    for s in (-1, 1):                                              # cai sobre o braço de cima; as pontas cruzam na frente
        rig.ellipsoid((s * (sx + .6), y - 1.6, .1), (1.4, 2.6, 1.6), LILAS, bias=6.0, group="xale%d" % s)
        rig.capsule((s * 0.4, y - 2.3, tz + 0.5), C.add((s * 1.1, y - 4.8, tz + 0.5), C.mul(w, 0.3)), 0.6, LILAS, bias=2.9, group="ponta%d" % s)
    baixo = max(0.6, y - 7.4)
    rig.poly([(-sx - 1.2, y - 0.8, -tz * 0.6), (sx + 1.2, y - 0.8, -tz * 0.6), (sx + 1.0, y - 3.8, -tz * 0.8),
              C.add((0, baixo, -tz - 0.9), C.mul(w, 0.5)), (-sx - 1.0, y - 3.8, -tz * 0.8)], LILAS, bias=1.6, group="xale")


def aro(rig, pose):
    """diadema: aro fino de ouro por cima do cabelo, com uma ponta na testa"""
    r, hy, n = rig.o["head_r"], rig.head_c[1], 12
    pts = [(math.sin(t) * r * 1.06, hy + r * .5, math.cos(t) * r * 1.06) for t in [math.pi * .9 * (k / n - .5) for k in range(n + 1)]]
    for p, q in zip(pts, pts[1:]):
        rig.capsule(p, q, .34, OURO, bias=1.2, head_off=1.3, group="aro", shade=False)
    if rig._face_visible():
        rig.dots([(0, hy + r * .74, r * 1.0)], OURO[2], head_off=1.4)


# nome -> (folha do corpo, cabelo que passa por cima, roupa do gerador, desenho)
NOVAS = {"capa_simples": ("dude", "longo_m", None, capa(LA, C.ramp((120, 116, 112), (84, 80, 82)))),
         "capa_principe": ("dude", "longo_m", None, capa(VINHO, OURO, OURO)),
         "xale_rainha": ("dude_f_vestido", "longo", C._fem_outfit("vestido"), rainha),
         "aro_rainha": ("dude_f_vestido", "longo", C._fem_outfit("vestido"), aro)}


def grava(nome):
    corpo, cabelo, roupa, desenho = NOVAS[nome]
    rig = C.SPECIES["dude"]["make"](1)
    if roupa:
        roupa(rig)
    rig.o["extras"] = tuple(rig.o["extras"]) + (C.hair_style_fn(cabelo),)
    r = A.linhas(rig, C.SPECIES["dude"], {"item": desenho})["item"]
    C._write(nome + "_dude", "equip", r, A.caixa(corpo), {"species": "dude", "slot": "helmet" if nome == "aro_rainha" else "armor", "kind": "item", "generated_by": "tools/sprites/lago_gente.py"})
    if nome == "aro_rainha":
        palidez()


PALIDA = {(222, 180, 146): (228, 211, 197), (184, 136, 112): (192, 168, 162)}      # pele da folha -> pele de quem não vê o sol
OLHO, OLHEIRA, OLHEIRA2 = (34, 30, 44), (160, 130, 146), (204, 184, 180)


def palidez():
    """a doença da rainha vai na folha do aro (a de cima de todas): pele pálida no rosto e nas mãos, e a olheira embaixo do olho"""
    from PIL import Image
    pasta = os.path.join(RAIZ, "images/sprites")
    le = lambda f: np.array(Image.open(os.path.join(pasta, f + ".png")).convert("RGBA"))
    meta = json.load(open(os.path.join(pasta, "equip/aro_rainha_dude.json")))
    corpo = json.load(open(os.path.join(pasta, "dude_f_vestido.json")))
    cw, ch = meta["cell"]
    folha, base = le("equip/aro_rainha_dude"), le("dude_f_vestido")
    camadas = [("equip/hair_dude_f_vestido_longo"), ("equip/xale_rainha_dude")]
    camadas = [(json.load(open(os.path.join(pasta, f + ".json")))["anims"], le(f)) for f in camadas]
    for nome, a in meta["anims"].items():
        if nome not in corpo["anims"]:
            continue
        w = a["frames"] * cw
        corta = lambda im, q: im[q["row"] * ch:(q["row"] + 1) * ch, :w]
        v = corta(base, corpo["anims"][nome]).copy()
        for an, im in camadas:
            c = corta(im, an[nome])
            v[c[..., 3] > 0] = c[c[..., 3] > 0]
        alvo = corta(folha, a)
        livre = alvo[..., 3] == 0
        pele = np.zeros(livre.shape, bool)
        for de, para in PALIDA.items():
            m = (v[..., :3] == de).all(-1) & (v[..., 3] > 0) & livre
            alvo[m] = (*para, 255)
            pele |= m
        olho = (v[..., :3] == OLHO).all(-1) & (v[..., 3] > 0)
        pe = olho & ~np.roll(olho, -1, 0)                                            # última linha de cada olho
        alvo[np.roll(pe, 1, 0) & pele] = (*OLHEIRA, 255)
        lado = (np.roll(np.roll(pe, 1, 0), 1, 1) | np.roll(np.roll(pe, 1, 0), -1, 1)) & pele & ~np.roll(pe, 1, 0)
        alvo[lado] = (*OLHEIRA2, 255)
    Image.fromarray(folha).save(os.path.join(pasta, "equip/aro_rainha_dude.png"), optimize=True)


# ─── prancha ─────────────────────────────────────────────────────────────────
VESTE = {"visit_baltar": "gibao_couro", "visit_rapaz_capa": "capa_simples", "visit_teodoro": "capa_principe", "visit_isaura": "xale_rainha"}
VISTAS = ("down", "down_right", "right", "up_right", "up", "up_left", "left", "down_left")


def previa(saida):
    import amanda_gente_previa as V
    from PIL import Image, ImageDraw, ImageFont
    ev = {v["id"]: v for v in json.load(open(os.path.join(RAIZ, "data/world/events.json")))["visitantes"] if v.get("id") in VESTE}
    fonte = ImageFont.truetype("DejaVuSans.ttf", 24)
    Z, CW = 7, 50
    o = Image.new("RGB", (2 * 720 + 30, 2 * 520 + 20), (30, 30, 38))
    d = ImageDraw.Draw(o)
    for i, (vid, veste) in enumerate(VESTE.items()):
        v = ev[vid]
        k = v["look"]
        fem = v["sex"] == "f"
        corpo = "_".join(x for x in ("dude", "f" if fem else "", k["outfit"]) if x)
        cab = "equip/hair_%s%s" % (corpo, "_" + k["hair_style"])
        V.QUEM[vid] = ("dude", dict({a: b for a, b in k.items() if a not in ("hair", "hair_style", "outfit")}, rgb=k.get("hair")), [corpo, cab, "equip/%s_dude" % veste] + ["equip/aro_rainha_dude"] * (vid == "visit_isaura"))
        X, Y = 10 + (i % 2) * 730, 10 + (i // 2) * 525
        f = Image.new("RGBA", (CW * 2, 46), (132, 146, 96, 255))
        V.poe(f, vid, "idle_down", 25, 41)
        V.poe(f, vid, "idle_down_left", 74, 41)
        o.paste(f.convert("RGB").resize((f.width * Z, f.height * Z), 0), (X + 10, Y))
        g = Image.new("RGBA", (233, 46), (132, 146, 96, 255))
        for j, w in enumerate(("right", "up_right", "up", "up_left", "left")):
            V.poe(g, vid, "idle_" + w, 15 + 29 * j, 41)
        for j in range(3):
            V.poe(g, vid, "walk_down_left", 160 + 29 * j, 41, (0, 2, 4)[j])
        o.paste(g.convert("RGB").resize((700, 46 * 3), 0), (X + 10, Y + 46 * Z + 10))
        d.text((X + 14, Y + 46 * Z + 10 + 46 * 3 + 8), v["nome"] + ", %d anos" % v["age"], fill=(240, 238, 230), font=fonte)
    o.save(saida)


if __name__ == "__main__":
    if sys.argv[1:2] == ["previa"]:
        previa(sys.argv[2])
    else:
        for n in sys.argv[1:] or NOVAS:
            grava(n)
