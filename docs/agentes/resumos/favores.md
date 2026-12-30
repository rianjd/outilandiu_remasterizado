# Favores e checklists (branch `favores`): mecânica pronta, textos por escrever

Teste: `python3 -B tools/testes.py favores`. Regras e log: `docs/systems/FAVORES.md`. Exemplos completos:
`tests/missoes/favores/` (só de teste). Favor de verdade: `data/quests/<id>.json` e o id em `_ativas.json`
(não pede `chamada`). `dono` tem de ter `npc` fixo. Pôr `hint` em todo nó (a dica nunca some).

## Chegada
```json
"chegada": {"como": "corre", "vila": "brasa", "horas": [7,18], "px": [60,260], "espera_s": 40,
  "lugar": {"at": "brasa", "off": [0,0], "radius": 200}, "when": {}, "chama": ["..."], "desiste": ["..."]}
"chegada": {"como": "conversa", "vila": "brasa", "com": "outro", "chama": ["pedido, ao chegar perto"],
  "conversa": [{"quem": "dono", "text": "..."}, {"quem": "outro", "text": "..."}]}
"chegada": {"como": "carga", "vila": "brasa", "ate": {"ator": "outro"}, "peca": ["rua_brasa","barril_macas"],
  "falas": {"pede": ["..."], "vamos": [], "chegou": [], "largou": [], "abandonou": [], "desiste": [], "chama": [], "papo": []}}
"volta": {"dias": 3, "start_node": "variante", "chegada": {"chama": ["..."]}}
```
Carga: pegar do outro lado aceita; falas omitidas usam as de carga.json. `ate` também vale `{at, off}`.

## Aceitar e recusar (tópicos da missão; na carga não precisa)
`requires: {"quest_aberto": "<id>", "quest_actor": {"<id>": "dono"}}`, com `priority` alta e `repeatable`.
Sim: `effects.quest {"start": true, "bind": "dono"}`. Não: `effects.quest {"recusa": true}`.

## Objetivos (contam só depois de aceito)
```json
{"id":"p","type":"plant","crop":"trigo","qty":6,"where":{"place":"canteiro","radius":60},"text":"..."}   novo
{"id":"c","type":"harvest","crop":"trigo","qty":3,"text":"..."}                                          novo, conta unidades
{"id":"m","type":"kill","enemy":"wolf","qty":3,"tag":"t","where":{"place":"pasto","radius":300}}         já existia (+ on_enter.spawn_enemy)
{"id":"b","type":"collect","item":"NABO","qty":2}                                                        já existia (buscar)
{"id":"e","type":"manual","actor":"fora"}   + tópico com effects.quest {"take":{"CANECA":1},"complete_obj":"e"}  já existia (entregar; outra vila = ator de lá)
{"id":"l","type":"event","event":"carregou","actor":"dono","match":{"como":"chegou"}}                    carga
```

## Recompensa
`rewards`: money, give, xp como sempre; `"ensina": "<id de data/ui/teclas.json>"` mostra o aviso uma vez,
se o jogador ainda não usou. Novos ids: `semente`, `vender`, `usar_item` (gatilho `premio`).

## Falta

- Nada visto na tela (corrida, conversa, carga, diário, mapa): só por teste.
- Concluir favor vale como qualquer missão (`quest_done`: notícia "mundo", fama). Se for demais, decidir.
- Proposta pede coisas sem mecânica: erva na janela, feixe na porta, assar peixe como objetivo.

## Os 6 favores de Brasa (no jogo, 29/12)
- `data/quests/favor_{canteiro,chuva,lobo,barril,frasco,ferro}.json`, ligados em `_ativas.json`. `check_dados.py`: `quest_vez`/`quest_favor` entraram em MAPAS.
- Adaptado: 18h vira `watch` (paga menos, não falha); "Antes da chuva" só vem depois de o canteiro ter chegado uma vez; o saco do Bruno é conversa (sem item); Doran pergunta o nome em vez de já saber; feixe na porta, erva na janela e assar peixe ficam só na fala; 2a vez do Nico é o remo (madeira, sem viagem).
- Recusa grosseira: trust -1 e fala própria depois; ignorar/recusar: falas de quem pediu e de mais alguém.
- Missão da mina ligada: Tomé, Brida, Doran, Osvaldo e Lia são atores dela e não pedem favor enquanto ela estiver ativa (favores 1 a 3; 4 usa Osvaldo só como destino).
- Falta código/arte: saco como item; feixe e erva como peça no mundo; aviso de tecla próprio para mão do escudo e caneca; Mira e Sera precisam estar a até 420 px (conferir na rotina se o 5 chega).
- Nada visto na tela. Fato novo a aprovar: a galeria da mina "cantou a noite toda" quando Bruno trabalhava lá.
