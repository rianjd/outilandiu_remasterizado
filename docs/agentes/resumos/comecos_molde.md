# Molde dos 12 começos (modelo: `data/quests/comeco_brasa.json`)

Brasa ("O peixe do morro", aprovada em 01/01) é o modelo dos 11 curtos. Tabela em `../missoes/abertura_capital.md`. Cada personagem só recebe o começo da cidade natal, uma vez por vida.
Uma cidade por agente. Copie o arquivo de Brasa e troque; não precisa de código.

## Passos
1. Ler só: a linha da cidade na tabela; `data/npcs/<vila>.json` (quem conta + 3: um não acredita, um tem medo, um já viu);
   umas 10 falas do povo; o tópico `q_lago_nasc_<especie>` em `mina_do_lago.json` (a emenda já existe: não repetir nem contradizer).
2. `comeco_<vila>.json`: `tipo` "descoberta" (nunca ganha "?"), `id`, `title`, `summary`.
3. `actors`: quem conta por molde (`role` + `village`, `essential`), sem `npc`: assim ele só fica preso à missão enquanto há tópico.
   Conferir que só um morador da vila tem o ofício; se não, usar `npc`.
4. `chamada`: fato, `vila`, `quando` (origem/cidade natal correspondente + `mina_do_lago` none), `onde`, falas: quem conta (`topico`),
   3 que reagem, guarda/estalajadeiro/mercador, e uma sem `quem`. A chamada não passa a dar "!".
5. `triggers`: `reach` no lugar da cena, `unknown`, mesmo `when`. Posição de lugar: tirar de favor já pronto ou de `world.json`
   (atenção: `continent.json` está em outra escala que o jogo).
6. Cena: ponto em `on_enter.interact` (`say`, `think`, `effects`); hora com `when: {hour_min, hour_max}` (há um ponto de dia
   que mostra o normal e outro na hora estranha).
7. 2 pontos de descoberta (um na cena, um no caminho da capital) + `curiosidade` que liga os dois + um tópico que os usa.
8. Nós: ver -> contar -> momento forte (cena à vista, com tópico de reserva para não perder) -> pedido -> carroca -> capital (escolha com alguém de lá) -> um fim `success` por escolha. Todo nó antes da capital tem `chegou`, `complete: any`; quem não começou, o de Tharion abre (`start`). Passo de falar é `manual` + `complete_obj`. Todo nó com `pensamentos` (último sem condição, todos com `onde`).
9. Conversa do pedido: 3 tons, todos com a fala EXATA da carroça. Nada de "vá"/"faça".
10. Escolha: cada fim dá `xp`, `money` e `world_flag` (`comeco_feito` + a do final) no mesmo `rewards`. Reações por flag (4 moradores, com resposta). Consequência que volta: `flag_dias_min`/`not_flag_dias_min` na flag do final; quem puxa conversa usa `"opens": true`, `say`, `next`.
11. Fora da missão: fatos em `data/dialogue/facts.json`, 2 entradas em `curiosidade` (`descobertas.json`), id em `_ativas.json`.
12. Conferir: `check_dialogos.py` (0) e `check_dados.py`, depois `tools/testes.py smoke-missoes marcas carroca chamada`.

## Não entregar
Príncipe, rainha, pó, selo, mina do lago. Ninguém explica a água. O povo não diz "Éter".

## Pendências
Lista para o código em `comecos_motivo.md` (inclui reinício por vida e `player_village`).
