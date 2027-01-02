#!/usr/bin/env python3
"""Confere todos os dados do jogo (data/): um comando, sai com 1 se achar algo.
  python3 tools/check_dados.py                    JSON, ids, referências, campos, vagas, laços, missões, falas (segundos)
  .venv/bin/python tools/check_dados.py --mapa    e o relevo do mapa (check_places: 2 min, muita RAM)
As regras das falas e dos laços moram em check_dialogos.py e as do relevo em world/check_places.py;
aqui elas só são chamadas. O smoke roda este comando. Formato dos dados: data/README.md"""
import collections
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "world")]
PIORES = int(os.environ.get("PIORES", 5))       # quantos exemplos de cada tipo
achados = collections.defaultdict(list)
avisos = collections.defaultdict(list)
# numa fala, isto só quer dizer que ela nunca aparece: vai para quem escreve as falas, não é erro
MORTO = {"campo que ninguém lê", "ação que não existe", "papel que não existe", "campo de tipo errado"}


def acha(tipo, onde, texto=""):
    da_fala = tipo in MORTO and onde.startswith(("data/dialogue/", "bank_"))
    (avisos if da_fala else achados)[tipo].append("%s: %s" % (onde, str(texto)[:150]))


# ─── Leitura ─────────────────────────────────────────────────────────────────

def le(p):
    """JSON com chave repetida ou malformado vira achado, não exceção"""
    def pares(ps):
        for k, n in collections.Counter(k for k, _ in ps).items():
            if n > 1:
                acha("chave repetida no JSON", os.path.relpath(p, ROOT), k)
        return dict(ps)
    try:
        return json.load(open(p, encoding="utf-8"), object_pairs_hook=pares)
    except ValueError as e:
        acha("JSON malformado", os.path.relpath(p, ROOT), e)
        return {}


def fonte(*partes):
    return "\n".join(open(f, encoding="utf-8").read() for p in partes for f in sorted(glob.glob(os.path.join(ROOT, p), recursive=True))
                     if "check_dados" not in f)


ARQ = {os.path.relpath(f, ROOT).replace("\\", "/"): le(f) for f in sorted(glob.glob(ROOT + "/data/**/*.json", recursive=True))}
MUNDO = json.load(open(ROOT + "/world_data/continent/world.json", encoding="utf-8"))
GD = fonte("autoloads/*.gd", "configs/*.gd", "scenes/**/*.gd", "scripts/**/*.gd", "ui/**/*.gd")
FERRAMENTAS = fonte("tools/**/*.py", "tools/**/*.js", "tests/*.gd")
NO_CODIGO = set(re.findall(r'"(\w+)"', GD))          # palavras citadas no código (acontecimentos, ações)


def tabela(arquivo, nome):
    """as chaves de uma const/enum de configs/ (o que está no primeiro nível de recuo)"""
    corpo = re.search(r"(?:const|enum) %s\b[^{\[]*[{\[](.*?)^[}\]]" % nome, fonte(arquivo), re.S | re.M)[1]
    return set(re.findall(r'^\t"?(\w+)"?\s*[:=]', corpo, re.M))


ITENS = tabela("configs/ItemConfig.gd", "ID")
NUM_ITENS = {int(x) for x in re.findall(r"^\t[A-Z_]+\s*=\s*(\d+)", fonte("configs/ItemConfig.gd"), re.M)}
INIMIGOS = {"any"} | set(ARQ["data/world/criaturas.json"]["criaturas"])
LOJAS = tabela("configs/ShopConfig.gd", "SHOPS")
VILAS = MUNDO["villages"]
CASAS = {b["id"]: dict(b, vila=v) for v, d in VILAS.items() for b in d.get("buildings", [])}
POSTOS = {i: dict(p, vila=v) for v, d in VILAS.items() for i, p in d["lugares"].get("postos", {}).items()}
SERVE = {"merchant": ("shop", "market"), "innkeeper": ("inn", "market"), "healer": ("clinic", "market"), "blacksmith": ("forge", "market"), "guard": ("gate",)}
LOCAIS = {"%s.%s" % (v, k) for v, d in VILAS.items() for k in list(d["lugares"]) + ["hall", "farm", "parada"] if k != "postos"} | set(VILAS) | set(CASAS) | set(POSTOS)     # WorldPlaces.gd
PONTOS = {p["id"] for p in MUNDO["points"]}
RACAS = {r["id"] for r in ARQ["data/world/races.json"]["races"]}
ROTINAS = ARQ["data/world/routines.json"]["routines"]
LUGARES = {b["location"] for l in ROTINAS.values() for b in l} | {"hall"}
ACOES = {a["id"] for a in ARQ["data/dialogue/actions.json"].get("actions", [])}
OFICIOS = set(ROTINAS) | {"leader", "seer"}         # estes dois têm rotina no código (NpcRoutine)
_missoes = [q for f, d in ARQ.items() if f.startswith("data/quests/") and "/_" not in f for q in d.get("quests", [d]) if "id" in q]
# as só de teste (tests/missoes/): o cenário e os visitantes de Forte Rubro ainda citam uma delas
_missoes += [q for f in sorted(glob.glob(ROOT + "/tests/missoes/**/*.json", recursive=True)) for d in [le(f)] for q in d.get("quests", [d])]
TIPOS_MISSAO = ARQ["data/ui/diario.json"]["tipos"]
MISSOES = {q["id"]: q for q in _missoes}
_gente = [n for f, d in ARQ.items() if f.startswith("data/npcs/") for n in d.get("npcs", [])]
GENTE = {n.get("id", "?"): n for n in _gente}
LIDERES = {v + "_lider" for v in VILAS}             # nascem no código em vila sem líder escrito
FATOS = [x["id"] for x in ARQ["data/dialogue/facts.json"].get("facts", [])] + [x["id"] for q in _missoes for x in q.get("facts", [])]


