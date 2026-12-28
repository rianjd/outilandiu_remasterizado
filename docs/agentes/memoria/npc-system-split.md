---
name: npc-system-split
description: Sistema de NPCs - outra IA gera dados (data/npcs, data/dialogue); eu só faço o código funcionar; NPCs todos scriptados
metadata:
  type: project
---
Divisão decidida pelo usuário em 2026-12-15: outra IA escreve as falas (data/dialogue/) e cria os NPCs (data/npcs/*.json, ~7 mil, vilas + race_*.json). Eu só ajusto o código (NpcManager, VillagerNpc, DialogueBox, NpcNav, NpcRoutine) para carregar/spawnar o que vier. Problemas de conteúdo eu listo para o usuário repassar, não reescrevo os dados.

Todos os NPCs são "scriptados": cada um tem casa e lugares fixos nos dados; não existe NPC aleatório. O código só varia o ponto exato em volta do lugar (espalhar).

**Why:** o usuário trabalha com duas IAs em paralelo; mexer nos dados dela gera conflito.
**How to apply:** nunca gerar/editar data/npcs ou data/dialogue; código deve aceitar ids/formatos variados (ex.: race files usam "vale"/"porto" e as vilas "vale_lua"/"porto_sal"). Ver [[pack-art-direction]] para o lado visual.
