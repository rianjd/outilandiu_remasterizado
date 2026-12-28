---
name: art-from-existing-assets
description: Nunca inventar arte do nada; montar a partir das texturas/tiles já existentes no projeto
metadata:
  type: feedback
---
Arte nova (cenário, construções, interiores) tem que sair das texturas e tiles que já existem no projeto (ex.: pedra = célula "rock" de images/TilesetGrass/biomes_world.png; pack em images/pack/), não desenhada do zero em código.

**Why:** 2026-12-18 desenhei a mina (rochas, chão, rachaduras) do zero; o usuário disse "use a textura de pedra já existente no tile" e "nunca crie algo do nada assim".
**How to apply:** antes de desenhar, procurar a textura/peça existente e recortar/compor/sombrear a partir dela; só inventar o que não existe, e dizer o que foi inventado. Ver [[pack-art-no-outlines]].
