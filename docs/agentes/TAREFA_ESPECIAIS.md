# TECLAS E ATAQUE ESPECIAL DE CADA POVO (separado de TAREFA_GOLPES.md em 24/12, com o OK do usuário)
Começa quando os efeitos (`efeitos`) e o draco novo (`personagens`) estiverem na `main`. Leia antes: `REGRAS.md` e `docs/systems/RELACOES_NO_JOGO.md` (como um ato é gravado e visto). Armas e armaduras ficam em `TAREFA_GOLPES.md`.

## Teclas (decidido pelo usuário)
| Tecla | Hoje | Fica |
|---|---|---|
| X | magia 1 | magia, uma só, escolhida no Equipamento |
| C | magia 2 (`SPELL2_ACTION`) | cura (hoje `use_potion`, no E) |
| E | cura | especial da espécie |
Clique, Z e Q continuam golpe comum. Save antigo com dois feitiços escolhidos: fica o do X, e o outro continua aprendido e escolhível. HUD, tela de Equipamento, ajuda das teclas e dicas mudam junto.
Pontos já lidos (confira, o código andou): `Player.gd` STRIKES, `_handle_actions`, SPELL2_ACTION, SPELL_BUTTON_ACTIONS; `SpellConfig.BUTTONS` 2 -> 1; HUD `spell2_slot` e PotionSlot; EquipmentPanel ["X","C"]; ActivityLogger; `Enemy.take_damage`.

## Especiais
Os 14 primeiros estão na tabela de `TAREFA_GOLPES.md` (os marcados com * são do usuário e não mudam). Draco: cone de fogo do elemento saindo da boca, como em `draco_3_sopro.gif`; ainda proposta, confirmar com ele.
Os 11 que faltavam (proposta de 24/12, cada um sai do corpo que o povo já tem):
| Espécie | Especial (E) | Melhorante |
|---|---|---|
| Vultari | mergulho: plana e cai no ponto | empurra em volta de onde cai |
| Musgari | nuvem de esporos dos cogumelos | quem está dentro anda sem rumo 1,5 s |
| Marechal | pisão | derruba todos em volta 0,8 s |
| Sibilante | bote com as presas | veneno por 4 s |
| Ignari | a chama da cabeça estoura em volta | mais forte quanto mais ferido ele está |
| Ferrugem | vapor pelos canos, em leque | alvo recebe mais dano por 3 s |
| Umbrali | os cacos que flutuam disparam e voltam | acerta na ida e na volta |
| Pedrino | vira rocha 1,5 s | quase não recebe dano e devolve parte |
| Aurino | clarão do aro de luz | cega em volta 1,5 s |
| Brennan | arremessa o fardo das costas | atordoa 0,6 s, e ele corre mais leve até o fardo voltar |
| Velado | deixa o véu no lugar como isca | inimigos atacam a isca por 2 s |

## Como construir
1. **Antes do código:** o que grava em `PlayerLog`/`WorldMemory` (especial usado na cidade, em quem, quem viu) e como o NPC reage.
2. Tudo por dado em `data/world/especies.json` (`especial`: forma, alcance, tempo, custo, espera, melhorante). As formas (cone, em volta, bote, projétil que volta, isca, postura) e os estados do alvo (atordoa, derruba, lento, prende, sangra, queima, veneno, congela, dorme, cego, sem rumo) são peças genéricas em inimigo e NPC, que os monstros novos também vão usar. Sem `if` por espécie.
3. Custo e espera iguais em regra para todos; proponha os números, meça o dano por segundo de cada um e mostre a tabela. Nenhum passa do dobro do mais fraco.
4. NPC usa o especial do povo dele, com aviso antes, e nunca em quem está em paz.
5. Pose nova só onde a existente não serve; efeito pelo sistema do agente `efeitos`. Chefe resiste a atordoar e prender.
6. Ícone do especial na HUD com a espera visível.

## Entregar em duas etapas
1. Teclas novas e 5 especiais do usuário (humano, anão, mago, salino, cauri): GIF de cada um. **PARE para o OK.**
2. Os outros 20, também com GIF antes de entrar no jogo.

## Conferir
Teste por especial (acerta, aplica o estado, o estado acaba, espera e custo), teclas, save antigo com dois feitiços, NPC usando. Smoke e Capital sem FAIL.
