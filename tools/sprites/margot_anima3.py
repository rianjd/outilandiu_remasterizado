"""Margot, segunda leva de animação: .venv/bin/python -B tools/sprites/margot_anima3.py [pasta previas/amanda]
Grava images/sprites/margot_triste, margot_corrente, margot_sopra, margot_decola e margot_voa; com a pasta, também margot_anima3.gif e
margot_anima3_quadros.png (margot_anima3_previa.py). Os quadros são as poses de margot_poses2.py com os números entre uma e outra:
chao(q) = de pé e agachada, ar(q) = voando. Medidas em pixel da prova 4, como lá."""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import margot_tracos as T, margot_poses2 as M
from margot_anima import SPR, ar as folego, balanco, chaves, gesto, macio, sobe
from margot_tracos import curva, gira, liso
E, OY = M.E, M.OY; M.MARGEM = (100, 200, 130, 230)      # a asa embaixo passa da margem das poses
AR = np.array
mist = lambda a, b, u: AR(a, float) + (AR(b, float) - AR(a, float)) * u
estica = lambda v, n=13: np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(v)), v)


def rumo_parado(eixo, n=13):         # os rumos da linha como está no desenho aprovado (a mesma conta de rumos())
    c = curva([(x, y, 1) for x, y, *_ in eixo], False, 24); u = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; k = np.linspace(0, u[-1], n)
    d = np.stack([np.interp(np.clip(k + v, 0, u[-1]), u, c[:, i]) for v in (4, -4) for i in (0, 1)], 1); return np.degrees(np.unwrap(np.arctan2(d[:, 1] - d[:, 3], d[:, 0] - d[:, 2])))


CAUDA0, PESC0 = rumo_parado(M.CAUDA), rumo_parado(M.PESCOCO); N0 = M.N0[:2]; ASA0 = (35.9, 104.4, -31.8, -48.6)

# ---- pernas: os mesmos cantos em três posições: de pé, agachada, no ar. (x, y, curva); a pata vai presa no tornozelo
def cantos(curvas, *listas): return [[(x, y, 1) if c == "c" else (x, y) for (x, y), c in zip(l, curvas)] for l in listas]
PERNAS = {
    "tras_longe": (cantos("qcccqqcccq", [(127, 181), (130, 201), (138, 216), (146, 226), (145.5, 240), (162, 240), (166, 227), (164, 216), (167, 201), (176, 181)], [(150, 196), (142, 206), (138, 214), (142, 226), (146, 242), (163, 242), (172, 226), (174, 218), (177, 207), (180, 196)],
        [(152, 180), (144, 196), (148, 210), (165, 225), (178, 236), (177, 217), (182, 210), (188, 204), (214, 176), (190, 160)]), (126, 249, 146, 163, 12), (154.5, 223), (177, 226), -96),
    "frente_longe": (cantos("qcccqqccqq", [(46.6, 156), (44, 181), (38, 201), (29, 217), (26, 232), (44, 232), (50, 221), (63, 207), (81, 196), (81, 156)], [(50, 176), (46, 200), (40, 214), (28, 224), (26, 234), (45, 234), (58, 222), (78, 208), (90, 196), (90, 176)],
        [(84, 166), (92, 184), (78, 187), (62, 188), (46, 189.6), (35, 204.4), (66, 207), (104, 204), (122, 196), (126, 172)]), (4, 249, 27, 45, 13.5), (36, 223), (40, 197), -46),
    "tras": (cantos("cccccccqqcccccc", [(190, 142), (175, 154), (166, 173), (166, 192), (176, 207), (194, 217), (206, 226), (206, 238), (226, 238), (231, 226), (228, 213), (218, 198), (214, 178), (211, 158), (203, 146)],
        [(196, 168), (172, 178), (152, 196), (146, 214), (156, 228), (184, 232), (204, 236), (206, 242), (226, 242), (234, 228), (224, 216), (225, 205), (226, 196), (216, 176), (206, 171)],
        [(206, 147), (184, 155), (168, 173), (158, 192), (160, 206), (172, 217), (192, 230), (213.6, 241.4), (211, 222.4), (203, 211), (204, 200), (216, 184), (230, 168), (223, 152), (214, 147)]), (182, 256, 206, 226, 13.5), (216, 230), (212, 232), -100),
    "frente": (cantos("ccccccqqccqcccc", [(106, 137), (90, 148), (84, 167), (89, 187), (98.5, 203), (100, 221), (96, 238), (116, 238), (120, 222), (130, 205), (139, 187), (136, 180), (133, 173), (133, 155), (123, 139.6)],
        [(108, 164), (92, 174), (84, 192), (92, 208), (108, 220), (100, 230), (97, 240), (117, 240), (128, 230), (142, 218), (144, 208), (139, 200), (134, 194), (134, 178), (124, 166)],
        [(116, 134), (101, 145), (95, 162), (106, 180), (126, 200), (112, 210), (99, 217.6), (90, 234.4), (120, 231), (146, 220), (156, 209), (156, 198), (145, 180), (141, 160), (134, 142)]), (71, 256, 97.6, 117, 13.5), (107, 230), (94, 226), -52)}
