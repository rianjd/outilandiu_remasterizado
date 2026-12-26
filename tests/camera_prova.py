"""A corrida de tests/CameraProva.tscn: mede e grava a câmera e o vento.
    python tests/camera_prova.py mede  <saida.log> <fps> [opcao]     sem janela
    python tests/camera_prova.py grava <saida.avi> <fps> [opcao]     janela pequena, fora da tela
    python tests/camera_prova.py conta <a.log> [b.log ...]           tabela
GODOT nas variáveis de ambiente. Rodar na raiz do projeto."""
import os, subprocess, sys
import numpy as np

W, H = 1280, 720
PARTES = ["reto", "viradas", "meia-volta", "parada", "dash_parado", "dash_correndo"]


def roda(saida, fps, opcao, filma):
    cfg = "override.cfg"
    assert not os.path.exists(cfg), cfg
    base = os.path.splitext(saida)[0]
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
        with open(base + ".log", "wb") as log:
            subprocess.run([os.environ["GODOT"], "--path", ".", "--fixed-fps", str(fps)] + (["--write-movie", saida] if filma else ["--headless"])
                           + ["res://tests/CameraProva.tscn", "--", "--saves-dir=" + base + "_saves"],
                           env={**os.environ, "OPCAO": opcao}, stdout=log, stderr=subprocess.STDOUT, timeout=570)
    finally:
        os.remove(cfg)


def le(log):
    q = [l.split() for l in open(log, encoding="utf8", errors="replace") if l.startswith("Q ") and len(l.split()) == 10]
    return [l[3] for l in q], np.array([[float(l[1]), float(l[2])] + [float(x) for x in l[4:]] for l in q])


# tremor: quanto cada quadro foge da média dos vizinhos (px da tela); 0 = movimento liso
def tremor(p):
    return np.hypot(*(p[1:-1] - (p[:-2] + p[2:]) / 2).T)


def conta(log):
    nome, q = le(log)
    nome = np.array(nome)
    t, corpo, mundo = q[:, 0], q[:, 2:4], q[:, 4:6]
    dt = np.diff(t).mean()
    r = {}
    reto = np.where(nome == "reto")[0]
    reto = reto[len(reto) // 2:]
    r["tremor corpo reto rms"] = np.sqrt((tremor(corpo[reto]) ** 2).mean())
    r["tremor corpo reto max"] = tremor(corpo[reto]).max()
    r["tremor chao reto rms"] = np.sqrt((tremor(mundo[reto]) ** 2).mean())
    v = np.hypot(*np.diff(mundo, axis=0).T) / dt           # px da tela por s
    g = max(1, round(1 / 30 / dt))                         # mudança de velocidade em 1/30 s, igual em qualquer taxa
    vel = (mundo[g:] - mundo[:-g]) / dt / g
    a = np.hypot(*(vel[g:] - vel[:-g]).T)
    cruz = v[reto[:-1]].mean()
    r["corrida px/s"] = cruz
    for p in PARTES:
        i = np.where(nome == p)[0]
        i = i[i < len(a)]
        r[p + " vel max/corrida"] = v[i].max() / cruz
        r[p + " corpo anda na tela px"] = np.hypot(*np.ptp(corpo[i], axis=0))
        r[p + " tranco px/s"] = a[i].max()
    return r


if __name__ == "__main__":
    c, *a = sys.argv[1:]
    if c in ("mede", "grava"):
        roda(a[0], int(a[1]), a[2] if len(a) > 2 else "", c == "grava")
    else:
        t = [conta(x) for x in a]
        print(" " * 40 + "".join("%16s" % os.path.basename(x)[:-4][-15:] for x in a))
        for k in t[0]:
            print("%-40s" % k + "".join("%16.2f" % x[k] for x in t))
