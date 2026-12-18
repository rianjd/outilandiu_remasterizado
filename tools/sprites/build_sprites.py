#!/usr/bin/env python3
"""
Padroniza as spritesheets de personagens (que vieram de fontes diferentes)
em um único formato que o jogo entende.

Entrada : as folhas originais em images/ (NÃO são modificadas)
Saída   : images/sprites/<id>.png   — uma animação por linha, células de tamanho fixo
          images/sprites/<id>.json  — célula, âncora (pé) e lista de animações
          tools/sprites/preview/<id>.png — prancha para conferência visual

O que o script normaliza:
  * layout: cada animação vira uma linha, com nomes padrão
      idle_*, walk_*, attack_*, cast_*, hurt_*, death   (* = down/left/right/up)
  * registro: todos os quadros alinhados pelo PÉ do personagem (nada "pula"
    ao trocar de animação, mesmo vindo de folhas com tamanhos de quadro diferentes)
  * escala: cada folha de origem é redimensionada para a altura-alvo do
    personagem, na mesma densidade de pixel dos tiles (16 px) do mapa
  * espelhamento: quando só existe um lado (battlers do RPG Maker MV olham
    só para a esquerda), o outro é gerado espelhando
  * animações derivadas: quando a arte original não tem uma ação, ela é
    gerada a partir de quadros existentes, só com operações exatas de pixel
    (deslocar, inclinar por linhas, clarear, dissolver, sobrepor efeito) —
    nada de rotação ou escala fracionária, para não borrar a arte

Os personagens jogáveis agora são desenhados por tools/sprites/chibi.py, no
mesmo estilo dos inimigos. As especificações antigas deles continuam aqui
("classic"): pedidas explicitamente, saem como <id>_classic e não substituem
os novos.

Uso:  python3 tools/sprites/build_sprites.py            # inimigos
      python3 tools/sprites/build_sprites.py dude ...   # gera dude_classic
"""
import json
import os
import sys

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(ROOT, "images", "sprites")
PREVIEW_DIR = os.path.join(ROOT, "tools", "sprites", "preview")

# Altura (em pixels do mundo) do corpo parado de cada tipo de personagem.
# O Humano (dude.png) já está nessa densidade: ele é a referência.
HUMANOID_HEIGHT = 32

FOOT_PAD = 2          # espaço entre o pé e a borda inferior da célula
ALPHA_CUTOFF = 110    # alpha mínimo para um pixel contar como opaco após reduzir


# ─── Formatos de origem ──────────────────────────────────────────────────────

def mv_sv(motion, frames=(0, 1, 2)):
    """Índices de um battler lateral do RPG Maker MV (9x6 quadros, 18 movimentos de 3)."""
    group, row = divmod(motion, 6)
    return [row * 9 + group * 3 + k for k in frames]

# Movimentos do battler MV
MV_WALK, MV_WAIT, MV_CHANT, MV_GUARD, MV_DAMAGE, MV_EVADE = 0, 1, 2, 3, 4, 5
MV_THRUST, MV_SWING, MV_MISSILE, MV_SKILL, MV_SPELL, MV_ITEM = 6, 7, 8, 9, 10, 11
MV_ESCAPE, MV_VICTORY, MV_DYING, MV_ABNORMAL, MV_SLEEP, MV_DEAD = 12, 13, 14, 15, 16, 17


def walk_3x4(sheet, fps=6):
    """Folha de andar estilo RPG Maker: linhas baixo/esquerda/direita/cima, 3 quadros."""
    anims = {}
    for row, d in enumerate(["down", "left", "right", "up"]):
        base = row * 3
        anims[f"walk_{d}"] = {"src": sheet, "frames": [base, base + 1, base + 2, base + 1], "fps": fps, "loop": True}
        anims[f"idle_{d}"] = {"src": sheet, "frames": [base + 1], "fps": 1, "loop": True}
    return anims


def mv_battler(sheet):
    """Ações a partir de um battler MV (olha para a esquerda; a direita é espelhada)."""
    return {
        "attack_left": {"src": sheet, "frames": mv_sv(MV_SWING), "fps": 10, "loop": False},
        "attack_right": {"mirror": "attack_left"},
        "cast_left": {"src": sheet, "frames": mv_sv(MV_CHANT) + mv_sv(MV_SPELL), "fps": 12, "loop": False},
        "cast_right": {"mirror": "cast_left"},
        "hurt_left": {"src": sheet, "frames": mv_sv(MV_DAMAGE), "fps": 12, "loop": False},
        "hurt_right": {"mirror": "hurt_left"},
        "death": {"src": sheet, "frames": mv_sv(MV_DYING) + mv_sv(MV_DEAD), "fps": 8, "loop": False},
    }


