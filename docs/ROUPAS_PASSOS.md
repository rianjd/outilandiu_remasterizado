# Roupas soltas: passo a passo (capa, manto, casaco, camisa larga)

Feito em 2026-12-17. O código fica em `tools/sprites/chibi.py`, na seção "Roupas soltas" (`GARMENTS`, `cloth_motion`, `garments`).
Com isso, qualquer personagem do boneco (`Rig`) ganha roupa que se move sozinha em todas as animações.

## 1. Como a roupa é montada
- **Faixas:** a roupa é um anel de faixas em volta do corpo. Cada faixa vai de um ponto preso no corpo até a barra:
  - o topo fica preso nos ombros (`top="shoulder"`) ou na cintura (`top="waist"`);
  - a barra fica numa altura proporcional ao quadril (`hem` × `leg_top`);
  - quanto menor o `hem`, mais comprida a roupa.
- **Arco (`arc`):** são os ângulos que a roupa cobre, com 0 = frente e 180 = costas.
  - `(0, 360)` fecha a roupa toda;
  - `(25, 335)` deixa uma abertura na frente, como num casaco;
  - `(110, 250)` cobre só as costas, como numa capa.
- **Largura:** `rt` é o raio no topo e `rh` o raio na barra, ambos em relação ao tronco. Com `rh` maior que `rt`, a roupa abre em sino.
- **Cor:** cada faixa tem uma cor só, sem sombra própria, porque a sombra por faixa vira listra. A cor vem da direção da faixa, com a luz vindo da esquerda:
  - faixas viradas para a direita ou para trás ficam com a sombra;
  - faixas viradas bem para a esquerda ficam com o brilho, se a paleta tiver;
  - as outras ficam com a base.
- **Profundidade:** as faixas de trás ficam atrás do corpo (`bias -0.4`) e as da frente ficam na frente.

## 2. Tipos prontos (`GARMENTS`)
| tipo   | arco      | topo   | barra (`hem`) | sino (rt→rh) | vento |
|--------|-----------|--------|---------------|--------------|-------|
| capa   | 110–250   | ombro  | 0,35          | 0,85→1,25    | 1,0   |
| manto  | 0–360     | ombro  | 0,8           | 1,0→1,3      | 0,7   |
| casaco | 25–335    | ombro  | 0,4           | 1,05→1,25    | 0,5   |
| camisa | 0–360     | ombro  | 0,95          | 1,05→1,2     | 0,3   |

- **Variações:** qualquer campo pode ser trocado só para uma roupa, por exemplo `{"kind": "capa", "colors": ..., "hem": 0.1}` para uma capa até o chão.
- **Vento:** é o quanto a barra responde ao movimento. A parte de trás da roupa sempre responde mais que a da frente (35% na frente, 100% atrás).

## 3. Movimento por ação (`cloth_motion`)
Só a barra se move, e o topo fica preso ao corpo. Cada ação dá três valores:
- `lift`: a barra vai para trás e sobe;
- `sway`: a barra vai para o lado;
- `flap`: uma onda que corre pelas faixas, o tecido tremulando.

| ação   | lift            | sway                        | flap |
|--------|-----------------|-----------------------------|------|
| parado | 0,05            | 0,15·sen (respira)          | 0,1  |
| andar  | 0,18            | −0,45·cos (contra as pernas)| 0,25 |
| correr | 0,55 + 0,1·\|sen\| | −0,5·cos                 | 0,45 |
| dash   | 0,85 a 0,95     | 0                           | 0,6  |
| dano   | 0,35            | 0                           | 0,3  |
| magia  | 0,2 a 0,35      | 0                           | 0,35 |
| outras | 0,2             | 0,2·sen                     | 0,25 |

