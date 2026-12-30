---
name: npc-relocation
description: mudanças permanentes de cidade de NPCs precisam ser persistentes, contínuas e genéricas
metadata:
  type: project
---

O usuário observou em 2026-12-30 que algumas missões mudam NPCs de cidade.

**Regra:** diferenciar visita/viagem temporária de mudança permanente de residência. `data/world/events.json` já pode trazer visitantes de missão por um período; isso não basta para um NPC que passa a morar em outra cidade.

**Como aplicar:** antes de ligar uma missão que muda a residência de alguém, usar ou criar uma mecânica genérica por dados, não um remendo daquela missão. A mudança deve persistir no save e manter a identidade, relações e estado do NPC; registrar cidade de origem, destino e estado da viagem; tirar a pessoa da rotina da origem e incluí-la na rotina da cidade nova; impedir duplicação e respeitar `CONTINUIDADE.md` (sem surgir ou sumir na tela). Os moradores das duas cidades devem reagir ao acontecimento. Definir o que acontece se o NPC morrer, se o jogador reencarnar ou se o save for carregado durante a viagem. Não simular avanço com o jogo fechado.

**Dependência:** integrar com `Paradeiro`/continuidade e testar partida, trajeto, chegada, save/load, morte e reações antes de usar nos finais das missões.
