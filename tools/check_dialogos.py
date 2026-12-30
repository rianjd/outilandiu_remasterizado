#!/usr/bin/env python3
"""Aponta defeitos das conversas.
  python3 tools/check_dialogos.py                    dados: referência, variável, nome, hora, gênero
  python3 tools/check_dialogos.py jogo.jsonl [...]   conversas jogadas por tests/Conversas.tscn
Imprime só o total por tipo e dois exemplos de cada. Sai com 1 se os dados tiverem defeito."""
import collections
import glob
import json
import os
import functools
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DLG = os.path.join(ROOT, "data", "dialogue")


def le(p):
    return json.load(open(p, encoding="utf-8"))


GENTE = {n["id"]: n for f in glob.glob(os.path.join(ROOT, "data/npcs/*.json")) for n in le(f).get("npcs", [])}
VILA = collections.defaultdict(list)
for _n in GENTE.values():
    VILA[_n["village"]].append(_n)
VARS = {"{o}", "{player}", "{name}", "{role_label}", "{item}", "{qty}", "{village}", "{pedido}", "{healer_name}", "{bond_name}", "{bond_kind}",
        "{about_name}", "{about_role}", "{mem_enemy}", "{mem_place}", "{mem_when}", "{mem_name}", "{mem_said}", "{mem_item}", "{other}", "{me}",
        # laços: data/dialogue/lacos.json
        "{outro}", "{Outro}", "{do_outro}", "{ao_outro}", "{teu}", "{Teu}", "{ele}", "{Ele}", "{dele}", "{x}", "{anos}", "{nome}", "{oficio}", "{lugar}", "{assunto}",
        # povos: conversa.json
        "{povo}", "{preco}", "{Os_povos}", "{os_povos}", "{dos_povos}"}
HORA = {r"\bbom dia\b(?!\?| é| a )": {"dawn", "day"}, r"\bboa noite\b": {"night"}, r"\bboa tarde\b": {"dusk", "day"}}
# palavra que muda com o sexo de quem fala
# adjetivo de quem fala; depois destas palavras é de outra pessoa, e com "?" é do jogador
LIVRES = ["cumprimento", "tempo", "lugar", "pergunta_quer"]     # depois destas o jogador puxa o que quiser
MASC = r"(?<!um )(?<!tivesse )(?<!portão )(?<!anda )(?<!está )(?<!ficou )(?<!estar )(?<!não andava )\b(obrigado|cansado|preocupado|acordado|sozinho|satisfeito|curioso|acabado|machucado|congelado)\b(?!\?)"
LARGOU = {t for v in le(DLG + "/conversa.json")["largou"] for t in v["text"]}
achados = collections.defaultdict(list)


def acha(tipo, onde, texto):
    achados[tipo].append("%s: %s" % (onde, texto[:150]))


@functools.lru_cache(maxsize=None)      # o cache do re guarda só 512 padrões: um por nome estourava
def _cita_re(nome):
    return re.compile(r"(?<![^\W\d_])%s(?![^\W\d_])(?! d[oa] [A-ZÀ-Ú])" % re.escape(nome))


def cita(texto, nome):
    return _cita_re(nome).search(texto)


# ─── Dados ───────────────────────────────────────────────────────────────────

def textos(o, campo="", cond=()):
    """Todo texto falado, com o campo e as condições que valem para ele."""
    if isinstance(o, dict):
        c = cond + tuple(o[k] for k in ("when", "tags", "conditions", "requires", "requer", "fonte", "quem") if isinstance(o.get(k), dict))
        for k, v in o.items():
            if k not in ("when", "tags", "conditions", "requires", "_nota", "id", "effects", "fx"):
                yield from textos(v, k, c)
    elif isinstance(o, list):
        for v in o:
            yield from textos(v, campo, cond)
    elif isinstance(o, str) and campo in ("text", "r", "fala", "label", "say", "puxa", "abre", "pergunta", "depois", "cobra", "obrigado", "desiste", "pontes"):
        yield o, campo, cond


HIST = le(DLG + "/historias.json")["historias"]


