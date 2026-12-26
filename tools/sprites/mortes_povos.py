#!/usr/bin/env python3
"""A morte e o desmaio de cada povo, pela tabela aprovada. O corpo solto é o de mortes.py; aqui fica só o que é de cada um.

Cada queda é escrita uma vez, vista de lado; as outras 7 direções saem dela girando o corpo (Povo.OITO) e espelhando.
"""
import math

import chibi
import mortes as M
from chibi import _norm
from mortes import DE_PE, DESMAIO, QUEDAS, Caido, Elipse, Mundo, Quadro, _add_m as add, _lerp_m as mix, mul

LADO = QUEDAS["left"][0]
CABECA = {"rocha_cabeca", "brasa_cabeca", "chama", "veu", "bordado", "disco", "cobra_hood", "snake_face", "elf_ears", "fairy_crown", "fairy_tiara",
          "fairy_folhas", "draco_dorso", "draco_focinho", "draco_olhos", "draco_orelhas", "draco_curvo", "newt_gills", "fin_ears", "sail_fin", "tres_chifres", "shell_dome", "antlers", "leaf_mane",
          "resin_hair", "bat_ears", "night_mask", "ice_cap", "ice_crown", "beast_head", "beast_ears", "silver_hair", "moon_crest", "musgo_cabeca", "cogumelos", "cabeca_metal", "engrenagens", "casco_partido",
          "cacos", "lenco_couro", "chapeu_couro", "cara_urso", "touca", "aro", "bird_head", "crista_leque", "orelhas_longas", "boca_dente", "nariz_longo", "<lambda>", "focinho", "orelhas_cone", "orelhas_folha",
          "bochecha", "listras", "orelhas_redondas", "galhos", "tromba", "cerdas", "capa_cabeca", "crista_ferro", "pena_gorro", "venda", "chapeu_torto", "chifres_osso", "pintura", "coroa", "beard"}


def nome(fn):
    """O nome da peça; a que sai de uma função que recebe medidas leva o nome dela."""
    q = getattr(fn, "peca", None) or fn.__qualname__.split(".")[0]
    if q == "marks":                                        # pintas: na cabeça ou no tronco
        return "listras" if any(w[0] == "head" for w in dict(zip(fn.__code__.co_freevars, (c.cell_contents for c in fn.__closure__)))["where"]) else "marks"
    return "<lambda>" if q in ("<lambda>", "") else q


def muda_formas(formas, ponto, kx=1.0, ky=1.0):
    """Leva as formas já na tela para outro lugar (ponto: (x, y) -> (x, y)) e muda o tamanho delas."""
    for f in formas:
        if isinstance(f, chibi.Ellipse):
            c = f.c
            f.c = ponto(c)
            if getattr(f, "minus", None):
                f.minus = (ponto(f.minus[0]), f.minus[1] * kx, f.minus[2] * ky)
            f.rx, f.ry = f.rx * kx, f.ry * ky
            if hasattr(f, "S"):
                f.S = (f.S[0] * kx * kx, f.S[1] * kx * ky, f.S[2] * ky * ky)
        elif isinstance(f, chibi.Capsule):
            f.a, f.b, f.r = ponto(f.a), ponto(f.b), max(0.3, f.r * min(kx, ky) ** 0.5)
        else:
            f.pts = [ponto(q) for q in f.pts]
            if isinstance(f, chibi.Tube):
                f.radii = [max(0.3, r * min(kx, ky) ** 0.5) for r in f.radii]
    return formas


