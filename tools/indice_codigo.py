#!/usr/bin/env python3
"""Índice do código do jogo (GDScript) e busca por assunto. Só biblioteca padrão.

  python tools/indice_codigo.py busca <palavras>   até 20 linhas arquivo:linha função — comentário
  python tools/indice_codigo.py gera               refaz docs/indice/
  python tools/indice_codigo.py --confere          sai com 1 se docs/indice/ não bate com o código

O índice não é guardado em cache: cada chamada lê os .gd (uns 30 mil linhas, ~0,3 s), monta
tudo na memória, regrava docs/indice/ se algo mudou e só então responde. Por isso nunca fica velho.
Sinônimos do jogo (inimigo = enemy...) ficam em docs/indice/sinonimos.json, não no código.
"""
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTAS = ["autoloads", "configs", "scenes", "scripts", "ui"]
SAIDA = RAIZ / "docs" / "indice"
LIMITE_ARQ = 15000        # bytes por arquivo gerado
LIMITE_COM = 150          # caracteres de comentário mostrados
TRIVIAL = 3               # função de até N linhas e sem comentário vai na linha de triviais
PARA_QUE = 200            # caracteres da descrição do arquivo

RE_FUNC = re.compile(r"^(\s*)(?:static\s+)?func\s+(\w+)\s*\(")
RE_CLASSE = re.compile(r"^(\s*)class\s+(\w+)\s*(?:extends\s+[\w\.\"/:]+)?\s*:")
RE_SINAL = re.compile(r"^signal\s+(\w+)\s*(\(.*\))?")
RE_CLASS_NAME = re.compile(r"^class_name\s+(\w+)")
RE_EXTENDS = re.compile(r"^extends\s+(.+)")


def ler(caminho):
    return caminho.read_bytes().decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n")


def recuo(s):
    n = 0
    for c in s:
        if c == "\t":
            n += 4
        elif c == " ":
            n += 1
        else:
            break
    return n


def limpa_com(s):
    s = s.strip().lstrip("#").strip()
    return "" if not re.search(r"\w", s) else s


def tira_comentario(linha):
    """(código, comentário) de uma linha, respeitando aspas."""
    asp = None
    for i, c in enumerate(linha):
        if asp:
            if c == "\\":
                continue
            if c == asp:
                asp = None
        elif c in "\"'":
            asp = c
        elif c == "#":
            return linha[:i], limpa_com(linha[i:])
    return linha, ""