def lacos():
    """Todo laço liga gente que existe, com idade possível e lembranças que os dois sabem contar"""
    textos_l = le(DLG + "/lacos.json")
    d = le(ROOT + "/data/world/lacos.json")
    gente = {n["id"]: n for l in VILA.values() for n in l}
    vistos, sangue = set(), collections.Counter()
    for l in d["lacos"]:
        a, b, onde = gente.get(l["a"]), gente.get(l["b"]), "%s + %s" % (l["a"], l["b"])
        if not a or not b or a is b:
            acha("laço com quem não existe", onde, l["kind"])
            continue
        par = frozenset((l["a"], l["b"]))
        if par in vistos:
            acha("dois laços entre as mesmas pessoas", onde, l["kind"])
        vistos.add(par)
        if l["kind"] in d["simples"]:                      # só o nome: não tem texto nem lembrança
            continue
        novo, dif = min(a["age"], b["age"]), a["age"] - b["age"]
        if l["kind"] in ("casal", "ex") and (novo < 20 or novo - l["desde"] < 18):
            acha("idade impossível", onde, "%s, %d e %d anos, há %d" % (l["kind"], a["age"], b["age"], l["desde"]))
        if l["kind"] in ("filho", "irmão") and a["village"] != b["village"] and a["species"] != b["species"] or l["kind"] == "filho" and dif < 18 or l["kind"] == "irmão" and (abs(dif) > 20 or a["species"] != b["species"]):
            acha("família impossível", onde, "%s, %d e %d anos" % (l["kind"], a["age"], b["age"]))
        if l["desde"] > novo:
            acha("idade impossível", onde, "se conhecem há mais tempo do que viveram")
        for k, quem in ((l["kind"], a), (textos_l["tipos"].get(l["kind"], {}).get("volta"), b)):
            if k not in textos_l["tipos"] or "tempo" not in textos_l["tipos"][k] or k not in textos_l["perdas"]:
                acha("laço sem texto", onde, str(k))
        for m in l["mem"]:
            x = next((x for x in textos_l["lembrancas"][l["kind"]] if x["id"] == m), {})
            if not (x.get("a") and x.get("b") and x.get("nome")):
                acha("lembrança que não existe", onde, m)
        sangue.update({(l["a"], l["kind"]), (l["b"], l["kind"])} if l["kind"] == "casal" else [])
    for (i, _), n in sangue.items():
        if n > 1:
            acha("casado com duas pessoas", i, "")
    casados = {i for i, _ in sangue}
    for i in d["viuvos"]:
        if i in casados or i not in gente:
            acha("viúvo que tem par ou não existe", i, "")


