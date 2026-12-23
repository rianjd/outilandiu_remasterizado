# Revisão das animações (2026-12-22)

Só diagnóstico: nenhuma arte nem código do jogo mudou. Medidor:
`.venv/bin/python tools/sprites/anim_check.py [--detalhe] [filtro]`
(291 folhas, 124.922 quadros, 1.414 avisos; muitos são o mesmo defeito repetido nas recolorações).

Origem de cada item: **J** = visto no jogo; **O** = visto a olho na folha; **M** = medido; **C** = lido no código.
Tamanho: P (minutos), M (algumas horas), G (dias). `qN` = quadro, contando do 0.
`BS` = `tools/sprites/build_sprites.py`, `CH` = `tools/sprites/chibi.py`, `SH` = `tools/sprites/same_hand.py`.

## Os 10 consertos que mais melhoram o jogo

| # | Onde | O que está errado | Causa | Conserto | |
|---|---|---|---|---|---|
| 1 | ogro e lobo, `attack_down` e `attack_up`, todos os quadros | atacam de costas para o alvo (J, O, M) | `BS:258` e `BS:261`: linhas trocadas | trocar `r(18, 23)` com `r(30, 35)` e gerar de novo | P |
| 2 | jogador, cortar/plantar/colher | faz o gesto na direção antiga, até de costas para a árvore (J, C) | `scenes/player/Player.gd:1078`: `_face()` só agenda o giro e a animação sai antes | usar `_face_now(target - position)` | P |
| 3 | guarda NPC, golpe em qualquer direção | a espada some e ele dá um soco com estrela (J, C); cerca de 53 guardas | `scenes/npc/VillagerNpc.gd:1002`: `_play("attack")` | tocar `ItemConfig.WEAPON_KINDS[...].anim` da arma equipada | P |
| 4 | `skeleton_3`, `walk_left/right` q5 | quadro vazio: some uma vez por ciclo (J, O, M) | `BS:206` `skeleton_32()` pede 6 quadros, a origem tem 5 | descartar quadro vazio na montagem | P |
| 5 | `skeleton_1..4`, `attack_left` q2 e q3; `attack_down` | pés soltos no alto da célula; pés cortados embaixo (O, M) | `BS:565` `build()`: a âncora ignora o deslocamento e não recorta embaixo | somar o deslocamento à célula e recortar | P |
| 6 | lobo, `idle`/`walk` de lado e de costas | flutua: 8 px de lado, 11 px de costas (J, O, M) | `BS:277` `foot_anchor()`: uma âncora para a folha toda | alinhar o pé por direção | M |
| 7 | dude, mago e anão, golpes para a direita (`chop`, `attack`, `attack_sword`) q1 e q3 | o machado vai para trás e vira mancha no peito; o soco avança 1 a 2 px (J no corte, O, M) | `CH:2815` `right_pose()` e `SH:67` `_item()` | poses próprias para a direita e girar só o item, não o rastro; manter a regra da mesma mão | M |
| 8 | inimigos, `attack` | todos ferem aos 0,40 s; o golpe aparece aos 0,08 s (goblin warrior/barbarian), 0,17 (esqueletos), 0,25 (rei) e 0,67 (hunter); vários congelam depois, até 0,67 s (M, C) | `scenes/enemies/Enemy.gd:247`: tempo fixo | gravar o quadro do impacto no JSON e voltar ao `idle` no fim | M |
| 9 | dude, dude_tunica e magos, `run_left/right` q1, 2, 4 e 5 | o olho some (O, M) | `CH:661` `_side_eyes()`: o cabelo cobre o olho com o corpo inclinado | descer o olho conforme a inclinação | M |
| 10 | dude, anão e magos 1/2, todas as ações em `down_right` | a franja sai do rosto como uma aba listrada (O; o medidor não pega) | provável: `CH:2242`, franja não espelhada em `draw_hair()` | espelhar a franja do `down_left` | M |

Os itens 1 a 5 são pequenos e podem ir juntos. O corpo do anão é ajustado à mão: no 7 e no 10, não gerar o corpo dele de novo.

## Outros defeitos

### Quebrado
| Onde | O que está errado | Causa / conserto | |
|---|---|---|---|
| NPC trabalhando (lenha, roça, ferreiro) | faz o gesto uma vez e fica parado de 5 a 11 s; ferreiro sem ferramenta (C) | `scripts/npc/NpcRoutine.gd:44` + `VillagerNpc.gd:256`: repetir com pausa e mostrar a ferramenta | P |
| elmos ferro/chifres/cavaleiro, `run_up*`, `dash_up`, `plant_up`, `swim_up` | a faixa da testa aparece na nuca (O, M) | `CH:2168`: `head_off=0.125` fixo; seguir a posição do domo | P |
| dude, anão e magos, `hurt_right` q0 | 20 a 33% do corpo não clareia no dano (M) | `SH:132` `bodies()`: passar `white_flash` no braço colado | P |
| espada, `attack_sword_up_left` q1 | rastro 11 a 13 px para trás, nas três espécies (M) | mesma causa do 7 | M |