def corta(s, n):
    s = " ".join(s.split())
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def analisa(caminho, rel):
    """Devolve dict do arquivo: linhas, desc, sinais, funcs [(ini, fim, nome, assinatura, comentario)]."""
    L = ler(caminho).split("\n")
    n = len(L)
    classe = extende = ""
    top = []
    topo_ok = True
    for ln in L[:40]:                      # descrição: primeiro bloco de comentário antes do código
        s = ln.strip()
        m = RE_CLASS_NAME.match(s)
        if m:
            classe = m.group(1)
            continue
        m = RE_EXTENDS.match(s)
        if m:
            extende = m.group(1).strip()
            continue
        if s.startswith("#"):
            t = limpa_com(s)
            if t:
                top.append(t)
        elif s == "":
            if top:
                break
        elif s.startswith(("@tool", "@icon", "@warning")):
            continue
        else:
            break
    desc = corta(" ".join(top), PARA_QUE) if top else ""
    if not desc:
        desc = "class_name %s" % classe if classe else ""
    if extende:
        desc = (desc + " [extends %s]" % extende).strip()
    sinais, funcs, classes = [], [], []
    pilha = []                              # (recuo, nome) das classes internas abertas
    i = 0
    while i < n:
        ln = L[i]
        s = ln.strip()
        if s == "" or s.startswith("#"):
            i += 1
            continue
        r = recuo(ln)
        while pilha and r <= pilha[-1][0]:
            pilha.pop()
        m = RE_SINAL.match(ln)
        if m:
            sinais.append(m.group(1) + (m.group(2) or ""))
        m = RE_CLASSE.match(ln)
        if m:
            nome = ".".join([p[1] for p in pilha] + [m.group(2)])
            classes.append((i + 1, nome))
            pilha.append((r, m.group(2)))
            i += 1
            continue
        m = RE_FUNC.match(ln)
        if m and (not pilha and r == 0 or pilha and r == pilha[-1][0] + 4):
            nome = ".".join([p[1] for p in pilha] + [m.group(2)])
            # assinatura: junta linhas até fechar o parêntese e achar o ':'
            j, texto, prof = i, "", 0
            ate = ""
            while j < n:
                cod, com_f = tira_comentario(L[j])
                texto += (" " if texto else "") + cod.strip()
                ate = (ate + " " + com_f).strip() if com_f else ate
                prof = 0
                asp = None
                for c in texto:
                    if asp:
                        if c == asp:
                            asp = None
                    elif c in "\"'":
                        asp = c
                    elif c in "([{":
                        prof += 1
                    elif c in ")]}":
                        prof -= 1
                if prof <= 0 and texto.rstrip().endswith(":") or (prof <= 0 and re.search(r"\)\s*(->\s*[^:]+)?:", texto)):
                    break
                j += 1
            j = min(j, n - 1)
            mm = re.search(r"\)\s*(?:->\s*[^:]+?)?\s*:", texto)
            assin = texto[: mm.end()].rstrip(":").strip() if mm else texto
            assin = re.sub(r"^(static\s+)?func\s+", lambda x: "static " if x.group(1) else "", assin)
            corpo_na_linha = bool(mm and texto[mm.end():].strip())
            # comentário em cima (bloco colado) ou ao lado da assinatura
            acima = []
            k = i - 1
            while k >= 0 and L[k].strip().startswith("#"):
                t = limpa_com(L[k])
                if t:
                    acima.append(t)
                k -= 1
            com = " ".join(reversed(acima)) or ate or ""
            # fim da função
            fim = j
            if not corpo_na_linha:
                k = j + 1
                while k < n:
                    t = L[k].strip()
                    if t and not t.startswith("#"):
                        if recuo(L[k]) <= r:
                            break
                        fim = k
                    k += 1
            funcs.append((i + 1, fim + 1, nome, assin, corta(com, 400)))
            i = j + 1
            continue
        i += 1
    return {"rel": rel, "linhas": n, "desc": desc, "classe": classe, "sinais": sinais,
            "funcs": funcs, "classes": classes}


def arquivos():
    out = []
    for p in PASTAS:
        for f in sorted((RAIZ / p).rglob("*.gd")):
            rel = f.relative_to(RAIZ).as_posix()
            if "/addons/" in "/" + rel:
                continue
            out.append((f, rel))
    return sorted(out, key=lambda x: x[1])


def grupo(rel):
    partes = rel.split("/")
    if partes[0] in ("scripts", "scenes") and len(partes) > 2:
        return "/".join(partes[:2])
    return partes[0] if len(partes) == 2 else "/".join(partes[:2])


def nome_arq(g):
    return g.replace("/", "_")


def linhas_arquivo(a):
    out = ["## %s (%d linhas)%s" % (a["rel"], a["linhas"], " — " + a["desc"] if a["desc"] else "")]
    if a["sinais"]:
        out.append("sinais: " + ", ".join(a["sinais"]))
    triv = []
    for ini, fim, nome, assin, com in a["funcs"]:
        if fim - ini + 1 <= TRIVIAL and not com:
            triv.append("%s:%d" % (nome, ini))
            continue
        item = "- %d-%d %s" % (ini, fim, corta(assin, 130))
        if com:
            item += " — " + corta(com, LIMITE_COM)
        out.append(item)
    if triv:
        out.append("- curtas (nome:linha): " + ", ".join(triv))
    return out


