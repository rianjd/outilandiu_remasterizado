"""Margot, primeira leva de animação: .venv/bin/python -B tools/sprites/margot_anima.py [pasta previas/amanda]
Cada quadro é a pose de margot_tracos.py riscada de novo com q (o que mudou); quadro igual não se repete na folha ("cells").
Grava images/sprites/margot (deitada), margot_sentada e margot_fumaca; com a pasta, também margot_anima2.gif e margot_anima2_quadros.png."""
import json, os, sys
import numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import margot_tracos as T
SPR = os.path.join(AQUI, "..", "..", "images", "sprites")
MD, MS = (24, 60, 10, 60), (80, 10, 10, 60)  # margem para desenhar, deitada e sentada; a célula é aparada depois
quarto = lambda v: round(v * 4) / 4
sobe = lambda u: .5 - .5 * np.cos(np.pi * np.clip(u, 0, 1))


def nuvem(im, bolas, tons):          # fumaça e poeira: manchas unidas, sem beira entre elas; tons = [(cor RGBA, recuo da luz)]
    y, x = np.indices((im.height, im.width)) + .5
    for cor, luz in tons:
        m = np.zeros((im.height, im.width), bool)
        for bx, by, r in bolas:
            if r - luz > .95: m |= (x - bx + luz * .5) ** 2 + (y - by + luz * .6) ** 2 <= (r - luz) ** 2
        c = np.zeros((im.height, im.width, 4), np.uint8); c[m] = cor; im.alpha_composite(Image.fromarray(c))


def ar(t, puxa, solta, total):       # 0 a 1: enche, segura, esvazia mais devagar e descansa
    return sobe(t / puxa) if t < puxa + .3 else 1 - sobe((t - puxa - .3) / solta)


# --- roteiro: (segundos, q). O que está na ponta chega depois: peito, cabeça, ponta da asa; meio da cauda, ponta da cauda
chaves = lambda t, *p: float(np.interp(t, *zip(*p)))
def macio(t, *p):                    # de chave em chave, saindo e chegando devagar
    for (a, x), (b, y) in zip(p, p[1:]):
        if t <= b: return x + (y - x) * float(sobe((t - a) / (b - a)))
    return p[-1][1]


def balanco(g, base, ponta, atraso=.7):
    """A onda da cauda em 12 trechos: g(t) = o gesto, de -1 a 1; cada trecho faz o mesmo gesto depois do anterior, a onda acelera
    para a ponta e o arco cresce de "base" a "ponta" graus. Volta uma função t -> graus."""
    u = np.arange(12) / 11; amp = u * (base + (ponta - base) * u ** 1.4); dt = atraso * (1 - (1 - u) ** 1.7)
    return lambda t: [round(float(a * g(t - d)), 1) + 0. for a, d in zip(amp, dt)]


gesto = lambda *p: lambda t: macio(t, *p) if t > 0 else 0.
def tempos(dur, *finos):             # passo de 0,1 s; 0,05 nos trechos finos
    t, L = 0., []
    while t < dur - 1e-6: p = .05 if any(a - 1e-6 <= t < b - 1e-6 for a, b in finos) else .1; L.append((round(t, 2), p)); t += p
    return L
pisca = lambda t, *c: min([1] + [0 if 0 <= t - x + 1e-6 < .1 else .5 for x in c if -.1 <= t - x + 1e-6 < .2])
def folego(t): return dict(sopro=quarto(3 * ar(t % 5, 1.8, 2.2, 5)), cab=(0, -1 if 1.4 <= t % 5 < 3.2 else 0))      # uma respiração de sono, 5 s


def dorme():                         # a ponta da cauda escorrega de leve com a respiração
    c = balanco(gesto((0, 0), (1.9, 1), (4.1, 0)), -1, -9); return [(p, dict(folego(t), cauda=c(t))) for t, p in tempos(5)]


def cauda():                         # variação de "dorme": a cauda se ajeita um pouco mais
    c = balanco(gesto((0, 0), (1.2, 1), (2.5, .1), (3.2, .4), (4.2, 0)), -3, -20); return [(p, dict(folego(t), cauda=c(t))) for t, p in tempos(5)]


