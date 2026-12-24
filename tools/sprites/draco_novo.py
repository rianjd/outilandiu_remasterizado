"""Draco no molde dos povos (docs/agentes/TAREFA_DRACO.md). Os 3 estágios, os 4 estilos, m/f, elementos e
ações: SÓ PRÉVIA, nada daqui vai para o jogo antes do OK. O corpo é o dos povos do chibi.py; o que faz
dele draco são as peças abaixo. As folhas de conferência saem de draco_previa.py."""
import math
import os
import random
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
    "agua": dict(eye=(92, 168, 192), shirt=((48, 72, 108), (36, 50, 82)), wing=((66, 74, 108), (50, 54, 86)), veia=((152, 214, 220), (84, 150, 184))),
    "terra": dict(eye=(166, 158, 76), shirt=((80, 86, 54), (58, 62, 44)), wing=((86, 78, 72), (62, 56, 58)), veia=((212, 196, 114), (158, 138, 74))),
    "ar": dict(eye=(166, 196, 206), shirt=((122, 128, 142), (90, 94, 112)), wing=((98, 96, 120), (72, 70, 94)), veia=((222, 236, 236), (158, 188, 202))),
}
# O que cresce em cada estágio. corpo: medidas do Rig · chifre: comprimento e grossura · asa: tamanho e se
# já tem o recorte do estilo · cauda: elos, tamanho do elo, grossura, espinhos · ombro: espinho da ombreira ·
# barra: onde o pano acaba, em alturas de perna · veia: brasas a mais (braço, cauda, asa) · garra: tamanho do rastro do golpe
ESTAGIO = {
    1: dict(corpo=dict(head_r=4.6, head_y=14.6, torso=(3.7, 3.2, 2.5), torso_y=7.6, shoulder=(3.3, 9.6), arm_r=1.2, arm_len=4.7, leg_r=1.35, hip_x=1.6, leg_top=4.8),
            chifre=(1.0, 1.0), asa=(1.0, False), cauda=(7, 1.35, 1.0, 0), cauda_sobe=1.0, ombro=0.0, barra=(0.46, 0.69), veia=0, garra=1.0),
    2: dict(corpo=dict(head_r=4.7, head_y=16.4, torso=(4.2, 3.6, 2.8), torso_y=8.7, shoulder=(3.9, 11.0), arm_r=1.35, arm_len=5.3, leg_r=1.5, hip_x=1.8, leg_top=5.6),
            chifre=(1.22, 1.08), asa=(1.6, True), cauda=(9, 1.85, 1.15, 4), cauda_sobe=0.8, ombro=1.9, barra=(0.36, 0.64), veia=1, garra=1.25),
    3: dict(corpo=dict(head_r=4.9, head_y=18.6, torso=(4.9, 4.1, 3.1), torso_y=9.9, shoulder=(4.7, 12.7), arm_r=1.55, arm_len=6.0, leg_r=1.7, hip_x=2.1, leg_top=6.5),
            chifre=(1.42, 1.2), asa=(2.15, True), cauda=(11, 2.05, 1.3, 6), cauda_sobe=0.72, ombro=2.9, barra=(0.28, 0.6), veia=2, garra=1.55),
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
    grupos = []
    for x in sorted({p[0] for p in px}):             # colunas vizinhas são o mesmo olho (cabeça inclinada)
        grupos = grupos[:-1] + [grupos[-1] + [x]] if grupos and x - grupos[-1][-1] < 3 else grupos + [[x]]
    for g in grupos:                                 # sempre uma fenda em pé, de 2 pixels
        x = max(g, key=lambda v: (sum(a == v for a, _ in px), -abs(v - cx)))
        y, fora = min(b for a, b in px if a == x), 1 if x >= cx else -1
        cmap[(x, y)], cmap[(x, y + 1)] = pal["veia"][0], pal["eye"]
        cmap[(x, y - 1)] = cmap[(x - fora, y - 1)] = cmap[(x + fora, y)] = pal["dorso"][1]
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


CHIFRE = {      # de cada chifre: pontos em raios de cabeça (lado, altura, frente) e grossura; lado 0 = um só, no meio
    "varrido": ((((0.5, 0.66, 0.1), (0.86, 1.0, -0.3), (1.02, 1.42, -0.85), (0.88, 1.8, -1.45)), (1.5, 1.35, 0.6)),),
    "carneiro": ((((0.5, 0.7, 0.0), (1.1, 0.95, -0.3), (1.48, 0.42, -0.36), (1.3, -0.12, 0.1)), (1.6, 1.45, 0.7)),),
    "lira": ((((0.46, 0.7, 0.0), (0.9, 1.16, -0.2), (0.84, 1.66, -0.5), (1.02, 2.1, -0.9)), (1.45, 1.25, 0.55)),),
    "coroa": ((((0.36, 0.78, 0.3), (0.54, 1.22, 0.16), (0.5, 1.78, -0.2)), (1.25, 1.1, 0.55)),
              (((0.78, 0.46, -0.25), (1.3, 0.7, -0.5), (1.38, 1.3, -0.9)), (1.35, 1.15, 0.55))),
}


def chifres(jeito):
    """Osso escuro liso; só a ponta clareia um pouco. O tamanho vem da peça (o["peca"]), presa na raiz."""
    def fn(rig, pose):
        o, pal = rig.o, rig.o["pal"]
        for i, (pts, gr) in enumerate(CHIFRE[jeito]):
            fim = sum(math.dist(a, b) for a, b in zip(pts, pts[1:])) * o["head_r"] * 0.84 * o["peca"]
            for s in (-1, 1) if pts[0][0] else (1,):
                E.tubo(rig, pose, [(s * x, y, z) for x, y, z in pts], [g * o["chifre_r"] for g in gr], pal["horn"], "horn%d" % (s * (i + 1)), off=0.22,
                       bands=[(99, 99, fim, pal["ponta"], False)])
    return fn


def cauda(rig, pose):
    """Cauda grossa de lagarto, com a crista escura e a ponta em lança."""
    o, pal = rig.o, rig.o["pal"]
    n, elo, gr, espinhos = o["cauda"]
    root = (0, o["leg_top"] - 0.2 + pose.get("bob", 0.0), -o["torso"][2] * 0.75)
    wag = 9 * math.cos(pose.get("breath", 0.0))
    lado = max((-1, 1), key=lambda s: abs(rig.F0.world((s * 0.56, 0.0, -0.83))[0]) - 0.01 * s)      # sai para o lado em que aparece, igual na esquerda e na direita
    vento = 24 * pose.get("cloth", (0.05,))[0] + 0.5 * max(0.0, pose.get("lean", 0.0))               # correndo ela estica para trás, por baixo da asa
    pts = C.chain(rig, pose, root, n, elo, lambda k: lado * (34 + 4 * k) + wag * k / 7, lambda k: -50 - vento + (15 * k * 7 / n + 0.05 * vento * k) * o["cauda_sobe"])
    pts = [(x, max(y, 0.9), z) for x, y, z in pts]
    rig.tube(pts, [gr * (1.7 - 1.0 * k / n) for k in range(n + 1)], pal["skin"], bias=-0.3, group="tail")
    for k in range(espinhos):        # placas em pé no dorso da cauda
        a = pts[3 + k]
        C.leaf(rig, add(a, (0, 0.3, 0)), add(a, (0, gr * 2.3 - 0.2 * k, -0.9)), 0.8, pal["dorso"], bias=-0.32, group="tail")
    if o["veia"] > 1:                # o último elo aceso
        C.risco(rig, [_lerp(pts[-3], pts[-2], 0.5), pts[-2]], pal["veia"][1], r=0.5, bias=0.4, group="tail")
    a, b = pts[-2], pts[-1]
    d = C._norm(tuple(q - p for p, q in zip(a, b)))
    C.leaf(rig, add(b, mul(d, -0.8)), add(b, mul(d, 2.6 * gr * gr)), 1.25 * math.sqrt(gr), pal["dorso"], bias=-0.2, group="tail")


# Asa: pulso, pontas dos dedos, recortes. As dos outros estilos são as já aprovadas, na medida desta
ABRE = math.radians(34)
ASA = ((3.4, 2.2), ((8.6, 2.4), (7.4, -2.6), (4.2, -4.8)), ((6.4, -0.6), (4.6, -2.8)))



def _na_medida(corte, cheio=0.0, ponta=1.0):
    """cheio: quanto o recorte recua para o meio dos dois dedos (dedo mais grosso); ponta: comprimento do 1º dedo."""
    pulso, dedos, vaos = [[(x * 0.68, y * 0.62) for x, y in p] for p in ((corte[0],), *corte[1:])]
    dedos[0] = _lerp((*pulso[0], 0), (*dedos[0], 0), ponta)[:2]
    pares = list(zip(dedos, dedos[1:])) + [(dedos[2], (1.0, -2.4))]
    vaos = [_lerp((*v, 0), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), cheio)[:2] for v, (a, b) in zip(vaos, pares)]
    return pulso[0], dedos, vaos


