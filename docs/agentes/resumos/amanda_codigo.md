# Amanda: código, partes 1 e 2 (branch amanda_codigo). Missão LIGADA no projeto em 29/12 para o usuário testar a primeira metade.

## Feito (tudo por dado, vale para qualquer missão)
- Visitante sem morador `villager` na vila: `WorldDirector._moldes` (senão qualquer de casa; líder por último).
- Ficar depois do fim: `"fica": {condição}` na visita (events.json) vale no lugar do `when` com a missão acabada.
  Finais por `quest_ending`; prazo, se um dia quiser, por `quest_node_hours_max`. Amanda: solto/trato; Orla (depois): trato; Teo: trato/preso.
- `"while": "sempre"` nas conversas casa_fria, patio e silencio_vila.
- Item com variação no dado: `QuestDB.item_chave("LEATHER:perfeita")` em give/take; recompensas dos 3 finais trocadas.
- `ESCAMA_PRETA` (170, ícone provisório carvao.png; `"sabido"` muda o nome) e `OVO_MORNO` (171, ícone ovo.png).
- Efeito de missão aceita `"when"`: usado na linha do ovo que ficou (on_enter dos finais).
- `player_species` em `env_for`; `"sem_chamada": true` + tipo descoberta no check_dialogos; `passos` no check_dados.

## Teste
- `python3 -B tools/testes.py amanda` (tests/amanda_missao.gd; `QUAL=solto,trato,preso,pula,ovo`).
- O passo `oferta` é alcançado por `goto`: as conversas de ganhar a confiança (tom, esperas) não são testadas.

- `drops` tem 1 falha que já existe sem estas mudanças: "guarda morto larga 2 coisas do que vestia".

## Feito na parte 2: interiores (item 6)
- `data/world/interiores.json` + `scenes/interior/JsonInterior.gd` (genérico): portas lá fora, passagens entre andares, saída pela boca, peças e teto por condição, atores (Margot, folha carregada só em cena). Só existe com a missão ligada.
- `World.vai(bid, ponto)`; ponto de missão com `"building"`/`"spot"` e `"vai": {para, chega}`; visita com `"sala": [{em, spot, off, when}]` em events.json (`NpcManager.poe_na_sala`); na hora da agenda da missão a visita volta para a rua.
- Morrer no modo que volta (`Player.die`) chama `World.larga_interior` (vale para toda construção e a mina).
- Na rua continuam: pedra_canta_baixa, pedra_dos_frios, seguir_panela, banco_vigia (dentro do porão travaria a rota da chaminé, que pede `turnos_vigia`), chamine_gelo.

- Testes: `python3 -B tools/testes.py amanda mina smoke-missoes` = 206, 161, 114 OK, 0 falhas. Fotos sob `xvfb-run` pelo `tests/_Shots.tscn` (PROVA), conferidas.

## Falta / a confirmar
- Arte: não há Casa Morna por fora (a porta é o pé dos degraus do santuário, sem desenho próprio), nem o buraco da chaminé. `ovo_morno.png` existe e o item ainda usa `ovo.png`.
- Margot no trato some do porão (ficha: passa a deitar no pátio, sem peça lá fora ainda).
- Não há corpo de criança: Nive (7) usa o corpo adulto. `look` de Amanda, Orla e Teo espera OK.
- `passos` só tem `amanda_infiltra`; `margot_vista`, `amanda_ovo`, `margot_solto` sobrevivem à morte no meio.
- Itens 7 a 9 de amanda_dados.md (vigias, sopro, voo, vilas). `porta_santuario` e outros pontos: sem ícone.
