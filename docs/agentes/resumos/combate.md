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
