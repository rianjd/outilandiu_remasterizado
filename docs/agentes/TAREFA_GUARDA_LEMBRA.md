# Tarefa: quem participou lembra que participou (codigo, 28/12)
Visto pelo usuário: bateu num guarda, se rendeu, foi escoltado por ele, e ao conversar o guarda disse "Oi, Rian. Você se rendeu. Eu vi a escolta começar.", como quem só assistiu.

## Já apurado (não refazer)
- O golpe fica gravado (`NpcManager.on_npc_hit_by_player` -> `NpcState.remember`), mas `NpcState.unspoken()` só devolve lembrança de OUTRO dia. No mesmo dia ele cala o golpe e cai em `memory_remark` (notícia).
- `Justice` grava `surrender` sem dizer quem escoltou. O escolta entra só como testemunha (`w`) e recebe fala de testemunha (`bank_deed_remark`, `deed_seen`). Vale igual para `judged`, `escort_fled`, `expulso` e para a vítima em `crime_reported`.
- O cumprimento vem de `relation_label()`: um golpe tira 8 e "rival" começa em -10, então com um golpe ele ainda cumprimenta normal.

## Regra
Todo fato diz quem participou e em que papel (vítima, escolta, líder que julgou). Quem participou fala do que viveu; testemunha fala do que viu; os outros, do que ouviram. Vale para qualquer fato e qualquer NPC, por dado, sem `if` por guarda.
- Lembrança do mesmo dia pode ser dita se for grave (peso em `boatos.json`) e já tiver acabado (ele não está lutando nem escoltando).
- O tom do cumprimento segue o que ele lembra: quem apanhou hoje não diz "oi" de amigo, mesmo com a relação ainda no meio.
- Depois de o jogador pagar ou cumprir a pena, o guarda sabe disso e muda a fala.
- Resposta do jogador (consertar, "paguei o que devia", negar) fica na lembrança dele.
- Falas novas: no máximo 8, curtas, no tom das outras; entregar o texto exato, porque passam pelo usuário.
