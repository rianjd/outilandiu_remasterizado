#!/usr/bin/env python3
"""Motor dos monstros (tools/sprites/monstros.py): esculpe o bicho em 3 eixos e devolve pixel art.

Cada massa (elipsoide, osso, plano) é cortada pelo raio do pixel, então a de trás nunca passa na frente
em nenhuma vista ou pose e todo membro nasce de dentro do tronco. A luz é uma só no membro inteiro
(a direção da superfície é alisada antes de virar tom), sem "bolas coladas", em 3 ou 4 tons chapados.
Eixos do bicho: r = direita dele, z = para a frente, h = altura; (0, 0, 0) = chão no meio dos pés.
"""
import math

import numpy as np
from scipy import ndimage as nd

from escultor import ik3

# Para onde o bicho olha na tela (direita, para quem olha). O lado direito é o esquerdo com a luz trocada, espelhado.
VISTAS = {"down": (0.0, 1.0), "down_left": (-0.68, 0.733), "left": (-0.95, 0.31), "up_left": (-0.74, -0.673), "up": (0.0, -1.0)}


def giro(pitch=0.0, yaw=0.0, roll=0.0, eixo=(0, 0, 0), mov=(0, 0, 0)):
    """Movimento rígido (R, t) em volta de `eixo`: pitch > 0 levanta a frente, yaw > 0 vira para a direita do bicho,
    roll > 0 tomba para a direita dele."""
    cy, sy, cp, sp, cr, sr = (f(a) for a in (yaw, pitch, roll) for f in (math.cos, math.sin))
    R = np.array([[cy, sy, 0], [-sy, cy, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]) @ np.array([[cr, 0, sr], [0, 1, 0], [-sr, 0, cr]])
    e = np.array(eixo, float)
    return R, e - R @ e + np.array(mov, float)


def depois(a, b):
    """Primeiro b, depois a."""
    return a[0] @ b[0], a[0] @ b[1] + a[1]


LUZ = np.array([-0.50, 0.42, 0.76])           # na vista: direita da tela, para quem olha, para cima
CORTES = (0.93, 0.36, -0.12)                  # luz -> tom 0 (brilho), 1 (base), 2 (sombra), 3 (fundo)


class Luz(tuple):
    """Material com luz própria: (núcleo, meio, beira). Não recebe sombra e acende 2 px em volta."""


class Vapor(tuple):
    """Material meio transparente (fumaça, membrana)."""
    alfa = 200


def curva(pts, n=5):
    """Catmull-Rom por pontos (r, z, h, raio)."""
    p = np.array([pts[0]] + list(pts) + [pts[-1]], float)
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for t in np.arange(n) / n:
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [p[-1]]


class Bicho:
    def __init__(self, vista, prof=0.45, w=150, h=120, ox=75, oy=84, esc=1.0):
        self.espelha = "right" in vista                                          # vista da direita: a da esquerda com a luz do outro lado
        vista = vista.replace("right", "left")
        self.costas = vista.startswith("up")
        self.luz = LUZ * (-1 if self.espelha else 1, 1, 1)
        F = VISTAS[vista]
        self.vista, self.prof, self.w, self.h, self.ox, self.oy, self.esc = vista, prof, w, h, ox, oy, esc
        self.V = np.array([[-F[1], F[0], 0], [F[0], F[1], 0], [0, 0, 1.0]])     # bicho -> (x, perto, altura)
        yy, xx = np.mgrid[0:h, 0:w]
        self.X, self.Y = xx - ox + 0.5, yy - oy + 0.5
        self.d = np.array([0, 1.0, prof])                                      # raio do pixel
        self.T = np.full((h, w), -1e9)
        self.N = np.zeros((h, w, 3))
        self.mat, self.memb, self.dt = (np.zeros((h, w), int) for _ in range(3))
        self.fixo = np.full((h, w), -1)
        self.mats, self.nomes, self.macio = [None], [None], {}
        self.solo = self.some = None                       # corta abaixo desta altura; (altura some, altura cheia)
        self.veu = 1.0                                     # quanto o bicho inteiro tapa (espectro que atravessa)
        self.amassado = False
        self.mundo = self.tronco = giro()                                      # queda (tudo); inclinação do tronco
        self.G, self.g = giro()                                                # o movimento em vigor: self.G @ q + self.g
        self.pisa = []                                                         # (x, perto, altura, raio, peso): de onde sai a sombra

    # ── projeção ──
    def pose(self, mundo=None, tronco=None, amassa=(1, 1, 1)):
        """amassa = (largura, comprimento, altura) do corpo mole: achata no baque, estica no pulo (só as massas; osso não engorda)."""
        self.mundo, self.tronco = mundo or self.mundo, tronco or self.tronco
        self.amassado = tuple(amassa) != (1, 1, 1)
        if self.amassado:
            self.tronco = depois(self.tronco, (np.diag(np.array(amassa, float)), np.zeros(3)))
        self.move()

    def move(self, r=0.0, z=0.0, h=0.0, pitch=0.0, yaw=0.0, roll=0.0, eixo=(0, 0, 0)):
        """O que vem depois anda (r, z, h) e gira em volta de `eixo`, em cima da pose do tronco."""
        self.G, self.g = depois(self.mundo, depois(self.tronco, giro(pitch, yaw, roll, eixo, (r, z, h))))

    def junta(self, eixo, pitch=0.0, yaw=0.0, roll=0.0):
        """O que vem depois gira em volta de `eixo`, em cima do movimento em vigor (queixo, tampa); devolve o de antes, para desfazer."""
        antes = self.G, self.g
        self.G, self.g = depois(antes, giro(pitch, yaw, roll, eixo))
        return antes

    def solta(self):
        """O que vem depois não segue o tronco (pernas: o pé é do chão)."""
        self.G, self.g = self.mundo

    def no_tronco(self, q):
        return tuple(self.tronco[0] @ np.array(q[:3], float) + self.tronco[1])

    def ve(self, q):
        return self.V @ (self.G @ np.array(q[:3], float) + self.g) * self.esc

    def tela(self, q):
        x, d, h = self.ve(q)
        return x, d * self.prof - h, d

    def frente(self):
        return self.vista == "down"

    def ponta(self):
        """De frente ou de costas: o corpo todo na mesma coluna da tela."""
        return self.vista in ("down", "up")

    def _id(self, lista, v):
        if v not in lista:
            lista.append(v)
        return lista.index(v)

    def _poe(self, m, t, n, mat, membro, dt=0, fixo=-1):
        m = m & (t > self.T)
        if self.solo is not None:
            m &= t * self.prof - self.Y > self.solo
        self.T[m], self.N[m] = t[m], n[m]
        self.mat[m], self.memb[m] = self._id(self.mats, mat), self._id(self.nomes, membro)
        self.dt[m] = dt[m] if isinstance(dt, np.ndarray) else dt
        self.fixo[m] = fixo[m] if isinstance(fixo, np.ndarray) else fixo
        return m

    def _janela(self, c, raio):
        """Só o pedaço da tela que uma esfera em c (na vista) pode tocar."""
        y, a = c[1] * self.prof - c[2] + self.oy, raio * math.sqrt(1 + self.prof ** 2) + 2
        x = c[0] + self.ox
        return (slice(max(0, int(y - a)), max(0, int(y + a) + 1)), slice(max(0, int(x - raio - 2)), max(0, int(x + raio + 2) + 1)))

    def _marcas(self, m, marcas, loc):
        """marcas = [(função(local) -> máscara, material ou None, tom fixo ou None)]"""
        for fn, mat, tom in marcas:
            s = m & fn(*loc)
            if mat is not None:
                self.mat[s] = self._id(self.mats, mat)
            if tom is not None:
                self.fixo[s] = tom

    # ── massas ──
    def massa(self, q, raios, mat, m="corpo", yaw=0.0, pitch=0.0, roll=0.0, dt=0, marcas=(), b=0.0):
        """Elipsoide; pitch > 0 levanta a ponta da frente, yaw > 0 vira para a direita do bicho."""
        cy, sy, cp, sp, cr, sr = (f(a) for a in (yaw, pitch, roll) for f in (math.cos, math.sin))
        Y = np.array([[cy, sy, 0], [-sy, cy, 0], [0, 0, 1]])
        P = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
        R = np.array([[cr, 0, sr], [0, 1, 0], [-sr, 0, cr]])
        M = self.V @ self.G @ Y @ P @ R
        A = (np.linalg.inv(M) if self.amassado else M.T) / (np.array(raios, float) * self.esc)[:, None]
        c = self.ve(q)
        self.pisa.append((c[0], c[1], c[2], (raios[0] + raios[1]) / 2 * self.esc, raios[0] * raios[1]))
        w = self._janela(c, max(raios) * self.esc * (1.6 if self.amassado else 1))
        X, Y = self.X[w], self.Y[w]
        o = np.stack([X - c[0], np.zeros_like(X) - c[1], -Y - c[2]], -1) @ A.T
        d = A @ self.d
        k, l, n = d @ d, o @ d, (o * o).sum(-1) - 1
        D = l * l - k * n
        T, N, L = np.full(self.T.shape, -1e9), np.zeros(self.N.shape), np.zeros(self.N.shape)
        t = (-l + np.sqrt(np.maximum(D, 0))) / k
        loc = o + t[..., None] * d
        nor = loc @ A
        nor /= np.maximum(np.linalg.norm(nor, axis=-1), 1e-6)[..., None]
        T[w], N[w], L[w] = np.where(D >= 0, t, -1e9), nor, loc
        loc = L
        s = self._poe(T > -1e8, T + b, N, mat, m, dt)
        self._marcas(s, marcas, (loc[..., 0], loc[..., 1], loc[..., 2]))
        return s

    def cadeia(self, pts, mat, m="corpo", dt=0, marcas=(), b=0.0, liso=True):
        """Tubo por pontos (r, z, h, raio); marcas recebem u (0..1 no comprimento) e v (altura da superfície)."""
        pts = curva(pts) if liso and len(pts) > 2 else [np.array(p, float) for p in pts]
        comp = [0.0]
        for p, q in zip(pts[:-1], pts[1:]):
            comp.append(comp[-1] + float(np.linalg.norm(q[:3] - p[:3])))
        T, N, U = np.full(self.T.shape, -1e9), np.zeros(self.N.shape), np.zeros(self.T.shape)
        n = max(int(comp[-1] * self.esc / 0.45), 2)
        for s in np.linspace(0, comp[-1], n + 1):
            i = min(max(int(np.searchsorted(comp, s)) - 1, 0), len(pts) - 2)
            f = (s - comp[i]) / max(comp[i + 1] - comp[i], 1e-6)
            p = pts[i] + (pts[i + 1] - pts[i]) * f
            c, r = self.ve(p), max(p[3] * self.esc, 0.3)
            self.pisa.append((c[0], c[1], c[2], r, r * 0.45))
            w = self._janela(c, r)
            ox, oh = self.X[w] - c[0], -self.Y[w] - c[2]
            k, l = 1 + self.prof ** 2, -c[1] + oh * self.prof
            D = l * l - k * (ox * ox + c[1] ** 2 + oh * oh - r * r)
            t = (-l + np.sqrt(np.maximum(D, 0))) / k
            z = (D >= 0) & (t > T[w])
            T[w][z], U[w][z] = t[z], s / max(comp[-1], 1e-6)
            N[w][z] = (np.stack([ox, t - c[1], oh + t * self.prof], -1) / r)[z]
        ok = self._poe(T > -1e8, T + b, N, mat, m, dt)
        self._marcas(ok, marcas, (U, N[..., 2]))
        return ok

    def osso(self, a, b_, ra, rb, mat, m="corpo", **k):
        return self.cadeia([tuple(a[:3]) + (ra,), tuple(b_[:3]) + (rb,)], mat, m, **k)

    def plano(self, pts, mat, tom=1, m="corpo", b=0.0):
        """Membrana, pena, folha: polígono chapado no espaço."""
        v = np.array([self.ve(p) for p in pts])
        x, y = v[:, 0], v[:, 1] * self.prof - v[:, 2]
        dentro, j = np.zeros(self.T.shape, bool), len(pts) - 1
        for i in range(len(pts)):
            if y[i] != y[j]:
                dentro ^= ((y[i] > self.Y) != (y[j] > self.Y)) & (self.X < (x[j] - x[i]) * (self.Y - y[i]) / (y[j] - y[i]) + x[i])
            j = i
        M = np.stack([x, y, np.ones(len(x))], 1)                      # profundidade ajustada ao plano
        c, *_ = np.linalg.lstsq(M, v[:, 1], rcond=1e-3)
        t = np.clip(c[0] * self.X + c[1] * self.Y + c[2], v[:, 1].min(), v[:, 1].max())
        return self._poe(dentro, t + b, np.tile(self.luz, self.T.shape + (1,)), mat, m, 0, np.full(self.T.shape, tom))

    def bloco(self, q, lados, mat, m="bloco", yaw=0.0, roll=0.0, b=0.0):
        """Pedra talhada: caixa com meia largura (r, z, h); cada face com o seu tom. Devolve f(a, b, c) -> ponto (-1..1)."""
        cy, sy, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(roll), math.sin(roll)

        def P(u, v, w):
            r, z, h = u * lados[0], v * lados[1], w * lados[2]
            r, h = r * cr + h * sr, -r * sr + h * cr
            return (q[0] + r * cy + z * sy, q[1] - r * sy + z * cy, q[2] + h)
        o, luz = self.V @ np.array(P(0, 0, 0)), self.luz / np.linalg.norm(LUZ)
        for e in range(3):
            for s in (1, -1):
                f = lambda a, c: P(*[s if k == e else (a if k == (e + 1) % 3 else c) for k in range(3)])
                n = self.V @ np.array(f(0, 0)) - o
                n /= np.linalg.norm(n)
                if n @ np.array([0, 1.0, self.prof]) > 0.02:                   # só as faces viradas para quem olha
                    k = n @ luz
                    self.plano([f(-1, -1), f(1, -1), f(1, 1), f(-1, 1)], mat, 0 if k > 0.72 else 1 if k > 0.30 else 2, m, b)
        return P

    def mancha(self, bolas, mat, tom=None, m="corpo"):
        """Pinta o membro já esculpido onde a superfície cai dentro de cada bola (r, z, h, raio r, raio z, raio h)."""
        P = np.stack([self.X, self.T, self.T * self.prof - self.Y], -1) / self.esc @ self.V
        P = (P - self.g) @ self.G
        for q in bolas:
            d = (((P - np.array(q[:3], float)) / np.array(q[3:], float)) ** 2).sum(-1) < 1
            s = d & (self.memb == self._id(self.nomes, m))
            self.mat[s] = self._id(self.mats, mat)
            if tom is not None:
                self.fixo[s] = tom

    # ── traços ──
    def px(self, q, mat, tom=1, dx=0, dy=0, folga=2.5):
        """Um pixel na superfície, só se nada estiver na frente do ponto."""
        x, y, d = self.tela(q)
        folga = min(folga, 1.5) if self.costas else folga                      # de costas nada atravessa a cabeça
        i, j = int(math.floor(x + 1e-6)) + self.ox + dx, int(math.floor(y + 1e-6)) + self.oy + dy
        if 0 <= i < self.w and 0 <= j < self.h and self.T[j, i] <= d + folga:
            self.mat[j, i], self.fixo[j, i] = self._id(self.mats, mat), tom
            self.memb[j, i] = self.memb[j, i] or self._id(self.nomes, "traco")
            self.T[j, i] = max(self.T[j, i], d)

    def face(self, q, raio, x=0.0):
        """O ponto da superfície de um membro virado para quem olha (x = passo para o lado na tela)."""
        return tuple(np.array(q[:3], float) + (self.V @ self.G).T @ np.array([x, raio * 0.92, raio * 0.4]))

    def adiante(self, q, k):
        """O mesmo ponto na tela, k px mais perto de quem olha (traço que nada pode cobrir)."""
        return tuple(np.array(q[:3], float) + (self.V @ self.G).T @ np.array([0, 1.0, self.prof]) * k)

    def linha(self, pts, mat, tom=1, folga=2.5, inteira=False):
        """inteira: nunca tira dois degraus seguidos, para o fio não abrir buraco (os do lote 1 foram aprovados sem isso)."""
        usados = []
        for a, b in zip(pts[:-1], pts[1:]):
            a, b = np.array(a, float), np.array(b, float)
            (xa, ya, _), (xb, yb, _) = self.tela(a), self.tela(b)
            n = int(max(abs(xb - xa), abs(yb - ya))) + 1
            for t in np.linspace(0, 1, n + 1):
                x, y, _ = self.tela(a + (b - a) * t)
                k = (math.floor(x + 1e-6), math.floor(y + 1e-6))
                if k not in [u[0] for u in usados]:
                    usados.append((k, tuple(a + (b - a) * t)))
        ks, tirou = [u[0] for u in usados], False
        for i, (k, q) in enumerate(usados):                            # sem degrau em L
            tirou = not (tirou and inteira) and 0 < i < len(ks) - 1 and abs(ks[i - 1][0] - ks[i + 1][0]) == 1 and abs(ks[i - 1][1] - ks[i + 1][1]) == 1
            if not tirou:
                self.px(q, mat, tom, folga=folga)

    def desenho(self, q, linhas, leg, folga=3.0, espelha=False):
        """Rosto pixel a pixel: `linhas` de texto centradas no ponto; leg = {letra: (material, tom)}."""
        w = len(linhas[0])
        for j, l in enumerate(linhas):
            for i, ch in enumerate(l[::-1] if espelha else l):
                if ch in leg:
                    self.px(q, leg[ch][0], leg[ch][1], i - w // 2, j - len(linhas) // 2, folga)

    # ── acabamento ──
    def fim(self):
        """Pinta só o pedaço da tela que tem bicho."""
        y, x = np.nonzero(self.mat)
        w = (slice(max(0, y.min() - 6), y.max() + 7), slice(max(0, x.min() - 6), x.max() + 7))
        todo = {k: getattr(self, k) for k in ("T", "N", "mat", "memb", "dt", "fixo", "X", "Y")}
        for k, v in todo.items():
            setattr(self, k, v[w])
        a = np.zeros((self.h, self.w, 4), np.uint8)
        a[w] = self._pinta()
        for k, v in todo.items():
            setattr(self, k, v)
        return a[:, ::-1] if self.espelha else a

    def _pinta(self):
        cheio = self.mat > 0
        for k in range(1, len(self.nomes)):
            m = self.memb == k
            s = self.macio.get(self.nomes[k], 1.4)
            if not m.any() or not s:
                continue
            peso = nd.gaussian_filter(m.astype(float), s)
            for e in range(3):
                g = nd.gaussian_filter(np.where(m, self.N[..., e], 0), s) / np.maximum(peso, 1e-6)
                self.N[..., e][m] = g[m]
        self.N /= np.maximum(np.linalg.norm(self.N, axis=-1), 1e-6)[..., None]
        luz = self.N @ (self.luz / np.linalg.norm(LUZ))
        dir_ = -1 if self.espelha else 1
        tom = sum((luz <= c).astype(int) for c in CORTES)
        anda = lambda a, dx, dy: np.roll(a, (dy, dx), (0, 1))
        for _ in range(2):                                             # áreas nítidas
            votos = np.zeros((4,) + tom.shape)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    q = (anda(self.memb, dx, dy) == self.memb) & (anda(self.mat, dx, dy) == self.mat)
                    w = 2.2 if (dx, dy) == (0, 0) else 1.0 if dx and dy else 1.4
                    for k in range(4):
                        votos[k] += w * (q & (anda(tom, dx, dy) == k))
            tom = np.where(cheio, votos.argmax(0), tom)
        tom = tom + self.dt
        sombra = np.zeros(tom.shape, bool)
        for dx, dy in ((0, 1), (dir_, 0), (dir_, 1)):                        # quem cobre joga sombra embaixo e à direita
            sombra |= (anda(self.T, dx, dy) > self.T + 1.6) & (anda(self.memb, dx, dy) != self.memb)
        tom[sombra] = np.maximum(tom + 1, 2)[sombra]
        for dx, dy in ((-dir_, 0), (0, -1)):                              # do outro lado, 1 px só onde os tons se confundem
            z = (anda(self.T, dx, dy) > self.T + 1.6) & (anda(self.memb, dx, dy) != self.memb) & (anda(self.mat, dx, dy) == self.mat)
            z &= (anda(tom, dx, dy) == tom) & ~sombra
            tom[z] += 1
        tom = np.where(self.fixo >= 0, self.fixo, tom)
        a = np.zeros(self.mat.shape + (4,), np.uint8)
        for i, r in enumerate(self.mats[1:], 1):
            for k in range(4):
                a[(self.mat == i) & (np.clip(tom, 0, len(r) - 1) == min(k, len(r) - 1))] = tuple(r[min(k, len(r) - 1)]) + (255,)
        a[..., 3] = np.where(np.isin(self.mat, [i for i, r in enumerate(self.mats) if isinstance(r, Vapor)]), Vapor.alfa, a[..., 3])
        self._acende(a)
        if self.some:                                                  # some para baixo em três degraus
            k = np.clip((self.T * self.prof - self.Y - self.some[0]) / (self.some[1] - self.some[0]), 0, 1)
            a[..., 3] = np.where(cheio, np.choose(np.minimum((k * 4).astype(int), 3), [90, 150, 205, 255]), 0)
        if self.veu < 1:
            a[..., 3] = (a[..., 3] * self.veu).astype(np.uint8)
        return a

    def sombra(self):
        """Elipse no chão, em px da tela a partir do pé: (x, y, raio maior, raio menor, giro, altura do corpo no ar)."""
        p = np.array(self.pisa)
        w = p[:, 4] / p[:, 4].sum()
        q = p[:, :2] * (1, self.prof)
        c = (q * w[:, None]).sum(0)
        k = (q - c).T @ ((q - c) * w[:, None]) + np.diag([(p[:, 3] ** 2 * w).sum() / 4, (p[:, 3] ** 2 * w).sum() / 4 * self.prof ** 2])
        v, e = np.linalg.eigh(k)
        ang = math.atan2(e[1, 1], e[0, 1])
        ang = (ang + math.pi / 2) % math.pi - math.pi / 2
        lado = -1 if self.espelha else 1
        return c[0] * lado, c[1], 2 * math.sqrt(v[1]), 2 * math.sqrt(v[0]), ang * lado, max(0.0, float((p[:, 2] - p[:, 3]).min()))

    def _acende(self, a):
        """Luz própria: núcleo claro, beira na cor da luz e um halo de 2 px em dois degraus, no corpo e no ar."""
        luz = np.isin(self.mat, [i for i, r in enumerate(self.mats) if isinstance(r, Luz)])
        if not luz.any():
            return
        fundo = nd.distance_transform_edt(luz)
        fino = nd.maximum_filter(fundo, 3) < 1.5                              # traço de 1 px é todo núcleo
        for i, r in enumerate(self.mats):
            if isinstance(r, Luz):
                m = self.mat == i
                a[m] = r[1] + (255,)
                a[m & ((fundo > 1.2) | fino)] = r[0] + (255,)
                f = m & (self.fixo >= 0)
                for k in range(3):
                    a[f & (self.fixo == k)] = r[k] + (255,)
        d, (j, i) = nd.distance_transform_edt(~luz, return_indices=True)
        cor = np.array([(r[2] if isinstance(r, Luz) else (0, 0, 0)) for r in self.mats], float)[self.mat[j, i]]
        for perto, longe, mistura, ar in ((0, 1.5, 0.50, 120), (1.5, 2.3, 0.22, 55)):
            m = (d > perto) & (d <= longe)
            c = m & (a[..., 3] > 0)
            a[c, :3] = (a[c, :3] * (1 - mistura) + cor[c] * mistura).astype(np.uint8)
            v = m & (a[..., 3] == 0)
            a[v] = np.concatenate([cor[v], np.full((v.sum(), 1), ar)], 1).astype(np.uint8)