ASAS = {"varrido": ASA, "carneiro": _na_medida(E.ASA_LARGA), "lira": _na_medida(E.ASA_LAMINA, 0.35, 0.74), "coroa": _na_medida(E.ASA_RASGADA, 0.4)}


def asas(corte):
    """Asa de couro: braço e dedos de osso grossos, membrana na cor do elemento em dois tons."""
    def fn(rig, pose):
        o, pal, (k, propria) = rig.o, rig.o["pal"], rig.o["asa"]
        pulso, pontas, recortes = corte if propria else ASA
        costas = rig.facing_cam((0, 0, -1)) > 0
        a = ABRE + math.radians(pose.get("flap", pose.get("bob", 0.0) * 9.0))
        for s in (-1, 1):
            if abs(rig.F0.world((s * math.cos(ABRE), 0.0, -math.sin(ABRE)))[0]) < 0.3:       # de perfil a asa vira um fio (pela direção, não pelo quadro: não pisca)
                continue
            raiz = (s * 1.1, o["shoulder"][1] - 0.6 + pose.get("bob", 0.0), -o["torso"][2] * 1.05)
            W = lambda p: add(raiz, mul((s * math.cos(a), 0.0, -math.sin(a)), p[0] * k), (0, p[1] * k, 0))
            punho, dedos, vaos, fim = W(pulso), [W(p) for p in pontas], [W(p) for p in recortes], W((1.0, -2.4))
            g, z = "wing%d" % s, (2.4 if costas else -0.4)
            base = rig.poly([raiz, punho, dedos[0], vaos[0], dedos[1], vaos[1], dedos[2], fim], (pal["wing"][0],) * 2, bias=z, group=g, shade=False)
            for t in () if rig.facing_cam((0, 0, 1)) > 0.9 and not propria else ([punho, dedos[0], vaos[0]], [punho, dedos[1], vaos[1]]):      # dobra: metade de cada gomo na sombra
                rig.poly(t, (pal["wing"][1],) * 2, group=g, shade=False).depth = base.depth + 0.01
            for p, q, rr in [(raiz, punho, 0.62)] + [(punho, d, 0.36) for d in dedos[:2 + propria]]:
                rig.capsule(p, q, rr, (pal["horn"][0],) * 2, group=g, shade=False).depth = base.depth + 0.02
            for d, v in ((dedos[0], vaos[0]), (dedos[1], vaos[1]))[:2 if o["veia"] > 1 else 0]:      # pleno: a veia acende no couro, entre um dedo e outro
                m, cor = _lerp(d, v, 0.62), tuple(round(a) for a in _lerp(pal["veia"][1], pal["wing"][0], 0.45))
                rig.capsule(_lerp(punho, m, 0.3), _lerp(punho, m, 0.72), 0.3, (cor,) * 2, group=g, shade=False).depth = base.depth + 0.03
    return fn


