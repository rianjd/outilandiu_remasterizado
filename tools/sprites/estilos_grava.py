"""Grava nas folhas do jogo os estilos de peça (tabela PECAS de estilos.py), um traço por povo:
- o corpo (<corpo>.png e as poses _tocha/_cajado) perde a peça: só muda o pixel que a peça
  cobria, o resto da folha, com os ajustes feitos à mão, fica como está;
- a 1ª opção é o que saiu da folha: corpo + camada = a folha de antes, pixel a pixel;
- as outras opções vêm do gerador, sobre o corpo sem a peça.
Camadas: equip/<traço>_<corpo>_<opção>.png/.json, recortadas (célula e âncora próprias). Com
algo na mão, equip/<traço>_<corpo>_<opção>_<pose>, só quando o braço muda a peça.
Rode depois de chibi.py, same_hand.py e hold_arm.py; de novo não estraga (junta antes a 1ª
opção gravada). Entram as opções que o traço com "peca" tem em data/world/especies.json (é por ele
que o jogo escolhe a camada): estilo novo = desenho em PECAS, opção lá, e rodar isto.
Uso: python tools/sprites/estilos_grava.py <povo ...>   (sem povo: todos os de PECAS)"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chibi as C  # noqa: E402
import estilos as E  # noqa: E402
import hold_arm as H  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402


def _le(nome):
    p = os.path.join(C.OUT_DIR, nome)
    if not os.path.exists(p + ".json"):
        return None, None
    with open(p + ".json", encoding="utf-8") as f:
        m = json.load(f)
    with Image.open(p + ".png") as im:
        tela = np.array(im.convert("RGBA"))
    return _abre(m, tela) if "cols" in m else (m, tela)


def _abre(m, tela):
    """Folha de células sem repetição de volta na grade: uma linha por animação."""
    w, h = m["cell"]
    grade = np.zeros((h * len(m["anims"]), w * max(a["frames"] for a in m["anims"].values()), 4), np.uint8)
    for k, a in enumerate(m["anims"].values()):
        a["row"] = k
        for i, c in enumerate(a.pop("cells")):
            y, x = c // m["cols"] * h, c % m["cols"] * w
            grade[k * h:(k + 1) * h, i * w:(i + 1) * w] = tela[y:y + h, x:x + w]
    del m["cols"]
    return m, grade


def _poe(tela, topo):
    """topo por cima de tela, como o jogo desenha."""
    return np.array(Image.alpha_composite(Image.fromarray(tela), Image.fromarray(topo)))


def corpos(sid):
    """(rig cheio, rig sem a peça, folha) de cada estágio, elemento e sexo."""
    spec = C.SPECIES[sid]
    for st in range(1, spec["stages"] + 1):
        for el in list(C.ELEMENTS) if spec["elements"] else [None]:
            for sexo in ("m", "f") if "f" in C.OUTFITS.get(sid, {}) else ("m",):
                cheio = spec["make"](st, el) if el else spec["make"](st)
                if sexo == "f":
                    C.OUTFITS[sid]["f"](cheio)
                yield cheio, E.boneco(sid, sexo, st, el), C.body_id(sid, st, el) + ("_f" if sexo == "f" else "")


def quadros(rig, spec, linha, n, fns, hold):
    """[[corpo, camada, ...]] da linha da folha; hold = pose do que está na mão (hold_arm)."""
    if linha == "death":
        caidos = [E.desenha(rig, C.DIRS["down"], C.decorate(C.pose_death(i, rig), rig, "death", i), False, False, fns) for i in range(3)]
        return list(zip(*(C.death_row(list(c), rig.o["pal"]["shirt"]) for c in zip(*caidos))))
    acao = C.row_action(linha)
    d = linha[len(acao) + 1:]
    if not hold or acao not in hold["actions"]:
        return [E.desenha(rig, *E.cena(rig, spec, acao, d, i), fns) for i in range(n)]
    fn = {a: f for a, _, _, _, f in C.species_actions(spec)}[acao]
    out = []
    for i in range(n):
        ang, sv, flip, _, pose = H._poses(rig, fn, acao, d, i, hold)
        out.append(E.desenha(rig, ang, pose, sv, flip, fns))
    return out


def _solta(nome, m, tela, traco, oid):
    """Grava a camada recortada: célula do tamanho da peça, âncora no mesmo pé. A peça se
    repete muito entre as ações: cada célula entra uma vez só ("cells" diz a de cada quadro)."""
    cw, ch = m["cell"]
    linhas = [r for r, a in m["anims"].items() if tela[a["row"] * ch:(a["row"] + 1) * ch, :, 3].any()]
    y, x = np.nonzero(tela[..., 3])
    x0, x1, y0, y1 = (x % cw).min() - 1, (x % cw).max() + 2, (y % ch).min() - 1, (y % ch).max() + 2      # folga de 1 px: a respiração desce a peça
    w, h = int(x1 - x0), int(y1 - y0)
    cels, onde = {}, {}
    cheia = np.pad(tela, ((1, 1), (1, 1), (0, 0)))
    for r in linhas:
        for i in range(m["anims"][r]["frames"]):
            cel = np.zeros((ch + 2, cw + 2, 4), np.uint8)
            cel[1:-1, 1:-1] = cheia[1 + m["anims"][r]["row"] * ch:1 + (m["anims"][r]["row"] + 1) * ch, 1 + i * cw:1 + (i + 1) * cw]
            c = cel[y0 + 1:y1 + 1, x0 + 1:x1 + 1]
            c[c[..., 3] == 0] = 0
            onde.setdefault(r, []).append(cels.setdefault(c.tobytes(), len(cels)))
    cols = max(1, round((len(cels) * h / w) ** 0.5))                 # quase quadrada
    out = np.zeros((h * -(-len(cels) // cols), w * cols, 4), np.uint8)
    for b, k in cels.items():
        out[k // cols * h:(k // cols + 1) * h, k % cols * w:(k % cols + 1) * w] = np.frombuffer(b, np.uint8).reshape(h, w, 4)
    p = os.path.join(C.OUT_DIR, "equip", nome)
    _png(out, p + ".png")
    with open(p + ".json", "w", encoding="utf-8", newline="\n") as f:
        json.dump({"id": nome, "cell": [w, h], "anchor": [int(m["anchor"][0] - x0), int(m["anchor"][1] - y0)],
                   "cols": cols,
                   "anims": {r: {**{k: v for k, v in m["anims"][r].items() if k != "row"}, "cells": onde[r]} for r in linhas}, "species": m["species"], "kind": "peca",
                   "traco": traco, "opcao": oid, "generated_by": "tools/sprites/estilos_grava.py"}, f, separators=(",", ":"))


def _png(tela, caminho):
    """Com 256 cores ou menos, PNG de paleta: a mesma imagem em menos bytes."""
    tela = tela.copy()
    tela[tela[..., 3] == 0] = 0
    cores, onde = np.unique(tela.reshape(-1, 4), axis=0, return_inverse=True)
    if len(cores) > 256:
        Image.fromarray(tela).save(caminho, optimize=True)
        return
    im = Image.fromarray(onde.reshape(tela.shape[:2]).astype(np.uint8), "P")
    im.putpalette(cores[:, :3].astype(np.uint8).tobytes())
    im.save(caminho, optimize=True, transparency=bytes(cores[:, 3].astype(np.uint8)), bits=8)


def grava(sid):
    p, spec = E.PECAS[sid], C.SPECIES[sid]
    ids = [o[0] for o in E._DADOS["especies"][sid]["varia"][p["traco"]]["opcoes"]]
    fns = [next(o[2] for o in p["opcoes"] if o[0] == i) for i in ids]
    for cheio, vazio, bid in corpos(sid):
        comum = None                                            # camadas do corpo de mãos vazias
        feito = _le(f"equip/{p['traco']}_{bid}_{ids[0]}")[0]      # corpo já sem a peça: ela volta antes de separar de novo
        for pose in (None, *H.HOLDS):
            nome, fim = bid + ("_" + pose if pose else ""), "_" + pose if pose else ""
            m, antes = _le(nome)
            if m is None:
                continue
            (cw, ch), (ax, ay) = m["cell"], m["anchor"]
            peca = lambda o, fim=fim: f"{p['traco']}_{bid}_{o}{fim}"
            ja = _le("equip/" + peca(ids[0]))
            if ja[0] is None:
                ja = _le("equip/" + peca(ids[0], ""))
            if feito:
                antes = _poe(antes, _grade(ja, m, antes.shape))
            corpo, camadas, fora = antes.copy(), [np.zeros_like(antes) for _ in ids], 0
            ox, oy = C.FOOT_PX[0] - ax, C.FOOT_PX[1] - ay
            for linha, a in m["anims"].items():
                hold = H.HOLDS[pose] if pose else None
                com = quadros(cheio, spec, linha, a["frames"], (), hold)
                sem = quadros(vazio, spec, linha, a["frames"], fns, hold)
                for i, ((c,), (s, *ks)) in enumerate(zip(com, sem)):
                    vao = (slice(a["row"] * ch, (a["row"] + 1) * ch), slice(i * cw, (i + 1) * cw))
                    c, s, *ks = (np.array(q.crop((ox, oy, ox + cw, oy + ch))) for q in (c, s, *ks))
                    muda = (c != s).any(-1) & (antes[vao][..., 3] > 0)
                    corpo[vao][muda] = s[muda]
                    fora += int((antes[vao][muda] != c[muda]).any(-1).sum())
                    for cam, k in zip(camadas[1:], ks[1:]):
                        cam[vao] = k
            corpo[corpo[..., 3] == 0] = 0
            dif = (corpo != antes).any(-1) & ((corpo[..., 3] > 0) | (antes[..., 3] > 0))
            camadas[0][dif] = antes[dif]
            erra = (_poe(corpo, camadas[0]) != antes).any(-1) & (antes[..., 3] > 0) | (_poe(corpo, camadas[0])[..., 3] != antes[..., 3])
            # asa que deixa ver o chão através do corpo: camada nenhuma refaz isso, então fica no
            # corpo, e as outras opções a cobrem com o que há atrás
            for cam in camadas[1:]:
                cam[erra] = _poe(corpo, cam)[erra]
            corpo[erra], camadas[0][erra] = antes[erra], 0
            novas = []
            for k, (oid, cam) in enumerate(zip(ids, camadas)):
                if pose and (cam == comum[k]).all():
                    continue
                novas.append(oid)
                _solta(peca(oid), m, cam, p["traco"], oid)
            _png(corpo, os.path.join(C.OUT_DIR, nome + ".png"))
            print(f"{nome}: camadas {' '.join(novas) or 'as comuns servem'}; {fora} px da peça não eram os do gerador; {int(erra.sum())} px ficaram no corpo", flush=True)
            comum = comum or camadas


def _grade(folha, m, forma):
    """Camada recortada de volta na grade do corpo m."""
    (c, tela), (cw, ch), out = folha, m["cell"], np.zeros(forma, np.uint8)
    (w, h), dx, dy = c["cell"], m["anchor"][0] - c["anchor"][0], m["anchor"][1] - c["anchor"][1]
    for r, a in c["anims"].items():
        for i in range(a["frames"] if r in m["anims"] else 0):
            cel = np.zeros((ch + 2 * h, cw + 2 * w, 4), np.uint8)
            cel[h + dy:2 * h + dy, w + dx:2 * w + dx] = tela[a["row"] * h:(a["row"] + 1) * h, i * w:(i + 1) * w]
            y = m["anims"][r]["row"] * ch
            out[y:y + ch, i * cw:(i + 1) * cw] = cel[h:h + ch, w:w + cw]
    return out


if __name__ == "__main__":
    for _sid in sys.argv[1:] or [s for s, p in E.PECAS.items() if p["traco"] in E._DADOS["especies"][s]["varia"]]:
        grava(_sid)
