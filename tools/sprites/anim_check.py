"""Mede TODAS as folhas de animação (images/sprites, equip, fx, spells) e imprime
só o que foge do padrão. Não grava nada no jogo.
  - corpo e monstro: pé que flutua ou pula, tranco, altura, emenda do ciclo, passo
    manco, perna que não mexe, pé que patina na velocidade do jogo, vista trocada;
  - quadro: vazio, repetido, arte cortada na borda da célula, pedaço que vazou da
    linha de cima, pixel solto, clarão do dano incompleto, olho que some;
  - camada (cabelo, elmo, arma...): quadros/célula/âncora, peça solta ou que
    descola, longe da mão ou na outra mão, item que gira, rastro para trás,
    golpe que some numa direção, cor que só aparece correndo;
  - jogo: ação que o código pede e a folha não tem, tempo do golpe, fps.
Os limites (LIM) foram postos olhando casos bons e ruins de verdade; --calibra
mostra a distribuição de cada medida ao lado do limite.
Uso: .venv/bin/python tools/sprites/anim_check.py [--detalhe] [--calibra] [filtro ...]
     filtro = pedaço do nome da folha (ex.: anao, equip/elmo, goblin)"""
import collections
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
SP = os.path.join(ROOT, "images", "sprites")
DV = {"down": (0, 1), "down_left": (-.7, .7), "left": (-1, 0), "up_left": (-.7, -.7), "up": (0, -1),
      "up_right": (.7, -.7), "right": (1, 0), "down_right": (.7, .7)}
CALMA = ("idle", "walk", "run", "dash", "swim", "swim_idle")      # sem efeito desenhado na folha
MARCHA = ("walk", "run", "swim")
GOLPE = ("attack_sword", "attack_dagger", "attack_staff", "attack_bow", "chop")
FAMILIAS = ("dude", "anao", "mage", "fairy", "dragon", "goblin", "skeleton", "ogre", "wolf")
OLHO = {"mage_3": (150, 240, 255), "fairy": (214, 150, 70)}       # os outros: OLHO_PADRAO
OLHO_PADRAO = (34, 30, 44)

LIM = {                 # limite: passou, vai para o relatório
    "pe": 3,            # px entre o pé e a âncora (andando/parado)
    "pe_golpe": 3,      # px que o pé sai do lugar do parado num golpe
    "tranco": 2,        # px de lado que o tronco pula de um quadro ao outro num ciclo
    "trocada": 0.02,    # quanto o ataque para cima tem mais "cara" que o para baixo
    "sobe": 4,          # px que a cabeça sobe/desce dentro do ciclo
    "emenda": 1.8,      # diferença último->primeiro quadro / média do ciclo
    "salto": 2.4,       # maior diferença entre vizinhos / mediana do ciclo
    "manca": 0.55,      # passo menor / passo maior (visto de lado)
    "perna": 3,         # px que mudam nas pernas, por quadro (menos = parada)
    "patina": 5,        # quanto o mundo anda / quanto as pernas cobrem
    "solto": 12,        # maior pedaço (px) que ainda conta como "solto"
    "some_vista": 0.45, # área da peça nesta vista / mediana das vistas
    "descola": 2,       # px que a peça da cabeça anda a mais que a cabeça
    "mao": 4,           # px entre a mão e o item
    "gira": 60,         # graus que o item vira de um quadro ao outro num ciclo
    "gira_magia": 90,   # idem, conjurando
    "fraco": 0.45,      # área do golpe numa direção / mediana das direções
    "alcance": 3,       # px que o soco passa do corpo parado
    "cor_some": 0.10,   # parte da peça com uma cor que só existe numa das marchas
    "clarao": 0.03,     # parte do corpo que ficou sem o clarão do dano
    "contorno": 0.35,   # parte da borda em cor quase preta, menos a do miolo
    "cor": 20,          # distância (Lab) até a cor mais perto do pack
    "branco": 0.15,     # parte do quadro em branco puro
    "impacto": 0.12,    # s entre o golpe desenhado e o dano
    "congela": 0.3,     # s parado no último quadro do golpe
}
GRAV = {"QUEBRADO": 0, "FEIO": 1, "DETALHE": 2}
Achado = collections.namedtuple("Achado", "grav cod texto folha acao dire quadros valor")
achados, medidas = [], collections.defaultdict(list)


def anota(grav, cod, texto, folha, row="", quadros=(), valor=None):
    act, d = acao_dir(row)
    achados.append(Achado(grav, cod, texto, folha, act, d, tuple(quadros), valor))


def mede(nome, valor, quem=""):
    """Guarda a medida (para --calibra) e a devolve."""
    medidas[nome].append((float(valor), quem))
    return valor


def acao_dir(row):
    for d in sorted(DV, key=len, reverse=True):
        if row.endswith("_" + d):
            return row[:-len(d) - 1], d
    return row, ""


def familia(folha):
    nome = folha.split("/")[-1]
    m = re.search(r"_(dude|anao|mage)(_cajado)?$", nome) if folha.startswith(("equip/", "fx/")) else None
    if m:
        return m.group(1)
    nome = nome[5:] if nome.startswith("hair_") else nome
    return next((f for f in FAMILIAS if nome.startswith(f)), folha.split("/")[0])


# ─── Folhas ──────────────────────────────────────────────────────────────────

class Folha:
    def __init__(self, fid):
        self.id = fid
        with open(os.path.join(SP, fid + ".json")) as f:
            self.m = json.load(f)
        px = np.array(Image.open(os.path.join(SP, fid + ".png")).convert("RGBA"))
        self.a = px[..., 3]
        rgb = px[..., :3].astype(np.int32)
        cor = (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]
        self.cor = np.where(self.a >= 128, cor, -1)     # sombra e brilho transparentes não são corpo
        self.cw, self.ch = self.m["cell"]
        self.ax, self.ay = self.m["anchor"]
        self.anims = self.m["anims"]

    def n(self, row):
        return self.anims[row]["frames"]

    def q(self, row, f):
        """Quadro em cores (int, -1 = vazio)."""
        r = self.anims[row]["row"]
        return self.cor[r * self.ch:(r + 1) * self.ch, f * self.cw:(f + 1) * self.cw]

    def rows(self, acoes=None, loop=None):
        for row, a in self.anims.items():
            if (acoes is None or acao_dir(row)[0] in acoes) and (loop is None or a["loop"] == loop):
                yield row


