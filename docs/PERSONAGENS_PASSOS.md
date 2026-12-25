# Passos aplicados ao humano (dude), para repetir nos outros personagens

Feito em 2026-12-16, depois de voltar o humano às animações de 2026-12-15.
Tudo fica em `tools/sprites/chibi.py`, e só a espécie que pedir muda.
Para gerar de novo uma única espécie: `python3 tools/sprites/chibi.py <espécie>`.
Nunca rode o script sem nome: ele gera de novo todas as espécies, e os ajustes feitos à mão nas outras se perdem.

## 1. Sem contorno, cores do pack e penteado
- **Opções na função da espécie**, `Rig(..., flat=True, fringe=True, side_diag=True)`:
  - `flat`: todas as peças, inclusive cabelo e itens, saem sem contorno.
  - `fringe`: franja caída de lado na testa mais um topete. É desenhada em `draw_hair`, então serve para quem tem `hair_layer=True`.
- **Proporções, ângulos e sombra:** ficam os antigos. O usuário recusou pernas mais curtas, ombros mais estreitos, cabeça quadrada e a frente virada "de ladinho".
- **Paleta:** só tons do pack (`tools/world/pack_farm.py`, `docs/ARTE.md`). No humano ficou assim:

| peça   | base        | sombra      | brilho       |
|--------|-------------|-------------|--------------|
| pele   | 222,180,146 | 184,136,112 | —            |
| cabelo | 99,66,56    | 77,52,46    | 133,101,85   |
| camisa | 68,101,92   | 55,80,79    | 88,125,106   |
| calça  | 106,80,68   | 77,52,46    | —            |
| botas  | 77,52,46    | 60,42,40    | —            |
| cinto  | 145,124,68  | 110,86,52   | —            |

## 2. Vista de lado = diagonal
- **Lado esquerdo:** com `side_diag`, as linhas `*_left` são desenhadas com o corpo da diagonal `down_left`.
- **Olhos no lado:** ficam os dois na mesma altura e 1 px para dentro do rosto (`Rig._side_eyes`).
- **Lado direito:** as linhas `*_right` são o espelho das `*_left`, inclusive itens e magia (`_frames_for`).

## 3. Correr (Ctrl)
- **Na espécie:** `run=True` em `SPECIES` acrescenta as linhas `run` (4 quadros, 12 fps, em loop) e `dash`.
- **Pose `pose_run` / tabela `RUN`:**
  - tronco inclinado 12° (`lean`);
  - braços balançando ±55°, abertos 22°, cotovelo dobrado 50° (`elbow`);
  - passada de ±3,4;
  - a perna que passa sobe 1,8;
  - joelho dobrado 0,9 na frente e 0,4 atrás (`knee_l`, `knee_r`);
  - o corpo sobe e desce 1,2 (`bob`).
- **Cotovelo e joelho:** são opcionais no `Rig.build`. Sem `elbow` e sem `knee_*` na pose, braço e perna continuam retos, então as outras animações não mudam.
- **No jogo** (`Player.gd`): segurando a ação `run`, a velocidade vai a ×1,7 (`RUN_SPEED_MULT`). Isso só vale se a folha tiver `run_down` (`_has_action`); senão o boneco anda normal.

## 4. Dash (F)
- **Pose `pose_dash` / tabela `DASH`:** 2 quadros, 12 fps.
  - tronco inclinado 24° e depois 28°;
  - braços para trás e abertos (-55° a -62°, abertos 32° a 36°), cotovelo quase reto;
  - perna da frente dobrada e erguida, perna de trás esticada para trás.
- **Por que abrir os braços:** só para trás, eles sobem na vista de frente e aparecem do lado do rosto.
- **No jogo:** a ação `dodge` agora é o F (no `project.godot`), e o atalho na tela mostra "F". Durante o `is_dodging` toca a animação `dash`.

- **Freada (`freia`, 4 quadros, 15 fps, 2026-12-25, aprovada):** no fim do dash o corpo joga o peso para trás com os pés plantados (`pose_freia`; a fada freia no ar com `pose_freia_voa`, o vultari com `pose_freia_asa`, o draco com as asas). Em `Player.gd`: 0,1 s na velocidade toda e 0,26 s até parar (`FREIA_TIME`), golpe ou magia cortam. Poeira rasteira nos pés: `dash_para` e `freia_trilha` em `efeitos.json`.
- **Ação nova em todo mundo:** `python tools/sprites/linha_nova.py <ação> [espécie]` acrescenta só as linhas dela às folhas prontas, sem tocar nas outras. Depois: importar, `BakeBreath.tscn`, importar. No anão, a barba feita à mão é copiada inteira do parado e anda com a cabeça.
- **Falta (tarefa das armaduras):** na freada do anão, armadura e gibão passam por cima da barba; nas outras ações ela os cobre.

## 5. Transição entre direções (só no código, vale para todas as espécies)
- **Virada:** em `Player.gd`, `_step_turn` passa por cada direção do meio (S, SE, L), a cada 0,06 s (`TURN_STEP`).
- **Mira:** golpes, feitiços e flechas usam `_aim_dir()`, que é a direção pedida, mesmo no meio da virada.
- **Animação:** `_play_anim` continua do mesmo quadro quando só a direção muda (`_action_of`).

## 6. Olhos e barba (todas as espécies com `flat`)
- Olho: 2 px colados; o de baixo escuro (34,30,44) e o de cima mais claro, como brilho. Sem sobrancelha.
- Olho que brilha (mago 3): `pal["eye"]` em vez do `glow_eyes`, assim segue o ajuste da vista de lado.
- Barba (`beard`): costeletas finas subindo pelo rosto até a altura das orelhas.