def lista_dados():
    """Linhas do dados.md: cada JSON de data/ (fora npcs e dialogue, só contados), para que serve e quem lê."""
    gds = []
    for f, rel in arquivos():
        gds.append((rel, ler(f)))
    pastas_resumo = {"npcs", "dialogue"}
    out = ["# Dados (data/)", "",
           "Arquivo, para que serve (campo `_doc`/`_nota` do próprio JSON) e quem o lê no código.", ""]
    resumo = {}
    itens = []
    for f in sorted((RAIZ / "data").rglob("*.json")):
        rel = f.relative_to(RAIZ).as_posix()
        pasta = rel.split("/")[1] if rel.count("/") > 1 else ""
        if pasta in pastas_resumo:
            resumo[pasta] = resumo.get(pasta, 0) + 1
            continue
        itens.append((rel, f))
    for rel, f in itens:
        doc = ""
        try:
            d = json.loads(ler(f))
            if isinstance(d, dict):
                v = d.get("_doc", d.get("_nota", ""))
                doc = " ".join(v) if isinstance(v, list) else str(v)
        except ValueError:
            doc = "(JSON inválido)"
        base = rel.split("/")[-1]
        leem = [g for g, t in gds if base in t or rel in t]
        out.append("- %s — %s — lê: %s" % (rel, corta(doc, 140) if doc else "sem descrição no arquivo",
                                          ", ".join(leem[:4]) + ("…" if len(leem) > 4 else "") if leem else "nenhum .gd cita o nome"))
    for p, c in sorted(resumo.items()):
        leem = [g for g, t in gds if "data/%s" % p in t]
        out.append("- data/%s/ (%d arquivos) — lê: %s" % (p, c, ", ".join(leem[:4]) if leem else "?"))
    return "\n".join(out) + "\n"


def monta(analises):
    """{nome_do_arquivo: texto} de docs/indice/ (sem sinonimos.json, que é escrito à mão)."""
    grupos = {}
    for a in analises:
        grupos.setdefault(grupo(a["rel"]), []).append(a)
    saida = {}
    readme = ["# Índice do código (gerado por tools/indice_codigo.py; não edite)", "",
              "Procure com `python tools/indice_codigo.py busca <palavras>`. Abra o arquivo abaixo só para ver uma pasta inteira. "
              "Formato: `- inicio-fim assinatura — comentário`; `static` marcado; `curtas` = funções de até %d linhas sem comentário." % TRIVIAL, ""]
    for g in sorted(grupos):
        cab = ["# %s" % g]
        corpos = []                         # cada item: lista de linhas de um arquivo
        for a in grupos[g]:
            corpos.append(linhas_arquivo(a))
        partes, atual = [], list(cab)
        tam = len("\n".join(atual).encode())
        for bloco in corpos:
            cabeca = bloco[0]
            for ln in bloco:
                if tam + len(ln.encode()) + 1 > LIMITE_ARQ and len(atual) > 1:
                    partes.append(atual)
                    atual = list(cab) + ([cabeca + " (continua)"] if ln is not cabeca else [])
                    tam = len("\n".join(atual).encode())
                atual.append(ln)
                tam += len(ln.encode()) + 1
        partes.append(atual)
        nomes = []
        for k, p in enumerate(partes):
            nm = "%s%s.md" % (nome_arq(g), "" if len(partes) == 1 else "_%d" % (k + 1))
            saida[nm] = "\n".join(p) + "\n"
            nomes.append(nm)
        grandes = sorted(grupos[g], key=lambda a: -len(a["funcs"]))[:6]
        readme.append("- `%s` — %d arquivos .gd, %d funções: %s" % (
            ", ".join(nomes), len(grupos[g]), sum(len(a["funcs"]) for a in grupos[g]),
            ", ".join(Path(a["rel"]).stem for a in grandes)))
    readme.append("- `dados.md` — os JSON de `data/`: para que serve cada um e quem o lê")
    readme.append("- `sinonimos.json` — palavras do jogo que a busca trata como a mesma coisa (edite à mão)")
    saida["README.md"] = "\n".join(readme) + "\n"
    saida["dados.md"] = lista_dados()
    return saida


def sincroniza(saida, escrever):
    """Compara com docs/indice/; grava se escrever. Devolve lista de diferenças."""
    difs = []
    SAIDA.mkdir(parents=True, exist_ok=True)
    for nm, txt in saida.items():
        p = SAIDA / nm
        if not p.exists() or ler(p) != txt:
            difs.append(nm)
            if escrever:
                p.write_bytes(txt.encode("utf-8"))
    for p in SAIDA.glob("*.md"):
        if p.name not in saida:
            difs.append(p.name)
            if escrever:
                p.unlink()
    return difs


