# Começo de Vale da Lua: "Três batidas" (01/01/2027, não testado no jogo)

## Pronto
- `data/quests/comeco_vale_lua.json` (9 nós, 45 tópicos). NÃO está em `_ativas.json`.
- 14 fatos `vale_lua_*` em `facts.json`; 2 curiosidades em `descobertas.json`. Nenhum morador mudou.
- Passos: batidas (seguir) -> no -> antes (porta do Soot) -> pedido -> estrada -> capital -> fim_cha | fim_ferrolho; `longe` se chegar a Tharion antes (Tenda puxa).
- Andar do Vitor: `schedules` (porta_a 21-23, porta_b 23-1, porta_soot 1-3). Pontos com hora em dois pedaços na meia-noite.
- Reagem: Thistle, Zara (guard_0094_rim), Lona (merchant_0013), Bertoldo, Mika, Soot.

## Lugares (off CHUTADOS: conferir chão livre, porta e rumo de Tharion)
- vale_lua: `porta_a` [-224,48], `porta_b` [0,80], `porta_soot` [224,48], `porta_vitor` [-64,-128], `trecho` [-420,0].
- tharion: `capital` [0,56].
- Melhor amarrar porta_soot e porta_vitor às portas reais (`vale_lua_b17`, `vale_lua_b11`); a agenda anda 20 s por hora de jogo, as portas têm de ficar perto.

## Arte que falta
- Marcas de nó de dedo nas portas, pegadas descalças, corda com laço, ferrolho na porta. Vitor de olhos fechados e o gesto de bater (hoje só `look_around`); som das três batidas.

## Código que falta
- Id em `_ativas.json`; `Rebirth` limpar `comeco_vale_lua_*`; `CASOS` em `tests/comeco_regras.gd`; `player_village`.
- "Sem tocha": nada confere se a pessoa está com luz na mão (hoje só no texto).
- Thistle recusar cama e comida depois do ferrolho (hoje só fala).
- Abrir o ferrolho quando o Soot chama (ponto depois do fim).
- Conferir se ponto de missão aceita `quest.complete_obj` em `effects` e se a agenda tira o Vitor de casa na hora de dormir.

## A confirmar
- Vitor mora com Bertoldo (`vale_lua_b11`): o ferrolho tranca a porta da casa dos dois? Mudar de casa ou ler como porta do quarto.
- Fatos novos: as batidas também na porta dele; pegadas até onde se vê a primeira casa; Ashen diz que chá fraco não serve; Vale sem argola nas portas (chamada).
