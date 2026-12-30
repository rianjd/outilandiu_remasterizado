"""Prévia da segunda leva da Margot: margot_anima3.gif (quatro ações, tempo do jogo, laço de 6,6 s) e margot_anima3_quadros.png.
Chamada por margot_anima3.py; confere() mede as folhas. O fogo é o efeito vivo de margot_fogo.py, atrás dela."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, os.path.join(AQUI, "..", "world")]
import margot_previa as V, margot_tracos as T, margot_poses2 as M, margot_fogo as FG
TXT, FUNDO = (236, 232, 220), (30, 30, 36); FT = lambda n: ImageFont.truetype("DejaVuSans.ttf", n); N = 132          # 6,6 s de 0,05
# nome: (x, y, largura, altura do painel, (x, y) do ponto dela no painel, rótulo)
P = {"triste": (0, 0, 402, 200, (170, 100), "triste, acorrentada"), "sopra": (0, 204, 402, 500, (102, 470), "sopra fogo"), "decola": (406, 0, 420, 704, (152, 560), "decola"), "voa": (830, 0, 420, 704, (152, 520), "voa")}


def quadros(f): return [(f[0][c], i) for i, (c, d) in enumerate(zip(f[1]["cells"], f[1]["times"])) for _ in range(round(d * 2))]


def cenas(F):
    Q = {n: quadros(F[n]) for n in F}; ini = round(sum(F["sopra"][1]["times"][:F["sopra"][1]["fogo"][0]]) * 2); ra = FG.Rajada(FG.MARGOT, (0, -1)); fogo = {}; bx, by = F["sopra"][1]["boca"][F["sopra"][1]["fogo"][0]]; i = ini
    while ra.viva(): [ra.passa(.025) for _ in range(2)]; fogo[i] = ra.desenha(402, 500, P["sopra"][4][0] + bx, P["sopra"][4][1] + by); i += 1
    chao = {n: V.fundo(p[2], p[3]) for n, p in P.items()}; espera = N - len(Q["decola"]) - 3 * len(Q["voa"]); alto0 = F["decola"][1]["alto"][-1]
    def cena(n, i):
        x, y = P[n][4]; c = chao[n].copy(); w, h = c.size; alto = 0; s = Image.new("L", (w, h)); f = F[n]
        if n == "decola":
            j = max(i - espera, 0)
            if j < len(Q[n]): im, k = Q[n][j]; alto = f[1]["alto"][k]
            else: f = F["voa"]; im, _ = Q["voa"][(j - len(Q["decola"])) % len(Q["voa"])]; alto = alto0
        else: im, k = Q[n][min(i, len(Q[n]) - 1) if n == "sopra" else i % len(Q[n])]
        if n == "voa": alto = 90
        k = 1 - alto / 300
        for a, b, r1, r2 in (((-3, 42, 92, 11),) if n == "triste" else ((0, 0, 82, 10), (144, -6, 44, 5)) if alto == 0 else ((30, 0, 110, 11),)): ImageDraw.Draw(s).ellipse((x + a - r1 * k, y + b - r2 * k, x + a + r1 * k, y + b + r2 * k), fill=round(90 * k))
        c.paste((24, 26, 40, 255), (0, 0), s); V.gente(c, w - 40, y + (60 if n == "triste" else 14)); z = Image.new("RGBA", (w, h))
        if n == "sopra" and i in fogo: z.alpha_composite(fogo[i])
        def poe(im, pe): q = Image.new("RGBA", (w, h)); q.paste(im, (x - pe[0], y - pe[1] - alto)); z.alpha_composite(q)
        poe(im, f[2])
        if n == "triste": poe(Q["corrente"][i % len(Q["corrente"])][0], F["corrente"][2])
        c.alpha_composite(z); return c.convert("RGB")
    return cena


def previa(pasta, F, Z=2):
    cena = cenas(F)
    def quadro(i):
        f = Image.new("RGB", (1250, 704), FUNDO); [f.paste(cena(n, i), p[:2]) for n, p in P.items()]; f = f.resize((f.width * Z, f.height * Z), 0); d = ImageDraw.Draw(f)
        for p in P.values(): d.text((p[0] * Z + 12, p[1] * Z + 8), p[5], fill=TXT, font=FT(13 * Z), stroke_width=2, stroke_fill=FUNDO)
        return f
    L = [quadro(i) for i in range(N)]; w, h = L[0].size; am = Image.new("RGB", (w, h * 3)); [am.paste(L[i], (0, k * h)) for k, i in enumerate((38, 60, 90))]
    fixas = [v for m in T.COR.values() for c in m for v in c] + [v for c in M.FERRO for v in c] + [v for c in FG.QUENTE for v in FG.rgb(c)]; n = 255 - len(fixas) // 3; pal = fixas + am.quantize(n, dither=0).getpalette()[:n * 3]; pal += [0] * (768 - len(pal)); cor = np.array(pal, int).reshape(-1, 3); tab = np.full(1 << 24, -1, np.int16)
    def exato(f):
        k = np.asarray(f).astype(int) @ (65536, 256, 1)
        for c in np.unique(k[tab[k] < 0]): tab[c] = ((cor - (c >> 16, c >> 8 & 255, c & 255)) ** 2).sum(1).argmin()
        o = Image.fromarray(tab[k].astype(np.uint8), "P"); o.putpalette(pal); return o
    L = [exato(f) for f in L]; g = os.path.join(pasta, "margot_anima3.gif"); L[0].save(g, save_all=True, append_images=L[1:], duration=50, loop=0, optimize=False); print("gif", L[0].size, os.path.getsize(g) // 1024, "KB")


def prancha(pasta, F):
    cena = cenas(F); tiras = []; e = N - len(quadros(F["decola"])) - 3 * len(quadros(F["voa"]))
    for n, nome, I, k, col in (("triste", "triste: respira curto e pesado, o olho quase fecha, a ponta da cauda mexe; o elo da pata acompanha", (0, .5, 1.2, 1.6, 2.7, 4.9, 5.4, 6.), (40, 30, 330, 198), 8), ("sopra", "sopra: enche o peito, abre a boca, sopra 2,4 s, esvazia e volta", (0, .4, .8, 1.3, 1.5, 1.6, 1.7, 1.8, 2.4, 3.9, 4.2, 4.5, 5., 5.9), (0, 20, 402, 490), 7),
            ("decola", "decola: agacha, empurra, bate a asa, recolhe as patas e emenda no voo", [e / 20 + v for v in (0, .3, .6, .75, .85, .9, .95, 1., 1.05, 1.1, 1.3, 1.5, 1.65, 1.8)], (8, 40, 420, 700), 7), ("decola", "decola, quadros seguidos: o corpo passa de pé a voo aos poucos, o pescoço com o mesmo comprimento", [e / 20 + .7 + k / 20 for k in range(14)], (8, 270, 420, 700), 7),
            ("voa", "voa, quadros seguidos: a descida (0,15 a 0,45 s) e a subida (0,60 a 0,90 s)", [.15 + k / 20 for k in range(7)] + [.6 + k / 20 for k in range(7)], (8, 230, 420, 620), 7), ("voa", "voa: um laço de 1,1 s, de 0,1 em 0,1 e o meio da descida e da subida", (0, .1, .2, .25, .3, .35, .4, .5, .65, .75, .8, .85, .95, 1.05), (8, 30, 420, 680), 7)):
        w, h = k[2] - k[0], k[3] - k[1]; f = Image.new("RGB", (col * (w + 4), -(-len(I) // col) * (h + 4) + 34), FUNDO); d = ImageDraw.Draw(f); d.text((8, 4), nome, fill=TXT, font=FT(22))
        for j, t in enumerate(I): x, y = j % col * (w + 4), 34 + j // col * (h + 4); f.paste(cena(n, round(t * 20)).crop(k), (x, y)); d.text((x + 6, y + 4), f"{t - (e / 20 if n == 'decola' else 0):.2f} s".replace(".", ","), fill=TXT, font=FT(16), stroke_width=2, stroke_fill=FUNDO)
        tiras.append(f)
    p = Image.new("RGB", (max(f.width for f in tiras), sum(f.height + 8 for f in tiras)), FUNDO); y = 0
    for f in tiras: p.paste(f, (0, y)); y += f.height + 8
    p.save(os.path.join(pasta, "margot_anima3_quadros.png")); print("quadros", p.size)


def confere(pasta, F):
    import margot_anima3 as A
    cores = {tuple(c) for m in T.COR.values() for c in m}; ds = os.path.join(pasta, "margot_poses2"); ref = {"triste": (np.array(Image.open(os.path.join(ds, "triste.png"))), (24 + 104, 56)), "voa": (np.array(Image.open(os.path.join(ds, "voo_cima.png"))), (190, 396)), **{n: (T.lado().imagem(), (96, 196)) for n in ("sopra", "decola")}}
    def em(a, pe): o = np.zeros((900, 900, 4), np.uint8); y, x = 450 - pe[1], 300 - pe[0]; o[y:y + a.shape[0], x:x + a.shape[1]] = a; return o
    for n, (r, pe) in ref.items():
        f = F[n]; q = [em(np.array(im), f[2]) for im, _ in quadros(f)]; dif = [int((a != b).any(2).sum()) for a, b in zip(q, q[1:] + q[:1])]; solto = max(nd.label(a[..., 3] > 0, np.ones((3, 3)))[1] - 1 for a in q); fora = set().union(*({tuple(c) for c in np.unique(a[a[..., 3] > 0][:, :3], axis=0)} for a in q)) - cores
        L = getattr(A, n)()[0]; no_chao = [a for a, (im, k) in zip(q, quadros(f)) if n in ("sopra", "triste") or n == "decola" and k < f[1]["solta"]]; pes = (slice(445, 460), slice(205, 380)) if n != "triste" else (slice(526, 540), slice(200, 300)); mexe = max([int((a[pes] != q[0][pes]).any(2).sum()) for a in no_chao] or [0])
        print(n, sum(f[1]["times"]) / 10, "s | 1o quadro difere da pose:", int((em(r, pe) != q[0]).any(2).sum()), "px | emenda", dif[-1], "maior troca", max(dif[:-1]), "em", int(np.argmax(dif[:-1])) / 20, "s | pes no chao mudam", mexe, "px | soltos", solto, "| cores fora", len(fora))
        c = lambda eixo, r: (lambda l: float(np.hypot(*np.diff(np.array(l), axis=0).T).sum()))([(M.rumos(eixo, list(r)))(*p[:2]) for p in T.curva([(x, y, 1) for x, y, *_ in eixo], False, 8)]); R = [l[1] for l in L if "perto" in l[1]]
        if R:
            pt = [M.rosa(tuple(np.array(r["S"]) + (0, 30 * r["b"] if "v" not in r and "b" in r else 0)), *r["perto"]) for r in R]; cp = [c(M.CAUDA, r["cauda"]) for r in R[::3]]; passo = {j: round(max(np.hypot(*(np.array(a[j]) - b[j])) for a, b in zip(pt, pt[1:])) * M.E) for j in ("S", "E", "W", "T1")}; tl = [(M.rumos(M.CAUDA, list(r["cauda"])))(*M.CAUDA[-1][:2]) for r in R]
            print("   cauda", round(min(cp)), "a", round(max(cp)), "px | ponta da cauda, maior passo", round(max(np.hypot(*np.diff(np.array(tl), axis=0).T))), "px | maior passo das juntas da asa", passo)
