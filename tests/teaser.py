"""Monta o teaser com as tomadas gravadas por tests/teaser.gd.

    python tests/teaser.py <pasta com os .avi e .log> <saida.mp4>

Cada .avi traz tomadas separadas pela cor MARCA (carregando); a ordem e os nomes vêm das
linhas "TOMADA nome quadros" do .log. Tudo aqui é contado em BATIDAS: a música tem 75 bpm
exatos (0,8 s = 48 quadros). O trecho usado começa em 107,52 s: ela abre na batida 10, reforça
na 26 (explosão) e na 34 (nome). Corte, golpe, clarão e texto caem na batida.
"""
import glob, os, re, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FF = os.environ.get("FFMPEG", "C:/Program Files/Virtual Desktop Streamer/ffmpeg.exe")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS, HZ, BATIDA = 1280, 720, 60, 48000, 48
MUSICA, INICIO = RAIZ + "/audio/ambient/song.mp3", 107.52
BARRA = 56                                      # barras de cinema

# (tomada, batidas) na ordem do vídeo; "" é tela preta
ORDEM = [("abre_%02d" % i, 1) for i in range(1, 6)] + [("abre_%02d" % i, .5) for i in range(6, 12)] + [
    ("", 2), ("capital", 3), ("noite", 2), ("conversa", 2), ("nado", 1), ("arvore", 2), ("goblins", 3), ("esqueleto", 2),
    ("ogro", 2), ("minotauro", 3), ("mapa", 1), ("mina", 2), ("", 1), ("fim", 3)]
# batida em que entra (fica uma batida), texto
TEXTOS = {8: "VOCÊ NÃO ESCOLHE", 9: "ONDE NASCE", 11: "25 POVOS", 12: "21 CIDADES", 13: "UM MUNDO",
          14: "QUE LEMBRA DE VOCÊ", 31: "NEM TUDO QUE BRILHA", 32: "É FOGO"}
EMPURRA = {10: .10, 13: .05, 17: .05, 19: .08, 21: .07, 22: .09, 24: .08, 26: .12, 28: .08, 29: .12, 30: .06}   # zoom no tempo forte
CLARAO = {10: 1.0, 26: .75, 34: 1.0}            # corte ou explosão por clarão
VARRE = {15: 1, 20: -1, 27: 1, 31: -1}          # troca de lugar numa varrida com borrão (lado)
ESCURECE = [26]                                 # a imagem apaga um pouco antes de abrir
CALA = [(9, 10), (33, 34)]                      # uma batida de silêncio antes da virada e do nome
BAIXO = {31: 165, 32: 165}                      # px abaixo do centro: a frase não tapa quem corre na mina
GANHO = {"mina": 1.45, "abre_02": 1.2, "abre_04": 1.35, "abre_08": 1.3}   # noites que ficariam escuras numa tela de celular
SOBE = {"conversa": 40}                         # px: livra da barra as respostas do pé da tela
NOME = "OUTILANDIU"
CREME = np.array([255, 243, 214], np.float32)
AZUL = np.array([70, 150, 255], np.float32)


def fonte(tam):
    return ImageFont.truetype(RAIZ + "/ui/fonts/Jersey10-Regular.ttf", tam)


