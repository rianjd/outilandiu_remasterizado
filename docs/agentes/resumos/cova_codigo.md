# Cova de Ravendell: o que fica no mundo (branch `cova_codigo`, 29/12)
Base: `dicas_cova` + `juntar5` (de `../colisoes`). Depois do merge: `godot --headless --import` (classe nova), senão o teste não compila.

## Pronto
- `"while": "sempre"` vale para objeto, agenda, conversa e aviso de qualquer missão (`QuestSystem._dura`). Coveiro: agendas com os nós `fim_*`.
- Condição `flag_dias_min: {"marca": n}` (`DialogueRules`; o dia é anotado por `QuestRules.marca` em `world_flags.dias`). Vira à meia-noite;
  marca sem dia (save antigo) já vale. Xícara fria de `fim_paz` só no dia seguinte.
- A cada tique da missão os pontos se redesenham e o interior aberto põe, tira e arruma (`QuestInteract.ve`, `Interior._add_quest_interacts`).
  Lado a lado só o que aparece junto.
- Lugar `xicara` em `room_inn.json` (264,220) e `room_inn_cottage.json` (160,136), e no `pack_interior.py`.
- Testes: `cova` 245/0; mina 161, smoke-missoes 108, smoke-npcs 80, smoke-mundo 95, reencarnar 47, itens 67, tudo 0 falhas. check_dados/dialogos 0.

## Frequência das falas soltas (2000 cumprimentos por caso, `CovaMissao.tscn -- --saves-dir=X --freq`)
Cova em 100 (logo depois / dias depois / costume): nome 9.9 / 8.0 / 14.5; inventado 9.6 / 6.7 / 9.5; lisa 9.2 / 5.5 / 11.9.
Fala da cova logo após outra: 0.2 a 2.1. Mesmo morador repete a mesma: 2.6 a 6.5. Abaixo de 1 em 3: sem ajuste.

## Para `arte`
Mesa com cadeira puxada e a xícara, ~48x40, base no meio do ponto `xicara`. Estados: noite (vapor), manhã vazia, cheia e fria com pele;
pedra lisa: cadeira virada para a porta. Hoje é o ícone `caneca` no chão.

## Falta / não conferido
- Nada foi visto na tela (xícara, riscos, vela).
- Missão já terminada num save não relê o JSON (`_sync_with_data` só nas ativas): guarda o ponto como era.
- `fim_corrido` tratado como pedra com nome (só se chega nele por `chega_nome`/`chega_inventado`).
- Para `historia`: `xicara_ivo_paz` de `espera_lisa` nunca aparece (`tadeu_paz` só vem de `fim_paz`, que sai de `espera_nome`/`chega_nome`).