def fluxo():
    """O que a conversa sobre o Fluxo cita existe, e tudo o que se pode descobrir tem de onde vir"""
    f, d = le(DLG + "/fluxo.json"), le(ROOT + "/data/world/descobertas.json")
    fatos = {x["id"] for x in le(DLG + "/facts.json")["facts"]}
    visoes, povos = [v["id"] for v in f["visoes"]], list(f["povos"])
    existe = {"descobriu": d["descoberta"], "entende": d["conhecimento"], "ligou": d["conexao"], "liga": d["conexao"], "fluxo": [p["id"] for p in d["progresso"]],
              "visao": visoes, "povo": povos, "versoes": povos, "learn": fatos, "knows": fatos, "village": VILA, "vale_por": ["f:%s:0" % a["id"] for a in f["assuntos"]]}
    dados_por = collections.defaultdict(set)

    def anda(o, onde):
        if isinstance(o, dict):
            for k, v in o.items():
                chave = k.removeprefix("not_")
                if chave in existe and onde:
                    for x in v if isinstance(v, list) else [v]:
                        if x not in existe[chave]:
                            acha("Fluxo: cita o que não existe", onde, "%s: %s" % (k, x))
                        dados_por[k].add(x)
                if k == "versao":
                    dados_por["entende"].add(v[0])
                anda(v, onde)
        elif isinstance(o, list):
            for v in o:
                anda(v, onde)
    for parte in ("assuntos", "lendas"):
        for x in f[parte]:
            anda(x, x["id"])
    anda(f["estranha"], "estranha")
    for t, _, _ in textos(f):
        for n in GENTE.values():
            if cita(t, n["display_name"]):
                acha("Fluxo: nome de gente", n["display_name"], t)
    efeitos = json.dumps([f["assuntos"], f["lendas"]])
    for k in d["conhecimento"]:
        if '"entende": "%s"' % k not in efeitos and '"versao": ["%s"' % k not in efeitos:
            acha("Fluxo: ninguém ensina", k, "")
    for k, c in d["conexao"].items():
        if '"liga": "%s"' % k not in efeitos:
            acha("Fluxo: ninguém confirma a ligação", k, "")
        base = next((a["base"] for a in f["assuntos"] if a["id"] == "liga_" + k), {})
        if base.get("descobriu") != c["de"] or len({d["descoberta"][x]["lugar"] for x in c["de"]}) < 2:
            acha("Fluxo: a pergunta não bate com a ligação", k, "")
    for k, x in d["descoberta"].items():
        if x.get("lugar", "brasa") not in VILA or any(v not in fatos for v in x["vem"].get("knows", [])):
            acha("Fluxo: descoberta sem origem", k, "")
    geral = next(a for a in f["assuntos"] if a["id"] == "fluxo")["camadas"][0]["r"]
    for v in visoes:
        if not any(set(r["when"]) == {"visao"} and v in r["when"]["visao"] for r in geral):
            acha("Fluxo: quem ouve não tem resposta", v, "")


def chave_repetida():
    """Junção de versões às vezes deixa o mesmo campo duas vezes: só o último vale, sem aviso"""
    for raiz, _, arqs in os.walk(ROOT + "/data"):
        for n in arqs:
            if n.endswith(".json"):
                def par(l, onde=os.path.relpath(os.path.join(raiz, n), ROOT)):
                    for k in {k for k, _ in l if [x for x, _ in l].count(k) > 1}:
                        acha("campo repetido no mesmo lugar", onde, "%s (%s)" % (k, dict(l).get("id", dict(l).get("title", ""))))
                    return dict(l)
                json.load(open(os.path.join(raiz, n), encoding="utf-8"), object_pairs_hook=par)


def sem_texto():
    """Pergunta com várias versões: uma delas tem de servir sempre que o assunto aparece"""
    def cobre(tem, pede):
        return all(k in tem and set(v if isinstance(v, list) else [v]) <= set(tem[k] if isinstance(tem[k], list) else [tem[k]]) for k, v in pede.items())
    for arq in ("assuntos", "fluxo"):
        for a in le(DLG + "/%s.json" % arq)["assuntos"]:
            for c in a["camadas"]:
                tem = {**a.get("base", {"knows": [a["id"]]}), **c.get("requer", {})}
                if isinstance(c["pergunta"], list) and not any(isinstance(v, str) or cobre(tem, v.get("when", {})) for v in c["pergunta"]):
                    acha("pergunta pode aparecer sem texto", a["id"], str(tem))


def sem_dica():
    """Missão ligada: toda etapa em andamento tem a dica que se abre no diário ("pensamentos")"""
    for q in le(ROOT + "/data/quests/_ativas.json")["only"]:
        for k, n in le(ROOT + "/data/quests/%s.json" % q)["nodes"].items():
            if not n.get("end") and not n.get("pensamentos"):
                acha("etapa de missão sem dica no diário", q, k)
            elif not n.get("end") and n["pensamentos"][-1].get("when"):
                acha("etapa que pode ficar sem dica: a última tem de valer sempre, sem condição", q, k)
            lugar = [o for o in n.get("objectives", []) if (o.get("show") or not o.get("optional")) and any(c in o for c in ("place", "x", "actor", "target", "ref", "tag"))]
            if not n.get("end") and not lugar and not all(p.get("onde") for p in n.get("pensamentos", [])):
                acha("etapa de missão sem lugar no mapa", q, k)