def um_de(v, validos, tipo, onde):
    for x in v if isinstance(v, list) else [v]:
        if x not in validos:
            acha(tipo, onde, x)


# ─── Campos: tipo certo e alguém lendo ("_campo" é nota, ninguém precisa ler) ─

NOTA = {"version", "description", "count", "schema"}         # explicam o arquivo; nada depende delas
# campos cujos filhos são ids (npc, missão, vila...) e não nomes de campo
MAPAS = {"nodes", "passos", "actors", "vars", "places", "convos", "quest", "quest_node", "quest_not_node", "quest_actor", "quest_ending", "quest_visited", "quest_obj",
         "quest_not_obj", "quest_var_min", "quest_var_max", "give", "take", "world_flag", "not_world_flag", "flag_dias_min", "not_flag_dias_min", "flag", "not_flag", "relation", "trust",
         "match", "player_has", "knows_event_min", "knows_event_max", "var_min", "var_max", "add_var", "set_var", "set", "add",
         "fatos", "volta", "rede", "lacos", "routines", "biomas", "tipos", "dentro", "simples", "lembrancas", "geral", "notas", "pontes", "convites", "padrao", "pedido", "equip",
         "descoberta", "conhecimento", "conexao", "curiosidade", "donos",
         "quest_vez", "not_quest_vez", "quest_favor", "especies", "nomes", "varia", "pessoas", "criaturas", "limites", "peso", "passo", "pancada",
         "efeitos", "quando", "chaves", "temperamentos", "povos", "tons", "acontecimentos", "lados", "aliases", "marcas"}
TIPOS = {  # nome do campo -> tipos aceitos, em qualquer arquivo
    "id": (str,), "x": (int, float), "y": (int, float), "radius": (int, float), "qty": (int,), "text": (str, list), "label": (str, list), "title": (str,),
    "place": (str,), "from": (int, float, str), "to": (int, float, str), "weight": (int, float), "kind": (str,), "desde": (int,), "mem": (list, str), "mora": (bool,),
    "actions": (list,), "location": (str,), "optional": (bool,), "end": (str, bool), "learn": (str, list), "objectives": (list,), "topics": (list,), "replies": (list,),
    "next": (list,), "nodes": (dict, list), "actors": (dict,), "requires": (dict,), "when": (dict,), "tags": (dict, list), "effects": (dict,)}
NPC = {  # campo do NPC -> (tipos, obrigatório)
    "id": ((str,), 1), "display_name": ((str,), 1), "species": ((str,), 1), "sex": ((str, type(None)), 1), "age": ((int,), 1), "role": ((str,), 1),
    "role_label": ((str,), 1), "village": ((str,), 1), "personality": ((dict,), 1), "values": ((list,), 1), "knowledge": ((list,), 1), "limits": ((list,), 1),
    "seed_phrases": ((list,), 1), "look": ((dict,), 1), "casa": ((str,), 0), "trabalho": ((str,), 0), "mora_com": ((str,), 0),
    "rumor_lines": ((list,), 0), "rumor_fact": ((str,), 0)}


