"""Corta mina_aberta.png / mina_selada.png em pedaços conectados (cada pedra solta,
o morro) para o jogo ordenar cada um pela própria base (y-sort), em vez da imagem
inteira por uma linha só. Só recorta a arte existente.
Saída: images/world/mina/pecas_<estado>/NN.png + pecas_<estado>.json
  [{"file", "x", "y", "base"}]  (x, y = canto do recorte; base = última linha opaca + 1)
"""
import json, os, sys
from PIL import Image
from scipy import ndimage
import numpy as np

DIR = "images/world/mina"
COL = 8      # largura das colunas dos pedaços largos
WIDE = 64    # a partir daqui o pedaço vira colunas

def cut(state):
    im = Image.open(f"{DIR}/mina_{state}.png").convert("RGBA")
    a = np.array(im)
    lab, n = ndimage.label(a[:, :, 3] > 0, structure=np.ones((3, 3)))
    out_dir = f"{DIR}/pecas_{state}"
    os.makedirs(out_dir, exist_ok=True)
    for f in os.listdir(out_dir):
        os.remove(os.path.join(out_dir, f))
    pieces = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        comp = lab[sl] == i
        y0, x0 = sl[0].start, sl[1].start
        w = comp.shape[1]
        # pedaço largo (o morro) vira colunas: cada coluna ordena pela própria
        # base, então a boca recuada fica atrás de quem entra nela
        cols = range(0, w, COL) if w > WIDE else [0]
        for cx in cols:
            cw = COL if w > WIDE else w
            m = comp[:, cx:cx + cw]
            rows_any = np.where(m.any(axis=1))[0]
            if len(rows_any) == 0:
                continue
            top, bot = rows_any.min(), rows_any.max() + 1
            m = m[top:bot]
            src = a[y0 + top:y0 + bot, x0 + cx:x0 + cx + m.shape[1]]
            piece = np.zeros(m.shape + (4,), np.uint8)
            piece[m] = src[m]
            opaque = np.where((piece[:, :, 3] == 255).any(axis=1))[0]
            rows = opaque if len(opaque) else np.arange(m.shape[0])
            name = "%03d.png" % len(pieces)
            Image.fromarray(piece).save(os.path.join(out_dir, name))
            pieces.append({"file": name, "x": int(x0 + cx), "y": int(y0 + top), "base": int(y0 + top + rows.max() + 1)})
    json.dump(pieces, open(f"{DIR}/pecas_{state}.json", "w"))
    print(state, len(pieces), "pedaços")

if __name__ == "__main__":
    for s in ("aberta", "selada"):
        cut(s)