def sem_chamada():
    """Missão ligada: tem quem a comente antes de começar, e a chamada leva ao lugar e ao diário"""
    fatos = {f["id"] for f in le(DLG + "/facts.json")["facts"]}
    anotado = {f for d in le(ROOT + "/data/world/descobertas.json")["curiosidade"].values() for f in d.get("vem", {}).get("knows", [])}
    for q in le(ROOT + "/data/quests/_ativas.json")["only"]:
        m = le(ROOT + "/data/quests/%s.json" % q)
        if m.get("tipo") == "descoberta" and m.get("sem_chamada"):
            continue
        if "chegada" in m:      # favor: quem chama é a própria chegada
            continue
        c = m.get("chamada", {})
        falas = c.get("falas", [])
        if len(falas) < 4 or not any("quem" not in f for f in falas):
            acha("missão sem chamada (4 falas e a de um morador qualquer)", q, str(len(falas)))
            continue
        if c.get("fato") not in fatos or c.get("fato") not in anotado:
            acha("chamada sem fato ou sem anotação no diário", q, str(c.get("fato")))
        lugares = set(m.get("places", {})) | {p for n in m["nodes"].values() for p in n.get("places", {})}
        if not c.get("onde") or not all(o.get("place") in lugares for o in c["onde"]):
            acha("chamada que não leva ao lugar", q, str(c.get("onde")))
        topicos = {t["id"] for t in m["topics"]}
        for f in falas:
            if f.get("puxa", "") == "" and f.get("topico") not in topicos:
                acha("chamada sem fala", q, str(f))


def ponto_com_quest():
    """Ponto do mapa já vale na própria missão: {"quest": {...}} dentro do efeito é de conversa e ali não faz nada."""
    def anda(o, qid):
        if isinstance(o, dict):
            for it in o.get("interact", []) if isinstance(o.get("interact"), list) else []:
                fx = it.get("effects", {})
                if any("quest" in e for e in (fx if isinstance(fx, list) else [fx])):
                    acha("ponto com efeito que o jogo não lê (quest)", qid, it.get("id", ""))
            for v in o.values():
                anda(v, qid)
        elif isinstance(o, list):
            for v in o:
                anda(v, qid)
    for q in le(ROOT + "/data/quests/_ativas.json")["only"]:
        anda(le(ROOT + "/data/quests/%s.json" % q), q)


def nome_antigo():
    """A magia se chama Éter: "Fluxo" só sobra em id, chave, flag e nota (chaves com _)."""
    def vale(s):
        return re.search(r"\bfluxo\b", s, re.I) and (" " in s or "Fluxo" in s)

    def anda(o, onde):
        if isinstance(o, dict):
            for k, v in o.items():
                if not k.startswith("_"):
                    anda(v, onde)
        elif isinstance(o, list):
            for v in o:
                anda(v, onde)
        elif isinstance(o, str) and vale(o):
            acha('texto com "Fluxo"', onde, o)

    for f in glob.glob(ROOT + "/data/**/*.json", recursive=True):
        anda(le(f), os.path.basename(f))
    for pasta in ("configs", "scripts", "scenes"):
        for f in glob.glob(ROOT + "/%s/**/*.gd" % pasta, recursive=True):
            for linha in open(f, encoding="utf-8"):
                if not linha.lstrip().startswith("#"):
                    for s in re.findall(r'"([^"\n]*)"', linha):
                        if vale(s):
                            acha('texto com "Fluxo"', os.path.basename(f), s)


