---
name: hand-tracking-method
description: "Método aprovado para pôr itens na mão dos sprites: âncoras por quadro das duas mãos (main/off) lidas do rig + visibilidade na folha real; derivados sem tocar no corpo"
metadata:
  type: project
---

Método aprovado (2026-12-18) para qualquer item na mão (tocha, e reutilizável para armas/escudos/ferramentas futuras), sem regenerar os corpos ajustados à mão ([[outilandiu-character-scale]]).

1. **Âncoras das mãos** — `tools/sprites/hand_anchors.py`: roda o mesmo rig/poses do chibi.py (sem renderizar folha) e grava no manifesto `"hands": {"main"|"off": {linha: [[x, y, frente], ...]}}`. x/y = px a partir do pé ((P−FOOT)×RES). main = lado 1 do rig (draw_blade/staff), off = lado −1 (draw_shield). Vista "right" de side_diag: ver item 5 (mesma mão).
2. **Frente/atrás pela folha real**, não pela profundidade do rig: frente=1 se há pixel da paleta de pele num 3x3 em volta da mão na folha do jogo, ignorando o círculo da cabeça (o queixo dava falso positivo).
3. **Corpo derivado com pose nova** — `tools/sprites/hold_arm.py` (em 2026-12-22 juntou o antigo torch_arm.py; pose vem de `ItemConfig.hold_pose`/`SpeciesConfig.posed`): renderiza o rig com e sem a pose nova (só o braço da mão do item: `arm_l`/`arm_r` + `elbow_l`/`elbow_r`, cotovelo por lado em chibi.py), apaga da folha real os pixels que sumiram (alfa base − alfa nova), compõe o `_diff`, e grava `<corpo>_tocha.png/.json` + `<corpo>_tocha_mao.png` (só a mão, desenhada por cima do cabo para não esconder o fogo).
4. **Jogo**: item usa `ItemConfig.hands_of(id)[0]` (regra global por slot: weapon→main, shield→off, duas mãos→ambas); Player lê `_chr.hands[mão][anim][frame]`, z pela flag frente, camada da mão por cima quando na frente.

5. **Mesma mão nos dois lados (aprovado 2026-12-21)** — `tools/sprites/same_hand.py` + `hold_arm.py`: a "right" é a "left" do esqueleto ESPELHADO (`rig.mirror` nega F.right + `chibi.right_pose`: troca pernas; na marcha troca braços; nega x de staff/staff_to e do quadro anterior `prev` do rastro; bastão segurado `STAFF_HOLD_RIGHT`), depois virada. Item: `same_hand._item` — na frente do corpo se a mão está na frente do tronco; gira em volta da mão pelo menor ângulo até não tocar cabeça/cabelo. `rig.out_of_head`: nenhuma mão dentro da cabeça. Corpo: só os pixels da direita fora da marcha mudam. O usuário rejeitou: espelhar o desenho (troca a mão) e levar a mão à frente na marcha (inverteu a mão).

**Why:** a tentativa com balanço por seno/profundidade do rig ficou errada quadro a quadro; o usuário exige regra global sem exceção.
**How to apply:** se os corpos mudarem: rodar hand_anchors.py e depois hold_arm.py. Para novo item segurado, reaproveitar as âncoras "main"/"off" em vez de inventar posição. Prévia antes de gravar nos arquivos do jogo ([[pixel-art-always-codixel]]).
