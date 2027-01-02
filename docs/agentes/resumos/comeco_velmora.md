# Começo de Velmora: "O rascunho" (01/01/2027, não testado no jogo)

## Pronto
- `data/quests/comeco_velmora.json` (6 nós, 50 tópicos). NÃO está em `_ativas.json`.
- 15 fatos `velmora_*` em `facts.json`; 3 curiosidades em `descobertas.json`. Nenhum morador mudou.
- `check_dialogos.py` = 0; `check_dados.py` só os 3 avisos conhecidos. Godot não rodado.
- Passos: papel (start) | longe -> estrada -> capital -> fim_bonita | fim_rascunho. O rascunho se cata no chão; reserva: Lisandro entrega.
- Nessa avisa que decide a barraca pela carta antes de qualquer opção de entregar.
- Voltas: bonita, Lucan 3 dias. Rascunho, Tavin mudo até o 3º dia e depois conta a segunda carta (Lisandro comenta).

## Lugares (off de `velmora`, CHUTADOS: conferir chão livre, longe de rua/porta)
- `papel` [96, 64]: porta da oficina do Tavin (`velmora_b10`, onde o Lucan também mora).
- `balcao` [-160, -64]: janela do Lucan, mesma casa. `capital` = Tharion.

## Arte que falta
- `papel_amassado`: folha deitada no chão, com sombra (não o ícone `carta.png`).
- `folha_secando`: folha na janela ou no peitoril.

## Código que falta
- Id em `_ativas.json`; `Rebirth` limpar `comeco_velmora_*`; incluir nos testes de chamada/marcas/smoke-missoes.
- `peca` nos pontos ainda não é lida; `player_village` (mesma pendência de Nerath). O `when.knows` no ponto `bolso`: conferir que o ponto respeita.
- Depois de catado, o `papel_amassado` deve sumir (`not_knows velmora_rascunho` na peça).
- Nessa vir à festa: NÃO usar visitante de `events.json` (criaria uma segunda Nessa). Precisa mudar a própria Nessa de vila por um dia (`fim_bonita`). Hoje só a fala diz que ela vem.

## Propostas de fato novo (a confirmar)
- Nessa compra caderno do Tavin há quatro anos e tem proposta de ficar de vez com a barraca em Tharion.
- Bonita: ela larga a barraca e vai à festa. Rascunho: assina a barraca e fica.
- Tinta de copista leva um dia para secar; Amberk vendeu do mesmo pote aos dois. A mancha passa para o dedo da Nessa.