def lido(k):
    k = re.sub(r"^(hour)_(min|max)$", r"\1", k)      # DialogueRules: <valor>_min/_max de um número do contexto
    k = k.removeprefix("not_")                       # DialogueRules: not_<condição> é o contrário dela
    return re.search(r'["\'.]%s\b' % re.escape(k), GD) or re.search(r"\b%s\b" % re.escape(k), FERRAMENTAS)


def campos():
    vistos = {}

    def anda(o, f, mapa):
        if isinstance(o, list):
            for v in o:
                anda(v, f, False)
        elif isinstance(o, dict):
            for k, v in o.items():
                if not mapa and not k.startswith("_") and k not in NOTA:
                    vistos.setdefault((k, f if "bank_" not in f else "data/dialogue/bank_*"), v)
                    if k in TIPOS and type(v) not in TIPOS[k]:
                        acha("campo de tipo errado", "%s %s" % (f, o.get("id", "")), "%s = %s" % (k, v))
                if not k.startswith("_") and k not in ("feitos", "perdas"):          # estes são ids até o fundo
                    ids = k in MAPAS and (k != "quest" or set(v) <= set(MISSOES))      # "quest" também é o efeito {"goto", "set"...}
                    anda(v, f, not mapa and ids)

    for f, d in ARQ.items():
        if not f.startswith("data/npcs/"):
            anda(d, f, f.endswith("ruas.json"))
    for (k, f), v in vistos.items():
        if not lido(k):
            acha("campo que ninguém lê", f, "%s = %s" % (k, json.dumps(v, ensure_ascii=False)))
    for f in ARQ:
        if os.path.basename(f)[:-5] not in GD + FERRAMENTAS and not re.match(r"data/(npcs|quests)/|data/dialogue/bank_", f):
            acha("arquivo que ninguém lê", f)
    for k in set(NPC) - set(re.findall(r'\bd\.(?:get|has)\("(\w+)"', fonte("scripts/npc/NpcDef.gd"))):
        acha("campo que ninguém lê", "NpcDef.from_dict", k)
    for i, n in GENTE.items():
        for k in (k for k in n if not k.startswith("_")):
            if k not in NPC:
                acha("campo que ninguém lê", i, "%s = %s%s" % (k, n[k], " (formato antigo: tools/migra_npcs.py)" if k in ("bonds", "places") else ""))
            elif type(n[k]) not in NPC[k][0]:
                acha("campo de tipo errado", i, "%s = %s" % (k, n[k]))
        for k, (_, precisa) in NPC.items():
            if precisa and k not in n:
                acha("campo que falta", i, k)


# ─── Ids e referências ───────────────────────────────────────────────────────

def ids():
    def unico(tipo, l):
        for i, n in collections.Counter(l).items():
            if n > 1:
                acha("id repetido", tipo, "%s (%d vezes)" % (i, n))
    unico("npc", [n.get("id", "?") for n in _gente])
    unico("fato", FATOS)
    unico("missão", [q["id"] for q in _missoes])
    unico("tópico", [t["id"] for q in _missoes + [ARQ["data/dialogue/topics.json"]] for t in q.get("topics", [])])
    unico("construção", [b["id"] for d in VILAS.values() for b in d.get("buildings", [])])
    unico("posto", [i for d in VILAS.values() for i in d["lugares"].get("postos", {})])
    unico("ponto do mapa", [p["id"] for p in MUNDO["points"]])
    for f, d in ARQ.items():
        if not f.startswith(("data/npcs/", "data/quests/")):
            unico(os.path.basename(f), [x["id"] for v in d.values() if isinstance(v, list) for x in v if isinstance(x, dict) and "id" in x])


def gente():
    for i, n in GENTE.items():
        um_de(n["village"], VILAS, "vila que não existe", i)
        um_de(n["species"], RACAS, "espécie que não existe", i)
        um_de(n["species"], [ARQ["data/world/nascimentos.json"]["lugares"][n["village"]].get("especie", n["species"])], "espécie que não é a da cidade", i)
        um_de(n["role"], OFICIOS, "papel que não existe", i)
        um_de(n["sex"], ("m", "f", None), "sexo que não existe", i)
        um_de(list(n["look"].get("equip", {}).values()), NUM_ITENS, "item que não existe", i)
        um_de(n["look"]["body"], ("dude", "anao", "mage", "fairy", "dragon"), "corpo que não existe", i)
        for k, validos, tipo in (("mora_com", GENTE, "NPC que não existe"), ("rumor_fact", FATOS, "fato que não existe")):
            if k in n:
                um_de(n[k], validos, tipo, i)
        for k, v in n["personality"].items():
            if not 0 <= v <= 1:
                acha("campo de tipo errado", i, "%s = %s (de 0 a 1)" % (k, v))
        if not 5 <= n["age"] <= 400:
            acha("idade impossível", i, n["age"])
        for k, daqui in (("casa", CASAS), ("trabalho", {**CASAS, **POSTOS})):
            if k in n and daqui.get(n[k], {}).get("vila") != n["village"]:
                acha("lugar que não existe", i, "%s = %s em %s" % (k, n[k], n["village"]))
        t = {**CASAS, **POSTOS}.get(n.get("trabalho"), {})
        if t and (t["loc"] if "loc" in t else t["use"]) not in SERVE.get(n["role"], ()):
            acha("trabalho que não é do ofício", i, "%s em %s" % (n["role"], n["trabalho"]))