# ─── Especificação de cada personagem ────────────────────────────────────────
# sources: nome -> (arquivo, (largura, altura) do quadro, quadro de referência)
#   O quadro de referência é uma pose parada: dele saem a altura do corpo
#   (para a escala) e a posição do pé (para o alinhamento).
# height: altura-alvo do corpo; "scale" fixa uma escala inteira em vez disso.

P = "images/player/"
SPECS = {
    "dude": {
        "height": HUMANOID_HEIGHT,
        "sources": {
            "walk": (P + "dude.png", (32, 32), 1),
            "slash": (P + "dude-atack.png", (48, 48), 12),
            "fight": (P + "dude-fight.png", (32, 32), 0),
        },
        "anims": {
            **walk_3x4("walk"),
            "attack_left": {"src": "slash", "frames": list(range(0, 6)), "fps": 14, "loop": False},
            "attack_right": {"src": "slash", "frames": list(range(6, 12)), "fps": 14, "loop": False},
            "attack_down": {"src": "slash", "frames": list(range(12, 18)), "fps": 14, "loop": False},
            "attack_up": {"src": "slash", "frames": list(range(18, 24)), "fps": 14, "loop": False},
            "cast_left": {"src": "fight", "frames": list(range(14, 21)), "fps": 14, "loop": False},
            "cast_right": {"src": "fight", "frames": list(range(21, 28)), "fps": 14, "loop": False},
            "hurt_left": {"src": "fight", "frames": [28, 29, 30], "fps": 12, "loop": False},
            "hurt_right": {"src": "fight", "frames": [35, 36, 37], "fps": 12, "loop": False},
            "death": {"src": "fight", "frames": [28, 29, 34], "fps": 6, "loop": False},
        },
    },
    "anao": {
        "height": HUMANOID_HEIGHT,
        "sources": {
            "walk": (P + "anao.png", (48, 48), 1),
            "battle": (P + "anao-atack.png", (64, 64), mv_sv(MV_WAIT)[1]),
        },
        "anims": {**walk_3x4("walk"), **mv_battler("battle")},
    },
    "mage": {
        "height": HUMANOID_HEIGHT,
        "sources": {
            "walk": (P + "mage.png", (48, 48), 1),
            "battle": (P + "mage-atack.png", (64, 64), mv_sv(MV_WAIT)[1]),
        },
        "anims": {**walk_3x4("walk"), **mv_battler("battle")},
    },
    "fairy": {
        # A fada é menor que os humanoides; a altura medida inclui as asas
        "height": 30,
        "soft_glow": ["spell"],
        "sources": {
            "walk": (P + "fairy.png", (48, 48), 1),
            # Só a 1ª linha de fairy-atack tem desenho (magia de frente)
            "spell": (P + "fairy-atack.png", (64, 64), 5),
        },
        "anims": {
            **walk_3x4("walk"),
            "cast_down": {"src": "spell", "frames": [0, 1, 2, 3, 4, 5], "fps": 12, "loop": False},
            "attack_down": {"src": "spell", "frames": [2, 3, 4, 5], "fps": 14, "loop": False},
            # Gerados: o efeito ciano da magia de frente aplicado nos outros ângulos
            "cast_left": {"derive": "spell", "args": {"body": "idle_left", "fx": "cast_down", "push": (-12, -2)}, "fps": 12, "loop": False},
            "cast_right": {"derive": "spell", "args": {"body": "idle_right", "fx": "cast_down", "push": (12, -2)}, "fps": 12, "loop": False},
            "cast_up": {"derive": "spell", "args": {"body": "idle_up", "fx": "cast_down", "push": (0, -14), "behind": True}, "fps": 12, "loop": False},
            "attack_left": {"derive": "spell", "args": {"body": "idle_left", "fx": "attack_down", "push": (-12, -2), "hop": (1, 2)}, "fps": 14, "loop": False},
            "attack_right": {"derive": "spell", "args": {"body": "idle_right", "fx": "attack_down", "push": (12, -2), "hop": (1, 2)}, "fps": 14, "loop": False},
            "attack_up": {"derive": "spell", "args": {"body": "idle_up", "fx": "attack_down", "push": (0, -14), "behind": True, "hop": (1, 2)}, "fps": 14, "loop": False},
            "hurt_left": {"derive": "hurt", "args": {"src": "idle_left", "back": 1}, "fps": 12, "loop": False},
            "hurt_right": {"derive": "hurt", "args": {"src": "idle_right", "back": -1}, "fps": 12, "loop": False},
            "death": {"derive": "death", "args": {"src": "idle_down"}, "fps": 8, "loop": False},
        },
    },
    "dragon": {
        "height": 46,
        "sources": {
            "walk": (P + "dragon.png", (96, 48), 1),
            # Baforada em 4 direções: linhas baixo/esquerda/direita/cima
            "breath": ("images/player/dragon-atack.png", (112, 56), 0),
        },
        "anims": {
            **walk_3x4("walk"),
            "attack_down": {"src": "breath", "frames": list(range(0, 6)), "fps": 12, "loop": False},
            "attack_left": {"src": "breath", "frames": list(range(6, 12)), "fps": 12, "loop": False},
            "attack_right": {"src": "breath", "frames": list(range(12, 18)), "fps": 12, "loop": False},
            "attack_up": {"src": "breath", "frames": list(range(18, 24)), "fps": 12, "loop": False},
            # Gerados a partir da pose parada de lado / de frente
            "hurt_left": {"derive": "hurt", "args": {"src": "idle_left", "back": 1}, "fps": 12, "loop": False},
            "hurt_right": {"derive": "hurt", "args": {"src": "idle_right", "back": -1}, "fps": 12, "loop": False},
            "death": {"derive": "death", "args": {"src": "idle_down", "back": 1, "seed": 11, "tint": (255, 150, 50)}, "fps": 8, "loop": False},
        },
    },
    # Inimigos: arte bem pequena (~20 px); escala inteira 2x para não deformar
    "ogre": {
        "scale": 1.5,
        "sources": {"sheet": ("images/enemies/ogre.png", (48, 48), 0)},
        "anims": "creature_48",
        "deoutline": True,
    },
    "wolf": {
        "scale": 1.5,
        "sources": {"sheet": ("images/enemies/wolf.png", (48, 48), 0)},
        "anims": "creature_48",
        "deoutline": True,
    },
    # Esqueletos (Skeletons Pack #1, assets_src/skeletons): 32 px, sem contorno; 1.5x = altura de humano
    **{f"skeleton_{n}": {
        "scale": 1.5,
        "sources": {"sheet": (f"assets_src/skeletons/Skeletons/Skeleton_{n}-NoOutline.png", (32, 32), 24)},
        "anims": "skeleton_32",
    } for n in range(1, 5)},
    # Goblins (Goblin Pack #1 -> tools/sprites/goblin_strips.py): só de lado; menores que um humano
    **{gid: {
        "scale": sc,
        "sources": {"sheet": (f"assets_src/goblin/strips/{gid}.png", size, 0)},
        "anims": ("side_strip", n),
    } for gid, size, n, sc in [
        ("goblin_warrior", (70, 39), 10, 0.75), ("goblin_hunter", (53, 42), 17, 0.75),
        ("goblin_rogue", (58, 44), 14, 0.75), ("goblin_poison", (58, 44), 14, 0.75),
        ("goblin_barbarian", (80, 54), 10, 0.85), ("goblin_king", (82, 65), 18, 0.85)]},
}


