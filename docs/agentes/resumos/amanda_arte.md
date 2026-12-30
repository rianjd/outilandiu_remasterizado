# Arte da Amanda, parte 1 (casa e campo): feita, na branch `amanda`
- Prancha: `previas/amanda/casa.png` (dia, noite, referência ao lado da casa).
- Scripts (rodar em `tools/world`, `../../.venv/bin/python -B`): `pecas_amanda.py` -> `casa_amanda.*` (peça `casa_torta`, 281x388, com janelas acesas em `_night`); `pecas_amanda_campo.py` -> `campo_amanda.*` e `images/items/icons/escama_dragao.png`; `pecas_amanda_previa.py <prancha> [ref]` monta a prancha; `pecas_amanda_previa.py cenario` troca as linhas da casa em `cenario.json`. Os lugares estão numa lista só (`LUGARES`), a partir do pé da casa. Depois de mudar folha: `pegada.py`.
- Peças de `campo_amanda`: `galpao_margot`, `canteiro_ini/_a/_b/_fim` (passo 64 px, em qualquer ordem), `marca_queimada`, `marca_geada`, `sulco_l/_ne/_n` (o próximo começa no anterior + `rumo`), `escama_chao_a/_b/_c`, `batente_riscos`, `panela_mingau`, `pedras_caminho`.
- A marca é o corpo em roda: focinho no sudeste, cauda por fora dele. O dragão deitado da parte 2 tem de caber nesse desenho (`marca()`, função `volta_`: meio da roda a .655 do raio 142x106).
- `entorta()` inclina corpo pronto deslocando linhas e colunas inteiras: serve para outra casa torta.
- Vidro `APAGADO` (GLASS com +1 no azul) não acende à noite; moita do pack tem tom igual ao do vidro e precisa do mesmo cuidado.
- Peça baixa: o `foot` do canteiro (38) e da panela (32) vai quase até o alto do desenho, para ninguém parar atrás com o pé coberto.
- Foto no jogo (`previas/amanda/no_jogo.png`): `PROVA=amanda_prova PRANCHA=<pasta/> xvfb-run -a godot --path . --rendering-driver opengl3 res://tests/_Shots.tscn -- --saves-dir=<pasta>`.
## Para `codigo`
- Casa em **(26590, 20750)**, `brisa` off [1430, -4554]. Campo sem árvore por dado: `campos` (elipse) em `tools/world/continent.json`, lido por `gen_continent.campos_abertos()`. Mundo gerado de novo (~8 min, `flock /tmp/claude-1000/mundo.lock`): só mudaram 11 chunks, os do campo. O gerador apaga os `.import` de `images/pack/ruinas`: `git checkout -- images/pack/ruinas` depois.
- Só o desenho e o `StaticBody` do `foot` foram postos; andar em volta com o jogador não foi testado (`is_walkable` só olha o terreno).
- As linhas estão sem `when`: a marca com geada, os sulcos e as escamas aparecem sempre. Pôr as flags da missão (escama some ao pegar; canteiro etc. ficam). `marca_queimada` é a sem geada.
- `Cenario` só barra o retângulo `foot`: a pilha de lenha (x 78 a 146) passa 34 px da colisão da casa.
- A porta não abre (não há folha aberta em `doors.json`).
## Falta
- Interiores e gente: seções abaixo; Margot em `amanda_margot.md`.
- Ideia: fumaça na chaminé quando Amanda está em casa.
## Não deu certo
- Pedido do usuário (29/12): marca toda queimada (sem capim no miolo), geada quase invisível e sulcos fracos, que somem em trechos. Geada azul-branca e sulco de terra contínuo foram reprovados. Agora são véus com alfa (`pelicula()`), que pegam a cor da grama do jogo.
- Marca com beirada alta e miolo escuro: parecia cratera. Sulco com terra clara e geada em bolinhas: parecia cerca de pau.
# Parte 3: Casa Morna, corredor de gelo e porão (29/12): APROVADO, falta ligar no jogo
- Prova: `previas/amanda/porao.png`. Refazer (~15 s, em `tools/world`): `../../.venv/bin/python -B amanda_dentro.py [prova.png]`; a prova é montada por `amanda_dentro_previa.py`.
- `images/interior/amanda_casa_morna.(png, json)` 768 x 352 (chão 22 x 6,5 tiles) e `amanda_porao.(png, json)` 1216 x 736 (corredor + porão num mapa só; roda de 16 x 12 tiles, meio (880, 446)). Peças dos dois em `images/pack/amanda_dentro.(png, json)`; trenó (`treno_carga`, `treno_geada`, 4 x 2 tiles, para fora) na mesma folha. Ícone `ovo_morno.png`.
## Para `codigo`
- Json no formato de `mina_interior.json` (`cell`, `size`, `grid`, `mouth`, `solid`, `pieces` com `rect`/`pos`/`offset`, `lights`), com três diferenças: `spots` em px da imagem (não em tile), `sheet` = folha das peças, e em cada peça `id`, `chao: true` (abaixo de todos) e `estado`. Luz: tons `fogo`, `brasa`, `frio` (só `fogo` já existe).
- Conferido por script: corpo de 24 x 16 anda da entrada até cada ponto (o `elo_oeste` fica a 16 px; `alcapao_carga` é no teto). Margot NÃO está em `solid`: somar a pegada dela quando estiver lá.
- Pontos da Casa Morna: porta, fogo, prateleira, remo, lanca, desenho, alcapao, lenha. Do porão: escada, nicho, chamine (quem desce de fora cai aí), vigia, entrada_porao, margot, ovo, barris, elo_norte, elo_leste, elo_oeste, flor, orla, teo.
- `margot` (884, 470) é o (0, 0) de `margot_triste`, `margot_corrente` e `margot_sopra`: o fogo inteiro cabe e bate no alçapão do teto. A argola oeste É a de `margot_corrente` (ação `partida`); ao tirar a Margot, manter essa folha. Norte e leste: trocar `argola_x` por `argola_x_partida` quando o elo quebra.
- Alçapão da Casa Morna: `alcapao_fechado` / `alcapao_aberto`, mesma base. `ar` = fio de ar quente (`amanda_ar_quente`, 16 quadros, 8 fps, laço).
- `teto` (no json do porão): `amanda_teto.png` = três células na ordem de `estados` (inteiro, rachado, aberto), por cima da parede, abaixo de quem anda; `amanda_teto_luz.png` = a luz de cada um, mesma posição, também atrás das pessoas; `pecas` = o que cai no chão; `neve` = laço de 12 quadros, por cima, só no aberto. A voo, ela passa na frente do teto.
- Ovo: tirar a peça `ovo_morno` ao pegar (está atrás dos barris, a ordem por y resolve).
- Tudo pintado na luz do dia: se a sala for escurecida como a mina, clarear pelo `lights`.
## Não deu certo
- Linha de nível no gelo do chão (parecia mapa): agora traço curto deitado. Céu do buraco em manchas parecia camuflagem; furo redondo na tampa parecia ovelha: são tábuas partidas.
# Gente: Amanda, Orla, Teo e Nive (29/12): ESPERA O OK DO USUÁRIO, nada ligado no jogo
- Prova: `previas/amanda/gente.png` e `gente.gif`. Refazer: `.venv/bin/python -B tools/sprites/amanda_gente.py [xale ajoelha lanca nive]` e `tools/sprites/amanda_gente_previa.py <pasta>` (troca as cores como `Aparencia.tabela`). Nenhuma folha antiga mudou.
- `look` (mais `hair_style`/`equip` no npc):
  - **Amanda** (mage, f, estágio 1): `outfit ""`, `hair_style longo`, `hair [0.40, 0.31, 0.24]`, `pele clara`, `olhos avela`, `cor_roupa azul_cinza` (o azul da casa) + camada do xale.
  - **Orla** (glaciani, f): `gelo lanca`, `cor_crista acinzentado`, `pele escuro`, `olhos azul`, `equip armor` = gibão de couro (`gibao_couro`). Só dado.
  - **Teo** (glaciani, m): `gelo ourico`, `cor_crista vivo`, `pele vivo`, `olhos preto` + lança na mão.
  - **Nive** (glaciani, f): `cor_crista claro`, `pele natural`, `olhos preto`, no corpo `glaciani_crianca`.
