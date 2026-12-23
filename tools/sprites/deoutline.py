# Tira o anel de contorno escuro (12,15,42) dos monstros e aplica a borda do padrão
# (escuro roxo embaixo/direita, beirada de cima acesa), docs/ARTE.md regra 6.
# Usado por build_sprites.py ("deoutline": True). Manual: deoutline.py <id> [out.png]
import sys, json
from PIL import Image
OUTL = (12, 15, 42)
SHADE = (62, 35, 71)      # sombra puxada para o roxo (goblins)

def near(c, t, tol=10):
    return all(abs(a - b) <= tol for a, b in zip(c[:3], t))

def process(im, outl=OUTL, shade=SHADE):
    im = im.copy(); w, h = im.size; px = im.load()
    def clear(x, y):
        return not (0 <= x < w and 0 <= y < h) or px[x, y][3] == 0
    # 1) remove o anel: contorno encostado no transparente (repete p/ cantos grossos)
    for _ in range(2):
        kill = [(x, y) for y in range(h) for x in range(w)
                if px[x, y][3] and near(px[x, y], outl)
                and any(clear(x+dx, y+dy) for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)))]
        for x, y in kill:
            px[x, y] = (0, 0, 0, 0)
    # 2) linhas internas de contorno restantes -> tom escuro do vizinho
    for y in range(h):
        for x in range(w):
            if px[x, y][3] and near(px[x, y], outl):
                nb = [px[x+dx, y+dy] for dx, dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1))
                      if 0 <= x+dx < w and 0 <= y+dy < h and px[x+dx, y+dy][3] and not near(px[x+dx, y+dy], outl)]
                if nb:
                    c = min(nb, key=lambda c: sum(c[:3]))
                    px[x, y] = tuple(int(c[i]*0.55 + shade[i]*0.45*0.8) for i in range(3)) + (255,)
    # 3) borda do padrão
    src = im.copy(); sp = src.load()
    for y in range(h):
        for x in range(w):
            if not sp[x, y][3]:
                continue
            r, g, b, a = sp[x, y]
            if clear(x, y+1) or clear(x+1, y):
                px[x, y] = (int(r*0.5 + shade[0]*0.5*0.75), int(g*0.5 + shade[1]*0.5*0.75), int(b*0.5 + shade[2]*0.5*0.75), 255)
            elif clear(x, y-1):
                px[x, y] = (min(255, int(r*1.12 + 10)), min(255, int(g*1.12 + 8)), min(255, int(b*1.05 + 4)), 255)
    # o anel tirou 1 px do pé: desce a peça 1 px para o pé encostar no chão
    moved = Image.new('RGBA', im.size); moved.paste(im, (0, 1))
    return moved

def sheet(im, cw, ch):
    """Aplica process() em cada célula da folha."""
    out = Image.new("RGBA", im.size)
    for y in range(0, im.size[1], ch):
        for x in range(0, im.size[0], cw):
            out.paste(process(im.crop((x, y, x+cw, y+ch))), (x, y))
    return out

if __name__ == "__main__":
    n = sys.argv[1]
    im = Image.open("images/sprites/%s.png" % n).convert("RGBA")
    j = json.load(open("images/sprites/%s.json" % n)); cw, ch = j["cell"]
    sheet(im, cw, ch).save(sys.argv[2] if len(sys.argv) > 2 else "images/sprites/%s.png" % n)