## 7. Andar com joelho
- Andar em 6 quadros a 8 fps (`pose_walk6`, só nas espécies com `run=True`): passada em cosseno (±2,2), a perna que vai à frente sobe e dobra o joelho (0,3 a 0,8), braços ±28°, o corpo sobe 0,8 no meio do passo.

## 8. Corrida em 6 quadros e velocidade do andar
- Corrida: `pose_run6`, 6 quadros a 12 fps, a mesma pose da `pose_run` em curva contínua.
- No jogo, o andar é ×0,85 da velocidade base (`WALK_SPEED_MULT` no `Player.gd`); a corrida continua ×1,7.

## Já aplicado
- dude (humano), anao e mage (3 estágios), em 2026-12-16. Anão: cabelo e barba em ruivo do pack, cota de malha cinza. Mago: túnica azul, roxa e escura apagadas, cabelo castanho, trigo e cinza.

## Para aplicar em outra espécie
1. Pôr a paleta do pack e `flat=True, side_diag=True` (e `fringe=True` se tiver cabelo) na função dela, como em `human()`.
2. Pôr `run=True` na espécie, em `SPECIES`.
3. Fazer uma prévia antes: um script que importa `chibi`, desenha algumas poses e monta a folha com o `P.sheet` do codixel em `assets_src/humano_ref/preview/`. Mostrar ao usuário.
4. Depois de aprovado: `python3 tools/sprites/chibi.py <espécie>`, a importação do Godot, o teste rápido com `--saves-dir` e o `graphify update .`.
- fairy (3 estágios × 4 elementos), em 2026-12-16: pack, `flat`, `side_diag`; `run="fly"` em `SPECIES` dá corrida = voo inclinado (`pose_fly6`) e dash voando (`pose_flydash`); o andar continua de 4 quadros flutuando.
- draco (`draco()` em `chibi.py`), refeito em 2026-12-24: 3 estágios × 4 elementos, sem gênero; corrida em 8 quadros (16/s) e golpe em 6 (12/s), pela `linhas` da espécie. A magia sai da boca (`pose_sopro`), e `cast_from` grava essa altura (`cast_height`) no json. Chifre é traço (`chifres`: curvo, carneiro, lanca, coroa) em `estilos.py`, com camada própria. Gerar, nesta ordem: `chibi.py dragon`, `estilos_grava.py dragon`, `hand_anchors.py dragon`, `eye_anchors.py`, importar, `BakeBreath.tscn`, importar. Fada: no andar voando as pernas só balançam (20%, em `decorate`).
- **Fadas, dragões e outros que não equipam:** a corrida tem pose de humanoide, então para eles vale conferir na prévia primeiro (asas, cauda, flutuar).
- **Prévias do humano:** `assets_src/humano_ref/preview/dude_passo1.png`, `dude_jogo.png`, `dude_corrida.*` e `dude_dash.*`.

## 9. Molde global (2026-12-17), aprovado: "esse molde global ta bom demais"
Base para todo humanoide novo. As opções do `Rig` ficam no `chibi.py`, e o modelo cinza que serve de referência está em `assets_src/humano_ref/preview/molde_v2.png`.
- **Cabeça:**
  - um pouco achatada: `head_ky=0.86` (antes 0,95);
  - a parte mais larga fica na linha dos olhos: `head_split=0.2`;
  - sombra do rosto embaixo, no queixo, numa faixa fina na borda de baixo: `head.ldir = (0.08, 0.55)`, automático em `flat`.
- **Olhos:**
  - 1 px mais separados: `eye_sep=0.43` (antes 0,36);
  - de frente, o olho da esquerda da tela vai 1 px para a esquerda (`eye_l_dx=-1`), e os dois ficam a 3 px da borda do rosto.
- **Ombros:** tira o pixel da ponta de cada ombro (`round_shoulder=True`, função `round_shoulders`). As camadas comparam com o corpo sem esse ajuste (`raw` em `_frames_for`), senão o cabelo devolve o pixel tirado.
- **Mãos:** sempre por cima do tronco (`hand_bias=2.0`), assim aparecem de lado e de costas.
- **Cores:**
  - no máximo 2 tons por peça (base e sombra);
  - cabelo e roupa sem o terceiro tom, porque ele fazia 3 listras;
  - roupas soltas também com 2 tons (docs/ROUPAS_PASSOS.md).
- **Cabelo:** faz 1 px de sombra no rosto, logo abaixo da franja (`hair_shadow(body, hair, skin)`).
- **O que o usuário recusou (não repetir):**
  - corpo em pirâmide ou túnica em A, ombros mais estreitos com peito fino (ficou gordo), pescoço fino aparecendo;
  - para "ombro menor", tirar só o pixel da quina, não estreitar o corpo.
- **Tons do modelo cinza:** pele 208/172, cabelo 120/96, camisa 150/122, calça 104/82, botas 66/52, cinto 128/102.
- **Para aplicar numa espécie:** acrescentar `head_ky=0.86, head_split=0.2, eye_sep=0.43, eye_l_dx=-1, round_shoulder=True, hand_bias=2.0` no `Rig` dela, tirar o 3º tom do cabelo e da roupa, mostrar a prévia e depois gerar só aquela espécie.
- **Atenção:** com a mão por cima, golpe e magia podem mostrar a mão na frente do tronco quando o braço vai para trás. Conferir esses quadros na prévia.
