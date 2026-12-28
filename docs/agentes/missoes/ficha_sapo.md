# Missão dúvida piloto: o sapo, o rio que brilha, a água acesa

## Anotações (registro `curiosidade`)
| # | Nasce | Texto |
|---|---|---|
| 1 `sapo_brejo` | ver um sapo do brejo | "Um sapo grande demais, com um fogo pálido na boca. Fogo, num bicho que vive molhado. De onde ele tira aquilo?" |
| 2 `rio_ouvido` | ouvir a lenda (`rio_que_brilha`) | "Falam de um rio no brejo que acende de noite, e que sapo bebe dele. Conversa de mãe para menino não sair no escuro. Só que o sapo eu vi." |
| 3 `rio_onde` | ouvir a direção (`rio_onde`) | "Sudeste de Azhara, onde o rio faz a volta, e só depois de escurecer. Quem fala daquela água abaixa a voz. O que ela fez com quem chegou perto?" |
| no lugar `rio_visto` | ver a água acesa, de noite | "O rio estava aceso. Não era a lua: a luz vinha de baixo. Quem mais já viu isso e não contou?" |

Quem já viu o rio não recebe mais as anotações 2 e 3 (`depois_nao`).

## Quem sabe
- Lenda: velhos de Azhara e Maré, estalajadeiros de Azhara e Maré, qualquer vidente (seer). Por acaso: gente do brejo puxa o sapo (`retoma`), e a resposta entrega a lenda.
- Direção: curandeira sibilante (Vesha), velhos sibilantes (Sethis, Ovídia, Mossu...). Por acaso: qualquer sibilante, falando da mãe.
- Sabe um pedaço: curandeiros (o que a baba faz), curandeiro de fora (água que dá luz).
- Não sabe: falas por povo (sibilante, ribeirino, anão, glaciani, cauri, fada, ferano, lunari, draco, mago) e por ofício (guarda, lavrador, mercador, ferreiro, pescador, estalajadeiro), mais duas gerais.

## Começo no lugar
Margem em `azhara` + [2544, 2496] = (25512, 53432), 222 tiles em reta (315 a pé pela terra). Chegar a 64 px começa calado, com ou sem anotação. De dia: o pote amarrado. De noite (19h às 5h), perto: a água acende.

## Caminhos e finais
| O que faz | Final | Grava (`world_flag`) |
|---|---|---|
| bebe | `bebeu`: ouve água onde não tem rio | `agua_acesa_bebida` |
| senta e espera até de manhã (6h às 9h, 3h depois) | `amanheceu`: pote seco, sem rachadura | `agua_acesa_vigiada` |
| enche o cantil e derrama de volta | `devolveu`: a luz desce reta | `agua_acesa_devolvida` |
| leva a Vesha | `entregou_vesha`: três gotas, o escuro; 2 poções | `agua_acesa_entregue` |
| leva a outro curandeiro | `entregou_outro`: 25 moedas | `agua_acesa_entregue` |

Ninguém é obrigatório: três finais não usam NPC; Vesha morta, qualquer curandeiro recebe; quem sabe morto, o rio se acha andando.

## Fio do Fluxo (ninguém explica)
O fogo do sapo; a água que acorda gente que fala de "um escuro, e alguém lá dentro" (a voz entre vidas); o pote seco sem rachadura (igual à cisterna do Areal); água correndo onde não tem rio. Nada grava em `descoberta` nem mexe nos marcos.

## O que grava
`PlayerLog`: `viu`, `curiosidade` (a construir), `ask`, `learned_fact`, `quest`, `interact`. `WorldMemory`: `perguntou` (a construir); no fim, o que o jogo já faz em missão concluída (`on_task_complete`), e o `world_flag` do final para os NPCs comentarem depois (falas de depois ainda não escritas).

## Quem pula tudo
Anda até a margem: a missão começa, o pote está lá, a noite acende, a anotação 4 aparece. Nenhum texto do caminho supõe que ele ouviu a lenda ou viu o sapo.

## Propostas de fato novo (aprovar antes de virar lore)
1. A avó de Vesha pingava três gotas dessa água em quem não acordava; alguns acordavam falando de um escuro.
2. Alguém de Azhara ainda busca água ali, em segredo (o pote). Quem é fica para outra missão.
3. Os sapos do brejo bebem do rio aceso (só como lenda).