- **Fase:** a fase é o quadro da ação (`CLOTH_N` diz quantos quadros cada ação tem). Por isso a roupa fecha o ciclo junto com o andar e a corrida.
- **Distâncias:** a barra vai para trás `0,8 × comprimento × lift` e sobe `0,45 × comprimento × lift`.
- **Por que o andar é ao contrário:** o `sway` do andar é o oposto do balanço das pernas, porque a roupa atrasa em relação ao corpo.

## 4. Pôr uma roupa num personagem
1. Na função da espécie, acrescente `garments` aos `extras` e passe a lista de roupas:
   ```python
   Rig(pal=pal, extras=(..., garments),
       garments=[{"kind": "manto", "colors": ramp(base, sombra, brilho)}], flat=True, side_diag=True)
   ```
2. **Mangas:** os braços continuam com a cor de `pal["shirt"]`. Para casaco ou camisa larga, ponha em `pal["shirt"]` as mesmas cores da roupa, e as mangas acompanham.
3. **Cores:** só tons do pack (docs/ARTE.md), com 3 tons: base, sombra e brilho.
4. **Prévia antes de gerar:** monte uma folha com parado de frente, andar, correr e dash de lado, e correr de costas. Use o `P.sheet` do codixel e salve em `assets_src/humano_ref/preview/`. Mostre ao usuário.
5. **Depois de aprovado:** `python3 tools/sprites/chibi.py <espécie>`, a importação do Godot, o teste rápido com `--saves-dir` e o `graphify update .`.

## 5. Ajustes comuns
- **Roupa cobre as pernas demais:** aumente `hem`.
- **Capa sem vida na corrida:** aumente `wind` ou o `lift` da corrida.
- **Roupa listrada:** faixas demais ou finas demais. O número de faixas é o arco ÷ 22°, e o raio é 0,62 do espaço entre elas.
- **Roupa atravessa o braço na frente:** diminua `rh` ou use um arco aberto, como no casaco.

## Prévias
- `assets_src/humano_ref/preview/roupas_tipos.png`: os 4 tipos no modelo cinza.
- `assets_src/humano_ref/preview/roupa.png` e `roupa.gif`: o manto do draco em parado, andar, correr e dash.

## 6. Tecido fino por cima dos braços e dobras (2026-12-17)
- **`over_arms=True`** (manto, casaco e camisa):
  - as faixas da frente ficam por cima dos braços e das mãos (`bias 4.2`);
  - as faixas dos lados acompanham a mão, até 80% nas mais laterais, então o tecido segue o balanço do braço.
- **Costas da roupa viradas para a câmera** (vista de costas, ou capa no dash): ficam por cima das mãos (`bias 4.0`), porque a mão do molde é desenhada sempre por cima do tronco.
- **`folds=N`:** são N riscos finos de sombra (raio 0,5). Cada um começa em 12%, 30% ou 45% da altura e vai até a barra, abrindo a partir dos ombros (topo × 0,85).
  - só aparecem no lado claro e virado para a câmera, porque no lado escuro sumiriam;
  - números atuais: capa 7, manto 14, casaco 11, camisa 12.
- **Lado claro maior:** a faixa só fica com a sombra se estiver bem virada para a direita (`nw[0] > 0.45`), assim cabem mais dobras.
- **O que não usar:** dobras em tom base no lado escuro; viraram pontos soltos (ruído).

## 7. Capa com gorro abaixado (`capuz`), aprovada em 2026-12-17

Estilo: capa fina que **substitui a roupa** (não é camada grossa por cima), gorro abaixado,
volume **acima** dos ombros (não para os lados), tecido cai sobre os braços e dobra acima da mão,
que fica à vista. Prévia: `assets_src/humano_ref/preview/capuz.png`.

Como usar:
```python
pal["shirt"] = pal["sleeve"] = CL          # a capa é a roupa: camisa e manga na cor dela
Rig(..., extras=(garments,), garments=[{"kind": "capuz", "colors": CL}])   # CL = ramp(base, sombra)
```