TINTA = {"tras": [(3, [[(172, 163), (181, 148), (194, 142), (199, 150), (187, 160), (178.5, 171)], [(150, 202), (166, 182), (190, 170), (200, 176), (176, 188), (162, 208)], [(166, 180), (182, 156), (200, 146), (206, 152), (188, 164), (176, 186)]]),
                  (1, [[(221, 146), (206.6, 156), (205.7, 181), (199, 194), (170, 196), (176, 207), (210, 211), (218, 239.5), (240, 239.5), (235, 206)], [(222, 172), (208, 192), (206, 210), (190, 220), (160, 218), (158, 230), (206, 240), (216, 244), (240, 240), (236, 200)], [(234, 150), (216, 164), (206, 190), (196, 206), (172, 206), (170, 212), (170, 218), (212, 246), (240, 230), (240, 190)]])],
         "frente": [(3, [[(86, 163), (93, 147), (106, 135.5), (120, 139), (113, 151), (99, 156), (92, 168)], [(86, 192), (94, 174), (108, 164), (120, 168), (106, 180), (101, 187), (96, 198)], [(94, 166), (102, 146), (116, 136), (126, 140), (112, 152), (108, 162), (104, 172)]]),
                    (1, [[(136, 141), (127, 156), (127, 176), (121, 196), (112, 216), (110, 239), (127, 239), (145, 201), (145, 151)], [(138, 168), (126, 184), (126, 200), (126, 214), (114, 226), (112, 244), (150, 240), (152, 204), (150, 180)], [(146, 140), (130, 160), (130, 186), (130, 206), (116, 222), (96, 228), (94, 242), (150, 236), (160, 190)]])]}
MEIA_LUA = {"tras": [[(185, 176), (196.6, 171), (191, 186)], [(186, 192), (194, 208), (176, 206)], [(192, 176), (204, 164), (182, 190)]], "frente": [[(102.6, 171), (114, 166), (109.4, 181)], [(106, 194), (110, 198), (116, 202)], [(114, 172), (118, 181), (122, 190)]]}


def perna(t, k, b=0, v=0, c0=0, balanca=0, recua=0):
    """k = qual; b = 0 de pé, 1 agachada (menos que 0 = esticada); v = 0 no chão a 1 recolhida no ar; balanca = graus em volta do quadril."""
    longe = k.endswith("longe"); tom = 2 - longe; (P0, P1, P2), pata, torno, no_ar, graus = PERNAS[k]
    m = lambda a, p, q: [(*(mist(mist(x[:2], y[:2], b), AR(z[:2]) + (0, c0), v)), *x[2:]) for x, y, z in zip(a, p, q)]
    if k == "frente_longe" and recua: P0 = [(P0[0][0] + 26 * recua, P0[0][1] + 6 * recua), (P0[1][0] + 5 * recua, P0[1][1], 1), *P0[2:]]      # o peito foi para a frente: o ombro de longe se esconde
    pt = m(P0, P1, P2); eixo = M.jogo([tuple(AR(pt[0][:2]) * .5 + AR(pt[-1][:2]) * .5)])[0]; R = gira(eixo, eixo, balanca) if balanca else None; t.campo = R; sx, sy, t.sx, t.sy = t.sx, t.sy, 1, 1
    t.parte("perna_" + k, "preto", tom, pt, px=True, cai=None if longe else (5, 3), livre=("asa_braco",) if k == "frente" else ()); tip, y, a0, a1, sp = pata
    if v:
        de = M.jogo([(216, 230)])[0]; onde = mist(torno, AR(no_ar) + (0, c0), v); g = gira(de, M.jogo([tuple(onde)])[0], graus * v, 1 - .08 * v); t.campo = (lambda x, y: R(*g(x, y))) if R else g; pt_ = (182, 256, 206, 226, 13.5)
        t.pata_lado(k, *pt_[:4], tom)
    else: t.campo = None; t.pata_lado(k, tip, y, a0, a1, tom, sp=sp)
    t.campo = R
    for tm, l in TINTA.get(k, ()): z = m(*l); meio = lambda q: np.mean([w[:2] for w in q], 0); t.segue = tuple((meio(z) - (meio(l[2]) + (0, c0) if v else meio(l[0]))) * E); t.mancha("perna_" + k, tm, z, px=True); t.segue = None
    if k in MEIA_LUA: t.escamas("perna_" + k, m(*MEIA_LUA[k]))
    t.campo = None; t.sx, t.sy = sx, sy


def tapa(t, menos=40):               # fresta entre duas partes que se abre no movimento: copia o vizinho
    l, k = T.nd.label(t.P == 0); n = T.nd.sum(t.P == 0, l, range(k + 1)); m = (l > 0) & (n[l] < menos); i = tuple(T.nd.distance_transform_edt(t.P == 0, return_distances=False, return_indices=True)); t.P, t.M, t.T = [np.where(m, v[i], v) for v in (t.P, t.M, t.T)]


