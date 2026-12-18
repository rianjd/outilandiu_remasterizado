"""Retoques no estilo do pack aplicados aos atlas HD (chamado por tools/tiles/hd.py).

paint(name, big, hd) recebe o atlas já ampliado (hd x) e devolve o atlas final.

  calçamento (magecity.png tiles 2..3 x 0..3 e village_ground.png): vira a
  cor-chave da grama. As lajes são desenhadas pelo shader do chão
  (shaders/ground.gdshaderinc, path_stones) onde world_data/.../path.bin marca
  caminho: pedras grandes e irregulares como as do pack, com a borda do caminho
  orgânica (pedra a pedra) em vez de seguir o recorte dos tiles.
"""
GRASS_KEY = (128, 157, 73)
SNOW_KEY = (91, 201, 250)          # = SNOW_KEY de shaders/ground.gdshaderinc

# chão de neve em grass.png (tiles x0, y0, x1, y1 exclusivo): vira a cor-chave da
# neve (o shader põe a neve contínua do pack, tools/tiles/grass_texture.py)
SNOW_ALL = [(19, 16, 25, 24), (25, 16, 27, 21), (33, 27, 40, 31), (20, 3, 21, 4)]   # (20,3): chão de palha sob casa antiga na neve
# transições grama/neve: verde -> grama, claro -> neve
SNOW_MIX = [(30, 27, 33, 31)]

# atlas -> retângulos de tiles de 16 px (x0, y0, x1, y1 exclusivo); None = atlas todo
TO_GRASS = {
    "magecity.png": [(2, 0, 4, 4)],
    "village_ground.png": None,
    "grass.png": [(4, 1, 5, 4)],            # trilho de terra antigo (pauzinho atrás das casas)
}


def _fill(im, box):
    px = im.load()
    x0, y0, x1, y1 = box
    for y in range(y0, y1):
        for x in range(x0, x1):
            if px[x, y][3]:
                px[x, y] = GRASS_KEY + (255,)


def _snow(im, box, mix):
    px = im.load()
    x0, y0, x1, y1 = box
    for y in range(y0, y1):
        for x in range(x0, x1):
            p = px[x, y]
            if not p[3]:
                continue
            r, g, b = p[:3]
            if not mix:
                px[x, y] = SNOW_KEY + (255,)
            elif min(r, g, b) > 150:
                px[x, y] = SNOW_KEY + (255,)
            elif g > r + 8 and g >= b:
                px[x, y] = GRASS_KEY + (255,)


def paint(name, big, hd):
    if name == "grass.png":
        t = 16 * hd
        for rects, mix in ((SNOW_ALL, False), (SNOW_MIX, True)):
            for x0, y0, x1, y1 in rects:
                _snow(big, (x0 * t, y0 * t, x1 * t, y1 * t), mix)
    if name not in TO_GRASS:
        return big
    regs = TO_GRASS[name]
    if regs is None:
        _fill(big, (0, 0, big.width, big.height))
    else:
        t = 16 * hd
        for x0, y0, x1, y1 in regs:
            _fill(big, (x0 * t, y0 * t, x1 * t, y1 * t))
    return big