O que o tipo faz (`GARMENTS["capuz"]` + `_cloth`):
| peça | chave | como |
|---|---|---|
| corpo fino | `rt=0.9, rh=1.15, hem=0.72` | faixas finas até a coxa |
| sobre os braços | `over_arms`, `front_bias=0.6` | acima do braço (bias 0), abaixo da mão (`hand_bias` 2.0) |
| mão à vista | `hand_gap=1.4` | barra lateral para 1.4 acima da mão + risco de dobra escuro (bias 1.9) |
| capinha | `capelet=True` | 2ª chamada de `_cloth` com `hem_abs` (30% do comprimento), `rh=1.15` estreita, `bias_add=0.9`, + anel de sombra embaixo dela |
| gorro abaixado | `hood=True` | anel de 14 elipsoides em volta do pescoço (`top_y+1.0`, desce 0.4 na frente) = volume acima dos ombros; tom de sombra no lado direito; atrás, elipsoide escura nas costas |

Armadilhas já resolvidas:
- Peças **de trás** só ganham bias alto (4.5) quando viradas para a câmera (`cz < -0.2 and nw[2] > 0`);
  senão atravessam o rosto (linha azul no rosto na corrida de lado).
- Peças da frente do rolo com bias 0.3 (abaixo da cabeça, 0.8).
- Capinha larga (`rh` 1.55) abre para os lados: usuário quer volume para cima, não lateral.
- Bias do tecido > bias da mão esconde a mão: manter `front_bias` + raio < 2.0.

## 8. Capa aberta sem mangas (`capuz_aberto`), 2026-12-17 (em ajuste)

Igual ao `capuz`, mas `arc=(62, 298)` (aberta na frente; com 38° o peito ainda ficava todo coberto — só a capa é azul, o centro mostra a roupa de baixo; a sombra da capinha também pula a abertura), `over_arms=False`, `edge=True`
(risco de forro nas bordas da abertura) e `arm_fold=True` (dobra do ombro até a mão).
Os braços são da **roupa de baixo** (outro material): a capa cobre só o braço de cima e o
antebraço (cor `sleeve`/`shirt`, bias 1.2) sai por cima do pano até a mão (bias 2.0).
Não pintar a camisa na cor da capa. No personagem: `arm_fwd=28, arm_open=-7` para as mãos
saírem pela frente. Prévia: `assets_src/humano_ref/preview/capuz_aberto.png`.

## 9. Túnica com corda (`tunica_corda`), 2026-12-17 (em ajuste)

A camisa do personagem + decote em V pequeno nascendo da base do pescoço (2 riscos de pele, 0.5 de largura × 0.9 de fundo) + corda no lugar do cinto + mini saia
do mesmo tecido. Função própria `_tunic_rope` (chamada por `garments`).
```python
pal.pop("belt")   # a corda substitui o cinto
garments=[{"kind": "tunica_corda", "colors": pal["shirt"], "rope": ((176,140,92),(132,100,66))}]
```
- Saia: `_cloth` com `top_abs` (cinto + 0.3) e `hem_abs` (cinto − 2.2): curta, pernas à vista; justa (`rt 0.95, rh 1.05`, `folds 3`, `wind 0.25`) — mais larga ou com muitas dobras vira "estética de capa", que o usuário não quer na túnica.
- Corda: anel de 18 elipsoides em 2 tons alternados (trançado) + nó com 2 pontas.
- Peças de trás da corda: bias 4.6 só quando viradas para a câmera (senão a saia esconde).
Prévia: `assets_src/humano_ref/preview/tunica_corda.png`.

## 10. Capuz com gorro colocado (`capuz_gorro`), 2026-12-17 (em ajuste)

`GARMENTS["capuz_gorro"] = dict(GARMENTS["capuz"], hood="up")`: o mesmo capuz da seção 7,
mas o gorro vai na cabeça (`_hood_up`). **Não desenhar a camada de cabelo** (o gorro cobre).
- Duas elipsoides presas na cabeça (`head_off`, como o capacete): sombra (0.11) atrás e tecido (0.14) na frente,
  ambas centradas em `hy + 0.12r`, altura `1.12r/1.16r` (mais baixo que isso deixa pele aparecendo dos lados).