def sem_lasca(t):                    # ponta solta da asa de longe no recorte da asa de perto: só fica o que se liga à beira ou ao braço dela
    l, k = T.nd.label(t.id("asa_membrana_longe", "asa_borda_longe", "asa_dedo_longe", "asa_braco_longe", "asa_pulso_longe"), np.ones((3, 3))); r = range(k + 1); n = T.nd.sum(l > 0, l, r); p = T.nd.sum(t.id("asa_borda_longe", "asa_braco_longe"), l, r); m = (l > 0) & ((p[l] < 12) & (n[l] < 900) | (n[l] < 60)); t.P[m] = t.M[m] = t.T[m] = 0


def chao(q):
    """De pé: b (agacha), pesc e cauda (rumos), cab (graus), boca, olho, cheio (px que o peito cresce), perto e longe (graus das quatro varas da asa), S, SL (ombros),
    N, NL, B, BL (onde a pele da asa prende no corpo), treme (px)."""
    if q.get("parada"): t = T.tela_lado(M.MARGEM); t = lado_igual(t); return M.limpa(t)
    t = M.tela(); t.segue = (0, 0); b = q["b"]; D = 30 * b; baixo = lambda x, y: (x, y + D * E); desce = lambda p: (p[0], p[1] + D); g = M.rumos(M.PESCOCO, q["pesc"]); ch = q["cheio"]
    def peito(x, y): x = x - ch * float(liso(y, 85, 125) * (1 - liso(y, 142, 178)) * (1 - liso(x, 34, 78))); return baixo(*g(x, y))
    M.asa(t, {**M.rosa(desce(q["SL"]), *q["longe"]), "N": desce(q["NL"]), "B": desce(q["BL"]), "justa": q.get("justa", 0)}, 1); perna(t, "tras_longe", b); perna(t, "frente_longe", b, recua=q.get("recua", 0))
    t.segue = (0, 0); M.cauda(t, list(q["cauda"]), 0, D * E); t.campo = baixo; T.lado_tronco(t); t.campo = None; T.lado_peito(t, peito); perna(t, "tras", b); t.segue = (0, D * E)
    M.asa(t, {**M.rosa(desce(q["S"]), *q["perto"]), "N": desce(q["N"]), "B": desce(q["B"]), "arco": q.get("arco", 1), "justa": q.get("justa", 0)}); perna(t, "frente", b); t.segue = (0, 0)
    sem_lasca(t); M.cabeca(t, peito, q["cab"], boca=q["boca"] if q["boca"] > 1 else 0, olho=q.get("olho", 1), corta=q["cab"] > 24, garg=float(np.clip(max((q["cab"] - 8) / 1.5, b * 5, q.get("recua", 0)), 0, 1)))
    if q["b"]: tapa(t)
    if q.get("treme"): t.ondula(lambda x, y: q["treme"] * (1. - liso(y, 95, 150)))
    return M.limpa(t)


def lado_igual(t):                   # a pose aprovada, sem tirar nem pôr, na tela com margem
    T.lado_longe(t); T.lado_cauda(t); T.lado_tronco(t); T.lado_peito(t); T.lado_perna_tras(t); T.lado_asa(t); T.lado_perna_frente(t); t.campo = gira((62, 53), (52, 59), 8, .8); T.cabeca_lado(t, 1, .72, 1.3); t.campo = None; return t


VOO_PESC, VOO_CAUDA, C0 = AR([186, 196, 212, 222, 218, 204, 188, 176.]), estica([4, 8, 8, 4, -2, -8, -12, -12, -6, 4, 12]), -2


VOO_LINHA = ([(212, 170 + C0), (180, 167 + C0), (146, 165 + C0), (112, 166 + C0)], [29, 30, 30, 31, 31, 28, 24, 20, 17, 16], [22, 26, 34, 42, 43, 36, 27, 21, 17, 15])
CHAO_LINHA = [(212, 166), (180, 164), (146, 166), (101.7, 176)]; _KS = np.linspace(0, 1, 90); VOO_BORDA = np.interp(_KS, [0, .2, .45, .7, 1], [-.62, -.55, -.3, -.12, -.05])


def linha_corpo(m, b, pesc):         # linha do meio, do quadril à nuca: m = 0 de pé (b = agachada) a 1 no voo; o pescoço tem sempre 152
    a = [mist(AR(p) + (0, 30 * b), q, m) for p, q in zip(CHAO_LINHA, VOO_LINHA[0])]; r = np.radians(np.interp(np.linspace(0, 1, 60), np.linspace(0, 1, len(pesc)), pesc)); ne = a[-1] + np.cumsum(np.stack([np.cos(r), np.sin(r)], 1), 0) * 152 / 60
    return [tuple(p) for p in a] + [tuple(p) for p in ne[7::8]], ne[-1]