def skeleton_32(sheet="sheet"):
    """Folha 6x8: por direção uma linha parada (4 quadros) e uma andando (6).
    Linhas: 0-1 costas/dir., 2-3 costas/esq., 4-5 frente, 6-7 frente/esq.
    Sem ataque/dano/morte no pacote: derivados (investida, recuo, desfaz em pó)."""
    r = lambda row, n: list(range(row * 6, row * 6 + n))
    return {
        "idle_down": {"src": sheet, "frames": r(4, 4), "fps": 5, "loop": True},
        "idle_left": {"src": sheet, "frames": r(6, 4), "fps": 5, "loop": True},
        "idle_right": {"mirror": "idle_left"},
        "idle_up": {"src": sheet, "frames": r(2, 4), "fps": 5, "loop": True},
        "walk_down": {"src": sheet, "frames": r(5, 6), "fps": 9, "loop": True},
        "walk_left": {"src": sheet, "frames": r(7, 6), "fps": 9, "loop": True},
        "walk_right": {"mirror": "walk_left"},
        "walk_up": {"src": sheet, "frames": r(3, 6), "fps": 9, "loop": True},
        "attack_down": {"derive": "lunge", "args": {"src": "idle_down", "dx": 0, "dy": 1}, "fps": 12, "loop": False},
        "attack_left": {"derive": "lunge", "args": {"src": "idle_left", "dx": -1, "dy": 0}, "fps": 12, "loop": False},
        "attack_right": {"mirror": "attack_left"},
        "attack_up": {"derive": "lunge", "args": {"src": "idle_up", "dx": 0, "dy": -1}, "fps": 12, "loop": False},
        "hurt_left": {"derive": "hurt", "args": {"src": "idle_left", "back": 1}, "fps": 12, "loop": False},
        "hurt_right": {"mirror": "hurt_left"},
        "death": {"derive": "death", "args": {"src": "idle_down", "seed": 5, "tint": (220, 214, 200)}, "fps": 8, "loop": False},
    }


