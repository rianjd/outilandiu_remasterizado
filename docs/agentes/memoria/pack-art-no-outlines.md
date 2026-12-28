---
name: pack-art-no-outlines
description: REGRA ESTRITA de toda arte nova: top-down 3/4, sem contorno, sombreado suave, só paleta do pack (docs/ARTE.md)
metadata:
  type: feedback
---
Toda arte nova do mundo segue ESTRITAMENTE a estética do pack: pixel art top-down 3/4, sem contorno, sombreado suave, paleta dessaturada, 32 px. As regras completas estão em docs/ARTE.md:
- usar só os tons tirados de images/pack/;
- a forma vem do sombreado: luz em cima/esquerda, escuro só embaixo/direita;
- granulado leve, com 3–4 tons por material;
- nada saturado, nenhum contorno escuro.

**Why:** o usuário cobrou três vezes, sobre a fazenda: "não gere nada fora da estética" e "ainda tô vendo muito contorno". Depois mandou um print do pack e pediu para pôr nas regras "seguir estritamente esse tipo de arte".

**How to apply:** antes de mostrar qualquer arte, comparar lado a lado com um recorte de houses.png ou Props.png na mesma escala. Modelo de paleta: tools/world/pack_farm.py. Ver [[pack-art-direction]].

Downloaded free packs (2026-12-16, user: "tudo gratuito, pode usar a vontade") live in assets_src/ (Forgotten Memories, Icons32x32, Skeletons, Goblin Pack, SimpleCharacter girl = character style reference). Inventory icons may keep outlines (UI exception).

Personagens também (2026-12-16, usuário: "deixe os personagens mais chapados, sem linhas"): chibi.py FLAT=True (sem contorno, sombra só na parte mais funda); ogro/lobo passam por deline() em build_sprites.py ("flat": True).
