"""Ruas das cidades: traçado, estrada que chega, piso, luz, praça e móveis.

A tabela data/world/ruas.json (tools/world/pack_ruas.py) diz o que cada cidade usa; aqui está
só a regra, igual para todas. O gerador chama, nesta ordem:
  traca(c, s)     ruas do continent.json + cada estrada ligada à rua mais próxima
  ruela(c, s, r)  caminho da porta (ou da porteira) até a rua
  apara(c, s)     corta a ponta de rua que não acaba em casa, praça ou estrada
  mobilia(c, s)   praça, luzes, cercas e móveis, em passo irregular
  grava(c, pasta) um mapa por cidade para o shader do chão (TownFloor.gd)

s["rede"]: [{"pts" (N, 2) em tiles, "r" meia largura, "forca" 0..1, "ruela", "chega"}]
s["pracas"]: [("disco", x, y, r) ou ("ret", x0, y0, x1, y1)]
"""
import heapq
import json
import math
import os
import zlib

import numpy as np

from scipy import ndimage as nd
from scipy.spatial import cKDTree

import pegada

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
T = 16
CEL = 8                   # px por célula do mapa da cidade
MACIO = 13.0              # px: meia faixa em que a força da rua cai de 1 a 0
ENCOSTA = .4              # tiles que duas ruas precisam se sobrepor para estarem ligadas
LARGA = 1.5               # meia largura (tiles) a partir da qual a rua é principal
MARGEM = 26               # tiles do mapa além do terreno
ALCANCE = 56              # px: até onde uma peça do piso passa do ponto que decide se ela aparece
CLASSES = ("principal_lo", "principal_ns", "ruela_lo", "ruela_ns", "praca")
TABELA = json.load(open(os.path.join(ROOT, "data", "world", "ruas.json")))


def tabela(s):
    return TABELA[s["id"]]


# ─── linhas ──────────────────────────────────────────────────────────────────

def passo(p):
    """distância andada até cada ponto"""
    return np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]


def denso(p, d=0.5):
    p = np.asarray(p, float)
    s = passo(p)
    k = np.linspace(0, s[-1], max(2, int(s[-1] / d) + 1))
    return np.c_[np.interp(k, s, p[:, 0]), np.interp(k, s, p[:, 1])]


def rumo(p):
    g = np.gradient(p, axis=0) if len(p) > 1 else np.array([[1., 0.]])
    return g / np.maximum(np.hypot(g[:, 0], g[:, 1]), 1e-6)[:, None]


def linha(s, pts, r, ruela=False, forca=None, chega=False):
    pts = np.asarray(pts, float)
    r = np.interp(np.linspace(0, 1, len(pts)), np.linspace(0, 1, len(np.atleast_1d(r))), np.atleast_1d(r))
    s["rede"].append({"pts": pts, "r": r, "ruela": ruela, "chega": chega, "porta": False,
                      "forca": np.ones(len(pts)) if forca is None else forca})
    return s["rede"][-1]


def na_praca(s, p, folga=0.0):
    """quanto cada ponto está dentro de uma praça (tiles; > 0 = dentro)"""
    p = np.asarray(p, float)
    out = np.full(len(p), -1e9)
    for q in s["pracas"]:
        if q[0] == "disco":
            d = q[3] - np.hypot(p[:, 0] - q[1], p[:, 1] - q[2])
        else:
            d = np.minimum.reduce([p[:, 0] - q[1], q[3] - p[:, 0], p[:, 1] - q[2], q[4] - p[:, 1]])
        out = np.maximum(out, d + folga)
    return out


def repinta(c, s):
    """c.road dentro do terreno = o que está em s["rede"] e s["pracas"]"""
    from gen_continent import stamp
    box = c._around(s, 0)
    dentro = c._ellipse(s, s["rx"], s["ry"])[box]
    c.road[box] = np.where(dentro, 0.0, c.road[box])
    yy, xx = np.mgrid[box]
    m = na_praca(s, np.c_[xx.ravel() + .5, yy.ravel() + .5], .5).reshape(xx.shape)
    c.road[box] = np.maximum(c.road[box], np.clip(m, 0, 1))
    for q in s["rede"]:
        for (x, y), r, f in zip(q["pts"], q["r"], q["forca"]):
            if not q["chega"] or c._dentro(s, x, y):
                stamp(c.road, [(x, y)], float(r), .85 if q["ruela"] else 1.0)
    c.road[box] = np.where(c.wet[box] & dentro, 0.0, c.road[box])