### Feio
| Onde | O que está errado | Conserto | |
|---|---|---|---|
| jogador colhendo | toca o plantar: cava e nasce um broto (J) | `Player.gd:1103`: `_anim("harvest")` quando `plot.grow == 2` | P |
| pescador esperando, de lado | a vara fica escondida atrás do corpo e a linha sai do cinto (J) | `scenes/npc/NpcWorkProp.gd:114` (`z_index`) e `:127` (vara encurta na diagonal) | P |
| pescador arremessando, q2 | aparece a estrela do soco, pois `fish_cast` deriva de `attack` (J, C) | derivar de uma ação sem efeito | P |
| goblins, `walk` | são pulinhos do parado; as pernas não andam (O, C) | `BS:499` `derive_hop()`: precisa de quadros novos | G |
| goblins, `up`/`down` | cópia da direita, mesmo com o alvo à esquerda (O, C) | `BS:230`: não gravar essas linhas e usar o lado atual | P |
| esqueletos, `attack` | só um empurrão com clarão branco; parece levar dano (J, O) | `BS:485` `derive_lunge()`: tirar o clarão, depois golpe próprio | P/G |
| goblin barbarian/king, rastro | 80% do quadro em branco puro (O, M) | trocar pela paleta do pack | P |
| humanos, magos e anão, `walk/run_left/right` | manca: um passo de 7 px, outro de 1 px (M) | reduzir `hip_x` na vista lateral, em `CH` | M |
| NPC fugindo; jogador correndo; esqueletos | o pé patina: 6 a 12x, 6x e 5,2x (M) | NPC usar `run`; ajustar fps à velocidade | P |
| golpes para cima | a arma quase não aparece: adaga 15 px contra 67 (M) | afastar a arma da cabeça | M |
| arco, `attack_bow_left/right` | troca de mão ao atirar e desenha uma flecha além do projétil (O, C) | `draw_bow()` em `CH`: manter o lado e tirar a flecha solta | P |
| ogro e lobo | parado tem 1 quadro (estátua); não há `hurt` (O, M) | respiração em código, clarão no dano | P |
| NPC ferido | continua andando; cai sem animação de morte (C) | `VillagerNpc.gd:792` e `:827`: tocar `hurt` e `death` | P |
| tocha de costas / de lado | some por completo / cobre o rosto (O, na prancha) | deslocar a tocha por direção | P |
| run_up e diagonais | manga sem mão (O) | desenhar a mão à frente da manga | P |
| fada, vistas de lado e `dash` | a asa de longe parece antena; asas somem em `dash_down/up` q0 (O) | rever a asa de longe | M |
| feitiços água e terra | contorno escuro em 68 a 87% da borda, fora da regra de arte (O, M) | trocar pelo tom vizinho | P |
| gibão de couro de costas | quase some: 17 px contra 56 (M) | completar as costas | P |

### Detalhe
- Porta abre e fecha de estalo, sem quadro intermediário (C). O NPC saindo por ela está bom (J).
- Draco 3: 1 a 4 px soltos na orelha em `up_left/up_right` (M).
- Restos de 1 a 9 px de machado e adaga em alguns quadros do anão (M).
- fps do parado varia entre espécies: 1, 2, 5 e 6 (M).
- Cajado (de outro agente, só registro): `cast_staff_right/down_right/up_left` gira 156 a 160 graus entre quadros; `run_right`, 63 a 75 (M).

## Suspeita antiga do anão (peça solta acima da cabeça)
**Não apareceu.** Folhas: nada solto em 13 itens mais o cabelo, em todas as ações. Jogo: aldeão anão inteiro, parado nas
4 direções e andando para a esquerda; guarda anão só em alguns quadros. Se voltar, anotar roupa e ação do momento.

## Está bom, não mexer
- Andar, correr e dash de humano, anão e mago nas direções não citadas; roupas femininas, capuz e gorro; cabelos.
- Golpes de espada, adaga e cajado para `left` e `down_left` (o machado de lenhador não: a lâmina ficava para cima em todas as direções, inclusive `chop_left`); conjurar sem cajado; tempos de golpe do jogador.
- Ogro andando e golpe de lado; draco 1 a 3 andando; queda da árvore; água rasa.
- Nenhuma peça descola da cabeça (máximo 1 px); camadas com os mesmos quadros do corpo.

## O que foi visto e o que não foi
- **A olho, na folha:** dude, dude_f e 3 roupas, anão, mage_1; movimento de mage_2/3, fadas e dracos; luta só da fada 1 e do
  draco 1; ogro, lobo, 4 esqueletos (parte das ações), goblins (menos o poison), 9 feitiços, 6 cabelos, 4 capacetes, tocha.
- **No jogo:** corte e queda da árvore, plantar, colher, pesca, porta, água rasa, guarda, aldeões, lobo, ogro, esqueletos e
  goblins. Um quiosque tapou parte das fotos: monstros de lado esquerdo e de costas quase não aparecem.
- **Só medido:** outros elementos e recolorações, demais cabelos, goblin_poison, luta de fada e draco 2/3, armas de mesma
  forma, folhas `_cajado`.
- **Não visto:** nado em água funda (a captura não achou água funda) e ferreiro no jogo (ficou atrás do quiosque).
