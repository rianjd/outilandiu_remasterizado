# COMBATE: empurrão, vida e dano (usuário, 2026-12-28)
**Quem faz:** `codigo` (Sonnet). **Fila:** primeiro agente novo, assim que a otimização entrar na `main` (os dois mexem em `Enemy.gd`).
"ajustar knockback, tanto de monstros e player, ajustar vida e dano, tá muito fácil as lutas."

Leia só: `REGRAS.md`, `configs/EnemyConfig.gd`, `docs/systems/CRIATURAS.md`, a parte de números de `data/world/criaturas.json` e `especiais.json`, e, pelo índice, `Enemy.take_damage`, `Enemy.take_hit`, `Player.take_damage`, `NavService.empurrao`, `Especial.dano_total`, `EspecialBicho.atinge`.

## 1. Medir antes
Tabela por script, sem tela: para cada monstro e subespécie, no nível em que o jogador o encontra (1, 5 e 10), quantos golpes e segundos para matar, quantos golpes ele precisa para matar o jogador, e quanto por cento da vida uma luta tira de quem luta sem desviar e de quem desvia da metade. Arma e armadura que o jogador teria naquele nível.

## 2. Vida e dano
Pontos de partida do coordenador, a confirmar com a medição:
| Tipo | Golpes para matar | Golpes para matar o jogador |
|---|---|---|
| Bando (goblin, lobo, morcego) | 3 a 4 | 9 a 11 |
| Comum | 5 a 7 | 6 a 8 |
| Pesado (ogro, urso, troll, minotauro) | 9 a 12 | 4 a 5 |
| Chefe | 25 ou mais | 4 a 5 |
- Difícil por exigir atenção, não por demora: nada mata de um golpe só com a vida cheia, e todo golpe forte continua avisando antes.
- O começo do jogo não pode ficar cruel: no modo ???, morrer é definitivo. Nível 1 contra um inimigo comum da região inicial se vence com folga desviando.
- Animal comum de caça e guarda da vila não mudam.
- Número é dado (uma tabela por tipo, com a subespécie como fator), sem `if` por espécie. Conferir se a vida e o dano crescem com o nível do jogador e se é isso que facilita.

## 3. Empurrão
- Hoje o inimigo anda uns 10 px em 0,15 s; ver o que acontece com o jogador.
- Global: distância = força do golpe contra o peso de quem recebe. Leve voa mais, pesado quase não sai do lugar, e o golpe pesado do ogro joga o jogador longe. Vale igual para jogador, monstro, NPC e povos (anão pesa mais que fada).
- Arranque rápido que freia macio, sem teleporte e sem tremer. Para em parede, água e casa (`NavService.empurrao`). Não tira o jogador do dash nem o prende: um segundo empurrão seguido vale menos, e ninguém fica preso apanhando.
- Magia e especial usam a mesma regra, com o `empurra` que já têm.

## Não mudar
Quadro do acerto, desenho, efeitos aprovados, formato do save. Save antigo abre, e a vida atual do jogador é ajustada na mesma proporção.

## Entregar
Tabela antes e depois, teste das faixas acima e do empurrão (parede, peso, repetido), `CriaturasRegras` e Smoke sem falha. O usuário testa jogando: deixe os fatores gerais (vida, dano, empurrão) em um lugar só, fáceis de mexer.
