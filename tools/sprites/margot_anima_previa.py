"""Prévia da primeira leva da Margot: margot_anima2.gif (quatro ações no campo, 2x, tempo do jogo, laço de 15 s) e
margot_anima2_quadros.png (quadros-chave). confere() mede as folhas. Chamada por margot_anima.py."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, os.path.join(AQUI, "..", "world")]
import margot_previa as V, margot_tracos as T
TXT, FUNDO = (236, 232, 220), (30, 30, 36); VOLTA = ["acorda", "olha", "deita"]; FT = lambda n: ImageFont.truetype("DejaVuSans.ttf", n); W, H, Z = 336, 276, 2
A, B = (180, 152), (188, 222)            # (0, 0) da deitada e da sentada na cena


def quadros(folha, lista): return [folha[0][c] for a in lista for c, d in zip(folha[1][a]["cells"], folha[1][a]["times"]) for _ in range(round(d * 2))]     # um a cada 0,05 s


def fumo_em(nome, i, fumo, NA):          # (quadro da fumaça, narina) no instante i da prévia
    i //= 2
    if nome in ("dorme", "cauda"): return fumo[i % 50], NA[0]
    if nome == "acorda":                 # solta o ar ao acordar de vez e ao assentar o queixo
        for ini, n in ((48, 1), (125, 0)):
            if ini <= i < ini + 26: return fumo[50 + i - ini], NA[n]


def cenas(deitada, sentada, fumo, NA):
    def base(cama, pes):
        c = V.fundo(W, H, A if cama else None); s = Image.new("L", (W, H)); [ImageDraw.Draw(s).ellipse((x - a, y - b, x + a, y + b), fill=f) for x, y, a, b, f in pes]
        c.paste((24, 26, 40, 255), (0, 0), s); return c
    cama = base(True, [(A[0] + 1, A[1] + 42, 92, 11, 90)]); chao = base(False, [(B[0] + 1, B[1] - 2, 72, 11, 90)])
    P = {"dorme": (cama, deitada, ["dorme"], A), "cauda": (cama, deitada, ["cauda"], A), "acorda": (cama, deitada, VOLTA, A), "sentada": (chao, sentada, ["sentada"], B)}; Q = {n: quadros(p[1], p[2]) for n, p in P.items()}
    def cena(n, i):
        fundo, folha, _, a = P[n]; c = fundo.copy(); V.gente(c, 306 if n != "sentada" else 30, 254); c.alpha_composite(Q[n][i % len(Q[n])], (a[0] - folha[2][0], a[1] - folha[2][1])); f = fumo_em(n, i, fumo, NA)
        if f: c.alpha_composite(f[0], (a[0] + f[1][0] - 55, a[1] + f[1][1] - 65))
        return c.convert("RGB")
    return cena


def previa(pasta, *folhas):
    cena = cenas(*folhas); N = ("dorme", "cauda", "acorda", "sentada"); rotulo = {"acorda": "acorda, olha e volta a deitar", "cauda": "dorme, variação da cauda"}
    def quadro(i):
        f = Image.new("RGB", (W * 2 + 4, H * 2 + 4), FUNDO); [f.paste(cena(n, i), (j % 2 * (W + 4), j // 2 * (H + 4))) for j, n in enumerate(N)]; f = f.resize((f.width * Z, f.height * Z), 0); d = ImageDraw.Draw(f)
        for j, n in enumerate(N): d.text((j % 2 * (W + 4) * Z + 10, j // 2 * (H + 4) * Z + 8), rotulo.get(n, n), fill=TXT, font=FT(22), stroke_width=2, stroke_fill=FUNDO)
        return f
    F = [quadro(i) for i in range(300)]; w, h = F[0].size; soma = Image.new("RGB", (w, h * 2)); soma.paste(F[68], (0, 0)); soma.paste(F[104], (0, h)); pal = Image.new("P", (1, 1)); pal.putpalette([v for m in T.COR.values() for c in m for v in c] + soma.quantize(225, dither=0).getpalette()[:675])     # as cores dela entram inteiras na paleta
    cor = np.array(pal.getpalette()[:768], int).reshape(-1, 3); tab = np.full(1 << 24, -1, np.int16)
    def exato(f):                        # cor mais próxima de verdade (o quantize do PIL arredonda e azulava a asa)
        k = np.asarray(f).astype(int) @ (65536, 256, 1)
        for c in np.unique(k[tab[k] < 0]): tab[c] = ((cor - (c >> 16, c >> 8 & 255, c & 255)) ** 2).sum(1).argmin()
        o = Image.fromarray(tab[k].astype(np.uint8), "P"); o.putpalette(pal.getpalette()); return o
    F = [exato(f) for f in F]; g = os.path.join(pasta, "margot_anima2.gif"); F[0].save(g, save_all=True, append_images=F[1:], duration=50, loop=0, optimize=False); print("gif", F[0].size, os.path.getsize(g) // 1024, "KB")


def prancha(pasta, *folhas):
    cena = cenas(*folhas); tiras = []
    for n, nome, I in (("acorda", "a subida: o mesmo pescoço, dobrado no sono, desdobra e leva a cabeça", (0, 1.6, 2.1, 2.25, 2.4, 2.55, 2.7, 2.85, 3., 3.15, 3.35, 4.5)), ("acorda", "olha, solta o ar, pisca; deita pelo mesmo caminho", (5.6, 6.4, 7.4, 7.7, 10.6, 11.2, 11.6, 12., 12.4, 12.9, 13.5, 14.95)),
                       ("dorme", "dorme: respira com o fio de fumaça; a ponta da cauda escorrega de leve", (0, 1.5, 2.6, 4.2)), ("cauda", "variação: a cauda se ajeita um pouco mais", (0, 1.2, 1.8, 3.)), ("sentada", "sentada: respira, cauda leve, pisca, asas acomodam", (0, 1.4, 2.2, 2.9, 3.8, 4.2, 4.9, 6.))):
        k = (60, 32, 290, 246) if n != "sentada" else (72, 18, 302, 272); w, h = (k[2] - k[0]) * 2, (k[3] - k[1]) * 2; f = Image.new("RGB", (4 * (w + 6), -(-len(I) // 4) * (h + 6) + 34), FUNDO); d = ImageDraw.Draw(f); d.text((8, 4), nome, fill=TXT, font=FT(22))
        for j, t in enumerate(I): x, y = j % 4 * (w + 6), 34 + j // 4 * (h + 6); f.paste(cena(n, round(t * 20)).crop(k).resize((w, h), 0), (x, y)); d.text((x + 6, y + 4), f"{t:.2f} s".replace(".", ","), fill=TXT, font=FT(18), stroke_width=2, stroke_fill=FUNDO)
        tiras.append(f)
    p = Image.new("RGB", (max(f.width for f in tiras), sum(f.height + 8 for f in tiras)), FUNDO); y = 0
    for f in tiras: p.paste(f, (0, y)); y += f.height + 8
    p.save(os.path.join(pasta, "margot_anima2_quadros.png")); print("quadros", p.size)


def suave():                             # o que muda de um passo para o outro: pescoço, área clara e ponta da cauda
    import margot_anima as A
    base = A.quadro(T.dormindo, A.MD, {}); L0 = T.rumo(T.DOBRADO)[0]
    for nome in ("dorme", "cauda", "acorda", "olha", "deita", "sentada"):
        pose, mg = (T.sentada, A.MS) if nome == "sentada" else (T.dormindo, A.MD); claro, comp, ponta, nuca = [], [], [], []
        for p, q in getattr(A, nome)():
            t = pose({**q, "margem": mg}); claro.append(int((t.id("pescoco") & (t.M == T.MAT.index("ventre"))).sum())); y, x = np.nonzero(t.id("cauda")); j = x.argmin() if nome != "sentada" else y.argmax(); ponta.append((x[j], y[j]))
            if nome != "sentada": c = T.linha_pescoco(q.get("ergue", 0), q.get("verga", 0)); comp.append(np.hypot(*np.diff(c, axis=0).T).sum()); nuca.append(c[-1])
        d = lambda v: round(float(np.hypot(*np.diff(np.array(v, float), axis=0).T).max()), 1)
        print(nome, "| garganta clara", claro[0], "a", max(claro), "px, maior mudança por quadro", int(np.abs(np.diff(claro)).max()), "| ponta da cauda, maior passo", d(ponta), "px" + (f" | pescoço {min(comp):.1f} a {max(comp):.1f} px, nuca maior passo {d(nuca)} px" if comp else ""))


def confere(pasta, deitada, sentada):    # primeiro quadro = desenho aprovado, laço, pés parados, cores, pixel solto
    cores = {tuple(c) for m in T.COR.values() for c in m}
    for pose, folha, meio, acoes, pes in (("dormindo", deitada, (104, 56), [["dorme"], ["cauda"], VOLTA], (12, 88, 85, 95)), ("sentada", sentada, (107, 194), [["sentada"]], (70, 181, 160, 206))):
        ref = np.array(Image.open(os.path.join(pasta, "margot_partes", ("dormindo_p8" if pose == "dormindo" else pose) + ".png"))); h, w = ref.shape[:2]; mx, my = [int(v) - m + 20 for v, m in zip(folha[2], meio)]; borda = lambda f: np.pad(f, ((20, 20), (20, 20), (0, 0)))
        for L in acoes:
            q = [borda(np.array(f)) for f in quadros(folha, L)]; a = q[0].copy(); dentro = a[my:my + h, mx:mx + w].copy(); a[my:my + h, mx:mx + w] = 0
            dif = [int((x != y).any(2).sum()) for x, y in zip(q, q[1:] + q[:1])]; corte = lambda f: f[my + pes[1]:my + pes[3], mx + pes[0]:mx + pes[2]]; solto = beira = 0
            for f in q:
                z = f[..., 3] > 0; solto += nd.label(z, np.ones((3, 3)))[1] - 1; beira += int(z[20].any() or z[-21].any() or z[:, 20].any() or z[:, -21].any())
            fora = {tuple(c) for f in q for c in np.unique(f[f[..., 3] > 0][:, :3], axis=0)} - cores
            if pose == "dormindo": m = np.argwhere((dentro != ref).any(2)); print("deitada, o que mudou da prova 8:", len(m), "px, de", m.min(0)[::-1].tolist(), "a", m.max(0)[::-1].tolist()) if L == ["dorme"] else None; ref = np.array(Image.fromarray(T.dormindo().imagem()))
            print("+".join(L), len(q) / 20, "s | 1o = pose parada:", bool((dentro == ref).all() and not a.any()), "| emenda", dif[-1], "px, maior troca", max(dif), "em", int(np.argmax(dif)) / 20, "s | pes mexem", max(int((corte(f) != corte(q[0])).any(2).sum()) for f in q), "px | cores fora", len(fora), "| soltos", solto, "| cortados", beira)