def dados():
    lacos()
    fluxo()
    sem_texto()
    chave_repetida()
    sem_dica()
    sem_chamada()
    ponto_com_quest()
    nome_antigo()
    # a resposta do NPC cabe em todos os jeitos de dizer aquela opção?
    for t, i, o in GERAIS:
        for fala in o["fala"] if isinstance(o["fala"], list) else [o["fala"]]:
            if SEU.match(fala) and t != "ferido":
                acha("resposta sobre o corpo do jogador fora de lugar", t, fala)
            for x in o["r"] if isinstance(o["r"], list) else [o["r"]]:
                x = x if isinstance(x, str) else x["text"]
                for a, b in PRESSUPOE:
                    if a.search(x) and not (t == "ferido" if b.pattern == "FERIDO" else b.search(fala)):
                        acha("resposta que não cabe no que o jogador disse", t, "%s -> %s" % (fala, x))
    fatos = {f["id"] for f in le(DLG + "/facts.json")["facts"]}
    qs = [q for f in glob.glob(ROOT + "/data/quests/*.json") for q in le(f).get("quests", [le(f)]) if "nodes" in q]
    fatos |= {f["id"] for q in qs for f in q.get("facts", [])}
    topicos = {t["id"]: t for t in le(DLG + "/topics.json")["topics"]}
    for q in qs:
        topicos.update({t["id"]: t for t in q.get("topics", [])})
    for i, t in topicos.items():
        for n in re.findall(r'"(q_\w+|[a-z_]+)"', json.dumps([r.get("next", []) for r in t.get("replies", [])] + t.get("next", []))):
            if n.startswith("q_") and n not in topicos:
                acha("tópico que não existe", i, n)
        for r in t.get("replies", []):
            for it in ([r["intent"]] if isinstance(r.get("intent"), str) else r.get("intent", [])):
                if not os.path.exists(DLG + "/bank_%s.json" % it):
                    acha("banco que não existe", i, it)
    for f in glob.glob(DLG + "/*.json") + glob.glob(ROOT + "/data/quests/sombras_mina.json"):
        d, nome = le(f), os.path.basename(f)
        for x in re.findall(r'"(?:learn|knows|not_knows)": (\[[^]]*\]|"[^"]*")', json.dumps(d, ensure_ascii=False)):
            for fato in re.findall(r'"([^"]+)"', x):
                if fato not in fatos and "mina" in nome or nome.startswith(("ass", "hist", "top")) and fato not in fatos:
                    acha("fato sem título", nome, fato)
        for t, campo, cond in textos(d):
            for v in re.findall(r"\{[^}]*\}", t):
                if v not in VARS and not re.match(r"\{(actor|dir|var):", v):
                    acha("variável desconhecida", nome, t)
            if "—" in t or "–" in t:
                acha("travessão", nome, t)
            if campo not in ("fala", "label", "say", "pergunta") and re.search(MASC, t, re.I) and not any("sex" in c for c in cond) and "{o}" not in t:
                acha("gênero fixo de quem fala", nome, t)
            for padrao, fases in HORA.items():
                ph = [set([c["phase"]] if isinstance(c["phase"], str) else c["phase"]) for c in cond if "phase" in c]
                if re.search(padrao, t, re.I) and not nome.startswith("hist") and not any(p <= fases for p in ph):
                    acha("saudação sem hora", nome, t)
    for h in HIST:
        for i, c in enumerate(h["capitulos"]):
            for v in c["abre"]:
                if len(c["abre"]) > 1 and not (isinstance(v, dict) and "next" in v):
                    acha("jeito de contar sem respostas próprias", "%s %d" % (h["id"], i + 1), v if isinstance(v, str) else v["text"])
                for o in v.get("next", []) if isinstance(v, dict) else []:
                    if isinstance(o, int) and o >= len(c["next"]):
                        acha("opção que não existe no capítulo", "%s %d" % (h["id"], i + 1), str(o))
    for a in le(DLG + "/assuntos.json")["assuntos"]:
        daqui = VILA[a["vila"]] if "vila" in a else list(GENTE.values())      # sem vila: vale em qualquer uma
        for t, _, _ in textos(a):
            for w in re.findall(r"(?:\b[oOaA]|\b[dDnN][oa]|\bcom|\bpel[oa]) ([A-ZÀ-Ú][a-zà-ú]+)", t):
                if w not in ("Ruptura", "Raiz", "Maré") and not any(n["display_name"] == w for n in daqui):
                    acha("pessoa que não existe na vila", a["id"], t)
            for n in daqui:
                if cita(t, n["display_name"]) and not n["id"].startswith("brasa_"):
                    acha("nome que caiu numa fala por acaso", a["id"], n["display_name"] + " em " + t)