- Folhas novas em `images/sprites/` (âncora = pés):
  - `equip/xale_vermelho_mage`: célula 80 x 78, âncora (40, 61), todas as linhas do mago. Entra como peça `armor` leve de arte `xale_vermelho`; já vem recortado para o cabelo `longo` (com outro cabelo, refazer).
  - `amanda_ajoelhada`: 80 x 78, (40, 61), 8 direções, corpo + cabelo + xale na mesma folha (esconder as camadas ao tocá-la; as cores do `look` valem nela). `chora_*` 10 quadros, 6 fps, laço, com `times`; `levanta_*` 8 quadros, 8 fps, uma vez. O quadro 0 de `levanta` emenda no 0 de `chora`; o 7 é o `idle` 0 do jogo; o **2** (mãos no colo, de olho aberto) serve parado para conversar ajoelhada. Ajoelhar = `levanta` de trás para a frente.
  - `equip/lanca_vigia_glaciani` (+ `_cajado`, a que se vê na mão, e `morte/`): arte `lanca_vigia`, item de tipo `staff` (pose `cajado`); mesma célula e linhas do cajado.
  - `glaciani_crianca`: idle (2 q, 2 fps), walk (6 q, 8 fps), run (8 q, 16 fps), 8 direções; gelo e roupa já no corpo: não somar a camada `gelo_*`.
- Desmaio do Teo: **já existia**, `morte/glaciani` + `morte/gelo_glaciani_ourico`: `desmaio_*` quadros 0 a 6 (10 fps, `times`), no chão `respira_*` (4 q, laço), levantar = `desmaio` de 6 a 0.
## Para `codigo`
- Itens `xale_vermelho` e `lanca_vigia` não existem nos dados; precisam de ícone, ou de um jeito de não irem para a mochila.
- O jogo não tem corpo de criança: falta o campo que leva a Nive a `glaciani_crianca`. Sem `death`, `hurt`, dash e pálpebras (`lids`/BakeBreath): ela não pode lutar. Faltam `--import` e teste no jogo.
- O cabelo `longo` do mago deixa 1 px de pele de cada lado, de costas: é da folha antiga, não mexi.
## Não deu certo
- Xale por cima da ponta do cabelo (parecia cabelo cortado); mãos muito à frente do rosto, de lado (parecia focinho); `pele claro` nos glacianis (some na gola branca).