_folhas = {}


def abre(fid):
    if fid not in _folhas:
        if len(_folhas) > 24:                  # máquina com pouca memória
            _folhas.pop(next(iter(_folhas)))
        _folhas[fid] = Folha(fid) if os.path.exists(os.path.join(SP, fid + ".json")) else None
    return _folhas[fid]


def corpo_de(f):
    """Folha do corpo que fica embaixo desta camada."""
    nome = f.id.split("/")[-1]
    if f.m.get("kind") == "hair":
        nome = nome[5:]
        while nome and not os.path.exists(os.path.join(SP, nome + ".json")):
            nome = nome.rpartition("_")[0]
        return abre(nome)
    base = {"mage": "mage_1"}.get(f.m.get("species"), f.m.get("species"))
    return abre(base + "_cajado" if nome.endswith("_cajado") else base)


def no_corpo(camada, corpo, row, f):
    """Quadro da camada na célula do corpo (as âncoras coincidem, como no jogo)."""
    out = np.full((corpo.ch, corpo.cw), -1, np.int32)
    q = camada.q(row, min(f, camada.n(row) - 1))
    ys, xs = np.nonzero(q >= 0)
    y, x = ys - camada.ay + corpo.ay, xs - camada.ax + corpo.ax
    ok = (y >= 0) & (y < corpo.ch) & (x >= 0) & (x < corpo.cw)
    out[y[ok], x[ok]] = q[ys[ok], xs[ok]]
    return out


def caixa(q):
    ys, xs = np.nonzero(q >= 0)
    return None if len(ys) == 0 else (xs.min(), ys.min(), xs.max(), ys.max())


OITO = np.ones((3, 3), int)


def pedacos(mask):
    """[(tamanho, máscara)] do maior para o menor (vizinhança de 8)."""
    lab, n = ndimage.label(mask, OITO)
    tam = np.bincount(lab.ravel())[1:]
    return [(int(tam[i]), lab == i + 1) for i in np.argsort(-tam)]


def anda(a, b, alcance=5):
    """(dx, dy) que melhor leva o quadro a até b, comparando cor com cor."""
    bb = caixa(a)
    if bb is None:
        return 0, 0
    x0, y0, x1, y1 = bb
    a = a[y0:y1 + 1, x0:x1 + 1]
    p = np.pad(b, alcance, constant_values=-1)
    cheio, melhor, dxy = a >= 0, -1, (0, 0)
    n = cheio.sum()
    for dx, dy in sorted(((x, y) for x in range(-alcance, alcance + 1) for y in range(-alcance, alcance + 1)),
                         key=lambda v: abs(v[0]) + abs(v[1])):
        c = p[y0 + dy + alcance:y1 + 1 + dy + alcance, x0 + dx + alcance:x1 + 1 + dx + alcance]
        s = int(((a == c) & cheio).sum())
        if s > melhor:
            melhor, dxy = s, (dx, dy)
            if s > .9 * n:
                break
    return dxy


def respira(q0, q1):
    """3º quadro do parado, como SpriteLibrary._breathe: o que se moveu desce mais 1 px."""
    dif = np.nonzero((q0 != q1).any(axis=1))[0]
    if len(dif) == 0:
        return None
    low = dif[-1] + 1
    q2 = q1.copy()
    q2[:low] = -1
    desce = np.full_like(q1, -1)
    desce[1:low + 1] = q1[:low]
    return np.where(desce >= 0, desce, q2)


# ─── O que o código do jogo faz ──────────────────────────────────────────────

def _le(rel):
    with open(os.path.join(ROOT, rel)) as f:
        return f.read()


def codigo():
    """Velocidades, tempo do golpe e o que toca quando falta a ação, lidos do jogo."""
    num = lambda pat, txt, g=1: float(re.search(pat, txt).group(g))
    pl, npc, en = _le("scenes/player/Player.gd"), _le("scenes/npc/VillagerNpc.gd"), _le("scenes/enemies/Enemy.gd")
    lib, cfg, sp = _le("scenes/common/SpriteLibrary.gd"), _le("configs/EnemyConfig.gd"), _le("configs/SpeciesConfig.gd")
    c = {"queda": dict(re.findall(r'"(\w+)": "(\w+)"', lib.split("ACTION_FALLBACK := {")[1].split("}")[0])),
         "derivada": dict(re.findall(r'"(\w+)": \{"from": "(\w+)"', lib)),
         "golpe": num(r"const ATTACK_TIME := ([\d.]+)", en)}
    escala = num(r"SCALE := ([\d.]+)", _le("configs/MoveConfig.gd"))
    anda_k, corre_k = num(r"WALK_SPEED_MULT := ([\d.]+)", pl), num(r"RUN_SPEED_MULT := ([\d.]+)", pl)
    vel = {}                                   # família/folha -> [(quem, ação pedida, px/s)]
    for fam in ("dude", "anao", "mage", "fairy", "dragon"):
        v = num(r'"%s": \{\s*"name".*?"speed": ([\d.]+)' % fam, sp.replace("\n", " ")) * escala
        vel[fam] = [("jogador anda", "walk", v * anda_k), ("jogador corre", "run", v * corre_k)]
        for nome, var, act in (("NPC anda", "SPEED", "walk"), ("NPC foge", "FLEE_SPEED", "walk"),
                               ("guarda persegue", "GUARD_SPEED", "run")):
            vel[fam].append((nome, act, num(r"const %s := ([\d.]+)" % var, npc) * escala))
    for bloco in re.findall(r'"\w+": \{\n.*?\n\t\}', cfg.split("ENEMIES")[1], re.S):
        nome = re.match(r'"(\w+)"', bloco).group(1)
        ids = re.search(r'"sprites":\s*\[(.*?)\]', bloco)
        for fid in re.findall(r'"(\w+)"', ids.group(1)) if ids else [nome]:
            vel[fid] = [("passeia", "walk", num(r'"move_speed":\s*([\d.]+)', bloco) * escala),
                        ("persegue", "run", num(r'"chase_speed":\s*([\d.]+)', bloco) * escala)]
    c["vel"] = vel
    c["golpe_do_guarda"] = re.search(r'_hit_cd = GUARD_COOLDOWN\s+_play\("(\w+)"\)', npc)
    c["golpe_do_guarda"] = c["golpe_do_guarda"].group(1) if c["golpe_do_guarda"] else ""
    return c


