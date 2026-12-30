# Carroça de boi, arte (branch `carroca_arte`, a partir de `carroca`)

Estado: folha gravada, **espera o OK do usuário**; nada ligado no jogo.
Prévia: `previas/carroca/carroca.png` e `carroca.gif`.

- Gerador: `tools/sprites/carroca_boi.py` (grava `images/pack/carroca_boi.png`, `.json`, `carroca_boi_sombra.png`);
  prévia: `tools/sprites/carroca_boi_previa.py <pasta>`. Os dois com `.venv/bin/python`, ~1 min.
- Origem: tábuas, varas, palha da `carroca` de `pack_vila.py` (sem as moitas); roda nos tons da de lá, só com a cruz;
  boi = `vaca()` de `animais.py` sem úbere, castanho, 1,1x. Novos: canga, canzis, varais, cordas, banco, vistas de frente e de costas.

## json (não é o formato do PackSprite: é grade, como `images/sprites`)
- `cell` 144x112, `anchor` [72, 74] = chão na frente do lastro (o boi fica adiante, o lastro atrás). `olha` 1 = lado desenhado para a direita.
- `anims`: `parada_` e `andando_` + `lado|baixo|cima` {row, frames 8, fps, loop}: parada 5 fps, andando 16,98 fps = 100 px/s
  (`passada`). Outra velocidade: `speed_scale = vel / passada`, senão a pata e a roda escorregam.
- `frente_<anim>`: mesma grade, só o que passa por cima do carroceiro. Ordem: sombra, `<anim>`, carroceiro, `frente_<anim>`.
- `shadow`: folha da sombra, mesma célula e linha (as linhas `frente_` são vazias). Alfa já pronto.
- `assento`: onde ficam os PÉS do morador (em `idle_right|down|up`), a partir da base; espelhado, x troca de sinal.
  `assento_sobe`: quadros do andar em que ele sobe 1 px com o lastro.
- `ordem`: linha do y-sort (px abaixo da base) por direção. `pe`: caixa sólida [x, y, w, h] por direção.

## O que o código muda em `scenes/world/Carroca.gd`
- `_desenha`: trocar o PackSprite por AnimatedSprite2D (sombra, folha, frente) num nó em y = `ordem`; `--import` antes.
- `_anda`: direção pelo rumo: lado se |dx| >= |dy|, senão baixo/cima; hoje só espelha. `andou` falso = `parada_`.
- Carroceiro no assento em "parte" e "segue" (hoje ele é apagado em `_marca_saida`).
- `data/world/carroca.json`: `peca`, e `carroceiro.lado` [34, 4] cai em cima do boi: usar algo como [-10, 24]. Conferir se a
  parada tem 116 px livres na largura.

## Limite conhecido
- Para baixo e para cima a pata anda na profundidade encurtada (0,42), como em todo bicho do jogo: ali o chão corre mais que ela.
- 8 quadros a 100 px/s é trote, não passo: a passo, a pata escorregaria ou bateria rápido demais. Sem diagonais.
- Não testado no Godot.

Não precisa ler: `monstros_motor.py`, `docs/ARTE.md` inteiro.