def side_strip(n, sheet="sheet"):
    """Tira de lado (olha p/ a direita): 0-5 parado, 6.. ataque. Frente/costas usam o lado."""
    idle, atk = list(range(0, 6)), list(range(6, n))
    a = {}
    for d in ("right", "down", "up"):
        a[f"idle_{d}"] = {"src": sheet, "frames": idle, "fps": 6, "loop": True}
        a[f"attack_{d}"] = {"src": sheet, "frames": atk, "fps": 12, "loop": False}
        a[f"walk_{d}"] = {"derive": "hop", "args": {"src": f"idle_{d}"}, "fps": 9, "loop": True}
    for k in ("idle", "attack", "walk"):
        a[f"{k}_left"] = {"mirror": f"{k}_right"}
    a["hurt_right"] = {"derive": "hurt", "args": {"src": "idle_right", "back": -1}, "fps": 12, "loop": False}
    a["hurt_left"] = {"mirror": "hurt_right"}
    a["death"] = {"derive": "death", "args": {"src": "idle_right", "seed": 9, "tint": (140, 170, 90)}, "fps": 8, "loop": False}
    return a


def creature_48(sheet="sheet"):
    """Layout 6x9 dos inimigos (enemies/ogre.js): o lado olha para a esquerda."""
    r = lambda a, b: list(range(a, b + 1))
    return {
        "idle_down": {"src": sheet, "frames": [0], "fps": 1, "loop": True},
        "idle_left": {"src": sheet, "frames": [6], "fps": 1, "loop": True},
        "idle_right": {"mirror": "idle_left"},
        "idle_up": {"src": sheet, "frames": [12], "fps": 1, "loop": True},
        "walk_down": {"src": sheet, "frames": r(0, 5), "fps": 8, "loop": True},
        "walk_left": {"src": sheet, "frames": r(6, 11), "fps": 8, "loop": True},
        "walk_right": {"mirror": "walk_left"},
        "walk_up": {"src": sheet, "frames": r(12, 17), "fps": 8, "loop": True},
        "attack_up": {"src": sheet, "frames": r(18, 23), "fps": 10, "loop": False},
        "attack_left": {"src": sheet, "frames": r(24, 29), "fps": 10, "loop": False},
        "attack_right": {"mirror": "attack_left"},
        "attack_down": {"src": sheet, "frames": r(30, 35), "fps": 10, "loop": False},
        # Sem "hurt": os quadros 19-21 que o enemies.js usava como "punch" são
        # o meio do ataque para cima. O jogo usa idle + piscar vermelho.
        "death": {"src": sheet, "frames": r(42, 47), "fps": 8, "loop": False},
    }


ANIM_PRESETS = {"creature_48": creature_48, "skeleton_32": skeleton_32, "side_strip": side_strip}


# ─── Processamento de imagem ─────────────────────────────────────────────────

def opaque_bbox(img):
    return img.getchannel("A").point(lambda a: 255 if a >= 128 else 0).getbbox()


