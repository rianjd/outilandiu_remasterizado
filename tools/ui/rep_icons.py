"""Ícones 16x16 de reputação de vila (images/gui/rep/<label>.png).
Desenhados à mão em grade de caracteres; contorno escuro de 1 px."""
from pathlib import Path
from PIL import Image

OUT = Path(__file__).resolve().parents[2] / "images/gui/rep"
PAL = {
    "o": (34, 22, 28), "r": (196, 48, 52), "R": (238, 96, 82), "d": (120, 24, 36),
    "y": (250, 214, 92), "Y": (255, 244, 170), "s": (246, 206, 168), "S": (214, 164, 128),
    "w": (250, 250, 250), "g": (150, 150, 160), "G": (98, 100, 112), "b": (84, 140, 220),
    "p": (170, 120, 200), "k": (60, 44, 50), "h": (240, 120, 150),
}
ICONS = {
 "hated": [  # diabinho
  "................",
  "..oo........oo..",
  ".oRo........oRo.",
  ".oRro......orRo.",
  "..orroooooorro..",
  "...orrrrrrrro...",
  "..orRRrrrrRRro..",
  "..orokrrrrkoro..",
  "..orrorrrrorro..",
  "..orrrrrrrrrro..",
  "..orrowwwwwrro..",
  "...orrowwwrro...",
  "....orrrrrro....",
  ".....odddddo....",
  "......oooo......",
  "................"],
 "distrusted": [  # cara desconfiada (olho de lado, sobrancelha)
  "................",
  ".....oooooo.....",
  "...oossssssoo...",
  "..osssssssssso..",
  "..osoooossooso..",
  ".ossssssssssso..",
  ".osswoksswokso..",
  ".ossssssssssso..",
  ".osSssssssssSso.",
  ".ossssssssssso..",
  "..ossssoooooso..",
  "..osssssssssso..",
  "...oSsssssSso...",
  "....oooooooo....",
  "................",
  "................"],
 "neutral": [  # rosto neutro
  "................",
  ".....oooooo.....",
  "...oossssssoo...",
  "..osssssssssso..",
  "..osssssssssso..",
  ".osssssssssssso.",
  ".ossokssssokssо.".replace("о", "o"),
  ".ossokssssoksso.",
  ".osssssssssssso.",
  ".osssssssssssso.",
  ".ossssooooossso.",
  "..osssssssssso..",
  "...oSsssssSso...",
  "....oooooooo....",
  "................",
  "................"],
 "liked": [  # anjinho (auréola + sorriso)
  "....oooooooo....",
  "...oYyyyyyyYo...",
  "....oooooooo....",
  ".....oooooo.....",
  "...oossssssoo...",
  "..osssssssssso..",
  ".ossokssssoksso.",
  ".ossokssssoksso.",
  ".oshsssssssshso.",
  ".osssossssosssо.".replace("о", "o"),
  ".ossssoooossso..",
  "..osssssssssso..",
  "...oSsssssSso...",
  "....oooooooo....",
  "................",
  "................"],
 "hero": [  # coroa de herói com estrela
  "................",
  ".......oo.......",
  "......oYyo......",
  ".oo..oyyyyo..oo.",
  ".oYo.oyyyyo.oYo.",
  ".oyyoyyYYyyoyyo.",
  ".oyyyyyyyyyyyyo.",
  ".oyyyyyryyyyyyo.",
  ".oyyyyrRryyyyyo.",
  ".oyyyyyryyyyyyo.",
  ".oyyyyyyyyyyyyo.",
  ".oddddddddddddo.",
  ".oyyyyyyyyyyyyo.",
  "..oooooooooooo..",
  "................",
  "................"],
}

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, rows in ICONS.items():
        im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        for y, row in enumerate(rows):
            for x, ch in enumerate(row[:16]):
                if ch in PAL:
                    im.putpixel((x, y), PAL[ch] + (255,))
        im.save(OUT / f"{name}.png")
    print("ok", list(ICONS))

if __name__ == "__main__":
    main()
