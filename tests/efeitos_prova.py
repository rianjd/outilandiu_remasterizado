"""Grava tests/EfeitosProva.tscn e recorta as tomadas.
    python tests/efeitos_prova.py grava <raiz do projeto> <saida.avi> [tomadas]
    python tests/efeitos_prova.py folha <saida.avi> <tomada> <de> <passo> <n> <png> [avi2]   quadros lado a lado
GODOT e FFMPEG nas variáveis de ambiente."""
import os, re, subprocess, sys
import numpy as np
from PIL import Image

FF, GODOT = os.environ["FFMPEG"], os.environ["GODOT"]
W, H = 1280, 720


def grava(raiz, avi, quais=""):
    cfg = raiz + "/override.cfg"
    assert not os.path.exists(cfg), cfg
    open(cfg, "w", encoding="utf8").write("""[display]
window/size/viewport_width=%d
window/size/viewport_height=%d
window/size/no_focus=true
window/size/borderless=true
window/size/initial_position_type=0
window/size/initial_position=Vector2i(6000, 3000)
[editor]
movie_writer/video_quality=0.95
""" % (W, H))
    try:
        with open(avi[:-4] + ".log", "wb") as log:
            subprocess.run([GODOT, "--path", raiz, "--fixed-fps", "60", "--write-movie", avi, "res://tests/EfeitosProva.tscn", "--",
                            "--saves-dir=" + avi[:-4] + "_saves"], env={**os.environ, "QUAIS": quais}, stdout=log, stderr=subprocess.STDOUT, timeout=500)
    finally:
        os.remove(cfg)


def tomadas(avi):
    nomes = re.findall(r"^TOMADA (\w+) (\d+)", open(avi[:-4] + ".log", encoding="utf8", errors="replace").read(), re.M)
    raw = subprocess.run([FF, "-v", "error", "-i", avi, "-vf", "scale=8:4:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    q = np.frombuffer(raw, np.uint8).reshape(-1, 32, 3).astype(int)
    m = ((q[..., 0] > 200) & (q[..., 1] < 60) & (q[..., 2] > 200)).all(1)
    ini = [i for i in range(1, len(m)) if m[i - 1] and not m[i]][-len(nomes):]
    return {n: (a, int(k)) for (n, k), a in zip(nomes, ini)}


def quadros(avi, a, n):
    p = subprocess.Popen([FF, "-v", "error", "-ss", "%.4f" % max(0, (a - 0.4) / 60), "-i", avi, "-frames:v", str(n), "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    for _ in range(n):
        yield Image.frombuffer("RGB", (W, H), p.stdout.read(W * H * 3), "raw", "RGB", 0, 1)
    p.stdout.close()
    p.wait()


def folha(avi, nome, de, passo, n, png, outro=None):
    larg, alt = 480, 360
    linhas = [avi] + ([outro] if outro else [])
    tela = Image.new("RGB", (larg * min(n, 4) + 0, alt * ((n + 3) // 4) * len(linhas)))
    for l, v in enumerate(linhas):
        a, _ = tomadas(v)[nome]
        for i, q in enumerate(quadros(v, a + de, passo * n)):
            if i % passo == 0:
                k = i // passo
                tela.paste(q.crop((W // 2 - larg // 2, H // 2 - alt // 2 - 20, W // 2 + larg // 2, H // 2 + alt // 2 - 20)),
                           (larg * (k % 4), alt * (k // 4 + l * ((n + 3) // 4))))
    tela.save(png)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "grava":
        grava(*a[1:])
        print(open(a[2][:-4] + ".log", encoding="utf8", errors="replace").read()[-1500:])
    else:
        folha(a[1], a[2], int(a[3]), int(a[4]), int(a[5]), a[6], *a[7:])