# Fala de abertura de um capítulo -> as opções escritas para ela
def capitulos():
    out = {}
    for h in HIST:
        for c in h["capitulos"]:
            for v in c["abre"]:
                ops = [c["next"][o] if isinstance(o, int) else o for o in (v.get("next", c["next"]) if isinstance(v, dict) else c["next"])]
                nomes = {x if isinstance(x, str) else x["text"] for o in ops for x in (o["fala"] if isinstance(o["fala"], list) else [o["fala"]])}
                for t in [v] if isinstance(v, str) else v["text"] if isinstance(v["text"], list) else [v["text"]]:
                    out[t] = nomes
    return out


# ─── Conversas jogadas ───────────────────────────────────────────────────────

# id da resposta geral -> a que assunto ela se limita (mesmo id que o jogo dá)
SOBRE = {}
GERAIS = [(t, i, o) for t, l in le(DLG + "/respostas.json")["tipos"].items() for i, o in enumerate(y for x in l for y in x.get("um_de", [x]))]
for _t, _i, _o in GERAIS:
    SOBRE["t:%s:%s" % (_t, _o.get("id", _i))] = _o.get("sobre", [])


def jogo(arq):
    conv = [json.loads(x) for x in open(arq, encoding="utf-8")]
    respostas = collections.defaultdict(set)      # fala do NPC -> perguntas diferentes que ela respondeu
    menus = collections.Counter()
    ontem = collections.defaultdict(dict)          # NPC -> fala -> dia em que disse
    for c in conv:
        ant, vistas = None, set()
        for f in c["falas"]:
            if f["quem"] == "npc" and ant and ant["quem"] == "jogador" and "?" in ant["texto"]:
                respostas[f["texto"]].add(ant.get("id", ant["texto"]))
            if f["quem"] == "opcoes" and any(o["raiz"] for o in f["ops"]):
                vistas.update({o["texto"] for o in f["ops"][:-1] if o["raiz"] and o["id"] != "trade"})
            ant = f
        menus.update(vistas)
    raizes = sum(any(f["quem"] == "opcoes" for f in c["falas"]) for c in conv)
    comuns = {t for t, n in menus.items() if n > raizes * 0.25 and raizes >= 50}
    falas = opcoes = 0
    CAP = capitulos()
    tipos = collections.Counter()
    for c in conv:
        onde, viz = "%s/%s" % (c["seed"], c["nome"]), [n for n in VILA[c["vila"]] if n["id"] != c["npc"]]
        ditas, feitas, conhece, ultima, ultima_npc = set(), set(), set(), None, ""
        for f in c["falas"]:
            if f["quem"] == "opcoes":
                conhece = set(f["conhece"])
                responde = [o for o in f["ops"][:-1] if not o["raiz"]]
                assunto = [o for o in f["ops"][:-1] if o["raiz"] and not o["servico"]]
                cap = next((n for t, n in CAP.items() if ultima_npc.endswith(t) and "{" not in t), None)
                for o in responde:
                    if cap is not None and "{" not in "".join(cap) and o["id"].startswith("h:") and o["texto"] not in cap:
                        acha("opção de outro capítulo", onde, "%s -> %s" % (ultima_npc, o["texto"]))
                tipos[f["tipo"]] += 1
                if not f["tipo"]:
                    acha("fala do NPC sem tipo", onde, ultima_npc)
                if assunto and f["ops"][0] is assunto[0] and f["tipo"] not in LIVRES + ["fecha", "servico"]:
                    acha("primeira opção não responde à fala", onde, "%s -> %s" % (ultima_npc, f["ops"][0]["texto"]))
                if not responde and (f["tipo"].startswith("pergunta") and f["tipo"] not in LIVRES or ultima_npc.endswith("?") and f["tipo"] not in LIVRES):
                    acha("pergunta do NPC fica no ar", onde, ultima_npc)
                for o in assunto:
                    if f["tipo"] not in LIVRES + ["fecha"] and f["sobre"] and o["sobre"] and not o["ponte"]:
                        acha("troca de assunto sem ponte", onde, o["texto"])
                    if o["ponte"] in ("ligado", "pessoa") and not set(o["sobre"]) & set(f["sobre"]):
                        acha("'falando nisso' sem ligação", onde, "%s -> %s" % (ultima_npc, o["texto"]))
                raiz = [o for o in f["ops"][:-1] if o["raiz"] and f["tipo"] in LIVRES]
                opcoes += len(f["ops"]) - 1
                if raiz and f["missoes"] and not raiz[0]["missao"]:
                    acha("missão fora do topo", onde, raiz[0]["texto"])
                for o in f["ops"][:-1]:
                    if o["texto"] in comuns and o["raiz"]:
                        acha("opção de menu igual para todo mundo", onde, o["texto"])
                    if o["texto"] in feitas and o["raiz"] and not o["missao"] and o["id"] != "trade":
                        acha("opção que já foi feita volta", onde, o["texto"])
                    for n in viz:
                        if cita(o["texto"], n["display_name"]) and n["id"] not in conhece:
                            acha("jogador usa nome que não ouviu", onde, o["texto"])
                continue
            t = f["texto"]
            falas += 1
            if re.search(r"[{}]|null", t):
                acha("variável não trocada", onde, t)
            if f["quem"] == "jogador":
                feitas.add(t)
                ultima = t
                continue
            ultima_npc = t
            if t in ditas and len(t) > 12:
                acha("repete na mesma conversa", onde, t)
            ditas.add(t)
            if "dia" in c:
                if len(t) > 25 and not (ultima and "?" in ultima) and ontem[c["npc"]].get(t, c["dia"]) != c["dia"]:
                    acha("repete como novidade noutro dia", onde, t)
                ontem[c["npc"]].setdefault(t, c["dia"])
            if ultima and "?" in ultima and len(respostas[t]) >= 3 and t not in LARGOU:
                acha("resposta que não responde", onde, "%s -> %s" % (ultima, t))
            ultima = None
            for n in viz:
                m = cita(t, n["display_name"])
                if m and n["id"] not in conhece and not re.match(r", (o|a|meu|minha) ", t[m.end():]) and not re.search(r"(o|a) \w+ $", t[:m.start()][-14:]):
                    acha("NPC cita desconhecido sem dizer quem é", onde, t)
                conhece |= {n["id"]} if m else set()
            for padrao, fases in HORA.items():
                if re.search(padrao, t, re.I) and c["fase"] not in fases:
                    acha("fora de hora", onde + " " + c["fase"], t)
            if c["clima"] != "snow" and re.search(r"\b(nevando|a neve está|que frio)\b", t, re.I):
                acha("fora do clima", onde, t)
            if c["sexo"] == "f" and re.search(MASC, t, re.I):
                acha("mulher falando no masculino", onde, t)
    print("%s: %d conversas, %d falas, %d opções" % (os.path.basename(arq), len(conv), falas, opcoes))
    print("  tipos de fala: " + ", ".join("%s %d" % x for x in tipos.most_common(12)))


