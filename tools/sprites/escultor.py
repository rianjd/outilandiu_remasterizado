#!/usr/bin/env python3
"""Escultor: corpo de bicho grande montado por massas (cápsulas e elipses) presas a um esqueleto.

As massas só dão a FORMA. Pele e juba (`lisos`) são pintadas de uma vez no corpo inteiro (`alisa`):
tom base em quase tudo, sombra só do lado oposto da luz e embaixo do que cobre, luz só numa faixa
fina no topo dos ombros e da cabeça. Nunca uma esfera sombreada por músculo (reprovado: "bolas coladas").
Os outros materiais (arma, chifre) são iluminados do topo esquerdo em faixas chapadas.
Coordenadas em pixels do mundo: (0, 0) = chão entre os pés, y para cima é negativo.
Usado por tools/sprites/ogro.py e tools/sprites/minotauro.py.
"""
import math

import numpy as np
from PIL import Image
from scipy import ndimage as nd

LUZ = np.array([-0.52, -0.68, 0.52])
CORTES = (0.90, 0.34, -0.18, -0.70)      # luz -> tom 0 (brilho), 1 (claro), 2 (meio), 3 (sombra), 4 (fundo)


class Tela:
    def __init__(self, w=200, h=150, ox=100, oy=115):
        self.w, self.h, self.ox, self.oy = w, h, ox, oy
        self.mat = np.zeros((h, w), int)             # material (1..), 0 = vazio
        self.tom = np.zeros((h, w), int)
        self.part = np.zeros((h, w), int)            # número da massa que ficou por cima
        self.n = 0
        self.lisos, self.agora = (), "corpo"           # rampas alisadas; membro que está sendo desenhado
        self.dono, self.cheio = np.zeros((h, w), int), {}
        self.mats = [None]
        self.yy, self.xx = np.mgrid[0:h, 0:w]
        self.gira(0)

    def gira(self, ang, dx=0.0, dy=0.0):
        """Dali em diante desenha com o corpo girado em volta do pé (tombo) e deslocado: as massas são
        pintadas já na posição nova, com a mesma luz; nenhum pixel pronto é girado."""
        c, s = math.cos(ang), math.sin(ang)
        self.giro = (c, s, dx, dy)
        x, y = self.xx - self.ox + 0.5 - dx, self.yy - self.oy + 0.5 - dy
        self.X, self.Y = x * c + y * s, -x * s + y * c
        self.luz = np.array([LUZ[0] * c + LUZ[1] * s, -LUZ[0] * s + LUZ[1] * c, LUZ[2]])

    def _tela(self, x, y):
        c, s, dx, dy = self.giro
        return int(math.floor(x * c - y * s + dx + self.ox + 1e-6)), int(math.floor(x * s + y * c + dy + self.oy + 1e-6))

    def material(self, rampa):
        if rampa not in self.mats:
            self.mats.append(rampa)
        return self.mats.index(rampa)

    def _marca(self, m):
        self.cheio.setdefault(self.agora, np.zeros(self.mat.shape, bool))[m] = True
        self.dono[m] = list(self.cheio).index(self.agora) + 1

    def _pinta(self, m, luz, rampa, grupo, only=None, max_tom=None, min_tom=0):
        if only is not None:
            m = m & only
        t = np.zeros(self.mat.shape, int)
        for c in CORTES:
            t += luz <= c
        t = np.clip(t, min_tom, (len(rampa) - 1) if max_tom is None else max_tom)
        if rampa in self.lisos:
            t[:] = 1
        self._marca(m)
        if grupo is None:
            self.n += 1
            grupo = self.n
        self.mat[m], self.tom[m], self.part[m] = self.material(rampa), t[m], grupo
        return grupo

    def novo(self):
        """Número de grupo: massas do mesmo grupo não fazem sombra de contato entre si."""
        self.n += 1
        return self.n

    def elipse(self, x, y, rx, ry, rampa, ang=0.0, luz=0.0, g=None, chato=1.0, **k):
        c, s = math.cos(ang), math.sin(ang)
        dx, dy = self.X - x, self.Y - y
        u, v = (dx * c + dy * s) / rx, (-dx * s + dy * c) / ry
        q = u * u + v * v
        nx, ny = (u * c - v * s) * chato, (u * s + v * c) * chato
        nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
        return self._pinta(q <= 1, nx * self.luz[0] + ny * self.luz[1] + nz * self.luz[2] + luz, rampa, g, **k)

    def osso(self, a, b, ra, rb, rampa, luz=0.0, g=None, chato=1.0, **k):
        """Cápsula de a até b, raio de ra a rb."""
        (ax, ay), (bx, by) = a, b
        dx, dy = bx - ax, by - ay
        t = np.clip(((self.X - ax) * dx + (self.Y - ay) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
        r = ra + (rb - ra) * t
        nx, ny = (self.X - ax - t * dx) / r, (self.Y - ay - t * dy) / r
        q = nx * nx + ny * ny
        nx, ny = nx * chato, ny * chato
        nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
        return self._pinta(q <= 1, nx * self.luz[0] + ny * self.luz[1] + nz * self.luz[2] + luz, rampa, g, **k)

    def poli(self, pts, rampa, tom=1, g=None):
        """Polígono chapado (pano, lâmina)."""
        m = np.zeros(self.mat.shape, bool)
        j = len(pts) - 1
        for i in range(len(pts)):
            (xi, yi), (xj, yj) = pts[i], pts[j]
            cruza = (yi > self.Y) != (yj > self.Y)
            if yi != yj:
                m ^= cruza & (self.X < (xj - xi) * (self.Y - yi) / (yj - yi) + xi)
            j = i
        if g is None:
            self.n += 1
            g = self.n
        self.mat[m], self.tom[m], self.part[m] = self.material(rampa), tom, g
        self._marca(m)
        return m

    def linha(self, pts, rampa, tom, sobre=None):
        """Traço de 1 px (dobra, sulco); `sobre` = só em cima desse material."""
        mat = self.material(rampa)
        for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
            n = int(max(abs(bx - ax), abs(by - ay))) + 1
            for t in np.linspace(0, 1, n + 1):
                x, y = self._tela(ax + (bx - ax) * t, ay + (by - ay) * t)
                if 0 <= x < self.w and 0 <= y < self.h and (sobre is None or self.mat[y, x] == self.material(sobre)):
                    self.mat[y, x], self.tom[y, x], self.part[y, x] = mat, tom, -1

    def px(self, x, y, rampa, tom):
        x, y = self._tela(x, y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.mat[y, x], self.tom[y, x] = self.material(rampa), tom
            self.part[y, x] = -1

    def carimbo(self, img, x, y, vazio=False):
        """Cola um recorte pronto (cores próprias) com o canto em (x, y)."""
        a = np.asarray(img)
        for j, i in zip(*np.nonzero(a[..., 3])):
            px, py = int(round(x + self.ox)) + i, int(round(y + self.oy)) + j
            if 0 <= px < self.w and 0 <= py < self.h and not (vazio and self.mat[py, px]):
                c = tuple(int(v) for v in a[j, i, :3])
                self.mat[py, px], self.tom[py, px], self.part[py, px] = self.material((c,)), 0, -2

    def limpa(self):
        """Áreas nítidas: dentro da mesma massa, pixel sozinho pega o tom da maioria em volta."""
        for _ in range(2):
            votos = np.zeros((5,) + self.tom.shape)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    p, t = np.roll(self.part, (dy, dx), (0, 1)), np.roll(self.tom, (dy, dx), (0, 1))
                    w = 2.2 if (dy, dx) == (0, 0) else 1.0 if dy and dx else 1.4
                    for k in range(5):
                        votos[k] += w * ((p == self.part) & (t == k))
            z = self.part > 0
            self.tom[z] = votos.argmax(0)[z]

    def contato(self):
        """Sombra de 1 px que uma massa joga na de baixo (à direita e embaixo dela)."""
        for dy, dx in ((1, 0), (0, 1)):
            p, m = np.roll(self.part, (dy, dx), (0, 1)), np.roll(self.mat, (dy, dx), (0, 1))
            z = (self.part > 0) & ~np.isin(self.mat, [self.material(r) for r in self.lisos]) & (p > self.part) & (m > 0) & (self.mat > 0) & ~getattr(self, "_c", np.zeros_like(self.part, bool))
            fundo = np.array([0] + [len(r) - 1 for r in self.mats[1:]])[self.mat]
            self.tom[z] = np.minimum(self.tom + 1, np.minimum(fundo, 3))[z]
            self._c = getattr(self, "_c", np.zeros_like(self.part, bool)) | z

    def alisa(self, larg, topo, junta=(), longe=()):
        """Uma luz só no corpo inteiro. larg = largura da sombra de cada membro; topo = {membro: até quantos
        px abaixo do alto dele a luz vai}; junta = pares (de baixo, de cima) que se emendam sem linha;
        longe = membros do outro lado do corpo, inteiros no tom de sombra."""
        nomes = [None] + list(self.cheio)
        liso = np.isin(self.mat, [self.material(r) for r in self.lisos]) & (self.part > 0)
        lado = 1 if LUZ[0] < 0 else -1
        move = lambda a, dx, dy: np.roll(a, (dy, dx * lado), (0, 1))
        tom = self.tom.copy()
        for i, n in enumerate(nomes[1:], 1):
            z, c = liso & (self.dono == i), self.cheio[n]
            if not z.any():
                continue
            w = larg.get(n, 2)
            tom[z & ~move(c, -w, -int(round(w * 0.6)))] = 2
            if n in topo:
                alto = np.nonzero(c.any(1))[0][0]
                tom[z & ~move(c, 1, 1) & (self.yy < alto + topo[n]) & move(c, -2, -1)] = 0
            if n in longe:
                tom[z] = 2
        solto = [(nomes.index(a), nomes.index(b)) for a, b in junta if a in nomes and b in nomes]
        for dx, dy in ((0, 1), (1, 1), (1, 2), (-1, 0), (0, 3)):        # sombra de quem cobre; do outro lado, 1 px de divisão
            p, d = move(self.part, dx, dy), move(self.dono, dx, dy)
            s = liso & (p > self.part) & (d != self.dono) & (d > 0)
            if dy == 3:
                s &= np.isin(d, [i for i, n in enumerate(nomes) if n in ("cabeca", "pano", "juba")])
            for a, b in solto:
                s &= ~((self.dono == a) & (d == b))
            tom[s] = 2
        votos = np.zeros((3,) + tom.shape)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                q, t = np.roll(self.dono, (dy, dx), (0, 1)), np.roll(tom, (dy, dx), (0, 1))
                for k in range(3):
                    votos[k] += (2.2 if (dy, dx) == (0, 0) else 1.0 if dy and dx else 1.4) * ((q == self.dono) & (t == k) & np.roll(liso, (dy, dx), (0, 1)))
        self.tom[liso] = np.where(tom == 0, 0, votos.argmax(0))[liso]

    def imagem(self):
        a = np.zeros((self.h, self.w, 4), np.uint8)
        for i, r in enumerate(self.mats[1:], 1):
            for t, c in enumerate(r):
                a[(self.mat == i) & (self.tom == t)] = tuple(c) + (255,)
        return a


def ik(a, b, l1, l2, lado):
    """Junta do meio (joelho, cotovelo) entre a e b; lado +1/-1 escolhe para onde dobra."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = max(math.hypot(dx, dy), 1e-3)
    if d >= l1 + l2 - 0.01:
        return (a[0] + dx * l1 / (l1 + l2), a[1] + dy * l1 / (l1 + l2))
    k = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(l1 * l1 - k * k, 0))
    return (a[0] + dx * k / d - dy * h / d * lado, a[1] + dy * k / d + dx * h / d * lado)


def poeira(tela, x, y, k, rampa, larg=4, forca=1.0):
    """Pó da pisada: nasce na sola (x = meio do pé, y = chão) e abre rente ao chão para os dois lados.
    k = 0 (contato) .. 3. Só cai em pixel vazio: nunca cobre o pé."""
    passos = [[(0.8, 1.9, 1.5)], [(2.6, 2.4, 1.9), (0.4, 1.6, 1.0)], [(3.8, 2.0, 1.5), (1.2, 1.2, 0.8)], [(4.6, 1.5, 0.9)]]
    if not 0 <= k < 4:
        return
    livre = tela.mat == 0
    for lado in (-1, 1):
        for d, rx, ry in passos[k]:
            cx = x + lado * (larg + d * forca)
            tela.elipse(cx, y - ry * forca * 0.8, rx * forca, ry * forca, rampa, only=livre & (tela.Y < y + 1), chato=0.8, luz=0.15, max_tom=1)


# ─── Boneco: esqueleto em 3 eixos (r = direita do bicho, z = para a frente, h = altura) ──
VISTAS = {"down": (0.0, 1.0), "left": (-0.95, 0.31), "up": (0.0, -1.0)}
PROF = 0.28                  # quanto a profundidade desce na tela (3/4 de cima)


class Boneco:
    """Projeta pontos (r, z, h) na vista e guarda as partes para pintar da mais longe para a mais perto."""

    def __init__(self, vista, tela=None):
        self.F = VISTAS[vista]
        self.R = (-self.F[1], self.F[0])
        self.vista, self.t, self.fila = vista, tela or Tela(), []

    def p(self, q):
        r, z, h = q
        return (r * self.R[0] + z * self.F[0], (r * self.R[1] + z * self.F[1]) * PROF - h)

    def fundo(self, q):
        """Quanto o ponto está perto de quem olha."""
        return q[0] * self.R[1] + q[1] * self.F[1]

    def largo(self, rr, rz):
        """Meia largura na tela de uma massa de raio rr (lados) e rz (frente)."""
        return math.hypot(rr * self.R[0], rz * self.F[0])

    def vira(self, q, ang, eixo=(0.0, 0.0)):
        c, s, r, z = math.cos(ang), math.sin(ang), q[0] - eixo[0], q[1] - eixo[1]
        return (r * c - z * s + eixo[0], r * s + z * c + eixo[1], q[2])

    def parte(self, chave, fn, membro="corpo"):
        self.fila.append((chave, len(self.fila), fn, membro))

    def massa(self, q, rr, rz, rh, rampa, ang=0.0, **k):
        x, y = self.p(q)
        return self.t.elipse(x, y, self.largo(rr, rz), rh, rampa, ang, **k)

    def fim(self):
        for _, _, fn, membro in sorted(self.fila, key=lambda f: (f[0], f[1])):
            self.t.agora = membro
            fn()
        self.t.limpa()
        self.t.contato()
        return self.t


def ik3(a, b, l1, l2, dobra):
    """Junta em 3 eixos: `dobra` = direção para onde o joelho/cotovelo aponta."""
    a, b, d = np.array(a, float), np.array(b, float), np.array(dobra, float)
    v = b - a
    n = max(np.linalg.norm(v), 1e-3)
    if n > l1 + l2 - 0.05:                          # não estica além do osso: a mão/pé fica no alcance
        b = a + v * (l1 + l2 - 0.05) / n
        v, n = b - a, l1 + l2 - 0.05
    k = (l1 * l1 - l2 * l2 + n * n) / (2 * n)
    h = math.sqrt(max(l1 * l1 - k * k, 0))
    d = d - v * (d @ v) / (n * n)
    d = d / max(np.linalg.norm(d), 1e-3)
    return tuple(a + v * k / n + d * h), tuple(b)
