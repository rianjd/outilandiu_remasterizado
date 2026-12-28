---
name: town-styles
description: "Arquitetura por cidade (aprovada 2026-12-21): estilos recoloridos das casas do pack, casarão/loja/taberna derivados, centro nobre e periferia simples"
metadata:
  type: project
---

Aprovado pelo usuário em 2026-12-21:
- Cada lugar tem `"style"` em tools/world/continent.json; tools/world/town_styles.py gera images/pack/houses_<estilo>.png/_night/.json (recolor por material + derivadas noble/shop/tavern montadas com peças do Wall.png).
- Gosto do usuário: telhados em cor de material (barro, madeira, ardósia), nada de azul/amarelo/roxo; paredes neutras, nunca casa monocromática.
- Casas do pack = periferia; centro = casarão nobre (hall + arcada), taberna e loja pelo uso; praça com coreto e postes.
- Brasa: 2 cercados da roça no sul; Tharion afastada para oeste; mina movida ~230 tiles a NO (300 caía nos picos).
- Próximos passos sugeridos: formas próprias por estilo (palafita, telhado plano, muralha).

**Regra do usuário (2026-12-22):** casas novas para cada bioma; a mesma arquitetura em no máximo 2 cidades vizinhas. Trocar só a cor do mesmo desenho não basta como arquitetura diferente. A casa sai da ESPÉCIE moradora + BIOMA juntos, nunca só um (ex. dele: fadas = mágico, cogumelos).

**How to apply:** nova arquitetura = peças do pack compostas + recolor do estilo, prévia antes ([[pixel-art-always-codixel]], [[art-from-existing-assets]]).

**Povos por cidade (decidido 2026-12-21):** capital Tharion aceita todos menos hostis (dracos); as outras cidades/vilas são de um povo só (campo "people" no continent.json, ids de data/world/races.json — são 25 povos, não 15). Sem cidade: umbrali, aurino, brennan (nômades), velados, pedrinos. O usuário mandou eu mesmo fazer os NPCs dessas cidades (não precisa prompt pra outra IA).