def acorda():                        # abre o olho, enche o peito e o pescoço dobrado desdobra, levando a cabeça
    L = []; c = balanco(gesto((0, 0), (1.8, 0), (3.1, 1), (4.1, 0)), -2, -16)
    for t, p in tempos(5, (2., 3.6)):
        k = macio(t, (0, 0), (1.7, 0), (3.9, 1.025), (4.5, 1))
        L.append((p, dict(ergue=round(k, 3), olho=chaves(t, (.4, 0), (.6, .5), (.95, .5), (1., 0), (1.15, 0), (1.3, .5), (1.6, 1)), sopro=quarto(macio(t, (0, 0), (1.2, 0), (2.4, 3), (3.6, 3), (4.9, 0))),
                          gir=round(macio(t, (0, 0), (1.8, 0), (2.6, 3), (3.8, -2), (4.5, 0)), 1), cauda=c(t))))
    return L


def olha():                          # de cabeça alta: o pescoço verga, encara quem está à frente, pisca e volta
    L = []; c = balanco(gesto((0, 0), (1.3, 1), (2.6, .1), (3.4, .5), (4.2, 0)), -2, -16); D = [(0, 0), (.8, 0), (1.9, 1), (3.2, 1), (4.4, 0)]
    for t, p in tempos(5):
        L.append((p, dict(ergue=1., sopro=quarto(2 * ar(t, 1.8, 2.2, 5)), verga=round(22 * macio(t, *D), 1), gir=round(-11 * macio(t - .1, *D), 1), mira=-1 if .7 <= t < 3.4 else 0, olho=pisca(t, 2.7), cauda=c(t))))
    return L


def deita():                         # o caminho ao contrário: começa devagar, assenta o queixo, suspira e fecha o olho
    L = []; c = balanco(gesto((0, 0), (.6, 0), (2.1, 1), (4.2, 0)), -2, -16)
    for t, p in tempos(5, (.8, 2.4)):
        k = macio(t, (0, 1), (.3, 1), (2.6, 0))
        L.append((p, dict(ergue=round(k, 3), sopro=quarto(macio(t, (0, 0), (.9, 2), (2.3, 2), (3.8, 0))), gir=round(macio(t, (0, 0), (.5, 0), (1.4, -3), (2.5, 0)), 1), olho=chaves(t, (0, 1), (1.8, 1), (2.7, .5), (3., .5), (3.1, 0), (3.3, 0), (3.5, .5), (4., .5), (4.3, 0)), cauda=c(t))))
    return L


def sentada():                       # 7,5 s: duas respirações; a cauda ondula devagar; as asas acomodam no meio, a ponta depois do ombro
    L = []; f = lambda t: 2 * ar(t % 3.75, 1.4, 1.7, 3.75); asa = lambda t: macio(t, (0, 0), (3.1, 0), (3.8, 1), (4.2, 1), (4.8, -.25), (5.4, 0)); c = balanco(gesto((0, 0), (1.7, 1), (3.5, -.1), (4.9, .6), (6.6, 0)), 5, 26)
    for t, p in tempos(7.5):
        L.append((p, dict(sopro=quarto(f(t)), cab=round(f(t - .15)) if t >= .15 else 0, asa=(quarto(2.5 * asa(t)), quarto(7 * asa(t - .2))), cauda=c(t), olho=pisca(t, 2.9, 6.6))))
    return L


def quadro(pose, margem, q):
    im = Image.fromarray(pose({**q, "margem": margem}).imagem())
    return im


def folha(nome, pose, margem, ancora, acoes, **extra):
    cel, anims, feitos, bruto = [], {}, {}, {}
    for a, roteiro, laco in acoes:
        R = roteiro(); ids, tempos = [], []
        for s, q in R:
            k = json.dumps({c: v for c, v in q.items() if np.any(v) or c == "olho"}, sort_keys=True)
            if k not in feitos:
                im = quadro(pose, margem, q); b = im.tobytes()
                if b not in bruto: bruto[b] = len(cel); cel.append(im)
                feitos[k] = bruto[b]
            if ids and ids[-1] == feitos[k]: tempos[-1] += s * 10
            else: ids.append(feitos[k]); tempos.append(s * 10)
        anims[a] = {"frames": len(ids), "fps": 10, "loop": laco, "cells": ids, "times": [round(v, 2) for v in tempos]}
    q = [im.getbbox() for im in cel]; x, y = [min(b[i] for b in q) - 2 for i in (0, 1)]; cel = [im.crop((x, y, max(b[2] for b in q) + 2, max(b[3] for b in q) + 2)) for im in cel]
    pe = (margem[0] + ancora[0] - x, margem[1] + ancora[1] - y); grava(nome, cel, pe, anims, 12, **extra); return cel, anims, pe