PEDE = {"inimigo": ("idle", "walk", "run", "attack", "hurt", "death"),
        "jogador": ("idle", "walk", "run", "dash", "attack", "hurt", "death")}


def toca(f, act, queda):
    """Ação que o jogo acaba tocando quando pede `act` nesta folha."""
    tem = {acao_dir(r)[0] for r in f.anims}
    while act and act not in tem:
        act = queda.get(act, "")
    return act or "idle"


# ─── Medidas: qualquer folha ─────────────────────────────────────────────────

def quadros(f):
    tipo = f.m.get("kind", "monstro")
    por_linha = {a["row"]: r for r, a in f.anims.items()}
    for row, a in f.anims.items():
        act, d = acao_dir(row)
        qs = [f.q(row, i) for i in range(a["frames"])]
        area = [int((q >= 0).sum()) for q in qs]
        if tipo in ("body", "monstro") and act not in ("death", "hit"):
            vz = [i for i, n in enumerate(area) if n < 5]
            if vz:
                anota("QUEBRADO", "vazio", "quadro vazio", f.id, row, vz)
        if act in MARCHA and a["loop"] and tipo in ("body", "monstro"):
            rep = [i for i in range(len(qs)) if np.array_equal(qs[i], qs[(i + 1) % len(qs)])]
            if rep:
                anota("FEIO", "repetido", "quadro igual ao seguinte no ciclo", f.id, row, rep)
        if act == "idle" and len({q.tobytes() for q in qs}) == 1 and tipo in ("body", "monstro"):
            anota("FEIO", "estatua", "parado sem nenhum movimento (1 quadro só)", f.id, row)
        cort, vazou = {}, False
        for i, q in enumerate(qs):
            m = q >= 0
            for lado, faixa in (("cima", m[0]), ("baixo", m[-1]), ("esq", m[:, 0]), ("dir", m[:, -1])):
                if faixa.any():
                    cort.setdefault(lado, []).append((i, int(faixa.sum())))
            acima = por_linha.get(a["row"] - 1)       # pedaço da linha de cima dentro desta célula
            if m[0].any() and acima and i < f.n(acima) and (f.q(acima, i)[-1] >= 0).any():
                n = sum(t for t, p in pedacos(m) if p[0].any() and t < area[i] / 2)
                if n:
                    vazou = True
                    anota("QUEBRADO", "vazou", "pedaço de %s aparece solto no alto desta célula (arte passou da célula)"
                          % acao_dir(acima)[0], f.id, row, [i], n)
        for lado, ls in cort.items():
            if tipo == "monstro" and act != "death" and max(n for _, n in ls) >= 2 and not vazou:
                anota("DETALHE", "cortado", "arte encosta na borda da célula (%s): pode estar cortada" % lado,
                      f.id, row, [i for i, _ in ls], max(n for _, n in ls))


def soltos(f):
    """Pixels separados do corpo em ação calma (sem efeito na folha)."""
    for row in f.rows(CALMA):
        for i in range(f.n(row)):
            q = f.q(row, i)
            ps = pedacos(q >= 0)
            for n, p in ps[1:]:
                ys, xs = np.nonzero(p)
                if abs(ys.max() - f.ay) <= 2 and n > LIM["solto"]:
                    continue                          # sombra desenhada no chão
                if mede("solto", n, f"{f.id} {row} {i}") <= LIM["solto"]:
                    anota("FEIO", "solto", "pixel solto, separado do corpo", f.id, row, [i], n)


# ─── Medidas: corpo e monstro ────────────────────────────────────────────────

def marcha(f):
    voa = familia(f.id) == "fairy"
    pes = {}
    for row in f.rows():
        act, d = acao_dir(row)
        if act in ("death", "plant", "swim", "swim_idle") or voa:
            continue
        qs = [f.q(row, i) for i in range(f.n(row))]
        pes[row] = [caixa(q)[3] + 1 - f.ay if caixa(q) else 0 for q in qs]
    for row, p in pes.items():
        act, d = acao_dir(row)
        if act in ("idle", "walk", "run"):
            v = mede("pe", max(p, key=abs) if act == "idle" else max(p), f"{f.id} {row}")
            if abs(v) > LIM["pe"]:
                anota("QUEBRADO" if abs(v) > 2 * LIM["pe"] else "FEIO", "pe",
                      "pé longe do chão (âncora): %s" % ("flutua" if v < 0 else "afunda"), f.id, row, [], v)
        elif "idle_" + d in pes:
            base = max(pes["idle_" + d])
            fora = [i for i, y in enumerate(p) if abs(y - base) > LIM["pe_golpe"]]
            mede("pe_golpe", max(abs(y - base) for y in p), f"{f.id} {row}")
            if fora:
                anota("FEIO", "pe_golpe", "no golpe o pé sai do lugar em que estava parado", f.id, row, fora,
                      max((y - base for y in p), key=abs))
    for row in f.rows(("idle", "walk", "run", "swim"), True):
        act, d = acao_dir(row)
        qs = [f.q(row, i) for i in range(f.n(row))]
        if len(qs) < 2:
            continue
        x0, y0, x1, y1 = caixa(np.maximum.reduce(qs))
        alto = [q.copy() for q in qs]                 # só da cintura para cima: perna não conta
        for q in alto:
            q[y0 + int((y1 - y0) * .6):] = -1
        passos = [anda(alto[i], alto[(i + 1) % len(qs)]) for i in range(len(qs))]
        dx = mede("tranco", max(abs(p[0]) for p in passos), f"{f.id} {row}")
        if dx > LIM["tranco"]:
            anota("FEIO", "tranco", "tronco pula de lado entre dois quadros", f.id, row,
                  [i for i, p in enumerate(passos) if abs(p[0]) > LIM["tranco"]], dx)
        ys = np.cumsum([p[1] for p in passos])
        sobe = mede("sobe", ys.max() - ys.min(), f"{f.id} {row}")
        if sobe > LIM["sobe"]:
            anota("FEIO", "sobe", "cabeça sobe e desce demais no ciclo", f.id, row, [], int(sobe))
        if len(qs) >= 4:
            ciclo(f.id, row, qs)
        if act in ("walk", "run") and not voa:
            pernas(f, row, qs, y0, y1, passos)


