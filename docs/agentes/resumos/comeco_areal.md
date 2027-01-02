# Começo de Areal: "A bilha cheia" (01/01/2027, não testado no jogo)

## Pronto
- `data/quests/comeco_areal.json` (7 nós, 42 tópicos). NÃO está em `_ativas.json`.
- 14 fatos `areal_*` em `facts.json`; 3 curiosidades em `descobertas.json`. Nenhum morador mudou (`gen_npcs.py` intocado).
- Passos: porta (start) -> recado | longe -> estrada -> capital -> fim_moedas | fim_visita.
- A frase de Sahara chega antes da escolha: ela puxa conversa na volta e o próprio Kash a repete (garantido).
- Atores: `areal_villager_0138_wyn` (Pluma), `areal_innkeeper_0002_sahara`, `tharion_villager_0091_kash` (Kash da Mata).

## Lugares (off CHUTADOS: conferir chão livre, longe de rua e porta)
- `porta` areal [-96, 64]: porta da casa da Pluma (`areal_b09`). `poco` [64, 32]: precisa de um poço de verdade ali.
- `trecho` [0, -420]: beira da estrada para Tharion (conferir o rumo). `capital` tharion [0, 56].

## Arte que falta
- `bilha_cheia` (porta) e `bilha_rachada` (carregada; também deitada ao lado da porta), com sombra. Esteira azul na porta (a fala do Kash cita).

## Código que falta
- Id em `_ativas.json`; `Rebirth` limpar `comeco_areal_*`; testes de chamada, marcas e smoke-missoes.
- `peca` nos pontos e `when.knows`/`hour_min` nos pontos: conferir (mesma pendência de Velmora); `player_village`.
- Pluma pode estar fora da porta: conferir rotina. Kash da Mata em Areal por um dia (`fim_visita`): hoje só as falas contam.
- Moedas para a Pluma: só em fala; não há item.

## Propostas de fato novo (a confirmar)
- Khet pediu água no dia em que ela acudiu o Kash e ouviu "não tenho uma gota".
- Pluma pede gole ao Obru antes de o sol subir. Kash usou o ditado como desculpa por vinte anos.
- Depois das moedas, os vizinhos dizem que já beberam; depois da visita, ela segue pedindo a Obru.