def casas():
    """vaga para todo mundo, e a família inteira cabe na mesma casa"""
    povo = collections.Counter(n["village"] for n in GENTE.values())
    vagas, maior = collections.Counter(), {}
    for b in CASAS.values():
        if b["use"] in ("house", "farmhouse"):
            vagas[b["vila"]] += b["cap"]
            maior[b["vila"]] = max(maior.get(b["vila"], 0), b["cap"])
    for v, n in povo.items():
        if v in VILAS and n > vagas[v]:
            acha("morador sem casa", v, "%d moradores para %d vagas" % (n, vagas[v]))
    for c, n in collections.Counter(n["casa"] for n in GENTE.values() if "casa" in n).items():
        if n > CASAS.get(c, {}).get("cap", n):
            acha("casa sem vaga", c, "%d moradores para %d vagas" % (n, CASAS[c]["cap"]))
    for i, n in collections.Counter(n["mora_com"] for n in GENTE.values() if "mora_com" in n).items():
        if i in GENTE and n + 1 > maior.get(GENTE[i]["village"], n + 1):
            acha("casa sem vaga", i, "família de %d" % (n + 1))


# ─── Condições e efeitos (falas e missões) ───────────────────────────────────

_regras = fonte("scenes/world/NpcManager.gd", "scenes/world/QuestSystem.gd", "scripts/npc/Dialogue*.gd", "scripts/npc/Relacoes.gd", "scripts/world/Calendario.gd", "scripts/quest/QuestRules.gd")
COND = set(re.findall(r'"(\w+)":|\bctx\["(\w+)"\] =|\b(?:ctx|env)\.(\w+) =', _regras))
COND = {k for tres in COND for k in tres if k} | {k for l in re.findall(r'^\t+((?:"\w+",? ?)+):', _regras, re.M) for k in re.findall(r"\w+", l)}
FLUXO = ARQ["data/world/descobertas.json"]
POVOS = set(ARQ["data/world/relacoes.json"]["povos"])
VALE = {"do_povo": (POVOS, "povo"), "ouve": (POVOS, "povo"), "role": (OFICIOS, "papel"), "species": (RACAS, "espécie"), "village": (VILAS, "vila"), "npc_id": (set(GENTE) | LIDERES, "NPC"),
        "knows": (FATOS, "fato"), "location": (LUGARES | {"quest", "away"}, "lugar"),
        "intriga": (FLUXO["curiosidade"], "curiosidade"),
        "descobriu": (FLUXO["descoberta"], "descoberta"), "entende": (FLUXO["conhecimento"], "conhecimento"), "ligou": (FLUXO["conexao"], "conexão")}
SO_MISSAO = {"quest", "quest_node", "quest_not_node", "quest_ending", "quest_visited", "quest_not_visited", "quest_obj", "quest_not_obj", "quest_actor", "quest_node_hours_min", "quest_node_hours_max"}


def item(v, onde):
    v, _, var = str(v).partition(":")        # "LEATHER:perfeita": item e variação
    if var and var not in {t["id"] for t in ARQ["data/world/variacoes.json"]["tipos"]}:
        acha("variação que não existe", onde, var)
    if v.upper() not in ITENS and not (v.isdigit() and int(v) in NUM_ITENS):
        acha("item que não existe", onde, v)


