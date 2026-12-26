"""Filma tests/CriaturasProva.tscn e monta um GIF: python tests/criaturas_prova.py <pasta de trabalho> <saida.gif> [tomadas] [so_monta]
GODOT na variável de ambiente. Cada tomada tem uma legenda curta."""
import glob, os, shutil, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOME = {"javali": "Javali de espinhos", "escorpiao": "Escorpião de vidro", "sapo": "Sapo do brejo", "salamandra": "Salamandra", "urso": "Urso de cristal",
        "animais": "Javalis e urso comuns", "caca": "Caçar no Forte Rubro",
        "aranha": "Aranha de luz", "morcego": "Morcego de fumaça", "caranguejo": "Caranguejo de ruína", "jacare": "Jacaré de brejo vivo", "besouro": "Besouro fornalha",
        "animais2": "Jacaré e caranguejo comuns",
        "rebanho": "O rebanho no pasto da fazenda", "cabras": "O bando anda junto", "galinhas": "Galinhas da fazenda", "margem": "Veados na margem, e o jacaré", "matilha": "Matilha atrás de um bando"}


def filma(pasta, quais):
    shutil.rmtree(pasta + "/q", ignore_errors=True)
    os.makedirs(pasta + "/q")
    cfg = RAIZ + "/override.cfg"
    assert not os.path.exists(cfg), cfg
    open(cfg, "w").write("[display]\nwindow/size/viewport_width=1280\nwindow/size/viewport_height=720\nwindow/size/no_focus=true\nwindow/size/borderless=true\n"
                         "window/size/initial_position_type=0\nwindow/size/initial_position=Vector2i(6000, 3000)\n")
    try:
        with open(pasta + "/log.txt", "wb") as log:
            subprocess.run([os.environ["GODOT"], "--path", RAIZ, "--fixed-fps", "60", "res://tests/CriaturasProva.tscn", "--", "--saves-dir=" + pasta + "/saves"],
                           env={**os.environ, "QUAIS": quais, "SAIDA": pasta + "/q"}, stdout=log, stderr=subprocess.STDOUT, timeout=260)
    finally:
        os.remove(cfg)


def monta(pasta, gif):
    ini = {}
    for l in open(pasta + "/log.txt", encoding="utf8", errors="replace"):
        if l.startswith("TOMADA "):
            ini[int(l.split()[2])] = NOME[l.split()[1]]
    fonte = ImageFont.truetype(RAIZ + "/ui/fonts/Jersey10-Regular.ttf", 26)
    qs, titulo = [], ""
    for i, f in enumerate(sorted(glob.glob(pasta + "/q/*.png"))):
        titulo = ini.get(i, titulo)
        im = Image.open(f).convert("RGB")
        ImageDraw.Draw(im).text((10, 6), titulo, font=fonte, fill=(255, 243, 214), stroke_width=3, stroke_fill=(24, 20, 24))
        qs.append(im)
    amostra = Image.new("RGB", (560 * 6, 350 * 6))
    for k in range(36):
        amostra.paste(qs[k * len(qs) // 36], (560 * (k % 6), 350 * (k // 6)))
    pal = amostra.quantize(255, dither=0)
    qs = [q.quantize(palette=pal, dither=0) for q in qs]
    qs[0].save(gif, save_all=True, append_images=qs[1:], duration=50, loop=0, optimize=False)
    print(len(qs), "quadros", round(os.path.getsize(gif) / 1e6, 1), "MB", ini)


if __name__ == "__main__":
    pasta, gif = os.path.abspath(sys.argv[1]).replace("\\", "/"), sys.argv[2]
    if "so_monta" not in sys.argv:
        filma(pasta, sys.argv[3] if len(sys.argv) > 3 else "")
    monta(pasta, gif)
