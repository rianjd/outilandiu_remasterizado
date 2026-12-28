"""Tharion (capital): muralha externa de contorno irregular (retas e 45°) e
muralha interna só com a casa do rei, a catedral, a praça e o jardim; ruas de 5
tiles, casas coladas em cima de cada rua, rua comercial e feira junto do portão
sul. O contorno, os portões e as ruas são listas de pontos em tiles, a partir do
tile do lugar; o resto sai delas, em px locais da planta (W x H).

Regras:
  - colisão da muralha = corpo da arte (tile coberto >= 50%), menos as passagens
    (portões e portinhas: o jogador passa por baixo da torre);
  - rua: faixa de 5 tiles; nenhuma atravessa muralha, só por portão;
  - casa: modelos de tools/world/pack_modelos.py (HOUSES); o sprite inteiro nunca
    sobre rua, muralha ou outra casa; a frente encosta na rua (na diagonal o
    calçamento sobe até a frente);
  - sobrado primeiro, casa térrea só onde ele não cabe;
  - loja: cada bairro (WARDS) dá as suas às casas mais perto do ponto dele;
  - poste, barraca e árvore: o sprite inteiro só sobre grama ou calçada livre.

    .venv/bin/python tools/world/tharion.py [planta.png]     confere e desenha a planta
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, binary_opening, distance_transform_edt, label

sys.path.insert(0, os.path.dirname(__file__))
import city_walls as C          # noqa: E402
import pegada                   # noqa: E402
import shops as S               # noqa: E402
import town_styles as TS        # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PACK = os.path.join(ROOT, "images", "pack")
SHEET = "tharion"               # images/pack/tharion.png/json: muralha + casas

T = 16
OX, OY = 148, 118               # tile do lugar na planta
W, H = (OX + 122) * T, (OY + 108) * T
CENTER = (OX * T + 8, OY * T + 8)
AXIS = -8.5                     # avenida, portão sul e portão do rei
# contorno das muralhas (tiles, sentido horário)
OUT = [(-58, -98), (-26, -98), (12, -60), (41, -60), (111, 10), (93, 28), (110, 45), (55, 100),
       (25, 100), (3, 78), (-55, 78), (-90, 43), (-109, 43), (-136, 16), (-106, -14), (-124, -32)]
INN = [(-48, -26), (27, -26), (59, 6), (30, 35), (-47, 35), (-78, 4)]
GATES_OUT = [(AXIS, 78), (39, 100), (-102, 43)]     # o primeiro recebe a estrada
GATES_INN = [(AXIS, 35)]
# as ruas passam por fora das torres (5 tiles para cada lado do vértice, 17 acima dele)
STREETS = [
    [(-57, 54), (43, 54)],                          # rua comercial
    [(91, 4), (41, 54)], [(-51, 56), (-87, 20)],    # em volta da muralha interna
    [(-93, 25), (-93, -28)], [(-95, -5), (-52, -48)], [(-58, -45.5), (36, -45.5)], [(32, -48), (91, 11)],
    [(-80, -13), (-110, -43)], [(-104, -24), (-46, -82)], [(-54, -78), (-32, -78)], [(-34, -82), (2.5, -45.5)],
    [(-115, 23), (-82, 23)], [(-117, 7), (-91, 7)],                       # bairro oeste
    [(73, 18), (98, 43)], [(97, 39), (52, 84)], [(31, 80), (58, 80)], [(33, 82), (5, 54)],   # sudeste
    [(39, 102), (39, 80)], [(-102, 45), (-102, 23)], [(AXIS, 81), (AXIS, 10)],               # avenidas
]
SQUARE = (-63, 6, 46, 36)       # praça do rei (cortada pela muralha interna)
FAIR = (-52, 56, -15, 68)       # feira, entre a rua comercial e o muro sul
KING, CATHEDRAL = -58, 3        # tile da borda esquerda de cada um, com a frente na praça
STREET = 5 * T                  # toda rua: 5 tiles
SLANT = 8 * T                   # na diagonal, na vertical: 5 tiles descontando a escadinha
GAP, GAP_EACH = 24, 10 * T      # beco (com poste) a cada tantos px de casas coladas
LAMP = (16, 58)                 # poste (houses_<estilo>.json "lamp_post")
LAMP_GAP = 7 * T
RESERVA = os.path.join(ROOT, "assets_src", "muralha", "tharion_reserva.png")      # px guardados para a muralha
SOB_PORTAO = 282                # px de rua por baixo do portão, do vértice para dentro
EDGE = 6                        # grama entre a arte do muro e a rua
# bairro -> (ponto, lojas): cada loja fica com a casa livre mais perto do ponto
WARDS = {
    "comercio": ((AXIS, 52), ("blacksmith", "armas", "armaduras", "arcos", "magia", "roupas", "ferramentas",
                              "pocoes", "innkeeper", "barracks")),
    "noroeste": ((-60, -60), ("innkeeper", "merchant", "verduras", "healer")),
    "nordeste": ((50, -30), ("ervas", "roupas", "peixaria")),
    "oeste": ((-104, 14), ("ferramentas", "sementes", "verduras")),
    "sudeste": ((68, 58), ("innkeeper", "peixaria", "couros", "pocoes")),
}
STALLS = ("verduras", "peixaria", "merchant", "sementes", "ervas", "couros")


def at(p):
    """tiles do lugar -> px da planta (meio do tile)"""
    return int((p[0] + OX) * T + 8), int((p[1] + OY) * T + 8)


PC = at((AXIS, 14))             # centro da praça (fonte)


def origin(tx, ty):
    """tile do canto da planta para o lugar no tile (tx, ty)"""
    return tx - OX, ty - OY


# ─── casas ────────────────────────────────────────────────────────────────────
HOUSES, CENTER_HOUSES = "houses_tharion", "houses_tharion_centro"      # folhas: moradias e lojas; casa do rei e catedral
SIGNS = "placas"                # folha das placas de loja
_sheets = {}


def variants(sheet):
    """folha de images/pack -> {id: dados do json + "im"}"""
    if sheet not in _sheets:
        m = json.load(open(os.path.join(PACK, sheet + ".json")))
        im = np.array(Image.open(os.path.join(PACK, m["sheet"])).convert("RGBA"))
        _sheets[sheet] = {v["id"]: dict(v, im=im[y:y + h, x:x + w]) for v in m["variants"] for x, y, w, h in [v["rect"]]}
    return _sheets[sheet]


def lots():
    """(largura do lote, andares, lado da porta) -> {modelo: {tom: id}}; id = th_<lote>_<andares>_<lado>_<modelo>_<tom>"""
    out = {}
    for vid in variants(HOUSES):
        _, w, n, side, model, tone = vid.split("_")
        out.setdefault((int(w), int(n), side), {}).setdefault(model, {})[tone] = vid
    return out


def house_of(vid):
    """(folha, dados) da construção"""
    sheet = HOUSES if vid in variants(HOUSES) else CENTER_HOUSES
    return sheet, variants(sheet)[vid]


def sign_at(v, shop):
    """(placa, x, y do prego a partir da base) da loja na casa v; lado 1 = braço à direita"""
    x, y, side = v["placa"]
    return "sign_%s%s" % (shop, "" if side > 0 else "_e"), x, y


# ─── peças do sobrado do pack (barracas da feira, tools/world/shops.py) ───────
TONES = {"barro": (6, 0.30, 0.34, 1.0), "madeira": (20, 0.24, 0.25, 1.0), "ardosia": (215, 0.05, 0.33, 1.0)}
TILE_ROW = 11                   # fiada de telha: a profundidade do telhado muda de 11 em 11
_src = {}


def _source(tone):
    """(sobrado de porta à esquerda, o de porta à direita) no estilo da capital,
    com o telhado e as venezianas no tom"""
    if tone not in _src:
        day, _, meta, _ = TS.build_base()
        TS.STYLES["_tharion"] = dict(TS.STYLES["capital"], roof=TONES[tone], shutter=TONES[tone])
        out = []
        for k in ("manor_red", "manor_slate"):
            x, y, w, h = next(v["rect"] for v in meta["variants"] if v["id"] == k)
            im = Image.fromarray(day[y:y + h, x:x + w])
            out.append(np.array(im.crop(im.getbbox())))
        out.append(_clean_roof(out[0]))
        _src[tone] = [TS.recolor(a, "_tharion")[0] for a in out]
    return _src[tone]


def _tops(a):
    return (a[..., 3] > 0).argmax(0)


def _clean_roof(a):
    """telhado sem chaminé nem falhas: cada coluna repete a sua fiada mais comum,
    e tudo nele (cumeeira, filetes) tem cor de telha, para mudar de tom junto"""
    a = a.copy()
    top = _tops(a)
    red = a[..., :3][(a[..., 3] > 0) & (np.arange(len(a))[:, None] < 40)]
    red = np.array([c for c in np.unique(red, axis=0) if TS.material(tuple(int(v) for v in c)) == "roof_red"])
    for x in range(a.shape[1]):
        body = a[top[x] + 5:top[x] + 130, x]
        for f in range(TILE_ROW):
            u, n = np.unique(body[f::TILE_ROW], axis=0, return_counts=True)
            c = u[n.argmax()]
            if TS.material(tuple(int(v) for v in c[:3])) != "roof_red":
                c = np.append(red[abs(red.astype(int).sum(1) - int(c[:3].sum())).argmin()], 255)
            body[f::TILE_ROW] = c
    return a


def _spread(x0, x1, w, n):
    """n peças de largura w espalhadas por igual entre x0 e x1"""
    g = (x1 - x0 - n * w) / (n + 1)
    return [int(round(x0 + g + i * (w + g))) for i in range(n)]


# ─── planta ───────────────────────────────────────────────────────────────────
def _walls():
    """muralha pronta (city_walls.muralha), tiles dela, passagens e a colisão em px"""
    m = C.muralha(W, H, [([at(v) for v in V], [at(g) for g in G], step)
                         for V, G, step in ((OUT, GATES_OUT, 900), (INN, GATES_INN, 1400))], C.pieces())
    gh, gw = H // T, W // T
    aberto = np.zeros((H, W), bool)
    for (x, y0), (_, y1) in m["gates"]:         # portão: o vão do arco, arredondado para fora na grade da colisão
        p = pegada.PASSO
        aberto[y0 - T:y1 + T, (x - C.ARCO // 2) // p * p:-(-(x + C.ARCO // 2) // p) * p] = True
    pas = _tiles(aberto)                        # quem anda por tile precisa dele inteiro: o que o arco cobre pela metade abre todo
    aberto[:gh * T, :gw * T] |= np.kron(pas, np.ones((T, T), bool))
    return m, _tiles(m["pe"]) & ~pas, pas, pegada.retangulos(m["pe"] & ~aberto)


def _tiles(m):
    gh, gw = H // T, W // T
    return m[:gh * T, :gw * T].reshape(gh, T, gw, T).mean(axis=(1, 3)) >= 0.5


def _poly(pts):
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).polygon(pts, fill=255)
    return np.array(im) > 0


def _streets():
    """faixas de rua (máscara de px), sem os muros"""
    im = Image.new("L", (W, H))
    d = ImageDraw.Draw(im)
    for a, b in STREETS:
        (x0, y0), (x1, y1) = sorted((at(a), at(b)))
        if x0 == x1:
            d.rectangle([x0 - STREET // 2, min(y0, y1), x0 + STREET // 2 - 1, max(y0, y1)], fill=255)
        else:
            half = STREET // 2 if y0 == y1 else SLANT // 2
            d.polygon([(x0, y0 - half), (x1, y1 - half), (x1, y1 + half - 1), (x0, y0 + half - 1)], fill=255)
    return np.array(im) > 0


def _rect(r):
    """retângulo em tiles do lugar -> fatias de px"""
    (x0, y0), (x1, y1) = ((c + 7) // T * T for c in at(r[:2])), ((c + 7) // T * T for c in at(r[2:]))
    return slice(y0, y1), slice(x0, x1)


def _chains(front):
    """tiles da frente de rua ligados coluna a coluna (degrau de 1 no máximo), dos compridos aos curtos"""
    left, out = front.copy(), []
    while left.any():
        x = int(left.any(0).argmax())
        y = int(left[:, x].argmax())
        m = np.zeros_like(front)
        while y is not None:
            m[y, x], left[y, x], x = True, False, x + 1
            y = next((v for v in (y, y - 1, y + 1) if x < left.shape[1] and 0 <= v < len(left) and left[v, x]), None)
        if m.sum() >= 6:
            out.append(m)
    return sorted(out, key=lambda m: -m.sum())


def layout(seed=4):
    """Devolve dict: muro (city_walls.muralha), solid/passage/road
    (grades de tiles), houses [(id, base_x, base_y)], uses (uso de cada casa),
    used (sprites das barracas), stalls [(id, tipo, x, y)], garden [(tipo, x, y)],
    lamps [(x, y) do pé], plaza, gates (pontos de fora dos portões externos)."""
    muro, solid, pas, corpo = _walls()
    # terreno da muralha: as ruas, casas e plantas foram postas em volta dele e não andam quando a arte dela muda
    wa = np.array(Image.open(RESERVA)) > 0
    near = binary_dilation(wa, iterations=EDGE)
    inside, core = _poly([at(v) for v in OUT]), _poly([at(v) for v in INN])
    net = _streets()
    # a rua para no muro; só passa por baixo dos portões
    under = np.zeros_like(net)
    for x, y in map(at, GATES_OUT + GATES_INN):
        under[y - SOB_PORTAO:y + C.FOOT + 3 * T, x - STREET // 2:x + STREET // 2] = True
    net &= (inside & ~near) | under
    for r, reg in ((SQUARE, core), (FAIR, inside & ~core)):
        m = np.zeros_like(net)
        m[_rect(r)] = True
        net |= m & reg & ~near
    # beco entre a casa do rei e a catedral: liga a praça ao jardim (e cobre o tile do lugar)
    front_y = _rect(SQUARE)[0].start
    big = {vid: _rect((x, 0, 0, 0))[1].start for vid, x in (("th_rei", KING), ("th_catedral", CATHEDRAL))}
    lane = slice(big["th_rei"] + house_of("th_rei")[1]["width"], big["th_catedral"])
    net[front_y - 14 * T:front_y, lane] = True
    road = _tiles(net)
    lab, _ = label(road)
    road = lab == lab[PC[1] // T, PC[0] // T]  # sem retalho solto atrás do muro
    # ocupado: muro, rua, fora e o miolo do rei; beco livre dos lados das avenidas (postes)
    occ = near | ~inside | core | np.kron(road, np.ones((T, T), bool))
    for a, b in STREETS:
        if a[0] == b[0]:
            x = at(a)[0]
            occ[min(at(a)[1], at(b)[1]):max(at(a)[1], at(b)[1]), x - STREET // 2 - GAP:x + STREET // 2 + GAP] = True
    rng = np.random.default_rng(seed)
    houses = []
    chains = _chains(road & ~np.roll(road, 1, 0))
    for floors in ((1, 2), (0,)):              # sobrados em todas as ruas, depois as térreas nas sobras
        for m in chains:
            _row(m, floors, occ, road, houses, rng)
    used, art, taken, uses = {}, np.zeros((H, W), bool), [], []

    def put(vid, x, y):
        v = house_of(vid)[1]
        x += v["base"][0]
        art[box(v, x, y)] |= v["im"][..., 3] > 0
        taken.append((vid, x, y))
    for vid, x in big.items():
        put(vid, x, front_y - 2)
        uses.append({"th_rei": "hall", "th_catedral": "church"}[vid])
    for vid, x, y in houses:
        put(vid, x, y)
        uses.append("house")
    for p, kinds in WARDS.values():
        px, py = at(p)
        for k in kinds:
            i = min((i for i, u in enumerate(uses) if u == "house" and house_of(taken[i][0])[1].get("placa")),
                    key=lambda i: (taken[i][1] - px) ** 2 + (taken[i][2] - py) ** 2)
            uses[i] = k
    # feira: barracas em fila na linha de cima dela, com calçada livre na frente e atrás
    stalls = []
    for i, (k, x, y) in enumerate(stall_spots()):
        x -= S.STALL_W // 2
        im = np.array(S.stall(k, S.TONES[i % len(S.TONES)]))
        art[y - len(im):y, x:x + S.STALL_W] |= im[..., 3] > 0
        used["stall_" + k] = im
        stalls.append(("stall_" + k, k, x + S.STALL_W // 2, y))
    lamps = _lamps(road, art | wa | ~inside)
    garden = _garden(road, art, lamps, near, inside, core)
    # sombra só na grama: nunca em cima de rua, casa, barraca ou poste
    sombra = muro["sombra"] & ~np.kron(road, np.ones((T, T), bool)) & ~art
    for x, y in lamps:
        sombra[y - LAMP[1]:y + 2, x - LAMP[0] // 2:x + LAMP[0] // 2] = False
    return dict(muro=dict(muro, sombra=sombra), portas=muro["portas"], solid=solid, corpo=corpo, passage=pas, road=road, houses=taken, uses=uses, used=used, stalls=stalls,
                garden=garden, lamps=lamps, plaza=PC, gates=layout_gates(), inside=inside, core=core, art=art, wa=wa)


# verde: árvores só no jardim do rei, arbustos em todo gramado. (desenho, folha, largura, altura acima do pé), primeiro as
# árvores e depois os arbustos nas sobras; passo de cada grade em tiles
GREENS = (((7, 5), (("green_tree4", "tree", 72, 96), ("dark_tree4", "tree", 72, 96), ("green_tree3", "tree", 84, 107), ("green_pine1", "tree", 34, 52))),
          ((3, 3), (("bush_green2", "fm", 54, 45), ("bush_green1", "fm", 30, 35), ("bush_yellow1", "fm", 30, 35), ("bush_green0", "fm", 32, 30),
                    ("bush_red2", "fm", 54, 45), ("bush_olive0", "fm", 32, 30))))


def _garden(road, art, lamps, near, inside, core):
    """Árvores e arbustos do pack no gramado, em fileiras desencontradas:
    em cada ponto a primeira planta da vez que couber sem tocar casa, rua, poste,
    muro nem outra planta."""
    busy = art | np.kron(road, np.ones((T, T), bool))
    for x, y in lamps:
        busy[y - 56:y + 1, x - 8:x + 8] = True
    out = []
    for ((dx, dy), plants), reg in zip(GREENS, (core, inside)):
        foot = near | ~reg
        ys, xs = np.nonzero(reg)
        for r, y in enumerate(range(ys.min() // T * T + 3 * T - 1, ys.max(), dy * T)):
            for c, x in enumerate(range(xs.min() // T * T + 8 + (r % 2) * dx * T // 2, xs.max(), dx * T)):
                for i in range(len(plants)):
                    v, sheet, w, h = plants[(r * 2 + c + i) % len(plants)]
                    s = (slice(y - h, y + 1), slice(x - w // 2, x + w // 2))
                    if not busy[s].any() and not foot[y - T:y + 1, s[1]].any():
                        out.append((v, sheet, x, y))
                        busy[s] = True
                        break
    return out


def box(v, x, y):
    """fatias (y, x) do desenho com a base em (x, y)"""
    h, w = v["im"].shape[:2]
    return slice(y - v["base"][1], y - v["base"][1] + h), slice(x - v["base"][0], x - v["base"][0] + w)


def _row(street, kinds, occ, road, houses, rng):
    """Casas em cima de uma rua, da esquerda para a direita. A base fica 2 px
    acima do ponto mais alto da rua embaixo da casa; dali até a rua, calçamento.
    Modelo e tom nunca repetem os da casa ao lado."""
    has = street.any(0)
    top = street.argmax(0)
    plans = lots()
    widths = sorted({w for w, _, _ in plans})
    odds = 1 / np.array(widths) / (1 / np.array(widths)).sum()        # a estreita sai mais
    x, run, last = 0, 0, ("", "")
    while x < W:
        got = None
        # sorteia largura, andares e modelo e fica com o primeiro que couber
        ws = rng.choice(widths, len(widths), False, odds)
        for n, w in ((int(n), int(w)) for n in rng.permutation(kinds) for w in ws):
            c0, c1 = x // T, (x + w - 1) // T + 1
            if c1 > len(top) or not has[c0:c1].all():
                continue
            r = int(top[c0:c1].min())
            y = r * T - 2
            busy = np.flatnonzero(occ[max(0, y - 400):y, x:x + w].any(1))
            room = min(y, 400) - (busy[-1] + 1 if len(busy) else 0)
            cols = [c for c in range(c0, c1) if min(x + w, c * T + T) - max(x, c * T) >= T // 2]
            if any(occ[r * T:top[c] * T, c * T:c * T + T].any() for c in cols):
                continue
            fit = [(model, tone, vid) for (lw, ln, _), models in sorted(plans.items()) if (lw, ln) == (w, n)
                   for model, tones in sorted(models.items()) if model != last[0]
                   for tone, vid in sorted(tones.items()) if tone != last[1] and variants(HOUSES)[vid]["base"][1] <= room]
            if fit:
                got = fit[int(rng.integers(len(fit)))], w, y, r, cols
                break
        if not got:
            x, run = x + 8, 0
            continue
        (model, tone, vid), w, y, r, cols = got
        v = variants(HOUSES)[vid]
        houses.append((vid, x + (w - v["width"]) // 2, y))
        occ[y - v["base"][1]:y + 2, x:x + w] = True
        for c in cols:
            road[r:top[c], c] = True
            occ[r * T:top[c] * T, c * T:c * T + T] = True
        last = model, tone
        x, run = x + w, run + w
        if run >= GAP_EACH:
            x, run = x + GAP, 0


def _lamps(road, busy):
    """Postes: o sprite inteiro só sobre grama, com o pé encostado numa rua
    (em cima dela ou do lado), a LAMP_GAP um do outro."""
    lw, lh = LAMP
    full = busy | np.kron(road, np.ones((T, T), bool))
    acc = np.pad(full.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    side = binary_dilation(road, np.ones((3, 3), bool)) & ~road
    out = []
    for ty, tx in zip(*np.nonzero(side)):
        y = ty * T + T - 1                     # pé do poste (base do sprite)
        y0, y1 = y - 56, y + 1
        if y0 < 0:
            continue
        xs = [x for x in range(tx * T, tx * T + T) if 8 <= x < W - 8
              and acc[y1, x + 8] - acc[y0, x + 8] - acc[y1, x - 8] + acc[y0, x - 8] == 0]
        if xs and all((xs[0] - a) ** 2 + (y - b) ** 2 >= LAMP_GAP ** 2 for a, b in out):
            out.append((xs[len(xs) // 2], y))
    return out


def stall_spots():
    """barracas da feira: [(tipo, x do meio, y do pé)] em px da planta"""
    fy, fx = _rect(FAIR)
    xs = _spread(fx.start, fx.stop, S.STALL_W, len(STALLS))
    return [(k, x // T * T + S.STALL_W // 2, fy.start + 6 * T - 1) for k, x in zip(STALLS, xs)]


def layout_gates():
    """pontos logo fora dos portões externos (px da planta); o primeiro é o da estrada"""
    return [(at(g)[0], at(g)[1] + C.FOOT + 24) for g in GATES_OUT]


def _fatias(linha, x0, y0, x1, sw=16):
    """Fatias de até `sw` px de uma peça, cada uma no y-sort pelo próprio pé (muro diagonal: o pé
    desce coluna a coluna). Uma fatia não junta pés que diferem mais que o corpo de quem anda,
    senão a ponta funda cobre quem está na frente da rasa. linha = {x: y do pé}; devolve
    [(x, largura, y do pé)]."""
    passo, degrau, out = pegada.PASSO, pegada.CORPO[1], []
    for x in range(x0, x1, passo):
        pes = [linha[c] for c in range(x, min(x1, x + passo)) if c in linha]
        if not pes:
            continue
        hi = max(pes)
        lo, w = min(p for p in pes if hi - p <= degrau), min(passo, x1 - x)      # a ponta mais funda: quem encosta nela fica na frente
        if out and out[-1][0] + out[-1][1] == x and out[-1][1] + w <= sw and max(hi, out[-1][3]) - min(lo, out[-1][2]) <= degrau:
            a, larg, l0, h0 = out.pop()
            x_, w, lo, hi = a, larg + w, min(lo, l0), max(hi, h0)
        else:
            x_ = x
        out.append((x_, w, lo, hi))
    return [f[:3] for f in out]


def _pecas(m):
    """[(id, recorte, x, y, linha)] da muralha: cada px do desenho é de uma peça só, com o pé
    da planta; a sombra no chão são peças à parte, embaixo de quem pisa nelas."""
    from scipy.ndimage import find_objects
    out = []
    for i, r in enumerate(find_objects(m["dona"]), 1):
        if r is None:
            continue
        im = np.where((m["dona"][r] == i)[..., None], m["rgba"][r], 0)
        out.append(("wall_%02d" % len(out), im, r[1].start, r[0].start, m["linha"][i]))
    lado, n = C.CHAO_CUT, 0
    for y, x in np.argwhere(np.add.reduceat(np.add.reduceat(m["sombra"].astype(int), range(0, H, lado), 0), range(0, W, lado), 1)).tolist():
        s = m["sombra"][y * lado:(y + 1) * lado, x * lado:(x + 1) * lado]
        ys, xs = np.nonzero(s)
        y0, x0 = int(ys.min()), int(xs.min())
        s = s[y0:ys.max() + 1, x0:xs.max() + 1]
        im = np.zeros(s.shape + (4,), np.uint8)
        im[s] = C.CHAO_S
        X, Y = x * lado + x0, y * lado + y0
        out.append(("sombra_%02d" % n, im, X, Y, {X + c: Y + int(s[:, c].argmax()) - 1 for c in np.flatnonzero(s.any(0)).tolist()}))
        n += 1
    return out


def write_sheet(L):
    """images/pack/tharion.png/json: peças da muralha, sombras dela e barracas.
    Devolve [(variante, base na planta)]."""
    items, walls = [], []
    for vid, im, x, y, linha in _pecas(L["muro"]):
        h, w = im.shape[:2]
        base = x + w // 2, max(linha.values())
        parts = [(sx - x, sw, sx - base[0], y - base[1], [sx + sw // 2 - base[0], pe - base[1]]) for sx, sw, pe in _fatias(linha, x, y, x + w)]
        items.append((dict(id=vid, foot=[0, 0], door=[0, 0]), Image.fromarray(im), (base[0] - x, base[1] - y), parts))
        walls.append((vid, (int(base[0]), int(base[1]))))
    for vid, a in L["used"].items():
        h, w = a.shape[:2]
        items.append((dict(id=vid, foot=[w, T], door=[0, 0]), Image.fromarray(a), (w // 2, h), None))
    SW = 4096
    x = y = rowh = 0
    pos = {}
    for v, im, _, _ in sorted(items, key=lambda it: -it[1].size[1]):
        w, h = im.size
        if x + w > SW:
            x, y, rowh = 0, y + rowh + 2, 0
        pos[v["id"]] = (x, y)
        x += w + 2
        rowh = max(rowh, h)
    out = Image.new("RGBA", (SW, y + rowh))
    meta = {"res": 1, "sheet": SHEET + ".png", "variants": []}
    for v, im, base, parts in items:
        px, py = pos[v["id"]]
        out.paste(im, (px, py))
        v.update(width=im.size[0], rect=[px, py, im.size[0], im.size[1]], base=[int(base[0]), int(base[1])])
        if parts:
            v["parts"] = [{"rect": [px + sx, py, sw, im.size[1]], "origin": [ox, oy], "sort": srt}
                          for sx, sw, ox, oy, srt in parts]
        meta["variants"].append(v)
    out.save(os.path.join(PACK, SHEET + ".png"))
    json.dump(meta, open(os.path.join(PACK, SHEET + ".json"), "w"), indent=1)
    return walls


# ─── conferência ──────────────────────────────────────────────────────────────
def check(L):
    """Imprime os números da planta."""
    muro = L["muro"]["dona"] > 0
    road_px = np.kron(L["road"], np.ones((T, T), bool))
    cnt = np.zeros((H, W), np.uint8)
    n = {}
    front = 0
    on_road = on_wall = 0
    signs = 0
    for (vid, bx, by), use in zip(L["houses"], L["uses"]):
        v = house_of(vid)[1]
        a, s = v["im"][..., 3] > 0, box(v, bx, by)
        cnt[s] += 1                            # retângulo inteiro
        on_road += int((a & road_px[s]).sum())
        on_wall += int((a & (muro[s] | ~L["inside"][s])).sum())
        k = "centro" if vid in variants(CENTER_HOUSES) else "%s andar(es)" % vid.split("_")[2]
        n[k] = n.get(k, 0) + 1
        signs += use in S.KINDS and not v.get("placa")
        if k == "centro":
            continue
        for x in range(s[1].start + 16, s[1].stop - 16):
            r = np.flatnonzero(road_px[by:by + 200, x])
            front = max(front, int(r[0]) if len(r) else 999)
    lamp_bad = 0
    for x, y in L["lamps"]:
        s = (slice(y - 56, y + 1), slice(x - 8, x + 8))
        lamp_bad += bool((road_px[s] | L["art"][s] | L["wa"][s]).any())
    # maior área vazia: maior quadrado sem rua, casa nem muro dentro da cidade
    free = _tiles(L["inside"] & ~L["core"] & ~road_px & ~(cnt > 0) & ~L["wa"])
    best = np.zeros(free.shape, int)
    for y in range(1, free.shape[0]):
        for x in range(1, free.shape[1]):
            if free[y, x]:
                best[y, x] = 1 + min(best[y - 1, x], best[y, x - 1], best[y - 1, x - 1])
    # e a maior área contínua em que cabe um quadrado de 5x5 (faixa comprida conta)
    lab, k = label(binary_opening(free, np.ones((5, 5))))
    open_area = max((int((lab == i).sum()) for i in range(1, k + 1)), default=0)
    yb, xb = np.unravel_index(best.argmax(), best.shape)
    # colisão: praça, cidade e lá fora são três lugares separados com as
    # passagens fechadas, e um só com elas abertas
    spots = [PC, at((AXIS, 52)), (8, 8)]
    lab = [label(~L["solid"] & ~m)[0] for m in (L["passage"], np.zeros_like(L["passage"]))]
    closed, opened = ([int(x[q[1] // T, q[0] // T]) for q in spots] for x in lab)
    # rua: 5 tiles de largura em toda a rede (na diagonal, contando a escadinha dos tiles, um círculo de 66 px passa por ela inteira)
    wide = distance_transform_edt(road_px) >= 33
    _, k = label(L["road"])
    lw, kw = label(wide)
    if kw > 1:
        print("trechos de rua soltos em", [tuple(int(v) for v in np.array(np.nonzero(lw == i)).mean(1)[::-1] // T - (OX, OY)) for i in range(1, kw + 1)])
    total = len(L["houses"])
    print("casas: %d %s  sobrados %d%%  desenhos diferentes %d" % (
        total, dict(sorted(n.items())), 100 * (n.get("1 andar(es)", 0) + n.get("2 andar(es)", 0)) // max(1, total), len({h[0] for h in L["houses"]})))
    shops = [u for u in L["uses"] if u in S.KINDS]
    print("moradias: %d  lojas: %d (%d tipos)  barracas: %d  jardim: %d plantas" % (
        L["uses"].count("house"), len(shops), len(set(shops)), len(L["stalls"]), len(L["garden"])))
    print("lojas sem lugar para placa: %d" % signs)
    print("sobreposição: casa/casa %d px  casa/rua %d px  casa/muro %d px" % (int((cnt > 1).sum()), on_road, on_wall))
    print("frente -> rua: no máximo %d px" % front)
    print("postes: %d  cobrindo algo: %d" % (len(L["lamps"]), lamp_bad))
    print("maior vazio: %dx%d tiles em %s, área contínua de %d tiles; grama dentro dos muros %d%%" % (
        best.max(), best.max(), (int(xb), int(yb)), open_area, 100 * free.sum() // _tiles(L["inside"] & ~L["wa"]).sum()))
    print("ruas ligadas: %s, com 5 tiles de ponta a ponta: %s" % (k == 1, kw == 1))
    print("muralha: passagens fechadas não vaza: %s; abertas atravessa: %s" % (len(set(closed)) == 3, len(set(opened)) == 1))


def draw(L, path, scale=3):
    im = Image.new("RGBA", (W, H), (88, 120, 64, 255))
    a = np.array(im)
    a[np.kron(L["road"], np.ones((T, T), bool))] = (214, 196, 140, 255)
    im = Image.fromarray(a)
    lamp = next(v for v in TS.build_base()[2]["variants"] if v["id"] == "lamp_post")["rect"]
    post = Image.open(os.path.join(PACK, "houses.png")).convert("RGBA").crop((lamp[0], lamp[1], lamp[0] + 16, lamp[1] + 58))
    for (vid, bx, by), u in zip(L["houses"], L["uses"]):
        v = house_of(vid)[1]
        im.alpha_composite(Image.fromarray(v["im"]), (bx - v["base"][0], by - v["base"][1]))
        if u in S.KINDS:
            name, x, y = sign_at(v, u)
            p = variants(SIGNS)[name]
            im.alpha_composite(Image.fromarray(p["im"]), (bx + x - p["base"][0], by + y - p["base"][1]))
    for vid, _, x, y in L["stalls"]:
        h = Image.fromarray(L["used"][vid])
        im.alpha_composite(h, (x - h.width // 2, y - h.height))
    for v, sheet, x, y in sorted(L["garden"], key=lambda g: g[3]):
        meta = json.load(open(os.path.join(PACK, {"tree": "trees", "fm": "fm"}[sheet] + ".json")))["variants"]
        m = meta[v] if isinstance(meta, dict) else next(k for k in meta if k["id"] == v)
        rx, ry, rw, rh = m["rect"]
        g = Image.open(os.path.join(PACK, {"tree": "trees", "fm": "fm"}[sheet] + ".png")).convert("RGBA").crop((rx, ry, rx + rw, ry + rh))
        im.alpha_composite(g, (x - m["base"][0], y - m["base"][1]))
    im.alpha_composite(Image.fromarray(L["muro"]["rgba"]))
    for x, y in L["lamps"]:
        im.alpha_composite(post, (x - 8, y - 56))
    im = im.convert("RGB")
    im.save(path.replace(".png", "_1x.png"))
    im.resize((W // scale, H // scale), Image.BOX).save(path)


if __name__ == "__main__":
    L = layout()
    check(L)
    if sys.argv[1:]:
        draw(L, sys.argv[1])
