"""Goblins com a arma já na mão (corpo e arma na mesma imagem, como todo inimigo).
A arma sai da âncora da mão em todos os quadros. Nas linhas que se repetem (parado,
andar, correr) o giro que a tira de cima da cabeça é um só para a linha inteira:
escolhido quadro a quadro, a arma tremia na mão.
  quadros(tipo, ação, direção) -> [imagem, ...]   (ação "golpe" = a linha da arma dele)
  goblins.py goblin_king [...]  grava images/sprites/<tipo>.png/.json (só os nomes pedidos)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi as C  # noqa: E402
import same_hand as SH  # noqa: E402

CICLO = ("idle", "walk", "run")
FOLHA = {"idle": "idle", "walk": "walk", "run": "run", "attack": "golpe", "hurt": "hurt"}  # linha da folha -> ação
SOLTA = 2          # quadro em que a flecha sai do arco e o cajado do rei acende: é o do acerto


def acoes(tipo):
    """ação -> (quadros, fps, pose)"""
    g, spec = C.GOBLINS[tipo], C.SPECIES[tipo]
    out = {a: (n, fps, fn) for a, n, fps, _, fn in C.species_actions(spec)}
    segura = g.get("segura", {})
    out["death"] = (3, 8, lambda i, rig: {**C.pose_death(i, rig), **segura})
    out["golpe"] = out[g["golpe"]]
    return out


def _montado(rig, action, d, pose):
    """O corpo montado na direção d, com a regra da direita (same_hand._render)."""
    ang, lado, espelho = C.DIRS[d], d in ("left", "right"), d == "right"
    ang = C.DIRS["down_left"] if lado else ang
    pose = C.right_pose(pose, action) if espelho else pose
    pose = C.item_ahead(pose) if d in C.HAND_BEHIND else pose
    rig.side_view, rig.mirror = lado, espelho
    shapes = rig.build(ang, pose)
    for s in shapes:
        s.outline = False
    return pose, shapes, C.render(shapes)


def _custo(rig, arma, action, d, poses, ang):
    """Pixels da arma em cima da cabeça, somados nos quadros, com a arma girada `ang` graus."""
    total = 0.0
    for p in poses:
        p, _, body = _montado(rig, action, d, p)
        ex = SH.turned(rig, arma, p, ang, True)
        em_pe = 2 if d in C.HAND_BEHIND and p.get("prev") else 0
        hit = SH.crossing(ex, SH._head_mask(rig, body)) + SH.backward(rig, p, ang, em_pe)
        total += hit and hit + abs(ang) * rig.turn_cost
    return total


def _giro(rig, arma, action, d, poses):
    melhor = None
    for ang in SH.ANGLES:
        c = _custo(rig, arma, action, d, poses, ang)
        if melhor is None or c < melhor[0]:
            melhor = (c, ang)
        if not c:
            break
    return melhor[1]


def quadros(tipo, action, d):
    g, rig = C.GOBLINS[tipo], C.SPECIES[tipo]["make"]()
    n, _, fn = acoes(tipo)[action]
    linha = g["golpe"] if action == "golpe" else action
    poses = [C.decorate(fn(i, rig), rig, linha, i) for i in range(n)]
    grupos = [poses] if action in CICLO else [[p] for p in poses]
    giros = [_giro(rig, g["arma"], linha, d, grupo) for grupo in grupos for _ in grupo]
    out = []
    for p, ang in zip(poses, giros):
        q, shapes, body = _montado(rig, linha, d, p)
        item = SH.layered(rig, SH.turned(rig, g["arma"], q, ang, True), shapes, body)
        im = C.round_shoulders(body, rig.o["pal"])
        im.alpha_composite(item)
        im = im.transpose(SH.FLIP) if d == "right" else im
        out.append(C.white_flash(im) if p.get("flash") else im)
    rig.mirror = False
    return out


def linhas(tipo):
    """linha da folha -> ([imagens], fps, repete): 8 direções e uma morte só, que se desfaz no fim"""
    acts = acoes(tipo)
    rows = {f"{nome}_{d}": (quadros(tipo, a, d), acts[a][1], nome in CICLO)
            for nome, a in FOLHA.items() for d in C.DIRS}
    camisa = C.SPECIES[tipo]["make"]().o["pal"]["shirt"]
    rows["death"] = (C.death_row(quadros(tipo, "death", "down"), camisa), acts["death"][1], False)
    return rows


def folha(tipo):
    rows, golpe = linhas(tipo), C.GOBLINS[tipo]["golpe"]
    x0, y0, x1, y1 = C._bbox([rows])
    pe = C.FOOT_PX
    meio = max(pe[0] - x0, x1 - pe[0]) + 1
    rig = C.SPECIES[tipo]["make"]()
    parado = _montado(rig, "idle", "down", acoes(tipo)["idle"][2](0, rig))[2].getbbox()      # altura sem a arma
    meta = {"species": "goblin", "kind": "body", "body_height": pe[1] - parado[1],
            "generated_by": "tools/sprites/goblins.py"}
    ritmo = {"hit": SOLTA, **C.timing(golpe, acoes(tipo)["golpe"][0])}
    _, cw, ch, pe_cel = C._write(tipo, "", rows, (pe[0] - meio, y0, pe[0] + meio, max(y1, pe[1] + 1)), meta,
                                 ritmos={f"attack_{d}": ritmo for d in C.DIRS})
    print(tipo, "célula", (cw, ch), "pé", pe_cel, "altura", meta["body_height"])


if __name__ == "__main__":
    for tipo in sys.argv[1:]:
        folha(tipo)