def foot_anchor(img):
    """Ponto do pé: base do desenho, centralizado pelas pernas (ignora asas e armas)."""
    bb = opaque_bbox(img)
    if bb is None:
        return (img.width / 2, img.height), 0
    x0, y0, x1, y1 = bb
    height = y1 - y0
    leg_top = y1 - max(2, height // 4)
    xs = []
    a = img.getchannel("A").load()
    for y in range(leg_top, y1):
        for x in range(x0, x1):
            if a[x, y] >= 128:
                xs.append(x)
    cx = (min(xs) + max(xs) + 1) / 2 if xs else (x0 + x1) / 2
    return (cx, y1), height


def palette_of(img):
    """Paleta (até 255 cores) dos pixels opacos, para devolver a arte à paleta original."""
    rgb = Image.new("RGB", img.size, (0, 0, 0))
    rgb.paste(img.convert("RGB"), mask=img.getchannel("A").point(lambda a: 255 if a >= 128 else 0))
    return rgb.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)


def is_glow(r, g, b):
    """Brilho mágico ciano/branco-azulado (semitransparente na arte original)."""
    return 100 < r < 215 and g > 220 and b > 220


def pixel_resize(img, scale, palette_img, soft_glow=False):
    """Redimensiona arte em pixel sem borrar: média em caixa + alpha binário + paleta original.
    Com soft_glow, pixels de brilho mágico guardam 2 níveis de transparência
    (em vez de sumirem no corte binário)."""
    if abs(scale - 1.0) < 0.06:
        return img.copy()
    w, h = max(1, round(img.width * scale)), max(1, round(img.height * scale))
    if scale >= 1.0 and abs(scale - round(scale)) < 0.01:
        return img.resize((w, h), Image.Resampling.NEAREST)
    small = img.resize((w, h), Image.Resampling.BOX)
    alpha = small.getchannel("A").point(lambda a: 255 if a >= ALPHA_CUTOFF else 0)
    rgb = small.convert("RGB").quantize(palette=palette_img, dither=Image.Dither.NONE).convert("RGB")
    out = rgb.convert("RGBA")
    out.putalpha(alpha)
    if soft_glow:
        sp, op = small.load(), out.load()
        for y in range(h):
            for x in range(w):
                r, g, b, a = sp[x, y]
                if a >= 30 and is_glow(r, g, b):
                    op[x, y] = (r, g, b, 255 if a >= 190 else 130)
    return out


# ─── Animações derivadas ─────────────────────────────────────────────────────
# Cada função recebe/devolve quadros (img, (pé_x, pé_y)) já normalizados.

PAD = 12


def _padded(img, anchor, pad=PAD):
    out = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
    out.alpha_composite(img, (pad, pad))
    return out, (anchor[0] + pad, anchor[1] + pad)


def fx_shift(frame, dx=0, dy=0):
    img, (ax, ay) = _padded(*frame)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(img, (dx, dy), img)
    return out, (ax, ay)


def fx_lean(frame, amount):
    """Inclina deslocando linhas inteiras: o pé fica parado, o topo anda `amount` px."""
    img, (ax, ay) = _padded(*frame)
    bb = opaque_bbox(img)
    top = bb[1] if bb else 0
    span = max(1, ay - top)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    for y in range(img.height):
        dx = round(amount * max(0.0, (ay - y)) / span)
        row = img.crop((0, y, img.width, y + 1))
        out.paste(row, (dx, y), row)
    return out, (ax, ay)


def fx_flash(frame, t, color=(255, 255, 255)):
    """Mistura a cor com `color` (clarão de dano), mantendo o contorno do alpha."""
    img, anchor = frame
    solid = Image.new("RGBA", img.size, color + (255,))
    mixed = Image.blend(img, solid, t)
    mixed.putalpha(img.getchannel("A"))
    return mixed, anchor


def fx_crouch(frame, rows):
    """Agacha removendo `rows` linhas espalhadas do corpo (sem reamostrar)."""
    img, (ax, ay) = frame
    bb = opaque_bbox(img)
    if not bb or rows <= 0:
        return frame
    top, bottom = bb[1], int(round(ay))
    h = bottom - top
    drop = {top + round((i + 0.5) * h / rows) for i in range(rows)}
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    y_out = bottom - 1
    for y in range(bottom - 1, -1, -1):
        if y in drop:
            continue
        row = img.crop((0, y, img.width, y + 1))
        out.paste(row, (0, y_out), row)
        y_out -= 1
    # o que está abaixo do pé (sombra) fica igual
    below = img.crop((0, bottom, img.width, img.height))
    out.paste(below, (0, bottom), below)
    return out, (ax, ay)


