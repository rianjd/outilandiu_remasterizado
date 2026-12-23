"""Teaser do jogo: grava as tomadas, monta na batida da música e confere.
Passo a passo e tabela "quero mudar X": docs/TEASER_PASSOS.md

    python tests/teaser.py grava   <pasta> [tomada,tomada...]    grava do jogo (tests/teaser.gd)
    python tests/teaser.py monta   <pasta> <saida.mp4>           monta o que está gravado na pasta
    python tests/teaser.py confere <video.mp4> [outro.mp4]       mede cortes x batida e faz as folhas de quadros
    python tests/teaser.py lugares <pasta> "nome,x,y;praia,x,y,m"  fotografa lugares para a abertura
    python tests/teaser.py pulso   <musica>                      mede andamento e fase de uma música

Tudo é contado em BATIDAS (BATIDA quadros). Cada gravação é um par .avi + .log novo na pasta; na
montagem vale a tomada gravada por último. No .avi elas vêm separadas pela cor MARCA (carregando).
"""
import argparse, collections, glob, os, re, shutil, subprocess, sys, time, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# O que muda de máquina para máquina (ou use --godot, --ffmpeg e --encoder)
GODOT = os.environ.get("GODOT") or shutil.which("godot") or ""
FF = os.environ.get("FFMPEG") or shutil.which("ffmpeg") or ""
ENCODER = os.environ.get("ENCODER", "")         # vazio: o primeiro de ENCODERS que funcionar aqui
BITS = ["-b:v", "6500k", "-maxrate", "12M", "-bufsize", "12M"]
ENCODERS = {"h264_nvenc": ["-preset", "p7", "-tune", "hq", "-rc", "vbr", "-cq", "22", "-profile:v", "high"] + BITS,   # placa NVIDIA
            "libx264": ["-preset", "slow", "-crf", "19", "-maxrate", "12M", "-bufsize", "12M", "-profile:v", "high"],
            "h264_mf": ["-b:v", "7500k"],       # Windows sem placa NVIDIA
            "libopenh264": ["-b:v", "7500k"]}

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS, HZ, BATIDA = 1280, 720, 60, 48000, 48
MUSICA, INICIO = RAIZ + "/audio/ambient/song.mp3", 107.52      # s da música em que o vídeo começa: tem de ser uma batida dela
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
    """nome -> (avi, primeiro quadro, quadros), achando no vídeo onde a MARCA some; vale a última gravada"""
    out = {}
    for log in sorted(glob.glob(pasta + "/g*.log")):
        nomes = re.findall(r"^TOMADA (\w+) (\d+)", open(log, encoding="utf8", errors="replace").read(), re.M)
        avi = log[:-4] + ".avi"
        raw = subprocess.run([FF, "-v", "error", "-i", avi, "-vf", "scale=8:4:flags=area", "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        q = np.frombuffer(raw, np.uint8).reshape(-1, 32, 3).astype(int)
        marca = ((q[..., 0] > 200) & (q[..., 1] < 60) & (q[..., 2] > 200)).all(1)
        ini = [i for i in range(1, len(marca)) if marca[i - 1] and not marca[i]][-len(nomes):]
        fim = [i for i in range(1, len(marca)) if not marca[i - 1] and marca[i]][-len(nomes):]
        for (nome, n), a, b in zip(nomes, ini, fim):
            assert b - a == int(n), (log, nome, n, a, b)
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
    return ouve(avi, 2)[a * HZ // FPS:(a + n) * HZ // FPS].copy()


def ouve(arq, canais=1):
    raw = subprocess.run([FF, "-v", "error", "-i", arq, "-vn", "-ac", str(canais), "-ar", str(HZ), "-f", "f32le", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, canais)


def encoder():
    global ENCODER
    if not ENCODER:
        for nome in ENCODERS:
            if subprocess.run([FF, "-v", "error", "-f", "lavfi", "-i", "color=s=1280x720:r=60:d=0.2", "-c:v", nome, *ENCODERS[nome],
                               "-pix_fmt", "yuv420p", "-f", "null", "-"], capture_output=True).returncode == 0:
                ENCODER = nome
                break
        else:
            sys.exit("este ffmpeg não tem nenhum destes: " + ", ".join(ENCODERS))
        print("encoder", ENCODER)
    return ENCODER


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
                            "-i", "-", "-c:v", encoder(), *ENCODERS[encoder()], "-pix_fmt", "yuv420p",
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
    m = ouve(MUSICA, 2)[round(INICIO * HZ):][:amostras].copy()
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
    return mix * .89 / np.abs(mix).max()


# ─── Comandos ────────────────────────────────────────────────────────────────

def cortes():
    """[(quadro do vídeo, nome)] de cada tomada, na ordem"""
    pos, out = 0, []
    for nome, b in ORDEM:
        out.append((round(pos * BATIDA), nome or "preto"))
        pos += b
    return out, round(pos * BATIDA)


def confere_listas():
    """as durações e o em_t de teaser.gd têm de casar com ORDEM"""
    gd = open(RAIZ + "/tests/teaser.gd", encoding="utf8").read()
    dura = {n: float(d) for n, d in re.findall(r'^\t"(\w+)": \{.*?"dura": ([\d.]+)', gd, re.M)}
    em_t = {n: float(t) for n, t in re.findall(r'^\t"(\w+)": \{"em_t": ([\d.]+)', gd, re.M)}
    erros = [] if "const BATIDA := %d\n" % BATIDA in gd else ["BATIDA diferente nos dois arquivos"]
    pos = 0
    for nome, b in ORDEM:
        if nome and dura.get(nome, 0) < b:
            erros.append("%s: ORDEM pede %g batidas, teaser.gd grava %g" % (nome, b, dura.get(nome, 0)))
        if em_t.get(nome, pos) != pos:
            erros.append("%s: entra na batida %g, mas o em_t dela é %g" % (nome, pos, em_t[nome]))
        pos += b
    if erros:
        sys.exit("teaser.gd e teaser.py não casam:\n  " + "\n  ".join(erros))
    return dura


CFG = RAIZ + "/override.cfg"
CFG_MARCA = "; temporário de tests/teaser.py, pode apagar\n"


def abre_godot(pasta, trabalhos, filme):
    """um Godot por trabalho [(nome do arquivo, variáveis)], em janela fora da tela, com o override.cfg só enquanto roda"""
    if not os.path.isfile(GODOT):
        sys.exit("diga onde está o Godot: --godot <caminho> ou a variável GODOT")
    if os.path.exists(CFG) and not open(CFG, encoding="utf8").read().startswith(CFG_MARCA):
        sys.exit("já existe um override.cfg que não é deste script: tire do lugar antes de gravar")
    procs = []
    try:
        # o filme do Godot sai do tamanho do projeto: o dobro do vídeo, para o zoom ficar limpo
        open(CFG, "w", encoding="utf8", newline="\n").write(CFG_MARCA + """[display]
window/size/viewport_width=%d
window/size/viewport_height=%d
window/size/no_focus=true
window/size/borderless=true
window/size/initial_position_type=0
window/size/initial_position=Vector2i(6000, 3000)
[editor]
movie_writer/video_quality=0.95
""" % (W * 2, H * 2))
        for nome, var in trabalhos:
            base = pasta + "/" + nome
            cmd = [GODOT, "--path", RAIZ, "--fixed-fps", str(FPS)] + (["--write-movie", base + ".avi"] if filme else []) + [
                "res://tests/Teaser.tscn", "--", "--saves-dir=" + pasta + "/saves_" + nome[-1]]
            procs.append(subprocess.Popen(cmd, env={**os.environ, **var}, stdout=open(base + ".log", "wb"), stderr=subprocess.STDOUT))
        fim = time.time() + 900
        return [p.wait(max(1, fim - time.time())) for p in procs]
    finally:                                    # também se falhar, estourar o tempo ou der Ctrl+C
        for p in procs:
            if p.poll() is None:
                if os.name == "nt":             # o _console.exe abre outro processo: fecha os dois, pelo id
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
                else:
                    p.kill()
                p.wait()
        if os.path.exists(CFG):
            os.remove(CFG)


def grava(pasta, quais, processos):
    dura = confere_listas()
    nomes = quais.split(",") if quais else list(dict.fromkeys(n for n, _ in ORDEM if n))
    if set(nomes) - set(dura):
        sys.exit("não existe em teaser.gd: " + ", ".join(set(nomes) - set(dura)))
    grupos = [[] for _ in range(min(processos, len(nomes)))]
    for n in sorted(nomes, key=lambda n: -dura[n]):          # divide o tempo de vídeo por igual
        min(grupos, key=lambda g: sum(dura[x] + 1 for x in g)).append(n)
    os.makedirs(pasta, exist_ok=True)
    t0 = time.time()
    selo = time.strftime("g%Y%m%d_%H%M%S_")
    trabalhos = [(selo + str(k), {"QUAIS": ",".join(g), "LUGARES": ""}) for k, g in enumerate(grupos)]
    try:
        voltas = abre_godot(pasta, trabalhos, True)
    except BaseException:                       # parou no meio: a montagem não pode usar estes pedaços
        for nome, _ in trabalhos:
            if os.path.exists(pasta + "/" + nome + ".log"):
                os.replace(pasta + "/" + nome + ".log", pasta + "/" + nome + ".log.falhou")
        raise
    ruim = False
    for (nome, var), volta in zip(trabalhos, voltas):
        log = pasta + "/" + nome + ".log"
        txt = open(log, encoding="utf8", errors="replace").read()
        feitas = re.findall(r"^TOMADA (\w+)", txt, re.M)
        print(nome, " ".join(feitas))
        for t, q in re.findall(r"^ACERTO (\w+) (\d+)", txt, re.M):
            print("  golpe de %s no quadro %s%s" % (t, q, "" if min(int(q) % BATIDA, -int(q) % BATIDA) <= 2 else "  FORA DA BATIDA"))
        if volta or feitas != var["QUAIS"].split(",") or "SCRIPT ERROR" in txt:
            os.replace(log, log + ".falhou")    # sem .log a montagem não usa este .avi
            print("  FALHOU: veja", log + ".falhou")
            ruim = True
    print("gravado em %.0f s" % (time.time() - t0))
    if ruim:
        sys.exit(1)


def passo(pasta):
    """a abertura gravada: o jogador fica no mesmo ponto da tela e o passo não reinicia nos cortes?"""
    linhas = {}
    for log in sorted(glob.glob(pasta + "/g*.log")):
        novo = collections.defaultdict(list)
        for l in re.findall(r"^PASSO (.+)$", open(log, encoding="utf8", errors="replace").read(), re.M):
            novo[l.split()[0]].append(l.split()[2:])
        linhas.update(novo)
    tudo = [l for n, _ in ORDEM for l in linhas.get(n, [])]
    if not tudo:
        return
    ciclo = {a: int(max(float(l[1]) for l in tudo if l[0] == a)) + 1 for a in {l[0] for l in tudo}}
    print("abertura: %d quadros, jogador na tela em %s" % (len(tudo), sorted({(l[2], l[3]) for l in tudo})))
    for a, c in ciclo.items():
        d = [(float(y[1]) - float(x[1])) % c for x, y in zip(tudo, tudo[1:]) if x[0] == y[0] == a]
        print("  %s: o passo avança de %.3f a %.3f por quadro" % (a, min(d), max(d)))


def monta(pasta, saida):
    confere_listas()
    t0 = time.time()
    tom = tomadas(pasta)
    falta = [n for n, b in ORDEM if n and (n not in tom or tom[n][2] < round(b * BATIDA))]
    if falta:
        sys.exit("falta gravar (ou ficou curta): " + ",".join(falta))
    passo(pasta)
    total = cortes()[1]
    print("quadros", total, "=", total / FPS, "s")
    video(pasta, tom, total, pasta + "/mudo.mp4")
    with wave.open(pasta + "/som.wav", "wb") as w:
        w.setparams((2, 2, HZ, 0, "NONE", ""))
        w.writeframes((mistura(tom, total) * 32767).astype(np.int16).tobytes())
    subprocess.run([FF, "-y", "-v", "error", "-i", pasta + "/mudo.mp4", "-i", pasta + "/som.wav", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-movflags", "+faststart", saida], check=True)
    os.remove(pasta + "/mudo.mp4")
    os.remove(pasta + "/som.wav")
    print("%s: %.1f MB, montado em %.0f s" % (saida, os.path.getsize(saida) / 1e6, time.time() - t0))


def ataques(x):
    """força do ataque do som a cada ms"""
    w = 1024
    q = np.lib.stride_tricks.sliding_window_view(np.concatenate([np.zeros(w // 2), x, np.zeros(w)]), w)[::HZ // 1000]
    out, antes = [], None
    for i in range(0, len(q), 4000):            # aos pedaços: a música inteira não cabe na memória
        e = np.log1p(50 * np.abs(np.fft.rfft(q[i:i + 4000] * np.hanning(w))))
        e = np.concatenate([np.zeros((8, e.shape[1])) if antes is None else antes, e])
        out.append(np.maximum(e[8:] - e[:-8], 0).sum(1))
        antes = e[-8:]
    return np.concatenate(out)


def fase(f, periodo):
    """(ms, força, força típica) da grade de `periodo` ms que mais casa com os ataques"""
    k = np.arange(int(len(f) / periodo) - 1) * periodo
    g = np.array([f[(k + p).astype(int)].mean() for p in range(int(periodo))])
    return int(g.argmax()) - 4, g.max(), np.median(g)          # 4 ms: metade da distância comparada em ataques()


def pulso(musica):
    f = ataques(ouve(musica)[:, 0])
    notas = []
    for quadros_ in range(24, 73):              # só andamentos em que a batida é um número inteiro de quadros
        p, forte, tipico = fase(f, quadros_ * 1000 / FPS)
        notas.append((forte / tipico, quadros_, p))
    for nota, q, p in sorted(notas, reverse=True)[:5]:
        print("BATIDA = %d quadros (%.2f bpm), primeira batida em %.3f s, clareza %.2f" % (q, 60 * FPS / q, (p % (q * 1000 / FPS)) / 1000, nota))


def olha(video_, filtro, w, h):
    raw = subprocess.run([FF, "-v", "error", "-i", video_, "-vf", filtro, "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def folha(ims, nomes, colunas, saida):
    h, w = ims[0].shape[:2]
    tela = Image.new("RGB", (colunas * w, -(-len(ims) // colunas) * h))
    for i, (im, nome) in enumerate(zip(ims, nomes)):
        im = Image.fromarray(im)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 8 * len(nome), 11), fill=(0, 0, 0))
        d.text((2, 0), nome, fill=(255, 255, 0))
        tela.paste(im, (i % colunas * w, i // colunas * h))
    tela.save(saida, quality=90)
    print("folha", saida)


def mede(arq):
    """(quadros, {quadro previsto: quadro em que a imagem de fato troca})"""
    q = olha(arq, "scale=64:36:flags=area", 64, 36).astype(float)
    dif = np.concatenate([[0], np.abs(np.diff(q, axis=0)).mean((1, 2, 3))])
    visto = {}
    for c in sorted({c for c, _ in cortes()[0]} | {b * BATIDA for b in TEXTOS}):
        if 0 < c < len(q) - 7:
            visto[c] = c - 6 + int(dif[c - 6:c + 7].argmax())
    return len(q), visto


OLHE = 4


def confere(arq, outro):
    info = subprocess.run([FF, "-hide_banner", "-i", arq], capture_output=True).stderr.decode("utf8", "replace")
    print("\n".join(l.strip()[:150] for l in info.splitlines() if "Duration" in l or "Stream" in l))
    n, visto = mede(arq)
    nomes = collections.defaultdict(list)
    for c, nome in cortes()[0] + [(b * BATIDA, '"%s"' % t) for b, t in TEXTOS.items()]:
        nomes[c].append(nome)
    a = ouve(arq)[:, 0]
    meia = BATIDA * 1000 / FPS / 2
    p, forte, tipico = fase(ataques(a), meia)
    p = p - meia if p > meia / 2 else p
    print("%d quadros = %.2f s; batida do som em %+d ms da grade (força %.0f contra %.0f fora dela)" % (n, n / FPS, p, forte, tipico))
    m = ouve(MUSICA)[:, 0]
    for s in (1, n / FPS / 2, n / FPS - 2):     # o codec atrasou o som?
        k = round(s * HZ)
        x, y = a[k:k + HZ], m[round(INICIO * HZ) + k - 4800:][:HZ + 9600]
        print("  som em %.1f s: atraso de %.2f ms" % (s, (4800 - np.correlate(y, x, "valid").argmax()) * 1000 / HZ))
    pior = 0
    for c, v in visto.items():
        e = v * 1000 / FPS - (round((v * 1000 / FPS - p) / meia) * meia + p) if v == c else (v - c) * 1000 / FPS
        pior = max(pior, abs(e))
        print("  %6.2f s  quadro %4d  troca no %4d  erro %+5.1f ms  %s" % (c / FPS, c, v, e, " ".join(nomes[c])))
    print("maior erro de corte: %.1f ms (o limite é 33)" % pior)
    if outro:
        n2, visto2 = mede(outro)
        muda = [c for c in visto if visto[c] != visto2.get(c)]
        print("contra %s: %d e %d quadros, %d de %d cortes no mesmo quadro%s" % (
            outro, n, n2, len(visto) - len(muda), len(visto), "" if not muda else ", mudaram " + str(muda)))
        # o meio da tela, num quadro longe dos golpes (25%) de cada tomada, comparado com o outro vídeo: quem sumiu ou trocou aparece aqui
        inicio, total = cortes()
        meio = [(c + (d - c) // 4, nome) for (c, nome), (d, _) in zip(inicio, inicio[1:] + [(total, "")]) if nome != "preto"]
        filtro = "select='" + "+".join("eq(n,%d)" % q for q, _ in meio) + "',crop=240:200:520:260,scale=60:50:flags=area"
        x, y = (olha(v, filtro, 60, 50).astype(float) for v in (arq, outro))
        print("  diferença por tomada (0 igual; acima de %d, olhe): " % OLHE + ", ".join(
            "%s %.0f%s" % (nome, d, " <<<" if d > OLHE else "") for (_, nome), d in zip(meio, np.abs(x - y).mean((1, 2, 3)))))
    base = os.path.splitext(arq)[0]
    ims = olha(arq, "select='not(mod(n,30))',scale=300:168:flags=area", 300, 168)
    folha(ims, ["%.1f s" % (i / 2) for i in range(len(ims))], 8, base + "_quadros.jpg")
    abre = [c for c, nome in cortes()[0] if nome.startswith("abre") and c]
    qs = [c + d for c in abre for d in (-2, -1, 0, 1)]
    if qs:
        ims = olha(arq, "select='" + "+".join("eq(n,%d)" % q for q in qs) + "',crop=150:150:565:285,scale=300:300:flags=neighbor", 300, 300)
        folha(ims, [str(q) for q in qs], 8, base + "_cortes.jpg")


def lugares(pasta, quais):
    os.makedirs(pasta, exist_ok=True)
    abre_godot(pasta, [("lugares_0", {"LUGARES": quais, "FOTOS": pasta})], False)
    print("\n".join(re.findall(r"^LUGAR .+|^SCRIPT ERROR.+", open(pasta + "/lugares_0.log", encoding="utf8", errors="replace").read(), re.M)))
    fotos = [f for f in sorted(glob.glob(pasta + "/*_*_*.jpg")) if re.search(r"_\d_(11|19)\.jpg$", f)]
    if fotos:
        folha([np.asarray(Image.open(f).resize((480, 270))) for f in fotos], [os.path.basename(f)[:-4] for f in fotos], 4, pasta + "/lugares.jpg")


if __name__ == "__main__":
    for saida in (sys.stdout, sys.stderr):
        saida.reconfigure(encoding="utf8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comando", choices=["grava", "monta", "confere", "lugares", "pulso"])
    ap.add_argument("onde", help="pasta das gravações, vídeo ou música")
    ap.add_argument("mais", nargs="?", default="", help="tomadas, saída, vídeo para comparar ou lugares")
    ap.add_argument("--godot", default=GODOT)
    ap.add_argument("--ffmpeg", default=FF)
    ap.add_argument("--encoder", default=ENCODER, choices=["", *ENCODERS])
    ap.add_argument("--processos", type=int, default=3, help="quantos Godot ao mesmo tempo na gravação")
    op = ap.parse_args()
    GODOT, FF, ENCODER = op.godot, op.ffmpeg, op.encoder
    onde = os.path.abspath(op.onde).replace("\\", "/")
    if op.comando not in ("grava", "lugares") and not shutil.which(FF):
        sys.exit("diga onde está o ffmpeg: --ffmpeg <caminho> ou a variável FFMPEG")
    if op.comando in ("monta", "lugares") and not op.mais:
        sys.exit("falta o segundo argumento: " + ("a saída .mp4" if op.comando == "monta" else "os lugares"))
    if op.comando == "grava":
        grava(onde, op.mais, op.processos)
    elif op.comando == "monta":
        monta(onde, op.mais)
    elif op.comando == "confere":
        confere(onde, op.mais)
    elif op.comando == "lugares":
        lugares(onde, op.mais)
    else:
        pulso(onde)
