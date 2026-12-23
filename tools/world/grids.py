"""Grades do mundo (um byte por célula) em disco: zlib puro, com o tamanho no manifesto.
WorldData.gd lê com decompress(w * h, COMPRESSION_DEFLATE)."""
import json
import os
import zlib

import numpy as np


def save(folder, **grids):
    """grava <nome>.bin de cada grade e devolve o trecho "grids" do manifesto"""
    out = {}
    for name, a in grids.items():
        a = np.ascontiguousarray(a, np.uint8)
        with open(os.path.join(folder, name + ".bin"), "wb") as f:
            f.write(zlib.compress(a.tobytes(), 9))
        out[name] = {"file": name + ".bin", "w": a.shape[1], "h": a.shape[0]}
    return out


def load(folder, name, world=None):
    """grade gravada, na resolução dela"""
    world = world or json.load(open(os.path.join(folder, "world.json")))
    g = world["water"]["grids"][name]
    return np.frombuffer(zlib.decompress(open(os.path.join(folder, g["file"]), "rb").read()), np.uint8).reshape(g["h"], g["w"])


def halve(a):
    """metade da resolução (média de 2x2), para o que já é borrado"""
    return a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2).mean(axis=(1, 3))