def eixo_corpo(t, linha, m):         # pontos e normais; perto da pose de pé as normais abrem em leque no peito, para a curva dele sair redonda
    c, n, *_ = M.fita(t, "", linha, [1, 1], [1, 1])
    if m < 1: a = T.nd.gaussian_filter1d(np.unwrap(np.arctan2(n[:, 1], n[:, 0])), 8 * (1 - m) + 1e-3, mode="nearest"); n = np.stack([np.cos(a), np.sin(a)], 1)
    return c, n


_medida = {}
def medida_chao():
    """O corpo de pé (agachada), medido em volta da linha do meio: grossura para cima e para baixo, até onde vai a faixa clara e onde a cabeça se prende."""
    if _medida: return _medida
    q = AGACHA; t = M.tela(); D = 30.; g = M.rumos(M.PESCOCO, q["pesc"]); baixo = lambda x, y: (x, y + D * E); peito = lambda x, y: baixo(*g(x, y)); t.campo = baixo; T.lado_tronco(t); t.campo = None; T.lado_peito(t, peito)
    guarda, T.cabeca_lado = T.cabeca_lado, lambda *a, **k: None; M.cabeca(t, peito, q["cab"]); T.cabeca_lado = guarda
    z = t.id("tronco", "pescoco"); claro = z & (t.M == T.MAT.index("ventre")); linha, nuca = linha_corpo(0, 1, q["pesc"] + 360); c, n = eixo_corpo(t, linha, 0)
    def em(mk, p): x, y = int(p[0] * E + M.MARGEM[0]), int((p[1] + OY) * E + M.MARGEM[1]); return mk[y, x]
    def raio(i, lado):
        w = 0
        for a in np.arange(0, 74, .5):
            if em(z, c[i] + n[i] * a * lado): w = a
            elif a - w > 3: break
        return w
    cm, bx = [AR([raio(i, l) for i in range(90)]) for l in (1, -1)]; bd = []
    for i in range(90):
        a = [v for v in np.arange(-1, 1, .03) if em(claro, c[i] + n[i] * (bx[i] if v < 0 else cm[i]) * v)]; bd.append(max(a) if a else -1.)
    lisa = lambda v, s=1.2: T.nd.gaussian_filter1d(v, s, mode="nearest"); topo = 84; cm[topo:], bx[topo:] = np.minimum(cm[topo:], 18), np.minimum(bx[topo:], 18)
    _medida.update(cm=lisa(cm), bx=lisa(bx), borda=lisa(AR(bd)), prende=AR(peito(*M.NUCA)) / E - (0, OY) - nuca); return _medida


def corpo(t, m, b, pesc):
    """corpo_voo() com a grossura, a faixa clara e a inclinação a caminho entre a pose de pé (m = 0) e a de voo (m = 1). Volta onde a cabeça se prende."""
    G = medida_chao(); linha, nuca = linha_corpo(m, b, pesc); c, n = eixo_corpo(t, linha, m); e = lambda w: np.interp(_KS, np.linspace(0, 1, len(w)), w)
    cm, bx, bd = mist(G["cm"], e(VOO_LINHA[1]), m)[:, None], mist(G["bx"], e(VOO_LINHA[2]), m)[:, None], mist(G["borda"], VOO_BORDA, m); p = lambda k, a: tuple((c + n * np.where(a > 0, cm, bx) * a)[int(np.clip(k, 0, 1) * 89)]); f = lambda a, b: a + (b - a) * m
    ref = linha_corpo(1, 0, VOO_PESC)[0]; c1 = M.fita(t, "", ref, [1, 1], [1, 1])[0]; preso = lambda k: setattr(t, "segue", tuple((c[int(k * 89)] - c1[int(k * 89)]) * E))
    t.crista("crista_pescoco", [(*p(k, 1), 1) for k in np.linspace(.98, f(.56, .5), 12)], 7, f(13, 12), 11)
    z = t.parte("tronco", "preto", 2, [tuple(q) for q in np.vstack([c + n * cm, (c - n * bx)[::-1]])], px=True, cai=(3, 5), livre=("perna_frente_longe", "perna_tras_longe", "cauda", "crista_cauda", "crista_pescoco"))
    t.plano(z, 2, [p(k, v) for k, v in zip(_KS, bd)] + [p(k, -1.4) for k in _KS[::-1]], "ventre", px=True); vt = z & (t.M == T.MAT.index("ventre"))
    def mancha(tom, k0, k1, a0, a1, em="preto"): preso((k0 + k1) / 2); w = np.linspace(k0, k1, 9); t.mancha("tronco", tom, [p(k, float(v)) for k, v in zip(w, np.linspace(*a0, 9))] + [p(k, float(v)) for k, v in zip(w[::-1], np.linspace(*a1, 9))], em, px=True)
    mancha(3, .46, f(.68, .8), (f(-.42, -.3),) * 2, (f(-1.3, -.74),) * 2, "ventre"); mancha(1, f(.93, .86), 1, (-.02, -.02), (-1.4, -1.4), "ventre"); mancha(1, .02, f(.46, .5), (f(-.4, -.86),) * 2, (-1.4, -1.4), "ventre")
    mancha(1, 0, .42, (-.1, .03), (-1, -1)); mancha(1, .8, 1, (.2, .2), (1.4, 1.4)); t.segue = (0, 0)
    t.faixas(vt, [(p(k, float(np.interp(k, _KS, bd))), p(k - .012, -.7), p(k + .004, -1)) for k in np.linspace(.1, .9, 15)]); t.escamas("tronco", [p(k, a) for k, a in ((.3, .5), (.37, .1), (.42, .55), (.62, .45), (.7, .3), (.55, .2))])
    return nuca + mist(G["prende"], (13, 1), m)


