#!/usr/bin/env python3
"""Mortes e desmaios de gente: o boneco do chibi.py com as juntas soltas.

O corpo cede em volta da bacia: cada quadro diz onde estão bacia, pés e mãos no mundo e para onde vão o tronco,
o peito e a cabeça. Tudo que o boneco veste (cabelo, roupa, chapéu, asa) é preso no tronco ou na cabeça, então cai
junto; a arma sai da mão num quadro certo e fica no chão. Nada é desenho girado: cada quadro é rasterizado na pose.
Eixos do mundo: X = direita da tela, Y = altura, Z = para quem olha; (0, 0, 0) = o pé de quem está de pé. Medidas do humano.
"""
import math

import chibi
from chibi import DIRS, FOOT, KY, KZ, Capsule, Dots, Ellipse, Rig, Shape, _lerp, add, mul

KZ_CHAO = 0.42                       # deitado, a câmera vê mais de cima: o corpo se espalha no chão do jogo


def unit(v):
    n = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / n for c in v)


def cruz(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def ponto(a, b):
    return sum(x * y for x, y in zip(a, b))


class Mundo(tuple):
    """Ponto já no mundo (mão, pé, arma caída): não segue o tronco."""


AGORA = [None]                       # o boneco sendo montado: as peças do chibi.py misturam ponto do corpo com mão do mundo


def _mundo(p):
    return p if isinstance(p, Mundo) or AGORA[0] is None else Mundo(AGORA[0]._no_mundo(p))


def _lerp_m(a, b, t):
    if isinstance(a, Mundo) or isinstance(b, Mundo):
        return Mundo(_lerp(_mundo(a), _mundo(b), t))
    return _lerp(a, b, t)


def _add_m(*vs):
    if isinstance(vs[0], Mundo) and AGORA[0]:
        return Mundo(add(vs[0], *[AGORA[0].T.leva(v) for v in vs[1:]]))
    return add(*vs)


def _placa_m(rig, c, pts, col, **kw):
    """A peça chata vira junto com quem a carrega; tombada para a esquerda ela é espelhada, para a sombra continuar embaixo."""
    if isinstance(rig, Caido):
        u = rig.F.up
        x, y = u[0], u[1] * rig.ky - u[2] * rig.kz
        n = math.hypot(x, y)
        if n > 0.3:
            x, y = x / n, y / n
            e = -1 if x < -0.6 else 1
            pts = [(e * p * y + q * x, -e * p * x + q * y) for p, q in pts]
    return _placa(rig, c, pts, col, **kw)


def _chain_m(rig, pose, root, n, seg, yaw, pitch, **kw):
    """A cauda de quem cai escorre para o chão e fica deitada nele, para o lado dos pés."""
    pts = _chain(rig, pose, root, n, seg, yaw, pitch, **kw)
    k = min(1.0, rig.queda["chao"] * 1.4) if isinstance(rig, Caido) else 0.0
    if not k:
        return pts
    pts = [_mundo(p) for p in pts]
    u, h = rig.T.up, pts[0]
    a = math.atan2(-u[2], -u[0]) if math.hypot(u[0], u[2]) > 0.2 else math.atan2(-rig.T.fwd[2], -rig.T.fwd[0])
    lado, out, q = 1 if rig.T.fwd[2] >= 0 else -1, [h], h
    for j in range(n):
        g = a + math.radians(yaw(j) * 0.7 + 10) * lado
        q = (q[0] + math.cos(g) * seg, max(0.9, q[1] - seg * 0.7), q[2] + math.sin(g) * seg)
        out.append(q)
    return [Mundo(_lerp(p, q, k)) for p, q in zip(pts, out)]


_placa, _chain = chibi.placa, chibi.chain
chibi._lerp, chibi.add, chibi.placa, chibi.chain = _lerp_m, _add_m, _placa_m, _chain_m


class Quadro:
    """Base do tronco: `cima` = da bacia ao pescoço, `frente` = para onde o peito aponta."""

    def __init__(self, cima, frente, ky=1.0, kz=0.0):
        self.ky, self.kz = ky, kz
        self.up = unit(cima)
        self.fwd = unit(add(frente, mul(self.up, -ponto(frente, self.up))))
        self.right = cruz(self.fwd, self.up)

    def leva(self, p):
        return add(mul(self.right, p[0]), mul(self.up, p[1]), mul(self.fwd, p[2]))

    def world(self, p):
        """Direção vista da câmera: a roupa pergunta por aqui se a faixa está virada para quem olha (z > 0)."""
        x, y, z = self.leva(p)
        return (x, y * self.ky - z * self.kz, z * self.ky + y * self.kz)


class Elipse(Ellipse):
    """Elipsoide projetado de verdade: a sombra na tela acompanha o tronco inclinado."""

    def __init__(self, c, S, colors, depth, **kw):
        super().__init__(c, math.sqrt(S[0]), math.sqrt(S[2]), colors, depth, **kw)
        self.S = S

    def pixels(self):
        k = self.rx ** 2 / self.S[0]                        # o render muda a escala da peça (RES)
        a, b, c = (v * k for v in self.S)
        if abs(b) < 0.12 * max(a, c) and a >= c:                # de pé: a mesma forma das outras ações
            return super().pixels()
        det = max(a * c - b * b, 1e-6)
        out, (cx, cy) = {}, self.c
        lx, ly = getattr(self, "ldir", (0.55, 0.85))
        for py in range(int(cy - self.ry) - 1, int(cy + self.ry) + 2):
            for px in range(int(cx - self.rx) - 1, int(cx + self.rx) + 2):
                x, y = px + 0.5 - cx, py + 0.5 - cy
                if (c * x * x - 2 * b * x * y + a * y * y) / det <= 1.0:
                    out[(px, py)] = x / self.rx * lx + y / self.ry * ly
        if getattr(self, "minus", None):                        # o cabelo menos o rosto
            (mx, my), rx, ry = self.minus
            out = {p: v for p, v in out.items() if ((p[0] + 0.5 - mx) / rx) ** 2 + ((p[1] + 0.5 - my) / ry) ** 2 > 1.0}
        return out


class Caido(Rig):
    """Rig com a bacia solta. Usar com `solta(rig)`; a pose vem de `pose(...)`."""

    rente = 0.0                      # altura máxima da peça que está sendo desenhada (0 = livre)
    bloco = None                     # corpo que se parte: o pedaço que está sendo montado leva os pontos dele

    # ── onde cada ponto cai ──
    def _no_mundo(self, p):
        w = p if isinstance(p, Mundo) else self._inteiro(p)
        if self.rente and w[1] > self.rente:                # asa e pena de quem deitou: chatas no chão
            w = Mundo((w[0], self.rente + (w[1] - self.rente) * 0.15, w[2]))
        return self.bloco.ponto(w) if self.bloco else w

    def _inteiro(self, p):
        q, o, c = (p[0], p[1] + self.lift, p[2]), self.o, self.queda
        nuca = o["head_y"] - o["head_r"] * 0.85
        if q[1] > nuca:                                     # cabeça e o que está nela giram na nuca
            q = add((0, nuca, 0), self._cab(add(q, (0, -nuca, 0))))
        q = add(q, (0, -o["leg_top"], 0))
        if c["saia"] and q[1] < 0:                          # encolhido: o pano de baixo acompanha a coxa
            a = math.radians(c["saia"])
            q = (q[0], q[1] * math.cos(a), q[2] - q[1] * math.sin(a))
        w = add(self.T.leva(q), c["bacia"])
        return (w[0], max(w[1], 0.45), w[2])                # nada entra no chão: o pano assenta

    def _cab(self, v):
        frente, lado, vira = (math.radians(a) for a in self.queda["cab"])
        x, y, z = v
        x, z = x * math.cos(vira) + z * math.sin(vira), z * math.cos(vira) - x * math.sin(vira)      # vira > 0: para a direita dele
        y, z = y * math.cos(frente) - z * math.sin(frente), z * math.cos(frente) + y * math.sin(frente)
        x, y = x * math.cos(lado) + y * math.sin(lado), y * math.cos(lado) - x * math.sin(lado)
        return (x, y, z)

    def P(self, p):
        x, y, z = self._no_mundo(p)
        return (FOOT[0] + x, FOOT[1] - y * self.ky + z * self.kz)

    def depth(self, p):
        x, y, z = self._no_mundo(p)
        return z * self.ky + y * self.kz                    # deitado, o que está em cima cobre o que está embaixo

    def facing_cam(self, d):
        return self.F.world(d)[2]

    def ellipsoid(self, c, axes, colors, bias=0.0, **kw):
        F, ky, kz = self.F, self.ky, self.kz
        e = [(v[0] * a, (-v[1] * ky + v[2] * kz) * a) for v, a in zip((F.right, F.up, F.fwd), axes)]
        S = (sum(x * x for x, _ in e), sum(x * y for x, y in e), sum(y * y for _, y in e))
        head_off = kw.pop("head_off", None)
        s = Elipse(self.P(c), S, colors, self.depth(c) + bias, **kw)
        self.out.append(s)
        return self.on_head(s, c, head_off) if head_off is not None else s

    def capsule(self, a, b, r, colors, bias=0.0, **kw):
        mid = _lerp(self._no_mundo(a), self._no_mundo(b), 0.5)
        head_off = kw.pop("head_off", None)
        s = Capsule(self.P(a), self.P(b), r, colors, self.depth(Mundo(mid)) + bias, **kw)
        self.out.append(s)
        return self.on_head(s, _lerp(a, b, 0.5), head_off) if head_off is not None else s

    def on_head(self, shape, local_c, offset=0.1):
        shape.depth = self.head_depth + offset + 0.2 * (self.depth(local_c) - self.head_wz)
        return shape

    # ── montagem ──
    def build(self, facing, pose):
        AGORA[0] = self
        antes = {k: self.o.get(k) for k in ("extras", "pal", "hover", "peca")}
        self.o["hover"] = 0.0
        if self.povo:
            self.povo.veste(self, pose["queda"])
        try:
            return self._monta(facing, pose)
        finally:
            AGORA[0] = None
            self.o.update({k: v for k, v in antes.items() if v is not None})

    povo = None                      # o que é só dele: ver mortes_povos.py

    def _monta(self, facing, pose):
        c = self.queda = pose["queda"]
        self.kz = KZ + (KZ_CHAO - KZ) * c["chao"]
        self.ky = math.sqrt(KY * KY + KZ * KZ - self.kz ** 2)
        self.lift = 0.0
        d = self.bloco.lado if self.bloco else lambda v: v
        self.T = Quadro(c["cima"], c["frente"], self.ky, self.kz)
        self.V = Quadro(d(self.T.up), d(self.T.fwd), self.ky, self.kz)
        v = lambda p: d(self.T.leva(self._cab(p)))
        self.H = Quadro(v((0, 1, 0)), v((0, 0, 1)), self.ky, self.kz)
        lower = self.o.get("lower")
        self.o["lower"] = Caido._pernas
        try:
            super().build(facing, dict(pose, mira={"solta": 0.0}))
            o, pele = self.o, self.o["pal"]["skin"][1]       # o pescoço que a cabeça caída descobre: sem ele o cabelo de trás vira barba
            nuca = o["head_y"] - o["head_r"] * 0.85
            self.capsule((0, nuca - 0.6, 0.2), (0, nuca + 0.8, 0.4), 1.35, (pele, pele), group="neck").depth = self.head_depth - 0.05
        finally:
            self.o.pop("lower") if lower is None else self.o.update(lower=lower)
        return self.out

    def _pernas(self, pose):
        """Coxa e canela de comprimento fixo, da bacia ao pé no chão."""
        self.F = self.F0 = self.V                           # daqui em diante a roupa pergunta pelo tronco caído
        self.lift = 0.0
        if self.povo and self.povo.pernas(self, pose):
            return
        o, c, pal = self.o, self.queda, self.o["pal"]
        for lado, pe, dobra in ((1, c["pd"], c["jd"]), (-1, c["pe"], c["je"])):
            n = len(self.out)
            anca = self._inteiro((lado * o["hip_x"], o["leg_top"], 0.0))
            osso = (o["leg_top"] - 1.2) * (0.56 + (0.22 + c["largada"]) * c["chao"])           # deitada, a perna solta estica
            joelho, pe = junta(anca, pe, osso, osso, dobra)
            joelho = (joelho[0], max(joelho[1], 1.0), joelho[2])
            self.capsule(Mundo(anca), Mundo(joelho), o["leg_r"], pal["pants"], group="legs")
            self.capsule(Mundo(joelho), Mundo(pe), o["leg_r"], pal["pants"], group="legs")
            canela = unit(add(pe, mul(joelho, -1)))
            bico = unit(add(dobra, mul(canela, -ponto(dobra, canela))))
            q = add(pe, mul(canela, 0.35))
            b = add(q, mul(bico, 1.0))
            self.capsule(Mundo(q), Mundo((b[0], max(b[1], 0.8), b[2])), max(1.12, o["leg_r"] * 0.9), pal["boots"], bias=0.05)
            for f in self.out[n:]:
                f.parte = "perna%d" % lado

    def mira(self, pose):
        """Braços: do ombro à mão do mundo (o build do Rig desenha por aqui)."""
        o, c = self.o, self.queda
        out = {"mao": {}, "z": (0, 0)}
        for lado, mao, dobra in ((1, c["md"], c["cd"]), (-1, c["me"], c["ce"])):
            sh = self._inteiro(self.shoulder(pose, lado))
            osso = o["arm_len"] * (0.56 + 0.2 * c["largada"])
            cot, m = junta(sh, mao, osso, osso, dobra)
            cot = (cot[0], max(cot[1], 0.9), cot[2])
            out[lado], out["mao"][lado] = (Mundo(sh), Mundo(cot), Mundo(m)), 0.7
        return out

    def hand_of(self, pose, side=1):
        return self.mira(pose)[side][2]

    def _hair(self, r, hy, head):
        self.F = self.H
        try:
            super()._hair(r, hy, head)
        finally:
            self.F = self.V

    def _eyes(self, r, hy, d):
        self.head_wz = self.depth(self.head_c)
        self.F = self.H
        try:
            if self.queda["olhos"]:
                super()._eyes(r, hy, d)
            else:                                           # fechados: um traço de 2 px na sombra da pele
                cor = chibi._dark(self.o["pal"]["skin"][1], 0.62)
                for lado in (-1, 1):
                    if self.facing_cam((lado * self.o["eye_sep"], 0, 0.92)) > 0.12:
                        pts = [(lado * r * (self.o["eye_sep"] + k), hy + r * self.o["eye_h"], r * 0.92) for k in (-0.07, 0.07)]
                        self.dots(pts, cor).depth = d + 0.05
        finally:
            self.F = self.V

    def draw(self, fn, pose):
        """A arma caída é desenhada no lugar dela, no chão; o resto segue o corpo."""
        self.out, c = [], self.queda
        arma = getattr(fn, "arma", False)
        cabeca = getattr(fn, "cabeca", False)
        antes = self.F, self.T, self.hands
        if arma:
            pega = c["arma"] or self.hands[1]
            self.F = self.T = Quadro((0, 1, 0), (0, 0, 1))
            self.F.right = (1.0, 0.0, 0.0)
            self._no_mundo_arma = True
            self.hands = {1: tuple(pega), -1: tuple(pega)}
            P, D = self.P, self.depth
            u, v = unit((c["gume"][0], 0, c["gume"][2])), tuple(pega)
            deita = min(1.0, c["chao"] * 2.5) if getattr(fn, "arco", False) else 0.0

            def no_chao(p):                                 # o arco, que se segura de pé, cai chato no chão
                d = add(p, mul(v, -1))
                q = add(v, mul(u, d[2] * 1.0), (-u[2] * d[1], 0, u[0] * d[1]))
                p = _lerp(p, (q[0], 0.35, q[2]), deita)
                return (p[0], max(p[1], 0.35), p[2])
            self._no_mundo = no_chao
        if cabeca:
            self.F = self.H
        try:
            fn(self, dict({k: v for k, v in self.pose.items() if k != "mira"}, blade=c["gume"], staff=c["gume"], tool=c["gume"]))
        finally:
            self.F, self.T, self.hands = antes
            self.__dict__.pop("_no_mundo", None)
        return self.out


def junta(a, b, l1, l2, dobra):
    """Junta do meio e a ponta alcançada."""
    v = add(b, mul(a, -1))
    n = math.sqrt(ponto(v, v)) or 1e-3
    if n > l1 + l2 - 0.05:
        b, n = add(a, mul(v, (l1 + l2 - 0.05) / n)), l1 + l2 - 0.05
        v = add(b, mul(a, -1))
    k = n / 2 + (l1 * l1 - l2 * l2) / (2 * n)
    h = math.sqrt(max(l1 * l1 - k * k, 0.0))
    d = unit(add(dobra, mul(v, -ponto(dobra, v) / (n * n))))
    return add(a, mul(v, k / n), mul(d, h)), b


# ─── As quedas (dado) ────────────────────────────────────────────────────────
# Cada passo: (tempo, o que muda em relação ao passo anterior). pd/pe = pés, md/me = mãos, jd/je = joelhos, cd/ce = cotovelos;
# cab = (abaixa, tomba para a direita, vira para a direita), em graus; arma = punho dela no chão (None = na mão); gume = para onde aponta.
# po = (X, Z, força) do pó de quem bateu no chão neste quadro.
DE_PE = dict(bacia=(0, 4.8, 0), cab=(0, 0, 0), chao=0.0, olhos=1, arma=None, luz=0.0, po=None, largada=0.0, saia=0.0, folego=0.0)
VETORES = ("bacia", "cima", "frente", "pd", "pe", "jd", "je", "md", "me", "cd", "ce", "arma", "gume")
# de que queda sai cada vista: (queda, graus a mais de pé, graus a mais no chão, espelhada). Graus > 0 = da esquerda para quem olha.
OITO = {"left": ("left", 0, 0, 0), "down": ("down", 0, 0, 0), "up": ("up", 0, 0, 0), "down_left": ("left", 0, 26, 0), "up_left": ("up", 45, 4, 0),
        "right": ("left", 0, 0, 1), "down_right": ("left", 0, 26, 1), "up_right": ("up", 45, 4, 1)}
FRENTE = dict(DE_PE, cima=(0, 1, 0), frente=(0, 0, 1), pd=(-1.5, 1.2, 0), pe=(1.5, 1.2, 0), jd=(-0.2, 0, 1), je=(0.2, 0, 1),
              md=(-3.7, 5.5, 0.2), me=(3.7, 5.5, 0.2), cd=(-1, 0, -0.6), ce=(1, 0, -0.6), gume=(-0.55, 0.55, 0.6))
QUEDAS = {
    "down": (FRENTE, [
        (1.0, dict(luz=0.45, bacia=(0, 4.7, -0.5), cima=(0.05, 1, -0.24), cab=(-14, 0, 0), md=(-5.6, 7.6, 1.6), me=(5.2, 7.2, 1.4), gume=(-0.7, 0.75, 0.3))),
        (1.2, dict(luz=0, bacia=(0.2, 4.4, -0.4), cima=(0.04, 1, 0.22), cab=(-5, 0, 0), me=(0.9, 6.7, 2.9), md=(-4.4, 4.8, 1.2), pe=(1.9, 1.2, -1.0), pd=(-1.7, 1.2, 0.8), gume=(-0.6, -0.55, 0.55))),
        (1.0, dict(bacia=(0.3, 3.7, -0.4), cima=(0.02, 1, 0.30), cab=(-6, 0, 0), md=(-4.4, 4.0, 1.4), pd=(-1.9, 1.2, -0.2), pe=(2.0, 1.2, -1.6), gume=(-0.75, -0.5, 0.5))),
        (1.8, dict(bacia=(0.4, 2.8, -0.6), cima=(-0.03, 1, 0.20), cab=(2, 0, 0), me=(1.0, 5.2, 2.6), md=(-4.2, 2.4, 1.6), pd=(-1.7, 0.9, -2.8), pe=(2.2, 0.9, -2.8), arma=(-5.8, 0.6, 7.0), gume=(-0.95, 0.03, 0.30), po=(0.2, 0.8, 0.8))),
        (1.4, dict(bacia=(0.5, 2.7, -0.6), cima=(0.16, 1, 0.02), cab=(4, -10, 0), me=(2.6, 4.2, 2.4), md=(-3.2, 1.9, 1.0), chao=0.2)),
        (0.8, dict(bacia=(1.0, 2.6, -0.5), cima=(0.72, 0.75, 0.0), frente=(-0.2, 0.1, 1), cab=(6, 8, 0), me=(7.0, 1.6, 2.2), md=(-0.6, 3.8, 1.8), ce=(0.4, 0.4, 1), chao=0.5)),
        (1.2, dict(bacia=(1.4, 2.4, -0.3), cima=(0.93, 0.42, 0.04), frente=(-0.1, 0.25, 1), cab=(4, 14, 0), me=(8.4, 0.9, 3.0), md=(1.6, 3.9, 2.2), pd=(-1.6, 0.9, -2.0), pe=(-0.6, 0.9, -2.6), chao=0.8)),
        (0.7, dict(bacia=(1.5, 2.3, 0.0), cima=(0.99, 0.02, 0.08), frente=(0, 0.55, 0.85), cab=(12, 12, -8), me=(8.2, 0.8, 4.6), md=(2.6, 5.4, 1.6), pd=(-1.7, 1.6, 0.2), pe=(-1.8, 1.0, 1.6), jd=(0.1, 1, 0.3), je=(0.1, 0.6, 1), chao=1.0, olhos=0, po=(8, 0.6, 1.2))),
        (0.9, dict(bacia=(1.5, 2.4, 0.0), cima=(0.99, 0.10, 0.08), cab=(20, 4, -14), md=(3.0, 5.2, 1.8), me=(7.6, 1.2, 5.2))),
        (1.2, dict(bacia=(0.8, 2.2, 0.0), cima=(0.99, 0.0, 0.10), frente=(0, 0.8, 0.6), cab=(4, 2, -22), md=(1.6, 2.2, 6.0), pd=(-7.0, 1.0, -3.2), pe=(-6.0, 1.0, 4.0), jd=(0.1, 0.5, -1), je=(0.1, 0.4, 1), me=(6.6, 0.8, 7.4), ce=(0.6, 0.1, 1), largada=0.4)),
        (6.0, dict(bacia=(0.6, 2.1, 0.0), cab=(-4, 0, -34), md=(0.2, 0.8, 7.6), cd=(-1, 0.1, 0.4), pd=(-8.6, 0.9, -3.8), pe=(-7.2, 0.9, 5.6), me=(8.2, 0.7, 8.6), largada=0.4))]),
    "left": (dict(DE_PE, cima=(0, 1, 0), frente=(-0.707, 0, 0.707), pd=(-1.06, 1.2, -1.06), pe=(1.06, 1.2, 1.06), jd=(-1, 0, 0.5), je=(-1, 0, 0.8),
                  md=(-2.9, 5.5, -2.4), me=(2.6, 5.5, 2.7), cd=(0.6, 0, -1), ce=(1, 0, 0.2), gume=(-0.85, 0.5, 0.1)), [
        (1.0, dict(luz=0.45, bacia=(0.5, 4.7, -0.2), cima=(0.26, 1, -0.10), cab=(-14, 0, 0), md=(-3.6, 8.0, -2.0), me=(4.6, 6.8, 2.6), gume=(-0.7, 0.8, 0.1))),
        (1.2, dict(luz=0, bacia=(0.3, 4.4, 0), cima=(-0.26, 1, 0.12), cab=(-5, 0, 0), me=(-2.2, 6.6, 2.6), md=(-4.4, 5.0, -1.6), pe=(1.9, 1.2, 1.1), pd=(-1.7, 1.2, -1.0), gume=(-0.75, -0.6, 0.1))),
        (1.0, dict(bacia=(0.4, 3.7, 0), cima=(-0.34, 1, 0.14), cab=(-6, 0, 0), md=(-4.8, 4.0, -1.4), pd=(-0.6, 1.2, -1.0), pe=(2.6, 1.2, 1.1), gume=(-0.85, -0.5, 0.1))),
        (1.8, dict(bacia=(0.4, 2.8, 0), cima=(-0.18, 1, 0.08), cab=(2, 0, 0), me=(-2.4, 5.0, 2.4), md=(-5.6, 6.0, -0.6), pd=(2.6, 0.9, -1.2), pe=(3.0, 0.9, 1.2), gume=(-0.42, -0.9, 0.1), po=(-0.6, 0.6, 0.8))),
        (1.4, dict(bacia=(0.4, 2.7, 0), cima=(-0.06, 1, 0.04), cab=(12, -8, 0), me=(-1.0, 3.8, 3.0), md=(-5.8, 5.4, -0.4), gume=(-0.55, -0.83, 0.15), chao=0.2)),
        (0.8, dict(bacia=(0.2, 2.7, 0), cima=(-0.70, 0.75, 0.10), frente=(-0.7, -0.5, 0.5), cab=(-6, 0, 0), me=(-7.4, 1.8, 2.8), md=(-7.4, 3.2, -1.0), arma=(-9.6, 3.0, 3.2), gume=(0.35, -0.55, 0.3), cd=(0.2, 0.6, -1), ce=(0.2, 0.6, 1), chao=0.5)),
        (1.2, dict(bacia=(-0.2, 2.6, 0), cima=(-0.92, 0.40, 0.12), frente=(-0.4, -0.9, 0.35), cab=(-10, 0, 0), me=(-8.6, 0.9, 3.8), md=(-8.0, 0.9, -2.8), arma=(-12.4, 0.5, 10.4), gume=(0.95, 0.03, 0.10), pd=(3.0, 1.0, -1.4), pe=(3.2, 1.0, 1.4), chao=0.8)),
        (0.7, dict(bacia=(-0.6, 2.3, 0), cima=(-0.99, 0.02, 0.14), frente=(0, -0.92, 0.40), cab=(-14, 0, -16), me=(-10.6, 0.8, 4.6), md=(-8.4, 0.8, -4.0), pd=(2.6, 1.8, -1.2), pe=(2.9, 1.6, 1.5), jd=(0, -1, 0), je=(0, -1, 0.2), chao=1.0, olhos=0, po=(-7, 0.6, 1.2))),
        (0.9, dict(cima=(-0.99, 0.09, 0.14), frente=(0, -0.80, 0.60), cab=(-14, 0, -34), me=(-8.4, 1.0, 6.4))),
        (1.2, dict(bacia=(-0.4, 2.1, 0), cima=(-0.99, 0.0, 0.14), frente=(0, -0.72, 0.70), cab=(-6, 0, -46), me=(-4.0, 0.8, 7.2), md=(-10.0, 0.8, -5.0), pd=(7.0, 1.0, -3.0), pe=(5.6, 1.0, 4.4), jd=(0, 0.3, -1), je=(0, 0.3, 1), largada=0.4)),
        (6.0, dict(bacia=(0.2, 2.0, 0), cab=(-10, 0, -52), me=(-1.6, 0.7, 7.8), pd=(8.6, 0.9, -3.8), pe=(6.8, 0.9, 5.6), largada=0.4))]),
    "up": (dict(DE_PE, cima=(0, 1, 0), frente=(0, 0, -1), pd=(1.5, 1.2, 0), pe=(-1.5, 1.2, 0), jd=(0.2, 0, -1), je=(-0.2, 0, -1),
                md=(3.7, 5.5, -0.2), me=(-3.7, 5.5, -0.2), cd=(1, 0, 0.6), ce=(-1, 0, 0.6), gume=(0.6, 0.6, -0.5)), [
        (1.0, dict(luz=0.45, bacia=(0, 4.7, 0.5), cima=(-0.05, 1, 0.24), cab=(-14, 0, 0), md=(5.4, 7.6, -1.0), me=(-5.2, 7.2, -1.0), gume=(0.7, 0.75, -0.2))),
        (1.2, dict(luz=0, bacia=(-0.1, 4.4, 0.3), cima=(0.0, 1, -0.24), cab=(-5, 0, 0), me=(-3.0, 6.2, -2.0), md=(4.4, 4.8, -0.8), pe=(-1.9, 1.2, 0.9), pd=(1.7, 1.2, -0.7), gume=(0.65, -0.6, -0.4))),
        (1.0, dict(bacia=(-0.2, 3.7, 0.3), cima=(0.0, 1, -0.32), cab=(-6, 0, 0), md=(4.5, 4.0, -0.8), pd=(1.9, 1.2, 0.4), pe=(-2.0, 1.2, 1.4), gume=(0.8, -0.5, -0.3))),
        (1.8, dict(bacia=(-0.3, 2.8, 0.4), cima=(0.04, 1, -0.20), cab=(2, 0, 0), me=(-3.6, 3.6, -1.0), md=(4.2, 2.4, -0.4), pd=(1.7, 0.9, 2.6), pe=(-2.1, 0.9, 2.6), arma=(6.6, 0.6, 7.4), gume=(0.95, 0.03, -0.25), po=(0, 1.6, 0.8))),
        (1.4, dict(bacia=(-0.4, 2.7, 0.4), cima=(-0.14, 1, -0.02), cab=(12, -10, 0), me=(-4.0, 2.8, -0.4), md=(3.4, 2.0, 0.2), chao=0.2)),
        (0.8, dict(bacia=(-0.8, 2.6, 0.3), cima=(-0.70, 0.75, -0.18), frente=(-0.5, -0.3, -1), cab=(-4, -6, 0), me=(-7.4, 1.6, 0.6), md=(-1.4, 3.4, -3.0), ce=(0, 0.6, 1), chao=0.5)),
        (1.2, dict(bacia=(-1.2, 2.5, 0.2), cima=(-0.92, 0.42, -0.20), frente=(-0.3, -0.8, -0.8), cab=(-8, -8, 0), me=(-9.0, 0.9, 2.0), md=(-5.4, 1.4, -4.4), pd=(1.6, 0.9, 1.6), pe=(1.0, 0.9, 2.6), chao=0.8)),
        (0.7, dict(bacia=(-1.5, 2.3, 0.0), cima=(-0.98, 0.02, -0.18), frente=(0, -1, -0.12), cab=(-12, 0, 0), me=(-8.2, 0.8, 4.2), md=(-9.4, 0.8, -5.4), pd=(1.7, 1.8, -0.8), pe=(1.8, 1.6, 1.7), jd=(0, -1, 0), je=(0, -1, 0.2), chao=1.0, olhos=0, po=(-8, 0.0, 1.2))),
        (0.9, dict(cima=(-0.98, 0.09, -0.18), cab=(-18, 0, 10), me=(-7.6, 1.0, 4.6))),
        (1.2, dict(bacia=(-1.0, 2.1, 0.0), cima=(-0.98, 0.0, -0.18), cab=(-6, 0, 24), me=(-5.0, 0.8, 7.4), md=(-10.6, 0.8, -5.2), pd=(6.6, 1.0, -2.4), pe=(5.4, 1.0, 4.4), jd=(0, 0.3, -1), je=(0, 0.3, 1), largada=0.4)),
        (6.0, dict(bacia=(-0.8, 2.0, 0.0), cab=(-8, 0, 30), me=(-2.4, 0.7, 8.4), pd=(8.6, 0.9, -2.8), pe=(6.8, 0.9, 5.8), largada=0.4))]),
}
# Desmaio: cai de joelhos igual, mas ali o corpo dobra sobre os braços e fica, respirando (os quatro últimos em ciclo).
LADO_ = QUEDAS["left"][0]
AGARRA = 5                                               # passos comuns às duas
DESMAIO = {
    "down": [
        (1.0, dict(bacia=(0.0, 2.7, -0.6), cima=(0.66, 0.80, 0.26), cab=(8, 4, 0), me=(6.6, 1.6, 2.6), md=(2.6, 1.8, 4.2), frente=(0.3, -0.2, 1), chao=0.5, saia=30)),
        (1.0, dict(bacia=(-1.6, 2.5, -0.8), cima=(0.95, 0.26, 0.10), cab=(16, 4, 0), me=(5.6, 0.8, 4.4), md=(4.4, 1.2, 4.8), frente=(0.2, 0.0, 1), pd=(-2.4, 1.6, 2.4), pe=(-1.8, 0.9, 2.8), jd=(1, 0.2, 1), je=(1, 0, 1), chao=1.0, olhos=0, saia=74, po=(5, 0.8, 0.6))),
        (1.6, dict(bacia=(-1.6, 2.4, -0.8), cima=(0.97, 0.16, 0.12), cab=(14, 2, -10), pd=(-1.0, 1.8, 3.6), pe=(-0.4, 0.9, 4.0), md=(4.6, 1.6, 4.6), saia=92))],
    "left": [
        (1.0, dict(bacia=(0.9, 2.7, 0), cima=(-0.62, 0.80, 0.16), cab=(10, 0, 0), me=(-5.2, 1.6, 3.2), md=(-6.0, 1.6, -1.6), arma=(-11.0, 1.4, 4.4), gume=(0.6, -0.2, 0.3), chao=0.5, saia=30)),
        (1.0, dict(bacia=(1.8, 2.5, -0.6), cima=(-0.95, 0.24, 0.10), frente=(-0.2, -0.1, 1), cab=(16, 0, 0), me=(-4.6, 1.4, 4.4), md=(-5.6, 0.8, 4.4), pd=(2.0, 0.9, 2.8), pe=(2.6, 1.6, 2.4), jd=(-1, 0, 1), je=(-1, 0.2, 1), arma=(-12.0, 0.5, 9.8), gume=(0.95, 0.03, 0.1), chao=1.0, olhos=0, saia=74, po=(-5, 0.8, 0.6))),
        (1.6, dict(bacia=(1.8, 2.4, -0.6), cima=(-0.97, 0.15, 0.12), cab=(14, 0, -14), pd=(0.6, 0.9, 4.0), pe=(1.2, 1.8, 3.6), saia=92))],
    "up": [
        (1.0, dict(bacia=(0.0, 2.7, 0.4), cima=(-0.66, 0.80, -0.26), cab=(8, 0, 0), me=(-6.6, 1.6, 0.0), md=(-3.0, 1.8, -3.6), frente=(-0.6, -0.3, -1), chao=0.5, saia=30)),
        (1.0, dict(bacia=(0.7, 2.5, 0.8), cima=(-0.95, 0.24, -0.06), cab=(18, 0, 0), me=(-6.4, 0.8, -1.4), md=(-5.4, 0.8, -3.0), frente=(-0.1, -0.35, -1), pd=(1.4, 1.2, -1.8), pe=(3.4, 0.9, 1.0), jd=(-1, 0.4, -1), je=(-1, 0.6, -0.6), chao=1.0, olhos=0, saia=60, po=(-5, 0.4, 0.6))),
        (1.6, dict(bacia=(0.7, 2.6, 0.8), cima=(-0.97, 0.14, -0.06), cab=(34, 0, 0), pe=(2.2, 0.9, 1.4), pd=(0.8, 1.2, -2.4), saia=76))]}


def gira(est, graus):
    """O estado inteiro girado em volta do pé."""
    c, s = math.cos(math.radians(graus)), math.sin(math.radians(graus))
    v = lambda p: p and (p[0] * c + p[2] * s, p[1], p[2] * c - p[0] * s)
    est = dict(est, **{k: v(est[k]) for k in VETORES if k in est})
    if est.get("po"):
        x, _, z = v((est["po"][0], 0, est["po"][1]))
        est["po"] = (x, z, est["po"][2])
    for k in ("rabo", "asas"):                              # listas de pontos no mundo
        if est.get(k):
            est[k] = [v(p) for p in est[k]]
    return est


def _giro(graus, outro):
    def leva(p, eixo=False):
        p = gira({"cima": p}, graus)["cima"]
        return (-p[0], p[1], p[2]) if outro else p
    return leva


def espelha(est):
    """A mesma queda para o outro lado, com a arma na mão certa: o corpo troca de lado e, até a arma cair, cada mão faz o seu papel."""
    v = lambda p: p and (-p[0], p[1], p[2])
    if not est["arma"]:
        q = Quadro(est["cima"], est["frente"])

        def papel(p, b=(0, 0, 0)):
            d = add(p, mul(b, -1))
            return add(p, mul(q.right, -2 * ponto(d, q.right)))
        pescoco = add(est["bacia"], mul(q.up, 5.0))
        mao = {k: papel(est[k], pescoco) for k in ("md", "me")}
        mao.update({k: papel(est[k]) for k in ("cd", "ce")})
        est = dict(est, md=mao["me"], me=mao["md"], cd=mao["ce"], ce=mao["cd"])
    est = dict(est, **{k: v(est[k]) for k in VETORES if k in est})
    if "asa" in est:
        est["asa"] = est["asa"][::-1]
    est.update(md=est["me"], me=est["md"], cd=est["ce"], ce=est["cd"], pd=est["pe"], pe=est["pd"], jd=est["je"], je=est["jd"])
    est["cab"] = (est["cab"][0], -est["cab"][1], -est["cab"][2])
    if est.get("po"):
        est["po"] = (-est["po"][0], *est["po"][1:])
    for k in ("rabo", "asas"):
        if est.get(k):
            est[k] = [v(p) for p in est[k]]
    return est


def passos(vista, desmaio=False, povo=None):
    """[(tempo, estado completo)] da queda inteira, em qualquer das 8 direções."""
    queda, pe, deitado, outro = (povo.OITO if povo else OITO)[vista]
    out = []
    for tempo, est in _passos(vista if povo else queda, desmaio, povo):
        k = est["chao"]
        graus = pe + (deitado - pe) * k
        est = gira(est, graus)
        if povo:                                            # quem se parte põe os pedaços no chão com o mesmo giro
            est["outro"], est["giro_mundo"] = outro, _giro(graus, outro)
        out.append((tempo, espelha(est) if outro else est))
    return out


def _passos(vista, desmaio, povo):
    if povo:
        base, lista = povo.queda(vista, desmaio)
    else:
        base, lista = QUEDAS[vista]
        if desmaio:
            lista = lista[:AGARRA] + DESMAIO[vista]
    est, out = dict(base), []
    for tempo, muda in lista:
        est = dict(est, po=None, fx=None, treme=0, folego=0.0)
        est.update(muda)
        out.append((tempo, est))
    if desmaio:
        out += [(t, dict(out[-1][1], po=None, fx=None, folego=f)) for t, f in ((2.0, 0.5), (3.0, 1.0), (2.0, 0.5), (3.0, 0.0))]
    return out


def solta(rig):
    rig.__class__ = Caido
    return rig


def escala(est, k):
    """As medidas das quedas são as do humano: cada corpo leva as suas."""
    v = lambda p: p and mul(p, k)
    est = dict(est, **{n: v(est[n]) for n in ("bacia", "pd", "pe", "md", "me", "arma") if n in est})
    if est["arma"]:
        est["arma"] = (est["arma"][0], est["arma"][1] / k, est["arma"][2])
    for n in ("rabo", "asas"):
        if est.get(n):
            est[n] = [v(p) for p in est[n]]
    return est


def quadros(rig, vista, camadas, desmaio=False):
    """[(tempo, imagem, estado)]: corpo e camadas ({nome: (função, tipo)}, tipo = "arma", "cabeca" ou "") na mesma ordem de profundidade."""
    return [(t, chibi.white_flash(im, est["luz"]) if est["luz"] else im, est) for t, est, (im,) in cenas(rig, vista, [camadas], desmaio)]


def cenas(rig, vista, jogos, desmaio=False):
    """(tempo, estado, [imagem de cada jogo de camadas]): o corpo é montado uma vez por quadro, sem o clarão do golpe."""
    solta(rig)
    rig.side_view, rig.mirror = vista in ("left", "right"), False
    k = rig.o["leg_top"] / 4.8
    for tempo, est in passos(vista, desmaio, rig.povo):
        q = escala(est, k)
        if est["folego"]:                                   # as costas sobem e a cabeça vai junto
            x, y, z = q["cima"]
            q["cima"] = (x, y + 0.09 * est["folego"], z)
            o = rig.o["torso"]
            rig.o["torso"] = (o[0] + 0.45 * est["folego"], o[1], o[2] + 0.45 * est["folego"])
        pose = {"queda": q, "cloth": (0.05, 0.0, 0.05, 0.0)}
        corpo = rig.povo.monta(rig, DIRS[vista], pose) if rig.povo else rig.build(DIRS[vista], pose)
        if rig.povo:
            corpo = corpo + rig.povo.extra(rig, q)
        ims = []
        for camadas in jogos:
            formas = list(corpo)
            for nome, (fn, tipo) in camadas.items():
                f = lambda r, p, fn=fn: fn(r, p)
                f.arma, f.cabeca, f.arco = tipo == "arma", tipo == "cabeca", "draw_bow" in fn.__qualname__
                formas = formas + rig.draw(f, pose)
            im = chibi.render([sem(f) for f in formas])
            ims.append(rig.povo.acaba(rig, im, formas, q) if rig.povo else im)
        if est["folego"]:
            rig.o["torso"] = o
        yield tempo, {n: v for n, v in est.items() if n != "giro_mundo"}, ims


def sem(f):
    f.outline = False
    return f
