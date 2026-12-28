# Objetos do chão mesclados (28/12): prévia pronta, ESPERA O OK do usuário. Nada ligado no jogo
- Prévia: `previas/objetos_chao/antes_depois.png` (fundo = capturas do próprio jogo; a luz da mina é estimada da captura).
- Gerar: `cd tools/world && ../../.venv/bin/python objetos_chao.py [~/.cache/outilandiu-agentes/previas]`. Com a pasta, `objetos_chao_previa.py` refaz a prévia.
- Peças em `images/world/chao/`: `folha`, `folha_dobrada`, `folha_amassada`, `folha_coberta`, `carta`, `caderno`, `caderno_aberto`, `caderno_coberto`, `trouxa`, `caneca`, `tabua_solta_ravendell`, `tabua_baixada_ravendell`, `brilho`. As "cobertas" têm a beirada recortada: aparece o chão que houver, serve em qualquer bioma.
- Itens caídos em `images/world/chao/itens/<nome do ícone>.png`: 123, um por ícone de `images/items/icons`, tratamento único `item()`.

## Hoje no chão com ícone de mochila
- `sombras_mina`: `bilhete_mina` (papel), `agenda_osvaldo` (livro), `corredor` (sem `icon`: cai no papel padrão). `pedra_em_branco_nova`: `carta_ivo` (papel).
- Fora dessas: `main_fenda_fluxo` `diario_mira` e `placa_fenda` (papel padrão até na inscrição de pedra), `agua_acesa` `pote_margem` (caneca). Toda nota sem `sprite` nem `icon` vira papel.
- Todo item caído (`scenes/effects/ItemDrop.gd` `_ready`): ícone reduzido a 16 px, subindo e descendo sem parar.

## O que o código deve ligar (depois do OK)
1. `QuestInteract._refresh`: o padrão da nota deixa de ser `images/items/icons/papel.png` a 16 px e passa a `images/world/chao/folha.png`; `icon` do JSON procura `images/world/chao/<nome>.png` e depois `chao/itens/<nome>.png`. Escala sempre 1. Apagar a redução.
2. Base: a última linha do objeto fica 2 px acima do fim do PNG (sombra); nas tábuas, 4 px. `caneca` tem a base de `cova_acampamento.json`.
3. Dados (agente historia): `bilhete_mina` `folha_coberta`; `agenda_osvaldo` `caderno`; `carta_ivo` `sprite` `tabua_solta_ravendell`, `after` `tabua_baixada_ravendell`; `corredor` e `placa_fenda` com `icon` vazio (não são papel); `diario_mira` `caderno_aberto`; `pote_margem` `caneca`.
4. A tábua é uma fiada do assoalho (8 px): a base tem de cair em múltiplo de 8 a partir do alto do chão (o ponto `tabua` de `room_inn.json`, y 152, já cai; com a regra atual de base, ponto + 4, a peça encaixa sem mudar nada), fora de móvel e tapete. Só serve no assoalho de Ravendell; outra vila pede novo recorte em `tabua()`.
5. `ItemDrop`: usar `chao/itens/<ícone>.png`, escala 1, sem o tween de flutuar. Os de equipamento (`images/items/equip/`) ainda não têm peça: passar a pasta deles por `item()`.
6. Sinal: `brilho.png`, 5 quadros de 5x5, 80 ms cada, uma vez a cada 6 a 9 s (sorteado), no canto de cima da peça, só em ponto de missão ainda não usado e com o jogador a menos de 120 px. Nunca em item comum.
7. Desenhar no chão: abaixo do jogador e dos móveis (ordem por y com a base da peça basta).

## Não deu certo
- Papel de forma arredondada (parecia pedra) e tinta forte (parecia pão): ficou paralelogramo com linhas falhadas.
- Puxar os itens para cinza: o couro ficou rosa e a carne crua igual à assada. Agora vai ao tom do pack mais próximo, com peso na cor.
- Fraco: `trouxa` (bola com fitas), itens finos (`pena`, `velas`, chaves) e canecas do tratamento geral, achatadas. Nada foi aberto no Godot.
