"""Grava tests/EfeitosProva.tscn e recorta as tomadas.
    python tests/efeitos_prova.py grava <raiz do projeto> <saida.avi> [tomadas]
    python tests/efeitos_prova.py monta <antes.avi> <depois.avi> <saida.mp4>      antes e depois lado a lado, com legenda
    python tests/efeitos_prova.py folha <saida.avi> <tomada> <de> <passo> <n> <png> [avi2]   quadros lado a lado
    python tests/efeitos_prova.py lado <antes.avi> <depois.avi> <saida.mp4> <saida.png>   o borrão: tela inteira, lado a lado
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


RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CENAS = [("dash", "DASH", 28, 122), ("corre", "CORRIDA", 0, 150), ("vazio", "GOLPE NO VAZIO", 5, 72), ("acerta", "GOLPE QUE ACERTA", 8, 100),
         ("morte", "MORTE DE INIMIGO", 5, 85), ("magia", "MAGIA: FRACA E CARREGADA", 8, 140), ("dano", "DANO: GOBLIN E OGRO", 5, 122),
         ("arvore", "ÁRVORE CAINDO", 75, 115), ("ogro", "PASSO DO MINOTAURO", 20, 90)]


def monta(antes, depois, saida):
    from PIL import ImageDraw, ImageFont
    fonte = lambda t: ImageFont.truetype(RAIZ + "/ui/fonts/Jersey10-Regular.ttf", t)
    ta, td = tomadas(antes), tomadas(depois)
    som = np.frombuffer(subprocess.run([FF, "-v", "error", "-i", depois, "-vn", "-ac", "2", "-ar", "48000", "-f", "s16le", "-"],
                                       capture_output=True).stdout, np.int16).reshape(-1, 2)
    pcm = []
    v = subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", "60", "-i", "-",
                          "-c:v", "h264_nvenc", "-preset", "p7", "-rc", "vbr", "-cq", "18", "-b:v", "12M", "-pix_fmt", "yuv420p", saida + ".v.mp4"],
                         stdin=subprocess.PIPE)

    def legenda(im, titulo, lados):
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, W, 56), fill=(24, 20, 24))
        d.text((W // 2, 28), titulo, font=fonte(40), fill=(255, 243, 214), anchor="mm")
        for x, t in lados:
            d.text((x, 88), t, font=fonte(34), fill=(255, 231, 174), anchor="mm", stroke_width=3, stroke_fill=(24, 20, 24))
        return im

    def toca(a, n):
        pcm.append(som[a * 800:(a + n) * 800])

    for nome, titulo, de, n in CENAS:
        a, b = ta[nome][0] + de, td[nome][0] + de
        x, y = 481 + {"magia": 80, "arvore": 40, "ogro": 60, "corre": 0}.get(nome, 0), 176 - 40 * (nome == "arvore")
        for qa, qd in zip(quadros(antes, a, n), quadros(depois, b, n)):
            im = Image.new("RGB", (W, H))
            for q, ox in ((qa, 0), (qd, W - 636)):         # o dobro do tamanho do jogo, para se ver o personagem
                im.paste(q.crop((x, y, x + 318, y + 332)).resize((636, 664), 0), (ox, 56))
            v.stdin.write(legenda(im, titulo, ((318, "ANTES"), (962, "DEPOIS"))).tobytes())
        toca(b, n)
    # a nuvem de perto, na metade da velocidade; depois a tela inteira
    a = td["dash"][0] + 38
    for q in quadros(depois, a, 58):
        im = legenda(q.crop((400, 270, 720, 450)).resize((W, H), 0), "A FUMAÇA DE PERTO, NA METADE DA VELOCIDADE", ())
        v.stdin.write(im.tobytes() * 2)
    pcm.append(np.zeros((58 * 2 * 800, 2), np.int16))
    for nome, titulo, de, n in (("dash", "TELA INTEIRA: DASH", 30, 60), ("dano", "TELA INTEIRA: DANO", 84, 44)):
        for q in quadros(depois, td[nome][0] + de, n):
            v.stdin.write(legenda(q, titulo, ()).tobytes())
        toca(td[nome][0] + de, n)
    v.stdin.close()
    v.wait()
    p = np.concatenate(pcm)
    subprocess.run([FF, "-v", "error", "-y", "-i", saida + ".v.mp4", "-f", "s16le", "-ar", "48000", "-ac", "2", "-i", "-", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", saida], input=p.tobytes())
    os.remove(saida + ".v.mp4")
    print("%.1f s" % (len(p) / 48000))


def lado(antes, depois, mp4, png):
    from PIL import ImageDraw, ImageFont
    fonte = lambda t: ImageFont.truetype(RAIZ + "/ui/fonts/Jersey10-Regular.ttf", t)
    L, A, TOPO = 960, 540, 50
    par = [list(quadros(v, tomadas(v)["borrao"][0], 328)) for v in (antes, depois)]

    def junta(i, texto, larg=L, alt=A):
        im = Image.new("RGB", (larg * 2 + 4, alt + TOPO), (24, 20, 24))
        d = ImageDraw.Draw(im)
        for k, nome in enumerate(("HOJE", "DEPOIS")):
            im.paste(par[k][i].resize((larg, alt), Image.LANCZOS), (k * (larg + 4), TOPO))
            d.text((k * (larg + 4) + larg // 2, TOPO // 2), nome + ": " + texto, font=fonte(36), fill=(255, 243, 214), anchor="mm")
        return im

    fases = [(0, "corrida"), (70, "virada"), (165, "parada"), (213, "dash"), (268, "dash na diagonal")]
    v = subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (L * 2 + 4, A + TOPO), "-r", "60", "-i", "-",
                          "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
    for i in range(328):
        v.stdin.write(junta(i, [t for a, t in fases if a <= i][-1]).tobytes())
    for i in range(213, 255):
        v.stdin.write(junta(i, "dash, 4 vezes mais devagar").tobytes() * 4)
    v.stdin.close()
    v.wait()
    q = int(os.environ.get("QUADRO", 224))
    cheio = junta(q, "quadro do dash", W, H)
    im = Image.new("RGB", (cheio.width, cheio.height + 484), (24, 20, 24))
    im.paste(cheio, (0, 0))
    for k in (0, 1):                                    # a borda de perto, em cima da tela inteira
        im.paste(par[k][q].crop((640, 480, 1280, 720)).resize((1280, 480), 0), (k * (W + 4), cheio.height + 4))
    im.save(png)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "grava":
        grava(*a[1:])
        print(open(a[2][:-4] + ".log", encoding="utf8", errors="replace").read()[-1500:])
    elif a[0] == "monta":
        monta(*a[1:])
    elif a[0] == "lado":
        lado(*a[1:])
    else:
        folha(a[1], a[2], int(a[3]), int(a[4]), int(a[5]), a[6], *a[7:])
