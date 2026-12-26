#!/usr/bin/env python3
"""Folhas da morte e do desmaio, à parte das folhas de sempre: images/sprites/morte/<corpo> e morte/<camada>, uma para cada corpo e cada
peça de images/sprites/ e equip/. O jogo só as abre quando alguém cai (scripts/common/Queda.gd).
Animações: death_<direção>, desmaio_<direção> e respira_<direção> (o desmaiado, em laço). No .json, além do de sempre:
- sombra: a de cada quadro, [x, y, raio maior, raio menor, giro, altura no ar];
- eventos: animação -> quadro -> [[efeito (efeitos.json), força, x, y, altura], ...];
- tons: [cor da folha, cor de que ela saiu, para onde foi, quanto]: quem apaga ou desbota ao cair, na cor de cada indivíduo.
Uso: python tools/sprites/mortes_grava.py [corpo ou criatura ...]   (sem nada: todos)"""
import json
import os
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi as C  # noqa: E402
import estilos as E  # noqa: E402
import mortes as M  # noqa: E402
import mortes_anao as A  # noqa: E402
import mortes_outros as O  # noqa: E402
import mortes_povos as P  # noqa: E402
import numpy as np  # noqa: E402
from estilos_grava import _png  # noqa: E402
from PIL import Image  # noqa: E402

RAIZ = os.path.normpath(os.path.join(C.OUT_DIR, "morte"))
OITO = ("down", "down_left", "left", "up_left", "up", "up_right", "right", "down_right")
QUATRO = ("down", "left", "right", "up")
RESPIRA = 4                                                     # quadros do fim do desmaio que se repetem
CLASSES = {**P.POVOS, **O.OUTROS}
NO_CORPO = {"armor": "", "shield": "", "helmet": "cabeca"}      # o resto é arma: escapa da mão


# ─── A folha ─────────────────────────────────────────────────────────────────

def sombra(a, pe):
    """A do corpo sem a arma: a faixa que toca o chão; no ar, a do que está em cima."""
    ys, xs = np.nonzero(a[..., 3] > 125)
    baixo, alto = ys.max(), ys.max() - ys.min()
    x0, x1 = np.percentile(xs[ys > baixo - 9], [1, 99])
    r, voa = max(5.0, (x1 - x0) / 2 + 1), pe[1] - baixo
    y, ar = (0, voa) if voa > 5 else (min(0, -voa) - (0 if alto > 20 else 2), 0)
    return [round(float(v), 1) for v in ((x0 + x1) / 2 + 0.5 - pe[0], y, r, max(2.6, r * (0.30 if alto > 20 else 0.36)), 0, ar)]


def eventos(est, k, pesado=False):
    out = []
    if est.get("po"):
        x, z, f = est["po"]
        out.append(["corpo_pesado" if est.get("treme") else "corpo_cai", f, round(x * 1.5 * k, 1), round(z * 0.65 * k + 1, 1), 0])
    if est.get("fx"):
        out.append([est["fx"][0], 1, est["fx"][1] * (-1 if est.get("outro") else 1), 0, est["fx"][2]])
    return out


