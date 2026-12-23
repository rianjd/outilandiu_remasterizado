"""Prévia e medida do tiro com arco, sem gravar nada nas folhas do jogo: copia as folhas das
espécies para uma pasta de rascunho, passa reframe.py nelas (o mesmo que grava de verdade) e monta
  <saída>/arco_mao.png   3 corpos, 8 direções, 6 quadros
  <saída>/arco_tiro.gif  em tempo real, com a flecha do jogo
Mede em cada quadro: mão-madeira e mão-corda, madeira em pé, corda à vista, pixels no rosto.
Depois do OK, grava com: python tools/sprites/reframe.py 9058864 <espécies que usam arco>
Uso: python tools/sprites/arco_previa.py <saída> [espécie ...]   (sem espécie: só monta a prévia)"""
import glob
import json
import math
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi as C  # noqa: E402
import reframe  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

BASE = "9058864"                   # a versão do gerador que fez as folhas de hoje
JOGO = C.OUT_DIR
DIRECOES = [("down", "frente"), ("down_left", "frente-esq."), ("left", "esquerda"), ("up_left", "costas-esq."),
            ("up", "costas"), ("up_right", "costas-dir."), ("right", "direita"), ("down_right", "frente-dir.")]
QUADROS = ["ergue", "encaixa", "puxa", "segura", "solta", "recolhe"]
CORPOS = [("dude", "Humano", ["equip/hair_dude_curto"]), ("anao", "Anão", ["equip/hair_anao"]), ("cauri", "Cauri (corpo largo)", [])]
GRAMA = (104, 140, 84, 255)
CEL = (54, 50)                     # recorte de cada quadro; o pé cai em PE
PE = (27, 42)


def rascunho(ids):
    """Folhas novas numa pasta temporária; as do jogo não são abertas para escrita."""
    tmp = tempfile.mkdtemp(prefix="arco_")
    for sid in ids:
        for sub in ("", "equip", "fx"):
            os.makedirs(os.path.join(tmp, sub), exist_ok=True)
            for f in glob.glob(os.path.join(JOGO, sub, f"{'' if not sub else '*'}{sid}*")):
                if f.endswith((".png", ".json")):
                    shutil.copy(f, os.path.join(tmp, sub))
    C.OUT_DIR = tmp
    reframe.main(BASE, ids)
    return tmp


class Folha:
    def __init__(self, nome, pasta):
        p = os.path.join(pasta, nome)
        self.m, self.im = json.load(open(p + ".json")), Image.open(p + ".png").convert("RGBA")

    def quadro(self, linha, i):
        (cw, ch), r = self.m["cell"], self.m["anims"][linha]["row"]
        return self.im.crop((i * cw, r * ch, (i + 1) * cw, (r + 1) * ch))


def monta(folhas, linha, i, tam=CEL, pe=PE):
    t = Image.new("RGBA", tam, GRAMA)
    for f in folhas:
        if linha in f.m["anims"]:
            c = f.quadro(linha, i)
            t.paste(c, (pe[0] - f.m["anchor"][0], pe[1] - f.m["anchor"][1]), c)
    return t


def mede(sid, pasta):
    """Uma linha por direção e quadro; devolve quantas saíram da regra."""
    corpo, arco = Folha(C.body_id(sid, 1, None), pasta), Folha("equip/arco_curto_" + sid, pasta)
    it, rig = C.ITEMS["arco_curto"], C.SPECIES[sid]["make"](1)
    madeira, corda = {tuple(c) for c in it["wood"]}, (232, 224, 204)
    ax, ay = corpo.m["anchor"]
    bx, by = arco.m["anchor"]
    ruins = 0
    print(f"== {sid}: mão-madeira, mão-corda (px de vão; '-' = mão solta, ou coberta pelo corpo), inclinação, corda à vista, no rosto")
    for d, _ in DIRECOES:
        linha, pegas, txt = "attack_bow_" + d, set(), []
        for i in range(len(QUADROS)):
            px = arco.quadro(linha, i).load()
            pts = {(x - bx, y - by): px[x, y][:3] for x in range(arco.m["cell"][0]) for y in range(arco.m["cell"][1]) if px[x, y][3]}
            mad, cor = [[p for p, c in pts.items() if ok(c)] for ok in (lambda c: c in madeira, lambda c: c == corda)]
            cor_ou_pena = cor + [p for p, c in pts.items() if c == (236, 236, 236)]      # a pena da flecha fica encaixada na corda
            # vão entre a mão (3 x 3 em volta da âncora) e a peça; a mão fechada cobre a peça: 0 = encostada
            vao = lambda h, ps: max(0, min(max(abs(x - math.floor(h[0])), abs(y - math.floor(h[1]))) for x, y in ps) - 2)
            arco_, puxa = corpo.m["hands"]["off"][linha][i], corpo.m["hands"]["main"][linha][i]
            topo, base = min(mad, key=lambda p: p[1]), max(mad, key=lambda p: p[1])
            graus = math.degrees(math.atan2(abs(topo[0] - base[0]), base[1] - topo[1]))
            rosto = corpo.quadro(linha, i).load()
            hx, hy, r = 0.0, -rig.o["head_y"] * C.RES, rig.o["head_r"] * C.RES - 1
            face = sum(1 for x, y in pts if (x + 0.5 - hx) ** 2 + (y + 0.5 - hy) ** 2 <= r * r and rosto[x + ax, y + ay][3])
            v1, v2 = vao(arco_, mad), vao(puxa, cor_ou_pena) if i < 4 and puxa[2] else None
            pegas.add((arco_[0], arco_[1]) if 1 <= i <= 4 else None)
            mal = v1 > 1 or (v2 or 0) > 1 or graus > 5 or len(cor) < 4 or not arco_[2]
            ruins += mal
            txt.append(f"{v1}/{'-' if v2 is None else v2} {graus:.0f}g c{len(cor)} r{face}{' X' if mal else ''}")
        parado = len(pegas - {None}) == 1
        ruins += not parado
        print(f"  {d:11s}", " | ".join(txt), "| arco parado" if parado else "| ARCO ANDA")
    return ruins