# ─── traçado e estradas ──────────────────────────────────────────────────────

def vau(c, pts, raio=2.6):
    from gen_continent import stamp
    on = np.zeros((c.H, c.W), np.float32)
    stamp(on, pts, raio)
    molhado = nd.binary_dilation((on > .5) & c.wet, iterations=1)
    c.river &= ~molhado
    c.lake &= ~molhado
    c.water()


def traca(c, s):
    s["rede"], s["pracas"], s["nos"] = [], [], []
    from gen_continent import PLAZA_R
    s["pracas"].append(("disco", s["x"] + .5, s["y"] + .5, float(PLAZA_R[s["kind"]])))
    for st in s["streets"]:
        pts, w = np.array(c._street(s, st)), st.get("w", 2.0)
        if "court" in st:
            x0, y0, x1, y1 = st["court"]
            s["pracas"].append(("ret", s["x"] + x0, s["y"] + y0, s["x"] + x1 + 1, s["y"] + y1 + 1))
        else:
            q = linha(s, pts, w, ruela=float(np.max(w)) < LARGA)
            dentro = np.array([c._dentro(s, x, y) for x, y in pts])      # a rua acaba na beira do terreno
            for ch in ("pts", "r", "forca"):
                q[ch] = q[ch][dentro]
        if st.get("ford"):
            vau(c, pts)
    emenda(c, s)
    estradas(c, s)
    repinta(c, s)


def emenda(c, s):
    """toda rua chega à praça: a que ficou solta ganha uma ruela até a mais próxima já ligada"""
    soltas = list(s["rede"])
    centro = s["pracas"][0]
    alvo, raio = np.array([[centro[1], centro[2]]]), np.array([centro[3]])
    while soltas:
        d, i, k, j = min((v[0], n, v[1], v[2]) for n, q in enumerate(soltas)
                         for v in [_mais_perto(q, alvo, raio)])
        q = soltas.pop(i)
        if d > -ENCOSTA:
            e = q["pts"][k]
            v = alvo[j] - e
            nova = linha(s, curva(c, e, v / math.hypot(*v), alvo[j], np.zeros(2)), 1.2, ruela=True)
            q = {"pts": np.r_[q["pts"], nova["pts"]], "r": np.r_[q["r"], nova["r"]]}
        alvo, raio = np.r_[alvo, q["pts"]], np.r_[raio, q["r"]]


def _mais_perto(q, alvo, raio):
    """(vão entre a rua e o que já está ligado, ponto dela, ponto do alvo)"""
    d = np.hypot(*(q["pts"][:, None] - alvo[None]).transpose(2, 0, 1)) - raio[None] - q["r"][:, None]
    k, j = np.unravel_index(int(d.argmin()), d.shape)
    return float(d[k, j]), int(k), int(j)


def estradas(c, s):
    """corta cada estrada na beira do terreno e a leva até a rua (de preferência a uma ponta);
    nos últimos s["estrada"] tiles o piso da cidade vai aparecendo sobre a terra"""
    s["trilha"] = []                                   # (pontos, força) da terra do bioma dentro do terreno
    comp = float(tabela(s)["estrada"])                 # tiles
    feitas = []
    for ln in c.road_lines:
        p = denso(np.array(ln["pts"], float) / T)
        dentro = np.array([c._dentro(s, x, y) for x, y in p])
        if not dentro.any():
            continue
        novo = []
        lab, n = nd.label(dentro)
        fim = 0
        for i in range(1, n + 1):
            a, b = np.nonzero(lab == i)[0][[0, -1]]
            novo.append(p[fim:a])
            for ponta, fora in ((a, p[:a][::-1]), (b, p[b + 1:])):      # fora: do terreno para longe
                if len(fora) < 4:
                    continue
                perto = [q for e, q in feitas if math.hypot(*(e - p[ponta])) < 6]
                if not perto:
                    dela = p[a:b + 1] if ponta == a else p[a:b + 1][::-1]
                    perto = [chegada(c, s, dela, fora, ln["main"], comp)]
                    feitas.append((p[ponta], perto[0]))
                novo.append(perto[0] if ponta == a else perto[0][::-1])
            fim = b + 1
        novo.append(p[fim:])
        novo = np.concatenate([q for q in novo if len(q)])
        ln["pts"] = [[int(round(x * T)), int(round(y * T))] for x, y in np.r_[novo[:-1:6], novo[-1:]]]


