#!/usr/bin/env python3
"""Onde os bichos de fazenda pastam: python tools/world/pastos.py (grava data/world/fazendas.json).
O campo cercado de cada vila é plantação; o pasto é o chão livre mais perto dele, fora de rua, casa, água e
canteiro. `em` e `raio` = o pasto; `abrigo` = junto da cerca, onde passam a noite; `dono` = quem dá falta deles.
Rodar de novo quando o mapa mudar. No fim lista as vilas em que faltou lugar."""
import glob
import json
import os
import struct
import zlib

import numpy as np
from scipy import ndimage as nd

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MUNDO = RAIZ + "/world_data/continent/"
T = 16
LONGE = 34                    # tiles da cerca ao meio do pasto, no máximo
RAIO = {"galinha": 40, "porco": 44, "ovelha": 60, "cabra": 58, "vaca": 74}
QUANTOS = {"galinha": [3, 6], "porco": [2, 4], "ovelha": [5, 8], "cabra": [2, 5], "vaca": [2, 5]}
CRIA = {"grass": ["vaca", "ovelha", "galinha"], "meadow": ["ovelha", "vaca", "galinha"], "forest": ["porco", "galinha"], "darkwood": ["porco", "galinha"],
        "swamp": ["porco", "galinha"], "hills": ["cabra", "ovelha", "galinha"], "rock": ["cabra", "galinha"], "snow": ["ovelha", "cabra"],
        "desert": ["cabra", "galinha"], "ash": ["cabra", "porco"], "redland": ["vaca", "porco", "galinha"]}


