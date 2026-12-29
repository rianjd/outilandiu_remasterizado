#!/usr/bin/env python3
"""Ossel sentado no chão, de pernas cruzadas, com o cordão de nós no peito.
O corpo é o do jogo (vultari, gavião, crista penacho) montado pelo mesmo boneco das quedas (mortes.py): só a pose e o cordão são novos.
As cores já saem trocadas para as dele (a mesma conta de Aparencia.tabela com a semente "sangue_visita_ossel").
Uso: python3 tools/sprites/ossel_sentado.py [ampliação.png]   -> images/sprites/ossel_sentado.png/.json
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi as C  # noqa: E402
import estilos as E  # noqa: E402
import mortes as M  # noqa: E402
import numpy as np  # noqa: E402
from mortes_outros import Vultari  # noqa: E402
from PIL import Image  # noqa: E402

VISTAS = ["down", "down_left", "left", "up_left", "up", "up_right", "right", "down_right"]
TROCA = {"836042": "8d5d34", "644e43": "6c4e3e", "472f28": "4d2c22", "372521": "3b231d", "b29d76": "c0a36d", "e29155": "e2b390", "a68544": "a6936d"}
# visto de frente: bacia no chão, costas curvas de velho, pés cruzados na frente, mãos juntas no colo
SENTADO = dict(M.FRENTE, bacia=(0, 1.7, -0.8), cima=(0, 1, 0.12), cab=(4, 0, 0), md=(-3.5, 2.9, 2.0), me=(3.5, 2.9, 2.0), cd=(-1, 0.1, -0.5), ce=(1, 0.1, -0.5), penas=0)
FOLEGO = [(0.0, 3), (0.5, 2), (1.0, 3), (0.5, 2)]                    # solta, sobe, cheio, desce (tempos em passos de 1/4 s)
CORDA, NO = (176, 146, 104), (236, 222, 186)
CELULA, ANCORA = (48, 56), (24, 44)


class Sentado(Vultari):
    def pernas(self, rig, pose):
        """pernas de ave cruzadas no chão: coxa emplumada para fora, canela que volta por dentro e os três dedos do outro lado"""
        pal, leva = rig.o["pal"], pose["queda"]["giro_mundo"]
        no = lambda x, y, z: M.Mundo(leva((x, y, z)))
        sombra = (pal["pants"][1],) * 2
        for lado, frente in ((-1, 0.0), (1, 0.9)):                    # a de lá da mão direita passa na frente
            anca, joelho, pe = (lado * 1.4, 1.6, -0.2), (lado * 4.4, 1.3, 1.9), (-lado * 1.5, 0.7, 3.5 + frente)
            rig.capsule(no(*anca), no(*joelho), 1.6, pal["pants"], group="coxa%d" % lado, bias=1.5)
            meio = C._lerp(joelho, pe, 0.55)
            rig.capsule(no(*joelho), no(*meio), 1.3, pal["pants"] if lado > 0 else sombra, group="canela%d" % lado, bias=2.0 + frente)
            rig.capsule(no(*meio), no(*pe), 0.75, pal["leg"], group="pe%d" % lado, bias=2.1 + frente)
            for d in (-0.8, 0.0, 0.8):
                rig.capsule(no(*pe), no(pe[0] - lado * 1.5, 0.6, pe[2] + d), 0.45, pal["leg"], group="pe%d" % lado, bias=2.2 + frente)
        return True


def asas_fechadas(rig, pose):
    """as mesmas penas do braço (chibi.wing_arms), recolhidas: descem do ombro pelo flanco e pousam no chão atrás dele"""
    pal, leva, o = rig.o["pal"], pose["queda"]["giro_mundo"], rig.o
    for lado in (-1, 1):
        for j in range(4):
            raiz = rig._inteiro((lado * (o["shoulder"][0] + 0.2), o["shoulder"][1] - 0.2 - 0.75 * j, -0.5 + 0.1 * j))
            ponta = leva((lado * (2.0 + 0.75 * j), 0.7, -3.6 + 0.55 * j))
            C.feather(rig, M.Mundo(raiz), M.Mundo(ponta), 1.3, pal["wing"][j % 2], pal, -0.5 - 0.02 * j, "asa%d" % lado, bar=0.16)


# o cordão, por cima do quadro pronto e preso ao peito: c = fio, n = nó; o de baixo é o último
CORDAO = {"down": ["c.......c", "n.......n", ".c.....c.", ".cn...nc.", "...ccc...", "....nn...", "....nn...", "....c...."],
          "down_left": ["c.....c", "n.....n", ".c...c.", "..n.n..", "..cc...", "..nn...", "..nn...", "...c..."]}
CORDAO["down_right"] = [l[::-1] for l in CORDAO["down_left"]]


def cordao(q, rig, vista):
    linhas = CORDAO.get(vista, [])
    o = rig.o
    x, y = rig.P((0, o["shoulder"][1] - 0.6, o["torso"][2]))
    x, y = round(x * C.RES) - len((linhas or [""])[0]) // 2, round(y * C.RES)
    for j, l in enumerate(linhas):
        for i, c in enumerate(l):
            if c != "." and q[y + j, x + i, 3]:
                q[y + j, x + i, :3] = NO if c == "n" else CORDA


def quadro(vista, folego):
    rig = M.solta(C.SPECIES["vultari"]["make"](1))
    rig.povo = Sentado()
    rig.o["extras"] = tuple(f for f in rig.o["extras"] if f not in (C.crista_leque, C.wing_arms)) + (E.penacho, asas_fechadas)
    rig.side_view, rig.mirror = vista in ("left", "right"), False
    graus = {"down": 0, "down_left": -45, "left": -90, "up_left": -135, "up": 180, "up_right": 135, "right": 90, "down_right": 45}[vista]
    est = M.escala(M.gira(dict(SENTADO, folego=folego), graus), rig.o["leg_top"] / 4.8)
    est["giro_mundo"], est["outro"] = M._giro(graus, 0), 0
    x, y, z = est["cima"]
    est["cima"] = (x, y + 0.09 * folego, z)
    b = est["bacia"]
    est["bacia"] = (b[0], b[1] + 0.85 * folego, b[2])                  # peito, cabeça e braço sobem 1 px; as pernas ficam no chão
    t = rig.o["torso"]
    rig.o["torso"] = (t[0] + 0.45 * folego, t[1], t[2] + 0.45 * folego)
    formas = rig.povo.monta(rig, C.DIRS[vista], {"queda": est, "cloth": (0.05, 0.0, 0.05, 0.0)})
    q = np.array(rig.povo.acaba(rig, C.render([M.sem(f) for f in formas]), formas, est))
    for de, para in TROCA.items():
        a, b = bytes.fromhex(de), bytes.fromhex(para)
        q[(q[..., :3] == list(a)).all(-1), :3] = list(b)
    cordao(q, rig, vista)
    return Image.fromarray(q)


def main(olhar=None):
    (w, h), (ax, ay) = CELULA, ANCORA
    f = Image.new("RGBA", (w * len(FOLEGO), h * len(VISTAS)))
    for l, v in enumerate(VISTAS):
        for i, (ar, _) in enumerate(FOLEGO):
            q = quadro("left" if v == "right" else v, ar)
            if v == "right":                                          # a esquerda espelhada em volta do pé
                m = np.array(q)[:, ::-1]
                q = Image.fromarray(np.roll(m, 2 * C.FOOT_PX[0] - q.width, 1))
            bb, x, y = q.getbbox(), C.FOOT_PX[0] - ax, C.FOOT_PX[1] - ay
            assert bb[0] >= x and bb[1] >= y and bb[2] <= x + w and bb[3] <= y + h, (v, bb, x, y)
            f.paste(q.crop((x, y, x + w, y + h)), (i * w, l * h))
    p = os.path.join(C.OUT_DIR, "ossel_sentado")
    f.save(p + ".png", optimize=True)
    json.dump({"id": "ossel_sentado", "cell": CELULA, "anchor": ANCORA, "generated_by": "tools/sprites/ossel_sentado.py", "species": "vultari",
               "anims": {"sit_" + v: {"row": l, "frames": len(FOLEGO), "fps": 4, "loop": True, "times": [t for _, t in FOLEGO]} for l, v in enumerate(VISTAS)}},
              open(p + ".json", "w"), indent=1)
    if olhar:
        t = Image.new("RGBA", (w * 8, h * 2), (160, 88, 66, 255))
        for l in range(8):
            for k, i in enumerate((0, 2)):
                t.alpha_composite(f.crop((i * w, l * h, i * w + w, l * h + h)), (l * w, k * h))
        t.resize((t.width * 4, t.height * 4), 0).convert("RGB").save(olhar)


if __name__ == "__main__":
    main(*sys.argv[1:])
