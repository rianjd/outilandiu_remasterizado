# Começos Maré e Brisa ligados (01/01, branch peixe)

## Serve para Ravendell e Nerath
- Devolver os ids a `data/quests/_ativas.json` (`comeco_nerath`, `comeco_ravendell`).
- Ponto de missão: `"peca"` (antes de usar) e `"peca_depois"` (depois), nomes de `images/world/comecos/pecas.json` (base e pé). A peça segue o `when` mesmo depois de usada. `"so_desenho": true` = só cenário. Brasa usa `"peca": "cesto_peixes"`. Nerath: `bigorna_antiga` troca a da praça, não pôr segunda (não feito).
- `"player_village"` em `chamada.quando`, no trigger e nos tópicos diretos.
- `hour_min`/`hour_max` não dão a volta na meia-noite: dois pontos (`barco_dia` + `barco_noite`).
- Ponto que só vale num nó: `quest_node`/`quest_not_node`; depois do fim: `"while": "sempre"` + `quest_ending`.
- Posições: conferir na foto; `is_walkable` + caminho + `na_estrada` no teste. Pé de peça larga (barco 76) pede offset de NPC >= 56.
- Testes: pôr a cidade em `CASOS` de `tests/comeco_regras.gd` e escrever `_joga_<cidade>(final)`; só-quem-nasceu, chão, direto a Tharion, renascer, voltas por dia e portão já são gerais. Foto: linha em `tests/comeco_prova.gd` (`PROVA=comeco_prova PRANCHA=<pasta/>`, `tests/_Shots.tscn`, xvfb).
- Gente presa num lugar (Bael no laço): ele não surge na tela; se o lugar está perto da vista quando a missão começa, chega andando. Pôr o lugar a mais de ~500 px do trigger.

## Lugares refeitos (01/01)
- Brisa: campo ao norte das casas. `"em": [[x,y],...]` no ponto repete a peça (só cenário). Laço do Bael é o ponto `laco_bael`. Agenda `"ja_la": true`. Gatilho em mudas, raio 420.
- Maré: barco, remos e pano mais ao norte do costão.
- `_descoberto()` em `tests/comeco_regras.gd`: árvore/enfeite com a base mais abaixo não pode cobrir peça nem lugar.
- Javali que sobra fica no mundo depois do fim e sai só longe (testado).
- Teste com `--fixed-fps`: a lista de quem criar usa relógio real (3 s / 6 s); esperar o corpo em laço, não tempo fixo.

## Aberto
- `chamada`: `comeco_nerath:0 rurik` fora de chão livre (dado de Nerath).
- Mudas plantadas (encosta/beira) ainda são uma peça só; o `"em"` serve, se quiserem fileira.
- Barco/remos aparecem quando a missão começa (a 500 px do gatilho, fora da tela).
- Remo nas portas depois do xarope: só o da parede.
- Encosta não tem cara de queimada (falta arte ou outro chão); peças sem versão de noite.
- Continuidade do Elio e do Bael na volta só conferida pelo teste da agenda, não a olho.
