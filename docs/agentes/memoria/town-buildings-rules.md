---
name: town-buildings-rules
description: Regra fundamental de cidades: casa nunca em cima de rua/caminho; casas geradas no gen_continent com porta e morador
metadata:
  type: feedback
---
Casa NUNCA pode ficar em cima de rua ou caminho (nem o telhado/sprite inteiro) — o usuário chamou de "regra fundamental" (2026-12-16). Caminho da porta também não pode passar por baixo de outra casa.

**Why:** viu casas sobre a rua no primeiro layout de Brasa e reclamou.
**How to apply:** ao gerar/alterar cidades (tools/world/gen_continent.py `towns()`/`_build_town`/`_door_route`), checar o sprite inteiro + margem contra a rua e rotear o caminho da porta contornando casas (BFS); validar no fim que nenhuma casa cobre caminho. Cidades com `"build": true` no continent.json recebem casas; NPCs moram na casa mais perto (home = porta). Ver [[continent-world]].
