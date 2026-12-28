---
name: cloth-system
description: Roupas soltas animadas (capuz, capuz_aberto, capuz_gorro, tunica_corda) no chibi.py e no jogo; receita em docs/ROUPAS_PASSOS.md
metadata:
  type: project
---
Em 2026-12-17 o usuário pediu um passo a passo para roupas (como a receita de personagem) para eu criar sozinho animações de capa, túnica etc. Receita: docs/ROUPAS_PASSOS.md (seções 7–13).

Decisões do usuário (2026-12-17): magos podem usar capuz ou capuz com gorro (ou nada); humanos túnica ou skin padrão; dracos usam capa aberta + túnica só no estágio 1 "por enquanto" (estágios 2/3 ainda draco_ref.py). Roupa do jogador é sorteada ao renascer.

**Why:** ele quer montar roupas novas sem refazer a base.
**How to apply:** roupa nova = tipo em GARMENTS + entrada em OUTFITS (chibi.py) + SpeciesConfig.OUTFITS; prévia primeiro. Ligado a [[human-restyle-steps]].
