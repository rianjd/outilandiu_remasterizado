"""Gente da missão da Amanda, do boneco do jogo (chibi.py). Nada muda nas folhas que já existem.
  xale      equip/xale_vermelho_mage: xale nos ombros, por baixo do cabelo longo (camada, mesma célula do mago)
  ajoelha   amanda_ajoelhada: corpo do mago com o cabelo longo e o xale na mesma folha, nas cores de fábrica
            (o look troca as cores): "chora" (laço) e "levanta" (ajoelhada até o parado da folha comum)
  lanca     equip/lanca_vigia_glaciani, a da mão (_cajado) e a da queda (morte/): lança da Casa Morna
  nive      glaciani_crianca: corpo de criança, parada, andando e correndo
Uso: .venv/bin/python -B tools/sprites/amanda_gente.py [xale ajoelha lanca nive]"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import chibi as C  # noqa: E402
from PIL import Image  # noqa: E402

XALE = C.ramp((158, 74, 66), (114, 52, 56))               # vermelho das janelas da casa
FERRO, HASTE = C.ramp((176, 184, 192), (118, 126, 140), (222, 226, 230)), C.ramp((92, 66, 54), (66, 46, 42))
NEUTRO = {"leg_l": (0.0, 0.0), "leg_r": (0.0, 0.0)}


def folha_de(nome):
    m = json.load(open(os.path.join(C.OUT_DIR, nome + ".json")))
    return m, Image.open(os.path.join(C.OUT_DIR, nome + ".png")).convert("RGBA")


def caixa(nome):
    """A célula de uma folha pronta, no quadro grande do boneco: a camada nova encaixa nela."""
    m = folha_de(nome)[0]
    x0, y0 = C.FOOT_PX[0] - m["anchor"][0], C.FOOT_PX[1] - m["anchor"][1]
    return x0, y0, x0 + m["cell"][0], y0 + m["cell"][1]


def linhas(rig, spec, camadas, acoes=None):
    """_frames_for com as ações dadas (ou as da espécie), sem a morte."""
    velha, frente = C.species_actions, C.item_ahead
    if acoes:
        C.item_ahead = lambda p, trail=False: dict(p)                                 # não há item na mão para levar à frente
        C.species_actions = lambda _s: acoes
    try:
        out = C._frames_for(rig, spec, camadas)
    finally:
        C.species_actions, C.item_ahead = velha, frente
    return {n: {k: v for k, v in r.items() if not k.startswith("death")} for n, r in out.items()}


# ─── Amanda ──────────────────────────────────────────────────────────────────

def xale(rig, pose):
    """Pano dobrado em três pontas: cobre os ombros, amarra no peito e a ponta de trás aparece por baixo do cabelo."""
    (sx, sy), (_, _, tz) = rig.o["shoulder"][:2], rig.o["torso"]
    bob = pose.get("bob", 0.0)
    y = sy + bob + pose.get("ombro", 0.0)
    w = C.hair_wind(pose)
    rig.ellipsoid((0, y - 1.15, -0.1), (sx + 1.3, 1.75, tz + 0.65), XALE, bias=0.7, group="xale")
    for s in (-1, 1):                                                      # as duas pontas da frente
        rig.capsule((s * 0.3, y - 2.3, tz + 0.5), C.add((s * 1.2, y - 4.6, tz + 0.5), C.mul(w, 0.3)), 0.62, XALE, bias=1.3, group="ponta%d" % s)
    baixo = max(0.6, y - 8.4)                                              # a ponta de trás passa do cabelo comprido, que cai por cima
    rig.poly([(-sx - 1.1, y - 0.8, -tz * 0.6), (sx + 1.1, y - 0.8, -tz * 0.6), (sx + 0.9, max(1.6, y - 3.6), -tz * 0.8),
              C.add((0, baixo, -tz - 0.9), C.mul(w, 0.5)), (-sx - 0.9, max(1.6, y - 3.6), -tz * 0.8)], XALE, bias=0.1, group="xale")


def maga(cls=C.Rig):
    rig = C.SPECIES["mage"]["make"](1)
    return cls(**rig.o)


def faz_xale():
    rig = maga()
    cabelo = C.hair_style_fn("longo")
    rig.o["extras"] = tuple(rig.o["extras"]) + (cabelo,)                   # o cabelo tapa o xale onde passa por cima
    r = linhas(rig, C.SPECIES["mage"], {"hair_xale": xale})["hair_xale"]
    C._write("xale_vermelho_mage", "equip", r, caixa("mage_1"), {"species": "mage", "slot": "armor", "kind": "item", "generated_by": "tools/sprites/amanda_gente.py"})


def dedos(rig, pose):
    """Mão sobre o rosto é pele em cima de pele: a sombra em volta e entre os dedos separa as duas."""
    if "maos_em" in pose and pose.get("cabisbaixa", 0.0) > 0.6 and rig._face_visible():
        cor = (rig.o["pal"]["skin"][1],) * 2
        for s in (-1, 1):
            x, y, z = rig.hands[s]
            rig.ellipsoid((x, y + 0.1, z), (1.6, 1.6, 1.4), cor, bias=2.3, group="dedo%d" % s, shade=False)


class Ajoelha(C.Rig):
    """Boneco que põe as mãos onde a pose diz ("maos_em"), baixa a cabeça e ergue os ombros."""

    def build(self, facing, pose):
        o, v = self.o, pose.get("cabisbaixa", 0.0)
        guarda = {k: o[k] for k in ("head_y", "eye_h")}
        o.update(head_y=o["head_y"] - 1.5 * v, eye_h=o["eye_h"] - 0.26 * v)
        try:
            return super().build(facing, pose)
        finally:
            o.update(guarda)

    def shoulder(self, pose, side):
        return C.add(super().shoulder(pose, side), (0, pose.get("ombro", 0.0), 0))

    def hand_of(self, pose, side=1):
        if "maos_em" not in pose:
            return super().hand_of(pose, side)
        x, y, z = pose["maos_em"]
        return (side * x, y, z)


def pernas(rig, pose):
    if "j" not in pose:
        return C.legs(rig, pose)
    o, pal = rig.o, rig.o["pal"]
    for s, (joelho, pe) in pose["j"].items():
        quadril = (s * o["hip_x"], o["leg_top"] + pose["bob"] * 0.72, -0.3)
        a, b = [(s * p[0], p[1], p[2]) for p in (joelho, pe)]
        rig.capsule(quadril, a, 1.5, pal["pants"], group="body")
        rig.capsule(a, b, 1.2, pal["pants"], group="body")
        rig.ellipsoid((b[0], max(b[1], 0.85), b[2]), (1.2, 0.85, 1.5), pal["boots"], bias=0.05 - pose["chao"])


def saia(rig, pose):
    """O manto: de pé é o de todo mago; ajoelhada, se espalha no chão em volta dela."""
    if "j" not in pose:
        return C.robe(rig, pose)
    j, cor = pose["chao"], rig.o["pal"]["shirt"]
    m = lambda a, b: a + (b - a) * j
    rig.ellipsoid((0, m(2.8, 1.75), m(0.2, -0.7)), (m(3.4, 4.7), m(3.2, 2.1), m(2.9, 4.5)), cor, bias=-0.05, group="body")


CHAO = ((1.7, 1.1, 2.5), (1.3, 0.9, -2.9))                 # joelho e pé de quem está ajoelhada
SOLUCO = (0.0, 0.7, 0.3, 1.0, 1.35, 1.35, 1.0, 0.6, 0.25, 0.0)       # dois puxões de ar e a soltada comprida
SOLUCO_T = (1.4, 0.7, 0.7, 0.7, 1.0, 1.3, 1.0, 1.0, 1.0, 1.4)


def chora(i, rig):
    s = SOLUCO[i]
    b = -4.1 + 0.35 * s
    return {"bob": b, "lean": 13 - 2.2 * s, "ombro": 0.75 * s, "cabisbaixa": 1.0, "j": {-1: CHAO, 1: CHAO}, "chao": 1.0,
            "maos": (0, 0, 0), "maos_em": (1.75, 12.3 + b, 3.9), "cloth": (0.05, 0.0, 0.06, 0.6 * s)}


PE = (1.5, 1.2, 2.6)                                       # onde pisa a perna que ergue o corpo
LEVANTA = [                                                # (tempo, bob, lean, cabeça baixa, mãos, joelho/pé esq, dir, manto no chão)
    (1.2, -4.1, 13, 1.0, (1.75, 8.2, 3.9), CHAO, CHAO, 1.0),
    (1.2, -4.1, 11, 0.8, (1.6, 5.6, 4.3), CHAO, CHAO, 1.0),
    (1.6, -4.1, 7, 0.45, (1.6, 3.4, 4.2), CHAO, CHAO, 1.0),
    (1.2, -3.7, 14, 0.4, (1.8, 3.6, 4.4), ((1.6, 4.0, 3.2), PE), CHAO, 0.85),
    (1.0, -2.7, 19, 0.35, (1.9, 4.8, 4.3), ((1.6, 4.2, 3.0), PE), ((1.6, 1.5, 1.6), (1.5, 0.9, -2.9)), 0.6),
    (0.9, -1.4, 13, 0.2, (2.6, 5.0, 2.8), ((1.5, 3.4, 1.9), (1.5, 1.2, 1.4)), ((1.5, 2.6, 1.0), (1.5, 1.2, -1.4)), 0.28),
    (1.0, -0.6, 5, 0.0, (3.3, 5.0, 1.0), ((1.5, 2.8, 0.7), (1.5, 1.2, 0.3)), ((1.5, 2.8, 0.5), (1.5, 1.2, -0.3)), 0.08),
]


def levanta(i, rig):
    if i == len(LEVANTA):
        return C.pose_idle(0)
    _t, bob, lean, cab, maos, e, d, chao = LEVANTA[i]
    return {"bob": bob, "lean": lean, "cabisbaixa": cab, "maos": (0, 0, 0), "maos_em": maos, "j": {-1: e, 1: d}, "chao": chao}


def faz_ajoelha():
    rig = maga(Ajoelha)
    rig.o.update(lower=pernas, extras=(saia, dedos), hand_bias=2.6)
    atos = [("chora", len(SOLUCO), 6, True, chora), ("levanta", len(LEVANTA) + 1, 8, False, levanta)]
    cam = linhas(rig, C.SPECIES["mage"], {"body": None, "hair:longo": C.hair_style_fn("longo")}, atos)
    com = maga(Ajoelha)
    com.o.update(lower=pernas, extras=(saia, dedos, C.hair_style_fn("longo")), hand_bias=2.6)
    cam["xale"] = linhas(com, C.SPECIES["mage"], {"hair_xale": xale}, atos)["hair_xale"]
    prontas = [folha_de(n) for n in ("mage_1", "equip/hair_mage_1_longo", "equip/xale_vermelho_mage")]
    out = {}
    for linha, (ims, fps, laco) in cam["body"].items():
        out[linha] = ([], fps, laco)
        for i, im in enumerate(ims):
            t = im.copy()
            for c in ("hair:longo", "xale"):
                if linha in cam[c]:
                    t.alpha_composite(cam[c][linha][0][i])
            if linha.startswith("levanta") and i == len(LEVANTA):          # o fim é o próprio parado do jogo
                t = Image.new("RGBA", im.size)
                for m, f in prontas:
                    a = m["anims"].get("idle_" + linha[8:])
                    if a:
                        (w, h), (ax, ay) = m["cell"], m["anchor"]
                        t.alpha_composite(f.crop((0, a["row"] * h, w, a["row"] * h + h)), (C.FOOT_PX[0] - ax, C.FOOT_PX[1] - ay))
            out[linha][0].append(t)
    ritmos = {k: {"times": list(SOLUCO_T) if k.startswith("chora") else [q[0] for q in LEVANTA] + [1.0]} for k in out}
    C._write("amanda_ajoelhada", "", out, caixa("mage_1"), {"species": "mage", "stage": 1, "kind": "body", "com": ["hair_longo", "xale_vermelho"],
             "generated_by": "tools/sprites/amanda_gente.py"}, ritmos=ritmos)


# ─── Teo ─────────────────────────────────────────────────────────────────────

def lanca(rig, pose):
    """Haste comprida, atadura de couro e folha de ferro: a da parede da Casa Morna."""
    rig.aims = ("staff_to", "staff")
    hand, d, reach = C._staff_line(rig, pose)
    hand = rig.hands[1]
    topo = C.add(hand, C.mul(d, reach + 0.6))
    rig.capsule(C.add(topo, C.mul(d, -C.STAFF_LEN)), topo, 0.5, HASTE, bias=0.2, group="weapon")
    a = C.add(topo, C.mul(d, 0.2))
    rig.capsule(C.add(topo, C.mul(d, -0.9)), a, 0.62, XALE, bias=0.25, group="fita")
    rig.capsule(a, C.add(a, C.mul(d, 1.6)), 1.1, FERRO, bias=0.3, group="folha")
    rig.capsule(C.add(a, C.mul(d, 1.6)), C.add(a, C.mul(d, 3.4)), 0.5, FERRO, bias=0.3, group="folha")


def faz_lanca():
    it = {"lanca_vigia": dict(kind="staff", draw=lanca, slot="weapon", species=("glaciani",), wood=HASTE, orb=FERRO, trail=((150, 170, 190), (230, 240, 248)))}
    todos, comuns, spec = C.ITEMS, C.COMUNS, C.SPECIES["glaciani"]
    C.ITEMS = it
    try:
        r = linhas(spec["make"](1), spec, {"lanca": lanca})["lanca"]
        fica = [a for a in C.item_actions(it["lanca_vigia"], [a for a, *_ in C.species_actions(spec)])]
        r = {k: v for k, v in r.items() if C.row_action(k) in fica}
        C._write("lanca_vigia_glaciani", "equip", r, caixa("glaciani"), {"species": "glaciani", "item": "lanca_vigia", "slot": "weapon", "kind": "item", "weapon_kind": "staff",
                 "hides_hair": False, "generated_by": "tools/sprites/amanda_gente.py"})
        import hold_arm
        C.COMUNS = ()                                      # o brilho da magia já existe
        hold_arm.build_items("glaciani", spec, "cajado")
        import mortes_grava
        print(mortes_grava.tarefa(("itens", "glaciani", ["lanca_vigia"])))
    finally:
        C.ITEMS, C.COMUNS = todos, comuns


# ─── Nive ────────────────────────────────────────────────────────────────────

def gola(rig, pose):
    """A gola de pele do povo, no tamanho dela."""
    o, col = rig.o, rig.o["pal"]["fur"]
    y, (tx, _, tz) = o["shoulder"][1] + 0.1 + pose.get("bob", 0.0), o["torso"]
    for k in range(10):
        s, c = math.sin(math.tau * k / 10), math.cos(math.tau * k / 10)
        atras = c < -0.2 and rig.F.world((s, 0, c))[2] > 0
        rig.ellipsoid((s * tx * 0.9, y - 0.4 * c, c * tz * 1.0), (1.05, 0.85, 1.0), (col[k % 2],) * 2, bias=4.5 if atras else 2.3, group="fur", shade=False)


def broto(rig, pose):
    """Gelo de criança: três pontas curtas, a do meio torta, e uma que nasce na nuca."""
    r, hy, pal = rig.o["head_r"], rig.head_c[1], rig.o["pal"]
    for k, (g, L, w) in enumerate(((6, 3.3, 1.25), (-34, 2.3, 1.05), (42, 2.5, 1.05))):
        t = math.radians(g)
        a = (math.sin(t) * r * 0.62, hy + math.cos(t) * r * 0.66, 0.6)
        C.shard(rig, a, C.add(a, (math.sin(t) * (L + 1.0), math.cos(t) * (L + 1.0), -0.7)), w, pal, head_off=0.24 - 0.02 * k, group="ice%d" % k)
    a = (0, hy + r * 0.1, -r * 0.85)
    C.shard(rig, a, C.add(a, (0.4, -2.0, -1.4)), 1.05, pal, head_off=0.1 if rig.facing_cam((0, 0, -1)) > -0.2 else -0.4, group="iceb")


def pequena(fn):
    """A pose do adulto no corpo menor: passo e balanço do corpo encurtam junto com a perna."""
    def pose(i, rig):
        p = fn(i, rig)
        for k in ("leg_l", "leg_r"):
            if k in p:
                p[k] = (p[k][0] * 0.62, p[k][1] * 0.75)
        for k in ("knee_l", "knee_r"):
            if k in p:
                p[k] *= 0.6
        p["bob"] = p.get("bob", 0.0) * 0.85
        return p
    return pose


def faz_nive():
    spec = C.SPECIES["glaciani"]
    rig = spec["make"](1)
    pal = dict(rig.o["pal"], shirt=C.ramp((146, 104, 78), (110, 76, 64)), saia=C.ramp((146, 104, 78), (110, 76, 64)), belt=C.ramp((190, 176, 118), (145, 124, 68)))
    rig.o.update(pal=pal, head_r=4.15, head_y=10.3, torso=(2.55, 2.3, 2.0), torso_y=5.0, shoulder=(2.25, 6.5), arm_len=2.9, arm_r=0.95, leg_top=3.0, leg_r=1.12, hip_x=1.15,
                 eye_h=-0.2, extras=(C.saiote("saia", 10, topo=0.8, barra=2.2, ponta=0.0, larg=1.3), gola, C.ice_cap, broto))
    velhas = {a: (a, n, f, l, fn) for a, n, f, l, fn in C.species_actions(spec)}
    atos = [(a, n, f, l, pequena(fn)) for a, n, f, l, fn in (velhas[k] for k in ("idle", "walk", "run"))]
    r = linhas(rig, spec, {"body": None}, atos)["body"]
    x0, y0, x1, y1 = C._bbox([r])
    h = max(C.FOOT_PX[0] - x0, x1 - C.FOOT_PX[0]) + 1
    alto = (C.FOOT_PX[1] - r["idle_down"][0][0].getbbox()[1]) * C.SCALE
    C._write("glaciani_crianca", "", r, (C.FOOT_PX[0] - h, y0 - 1, C.FOOT_PX[0] + h, max(y1, C.FOOT_PX[1] + 1)),
             {"species": "glaciani", "stage": 1, "body_height": alto, "kind": "body", "outfit": "", "generated_by": "tools/sprites/amanda_gente.py"})


if __name__ == "__main__":
    for q in sys.argv[1:] or ("xale", "ajoelha", "lanca", "nive"):
        globals()["faz_" + q]()
        print(q, flush=True)