def ar(q):
    """No ar: v (0 = patas ainda esticadas, 1 = recolhidas), m (0 = corpo de pé, 1 = de voo), perto, longe, arco, S, SL, N, B, pesc, cauda, cab, perna (graus que as patas balançam), sobe (px inteiros)."""
    t = T.Tela(385, 269, 1, 1, (0, OY, 46, 0), M.MARGEM); t.segue = (0, 0); v, m, b = q.get("v", 1), q.get("m", 1), q.get("b", 0); atras = {"N": q.get("N", (206, 156 + C0)), "B": q.get("B", (150, 146 + C0)), "arco": q["arco"], "justa": 1}; bl = q.get("perna", 0)
    if not q.get("so_perto"): M.asa(t, {**M.rosa(tuple(q["SL"]), *q["longe"]), **atras}, 1)
    perna(t, "tras_longe", b, v, C0, bl); perna(t, "frente_longe", b, v, C0, bl, min(1, 2 * m)); t.segue = (0, 0)
    f0 = M.rumos(M.CAUDA, list(VOO_CAUDA)); t.segue = lambda x, y: (lambda a, b: (x - a - 4 * E, y - b - (C0 + 2) * E))(*f0(x, y))        # conta a partir do voo aprovado
    t.sx, t.sy = 2.26, 2.51; M.cauda(t, list(q["cauda"]), 4 * E * m, ((C0 + 2) * m + 30 * b * (1 - m)) * E); t.sx = t.sy = 1; t.segue = (0, 0)
    prende = M.corpo_voo(t, AR([0, C0]), list(q["pesc"])) + (13, 1) if m == 1 else corpo(t, m, b, q["pesc"])
    perna(t, "tras", b, v, C0, bl); frente = lambda: perna(t, "frente", b, v, C0, bl)
    if v: frente()
    t.segue = (0, 0); M.asa(t, {**M.rosa(tuple(q["S"]), *q["perto"]), **atras})
    if not v: frente()
    t.campo = gira((62, 53), M.jogo([tuple(prende)])[0], q.get("cab", 2), .8); T.cabeca_lado(t, q.get("olho", 1), .72, 1.3); t.campo = None; sem_lasca(t)
    if v < 1 or m < 1:
        tapa(t); g = t.P > 0; f = ~g & np.roll(g, 1, 1) & np.roll(g, -1, 1); f &= np.roll(f, 1, 0) | np.roll(f, -1, 0)      # fresta de um pixel entre o quadril e a cauda
        for v_ in (t.P, t.M, t.T): v_[f] = np.roll(v_, 1, 1)[f]
    if q.get("sobe"): t.ondula(lambda x, y: np.full(x.shape, float(q["sobe"])))
    return M.limpa(t)


# ---- roteiros: [(segundos, q)]
def trilha(P, atraso={}):
    """P = [(t, pose)]; cada canal vai de pose em pose saindo e chegando devagar; atraso = segundos que o canal chega depois."""
    def f(t):
        o = {}
        for c in P[0][1]:
            u = max(t - atraso.get(c, 0), 0); o[c] = P[-1][1][c]
            for (a, x), (b, y) in zip(P, P[1:]):
                if u <= b: o[c] = mist(x[c], y[c], float(sobe((u - a) / (b - a)))); break
        return {c: v if np.ndim(v) else float(v) for c, v in o.items()}
    return f


DE_PE = dict(b=0, pesc=PESC0, cab=8, boca=0, cheio=0, perto=ASA0, longe=ASA0, S=(110, 152), SL=(110, 152), N=N0, NL=N0, B=(142, 146), BL=(142, 146), cauda=CAUDA0)
ENCHE = {**DE_PE, "pesc": estica([-86, -90, -74, -56, -56, -76, -104, -126]), "cab": 64, "boca": 20, "cheio": 5, "perto": (31, 94, -24, -43), "longe": (38, 98, -4, -20), "S": (112, 150), "SL": (112, 146), "NL": (180, 150), "BL": (140, 146)}
SOPRA = {**ENCHE, "pesc": estica([-100, -100, -84, -62, -54, -62, -84, -106]), "cab": 114, "boca": 38, "cheio": 3, "perto": (17, 74, -12, -35), "longe": (25, 79, 6, -8), "SL": (106, 146)}
VAZIA = {**SOPRA, "cheio": -3}
AGACHA = {**DE_PE, "b": 1, "pesc": estica([-98, -106, -104, -104, -112, -128, -148, -170]), "cab": 10, "perto": (58, 94, 30, 2), "longe": (70, 104, 44, 18), "S": (112, 150), "SL": (98, 146), "N": (204, 150), "NL": (204, 150), "B": (142, 144), "BL": (142, 144), "cauda": estica([14, 24, 20, 8, 0, -4, -14, -34, -60, -80, -90])}


