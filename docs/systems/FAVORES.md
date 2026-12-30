# Favores e checklists

Missão comum (`data/quests/<id>.json`, `tipo` favor ou checklist) com o bloco `chegada`. Quem chama é
`scripts/quest/Favores.gd`; números em `data/world/favores.json`. Formato para escrever: `docs/agentes/resumos/favores.md`.

## Primeira chegada e quem vem de longe
A primeira da vida não é sorteio: vem depois de `primeira_s` (20 a 40 s) livre na vila. Quem corre vem de até
700 px (`jeito.corre`). O pedido também se abre pela fala: quem tem favor que serve agora (menos a distância e
o sorteio) mostra "?"; falar com a pessoa abre na hora (na carga, a peça vai ao chão, sem telinha).

## Marcas "?" e "!" (`scripts/ui/Marcas.gd`, `data/ui/marcas.json`)
"?" = falar com ele começa a missão (favor que serve, ou missão de tipo em `abrem` sem `chegada` cujo tópico
dá `start`). Descoberta não dá "?" a ninguém. "!" = é com ele o passo de agora de missão ativa (objetivo
talk/manual com ator, ou tópico com pessoa marcada que leva a `goto`/`complete_obj`); vale mais que "?".
Some em conversa, luta, sono, dentro de casa, além de 260 px e desligada em Opções. Não grava nada: o pedido
aberto pela fala entra no `PlayerLog` "favor" como o outro, e a vila reage igual.

Nas falas: `Marcas.anda` põe o "!" pequeno na frente da opção que traz algo novo a uma missão ativa (passo, conta, fato
que falta ou "Sabe onde está X?" de quem o passo manda procurar). Essa pergunta não gasta paciência, e o nome citado no diário vale em toda vila que tenha ator da missão.

## Ritmo
Um chamando por vez e um aceito por vez; um por dia de jogo. Não vem com luta, conversa, interior, legenda,
carga na rua, criatura ou ponto de outra missão por perto. Não pedem com reputação ruim ou crime na vila, nem
quem não gosta do jogador. Volta depois de `volta.dias`, no máximo mais uma vez (variante `volta`). Dono morto:
não vem; já aceito, acaba (`ending: "perdeu"`).

## Log e matriz
- `PlayerLog` "favor" {ref, npc, village, como}: chegou | aceitou | recusou | ignorou | perdeu | largou.
  Plantar, colher, matar, carregar e concluir já eram gravados por quem os faz.
- `WorldMemory` "favor" {quest, npc, como}: só **recusou** e **ignorou** (`noticia`), alcance "perto", 6 dias.
  Sabe quem pediu e quem viu; quem pediu guarda na memória dele. Concluído vira "quest_done", como toda missão.
  Morte do dono já é "npc_dead".
- Relação: ignorar e recusar não custam nada (`valor` zerado, mudável em dado). Carregar e largar seguem carga.json.
- Falas reagem por `quest_favor: {id: ["recusou","ignorou","aceitou","perdeu","largou"]}`, `quest_ending`,
  `quest_vez` e a memória de sempre. Nenhuma fala foi escrita.
- Reencarnação apaga `world_flags.favores` e os avisos pendentes. O pedido aberto não vai no save.
- O WorldDirector não simula favor: o mundo não anda com o jogo fechado.