def condicoes():
    def cond(c, onde):
        for k, v in c.items():
            vale = k.removeprefix("not_")          # not_<condição>: o contrário dela
            if k not in COND and vale not in COND and not (k in ("hour_min", "hour_max") and "hour" in COND):
                acha("condição que não existe", onde, "%s = %s" % (k, v))
            elif vale in VALE:
                um_de([x for x in (v if isinstance(v, list) else [v]) if not str(x).startswith("$")], VALE[vale][0], "%s que não existe" % VALE[vale][1], onde + " " + k)
            elif k in SO_MISSAO and isinstance(v, dict):
                um_de(list(v), MISSOES, "missão que não existe", onde + " " + k)
                for q, x in v.items():
                    if q in MISSOES and k in ("quest_node", "quest_not_node", "quest_ending", "quest_visited", "quest_not_visited"):
                        um_de(x, MISSOES[q]["nodes"], "nó que não existe", "%s %s %s" % (onde, k, q))
                    if q in MISSOES and k == "quest_actor":
                        um_de(x, MISSOES[q]["actors"], "ator que não existe", "%s %s" % (onde, q))
            elif k == "player_has":
                for x in v:
                    item(x, onde)

    def anda(o, onde):
        if isinstance(o, list):
            for v in o:
                anda(v, onde)
        elif isinstance(o, dict):
            aqui = "%s %s" % (onde.split(" ")[0], o["id"]) if isinstance(o.get("id"), str) else onde
            for k, v in o.items():
                if k in ("when", "requires", "conditions", "fica") and isinstance(v, dict) or k == "tags" and isinstance(v, dict) and "bank_" in onde:
                    cond(v, aqui)
                elif k == "actions" and isinstance(v, list) and "actions.json" not in onde:
                    um_de([x for x in v if x not in ACOES], NO_CODIGO, "ação que não existe", aqui)
                elif k == "learn":
                    um_de(v, FATOS, "fato que não existe", aqui)
                elif k == "at":
                    um_de(v, LOCAIS | PONTOS, "lugar que não existe", aqui)
                elif k == "x" and "bid" not in o and missao:
                    acha("coordenada solta", aqui, 'x = %s (use "at": lugar, "off": [dx, dy])' % v)
                elif k == "item" and not isinstance(v, (dict, list)):
                    item(v, aqui)
                elif not k.startswith("_"):
                    anda(v, aqui)

    for f, d in ARQ.items():
        missao = f.startswith("data/quests/")
        if missao or f.startswith(("data/dialogue/", "data/world/")):
            anda(d, os.path.basename(f))


# ─── Missões: a árvore fecha ─────────────────────────────────────────────────

OBJETIVOS = set(re.findall(r'"(\w+)":', re.search(r"const LOG_TYPES := \{(.*?)\}", GD, re.S)[1])) \
    | {"collect", "talk", "reach", "know", "flag", "var", "kill", "wait", "cond", "manual", "boss", "enter", "event"}


def variacoes():
    """data/world/variacoes.json: item que não existe, nome repetido e tipo desconhecido"""
    onde = "data/world/variacoes.json"
    d = ARQ[onde]
    tipos = [t["id"] for t in d["tipos"]]
    itens = set(re.findall(r"^\t(\w+)\s*=\s*\d+", fonte("configs/ItemConfig.gd"), re.M))
    nomes = collections.Counter(re.findall(r'^\tID\.\w+:\s*\{"name": "([^"]+)"', fonte("configs/ItemConfig.gd"), re.M))
    for familia, por_tipo in d["familias"].items():
        if familia not in itens:
            acha("item que não existe", onde, familia)
        for t, nome in por_tipo.items():
            nomes[nome] += 1
            if t not in tipos:
                acha("tipo de variação desconhecido", onde, "%s: %s" % (familia, t))
    for nome, n in nomes.items():
        if n > 1:
            acha("nome de item repetido", onde, nome)
    for banca, regra in d["bancas"].items():
        for p in regra.get("conhece", []) + regra.get("procura", []):
            item_de, _, t = p.rpartition(":")
            if t not in tipos:
                acha("tipo de variação desconhecido", onde, "%s: %s" % (banca, p))
            if item_de and item_de not in itens:
                acha("item que não existe", onde, "%s: %s" % (banca, p))