def tempos(*trechos):                # (fim, passo)
    t, L = 0., []
    for fim, p in trechos:
        while t < fim - 1e-6: L.append((round(t, 3), p)); t += p
    return L


SOPRO = (1.7, 4.1)                   # o fogo sai entre estes segundos


def sopra():
    f = trilha([(0, DE_PE), (1.15, ENCHE), (1.4, ENCHE), (1.7, SOPRA), (1.9, SOPRA)], {"longe": .06, "perto": 0, "cauda": .1}); v = trilha([(4.1, SOPRA), (4.4, {**SOPRA, "boca": 0, "cheio": 0}), (5.7, DE_PE)], {"pesc": .04}); L = []
    c = balanco(gesto((0, 0), (1.3, 1), (3.2, .4), (4.3, .7), (5.4, 0)), -1, -9, .35)
    for t, p in tempos((1.4, .1), (1.7, .05), (4.1, .1), (4.4, .05), (6., .1)):
        if t < 1.7: q = f(t)
        elif t < 4.1: i = round((t - 1.7) * 10); q = {**f(1.9), "cheio": 3 - round(6 * float(sobe((t - 1.8) / 2.1))), "treme": (0, 1, 0, 0, 1, 0, 1, 0, 1, 1, 0, 1)[i % 12]}; q["cauda"] = SOPRA["cauda"]
        else: q = v(t)
        q = {**q, "cauda": AR(CAUDA0) + estica(c(round(t * 5) / 5 if 1.7 <= t < 4.1 else t))}
        if t == 0 or t >= 5.75: q = {"parada": 1}
        L.append((p, q))
    return L, chao


BATE = [(0, (62, 96, 34, 6), 1), (.1, (53, 104, 31, 4), 1), (.2, (20, 128, 15, -2), .8), (.25, (4, 144, -1, -13), .6), (.3, (-24, 191, -8, 4), -.6), (.36, (-44, 216, -22, -2), -.85), (.44, (-62, 242, -30, -4), -1), (.54, (-64, 240, -32, -8), -1), (.65, (-48, 218, -36, -18), -.8),
        (.75, (-26, 193, -32, -19), -.6), (.8, (2, 144, -31, -43), .6), (.88, (18, 122, -14, -36), .8), (1., (46, 98, 12, -16), .95), (1.1, (62, 96, 34, 6), 1)]       # entre a última de cima e a primeira de baixo o cotovelo salta a dobra fechada (35 graus de abertura no mínimo): fechado, as peças se cruzam
CICLO = 1.1; _tb = [k[0] for k in BATE]; _asa = [PchipInterpolator(_tb, [k[1][i] for k in BATE]) for i in range(4)]
_junta = PchipInterpolator([0, .08, .24, .44, .78, 1.1], [0, .1, 1, 1, 1, 0])        # 1 = a asa de longe escondida atrás da de perto


def batida(t):                       # as duas asas no instante t do ciclo
    t = min(max(t, 0), CICLO); a = AR([float(f(t)) for f in _asa]); i = max(j for j, k in enumerate(_tb) if k <= t + 1e-6); j = min(i + 1, len(BATE) - 1); w = (t - _tb[i]) / max(_tb[j] - _tb[i], 1e-6)
    arco = BATE[i][2] + (BATE[j][2] - BATE[i][2]) * w if BATE[i][2] * BATE[j][2] > 0 else BATE[i][2]; u = float(_junta(t)); s = lambda d: AR([120, 150 + d * u + C0]); S = s(8)
    return dict(perto=a, longe=mist(a + (12, 10, 14, 16), a, u), arco=arco, S=S, SL=mist(AR([104, 146 + C0]), S, u), so_perto=u > .97)


def voa():
    L = []; u = np.arange(13) / 12
    for t, p in tempos((CICLO, .05)):
        z = 2 * np.pi * t / CICLO; at = 2.6 * u; onda = 9 * u ** 1.3 * (np.sin(z - at) + np.sin(at)); corpo = float(PchipInterpolator([0, .12, .5, .62, 1.1], [0, 0, 11, 11, 0])(t))
        L.append((p, {**batida(t), "pesc": VOO_PESC + 1.5 * np.sin(z) * np.linspace(1, -1, 8), "cauda": VOO_CAUDA + onda, "perna": round(3 * float(np.sin(z - .9) + np.sin(.9)), 1), "sobe": round(corpo)}))
    return L, ar


