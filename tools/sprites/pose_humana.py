#!/usr/bin/env python3
"""Poses do humano aprovado (tools/sprites/chibi.py) levadas para o corpo de um bicho grande.

A animação do bicho é a do humano: mesmas poses-chave de perna, braço e tronco. Muda só o
tamanho do osso (`Corpo`) e o peso (quanto afunda, o tempo de cada quadro, a poeira)."""
import math

import chibi

G = math.pi / 180


class Corpo:
    """Medidas do bicho: quadril, abertura dos pés, ombro (r, h) e comprimento do braço."""

    def __init__(self, quadril, pe, ombro, braco, abre=8):
        self.quadril, self.pe, self.ombro, self.braco, self.abre = quadril, pe, ombro, braco, abre
        self.k = quadril / chibi.Rig.DEFAULTS["leg_top"]        # osso do bicho / osso do humano

    def mao(self, arm, lado, cotovelo=0.0):
        """Onde fica a mão para (balanço, abertura) do humano; o antebraço dobra `cotovelo` a mais."""
        sw, out = arm[0] * G, (arm[1] + self.abre) * G * lado
        r, z, h = self.ombro[0] * lado, 0.0, self.ombro[1]
        for a in (sw, sw + cotovelo * G):
            m = self.braco / 2
            r, z, h = r + math.sin(out) * m, z + math.sin(a) * math.cos(out) * m, h - math.cos(a) * math.cos(out) * m
        return (r, z, h)

    def pose(self, p, ergue=1.3, inclina=1.0):
        """Pose do humano -> pose do bicho (pés, mãos, inclinação e altura do corpo)."""
        k, cot = self.k, p.get("elbow", 0.0)
        q = dict(sink=-p.get("bob", 0.0) * k * 0.5, lean=math.sin(p.get("lean", 0) * G) * (self.ombro[1] - self.quadril) * inclina)
        for lado, s in ((1, "r"), (-1, "l")):
            passo, alto = p.get(f"leg_{s}", (0, 0))
            q["f" + s] = (self.pe * lado, passo * k, alto * k * ergue)
            q["h" + s] = self.mao(p.get(f"arm_{s}", (4, 10)), lado, cot)
        return q


def andar(corpo, i, peso, ergue=1.3, correr=False, arma=0.5, **k):
    """Quadro i (0..6, pode ser fração) do andar do humano, com o peso do bicho.
    peso = quanto o corpo afunda do contato até o próximo (lista que cobre meio ciclo)."""
    p = (chibi.pose_run6 if correr else chibi.pose_walk6)(i)
    p["arm_r"] = (p["arm_r"][0] * arma, p["arm_r"][1])           # a mão da arma pesada balança menos
    q = corpo.pose(p, ergue, **k)
    f = (i % 3) / 3 * len(peso)
    lado = -1 if i % 6 < 3 else 1                                # pé que segura o peso (i = 0: o esquerdo bate)
    q["sink"] = peso[int(f)]
    q["sway"] = lado * 1.5 * math.sin(math.pi * (i % 3) / 3)      # o corpo pende para o pé de apoio
    q["twist"] = 0.14 * math.cos(2 * math.pi * i / 6)             # o ombro acompanha o braço que vai à frente
    q["head"] = (-0.4 * q["sway"], 0, -0.25 * max(q["sink"], 0))
    q["apoio"] = q["fl"] if lado < 0 else q["fr"]
    return q


def leva(p, mao, lado="hr"):
    """Põe a mão num ponto fixo do mundo (r, z, h), seja qual for a inclinação e o quanto o corpo afundou."""
    p[lado] = (mao[0] - p.get("sway", 0), mao[1] - p.get("lean", 0), mao[2] + p.get("sink", 0))
    return p


def mistura(a, b, t):
    """Quadro intermediário entre duas poses do bicho."""
    v = lambda x, y: tuple(v(i, j) for i, j in zip(x, y)) if isinstance(x, tuple) else x + (y - x) * t
    return {k: v(a[k], b[k]) if k in a and k in b and a[k] is not None and b[k] is not None else b.get(k, a.get(k)) for k in {**a, **b}}


def lamina(v):
    """Direção da arma do humano (x, y, z) nos eixos do escultor (r, z, h)."""
    return (v[0], v[2], v[1])
