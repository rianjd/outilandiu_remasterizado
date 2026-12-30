"""Prévia do sopro da Margot: o fogo do draco (efeito esp_sopro), maior e virado para cima.
Só a prévia: no jogo quem desenha é o Efeitos.gd/Rajada.gd, com os números de MARGOT. Aqui a mesma conta em Python.
Uso (~20 s): .venv/bin/python -B tools/sprites/margot_fogo.py <pasta previas/amanda>"""
import math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import margot_poses2 as M, margot_previa as V

QUENTE = ["#ffe896", "#f08c34", "#c44e28"]
SOPRA = 2.4               # segundos de jato; "espera" espalha as gotas nesse tempo, numa rajada só
JATO = {"tipo": "fogo", "cor": QUENTE, "tam": [6, 19], "vel": [300, 800], "leque": 34, "vida": [0.3, 0.64], "sobe": [0, 60], "freio": 3.6, "adiante": [30, 46], "frente": False}
RISCO = {"tipo": "risco", "cor": QUENTE, "tam": [20, 40], "vel": [560, 1000], "leque": 34, "vida": [0.2, 0.34], "freio": 4, "grosso": 2, "adiante": [44, 58], "frente": False}
ANTES = [       # a versão das bolinhas (só para comparar na folha)
    {"tipo": "fogo", "cor": QUENTE, "n": 190, "tam": [4, 8], "vel": [170, 420], "leque": 14, "vida": [0.16, 0.3], "sobe": [0, 40], "freio": 3.6, "adiante": [4, 16], "espera": [0, SOPRA], "frente": False},      # a base, fina, dentro da boca
    {**JATO, "n": 26, "espera": [0.04, 0.12]}, {**JATO, "n": 230, "espera": [0.12, SOPRA]},      # a primeira lufada cheia, como a do draco, e o jato
    {**RISCO, "n": 8, "espera": [0.04, 0.1]}, {**RISCO, "n": 60, "espera": [0.12, SOPRA]},
    {"tipo": "lasca", "cor": QUENTE, "n": 70, "tam": [1, 3], "vel": [260, 560], "leque": 46, "vida": [0.4, 0.8], "sobe": [20, 80], "grav": -10, "adiante": 40, "espera": [0.06, SOPRA], "frente": False}]
# "estica" liga a labareda corrida (lingua, abaixo): 0 = gota do draco, 1 = fita lisa. Os outros campos novos só valem com ela:
# fios: quantas fitas lado a lado; as gotas saem em fila, a tempo certo, cada uma na sua fita
# abre: s até a gota chegar ao tamanho cheio; beira: calor que as fitas de fora perdem em cada camada (o miolo claro fica no centro); onda: [px a 100 px de altura, comprimento em px, px por s que ela sobe]
LINGUA = {"tipo": "fogo", "cor": QUENTE, "n": 300, "tam": [10, 14], "vel": [640, 760], "leque": 20, "vida": [0.36, 0.64], "freio": 3.4, "adiante": [4, 8], "espera": [0, SOPRA], "frente": False,
          "estica": 1, "fios": 5, "abre": 0.2, "beira": [0, 0.22, 0.62], "onda": [5, 150, 380]}
RESTO = [{**RISCO, "cor": QUENTE[:2], "n": 26, "leque": 26, "espera": [0.06, SOPRA]},
         {"tipo": "lasca", "cor": QUENTE[:2], "n": 60, "tam": [1, 3], "vel": [200, 460], "leque": 46, "vida": [0.4, 0.8], "sobe": [20, 80], "grav": -10, "adiante": 120, "espera": [0.06, SOPRA], "frente": False}]
FLUIDO = [LINGUA] + RESTO        # a versão das fitas lisas (só para comparar na folha)
MARGOT = [{**LINGUA, "estica": 0.5, "n": 400, "tam": [9, 16], "leque": 22, "vida": [0.36, 0.62], "beira": [0, 0.16, 0.36]}] + RESTO      # o meio termo
CAMADAS = [(1.0, 0.0), (.74, .28), (.46, .52)]
CAMADAS_LINGUA = [(1.0, 0.0, 1.0), (.64, .2, .92), (.3, .5, .85)]      # com estica 1; com menos, lerp até CAMADAS. Parte do raio, calor que precisa, parte do comprimento
rgb = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
redondo = lambda v: math.floor(abs(v) + .5) * (1 if v >= 0 else -1)
lerp = lambda a, b, k: a + (b - a) * k


