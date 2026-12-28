---
name: git-two-machines
description: Projeto agora é git (origin GitHub rianjd/outilandiu_remasterizado); usuário trabalha em casa (Windows) e aqui (Linux) — dar pull antes de mexer
metadata:
  type: project
---

O projeto é um repositório git: `origin` = https://github.com/rianjd/outilandiu_remasterizado.git, branch `main`. O usuário alterna entre duas máquinas, cada uma com sua sessão do Claude:

- **Casa (Windows):** máquina forte; o usuário disse em 2026-12-23 que aqui "pode abusar nos recursos". Godot em `C:/Users/rianj/Godot/Godot_v4.6.3-stable_win64_console.exe`.
- **Trabalho (Linux, 14 GB):** as cópias dos agentes ficam em `~/.cache/outilandiu-agentes` (branches `criaturas` e `relacoes`), fora do GitHub até alguém enviar.

**Why:** memória do Claude e branches de agente não viajam com o git; em 2026-12-23 o usuário trouxe a memória do trabalho para casa num zip, e a sessão de casa passou a continuar o trabalho daquela.
**How to apply:** no começo, `git fetch` + `git pull --ff-only` e ler "PAROU AQUI" no TODO.md e `docs/agentes/PASSAGEM.md`. Commit/push só quando ele pedir. Antes de retomar criaturas ou relações, conferir se os branches já chegaram, para não refazer. O graphify de casa (0.9.131) é mais novo que o do cache no git (0.9.95): `graphify update .` troca uns 2.700 arquivos de cache; combinar as versões antes de commitar isso. Ver [[hand-tracking-method]].
