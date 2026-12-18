"""Fatia o pacote Icons32x32 (gratuito) em images/items/icons/<nome>.png.

Uso: .venv/bin/python tools/ui/pack_icons.py <caminho/Icons32x32.png>
Grade 7x12 de células 32x32. Ícones de interface: o contorno escuro é
permitido aqui (exceção da regra de arte, só para UI/inventário).
"""
import os
import sys

from PIL import Image

NAMES = [
    "lingote_ouro", "lingote_prata", "lingote_ferro", "lingote_cobre", "tabua", "tora", "graveto",
    "moeda_ouro", "moeda_prata", "moeda_ferro", "moeda_cobre", "livro", "papel", "pena",
    "chave_ouro", "chave_prata", "chave_ferro", "chave_cobre", "pergaminho", "pergaminho_selado", "pergaminho_azul",
    "ambar", "esmeralda", "rubi", "diamante", "coracao", "caneca_cerveja", "caneca_madeira",
    "minerio_ouro", "minerio_ferro", "minerio_pedra", "minerio_cobre", "carvao", "carta", "pocao_azul",
    "cristal", "cogumelo_marrom", "cogumelo_vermelho", "cogumelo_laranja", "cogumelo_branco", "fungo", "erva",
    "carne_crua", "bife_cru", "frango_cru", "coxa_crua", "maca", "trigo", "saco_farinha",
    "carne_assada", "bife_assado", "frango_assado", "coxa_assada", "bomba", "ovo", "pao",
    "couro", "cranio", "osso", "elmo_osso", "chifres", "ovo_branco", "trouxa",
    "bolota", "pinha", "folha_seca", "tecido", "tecido_vermelho", "dado", "nabo",
    "mandragora", "queijo", "fatia_queijo", "tenaz", "pilao", "gosma", "velas",
    "corda", "la", "mapa", "bolsa", "algibeira", "mochila", "pedra",
]
COLS, CELL = 7, 32

def main(src):
    out = os.path.join(os.path.dirname(__file__), "..", "..", "images", "items", "icons")
    os.makedirs(out, exist_ok=True)
    sheet = Image.open(src).convert("RGBA")
    for i, name in enumerate(NAMES):
        x, y = (i % COLS) * CELL, (i // COLS) * CELL
        sheet.crop((x, y, x + CELL, y + CELL)).save(os.path.join(out, name + ".png"))
    # derivados: cogumelo-azul = cogumelo vermelho com o chapéu girado para azul
    red = Image.open(os.path.join(out, "cogumelo_vermelho.png")).convert("HSV")
    rgba = Image.open(os.path.join(out, "cogumelo_vermelho.png"))
    h, s_, v = red.split()
    h = h.point(lambda x: (x + 150) % 256 if x < 20 or x > 235 else x)
    blue = Image.merge("HSV", (h, s_, v)).convert("RGBA")
    blue.putalpha(rgba.getchannel("A"))
    blue.save(os.path.join(out, "cogumelo_azul.png"))
    print(f"{len(NAMES)} ícones -> images/items/icons/")

if __name__ == "__main__":
    main(sys.argv[1])
