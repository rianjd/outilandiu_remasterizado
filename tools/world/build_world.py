#!/usr/bin/env python3
"""
Fatia um mapa do Tiled (.tmj) em chunks para o streaming do mundo
(scenes/world/ChunkStreamer.gd). O jogo nunca mais carrega o mapa inteiro:
só os chunks em volta do jogador ficam na memória.

Entrada : images/TilesetGrass/map1.tmj  (editado no Tiled, continua sendo a fonte)
Saída   : world_data/<nome>/world.json  — manifesto: camadas, tilesets usados,
                                          biomas, tamanho do mundo
          world_data/<nome>/index.bin   — tabela fixa: 8 bytes por chunk
          world_data/<nome>/chunks.bin  — os chunks (deflate), deduplicados

Formato
  index.bin : "OWIX" u32 versão, u32 chunks_x, u32 chunks_y, u32 chunk_size,
              depois chunks_x*chunks_y entradas (u32 offset, u32 bytes) em
              chunks.bin, linha a linha (y, depois x). bytes == 0 => chunk vazio.
              O jogo lê só a entrada de que precisa (seek), não a tabela toda.
  chunk     : u32 tamanho_descomprimido + zlib(payload)
  payload   : u8 versão (1)
              u8 n_camadas, e para cada: u8 índice da camada, u32 n, n bytes
                 no formato nativo TileMapLayer.tile_map_data do Godot
                 (u16 formato=0, depois 12 bytes por célula: i16 x, i16 y,
                 u16 source, u16 atlas_x, u16 atlas_y, u16 alternativo),
                 coordenadas LOCAIS ao chunk => o jogo só atribui os bytes
              chunk_size² bytes de "info" por célula: bits 0-5 = bioma
                 (índice+1 em world.json "biomes", 0 = sem chão), bit 7 = sólido
              u16 n_retângulos, e n * (u8 x, u8 y, u8 w, u8 h) em tiles:
                 colisão já mesclada (um retângulo cobre vários tiles)
              u32 n, n bytes de JSON: objetos do chunk (posições locais em px)
                 - objetos do Tiled (Limiter, Trabalho, Spawn, Boss...)
                 - "tree": tocos da Tree Layer viram árvores cortáveis

Mundo sintético (para medir um mundo do tamanho do Project Zomboid):
  --repeat N repete o mapa N x N vezes (o mapa é completado até um múltiplo
  do chunk estendendo só o chão). Chunks idênticos são gravados uma vez só,
  então 20000x20000 tiles cabem em poucos MB de disco; o custo em tempo de
  execução por chunk é o mesmo de um mundo "de verdade".

Uso:
  python3 tools/world/build_world.py                       # mapa do jogo
  python3 tools/world/build_world.py --repeat 40 \\
      --out /tmp/claude-1000/agents/streaming/huge          # ~20480² tiles
"""
import argparse
import json
import os
import struct
import sys
import time
import zlib

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

FLIP_H, FLIP_V, FLIP_D = 0x80000000, 0x40000000, 0x20000000
GID_MASK = 0x0FFFFFFF

# Mesmas regras que o World.gd aplicava sobre a cena do YATI
HIDDEN_LAYERS = {"Npc Things"}
NO_COLLISION_LAYERS = {"Npc Things", "Ilumination"}
GROUND_LAYER = "Kachelebene 1"
TREE_LAYER = "Tree Layer"
STUMP_TEXTURE = "res://images/tree.png"
STUMP_ATLAS = (4, 0)
TILE = 16
HD = 2                # densidade do atlas do jogo (tools/tiles/hd.py): 32 px de textura por tile


def _load_folds():
    p = os.path.join(ROOT, "images", "hd", "fold.json")
    return json.load(open(p)) if os.path.exists(p) else {}


FOLDS = None


