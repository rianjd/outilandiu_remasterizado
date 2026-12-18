# Prompt para a IA de falas: reputação, crime e denúncia

Este pedido complementa `ia_falas_conversas.md` e `ia_correcao_geral.md`. O formato dos bancos é o mesmo de sempre: um arquivo `data/dialogue/bank_<intent>.json` com uma lista de entradas `{id, intent, text, tags, weight, conditions, effects, actions}`. O jogo carrega os arquivos novos sozinho, e nenhum código precisa mudar.

Regra de ouro: cada texto deve aparecer uma única vez. Não repita o mesmo `text` em várias entradas mudando só as tags. Escreva falas curtas, de 4 a 14 palavras, que caibam num balão.

## 1. Como o jogo funciona (o que as falas precisam respeitar)

**Reputação por vila**

Cada vila guarda a reputação do jogador, de −100 a 100. Brasa pode odiar o jogador enquanto outra vila o trata como herói. O NPC recebe essa reputação em dois campos:

- `rep`: a faixa, que é uma de `hated` (≤ −50), `distrusted` (≤ −15), `neutral`, `liked` (≥ 15) ou `hero` (≥ 50);
- `village_rep`: o número.

**O que muda a reputação**

| Fato | Variação | Quando conta |
|---|---|---|
| Bater num NPC | −5 | só se for denunciado |
| Matar um NPC | −40 | só se for denunciado |
| Roubar e ser pego pela vítima | −15 | só se for denunciado |
| Roubar e alguém ver | −10 | só se for denunciado |
| Matar um monstro na frente de alguém | +3 | na hora, na vila de quem viu |
| Ajudar com um pedido de item | +4 | na hora |
| Salvar um NPC que o monstro atacava | +6 | na hora |
| Concluir uma missão | +8 | na hora |

**Crime estilo GTA: só existe se alguém denunciar**

- Quem vê o crime vira testemunha: qualquer NPC perto, com linha de visão livre (casa e muro bloqueiam, e de costas ele só percebe de perto). A vítima viva também vira testemunha.
- Feito bom vale o mesmo: só conta se alguém viu. Quem viu às vezes comenta na hora (banco `witness_praise`).
- A testemunha corre até um guarda. Se não houver guarda por perto, ela denuncia depois de uns 25 segundos.
- Se a testemunha morrer ou desmaiar antes de denunciar, ninguém fica sabendo. Isso permite jogar furtivo.
- Um guarda que vê o crime denuncia na hora.
- Na denúncia, a reputação cai e os guardas próximos perseguem o jogador por 30 segundos, ou por 2 minutos se ele matou alguém.
- Quando a reputação chega a −60 ou menos, os guardas da vila atacam o jogador assim que o veem.

**Roubo**

O jogador rouba com a tecla R, perto de um NPC. Cada NPC só pode ser roubado uma vez por dia, e o roubo dá algumas moedas.

**Fala de abertura**

Uma vez por dia, quando `rep` não é `neutral`, o NPC abre a conversa com uma fala de `rep_remark`.

## 2. Bancos para criar

Coloque a tag `rep` nos dois primeiros bancos. Use também as tags que já existem (`role`, `species`, `mood`, `phase`, `relation`) para dar voz própria a cada um.

| Banco (intent) | Quando aparece | Quantas falas |
|---|---|---|
| `rep_remark` | Abre a conversa uma vez por dia. Precisa da tag `rep`. | 15 por faixa não neutra: `hated`, `distrusted`, `liked`, `hero` (60 no total) |
| `rep_bark` | Fala solta ao passar pelo jogador. Precisa da tag `rep`. | 12 por faixa não neutra (48 no total) |
| `npc_hurt` | O NPC apanhou do jogador. | 25 |
| `guard_arrest` | O guarda recebeu a denúncia e parte para cima do jogador. | 25, só com a tag `role: guard` |
| `witness_flee` | A testemunha corre para chamar os guardas. | 20 |
| `steal_caught` | A vítima pegou o jogador roubando. | 15 |
| `steal_seen` | Alguém viu o jogador roubar outra pessoa. | 15 |
| `steal_empty` | O jogador tenta roubar quem já foi roubado hoje. | 8 |
| `saved_thanks` | O jogador matou o monstro que atacava este NPC. | 20 |
| `witness_praise` | Um NPC que viu o jogador matar um monstro comenta na hora. | 20 |

