#!/usr/bin/env python3
"""Roda os testes do jogo por partes. Uso:
  python tools/testes.py                 # mudou (padrão): só as partes ligadas ao que mudou no git
  python tools/testes.py tudo            # todas as partes e as outras cenas (antes de entrar na main)
  python tools/testes.py smoke-npcs ...  # só essas
  python tools/testes.py lista           # nomes das partes
Opções: --de-novo (ignora a assinatura), --max=N (processos ao mesmo tempo), --godot=CAMINHO.
Tabela das partes: tests/partes.json. Assinatura (parte que já passou com os mesmos arquivos não repete)
fica em ~/.cache/outilandiu-testes/, fora do git."""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TABELA = RAIZ / "tests" / "partes.json"
CACHE = Path.home() / ".cache" / "outilandiu-testes"
LOCK = Path("/tmp/claude-1000/godot.lock")
FOLGA_OOM_MB = 2300      # abaixo disto livre, o earlyoom começa a derrubar programas
RESERVA_MB = 1200        # memória que fica livre para o resto da máquina
SEM_CONTEUDO = ("images/", "audio/", "assets_src/", "graphify-out/", "docs/", ".venv", "build/")


def sh(*a):
    return subprocess.run(a, cwd=RAIZ, capture_output=True, text=True).stdout


def tabela():
    return json.loads(TABELA.read_text(encoding="utf8"))


def todas(t):
    d = {n: {"cena": c} for n, c in t["outras"].items()}
    d.update(t["partes"])
    return d


def achar_godot(arg):
    for c in (arg, os.environ.get("GODOT"), shutil.which("godot"), shutil.which("godot4"),
              str(Path.home() / ".local/bin/godot"), "C:/Users/rianj/Godot/Godot_v4.6.3-stable_win64_console.exe"):
        if c and (Path(c).exists() or shutil.which(c)):
            return c
    sys.exit("Godot não achado: defina GODOT")


def disponivel_mb():
    try:
        for l in open("/proc/meminfo"):
            if l.startswith("MemAvailable"):
                return int(l.split()[1]) // 1024
    except OSError:
        pass
    return 10 ** 6       # sem /proc: não limita


def mudou():
    saida = sh("git", "diff", "--name-only", "HEAD") + sh("git", "ls-files", "-o", "--exclude-standard")
    return [l.strip() for l in saida.splitlines() if l.strip()]


def partes_de(arquivos, t):
    alvo = set()
    for f in arquivos:
        rg = [(k, v) for k, v in t["ligacoes"].items() if f.startswith(k)]
        if not rg:
            return set(todas(t))          # sem regra: tudo
        for _, v in rg:
            alvo.update(v)
    return alvo


def assinatura():
    """sha1 do conteúdo dos arquivos do jogo (tamanho+data nos pesados)."""
    h = hashlib.sha1()
    for f in sorted(sh("git", "ls-files", "-c", "-o", "--exclude-standard").splitlines()):
        p = RAIZ / f
        if not p.is_file() or f.startswith(("docs/", "graphify-out/", "tools/", "assets_src/")):
            continue
        h.update(f.encode())
        if f.startswith(SEM_CONTEUDO):
            st = p.stat()
            h.update(b"%d" % st.st_size)
        else:
            h.update(p.read_bytes())
    return h.hexdigest()


