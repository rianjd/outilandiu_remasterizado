#!/usr/bin/env python3
"""Relações entre povos (data/world/relacoes.json; história em docs/lore/RELACOES_ENTRE_POVOS.md).
  .venv/bin/python tools/relacoes.py              confere a tabela e diz os totais
  .venv/bin/python tools/relacoes.py grade.png    desenha a grade: linha fala, coluna é de quem se fala
O check_dados.py chama confere()."""
import collections
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQ = os.path.join(ROOT, "data", "world", "relacoes.json")
FALAS = ("livre", "curta", "gesto", "silencio")
GUARDAS = ("nada", "olha", "segue", "barra")
VALE = ("pessoa", "povo")
PONTOS = os.path.join(ROOT, "docs", "lore", "CEM_PONTOS_DOS_POVOS.md")
NO_JOGO = os.path.join(ROOT, "docs", "systems", "RELACOES_NO_JOGO.md")
ESPECIES = os.path.join(ROOT, "data", "dialogue", "especies.json")
ESTADOS = ("jogo", "fala", "falta")
LIMITE = 90                     # letras por fala
LUGAR = {"{Os_povos}": "Os sibilantes", "{os_povos}": "os sibilantes", "{dos_povos}": "dos sibilantes", "{nome}": "Fulano", "{player}": "Viajante", "{o}": "o"}
DE_QUEM_FALA = r"(?<!do )\b(obrigado|cansado|preocupado|sozinho|satisfeito|curioso|agradecido|grato)\b"
REACAO = {"ponto", "povo", "tipo", "gatilho", "quando", "valor", "vale", "cada", "gesto", "diz", "ouve", "aviso", "fala"}
# o que uma reação pode olhar: NpcManager._ato e o que vem em cada gatilho (_min e _max valem para número)
OLHA = {"talk_days", "role", "phase", "threat_nearby", "em_vila", "perto", "comida", "fregues", "compras_hoje", "item", "lugar", "action", "cobrou",
        "avisos", "no_meio", "como", "id", "morto", "arma", "luz", "correndo", "parado", "madeira", "horas_aqui", "mestre", "certo", "terra", "vistas", "afeicao"}


def le():
    return json.load(open(ARQ, encoding="utf-8"))


def valor(d, de, para):
    """a mesma conta do jogo: mesma espécie, senão o par escrito, senão o temperamento de quem fala"""
    if de == para:
        return d["regras"]["mesma_especie"]
    par = next((p for p in d["pares"] if (p["de"], p["para"]) == (de, para)), None)
    return par["valor"] if par else d["temperamentos"][d["povos"][de]["temperamento"]]["valor"]


def pontos():
    """os cem pontos: {número: "ofende", "conquista" ou ""} e {número: estado no jogo}"""
    lore, tab = open(PONTOS, encoding="utf-8").read(), open(NO_JOGO, encoding="utf-8").read()
    tipo = {int(n): (t or "").lower() for n, t in re.findall(r"^(\d+)\. (?:\*\*(Ofende|Conquista):)?", lore, re.M)}
    return tipo, [(int(n), e) for n, e in re.findall(r"^\| (\d+) \| (\w+) \|", tab, re.M)], tab


def confere_reacoes(d, codigo, itens):
    """toda ofensa e conquista: povo, gatilho que o jogo emite, condição que o código sabe, e a tabela dos cem pontos"""
    out = []
    tipo, linhas, texto = pontos()
    estado = dict(linhas)
    if [n for n, _ in linhas] != list(range(1, 101)) or sorted(tipo) != list(range(1, 101)) or set(estado.values()) - set(ESTADOS):
        out.append(("tabela dos cem pontos incompleta", "RELACOES_NO_JOGO.md", len(linhas)))
    conta = collections.Counter(estado.values())
    if "Funcionam %d, esperam a fala %d, não cabem ainda %d." % tuple(conta[e] for e in ESTADOS) not in texto:
        out.append(("total errado na tabela dos cem pontos", "RELACOES_NO_JOGO.md", dict(conta)))
    for r in d["reacoes"]:
        onde = "ponto %s" % r["ponto"]
        if set(r) - REACAO or not {"ponto", "povo", "tipo", "gatilho", "quando", "valor", "vale", "cada"} <= set(r):
            out.append(("reação com campo errado", onde, sorted(r)))
        avulsa = r["ponto"] == 0                 # fora dos cem pontos
        olha = {re.sub("_(min|max)$", "", k) if re.sub("_(min|max)$", "", k) in OLHA else k for k in r["quando"]}
        ruins = [x for x, ok in [("povo", r["povo"] in d["povos"]), ("gatilho", r["gatilho"] in codigo), ("quando", olha <= OLHA), ("vale", r["vale"] in VALE),
                                 ("cada", r["cada"] in ("dia", "vida")), ("gesto", r.get("gesto", "olha") in ("olha", "para", "afasta")),
                                 ("item", r["quando"].get("item", min(itens)) in itens), ("tipo", avulsa or tipo.get(r["ponto"]) == {"ofende": "ofende", "conquista": "conquista"}.get(r["tipo"])),
                                 ("valor", "fala" in r if r["valor"] == 0 else (r["valor"] > 0) == (r["tipo"] == "conquista")), ("tabela", avulsa or estado.get(r["ponto"]) == "jogo")] if not ok]
        out.extend(("reação que não funciona", onde, x) for x in ruins)
    tem = {r["ponto"] for r in d["reacoes"]}
    out.extend(("ponto dito pronto sem reação", str(n), tipo[n]) for n, e in linhas if e == "jogo" and tipo.get(n) and n not in tem)
    return out