def fold_xy(ts, ax, ay):
    """Atlas de 32 px dobrado por altura (tools/tiles/hd.py): coordenada no atlas do jogo."""
    global FOLDS
    if FOLDS is None:
        FOLDS = _load_folds()
    f = FOLDS.get(os.path.basename(ts.texture))
    if not f:
        return ax, ay
    return ax + f["cols"] * (ay // f["rows"]), ay % f["rows"]


def res_path(tmj_dir, image):
    p = os.path.normpath(os.path.join(tmj_dir, image))
    rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
    return "res://" + rel


def props_of(obj):
    return {p["name"]: p["value"] for p in obj.get("properties", [])}


# ─── Ordem de desenho (y-sort) ────────────────────────────────────────────────
# Cada tile de objeto (árvore, casa, arbusto...) recebe a "linha do chão" do
# objeto inteiro: o pixel mais baixo da parte opaca ligada a ele no atlas.
# Sombras são semitransparentes (alpha < 200) e ficam de fora: tile só de
# sombra vai para baixo de tudo. O jogo desenha na ordem dessa linha, então o
# jogador passa atrás da copa/telhado e na frente do tronco/parede.

SORT_ALPHA = 200
SORT_MAX_OBJECT = 20 * 16     # mancha maior que isso é piso/terreno: vai para baixo
SORT_MIN_OBJECT = 20          # mais baixo que isso (pedrinha, flor, laje) é chão
SORT_UNDER = -100000
# Água nadável: tiles de água/margem de grass.png (tools/tiles/ambient_classes.json),
# menos os laguinhos congelados da neve (colunas >= WATER_MAX_COL), que seguem sólidos.
# Célula de água: bit INFO_WATER no info, não é parede (o jogo limita por profundidade).
# water.bin: distância com sinal até a costa, em tiles (terra +, água -), 1 byte por
# célula do mapa de origem: v = (d - WATER_MIN) * 255 / (WATER_MAX - WATER_MIN).
INFO_WATER = 0x40
WATER_MIN, WATER_MAX = -16.0, 4.0
WATER_MAX_COL = 27
FLAT_TILESETS = {"terrain"}   # tileset de pisos/ruínas          # sombras e tiles sem nada opaco: sempre embaixo


class AtlasSort:
    def __init__(self, png_path, tw, th, margin, spacing):
        from PIL import Image
        im = Image.open(png_path).convert("RGBA")
        self.w, self.h = im.size
        self.tw, self.th, self.margin, self.spacing = tw, th, margin, spacing
        a = im.getchannel("A").tobytes()
        w = self.w
        opaque = bytearray(1 if v >= SORT_ALPHA else 0 for v in a)
        label = [0] * (w * self.h)
        self.comp = [None]          # id -> (min_y, max_y)
        for start in range(w * self.h):
            if not opaque[start] or label[start]:
                continue
            cid = len(self.comp)
            stack = [start]
            label[start] = cid
            lo, hi = start // w, start // w
            while stack:
                i = stack.pop()
                y = i // w
                if y < lo: lo = y
                if y > hi: hi = y
                x = i - y * w
                for j in (i - 1 if x > 0 else -1, i + 1 if x < w - 1 else -1, i - w, i + w):
                    if 0 <= j < w * self.h and opaque[j] and not label[j]:
                        label[j] = cid
                        stack.append(j)
            self.comp.append((lo, hi))
        self.label = label

    def height(self, ax, ay):
        """Altura (px) do maior objeto do atlas que passa por este tile."""
        x0 = self.margin + ax * (self.tw + self.spacing)
        y0 = self.margin + ay * (self.th + self.spacing)
        best = 0
        for y in range(y0, min(y0 + self.th, self.h)):
            row = y * self.w
            for x in range(x0, min(x0 + self.tw, self.w)):
                c = self.label[row + x]
                if c:
                    lo, hi = self.comp[c]
                    best = max(best, hi - lo + 1)
        return best

    def origin(self, ax, ay, rows_below=None):
        """y_sort_origin do tile (relativo ao centro da célula).
        rows_below: quantas linhas do atlas logo abaixo continuam este tile NO MAPA.
        O desenho do atlas pode seguir para baixo (outra variante da mesma casa);
        a linha do chão não pode passar do que de fato foi montado no mapa."""
        x0 = self.margin + ax * (self.tw + self.spacing)
        y0 = self.margin + ay * (self.th + self.spacing)
        limit = None if rows_below is None else y0 + (rows_below + 1) * (self.th + self.spacing) - 1
        base = None
        seen = set()
        for y in range(y0, min(y0 + self.th, self.h)):
            row = y * self.w
            for x in range(x0, min(x0 + self.tw, self.w)):
                c = self.label[row + x]
                if c and c not in seen:
                    seen.add(c)
                    lo, hi = self.comp[c]
                    if hi - lo > SORT_MAX_OBJECT or hi - lo < SORT_MIN_OBJECT:
                        continue      # piso/terreno (mancha enorme) ou decalque baixo: fica embaixo
                    if limit is not None and hi > limit:
                        hi = limit
                    base = hi if base is None else max(base, hi)
        if base is None:
            return SORT_UNDER
        return (base - y0 + 1) - self.th // 2


class Tileset:
    def __init__(self, idx, ts, tmj_dir):
        self.idx = idx
        self.firstgid = ts["firstgid"]
        self.name = ts["name"]
        self.columns = ts["columns"]
        self.tilecount = ts["tilecount"]
        self.texture = res_path(tmj_dir, ts["image"])
        self.tw, self.th = ts["tilewidth"], ts["tileheight"]
        self.margin, self.spacing = ts.get("margin", 0), ts.get("spacing", 0)
        self.props = {}
        self.anims = {}
        for t in ts.get("tiles", []):
            if t.get("properties"):
                self.props[t["id"]] = props_of(t)
            if t.get("animation"):
                self.anims[t["id"]] = t["animation"]

    def atlas(self, local):
        return (local % self.columns, local // self.columns)

    def animation(self, local):
        """Animação linear (como o YATI aceita): quadros seguidos a partir do próprio tile."""
        frames = self.anims.get(local)
        if not frames or frames[0]["tileid"] != local or len(frames) < 2:
            return None
        step = frames[1]["tileid"] - frames[0]["tileid"]
        if step not in (1, self.columns):
            return None
        for a, b in zip(frames, frames[1:]):
            if b["tileid"] - a["tileid"] != step:
                return None
        return {"columns": 0 if step == 1 else 1,
                "durations": [f.get("duration", 1000) / 1000.0 for f in frames]}


class MapSource:
    def __init__(self, path):
        self.path = path
        m = json.load(open(path))
        if m.get("infinite"):
            sys.exit("mapa infinito do Tiled não suportado (exporte como fixo)")
        self.w, self.h = m["width"], m["height"]
        tmj_dir = os.path.dirname(path)
        self.tilesets = [Tileset(i, ts, tmj_dir) for i, ts in enumerate(m["tilesets"])]
        self.tile_layers = [l for l in m["layers"] if l["type"] == "tilelayer"]
        self.object_layers = [l for l in m["layers"] if l["type"] == "objectgroup"]
        self._gid_cache = {}

    def resolve(self, gid):
        """gid sem flags -> (tileset, local)"""
        r = self._gid_cache.get(gid)
        if r is None:
            ts = None
            for t in self.tilesets:
                if t.firstgid <= gid:
                    ts = t
            r = (ts, gid - ts.firstgid)
            self._gid_cache[gid] = r
        return r


def greedy_rects(solid, cs):
    """Mescla células sólidas em retângulos (linha a linha, depois estende para baixo)."""
    used = bytearray(cs * cs)
    rects = []
    for y in range(cs):
        x = 0
        while x < cs:
            i = y * cs + x
            if not solid[i] or used[i]:
                x += 1
                continue
            w = 1
            while x + w < cs and solid[i + w] and not used[i + w]:
                w += 1
            h = 1
            while y + h < cs:
                row = (y + h) * cs + x
                if all(solid[row + k] and not used[row + k] for k in range(w)):
                    h += 1
                else:
                    break
            for yy in range(y, y + h):
                for xx in range(x, x + w):
                    used[yy * cs + xx] = 1
            rects.append((x, y, w, h))
            x += w
    return rects


class Builder:
    def __init__(self, src, cs):
        self.src = src
        self.cs = cs
        self.used = {}          # (ts_idx, ax, ay) -> set(alts)
        self.biomes = []
        self.layer_info = []
        for l in src.tile_layers:
            self.layer_info.append({
                "name": l["name"],
                "offset": [l.get("offsetx", 0), l.get("offsety", 0)],
                "visible": l.get("visible", True) and l["name"] not in HIDDEN_LAYERS,
                "collision": l["name"] not in NO_COLLISION_LAYERS,
                "opacity": l.get("opacity", 1),
                "properties": props_of(l),
            })
        self.ground_idx = next((i for i, l in enumerate(src.tile_layers) if l["name"] == GROUND_LAYER), -1)
        if self.ground_idx < 0:
            sys.exit("camada '%s' não encontrada" % GROUND_LAYER)
        self.tree_idx = next((i for i, l in enumerate(src.tile_layers) if l["name"] == TREE_LAYER), -1)
        self.water_tiles = water_tiles(src)      # (ts_idx, ax, ay) de água nadável
        # árvores antigas saem; a floresta nova (pack) vira objetos (tools/world/forest.py)
        import forest
        print("tiles de árvores antigas removidos:", forest.strip_old_trees(src, TREE_LAYER))
        self.forest, n = forest.plant(src, self, TILE, cs, TREE_LAYER)
        print("árvores novas plantadas:", n)
        # casas antigas saem depois da floresta (as árvores não nascem no terreno delas)
        import houses
        self.houses, self.house_solid, nh, nt = houses.strip_and_place(src, TILE, cs, GROUND_LAYER)
        print("casas novas:", nh, "(tiles antigos removidos: %d)" % nt)
        import props
        self.props, prop_solid, npr, nt = props.strip_and_place(src, TILE, cs, GROUND_LAYER)
        self.house_solid |= prop_solid
        print("props do pack:", npr, "(tiles antigos removidos: %d)" % nt)
        pbytes, _ = path_field(src, self)
        nl = props.place_lamps(src, pbytes, self.ground_idx, TILE, cs, self.props, self.house_solid, self.forest, self.houses)
        print("postes na vila:", nl)
        self.stump_ts = next((t.idx for t in src.tilesets if t.texture == STUMP_TEXTURE), -1)
        # objetos por chunk (posição do objeto no Tiled + deslocamento da camada)
        self.objects = {}
        for ol in src.object_layers:
            ox, oy = ol.get("offsetx", 0), ol.get("offsety", 0)
            for o in ol.get("objects", []):
                x, y = o["x"] + ox, o["y"] + oy
                c = (int(x // (cs * TILE)), int(y // (cs * TILE)))
                rec = {"kind": "object", "layer": ol["name"], "name": o.get("name", ""),
                       "type": o.get("type", o.get("class", "")),
                       "x": round(x - c[0] * cs * TILE, 3), "y": round(y - c[1] * cs * TILE, 3),
                       "w": round(o.get("width", 0), 3), "h": round(o.get("height", 0), 3),
                       "props": props_of(o)}
                if o.get("point"):
                    rec["point"] = True
                self.objects.setdefault(c, []).append(rec)

    def biome_id(self, name):
        if not name:
            return 0
        if name not in self.biomes:
            self.biomes.append(name)
            if len(self.biomes) > 63:
                sys.exit("biomas demais (máx. 63)")
        return self.biomes.index(name) + 1

    def build_chunk(self, cx, cy, pad_ground):
        """Retorna (payload, n_trees, n_farms) do chunk (cx, cy) do mapa de origem."""
        src, cs = self.src, self.cs
        info = bytearray(cs * cs)
        solid = bytearray(cs * cs)
        layer_blobs = []
        trees = []
        for li, layer in enumerate(src.tile_layers):
            data = layer["data"]
            cells = bytearray()
            n = 0
            collide = self.layer_info[li]["collision"]
            for ly in range(cs):
                ty = cy * cs + ly
                for lx in range(cs):
                    tx = cx * cs + lx
                    if tx < src.w and ty < src.h:
                        raw = data[ty * src.w + tx]
                    elif pad_ground and li == self.ground_idx:
                        raw = data[min(ty, src.h - 1) * src.w + min(tx, src.w - 1)]
                    else:
                        continue
                    if not raw:
                        continue
                    gid = raw & GID_MASK
                    ts, local = src.resolve(gid)
                    ax, ay = ts.atlas(local)
                    if li == self.tree_idx and ts.idx == self.stump_ts and (ax, ay) == STUMP_ATLAS:
                        # toco vira árvore cortável (base do tronco no pé do tile)
                        off = self.layer_info[li]["offset"]
                        trees.append({"kind": "tree", "layer": TREE_LAYER, "cell": [lx, ly],
                                      "x": lx * TILE + TILE / 2 + off[0],
                                      "y": ly * TILE + TILE - 1 + off[1]})
                        continue
                    alt = (1 if raw & FLIP_H else 0) | (2 if raw & FLIP_V else 0) | (4 if raw & FLIP_D else 0)
                    self.used.setdefault((ts.idx, ax, ay), set()).add(alt)
                    cells += struct.pack("<hhHHHH", lx, ly, ts.idx, *fold_xy(ts, ax, ay), alt)
                    n += 1
                    props = ts.props.get(local, {})
                    i = ly * cs + lx
                    water = li == self.ground_idx and (ts.idx, ax, ay) in self.water_tiles
                    if li == self.ground_idx:
                        info[i] = self.biome_id(str(props.get("type", "")))
                        if water:
                            info[i] |= INFO_WATER
                    if collide and props.get("collides") is True and not water:
                        solid[i] = 1
            if n:
                layer_blobs.append((li, struct.pack("<H", 0) + bytes(cells)))
        for (tx, ty) in self.house_solid:
            if cx * cs <= tx < cx * cs + cs and cy * cs <= ty < cy * cs + cs:
                solid[(ty - cy * cs) * cs + tx - cx * cs] = 1
        for i in range(cs * cs):
            if solid[i]:
                info[i] |= 0x80
        rects = greedy_rects(solid, cs)
        objs = trees + self.forest.get((cx, cy), []) + self.houses.get((cx, cy), []) + \
            self.props.get((cx, cy), []) + \
            self.objects.get((cx, cy), [])
        if not layer_blobs and not objs:
            return None, 0, 0
        out = bytearray(struct.pack("<BB", 1, len(layer_blobs)))
        for li, blob in layer_blobs:
            out += struct.pack("<BI", li, len(blob)) + blob
        out += info
        out += struct.pack("<H", len(rects))
        for r in rects:
            out += struct.pack("<BBBB", *r)
        js = json.dumps(objs, separators=(",", ":"), ensure_ascii=False).encode() if objs else b""
        out += struct.pack("<I", len(js)) + js
        farms = sum(1 for o in objs if o["kind"] == "object" and o["layer"] == "Trabalho"
                    and o["name"].startswith("farm"))
        return bytes(out), sum(1 for o in objs if o["kind"] == "tree"), farms

    def rows_below(self):
        """(ts, ax, ay) -> quantas linhas abaixo dele o objeto continua NO MAPA: células
        seguidas, logo abaixo, com alguma peça do mesmo tileset (qualquer camada fora o
        chão). Vale o valor mais comum entre os usos do tile (empate: o maior)."""
        src = self.src
        W, H = src.w, src.h
        grids = [l["data"] for li, l in enumerate(src.tile_layers) if li != self.ground_idx]
        has = {}                                   # ts.idx -> bytearray W*H
        cells = []
        for data in grids:
            for i, raw in enumerate(data):
                if raw:
                    ts, local = src.resolve(raw & GID_MASK)
                    has.setdefault(ts.idx, bytearray(W * H))[i] = 1
                    cells.append((i, ts, local))
        down = {}
        for ti, h in has.items():
            d = bytearray(W * H)
            for y in range(H - 2, -1, -1):
                row, nxt = y * W, (y + 1) * W
                for x in range(W):
                    if h[nxt + x]:
                        d[row + x] = min(255, 1 + d[nxt + x])
            down[ti] = d
        votes = {}
        for i, ts, local in cells:
            ax, ay = ts.atlas(local)
            c = votes.setdefault((ts.idx, ax, ay), {})
            v = down[ts.idx][i]
            c[v] = c.get(v, 0) + 1
        return {k: max(c, key=lambda v: (c[v], v)) for k, c in votes.items()}

    def attach_ys(self, ys, small):
        """Peça pequena (cabe num tile: tocha, placa, janela) por cima de outra peça
        na mesma célula, numa camada de baixo (parede): herda a linha do chão dela
        para continuar desenhada por cima (empate no y-sort = ordem das camadas).
        ys/small: (ts, ax, ay) -> ys / bool. Devolve (ts, ax, ay) -> ys mínimo."""
        src = self.src
        grids = [l["data"] for li, l in enumerate(src.tile_layers) if li != self.ground_idx]
        res = {}
        for i in range(src.w * src.h):
            low = None
            for data in grids:
                raw = data[i]
                if not raw:
                    continue
                ts, local = src.resolve(raw & GID_MASK)
                key = (ts.idx,) + tuple(ts.atlas(local))
                y = ys.get(key, SORT_UNDER)
                # decalque baixo (tocha, placa: fica SORT_UNDER) também conta
                if low is not None and small.get(key) and low > y:
                    res[key] = max(res.get(key, low), low)
                if y != SORT_UNDER:
                    low = y if low is None else max(low, y)
        return res

    def tileset_manifest(self):
        below = self.rows_below()
        out = []
        ys, small = {}, {}
        for ts in self.src.tilesets:
            png = os.path.join(ROOT, ts.texture.replace("res://", ""))
            sorter = AtlasSort(png, ts.tw, ts.th, ts.margin, ts.spacing) if os.path.exists(png) else None
            for (ti, ax, ay) in self.used:
                if ti != ts.idx or not sorter:
                    continue
                local = ay * ts.columns + ax
                y = sorter.origin(ax, ay, below.get((ti, ax, ay), 0))
                # pisos e ruínas: o que não colide é chão (a laje do altar não cobre o jogador)
                if ts.name in FLAT_TILESETS and not ts.props.get(local, {}).get("collides"):
                    y = SORT_UNDER
                ys[(ti, ax, ay)] = y
                small[(ti, ax, ay)] = sorter.height(ax, ay) <= ts.th
        bump = self.attach_ys(ys, small)
        print("peças presas (tocha etc.) por cima da parede:", len(bump))
        if os.environ.get("BW_DEBUG"):
            names = {t.idx: t.name for t in self.src.tilesets}
            print(sorted((names[k[0]], k[1], k[2], v) for k, v in bump.items()))
        for ts in self.src.tilesets:
            tiles = []
            for (ti, ax, ay), alts in sorted(self.used.items()):
                if ti != ts.idx:
                    continue
                local = ay * ts.columns + ax
                t = {"a": list(fold_xy(ts, ax, ay)), "alt": sorted(alts)}
                if (ti, ax, ay) in ys:
                    t["ys"] = max(ys[(ti, ax, ay)], bump.get((ti, ax, ay), SORT_UNDER))
                if local in ts.props:
                    t["p"] = ts.props[local]
                anim = ts.animation(local)
                if anim:
                    t["anim"] = anim
                tiles.append(t)
            # o jogo desenha com o atlas de 32 px (tools/tiles/hd.py): mesma grade,
            # tudo em pixels da textura x HD (a linha do chão "ys" também)
            tex = ts.texture
            hd_png = os.path.join(ROOT, "images", "hd", os.path.basename(tex))
            k = HD if os.path.exists(hd_png) else 1
            if k > 1:
                tex = "res://images/hd/" + os.path.basename(tex)
                for t in tiles:
                    if "ys" in t:
                        t["ys"] = t["ys"] * k if t["ys"] != SORT_UNDER else SORT_UNDER
            fd = (FOLDS or {}).get(os.path.basename(ts.texture)) if k > 1 else None
            out.append({"id": ts.idx, "name": ts.name, "texture": tex, "scale": k,
                        "tile_size": [ts.tw * k, ts.th * k], "margin": ts.margin * k,
                        "spacing": ts.spacing * k, "columns": ts.columns, "tiles": tiles,
                        "fold": fd})
        return out


def water_tiles(src):
    path = os.path.join(ROOT, "tools/tiles/ambient_classes.json")
    cls = json.load(open(path))["by_texture"].get("grass.png", {})
    atlas = {tuple(a) for k in ("water", "water_edge") for a in cls.get(k, []) if a[0] < WATER_MAX_COL}
    return {(t.idx, ax, ay) for t in src.tilesets if t.texture.endswith("/grass.png") for ax, ay in atlas}


def water_field(src, builder):
    """Distância com sinal até a costa (tiles; terra +, água -), por célula, com a
    costa na borda entre as células. Chanfro 8-vizinhos + um desfoque 3x3 leve
    (a costa sai arredondada, sem degraus). Devolve bytes (1 por célula)."""
    W, H = src.w, src.h
    ground = src.tile_layers[builder.ground_idx]["data"]
    water = bytearray(W * H)
    for i, raw in enumerate(ground):
        if raw:
            ts, local = src.resolve(raw & GID_MASK)
            ax, ay = ts.atlas(local)
            if (ts.idx, ax, ay) in builder.water_tiles:
                water[i] = 1
    INF = 1e9
    R2 = 2 ** 0.5

    def dist_to(target):
        d = [0.0 if water[i] == target else INF for i in range(W * H)]
        for y in range(H):
            for x in range(W):
                i = y * W + x
                v = d[i]
                if v == 0.0:
                    continue
                if x > 0: v = min(v, d[i - 1] + 1)
                if y > 0:
                    v = min(v, d[i - W] + 1)
                    if x > 0: v = min(v, d[i - W - 1] + R2)
                    if x < W - 1: v = min(v, d[i - W + 1] + R2)
                d[i] = v
        for y in range(H - 1, -1, -1):
            for x in range(W - 1, -1, -1):
                i = y * W + x
                v = d[i]
                if v == 0.0:
                    continue
                if x < W - 1: v = min(v, d[i + 1] + 1)
                if y < H - 1:
                    v = min(v, d[i + W] + 1)
                    if x < W - 1: v = min(v, d[i + W + 1] + R2)
                    if x > 0: v = min(v, d[i + W - 1] + R2)
                d[i] = v
        return d
    to_water = dist_to(1)
    to_land = dist_to(0)
    f = [(to_water[i] - 0.5) if not water[i] else -(to_land[i] - 0.5) for i in range(W * H)]
    f = [max(WATER_MIN, min(WATER_MAX, v)) for v in f]
    g = list(f)
    for y in range(H):
        for x in range(W):
            acc = n = 0
            for yy in range(max(0, y - 1), min(H, y + 2)):
                for xx in range(max(0, x - 1), min(W, x + 2)):
                    k = 2 if (xx == x and yy == y) else 1
                    acc += f[yy * W + xx] * k
                    n += k
            g[y * W + x] = acc / n
    span = WATER_MAX - WATER_MIN
    return bytes(int(round((v - WATER_MIN) * 255 / span)) for v in g), sum(water)


# calçamento: estes tiles do chão viram grama no atlas HD (tools/tiles/hd_art.py)
# e o shader do chão desenha lajes do pack onde path.bin marca caminho
PATH_TILES = {"village_ground.png": None, "magecity.png": (2, 0, 3, 3)}


def path_field(src, builder):
    """1 byte por tile do mapa: 255 = caminho/praça (lajes), 0 = resto."""
    W, H = src.w, src.h
    out = bytearray(W * H)
    data = src.tile_layers[builder.ground_idx]["data"]
    for i, raw in enumerate(data):
        if not raw:
            continue
        ts, local = src.resolve(raw & GID_MASK)
        name = os.path.basename(ts.texture)
        if name not in PATH_TILES:
            continue
        r = PATH_TILES[name]
        ax, ay = ts.atlas(local)
        if r is None or (r[0] <= ax <= r[2] and r[1] <= ay <= r[3]):
            out[i] = 255
    return bytes(out), sum(1 for v in out if v)


def snow_field(src, builder, r=6):
    """Máscara de neve por célula (0..255): fração de chão de neve entre as células de
    terra num raio r (a água também recebe, pelo chão em volta). O shader da costa
    troca areia/barranco/grama por neve/pedra fria onde ela é alta."""
    W, H = src.w, src.h
    ground = src.tile_layers[builder.ground_idx]["data"]
    land = [0] * (W * H)
    snow = [0] * (W * H)
    for i, raw in enumerate(ground):
        if not raw:
            continue
        ts, local = src.resolve(raw & GID_MASK)
        ax, ay = ts.atlas(local)
        if (ts.idx, ax, ay) in builder.water_tiles:
            continue
        land[i] = 1
        if str(ts.props.get(local, {}).get("type", "")) == "snow":
            snow[i] = 1

    def integral(a):
        s = [0] * ((W + 1) * (H + 1))
        for y in range(H):
            row = 0
            for x in range(W):
                row += a[y * W + x]
                s[(y + 1) * (W + 1) + x + 1] = s[y * (W + 1) + x + 1] + row
        return s
    sl, ss = integral(land), integral(snow)

    def box(s, x0, y0, x1, y1):
        return s[y1 * (W + 1) + x1] - s[y0 * (W + 1) + x1] - s[y1 * (W + 1) + x0] + s[y0 * (W + 1) + x0]
    out = bytearray(W * H)
    for y in range(H):
        y0, y1 = max(0, y - r), min(H, y + r + 1)
        for x in range(W):
            x0, x1 = max(0, x - r), min(W, x + r + 1)
            n = box(sl, x0, y0, x1, y1)
            if n:
                out[y * W + x] = round(255 * box(ss, x0, y0, x1, y1) / n)
    return bytes(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--map", default=os.path.join(ROOT, "images/TilesetGrass/map1.tmj"))
    ap.add_argument("--out", default=os.path.join(ROOT, "world_data/map1"))
    ap.add_argument("--chunk", type=int, default=32, help="tiles por lado do chunk (máx. 255)")
    ap.add_argument("--repeat", type=int, default=1, help="repete o mapa N x N (mundo sintético)")
    args = ap.parse_args()
    cs = args.chunk
    assert 4 <= cs <= 255

    t0 = time.time()
    src = MapSource(args.map)
    b = Builder(src, cs)
    pad = args.repeat > 1
    # chunks do mapa de origem
    scx = (src.w + cs - 1) // cs
    scy = (src.h + cs - 1) // cs
    blobs = {}            # (cx, cy) -> bytes comprimidos
    trees = farms = 0
    for cy in range(scy):
        for cx in range(scx):
            payload, nt, nf = b.build_chunk(cx, cy, pad)
            trees += nt
            farms += nf
            if payload is not None:
                blobs[(cx, cy)] = struct.pack("<I", len(payload)) + zlib.compress(payload, 9)

    # Mundo = origem repetida (sem repetição: mapa do tamanho original)
    if pad:
        wcx, wcy = scx * args.repeat, scy * args.repeat
        width, height = wcx * cs, wcy * cs
    else:
        wcx, wcy = scx, scy
        width, height = src.w, src.h

    os.makedirs(args.out, exist_ok=True)
    offsets = {}          # bytes -> (offset, len): deduplicação
    raw_total = 0
    nonempty = 0
    with open(os.path.join(args.out, "chunks.bin"), "wb") as fc, \
         open(os.path.join(args.out, "index.bin"), "wb") as fi:
        fi.write(b"OWIX" + struct.pack("<IIII", 1, wcx, wcy, cs))
        table = bytearray()
        for cy in range(wcy):
            for cx in range(wcx):
                blob = blobs.get((cx % scx, cy % scy))
                if blob is None:
                    table += struct.pack("<II", 0, 0)
                    continue
                nonempty += 1
                raw_total += len(blob)
                ent = offsets.get(blob)
                if ent is None:
                    ent = (fc.tell(), len(blob))
                    fc.write(blob)
                    offsets[blob] = ent
                table += struct.pack("<II", *ent)
        fi.write(table)

    wbytes, nwater = water_field(src, b)
    with open(os.path.join(args.out, "water.bin"), "wb") as fw:
        fw.write(wbytes)
    with open(os.path.join(args.out, "snow.bin"), "wb") as fw:
        fw.write(snow_field(src, b))
    pbytes, npath = path_field(src, b)
    with open(os.path.join(args.out, "path.bin"), "wb") as fw:
        fw.write(pbytes)
    print("células de caminho (lajes do shader):", npath)

    reps = args.repeat * args.repeat
    manifest = {
        "version": 1,
        "source": os.path.relpath(args.map, ROOT).replace(os.sep, "/"),
        "tile_size": TILE,
        "tex_scale": HD,
        "chunk_size": cs,
        "width": width, "height": height,
        "chunks_x": wcx, "chunks_y": wcy,
        "repeat": args.repeat,
        "ground_layer": GROUND_LAYER,
        "layers": b.layer_info,
        "biomes": b.biomes,
        "water": {"file": "water.bin", "width": src.w, "height": src.h,
                  "min": WATER_MIN, "max": WATER_MAX, "info_bit": INFO_WATER,
                  "snow": "snow.bin", "path": "path.bin"},
        "tilesets": b.tileset_manifest(),
        "totals": {"tree": trees * reps, "farm": farms * reps, "chunks": nonempty},
        "bytes": {"stored": sum(l for _, l in offsets.values()), "undeduplicated": raw_total},
    }
    with open(os.path.join(args.out, "world.json"), "w") as f:
        json.dump(manifest, f, ensure_ascii=False, separators=(",", ":"))

    print("mundo %dx%d tiles, chunks %dx%d de %d tiles (%d não vazios, %d distintos)"
          % (width, height, wcx, wcy, cs, nonempty, len(offsets)))
    print("árvores %d, canteiros %d, tiles distintos %d, biomas %s, células de água %d"
          % (trees * reps, farms * reps, len(b.used), b.biomes, nwater))
    print("chunks.bin %.2f MB (sem dedup: %.2f MB), index.bin %.2f MB, %.1fs"
          % (manifest["bytes"]["stored"] / 1e6, raw_total / 1e6, (20 + 8 * wcx * wcy) / 1e6, time.time() - t0))


if __name__ == "__main__":
    main()
