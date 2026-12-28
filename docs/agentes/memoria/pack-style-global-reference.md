---
name: pack-style-global-reference
description: Objetos do mapa seguem como REGRA o estilo dos assets do pack (casas enxaimel, árvores, ruínas, muros de tijolo areia); arte externa é convertida p/ esse padrão
metadata:
  type: feedback
---
Os assets que já existem no pack (casas enxaimel com telhado colorido, árvores, ruínas/estátuas/portal de pedra, muros/arcos de tijolo cor areia) são a referência global de estilo para TODO objeto do mapa. Nada criado do zero; arte de fora (ex.: folha de casas pintada com contorno preto) é convertida para esse padrão.

**Why:** usuário mandou as referências em 2026-12-18 dizendo "referencia global de estilo que deve ser seguido como REGRA para objetos do mapa, nada criado do 0".

**How to apply:** ao converter/compor objeto: sem contorno preto, paleta tirada desses assets, densidade de pixel igual (1px real, não pixel 2x), luz top-left. Ver [[art-from-existing-assets]], [[pack-art-no-outlines]].

Regra (2026-12-18): franja de grama só existe no pé dos objetos, nunca por cima de pedra. Transição rocha→grama = pedrinhas soltas rareando para fora + sombrinha elíptica igual à das árvores (ChoppableTree._shadow_texture).