def missoes():
    for qid, q in MISSOES.items():
        nos, atores = q["nodes"], q.get("actors", {})
        if q.get("tipo") not in TIPOS_MISSAO:
            acha("missão sem tipo ou de tipo desconhecido", qid, str(q.get("tipo")))
        for i, n in nos.items():
            if "espera" in n and not {"ate", "dica"} <= set(n["espera"]):
                acha("espera sem \"ate\" ou sem \"dica\"", "%s.%s" % (qid, i), str(n["espera"]))
        lugares = {p for n in [q] + list(nos.values()) for p in n.get("places", {})}
        topicos = {t["id"] for t in q.get("topics", []) + ARQ["data/dialogue/topics.json"]["topics"]}

        def no(v, onde):
            if v and v not in nos:
                acha("nó que não existe", "%s.%s" % (qid, onde), v)

        def lugar(o, onde):
            if "place" in o and o["place"] not in lugares and not (o.get("type") == "enter" and (o["place"] in VILAS or o["place"] in PONTOS)):
                acha("lugar que não existe", "%s.%s" % (qid, onde), o["place"])

        def efeito(fx, onde):
            for e in fx if isinstance(fx, list) else [fx]:
                if not isinstance(e, dict) or e.get("id", qid) != qid:
                    continue
                for k in ("goto", "start"):
                    if isinstance(e.get(k), str):
                        no(e[k], onde)
                for s in e.get("spawn_enemy", []):
                    um_de(s.get("enemy", "ogre"), INIMIGOS, "inimigo que não existe", "%s.%s" % (qid, onde))
                for s in e.get("spawn", []) + e.get("spawn_enemy", []) + e.get("interact", []):
                    lugar(s, onde)
                for k in ("take", "give"):
                    for i in e[k] if isinstance(e.get(k), dict) else []:
                        item(i, "%s.%s" % (qid, onde))
                for k in ("relation", "trust"):
                    um_de(list(e[k]) if isinstance(e.get(k), dict) else [], set(atores) | set(GENTE), "ator que não existe", "%s.%s" % (qid, onde))

        def topico(t):
            for r in t.get("replies", []):
                if isinstance(r.get("effects"), dict):
                    efeito(r["effects"].get("quest", {}), t.get("id", "~"))
                for nx in r.get("next", []):
                    if isinstance(nx, dict):
                        topico(nx)

        visitas = {v.get("id") for v in ARQ["data/world/events.json"].get("visitantes", [])}     # chegam com a missão
        for a, m in atores.items():
            for k, validos, tipo in (("npc", set(GENTE) | LIDERES | visitas, "NPC"), ("role", OFICIOS, "papel"), ("village", VILAS, "vila"), ("species", RACAS, "espécie")):
                if k in m:
                    um_de(m[k], validos, tipo + " que não existe", "%s ator %s" % (qid, a))
        for nid in q.get("passos", {}).values():
            no(nid, "passos")
        no(q.get("start_node"), "start_node")
        no(q.get("fail_node"), "fail_node")
        for nid, n in nos.items():
            for b in n.get("next", []) + n.get("watch", []):
                no(b.get("to"), nid)
            for k in ("on_enter", "on_complete", "rewards"):
                efeito(n.get(k, {}), "%s.%s" % (nid, k))
            for o in n.get("objectives", []):
                onde, t = "%s.%s" % (qid, nid), o.get("type")
                um_de(t, OBJETIVOS, "objetivo que não existe", onde)
                if t == "collect" and "item" not in o:
                    acha("campo que falta", onde, "collect sem item")
                if t in ("kill", "boss"):
                    um_de(o.get("enemy", "any"), INIMIGOS, "inimigo que não existe", onde)
                if t == "event":
                    um_de(o.get("event"), NO_CODIGO, "acontecimento que não existe", onde)
                if "actor" in o or t == "talk":
                    um_de(o.get("actor"), atores, "ator que não existe", onde)
                if "topic" in o:
                    um_de(o["topic"], topicos, "tópico que não existe", onde)
                lugar(o, nid)
                lugar(o.get("where", {}), nid)
        for t in q.get("triggers", []):
            no(t.get("node"), "gatilho")
            if "reach" in t and "at" not in t["reach"]:
                acha("lugar que não existe", qid + " gatilho", t["reach"])
        for e in q.get("schedules", []) + q.get("notices", []):
            lugar(e, "agenda")
            if "actor" in e:
                um_de(e["actor"], atores, "ator que não existe", qid + " agenda")
        for t in q.get("topics", []):
            topico(t)
        # quem conta um fato que também corre de boca em boca tem de ter resposta para quem já ouviu
        boatos = {x["id"] for x in ARQ["data/dialogue/assuntos.json"]["assuntos"] if "boato" in x}
        abertos = [t for t in q.get("topics", []) if not t.get("follow_only")]
        quem = lambda t: [t.get("requires", {}).get(k) for k in ("npc_id", "quest_actor", "quest", "quest_node")]
        for t in abertos:
            for f in boatos & set(t.get("requires", {}).get("not_knows", [])):
                if not any(quem(u) == quem(t) and f in u["requires"].get("knows", []) for u in abertos):
                    acha("conversa some para quem já ouviu o boato", "%s.%s" % (qid, t["id"]), f)


# ─── Mundo: rotinas, boatos, acontecimentos, guia ────────────────────────────

