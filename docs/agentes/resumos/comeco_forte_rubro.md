# Começo de Forte Rubro: "O couro com pelo" (01/01/2027, não testado no jogo)

## Pronto
- `data/quests/comeco_sangue.json` (11 nós, 45 tópicos). NÃO está em `_ativas.json`.
- 18 fatos `sangue_*` em `facts.json`; 2 curiosidades em `descobertas.json`. Nenhum morador mudou.
- Passos: porta -> caca (javali) -> couro -> noite -> pelo -> pedido -> estrada -> capital -> fim_boi | fim_cal; `longe` se chegar a Tharion antes (a Rina devolve ao ponto em que parou).
- Atores: `sangue_villager_17_rina`, `tharion_merchant_0004_kala`. Reagem: Farejo, Lobato, Safa, Miu; Ashen só na chamada.
- `visita_come_primeiro` intocada. Lobato não é chamado de irmão da Rina (em `lacos.json` é; na missão longa ele é filho único do Hurko: conferir).

## Lugares (off CHUTADOS: conferir chão livre, longe de rua, casa, roda [-24,104] e canto [-112,150])
- sangue: `varal` [176,104], `mata` [720,480] (javali), `trecho` [0,-420] (rumo de Tharion a conferir). tharion: `capital` [0,56].

## Arte que falta
- Peças `couro_esticado`, `couro_peludo`, `saco_pelo`, `couro_largado` (base: `varal` de `tools/world/pack_vila.py`). Aro de tambor no varal. Som do tambor e do rasgo.

## Código que falta
- Id em `_ativas.json`; `Rebirth` limpar `comeco_sangue_*`; testes de chamada, marcas e smoke-missoes.
- `peca` e `when` nos pontos; `player_village` (pendências dos outros começos).
- Conferir no jogo: `complete_obj` e `goto` vindos de ponto/tópico, `watch` do nó `noite` (6 h no nó, entre 5h e 9h), javali morto por outro contar.

## Ajustes sobre o aprovado
- "Três madrugadas" virou três raspagens na mesma madrugada, para a espera não passar de um dia de jogo.
- O jogador raspa junto (ponto no varal), como na tabela do lote.