# O que uma fala dá por certo: só cabe logo depois de uma que combine. (quem fala, a
# fala, o que a anterior precisa ter; em cima do jogador, o banco de onde ela saiu)
FERIDO = {e["text"] for b in ("player_low_health", "deed_remark", "lembranca") for e in le(DLG + "/bank_%s.json" % b)["entries"]
          if b == "player_low_health" or "player_down" in str(e.get("tags"))}
PRESSUPOE = [(re.compile(a), re.compile(b, re.I)) for a, b in [
    (r"^(Agora sabe\.|Quase ninguém daqui sabe também|Nem eu, até precisar)", r"sabia"),
    (r"^Eu também( não)?[.!]", r"feliz|não sab|sabia|pensado"),
    (r"^Faz\?|^Claro que faz\.|^Demorou uns anos para fazer", r"faz sentido"),
    (r"^Falhou\.", r"falhei"), (r"^(Vou contar\.|Já estou contando)", r"contar"), (r"^Chamo\.|que eu chamo", r"chamar"),
    (r"^Qualquer pessoa\?", r"qualquer pessoa"), (r"^Não foi nada para você", r"não foi nada"), (r"^Merecido", r"agradeço|obrigad"),
    (r"^Cansa\.", r"cansa"), (r"^Difícil é", r"difícil"), (r"^É triste", r"triste"), (r"^Será\?", r"\?$|acho|deve"), (r"^Lembra na hora", r"lembrar"),
    (r"^(Tem\. Eu\. Mostra onde dói|Então para de pingar)", r"FERIDO")]]