def pico_do(marca, fim, pico):
    """thread: lê o RSS do processo godot cuja linha de comando tem `marca`."""
    while not fim.is_set():
        if not os.path.isdir("/proc"):
            return
        for d in os.listdir("/proc"):
            if not d.isdigit():
                continue
            try:
                if marca.encode() not in open(f"/proc/{d}/cmdline", "rb").read() or not open(f"/proc/{d}/comm").read().startswith("godot"):
                    continue
                for l in open(f"/proc/{d}/status"):
                    if l.startswith("VmRSS"):
                        pico[0] = max(pico[0], int(l.split()[1]) // 1024)
            except OSError:
                pass
        fim.wait(2)


def roda(nome, cfg, godot, res):
    saves = tempfile.mkdtemp(prefix="outilandiu-saves-")
    cmd = []
    if cfg.get("script"):      # parte em Python, sem Godot; termina no "TOTAL" (0 = sem erro)
        t0 = time.time()
        venv = RAIZ / ".venv/bin/python"      # tem numpy e PIL
        r = subprocess.run([str(venv) if venv.exists() else sys.executable, "-I", str(RAIZ / cfg["script"])], cwd=RAIZ, capture_output=True, text=True, errors="replace", timeout=600)
        linhas = (r.stdout + r.stderr).splitlines()
        res[nome] = dict(ok=0 if r.returncode else 1, falhas=linhas[-8:] if r.returncode else [], tempo=time.time() - t0, pico=0, cod=r.returncode, fim=True)
        return
    teto = int(max(cfg.get("pico_mb", 3500) * 1.3, 3000))
    if shutil.which("systemd-run") and Path("/tmp/claude-1000").exists():
        cmd += ["systemd-run", "--user", "--scope", "-q", "-p", f"MemoryMax={teto}M", "-p", "MemorySwapMax=0", "choom", "-n", "1000", "--"]
    cmd += [godot, "--headless", "--fixed-fps", "60", "--path", str(RAIZ), f"res://tests/{cfg['cena']}.tscn", "--"]
    if cfg.get("arg"):
        cmd.append(cfg["arg"])
    cmd.append(f"--saves-dir={saves}")
    pico, fim = [0], threading.Event()
    th = threading.Thread(target=pico_do, args=(saves, fim, pico), daemon=True)
    th.start()
    t0 = time.time()
    trava = None
    if LOCK.parent.exists():       # solta entre uma parte e outra: outro agente pode usar
        import fcntl
        trava = open(LOCK, "a")
        fcntl.flock(trava, fcntl.LOCK_EX)
        t0 = time.time()
    try:
        for vez in range(3):
            r = subprocess.run(cmd, cwd=RAIZ, capture_output=True, text=True, timeout=600, errors="replace")
            saida, cod = r.stdout + r.stderr, r.returncode
            if cod != -15 or vez == 2:
                break
            # o earlyoom derrubou por falta de memória: não é falha do teste. Espera sobrar e repete do zero
            print(f"{nome}: sem memória, espero e repito", flush=True)
            fim_espera = time.time() + 300
            while disponivel_mb() < cfg.get("pico_mb", 3500) + FOLGA_OOM_MB and time.time() < fim_espera:
                time.sleep(3)
            shutil.rmtree(saves, ignore_errors=True)
            os.makedirs(saves)
            t0 = time.time()
    except subprocess.TimeoutExpired:
        saida, cod = "TIMEOUT", -9
    fim.set()
    if trava:
        trava.close()
    shutil.rmtree(saves, ignore_errors=True)
    linhas = saida.splitlines()
    ok = sum(1 for l in linhas if l.startswith("[OK]"))
    falhas = [l for l in linhas if l.startswith(("[FAIL]", "SCRIPT ERROR")) or "FALHA" in l[:12]]      # erro de script para o teste no meio
    res[nome] = dict(ok=ok, falhas=falhas, tempo=time.time() - t0, pico=pico[0], cod=cod,
                     fim=any(("FIM" in l or "TOTAL" in l) for l in linhas[-6:]) or cod == 0)
    if cod != 0 and not falhas:
        res[nome]["falhas"] = linhas[-3:] or ["sem saída"]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opc = dict(a[2:].split("=", 1) if "=" in a else (a[2:], True) for a in sys.argv[1:] if a.startswith("--"))
    t = tabela()
    tod = todas(t)
    modo = args[0] if args else "mudou"
    if modo == "lista":
        print("\n".join(tod))
        return
    if modo == "tudo":
        sel = list(tod)
    elif modo == "mudou":
        arq = mudou()
        sel = [n for n in tod if n in partes_de(arq, t)] if arq else []
        print(f"mudou: {len(arq)} arquivo(s) -> {len(sel)} parte(s)")
    else:
        sel = args
        ruim = [n for n in sel if n not in tod]
        if ruim:
            sys.exit(f"parte desconhecida: {ruim}")
    CACHE.mkdir(parents=True, exist_ok=True)
    arq_ass = CACHE / (hashlib.sha1(str(RAIZ).encode()).hexdigest()[:10] + ".json")
    feito = json.loads(arq_ass.read_text()) if arq_ass.exists() else {}
    ass = assinatura() if opc.get("assinatura") else ""
    if opc.get("assinatura") and not opc.get("de-novo"):   # ainda não validado: fica atrás de --assinatura
        pulo = [n for n in sel if feito.get(n) == ass]
        if pulo:
            print("já passaram com os mesmos arquivos (--de-novo força): " + ", ".join(pulo))
        sel = [n for n in sel if n not in pulo]
    if not sel:
        print("nada a rodar")
        return
    godot = achar_godot(opc.get("godot"))
    maximo = int(opc.get("max", 1))      # paralelo ainda não validado: --max=N
    pendentes = sorted(sel, key=lambda n: -tod[n].get("pico_mb", 3500))
    res, vivos = {}, []
    try:
        while pendentes or vivos:
            vivos = [(n, th) for n, th in vivos if th.is_alive()]
            usado = sum(tod[n].get("pico_mb", 3500) for n, _ in vivos)
            if pendentes and len(vivos) < maximo and (not vivos or usado + tod[pendentes[0]].get("pico_mb", 3500) + RESERVA_MB <= disponivel_mb() + usado):
                n = pendentes.pop(0)
                th = threading.Thread(target=roda, args=(n, tod[n], godot, res))
                th.start()
                vivos.append((n, th))
                continue
            time.sleep(1)
    except KeyboardInterrupt:
        print("interrompido: partes sem resultado contam como falha")
    finally:
        pass
    falhou = False
    print(f"{'parte':16} {'OK':>5} {'falhas':>6} {'tempo':>7} {'pico':>7} {'cod':>4}")
    for n in sel:
        r = res.get(n)
        if not r:
            print(f"{n:16} sem resultado (conta como falha)")
            falhou = True
            continue
        bad = bool(r["falhas"]) or r["cod"] != 0 or not r["fim"]
        falhou = falhou or bad
        print(f"{n:16} {r['ok']:5d} {len(r['falhas']):6d} {r['tempo']:6.0f}s {r['pico']:5d}MB {r['cod']:4d}")
        for l in r["falhas"][:15]:
            print("    " + l[:200])
        if not bad and opc.get("assinatura"):
            feito[n] = ass
        if r["pico"] and n in t["partes"]:
            t["partes"][n]["pico_mb"] = r["pico"]
    if opc.get("pico"):
        TABELA.write_text(json.dumps(t, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    if opc.get("assinatura"):
        arq_ass.write_text(json.dumps(feito))
    soma = sum(r["ok"] for n, r in res.items() if t["partes"].get(n, {}).get("cena") == "Smoke")
    print(f"soma OK das partes do Smoke: {soma}")
    sys.exit(1 if falhou else 0)


if __name__ == "__main__":
    main()
