# Começo de Pedrafria: "Fumaça na boca" (01/01/2027, não testado no jogo)

## Pronto
- `data/quests/comeco_pedrafria.json` (8 nós, 45 tópicos). NÃO está em `_ativas.json`.
- 15 fatos `pedrafria_*` em `facts.json`; 2 curiosidades em `descobertas.json`. Nenhum morador mudou (`gen_npcs.py` intocado).
- Passos: porta -> fogo (lenha, acender, assar, chamar) -> pedido -> estrada -> capital -> fim_casaco | fim_forro; `longe` se chegar a Tharion antes.
- Atores: `pedrafria_villager_0003_mirael`, `tharion_villager_0067_iska`. Reagem: Vesna, Kira (farmer_0001), Fang, Tome, Basal.
- `casa_amanda` intocada: Basal é o único morador comum às duas, sem fala que a contradiga; nada cita a Casa Morna.

## Lugares (off CHUTADOS: conferir chão livre, longe de rua, porta e pontos da Amanda)
- pedrafria: `porta` [-160,-96] (casa da Mirael, `pedrafria_b12`), `fundos` [-160,-160], `lenha` [288,-64], `trecho` [0,-420] (rumo de Tharion a conferir).
- tharion: `capital` [0,56].

## Arte que falta
- Peças `cinza_antiga`, `lenha_parada`, `fogo_fundos` (conferir se já existem fora de `images/world/comecos/`; a fogueira de `pack_vila.py` e a `fogueira_chaleira` servem de base; cinza com pedra deitada no trecho).
- Fumaça da respiração na Mirael (partir do vapor da xícara); casaco grosso na Mirael depois de `comeco_pedrafria_casaco` (roupa existente). Dedos enfaixados só em fala.

## Código que falta
- Id em `_ativas.json`; `Rebirth` limpar `comeco_pedrafria_*`; testes de chamada, marcas e smoke-missoes.
- `peca` e `when` nos pontos (mesma pendência dos outros começos); `player_village`.
- Fumaça ligada por dado (antes da missão e até o fim; some com o forro). Rotina da Mirael: estar na porta e nos fundos na etapa `fogo`.

## Fatos novos a confirmar
- Iska saiu de Pedrafria depois daquele inverno (Kira era menina); faltam dedos nela e ela culpa um bicho na feira.
- Há um lugar na estrada onde outros de Pedrafria acendem fogo escondido.
- Vesna divide a casa com Mirael (dado: mesma casa `b12`).
