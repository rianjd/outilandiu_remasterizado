# Prompt para a IA de falas: pesca, colheita e grimórios (2026-12-20)

O código novo (sem mexer em data/) já faz:

- **Lavradores** plantam e **colhem** de verdade: no canteiro maduro o NPC abaixa
  e puxa o trigo, as espigas voam até ele e ele sai carregando um feixe até o
  fim daquele bloco da rotina. Ação no contexto: `activity = "farm_harvest"`
  (colhendo) ou `"farm_plant"` (semeando).
- **Pescadores** vão à beira d'água real mais perto de casa (rotina `location:
  "river"`), arremessam a vara, esperam a boia, fisgam e seguram o peixe.
  Ação no contexto: `activity = "fish_work"`. Se não há água perto da vila, ficam
  parados olhando (mesma ação).
- Banca do pescador agora vende **Peixe** (item `PEIXE`, id 62). Existe também
  **Peixe assado** (`PEIXE_ASSADO`, id 63) e grimórios por elemento
  (`GRIMORIO_FOGO` 130, `_AGUA` 131, `_TERRA` 132, `_AR` 133, `_SOMBRA` 134),
  ainda sem lugar no mundo.

Pedido (em data/dialogue, no formato atual):

1. Falas soltas (bark) para `activity == "fish_work"`: comentários de passagem
   de quem pesca (o rio, a isca, peixe que escapou, o tempo), sem pedir nada ao
   jogador. Para `farm_harvest`: cansaço bom, trigo pesado, quanto vai render.
2. Missões implícitas (de passagem, nunca tarefa): o pescador comenta que um
   grimório velho, coberto de vinhas, apareceu na margem / num pedestal antigo
   (o jogador decide se vai atrás). Não prometer recompensa.
3. Nada de registro novo: a rotina de trabalho não grava WorldMemory/PlayerLog.