SAI, MUDA = .95, (.75, 1.2)          # as patas largam o chão; o corpo passa de pé a voo entre estes segundos (nove quadros)


def rabo_leve(fim=1.8):              # desenrola a cauda com a ponta andando em passo igual, saindo e chegando devagar
    s = np.linspace(0, 1, 121); via = AGACHA["cauda"]; C = [CAUDA0 * (1 - v) ** 2 + 2 * v * (1 - v) * via + VOO_CAUDA * v * v for v in s]; pt = AR([M.rumos(M.CAUDA, list(r))(*M.CAUDA[-1][:2]) for r in C]); u = np.r_[0, np.cumsum(np.hypot(*np.diff(pt, axis=0).T))]
    def f(t): x = min(max(t / fim, 0), 1); a = .2; k = (x * x / (2 * a) if x < a else x - a / 2 if x < 1 - a else 1 - a - (1 - x) ** 2 / (2 * a) + 0.) / (1 - a); v = float(np.interp(k * u[-1], u, s)); return CAUDA0 * (1 - v) ** 2 + 2 * v * (1 - v) * via + VOO_CAUDA * v * v
    return f


def decola():
    f = trilha([(0, DE_PE), (.6, AGACHA), (5, AGACHA)]); L = []; TB = .7; rabo = rabo_leve()     # TB = começo da batida
    for t, p in tempos((.6, .1), (1.8, .05)):
        if t < MUDA[0] + 1e-6: q = {**f(t), "cauda": rabo(t)}; q = {"parada": 1} if t == 0 else q
        else:
            m = float(sobe((t - MUDA[0]) / (MUDA[1] - MUDA[0]))); b = 1 - 1.4 * float(sobe((t - .72) / .24)); w = batida(t - TB); a = float(sobe((t - .7) / .15)); no = lambda c, l: mist(AR(AGACHA[c]) + (0, 30 * b), l, m)
            q = {**w, "m": m, "b": b, "v": float(sobe((t - SAI + .05) / .45)) if t > SAI - 1e-6 else 0, **{c: mist(AGACHA[c], w[c], a) for c in ("perto", "longe")}, "S": no("S", w["S"]), "SL": no("SL", w["SL"]), "N": no("N", (206, 156 + C0)), "B": no("B", (150, 146 + C0)),
                 "pesc": mist(AGACHA["pesc"] + 360, estica(VOO_PESC), m) if m < 1 else VOO_PESC, "cauda": rabo(t), "cab": 10 - 8 * m}
        L.append((p, q, round(float(np.interp(t, [SAI - .05, SAI, 1.0, 1.2, 1.4, 1.8], [0, 10, 28, 68, 84, 90])))))
    return L, (lambda q: ar(q) if "m" in q else chao(q))


# ---- triste: três respirações pesadas e curtas, a última um suspiro; a corrente é outra folha, no mesmo ponto
TR = 6.6
def triste():
    L = []; c = balanco(gesto((0, 0), (1.2, 1), (2.6, .2), (4.6, .9), (6.3, 0)), 0, -11)
    for t, p in tempos((TR, .1)):
        u = t % 2.2; s = (2.5, 2.5, 3.5)[int(t / 2.2 + 1e-6)] * folego(u, .6, 1., 2.2); olho = chaves(t, (0, .5), (.9, .5), (1.5, .15), (2.1, .15), (2.6, .5), (4.6, .5), (5.2, .15), (5.7, .15), (6.2, .5))
        L.append((p, dict(sopro=round(s * 2) / 2, olho=round(olho * 10) / 10 if olho < .5 else .5, cab=(0, -1 if .4 <= u < 1. else 0), cauda=c(t))))
    return L, deitada


def deitada(q): return M.limpa(T.dormindo({**q, "margem": (24, 10, 20, 40), "asa": M.asa_caida, "cauda": list(AR([0, 0, 1, 2, 2, 3, 5, 8, 10, 12, 14, 16]) + q["cauda"])}))


def corrente(partida=0, ergue=0):
    h, w = deitada({"cauda": [0] * 12}).P.shape; o = Image.new("RGBA", (w, h)); [o.alpha_composite(Image.fromarray(a)) for a in M.corrente(w, h, 24, 10, partida, ergue)]; return o


ACOES = {"triste": (triste, True, (24, 10), (104, 56)), "sopra": (sopra, False, M.MARGEM[:2], (90, 196)), "decola": (decola, False, M.MARGEM[:2], (90, 196)), "voa": (voa, True, M.MARGEM[:2], (90, 196))}


def risca(a):
    nome, q = a; t = globals()[nome]()[1](q); b = getattr(t, "boca", None); return t.imagem(), b and [b[0][i] * .28 + b[1][i] * .22 + b[2][i] * .5 + (1, 10 - q.get("treme", 0))[i] for i in (0, 1)]