def grava(nome, cel, ancora, anims, cols, **extra):
    w, h = cel[0].size; f = Image.new("RGBA", (w * cols, h * -(-len(cel) // cols)))
    for i, im in enumerate(cel): f.paste(im, (i % cols * w, i // cols * h))
    f.save(os.path.join(SPR, nome + ".png")); json.dump({"id": nome, "cell": [w, h], "anchor": list(ancora), "cols": cols, "anims": anims, **extra, "generated_by": "tools/sprites/margot_anima.py"}, open(os.path.join(SPR, nome + ".json"), "w"), ensure_ascii=False)
    print(nome, f.size, len(cel), "quadros", {a: len(v["cells"]) for a, v in anims.items()})


def fumaca():                        # o fio da narina: "dorme" (5 s, um por respiração, também serve à "cauda") e "bufa" (2,6 s, uma vez: solta o ar acordada); some encolhendo
    r = np.random.default_rng(5); jeito = r.uniform(-1, 1, (40, 3))
    def fio(t, sai, n, passo, vida, sobe_, puxa, grosso, abre):      # cada bolha sai, é levada para a frente, sobe, engorda e encolhe até sumir
        im = Image.new("RGBA", (64, 72)); B = []
        for j in range(n):
            idade = t - sai - j * passo; a, b, c = jeito[j]; v = vida * (1 + .12 * c)
            if 0 <= idade < v:
                u = idade / v; x = 55 - puxa * (1 + .15 * a) * (1 - np.exp(-1.7 * idade)) + abre * u * (1.1 * a + np.sin(2.6 * idade + j * .33)); y = 65 - sobe_ * idade * (.3 + .3 * idade) + abre * .6 * b * u
                B.append((x, y, (.9 + grosso * (1 + .35 * b) * liso1(u / .45)) * (1 - liso1((u - .45) / .55))))
        nuvem(im, B, [((128, 130, 138, 130), 0), ((172, 174, 182, 130), 1.)]); return im
    L = [fio(i / 10, 1.7, 16, .08, 1.75, 34, 10, 2.1, 3.6) for i in range(50)] + [fio(i / 10, 0, 18, .05, 1.5, 20, 22, 2.6, 8) for i in range(26)]
    grava("margot_fumaca", L, (55, 65), {"dorme": {"frames": 50, "fps": 10, "loop": True, "cells": list(range(50))}, "bufa": {"frames": 26, "fps": 10, "loop": False, "cells": list(range(50, 76))}}, 10); return L


def narina(k):                       # onde fica a narina, contada do (0, 0) dela: deitada (k = 0) ou de cabeça alta
    x, y = T.gira(T.linha_pescoco(0)[-1], T.linha_pescoco(k)[-1], 16 * k)(15, 77); return [round(x) - 104, round(y) - 56]


liso1 = lambda u: float(T.liso(u, 0, 1))


if __name__ == "__main__":
    d = folha("margot", T.dormindo, MD, (104, 56), [("dorme", dorme, True), ("cauda", cauda, False), ("acorda", acorda, False), ("olha", olha, True), ("deita", deita, False)], narina=narina(0), narina_alta=narina(1))
    s = folha("margot_sentada", T.sentada, MS, (107, 194), [("sentada", sentada, True)])
    f = fumaca()
    if len(sys.argv) > 1:
        import margot_anima_previa as V
        r = (sys.argv[1], d, s, f, (narina(0), narina(1))); V.confere(*r[:3]); V.prancha(*r)
        if len(sys.argv) < 4: V.previa(*r)
