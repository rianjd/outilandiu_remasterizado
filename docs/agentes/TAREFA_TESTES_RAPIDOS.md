# TESTES RÁPIDOS (usuário, 2026-12-28)
**Quem faz:** `codigo` (Sonnet). "tô achando muito demorado e cada vez tem mais teste."
Medido em 28/12: o Smoke usa 36% de um núcleo (espera o relógio), tem 22 esperas em segundos, 2.721 linhas e carrega o mundo inteiro. Cada teste com mundo gasta de 2 a mais de 4 GB.

## O que fazer
1. **Sem esperar o relógio:** `--fixed-fps 60` com `--headless`, para simular os mesmos 60 quadros por segundo o mais rápido possível. Provar que dá o mesmo resultado: mesmo número de OK e de falhas do modo antigo. O que depender do relógio de parede (`Time.get_ticks_*`, thread que carrega) se corrige no teste, esperando a condição com limite em quadros, e não segundos fixos.
2. **Dividir o Smoke em partes** independentes (ex.: mundo, npcs, conversa, missões, combate, casa e fazenda, save), cada uma rodando sozinha e em qualquer ordem. O mesmo `smoke.gd` com `--parte=<nome>`, ou um arquivo por parte com a base comum. Nenhuma checagem se perde: a soma dos OK das partes é igual à do inteiro.
3. **Um comando para tudo:** `python tools/testes.py`
   - `mudou` (o padrão): vê no git o que mudou e roda só as partes ligadas àqueles arquivos, por uma tabela em dados (`tests/partes.json`: pasta ou arquivo → partes). Arquivo sem regra roda tudo.
   - `tudo`: todas as partes e as outras cenas de teste; usado uma vez, antes de entrar na `main`.
   - `<parte> ...`: só essas.
   - Roda ao mesmo tempo quantas couberem na memória livre (o pico de cada parte fica anotado e é atualizado), sempre com `--saves-dir` próprio e temporário. No PC do trabalho, usa a trava `/tmp/claude-1000/godot.lock` e o teto de memória do `systemd-run`, se existirem; no Windows de casa, funciona sem eles. O caminho do Godot vem de `GODOT` ou do que achar.
   - Parte que já passou com exatamente os mesmos arquivos não roda de novo (assinatura guardada fora do git). `--de-novo` força.
   - Mostra uma linha por parte: nome, OK, falhas, tempo, pico, código de saída; das falhas, só as linhas delas. Interrompido ou sem resultado conta como falha.

## Não mudar
Código do jogo, fora um gancho mínimo se for inevitável (dizer qual). Nenhuma checagem é apagada nem afrouxada para ficar rápida.

## Entregar
Tabela antes e depois (tempo do Smoke, de cada parte e de `tudo`), prova de que o número de OK é o mesmo, e o texto que troca o parágrafo de testes de `REGRAS.md`.