def grava(nome, cel, ancora, anims, **extra):
    cols = min(len(cel), max(1, 4000 // cel[0].width)); w, h = cel[0].size; f = Image.new("RGBA", (w * cols, h * -(-len(cel) // cols))); [f.paste(im, (i % cols * w, i // cols * h)) for i, im in enumerate(cel)]
    f.save(os.path.join(SPR, nome + ".png")); json.dump({"id": nome, "cell": [w, h], "anchor": list(ancora), "cols": cols, "anims": anims, **extra, "generated_by": "tools/sprites/margot_anima3.py"}, open(os.path.join(SPR, nome + ".json"), "w"), ensure_ascii=False)
    print(nome, "celula", (w, h), "folha", f.size, len(cel), "quadros,", round(f.width * f.height * 4 / 2 ** 20, 1), "MB na memoria de video")


def apara(cel, pe):
    q = [im.getbbox() for im in cel]; c = (min(b[0] for b in q) - 2, min(b[1] for b in q) - 2, max(b[2] for b in q) + 2, max(b[3] for b in q) + 2); return [im.crop(c) for im in cel], (pe[0] - c[0], pe[1] - c[1])


def folha(nome, pool):
    roteiro, laco, mg, pe = ACOES[nome]; L = roteiro()[0]; R = list(pool.map(risca, [(nome, q[1]) for q in L], chunksize=2)); cel, ids, dur, extra = [], [], [], {k: [] for k in ("boca", "alto")}; ja = {}
    for l, (im, boca) in zip(L, R):
        b = im.tobytes(); alto = l[2] if len(l) > 2 else 0
        if b not in ja: ja[b] = len(cel); cel.append(Image.fromarray(im))
        if ids and ids[-1] == ja[b] and extra["alto"][-1] == alto: dur[-1] = round(dur[-1] + l[0] * 10, 2); continue
        ids.append(ja[b]); dur.append(round(l[0] * 10, 2)); extra["alto"].append(alto); extra["boca"].append(boca and [round(boca[i]) - pe[i] for i in (0, 1)])
    a = {"frames": len(ids), "fps": 10, "loop": laco, "cells": ids, "times": dur}; ini = np.r_[0, np.cumsum(dur)] / 10
    if nome == "sopra": a["boca"] = [b if SOPRO[0] - 1e-6 <= t < SOPRO[1] else None for b, t in zip(extra["boca"], ini)]; a["fogo"] = [int(np.argmin(abs(ini - v))) for v in SOPRO]        # quadro em que começa e em que acaba
    if nome == "decola": a["alto"] = extra["alto"]; a["solta"] = next(i for i, v in enumerate(extra["alto"]) if v)       # px que ela já subiu; primeiro quadro fora do chão
    cel, pe = apara(cel, (mg[0] + pe[0], mg[1] + pe[1])); grava("margot_" + nome, cel, pe, {nome: a}); return cel, a, pe


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "--ver":
    QU = eval(sys.argv[4]) if len(sys.argv) > 4 else None       # rascunho: tira de uma ação
    R = globals()[sys.argv[2]](); L, f = R; L = [L[i] for i in QU] if QU else L; ims = [Image.fromarray(f(q[1]).imagem()) for q in L]; bb = [i.getbbox() for i in ims]; bb = (min(b[0] for b in bb), min(b[1] for b in bb), max(b[2] for b in bb), max(b[3] for b in bb)); w, h = bb[2] - bb[0], bb[3] - bb[1]; c = 7; o = Image.new("RGB", (c * (w + 4), -(-len(ims) // c) * (h + 4)), (118, 144, 94))
    for i, im in enumerate(ims): im = im.crop(bb); o.paste(im, (i % c * (w + 4), i // c * (h + 4)), im)
    o.save(sys.argv[3]); print(len(ims), (w, h), bb)
elif __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool: F = {n: folha(n, pool) for n in ACOES}
    L = triste()[0]; sobe_elo = [int(q["sopro"] >= 1.5) for _, q in L]; ids, dur = [], []
    for v, (p, _) in zip(sobe_elo, L):
        if ids and ids[-1] == v: dur[-1] = round(dur[-1] + p * 10, 2)
        else: ids.append(v); dur.append(round(p * 10, 2))
    A = {"triste": {"frames": len(ids), "fps": 10, "loop": True, "cells": ids, "times": dur}, "partida": {"frames": 1, "fps": 1, "loop": False, "cells": [2], "times": [10]}}
    cel, pe = apara([corrente(), corrente(0, 1), corrente(1)], (24 + 104, 10 + 56)); grava("margot_corrente", cel, pe, A); F["corrente"] = cel, A["triste"], pe
    if len(sys.argv) > 1:
        import pickle; pickle.dump(F, open(os.path.join(os.environ.get("TMPDIR", "/tmp"), "margot3.pkl"), "wb"))
        import margot_anima3_previa as V3; V3.confere(sys.argv[1], F); V3.prancha(sys.argv[1], F); V3.previa(sys.argv[1], F)
