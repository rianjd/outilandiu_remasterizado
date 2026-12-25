#!/usr/bin/env python3
"""Prévia animada dos monstros: cada ação em cena, no chão do bioma e ao lado do humano, com a sombra do corpo e a poeira do jogo.

A poeira e as faíscas são data/world/efeitos.json, com as mesmas contas de scenes/effects/Nuvem.gd e Rajada.gd.
Uso: python tools/sprites/monstros_gif.py <pasta> [id ...]     grava <id>.gif, <id>_quadros.png e folhas/<id>.png/json
"""
import json
import math
import os
import random
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import monstros as M
import monstros_anim as A
import monstros_fx as F
import monstros_prancha as P

EF = json.load(open(os.path.join(P.ROOT, "data/world/efeitos.json"), encoding="utf8"))
DT = 0.04
W, H, Z = 340, 112, 3                                                        # a cena, em px do mundo
VET = {"down": (0, 1), "down_left": (-.707, .707), "left": (-1, 0), "up_left": (-.707, -.707), "up": (0, -1), "up_right": (.707, -.707), "right": (1, 0), "down_right": (.707, .707)}
rng = random.Random(7)


def fonte(t):
    return ImageFont.truetype("arialbd.ttf", t)


def cor(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mescla(a, b, k):
    return tuple(int(x + (y - x) * k) for x, y in zip(a, b))


def entre(v):
    return rng.uniform(*v) if isinstance(v, list) else float(v)


def poe(im, q, x, y):
    """Cola q com o canto em (x, y), mesmo saindo da tela."""
    c = Image.new("RGBA", im.size)
    c.paste(q, (x, y))
    im.alpha_composite(c)


def clareia(q, n):
    b = np.array(q)
    b[..., :3] = 255 - (255 - b[..., :3]) // n
    return Image.fromarray(b)


# ─── Poeira e faísca (Nuvem.gd, Rajada.gd) ───────────────────────────────────
def solta(cena, nome, x, y, d, forca):
    for g in EF["efeitos"][nome].get("particulas", []):
        cores = [cor(c) for c in (EF["chao"].get(cena.bioma, EF["chao"][""]) if g["cor"] == "chao" else EF["materia"]["carne"] if g["cor"] == "materia" else g["cor"])]
        nuvem, larg, leque = g["tipo"] == "nuvem", g.get("larg", [0, 0]), math.radians(g.get("leque", 0)) / 2
        for _ in range(round(g.get("n", 1) * (1 if g.get("fixo") else 1 + (forca - 1) * 0.7))):
            a = math.atan2(d[1], d[0]) + math.radians(g.get("rumo", 0)) + rng.uniform(-leque, leque)
            v, ad = entre(g.get("vel", 0)), entre(g.get("adiante", 0))
            p = dict(g=g, x=x + rng.uniform(-1, 1) * larg[0] + d[0] * ad, y=y + rng.uniform(-1, 1) * larg[1] + d[1] * ad - (rng.random() * g["corpo"] if "corpo" in g else 0),
                     vx=math.cos(a) * v, vy=math.sin(a) * v * g.get("achata", 0.6 if nuvem else 1), t=-entre(g.get("espera", 0)), vida=entre(g.get("vida", 0.3)), freio=g.get("freio", 4 if nuvem else 0))
            if nuvem:
                e, c = cores[1], cores[0]
                p.update(tons=[mescla(e, (0, 0, 0), 0.1), mescla(e, c, 0.35), mescla(c, e, 0.12), mescla(c, (255, 252, 242), 0.45)], raio=entre(g["tam"]) * (1 + (forca - 1) * 0.4),
                         sobe=entre(g.get("sobe", 8)), ang=rng.random() * 6.28, gira=rng.uniform(-2.2, 2.2), brilha=rng.random() < 0.55)
                cena.tufos.append(p)
            else:
                p["vy"] -= entre(g.get("sobe", 0))
                p.update(cor=rng.choice(cores), chao=y + rng.uniform(-1, 3) if g["tipo"] == "lasca" and g.get("grav") else 1e9, forca=forca, tam=entre(g["tam"]) if g["tipo"] != "anel" else 0)
                cena.parts.append(p)


def passa(lista, dt):
    for p in lista:
        p["t"] += dt
        if p["t"] < 0:
            continue
        k = math.exp(-p["freio"] * dt)
        p["vx"], p["vy"] = p["vx"] * k, p["vy"] * k + (0 if "tons" in p or p["g"]["tipo"] == "anel" else p["g"].get("grav", 0) * dt)
        p["x"], p["y"] = p["x"] + p["vx"] * dt, p["y"] + (p["vy"] - p.get("sobe", 0)) * dt
        if p.get("chao", 1e9) < p["y"]:
            p["y"], p["vx"], p["vy"] = p["chao"], p["vx"] * 0.5, -p["vy"] * 0.35
        if "ang" in p:
            p["ang"] += p["gira"] * dt
    lista[:] = [p for p in lista if p["t"] < p["vida"]]


def pinta_nuvem(im, tufos):
    ds = []
    for p in tufos:
        if p["t"] < 0:
            continue
        k = p["t"] / p["vida"]
        r = p["raio"] * (0.45 + 0.55 * math.sin(k / 0.16 * math.pi / 2) if k < 0.16 else 1 - max(0, (k - 0.3) / 0.7) ** 1.6)
        for a, q, e in ((0, 0, 1), (0, .72, .66), (2.2, .66, .6), (4.1, .7, .55)):
            ds.append((p["x"] + math.cos(p["ang"] + a) * 1.25 * r * q * (1 + k / 2), p["y"] + math.sin(p["ang"] + a) * 0.8 * r * q * (1 + k / 2), r * e, p))
    if not ds:
        return
    veu = Image.new("RGBA", im.size)
    d = ImageDraw.Draw(veu)
    for i, (m, s) in enumerate(((1, 0), (.93, .13), (.7, .3), (.42, .5))):
        for x, y, r, p in ds:
            e = round(r * m)
            if (i == 3 and not p["brilha"]) or (e == 0 and (i > 0 or r < 0.35)):
                continue
            x, y = round(x - 0.5 * r * s), round(y - 0.86 * r * s)
            d.ellipse((x - e, y - e, x + e, y + e), fill=p["tons"][i] + (230,))
    im.alpha_composite(veu)


def pinta_parts(im, parts):
    if not parts:
        return
    c = Image.new("RGBA", im.size)
    d = ImageDraw.Draw(c)
    for p in parts:
        if p["t"] < 0:
            continue
        g, k = p["g"], p["t"] / p["vida"]
        a, x, y = g.get("a", 1), round(p["x"]), round(p["y"])
        if g["tipo"] == "lasca":
            e = max(1, round(p["tam"])) - 1
            d.rectangle((x, y, x + e, y + e), fill=p["cor"] + (int(255 * a * min(1, (1 - k) * 3)),))
        elif g["tipo"] == "risco":
            n = math.hypot(p["vx"], p["vy"]) or 1
            t = p["tam"] * (1 - k * k)
            d.line((x, y, x - p["vx"] / n * t, y - p["vy"] / n * t), fill=p["cor"] + (int(255 * a * (1 - k * k)),), width=1 if k > 0.55 else int(entre(g.get("grosso", 1))))
        else:
            r = g["tam"][0] + (g["tam"][1] * p["forca"] - g["tam"][0]) * (1 - (1 - k) ** 2)
            o = r * g.get("oval", 0.5)
            d.ellipse((x - r, y - o, x + r, y + o), outline=p["cor"] + (int(255 * a * (1 - k)),))
    im.alpha_composite(c)


def sombra(im, x, y, s):
    """Elipse em dois degraus; no ar, encolhe e clareia."""
    cx, cy, a, b, g, alto = s
    k = 1 - min(0.5, alto / 26)
    a, b, x, y = a * k + 1, max(2.0, b * k), x + cx, y + cy
    x0, y0 = int(x - a - 3), int(y - a - 3)
    yy, xx = np.mgrid[y0:y0 + int(2 * a + 7), x0:x0 + int(2 * a + 7)]
    u, v = xx + 0.5 - x, yy + 0.5 - y
    r = np.hypot((u * math.cos(g) + v * math.sin(g)) / a, (-u * math.sin(g) + v * math.cos(g)) / b)
    t = np.zeros(r.shape + (4,), np.uint8)
    t[..., :3] = (26, 18, 36)
    t[..., 3] = np.where(r < 1, 87, np.where(r < 1.14, 39, 0)) * k
    poe(im, Image.fromarray(t), x0, y0)


# ─── Atores ──────────────────────────────────────────────────────────────────
class Bicho:
    def __init__(self, chave, res):
        self.chave, self.res, self.ac, self.ev = chave, res, A.acoes(chave), A.EVENTOS[chave.partition(":")[0]]
        self.dire = "left"
        self.toca("idle")

    def toca(self, acao, dire=None):
        self.acao, self.dire, self.t, self.q, self.novo = acao, dire or self.dire, 0.0, 0, True

    def ate(self, k=None):
        """Segundos até o começo do quadro k (ou a ação inteira)."""
        e = self.ac[self.acao]
        return sum(d for d, _ in e["quadros"][:k]) / e["fps"]

    def anda(self, dt):
        """Devolve o quadro que acabou de entrar (ou None)."""
        e = self.ac[self.acao]
        self.t += 0 if self.novo else dt
        t, q = self.t % self.ate() if e["loop"] else self.t, 0
        while q < len(e["quadros"]) - 1 and t >= self.ate(q + 1) - 1e-6:
            q += 1
        entrou = q if q != self.q or self.novo else None
        self.q, self.novo = q, False
        return entrou

    def v(self):
        """px/s agora: quem pula só anda no ar (ritmo); os outros, sempre na passada."""
        e = self.ac[self.acao]
        return e["passada"] * (e["ritmo"][self.q] if e["ritmo"] else 1)

    def img(self, dire=None):
        a, s = self.res[self.acao, dire or self.dire][self.q]
        return Image.fromarray(a), s


def humano(anim):
    j = json.load(open(os.path.join(P.ROOT, "images/sprites/dude.json")))
    (w, h), a = j["cell"], j["anims"][anim]
    f = Image.open(os.path.join(P.ROOT, "images/sprites/dude.png")).convert("RGBA")
    return [f.crop((k * w, a["row"] * h, k * w + w, a["row"] * h + h)) for k in range(a["frames"])], *j["anchor"]


_chao2 = {}


def chao2(bioma):
    """Chão que se repete a cada 256 px, para a esteira das direções."""
    if bioma not in _chao2:
        c, f = P.chao(bioma, 256, 256), Image.new("RGBA", (512, 512))
        for i in range(4):
            f.paste(c, (i % 2 * 256, i // 2 * 256))
        _chao2[bioma] = f
    return _chao2[bioma]


class Cena:
    def __init__(self, chave, res):
        self.chave, self.esp = chave, chave.partition(":")[0]
        self.bioma = M.ESPECIES[self.esp]["bioma"]
        self.esc = M.COMUNS[self.esp]["esc"] if ":" in chave else 1
        self.b, self.tufos, self.parts, self.fx, self.quadros, self.rola = Bicho(chave, res), [], [], [], [], {}
        self.fundo = P.chao(self.bioma, W, H)
        self.fxs = {n: F.pronto(n) for n in F.FX}
        self.hum = {a: humano(a + "_right") for a in ("idle", "hurt")}
        self.y, self.x, self.hx, self.hv, self.ht, self.lado, self.andou = 78, 200, 40, 0.0, 9.0, 0, 0.0

    def efeito(self, nome, x, y, espera=0.0, **k):
        """Os efeitos com desenho próprio (monstros_fx)."""
        self.fx.append(dict(n=nome, x=x, y=y, t=-espera, q=0, fim=False, **k))

    def acerta(self, empurra=60):
        solta(self, "acerto_forte" if empurra > 60 else "acerto", self.hx + 5, self.y - 16, (-1, 0), 1)
        self.ht, self.hv = 0.0, -empurra

    def evento(self, k):
        e = self.b.ev.get(self.b.acao, {}).get(k)
        if not e:
            return
        nome, forca, ad = e
        d = VET[self.b.dire]
        x = self.x + d[0] * ad * self.esc
        if nome == "ferroada":
            self.efeito("ferroada", x, self.y + 3)
        elif nome == "fatuo":
            self.efeito("fatuo", x, self.y + 1, h=9.0, vh=40.0)
        else:
            solta(self, nome, x, self.y, d, forca * self.esc)
            if nome == "pancada" and self.b.acao == "special":               # os cristais nascem em linha, um depois do outro
                for i in range(6):
                    self.efeito("cristal_b" if i % 2 else "cristal", self.x - 40 - i * 17, self.y + (3 if i % 2 else -2), espera=0.10 + i * 0.075, dano=True)

    def anda_fx(self, f):
        q, volta, fps = self.fxs[f["n"]]
        f["t"] += DT
        if f["n"] == "fatuo":                                                # quica até o alvo e estoura
            f["x"] -= 125 * DT
            f["h"], f["vh"] = f["h"] + f["vh"] * DT, f["vh"] - 330 * DT
            if f["h"] < 0:
                f["h"], f["vh"] = 0, 72
                solta(self, "corre", f["x"], f["y"], (-1, 0), 0.8)
            if f["x"] < self.hx + 5:
                f["fim"] = True
                self.efeito("fatuo_estoura", self.hx + 2, self.y + 4)
                self.acerta(30)
                return
        t, i, arde = f["t"] * fps, 0, f.get("arde", 0) * fps
        if volta == (0, len(q) - 1):
            t %= sum(d for d, _ in q)
        elif volta and arde:                                                 # repete a volta até o tempo dela acabar
            ini, fim = sum(d for d, _ in q[:volta[0]]), sum(d for d, _ in q[:volta[1] + 1])
            if t >= arde:
                t = fim + t - arde
            elif t >= fim:
                t = ini + (t - ini) % (fim - ini)
        while i < len(q) and t >= q[i][0]:
            t -= q[i][0]
            i += 1
        f["q"], f["fim"] = min(i, len(q) - 1), i >= len(q)
        if f.get("dano") and i == 2 and abs(f["x"] - self.hx) < 12:
            f["dano"] = False
            self.acerta(110)

    def tique(self, legenda):
        """Um quadro do GIF."""
        self.andou = 0.0
        for _ in range(4):                                                    # o quadro pode trocar no meio do passo
            k = self.b.anda(DT / 4)
            if k is not None:
                self.evento(k)
            self.andou += self.b.v() * DT / 4
        self.x += self.lado * self.andou
        passa(self.tufos, DT)
        passa(self.parts, DT)
        for f in list(self.fx):
            self.anda_fx(f)
        self.fx = [f for f in self.fx if not f["fim"]]
        self.ht += DT
        self.hx, self.hv = self.hx + self.hv * DT, self.hv * math.exp(-7 * DT)

        im = self.fundo.copy()
        bi, bs = self.b.img()
        x, hx, vivos = round(self.x), round(self.hx), [f for f in self.fx if f["t"] >= 0]
        sombra(im, x, self.y, bs)
        sombra(im, hx, self.y, (0, 0, 8, 3.2, 0, 0))
        self.cola_fx(im, [f for f in vivos if f["y"] <= self.y])
        pinta_nuvem(im, [p for p in self.tufos if not p["g"].get("frente")])
        pinta_parts(im, [p for p in self.parts if not p["g"].get("frente")])
        a, ox, oy = self.hum["hurt" if self.ht < 0.35 else "idle"]
        q = a[min(len(a) - 1, int(self.ht * 9))] if self.ht < 0.35 else a[int(self.ht * 2) % len(a)]
        poe(im, clareia(q, 4) if self.ht < 0.10 else q, hx - ox, self.y - oy)
        if self.b.acao == "hurt" and self.b.t < 0.10:                        # o clarão é do jogo (Efeitos), não da folha
            bi = clareia(bi, 3)
        poe(im, bi, x - A.OX, self.y - A.OY)
        self.cola_fx(im, [f for f in vivos if f["y"] > self.y])
        pinta_nuvem(im, [p for p in self.tufos if p["g"].get("frente")])
        pinta_parts(im, [p for p in self.parts if p["g"].get("frente")])
        self.quadros.append(self.monta(im, legenda))

    def cola_fx(self, im, lista):
        for f in lista:
            if f["n"] == "fatuo":
                sombra(im, round(f["x"]), f["y"], (0, 0, 6, 3, 0, f["h"]))
            poe(im, self.fxs[f["n"]][0][f["q"]][1], round(f["x"]) - F.OX, round(f["y"] - f.get("h", 0)) - F.OY)

    def monta(self, im, legenda):
        """Em cima a cena (3x); embaixo a mesma ação em outras cinco direções (2x), com o chão andando na velocidade dela."""
        g = im.resize((W * Z, H * Z), 0)
        d = ImageDraw.Draw(g)
        d.rectangle((0, 0, 16 + d.textlength(legenda, fonte(22)), 34), fill=(36, 40, 30, 255))
        d.text((8, 5), legenda, (250, 244, 226), fonte(22))
        dirs, w, h = ("down", "down_left", "up_left", "up", "right"), W * Z // 10, 92
        out = Image.new("RGBA", (W * Z, H * Z + h * 2 + 4), (46, 52, 40, 255))
        out.paste(g, (0, 0))
        v = self.andou
        for i, n in enumerate(dirs):
            o = self.rola.setdefault(n, [40.0, 40.0])
            o[0], o[1] = (o[0] + VET[n][0] * v) % 256, (o[1] + VET[n][1] * v) % 256
            x0, y0 = round(o[0]) % 256, round(o[1]) % 256
            c = chao2(self.bioma).crop((x0, y0, x0 + w, y0 + h))
            bi, bs = self.b.img(n)
            sombra(c, w // 2, h - 26, bs)
            poe(c, bi, w // 2 - A.OX, h - 26 - A.OY)
            out.paste(c.resize((w * 2, h * 2), 0), (i * w * 2, H * Z + 4))
        return out.convert("RGB")


# ─── Roteiro ─────────────────────────────────────────────────────────────────
ALCANCE = dict(javali=34, urso=38, escorpiao=40, sapo=38, salamandra=36)      # do pé do bicho ao pé do alvo, no golpe comum


def roteiro(chave, res):
    c = Cena(chave, res)
    b, esp, tem = c.b, c.esp, "special" in c.b.ac
    nome = (M.COMUNS[esp]["nome"] + " comum" if ":" in chave else M.ESPECIES[esp]["nome"]).upper()
    v = {a: e["passada"] for a, e in b.ac.items()}
    alc = ALCANCE[esp] * c.esc

    def fica(leg, seg, vx=0.0, faz=None):
        for _ in range(max(1, round(seg / DT))):
            c.x += vx * DT
            c.tique(f"{nome}: {leg}")
            if faz:
                faz()

    def uma(leg, acao, no_golpe=None, vx=0.0):
        """Toca a ação inteira uma vez; no quadro do acerto chama no_golpe."""
        b.toca(acao, "left")
        hit, feito = b.ac[acao]["hit"], []

        def ve():
            if no_golpe and hit is not None and not feito and b.q >= hit:
                feito.append(1)
                no_golpe()
        fica(leg, b.ate(), vx, ve)

    def marca(x, dire="left", hx=40):
        c.x, c.hx, c.hv, c.ht = x, hx, 0.0, 9.0
        c.tufos.clear(), c.parts.clear(), c.fx.clear()
        b.toca("idle", dire)

    marca(110)
    fica("parado", b.ate() * (2 if b.ate() < 1.2 else 1.6))
    marca(230)
    b.toca("walk", "left")
    c.lado = -1
    fica("andar", b.ate() * 4 if b.ac["walk"]["ritmo"] else min(3.0, 150 / v["walk"]))
    c.lado = 0
    marca(60, "right", 25)
    for dire, sinal in (("right", 1), ("left", -1)):
        b.toca("run", dire)
        c.lado = sinal
        fica("correr", b.ate() * round(200 / v["run"] / b.ate()) if b.ac["run"]["ritmo"] else min(2.2, 200 / v["run"]))
        c.lado = 0
        if "freia" in b.ac:                                                   # quem é pesado finca as patas e desliza
            b.toca("freia", dire)
            vf = v["run"]
            for _ in range(round(b.ate() / DT)):
                vf *= 0.62
                fica("freada", DT, sinal * vf if vf > 8 else 0)
            b.toca("idle")
            fica("freada", 0.4)
    marca(70 + alc, hx=70)
    fica("ataque comum", 0.4)
    uma("ataque comum", "attack", c.acerta)
    b.toca("idle")
    fica("ataque comum", 0.7)
    if tem and "special_vai" in b.ac:                                         # corre em linha até o alvo e passa
        marca(270, hx=90)
        fica("ESPECIAL", 0.4)
        ult, bateu = [c.x], []

        def vai():
            if esp == "salamandra" and abs(c.x - ult[0]) > 11 and b.acao != "special_fim":
                ult[0] = c.x
                c.efeito("brasa", c.x + 12, c.y - 1, arde=1.5)
            if not bateu and c.x < c.hx + alc * 0.8:
                bateu.append(1)
                c.acerta(150 if esp == "javali" else 50)
        b.toca("special", "left")
        solto = b.ac["special"]["hit"] or len(b.ac["special"]["quadros"]) - 2
        fica("ESPECIAL", b.ate(solto))
        fica("ESPECIAL", b.ate() - b.ate(solto), -v["special_vai"], vai)
        b.toca("special_vai", "left")
        while c.x > (118 if esp == "javali" else 64):
            fica("ESPECIAL", DT, -v["special_vai"], vai)
        b.toca("special_fim", "left")
        vf = v["special_vai"]
        for _ in range(round(b.ate() / DT)):                                  # freia deslizando
            vf *= 0.72
            fica("ESPECIAL", DT, -vf if vf > 8 else 0)
        b.toca("idle")
        fica("ESPECIAL", 1.4 if esp == "salamandra" else 0.7)
    elif tem:
        marca(60 + dict(urso=112, sapo=130, escorpiao=36)[esp], hx=60)
        fica("ESPECIAL", 0.4)
        uma("ESPECIAL", "special", (lambda: c.acerta(90)) if esp == "escorpiao" else None)
        b.toca("idle")
        fica("ESPECIAL", 1.0)
    marca(70 + alc, hx=70)
    for _ in range(2):
        solta(c, "acerto", c.x - 6, c.y - 14, (1, 0), 1)
        uma("apanhar", "hurt", vx=22)
        b.toca("idle")
        fica("apanhar", 0.35)
    solta(c, "acerto_forte", c.x - 6, c.y - 14, (1, 0), 1)
    uma("morte", "death")
    fica("morte", 1.1)
    return c.quadros


def quadros_png(chave, res, arq):
    """Folha numerada: de lado em 3x, as outras sete direções em 1x."""
    ac = A.acoes(chave)
    fora = np.zeros((A.H, A.W), bool)
    for l in res.values():
        for a, _ in l:
            fora |= a[..., 3] > 0
    y, x = np.nonzero(fora)
    x0, y0, cw, ch = int(x.min()) - 2, int(y.min()) - 2, int(x.max() - x.min()) + 5, int(y.max() - y.min()) + 5
    n, bioma = max(len(e["quadros"]) for e in ac.values()), M.ESPECIES[chave.partition(":")[0]]["bioma"]

    def grade(linhas, z, nome):
        f = P.chao(bioma, cw * n, ch * len(linhas))
        for r, k in enumerate(linhas):
            for q, (a, s) in enumerate(res[k]):
                sombra(f, cw * q + A.OX - x0, ch * r + A.OY - y0, s)
                f.alpha_composite(Image.fromarray(a[y0:y0 + ch, x0:x0 + cw]), (cw * q, ch * r))
        g = f.resize((f.width * z, f.height * z), 0)
        d = ImageDraw.Draw(g)
        for r, k in enumerate(linhas):
            for q in range(len(res[k])):
                if q == 1 and z == 1:
                    continue                                                  # o nome da linha ocupa o lugar do 1
                h = " GOLPE" if ac[k[0]]["hit"] == q and z > 1 else ""
                d.text((cw * q * z + 4, ch * r * z + 2), (nome(k) + " " if q == 0 else "") + str(q) + h, (255, 220, 120) if h else (250, 244, 226), fonte(15 if z > 1 else 10))
        return g
    a = grade([(k, "left") for k in ac], 3, lambda k: k[0])
    outras = [d for d in A.DIRS if d != "left"]
    bs = [grade([(k, d) for k in ac for d in outras[i::4]], 1, lambda k: f"{k[0]} {k[1]}") for i in range(4)]
    out = Image.new("RGB", (max(a.width, sum(b.width + 8 for b in bs)), a.height + 12 + max(b.height for b in bs)), (46, 52, 40))
    out.paste(a, (0, 0))
    for i, b in enumerate(bs):
        out.paste(b, (i * (b.width + 8), a.height + 12))
    out.save(arq, optimize=True)


def faz(tarefa):
    chave, res, pasta = tarefa
    nome = chave.replace(":", "_")
    A.folha(chave, res, os.path.join(pasta, "folhas"))
    quadros_png(chave, res, os.path.join(pasta, nome + "_quadros.png"))
    qs = roteiro(chave, res)
    am = Image.new("RGB", (qs[0].width, qs[0].height * 24))
    for i in range(24):
        am.paste(qs[len(qs) * i // 24], (0, i * qs[0].height))
    hum = np.array(humano("idle_right")[0][0]).reshape(-1, 4)
    cs, n = np.unique(hum[hum[:, 3] > 200][:, :3], axis=0, return_counts=True)
    cs = cs[np.argsort(-n)][:16]                                              # as cores do humano entram exatas; sozinhas elas sumiriam na conta
    pal = Image.new("P", (1, 1))
    pal.putpalette(am.quantize(236, method=0, dither=0).getpalette()[:708] + [int(v) for v in cs.ravel()])
    qs = [q.quantize(palette=pal, dither=0) for q in qs]
    arq = os.path.join(pasta, nome + ".gif")
    qs[0].save(arq, save_all=True, append_images=qs[1:], duration=int(DT * 1000), loop=0, optimize=False)
    return chave, len(qs), round(os.path.getsize(arq) / 1e6, 1)


if __name__ == "__main__":
    pasta, ids = sys.argv[1], sys.argv[2:] or ["javali", "javali:comum", "urso", "urso:comum", "escorpiao", "sapo", "salamandra"]
    os.makedirs(pasta, exist_ok=True)
    with Pool(4) as pool:
        res = {i: A.rende(pool, i) for i in ids}
        for r in pool.imap_unordered(faz, [(i, res[i], pasta) for i in ids]):
            print(*r)