def chegada(c, s, dela, fora, principal, comp):
    """liga a estrada (que entrava por `dela`) à rede; devolve os pontos da beira até a rua"""
    e, d = dela[0], rumo(np.r_[fora[:8][::-1], dela[:1]])[-1]
    r = 1.7 if principal else 1.4
    if s["streets"]:
        cand = [(q["pts"][k], rumo(q["pts"])[k] * lado, float(q["r"][k]), peso) for q in s["rede"] if not q["chega"]
                for k, lado, peso in [(0, 1, .55), (-1, -1, .55)] + [(k, 0, 1.) for k in range(6, len(q["pts"]) - 6, 4)]]
        livre = []
        for q, t, rq, peso in cand:
            v = q - e
            L = math.hypot(*v) + 1e-6
            vira = 1.6 - .6 * float(v @ d) / L                       # voltar para trás custa caro
            sai = 1.3 - .3 * abs(float(v @ t)) / L if t.any() else 1.
            livre.append((L * vira * sai * peso, q, t, rq))
        _, q, t, rq = min(livre, key=lambda a: a[0])
        lig = curva(c, e, d, q, t)
    else:
        lig, rq = dela, r                                            # sem traçado, a própria estrada é a rua até a praça
    molhado = c.wet[lig[:, 1].astype(int).clip(0, c.H - 1), lig[:, 0].astype(int).clip(0, c.W - 1)]
    if molhado.any():
        vau(c, lig)
    # da rua para fora
    volta = np.r_[lig[::-1], fora]
    anda = passo(volta) if s["streets"] else np.maximum(passo(volta) - max(0., passo(lig)[-1] - comp), 0)
    k = int(np.searchsorted(anda, comp + 3)) + 1
    forca = np.clip(1 - (anda - 2) / comp, 0, 1)
    raio = np.interp(anda, [0, 8], [min(rq, 2.4), r])
    q = linha(s, volta[:max(k, len(lig))], r, forca=forca[:max(k, len(lig))], chega=True)
    q["r"] = raio[:len(q["pts"])]
    s["trilha"].append((volta[:len(lig)], np.clip(anda[:len(lig)] / 9, 0, 1), r))
    return lig


def caminho(custo, a, b):
    """células (linha, coluna) do caminho mais barato de a até b, em 8 direções"""
    dist, veio, fila = {a: 0.}, {}, [(0., a)]
    while fila:
        d, p = heapq.heappop(fila)
        if p == b:
            break
        if d > dist[p]:
            continue
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            q = (p[0] + dy, p[1] + dx)
            if 0 <= q[0] < custo.shape[0] and 0 <= q[1] < custo.shape[1]:
                n = d + custo[q] * math.hypot(dy, dx)
                if n < dist.get(q, 1e18):
                    dist[q], veio[q] = n, p
                    heapq.heappush(fila, (n, q))
    out = [b]
    while out[-1] != a:
        out.append(veio[out[-1]])
    return out[::-1]


def curva(c, e, d, q, t):
    """de e (vindo no rumo d) até q (entrando no rumo t): curva lisa, ou o desvio mais curto da água e do pico"""
    L = math.hypot(*(q - e))
    k = np.linspace(0, 1, max(4, int(L * 2)))[:, None]
    a, b = e + d * L * .4, q - (t if t.any() else (q - e) / max(L, 1e-6)) * L * .35
    p = (1 - k) ** 3 * e + 3 * (1 - k) ** 2 * k * a + 3 * (1 - k) * k ** 2 * b + k ** 3 * q
    x0, y0 = (np.minimum(p.min(0), np.minimum(e, q)) - 25).astype(int)
    x1, y1 = (np.maximum(p.max(0), np.maximum(e, q)) + 26).astype(int)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(c.W, x1), min(c.H, y1)
    ruim = nd.binary_dilation((c.wet | c.peak | c.lava)[y0:y1, x0:x1], iterations=2)
    at = lambda v: (np.clip(v[:, 1].astype(int) - y0, 0, y1 - y0 - 1), np.clip(v[:, 0].astype(int) - x0, 0, x1 - x0 - 1))
    if not ruim[at(p)].any():
        return denso(p)
    w = caminho(1 + 14. * ruim, tuple(v[0] for v in at(e[None])), tuple(v[0] for v in at(q[None])))
    w = denso(np.array([(x + x0 + .5, y + y0 + .5) for y, x in w]))
    m = nd.gaussian_filter1d(w, 7, axis=0, mode="nearest")
    m[0], m[-1] = e, q
    return denso(m)