def peito(rig, pose):
    """Placas claras da garganta à barriga, com a veia do elemento no meio, no decote do pano."""
    o, pal = rig.o, rig.o["pal"]
    (tx, ty, tz), y = o["torso"], o["torso_y"] + pose.get("bob", 0.0)
    for a, b, w, c in ((1.0, -0.12, 1.75, 0), (-0.05, -0.6, 1.2, 1)):      # garganta e peito claros, barriga na sombra
        rig.poly([(-w, y + ty * a, tz * 0.75), (w, y + ty * a, tz * 0.75), (w * 0.7, y + ty * b, tz * 1.05), (-w * 0.7, y + ty * b, tz * 1.05)],
                 (pal["placa"][c],) * 2, bias=0.5, group="body", shade=False)
    if rig.facing_cam((0, 0, 1)) > 0.2:     # veia do elemento: a fresta entre duas placas, acesa
        fogo = pose.get("brasa", 0.0)       # antes do sopro a brasa sobe pela garganta
        for k, (alt, w) in enumerate(((0.5, 0.75), (0.08, 0.4), (0.92, 0.75))[:2 + (fogo > 0.5)]):
            cor = o["elem"][2 if k == 0 else 1] if fogo > 0.8 else pal["veia"][k == 1 and fogo < 0.4]
            C.risco(rig, [(-w, y + ty * alt, tz * (1 + 0.04 * (k == 1))), (w, y + ty * alt, tz * (1 + 0.04 * (k == 1)))], cor, r=0.34, bias=0.8, group="body")


