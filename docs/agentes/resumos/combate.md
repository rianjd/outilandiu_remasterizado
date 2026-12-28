# Combate: resumo (2026-12-28)

## Pronto (partes 1 e 2 de TAREFA_COMBATE.md)
- Vida e dano por tabela. Fatores gerais: `data/world/criaturas.json` -> `combate.vida` e `combate.dano` (1.0).
- Tipos em `combate.tipos` (golpes / aguenta): bando 3.4/9.5, comum 6/7, pesado 10.3/4.5, chefe 28/4.5.
- Cada monstro: `luta` + fatores `vida`/`dano` (subespécie). Sem `luta` (bicho de caça) nada muda. Lobo é bando.
- `combate.referencia`: ataque [6,16,18] e vida [100,120,145] do jogador (dude) nos níveis 1, 5, 10 (soco; espada de ferro; espada de brasa).
- Antes: monstro não crescia com o nível, jogador sim (nível 5: goblin caía em 1 golpe e precisava de 20 para matar).
- Conversão só na troca jogador <-> monstro: `Enemy.vale_o_golpe()` (em `take_damage`/`sofre`) e `Enemy.peso_no_jogador()`
  (em `_attack` e `EspecialBicho.atinge`, que cobre especial, perigo e estado). `max_health`/`attack_damage` intactos.
- Chefe = meta `quest_boss`: tipo chefe; `hp_mult`/`dmg_mult` da missão não contam contra o jogador.
- Save: formato e vida do jogador não mudaram, nada a converter.
- Teste: `tests/combate_regras.gd`, parte `combate` (`TABELA=<arquivo>` grava a tabela).
- Medidas: `/home/cda/.cache/outilandiu-agentes/previas/combate/antes.tsv` e `depois.tsv`.

## Para o agente do empurrão (parte 3, não mexida)
- Inimigo: fim de `Enemy.take_damage` (tween com `NavService.empurrao`, parâmetro `empurra`, padrão 10).
- Jogador: só `EspecialBicho.atinge` empurra; golpe comum (`Enemy._attack`) não empurra.
- `Enemy.take_damage` recebe o dano em unidades do jogador e converte: para "força do golpe", usar o valor convertido
  dividido por `max_health` (já vai assim para `Efeitos.acerto`).
- `combate` em `criaturas.json` é o lugar do fator geral `empurrao`.

## Não precisa ler
Player.gd (não mudou).

## Aberto
- Referência é o personagem sem evolução; espécie que evolui ou arma acima da referência mata mais rápido.
- Nível 1 com espada achada cedo: goblin cai em 2 golpes. Se incomodar, subir `referencia.dano[0]`.
- Guarda contra monstro segue como antes. Magia e especial seguem proporcionais ao ataque, sem medição própria.

## Testes (28/12)
`python3 tools/testes.py criaturas smoke-combate smoke-corpos especial combate`: smoke-combate 115/0, smoke-corpos 295/0,
especial 329/0, combate 7/0, criaturas 210/3 (as três falhas já conhecidas).
`tests/smoke.gd`: o javali das provas de espada e fogo agora sobrevive; fica desligado durante `_test_golpes`.

## Empurrão (parte 3, feito em 28/12; vale sobre a seção "Para o agente do empurrão")
- Uma regra: `NavService.tranco` (força / peso * `combate.empurrao`, máx 80 px, 0,18 s; seguido em 0,9 s vale metade a cada vez).
- Força do golpe comum: `combate.tipos.<tipo>.empurra` (bando 12, comum 20, pesado 48, chefe 56) ou `tranco.golpe` 12 (jogador, gente, bicho sem `luta`).
  Magia e especial: o `empurra` que já tinham (sem ele não empurra; poça não empurra).
- Peso: `peso` em criaturas.json (bichos) e especies.json (povos); sem o campo, 1.0.
- `empurra = -1` em take_hit/take_damage quer dizer golpe comum de quem bateu.
- Teste na parte `combate`: `_empurrao()` em tests/combate_regras.gd.
- Não visto na tela (falta o usuário sentir o jogo).

## Nível, parte A (28/12, TAREFA_NIVEIS.md)
- Registro: `kill`/`boss_kill`/`cacou`/`npc_dead` ganham `nivel` (quem morreu) e `nivel_quem` (quem matou); `player_down` ganha `nivel`, `algoz`, `nivel_quem`.
- Vai para WorldMemory (e PlayerLog pelo mesmo registro; caça longe de povo, só PlayerLog). Nada existente mudou. NPC ainda não reage ao número.
- Regra em `criaturas.json: combate.nivel` e `configs/EnemyConfig.gd` (bloco "Nível"): fator 1,07 por nível de diferença em todo golpe, teto 70% só com vida cheia e com autor.
- Parte B troca só `EnemyConfig.faixa_em(pos)` (e `lugar.peso`); `nivel_em`, bando, guarda (teto da faixa) e missão (típico, peso 0.5) saem dela.
- Missão: `nivel` no item de inimigo do JSON (nenhum preenchido). Morador comum: `combate.nivel.morador` 5.
- Jogador: máximo `combate.nivel.max` 50; ataque x(1 + 0,02 por nível) em `Player.stat_total`; `combate.referencia` vai até 50.
- Parte B: experiência (`xp` do monstro, `GameData.xp_to_next`), "Nv" na barra de vida, evolução 15/35. Cura, comida e preço não foram revistos para nível 50.
- Testes (28/12): combate 30/0, smoke-combate 115/0, smoke-missoes 108/0, smoke-corpos 295/0, especial 329/0, drops 40/0, criaturas 211/2 (conhecidas: bioma, 10 vivas).
- Em teste, matar de um golpe com autor exige `health` abaixo de cheio; boneco de prova precisa de `nivel` fixo. Sorteio de nível usa RNG à parte (senão muda o acaso dos testes de fuga).

## Nível, parte B (28/12; feito)
- Teto de 70% agora só no jogador (`Player.take_damage`); bicho e gente sem teto.
- Lugar: `criaturas.json: combate.nivel.lugar` (marcos de distância até a cidade de nascimento; estrada principal = 10000 px + distância dela). `EnemyConfig.ermo/lugar_em/faixa_em/nivel_em`.
- Terra (água > 0 é terra!): 34% até 15, 48% meio/transição, 18% mínimo 17+ (14% já 25-50). Marcos 2500/4000/6000/8000/10500/12500, estrada 6500. Até 2500 px da cidade: 1 a 8.
- XP: `combate.experiencia`; `EnemyConfig.xp_de/xp_para_subir` (9 lutas no nv 1, 74 no 49). Missões não mudadas: 45 XP vale ~4 lutas no nv 1, ~1,5 no 15.
- Evolução: `especies.json: evolucao` (15/35; "antes" 5/10 para save sem `stage`). Save grava `stage`.
- Tela: `Enemy._poe_nivel/pinta_nivel`, cores em `combate.nivel.tela` (+5 laranja, +10 vermelho).
- Boato de região perigosa: NÃO feito. Falta fato novo (região) em boatos.json/WorldMemory e falas do agente `historia`.
- Testes (28/12, parte B): combate 38/0, criaturas 210/3 (2 conhecidas + "preso: não anda", intermitente), smoke-combate 115/0, especial 329/0, drops 40/0, mundo 70/0 (mina 11/12 falharam em 2 de 4 rodadas, causa não achada), smoke-missoes 108/0, smoke-corpos 295/0. Não rodados: SaveAntigo, reencarnar, demais smoke.
