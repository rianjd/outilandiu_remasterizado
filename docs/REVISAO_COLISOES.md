# Revisão de colisão e ordem de desenho (dezembro de 2026)

O pedido: o jogador aparecia atrás de pedra sem estar atrás e passava por cima de peça
sem bater. Todas as peças sólidas do mundo foram conferidas, uma a uma, pelo desenho.

## A regra (uma para todas as peças)

A colisão e a linha de ordem saem do **desenho**, não de um número escrito à mão:
`tools/world/pegada.py` mede e grava `images/pack/pegadas.json`.

- Em cada faixa de 4 px a peça toca o chão no último pixel cheio. Sombra não conta.
- Faixa muito acima da mais baixa está no ar (beiral, copa): passa-se embaixo. Dentro do
  `foot` da folha, vão mais baixo que uma pessoa barra (travessa de cerca).
- A borda de trás espelha a da frente e nunca sobe acima do topo desenhado.
- Uma linha de ordem por peça, entre a borda de trás e a da frente. Muralha e ruína são
  desenhadas em fatias, cada uma com a linha da pedra que está de pé nela.
- Peça que sobe menos de 8 px do pé é chão (tapete, seixo): desenhada embaixo de quem pisa.
- O degrau embaixo da porta de uma casa é chão.
- A colisão é gravada em px (antes, em tiles de 16 px). Para o caminho dos NPCs, fica
  fechado o tile em que um corpo parado no meio esbarraria.

Peça nova: pôr na folha e rodar `tools/world/gen_continent.py`; `foot` só diz quanto a
peça entra no chão.

## Antes e depois

717 peças diferentes no mundo; 634 conferidas; 83 não têm pé (mato, placas) e se
atravessam de propósito. Um erro é um tipo de defeito numa peça.

| Erro | Gravidade | Antes (peças) | Depois |
|---|---|---|---|
| atravessa: o corpo entra no desenho | alta | 410 | 0 |
| parede: barra onde não há desenho | alta | 346 | 0 |
| coberto: está na frente e aparece atrás | alta | 182 | 10 |
| por cima: está atrás e aparece na frente | alta | 1 | 20 |
| chão: peça de chão cobre os pés | média | 2 | 0 |
| **peças com algum erro** | | **550** | **27** |

## Causas e exemplos do estado antigo

| Gravidade | Causa | Onde aparecia (peça, lugar) |
|---|---|---|
| alta | `foot` virava tiles inteiros: até 15 px de sobra ou falta | 104 casas com parede invisível (`th_160_1_d_colunas_madeira`, 38068,28720); 99 objetos de rua atravessados (`fonte_concha` 38284,40440; `espelho_lua` 31788,17144) |
| alta | ruína: sólido por tile coberto, e uma linha por fileira de 16 px | todas as 110 (`ruina_62` 8620,4640; `ruina_26` 20412,47424; ordem: `ruina_98` 56980,46872) |
| alta | muralha de Tharion: diagonal em degraus de tile | 30 trechos (`wall_10` 35788,26736; ordem: `wall_03` 37236,26296) |
| alta | linha de ordem na base da folha, abaixo do pé desenhado | pedras e mato (`pedra_swamp0` 8404,20436; `rock_big_a` 39160,14660) |
| média | toda árvore com o mesmo tronco de 12x6 | 55 árvores (`swamp_tree0` 11996,18812) |
| média | `foot` maior que o desenho | `scarecrow` 38140,4764; chafariz `epic:fountain` 37244,27888 |
| média | peça de chão ordenada como peça em pé | `tapete` 37748,39656; seixos |
| baixa | base de duas árvores medida na sombra, 11 px abaixo do tronco | `gold_tree0`, `sage_tree0` |

## Posição das peças

