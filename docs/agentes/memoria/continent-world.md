---
name: continent-world
description: Mundo do jogo virou continente procedural 2048x1600 (gen_continent.py); vilas só marcadas, sem casas; decisões de visual de bioma/caminho
metadata:
  type: project
---
Desde 2026-12-16 o mundo é o continente de tools/world/gen_continent.py (esquema em tools/world/continent.json, baseado numa imagem de referência do usuário cujos nomes/cores são só esquema). Saída world_data/continent/ (map1 do Tiled não é mais usado pelo jogo). Usuário escolheu 2048x1600 e "gerar tudo do zero" (não reaproveitar o mapa antigo).

- Cidades/vilas: só marcadas, exceto as com `"build": true` no continent.json (Brasa virou cidade 64x52 tiles com casas do pack, 2026-12-16). Ver [[town-buildings-rules]].
- Cada bioma tem **textura própria** (tools/tiles/biome_textures.py → images/TilesetGrass/biomes_world.png), nunca grama recolorida.
- Caminho de **pedra só dentro de vilas/cidades**; estradas fora são terra batida no material do bioma (trail.bin).
- Python do gerador: .venv/ do projeto (numpy+scipy).

**Why:** pedidos explícitos do usuário nesta sessão.
**How to apply:** ao mexer no mapa, rodar `.venv/bin/python tools/world/gen_continent.py`; manter essas regras visuais. Ver [[npc-system-split]].