def fonte(n):
    try:
        return ImageFont.truetype("arial.ttf", n)
    except OSError:
        return ImageFont.load_default(n)


def folha_png(pasta, sai, z=4):
    cw, ch, esq, topo = CEL[0] * z, CEL[1] * z, 150, 78
    larg, alt = esq + 6 * (cw + 6), len(CORPOS) * (topo + 8 * (ch + 6) + 20)
    o = Image.new("RGBA", (larg, alt), (24, 24, 30, 255))
    dr, y = ImageDraw.Draw(o), 0
    for sid, nome, extra in CORPOS:
        folhas = [Folha(n, pasta) for n in [sid, *extra, "equip/arco_curto_" + sid]]
        dr.text((10, y + 8), nome, font=fonte(32), fill=(246, 226, 180))
        for i, q in enumerate(QUADROS):
            dr.text((esq + i * (cw + 6) + 8, y + 46), f"{i + 1} {q}", font=fonte(24), fill=(230, 230, 230))
        y += topo
        for d, rot in DIRECOES:
            dr.text((10, y + ch // 2 - 14), rot, font=fonte(24), fill=(230, 230, 230))
            for i in range(6):
                t = monta(folhas, "attack_bow_" + d, i)
                o.paste(t.resize((cw, ch), 0), (esq + i * (cw + 6), y))
            y += ch + 6
        y += 20
    o.convert("RGB").save(os.path.join(sai, "arco_mao.png"), optimize=True)


def flecha_jogo(d, t, corpo, linha):
    """(imagem, x, y) da flecha do jogo t segundos depois de sair (Player._shoot_arrow e Fireball)."""
    ang = {"right": 0, "down_right": 45, "down": 90, "down_left": 135, "left": 180, "up_left": 225, "up": 270, "up_right": 315}[d]
    v = (math.cos(math.radians(ang)), math.sin(math.radians(ang)))
    alt = corpo.m["body_height"] * 0.55
    f = Folha("spells/flecha", JOGO)
    im = f.quadro("fly", 0)
    im = im.transpose(Image.FLIP_TOP_BOTTOM) if v[0] < -0.01 else im
    im = im.resize((round(im.width * 0.6), round(im.height * 0.6)), 0).rotate(-ang, resample=0, expand=True)
    h = corpo.m["hands"]["off"][linha][4]
    k = max(0.0, 1.0 - t / 0.08)
    alvo = (v[0] * 10, v[1] * 10 - alt)
    x, y = alvo[0] + (h[0] - alvo[0]) * k + v[0] * 700 * t, alvo[1] + (h[1] - 2 - alvo[1]) * k + v[1] * 700 * t
    return im, x, y


def gif(pasta, sai, z=3):
    """Tempo do jogo: 50 ms cada um dos 4 primeiros, a corda segura 0,4 s (botão apertado), solta e recolhe 100 ms cada; parado entre tiros."""
    tam, pe = (74, 66), (37, 48)
    passos = [("idle", 0, 500, None)] + [("attack_bow", i, 50, None) for i in range(3)] + [("attack_bow", 3, 400, None)]
    passos += [("attack_bow", 4, 20, t) for t in (0.0, 0.02, 0.04, 0.06, 0.08)] + [("attack_bow", 5, 100, None), ("idle", 0, 400, None)]
    quadros, tempos = [], []
    todas = {sid: [Folha(n, pasta) for n in [sid, *extra, "equip/arco_curto_" + sid]] for sid, _, extra in CORPOS}
    for acao, i, ms, voo in passos:
        o = Image.new("RGBA", (tam[0] * 4 * z, tam[1] * 2 * len(CORPOS) * z), GRAMA)
        for n, (sid, _, _) in enumerate(CORPOS):
            for k, (d, _) in enumerate(DIRECOES):
                t = monta(todas[sid], f"{acao}_{d}", i, tam, pe)
                if voo is not None:
                    im, x, y = flecha_jogo(d, voo, todas[sid][0], "attack_bow_" + d)
                    t.paste(im, (round(pe[0] + x - im.width / 2), round(pe[1] + y - im.height / 2)), im)
                o.paste(t.resize((tam[0] * z, tam[1] * z), 0), (k % 4 * tam[0] * z, (n * 2 + k // 4) * tam[1] * z))
        quadros.append(o.convert("RGB").quantize(64, dither=0))
        tempos.append(ms)
    quadros[0].save(os.path.join(sai, "arco_tiro.gif"), save_all=True, append_images=quadros[1:], duration=tempos, loop=0, disposal=1)


def main(sai, ids):
    os.makedirs(sai, exist_ok=True)
    pasta = rascunho(ids or [c[0] for c in CORPOS])
    ruins = sum(mede(sid, pasta) for sid in ids or [c[0] for c in CORPOS])
    print("fora da regra:", ruins)
    if not ids:
        folha_png(pasta, sai)
        gif(pasta, sai)
    shutil.rmtree(pasta)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