def ciclo(fid, row, qs):
    dif = [int((qs[i] != qs[(i + 1) % len(qs)]).sum()) for i in range(len(qs))]
    media = np.mean(dif[:-1]) or 1
    r = mede("emenda", dif[-1] / media, f"{fid} {row}")
    if r > LIM["emenda"]:
        anota("FEIO", "emenda", "ciclo com emenda (último para o primeiro quadro)", fid, row, [len(qs) - 1, 0], round(r, 1))
    if acao_dir(row)[0] not in MARCHA:
        return
    med = np.median(dif) or 1
    k = int(np.argmax(dif))
    r = mede("salto", dif[k] / med, f"{fid} {row}")
    if r > LIM["salto"] and k != len(qs) - 1:
        anota("FEIO", "salto", "um quadro muda muito mais que os outros (solavanco)", fid, row, [k, k + 1], round(r, 1))


def pernas(f, row, qs, y0, y1, passos):
    act, d = acao_dir(row)
    if min(int((q >= 0).sum()) for q in qs) < 5:
        return
    parado = [f.q(f"idle_{d}", i) for i in range(f.n(f"idle_{d}"))] if f"idle_{d}" in f.anims else []
    if parado and all(any(np.array_equal(q, np.roll(p, dy, 0)) for p in parado for dy in range(-2, 3)) for q in qs):
        anota("FEIO", "deslizando", "anda com os quadros do parado, em pulinhos: as pernas não andam", f.id, row)
        return
    h = y1 - y0
    corte = y1 - int(h * .27)
    # perna que mexe: o que muda embaixo depois de descontar o sobe e desce
    muda = []
    for i in range(len(qs)):
        a, b = qs[i], qs[(i + 1) % len(qs)]
        dx, dy = passos[i]
        b = np.roll(b, (-dy, -dx), (0, 1))
        muda.append(int(((a >= 0) != (b >= 0))[corte:].sum()))
    v = mede("perna", np.mean(muda), f"{f.id} {row}")
    if v < LIM["perna"]:
        anota("FEIO", "perna", "anda sem mexer as pernas (só sobe e desce)", f.id, row, [], round(float(v), 1))
        return
    if d not in ("left", "right") or familia(f.id) in ("wolf",):
        return
    larg = []
    for q in qs:
        xs = np.nonzero((q[y1 - 4:y1 + 2] >= 0).any(axis=0))[0]
        larg.append(int(xs.max() - xs.min() + 1) if len(xs) else 0)
    n, pe = len(larg), min(l for l in larg if l) if any(larg) else 0
    k = int(np.argmax(larg))                          # contato largo; o outro é meio ciclo depois
    outro = max(larg[(k + n // 2 + j) % n] for j in (-1, 0, 1)) if n >= 6 else larg[k]
    a, b = larg[k] - pe, outro - pe
    if a >= 4:
        r = mede("manca", max(b, 0) / a, f"{f.id} {row}")
        if r < LIM["manca"]:
            anota("FEIO", "manca", "de lado, um passo é largo e o outro quase não abre (parece mancar)",
                  f.id, row, [k, (k + n // 2) % n], "%d e %d px" % (a, max(b, 0)))
        f.passo = getattr(f, "passo", {})
        f.passo[act] = max(f.passo.get(act, 0), a + max(b, 0))    # px que as pernas cobrem num ciclo


def patina(f, cod):
    vel = cod["vel"].get(f.id) or cod["vel"].get(familia(f.id)) or []
    for quem, act, v in vel:
        real = toca(f, act, cod["queda"])
        if real not in getattr(f, "passo", {}):
            continue
        a = next(f.anims[r] for r in f.rows((real,)))
        ciclo_px = v * a["frames"] / a["fps"]
        r = mede("patina", ciclo_px / f.passo[real], f"{f.id} {quem}")
        if r > LIM["patina"]:
            anota("FEIO", "patina", "%s a %d px/s com a folha '%s': o pé escorrega" % (quem, v, real), f.id, "", [],
                  "%.1fx (anda %d px por ciclo, perna cobre %d)" % (r, ciclo_px, f.passo[real]))


def vistas(f):
    """Direção com a arte de outra; ataque de frente e de costas trocados."""
    tem = lambda r: r in f.anims
    def hist(row):
        q = np.concatenate([f.q(row, i).ravel() for i in range(f.n(row))])
        c = collections.Counter(q[q >= 0].tolist())
        t = sum(c.values()) or 1
        return collections.Counter({k: n / t for k, n in c.items()})
    for act in {acao_dir(r)[0] for r in f.rows()}:
        ds = [d for d in DV if tem(f"{act}_{d}")]
        for d in ("up", "down"):
            for lado in ("right", "left"):
                if d in ds and lado in ds and np.array_equal(f.q(f"{act}_{d}", 0), f.q(f"{act}_{lado}", 0)):
                    anota("FEIO", "sem_vista", "'%s' é cópia de '%s': não tem vista de %s"
                          % (d, lado, "costas" if d == "up" else "frente"), f.id, f"{act}_{d}")
        if act in ("idle", "walk") or not all(tem(r) for r in (f"{act}_up", f"{act}_down", "idle_up", "idle_down")):
            continue
        frente, costas = hist("idle_down"), hist("idle_up")
        def cara(r):                       # >0 = cores que só a frente tem; <0 = só as costas
            h = hist(r)
            return sum(p * (frente[c] - costas[c]) / (frente[c] + costas[c]) for c, p in h.items() if frente[c] + costas[c])
        v = mede("trocada", cara(f"{act}_up") - cara(f"{act}_down"), f"{f.id} {act}")
        if v > LIM["trocada"]:
            anota("QUEBRADO", "trocada", "frente e costas trocadas: '%s_down' mostra as costas e '%s_up' a cara" % (act, act),
                  f.id, f"{act}_down", [], round(v, 2))


def clarao(f, corpo=None):
    """Dano: no quadro 0 o corpo todo clareia. Sobrou cor normal = remendo."""
    for d in DV:
        if f"hurt_{d}" not in f.anims or f"idle_{d}" not in f.anims:
            continue
        q = f.q(f"hurt_{d}", 0)
        n = int((q >= 0).sum())
        if n < 8:
            continue
        normais = np.unique(np.concatenate([f.q(f"idle_{d}", 0).ravel(), f.q(f"hurt_{d}", 1).ravel()]))
        sobra = np.isin(q, normais[normais >= 0]).sum() / n
        if corpo is None:
            mede("clarao", sobra, f"{f.id} hurt_{d}")
            if LIM["clarao"] < sobra < 0.9:
                anota("QUEBRADO", "clarao", "clarão do dano com remendos na cor normal", f.id, f"hurt_{d}", [0],
                      "%d%% do corpo" % round(sobra * 100))
        elif sobra > 0.9:
            anota("DETALHE", "clarao_item", "a peça não clareia junto com o corpo no dano", f.id, f"hurt_{d}", [0])


def olhos(f):
    cor = next((v for k, v in OLHO.items() if f.id.startswith(k)), OLHO_PADRAO)
    c = (cor[0] << 16) | (cor[1] << 8) | cor[2]
    cab = abre("equip/hair_" + f.id)
    for row in f.rows(("idle", "walk", "run", "dash")):
        if "up" in acao_dir(row)[1]:
            continue
        n = []
        for i in range(f.n(row)):
            q = f.q(row, i)
            if cab and row in cab.anims:
                h = no_corpo(cab, f, row, i)
                q = np.where(h >= 0, h, q)
            n.append(int((q == c).sum()))
        if max(n) and min(n) == 0:
            anota("QUEBRADO" if acao_dir(row)[0] == "run" else "FEIO", "olho",
                  "o olho some em parte dos quadros (pisca enquanto anda)", f.id, row,
                  [i for i, k in enumerate(n) if k == 0], "%d de %d quadros" % (n.count(0), len(n)))


def soco(f):
    for d in ("left", "right", "down_left", "down_right"):
        row = f"attack_{d}"
        if row not in f.anims or f"idle_{d}" not in f.anims:
            continue
        s = np.sign(DV[d][0])
        frente = lambda q: (caixa(q)[2] - f.ax) if s > 0 else (f.ax - caixa(q)[0])
        base = frente(f.q(f"idle_{d}", 0))
        alc = max(frente(f.q(row, i)) for i in range(f.n(row))) - base
        mede("alcance", alc, f"{f.id} {row}")
        if alc < LIM["alcance"]:
            anota("QUEBRADO" if f.m.get("kind") else "DETALHE", "alcance", "o golpe não sai do corpo nesta direção", f.id, row, [], "%d px" % alc)


def tempos(f, cod):
    """Golpe do inimigo: quadro do impacto x o instante em que o jogo dá o dano."""
    row = next((r for r in ("attack_left", "attack_right") if r in f.anims), None)
    if row is None or f.m.get("kind"):
        return
    a, total = f.anims[row], cod["golpe"]
    frente = [f.ax - caixa(f.q(row, i))[0] if row.endswith("left") else caixa(f.q(row, i))[2] - f.ax
              for i in range(a["frames"])]
    k = next(i for i, v in enumerate(frente) if v >= max(frente) - 2)      # primeiro quadro esticado
    tempo = a.get("times", [1] * a["frames"])
    dur, quando = sum(tempo) / a["fps"], sum(tempo[:k]) / a["fps"]
    dano = sum(tempo[:a.get("hit", a["frames"] - 1)]) / a["fps"]             # como SpriteLibrary.hit_time
    if mede("impacto", abs(quando - dano), f.id) > LIM["impacto"]:
        anota("QUEBRADO", "impacto", "o dano não cai no quadro do golpe", f.id, row, [k],
              "golpe aos %.2f s, dano aos %.2f s" % (quando, dano))
    if mede("congela", total - dur, f.id) > LIM["congela"]:
        anota("FEIO", "congela", "acaba o golpe e fica parado no último quadro", f.id, row, [a["frames"] - 1],
              "%.2f s" % (total - dur))


# ─── Medidas: camadas ────────────────────────────────────────────────────────

def camada(f, corpo, cod):
    if corpo is None:
        anota("QUEBRADO", "orfa", "camada sem corpo", f.id)
        return
    if (f.cw, f.ch) != (corpo.cw, corpo.ch):
        anota("DETALHE", "celula", "célula diferente da do corpo (a âncora compensa: aparece no lugar certo)", f.id, "", [],
              "%dx%d âncora %d,%d; corpo %dx%d âncora %d,%d" % (f.cw, f.ch, f.ax, f.ay, corpo.cw, corpo.ch, corpo.ax, corpo.ay))
    vis = {r: [int((f.q(r, i) >= 0).sum()) for i in range(f.n(r))] for r in f.anims}
    for row, a in f.anims.items():
        b = corpo.anims.get(row)
        if b is None:
            anota("DETALHE", "sobra", "linha que o corpo não tem", f.id, row)
        elif (a["frames"], a["fps"], a["loop"]) != (b["frames"], b["fps"], b["loop"]):
            anota("QUEBRADO", "ritmo", "quadros/fps diferentes do corpo: a peça sai do compasso", f.id, row, [],
                  "%d a %g fps; corpo %d a %g" % (a["frames"], a["fps"], b["frames"], b["fps"]))
        if a["loop"] and len(vis[row]) >= 4 and max(vis[row]) >= 12:       # aparece e some dentro do ciclo
            some = [i for i, n in enumerate(vis[row]) if n < max(vis[row]) * .12]
            if some:
                anota("DETALHE", "pisca", "a peça some em parte do ciclo (o corpo a cobre)", f.id, row, some)
    acoes = {acao_dir(r)[0] for r in f.anims}
    for act in acoes - {"death"}:
        falta = [d for d in DV if f"{act}_{d}" not in f.anims and f"{act}_{d}" in corpo.anims
                 and max(vis.get(f"idle_{d}", [0])) >= 8]
        for d in falta:
            anota("DETALHE", "falta_linha", "sem linha nesta direção: a peça some (parada ela aparece)", f.id, f"{act}_{d}")
    if f.m.get("slot") == "weapon" and cod["golpe_do_guarda"] and cod["golpe_do_guarda"] not in acoes:
        anota("QUEBRADO", "guarda", "guarda (NPC) golpeia com '%s', que a arma não tem: a arma some e ele dá um soco"
              % cod["golpe_do_guarda"], f.id)
    cabeca = f.m.get("kind") == "hair" or f.m.get("slot") == "helmet"
    veste = cabeca or f.m.get("slot") == "armor"
    encaixe(f, corpo, cabeca, veste)
    if veste:
        troca_de_cor(f)
        med = np.median([max(vis[f"idle_{d}"]) for d in DV if f"idle_{d}" in vis])
        for d in DV:
            n = max(vis.get(f"idle_{d}", [0]))
            if mede("some_vista", n / med, f"{f.id} {d}") < LIM["some_vista"]:
                anota("FEIO", "some_vista", "a peça quase não aparece nesta vista", f.id, f"idle_{d}", [],
                      "%d px; a mediana é %d" % (n, med))
    if f.m.get("slot") in ("weapon", "shield", "tool"):
        na_mao(f, corpo)
        clarao(f, corpo)
        if f.m.get("slot") != "shield":
            golpes(f, corpo)


def encaixe(f, corpo, cabeca, veste):
    """Corpo + peça, como no jogo: pedaço da peça que não encosta em nada, e
    peça da cabeça que anda diferente da cabeça."""
    for row in f.rows(None if veste else CALMA):      # arma em golpe tem rastro solto de propósito
        act, d = acao_dir(row)
        if act == "death" or row not in corpo.anims:
            continue
        n = f.n(row)
        c, p = [corpo.q(row, i) for i in range(n)], [no_corpo(f, corpo, row, i) for i in range(n)]
        if act == "idle" and n == 2:                  # o 3º quadro que o jogo monta
            r = [respira(*c), respira(*p)]
            c.append(r[0] if r[0] is not None else c[1])
            p.append(r[1] if r[1] is not None else p[1])
        for i in range(len(c)):
            if not (p[i] >= 0).any() or not (c[i] >= 0).any():
                continue
            lab, k = ndimage.label((c[i] >= 0) | (p[i] >= 0), OITO)
            presos = set(np.unique(lab[c[i] >= 0]).tolist())
            for j in range(1, k + 1):
                if j in presos:
                    continue
                t = mede("peca", int((lab == j).sum()), f"{f.id} {row} {i}")
                vao = ndimage.distance_transform_cdt(c[i] < 0, "chessboard")[lab == j].min() - 1
                anota("QUEBRADO" if t > LIM["solto"] else "DETALHE", "peca",
                      "peça solta, sem encostar no corpo" if t > LIM["solto"] else "resto de peça solto (1 a %d px)" % LIM["solto"],
                      f.id, row, [i], "%d px a %d px do corpo" % (t, vao))
        if not cabeca or act not in ("idle", "walk", "run", "dash", "swim"):
            continue
        for i in range(len(c) - (0 if act in MARCHA else 1)):
            j = (i + 1) % len(c)
            topo = caixa(c[i])[1]
            cab = c[i].copy()
            cab[topo + 13:] = -1
            a, b = anda(cab, c[j], 4), anda(p[i], p[j], 4)
            v = mede("descola", max(abs(a[0] - b[0]), abs(a[1] - b[1])), f"{f.id} {row} {i}")
            if v > LIM["descola"]:
                anota("FEIO", "descola", "a peça da cabeça não acompanha a cabeça", f.id, row, [i, j], "%d px" % v)


def troca_de_cor(f):
    """Uma faixa da peça que existe andando e some correndo (ou o contrário)."""
    for d in DV:
        h = []
        for act in ("walk", "run"):
            if f"{act}_{d}" not in f.anims:
                return
            q = np.concatenate([f.q(f"{act}_{d}", i).ravel() for i in range(f.n(f"{act}_{d}"))])
            q = q[q >= 0]
            cores, n = np.unique(q, return_counts=True)
            h.append(dict(zip(cores.tolist(), (n / max(1, len(q))).tolist())))
        for cor in set(h[0]) | set(h[1]):
            a, b = h[0].get(cor, 0), h[1].get(cor, 0)
            if min(a, b) < 0.01:
                mede("cor_some", max(a, b), f"{f.id} {d}")
                if max(a, b) > LIM["cor_some"]:
                    anota("FEIO", "cor_some", "uma faixa da peça só aparece %s" % ("correndo" if b > a else "andando"),
                          f.id, f"run_{d}", [], "%d%% da peça" % round(100 * max(a, b)))


def _xy(q):
    ys, xs = np.nonzero(q >= 0)
    return xs, ys


def na_mao(f, corpo):
    """Distância da mão ao item e em que mão ele está (âncoras "hands" do corpo)."""
    mao, voto = corpo.m.get("hands", {}), collections.defaultdict(list)
    for row in f.rows():
        act, d = acao_dir(row)
        arco = f.m.get("weapon_kind") == "bow" and not act.startswith("attack")     # chibi.draw_bow
        minha, outra = ("off", "main") if f.m.get("slot") == "shield" or arco else ("main", "off")
        if row not in mao.get(minha, {}) or act == "death":
            continue
        longe, troca, angs = [], [], []
        for i in range(min(f.n(row), len(mao[minha][row]))):
            q = no_corpo(f, corpo, row, i)
            xs, ys = _xy(q)
            if len(xs) < 4:
                angs.append(None)
                continue
            dist = lambda k: float(np.hypot(xs - corpo.ax - mao[k][row][i][0], ys - corpo.ay - mao[k][row][i][1]).min())
            a, b = dist(minha), dist(outra)
            hx, hy = corpo.ax + mao[minha][row][i][0], corpo.ay + mao[minha][row][i][1]
            k = int(np.argmax(np.hypot(xs - hx, ys - hy)))      # ponta = pixel mais longe da mão
            angs.append(math.degrees(math.atan2(ys[k] - hy, xs[k] - hx)) if len(xs) >= 12 else None)
            if act in CALMA:
                mede("mao", a, f"{f.id} {row} {i}")
                if a > LIM["mao"]:
                    longe.append((i, round(a, 1)))
                if a > b + 2:
                    troca.append(i)
            voto["golpe" if act in GOLPE else "calma"].append(minha if a <= b else outra)
        if longe:
            anota("FEIO", "mao", "item longe da mão que o segura", f.id, row, [i for i, _ in longe],
                  "%.1f px" % max(v for _, v in longe))
        if troca:
            anota("QUEBRADO", "outra_mao", "item mais perto da outra mão", f.id, row, troca)
        if f.m.get("weapon_kind") in ("staff", "sword") and act in ("idle", "walk", "run", "cast_staff"):
            volta = len(angs) if act in MARCHA else len(angs) - 1
            for i in range(volta):
                a, b = angs[i], angs[(i + 1) % len(angs)]
                if a is None or b is None:
                    continue
                g = abs((b - a + 180) % 360 - 180)
                mede("gira_magia" if act.startswith("cast") else "gira", g, f"{f.id} {row} {i}")
                if g > LIM["gira_magia" if act.startswith("cast") else "gira"]:
                    anota("FEIO", "gira", "o item vira de repente de um quadro para o outro", f.id, row,
                          [i, (i + 1) % len(angs)], "%d graus" % round(g))


    usa = {k: collections.Counter(v).most_common(1)[0][0] for k, v in voto.items() if v}
    if len(set(usa.values())) == 2:
        anota("FEIO", "muda_mao", "o item troca de mão entre andar e golpear", f.id)


def golpes(f, corpo):
    """Área e lado do rastro: um golpe para a direita tem de ir para a direita."""
    for act in GOLPE:
        area = {}
        for d in DV:
            row = f"{act}_{d}"
            if row not in f.anims:
                continue
            n = f.n(row)
            qs = [no_corpo(f, corpo, row, i) for i in range(n)]
            area[d] = max(int((q >= 0).sum()) for q in qs[1:])
            for i in range(f.anims[row].get("hit", 1), n - 1):          # antes do acerto é a arma erguida, atrás mesmo
                xs, ys = _xy(qs[i])
                if len(xs) < 10 or abs(DV[d][0]) < .5:
                    continue
                v = (xs.mean() - corpo.ax) * np.sign(DV[d][0])
                mede("tras", v, f"{f.id} {row} {i}")
                if v < -3:
                    anota("QUEBRADO", "tras", "o rastro do golpe sai para trás do personagem", f.id, row, [i],
                          "%d px atrás" % round(-v))
        if len(area) < 8:
            continue
        med = np.median(list(area.values()))
        for d, n in area.items():
            r = mede("fraco", n / med, f"{f.id} {act}_{d}")
            if r < LIM["fraco"]:
                anota("FEIO", "fraco", "o golpe quase não aparece nesta direção", f.id, f"{act}_{d}", [],
                      "%d px; a mediana é %d" % (n, med))


# ─── Cor ─────────────────────────────────────────────────────────────────────

def lab(cores):
    c = np.stack([(cores >> 16) & 255, (cores >> 8) & 255, cores & 255], -1) / 255.0
    c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]]) / [.9505, 1, 1.089]
    t = np.where(xyz > .008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * t[..., 1] - 16, 500 * (t[..., 0] - t[..., 1]), 200 * (t[..., 1] - t[..., 2])], -1)


def paleta_do_pack():
    out = set()
    for nome in ("Props", "Plants", "Grass", "houses", "farm", "trees", "epic", "fm"):
        p = os.path.join(ROOT, "images", "pack", nome + ".png")
        if os.path.exists(p):
            px = np.array(Image.open(p).convert("RGBA")).reshape(-1, 4).astype(np.int32)
            px = px[px[:, 3] > 200]
            out |= set(((px[:, 0] << 16) | (px[:, 1] << 8) | px[:, 2]).tolist())
    return lab(np.array(sorted(out)))


def cores(f, pack):
    calma = [r for r in f.anims if acao_dir(r)[0] in CALMA + ("fly",)] or list(f.anims)
    q = np.concatenate([f.q(r, i).ravel() for r in calma for i in range(f.n(r))])
    q = q[q >= 0]
    if len(q) == 0:
        return
    cs, n = np.unique(q, return_counts=True)
    fr = n / len(q)
    L = lab(cs)
    fora = []
    for c, p, l in zip(cs[fr > .02], fr[fr > .02], L[fr > .02]):
        dist = mede("cor", float(np.sqrt(((pack - l) ** 2).sum(-1)).min()), f"{f.id} #{c:06x}")
        if dist > LIM["cor"]:
            fora.append("#%06x (%d%%, a %d do pack)" % (c, round(100 * p), dist))
    if fora:
        anota("DETALHE", "cor", "cor fora da paleta do pack", f.id, "", [], ", ".join(fora[:3]))
    escura = cs[L[:, 0] < 14]                          # contorno: borda da silhueta quase preta
    borda = esc = miolo = esc_miolo = 0
    for r in calma:
        for i in range(f.n(r)):
            m = f.q(r, i) >= 0
            b = m & ~ndimage.binary_erosion(m)
            borda += b.sum()
            esc += np.isin(f.q(r, i)[b], escura).sum()
            miolo += (m & ~b).sum()
            esc_miolo += np.isin(f.q(r, i)[m & ~b], escura).sum()
    v = mede("contorno", esc / max(1, borda) - esc_miolo / max(1, miolo), f.id)
    if v > LIM["contorno"]:
        anota("FEIO", "contorno", "anel de contorno escuro (a regra é sem contorno)", f.id, "", [], "%d%% da borda" % round(100 * v))
    for r in f.anims:                                  # branco puro: rastro de golpe estourado
        if acao_dir(r)[0] in ("hurt", "death", "hit"):
            continue
        for i in range(f.n(r)):
            x = f.q(r, i)
            m = x >= 0
            b = ((x == 0xffffff) & m).sum()
            if b > 40 and mede("branco", b / m.sum(), f"{f.id} {r} {i}") > LIM["branco"]:
                anota("FEIO", "branco", "mancha de branco puro (a regra proíbe)", f.id, r, [i],
                      "%d px, %d%% do quadro" % (b, round(100 * b / m.sum())))


# ─── Conjunto: mesma espécie, código e ritmo ─────────────────────────────────

def conjunto(folhas, cod):
    por = collections.defaultdict(list)
    for f in folhas:
        if f["tipo"] in ("body", "monstro"):
            por[f["fam"]].append(f)
    for fam, fs in por.items():
        todas = set().union(*(set(f["anims"]) for f in fs))
        for f in fs:
            for row in sorted(todas - set(f["anims"])):
                anota("QUEBRADO", "falta", "as outras folhas da espécie têm esta animação", f["id"], row)
            pede = PEDE["inimigo" if f["tipo"] == "monstro" else "jogador"]
            tem = {acao_dir(r)[0] for r in f["anims"]}
            for act in pede:
                if act not in tem:
                    alt = act
                    while alt and alt not in tem:
                        alt = cod["queda"].get(alt, "")
                    anota("FEIO" if act == "hurt" else "DETALHE", "pede", "o código pede '%s' e a folha não tem: toca '%s'"
                          % (act, alt or "idle"), f["id"])
    fps = collections.defaultdict(lambda: collections.defaultdict(set))
    for f in folhas:
        if f["tipo"] in ("body", "monstro"):
            for r, a in f["anims"].items():
                fps[acao_dir(r)[0]][a["fps"]].add(f["fam"])
    for act, por_fps in fps.items():
        if act in ("idle", "walk", "run") and max(por_fps) > 2 * min(por_fps):
            anota("DETALHE", "fps", "ritmo muito diferente entre espécies", "todas", act, [],
                  "; ".join("%g fps: %s" % (k, ", ".join(sorted(v))) for k, v in sorted(por_fps.items())))


# ─── Relatório ───────────────────────────────────────────────────────────────

def junta(nomes):
    """dude, dude_f, dude_f_saia... -> 'dude (12)'"""
    por = collections.defaultdict(list)
    for n in dict.fromkeys(nomes):
        por[(n.split("/")[0] if "/" in n else "", familia(n))].append(n)
    return ", ".join(", ".join(v) if len(v) <= 3 else "%s%s (%d folhas)" % (p + "/" if p else "", fam, len(v))
                     for (p, fam), v in por.items())


def intervalo(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return ""
    if all(isinstance(v, (int, float, np.integer, np.floating)) for v in vals):
        a, b = min(vals), max(vals)
        return "%g" % a if a == b else "%g a %g" % (a, b)
    u = list(dict.fromkeys(str(v) for v in vals))
    return u[0] if len(u) == 1 else "%s … %s" % (u[0], u[-1])


def imprime(detalhe):
    gr = collections.OrderedDict()
    for a in sorted(achados, key=lambda a: (GRAV[a.grav], a.cod, a.texto)):
        gr.setdefault((a.grav, a.cod, a.texto), []).append(a)
    atual = None
    for (grav, cod, texto), ls in gr.items():
        if grav != atual:
            atual = grav
            print("\n== %s ==" % grav)
        print("[%s] %s  (%d)" % (cod, texto, len(ls)))
        por = collections.OrderedDict()                # uma linha por ação (e por direções, no --detalhe)
        ordem = lambda d: list(DV).index(d) if d in DV else 9
        dirs = collections.defaultdict(set)
        for a in ls:
            dirs[(a.acao, a.folha)].add(a.dire)
        for a in ls:
            chave = (a.acao, tuple(sorted(dirs[(a.acao, a.folha)], key=ordem)) if detalhe else None)
            por.setdefault(chave, []).append(a)
        for (acao, _), xs in por.items():
            ds = sorted({x.dire for x in xs}, key=ordem)
            q = sorted({i for x in xs for i in x.quadros})
            v = intervalo([x.valor for x in xs])
            print("   %s%s%s: %s%s" % (acao or "-", " [" + ("todas" if len(ds) == 8 else ",".join(ds)) + "]" if any(ds) else "",
                                       " q" + ",".join(map(str, q)) if q else "", junta([x.folha for x in xs]),
                                       "  = " + v if v else ""))


def calibra():
    print("\n== distribuição de cada medida (para conferir os limites) ==")
    for nome, vs in medidas.items():
        v = np.array([x for x, _ in vs])
        p = np.percentile(v, [0, 5, 25, 50, 75, 95, 99, 100])
        print("%-11s n=%-6d limite %-6s min %.2f | 5%% %.2f | 25%% %.2f | 50%% %.2f | 75%% %.2f | 95%% %.2f | 99%% %.2f | max %.2f"
              % (nome, len(v), LIM.get(nome, "-"), *p))
        o = sorted(vs, key=lambda t: t[0])
        print("     menores: " + "; ".join("%.2f %s" % t for t in o[:3]))
        print("     maiores: " + "; ".join("%.2f %s" % t for t in o[-3:]))


def main(args):
    detalhe, cal = "--detalhe" in args, "--calibra" in args
    filtros = [a for a in args if not a.startswith("--")]
    ids = []
    for pasta in ("", "equip", "fx", "spells"):
        ids += sorted(os.path.join(pasta, p[:-5]) for p in os.listdir(os.path.join(SP, pasta)) if p.endswith(".json"))
    ids = [i for i in ids if not filtros or any(x in i for x in filtros)]
    cod, pack, resumo = codigo(), paleta_do_pack(), []
    for fid in ids:
        f = Folha(fid)
        tipo = f.m.get("kind", "feitico" if fid.startswith("spells") else "monstro")
        tipo = "mao" if fid.endswith("_mao") else tipo           # só a mão por cima da tocha, não é corpo
        resumo.append({"id": fid, "fam": familia(fid), "tipo": tipo, "anims": f.anims})
        copia = re.search(r"_(tocha|cajado)$", fid) and tipo == "body"    # cópia do corpo com outro braço
        quadros(f)
        if tipo in ("body", "monstro"):
            soltos(f)
            marcha(f)
            if not copia:
                patina(f, cod)
                vistas(f)
                clarao(f)
                olhos(f)
                soco(f)
                tempos(f, cod)
        elif tipo in ("hair", "item"):
            camada(f, corpo_de(f), cod)
        if not copia:
            cores(f, pack)
    conjunto(resumo, cod)
    nq = sum(a["frames"] for f in resumo for a in f["anims"].values())
    print("%d folhas, %d quadros medidos, %d achados" % (len(resumo), nq, len(achados)))
    imprime(detalhe)
    if cal:
        calibra()


if __name__ == "__main__":
    main(sys.argv[1:])
