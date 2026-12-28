---
name: permadeath-reincarnation
description: Mecânica decidida (2026-12-17): morte permanente, reencarnação aleatória obrigatória, legado do herói morto no mundo (fofoca, itens espalhados com moradores)
metadata:
  type: project
---

Mecânica de morte decidida pelo usuário em 2026-12-17 (ainda NÃO implementada):

- Morrer é permanente: o personagem acabou.
- O jogador é obrigado a reencarnar, aleatoriamente (espécie/vila sorteadas, como na lore de [[outilandiu-species-design]]).
- Se voltar onde morreu, pode encontrar NPCs falando do herói morto (usar a matriz WorldMemory + PlayerLog, que registra tudo o que o jogador fez).
- Os itens do morto ficam com moradores da vila; o jogador precisa perguntar a cada um onde foi parar cada coisa (fofoca/paradeiro, como `person_where`). Alguns itens somem para sempre.

**Why:** pilar de mundo vivo: o mundo lembra do personagem anterior; o log completo do jogador existe para isso.
**How to apply:** ao mexer em morte, save, reencarnação, PlayerLog/WorldDirector ou falas sobre o jogador, seguir isso. Hoje "player_down" só registra a queda; a morte ainda não é permanente. Falas novas (sobre o herói morto, itens) são da outra IA: escrever prompt em docs/prompts/, não editar data/.