def tomadas(pasta):
    """nome -> (avi, primeiro quadro, quadros), achando no vídeo onde a MARCA some"""
    out = {}
    for log in sorted(glob.glob(pasta + "/" + os.environ.get("LOGS", "r_*") + ".log")):
        nomes = re.findall(r"^TOMADA (\w+) (\d+)", open(log, encoding="utf8", errors="replace").read(), re.M)
        avi = log[:-4] + ".avi"
        raw = subprocess.run([FF, "-v", "error", "-i", avi, "-vf", "scale=8:4:flags=area", "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        q = np.frombuffer(raw, np.uint8).reshape(-1, 32, 3).astype(int)
        marca = ((q[..., 0] > 200) & (q[..., 1] < 60) & (q[..., 2] > 200)).all(1)
        ini = [i for i in range(1, len(marca)) if marca[i - 1] and not marca[i]]
        fim = [i for i in range(1, len(marca)) if not marca[i - 1] and marca[i]]
        ini = ini[-len(nomes):]
        fim = fim[-len(nomes):]
        for (nome, n), a, b in zip(nomes, ini, fim):
            assert b - a == int(n), (nome, n, a, b)
            out[nome] = (avi, a, int(n))
    return out


def quadros(avi, a, n):
    """os quadros da tomada, no tamanho gravado (o dobro do vídeo)"""
    p = subprocess.Popen([FF, "-v", "error", "-ss", "%.4f" % ((a - 0.4) / FPS if a else 0), "-i", avi, "-frames:v", str(n),
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    for _ in range(n):
        b = p.stdout.read(W * H * 12)
        assert len(b) == W * H * 12, (avi, a, n)
        yield Image.frombuffer("RGB", (W * 2, H * 2), b, "raw", "RGB", 0, 1)
    p.stdout.close()
    p.wait()


def som(avi, a, n):
    raw = subprocess.run([FF, "-v", "error", "-i", avi, "-vn", "-ac", "2", "-ar", str(HZ), "-f", "f32le", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, 2)
    return x[a * HZ // FPS:(a + n) * HZ // FPS].copy()


# ─── Imagem ──────────────────────────────────────────────────────────────────

def letreiro(texto, tam, larg):
    """máscara do texto, do maior tamanho que cabe em `larg`"""
    while fonte(tam).getlength(texto) > larg:
        tam -= 2
    f = fonte(tam)
    x0, y0, x1, y1 = f.getbbox(texto)
    im = Image.new("L", (x1 - x0 + 8, y1 - y0 + 8))
    ImageDraw.Draw(im).text((4 - x0, 4 - y0), texto, font=f, fill=255)
    return im


def carimba(im, escala, dx=0.0, dy=0.0):
    """a máscara no centro da tela, em `escala`: (letra, brilho em volta), 0 a 1"""
    w, h = im.size
    k = 1 / escala
    tela = im.transform((W, H), Image.AFFINE, (k, 0, w / 2 - (W / 2 + dx) * k, 0, k, h / 2 - (H / 2 + dy) * k), Image.BILINEAR)
    menor = tela.resize((W // 4, H // 4), Image.BOX)          # o brilho é borrado: basta calcular em 1/4
    halo = sum(np.asarray(menor.filter(ImageFilter.GaussianBlur(r / 4)).resize((W, H), Image.BILINEAR), np.float32) / 255 * f
               for r, f in ((6, .7), (22, .7), (60, .9)))
    return np.asarray(tela, np.float32)[..., None] / 255, halo[..., None]


def frase(q, im, i, preto, dy=0):
    """entra grande e bate no lugar em 5 quadros; depois cresce devagar"""
    letra, halo = carimba(im, 1 + .55 * max(0, 1 - i / 5) ** 2 + .05 * i / BATIDA, 0, dy)
    k = 1.0
    if not preto:
        q = q * (1 - (.15 if dy else .5) * k)
    q = q + CREME * halo * (.10 + .5 * np.exp(-i / 6)) * k
    return q * (1 - letra * k) + (CREME + (255 - CREME) * np.exp(-i / 5)) * letra * k


def borra(q, larg):
    """borrão horizontal de `larg` px"""
    if larg < 2:
        return q
    x = np.concatenate([q[:, larg // 2:0:-1], q, q[:, -2:-2 - (larg - larg // 2):-1]], 1)
    c = np.cumsum(np.concatenate([np.zeros_like(x[:, :1]), x], 1), 1, dtype=np.float32)
    return (c[:, larg:] - c[:, :-larg])[:, :W] / larg


def varre(q, k, lado):
    """k de 0 (parada) a 1 (no corte): a imagem corre para o lado e borra"""
    d = int(900 * k * k) * lado
    x = np.abs((np.arange(W) + d) % (2 * W - 2))
    return borra(q[:, np.where(x < W, x, 2 * W - 2 - x)], int(260 * k))


y, x = np.mgrid[0:H, 0:W].astype(np.float32)
VINHETA = (1 - .30 * np.clip((((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2) / 2, 0, 1) ** 1.5)[..., None]
del x, y


def nome_final(q, im, i, n):
    """bate na tela com clarão e tremida, pulsa a cada batida, cresce e apaga"""
    rng = np.random.default_rng(i)
    t = 14 * .84 ** i
    letra, halo = carimba(im, 1 + 1.1 * max(0, 1 - i / 6) ** 2 + .09 * i / n, *(rng.uniform(-t, t, 2)))
    pulso = .75 + .8 * np.exp(-(i % BATIDA) / 10) + .06 * np.sin(i / 9)
    q = q * (.55 - .2 * min(1, i / 60)) + AZUL * halo * pulso
    # um brilho corre pelas letras na segunda batida
    faixa = np.exp(-((np.arange(W) - (i - BATIDA) / 26 * W) / 60) ** 2)[None, :, None] if i >= BATIDA - 6 else 0
    q = np.minimum(q, 255) * (1 - letra) + np.minimum(CREME * (.93 + .3 * faixa), 255) * letra
    return q * np.clip((n - 1 - i) / 26, 0, 1)


def video(pasta, tom, total, saida):
    enc = subprocess.Popen([FF, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS),
                            "-i", "-", "-c:v", "h264_nvenc", "-preset", "p7", "-tune", "hq", "-rc", "vbr", "-cq", "22",
                            "-b:v", "6500k", "-maxrate", "12M", "-bufsize", "12M", "-profile:v", "high", "-pix_fmt", "yuv420p",
                            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-vf", "scale=out_color_matrix=bt709:out_range=tv", saida], stdin=subprocess.PIPE)
    frases = {b: letreiro(t, 150 if b in BAIXO else 230, 1100) for b, t in TEXTOS.items()}
    nome = letreiro(NOME, 260, 1080)
    pos = 0
    for tomada, dura in ORDEM:
        n = round(dura * BATIDA)
        fonte_q = quadros(*tom[tomada][:2], n) if tomada else (None for _ in range(n))
        for i, im in enumerate(fonte_q):
            f = pos + i                         # quadro do vídeo
            if im is None:
                q = np.zeros((H, W, 3), np.float32)
            else:
                z = 1 + sum(a * np.exp(-(f - b * BATIDA) / 6) for b, a in EMPURRA.items() if 0 <= f - b * BATIDA < BATIDA)
                w, h, s = 2 * W / z, 2 * H / z, SOBE.get(tomada, 0) * 2
                cx, cy = W - w / 2, H - h / 2
                q = np.asarray(im.resize((W, H), Image.BOX, box=(cx, cy, cx + w, cy + h)), np.float32)
                if s:
                    q = np.concatenate([q[s // 2:], np.zeros((s // 2, W, 3), np.float32)])
                q = q * VINHETA * GANHO.get(tomada, 1)
            for b, lado in VARRE.items():
                d = f - b * BATIDA
                if -5 <= d < 5:
                    k = (d + 6) / 6 if d < 0 else (5 - d) / 6
                    q = varre(q, k, lado if d < 0 else -lado)
            for b in ESCURECE:
                d = b * BATIDA - f
                if 0 < d <= 14:
                    q = q * (1 - .6 * (1 - d / 15))
            b = f // BATIDA
            if b in frases:
                q = frase(q, frases[b], f - b * BATIDA, im is None, BAIXO.get(b, 0))
            if tomada == "fim":
                q = nome_final(q, nome, i, n)
            for b, a in CLARAO.items():
                d = f - b * BATIDA
                if 0 <= d < 14:
                    q = q + (255 - np.minimum(q, 255)) * a * (1 - d / 14) ** 2
            q[:BARRA] = q[H - BARRA:] = 0
            enc.stdin.write(np.clip(q, 0, 255).astype(np.uint8).tobytes())
        pos += n
    assert pos == total
    enc.stdin.close()
    enc.wait()


# ─── Som ─────────────────────────────────────────────────────────────────────

def pancada(dura=.7):
    """grave curto que acompanha a batida da música nas entradas fortes"""
    t = np.arange(int(dura * HZ)) / HZ
    return (np.sin(2 * np.pi * (42 * t + 38 * .06 * (1 - np.exp(-t / .06)))) * np.exp(-t / .16) * np.minimum(1, t / .002))[:, None]


def mistura(tom, total):
    """a música na frente; o som do jogo por baixo, nunca acima de 0,4 dela"""
    amostras = total * HZ // FPS
    raw = subprocess.run([FF, "-v", "error", "-i", MUSICA, "-ac", "2", "-ar", str(HZ), "-f", "f32le", "-"], capture_output=True).stdout
    m = np.frombuffer(raw, np.float32).reshape(-1, 2)[round(INICIO * HZ):][:amostras].copy()
    bat = BATIDA * HZ // FPS
    m[:10 * bat] *= 1.5                         # antes de abrir ela é mais baixa
    for de, ate in CALA:                        # o ataque soa e some; volta inteira na batida
        fim = int(.40 * HZ)
        m[de * bat:de * bat + fim] *= (np.linspace(1, 0, fim) ** 1.5)[:, None]
        m[de * bat + fim:ate * bat - 240] = 0
    m[:480] *= np.linspace(0, 1, 480)[:, None]
    solta = int(.9 * HZ)
    m[-solta:] *= (np.linspace(1, 0, solta) ** 1.3)[:, None]
    nivel = np.sqrt((m ** 2).mean())
    fx = np.zeros_like(m)
    pos = 0
    for nome, dura in ORDEM:
        n = round(dura * BATIDA)
        if nome:
            x = som(tom[nome][0], tom[nome][1], n)
            r = min(480, len(x))                # fim de tomada sem estalo
            x[-r:] *= np.linspace(1, 0, r)[:, None]
            forca = np.sqrt((x ** 2).mean()) + 1e-9
            x *= min(1, (.15 if nome.startswith("abre") else .4) * nivel / forca)
            fx[pos * HZ // FPS:][:len(x)] += x
        pos += n
    for b, a in ((8, .5), (9, .6), (10, .8), (26, .7), (34, 1.0)):
        p = pancada() * a * nivel * 1.6
        fx[b * bat:][:len(p)] += p
    mix = m + fx
    mix = np.tanh(mix / np.abs(m).max() * 1.1)
    return m, mix * .89 / np.abs(mix).max()


def monta(pasta, saida):
    tom = tomadas(pasta)
    total = sum(round(n * BATIDA) for _, n in ORDEM)
    print("quadros", total, "=", total / FPS, "s")
    video(pasta, tom, total, pasta + "/mudo.mp4")
    _, mix = mistura(tom, total)
    with wave.open(pasta + "/som.wav", "wb") as w:
        w.setparams((2, 2, HZ, 0, "NONE", ""))
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    subprocess.run([FF, "-y", "-v", "error", "-i", pasta + "/mudo.mp4", "-i", pasta + "/som.wav", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-movflags", "+faststart", saida], check=True)


if __name__ == "__main__":
    monta(sys.argv[1], sys.argv[2])
