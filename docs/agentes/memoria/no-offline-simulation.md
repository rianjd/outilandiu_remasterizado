---
name: no-offline-simulation
description: Decisão 2026-12-18 — o mundo não simula com o jogo fechado (sem tempo real offline)
metadata:
  type: project
---
O usuário decidiu (2026-12-18): sem simulação do mundo com o jogo fechado. O tempo só passa com o jogo rodando.

**Why:** decisão de design do usuário ao revisar o pilar 5.
**How to apply:** não propor nem implementar catch-up offline / tempo real; eventos do WorldDirector só correm em jogo. Ver [[mechanics-log-matrix-first]].
