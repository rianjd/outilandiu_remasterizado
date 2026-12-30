#!/usr/bin/env python3
"""Folhas da Margot no formato de images/sprites (PNG + JSON). Uso, em tools/sprites:
     ../../.venv/bin/python -B margot_folhas.py <pasta> [margot|margot_presa|margot_voo ...]
margot = deitada e livre; margot_presa = na corrente, com geada; margot_voo = levanta voo e voa (margot_voo_sombra = a sombra, mesma célula);
margot_fogo = o sopro, mesma origem da folha margot. (0, 0) = meio da cama; no voo, o chão embaixo do corpo."""
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image

import margot as M

S = lambda t: math.sin(math.tau * t)
CHEIO = lambda t: .5 - .5 * math.cos(math.tau * t)                            # 0 -> 1 -> 0


def mistura(a, b, t):
    """Pose no caminho de a para b."""
    a, b = ({**M.BASE, **k} for k in (a, b))
    f = lambda x, y: tuple(f(u, v) for u, v in zip(x, y)) if isinstance(x, tuple) else x + (y - x) * t
    pa, pb = a["pesc"], b["pesc"]
    r = {k: f(a[k], b[k]) for k in a if k != "pesc"}
    if pa or pb:
        chao = ((10, 76, 17, 14.5), (-18, 76, 19, 18), (-46, 68, 22, 24))      # o pescoço deitado, visto como se fosse erguido
        r["pesc"] = f(pa or chao, pb or chao)
        r["vini"] = .265 if t > 0 else a["vini"]
    return r


def respira(pose, n, alto=1.0, olho=None):
    """O peito enche e a cabeça acompanha um pouco depois."""
    q = []
    for i in range(n):
        t = i / n
        c = {**M.BASE, **pose}
        x, y, h = c["cab"]
        d = dict(ar=2.0 * CHEIO(t), cab=(x, y, h + alto * CHEIO(t - .12)), orelha=c["orelha"] - .10 * CHEIO(t - .2))
        if olho:
            d["olho"] = olho[i]
        q.append((1, {**pose, **d}))
    return q


def cauda(base, abre):
    """Duas batidas: sobe devagar, segura no alto, cai num quadro só. abre = quanto o olho abre para responder."""
    alt = (0, 7, 20, 31, 35, 0, 5, 1, 10, 25, 33, 0, 4, 0)
    tempo = (2, 1, 1, 1, 2, 1, 1, 2, 1, 1, 2, 1, 1, 4)
    o0 = {**M.BASE, **base}["olho"]
    q = []
    for i, (h, t) in enumerate(zip(alt, tempo)):
        k = min(1, i / 3) if i < 12 else (.8, .45)[i - 12]
        x, y, z = {**M.BASE, **base}["cab"]
        q.append((t, {**base, "cauda": float(h), "olho": o0 + (abre - o0) * k, "ar": .6 if i in (5, 11) else 0.0, "cab": (x, y, z + 2 * k + (1 if i in (5, 11) else 0)), "orelha": {**M.BASE, **base}["orelha"] * (1 - .5 * k) - .25 * k * (abre > .7)}))
    return q


