"""Draco no molde dos povos (docs/agentes/TAREFA_DRACO.md). Estágio 1, SÓ PRÉVIA, nada daqui vai para o jogo
antes do OK. O corpo é o dos povos do chibi.py; o que faz dele draco são as peças abaixo.
Uso: python tools/sprites/draco_novo.py <saida.png>"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi as C  # noqa: E402
import estilos as E  # noqa: E402
from chibi import add, mul, ramp, _lerp  # noqa: E402

ESCAMA = dict(skin=((96, 84, 112), (70, 60, 86)), dorso=((56, 47, 70), (43, 36, 56)), placa=((158, 142, 156), (118, 102, 124)),
              horn=((66, 54, 66), (45, 37, 49)), ponta=((122, 104, 110), (90, 76, 86)), pants=((66, 56, 72), (50, 42, 58)), boots=((83, 67, 97), (62, 49, 74)),
              belt=((196, 150, 74), (146, 104, 54)), boca=((56, 42, 62), (56, 42, 62)))
ELEMENTO = {        # pano, membrana da asa, veia, olho
    "fogo": dict(eye=(222, 120, 62), shirt=((122, 44, 50), (86, 32, 44)), wing=((98, 62, 84), (70, 46, 68)), veia=((240, 166, 92), (206, 98, 56))),
}


def olho_brasa(rig, pose):
    """Olho calmo: duas brasas pequenas sob a pálpebra pesada, que cai para fora."""
    pal = rig.o["pal"]
    olhos = [s for s in rig.out if type(s) is C.Dots and abs(s.depth - rig.head_shape.depth - 0.05) < 0.01]
    px = sorted({C._out_px(p) for s in olhos for p in s.pts})
    if not px:
        return
    prof = max(s.depth for s in olhos)
    for s in olhos:
        rig.out.remove(s)
    cx = C._out_px(rig.P(rig.head_c))[0]
    cmap = {}
    for x in sorted({p[0] for p in px}):
        ys = [y for a, y in px if a == x]
        fora = 1 if x >= cx else -1
        for y in ys:
            cmap[(x, y)] = pal["veia"][0] if y == min(ys) else pal["eye"]
        cmap[(x, min(ys) - 1)] = cmap[(x - fora, min(ys) - 1)] = cmap[(x + fora, min(ys))] = pal["dorso"][1]
    rig.out.append(C.Tela(cmap, prof + 3))


def focinho(rig, pose, larg=0.4, alto=0.26, longe=0.4, narina=False):
    """Focinho baixo e liso, da cor da pele, que nasce da testa: sem presa e sem sobrancelha."""
    pal, r, hy = rig.o["pal"], rig.o["head_r"], rig.head_c[1]
    rig.ellipsoid((0, hy - r * 0.38, r * 0.66), (r * larg, r * alto, r * longe), pal["skin"], head_off=0.1, group="muzzle")
    if narina and rig._face_visible():
        rig.dots([(s * r * 0.15, hy - r * 0.34, r * (0.68 + longe)) for s in (-1, 1)], pal["dorso"][0], head_off=0.32)


def dorso(rig, pose):
    """Placas escuras da testa à nuca."""
    pal, r, hy = rig.o["pal"], rig.o["head_r"], rig.head_c[1]
    for k in range(4):
        phi = math.radians(12 + 30 * k)
        rig.ellipsoid((0, hy + r * 0.88 * math.cos(phi), -r * 0.96 * math.sin(phi)), (r * (0.16 + 0.04 * k), r * 0.22, r * 0.22), pal["dorso"], head_off=0.05, group="mane")


def orelhas(rig, pose):
    """Orelha de elfo: grossa na raiz, para trás e para cima."""
    pal, r, hy = rig.o["pal"], rig.o["head_r"], rig.head_c[1]
    for s in (-1, 1):
        a, b, c = [(s * x * r, hy + y * r, z * r) for x, y, z in ((0.8, 0.02, 0.0), (1.28, 0.2, -0.15), (1.72, 0.52, -0.3))]
        C.curve(rig, a, b, c, (1.35, 1.0, 0.4), pal["skin"], head_off=0.04, group="ear%d" % s)


CHIFRE = {      # pontos em raios de cabeça (lado, altura, frente) e grossura
    "varrido": (((0.5, 0.66, 0.1), (0.86, 1.0, -0.3), (1.02, 1.42, -0.85), (0.88, 1.8, -1.45)), (1.5, 1.35, 0.6)),
    "carneiro": (((0.5, 0.7, 0.0), (1.1, 0.95, -0.3), (1.48, 0.42, -0.36), (1.3, -0.12, 0.1)), (1.6, 1.45, 0.7)),
    "lira": (((0.46, 0.7, 0.0), (0.9, 1.16, -0.2), (0.84, 1.66, -0.5), (1.02, 2.1, -0.9)), (1.45, 1.25, 0.55)),
}


def chifres(rig, pose, jeito="varrido"):
    """Osso escuro liso; só a ponta clareia um pouco."""
    pal, (pts, gr) = rig.o["pal"], CHIFRE[jeito]
    fim = sum(math.dist(a, b) for a, b in zip(pts, pts[1:])) * rig.o["head_r"] * 0.84
    for s in (-1, 1):
        E.tubo(rig, pose, [(s * x, y, z) for x, y, z in pts], gr, pal["horn"], "horn%d" % s, off=0.22,
               bands=[(99, 99, fim, pal["ponta"], False)])


def cauda(rig, pose):
    """Cauda grossa de lagarto, com a crista escura e a ponta em lança."""
    o, pal = rig.o, rig.o["pal"]
    root = (0, 4.6 + pose.get("bob", 0.0), -o["torso"][2] * 0.75)
    wag = 9 * math.cos(pose.get("breath", 0.0))
    pts = C.chain(rig, pose, root, 7, 1.35, lambda k: -34 - 4 * k + wag * k / 7, lambda k: -50 + 15 * k)
    rig.tube(pts, [1.7, 1.55, 1.4, 1.2, 1.0, 0.85, 0.75, 0.7], pal["skin"], bias=-0.3, group="tail")
    a, b = pts[-2], pts[-1]
    d = C._norm(tuple(q - p for p, q in zip(a, b)))
    C.leaf(rig, add(b, mul(d, -0.8)), add(b, mul(d, 2.6)), 1.25, pal["dorso"], bias=-0.2, group="tail")


ASA = ((3.4, 2.2), ((8.6, 2.4), (7.4, -2.6), (4.2, -4.8)), ((6.4, -0.6), (4.6, -2.8)))      # pulso, dedos, recortes


def asas(rig, pose, corte=ASA, k=1.0):
    """Asa de couro: braço e dedos de osso grossos, membrana na cor do elemento em dois tons."""
    o, pal = rig.o, rig.o["pal"]
    flap = pose.get("flap", pose.get("bob", 0.0) * 9.0)
    costas = rig.facing_cam((0, 0, -1)) > 0
    for s in (-1, 1):
        raiz = (s * 1.1, o["shoulder"][1] - 0.6 + pose.get("bob", 0.0), -o["torso"][2] * 1.05)
        a = math.radians(34 + flap)
        W = lambda p: add(raiz, mul((s * math.cos(a), 0.0, -math.sin(a)), p[0] * k), (0, p[1] * k, 0))
        punho, dedos, vaos, fim = W(corte[0]), [W(p) for p in corte[1]], [W(p) for p in corte[2]], W((1.0, -2.4))
        if abs(rig.P(dedos[0])[0] - rig.P(raiz)[0]) < 3.0:                 # de perfil a asa vira um fio
            continue
        g, z = "wing%d" % s, (2.4 if costas else -0.4)
        base = rig.poly([raiz, punho, dedos[0], vaos[0], dedos[1], vaos[1], dedos[2], fim], (pal["wing"][0],) * 2, bias=z, group=g, shade=False)
        for i, t in enumerate(() if rig.facing_cam((0, 0, 1)) > 0.9 else ([punho, dedos[0], vaos[0]], [punho, dedos[1], vaos[1]])):      # dobra: metade de cada gomo na sombra
            rig.poly(t, (pal["wing"][1],) * 2, group=g, shade=False).depth = base.depth + 0.01
        for p, q, rr in [(raiz, punho, 0.62)] + [(punho, d, 0.36) for d in dedos[:2]]:
            rig.capsule(p, q, rr, (pal["horn"][0],) * 2, group=g, shade=False).depth = base.depth + 0.02


def peito(rig, pose):
    """Placas claras da garganta à barriga, com a veia do elemento no meio, no decote do pano."""
    o, pal = rig.o, rig.o["pal"]
    (tx, ty, tz), y = o["torso"], o["torso_y"] + pose.get("bob", 0.0)
    for a, b, w, c in ((1.0, -0.12, 1.75, 0), (-0.05, -0.6, 1.2, 1)):      # garganta e peito claros, barriga na sombra
        rig.poly([(-w, y + ty * a, tz * 0.75), (w, y + ty * a, tz * 0.75), (w * 0.7, y + ty * b, tz * 1.05), (-w * 0.7, y + ty * b, tz * 1.05)],
                 (pal["placa"][c],) * 2, bias=0.5, group="body", shade=False)
    if rig.facing_cam((0, 0, 1)) > 0.2:     # veia do elemento: a fresta entre duas placas, acesa
        C.risco(rig, [(-0.75, y + ty * 0.5, tz), (0.75, y + ty * 0.5, tz)], pal["veia"][0], r=0.34, bias=0.8, group="body")
        C.risco(rig, [(-0.4, y + ty * 0.08, tz * 1.04), (0.4, y + ty * 0.08, tz * 1.04)], pal["veia"][1], r=0.34, bias=0.8, group="body")


def pano(rig, pose):
    """Saiote de tiras: a do meio clara na frente, as do lado na sombra."""
    o, col, n = rig.o, rig.o["pal"]["shirt"], 9
    (tx, _, tz), bob = o["torso"], pose.get("bob", 0.0)
    lift, sway, flap, ph = pose.get("cloth", (0.05, 0.0, 0.1, 0.0))
    y0, barra = o["torso_y"] - 1.9 + bob, (2.2, 3.3)

    def at(j, baixo):
        t = math.tau * j / n
        s, c = math.sin(t), math.cos(t)
        k = (1 - c) / 2
        if not baixo:
            return (s * tx * 0.94, y0, c * tz * 0.94)
        return (s * tx * 1.16 + sway * 0.6 * k, barra[int(2 * j) % 2] + 2.4 * lift * k, c * tz * 1.28 - 3.0 * lift * k + 0.25 * flap * math.sin(ph + t))
    for j in range(n):
        t = math.tau * j / n
        rig.poly([at(j - 0.5, 0), at(j + 0.5, 0), at(j + 0.5, 1), at(j, 1), at(j - 0.5, 1)], (col[min(j, n - j) % 2],) * 2,
                 bias=0.9 if rig.facing_cam((math.sin(t), 0, math.cos(t))) > 0 else -1.0, group="saiote", shade=False)


def ombreiras(rig, pose):
    """Duas placas de escama sobrepostas em cada ombro."""
    pal, r = rig.o["pal"], rig.o["arm_r"]
    for s, h in rig.hands.items():
        o = rig.shoulder(pose, s)
        for k in (1, 0):
            c = add(_lerp(o, h, 0.08 + 0.26 * k), (s * (0.35 - 0.1 * k), 0.15, 0))
            rig.ellipsoid(c, (r * (1.2 - 0.05 * k), 0.95, r * 1.2), (pal["skin"][1],) * 2 if k else pal["dorso"], bias=1.0 - 0.2 * k, group="arm%d" % s, shade=not k)


def garras(rig, pose):
    pal = rig.o["pal"]
    for s, h in rig.hands.items():
        rig.dots([add(h, (-0.6, -0.9, 0.5)), add(h, (0.6, -0.9, 0.5))], pal["ponta"][0], bias=2.4)


def draco(elemento="fogo", chifre="varrido", nariz={}):
    pal = dict(ESCAMA, **ELEMENTO[elemento])
    pal.update(sleeve=pal["skin"], chest=pal["placa"])
    o = dict(C.Rig.DEFAULTS, peca=1.0, **C.MOLDE)
    o.update(head_r=4.6, torso=(3.7, 3.2, 2.5), shoulder=(3.3, 9.6), arm_r=1.2, arm_len=4.7, leg_r=1.35, hip_x=1.6, eye_sep=0.46, eye_h=0.06, eye_l_dx=0,
             lower=C.hock_legs, elem=C.ELEMENTS[elemento], elem_name=elemento, body_cast=C.breath,
             extras=(cauda, asas, peito, pano, ombreiras, garras, orelhas, dorso,
                     lambda r, p: focinho(r, p, **nariz), lambda r, p: chifres(r, p, chifre), olho_brasa))
    return C.Rig(pal=pal, **o)


def pose(rig, d, acao="idle", i=0):
    from PIL import Image  # noqa: F401
    return E.quadro(rig, C.SPECIES["dragon"], acao, d, i, lambda a, b: None)[0]


VARIANTES = {"A": dict(chifre="varrido"), "B": dict(chifre="carneiro", nariz=dict(narina=True, longe=0.5)), "C": dict(chifre="lira", nariz=dict(larg=0.3, alto=0.2, longe=0.3))}


if __name__ == "__main__":
    from PIL import Image, ImageDraw, ImageFont
    z, vs, (fx, fy) = 6, ("down", "left", "up"), C.FOOT_PX
    f = ImageFont.truetype("arialbd.ttf", 34)
    im = Image.new("RGBA", (52 * z * 3, 54 * z * 3 + 70), (112, 142, 88, 255))
    t = ImageDraw.Draw(im)
    for j, (n, v) in enumerate(VARIANTES.items()):
        t.text((52 * z * j + 52 * z // 2, 36), n, (255, 255, 255), f, anchor="mm")
        for i, d in enumerate(vs):
            q = pose(draco(**v), d).crop((fx - 26, fy - 48, fx + 26, fy + 6))
            im.alpha_composite(q.resize((52 * z, 54 * z), 0), (52 * z * j, 70 + 54 * z * i))
            im.alpha_composite(q, (52 * z * j + 4, 74 + 54 * z * i))
    im.save(sys.argv[1])