def pano(rig, pose):
    """Saiote de tiras: a do meio clara na frente, as do lado na sombra."""
    o, col, n = rig.o, rig.o["pal"]["shirt"], 9
    (tx, _, tz), bob = o["torso"], pose.get("bob", 0.0)
    lift, sway, flap, ph = pose.get("cloth", (0.05, 0.0, 0.1, 0.0))
    y0, barra = o["torso_y"] - 1.9 + bob, [v * o["leg_top"] for v in o["barra"]]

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
    """Duas placas de escama sobrepostas em cada ombro; crescido, um espinho sai da de cima."""
    pal, r = rig.o["pal"], rig.o["arm_r"]
    for s, h in rig.hands.items():
        o = rig.shoulder(pose, s)
        for k in (1, 0):
            c = add(_lerp(o, h, 0.08 + 0.26 * k), (s * (0.35 - 0.1 * k), 0.15, 0))
            rig.ellipsoid(c, (r * (1.2 - 0.05 * k), 0.95, r * 1.2), (pal["skin"][1],) * 2 if k else pal["dorso"], bias=1.0 - 0.2 * k, group="arm%d" % s, shade=not k)
        if rig.o["ombro"]:
            a, L = add(o, (s * 0.7, 0.5, 0)), rig.o["ombro"]
            rig.tube([a, add(a, (s * 0.55 * L, 0.45 * L, -0.2 * L)), add(a, (s * 0.75 * L, 1.05 * L, -0.4 * L))], [1.0, 0.75, 0.4], pal["horn"], bias=0.6, group="espinho%d" % s, bands=[(99, 99, L * 0.95, pal["ponta"], False)])


def garras(rig, pose):
    """Garras claras; crescido, a veia do elemento acende no antebraço."""
    pal = rig.o["pal"]
    for s, h in rig.hands.items():
        for k in range(rig.o["veia"]):
            rig.dots([_lerp(h, rig.elbows[s], 0.45 + 0.45 * k)], pal["veia"][k], bias=2.6)
        rig.dots([add(h, (-0.6, -0.9, 0.5)), add(h, (0.6, -0.9, 0.5))], pal["ponta"][0], bias=2.4)


def boca(rig):
    r = rig.o["head_r"]
    return add(rig.head_c, (0, -0.66 * r, 1.05 * r))


# ─── Poses: as dos humanos; próprios do draco são a asa e o sopro ───

ASA_POSE = {    # graus somados à abertura (mais = dobrada para trás), por quadro
    "idle": (0, -5), "walk": (6, 0, -6, 6, 0, -6), "run": (22, 14, 8, 14, 22, 14, 8, 14), "dash": (24, 30), "attack": (6, 12, 2, -12, -8, 0),
    "cast": (4, 6, 9, 12, 14, 14, -14, -8), "hurt": (-16, -8)}
SOPRO = [       # (inclinação, braço para trás, abre, altura): enche o peito, segura e despeja
    (-2, -4, 14, 0.0), (-4, -10, 20, 0.1), (-6, -16, 26, 0.3), (-8, -22, 30, 0.4), (-9, -26, 34, 0.5), (-9, -28, 36, 0.5), (15, -42, 34, -0.5), (9, -30, 28, -0.3)]