def acoes():
    P = M.POSES
    pisca = lambda n, k: [.55 if i == k - 1 or i == k + 1 else 0 if i == k else 1.0 for i in range(n)]
    A = dict(quadros=None, fps=8, loop=False, hit=None)
    m = {}
    m["dorme"] = {**A, "quadros": respira(P["dorme"], 10), "fps": 5, "loop": True}
    m["ergue"] = {**A, "quadros": [(2, {**P["dorme"], "olho": .5}), (1, {**mistura(P["dorme"], P["baixo"], .16), "olho": .6}), (1, mistura(P["dorme"], P["baixo"], .48)), (1, mistura(P["dorme"], P["baixo"], .82)), (1, mistura(P["dorme"], P["baixo"], 1.05)), (1, P["baixo"])], "fps": 9}
    for d, k in (("baixo", 5), ("esq", 3), ("dir", 6)):
        m[f"olha_{d}"] = {**A, "quadros": respira(P[d], 8, 1.4, pisca(8, k)), "fps": 5, "loop": True}
    for d in ("esq", "dir"):
        m[f"vira_{d}"] = {**A, "quadros": [(1, mistura(P["baixo"], P[d], t)) for t in (.18, .55, .88)], "fps": 10}
    m["cauda"] = {**A, "quadros": cauda(P["dorme"], .85), "fps": 11, "hit": [5, 11]}
    alto = dict(P["sopro"])
    enche = {**mistura(P["baixo"], P["sopro"], .35), "pitch": -.05, "boca": 0.0, "peito": .30, "ar": 2.5}
    sol = lambda i: {**alto, "yaw": alto["yaw"] + .03 * (-1) ** i, "peito": .22 - .05 * i, "ar": 1.5 - .5 * i, "boca": .42 + .05 * (i % 2)}
    m["sopro"] = {**A, "quadros": [(1, P["baixo"]), (1, mistura(P["baixo"], enche, .5)), (2, enche), (3, {**enche, "peito": .36, "ar": 3.2, "olho": .7}), (1, {**mistura(enche, alto, .6), "olho": .7}), *[(1, sol(i)) for i in range(6)],
                                  (2, {**alto, "boca": .15, "peito": 0.0}), (1, mistura(alto, P["baixo"], .55)), (2, P["baixo"])], "fps": 9, "hit": 5}
    p = {}
    p["triste"] = {**A, "quadros": respira(P["triste"], 10, .8, [.55, .55, .55, .5, .3, 0, 0, .3, .5, .55]), "fps": 4, "loop": True}
    p["cauda"] = {**A, "quadros": cauda(P["triste"], .95), "fps": 11, "hit": [5, 11]}
    v = {}
    dec = [(.10, .0, .15, 1, 0, 0, 1), (.45, .1, .45, 1, .35, 0, 1), (.90, .1, .85, 1, .8, 0, 1), (1.05, -.1, 1, 1, 1, 0, 3), (.35, .55, 1, 1, .3, 0, 1), (-.45, .5, 1, .35, 0, 8, 1), (-.80, .15, 1, 0, 0, 24, 1), (-.35, -.45, 1, 0, 0, 33, 1),
           (.35, -.5, 1, 0, 0, 37, 1), (.92, -.1, 1, 0, 0, 40, 2), (.30, .55, 1, 0, 0, 50, 1), (-.45, .5, 1, 0, 0, 68, 1), (-.80, .1, 1, 0, 0, 86, 1)]
    v["decola_down"] = {**A, "quadros": [(t, dict(yaw=0.0, bate=b, ponta=o, abre=a, pisa=float(g), agacha=float(c), empina=.10 * (c > 0) + .16 * (h > 0), alto=h, onda=i * .5)) for i, (b, o, a, g, c, h, t) in enumerate(dec)], "fps": 9, "hit": 5}
    for d, y in (("down", 0), ("left", -math.pi / 2 + .12), ("right", math.pi / 2 - .12), ("up", math.pi)):
        q = []
        for i in range(8):
            f = i / 8
            u = f / .44 * .5 if f < .44 else .5 + (f - .44) / .56 * .5         # desce em 3,5 quadros, sobe em 4,5
            q.append((1, dict(yaw=y, bate=.12 + .80 * math.cos(math.tau * u), ponta=.58 * S(u), abre=1 - .16 * max(0, -S(u)), alto=90 - 7 * math.cos(math.tau * u + .6), onda=math.tau * f, cauda=.12 * S(f), pitch=.10 + .05 * S(f))))
        v[f"voa_{d}"] = {**A, "quadros": q, "fps": 10, "loop": True}
    return dict(margot=m, margot_presa=p, margot_voo=v)


def quadro(t):
    voo, pose = t
    if not voo:
        b = M.deitada(**pose)
        return M.pinta(b), b.boca
    alto = pose.pop("alto")
    s = M.voando(**{**pose, "sombra": True}).fim()
    a = np.zeros_like(s)
    a[s[..., 3] > 0] = (22, 26, 34, 255)
    return M.voando(**pose).fim(), alto, a