def folha(nome, cenas, passo, pe, meta):
    """cenas: {"death_left": [(tempo, imagem, sombra ou None, eventos), ...]}. Cada célula entra uma vez só; quadros iguais em todas as
    direções não gastam nada."""
    telas = [np.asarray(im) for l in cenas.values() for _, im, *_ in l]
    junto = np.maximum.reduce([t[..., 3] for t in telas])
    if not junto.any():
        return 0
    ys, xs = np.nonzero(junto)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    w, h = int(x1 - x0), int(y1 - y0)
    cels, anims, somb, evs = {}, {}, {}, {}
    for anim, l in cenas.items():
        cs = []
        for _, im, *_ in l:
            c = np.array(im)[y0:y1, x0:x1]
            c[c[..., 3] == 0] = 0
            cs.append(cels.setdefault(c.tobytes(), len(cels)))
        partes = [(anim, 0, len(l), False)]
        if anim.startswith("desmaio"):
            partes = [(anim, 0, len(l) - RESPIRA, False), (anim.replace("desmaio", "respira"), len(l) - RESPIRA, len(l), True)]
        for n, a, b, laco in partes:
            anims[n] = {"frames": b - a, "fps": round(1 / passo, 3), "loop": laco, "times": [q[0] for q in l[a:b]], "cells": cs[a:b]}
            if l[0][2]:
                somb[n] = [q[2] for q in l[a:b]]
            ev = {str(i): q[3] for i, q in enumerate(l[a:b]) if q[3]}
            if ev and l[0][2]:
                evs[n] = ev
    cols = max(1, round((len(cels) * h / w) ** 0.5))
    out = np.zeros((h * -(-len(cels) // cols), w * cols, 4), np.uint8)
    for b, k in cels.items():
        out[k // cols * h:(k // cols + 1) * h, k % cols * w:(k % cols + 1) * w] = np.frombuffer(b, np.uint8).reshape(h, w, 4)
    p = os.path.join(RAIZ, nome)
    _png(out, p + ".png")
    m = {"id": "morte/" + nome, "cell": [w, h], "anchor": [int(pe[0] - x0), int(pe[1] - y0)], "cols": cols, "anims": anims, **meta}
    if somb:
        m.update(sombra=somb, eventos=evs)
    with open(p + ".json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(m, f, separators=(",", ":"))
    return os.path.getsize(p + ".png")


# ─── Quem cai ────────────────────────────────────────────────────────────────

def ha(nome):
    return os.path.exists(os.path.join(C.OUT_DIR, nome + ".json"))


def corpos():
    """(folha, espécie, estágio, elemento, roupa) de cada corpo de gente que o jogo tem."""
    for sid, spec in C.SPECIES.items():
        for st in range(1, spec["stages"] + 1) if sid not in C.GOBLINS and sid != "anao" else ():
            for el in C.elementos(sid):
                for of in (None, *C.OUTFITS.get(sid, {})):
                    bid = C.body_id(sid, st, el) + ("_" + of if of else "")
                    if ha(bid):
                        yield bid, sid, st, el, of


def rig_de(sid, st, el, of, peca=0):
    if sid in CLASSES:
        return P.boneco(sid, st, el, of, peca)
    r = C.SPECIES[sid]["make"](st)
    if of:
        C.OUTFITS[sid][of](r)
    return M.solta(r)


def passo_de(sid):
    return CLASSES[sid].passo if sid in CLASSES else 0.1


def filma(rig, jogos, vistas=OITO, faz=("death", "desmaio")):
    """{animação: [(tempo, estado, [imagens])]}"""
    return {"%s_%s" % (a, v): list(M.cenas(rig, v, jogos, a == "desmaio")) for a in faz for v in vistas}


def do_corpo(filme, k, i=0, nu=0):
    return {a: [(t, ims[i], sombra(np.asarray(ims[nu]), C.FOOT_PX), eventos(est, k)) for t, est, ims in l] for a, l in filme.items()}


def da_peca(antes, depois):
    """Só o que a peça mudou."""
    return {a: [(t, C._diff(x, y), None, None) for (t, x), (_, y) in zip(antes[a], depois[a])] for a in antes}


def ims(filme, i=0):
    return {a: [(t, q[i]) for t, _, q in l] for a, l in filme.items()}


def meta_de(rig):
    tons = getattr(rig.povo, "tons", {}) if rig.povo else {}
    x = lambda c: "%02x%02x%02x" % tuple(c)
    return {"tons": [[x(n), x(de), x(alvo), k] for n, (de, alvo, k) in tons.items()]} if tons else {}


def ergue(povo):
    """Quem foi escrito com o cajado de pé na mão, com outra arma: ela aponta para o chão, como a de todo mundo."""
    def muda(q):
        g = q.get("gume")
        return dict(q, gume=(-0.75, -0.6, 0.1)) if g and not q.get("arma") and g[1] > 0.85 else q
    povo.base = muda(povo.base)
    povo.morte, povo.desmaio = ([(t, muda(q)) for t, q in l] for l in (povo.morte, povo.desmaio))


# ─── Tarefas (uma por processo) ──────────────────────────────────────────────

def tarefa(t):
    n = 0
    k = lambda r: r.o["leg_top"] / 4.8
    if t[0] == "corpo":                                         # o corpo e os cabelos dele
        _, bid, sid, st, el, of = t
        traco = E.PECAS.get(sid)
        rig = rig_de(sid, st, el, of, None if traco else 0)
        cab = {}
        if rig.o.get("hair_layer"):
            cab = {"hair_" + bid: C.draw_hair, **{f"hair_{bid}_{e}": C.hair_style_fn(e) for e in C.hair_styles(sid, rig)}}
            cab = {n_: f for n_, f in cab.items() if ha("equip/" + n_)}
        filme = filma(rig, [{}] + [{"cabelo": (f, "cabeca")} for f in cab.values()])
        n += folha(bid, do_corpo(filme, k(rig)), passo_de(sid), C.FOOT_PX, meta_de(rig))
        nu = ims(filme)
        for i, nome in enumerate(cab):
            n += folha(nome, da_peca(nu, ims(filme, i + 1)), passo_de(sid), C.FOOT_PX, {})
        for i, (oid, *_) in enumerate(traco["opcoes"] if traco else ()):
            nome = f"{traco['traco']}_{bid}_{oid}"
            if ha("equip/" + nome):
                r = rig_de(sid, st, el, of, i)
                n += folha(nome, da_peca(nu, ims(filma(r, [{}]))), passo_de(sid), C.FOOT_PX, meta_de(r))
    elif t[0] == "itens":                                       # os itens, no corpo de referência da espécie
        _, sid, chaves = t
        for cajado in (True, False):
            qs = [c for c in chaves if (C.ITEMS[c]["kind"] == "staff") == cajado]
            if qs:
                rig = rig_de(sid, 1, None, None)
                if rig.povo and not cajado:
                    ergue(rig.povo)
                filme = filma(rig, [{}] + [{"item": (C.ITEMS[c]["draw"], NO_CORPO.get(C.ITEMS[c]["kind"], "arma"))} for c in qs])
                for i, c in enumerate(qs):
                    n += folha(f"{c}_{sid}", da_peca(ims(filme), ims(filme, i + 1)), passo_de(sid), C.FOOT_PX, {})
    elif t[0] == "anao":
        cams = [c[:-5] for c in sorted(os.listdir(os.path.join(C.OUT_DIR, "equip"))) if c.endswith("_anao.json")]
        L = [("%s_%s" % (a, v), v, a == "desmaio") for a in ("death", "desmaio") for v in OITO]
        n += folha("anao", {a: [(q, im, sombra(np.asarray(im), C.FOOT_PX), eventos(e, 1)) for q, im, e in A.quadros(v, d)] for a, v, d in L}, A.PASSO, C.FOOT_PX, {})
        for c in cams:
            it = C.ITEMS.get(c[:-5])
            solta = it["draw"] if it and it["kind"] not in NO_CORPO else None
            n += folha(c, {a: [(q, im, None, None) for q, im, _ in A.quadros(v, d, c, solta)] for a, v, d in L}, A.PASSO, C.FOOT_PX, {})
    elif t[0] == "goblin":
        sid = t[1]
        rig = P.boneco(sid)
        filme = filma(rig, [{"arma": (C.GOBLINS[sid]["arma"], "arma")}, {}], faz=("death",))
        n += folha(sid, do_corpo(filme, k(rig), 0, 1), passo_de(sid), C.FOOT_PX, meta_de(rig))
    else:                                                       # ogro e minotauro: 4 direções, como a folha deles
        import minotauro_morte
        import ogro_morte
        sid = t[1]
        m, passo, pe = {"ogre": (ogro_morte, 0.11, (110, 115)), "minotaur": (minotauro_morte, 0.12, (130, 150))}[sid]
        cenas = {}
        for v in QUATRO:
            l = cenas["death_" + v] = []
            for tempo, est in m.passos(v):
                com, nu = m.desenha(v, est)
                po = est["po"] and (est["po"][0] / 1.5, 0, est["po"][1])
                l.append((tempo, com, sombra(np.asarray(nu), pe), eventos(dict(est, po=po), 1)))
        n += folha(sid, cenas, passo, pe, {})
    return t[:3], n


def tarefas(quais):
    out = [("corpo", *c) for c in corpos()]
    for sid in C.SPECIES:
        chaves = [c for c in C.ITEMS if ha(f"equip/{c}_{sid}")]
        if chaves and sid != "anao":
            out += [("itens", sid, chaves[i::3]) for i in range(3) if chaves[i::3]]
    out += [("anao",)] + [("goblin", s) for s in C.GOBLINS] + [("bicho", s) for s in ("ogre", "minotaur")]
    return [t for t in out if not quais or set(t[:3:1] if t[0] != "itens" else t[1:2]) & set(quais)]


if __name__ == "__main__":
    os.makedirs(RAIZ, exist_ok=True)
    fila = tarefas(sys.argv[1:])
    with Pool(int(os.environ.get("PROCESSOS", 4))) as piscina:
        soma = 0
        for i, (quem, n) in enumerate(piscina.imap_unordered(tarefa, fila), 1):
            soma += n
            print(f"{i}/{len(fila)} {quem[:2]} {n / 1024:.0f} KB, {soma / 1048576:.1f} MB ao todo", flush=True)