def pose_sopro(i, rig):
    """O feitiço do draco sai da boca: as faíscas do elemento entram, a brasa sobe pelo peito e, no quadro
    CAST_RELEASE, ele se inclina e solta. O cone em si é do SpellFx, por cima da folha."""
    lean, a, b, bob = SOPRO[i]
    cores = rig.o["elem"]

    def carga(rig):
        m, (_, sy) = boca(rig), rig.screen_dir()
        rnd = random.Random(60 + i)
        if i <= 4:                                   # faíscas puxadas para a boca
            d, cx, cy = (9.0, 7.0, 5.0, 3.6, 2.4)[i], *rig.P(m)
            cmap = {}
            for k in range(6):
                t = k * math.tau / 6 + 0.35 * i
                x, y = C._out_px((cx + math.cos(t) * d * rnd.uniform(0.8, 1.15), cy + math.sin(t) * d * 0.75))
                cmap[(x, y)] = cores[1]
                if i >= 2:
                    cmap[(x + (1 if math.cos(t) < 0 else -1), y)] = cores[2]
            rig.out.append(C.Tela(cmap, rig.head_depth + (3 if sy > -0.1 else -9)))      # de costas, atrás da cabeça
        raio = (0, 0, 0.7, 0.9, 1.1, 1.25, 1.9, 1.1)[i]
        if raio and rig.facing_cam((0, 0, 1)) > -0.3:
            C.glow_at(add(m, (0, 0, 0.6)), raio, cores, rig, bias=rig.head_depth + 4 - rig.depth(m))
    return {"arm_r": (a, b), "arm_l": (a, b), "lean": lean, "bob": bob, "leg_l": (0.9 + 0.7 * (i == 6), 0), "leg_r": (-0.7 - 0.5 * (i == 6), 0),
            "brasa": (0.1, 0.3, 0.5, 0.7, 0.85, 1.0, 1.0, 0.5)[i], "fx": [carga]}


def _com_asa(acao, pose):
    return lambda i, rig: dict(pose(i, rig), flap=ASA_POSE[acao][i])


SID = "draco_novo"
_POSES = {"idle": lambda i, rig: C.pose_idle(i), "walk": C.pose_walk6, "run": C.pose_run8, "dash": C.pose_dash, "attack": C.six(C.pose_claw), "cast": pose_sopro, "hurt": C.pose_hurt}
C.SPECIES[SID] = dict(make=lambda st, el: draco(st, el), equip=False, magic="element", stages=3, elements=True, attack=C.pose_claw, run=True,
                      linhas={"run": (8, 16), "attack": (6, 12)}, poses={a: _com_asa(a, f) for a, f in _POSES.items()})


# ─── Boneco ───

ESTILO = {"curvo": "varrido", "carneiro": "carneiro", "lanca": "lira", "coroa": "coroa"}     # id do traço "chifres" -> desenho


def peca(estilo):
    """A camada que troca com o estilo: chifres e, do 2º estágio em diante, o recorte da asa."""
    return E.junto(asas(ASAS[ESTILO[estilo]]), chifres(ESTILO[estilo]))


def femea(rig):
    """Corpo feminino dos povos; chifre um pouco mais fino e o pano mais comprido."""
    peca_m = rig.o["peca"]
    C._povo_f(rig)
    rig.o.update(peca=peca_m * 1.04, chifre_r=rig.o["chifre_r"] * 0.86, barra=[v * 0.72 for v in rig.o["barra"]], cauda=(*rig.o["cauda"][:2], rig.o["cauda"][2] * 0.88, rig.o["cauda"][3]))


def draco(estagio=1, elemento="fogo", sexo="m"):
    """O corpo, sem a peça do estilo (ver peca)."""
    pal, st = dict(ESCAMA, **ELEMENTO[elemento]), ESTAGIO[estagio]
    pal.update(sleeve=pal["skin"], chest=pal["placa"])
    o = dict(C.Rig.DEFAULTS, **C.MOLDE)
    o.update(st["corpo"], peca=st["chifre"][0], chifre_r=st["chifre"][1], **{k: st[k] for k in ("asa", "cauda", "cauda_sobe", "ombro", "barra", "veia", "garra")}, sid=SID,
             eye_sep=0.46, eye_h=0.06, eye_l_dx=0, neck=1.5, lower=C.hock_legs, elem=C.ELEMENTS[elemento], elem_name=elemento, body_cast=C.breath,
             extras=(cauda, peito, pano, ombreiras, garras, orelhas, dorso, focinho, olho_brasa))
    rig = C.Rig(pal=pal, **o)
    if sexo == "f":
        femea(rig)
    return rig


def quadro(rig, estilo, acao, d, i=0):
    corpo, camada = E.quadro(rig, C.SPECIES[SID], acao, d, i, peca(estilo))
    corpo.alpha_composite(camada)
    return corpo


def morte(rig, estilo):
    """As linhas da queda, como em chibi._frames_for (só de frente)."""
    caidos = []
    for i in range(3):
        a, b = E.desenha(rig, C.DIRS["down"], C.decorate(C.pose_death(i, rig), rig, "death", i), False, False, (peca(estilo),))
        a.alpha_composite(b)
        caidos.append(a)
    return C.death_row(caidos, rig.o["pal"]["shirt"])