def ruela(c, s, rota, casas=()):
    """da porta até a rua: entra um pouco nela, para o piso emendar. As quinas só são
    arredondadas até onde a ruela não encosta em casa (casas: x0, y0, x1, y1... em px)"""
    from gen_continent import stamp
    p = np.array(rota, float)
    if s["rede"]:
        alvo = np.concatenate([q["pts"] for q in s["rede"] if not q["ruela"]] + [np.array([[q[1], q[2]] if q[0] == "disco" else [(q[1] + q[3]) / 2, (q[2] + q[4]) / 2]]) for q in s["pracas"]])
        d = np.hypot(*(alvo - p[-1]).T)
        k = int(d.argmin())
        if .5 < d[k] < 4:
            p = np.r_[p, [p[-1] + (alvo[k] - p[-1]) * min(1., 1.6 / d[k])]]
    p = denso(p)
    for macio in (3, 1.5, .01):
        m = nd.gaussian_filter1d(p, macio, axis=0, mode="nearest")
        m[0], m[-1] = p[0], p[-1]
        x, y = m.T * T
        if not any(((x > a[0] - T) & (x < a[2] + T) & (y > a[1] - T) & (y < a[3] + T / 2)).any() for a in casas):
            break
    stamp(c.road, m, .95, .85)
    if s["rede"]:
        linha(s, m, .95, ruela=True)["porta"] = True
        s["nos"].append(p[-1])


def apara(c, s):
    """ponta solta: a rua recua até a última casa, cruzamento, praça ou estrada"""
    if not s["streets"]:
        return
    nos = np.array(s["nos"]).reshape(-1, 2)
    corta = []
    for i, q in enumerate(s["rede"]):
        if q["chega"] or q["porta"]:
            continue
        p, n = q["pts"], len(q["pts"])
        if math.hypot(*(p[0] - p[-1])) < 2:            # anel fechado
            continue
        liga = na_praca(s, p, .5) > 0
        for j, o in enumerate(s["rede"]):
            if j != i and not o["porta"] and len(o["pts"]):
                d, k = cKDTree(o["pts"]).query(p)
                liga |= d < o["r"][k] + q["r"] - ENCOSTA
        if len(nos):
            d, _ = cKDTree(nos).query(p)
            liga |= d < q["r"] + 1.2
        k = np.nonzero(liga)[0]
        if len(k):
            a, b = max(0, k[0] - 3), min(n, k[-1] + 4)
            if b - a < n:
                corta.append((n - b + a) / 2)
            for ch in ("pts", "r", "forca"):
                q[ch] = q[ch][a:b]
        else:
            q["pts"], q["r"], q["forca"] = p[:0], q["r"][:0], q["forca"][:0]
            corta.append(n / 2)
    s["rede"] = [q for q in s["rede"] if len(q["pts"]) > 1]
    repinta(c, s)
    return corta


def murada(s, trechos, meia):
    """rede da cidade com planta própria: só para os móveis (o piso e as ruas são da planta)"""
    s["rede"], s["pracas"] = [], []
    for a, b in trechos:
        linha(s, denso([a, b]), meia)


# ─── móveis ──────────────────────────────────────────────────────────────────

