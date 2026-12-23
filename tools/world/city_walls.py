"""Muralhas de cidade: planta de alturas (muro, parapeito, ameia, contraforte, torre,
casa do portão) projetada em 3/4 com UMA luz só. Tijolo, arco, grade, folhas, lanterna e
estandarte vêm das peças do pack, nas cores do estilo da cidade (town_styles). A colisão e
a ordem de desenho saem da mesma planta. Quem usa: tools/world/tharion.py.

    .venv/bin/python tools/world/city_walls.py --preview out.png
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

sys.path.insert(0, os.path.dirname(__file__))
import town_styles as T  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PACK = os.path.join(ROOT, "images", "pack")
WALL = os.path.join(PACK, "Wall.png")
GATE = (32, 736, 192, 256)      # Wall.png: torre com portão em arco
FRANJA = (448, 504, 160, 8)     # Wall.png: grama no pé do muro
TIJOLO = (40, 448, 256, 32)     # Wall.png: pano de tijolo, 256 px sem repetir

# ─── luz e pedra ──────────────────────────────────────────────────────────────
# rampa da pedra: topo > piso > frente > meio > lado. MEIO = parede a 45° virada para a
# direita (metade do caminho entre frente e lado); LADO = o que olha para a direita
TOPO, PISO, FRENTE, MEIO, LADO = (224, 218, 205), (192, 184, 170), (168, 160, 148), (148, 139, 127), (127, 117, 106)
SOMBRA = {TOPO: PISO, PISO: (150, 141, 129), FRENTE: (136, 127, 116), MEIO: LADO, LADO: (105, 95, 87)}
JUNTA, JUNTA_S = (172, 164, 151), (136, 127, 116)     # entre as lajes, ao sol e à sombra
BRILHO, REJUNTE, REJUNTE_S = (190, 182, 169), (88, 59, 50), (66, 44, 40)
FRISO, FRISO_S = (113, 66, 61), (88, 50, 48)
VAO, VAO_M, VAO_C = (46, 34, 47), (62, 53, 70), (98, 85, 101)       # escuro do arco, do fundo à soleira
FERRO, FERRO_C = (52, 48, 58), (82, 78, 90)
CHAO_S = (20, 22, 30, 82)       # sombra no chão
SOL = 16                        # alcance da sombra nos pisos e no chão, px

# ─── medidas (px) ─────────────────────────────────────────────────────────────
FOOT = 13                       # do vértice da planta ao pé do muro
CORNER = 48                     # do centro da torre à quina da face reta
FUNDO = 62                      # espessura do muro
ALTO, AMEIA = 138, 14           # altura do muro e da ameia
TRAS, TRAS_F = 10, 13           # parapeito de trás: altura, fundo
MURETA, MURETA_F = 7, 9         # parapeito da frente
BASE = 15                       # altura da base larga
TORRE, TORRE_Z, TORRE_F, FACETA = 160, 166, 116, 32      # torre: largura, altura, fundo, faceta
CASA, CASA_Z, CASA_F, CASA_Y = 152, 166, 104, 26         # casa do portão; Y = avanço da frente sobre o pé do muro
GUARITA, GUARITA_Z, GUARITA_F, GUARITA_Y = 96, 198, 100, 34          # as duas torres do portão
ARCO = 52                       # vão livre do portão
PORTA_X = 63                    # do vértice ao meio da porta da torre: só desenho, dá na passarela lá em cima
RETO_CUT, DIAG_CUT = 480, 160   # comprimento de cada peça de muro
CHAO_CUT = 160                  # lado de cada peça de sombra no chão
# material: diz como a face é pintada
LAJE, PARAPEITO, DENTE, CONTRAFORTE, RODAPE, T_LAJE, T_PARAPEITO, T_DENTE = range(1, 9)


# ─── peças do pack ────────────────────────────────────────────────────────────
def _recorte(r, style):
    """pedaço de Wall.png sem a grama colada, nas cores da cidade"""
    x, y, w, h = r
    im = _no_grass(np.array(Image.open(WALL).convert("RGBA"))[y:y + h, x:x + w].copy())
    T.STYLES["_wall"] = dict(T.STYLES[style], brick=False)       # o tijolo do muro já é inteiro
    vao = T._void(im)
    dia, _ = T.recolor(im, "_wall", keep=vao)
    dia = _fill_holes(dia)
    dia[vao] = im[vao]
    return dia


def franja():
    """grama do pé do muro (8 linhas), do próprio Wall.png"""
    x, y, w, h = FRANJA
    return np.array(Image.open(WALL).convert("RGBA"))[y:y + h, x:x + w].copy()


def _folha(nome):
    j = json.load(open(os.path.join(PACK, nome + ".json")))
    im = np.array(Image.open(os.path.join(PACK, j.get("sheet", nome + ".png"))).convert("RGBA"))
    return {v["id"]: im[y:y + h, x:x + w] for v in j["variants"] for x, y, w, h in [v["rect"]]}


def pieces(style="capital"):
    """arte do pack que a muralha usa: tijolo (tom de cada px), portão, estandarte, tábuas, lanterna, grama"""
    t = _recorte(TIJOLO, style)
    pedra = (t[..., 1] <= t[..., 0]) & (t[..., 3] > 0)
    soma = np.where(pedra, t[..., :3].astype(int).sum(2), 500)
    t = np.digitize(soma, (330, 450, 560))                       # 0 rejunte, 1 sombra, 2 face, 3 brilho
    e = next(v for k, v in _folha("rua_tharion").items() if k.startswith("estandarte"))
    c = e.astype(int)
    ys = np.flatnonzero(((c[..., 0] - c[..., 2] > 30) & (c[..., 3] > 0)).sum(1) > 12)
    e = e[ys[0]:ys[-1] + 1]
    xs = np.flatnonzero((e[..., 3] > 127).sum(0) > 12)
    e = e[:, xs[0]:xs[-1] + 1].copy()
    c = e.astype(int)
    pau = (c[..., 0] - c[..., 1] < 40) & (c[..., 0] - c[..., 2] < 60) & (c[..., 1] < 110)
    e[pau | (abs(c[..., 0] - c[..., 2]) < 14) | (c[..., 3] < 200)] = 0
    vila = _folha("vila")["portao_vila_fechado"]
    return {"tijolo": np.concatenate([np.roll(t, d, 1) for d in (0, 96, 176, 48)]), "gate": _recorte(GATE, style),
            "pano": e, "tabua": [(72, 47, 42)] + [tuple(int(v) for v in vila[52, q, :3]) for q in (29, 30, 31)],
            "lanterna": vila[0:17, 2:14].copy(), "grass": franja()}


def _no_grass(img):
    """Sem grama colada na peça: verde dentro vira a pedra vizinha; verde na
    borda (franja do pé do muro) sai."""
    import colorsys
    from scipy.ndimage import binary_fill_holes
    a = img[..., 3] > 0
    g = np.zeros(a.shape, bool)
    for y, x in zip(*np.nonzero(a)):
        h, l, s_ = colorsys.rgb_to_hls(*[c / 255 for c in img[y, x, :3]])
        g[y, x] = 55 <= h * 360 <= 170 and s_ > 0.08
    solid = binary_fill_holes(a & ~g)
    img = img.copy()
    img[g & ~solid, 3] = 0
    inner = g & solid
    return T._fill_from_neighbors(img, inner) if inner.any() else img


def _fill_holes(img):
    """Tira os tijolos faltando (manchas escuras grandes do pack): pixel de
    rejunte com mais de 2 vizinhos de rejunte em cruz vira face."""
    from scipy.ndimage import binary_opening
    a = img[..., 3] > 0
    cols, inv = np.unique(img[a][:, :3], axis=0, return_inverse=True)
    mats = np.array([T.material(tuple(int(v) for v in c)) or "" for c in cols], dtype=object)
    mat = np.full(a.shape, "", dtype=object)
    mat[a] = mats[inv]
    stone = mat == "stone"
    dark = (mat == "timber") | (mat == "roof_red")
    hole = binary_opening(dark, np.ones((3, 3)))
    if stone.any():
        u, n = np.unique(img[stone][:, :3], axis=0, return_counts=True)
        img = img.copy()
        img[hole, :3] = u[n.argmax()]
    return img


# ─── planta ───────────────────────────────────────────────────────────────────
class Planta:
    """altura, material e dona de cada px do chão"""
    def __init__(s, w, h):
        s.w, s.h = w, h
        s.z, s.u, s.d, s.dona = (np.zeros((h, w), np.int32) for _ in range(4))
        s.mat = np.zeros((h, w), np.uint8)
        s.quina = np.zeros((h, w), bool)        # face da frente que é o lado de uma ameia ou contraforte
        s.plano = np.zeros((h, w), bool)        # a face a 45° para a direita é parede (MEIO), não ponta (LADO)
        s.n = 0

    def janela(s, x0, x1, y0, y1, peca):
        """função que põe um volume na janela da planta, e as coordenadas dela"""
        r = slice(max(0, y0), min(s.h, y1)), slice(max(0, x0), min(s.w, x1))
        yy, xx = np.mgrid[r]

        def poe(m, z, mat, u, quina=False, d=0, plano=False, limpa=False):
            z = np.broadcast_to(z, m.shape)
            if limpa:
                s.z[r][m] = 0
            g = m & (z >= s.z[r])
            for a, v in ((s.z, z), (s.mat, mat), (s.u, u), (s.quina, quina), (s.d, d), (s.plano, plano), (s.dona, peca(xx))):
                a[r][g] = np.broadcast_to(v, m.shape)[g]
        return yy, xx, poe

    def novas(s, n):
        s.n += n
        return s.n - n + 1

    def uma(s):
        n = s.novas(1)
        return lambda x: n


def _passos(comp, passo=32, larg=16):
    """início de cada ameia, centradas no comprimento"""
    n = (comp + passo - larg) // passo
    return [(comp - (n * passo - (passo - larg))) // 2 + i * passo for i in range(n)]


def _muro(c, x0, x1, y, lado):
    """trecho com o pé em y na ponta de cima; lado 0 reto, 1 desce para a direita, -1 para a esquerda"""
    corte = DIAG_CUT if lado else RETO_CUT
    n = c.novas(-(-(x1 - x0) // corte))
    yy, xx, poe = c.janela(x0, x1, y - FUNDO, y + 16 + (x1 - x0) * abs(lado), lambda x: n + (x - x0) // corte)
    along = xx - x0 if lado >= 0 else x1 - 1 - xx
    q = y + along * abs(lado) - yy              # quanto o px está para dentro da linha da frente
    u = xx - x0
    # s = medida ao longo do muro (na diagonal, com as pontas dos blocos em esquadro)
    s, passo, larg, vao, bloco = (along, 32, 16, 160, 28) if not lado else ((along + yy - y) // 2, 24, 12, 144, 21)
    reto, plano = lado == 0, lado < 0

    def bota(m, z, mat, quina=False, d=0):
        poe(m, z, mat, u, quina, d, plano)
    # seteira no meio de cada vão entre contrafortes
    fresta = ((s + 2) % vao < 4) & (s > 20) & (along > 20) & (along < x1 - x0 - 20)
    fresta = np.where(fresta, (s + 2) % vao + 1, 0)
    dentro, frente = (q >= 0) & (q < FUNDO), (q >= 0) & (q < MURETA_F)
    bota(dentro, ALTO, LAJE)
    bota(dentro & (q >= FUNDO - TRAS_F), ALTO + TRAS, PARAPEITO)
    bota(frente, ALTO + MURETA, PARAPEITO, d=fresta)
    k = (s - (passo - larg) // 2) % passo
    dente, ponta = (k < larg) & (s >= 0), reto & (k >= larg - 4)
    bota(frente & dente, ALTO + MURETA + AMEIA, DENTE, ponta, fresta)
    bota(dentro & dente & (q >= FUNDO - MURETA_F), ALTO + TRAS + AMEIA, DENTE, ponta)
    bota((q >= -3) & (q < 0), BASE, RODAPE)
    k, i = (s - (vao - bloco) // 2) % vao, (s - (vao - bloco) // 2) // vao
    cabe = (i >= 0) & (i * vao + (vao + bloco) // 2 <= x1 - x0 - 6) & (s >= 0)
    ponta = reto & (k >= bloco - 6)
    bota((k < bloco) & cabe & (q >= -10) & (q < 0), 92, CONTRAFORTE, ponta)
    bota(((k < bloco + 2) | (k >= vao - 2)) & cabe & (q >= -13) & (q < -10), BASE + 2, RODAPE, ponta)


def _octogono(xx, yy, x, y, w, fac, prof):
    dx = np.maximum(np.maximum(x - w // 2 + fac - xx, xx - (x + w // 2 - fac - 1)), 0)
    return (dx <= fac) & (yy <= y - dx) & (yy > y - prof + dx)


def _torre(c, x, y, w, z, prof):
    """torre octogonal com o pé da face reta em y"""
    fac, m2 = FACETA, w // 2
    yy, xx, poe = c.janela(x - m2 - 3, x + m2 + 3, y - prof - 4, y + 5, c.uma())
    m, u = _octogono(xx, yy, x, y, w, fac, prof), xx - (x - m2)
    dentro = _octogono(xx, yy, x, y - 12, w - 24, fac - 5, prof - 24)
    poe(m, z, T_LAJE, u, d=z, plano=True, limpa=True)
    poe(m & ~dentro, z + TRAS, T_PARAPEITO, u, d=z, plano=True)
    face = w - 2 * fac
    pontas = (yy > y - MURETA_F) | (yy <= y - prof + MURETA_F)
    k, ponta = np.zeros(m.shape, bool), np.zeros(m.shape, bool)
    for a in (x - face // 2 + p for p in _passos(face)):
        k |= (xx >= a) & (xx < a + 16) & pontas
        ponta |= (xx >= a + 12) & (xx < a + 16) & pontas
    for sx in (-1, 1):                          # facetas: uma ameia no meio, em esquadro
        for sy, cy in ((1, y - fac // 2), (-1, y - prof + fac // 2)):
            dx, dy = (xx - x - sx * (m2 - fac // 2)) * sx, (yy - cy) * sy
            k |= (abs(dx - dy) < 12) & (dx + dy > -MURETA_F - 3) & (dx + dy <= 4)
    for cy in range(y - fac - 14, y - prof + fac + 8, -28):
        k |= (abs(xx - x) > m2 - MURETA_F - 1) & (abs(yy - cy) < 8)
    poe(m & k & ~dentro, z + TRAS + AMEIA, T_DENTE, u, ponta, z, True)
    pe = _octogono(xx, yy, x, y + 3, w + 4, fac, prof)
    poe(pe & ~m & (yy > y - prof // 2), BASE, RODAPE, u, plano=True)


def _casa(c, x, y):
    """casa do portão, entre as guaritas"""
    x0, x1, z = x - CASA // 2, x + CASA // 2, CASA_Z
    yy, xx, poe = c.janela(x0, x1, y - CASA_F, y + 4, c.uma())
    m, u = yy <= y, xx - x0
    frente, tras = (yy > y - MURETA_F) & m, yy <= y - CASA_F + TRAS_F
    poe(m, z, T_LAJE, u, d=z, limpa=True)
    poe(frente | tras, z + TRAS, T_PARAPEITO, u, d=z)
    for a in _passos(CASA):
        poe((frente | (yy <= y - CASA_F + MURETA_F)) & (u >= a) & (u < a + 16), z + TRAS + AMEIA, T_DENTE, u, u >= a + 12, z)
    poe(~m, BASE, RODAPE, u)


# ─── desenho ──────────────────────────────────────────────────────────────────
# jeito da face x plano (frente, meio, lado) x sombra -> cor
_ESC = {BRILHO: FRENTE, REJUNTE: REJUNTE_S, FRISO: FRISO_S}
_FACE = {"liso": (FRENTE, MEIO, LADO), "fundo": tuple(SOMBRA[t] for t in (FRENTE, MEIO, LADO)), "claro": (TOPO, PISO, PISO),
         "rejunte": (REJUNTE, REJUNTE_S, REJUNTE_S), "brilho": (BRILHO, FRENTE, FRENTE), "friso": (FRISO, REJUNTE_S, REJUNTE_S),
         "fresta": (VAO, VAO, VAO), "batente": (TOPO, FRENTE, FRENTE)}
_K = {k: i for i, k in enumerate(_FACE)}
_COR = np.array([[[c, SOMBRA.get(c, _ESC.get(c, c))] for c in v] for v in _FACE.values()], np.uint8)


def _sombra(z, alvo, alcance, dy):
    """onde algo mais alto, do lado da luz (esquerda e fundo), tampa o sol"""
    r = np.zeros(z.shape, bool)
    for t in range(1, alcance + 1):
        ax, ay = round(t * .85), round(t * dy)
        r[ay:, ax:] |= z[:z.shape[0] - ay, :z.shape[1] - ax] > alvo[ay:, ax:] + t
    return r


def _desenha(c, tijolo):
    """projeta a planta: cada px do chão mostra o topo e a face que desce até o vizinho da frente.
    Devolve (rgba, peça dona de cada px, sombra no chão)"""
    z, (h, w) = c.z, c.z.shape
    sol = _sombra(z, z, SOL, .55)
    ys, xs = np.nonzero(z)
    zz = z[ys, xs]
    viz = lambda dy, dx: z[np.clip(ys + dy, 0, h - 1), np.clip(xs + dx, 0, w - 1)]
    abaixo, direita = viz(1, 0), viz(0, 1)
    # topos: laje com juntas, ou pedra clara
    laje, som = np.isin(c.mat[ys, xs], (LAJE, T_LAJE)), sol[ys, xs]
    fiada = ys // 14
    junta = laje & ((ys % 14 == 0) | ((xs + fiada % 2 * 13 + fiada % 5 * 3) % 26 == 0))
    topo = np.where(laje[:, None], np.where(som[:, None], SOMBRA[PISO], PISO), np.where(som[:, None], SOMBRA[TOPO], TOPO))
    topo[junta] = np.where(som[junta][:, None], JUNTA_S, JUNTA)
    # faces: um px por altura
    n = np.maximum(0, zz - abaixo)
    i = np.repeat(np.arange(len(zz)), n)
    zc = zz[i] - 1 - (np.arange(len(i)) - np.repeat(np.cumsum(n) - n, n))
    m, u, d, y, x = c.mat[ys, xs][i], c.u[ys, xs][i], c.d[ys, xs][i], ys[i], xs[i]
    escuro = ((direita < zz) & (viz(-1, 1) >= zz - AMEIA - TRAS - 2) & (viz(0, -1) >= zz))[i] & (zc >= direita[i])
    dente = np.select([m == DENTE, m == T_DENTE], [zc >= ALTO + MURETA, zc >= d + TRAS], False)
    ponta = c.quina[ys, xs][i] & (dente | np.isin(m, (CONTRAFORTE, RODAPE)))
    plano = np.where(ponta, 2, np.where(escuro, np.where(c.plano[ys, xs][i] & ~dente, 1, 2), 0))
    tampa = np.zeros(len(i), bool)              # luz rasante vinda da esquerda sobre a face
    for t in range(1, 25):
        tampa |= (x >= t) & (z[np.minimum(h - 1, y + 1), np.maximum(0, x - t)] > zc + t * .8)
    torre = m >= T_LAJE
    g = np.where(torre, d, ALTO) - 1 - zc       # px abaixo do piso
    pano = g - np.where(torre, 50, 24)          # px abaixo da cornija: tijolo
    tij = np.array([_K[k] for k in ("rejunte", "fundo", "liso", "brilho")])[
        tijolo[pano % tijolo.shape[0], (u + 60 * torre) % tijolo.shape[1]]]
    K, faixa = _K, lambda a, b: (g >= a) & (g < b)
    jeito = np.select([
        m == CONTRAFORTE, m == RODAPE, g < 0,
        ~torre & (d > 0) & faixa(38, 62),
        ~torre & (g < 3), ~torre & (g < 22), ~torre & (g < 24),
        torre & (g < 2), torre & (g < 4), torre & (g < 14), torre & (g < 22), torre & (g < 48), torre & (g < 50)], [
        np.where(zc % 18 == 0, K["fundo"], K["liso"]), np.where(u % 40 == 0, K["fundo"], K["liso"]), K["liso"],
        np.where(d < 4, K["fresta"], K["batente"]),
        K["claro"], np.where(u % 48 == 0, K["fundo"], K["liso"]), K["rejunte"],
        K["friso"], K["fundo"], np.where((u % 24 == 0) | (g == 13), K["rejunte"], K["liso"]), K["claro"],
        np.where(u % 40 == 0, K["fundo"], K["liso"]), K["rejunte"]], tij)
    parede = ~np.isin(m, (CONTRAFORTE, RODAPE))
    beiral = parede & (((pano >= 0) & (pano < 7)) | (torre & faixa(4, 7)))
    cor = _COR[jeito, plano, ((tampa & (plano == 0)) | beiral).astype(int)]
    # de trás para a frente: quem está na frente cobre
    Y, X = np.concatenate([ys, y]), np.concatenate([xs, x])
    sy, C = Y - np.concatenate([zz, zc]), np.concatenate([topo.astype(np.uint8), cor])
    ordem = np.argsort(Y, kind="stable")
    ordem = ordem[sy[ordem] >= 0]
    out, dona = np.zeros((h, w, 4), np.uint8), np.zeros((h, w), np.int32)
    out[sy[ordem], X[ordem], :3], out[sy[ordem], X[ordem], 3] = C[ordem], 255
    dona[sy[ordem], X[ordem]] = c.dona[Y[ordem], X[ordem]]
    return out, dona, sol & (z == 0) & (dona == 0)


def _grama(out, c, fr, soleiras):
    """franja no pé de cada coluna à vista: vazio da franja abre a pedra, verde vira grama"""
    cheia = fr[..., 3] > 0
    verde, n = cheia & (fr[..., 1].astype(int) > fr[..., 0] + 15), len(fr)
    for y, x in zip(*np.nonzero((c.z[:-1] > 0) & (c.z[1:] == 0))):
        na_frente = c.z[y + 1:y + 240, x]
        if (na_frente > np.arange(1, len(na_frente) + 1)).any() or any(a <= x < b and abs(y - v) < 40 for a, b, v in soleiras):
            continue
        r, k = np.arange(y - n + 1, y + 1), x % fr.shape[1]
        out[r[verde[:, k]], x] = fr[verde[:, k], k]
        out[r[~cheia[:, k]], x] = 0


def _cola(a, b, x, y):
    m = b[..., 3] > 127
    a[y:y + b.shape[0], x:x + b.shape[1]][m] = b[m]


def _pendura(out, im, x, y, dx=4, dy=3):
    """enfeite na parede, com a sombra dele"""
    m = np.pad(im[..., 3] > 127, ((0, dy), (0, dx)))
    caida = np.zeros_like(m)
    caida[dy:, dx:] = m[:-dy, :-dx]
    al = out[y:y + m.shape[0], x:x + m.shape[1]]
    caida, cor = caida & ~m, al[..., :3].copy()
    for t, s in SOMBRA.items():
        al[caida & (cor == t).all(2), :3] = s
    _cola(out, im, x, y)


def _alcapao():
    a = np.zeros((26, 34, 4), np.uint8)
    a[..., 3] = 255
    a[..., :3], a[:, -3:, :3], a[-4:, :, :3], a[-4:, -3:, :3] = TOPO, LADO, FRENTE, SOMBRA[LADO]
    m = a[3:-5, 3:-4, :3]
    x = np.arange(m.shape[1])
    m[:] = np.where((x % 7 == 0)[:, None], (72, 47, 42), np.where((x % 7 < 5)[:, None], (106, 80, 68), (99, 66, 56)))
    m[:3], m[5:7], m[12:14], m[8:11, 11:15] = (72, 47, 42), FERRO, FERRO, FERRO_C
    return a


def _porta_lateral(lado):
    """porta da torre para a passarela, na faceta: o pé sobe 1 px por coluna"""
    w, h = 26, 40
    a = np.zeros((h + w, w, 4), np.uint8)
    y, x = np.mgrid[0:h, 0:w]
    d = abs(x - (w - 1) / 2)
    r = np.hypot(d, np.maximum(0, 13 - y))
    cor = np.where((y < 26)[..., None], VAO, VAO_M)
    cor[x < w / 2 - 5] = (30, 22, 32)
    folha = x >= w - 9
    cor[folha] = np.array([(72, 47, 42), (99, 66, 56), (106, 80, 68)])[x[folha] % 3]
    cor[folha & np.isin(y, (17, 18, 30, 31))] = FERRO
    cor[r > 9.6] = np.where((x < w / 2)[r > 9.6][:, None], TOPO, FRENTE)
    v = r <= 13
    a[(y + (w - 1 - x if lado > 0 else x))[v], x[v]] = np.concatenate([cor[v], np.full((v.sum(), 1), 255)], 1)
    return a


def _arco(p):
    """arco do pack alargado para ARCO px de vão, com ombreiras, grade levantada, folhas abertas,
    brasão e lanternas; o meio de baixo da imagem é o pé do portão"""
    g = p["gate"]
    escuro = lambda a: (a[..., 3] > 0) & (a[..., 0] < 100) & (a[..., 2].astype(int) > a[..., 0])
    v = escuro(g)
    ys, xs = np.nonzero(v)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    yy, xx = np.mgrid[-9:10, -9:10]
    aro = nd.binary_dilation(v, yy ** 2 + xx ** 2 <= 81)
    a = np.where(aro[..., None], g, 0)[y0 - 9:y1, x0 - 10:x1 + 10].astype(np.uint8)
    m, largo = a.shape[1] // 2, ARCO - (x1 - x0)
    a = np.concatenate([a[:, :m], np.repeat(a[:, m:m + 1], largo, 1), a[:, m:]], 1)
    a = np.concatenate([a[:46], np.repeat(a[46:47], 20, 0), a[46:]])
    vao = escuro(a)
    lin = np.flatnonzero(vao.any(1))
    for i, y in enumerate(lin):
        a[y, vao[y], :3] = VAO if i < .55 * len(lin) else VAO_M if i < .82 * len(lin) else VAO_C
    h, w = a.shape[:2]
    c0, c1 = np.flatnonzero(vao.any(0))[[0, -1]] + (0, 1)
    for x in range(c0 + 3, c1 - 2, 7):          # grade levantada, de ponta para baixo
        for k, cor, fim in ((0, FERRO_C, 28), (1, FERRO, 26)):
            r = np.arange(lin[0], lin[0] + fim)
            a[r[vao[r, x + k]], x + k, :3] = cor
    for y in (lin[0] + 12, lin[0] + 21):
        a[y, vao[y], :3], a[y + 1, vao[y + 1], :3] = FERRO_C, FERRO
    for b in (c0 - 9, c1):                      # ombreiras em blocos
        for k in range(9):
            t = TOPO if k < 2 else LADO if k > 6 else FRENTE
            a[h - 47:h, b + k] = (*t, 255)
            a[h - 47:h:11, b + k, :3] = SOMBRA[t]
    lf, al, pano = 28, 56, p["pano"]
    brasao = np.concatenate([pano[:3], pano[16:]])
    out = np.zeros((h + brasao.shape[0], CASA, 4), np.uint8)
    H, meio = len(out), CASA // 2
    ax = meio - (c0 + c1) // 2
    _cola(out, a, ax, H - h)
    i = np.arange(lf)
    for lado, fx in ((-1, ax + c0 - 9 - lf), (1, ax + c1 + 9)):          # folhas abertas contra a parede
        longe = i if lado < 0 else lf - 1 - i
        f = np.zeros((al, lf, 4), np.uint8)
        f[..., :3], f[..., 3] = np.array(p["tabua"])[i % 4], 255
        curva = 16 - np.sqrt(np.maximum(0, 256 - (longe - lf) ** 2 * .31))
        f[np.arange(al)[:, None] < curva.astype(int)] = 0
        z = slice(4, lf) if lado < 0 else slice(0, lf - 4)
        for y in (18, 42):
            f[y:y + 4, z, :3], f[y, z, :3], f[y + 1:y + 3, z, :3][:, 3::7] = FERRO, FERRO_C, FERRO_C
        _cola(out, f, fx, H - 1 - al)
    _cola(out, brasao, meio - brasao.shape[1] // 2, H - h - brasao.shape[0] + 6)
    for s in (-1, 1):
        _cola(out, p["lanterna"], meio + s * 47 - p["lanterna"].shape[1] // 2, H - h - 12)
    return out


# ─── muralha ──────────────────────────────────────────────────────────────────
def muralha(w, h, aneis, p):
    """aneis = [(vértices em px no sentido horário, só lados horizontais e a 45°; portões em px;
    distância entre torres do muro norte)]. Cada diagonal desce da torre do vértice de cima; quina
    reentrante tem torre; portão num muro reto do sul. Devolve dict: rgba, dona (peça de cada px),
    pe (px do chão tomados), linha (peça -> pé de cada coluna), sombra (px do chão),
    gates [(a, b)] = passagens, portas [(x, y)] = pé do muro embaixo de cada porta pintada."""
    c, torres, portas, portoes = Planta(w, h), set(), [], []
    for V, gates, passo in aneis:
        for a, b in zip(V, V[1:] + V[:1]):
            if a[1] == b[1]:
                norte, x0, x1 = b[0] > a[0], min(a[0], b[0]), max(a[0], b[0])
                if norte:
                    n = max(1, round((x1 - x0) / passo))
                    torres |= {(x0 + (x1 - x0) * i // n, a[1]) for i in range(n + 1)}
                # o muro do fundo encosta no plano lateral das torres: sobe a profundidade da faceta
                _muro(c, x0 + CORNER - 1, x1 - CORNER + 1, a[1] + FOOT - (FACETA if norte else 0), 0)
                continue
            cima, baixo = (a, b) if a[1] < b[1] else (b, a)
            lado, comp = (1 if baixo[0] > cima[0] else -1), baixo[1] - cima[1]
            x0 = cima[0] + CORNER if lado > 0 else cima[0] - CORNER - comp
            _muro(c, x0, x0 + comp, cima[1] + FOOT, lado)
            torres.add(cima)
            portas.append((cima, lado))
        for a, b, d in zip(V[-1:] + V[:-1], V, V[1:] + V[:1]):
            if (b[0] - a[0]) * (d[1] - b[1]) < (b[1] - a[1]) * (d[0] - b[0]):
                torres.add(b)
        portoes += gates
    for x, y in sorted(torres):
        _torre(c, x, y + FOOT, TORRE, TORRE_Z, TORRE_F)
    dx = CASA // 2 + FACETA
    for x, y in portoes:
        _casa(c, x, y + FOOT + CASA_Y)
        for s in (-1, 1):
            _torre(c, x + s * dx, y + FOOT + GUARITA_Y, GUARITA, GUARITA_Z, GUARITA_F)
    out, dona, sombra = _desenha(c, p["tijolo"])
    _grama(out, c, p["grass"], [(x - 66, x + 66, y + FOOT + CASA_Y) for x, y in portoes])
    alcapao, arco, pano = _alcapao(), _arco(p), p["pano"]
    for x, y in torres:
        _pendura(out, alcapao, x - 17, y + FOOT - TORRE_Z - 72)
    for x, y in portoes:
        pe = y + FOOT + CASA_Y
        _pendura(out, alcapao, x - 17, pe - CASA_Z - 66)
        _pendura(out, arco, x - CASA // 2, pe + 4 - len(arco))
        for s in (-1, 1):
            _pendura(out, pano, x + s * dx - pano.shape[1] // 2, y + FOOT + GUARITA_Y - GUARITA_Z + 34)
    for (x, y), lado in portas:
        porta = _porta_lateral(lado)
        _pendura(out, porta, x + lado * PORTA_X - porta.shape[1] // 2, y + FOOT - ALTO - len(porta) + 1, 3, 2)
    linha = {}
    ys, xs = np.nonzero(c.dona * (c.z > 0))
    for y, x, d in zip(ys.tolist(), xs.tolist(), c.dona[ys, xs].tolist()):
        linha.setdefault(d, {})[x] = y          # de cima para baixo: fica a última
    return {"rgba": out, "dona": np.where(out[..., 3] > 0, dona, 0), "pe": c.z > 0, "linha": linha, "sombra": sombra,
            "gates": [((x, y + FOOT + CASA_Y - CASA_F), (x, y + FOOT + GUARITA_Y)) for x, y in portoes],
            "portas": [(x + lado * PORTA_X, y + FOOT + PORTA_X - CORNER) for (x, y), lado in portas]}


def preview(path):
    w, h = 1420, 1000
    V = [(300, 340), (1100, 340), (1380, 620), (1100, 900), (300, 900), (20, 620)]
    m = muralha(w, h, [(V, [(700, 900)], 900)], pieces())
    fundo = np.zeros((h, w, 4), np.uint8)
    fundo[:] = (118, 143, 93, 255)
    chao = np.zeros_like(fundo)
    chao[m["sombra"]] = CHAO_S
    im = Image.fromarray(fundo)
    im.alpha_composite(Image.fromarray(chao))
    im.alpha_composite(Image.fromarray(m["rgba"]))
    im.convert("RGB").save(path)


if __name__ == "__main__":
    preview(sys.argv[sys.argv.index("--preview") + 1])