def fx_dissolve(frame, frac, rise, seed, tint=(255, 255, 255)):
    """Some em partículas: apaga uma fração dos pixels e faz o resto subir e clarear."""
    import random
    rnd = random.Random(seed)
    img, (ax, ay) = _padded(*frame)
    src = img.load()
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dst = out.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = src[x, y]
            if a < 128 or rnd.random() < frac:
                continue
            ny = y - int(rnd.random() * rise)
            nx = x + rnd.choice((-1, 0, 0, 1)) if rise else x
            if 0 <= ny < img.height and 0 <= nx < img.width:
                k = 0.25 + 0.5 * frac
                tr, tg, tb = tint
                dst[nx, ny] = (int(r + (tr - r) * k), int(g + (tg - g) * k), int(b + (tb - b) * k), 255)
    return out, (ax, ay)


def is_fx_pixel(r, g, b, a):
    """Pixels do efeito mágico ciano/branco da fada."""
    return a >= 30 and is_glow(r, g, b)


def fx_overlay(body, effect, dx=0, dy=0, behind=False, only_fx=True):
    """Sobrepõe só os pixels de efeito de `effect` ao corpo, alinhando pelos pés."""
    bimg, (bax, bay) = _padded(*body, pad=PAD * 2)
    eimg, (eax, eay) = effect
    if only_fx:
        e = eimg.copy()
        px = e.load()
        for y in range(e.height):
            for x in range(e.width):
                if not is_fx_pixel(*px[x, y]):
                    px[x, y] = (0, 0, 0, 0)
        eimg = e
    pos = (round(bax - eax) + dx, round(bay - eay) + dy)
    layer = Image.new("RGBA", bimg.size, (0, 0, 0, 0))
    layer.paste(eimg, pos, eimg)
    if behind:
        out = layer
        out.alpha_composite(bimg)
    else:
        out = bimg
        out.alpha_composite(layer)
    return out, (bax, bay)


def derive_hurt(frames, src, back):
    """Recuo: clarão + empurrão para trás + inclinação, voltando ao normal."""
    base = frames[src][0]
    return [
        fx_flash(fx_shift(base, 2 * back, 0), 0.4),
        fx_lean(fx_shift(base, 2 * back, 0), 2 * back),
        fx_lean(fx_shift(base, back, 0), back),
    ]


