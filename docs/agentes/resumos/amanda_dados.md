# "A casa no meio do campo" (`casa_amanda`), ficha inteira em dados (branch amanda_dados2)

## Entrou (missão DESLIGADA: `_ativas.json` intocado)
- `data/quests/casa_amanda.json`: casa, escamas, Amanda; Pedrafria, porão, três finais, conversas, reação e boatos.
- `data/world/events.json`: visitantes `visit_amanda(_porao|_chamine)`, `visit_orla(_porao|_depois)`, `visit_teo`, `visit_nive`,
  `visit_velho` (nome Sárvio). `data/world/descobertas.json`: anotações `casa_*`.
- Falas de visitante pedem a marca dele (`flag casa_orla`, `casa_teo`...), porque `npc_id` não aceita `visit_*`.
- Nós novos: infiltrar (var `sinais` >= 3) > descer > porao > soltando > volta_solto > fim_solto;
  porao > trato > volta_trato > fim_trato; porao > jurado > vigilia > fim_preso.
- Quem pula: a chaminé existe desde `voltar` (3 passos de noite); Amanda pergunta "Ela está comendo?".

## Falta no código (antes de ligar; 1-5 e 10 feitos, ver amanda_codigo.md)
6. Porão, Casa Morna, escada e chaminé são pontos a céu aberto em torno de `santuario` [-1936,-832] (ids em nodes.*.on_enter):
   virar interior em dois andares. Offsets de remo_gel, caderno_ingo, lanca_salao, pedra_canta_baixa e depósito são estimados.
7. Vigia que vê (`witnesses_of`): pôr para fora, flag `amanda_posto_fora`, chaminé guardada (tirar `chamine_gelo`), crime só em Pedrafria.
   Ataque a vigia desmaia; fala de Orla "Levanta, Teo. Nós não morremos disso." sem gatilho ainda.
8. Vigias soprando gelo em `soltando`; voo, teto rachado, chuva; noite da esteira avançar até a manhã.
9. `margot_solto`: Pedrafria não vende por um dia, Gel deixa peixe na porta, Ingo e a menina mudam para Brisa.
   `margot_preso`: fama boa em Pedrafria e ruim em Brisa; Amanda não aparece mais (porta fechada).
11. Testes que faltam: moradores da tabela mortos, save nas esperas, glaciani, draco e mago.

## Falta de arte
Casa torta, galpão, canteiro, queimado (normal, geada, com Margot), sulcos, batente, colher, panela, escama, ovo, flor no gelo,
argolas presas/partidas, trenó, pedra dos nomes (com corrente), porão e Casa Morna, lança, remo, caderno, desenho da Nive,
Margot (porão, voo), Amanda ajoelhada, Orla e Teo glaciani. Os pontos de interação não têm `icon`.

## A confirmar (fatos pequenos novos)
- Brisa vê um trenó com gente de capuz branco; Tara vende a aveia; Cinza via fumaça na casa.
- Nessa (moradora) é a mãe da Nive; o velho da Casa Morna se chama Sárvio; Gel diz que o peso do salão era "lembrança da fenda".
- Lago Branco, doze dias e caçadas entram nas falas como estão na ficha.

## Não conferido
Nada jogado nem aberto no Godot. Missão ligada só no `check_dialogos`: apenas "sem chamada" (esperado).
