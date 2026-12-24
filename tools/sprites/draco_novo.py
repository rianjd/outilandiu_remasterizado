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

ESCAMA = dict(skin=((114, 96, 126), (83, 67, 97)), dorso=((72, 58, 84), (55, 44, 67)), placa=((196, 176, 178), (152, 128, 144)),
              horn=((92, 72, 78), (66, 50, 60)), ponta=((222, 200, 164), (176, 148, 122)), pants=((66, 56, 72), (50, 42, 58)), boots=((83, 67, 97), (62, 49, 74)),
              belt=((196, 150, 74), (146, 104, 54)), boca=((56, 42, 62), (56, 42, 62)))
ELEMENTO = {        # pano, membrana da asa, veia, olho
    "fogo": dict(eye=(236, 96, 44), shirt=((160, 54, 48), (112, 38, 46)), wing=((126, 78, 98), (92, 58, 80)), veia=((255, 150, 66), (232, 96, 48))),
}


def olho_fenda(rig, pose):
    """Pupila vertical: íris clara dos dois lados de um risco escuro, sob a pálpebra."""
    luz, iris = rig.o["pal"]["veia"][0], rig.o["pal"]["eye"]
    olhos = [s for s in rig.out if type(s) is C.Dots and abs(s.depth - rig.head_shape.depth - 0.05) < 0.01]
    px = sorted({C._out_px(p) for s in olhos for p in s.pts})
    if not px:
        return
    prof = max(s.depth for s in olhos)
    for s in olhos:
        rig.out.remove(s)
    cx, cy = C._out_px(rig.P(rig.head_c))
    cmap = {}
    for x in sorted({p[0] for p in px}):
        ys = [y for a, y in px if a == x]
        for y in ys:
            for dx in (-1, 0, 1):
                if abs(x + dx - cx) <= rig.o["head_r"] * C.RES - 1:
                    cmap[(x + dx, y)] = rig.o["pal"]["boca"][0] if dx == 0 else (luz if y == min(ys) else iris)
    rig.out.append(C.Tela(cmap, prof + 3))


def rosto(rig, pose):
    """Focinho curto em cunha, mandíbula de placas claras, sobrancelha de osso e presas."""
    pal, r, hy = rig.o["pal"], rig.o["head_r"], rig.head_c[1]
    rig.ellipsoid((0, hy - r * 0.3, r * 0.66), (r * 0.46, r * 0.3, r * 0.62), pal["skin"], head_off=0.1, group="muzzle")
    if rig._face_visible():
        z = r * 1.22
        rig.dots([(s * r * 0.32, hy - r * 0.52, r * 1.0) for s in (-1, 1) if rig.facing_cam((s * 0.6, 0, 0.8)) > 0.3], pal["ponta"][0], head_off=0.33)      # presas
        rig.dots([(-r * 0.17, hy - r * 0.26, z), (r * 0.17, hy - r * 0.26, z)], pal["boca"][0], head_off=0.32)
    for s in [s for s in (-1, 1) if rig.facing_cam((s * 0.5, 0, 0.85)) > 0.1]:       # crista da sobrancelha: desce para o meio, olhar fechado
        E.chapa(rig, [(s * 0.1, 0.12, 0.98), (s * 0.12, 0.34, 0.94), (s * 0.78, 0.56, 0.66), (s * 0.86, 0.36, 0.6)], pal["dorso"][0], "testa", off=0.16)


def dorso(rig, pose):
    """Placas escuras da testa à nuca."""
    pal, r, hy = rig.o["pal"], rig.o["head_r"], rig.head_c[1]
    for k in range(5):
        phi = math.radians(-22 + 30 * k)
        rig.ellipsoid((0, hy + r * 0.88 * math.cos(phi), -r * 0.96 * math.sin(phi)), (r * (0.2 + 0.04 * k), r * 0.24, r * 0.22), pal["dorso"], head_off=0.05, group="mane")


def orelhas(rig, pose):
    """Orelha de elfo: grossa na raiz, para trás e para cima."""
    pal, r, hy = rig.o["pal"], rig.o["head_r"], rig.head_c[1]
    for s in (-1, 1):
        a, b, c = [(s * x * r, hy + y * r, z * r) for x, y, z in ((0.8, 0.02, 0.0), (1.28, 0.2, -0.15), (1.72, 0.52, -0.3))]
        C.curve(rig, a, b, c, (1.35, 1.0, 0.4), pal["skin"], head_off=0.04, group="ear%d" % s)


def chifres(rig, pose, pts=((0.44, 0.7, 0.0), (0.86, 1.12, -0.2), (0.92, 1.62, -0.4), (0.62, 2.0, -0.5))):
    """Curvo: osso escuro com a ponta clara."""
    pal = rig.o["pal"]
    for s in (-1, 1):
        E.tubo(rig, pose, [(s * x, y, z) for x, y, z in pts], (1.45, 1.1, 0.5), pal["horn"], "horn%d" % s, off=0.22,
               bands=[(99, 99, rig.o["head_r"] * 0.95, pal["ponta"], False)])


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


def draco(elemento="fogo"):
    pal = dict(ESCAMA, **ELEMENTO[elemento])
    pal.update(sleeve=pal["skin"], chest=pal["placa"])
    o = dict(C.Rig.DEFAULTS, peca=1.0, **C.MOLDE)
    o.update(head_r=4.6, torso=(3.7, 3.2, 2.5), shoulder=(3.3, 9.6), arm_r=1.2, arm_len=4.7, leg_r=1.35, hip_x=1.6, eye_sep=0.46, eye_h=0.06, eye_l_dx=0,
             lower=C.hock_legs, elem=C.ELEMENTS[elemento], elem_name=elemento, body_cast=C.breath,
             extras=(cauda, asas, peito, pano, ombreiras, garras, orelhas, dorso, rosto, chifres, olho_fenda))
    return C.Rig(pal=pal, **o)


def pose(rig, d, acao="idle", i=0):
    from PIL import Image  # noqa: F401
    return E.quadro(rig, C.SPECIES["dragon"], acao, d, i, lambda a, b: None)[0]


if __name__ == "__main__":
    from PIL import Image
    r, z, vs = draco(), 8, ("down", "down_left", "left", "up_left", "up")
    im = Image.new("RGBA", (52 * len(vs), 56), (112, 142, 88, 255))
    for i, v in enumerate(vs):
        fx, fy = C.FOOT_PX
        im.alpha_composite(pose(r, v).crop((fx - 26, fy - 50, fx + 26, fy + 6)), (52 * i, 0))
    im.resize((im.width * z, im.height * z), 0).save(sys.argv[1])