**Exemplos de tom (não copie)**

- `hated`: "Saia da minha frente antes que eu grite." Um guarda diria: "Mais um passo e você dorme na cela."
- `distrusted`: "Ouvi coisas sobre você. Mantenha distância."
- `liked`: "Que bom te ver por aqui de novo."
- `hero`: "As crianças contam histórias suas na praça!" Um mercador diria: "Para você, o melhor da banca."
- `witness_flee`: "Guardas! Ele atacou o ferreiro!" é proibido, porque inventa um nome. Escreva "Guardas! Socorro, ali!" ou use `{about_name}`.

## 3. Memória do mundo (eventos novos que os NPCs podem citar)

O jogo grava estes eventos novos na memória do mundo. Eles aparecem em dois bancos:

- em `world_reaction`, como fala solta, com a tag `event` igual ao tipo (use também `event_recent` nas condições, como nos outros);
- em `deed_remark`, quando o NPC comenta o que o jogador fez, com a tag `deed` igual ao tipo. Isso vale só para `crime_reported` e `saved_npc`.

- `crime_reported`: houve uma denúncia contra o jogador. O campo `reason` traz o crime (`hit_npc`, `kill_npc`, `steal_caught` ou `steal_seen`).
- `crime_unseen`: aconteceu um crime sem culpado conhecido, por exemplo alguém sumiu ou apareceu ferido. O NPC **não pode** acusar o jogador. Ele fala de "alguém", de mistério ou de medo.
- `saved_npc`: o jogador salvou alguém de um monstro.

Escreva para `world_reaction`: 20 falas de `crime_unseen` (desconfiança vaga, como "Dizem que tem ladrão rondando à noite."), 15 de `crime_reported` e 15 de `saved_npc`. Para `deed_remark`, escreva 15 de `crime_reported` e 15 de `saved_npc`.

## 4. Regras

1. Não cite nome inventado. Para gente, use só os marcadores `{player}`, `{name}`, `{village}`, `{about_name}`, `{healer_name}` e `{bond_name}`.
2. Só fale do jogador como culpado quando houver denúncia, ou seja, quando `rep` não for `neutral` ou quando o evento for `crime_reported`.
3. Guarda fala como autoridade, mercador fala de negócio e criança fala com medo ou admiração.
4. Pode colocar efeitos de relação nas entradas, como `{"relation_delta": -2}` em `rep_remark hated`. Não use efeitos de reputação, porque quem muda a reputação é o código.

## Checklist de entrega

- [ ] Os 9 bancos da seção 2, com as quantidades pedidas e todos os textos únicos.
- [ ] As falas da seção 3 em `world_reaction` (tag `event`) e em `deed_remark` (tag `deed`).
- [ ] Nenhum nome inventado e todo JSON válido. Hoje o `topics.json` está quebrado perto da linha 2267: corrija.

## 5. Humor da vila (todos os moradores herdam)

O contexto dos NPCs tem um campo novo, `village_mood`:

| Valor | Quando | O que acontece |
|---|---|---|
| `alarm` | Os guardas estão caçando o jogador. | Ninguém conversa e os civis fogem. Com `mood: scared`, o civil fala do banco `refuse`; o guarda fala do banco `guard_arrest`. |
| `hostile` | A reputação está em `hated`. | Todos tratam o jogador como `rival`, com `mood: angry`. |
| `wary` | A reputação está em `distrusted`. | Ninguém passa de `stranger`. |

No banco `refuse`, escreva 15 falas com `mood: scared`, para o civil em pânico ("Fique longe de mim!"). Elas não podem soar como as recusas comuns de rival.
