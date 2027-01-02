# Começo de Limoeiro: "O galho doce" (01/01/2027, não testado no jogo)

## Pronto
- `data/quests/comeco_limoeiro.json` (7 nós, 38 tópicos). NÃO está em `_ativas.json`.
- 12 fatos `limoeiro_*` em `facts.json`; 3 curiosidades em `descobertas.json`.
- `data/npcs/limoeiro.json`: Kerr e o pedrino Rok (`race_pedrino.json`) trocaram de casa: Kerr agora em `limoeiro_b11`, ao lado da Linae (`b09`), Rok em `b14`; Liri ganhou `sex: f`. `gen_npcs.py` não reescreve arquivo que já existe: nada a mudar nele.
- Passos: quintal (start) -> estrada | longe -> capital -> fim_cesto, ou galho -> fim_galho.
- Atores: Kerr, Liri, Linae (`merchant_0079_musga`), Jadea (`tharion_merchant_0011_jadea`).

## Lugares (off CHUTADOS: conferir chão livre, longe de rua, porta e muro)
- `quintal` limoeiro [576, 440] (entre as casas b09 e b11); `cerca` [536, 440], do lado da b09.
- `trecho` [-200, -560]: beira da estrada para Tharion (conferir o rumo). `capital` tharion [0, 56].

## Arte que falta
- `laranjeira_galho` (pé com trapo no galho, sobre a cerca), `laranjeira_toco`, `cesto_laranja` (carregado), `galho_cortado` (enrolado em pano), cerca com banquinho.

## Código que falta
- Id em `_ativas.json`; `Rebirth` limpar `comeco_limoeiro_*`; testes de chamada, marcas e smoke-missoes.
- `peca` nos pontos e `when.hour_min`/`knows`/`not_knows` nos pontos (mesma pendência de Areal); `player_village`.
- Kerr "no balcão" (`limoeiro_b01`): a rotina de `villager` não tem trabalho; hoje só as falas contam. No fim do galho ele deixaria o balcão.
- Serrar o galho é um ponto `interact`; não há serrote nem item de cesto.

## Propostas de fato novo (a confirmar)
- A dívida é um fiado de um inverno ruim, e engorda enquanto ele paga.
- Semente do doce dá pé azedo. O doce fica no galho.
- Linae sabe da colheita e finge que dorme; há um banquinho do lado dela.