class Mapa:
    def __init__(s):
        s.m = json.load(open(MUNDO + "world.json", encoding="utf-8"))
        s.cs, s.cx = s.m["chunk_size"], s.m["chunks_x"]
        s.idx, s.dat = open(MUNDO + "index.bin", "rb").read(), open(MUNDO + "chunks.bin", "rb").read()
        s.trilha, s.agua = s.grade("trail"), s.grade("water")

    def grade(s, n):
        g = s.m["water"]["grids"][n]
        return np.frombuffer(zlib.decompress(open(MUNDO + g["file"], "rb").read()), np.uint8).reshape(g["h"], g["w"])

    def pedaco(s, x, y):
        """(info 32x32, objetos) do chunk"""
        off, tam = struct.unpack_from("<II", s.idx, 20 + 8 * (y * s.cx + x))
        if not tam:
            return np.zeros((s.cs, s.cs), np.uint8), []
        p = zlib.decompress(s.dat[off + 4:off + tam])
        at = 2
        for _ in range(p[1]):
            at += 5 + struct.unpack_from("<I", p, at + 1)[0]
        info = np.frombuffer(p, np.uint8, s.cs * s.cs, at).reshape(s.cs, s.cs)
        at += s.cs * s.cs
        at += 2 + struct.unpack_from("<H", p, at)[0] * 8
        n = struct.unpack_from("<I", p, at)[0]
        return info, (json.loads(p[at + 4:at + 4 + n]) if n else [])

    def janela(s, x0, y0, x1, y1):
        """(chão em que um bicho pode ficar, chão tapado por copa), em tiles do mundo [x0, x1) x [y0, y1)"""
        livre = np.zeros((y1 - y0, x1 - x0), bool)
        coisas = []
        for cy in range(y0 // s.cs, (y1 - 1) // s.cs + 1):
            for cx in range(x0 // s.cs, (x1 - 1) // s.cs + 1):
                info, obj = s.pedaco(cx, cy)
                ox, oy = cx * s.cs, cy * s.cs
                a, b, c, d = max(ox, x0), min(ox + s.cs, x1), max(oy, y0), min(oy + s.cs, y1)
                i = info[c - oy:d - oy, a - ox:b - ox]
                livre[c - y0:d - y0, a - x0:b - x0] = ((i & 0xC0) == 0) & ((i & 0x3F) > 0)
                coisas += [(ox * T + o["x"], oy * T + o["y"], o["kind"]) for o in obj]
        livre &= (s.trilha[y0:y1, x0:x1] == 0) & (s.agua[y0:y1, x0:x1] > 16 / 20 * 255 + 12)
        copa = np.zeros_like(livre)
        for x, y, tipo in coisas:                         # árvore, barril, poste: não estão no info
            i, j = int(y // T) - y0, int(x // T) - x0
            if 0 <= i < livre.shape[0] and 0 <= j < livre.shape[1]:
                livre[i, j] = False
            if tipo == "tree":
                copa[max(0, i - 6):max(0, i + 1), max(0, j - 2):max(0, j + 3)] = True
        return livre, copa


def rua(v, x0, y0, forma):
    m = v.get("ruas") or {}
    fora = np.zeros(forma, bool)
    if m:
        c = np.frombuffer(zlib.decompress(open(MUNDO + m["file"], "rb").read()), np.uint8).reshape(m["h"], m["w"], 4)[..., 0] > 5
        for i, j in zip(*np.nonzero(c)):
            y, x = (m["y"] + i * m["cell"]) // T - y0, (m["x"] + j * m["cell"]) // T - x0
            if 0 <= y < forma[0] and 0 <= x < forma[1]:
                fora[y, x] = True
    return fora


def disco(r):
    k = int(r // T) + 1
    y, x = np.mgrid[-k:k + 1, -k:k + 1]
    return (np.hypot(x, y) * T <= r).astype(float)


def pastos(mapa, vid, v, gente):
    pens = v["farm"]["pens"]
    bioma = mapa.m["biomes"][(mapa.pedaco(*[int(c // T // mapa.cs) for c in v["center"]])[0] & 0x3F).max() - 1]
    roca = pens[0]["rect"]
    x0, y0 = int(roca[0] // T) - LONGE - 8, int(roca[1] // T) - LONGE - 8
    x1, y1 = x0 + int(roca[2] // T) + 2 * LONGE + 16, y0 + int(roca[3] // T) + 2 * LONGE + 16
    livre, copa = mapa.janela(x0, y0, x1, y1)
    bio = mapa.grade("biome")[int(roca[1] // T), int(roca[0] // T)]
    bioma = mapa.m["biomes"][bio - 1]
    livre &= ~rua(v, x0, y0, livre.shape)
    dist = np.full(livre.shape, 1e9)
    for p in pens:                                  # a cerca e um tile de folga
        a, b, c, d = p["rect"][0] // T - x0, p["rect"][1] // T - y0, (p["rect"][0] + p["rect"][2]) // T - x0, (p["rect"][1] + p["rect"][3]) // T - y0
        livre[max(0, b - 1):d + 1, max(0, a - 1):c + 1] = False
    yy, xx = np.mgrid[:livre.shape[0], :livre.shape[1]]
    a, b, c, d = roca[0] / T - x0, roca[1] / T - y0, (roca[0] + roca[2]) / T - x0, (roca[1] + roca[3]) / T - y0
    dist = np.hypot(np.maximum(np.maximum(a - xx, xx - c), 0), np.maximum(np.maximum(b - yy, yy - d), 0))
    folga = nd.distance_transform_edt(livre) * T
    usado, out, falta = np.zeros(livre.shape, bool), [], []
    donos = sorted(n["id"] for n in gente if n["village"] == vid and n["role"] == "farmer")
    for k, tipo in enumerate(CRIA[bioma]):
        achou = None
        for r in (RAIO[tipo], RAIO[tipo] * 0.75):
            m = disco(r)
            cheio = nd.correlate((livre & ~usado).astype(float), m, mode="constant") / m.sum()
            tapado = nd.correlate(copa.astype(float), m, mode="constant") / m.sum()
            ok = (cheio >= 0.82) & (tapado <= 0.3) & (folga >= 20) & (dist <= LONGE)
            if ok.any():
                i, j = np.unravel_index(np.argmin(np.where(ok, dist - 6 * cheio + 24 * tapado, 1e9)), ok.shape)
                achou = (i, j, r)
                break
        if not achou:
            falta.append(tipo)
            continue
        i, j, r = achou
        usado |= np.hypot(yy - i, xx - j) * T <= r + 24
        noite = np.where((folga >= 20) & (dist <= 7) & (np.hypot(yy - i, xx - j) * T <= r + 200), np.hypot(yy - i, xx - j) + 3 * dist, 1e9)
        y, x = np.unravel_index(np.argmin(noite), noite.shape) if noite.min() < 1e9 else (i, j)
        out.append({"tipo": tipo, "n": QUANTOS[tipo], "em": [int((x0 + j) * T + 8), int((y0 + i) * T + 8)], "raio": int(r),
                    "abrigo": [int((x0 + x) * T + 8), int((y0 + y) * T + 8)], "dono": donos[k % len(donos)]})
    return bioma, out, falta


if __name__ == "__main__":
    mapa = Mapa()
    gente = [n for f in glob.glob(RAIZ + "/data/npcs/*.json") for n in json.load(open(f, encoding="utf-8")).get("npcs", [])]
    vilas = {}
    for vid, v in mapa.m["villages"].items():
        if not v.get("farm"):
            print("%-11s sem fazenda no mapa" % vid)
            continue
        bioma, vilas[vid], falta = pastos(mapa, vid, v, gente)
        print("%-11s %-8s %s%s" % (vid, bioma, ", ".join("%s a %d px" % (p["tipo"], np.hypot(p["em"][0] - v["farm"]["rect"][0] - 112, p["em"][1] - v["farm"]["rect"][1] - 80)) for p in vilas[vid]),
                                   "   FALTOU LUGAR: " + ", ".join(falta) if falta else ""))
    linhas = ",\n".join('\t\t"%s": [\n%s\n\t\t]' % (v, ",\n".join("\t\t\t" + json.dumps(p, ensure_ascii=False) for p in ps)) for v, ps in vilas.items() if ps)
    nota = "Bichos de fazenda (tools/world/pastos.py grava; EnemySpawner.gd lê): em e raio = o pasto; abrigo = onde passam a noite; n = quantos; dono = quem dá falta deles."
    open(RAIZ + "/data/world/fazendas.json", "w", encoding="utf-8", newline="\n").write('{\n\t"_nota": %s,\n\t"vilas": {\n%s\n\t}\n}\n' % (json.dumps(nota, ensure_ascii=False), linhas))