SEU = re.compile(r"^(Foi por pouco|Estou melhor do que pareço|Não é nada\.)")     # o jogador falando do próprio corpo
# Falas em que a resposta trata da pergunta ou do gesto, e não de um assunto
SOCIAIS = ("cumprimento", "pergunta", "parabens", "agradece", "acusacao", "cobranca", "combinado", "reconhece", "trato", "oferta", "pedido", "indicacao", "ferido", "luto")


def frases(t):
    return [f.strip() for f in re.split(r"(?<=[.!?])\s+", t) if len(f.split()) >= 4]


# A conversa vista de fora: resposta que não responde, pessoas que falam igual, pontes
def medidas(arq):
    conv = [json.loads(x) for x in open(arq, encoding="utf-8")]
    n = tom = quebra = pontes = 0
    disse, onde = collections.defaultdict(set), {}
    for c in conv:
        ops, npc, eu, ferido = None, "", "", False
        for f in c["falas"]:
            t = f["texto"] if "texto" in f else ""
            if f["quem"] == "opcoes":
                ops = f
                ferido = f["tipo"] == "ferido" or npc in FERIDO
                for o in f["ops"][:-1]:
                    if o["raiz"]:
                        continue
                    n += 1
                    if SEU.match(o["texto"]) and not ferido:
                        quebra += 1
                        acha("resposta sem ligação com a última fala", c["nome"], "%s -> %s" % (npc, o["texto"]))
                    elif o["id"].startswith("t:") and not f["tipo"].startswith(SOCIAIS) and not SOBRE.get(o["id"]):
                        tom += 1
            elif f["quem"] == "jogador":
                o = next((o for o in ops["ops"] if o["id"] == f["id"]), None)
                pontes += bool(o and o["ponte"] and not t.startswith(o["texto"].split("...")[-1].strip()[:12]))
                eu = t
            else:
                for a, b in PRESSUPOE:
                    if eu and a.search(t) and not (ferido if b.pattern == "FERIDO" else b.search(eu)):
                        quebra += 1
                        acha("resposta sem ligação com a última fala", c["nome"], "%s -> %s" % (eu, t))
                for x in frases(t):
                    disse[x].add(c["npc"])
                npc, eu = t, ""
    gente = len({c["npc"] for c in conv})
    muito = sorted(((len(v), k) for k, v in disse.items() if len(v) > gente / 10), reverse=True) if gente >= 50 else []
    for q, k in muito:
        acha("a mesma fala na boca de mais de 1 em cada 10", "%d de %d" % (q, gente), k)
    rep = sum(len(v) for v in disse.values() if len(v) > 1)
    print("  respostas oferecidas: %d; %.1f%% sem ligação com a última fala; %.1f%% só pelo tom, sem tocar no assunto" % (n, 100.0 * quebra / max(n, 1), 100.0 * tom / max(n, 1)))
    print("  falas iguais: %d ditas por mais de 1 em cada 10 de %d pessoas; %.1f%% das frases saem de mais de uma boca" % (len(muito), gente, 100.0 * rep / max(sum(map(len, disse.values())), 1)))
    print("  pontes: %.2f por conversa" % (pontes / len(conv)))


def relatorio():
    for tipo, l in sorted(achados.items(), key=lambda x: -len(x[1])):
        print("%5d  %s" % (len(l), tipo))
        for x in l[:2]:
            print("         " + x)
    total = sum(map(len, achados.values()))
    print("%5d  TOTAL" % total)
    achados.clear()
    return total


if __name__ == "__main__":
    if len(sys.argv) == 1:
        dados()
        sys.exit(1 if relatorio() else 0)
    for a in sys.argv[1:]:
        jogo(a)
        medidas(a)
        relatorio()