- Abertura do rosto com `.minus`: tecido `fw*0.98 × 0.86r`; sombra `fw*0.84 × 0.62r`, mais baixa → faixa escura na testa.
- Gorro em **gota**: 8 esferas do meio do gorro (`hy+0.3r`, raio 0.95r) até a ponta (`hy+1.45r`, z −0.75r, raio 0.15r), subindo mais do que indo para trás (senão o topo fica chato de lado). Cada esfera recebe o mesmo `minus` do rosto (senão cobre a cara na corrida). Cápsula de raio fixo vira "pino" grudado; 2 cápsulas até 1.45r viram chapéu de bruxo.
- Armadilha: se a sombra estiver mais à frente em z que o tecido, o gorro inteiro fica escuro.
Prévia: `assets_src/humano_ref/preview/capuz_gorro.png`.
- Ajuste: sombra interna do gorro de **1 px** (`minus` da sombra = abertura − 1 px dos lados e 1 px abaixo
  no alto; unidades do `minus` são px/RES, sem multiplicar por RES). Sombra **projetada no rosto**:
  3ª elipsoide em `skin[1]` (head_off 0.09) com abertura 2 px abaixo. Bordas do gorro **descem até o
  pescoço em V** (poly em `skin[1]` + 2 riscos de sombra, bias 1.0/1.05); o rolo do pescoço perde as
  peças da frente (`cz > 0.3`) quando `hood == "up"`.

## 11. Roupas em camadas (ex.: draco: túnica + capa aberta)

`garments` aceita várias roupas, desenhadas na ordem da lista. Para a de fora cobrir a de dentro
(cinto de costas, por exemplo), dar `"bias_add": 0.8` à de fora — vale para frente e costas.
```python
garments=[{"kind": "tunica_corda", "colors": C, "rope": (cinto, cinto)},     # cinto liso = 2 tons iguais
          {"kind": "capuz_aberto", "colors": C, "bias_add": 0.8}]
```
- `"edge_shade": 1`: mais sombra nas bordas — lado escuro um pouco maior (limite 0.45 → 0.37) e barra
  (últimos 12% de cada faixa clara) no tom de sombra. A capinha não herda (senão as costas ficam todas escuras).
  Com limite 0.25 e barra de 18% ficou escuro demais.
- Decote na sombra: `"decote_sombra": True` na túnica pinta o V em `skin[1]`.
- Sombra da cabeça no pescoço: `neck_shadow(img, skin, cols, rows=1)` (pós-render) — tecido base logo
  abaixo do queixo vira sombra. Procura até 2/3 da altura (chifres puxam o topo).

## 12. Força do movimento (`cloth_amp`)

Opção do personagem: multiplica lift/sway/flap de `cloth_motion` (padrão 1.0). Prévia com 1.8:
`assets_src/humano_ref/preview/roupas_anim.gif` (linhas: capuz, capuz_aberto, capuz_gorro, túnica;
colunas: left andar, left correr, down andar, down correr) e `roupas_anim_frames.png`.
- 2026-12-17: mais movimento a pedido do usuário — idle (0.08, 0.2, 0.2), walk lift 0.28+0.08|sin|, flap 0.45,
  run lift 0.8+0.25|sin|, sway 0.6, flap 0.8; onda dupla na barra (`sin(ph+2θ) + 0.6·sin(2ph+3θ+1.3)`)
  para cada faixa deformar diferente; sainha da túnica `wind` 0.6. Os valores da tabela da seção 3 são os antigos.
- De costas a capa levantada só "encurtava": a barra agora abre para os lados com o vento (`spread = 1 + 0.3·lift·wk`; 0.75 ficou largo demais). Balanço lateral maior: sway walk −0.85·cos, run −1.1·cos; onda lateral 0.45.