# ---------------------------------------------------------------- busca
PARADAS = set("o a os as de do da dos das em no na nos nas um uma e ou que quem onde como qual quais se para por com ao "
              "é eh sao são the of to in is quando mata esta isso aqui".split())


def dobra(s):
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


def palavras(s):
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", s)
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", s)
    return [w for w in re.split(r"[^a-z0-9]+", dobra(s)) if w]


def raiz(w):
    """Raiz grosseira: tira plural, 'r' do infinitivo e a vogal final (nasce/nascer/nasceu -> nasc)."""
    if len(w) > 4 and w.endswith("s"):
        w = w[:-1]
    if len(w) > 4 and w.endswith("r"):
        w = w[:-1]
    if len(w) > 3 and w[-1] in "aeoi":
        w = w[:-1]
    return w[:6]


def sinonimos():
    p = SAIDA / "sinonimos.json"
    mapa = {}
    if p.exists():
        for grupo_ in json.loads(ler(p)).get("grupos", []):
            rs = {raiz(w) for t in grupo_ for w in palavras(t)}
            for r in rs:
                mapa.setdefault(r, set()).update(rs)
    return mapa


def busca(analises, consulta, limite=20):
    sin = sinonimos()
    q = []
    for w in palavras(" ".join(consulta)):
        if w in PARADAS:
            continue
        r = raiz(w)
        q.append((r, {x: 0.6 for x in sin.get(r, ())} | {r: 1.0}))
    if not q:
        return []
    docs = []                               # (campos ponderados, a, func)
    for a in analises:
        arq = {raiz(w) for w in palavras(Path(a["rel"]).stem + " " + a["rel"].rsplit("/", 1)[0])}
        desc = {raiz(w) for w in palavras(a["desc"])}
        for f in a["funcs"]:
            nome = {raiz(w) for w in palavras(f[2])}
            com = {raiz(w) for w in palavras(f[3] + " " + f[4])}
            docs.append((nome, com, arq, desc, a, f))
    N = len(docs)
    df = {}
    for nome, com, arq, desc, a, f in docs:
        for r in nome | com | arq | desc:
            df[r] = df.get(r, 0) + 1
    res = []
    for nome, com, arq, desc, a, f in docs:
        total, achou = 0.0, 0
        for r, alvos in q:
            melhor = 0.0
            for alvo, peso in alvos.items():
                idf = math.log(1 + N / (1 + df.get(alvo, 0)))
                for campo, pc in ((nome, 4.0), (com, 1.6), (arq, 2.0), (desc, 0.7)):
                    if alvo in campo:
                        melhor = max(melhor, peso * pc * idf)
            if melhor:
                achou += 1
            total += melhor
        if achou:
            total *= (achou / len(q)) ** 2          # quem casa mais palavras sobe
            if f[1] - f[0] + 1 <= TRIVIAL and not f[4]:
                total *= 0.8
            res.append((-total, a["rel"], f[0], f))
    res.sort()
    out = []
    for _, rel, ini, f in res[:limite]:
        s = "%s:%d %s" % (rel, ini, f[2])
        if f[4]:
            s += " — " + corta(f[4], LIMITE_COM)
        out.append(s)
    return out


def tudo():
    return [analisa(f, rel) for f, rel in arquivos()]


def main(argv):
    if argv and argv[0] == "--confere":
        difs = sincroniza(monta(tudo()), False)
        if difs:
            print("docs/indice/ desatualizado: " + ", ".join(difs))
            return 1
        print("docs/indice/ em dia")
        return 0
    if argv and argv[0] == "gera":
        difs = sincroniza(monta(tudo()), True)
        print("regravados: %d" % len(difs))
        return 0
    if argv and argv[0] == "busca" and len(argv) > 1:
        an = tudo()
        sincroniza(monta(an), True)
        for ln in busca(an, argv[1:]):
            print(ln)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
