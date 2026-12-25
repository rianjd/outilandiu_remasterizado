"""Acrescenta às folhas prontas as linhas de uma ação nova do gerador (chibi.species_actions),
sem tocar nas outras linhas: os ajustes feitos à mão ficam como estão. Faz o corpo de todo
estágio, elemento e roupa, cabelos, roupas, o que vai na mão, as peças dos estilos e as folhas
_tocha/_cajado (a ação nova é a do corpo: serve para ação em que a pose do item não muda o braço).
De novo, só troca essas linhas. Corpo ajustado à mão (keep_body): o que foi desenhado à mão no
parado da folha vai por cima do quadro novo.
Depois: BakeBreath.tscn e --import.
Uso: python tools/sprites/linha_nova.py <ação> [espécie ...]
     python tools/sprites/linha_nova.py --confere <ação> [espécie ...]   não grava: refaz a ação que
     já está nas folhas e diz quantos pixels diferem"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi as C  # noqa: E402
import estilos as E  # noqa: E402
import estilos_grava as G  # noqa: E402
import hand_anchors  # noqa: E402
import hold_arm as H  # noqa: E402
import numpy as np  # noqa: E402
import same_hand  # noqa: E402
from PIL import Image  # noqa: E402

VAZIO = Image.new("RGBA", (C.CANVAS_PX, C.CANVAS_PX), (0, 0, 0, 0))


def existe(nome):
    return os.path.exists(os.path.join(C.OUT_DIR, nome + ".json"))


def corpos(sid):
    """(rig, folha, sexo, estágio, elemento) de cada corpo da espécie que está no jogo."""
    spec = C.SPECIES[sid]
    for st in spec.get("built_stages") or range(1, spec["stages"] + 1):
        for el in C.elementos(sid):
            for of in [None] + list(C.OUTFITS.get(sid, {})):
                bid = C.body_id(sid, st, el) + ("_" + of if of else "")
                if existe(bid):
                    rig = spec["make"](st, el) if el else spec["make"](st)
                    if of:
                        C.OUTFITS[sid][of](rig)
                    yield rig, bid, of or "m", st, el


class Folha:
    def __init__(self, nome):
        self.nome = nome
        self.m, self.tela = G._le(nome)
        self.m["anims"] = {k: dict(a) for k, a in self.m["anims"].items()}

    def recorta(self, im):
        """Quadro do gerador na célula da folha."""
        (w, h), (ax, ay) = self.m["cell"], self.m["anchor"]
        x, y = C.FOOT_PX[0] - ax, C.FOOT_PX[1] - ay
        bb = im.getbbox()
        if bb and (bb[0] < x or bb[1] < y or bb[2] > x + w or bb[3] > y + h):
            FORA.append((self.nome, (x - bb[0], y - bb[1], bb[2] - x - w, bb[3] - y - h)))
        return np.array(im.crop((x, y, x + w, y + h)))

    def quadro(self, linha, i):
        (w, h), r = self.m["cell"], self.m["anims"][linha]["row"]
        return self.tela[r * h:(r + 1) * h, i * w:(i + 1) * w]

    def poe(self, linhas, fps, loop):
        """linhas: {nome: [quadros]}; a linha que já existe é trocada."""
        w, h = self.m["cell"]
        cols = max(self.tela.shape[1] // w, *(len(q) for q in linhas.values()))
        novas = [k for k in linhas if k not in self.m["anims"]]
        n = max(a["row"] for a in self.m["anims"].values()) + 1
        tela = np.zeros(((n + len(novas)) * h, cols * w, 4), np.uint8)
        tela[:n * h, :self.tela.shape[1]] = self.tela[:n * h]
        self.tela = tela
        for k, q in linhas.items():
            r = n + novas.index(k) if k in novas else self.m["anims"][k]["row"]
            self.m["anims"][k] = {"row": r, "frames": len(q), "fps": fps, "loop": loop, **{c: v for c, v in C.TIMING.get(C.row_action(k), {}).items() if c != "frames"}}
            tela[r * h:(r + 1) * h] = 0
            for i, c in enumerate(q):
                self.quadro(k, i)[:] = c

    def grava(self):
        p = os.path.join(C.OUT_DIR, self.nome)
        Image.fromarray(self.tela).save(p + ".png", optimize=True)
        with open(p + ".json", "w") as f:
            json.dump(self.m, f, indent=1)


FORA, DIFERE, FEITAS = [], [], []


def aplica(fo, linhas, ato, confere, grava=None):
    linhas = {k: [fo.recorta(im) if isinstance(im, Image.Image) else im for im in q] for k, q in linhas.items()}
    FEITAS.append(fo.nome)
    if confere:
        d = 0
        for k, q in linhas.items():
            for i, c in enumerate(q):
                a = fo.quadro(k, i) if k in fo.m["anims"] else np.zeros_like(c)
                d += int(((a != c).any(-1) & ((a[..., 3] > 0) | (c[..., 3] > 0))).sum())
        if d:
            DIFERE.append((fo.nome, d))
        return
    fo.poe(linhas, ato[2], ato[3])
    (grava or Folha.grava)(fo)


def do_rig(rig, spec, fns):
    """{camada: {linha: [quadros]}} da ação (species_actions já só tem ela)."""
    out = C._frames_for(rig, spec, fns)
    return {k: {r: v[0] for r, v in rows.items() if r != "death"} for k, rows in out.items()}


def corpo_a_mao(fo, rig, spec, novo):
    """Quadros da ação num corpo ajustado à mão: o do gerador e, por cima, o que foi desenhado à mão
    no parado da folha (a barba do anão), inteiro, andando com a cabeça."""
    acao = C.species_actions(spec)[0]
    antes = C.species_actions
    C.species_actions = lambda s: [a for a in TODAS(s) if a[0] == "idle"]
    try:
        parado = do_rig(rig, spec, {"x": None})["x"]
    finally:
        C.species_actions = antes

    def cabeca(ato, d, i):
        ang, sv, flip = C.DIRS[d], False, False
        if rig.o.get("side_diag") and d in ("left", "right"):
            ang, sv, flip = C.DIRS["down_left"], True, d == "right"
        p = C.decorate(ato[4](i, rig), rig, ato[0], i)
        rig.side_view, rig.mirror = sv, flip
        rig.build(ang, C.right_pose(p, ato[0]) if flip else p)
        rig.mirror = False
        x, y = ((v - f) * C.RES for v, f in zip(rig.P(rig.head_c), C.FOOT))
        return np.array((-x if flip else x, y))

    repouso = next(a for a in TODAS(spec) if a[0] == "idle")
    out = {}
    for r, q in novo.items():
        d = C_dir(r)
        folha, gerado = fo.quadro("idle_" + d, 0), fo.recorta(parado["idle_" + d][0])
        m = (folha != gerado).any(-1) & (folha[..., 3] > 0)
        for _ in range(3):  # furo: ponto em que a cor à mão calhou de ser a do gerador
            viz = sum(np.roll(m, v, (0, 1)).astype(int) for v in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            m |= (viz >= 3) & (folha[..., 3] > 0)
        mao = np.where(m[..., None], folha, 0)
        for i, im in enumerate(q):
            dx, dy = np.rint(cabeca(acao, d, i) - cabeca(repouso, d, 0)).astype(int)
            out.setdefault(r, []).append(G._poe(fo.recorta(im), np.roll(mao, (dy, dx), (0, 1))))
    return out


def C_dir(linha):
    return linha.split("_", 1)[1]


TODAS = C.species_actions


def especie(sid, acao, confere):
    spec = C.SPECIES[sid]
    ato = next((a for a in TODAS(spec) if a[0] == acao), ("death", 6, 8, False, None))       # a queda não é por direção
    C.species_actions = lambda s: [a for a in TODAS(s) if a[0] == acao]
    nomes = ["death"] if acao == "death" else [f"{acao}_{d}" for d in C.DIRS]
    peca = E.PECAS.get(sid)
    ids = [o[0] for o in E._DADOS["especies"][sid]["varia"][peca["traco"]]["opcoes"]] if peca and peca["traco"] in E._DADOS["especies"][sid]["varia"] else []
    for rig, bid, sexo, st, el in corpos(sid):
        fo = Folha(bid)
        if ids:      # corpo sem a peça e uma camada por opção, como estilos_grava.grava
            fns = [next(o[2] for o in peca["opcoes"] if o[0] == i) for i in ids]
            vazio = E.boneco(sid, sexo, st, el)
            corpo, camadas = {}, [{} for _ in ids]
            for r in nomes:
                com, sem = G.quadros(rig, spec, r, ato[1], (), None), G.quadros(vazio, spec, r, ato[1], fns, None)
                for (c,), (s, *ks) in zip(com, sem):
                    antes, s, *ks = (fo.recorta(x) for x in (c, s, *ks))
                    q = antes.copy()
                    muda = (antes != s).any(-1) & (antes[..., 3] > 0)
                    q[muda] = s[muda]
                    q[q[..., 3] == 0] = 0
                    ks[0] = np.zeros_like(antes)
                    dif = (q != antes).any(-1) & ((q[..., 3] > 0) | (antes[..., 3] > 0))
                    ks[0][dif] = antes[dif]
                    junto = G._poe(q, ks[0])
                    erra = (junto != antes).any(-1) & (antes[..., 3] > 0) | (junto[..., 3] != antes[..., 3])
                    for k in ks[1:]:
                        k[erra] = G._poe(q, k)[erra]
                    q[erra], ks[0][erra] = antes[erra], 0
                    corpo.setdefault(r, []).append(q)
                    for cam, k in zip(camadas, ks):
                        cam.setdefault(r, []).append(k)
        else:
            corpo = do_rig(rig, spec, {"x": None})["x"]
            if spec.get("keep_body"):
                corpo = corpo_a_mao(fo, rig, spec, corpo)
        base = json.loads(json.dumps(fo.m))
        aplica(fo, corpo, ato, confere, lambda f: None)
        if not confere and "hands" in fo.m:
            pele = {tuple(c) for c in rig.o["pal"]["skin"]}
            im = Image.fromarray(fo.tela)
            for lado, s in hand_anchors.HANDS.items():
                for r, hs in hand_anchors.rows_for(rig, spec, s).items():
                    fo.m["hands"].setdefault(lado, {})[r] = [h[:2] + [hand_anchors._visible(im, fo.m, r, i, h, pele)] for i, h in enumerate(hs)]
        if not confere:
            fo.grava()
        for pose in (None, *H.HOLDS):
            fim = "_" + pose if pose else ""
            if pose and existe(bid + fim):
                fp = Folha(bid + fim)
                if not confere:
                    for lado in fp.m.get("hands", {}):
                        fp.m["hands"][lado].update({r: fo.m["hands"][lado][r] for r in nomes if r in fo.m["hands"].get(lado, {})})
                aplica(fp, corpo, ato, confere)
            for k, oid in enumerate(ids):
                nome = f"equip/{peca['traco']}_{bid}_{oid}{fim}"
                if not existe(nome):
                    continue
                g = Folha(bid)
                g.nome, g.m = nome, dict(base, anims={r: dict(a) for r, a in base["anims"].items()})
                g.tela = G._grade(G._le(nome), g.m, (max(a["row"] for a in g.m["anims"].values()) * g.m["cell"][1] + g.m["cell"][1], g.tela.shape[1], 4))
                aplica(g, camadas[k], ato, confere, lambda f, nome=nome, oid=oid: G._solta(nome[6:], f.m, f.tela, peca["traco"], oid))
        cabelos = {}
        for p in glob.glob(os.path.join(C.OUT_DIR, "equip", f"hair_{bid}*.json")):
            with open(p, encoding="utf-8") as f:
                estilo = json.load(f).get("style", "")
            if os.path.basename(p) == f"hair_{bid}{'_' + estilo if estilo else ''}.json":
                cabelos["hair:" + os.path.basename(p)[:-5]] = C.hair_style_fn(estilo) if estilo else C.draw_hair
        if cabelos:
            rows = do_rig(rig, spec, cabelos)
            for k in cabelos:
                if spec.get("keep_body"):
                    rows[k][acao + "_down_right"] = [im.transpose(Image.FLIP_LEFT_RIGHT) for im in rows[k][acao + "_down_left"]]
                aplica(Folha("equip/" + k[5:]), rows[k], ato, confere)
    if not spec["elements"]:
        rig = spec["make"](1)
        for key, it in C.ITEMS.items():
            nome = f"equip/{key}_{sid}"
            if sid not in it["species"] or not existe(nome) or not any(C.row_action(r) == "dash" for r in Folha(nome).m["anims"]):
                continue
            if it["kind"] in same_hand.HAND_KINDS:
                pega = C.DRAWERS[it["kind"]](it)
                rows = {}
                for r in nomes:
                    poses = [C.decorate(ato[4](i, rig), rig, acao, i) for i in range(ato[1])]
                    rows[r] = [im for _, im in same_hand.linha(rig, acao, C_dir(r), poses, pega)]
            else:
                rows = do_rig(rig, spec, {"x": it["draw"]})["x"]
            rows = {r: [im or VAZIO for im in q] for r, q in rows.items()}
            for n in (nome, *(f"{nome}_{p}" for p in H.HOLDS)):
                if existe(n):
                    aplica(Folha(n), rows, ato, confere)
    C.species_actions = TODAS


def main(args):
    confere = "--confere" in args
    acao, *ids = [a for a in args if a != "--confere"]
    for sid in ids or [s for s in C.SPECIES if any(True for _ in corpos(s)) and "dash_down" in Folha(next(corpos(s))[1]).m["anims"]]:
        FORA.clear(), DIFERE.clear(), FEITAS.clear()
        especie(sid, acao, confere)
        print(f"{sid}: {len(FEITAS)} folhas; fora da célula: {sorted(set(n for n, _ in FORA))[:6]} {[max(v[k] for _, v in FORA) for k in range(4)] if FORA else ''}",
              f"diferem: {len(DIFERE)} {DIFERE[:8]}" if confere else "", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