class Vagas:
    """onde cabe cada coisa: pé fora da rua e do que é sólido, porta sempre à vista e passagem livre em volta"""
    PASSA = 2                                          # tiles livres entre duas peças (corpo de NPC: 36 px)

    def __init__(self, c, s, folha, casas):
        self.c, self.s, self.folha, self.meta = c, s, folha, c.folha(folha)
        self.box = c._around(s, 0)
        self.oy, self.ox = self.box[0].start, self.box[1].start
        self.preso, self.posto = (c.solid | c.farm_mask | s.get("vetado", False))[self.box], c.keep[self.box]
        self.movel = np.zeros_like(self.preso)
        self.casa, self.portas, self.usados = np.zeros_like(self.preso), [], {}
        for x0, y0, x1, y1, px, py in casas:
            self.casa[self._t(x0, y0, x1 - x0, y1 - y0)] = True
            self.portas.append((px - 16, py - 44, px + 16, py + 22))
        self.portas = np.array(self.portas).reshape(-1, 4)

    def _t(self, x, y, w, h):
        """tiles cobertos por 5 px ou mais"""
        a = [slice(max(0, math.ceil((v - 11) / T) - o), max(0, int((v + n - 5) // T) + 1 - o)) for v, n, o in ((y, h, self.oy), (x, w, self.ox))]
        return tuple(a)

    def cabe(self, v, x, y, folga=PASSA, agua=False, rua=.3, praca=False):
        fw, fh = v["foot"]
        bx, by = v["base"]
        w, h = v["rect"][2:]
        t = self._t(x - fw / 2, y - fh, fw, fh)
        if self.preso[t].size == 0 or self.preso[t].any() or self.casa[t].any() or self.movel[t].any() or (self.posto[t].any() and not praca):
            return False
        if (self.c.road[self.box][t] > rua).any() or (self.c.wet[self.box][t].any() and not agua):
            return False
        q = tuple(slice(max(0, i.start - folga), i.stop + folga) for i in t)
        if self.movel[q].any():
            return False
        p = self.portas
        return not ((p[:, 0] < x - bx + w) & (p[:, 2] > x - bx) & (p[:, 1] < y - by + h) & (p[:, 3] > y - by)).any()

    def poe(self, v, x, y, **k):
        x, y = int(x), int(y // T) * T + T - 1
        if not self.cabe(v, x, y, **k):
            return False
        fw, fh = v["foot"]
        t = self._t(x - fw / 2, y - fh, fw, fh)
        self.movel[t] = True
        self.usados.setdefault(v["id"], []).append((x, y))
        if pegada.raso(v):
            chato(self.c, self.folha, v, x, y)
        else:
            self.c.put_px({"kind": "prop", "s": self.folha, "v": v["id"]}, x, y)
            self.c.solid[tuple(slice(i.start + o, i.stop + o) for i, o in zip(t, (self.oy, self.ox)))] = True
        return True

    def longe(self, vid, x, y, r):
        return all(math.hypot(x - a, (y - b) * 1.4) > r for a, b in self.usados.get(vid, []))


def chato(c, folha, v, x, y):
    """peça de chão: desenha embaixo de quem pisa nela (y-sort pela borda de cima)"""
    c.put_px({"kind": "prop", "s": folha, "v": v["id"], "up": -v["base"][1]}, x, y - v["base"][1])


def mobilia(c, s, casas):
    """casas: [(x0, y0, x1, y1 do desenho, px, py da porta)] em px do mundo"""
    tab, g = tabela(s), np.random.default_rng(zlib.crc32(s["id"].encode()))
    folha = tab["objetos"]
    meta = c.folha(folha)
    V = Vagas(c, s, folha, casas)
    # meio da praça
    if tab["centro"]:
        m, disco = meta[tab["centro"]], s["pracas"][0]
        # quem trabalha na praça vai para o tile livre mais perto (NavService.nearest_free)
        if not V.poe(m, disco[1] * T, disco[2] * T + m["foot"][1] / 2, folga=0, rua=9, praca=True):
            raise SystemExit("%s: a peça do meio da praça não coube" % s["id"])
    ruas = [q for q in s["rede"] if not q["porta"]]

    def beira(q, k, lado, fora):
        t = rumo(q["pts"])[k]
        n = np.array([-t[1], t[0]]) * lado * (q["r"][k] * T + fora)
        x, y = q["pts"][k] * T + n
        return x, y + 14 * (n[1] > 8)                  # ao sul o pé desce, para o topo não cobrir a rua
    # luzes: lados trocados, passo irregular
    luz = meta.get(tab["luz"])                         # null: a cidade já tem as dela
    for q in ruas if luz else []:
        k, lado = int(g.integers(4, 12)), 1
        while k < len(q["pts"]):
            if q["forca"][k] > .4 and na_praca(s, q["pts"][k:k + 1], 1)[0] < 0:
                for fora in (10, 16, 22, 28):
                    x, y = beira(q, k, lado, fora)
                    if V.longe(luz["id"], x, y, 100) and V.poe(luz, x, y):
                        break
            k += int(g.integers(15, 27))
            lado = -lado
    for x, y, raio in [(q[1], q[2], q[3]) for q in s["pracas"] if q[0] == "disco" and luz]:
        for a in np.arange(.8, 7, 1.45):
            a += g.uniform(-.3, .3)
            for fora in (12, 20, 28):
                if V.poe(luz, x * T + math.cos(a) * (raio * T + fora), y * T + math.sin(a) * (raio * T + fora)):
                    break
    # cerca: um lance ao lado da casa, na linha da fachada
    for i, (x0, y0, x1, y1, px, py) in enumerate(casas):
        v = meta[tab["cerca"][i % len(tab["cerca"])]]
        fw = v["foot"][0]
        for lado in ((-1, 1) if g.random() < .45 else (int(g.choice([-1, 1])),)):
            for n in range(int(g.integers(0, 3))):
                if not V.poe(v, x1 + fw / 2 + 5 + n * fw if lado > 0 else x0 - fw / 2 - 5 - n * fw, y1 - 3, folga=0):
                    break
    por = {}
    for q in tab["moveis"]:
        if q["peso"] > 0:
            por.setdefault(q["onde"], []).append((meta[q["id"]], q["peso"]))

    def sorteia(onde, x, y, r=230, **k):
        lista = sorted(por.get(onde, []), key=lambda o: g.random() ** (1. / o[1]), reverse=True)
        return any(V.longe(v["id"], x, y, r) and V.poe(v, x, y, **k) for v, _ in lista)
    for x0, y0, x1, y1, px, py in casas:
        lados = [-1, 1] if g.random() < .5 else [int(g.choice([-1, 1]))]
        for lado in lados:
            meia = max(44, (x1 - x0) / 2 - 10)
            for _ in range(4):
                if sorteia("porta", px + lado * g.uniform(40, meia + 8), py + g.integers(2, 16), 150, folga=1):
                    break
    for q in s["pracas"]:
        if q[0] == "disco":
            for a in np.arange(0, 6.28, .5):
                if g.random() < .7:
                    a += g.uniform(-.2, .2)
                    f = q[3] * T + g.uniform(8, 28)
                    sorteia("praca" if por.get("praca") else "rua", q[1] * T + math.cos(a) * f, q[2] * T + math.sin(a) * f)
    for q in ruas:
        for lado in (1, -1):
            k = int(g.integers(4, 14))
            while k < len(q["pts"]):
                if q["forca"][k] > .4:
                    x, y = beira(q, k, lado, g.uniform(12, 32))
                    sorteia("rua" if g.random() < .7 else "canto", x, y)
                k += int(g.integers(9, 22))
    alvo = np.concatenate([q["pts"] for q in s["rede"]]) * T
    perto = cKDTree(alvo)
    for _ in range(len(casas) * 10):                   # cantos: entre as casas, não no mato
        x, y = alvo[int(g.integers(len(alvo)))] + g.normal(0, 110, 2)
        if perto.query([x, y])[0] > 48:
            sorteia("canto", x, y, 260)
    beiras(c, s, V, por.get("agua", []), perto, g)
    return V.usados


def beiras(c, s, V, pecas, perto, g):
    """peças da margem: metade na areia, perto de uma rua"""
    if not pecas:
        return
    wet = c.wet[V.box]
    ys, xs = np.nonzero(wet & nd.binary_dilation(~wet, iterations=1))
    for i in g.permutation(len(ys))[:400]:
        x, y = (xs[i] + V.ox) * T + 8, (ys[i] + V.oy) * T + 15
        v = pecas[int(g.integers(len(pecas)))][0]
        if perto.query([x, y])[0] < 220 and V.longe(v["id"], x, y, 190) and len(V.usados.get(v["id"], [])) < 6:
            V.poe(v, x, y, agua=True)


# ─── mapa para o shader ──────────────────────────────────────────────────────

def mapa(c, s):
    """(x0, y0 em tiles, RGBA por célula de CEL px): R força da rua, G classe + 1,
    B força sem o esmaecer da estrada (terra por baixo), A classes a até ALCANCE px (bits)"""
    k = T // CEL
    rx, ry = s["rx"] + MARGEM, s["ry"] + MARGEM
    x0, y0 = s["x"] - rx, s["y"] - ry
    h, w = 2 * ry * k, 2 * rx * k
    yy, xx = np.mgrid[:h, :w]
    pt = np.c_[x0 + (xx.ravel() + .5) / k, y0 + (yy.ravel() + .5) / k]
    if s["walls"]:
        m = np.repeat(np.repeat(np.clip(c.pave[y0:y0 + 2 * ry, x0:x0 + 2 * rx], 0, 1), k, 0), k, 1)
        z = np.zeros_like(m)
        return x0, y0, np.dstack([m * 255, z, z, (m > .02) * 255]).round().astype(np.uint8)
    forca, base = np.zeros(h * w), np.zeros(h * w)
    ganha, cls = np.full(h * w, -9.), np.zeros(h * w, int)

    def junta(m, b, classe, pri):
        q = (pri > ganha) & (m > .02)
        cls[q], ganha[q] = classe[q] + 1, pri[q]
        np.maximum(forca, m, out=forca)
        np.maximum(base, b, out=base)
    m = np.clip(.5 + na_praca(s, pt) * T / (2 * MACIO), 0, 1)
    junta(m, m, np.full(h * w, 4), m + .3 * (m > .5))
    for ru in (False, True):
        ls = [q for q in s["rede"] if q["ruela"] == ru]
        if not ls:
            continue
        p, r, f, t = (np.concatenate(v) for v in ([q["pts"] for q in ls], [q["r"] for q in ls], [q["forca"] for q in ls], [rumo(q["pts"]) for q in ls]))
        d, i = cKDTree(p).query(pt, distance_upper_bound=8)
        ok = np.isfinite(d)
        i = np.where(ok, i, 0)
        b = np.where(ok, np.clip(.5 + (r[i] - np.where(ok, d, 0)) * T / (2 * MACIO), 0, 1), 0)
        m = b * f[i]
        lo = np.abs(t[i, 0]) >= np.abs(t[i, 1])
        junta(m, b, np.where(lo, 0, 1) + 2 * ru, m + .15 * (not ru))
    cls = cls.reshape(h, w)
    bits = np.zeros((h, w), int)
    for q in range(5):
        if (cls == q + 1).any():
            bits |= (nd.distance_transform_edt(cls != q + 1) * CEL <= ALCANCE).astype(int) << q
    bits |= ((base.reshape(h, w) > .02).astype(int) << 5)
    return x0, y0, np.dstack([forca.reshape(h, w) * 255, cls, base.reshape(h, w) * 255, bits]).round().astype(np.uint8)


def grava(c, pasta):
    """ruas/<cidade>.bin (zlib) e o trecho do manifesto de cada cidade"""
    pasta_ = os.path.join(pasta, "ruas")
    os.makedirs(pasta_, exist_ok=True)
    for f in os.listdir(pasta_):
        os.remove(os.path.join(pasta_, f))
    out = {}
    for s in c.sites:
        x0, y0, a = mapa(c, s)
        with open(os.path.join(pasta_, s["id"] + ".bin"), "wb") as f:
            f.write(zlib.compress(a.tobytes(), 9))
        out[s["id"]] = {"file": "ruas/%s.bin" % s["id"], "x": int(x0) * T, "y": int(y0) * T, "w": a.shape[1], "h": a.shape[0], "cell": CEL,
                        "piso": s["id"] if tabela(s).get("piso") else ""}
    return out


def carrega(pasta, mundo):
    """tiles de rua (bool) lidos dos mapas gravados"""
    on = np.zeros((mundo["height"], mundo["width"]), bool)
    for v in mundo["villages"].values():
        m = v["ruas"]
        a = np.frombuffer(zlib.decompress(open(os.path.join(pasta, m["file"]), "rb").read()), np.uint8).reshape(m["h"], m["w"], 4)
        k = T // m["cell"]
        r = a[..., 0].reshape(m["h"] // k, k, m["w"] // k, k).mean((1, 3)) > 127
        on[m["y"] // T:m["y"] // T + r.shape[0], m["x"] // T:m["x"] // T + r.shape[1]] |= r
    return on