def falas_de(o, onde=""):
    """toda fala de especies.json, com o caminho até ela (condição, id e nota não são fala)"""
    if isinstance(o, dict):
        for k, v in o.items():
            if k not in ("_nota", "casos", "when", "quando", "id", "fx", "ponto", "prova", "evento", "de", "para", "vila", "povo", "povos", "facil", "peso") or onde == "" and k == "povos":
                yield from falas_de(v, "%s.%s" % (onde, k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            if not (".falas." in onde + "." and i == 0 and isinstance(v, str)):       # encontros: [quem, o que diz]
                yield from falas_de(v, "%s.%d" % (onde, i))
    elif isinstance(o, str):
        yield onde, o


def cenas_de(lista):
    """todas as opções de uma cena, também as de dentro das respostas"""
    for o in lista:
        yield o
        yield from cenas_de(o.get("next", []))


def confere_falas(d, e, vilas):
    """todo povo tem voz e fala para cada caso, todo par abre a boca no seu tom, todo ponto que é fala existe, e nada disso tranca missão"""
    out = []
    povos, estado = d["povos"], dict(pontos()[1])
    out.extend(("povo sem voz ou que não existe", k, "") for k in set(povos) ^ set(e["povos"]))
    out.extend(("tom sem fala", k, "") for k in set(d["tons"]) ^ set(e["tons"]))
    for k, p in e["povos"].items():
        tem = {"voz": 40, "tchau": 2, "recusa": 1, "lugar": 2, "geral": 2, "defende": 20, "critica": 20}
        out.extend(("povo sem fala", k, c) for c, n in tem.items() if len(p.get(c, "")) < n)
        out.extend(("povo sem fala", k, c) for c in ("estranho", "conhecido", "igual", "malquisto") if len(p["oi"].get(c, [])) < 2)
        out.extend(("povo sem fala", k, c) for c in ("dia", "noite") if not p["tempo"].get(c))
        if not povos[k].get("plural"):
            out.append(("povo sem plural", k, ""))
        if (d["temperamentos"][povos[k]["temperamento"]]["fala"] in ("gesto", "silencio")) != ("gestos" in p):
            out.append(("gesto só para quem não fala, e para todos eles", k, ""))
        s = p["segredo"]
        if not (s["pergunta"] and s["nega"] and s["conta"]) or estado.get(s["ponto"]) != "jogo":
            out.append(("segredo incompleto ou fora da tabela", k, s["ponto"]))
        if "prova" in s and not any(x["id"] == s["prova"] and k in x["quem_sabe"] for x in d["provas"]):
            out.append(("segredo com verdade que o povo não sabe", k, s["prova"]))
    if len({p["segredo"]["ponto"] for p in e["povos"].values()}) != len(povos):
        out.append(("dois segredos no mesmo ponto", "especies.json", ""))
    # o que se diz numa cena é o que uma reação do mesmo povo escuta, e o contrário
    dito = {(k, o["fx"]["falou"]) for k, p in e["povos"].items() for c in p.get("cenas", []) for o in cenas_de(c["next"]) if "falou" in o.get("fx", {})}
    dito |= {(k, p["cala"]["evento"]) for k, p in e["povos"].items() if "cala" in p}
    ouvido = {(r["povo"], i) for r in d["reacoes"] if r["gatilho"] == "falou" for i in (r["quando"]["id"] if isinstance(r["quando"]["id"], list) else [r["quando"]["id"]])}
    out.extend(("fala que ninguém escuta, ou reação sem fala", *x) for x in dito ^ ouvido)
    pares = {(p["de"], p["para"]): p for p in d["pares"]}
    for a in e["apelidos"]:
        if pares.get((a["de"], a["para"]), {}).get("valor", 0) >= 0:
            out.append(("apelido entre quem se dá bem", a["de"], a["para"]))
    for x in d["provas"]:
        if not e["opiniao"]["provado"].get(x["id"]):
            out.append(("verdade que não muda a fala", x["id"], ""))
    for x in e["encontros"]:
        if set(x["povos"]) - set(povos) or {f[0] for f in x["falas"]} - set(x["povos"]) or set(x["quando"]) - {"perto", "not_perto", "provou"} or not x["legenda"]:
            out.append(("encontro errado", str(x["ponto"]), x["povos"]))
    for x in e["rodas"]:
        lados = {v.get("valor", 0) < 0 for (_, para), v in pares.items() if para == x["povo"]}
        if x["vila"] not in vilas or x["povo"] not in povos or len(x["lados"]) != 2 or lados != {True, False}:
            out.append(("roda que não se divide", x["id"], ""))
    for k, x in d["acontecimentos"].items():
        if not x.get("cita") or set(x["cita"]) - set(povos):
            out.append(("acontecimento que não cita povo", k, ""))
    # nenhuma missão trancada: o que é dela passa em toda faixa e com quem não fala
    for onde, l in [("sempre", d["regras"]["sempre"]), ("fechado", d["regras"]["fechado"])] + [(f["id"], f["assuntos"]) for f in d["faixas"]]:
        if not {"missao", "tudo"} & set(l):
            out.append(("missão trancada pela relação", onde, ""))
    vistas = {}
    for onde, t in list(falas_de(e)) + [("%s>%s" % k, p["porque"]) for k, p in pares.items()]:
        cheia = t
        for v, x in LUGAR.items():
            cheia = cheia.replace(v, x)
        if len(cheia) > LIMITE and not onde.endswith(".voz") and ".legenda" not in onde:
            out.append(("fala comprida (%d)" % len(cheia), onde, t))
        if re.search(r"[{}]", cheia):
            out.append(("variável desconhecida", onde, t))
        if "\u2014" in t or "\u2013" in t:
            out.append(("travessão", onde, t))
        if re.search(DE_QUEM_FALA, t, re.I) and ".segredo" not in onde:
            out.append(("gênero fixo de quem fala", onde, t))
        if t in vistas and not onde.endswith((".pergunta", ".fala")):
            out.append(("fala repetida", onde, "%s (também em %s)" % (t, vistas[t])))
        vistas[t] = onde
    return out


def confere(d, racas, cidades, oficios, itens):
    """lista de (tipo, onde, texto). cidades: vila -> espécie única que mora nela"""
    out = []

    def um_de(v, validos, tipo, onde):
        out.extend((tipo, onde, x) for x in (v if isinstance(v, list) else [v]) if x not in validos)

    regras, temps, povos, tons, eventos = d["regras"], d["temperamentos"], d["povos"], d["tons"], d["acontecimentos"]
    cabe = range(regras["minimo"], regras["maximo"] + 1)
    for falta in racas ^ set(povos):
        out.append(("povo sem relação ou que não existe", falta, ""))
    um_de(list(regras["aliases"].values()), racas, "espécie que não existe", "aliases")
    de = [f["de"] for f in d["faixas"]]
    if de != sorted(set(de)) or de[0] > regras["minimo"] or not all(f["cumprimento"] and f["assuntos"] and f["preco"] > 0 and "serve" in f and "encontro" in f for f in d["faixas"]):
        out.append(("faixas fora de ordem ou incompletas", "faixas", de))
    if regras["aviso_espera"] <= 0:
        out.append(("aviso sem tempo de sair", "regras", regras["aviso_espera"]))
    r = d["pechincha"]["respostas"]
    if [x["de"] for x in r] != sorted({x["de"] for x in r}) or {x["id"] for x in r} != {"ofende", "recusa", "contra", "aceita"} or r[0]["de"] > 3 * regras["minimo"]:
        out.append(("pechincha fora de ordem ou incompleta", "pechincha", r))
    um_de([k for k, t in temps.items() if "pechincha" not in t], [], "temperamento sem pechincha", "pechincha")
    for k, c in d["chaves"].items():
        um_de(c["vale"], VALE, "alcance que não existe", k)
    for k, t in temps.items():
        um_de(t["tom"], tons, "tom que não existe", k)
        um_de(t["fala"], FALAS, "jeito de falar que não existe", k)
        um_de(t["guarda"], GUARDAS, "guarda que não existe", k)
        um_de(t["valor"], cabe, "valor fora da régua", k)
        um_de(t["destrava"], d["chaves"], "chave que não existe", k)
        um_de(t["porta_voz"], oficios, "papel que não existe", k)
        if t["guarda"] != "nada" and t["guarda"] not in regras["guardas"]:
            out.append(("guarda sem limite", k, t["guarda"]))
        if t["percebe"] <= 0 or t["ganho"] <= 0 or t["perda"] <= 0 or not t["jeito"]:
            out.append(("temperamento incompleto", k, ""))
        # quem expulsa ou não fala sempre tem com quem falar e um jeito de abrir a porta
        if (t["avisos"] > 1 or t["fala_min"] > regras["minimo"]) and not (t["porta_voz"] and t["destrava"] and "porta_voz" in regras["sempre"]):
            out.append(("povo fechado sem saída", k, ""))
    for k, p in povos.items():
        um_de(p["temperamento"], temps, "temperamento que não existe", k)
        um_de(p.get("interpretes", []), povos, "espécie que não existe", k)
        um_de(p.get("presente", []), itens, "item que não existe", k)
        # presente: quem destrava com ele tem de gostar de alguma coisa, e quem tem lugar para deixar também
        if ("presente" in temps[p["temperamento"]]["destrava"] or "deixa" in p) and not p.get("presente"):
            out.append(("povo sem presente", k, ""))
        if not p["nome"]:
            out.append(("povo sem nome", k, ""))
        if p["cidade"] and cidades.get(p["cidade"]) != k:
            out.append(("cidade de outro povo", k, p["cidade"]))
        t = temps[p["temperamento"]]
        if (t["avisos"] > 1 or t["fala_min"] > regras["minimo"]) and not (p.get("acesso") and p.get("interpretes") and p.get("presente")):
            out.append(("povo fechado sem saída", k, "falta acesso, interpretes ou presente"))
    vistos = collections.Counter((p["de"], p["para"]) for p in d["pares"])
    for p in d["pares"]:
        onde = "%s -> %s" % (p["de"], p["para"])
        um_de([p["de"], p["para"]], povos, "espécie que não existe", onde)
        um_de(p["tom"], tons, "tom que não existe", onde)
        um_de(p["evento"], set(eventos) | {""}, "acontecimento que não existe", onde)
        um_de(p["valor"], cabe, "valor fora da régua", onde)
        if p["de"] == p["para"] or vistos[p["de"], p["para"]] > 1:
            out.append(("par repetido ou consigo mesmo", onde, ""))
        if not 0 < len(p["porque"]) <= 120:
            out.append(("par sem razão, ou razão comprida", onde, p["porque"]))
        if p.get("teto", regras["maximo"]) < p["valor"]:
            out.append(("teto abaixo do valor", onde, p["teto"]))
    for k, e in eventos.items():
        um_de(list(e["lados"]), povos, "espécie que não existe", k)
        if not (e["fato"] and e["era"]):
            out.append(("acontecimento incompleto", k, ""))
        for p in d["pares"]:      # quem lembra do acontecimento tem o seu lado contado, ou o outro tem
            if p["evento"] == k and p["de"] not in e["lados"] and p["para"] not in e["lados"]:
                out.append(("acontecimento que nenhum dos dois conta", k, "%s -> %s" % (p["de"], p["para"])))
    for p in d["provas"]:
        um_de(p["evento"], eventos, "acontecimento que não existe", p["id"])
        um_de([p["melhora"]] + p["aos_olhos_de"] + p["quem_sabe"], povos, "espécie que não existe", p["id"])
        if set(p["aos_olhos_de"]) & set(p["quem_sabe"]) or not p["titulo"]:
            out.append(("prova que o próprio ouvinte já sabe", p["id"], ""))
    return out


# ─── Grade ───────────────────────────────────────────────────────────────────

# vermelho <-> azul com cinza no meio: lê igual para quem não separa vermelho de verde
PASSOS = [(-99, "#a51d24", "Não suporta"), (-34, "#e0565a", "Malvisto"), (-19, "#f3b3b1", "Pé atrás"), (-5, "#e6e6e6", "Tanto faz"),
          (6, "#b3cff2", "Simpatia"), (20, "#5b93dc", "Quer bem"), (35, "#1f56a8", "Irmãos")]
TINTA, TINTA2, FUNDO = "#191919", "#595959", "#ffffff"
CEL, ESQ, TOPO, MARGEM = 45, 312, 385, 36
SEM_VOZ = {"gesto": ": por gesto", "silencio": ": não responde"}


def grade(d, saida):
    from PIL import Image, ImageDraw, ImageFont

    def fonte(tam, forte=False):
        return ImageFont.truetype("DejaVuSans%s.ttf" % ("-Bold" if forte else ""), tam)

    def cor(v):
        return [c for de, c, _ in PASSOS if v >= de][-1]

    temps, povos = d["temperamentos"], d["povos"]
    ordem = sorted(povos, key=lambda k: (temps[povos[k]["temperamento"]]["valor"], povos[k]["temperamento"], k))
    nome = {k: povos[k]["nome"].capitalize() for k in povos}
    teto = {(p["de"], p["para"]) for p in d["pares"] if "teto" in p}
    n, lado = len(ordem), CEL * len(ordem)
    larg, fim = ESQ + lado + MARGEM, TOPO + lado
    metade = (n + 1) // 2
    im = Image.new("RGB", (larg, fim + 340 + metade * 46 + 20), FUNDO)
    dr = ImageDraw.Draw(im)
    dr.text((MARGEM, 28), "Como cada povo trata os outros", TINTA, fonte(52, True))
    dr.text((MARGEM, 100), "Leia pela linha: o povo da esquerda sobre o povo de cima.", TINTA2, fonte(32))
    for i, k in enumerate(ordem):
        y = TOPO + i * CEL
        dr.text((ESQ - 14, y + CEL // 2), nome[k], TINTA, fonte(35), anchor="rm")
        w = Image.new("L", (240, CEL), 0)
        ImageDraw.Draw(w).text((4, CEL // 2), nome[k], 255, fonte(35), anchor="lm")
        im.paste(TINTA, (ESQ + i * CEL, TOPO - 246), w.rotate(90, expand=True))
        for j, o in enumerate(ordem):
            x = ESQ + j * CEL
            if k == o:
                dr.line((x + 12, y + CEL - 13, x + CEL - 13, y + 12), "#b0b0b0", 3)
                continue
            dr.rounded_rectangle((x + 1, y + 1, x + CEL - 2, y + CEL - 2), 4, cor(valor(d, k, o)))
            if (k, o) in teto:
                dr.ellipse((x + 14, y + 14, x + CEL - 15, y + CEL - 15), FUNDO, TINTA, 3)
    y = fim + 40
    passo = (larg - 2 * MARGEM) // len(PASSOS)
    for i, (_, c, t) in enumerate(PASSOS):
        x = MARGEM + i * passo
        dr.rounded_rectangle((x, y, x + passo - 6, y + 52), 6, c)
        dr.text((x + passo // 2 - 3, y + 78), t, TINTA, fonte(27), anchor="mm")
    y += 128
    dr.ellipse((MARGEM + 4, y + 4, MARGEM + 32, y + 32), FUNDO, TINTA, 4)
    dr.text((MARGEM + 52, y + 18), "Não se batem: melhora só até certo ponto, nunca amizade.", TINTA, fonte(32), anchor="lm")
    y += 88
    dr.text((MARGEM, y), "Com qualquer forasteiro", TINTA, fonte(40, True))
    y += 68
    for i, k in enumerate(ordem):
        x, yy = MARGEM + (i // metade) * (larg // 2), y + (i % metade) * 46
        dr.text((x, yy), nome[k], TINTA, fonte(32, True))
        t = temps[povos[k]["temperamento"]]
        dr.text((x + 232, yy), t["nome"] + SEM_VOZ.get(t["fala"], ""), TINTA2, fonte(32))
    im.save(saida)
    print(saida, im.size)


if __name__ == "__main__":
    dados = le()
    est = collections.Counter(e for _, e in pontos()[1])
    print("cem pontos: %s; %d reações" % (", ".join("%s %d" % (e, est[e]) for e in ESTADOS), len(dados["reacoes"])))
    print("%d povos, %d temperamentos, %d pares escritos (%d com teto), %d acontecimentos, %d provas" % (
        len(dados["povos"]), len(dados["temperamentos"]), len(dados["pares"]), sum("teto" in p for p in dados["pares"]),
        len(dados["acontecimentos"]), len(dados["provas"])))
    e = json.load(open(ESPECIES, encoding="utf-8"))
    print("%d povos com voz, %d falas, %d cenas, %d apelidos, %d encontros escritos" % (len(e["povos"]), sum(1 for _ in falas_de(e)),
          sum(len(p.get("cenas", [])) for p in e["povos"].values()), len(e["apelidos"]), len(e["encontros"])))
    for x in confere_falas(dados, e, ["tharion"]):
        print(*x)
    if len(sys.argv) > 1:
        grade(dados, sys.argv[1])
