"""Filma tests/DropsProva.tscn e monta um GIF: python tests/drops_prova.py <pasta de trabalho> <saida.gif> [so_monta]
GODOT na variável de ambiente. Cada tomada tem uma legenda curta."""
import glob, os, shutil, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOME = {"caca": "Caçar", "arvore": "Cortar", "fogo": "Assar (Espaço) e comer (F)"}


def filma(pasta):
    shutil.rmtree(pasta + "/q", ignore_errors=True)
    os.makedirs(pasta + "/q")
    cfg = RAIZ + "/override.cfg"
    assert not os.path.exists(cfg), cfg
    open(cfg, "w").write("[display]\nwindow/size/viewport_width=1280\nwindow/size/viewport_height=720\nwindow/size/no_focus=true\nwindow/size/borderless=true\n"
                         "window/size/initial_position_type=0\nwindow/size/initial_position=Vector2i(6000, 3000)\n")
    try:
        with open(pasta + "/log.txt", "wb") as log:
            subprocess.run([os.environ["GODOT"], "--path", RAIZ, "--fixed-fps", "60", "res://tests/DropsProva.tscn", "--", "--saves-dir=" + pasta + "/saves"],
                           env={**os.environ, "SAIDA": pasta + "/q"}, stdout=log, stderr=subprocess.STDOUT, timeout=260)
    finally:
        os.remove(cfg)


# O meio da tela em 1:1, com as barras, a barra de ações e o que entrou na mochila nos cantos
def recorta(tela):
    im = tela.crop((280, 140, 1000, 580))
    im.paste(tela.crop((0, 0, 300, 105)), (0, 0))
    im.paste(tela.crop((0, 215, 60, 525)), (0, 112))
    im.paste(tela.crop((1090, 615, 1280, 720)), (530, 335))
    return im


def monta(pasta, gif):
    ini = {}
    for l in open(pasta + "/log.txt", encoding="utf8", errors="replace"):
        if l.startswith("TOMADA "):
            ini[int(l.split()[2])] = NOME[l.split()[1]]
    fonte = ImageFont.truetype(RAIZ + "/ui/fonts/Jersey10-Regular.ttf", 26)
    qs, titulo = [], ""
    for i, f in enumerate(sorted(glob.glob(pasta + "/q/*.png"))):
        titulo = ini.get(i, titulo)
        im = recorta(Image.open(f).convert("RGB"))
        ImageDraw.Draw(im).text((310, 6), titulo, font=fonte, fill=(255, 243, 214), stroke_width=3, stroke_fill=(24, 20, 24))
        qs.append(im)
    amostra = Image.new("RGB", (720 * 6, 440 * 6))
    for k in range(36):
        amostra.paste(qs[k * len(qs) // 36], (720 * (k % 6), 440 * (k // 6)))
    pal = amostra.quantize(255, dither=0)
    qs = [q.quantize(palette=pal, dither=0) for q in qs]
    qs[0].save(gif, save_all=True, append_images=qs[1:], duration=80, loop=0, optimize=False)
    print(len(qs), "quadros", round(os.path.getsize(gif) / 1e6, 1), "MB", ini)


if __name__ == "__main__":
    pasta, gif = os.path.abspath(sys.argv[1]).replace("\\", "/"), sys.argv[2]
    if "so_monta" not in sys.argv:
        filma(pasta)
    monta(pasta, gif)