def cor(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def na_cabeca(fn):
    def f(rig, pose):
        antes, rig.F, rig.F0 = (rig.F, rig.F0), rig.H, rig.H
        try:
            fn(rig, pose)
        finally:
            rig.F, rig.F0 = antes
    return f


class Povo:
    OITO = {"left": ("left", 0, 0, 0), "down_left": ("left", 0, 24, 0), "down": ("left", 45, 32, 0), "up": ("left", -135, -40, 0), "up_left": ("left", -90, -22, 0),
            "right": ("left", 0, 0, 1), "down_right": ("left", 0, 24, 1), "up_right": ("left", -90, -22, 1)}
    base, morte, desmaio, igual, passo, arma = LADO, (), (), 5, 0.1, None

    def queda(self, vista, desmaio):
        lista = list(self.morte[:self.igual]) + list(self.desmaio) if desmaio else self.morte
        _, pe, deitado, _ = self.OITO[vista]
        out, chao = [], 0.0
        for t, muda in lista:                               # escrita na tela da vista de lado, a arma caída fica sempre do lado de quem olha
            chao = muda.get("chao", chao)
            if muda.get("arma") or out and out[-1][1].get("arma_"):
                ant = out[-1][1].get("arma_") if out else None
                a, g = (muda.get("arma") or ant[0]), (muda.get("gume") or ant[1])
                volta = M.gira({"arma": a, "gume": g}, min(0, 34 - (pe + (deitado - pe) * chao)) if pe >= 0 else -(pe + (deitado - pe) * chao) + 8)
                muda = dict(muda, arma=volta["arma"], gume=volta["gume"], arma_=(a, g))
            out.append((t, muda))
        return self.base, out

    def veste(self, rig, est):
        rig.o["pal"] = dict(rig.o["pal"])
        rig.o["extras"] = tuple(self.no_lugar(f, est) for f in self.pecas(rig, est) if f)

    def no_lugar(self, f, est):
        """A peça da cabeça vira com ela; a que define o povo (SAI) ainda passa por `traco`."""
        def com_traco(rig, pose):
            n = len(rig.out)
            f(rig, pose)
            rig.out[n:] = self.traco(rig, est, rig.out[n:])

        def rente(rig, pose):
            rig.rente = 1.4 if est["chao"] > 0.7 else 0.0
            f(rig, pose)
            rig.rente = 0.0
        g = com_traco if nome(f) in self.sai else rente if nome(f) == "wing_arms" else f
        return na_cabeca(g) if nome(f) in CABECA else g

    sai = ()                                                # peças do traço do povo, em estilos.PECAS

    def traco(self, rig, est, formas):
        return formas

    def extra(self, rig, est):
        """O que fica no chão, fora do corpo."""
        return []

    def pecas(self, rig, est):
        out = []
        for f in rig.o["extras"]:
            livres = f.__code__.co_freevars
            if "linhas" in livres and "corpo" in livres:        # as fendas do rosto viram com a cabeça; as do peito, com o tronco
                v = dict(zip(livres, (c.cell_contents for c in f.__closure__)))
                cab = chibi.rachaduras(v["key"], v["linhas"], (), v["r"])
                cab.peca = "focinho"
                out += [cab, chibi.rachaduras(v["key"], (), v["corpo"], v["r"])]
            elif f.__name__ != "ground_shadow":
                out.append(f)
        return out

    # cor que muda com a morte: {cor nova: (cor da folha, alvo, quanto)}. O jogo refaz a conta com a cor do indivíduo.
    def __init__(self):
        self.tons = {}

    def apaga(self, c, pal, alvo, k):
        k = round(min(1.0, max(0.0, k)) * 4) / 4                # em quartos: poucas cores na folha
        if not k:
            return c
        de = self.tons.get(tuple(c), (tuple(c),))[0]
        n = cor(de, alvo, k)
        while n in self.tons and self.tons[n] != (de, alvo, k):
            n = (n[0], n[1], min(255, n[2] + 1))
        self.tons[n] = (de, alvo, k)
        return n

    def tinge(self, rig, chave, alvo, k):
        if k:
            rig.o["pal"][chave] = tuple(self.apaga(c, None, alvo, k) if isinstance(c, tuple) else c for c in rig.o["pal"][chave])

    def no_chao(self, est, p):
        """Ponto do chão escrito na vista de lado, na vista deste quadro."""
        return Mundo(est["giro_mundo"](p))

    def dobra_orelha(self, rig, k, formas):
        """Encolhe para a raiz cada peça, para o lado de trás da cabeça."""
        cx, cy = rig.P(rig.head_c)
        for g in {str(f.group) for f in formas}:
            fs = [f for f in formas if str(f.group) == g]
            raiz = min((p for f in fs for p in (f.pts if hasattr(f, "pts") else [getattr(f, "c", None) or f.a])), key=lambda p: math.hypot(p[0] - cx, p[1] - cy))
            muda_formas(fs, lambda p: (raiz[0] + (p[0] - raiz[0]) * (1 - 0.25 * k), raiz[1] + (p[1] - raiz[1]) * (1 - k)), 1 - 0.25 * k, 1 - k)
        return formas

    def pernas(self, rig, pose):
        return False

    def monta(self, rig, facing, pose):
        return rig.build(facing, pose)

    def acaba(self, rig, im, formas, est):
        return chibi.round_shoulders(im, rig.o["pal"]) if rig.o.get("round_shoulder") and est["chao"] == 0 else im


# ─── Ignari: apaga por dentro, dos pés ao peito, e só então tomba, já carvão ─────────────────
CARVAO, CINZA = (50, 44, 50), (112, 104, 104)


class Ignari(Povo):
    passo, arma = 0.125, "espada_brasa"
    base = dict(LADO, fogo=1.0, escuro=0.0)
    morte = [
        (1.0, dict(luz=0.45, bacia=(0.5, 4.7, -0.2), cima=(0.26, 1, -0.10), cab=(-14, 0, 0), md=(-3.6, 8.0, -2.0), me=(4.6, 6.8, 2.6), gume=(-0.7, 0.8, 0.1))),
        (1.2, dict(luz=0, fogo=0.8, bacia=(0.3, 4.5, 0), cima=(-0.20, 1, 0.10), cab=(6, 0, 0), me=(-1.8, 6.4, 2.6), md=(-4.4, 5.0, -1.6), gume=(-0.75, -0.6, 0.1))),
        (1.2, dict(fogo=0.62, escuro=0.25, bacia=(0.4, 3.7, 0), cima=(-0.24, 1, 0.10), cab=(10, 0, 0), md=(-4.8, 4.0, -1.4), pd=(-0.6, 1.2, -1.0), pe=(2.6, 1.2, 1.1), gume=(-0.85, -0.5, 0.1))),
        (1.6, dict(fogo=0.45, escuro=0.5, bacia=(0.4, 2.8, 0), cima=(-0.10, 1, 0.06), cab=(14, 0, 0), me=(-1.4, 3.4, 3.4), md=(-3.6, 3.2, -1.6), pd=(2.6, 0.9, -1.2), pe=(3.0, 0.9, 1.2), arma=(-7.6, 0.6, 8.4), gume=(0.95, 0.03, 0.20), po=(-0.4, 0.6, 0.7))),
        (2.2, dict(fogo=0.28, escuro=0.75, bacia=(0.5, 2.7, 0), cima=(-0.05, 1, 0.04), cab=(26, 0, 0), me=(-0.8, 2.6, 3.4), md=(-3.0, 2.6, -1.8), fx=("brasa_solta", -2, 26))),
        (1.8, dict(fogo=0.1, escuro=1.0, olhos=0, cima=(-0.14, 1, 0.02), cab=(30, -4, 0), me=(-0.4, 1.8, 3.4), md=(-2.6, 1.8, -2.2), fx=("fumaca_fina", -3, 24))),
        (0.9, dict(fogo=0.0, bacia=(0.3, 2.7, 0), cima=(-0.66, 0.78, 0.0), frente=(-0.5, -0.3, 0.8), cab=(22, 6, 0), me=(-3.6, 2.0, 3.8), md=(-5.0, 2.0, -1.8), chao=0.5)),
        (0.7, dict(bacia=(0.0, 2.4, 0), cima=(-0.99, 0.04, 0.06), frente=(-0.1, -0.1, 1), cab=(6, 10, 0), me=(-4.6, 2.6, 4.6), md=(-6.4, 0.8, 4.0), pd=(4.2, 0.9, 0.6), pe=(4.0, 2.4, 1.6), jd=(-0.4, 0, 1), je=(-0.4, 0.4, 1), chao=1.0, po=(-6, 0.8, 1.0))),
        (0.9, dict(bacia=(0.0, 2.5, 0), cima=(-0.99, 0.11, 0.06), cab=(2, 4, 0))),
        (1.4, dict(bacia=(0.0, 2.3, 0), cima=(-0.99, 0.03, 0.06), cab=(4, 10, 0), me=(-3.6, 0.9, 5.8), pd=(6.0, 0.9, -0.8), pe=(4.8, 1.0, 4.0), largada=0.2)),
        (6.0, dict(me=(-3.0, 0.8, 6.4), pd=(6.6, 0.9, -1.2), pe=(5.2, 0.9, 4.4), fx=("fumaca_fina", -6, 7)))]
    desmaio = [(t, dict(e, fogo=f)) for (t, e), f in zip(DESMAIO["left"], (0.45, 0.45, 0.42))]
    desmaio[0][1].update(arma=(-7.6, 0.6, 8.4), gume=(0.95, 0.03, 0.2))
    for _, e in desmaio[1:]:
        e.update(arma=(-9.6, 0.5, 9.4))
    igual = 4

    def pecas(self, rig, est):
        f, esc = est["fogo"] * (1 + 0.35 * est["folego"]), est["escuro"]
        self.tinge(rig, "fenda", CARVAO, min(1, esc * 1.15))
        if f > 0.05:
            self.tinge(rig, "fogo", (96, 62, 58), min(1, 1.5 * (1 - f)) * (0.55 if f > 0.2 else 0.85))
        else:
            self.tinge(rig, "fogo", CINZA, 1.0)
        for k in ("skin", "sleeve", "boots"):
            self.tinge(rig, k, (62, 54, 58), 0.7 * esc)
        rig.o["peca"] = 0.35 + 0.65 * f
        return super().pecas(rig, est)

    sai = ("chama",)

    def traco(self, rig, est, formas):
        """A chama encolhe para dentro antes de sumir."""
        f = est["fogo"] * (1 + 0.35 * est["folego"])
        if f <= 0.05:
            return []
        if f < 0.5:
            k, (x, y) = (0.45 + f) * (1 if f > 0.2 else 0.7), rig.P((0, rig.o["head_y"] + rig.o["head_r"] * 0.72, 0))
            muda_formas(formas, lambda p: (x + (p[0] - x) * k, y + (p[1] - y) * k), k, k)
        return formas


# ─── Fada: perde o voo ───────────────────────────────────────────────────────

class Fada(Povo):
    igual = 3
    base = dict(LADO, bacia=(0, 10, 0), pd=(-0.7, 6.4, -1.0), pe=(1.4, 6.2, 0.8), md=(-2.4, 9.6, -2.2), me=(2.0, 9.6, 2.6), asa=(28, 28), brilho=1.0)
    morte = [
        (1.0, dict(luz=0.45, bacia=(0.8, 10.4, 0), cima=(0.30, 1, -0.10), cab=(-14, 0, 0), md=(-3.4, 12.0, -2.4), me=(4.6, 11.8, 2.6), pd=(-1.6, 7.2, -0.8), pe=(0.4, 7.0, 0.8), asa=(-14, -14))),
        (1.0, dict(luz=0, bacia=(0.9, 9.0, 0), cima=(-0.10, 1, 0.04), cab=(4, 0, 0), md=(-2.6, 9.4, -2.4), me=(-1.0, 9.2, 2.8), pd=(1.0, 5.6, -1.0), pe=(2.4, 5.4, 0.8), asa=(66, 60), brilho=0.8, fx=("brilho_solta", 0, 14))),
        (0.9, dict(bacia=(0.7, 9.4, 0), cima=(0.12, 1, -0.02), cab=(-8, 0, 0), md=(-3.6, 9.8, -2.6), me=(3.4, 9.0, 3.0), pd=(0.0, 6.2, -1.0), pe=(1.8, 5.8, 0.8), asa=(-6, 20), brilho=0.65)),
        (0.9, dict(bacia=(0.6, 7.2, 0), cima=(-0.22, 1, 0.04), cab=(8, 0, 0), md=(-3.4, 9.0, -2.2), me=(-3.0, 8.4, 3.0), pd=(1.8, 4.2, -1.0), pe=(3.0, 4.0, 0.8), asa=(74, 40), brilho=0.45, fx=("brilho_solta", 0, 10))),
        (0.8, dict(bacia=(0.5, 5.4, 0), cima=(-0.52, 0.85, 0.06), frente=(-0.5, -0.2, 0.8), cab=(-4, 0, 0), md=(-5.0, 8.6, -1.4), me=(-4.0, 7.2, 3.2), pd=(2.6, 3.2, -0.8), pe=(3.4, 2.6, 1.0), asa=(84, 78), brilho=0.3, chao=0.3)),
        (0.7, dict(bacia=(0.3, 3.4, 0), cima=(-0.88, 0.45, 0.08), frente=(-0.2, -0.2, 1), cab=(-6, -6, 0), md=(-7.2, 2.6, 2.2), me=(-5.2, 5.6, 3.0), pd=(3.4, 2.0, -0.4), pe=(3.6, 2.6, 1.4), asa=(80, 86), brilho=0.2, chao=0.8)),
        (0.9, dict(bacia=(0.0, 2.6, 0), cima=(-0.98, 0.14, 0.08), frente=(0, -0.05, 1), cab=(4, 4, 0), md=(-7.0, 0.8, 4.2), me=(-4.8, 3.0, 4.8), pd=(4.0, 1.0, 0.8), pe=(4.0, 2.4, 1.8), jd=(-0.4, 0, 1), je=(-0.4, 0.4, 1), asa=(60, 70), brilho=0.15, chao=1.0, olhos=0)),
        (1.0, dict(bacia=(0.0, 2.8, 0), cima=(-0.98, 0.20, 0.08), cab=(0, 0, 0), asa=(74, 60))),
        (1.4, dict(bacia=(0.0, 2.5, 0), cima=(-0.98, 0.08, 0.08), cab=(6, 8, 0), me=(-4.4, 1.0, 6.0), pd=(6.4, 0.9, -0.8), pe=(5.4, 1.0, 3.6), jd=(0, 0.3, -1), je=(0, 0.3, 1), largada=0.3, asa=(80, 66), brilho=0.05, fx=("brilho_solta", -3, 4))),
        (6.0, dict(asa=(92, 46), brilho=0.0, me=(-3.6, 0.8, 7.0), pd=(7.0, 0.9, -1.2), pe=(5.8, 0.9, 4.4)))]
    desmaio = [
        (0.9, dict(bacia=(0.6, 7.2, 0), cima=(-0.22, 1, 0.04), cab=(8, 0, 0), md=(-3.4, 9.0, -2.2), me=(-3.0, 8.4, 3.0), pd=(1.8, 4.2, -1.0), pe=(3.0, 4.0, 0.8), asa=(74, 40), brilho=0.7)),
        (0.8, dict(bacia=(0.8, 5.0, 0), cima=(-0.45, 0.9, 0.06), cab=(12, 0, 0), md=(-4.4, 6.6, 1.4), me=(-3.6, 6.0, 3.2), pd=(1.6, 2.4, 0.2), pe=(2.4, 2.4, 1.6), asa=(86, 80), chao=0.4, saia=40)),
        (0.9, dict(bacia=(1.4, 2.8, 0), cima=(-0.92, 0.32, 0.10), frente=(-0.2, -0.1, 1), cab=(14, 0, 0), md=(-4.8, 0.8, 4.4), me=(-4.0, 1.6, 4.6), pd=(1.6, 0.9, 3.0), pe=(2.2, 1.8, 2.8), jd=(-1, 0, 1), je=(-1, 0.3, 1), asa=(48, 56), chao=1.0, olhos=0, saia=70)),
        (1.6, dict(bacia=(1.4, 2.6, 0), cima=(-0.97, 0.16, 0.10), cab=(14, 0, -10), pd=(0.8, 0.9, 3.8), pe=(1.4, 1.8, 3.6), asa=(30, 44), saia=88))]

    def pecas(self, rig, est):
        def abre(asa):
            def asas(rig, pose):
                for s, ang in zip((-1, 1), est["asa"]):
                    n = len(rig.out)
                    asa(rig, dict(pose, flap=ang, flap_prev=ang))
                    rig.out[n:] = [f for f in rig.out[n:] if f.group == "wing%d" % s or (f.group is None and (rig.o["fstage"] == 2))]
            return asas
        return [abre(f) if nome(f) == "fairy_wings" else f for f in super().pecas(rig, est)]

    def acaba(self, rig, im, formas, est):
        return chibi.hair_front(formas, im, rig)


# ─── Draco: cai pesado, a asa ainda tenta segurar, a cauda bate por último ───────────────────

class Draco(Povo):
    passo, igual = 0.125, 5
    base = dict(LADO, asa=(0, 0), rabo=[(1.6, -1.4, -1.6), (3.6, -2.8, -3.2), (6.4, -3.4, -4.2), (9.0, -2.8, -4.2)])
    morte = [
        (1.2, dict(luz=0.45, bacia=(0.6, 4.7, -0.2), cima=(0.30, 1, -0.10), cab=(-18, 0, 0), md=(-3.6, 8.0, -2.0), me=(4.8, 7.2, 2.6), asa=(-34, -30), rabo=[(1.8, -1.2, -1.6), (4.4, -1.6, -3.0), (7.4, -0.6, -3.6), (10, 1.4, -3.4)])),
        (1.2, dict(luz=0, bacia=(0.4, 4.4, 0), cima=(-0.24, 1, 0.10), cab=(2, 0, 0), me=(-2.2, 6.6, 2.6), md=(-3.4, 5.0, -2.4), pe=(1.4, 1.2, 1.2), pd=(-1.2, 1.2, -1.0), asa=(14, 10), rabo=[(1.8, -1.2, -1.6), (4.4, -2.4, -3.0), (7.4, -2.6, -3.6), (10, -1.6, -3.0)])),
        (1.4, dict(bacia=(0.3, 3.4, 0), cima=(-0.22, 1, 0.08), cab=(6, 0, 0), me=(-2.2, 5.2, 2.8), md=(-3.6, 3.4, -2.4), pd=(2.8, 0.9, -1.4), pe=(-2.0, 1.2, 1.4), jd=(-1, -0.2, 0), je=(-1, 0.4, 0.4), po=(1.6, -0.6, 0.9), rabo=[(1.8, -1.0, -1.6), (4.4, -2.2, -3.0), (7.4, -2.4, -3.2), (10, -2.2, -2.4)])),
        (1.8, dict(bacia=(0.2, 3.2, 0), cima=(-0.48, 0.9, 0.10), cab=(-4, 0, 0), me=(-6.6, 1.4, 3.0), md=(-5.2, 3.0, -2.6), asa=(-58, 24), po=(-6.6, 1.4, 1.0))),
        (1.7, dict(bacia=(0.3, 3.7, 0), cima=(-0.26, 1, 0.08), cab=(-16, 0, 0), me=(-5.6, 1.8, 3.0), md=(-4.6, 3.6, -2.4), asa=(-44, 8))),
        (1.0, dict(bacia=(0.2, 3.0, 0), cima=(-0.72, 0.72, 0.10), frente=(-0.7, -0.6, 0.3), cab=(4, 0, 0), me=(-7.4, 1.4, 3.4), md=(-7.4, 2.4, -2.0), pe=(1.0, 1.0, 1.6), asa=(-10, 26), chao=0.5, rabo=[(1.8, 0.0, -1.0), (4.6, 0.6, -1.6), (7.6, 1.8, -1.8), (10, 3.4, -1.6)])),
        (0.8, dict(bacia=(-0.1, 2.8, 0), cima=(-0.92, 0.38, 0.12), frente=(-0.4, -0.9, 0.3), cab=(-6, 0, 0), me=(-8.8, 0.9, 4.0), md=(-9.0, 0.9, -3.0), pe=(2.4, 1.0, 1.6), asa=(26, 40), chao=0.8, rabo=[(1.8, 0.9, -0.6), (4.4, 2.6, -1.0), (6.8, 5.0, -1.2), (8.4, 7.6, -1.0)])),
        (0.8, dict(bacia=(-0.4, 2.4, 0), cima=(-0.99, 0.02, 0.14), frente=(0, -0.94, 0.34), cab=(-10, 0, -14), me=(-8.0, 0.8, 5.4), md=(-9.6, 0.8, -4.2), pd=(3.4, 1.4, -1.4), pe=(3.6, 1.4, 1.6), jd=(0, -1, 0), je=(0, -1, 0.2), asa=(58, 52), chao=1.0, olhos=0, po=(-6.5, 0.8, 2.0), treme=1, rabo=[(1.8, 1.6, -0.3), (3.8, 4.4, -0.4), (5.4, 7.4, -0.4), (6.2, 10.4, -0.2)])),
        (0.9, dict(bacia=(-0.4, 2.6, 0), cima=(-0.99, 0.10, 0.14), cab=(-6, 0, -26), asa=(84, 40), rabo=[(1.9, 1.2, 0), (4.4, 3.4, 0), (6.8, 5.0, 0.2), (9.2, 6.4, 0.6)])),
        (0.7, dict(bacia=(-0.4, 2.4, 0), cima=(-0.99, 0.03, 0.14), asa=(104, 26), rabo=[(2.0, 0.4, 0.2), (4.8, 0.6, 0.6), (7.6, 0.8, 1.0), (10.4, 1.4, 1.2)])),
        (1.3, dict(bacia=(-0.4, 2.3, 0), cab=(-6, 0, -36), pd=(5.4, 1.0, -2.8), pe=(4.6, 1.0, 3.4), jd=(0, 0.3, -1), je=(0, 0.3, 1), largada=0.2, asa=(128, 14), po=(9.5, 0.6, 1.4), rabo=[(2.0, -0.8, 0.3), (4.8, -1.6, 0.8), (7.6, -1.6, 0.6), (10.4, -1.6, -0.6)])),
        (1.4, dict(cab=(-8, 0, -42), asa=(146, 6), rabo=[(2.0, -0.8, 0.3), (4.8, -1.6, 1.2), (7.6, -1.6, 1.0), (10.2, -1.6, -1.2)])),
        (6.0, dict(asa=(152, 2)))]
    desmaio = [
        (1.0, dict(bacia=(0.9, 2.9, 0), cima=(-0.62, 0.80, 0.14), cab=(10, 0, 0), me=(-5.2, 1.6, 3.2), md=(-6.0, 1.6, -1.6), pe=(1.6, 1.0, 1.8), asa=(20, 50), chao=0.5, saia=20, rabo=[(1.8, -0.8, -0.4), (4.4, -1.8, 0.2), (6.4, -2.0, 2.2), (6.8, -2.0, 4.8)])),
        (1.1, dict(bacia=(1.0, 2.4, 0), cima=(-0.60, 0.80, 0.14), frente=(-0.7, -0.5, 0.6), cab=(20, 0, 0), me=(-4.6, 0.9, 4.4), md=(-5.2, 0.9, -1.6), pd=(2.6, 0.9, -1.2), pe=(2.8, 0.9, 1.6), asa=(66, 60), chao=0.6, rabo=[(1.8, -0.8, 1.2), (2.6, -1.6, 4.0), (0.2, -1.6, 6.4), (-3.2, -1.6, 7.0)])),
        (0.9, dict(bacia=(0.4, 2.5, 0), cima=(-0.96, 0.22, 0.14), frente=(-0.2, -0.9, 0.4), cab=(-4, 0, -20), me=(-7.4, 0.8, 5.0), md=(-7.0, 0.8, -2.6), pd=(3.2, 0.9, -1.4), pe=(3.4, 0.9, 1.8), asa=(120, 30), chao=1.0, olhos=0, treme=1, po=(-6, 0.8, 1.4), rabo=[(2.0, -0.6, 1.6), (3.6, -1.4, 4.4), (2.0, -1.4, 7.0), (-1.6, -1.4, 7.8)])),
        (1.6, dict(bacia=(0.4, 2.4, 0), cima=(-0.98, 0.10, 0.14), cab=(-4, 0, -30), asa=(140, 14), rabo=[(2.2, -0.6, 1.6), (4.0, -1.4, 4.6), (2.2, -1.4, 7.4), (-1.8, -1.4, 8.0)]))]

    def pecas(self, rig, est):
        o = rig.o

        def asas(rig, pose):
            antes, vista = rig.F0, abs(rig.V.fwd[2]) > 0.9
            if est["chao"] or est["asa"][0] < -30:
                rig.F0 = type("Livre", (), {"world": staticmethod(lambda v: (1, 1, 1))})
            for s, ang in zip((-1, 1), est["asa"]):
                n = len(rig.out)
                rig.F_ = rig.F
                o["estilo_asa"](rig, dict(pose, flap=ang))
                rig.out[n:] = [f for f in rig.out[n:] if f.group == "wing%d" % s]
            rig.F0 = antes

        def chifres(rig, pose):
            n = len(rig.out)
            o["estilo"](rig, pose)
            rig.out[n:] = [f for f in rig.out[n:] if not str(f.group).startswith("wing")]

        def cauda(rig, pose):
            pal, (n, elo, gr, espinhos), k = o["pal"], o["cauda"], o["leg_top"] / 4.8
            raiz = rig._no_mundo((0, o["leg_top"] - 0.2, -o["torso"][2] * 0.75))
            fio = [(0, 0, 0)] + chibi.suave([(0, 0, 0)] + est["rabo"], 6)[1:]
            passo, pts, anda = elo, [raiz], 0.0                     # elos do mesmo tamanho ao longo do fio
            total = sum(math.dist(a, b) for a, b in zip(fio, fio[1:]))
            for j in range(1, n + 1):
                alvo, t = total * j / n, 0.0
                for a, b in zip(fio, fio[1:]):
                    d = math.dist(a, b)
                    if t + d >= alvo - 1e-6:
                        p = chibi._lerp(a, b, (alvo - t) / d if d else 0)
                        break
                    t += d
                p = tuple(r + v * passo * n / total for r, v in zip(raiz, p))
                pts.append((p[0], max(p[1], gr * (1.7 - 1.0 * j / n)), p[2]))
            pts = [Mundo(p) for p in pts]
            rig.tube(pts, [gr * (1.7 - 1.0 * j / n) for j in range(n + 1)], pal["skin"], bias=-0.3, group="tail")
            for j in range(espinhos):
                a = pts[3 + j]
                topo = Mundo((a[0] + 0.5, a[1] + gr * 2.3 - 0.2 * j, a[2]))
                chibi.leaf(rig, a, topo, 0.8, pal["dorso"], bias=-0.32, group="tail")
            a, b = pts[-2], pts[-1]
            d = _norm(tuple(q - p for p, q in zip(a, b)))
            ponta = lambda t: Mundo(tuple(p + q * t for p, q in zip(b, d)))
            chibi.leaf(rig, ponta(-0.8), ponta(2.6 * gr * gr), 1.25 * math.sqrt(gr), pal["dorso"], bias=-0.2, group="tail")
        out = []
        for f in super().pecas(rig, est):
            n = nome(f)
            if n == "draco_curvo":
                o["estilo"] = o["estilo_asa"] = f
                out += [asas, na_cabeca(chifres)]
            elif n == "draco_cauda":
                out.append(cauda)
            elif n != "draco_olhos" or est["olhos"]:
                out.append(f)
        return out


# ─── Sibilante: a cauda afrouxa, o capuz fecha e o tronco deita sobre ela ────────────────────
EM_PE = [(-1.6, -1.6), (-3.6, -1.4), (-5.0, 0.0), (-4.7, 1.9), (-2.9, 3.2), (-0.5, 3.7), (2.0, 3.4), (4.2, 2.3), (5.6, 0.7), (6.5, -0.9), (7.4, -1.8), (8.3, -2.2), (8.9, -2.3), (9.1, -2.3)]
SOBE = [0.9, 0.4, 0.1, 0, 0, 0, 0, 0, 0, 0.15, 0.6, 1.5, 2.8, 4.1]
FROUXA = [(3.0, 1.8), (4.8, 4.8), (7.4, 7.0), (10.2, 7.0), (12.0, 4.6), (12.2, 1.4), (10.8, -1.8), (8.6, -4.2), (6.2, -6.0), (3.8, -7.2), (1.4, -7.8), (-0.6, -8.0), (-2.2, -7.8), (-3.4, -7.2)]
RODA = [(3.6, 1.0), (6.0, 3.0), (6.4, 6.0), (4.0, 8.2), (0.8, 9.0), (-2.6, 9.0), (-5.8, 7.8), (-8.2, 5.2), (-8.6, 1.8), (-7.2, -1.6), (-4.6, -3.6), (-2.0, -4.4), (0.4, -4.6), (2.4, -4.4)]


def cobra(fim, u, ponta=1.0):
    """Trechos da cauda no chão entre enrolada (0) e `fim` (1); a ponta em pé desce com `ponta`. No mundo da vista de lado."""
    r, f = (-0.707, -0.707), (-0.707, 0.707)
    pe = [(x * r[0] + z * f[0], x * r[1] + z * f[1]) for x, z in EM_PE]
    return [(a[0] + (b[0] - a[0]) * u, s * ponta, a[1] + (b[1] - a[1]) * u) for a, b, s in zip(pe, fim, SOBE)]


class Sibilante(Povo):
    passo, arma, igual = 0.115, "cajado_carvalho", 3
    base = dict(LADO, md=(-4.6, 6.6, -1.6), gume=(0.05, 1, 0), capuz=1.0, rabo=cobra(FROUXA, 0))
    morte = [
        (1.0, dict(luz=0.45, bacia=(0.6, 4.8, -0.3), cima=(0.32, 1, -0.14), cab=(-16, 0, 0), md=(-3.2, 7.8, -2.0), me=(4.8, 7.2, 2.6), capuz=1.25, gume=(0.35, 1, 0))),
        (1.3, dict(luz=0, bacia=(0.3, 4.6, 0), cima=(-0.10, 1, 0.05), cab=(2, 0, 0), me=(-1.8, 6.6, 2.8), md=(-4.6, 6.0, -1.6), capuz=1.0, gume=(-0.15, 1, 0), rabo=cobra(FROUXA, 0.06, 0.75))),
        (1.4, dict(bacia=(0.5, 4.2, 0), cima=(0.06, 1, 0.02), cab=(8, 6, 0), me=(-1.0, 5.4, 3.0), md=(-4.4, 4.8, -1.4), capuz=0.75, gume=(-0.35, 1, 0.1), rabo=cobra(FROUXA, 0.18, 0.35))),
        (1.5, dict(bacia=(0.6, 3.6, 0), cima=(-0.16, 1, 0.06), cab=(12, -6, 0), me=(-0.4, 3.8, 3.4), md=(-4.0, 3.6, -1.2), arma=(-7.0, 2.6, 7.4), gume=(0.9, 0.35, 0.3), capuz=0.5, rabo=cobra(FROUXA, 0.36, 0.08), po=(4, 0.6, 0.7))),
        (1.5, dict(bacia=(0.8, 3.1, 0), cima=(-0.34, 0.95, 0.08), cab=(16, 0, 0), me=(-2.2, 2.8, 3.6), md=(-4.4, 3.0, -1.2), arma=(-8.0, 0.5, 8.6), gume=(1, 0.03, 0.12), capuz=0.3, rabo=cobra(FROUXA, 0.56, 0))),
        (1.0, dict(bacia=(0.9, 2.8, 0), cima=(-0.68, 0.74, 0.10), frente=(-0.7, -0.4, 0.5), cab=(4, 0, 0), me=(-5.8, 2.0, 3.6), md=(-6.4, 2.2, -1.4), capuz=0.2, chao=0.5, rabo=cobra(FROUXA, 0.72, 0))),
        (0.9, dict(bacia=(0.8, 2.6, 0), cima=(-0.92, 0.40, 0.12), frente=(-0.4, -0.8, 0.5), cab=(-6, 0, 0), me=(-7.6, 1.2, 4.2), md=(-8.4, 1.2, -2.8), chao=0.8, capuz=0.1, rabo=cobra(FROUXA, 0.84, 0))),
        (0.8, dict(bacia=(0.7, 2.4, 0), cima=(-0.99, 0.04, 0.14), frente=(0, -0.86, 0.5), cab=(-8, 0, -16), me=(-7.0, 0.8, 5.4), md=(-9.0, 0.8, -4.0), chao=1.0, olhos=0, capuz=0.0, po=(-6.5, 0.8, 1.0), rabo=cobra(FROUXA, 0.92, 0))),
        (1.0, dict(cima=(-0.99, 0.11, 0.14), cab=(-6, 0, -28), rabo=cobra(FROUXA, 0.97, 0))),
        (1.4, dict(bacia=(0.7, 2.3, 0), cima=(-0.99, 0.02, 0.14), cab=(-6, 0, -40), me=(-4.8, 0.7, 7.0), largada=0.2, rabo=cobra(FROUXA, 1.0, 0))),
        (6.0, dict(cab=(-4, 0, -46), me=(-3.8, 0.7, 7.4)))]
    desmaio = [
        (1.4, dict(bacia=(0.6, 3.8, 0), cima=(-0.18, 1, 0.08), cab=(14, -4, 0), me=(-1.4, 4.0, 3.6), md=(-4.4, 3.8, -1.2), arma=(-7.0, 2.6, 7.4), gume=(0.9, 0.35, 0.3), capuz=0.7, rabo=cobra(RODA, 0.35, 0.3))),
        (1.2, dict(bacia=(1.2, 3.6, 0), cima=(-0.60, 0.80, 0.16), frente=(-0.6, -0.3, 0.7), cab=(14, 0, 0), me=(-4.2, 3.2, 4.0), md=(-5.4, 3.2, -0.6), arma=(-9.0, 0.5, 9.4), gume=(1, 0.03, 0.12), capuz=0.55, chao=0.5, rabo=cobra(RODA, 0.7, 0))),
        (1.0, dict(bacia=(2.0, 3.6, -0.2), cima=(-0.93, 0.34, 0.12), frente=(-0.2, -0.5, 0.9), cab=(10, 0, 0), me=(-4.4, 2.8, 4.4), md=(-6.4, 2.6, 3.4), capuz=0.4, chao=1.0, olhos=0, po=(-5, 0.8, 0.7), rabo=cobra(RODA, 0.95, 0))),
        (1.6, dict(bacia=(2.0, 3.4, -0.2), cima=(-0.96, 0.22, 0.12), cab=(12, 0, -14), rabo=cobra(RODA, 1.0, 0)))]

    def pecas(self, rig, est):
        rig.o["peca"] = 2 * est["capuz"] - 1.0 if est["capuz"] > 0.5 else 0.6 * est["capuz"] - 0.3
        return super().pecas(rig, est)

    def pernas(self, rig, pose):
        o, pal, c = rig.o, rig.o["pal"], rig.queda
        pts = [Mundo(rig._inteiro(p)) for p in ((0, o["torso_y"] - 1.6, 0), (0, 4.8, 0.2))]
        rad = [2.7, 2.6]
        n, q = len(c["rabo"]), pts[-1]
        desce = chibi._lerp(q, c["rabo"][0], 0.5)
        pts.append(Mundo((desce[0], max(1.9, min(q[1], 2.9)), desce[2])))
        rad.append(2.35)
        for k, (x, y, z) in enumerate(c["rabo"]):
            u = k / (n - 1)
            rad.append(2.2 - 0.6 * u - 1.0 * max(0.0, u - 0.6) / 0.4)
            pts.append(Mundo((x, rad[-1] + y, z)))
        rig.tube(pts, rad, pal["skin"], bias=-0.4, group="snake", bands=[(5.6, 2.1, 7.2, pal["mark"], True)])
        if rig.facing_cam((0, 0, 1)) > -0.1:                # a barriga clara do lado de quem olha
            b = [(0, o["torso_y"] - 1.6, 1.6), (0, 4.8, 1.8), (0, 3.4, 1.7)]
            rig.tube([Mundo(rig._inteiro(p)) for p in b], [1.8, 1.7, 1.5], pal["belly"], bias=0.5, group="snake", bands=[(1.34, 0.67, 0.0, (pal["belly"][1],) * 2, False)])
        return True


# ─── Velado: murcha. O corpo some dentro da roupa e o véu desce por último ───────────────────

def pano(rig, topo, rt, barra, rb, cores, beira=None, n=16, prof=0.0, onda=1.0, centro=(0, 0), grupo="pano"):
    """Pano solto em roda: do topo (altura, raio) até a barra, em dobras de dois tons, sempre pousado no chão."""
    frente = rig.queda["frente"]
    gira = math.atan2(frente[0], frente[2])
    for j in range(n):
        def at(i, h, r, k):
            t = math.tau * i / n
            g = r * (1 + k * onda * (0.10 if i % 2 else -0.06) + k * onda * 0.10 * math.sin(3 * t + 0.6))
            return Mundo((centro[0] + math.sin(t + gira) * g, max(0.4, h + (0.5 * math.sin(3 * t + 0.6) * k * onda if h > 0.9 else 0)), centro[1] + math.cos(t + gira) * g * 0.92))
        t = math.tau * (j + 0.5) / n + gira
        if math.cos(t) < -0.35 and topo - barra > 2:
            continue
        c = cores[1] if math.sin(t) > 0.62 or j % 3 == 2 else cores[0]
        a, b, d, e = at(j, topo, rt, 0), at(j + 1, topo, rt, 0), at(j + 1, barra, rb, 1), at(j, barra, rb, 1)
        rig.poly([a, b, d, e], (c, c), group=grupo, shade=False).depth = prof + 0.1 * math.cos(t)
        if beira:
            rig.poly([mix(a, e, 0.86), mix(b, d, 0.86), d, e], (beira[1] if c == cores[1] else beira[0],) * 2, group=grupo, shade=False).depth = prof + 0.15 + 0.1 * math.cos(t)


class Velado(Povo):
    passo, arma = 0.11, "cajado_carvalho"
    base = dict(LADO, md=(-4.6, 6.6, -1.6), gume=(0.05, 1, 0), murcha=0.0)
    igual = 2
    morte = [
        (1.0, dict(luz=0.45, bacia=(0.4, 4.7, -0.2), cima=(0.18, 1, -0.06), cab=(-8, 0, 0), md=(-4.0, 7.4, -1.8), me=(3.6, 6.4, 2.6), gume=(0.2, 1, 0))),
        (1.6, dict(luz=0, bacia=(0.1, 4.6, 0), cima=(0, 1, 0), cab=(10, 0, 0), md=(-3.8, 5.4, -1.8), me=(2.2, 5.0, 2.6), gume=(-0.15, 1, 0))),
        (1.4, dict(murcha=0.18, bacia=(0, 3.4, 0), cab=(14, 0, 0), md=(-3.8, 4.0, -1.8), me=(2.4, 3.6, 2.6), gume=(-0.4, 1, 0.1))),
        (1.2, dict(murcha=0.4, bacia=(0, 1.2, 0), cab=(12, -6, 0), arma=(-5.4, 2.4, 10.0), gume=(0.85, 0.5, 0.2))),
        (1.2, dict(murcha=0.64, bacia=(0, -1.8, 0), cab=(8, 4, 0), arma=(-6.4, 0.5, 15.0), gume=(1, 0.03, 0.05))),
        (1.2, dict(murcha=0.82, bacia=(-0.2, -4.6, 0), cab=(4, -5, 0))),
        (1.3, dict(murcha=0.93, bacia=(-0.4, -7.0, 0), cab=(2, 6, 0))),
        (1.3, dict(murcha=0.98, bacia=(-0.7, -8.8, 0), cab=(4, -8, 0), chao=0.5)),
        (1.4, dict(murcha=1.0, bacia=(-1.0, -10.0, 0), cab=(6, -14, 0), chao=1.0)),
        (6.0, dict(bacia=(-1.0, -10.4, 0), cab=(6, -16, 0)))]
    desmaio = [
        (1.0, dict(bacia=(0.3, 3.7, 0), cima=(-0.14, 1, 0.06), cab=(8, 0, 0), md=(-4.0, 4.0, -1.8), me=(-1.0, 4.4, 2.8), pd=(1.0, 1.2, -1.0), pe=(2.8, 1.2, 1.1), gume=(-0.4, 1, 0.1))),
        (1.6, dict(bacia=(0.4, 2.8, 0), cima=(-0.12, 1, 0.06), cab=(12, -4, 0), pd=(2.6, 0.9, -1.2), pe=(3.0, 0.9, 1.2), me=(-2.0, 3.0, 3.0), md=(-4.0, 3.0, -1.0), arma=(-5.4, 3.0, 7.0), gume=(0.85, 0.5, 0.2), po=(0, 0.6, 0.6))),
        (1.2, dict(bacia=(0.5, 2.3, 0), cima=(-0.16, 1, 0.06), cab=(8, 0, 0), me=(-2.6, 1.6, 3.6), md=(-4.4, 1.6, 0.0), arma=(-7.0, 0.5, 13.0), gume=(1, 0.03, 0.12))),
        (1.0, dict(bacia=(0.6, 0.7, 0), cima=(-0.20, 1, 0.06), cab=(10, 0, 0), me=(-3.6, 0.9, 4.0), md=(-5.0, 0.9, 1.0))),
        (0.9, dict(bacia=(1.4, 1.2, 0), cima=(-0.66, 0.75, 0.10), cab=(6, 0, 0), chao=0.6)),
        (0.8, dict(bacia=(3.4, 2.2, 0), cima=(-0.96, 0.26, 0.10), cab=(4, 0, 0), olhos=0, chao=1.0, po=(-5, 0.6, 0.8))),
        (1.6, dict(bacia=(3.4, 2.0, 0), cima=(-0.98, 0.16, 0.10), cab=(2, 0, 0)))]

    def pecas(self, rig, est):
        m = est["murcha"]
        fns = super().pecas(rig, est)
        if not m:
            return fns
        o, pal = rig.o, rig.o["pal"]
        by_nome = {nome(f): f for f in fns}

        def murcho(rig, pose):
            """Túnica, mangas e véu sem ninguém dentro."""
            c, r = est["bacia"], o["head_r"]
            fora = lambda f: f.group in ("body", "head", "neck", "arm1", "arm-1", "hand1", "hand-1") or (type(f) is chibi.Dots and f.group is None)
            rig.out[:] = [f for f in rig.out if not fora(f)]
            u = min(1.0, m * 1.15)
            alto = 9.6 + (1.5 - 9.6) * u ** 0.8                    # ombro da túnica
            pano(rig, alto, 3.0 + 1.4 * u, 0.5, 3.6 + 4.6 * u, pal["shirt"], prof=0, onda=0.4 + 1.2 * u, centro=(c[0] * 0.4, c[2]), grupo="tunica")
            if alto < 5:
                rig.poly([Mundo((math.sin(t) * (3.0 + 1.4 * u), alto, math.cos(t) * (3.0 + 1.4 * u) * 0.92)) for t in (math.tau * k / 12 for k in range(12))], (pal["shirt"][0],) * 2, group="tunica", shade=False).depth = 0.2
            f = est["frente"]
            for s in (-1, 1):                                       # a manga vazia assenta ao lado, com uma dobra
                d = (f[2] * -s, f[0] * s)
                L = 3.6 + 4.4 * u
                a, b, p = [Mundo((d[0] * k + f[0] * z, h, d[1] * k + f[2] * z)) for k, h, z in ((2.6, max(1.0, alto - 1.2), 0), (3.2 + L * 0.45, max(0.9, alto * 0.45), 1.2 * u), (3.0 + L * 0.8, 0.8, 3.0 * u))]
                q = 1 + 0.3 * u
                rig.capsule(a, b, 1.25 * q, pal["shirt"], group="manga%d" % s).depth = 0.4 if d[1] > -0.2 else -0.6
                rig.capsule(b, p, 1.35 * q, pal["shirt"], group="manga%d" % s).depth = 0.45 if d[1] > -0.2 else -0.55
                rig.capsule(p, Mundo((p[0] + d[0] * 0.5, 0.7, p[2] + d[1] * 0.5)), 1.1 * q, pal["belt"], group="manga%d" % s).depth = 0.5 if d[1] > -0.2 else -0.5
            hy = o["head_y"]
            rig.head_depth = 6.0
            topo = rig._no_mundo((0, hy + r * 0.6, 0))
            baixo = rig._inteiro((0, hy - r * 1.75, 0))[1]
            v = min(1.0, max(0.0, (4.0 - (c[1] + 9.8 - r * 1.75)) / 10.0))     # quanto do véu já encostou no chão
            pano(rig, topo[1], r * 1.36, max(0.5, baixo), r * 1.44 + 4.8 * v, pal["veu"], pal["barra"], prof=9.0, onda=0.8 + 0.6 * v, centro=(topo[0], topo[2]), grupo="veu")

        def chapeu(rig, pose):
            n = len(rig.out)
            by_nome.get("disco", lambda rig, pose: None)(rig, pose)
            dx = -2.2 * est["chao"] * (-1 if est["outro"] else 1)       # escorrega e deixa o véu à mostra
            muda_formas(rig.out[n:], lambda p: (p[0] + dx, p[1]))
            for f in rig.out[n:]:
                f.depth += 6
            if est["bacia"][1] > -2.5:
                n = len(rig.out)
                by_nome["bordado"](rig, pose)
                for f in rig.out[n:]:
                    f.depth += 6
        return [murcho, na_cabeca(chapeu)]

    def veste(self, rig, est):
        x, y, z = est["bacia"]
        est["bacia"] = (x, y + 0.5 * est["folego"], z)          # o véu cobre o peito: quem respira é a roupa inteira
        super().veste(rig, est)

    def pernas(self, rig, pose):
        return rig.queda["murcha"] > 0 or rig.queda["bacia"][1] < 1.2      # sentado, o véu encosta no chão e cobre as pernas

    def monta(self, rig, facing, pose):
        rig.build(facing, pose)
        return rig.out


# ─── Pedrino: racha do ombro ao quadril e desaba em blocos no próprio lugar ──────────────────

def roda(v, eixo, graus):
    a = math.radians(graus)
    c, s, e = math.cos(a), math.sin(a), _norm(eixo)
    x, p = M.cruz(e, v), M.ponto(e, v)
    return tuple(v[i] * c + x[i] * s + e[i] * p * (1 - c) for i in range(3))


def entre(a, b):
    """(eixo, graus) do giro que leva a base a na base b."""
    R = [[sum(v[i] * u[j] for u, v in ((a.right, b.right), (a.up, b.up), (a.fwd, b.fwd))) for j in range(3)] for i in range(3)]
    c = max(-1.0, min(1.0, (R[0][0] + R[1][1] + R[2][2] - 1) / 2))
    return (R[2][1] - R[1][2] or 1e-6, R[0][2] - R[2][0], R[1][0] - R[0][1]), math.degrees(math.acos(c))


class Bloco:
    def __init__(self, centro, fim, eixo, graus, t, atraso):
        g, cai = 190.0, max(0.1, centro[1] - fim[1])
        dura = math.sqrt(2 * cai / g)
        u = min(1.0, max(0.0, (t - atraso) / dura))
        self.c, self.eixo, self.graus = centro, eixo, graus * u ** 1.4
        self.pos = (centro[0] + (fim[0] - centro[0]) * u, centro[1] - cai * u * u, centro[2] + (fim[2] - centro[2]) * u)

    def lado(self, v):
        return roda(v, self.eixo, self.graus)

    def ponto(self, w):
        d = self.lado(tuple(a - b for a, b in zip(w, self.c)))
        w = tuple(a + b for a, b in zip(self.pos, d))
        return Mundo((w[0], max(0.4, w[1]), w[2]))


class Metade(Elipse):
    """Um dos dois pedaços do tronco, cortado do ombro ao quadril."""
    def pixels(self):
        nx, ny, lado = self.fio
        cx, cy = self.c
        out = {}
        for p, v in super().pixels().items():
            d = ((p[0] + 0.5 - cx) / self.rx * nx + (p[1] + 0.5 - cy) / self.ry * ny + 0.10 * math.sin(p[0] * 1.9)) * lado
            if d > 0:
                out[p] = 1.0 if d < 0.3 else min(v, 0.4)        # a face quebrada fica na sombra
        return out


# pedaço: (centro de pé (lado, altura, frente), onde para (X, altura, Z), graus do giro na tela, atraso)
BLOCOS = {
    "perna1": ((1.9, 2.4, 0), (-4.4, 1.6, -4.6), 82, 0.00), "perna-1": ((-1.9, 2.4, 0), (5.6, 1.6, -4.0), -82, 0.03),
    "baixo": ((0, 6.6, 0), (4.4, 2.4, -0.6), -20, 0.02), "cima": ((0, 9.4, 0), (0.2, 3.6, -3.4), 62, 0.05),
    "braco1": ((4.6, 8.4, 0), (-8.6, 1.9, -0.6), 66, 0.04), "braco-1": ((-4.6, 8.4, 0), (9.4, 2.0, 1.0), -76, 0.06),
    "cabeca": ((0, 15.1, 0), (-1.6, 4.0, 4.6), None, 0.08)}
ROSTO = (0.93, 0.36, -0.1), (-0.30, 0.62, 0.74)               # a cabeça caída: para onde vão o alto dela e o rosto
# pedra solta: (de onde sai (lado, altura, frente), onde para, tamanho, atraso)
PEDRAS = (((-2.0, 9.0, 1.5), (-5.6, 1.6, 2.6), 2.1, 0.05), ((2.2, 8.0, 1.5), (3.8, 1.5, 4.4), 1.9, 0.03), ((0.5, 5.5, 1.5), (7.4, 1.1, 4.0), 1.3, 0.02), ((3.0, 10, 0), (12.4, 0.9, -1.4), 1.2, 0.07),
          ((-3.0, 10, 0), (-11.6, 0.9, 1.6), 1.1, 0.07), ((0, 8, 2), (-7.4, 0.8, 5.6), 0.9, 0.09), ((1, 7, 2), (1.6, 0.7, 8.0), 0.8, 0.10))
FACE = (((-1.1, -0.7), (-1.0, 0.35), (-0.35, 0.95), (0.55, 0.85), (1.1, 0.2), (0.95, -0.75)), ((0.55, 0.85), (1.1, 0.2), (0.95, -0.75), (0.15, -0.75), (0.35, 0.1)))


def pedra(rig, p, k, tons, grupo, vira=1):
    cx, cy = rig.P(Mundo(p))
    d = rig.depth(Mundo(p))
    return [chibi.Poly([(cx + vira * a * k, cy - b * k) for a, b in pts], (c, c), d + 0.02 * n, group=grupo, shade=False) for n, (c, pts) in enumerate(zip(tons, FACE))]


def pedaco(f):
    g = str(f.group)
    if getattr(f, "parte", None):
        return [f.parte]
    if g == "body":
        return ["cima", "baixo"]
    if g == "saiote":
        return ["baixo"]
    if g.startswith("crc") or g == "neck":
        return ["cima"] if g != "neck" else []
    for n in ("arm", "hand", "omb"):
        if g.startswith(n):
            return ["braco" + g[len(n):]]
    if g == "None" and type(f) is chibi.Capsule:
        return ["baixo"]                                        # o cinto
    return ["cabeca"]


class Pedrino(Povo):
    arma, passo = "machado", 0.1
    base = dict(LADO, racha=0.0, cai=None)
    igual = 1
    morte = [
        (1.0, dict(luz=0.45, bacia=(0.3, 4.8, -0.1), cima=(0.14, 1, -0.05), cab=(-6, 0, 0), md=(-3.6, 6.6, -2.4), me=(3.6, 6.4, 2.7), gume=(-0.7, 0.7, 0.1))),
        (1.6, dict(luz=0, bacia=(0, 4.8, 0), cima=(0, 1, 0), cab=(0, 0, 0), md=(-3.2, 5.0, -2.4), me=(2.8, 5.0, 2.7), gume=(-0.8, -0.3, 0.1), racha=0.55, fx=("lasca_pedra", -2, 18))),
        (1.4, dict(racha=1.0, cab=(10, 0, 0), fx=("lasca_pedra", 1, 12))),
        (0.7, dict(cai=0.10, arma=(-8.0, 3.4, 5.6), gume=(-0.9, -0.3, 0.2))),
        (0.7, dict(cai=0.18, arma=(-9.4, 0.7, 7.0), gume=(-0.95, 0.03, 0.2), po=(0, 0.8, 1.4))),
        (0.7, dict(cai=0.26, po=(2, 0.4, 1.8), treme=1)),
        (0.7, dict(cai=0.34, olhos=0)),
        (0.8, dict(cai=0.46, po=(-2, 1.4, 1.6))),
        (1.4, dict(cai=0.60)),
        (6.0, dict(cai=0.9))]
    desmaio = [
        (1.2, dict(luz=0, bacia=(0.3, 4.4, 0), cima=(-0.20, 1, 0.12), cab=(0, 0, 0), me=(-2.2, 6.6, 2.6), md=(-4.8, 5.0, -1.6), pe=(1.9, 1.2, 1.1), pd=(-1.7, 1.2, -1.0), gume=(-0.75, -0.6, 0.1))),
        (1.8, dict(bacia=(0.4, 2.9, 0), cima=(-0.18, 1, 0.08), cab=(8, 0, 0), me=(-2.4, 5.0, 2.4), md=(-5.4, 3.6, -0.6), pd=(2.6, 0.9, -1.2), pe=(3.0, 0.9, 1.2), arma=(-9.0, 0.7, 7.4), gume=(-0.95, 0.03, 0.2), po=(-0.6, 0.6, 1.2))),
        (1.2, dict(cima=(-0.26, 1, 0.10), cab=(14, 0, 0), me=(-2.6, 2.6, 4.4), md=(-4.4, 2.6, -2.2))),
        (1.0, dict(bacia=(1.0, 2.2, 0), cima=(-0.66, 0.75, 0.14), cab=(12, 0, 0), me=(-4.8, 1.2, 4.6), md=(-6.0, 1.2, -2.0), chao=0.5)),
        (0.9, dict(bacia=(1.8, 2.7, 0), cima=(-0.96, 0.26, 0.12), cab=(6, 0, 0), me=(-6.4, 1.0, 4.8), md=(-7.0, 1.0, -2.6), pd=(4.4, 1.0, -1.4), pe=(4.2, 1.0, 1.8), olhos=0, chao=1.0, treme=1, po=(-5, 0.8, 1.4))),
        (1.6, dict(bacia=(1.8, 2.5, 0), cima=(-0.98, 0.14, 0.12), cab=(4, 0, 0)))]

    def pecas(self, rig, est):
        def racha(rig, pose):
            o = rig.o
            (tx, ty, tz), y = o["torso"], o["torso_y"]
            s = 1 if rig.facing_cam((0, 0, 1)) > 0 else -1
            fio = [(1.0, 0.95), (0.55, 0.45), (0.62, 0.2), (0.05, 0.05), (0.12, -0.3), (-0.45, -0.5), (-0.5, -0.95)]
            for r, c in ((0.55, (52, 48, 58)), (0.2, (30, 28, 38))):
                n = 2 + round(est["racha"] * 5)
                chibi.risco(rig, [(x * tx * 0.9, y + b * ty, s * tz * (1.04 - 0.3 * x * x)) for x, b in fio[:n]], c, r=r * (0.6 + 0.6 * est["racha"]), bias=3.2 + r, group="racha")
        return super().pecas(rig, est) + ([racha] if est["racha"] and est["cai"] is None else [])

    def monta(self, rig, facing, pose):
        est = pose["queda"]
        if est["cai"] is None:
            return rig.build(facing, pose)
        fora, q, giro, t = [], Quadro(LADO["cima"], LADO["frente"]), est["giro_mundo"], est["cai"]
        e = -1 if est["outro"] else 1
        cai = lambda p: (p[0] * e, p[1], p[2])                  # o monte é o mesmo de qualquer lado que se olhe
        for nome, (centro, fim, graus, atraso) in BLOCOS.items():
            eixo = (0, 0, 1)
            if nome == "cabeca":
                a, b = Quadro((0, 1, 0), giro(LADO["frente"])), Quadro(cai(ROSTO[0]), cai(ROSTO[1]))
                eixo, graus = entre(a, b)
            else:
                graus *= e
            rig.bloco = Bloco(giro(q.leva((centro[0] * e, *centro[1:]))), cai(fim), eixo, graus, t, atraso)
            for f in rig.build(facing, pose):
                quais = pedaco(f)
                if nome not in quais:
                    continue
                if len(quais) > 1 and isinstance(f, Elipse):
                    if t >= 0.18:                               # no chão, só pedra de quina
                        continue
                    n = rig.bloco.lado(giro(q.leva((-0.5 * e, 0.86, 0))))
                    f.__class__ = Metade
                    f.fio = (n[0], -n[1] * rig.ky + n[2] * rig.kz, 1 if nome == "cima" else -1)
                fora.append(f)
            if nome in ("cima", "baixo") and t >= 0.18:
                rig.bloco, b = None, rig.bloco
                fora += pedra(rig, b.pos, 3.9 if nome == "cima" else 3.3, rig.o["pal"]["shirt"], "bloco" + nome)
        rig.bloco = None
        for n, (de, fim, k, atraso) in enumerate(PEDRAS):
            if t > atraso:
                fora += pedra(rig, Bloco(giro(q.leva((de[0] * e, *de[1:]))), cai(fim), (0, 0, 1), 0, t, atraso).pos, k, rig.o["pal"]["rocha" if n % 2 else "shirt"], "pedra%d" % n)
        rig.out = fora
        return fora


POVOS = {"pedrino": Pedrino, "ignari": Ignari, "velados": Velado, "fairy": Fada, "dragon": Draco, "sibilantes": Sibilante}
NOME = {"pedrino": "Pedrino", "ignari": "Ignari", "velados": "Velado", "fairy": "Fada", "dragon": "Draco", "sibilantes": "Sibilante", "mage": "Mago", "ribeirino": "Ribeirino", "salino": "Salino", "cauri": "Cauri",
        "verdanos": "Verdano", "ambaro": "Âmbaro", "cinzento": "Cinzento", "glaciani": "Glaciani", "ferano": "Ferano", "lunari": "Lunari", "vultari": "Vultari", "musgari": "Musgari", "ferrugem": "Ferrugem",
        "umbrali": "Umbrali", "brennan": "Brennan", "marechal": "Marechal", "aurino": "Aurino", "goblin_warrior": "Goblin", "goblin_hunter": "Caçador", "goblin_rogue": "Ladino", "goblin_poison": "Curandeiro",
        "goblin_barbarian": "Bárbaro", "goblin_king": "Rei goblin"}


def boneco(sid, estagio=1, elemento=None, veste=None, peca=0):
    """peca: a opção do traço que define o povo (estilos.PECAS), por número; None = o corpo sem ela."""
    import estilos
    from mortes_outros import OUTROS
    spec, tr = chibi.SPECIES[sid], estilos.PECAS.get(sid)
    r = spec["make"](estagio, elemento or tr["elemento"]) if spec["elements"] else spec["make"](estagio)
    if veste:
        chibi.OUTFITS[sid][veste](r)
    if tr and peca != 0:
        sem = [f for f in r.o["extras"] if nome(f) not in tr["sai"]]
        onde = next(i for i, f in enumerate(r.o["extras"]) if nome(f) in tr["sai"])
        if peca is not None:
            f = lambda rig, pose, g=tr["opcoes"][peca][2]: g(rig, pose)
            f.peca = tr["sai"][0]
            sem.insert(onde, f)
        r.o["extras"] = tuple(sem)
    M.solta(r)
    r.povo = {**POVOS, **OUTROS}[sid]()
    r.povo.sai = r.povo.sai or (tr["sai"] if tr else ())
    return r


def quadros(sid, vista, desmaio=False, arma=True, cabelo=None, **kw):
    r = boneco(sid, **kw)
    cam = {"cabelo": (chibi.hair_style_fn(cabelo), "cabeca")} if cabelo else {}
    if sid in chibi.GOBLINS:                                    # a arma do goblin faz parte da folha dele
        cam["arma"] = (chibi.GOBLINS[sid]["arma"], "arma")
    elif arma and r.povo.arma:
        cam["arma"] = (chibi.ITEMS[r.povo.arma]["draw"], "arma")
    return M.quadros(r, vista, cam, desmaio)
