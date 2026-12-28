---
name: captions-vs-bubbles
description: objeto e narração falam em legenda no rodapé; balão só para personagens (NPC, criatura, jogador)
metadata:
  type: feedback
---

Falas de objetos e narração saem como texto de legenda no rodapé, nunca em balão. A fala do personagem (jogador, inclusive pensamento) e dos NPCs continua em balão (decidido em 2026-12-22).

Resumo de missão e pista ("Brida comentou que...") não são narração nem objeto: ficam só no diário, com um aviso curto.

**Why:** balão sobre pedra ou narração parece que alguém vivo está falando.
**How to apply:** texto novo sem personagem → `Caption.say`; com personagem → `SpeechBubble`. Ver [[implicit-quests]].