def mundo():
    for papel, blocos in ROTINAS.items():
        horas = sum((b["to"] - b["from"]) % 24 or 24 for b in blocos)
        if abs(horas - 24) > 0.01:
            acha("rotina que não fecha 24 h", papel, "%.1f h" % horas)
    um_de([x["shop"] for x in list(CASAS.values()) + list(POSTOS.values()) if x.get("shop")], LOJAS, "loja que não existe", "world.json")
    boatos = ARQ["data/world/boatos.json"]
    um_de([k.split(":")[0] for k in boatos["fatos"]], NO_CODIGO, "acontecimento que não existe", "boatos")
    lacos, tipos = ARQ["data/world/lacos.json"], set(ARQ["data/dialogue/lacos.json"]["tipos"]) | {"padrao"}
    um_de(list(boatos["rede"]["lacos"]), tipos, "laço que não existe", "boatos rede")
    for l in lacos["lacos"]:
        um_de(l["kind"], tipos | set(lacos["simples"]), "laço que não existe", "%s + %s" % (l["a"], l["b"]))
    eventos = ARQ["data/world/events.json"]
    for e in eventos["events"]:
        um_de(e.get("biomes", []), MUNDO["biomes"], "bioma que não existe", "events " + e["id"])
        um_de(e.get("roles", []), OFICIOS, "papel que não existe", "events " + e["id"])
    um_de(eventos["offline_sim"]["protected_roles"], OFICIOS, "papel que não existe", "events offline_sim")
    um_de(list(ARQ["data/world/guia.json"]["dentro"]), PONTOS | set(CASAS), "lugar que não existe", "guia")


def povos():
    """quem trata quem de que jeito: tools/relacoes.py"""
    import relacoes
    cidades = {v: l.get("especie") for v, l in ARQ["data/world/nascimentos.json"]["lugares"].items()}
    for x in relacoes.confere(ARQ["data/world/relacoes.json"], RACAS, cidades, OFICIOS, NUM_ITENS):
        acha(*x)
    for x in relacoes.confere_reacoes(ARQ["data/world/relacoes.json"], NO_CODIGO, NUM_ITENS):
        acha(*x)
    for x in relacoes.confere_falas(ARQ["data/world/relacoes.json"], ARQ["data/dialogue/especies.json"], VILAS):
        acha(*x)


def falas():
    import check_dialogos          # referência, variável, hora, gênero, laços (idade, família, lembrança)
    check_dialogos.dados()
    for tipo, l in check_dialogos.achados.items():
        achados["falas: " + tipo] += l


def cores():
    """Aparencia.gd troca cor por cor: cada uma tem de existir nas folhas da espécie, ser de um
    traço só e não aparecer em arma nem armadura (senão a peça muda de cor com o dono)."""
    import numpy as np
    from PIL import Image

    lidas = {}                         # a mesma folha entra em muitas espécies: lê uma vez

    def paleta(padrao):
        out = set()
        for p in glob.glob("images/sprites/" + padrao):
            if p not in lidas:
                a = np.asarray(Image.open(p).convert("RGBA")).astype(np.uint32)
                lidas[p] = {"%06x" % c for c in np.unique((a[..., 0] << 16 | a[..., 1] << 8 | a[..., 2])[a[..., 3] > 0])}
            out |= lidas[p]
        return out

    dados = ARQ["data/world/especies.json"]
    for quem, regras in {**dados["especies"], **dados["criaturas"]}.items():
        folhas = paleta(quem + ".png") | paleta(quem + "_*.png")
        if not folhas:
            continue                   # espécie que ainda não tem folha
        folhas |= paleta("equip/hair_%s*.png" % quem)
        do_corpo = {p for t, x in regras["varia"].items() if "peca" in x for p in glob.glob("images/sprites/equip/%s_%s*.png" % (t, quem))}      # chifre, asa...
        folhas = folhas.union(*(paleta(os.path.relpath(p, "images/sprites")) for p in do_corpo))
        for t, x in regras["varia"].items():
            for o in x["opcoes"] if "peca" in x else []:
                if not any("_%s." % o[0] in p for p in do_corpo):
                    acha("peça sem folha", "especies " + quem, "%s %s" % (t, o[0]))
            if "corpo" in x:           # a opção é o corpo inteiro: a 1ª é a folha comum
                for o in x["opcoes"][1:]:
                    for corpo in [quem] + [quem + "_f"] * regras.get("corpo_f", False):
                        if not os.path.exists("images/sprites/%s_%s.png" % (corpo, o[0])):
                            acha("corpo sem folha", "especies " + quem, "%s_%s" % (corpo, o[0]))
            for i, o in x.get("pessoas", {}).items():
                um_de(i, GENTE, "NPC que não existe", "especies %s %s" % (quem, t))
                um_de(o, [p[0] for p in x["opcoes"]], "opção que não existe", "especies %s %s" % (quem, t))
        pecas = set().union(*(paleta(os.path.relpath(p, "images/sprites")) for p in glob.glob("images/sprites/equip/*_%s*.png" % quem) if "hair_" not in p and p not in do_corpo))
        trocadas = [c for t in regras["varia"].values() for rampa in t.get("de", []) for c in rampa]
        for c, n in collections.Counter(trocadas).items():
            for ruim, tipo in ((c not in folhas, "cor que não está na folha"), (n > 1, "cor de dois traços"), (c in pecas, "cor que também é de arma ou armadura")):
                if ruim:
                    acha(tipo, "especies " + quem, c)
    for i, n in GENTE.items():
        varia = dados["especies"][n["look"]["body"]]["varia"]
        for t in varia:
            if t in n["look"]:
                um_de(n["look"][t], [o[0] for o in varia[t].get("opcoes", dados["tons"])], "cor que esse corpo não tem", i)