Comparação peça a peça com o mundo da base: 369.618 objetos, 24 em outro lugar (20 moitas e 4
árvores em volta do Vale da Lua). O `banco_lua` era tido como chão e virou peça sólida, e o
mato em volta dele se arrumou de novo. Casas, muralhas, ruínas, pedras, ruas e pontos de
interesse estão no mesmo lugar.

## O que sobrou

- 27 ruínas com a ordem trocada em um ponto pequeno (de 2 a 16 pontos de 4x4 px, na maioria
  até 8). São pedras ou cercas de fileiras vizinhas a menos de 16 px uma da outra, desenhadas
  umas sobre as outras; nenhuma atravessa nem barra no vazio. Resolver pede recortar a arte
  pedra a pedra. Lista: `fazenda_34` (28948,5720), `fazenda_16` (38120,33460), `pedreira_53` (49176,37504), `ruina_64` (37552,7232), `ruina_98` (56904,46904), `ruina_81` (78976,24556), `ruina_93` (27860,41864), `ruina_100` (10836,49000) e outras menores.

- `ruina_33` (29864,15896), `ruina_83` e `ruina_98`: o jogador entra até o meio, mas a
  passagem é mais estreita que um tile alinhado, e o caminho dos NPCs não chega lá. Abrir a
  grade para corpo que só raspa foi tentado e desfeito: um tronco na divisa de dois tiles
  sumia da grade.
- Banco coberto por um arbusto em Tharion (`banco_nobre`, 36705,26511): é a posição das
  peças, não a colisão. Não mexido.
- Ogros podem nascer a 280 px ao sul do portão sudeste: a zona segura é uma elipse (raio da
  cidade + 200 px) e esse ponto fica logo fora dela (1,04). Não era a causa do portão travado
  (era a guarda Vela, de frente para o jogador, abaixo). Não mexido.

## NPC de frente para o jogador

O jogador é um corpo que ninguém manda (`NavAgent.guiado`): não abre passagem, quem anda é
que cede. O NPC contorna a 14 px dele (os corpos têm 12x6, não se tocam); sem espaço ao
lado, recua até sair do rumo do jogador, espera ele passar e segue. Vale para todo NPC. O smoke testa em vão de 3 tiles e de 1.

## Não conferido

Salas internas e interior da mina; sólidos da mina por fora (têm silhueta própria,
conferida em `tests/Mundo.tscn`); inimigos e segundo jogador, que usam o mesmo corpo e a
mesma ordem do jogador; pontes, que não são peças. Cada peça foi conferida em até 3 lugares.

## Como rodar

- `tests/Colisoes.tscn`: todas as peças, cerca de 5 min. `SO=ruinas` filtra; `LISTA=x.json` grava.
- `tests/Smoke.tscn`: folhas contra a pegada, mundo gravado contra a pegada, as peças em
  volta do jogador e o NPC que cede ao jogador.
- Fotos: `PROVA=colisoes_prancha PRANCHA=x.png PECAS="fm:pedra_rock5" … tests/_Shots.tscn`
  (vermelho: colisão do jogo; verde: contato medido do desenho).

## Muralha nova de Tharion (2026-12-23)
- `tools/world/city_walls.py`: a muralha é uma planta de alturas projetada em 3/4 com uma luz só. A colisão é
  a própria planta; cada fatia de 16 px entra no y-sort pelo pé dela na planta.
- Vão do portão: 52 px de arco. O tile que o arco cobre pela metade abre inteiro, porque NPC anda por tile
  (com só 2 tiles livres o portão do rei engarrafava).
- `assets_src/muralha/tharion_reserva.png`: terreno guardado para a muralha. Ruas, casas, postes e jardim são
  postos em volta dele, então mexer na arte não tira nada do lugar.
- A sombra no chão são peças à parte (`sombra_*`), embaixo de quem pisa; não cai em rua, estrada, casa nem poste.
- Só os 4 portões são passagem. As portas no alto das torres são pintura: o muro embaixo delas barra (havia túneis
  escondidos atrás das torres). Prova: `tests/Portoes.tscn`.