def derive_death(frames, src, back=1, seed=7, tint=(255, 255, 255)):
    """Cambaleia, agacha e se desfaz em partículas (mesmo estilo de morte dos inimigos)."""
    base = frames[src][0]
    bb = opaque_bbox(base[0])
    h = (bb[3] - bb[1]) if bb else 16
    leaning = fx_lean(fx_flash(base, 0.35), 2 * back)
    crouched = fx_crouch(fx_lean(base, 3 * back), max(1, h // 6))
    return [
        leaning,
        crouched,
        fx_dissolve(crouched, 0.30, 2, seed, tint),
        fx_dissolve(crouched, 0.60, 5, seed + 1, tint),
        fx_dissolve(crouched, 0.88, 9, seed + 2, tint),
    ]


def derive_spell(frames, body, fx, push=(0, 0), behind=False, hop=(2, 3, 4)):
    """Magia vista de outro ângulo: corpo de `body` + efeito ciano dos quadros de `fx`.
    `push` desloca o efeito para a frente nos quadros da explosão (3 e 4)."""
    out = []
    b = frames[body][0]
    for i, e in enumerate(frames[fx]):
        bf = fx_shift(b, 0, -1) if i in hop else b
        dx, dy = push if i >= 3 else (push[0] // 3, push[1] // 3)
        out.append(fx_overlay(bf, e, dx, dy, behind=behind and i >= 3))
    return out


def derive_lunge(frames, src, dx, dy):
    """Golpe sem quadros próprios: recua, avança 3-5 px na direção e volta."""
    base = frames[src][0]
    lean = 2 * dx if dx else 0
    return [
        fx_shift(base, -dx, -dy),
        fx_lean(fx_shift(base, -2 * dx, -2 * dy), -lean) if lean else fx_shift(base, -2 * dx, -2 * dy),
        fx_flash(fx_shift(base, 4 * dx, 4 * dy), 0.25),
        fx_lean(fx_shift(base, 5 * dx, 5 * dy), lean) if lean else fx_shift(base, 5 * dx, 5 * dy),
        fx_shift(base, 2 * dx, 2 * dy),
        base,
    ]


def derive_hop(frames, src):
    """Andar para quem só tem quadros parados: passinhos (sobe 1 px a cada 2 quadros)."""
    fr = frames[src]
    return [fx_shift(fr[i % len(fr)], 0, -1 if i % 2 else 0) for i in range(6)]


DERIVERS = {"hop": derive_hop, "hurt": derive_hurt, "death": derive_death, "spell": derive_spell, "lunge": derive_lunge}


class Source:
    def __init__(self, path, frame_size, ref_index, target_height, fixed_scale, soft_glow=False):
        self.path = path
        self.soft_glow = soft_glow
        self.img = Image.open(os.path.join(ROOT, path)).convert("RGBA")
        self.fw, self.fh = frame_size
        self.cols = self.img.width // self.fw
        ref = self.frame(ref_index)
        self.anchor, body_h = foot_anchor(ref)
        if fixed_scale:
            self.scale = float(fixed_scale)
        else:
            self.scale = target_height / body_h if body_h else 1.0
        self.palette = palette_of(self.img)
        self.body_height = body_h

    def frame(self, i):
        c, r = i % self.cols, i // self.cols
        return self.img.crop((c * self.fw, r * self.fh, (c + 1) * self.fw, (r + 1) * self.fh))

    def normalized(self, i):
        """Quadro já escalado + posição do pé dentro dele."""
        f = pixel_resize(self.frame(i), self.scale, self.palette, self.soft_glow)
        sx = f.width / self.fw
        sy = f.height / self.fh
        return f, (self.anchor[0] * sx, self.anchor[1] * sy)


CLASSIC = {"dude", "anao", "mage", "fairy", "dragon"}


LINE = (12, 15, 42)   # cor do contorno da arte original do ogro e do lobo


def deline(img):
    """Estilo chapado: troca cada pixel de contorno pela cor vizinha mais comum
    de dentro (a silhueta fica do mesmo tamanho, só some a linha escura)."""
    px = img.load()
    w, h = img.size
    todo = {(x, y) for y in range(h) for x in range(w)
            if px[x, y][3] and px[x, y][:3] == LINE}
    while todo:
        done = {}
        for x, y in todo:
            nb = [px[x + dx, y + dy] for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                  if (dx or dy) and 0 <= x + dx < w and 0 <= y + dy < h
                  and (x + dx, y + dy) not in todo and px[x + dx, y + dy][3]]
            if nb:
                done[(x, y)] = max(set(nb), key=nb.count)
        if not done:
            break
        for q, c in done.items():
            px[q] = c
        todo -= set(done)
    return img


def build(char_id):
    spec = SPECS[char_id]
    out_id = char_id + "_classic" if char_id in CLASSIC else char_id
    anims_spec = spec["anims"]
    if isinstance(anims_spec, str):
        anims_spec = ANIM_PRESETS[anims_spec]()
    elif isinstance(anims_spec, tuple):
        anims_spec = ANIM_PRESETS[anims_spec[0]](*anims_spec[1:])

    sources = {
        name: Source(path, size, ref, spec.get("height"), spec.get("scale"),
                     name in spec.get("soft_glow", ()))
        for name, (path, size, ref) in spec["sources"].items()
    }

    # 1) Normaliza cada quadro de cada animação (resolve espelhamentos)
    frames = {}   # anim -> [(img, anchor)]
    for name, a in anims_spec.items():
        if "mirror" in a or "derive" in a:
            continue
        src = sources[a["src"]]
        frames[name] = [src.normalized(i) for i in a["frames"]]
    # derivadas e espelhos podem depender umas das outras: resolve em ordem
    pending = [n for n, a in anims_spec.items() if "mirror" in a or "derive" in a]
    while pending:
        progressed = False
        for name in list(pending):
            a = anims_spec[name]
            if "mirror" in a:
                if a["mirror"] not in frames:
                    continue
                frames[name] = [
                    (img.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (img.width - ax, ay))
                    for img, (ax, ay) in frames[a["mirror"]]
                ]
            else:
                deps = [v for k, v in a["args"].items() if k in ("src", "body", "fx")]
                if any(d not in frames for d in deps):
                    continue
                frames[name] = DERIVERS[a["derive"]](frames, **a["args"])
            pending.remove(name)
            progressed = True
        if not progressed:
            raise SystemExit(f"{char_id}: dependência circular/ausente em {pending}")

    # 2) Calcula a célula comum: todos os quadros com o pé no mesmo ponto
    left = right = up = down = 0
    for lst in frames.values():
        for img, (ax, ay) in lst:
            bb = opaque_bbox(img)
            if bb is None:
                continue
            left = max(left, ax - bb[0])
            right = max(right, bb[2] - ax)
            up = max(up, ay - bb[1])
            down = max(down, bb[3] - ay)
    half_w = int(max(left, right) + 1.999)
    cell_w = half_w * 2
    cell_h = int(up + max(down, 0) + FOOT_PAD + 1.999)
    cell_h += cell_h % 2
    anchor = (half_w, cell_h - FOOT_PAD)

    # 3) Monta a folha: uma linha por animação
    names = list(anims_spec.keys())
    max_frames = max(len(v) for v in frames.values())
    sheet = Image.new("RGBA", (cell_w * max_frames, cell_h * len(names)), (0, 0, 0, 0))
    manifest_anims = {}
    for row, name in enumerate(names):
        a = anims_spec[name]
        base = a
        while "mirror" in base:
            base = anims_spec[base["mirror"]]
        for col, (img, (ax, ay)) in enumerate(frames[name]):
            x = col * cell_w + round(anchor[0] - ax)
            y = row * cell_h + round(anchor[1] - ay)
            # recorta o que sair da célula (não deve acontecer)
            sheet.alpha_composite(img, (max(0, x), max(0, y)),
                                  (max(0, -x), max(0, -y)))
        manifest_anims[name] = {
            "row": row,
            "frames": len(frames[name]),
            "fps": base["fps"],
            "loop": base["loop"],
        }

    if spec.get("flat"):
        deline(sheet)
    if spec.get("deoutline"):
        # arte com anel escuro: tira o contorno (padrão sem contorno, docs/ARTE.md)
        from deoutline import sheet as _deoutline
        sheet = _deoutline(sheet.convert("RGBA"), cell_w, cell_h)
    os.makedirs(OUT_DIR, exist_ok=True)
    sheet.save(os.path.join(OUT_DIR, f"{out_id}.png"))
    manifest = {
        "id": out_id,
        "cell": [cell_w, cell_h],
        "anchor": [anchor[0], anchor[1]],
        "body_height": round(max(s.body_height * s.scale for s in sources.values())),
        "anims": manifest_anims,
        "generated_by": "tools/sprites/build_sprites.py",
    }
    with open(os.path.join(OUT_DIR, f"{out_id}.json"), "w") as f:
        json.dump(manifest, f, indent=1)

    _preview(out_id, sheet, names, cell_w, cell_h, anchor, frames)
    print(f"{out_id:8s} célula {cell_w}x{cell_h}  âncora {anchor}  "
          + "  ".join(f"{n}:x{s.scale:.2f}" for n, s in sources.items()))


def _preview(char_id, sheet, names, cw, ch, anchor, frames):
    """Prancha ampliada com fundo quadriculado e linha do pé, para revisão."""
    from PIL import ImageDraw
    z = 3
    label_w = 110
    W = label_w + sheet.width * z
    H = sheet.height * z
    img = Image.new("RGBA", (W, H), (30, 27, 36, 255))
    d = ImageDraw.Draw(img)
    for row, name in enumerate(names):
        y0 = row * ch * z
        d.text((6, y0 + ch * z // 2 - 6), name, fill=(240, 211, 138))
        for col in range(len(frames[name])):
            x0 = label_w + col * cw * z
            d.rectangle([x0, y0, x0 + cw * z - 1, y0 + ch * z - 1], fill=(58, 54, 68))
            fy = y0 + anchor[1] * z
            d.line([(x0, fy), (x0 + cw * z, fy)], fill=(120, 200, 120))
    big = sheet.resize((sheet.width * z, sheet.height * z), Image.Resampling.NEAREST)
    img.alpha_composite(big, (label_w, 0))
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    img.save(os.path.join(PREVIEW_DIR, f"{char_id}.png"))


if __name__ == "__main__":
    ids = sys.argv[1:] or [k for k in SPECS if k not in CLASSIC]
    for cid in ids:
        build(cid)