def grava(pasta, nome, ac, quadros, ox, oy, mais):
    tudo = np.any([q[..., 3] > 0 for l in quadros.values() for q in l], 0)
    y, x = np.nonzero(tudo)
    assert x.min() > 0 and y.min() > 0 and x.max() < tudo.shape[1] - 1 and y.max() < tudo.shape[0] - 1, f"{nome}: cortou na borda"
    x0, y0, x1, y1 = mais.pop("caixa", None) or (x.min() - 1, y.min() - 1, x.max() + 2, y.max() + 2)
    cw, ch = int(x1 - x0), int(y1 - y0)
    im = np.zeros((ch * len(quadros), cw * max(map(len, quadros.values())), 4), np.uint8)
    anims = {}
    for r, (a, l) in enumerate(quadros.items()):
        for k, q in enumerate(l):
            im[r * ch:(r + 1) * ch, k * cw:(k + 1) * cw] = q[y0:y1, x0:x1]
        e = ac[a]
        anims[a] = dict(row=r, frames=len(l), fps=e["fps"], loop=e["loop"], times=[t for t, _ in e["quadros"]], **({"hit": e["hit"]} if e["hit"] is not None else {}))
    os.makedirs(pasta, exist_ok=True)
    Image.fromarray(im).save(os.path.join(pasta, nome + ".png"), optimize=True)
    json.dump(dict(id=nome, cell=[cw, ch], anchor=[int(ox - x0), int(oy - y0)], anims=anims, **mais), open(os.path.join(pasta, nome + ".json"), "w"))
    print(nome, im.shape[1::-1], "célula", cw, ch, "quadros", sum(map(len, quadros.values())), flush=True)
    return x0, y0, x1, y1


def fogo(boca, n=9, w=260, h=330, ox=130, oy=310):
    """O sopro para cima: massa de borda escura e miolo claro (como as labaredas de efeitos.json); nasce fino na boca, abre, e as línguas de cima se soltam e encolhem."""
    CORES = ((132, 48, 42), (196, 78, 46), (240, 140, 52), (255, 216, 124))
    rng, solta = np.random.default_rng(3), []
    for i in range(130):
        solta.append((rng.random() * .66, .42 + rng.random() * .30, rng.normal() * .17, 330 + rng.random() * 170, rng.random()))
    yy, xx = np.mgrid[0:h, 0:w]
    out = []
    for f in range(n):
        agora, camada = (f + .8) / 9, np.zeros((h, w), int)
        for nasce, vida, ang, vel, k in solta:
            t = (agora - nasce) / vida
            if not 0 <= t < 1:
                continue
            s = agora - nasce
            d = vel * s * (1 - .75 * s)                                       # perde força no alto
            x = ox + math.sin(ang + .10) * d + 5 * math.sin(k * 40 + s * 14) * t
            y = oy - math.cos(ang) * d
            r = (3 + 25 * t ** .7 * (1 - .4 * k)) * (1 if t < .5 else (1 - t) * 2) ** .8
            q = np.hypot(xx - x, (yy - y) * .86)
            for c, (e, ate) in enumerate(((1, 1), (.80, .92), (.56, .70), (.34, .45))):
                if t < ate:
                    camada[q < r * e] = np.maximum(camada[q < r * e], c + 1)
        a = np.zeros((h, w, 4), np.uint8)
        for c, cor in enumerate(CORES, 1):
            a[camada == c] = cor + (255,)
        out.append(a)
    return out, ox - boca[0], oy - boca[1]


def main(pasta, *so):
    with Pool(int(os.environ.get("PROCESSOS", 2))) as pool:
        for nome, ac in acoes().items():
            if so and nome not in so:
                continue
            voo = nome == "margot_voo"
            res = iter(pool.map(quadro, [(voo, dict(p)) for e in ac.values() for _, p in e["quadros"]], chunksize=2))
            r = {a: [next(res) for _ in e["quadros"]] for a, e in ac.items()}
            ims = {a: [q[0] for q in l] for a, l in r.items()}
            if voo:
                cx = grava(pasta, nome, ac, {a: [np.maximum(q[0], q[2] * 0) for q in l] for a, l in r.items()}, M.VOX, M.VOY, dict(alto={a: [q[1] for q in l] for a, l in r.items()}, sombra_folha="margot_voo_sombra", sombra_alfa=[.34, .16]))
                grava(pasta, nome + "_sombra", ac, {a: [q[2] for q in l] for a, l in r.items()}, M.VOX, M.VOY, {})
                continue
            bate = [round(v) for v in M.volta(1.10)]
            grava(pasta, nome, ac, ims, M.OX, M.OY, dict(batida=[bate[0], bate[1] + M.DESCE], boca={"sopro": r["sopro"][6][1]} if "sopro" in r else {}))
            if "sopro" in r:
                fs, x, y = fogo(r["sopro"][6][1])
                grava(pasta, "margot_fogo", {"sopro": dict(fps=9, loop=False, hit=None, quadros=[(1, 0)] * len(fs))}, {"sopro": fs}, x, y, dict(comeca=5))


if __name__ == "__main__":
    main(*sys.argv[1:])
