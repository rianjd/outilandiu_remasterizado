---
name: mechanics-log-matrix-first
description: Regra do usuário: antes de qualquer mecânica nova, definir como ela entra no registro do jogador (PlayerLog) e na matriz (WorldMemory)
metadata:
  type: feedback
---

Antes de implementar qualquer mecânica, ver e decidir como ela se comporta com os logs e a matriz:
- que eventos grava na matriz (`WorldMemory.record` / `NpcManager.record_event`), com testemunhas e alcance (`spread`);
- o que entra no registro do jogador (`PlayerLog`; o espelho `from_world` já copia os eventos de matriz do jogador);
- como os NPCs vão saber e reagir (ctx `remembers`/`saw`, `_village_event`, falas);
- e se o `WorldDirector` precisa simular algo disso.

**Why:** o usuário quer um mundo vivo que lembra de tudo: log completo do jogador, fofoca, legado após a morte ([[permadeath-reincarnation]]).
**How to apply:** em todo plano de mecânica, incluir uma linha "Log/matriz:" e implementar esses registros junto. Testar no smoke que o evento aparece na matriz e no PlayerLog.

Regra extra (2026-12-18): sempre conferir pelas tags (known_people/knows/quest) se o que o diálogo ou o mundo oferece bate com o que o jogador realmente ouviu/viu. Ex.: achar a mina sozinho revelou Brida sem ninguém citar. **How to apply:** ao mexer em missão/fala, rastrear de onde vem cada pessoa/fato oferecido ao jogador e testar no smoke.
