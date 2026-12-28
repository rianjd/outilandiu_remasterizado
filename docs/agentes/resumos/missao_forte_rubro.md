# Forte Rubro, "Visita come primeiro" (NO JOGO na cópia `forte_rubro`, branch rubro_jogo, 28/12)
## Pronto
- Missão ligada (`_ativas.json`). panela -> fome -> tigela -> nome -> `nome_dito` / `queimado`, por interação e por conversa. `agua_acesa` segue desligada.
- Roda no centro [-24,104] de `sangue` (terra da praça, ao sul do totem). Peças em `cenario.json` (folha roda_rubro): inteira x partida por `rubro_nome_dito`; tigela por `quest_visited tigela`. Pegadas geradas.
- Visita garantida: `events.json` "visitantes" com `id`, `missao`, `nome`, `species`, `sex`, `age`, `at`+`off`; opcionais `role`, `role_label`, `flags` (no NPC), `liga` (world_flags enquanto presente e viva), `when` (world_flags/knows/quest_*).
  `WorldDirector._garantidos` (a cada 1 s): várias ao mesmo tempo; `when` falso = sai na hora; missão acabada ou morte = sai na virada do dia. Evento do mundo não mata (`_protected`, `_prune_actors`).
  Sentado: `NpcDef.assento` (bloco "assento", "parado"), sem rotina, aparece direto no lugar.
- Para a cova de Ravendell: mais duas linhas em "visitantes", cada uma com seu `id`, `missao` e `when`. Nada de código.
- Grava: world_event `stranger_arrived` na 1ª chegada; o resto é o da missão (interact, world_flags, q_rubro_mem_*).
## Consertos no caminho
- Nó `nome` não tinha `"complete": "any"`: a interação não terminava a missão.
- Visitante de outra raça saía com o corpo do morador-molde (valia também para o carroceiro brennan).
## Testes
- rubro 72/0, pedra 60/0, mina 84/0, smoke-npcs 80/0, smoke-missoes 105/3 (os 3 de "memória" já falham sem estas mudanças). check_dados e check_dialogos 0.
- `python3 -B tools/testes.py rubro` (tests/rubro_missao.gd; liga todas as missões).
## Falta / limites
- historia: o assunto `velho_de_pena` (vila sangue) pode sair da boca do próprio Ossel; juntar `not_flag velho_da_roda` no `requer` se o campo aceitar.
- Ossel em pé (não há arte de sentar no chão). Sem prato na mão ao servir (anim "plant").
- Monstro pode matá-lo (só evento do mundo está barrado).
## Não reler
tools/world/pecas_forte_rubro.py, visita_come_primeiro.json inteiro.