class Rajada:             # Efeitos._solta + Rajada._process/_draw
    def __init__(s, grupos, rumo, semente=3):
        s.parts = []; R = random.Random(semente); e = lambda v: R.uniform(*v) if isinstance(v, list) else float(v); base = math.atan2(rumo[1], rumo[0])
        for g in grupos:
            if "estica" in g: s.fitas(g, rumo, base, R); continue
            for _ in range(g["n"]):
                lq = math.radians(g.get("leque", 0)) / 2; a = base + R.uniform(-lq, lq); v = e(g["vel"]); ad = e(g.get("adiante", 0))
                s.parts.append(dict(tipo=g["tipo"], v=[math.cos(a) * v, math.sin(a) * v - e(g.get("sobe", 0))], p=[rumo[0] * ad, rumo[1] * ad], vida=e(g["vida"]), t=-e(g.get("espera", 0)), freio=g.get("freio", 0), grav=g.get("grav", 0), grosso=e(g.get("grosso", 1)), tam=e(g["tam"]), cor=rgb(R.choice(g["cor"])), tons=sorted(map(rgb, g["cor"]), key=lambda c: .2126 * c[0] + .7152 * c[1] + .0722 * c[2])))
    def fitas(s, g, rumo, base, R):      # nascimento da labareda corrida
        n, m = g["n"], g["fios"]; e0, e1 = g["espera"]; meio = math.radians(g["leque"]) / 2; e = lambda v: R.uniform(*v); solto = 1 - g["estica"]; sorte = lambda k: 1 + solto * R.uniform(-k, k)
        for i in range(n):
            f = i % m; nasce = e0 + (e1 - e0) * i / n; u = 2 * f / (m - 1) - 1                   # u: -1 a fita da esquerda, 1 a da direita
            bojo = .5 + .5 * math.sin(nasce * 17 + f * 2.4)                                      # cada fita engorda e afina no seu tempo: vira língua
            a = base + meio * (u + .22 * math.sin(nasce * 9 + f * 1.7) + solto * R.uniform(-.6, .6)); v = e(g["vel"]) * (1 - .16 * u * u) * sorte(.12); ad = e(g["adiante"])
            vida = lerp(*g["vida"], bojo) * (1 - .22 * abs(u)) * R.uniform(.94, 1.06) * sorte(.4); tam = lerp(*g["tam"], bojo) * (1 - .2 * abs(u)) * sorte(.36)
            if solto and i % 8 == 3: v *= 1 + .3 * solto; vida *= 1 + .5 * solto; tam *= 1 - .5 * solto       # as que se soltam no alto
            s.parts.append(dict(tipo="fogo", v=[math.cos(a) * v, math.sin(a) * v], p=[rumo[0] * ad, rumo[1] * ad], vida=vida, t=-nasce, nasce=nasce, freio=g["freio"], grav=0, tam=tam, lado=abs(u), fase=R.uniform(0, math.tau), g=g, tons=sorted(map(rgb, g["cor"]), key=lambda c: .2126 * c[0] + .7152 * c[1] + .0722 * c[2])))
    def lingua(s, p, c, ret):            # uma camada de uma gota corrida: gota do draco (E = 0) a fuso (E = 1), inclinada no rumo dela, na onda comum a todas
        g = p["g"]; E = g["estica"]; q = 1 - p["t"] / p["vida"]; raio, quer = [lerp(CAMADAS[c][k], CAMADAS_LINGUA[c][k], E) for k in (0, 1)]; comp = lerp(raio, CAMADAS_LINGUA[c][2], E)
        if q - g["beira"][c] * p["lado"] <= quer: return
        abre = min(1, p["t"] / g["abre"]); r = p["tam"] * (.22 + .78 * abre) * min(1, q * 1.7); anda = abs(p["v"][1]) * .024 * lerp(.45, 1, E)
        cima = (r * lerp(2.6 - 1.3 * q, 4.56 - 2.16 * q, E) + anda) * comp; baixo = (r * lerp(.8, 1.92, E) + anda) * comp; r *= raio
        if r < .5: return
        x, y = p["p"]; tomba = max(-.5, min(.5, p["v"][0] / (abs(p["v"][1]) + 1))); A, larga, corre = g["onda"]; T = p["t"] + p["nasce"]
        x += math.sin(p["t"] * 13 + p["fase"]) * r / raio * .55 * abre * (1 - E)                  # turbilhão: as gotas trocam de lugar dentro da massa
        for j in range(-int(cima), int(baixo) + 1):
            z = -j / cima if j < 0 else j / baixo; l = r * ((1 - z) * (1 + lerp(.4, .7, E) * z) if j < 0 else max(0, 1 - z * z) ** lerp(.5, 1, E)); h = max(0, -(y + j))
            o = A * min(2.2, h / 100) * math.sin((h - corre * T) * math.tau / larga)
            if j < 0: o += math.sin(z * 3 + p["fase"] + q * 6) * z * r * .7 * (1 - E)               # a ponta torce, como a do draco
            ret(redondo(x - tomba * j + o - l), redondo(y + j), redondo(l * 2) + 1, 1, p["tons"][c])
    def passa(s, dt):
        for p in s.parts:
            p["t"] += dt
            if p["t"] >= p["vida"] or p["t"] < 0: continue
            k = math.exp(-p["freio"] * dt); p["v"] = [p["v"][0] * k, p["v"][1] * k + p["grav"] * dt]; p["p"] = [p["p"][i] + p["v"][i] * dt for i in (0, 1)]
    def desenha(s, w, h, ox, oy):
        o = np.zeros((h, w, 4), np.float32)
        s.tiras = 0
        def ret(x, y, l, a, c, al=1.0):
            s.tiras += 1
            x0, y0 = int(x + ox), int(y + oy); f = o[max(0, y0):max(0, y0 + int(a)), max(0, x0):max(0, x0 + int(l))]
            if f.size: at = f[..., 3:]; na = al + at * (1 - al); f[..., :3] = (np.array(c, np.float32) * al + f[..., :3] * at * (1 - al)) / na; f[..., 3:] = na
        vivos = [p for p in s.parts if 0 <= p["t"] < p["vida"]]
        for c, (raio, quer) in enumerate(CAMADAS):
            for p in vivos:
                if "g" in p: s.lingua(p, c, ret); continue
                q = 1 - p["t"] / p["vida"]
                if p["tipo"] != "fogo" or q <= quer: continue
                r = p["tam"] * raio * min(1, .15 + q * 1.15); x, y = p["p"]; cor = p["tons"][min(c, 2)]
                if r < .8: ret(redondo(x), redondo(y), 1, 1, cor); continue
                alto = r * lerp(2.6, 1.3, q)
                for j in range(-int(alto), int(r * .8) + 1):
                    tor = 0
                    if j < 0: z = -j / alto; l = r * (1 - z) * (1 + z * .4); tor = math.sin(z * 3 + x * .7 + q * 6) * z * r * .5
                    else: l = math.sqrt(max(0, r * r - j * j * 1.5))
                    ret(redondo(x + tor - l), redondo(y + j), redondo(l * 2) + 1, 1, cor)
        for p in vivos:
            k = p["t"] / p["vida"]; x, y = p["p"]
            if p["tipo"] == "lasca": n = max(1, redondo(p["tam"])); ret(redondo(x), redondo(y), n, n, p["cor"], min(1, (1 - k) * 3))
            elif p["tipo"] == "risco":
                m = math.hypot(*p["v"]) or 1; c = p["tam"] * (1 - k * k); dx, dy = -p["v"][0] / m * c, -p["v"][1] / m * c; n = max(1, int(max(abs(dx), abs(dy)))); g = 1 if k > .55 else redondo(p["grosso"])
                m = np.zeros((h, w), bool)
                for i in range(n + 1): X, Y = redondo(x + dx * i / n) + ox, redondo(y + dy * i / n) + oy; m[max(0, Y):max(0, Y + g), max(0, X):max(0, X + g)] = True
                al = 1 - k * k; at = o[m][:, 3:]; na = al + at * (1 - al); o[m] = np.concatenate([(np.array(p["cor"]) * al + o[m][:, :3] * at * (1 - al)) / na, na], 1)
        o[..., 3] *= 255; return Image.fromarray(o.round().clip(0, 255).astype(np.uint8))
    def viva(s): return any(p["t"] < p["vida"] for p in s.parts)