## 13. No jogo (2026-12-17)

- Gerador: `OUTFITS` em `tools/sprites/chibi.py` (dude: tunica; mage: capuz, gorro) → folhas extras
  `dude_tunica`, `mage_N_capuz`, `mage_N_gorro` (gorro sem folha de cabelo). `python tools/sprites/chibi.py dude mage`.
- Draco estágio 1 = `draco()` no Rig (túnica + capa aberta, tecido na cor do elemento, rabo chicote,
  sombras por `post`). Estágios 2/3 continuam no `draco_ref.py` (que agora pula o 1).
- Jogo: `SpeciesConfig.OUTFITS`, `body_id(..., outfit)`, `layer_ids(..., outfit)` (gorro: sem cabelo nem capacete).
  Jogador: `GameData.player_outfit`, sorteado ao renascer (CharacterCreator) e salvo. NPC: `outfit_for_seed(id)`.

## 14. Garras, carga do draco, cajado e arco (2026-12-17)
- Garra do draco: `claw_sweep` = 3 arcos paralelos em tela (R 7/9.6/12.2, achatado 0.6) varrendo de cima-trás para baixo-frente; quadros 1-3 mostram trechos (0..0.55, 0.25..1, 0.75..1). De costas: atrás do corpo, na altura dos ombros.
- Carga do draco: `magic_orb` entre as mãos (como o mago), não mais o sopro com rastro. `hand_of` agora soma `arm_fwd`.
- Cajado: `CAST_STAFF_STEPS` ergue o cajado na vertical acima da cabeça; a esfera junta 2.2 acima da ponta e sai para frente no quadro 6. Cajado de cristal: ponta em volume (2 cápsulas) em vez de polígono.
- Arco (Player.gd): segurar o clique puxa a corda (quadro 1), solta = flecha para o mouse; alcance 110-320, velocidade 430-640, dano x0.7-1.6, arte 0.6.
- Segurar um item (2026-12-22): uma regra só. O item diz a pose (`ItemConfig.hold_pose`: tocha, cajado); `SpeciesConfig.posed` usa `<folha>_<pose>` se existir, senão a comum. Vale para corpo, camadas e brilho da magia, em jogador, NPC, retrato e telas.
- Item preso à mão (tocha): folha própria em `images/sprites/held/`, com `"hand"` no JSON; o SpriteLibrary põe na âncora da mão de cada quadro.
- Mudou corpo ou cajado: `hold_arm.py` refaz as folhas `_tocha`/`_cajado` (só lê a folha comum, nunca grava nela).
- Mudou o `chibi.py` (pose, olho, franja): `repaint.py <versão do git> <espécies>` leva para as folhas só os pixels que o gerador mudou; depois `hand_anchors.py`, `same_hand.items` e `hold_arm.py`. Espécie com `keep_body` (anão) não tem o corpo regravado.
- Mudou o NÚMERO de quadros de uma ação: `reframe.py <versão do git> <espécies>`; cada quadro novo é cópia de um quadro da folha (tabela `FROM`) só com os pixels da pose nova. O tempo de cada quadro e o quadro do acerto ficam em `TIMING` (`chibi.py`) e vão no manifesto (`times`, `hit`).
- Peça que define a espécie (chifre, chapéu, asa...): o corpo é gravado SEM ela e cada opção de `especies.json` (`"peca"`) é uma camada `equip/<traço>_<corpo>_<opção>`. Quem refizer o corpo com `chibi.py` apaga as camadas dele e roda `estilos_grava.py <espécie>`, depois `eye_anchors.py`, importação, `BakeBreath.tscn` e importação.
- Traço que troca o corpo inteiro (`"corpo"`, animal do ferano): folhas `<corpo>_<opção>`, feitas pelo caminho comum (`OUTFITS` no `chibi.py`, `same_hand.py`, `hold_arm.py`). As folhas do lobo não saem mais iguais do gerador: devolver as dele com `git checkout`.
