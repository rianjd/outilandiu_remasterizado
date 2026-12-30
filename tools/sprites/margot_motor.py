#!/usr/bin/env python3
"""Motor da Margot: o dos monstros (monstros_motor.Bicho) para bicho de 9 tiles. Acrescenta o que só aparece em corpo grande:
placas angulosas de pedra rachada presas ao couro (andam com ele), malha de asa, acabamento chapado (cor da peça, um bloco de sombra, um fundo e a luz de borda de 1 px).
Aqui os eixos são os da tela: x = direita, z = para quem olha, h = altura."""
import math

import numpy as np
from scipy import ndimage as nd

from monstros_motor import Bicho, curva, giro

LADO = np.array([-0.55, -0.42, 0.72])          # luz de um lado só (cima e esquerda): nunca acende o meio do tubo
CORTES3 = (0.50, -0.04)                       # luz -> bloco claro, cor da peça, bloco de sombra; sem meio-termo
ANDA = lambda a, dx, dy: np.roll(a, (dy, dx), (0, 1))


class Grande(Bicho):
    def __init__(self, w, h, ox, oy, prof=0.70):
        super().__init__("down", prof, w, h, ox, oy)
        self.V = np.eye(3)
        self.S, self.A, self.R = (np.zeros((h, w)) for _ in range(3))        # ao longo, em volta (rad, 0 = dorso) e raio do tubo
        self.placas = {}                                                      # membro -> (tamanho, semente): rachadura no couro (S, A)
        self.sementes = {}                                                    # membro -> (G, g, escala, pontos): rachadura no espaço, igual dos dois lados
        self.perfil = {}                                                      # membro -> [(S, raio)] dos tubos
        self.brasa = None                                                     # 0 a 1 por pixel: quanto a fresta arde
        self.tomf = np.zeros((h, w))                                          # meio tom somado pela pintura da peça

    def cadeia(self, pts, mat, m="corpo", dt=0, marcas=(), b=0.0, liso=True, cima=None, u0=0.0, n=6, do_fim=False):
        """Como a do motor, guardando por pixel onde ele fica no couro. `cima` = lado do dorso (vetor) em cada ponto; marcas recebem (S, A, R)."""
        q = np.array(curva(pts, n) if liso and len(pts) > 2 else pts, float)
        up = np.tile([0, 0, 1.0], (len(q), 1)) if cima is None else np.stack([np.interp(np.linspace(0, 1, len(q)), np.linspace(0, 1, len(cima)), np.array(cima, float)[:, k]) for k in range(3)], 1)
        seg = np.linalg.norm(np.diff(q[:, :3], axis=0), axis=1)
        comp = np.concatenate([[0], np.cumsum(seg)])
        u0 = -comp[-1] if do_fim else u0                                       # medido da ponta: a escama não escorre quando o pescoço estica
        T, N = np.full(self.T.shape, -1e9), np.zeros(self.N.shape)
        S, A, Rr = (np.zeros(self.T.shape) for _ in range(3))
        k = 1 + self.prof ** 2
        for s in np.linspace(0, comp[-1], max(int(comp[-1] / 0.6), 2) + 1):
            i = min(max(int(np.searchsorted(comp, s)) - 1, 0), len(q) - 2)
            f = (s - comp[i]) / max(seg[i], 1e-6)
            p = q[i] + (q[i + 1] - q[i]) * f
            c, r = self.ve(p), max(p[3], 0.3)
            self.pisa.append((c[0], c[1], c[2], r, r * 0.6))
            w = self._janela(c, r)
            ox, oh = self.X[w] - c[0], -self.Y[w] - c[2]
            l = -c[1] + oh * self.prof
            D = l * l - k * (ox * ox + c[1] ** 2 + oh * oh - r * r)
            t = (-l + np.sqrt(np.maximum(D, 0))) / k
            z = (D >= 0) & (t > T[w])
            if not z.any():
                continue
            nor = np.stack([ox, t - c[1], oh + t * self.prof], -1)[z] / r
            tan = self.G @ (q[i + 1, :3] - q[i, :3])
            tan = tan / max(np.linalg.norm(tan), 1e-6)
            cu = self.G @ (up[i] * (1 - f) + up[i + 1] * f)
            cu = cu - tan * (cu @ tan)
            cu = cu / max(np.linalg.norm(cu), 1e-6)
            T[w][z], N[w][z], S[w][z], Rr[w][z] = t[z], nor, u0 + s + nor @ tan * r * 0.6, r
            A[w][z] = np.arctan2(nor @ np.cross(tan, cu), nor @ cu)
        self.perfil.setdefault(m, []).extend(zip(u0 + comp, q[:, 3]))
        ok = self._poe(T > -1e8, T + b, N, mat, m, dt)
        self.S[ok], self.A[ok], self.R[ok] = S[ok], A[ok], Rr[ok]
        self.tomf[ok] = 0
        for fn, mt, dtom in marcas:
            s = ok & fn(S, A, Rr)
            if mt is not None:
                self.mat[s] = self._id(self.mats, mt)
            self.tomf[s] += dtom
        return ok

    def massa(self, *a, **k):
        """A do motor; a escama segue o comprimento da massa."""
        L = [None]
        olha = lambda r, z, h: (L.__setitem__(0, (r, z, h)), np.zeros(r.shape, bool))[1]
        s = super().massa(*a, **{**k, "marcas": list(k.get("marcas", ())) + [(olha, None, None)]})
        (r, z, h), e = L[0], a[1]
        self.tomf[s], self.R[s], self.S[s], self.A[s] = 0, (e[0] + e[2]) / 2, 400 + (z * e[1])[s], np.arctan2(r, h)[s]
        return s

    def malha(self, P, mat, m, tom=None, b=0.0):
        """Superfície por uma grade de pontos P[i][j] = (x, z, h): membrana. tom(u, v) = meio tom somado (u ao longo de i, v de j)."""
        P = np.array(P, float)
        ni, nj = P.shape[:2]
        v = np.stack([self.ve(q) for q in P.reshape(-1, 3)]).reshape(ni, nj, 3)
        x, y = v[..., 0], v[..., 1] * self.prof - v[..., 2]
        T, N = np.full(self.T.shape, -1e9), np.zeros(self.N.shape)
        U, W = np.zeros(self.T.shape), np.zeros(self.T.shape)
        for i in range(ni - 1):
            for j in range(nj - 1):
                for tri in (((i, j), (i + 1, j), (i + 1, j + 1)), ((i, j), (i + 1, j + 1), (i, j + 1))):
                    xs, ys = np.array([x[q] for q in tri]), np.array([y[q] for q in tri])
                    den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
                    if abs(den) < 1e-6:
                        continue
                    jw = (slice(max(0, int(ys.min() + self.oy - 1)), max(0, int(ys.max() + self.oy + 2))), slice(max(0, int(xs.min() + self.ox - 1)), max(0, int(xs.max() + self.ox + 2))))
                    X, Y = self.X[jw], self.Y[jw]
                    a = ((ys[1] - ys[2]) * (X - xs[2]) + (xs[2] - xs[1]) * (Y - ys[2])) / den
                    c = ((ys[2] - ys[0]) * (X - xs[2]) + (xs[0] - xs[2]) * (Y - ys[2])) / den
                    e = 1 - a - c
                    t = a * v[tri[0]][1] + c * v[tri[1]][1] + e * v[tri[2]][1]
                    z = (a >= -.01) & (c >= -.01) & (e >= -.01) & (t > T[jw])
                    if not z.any():
                        continue
                    nor = np.cross(v[tri[1]] - v[tri[0]], v[tri[2]] - v[tri[0]])
                    nor = nor / max(np.linalg.norm(nor), 1e-6)
                    nor = nor if nor @ np.array([0, 1.0, self.prof]) > 0 else -nor
                    T[jw][z], N[jw][z] = t[z], nor
                    U[jw][z] = (a * tri[0][0] + c * tri[1][0] + e * tri[2][0])[z] / (ni - 1)
                    W[jw][z] = (a * tri[0][1] + c * tri[1][1] + e * tri[2][1])[z] / (nj - 1)
        ok = self._poe(T > -1e8, T + b, N, mat, m)
        self.R[ok], self.tomf[ok] = 0, 0
        if tom is not None:
            self.tomf[ok] = tom(U, W)[ok]
        return ok

    def _racha(self):
        """(placa, distância até a fresta) por pixel: Voronoi de pontos sacudidos, todo lado é reta."""
        ident, fresta, vizinha = np.zeros(self.T.shape, int), np.full(self.T.shape, 99.0), np.zeros(self.T.shape, int)

        def corre(m, pontos):                                                  # pontos: [(vetor até o pixel, id)]
            d1, d2, i1, i2 = np.full(m.sum(), 1e9), np.full(m.sum(), 1e9), np.zeros(m.sum(), int), np.zeros(m.sum(), int)
            v1, v2 = np.zeros((m.sum(), 3)), np.zeros((m.sum(), 3))
            for v, i in pontos:
                d = (v * v).sum(1)
                p, q = d < d1, (d >= d1) & (d < d2)
                d2, v2 = np.where(p, d1, np.where(q, d, d2)), np.where(p[:, None], v1, np.where(q[:, None], v, v2))
                i2 = np.where(p, i1, np.where(q, i, i2))
                d1, v1, i1 = np.where(p, d, d1), np.where(p[:, None], v, v1), np.where(p, i, i1)
            vizinha[m] = i2
            ident[m], fresta[m] = i1, (d2 - d1) / np.maximum(2 * np.linalg.norm(v2 - v1, axis=1), 1e-3)
        caos = lambda i, j, k: np.modf(np.abs(np.sin(i * 127.1 + j * 311.7 + k * 74.7)) * 43758.5453)[0]
        for nome, (c, sem) in self.placas.items():
            m = (self.memb == self._id(self.nomes, nome)) & (self.R > 0) & np.isin(self.mat, self.com_escama)
            if not m.any():
                continue
            S, A, R = self.S[m], self.A[m], self.R[m]
            perfil, pts = np.array(sorted(self.perfil[nome])), []
            for di in (-1, 0, 1):
                fila = np.floor(S / c) + di
                n = np.maximum(np.round(2 * np.pi * np.interp((fila + .5) * c, perfil[:, 0], perfil[:, 1]) / c), 4)
                g = np.floor(A / (2 * np.pi) * n)
                for dj in (-1, 0, 1):
                    col = np.mod(g + dj, n)
                    s0 = (fila + .15 + .70 * caos(fila, col, sem)) * c
                    a0 = (col + .15 + .70 * caos(fila, col, sem + 5) + .5 * (fila % 2)) / n * 2 * np.pi
                    da = (A - a0 + np.pi) % (2 * np.pi) - np.pi
                    pts.append((np.stack([(S - s0) * .72, da * np.maximum(R, 4), 0 * S], 1), ((fila + 500) * 64 + col).astype(int)))
            corre(m, pts)
        for nome, (G, g, esc, sem) in self.sementes.items():
            m = (self.memb == self._id(self.nomes, nome)) & np.isin(self.mat, self.com_escama)
            if m.any():
                q = (np.stack([self.X, self.T, self.T * self.prof - self.Y], -1)[m] - g) @ G
                q[:, 0] = np.abs(q[:, 0])
                corre(m, [(q - np.array(p) * esc, i + 1) for i, p in enumerate(sem)])
        return ident, vizinha, fresta

    def _pinta(self):
        cheio = self.mat > 0
        for k in range(1, len(self.nomes)):
            m, s = self.memb == k, self.macio.get(self.nomes[k], 4.0)
            if not m.any() or not s:
                continue
            peso = nd.gaussian_filter(m.astype(float), s)
            for e in range(3):
                g = nd.gaussian_filter(np.where(m, self.N[..., e], 0), s) / np.maximum(peso, 1e-6)
                self.N[..., e][m] = g[m]
        self.N /= np.maximum(np.linalg.norm(self.N, axis=-1), 1e-6)[..., None]
        luz = self.N @ (LADO / np.linalg.norm(LADO))
        # sombra em bloco: quem está na frente e acima escurece até 6 px de quem está atrás, embaixo e à direita
        som = np.zeros(luz.shape, bool)
        for k in range(1, 7):
            for dx, dy in ((0.35, 0.95), (0.8, 0.6)):
                e = (round(dx * k), round(dy * k))
                som |= (ANDA(self.T, *e) > self.T + 2.0 + 1.3 * k) & (ANDA(self.memb, *e) != self.memb) & cheio
        def limpa(m):                                                          # borda dura e limpa: maioria da vizinhança, dentro do mesmo membro
            for _ in range(3):
                v = np.zeros(luz.shape)
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        v += np.where(ANDA(self.memb, dx, dy) == self.memb, np.where(ANDA(m, dx, dy), 1, -1), 0)
                m = cheio & (v > 0)
            return m
        claro, esc = limpa(luz > CORTES3[0]), limpa(luz <= CORTES3[1])
        # luz de borda: 1 px em cima e à esquerda, onde a peça acaba ou passa na frente de outra
        beira = np.zeros(luz.shape, bool)
        for e in ((0, 1), (1, 0), (1, 1)):
            outro = ANDA(self.memb, *e)
            beira |= (outro != self.memb) & (ANDA(self.T, *e) < self.T - 5) & cheio
        beira &= ~som & (self.R > 2.5)
        tom = 2.0 - (claro & ~som & (self.R > 5)) * 1.0 + (esc | som) * 1.0 + (esc & som) * 1.0 + np.clip(self.tomf, -1, 1) + self.dt
        ident, vizinha, fresta = self._racha()
        chave = self.memb * 100000 + ident
        com = ident > 0
        if com.any():                                                          # cada placa é de um tom só: o da luz que ela recebe na média
            _, inv = np.unique(chave[com], return_inverse=True)
            media = np.bincount(inv, luz[com]) / np.bincount(inv)
            tom[com] = np.maximum((np.where(media > .58, 1, np.where(media > 0.02, 2, 3)))[inv] + self.dt[com], 1) + som[com]
        racha = com & (fresta < .62)
        quina = com & ~racha & ~som & ~esc & (ANDA(racha, 0, 1) | ANDA(racha, 1, 0))     # lasca acesa na beira de cima de cada placa
        tom[quina] = np.minimum(tom[quina], 1)
        tom = np.where(beira, np.where(esc, 1, 0), tom)
        tom = np.where(self.fixo >= 0, self.fixo, np.round(tom)).astype(int)
        a = np.zeros(self.mat.shape + (4,), np.uint8)
        for i, r in enumerate(self.mats[1:], 1):
            ramp = np.array(r)
            m = self.mat == i
            a[m, :3] = ramp[np.clip(tom[m], 0, len(ramp) - 1)]
            a[m, 3] = 255
        ouro = np.array(self.ouro)
        soma = np.modf(np.abs(np.sin((ident + vizinha) * 12.9898)) * 43758.5453)[0]      # a mesma fresta vista das duas placas
        a[racha, :3] = ouro[np.where(som | esc, 3, np.where(claro & (soma > .60), 0, 1 + (soma < .60)))][racha]
        a[racha & (soma < .36), :3] = self.pele[0][4]                          # nem toda fresta tem ouro: senão vira rede
        if self.brasa is not None:                                             # a brasa mora na fresta e tinge a beira da placa, em degraus
            w = self.brasa(self) * cheio
            fogo = np.array(self.fogo)
            for corte, t in ((.12, 3), (.32, 2), (.56, 1), (.84, 0)):
                a[(racha | (np.isin(self.mat, [i for i, r in enumerate(self.mats) if r is self.ouro]) & (self.R > 5))) & (w > corte), :3] = fogo[t]
            a[cheio & ~com & (self.R > 5) & (w > .60) & (tom == 2), :3] = fogo[4]
            a[cheio & ~com & (self.R > 5) & (w > .60) & (tom == 1), :3] = fogo[3]
            a[com & ~racha & (fresta < 2.4) & (w > .50), :3] = fogo[4]
            a[com & ~racha & (fresta < 1.6) & (w > .74), :3] = fogo[3]
        return a

    def fim(self):
        self.com_escama = [i for i, r in enumerate(self.mats) if r is not None and r in self.pele]
        self.S, self.A, self.R, self.tomf = self.S, self.A, self.R, self.tomf
        return self._pinta()
