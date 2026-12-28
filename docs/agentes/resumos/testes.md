# Testes rápidos (28/12) — cópia `testes`, sem commit
## Pronto
- `--fixed-fps 60` (com `--headless`) vale: partes do Smoke levam 7-22 s (antes: o inteiro passava de 5 min e estourava 4,5 GB).
- Relógio de parede no teste trocado por relógio do jogo (`_agora_ms()` em tests/smoke.gd): `_test_golpes` e a espera da poção. O resto (`Time.get_ticks_*` no jogo: acuado, rebrote) não mudou.
- Smoke em partes: `--parte=a,b` (vazio = tudo). Mudo (`_mudo`) = roda só para montar estado, sem contar. Partes: corpos, mundo (chunks, nav, água, árvore, roça, streaming, colisão, mapa, sono), combate, npcs (1ª metade de `_check_npcs` + vilas), missoes (2ª metade; roda a 1ª muda), hold, e uma por arquivo de regras: `regras-<memoria_regras|conversa_regras|fluxo_regras|lacos_regras|povos_regras|povos_vida|reencarnacao_regras>`.
- `python3 tools/testes.py [mudou|tudo|lista|<parte>...]`, tabela em `tests/partes.json` (parte -> cena/arg/pico; pasta/arquivo -> partes; sem regra roda tudo). Uma parte por vez, trava `/tmp/claude-1000/godot.lock` solta entre partes, teto systemd 1,3x o pico, `--saves-dir` temporário.
- Estado que a parte seguinte herdava: o arco vinha de `_check_gear` (corpos); agora `combate` pega o arco sozinho (+1 linha).
## Números (esta máquina, Smoke por parte, 1 rodada cada)
dados: TOTAL 0 (rodou a parte) | corpos 295 OK 8s 1,6GB | mundo 92 10s 1,8GB | combate 115 17s 1,7GB | npcs 80 13s 2,7GB | missoes 109 167s 2,5GB | hold 14 9s 2,0GB | memoria 45 | conversa 37 | lacos 23 | povos 82 3,0GB | povos-vida 158 22s | reencarnacao 52 | fluxo: ver abaixo. Soma sem fluxo = 1102 OK, 0 falhas (referência de 25/12: 1046, mais o que entrou depois).
## Não separou / problemas
- `regras-fluxo_regras` morre (137/-9) a 4,5 GB depois de 6 OK, sozinha: provável vazamento do jogo/teste em `quem()` -> `mgr.force_spawn` (tests/fluxo_regras.gd:23), NPCs com corpo carregados sem liberar. Não investiguei. Faltam os checks dela na soma.
- `missoes` levava 167 s por causa do `OS.execute` de tools/check_dados.py (3 min sozinho). Saiu do Smoke: parte própria `dados` (Python, sem Godot; ligada a data/). Conserto sem mudar o resultado: `paleta` lia cada folha PNG de novo por espécie (cache por arquivo) e `cita` recompilava regex por nome (lru_cache). 171 s -> ~80 s (resto: leitura de 973 PNGs, np.unique). Falta rodar `missoes` de novo, agora sem os 167 s; não rodei.
- Memória no Smoke inteiro (modo antigo, RSS): 357 OK 1,7 GB; 475 OK 1,8; 552 OK 2,2 GB; coordenador viu 5,3 GB aos 753. Só cresce (não há troca de cena no Smoke). Cada parte sozinha fica em 1,6-3 GB.
## Pendências (cortadas por pedido)
- Rodar partes em paralelo (`--max=N`, escrito, NÃO testado). Assinatura "já passou" (`--assinatura`, NÃO testada). Atualizar pico sozinho (`--pico`, NÃO testado). `tudo` e as outras cenas (Capital, Colisoes...) NÃO rodados: o critério de falha delas é `[FAIL]` + código de saída.
- Fluxo: não investigado; teto maior só se houver memória livre (partes.json pico_mb). Corrigir fluxo (memória). Rodar `mundo/npcs/missoes/corpos` de novo depois (só mudaram `combate` e a espera da poção depois da rodada).
## Não precisa ler
tests/smoke.gd fora dos trechos com `_quer(`/`_mudo`; o modo antigo (parede) não foi repetido.