if __name__ == "__main__":
    pasta = sys.argv[1]; t = M.limpa(M.fogo(1)); sopra = Image.fromarray(t.imagem()); enche = Image.fromarray(M.limpa(M.fogo(0)).imagem()); mx, my = M.MARGEM[:2]
    a, b, q = t.boca; bx, by = [round(a[i] * .28 + b[i] * .22 + q[i] * .5 + (mx, my)[i]) for i in (0, 1)]; by += 10; bx += 1
    # ---- quadros do sopro (0,04 s), atrás do desenho dela: a boca esconde a base do jato
    TOPO = 70; w, h = sopra.width, sopra.height + TOPO; ra = Rajada(MARGOT, (0, -1)); F = []; pico = 0
    while ra.viva():
        for _ in range(2): ra.passa(.02)
        F.append(ra.desenha(w, h, bx, by + TOPO)); pico = max(pico, ra.tiras)
    while not F[-1].getbbox(): F.pop()
    solido = np.array(sopra)[..., 3] > 0; mand = [np.flatnonzero(solido[y]) for y in range(h - TOPO)]; fora = []
    for i, f in enumerate(F):
        m = (np.array(f)[TOPO:, :, 3] > 0) & ~solido; fora.append(sum(int(m[y, :mand[y][0]].sum()) for y in range(by - 22, by + 30) if len(mand[y]) and mand[y][0] < bx - 4) + int(m[by:].sum()))
    caixa = [f.getbbox() for f in F]; print("quadros", len(F), "tiras por quadro", pico, "boca na pose", bx - mx, by - my, "altura", by + TOPO - min(c[1] for c in caixa if c), "larg", max(c[2] for c in caixa if c) - min(c[0] for c in caixa if c), "vivas", max(sum(0 <= p["t"] + k * .1 < p["vida"] for p in Rajada(MARGOT, (0, -1)).parts) for k in range(30)), "\nfogo escapando da boca:", fora)
    # ---- GIF
    cx, cy, cw = 70, by - 270, 390; ch = 402 + 12 - cy; chao = V.fundo(cw, ch); s = Image.new("L", (cw, ch))
    for x, y, p, r in ((90, 196, 82, 10), (234, 190, 44, 5)): ImageDraw.Draw(s).ellipse((x + mx - cx - p, y + my - cy - r, x + mx - cx + p, y + my - cy + r), fill=90)
    chao.paste((24, 26, 40, 255), (0, 0), s)
    def cena(pose, f=None, fundo=chao):
        c = fundo.copy(); z = Image.new("RGBA", (w, h))
        if f: z.alpha_composite(f)
        z.alpha_composite(pose, (0, TOPO)); c.alpha_composite(z.crop((cx, cy + TOPO, cx + cw, cy + TOPO + ch))); return c.convert("RGB")
    filme = [cena(enche), cena(sopra)] + [cena(sopra, f) for f in F] + [cena(sopra)]; tempos = [700, 80] + [40] * len(F) + [600]
    am = Image.new("RGB", (cw * 4, ch)); [am.paste(filme[k], (n * cw, 0)) for n, k in enumerate((6, 20, 40, len(F) - 4))]; pal = am.quantize(255, dither=0)
    g = [f.quantize(palette=pal, dither=0).resize((cw * 2, ch * 2), 0) for f in filme]; g[0].save(os.path.join(pasta, "margot_fogo.gif"), save_all=True, append_images=g[1:], duration=tempos, loop=0, disposal=1)
    # ---- folha: sequência em 1x; embaixo, 3x, o sopro do draco no tamanho dele e o da Margot
    fonte = ImageFont.truetype("DejaVuSans.ttf", 15); verde = Image.new("RGBA", (cw, ch), (118, 144, 94, 255)); LG, AL = 190, 330; lx = bx - cx - LG // 2 + 6
    corta = lambda f, y0=0: cena(sopra, f, verde).crop((lx, y0, lx + LG, y0 + AL))
    qs = [0, 1, 2, 3, 4, 5, 6, 8, 10, 14] + list(range(28, 38)) + [n for n in range(60, len(F), 1)][:10]; col = 10; lin = -(-len(qs) // col); P = 3
    o = Image.new("RGB", (12 + col * (LG + 4), lin * (AL + 4) + 40 + AL * P), (30, 30, 36)); d = ImageDraw.Draw(o); esc = lambda x, y, t: d.text((x, y), t, fill=(250, 248, 238), font=fonte, stroke_width=2, stroke_fill=(30, 30, 36))
    for n, i in enumerate(qs): X, Y = 8 + n % col * (LG + 4), 4 + n // col * (AL + 4); o.paste(corta(F[i]), (X, Y)); esc(X + 5, Y + 3, f"{i + 1}  ({(i + 1) * .04:.2f} s)")
    y = lin * (AL + 4) + 34
    velhos = []
    for g_ in (ANTES, FLUIDO): va = Rajada(g_, (0, -1)); [va.passa(.02) for _ in range(66)]; velhos.append(va.desenha(w, h, bx, by + TOPO)); print("tiras", va.tiras)
    for n, (tx, im) in enumerate((("bolinhas", corta(velhos[0])), ("agora: o meio termo", corta(F[32])), ("fluido", corta(velhos[1])))): X = 8 + n * (LG * P + 10); o.paste(im.resize((LG * P, AL * P), 0), (X, y)); esc(X + 4, y - 22, tx)
    o.save(os.path.join(pasta, "margot_fogo_quadros.png")); print(o.size, "gif", g[0].size, sum(tempos) / 1000, "s")