def drops():
    d = ARQ["data/world/drops.json"]
    desenhos = {}
    for i, o in d["donos"].items():
        for x in o.get("desenhos", [i]):
            if x in desenhos:
                acha("desenho com dois donos", "drops", x)
            desenhos[x] = o
        for l in o["cai"]:
            item(l[0], "drops " + i)
            if not (0 < l[1] <= 100 and 0 < l[2] <= l[3]):
                acha("chance ou quantidade torta", "drops " + i, l)
    for x in d["queimado_some"]:
        item(x, "drops queimado_some")
    folhas = {s for t, c in ARQ["data/world/criaturas.json"]["criaturas"].items() for s in c.get("sprites", [t])}
    arvores = {v["id"] for v in json.load(open(ROOT + "/images/pack/trees.json", encoding="utf-8"))["variants"]}
    jogo = folhas | arvores | OFICIOS
    for x in sorted(jogo - set(desenhos) - {"leader"} | {"leader"} - set(desenhos)):
        acha("dono sem linha em drops.json", "drops", x)
    for x, o in desenhos.items():
        if (x in jogo) == bool(o.get("falta")):
            acha("dono que não existe" if x not in jogo else "dono marcado como falta já está no jogo", "drops", x)


def chao():
    """todo item caído e todo ponto de missão com "icon" tem peça de chão (tools/world/objetos_chao.py)"""
    def tem(*p):
        return os.path.exists(os.path.join(ROOT, "images/world/chao", *p))
    src = fonte("configs/ItemConfig.gd")
    icones = [os.path.basename(p) for p in re.findall(r'"icon": "res://([^"]+)"', src)] + [a + ".png" for a in re.findall(r'"art": "(\w+)"', src)]
    for n in sorted(set(icones)):
        if not tem("itens", n):
            acha("item sem peça de chão", "ItemConfig", n)
    def anda(o, onde):
        if isinstance(o, dict):
            n = o.get("icon")
            if n and not tem(n + ".png") and not tem("itens", n + ".png"):
                acha("ponto de missão sem peça de chão", onde, n)
        for v in (o.values() if isinstance(o, dict) else o if isinstance(o, list) else []):
            anda(v, onde)
    for i, q in MISSOES.items():
        anda(q, i)


def mapa():
    if "--mapa" in sys.argv:
        import check_places
        check_places.main()


def main():
    for parte in (ids, campos, gente, casas, condicoes, variacoes, missoes, mundo, povos, cores, falas, drops, chao, mapa):
        try:
            parte()
        except (KeyError, TypeError, ValueError, AttributeError) as e:      # o dado está tão errado que a conferência não anda
            acha("não deu para conferir", parte.__name__, repr(e))
    for titulo, grupo in (("", achados), ("para quem escreve as falas (nunca aparecem, não contam como erro):", avisos)):
        if titulo and grupo:
            print(titulo)
        for tipo, l in sorted(grupo.items(), key=lambda x: -len(x[1])):
            print("%5d  %s" % (len(l), tipo))
            for x in l[:PIORES]:
                print("         " + x)
    print("%d NPCs, %d missões, %d fatos, %d vilas, %d construções" % (len(GENTE), len(MISSOES), len(FATOS), len(VILAS), len(CASAS)))
    total = sum(map(len, achados.values()))
    print("%5d  TOTAL" % total)
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()
