# Graph Report - outilandiu  (2026-12-23)

## Corpus Check
- 1255 files · ~7,163,816 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2704 file(s) not represented in the graph (top: .import 2265, .uid 162, .gd 145)

## Summary
- 3020 nodes · 6645 edges · 140 communities (108 shown, 32 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 546 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `78c91a08`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Mapeamento Phaser → Godot 4
- CLAUDE.md
- chibi.py
- Rig
- draco_ref.py
- fx
- restyle.py
- mina_site.py
- add
- OUTLANDIU_Biblia_do_Mundo_Volume_II.md
- main
- _spell_frame
- fn
- anim_check.py
- props.py
- ia_falas_pesca_colheita.md
- pack_houses.py
- tharion.py
- docs/README.md
- Novas raças / povos (candidatos canônicos)
- troca
- pack_vila.py
- Prompt para a IA de NPCs: reduzir a quantidade de NPCs
- gen_moradores.py
- corta
- biome_textures.py
- pack_farm.py
- hold_arm.py
- dialogue/README.md
- Prompt para a IA de falas: reputação, crime e denúncia
- Ponto
- OUTLANDIU_Biblia_do_Mundo_Volume_I copy.md
- hd_art.py
- lugares.py
- Roupas soltas: passo a passo (capa, manto, casaco, camisa larga)
- pack_grimorios.js
- city_walls.py
- pack_trees.py
- Regras de arte (obrigatórias)
- reframe.py
- gen_continent.py
- LEIAME.md
- Falas entre NPCs (`npc_chat`)
- same_hand.py
- torno
- re
- build_sprites.py
- glob
- Passos aplicados ao humano (dude), para repetir nos outros personagens
- TODO
- ref_human.py
- pack_ruas.py
- ruido
- degraus
- Ruina
- pack_modelos.py
- chibify.py
- humano_molde.py
- mapa_simbolos.py
- risco
- Guia para inventar missões densas
- math
- math
- novo
- Continent
- town_styles.py
- Interior
- ia_fofoca_com_nome.md
- Memória e mundo vivo: análise (parte 1, 22/12)
- .n
- mina_fora.py
- sorte
- .mobilia
- mage
- muro
- 4. O que escrever
- menir
- degrau_pedra
- pontos.py
- colorsys
- pack_interior.py
- flora.py
- path_textures.py
- ruinas.py
- 4. Enredo (mínimo de 15 minutos), no formato novo: docs/prompts/ia_formato_v3.md
- forest.py
- check_dialogos.py
- liso_
- Planta
- pois.py
- trave
- random
- Prompt para a IA de falas: correção geral + variedade
- tom
- check_places.py
- ._risca
- goblins.py
- 2. O que escrever
- portao
- Prompt para a IA de falas: conversas que evoluem
- Mina velha (sombras_mina): o local agora existe no mapa
- pack_fm.py
- check_dados.py
- 7. ATUALIZAÇÃO: conversa viva, não menu genérico (prioridade máxima)
- hand_anchors.py
- 1. O que o código já aceita (novo)
- e_folha
- beast_head
- ruido
- ._sem_passo
- pack_doors.py
- ._build_town
- .monta
- os
- deoutline.py
- Vagas
- porta
- telha
- refaz
- draw_hip_roof
- .fogo
- ._pen
- draw_back_slope
- rampa
- Dados do jogo
- origin
- place
- ._build_town
- cola
- Revisão das animações (2026-12-22)

## God Nodes (most connected - your core abstractions)
1. `add()` - 85 edges
2. `corta()` - 76 edges
3. `novo()` - 67 edges
4. `Continent` - 58 edges
5. `mul()` - 44 edges
6. `ruido()` - 44 edges
7. `poe()` - 40 edges
8. `Rig` - 36 edges
9. `_lerp()` - 35 edges
10. `Planta` - 34 edges

## Surprising Connections (you probably didn't know these)
- `7. Objetivos novos` --references--> `cond()`  [INFERRED]
  docs/prompts/ia_formato_v3.md → tools/check_dados.py
- `Notas de uso (jogo)` --references--> `dragon()`  [INFERRED]
  docs/lore/RACAS_E_POVOS.md → tools/sprites/chibi.py
- `A gente dele (casais, famílias, amigos)` --references--> `kind()`  [INFERRED]
  docs/systems/NPC_DIALOGUE_SYSTEM.md → tools/tiles/classify.py
- `1. Posições (data/quests/sombras_mina.json)` --references--> `place()`  [INFERRED]
  docs/prompts/ia_mina_velha.md → tools/world/mina_site.py
- `Dentro da mina` --references--> `place()`  [INFERRED]
  docs/prompts/ia_mina_velha.md → tools/world/mina_site.py

## Import Cycles
- None detected.

## Communities (140 total, 32 thin omitted)

### Community 0 - "Mapeamento Phaser → Godot 4"
Cohesion: 0.40
Nodes (4): Diferenças principais por sistema, Estrutura de pastas no Godot, Fluxo de cenas, Mapeamento Phaser → Godot 4

### Community 2 - "chibi.py"
Cohesion: 0.03
Nodes (74): 1. Sem contorno, cores do pack e penteado, Para aplicar em outra espécie, aljava(), antennae(), apron(), bark_shoulders(), _bbox(), beetle_shell() (+66 more)

### Community 3 - "Rig"
Cohesion: 0.10
Nodes (5): 2. Vista de lado = diagonal, Frame3D, Rig, strand(), whip()

### Community 4 - "draco_ref.py"
Cohesion: 0.08
Nodes (24): anim_rows(), Body, build(), claws(), death_rows(), disc(), load_view(), over() (+16 more)

### Community 5 - "fx"
Cohesion: 0.07
Nodes (22): 14. Garras, carga do draco, cajado e arco (2026-12-17), breath(), claw_sweep(), dig_fx(), fx(), dragon(), elf_ears(), fairy() (+14 more)

### Community 6 - "restyle.py"
Cohesion: 0.07
Nodes (28): cool_snow(), dirt_sand(), from_lch(), from_oklab(), _gam(), grade(), grass_object_tiles(), ground_palette() (+20 more)

### Community 7 - "mina_site.py"
Cohesion: 0.15
Nodes (14): build_site(), build_stain(), comps(), depth_px(), entrance(), load_water(), main(), natural() (+6 more)

### Community 8 - "add"
Cohesion: 0.05
Nodes (75): add(), antlers(), aro(), axe_head(), bat_ears(), ear(), fn(), bird_head() (+67 more)

### Community 9 - "OUTLANDIU_Biblia_do_Mundo_Volume_II.md"
Cohesion: 0.10
Nodes (20): 10. Idiomas e Comunicação, 11. Conflitos e Relações Entre Civilizações, 12. Organizações e Instituições, 13. Viagens e Exploração, 14. Ruínas, Masmorras e Estruturas Antigas, 15. A Vida Cotidiana, 16. Princípios de Construção Regional, 17. Princípios Narrativos Regionais (+12 more)

### Community 10 - "main"
Cohesion: 0.06
Nodes (14): AtlasSort, Builder, fold_xy(), greedy_rects(), _load_folds(), main(), MapSource, path_field() (+6 more)

### Community 11 - "_spell_frame"
Cohesion: 0.07
Nodes (19): build_spells(), arrow(), Capsule, Dots, Ellipse, ground_ring(), item_icon(), C() (+11 more)

### Community 12 - "fn"
Cohesion: 0.05
Nodes (30): 6. Olhos e barba (todas as espécies com `flat`), beard(), capa_cabeca(), fn(), fn(), cheek_cloth(), draw_armor(), draw_blade() (+22 more)

### Community 13 - "anim_check.py"
Cohesion: 0.08
Nodes (43): abre(), acao_dir(), anda(), anota(), caixa(), calibra(), camada(), ciclo() (+35 more)

### Community 14 - "props.py"
Cohesion: 0.09
Nodes (18): 1. Arquivos, 2. A missão é uma árvore, 3. Efeitos de missão, 4. Conversas da missão (`topics`), 5. Como escrever bem (o que eu quero), 6. Conferência, Atores, Gatilhos de mundo (`triggers`) (+10 more)

### Community 16 - "pack_houses.py"
Cohesion: 0.12
Nodes (16): brick_tex(), Canvas, draw_barrel(), draw_bench(), draw_compound(), draw_cross_roof(), draw_door(), draw_front_cached() (+8 more)

### Community 17 - "tharion.py"
Cohesion: 0.07
Nodes (28): at(), box(), _chains(), check(), _clean_roof(), draw(), _fatias(), _garden() (+20 more)

### Community 19 - "Novas raças / povos (candidatos canônicos)"
Cohesion: 0.12
Nodes (16): 10. Aurinos (tocados pelo Fluxo luminoso), 1. Umbralis (marcados pela Ruptura), 2. Ribeirinos (povo das águas doces), 3. Vultari (povo das alturas), 4. Musgari (povo-musgo), 5. Cauris (carapaça do deserto), 6. Feranos (povo fera), 7. Pedrinos (sangue de pedra) (+8 more)

### Community 20 - "troca"
Cohesion: 0.13
Nodes (14): abobora(), caixote(), caixotes(), descasca(), lenha(), luz(), pao(), repolho() (+6 more)

### Community 21 - "pack_vila.py"
Cohesion: 0.08
Nodes (30): agua(), agua_sombra(), anjo(), arco(), bebedouro(), bigorna(), carroca(), cerca() (+22 more)

### Community 22 - "Prompt para a IA de NPCs: reduzir a quantidade de NPCs"
Cohesion: 0.33
Nodes (5): Checklist, Como cortar, Meta por vila, Por que isso importa, Prompt para a IA de NPCs: reduzir a quantidade de NPCs

### Community 23 - "gen_moradores.py"
Cohesion: 0.21
Nodes (11): aparencia(), assunto(), assunto_de(), grava(), historia(), junta(), le(), leitura() (+3 more)

### Community 24 - "corta"
Cohesion: 0.11
Nodes (19): altar(), aro(), arvore_santuario(), balde(), braseiro(), cilindro(), corta(), cristais() (+11 more)

### Community 25 - "biome_textures.py"
Cohesion: 0.13
Nodes (38): rng(), ash(), floco(), blades(), cursed(), darkwood(), desert(), dot() (+30 more)

### Community 26 - "pack_farm.py"
Cohesion: 0.06
Nodes (38): A regra (uma para todas as peças), Antes e depois, Causas e exemplos do estado antigo, Como rodar, Muralha nova de Tharion (2026-12-23), NPC de frente para o jogador, Não conferido, O que sobrou (+30 more)

### Community 27 - "hold_arm.py"
Cohesion: 0.20
Nodes (11): build_body(), build_items(), _cell(), main(), _missing_arm(), _poses(), _render(), _row_angles() (+3 more)

### Community 29 - "Prompt para a IA de falas: reputação, crime e denúncia"
Cohesion: 0.25
Nodes (7): 1. Como o jogo funciona (o que as falas precisam respeitar), 2. Bancos para criar, 3. Memória do mundo (eventos novos que os NPCs podem citar), 4. Regras, 5. Humor da vila (todos os moradores herdam), Checklist de entrega, Prompt para a IA de falas: reputação, crime e denúncia

### Community 31 - "OUTLANDIU_Biblia_do_Mundo_Volume_I copy.md"
Cohesion: 0.14
Nodes (13): 10. Pendências para desenvolvimento, 1. Conceito do Mundo, 2. A Origem do Mundo, 3. O Fluxo e a Magia, 4. As Espécies Conhecidas, 5. As Grandes Eras Históricas, 6. A Ruptura, 7. A Diversidade das Civilizações (+5 more)

### Community 32 - "hd_art.py"
Cohesion: 0.60
Nodes (3): _fill(), paint(), _snow()

### Community 33 - "lugares.py"
Cohesion: 0.16
Nodes (9): sprite_span(), _caixas(), da_rua(), _espalha(), grava(), _livre(), reservado(), tharion() (+1 more)

### Community 34 - "Roupas soltas: passo a passo (capa, manto, casaco, camisa larga)"
Cohesion: 0.07
Nodes (26): 10. Capuz com gorro colocado (`capuz_gorro`), 2026-12-17 (em ajuste), 11. Roupas em camadas (ex.: draco: túnica + capa aberta), 12. Força do movimento (`cloth_amp`), 13. No jogo (2026-12-17), 1. Como a roupa é montada, 2. Tipos prontos (`GARMENTS`), 3. Movimento por ação (`cloth_motion`), 4. Pôr uma roupa num personagem (+18 more)

### Community 35 - "pack_grimorios.js"
Cohesion: 0.06
Nodes (43): autoOutline(), book, bush, copy(), COVER, COVER_ALL, deoutline(), ELS (+35 more)

### Community 36 - "city_walls.py"
Cohesion: 0.06
Nodes (24): _alcapao(), _arco(), _casa(), _cola(), _desenha(), _fill_holes(), _folha(), franja() (+16 more)

### Community 37 - "pack_trees.py"
Cohesion: 0.23
Nodes (8): base_of(), canopy_line(), components(), epic_cells(), fm_cells(), is_leaf(), main(), snowy()

### Community 38 - "Regras de arte (obrigatórias)"
Cohesion: 0.33
Nodes (5): Exemplos no projeto, Fontes baixadas (gratuitas, uso liberado), Personagens a partir das referências do usuário (2026-12-16), Regras, Regras de arte (obrigatórias)

### Community 39 - "reframe.py"
Cohesion: 0.17
Nodes (11): _cell(), _desfaz(), _keep(), main(), _na_mao(), _patch(), _save(), _sheet() (+3 more)

### Community 40 - "gen_continent.py"
Cohesion: 0.13
Nodes (9): chunks(), main(), enlarge(), fbm(), value_noise(), halve(), load(), save() (+1 more)

### Community 42 - "Falas entre NPCs (`npc_chat`)"
Cohesion: 0.29
Nodes (6): Arquivo, Campos, Conversa de missão, Estilo, Falas entre NPCs (`npc_chat`), O que escrever (mínimo de 120 trocas)

### Community 43 - "same_hand.py"
Cohesion: 0.11
Nodes (16): backward(), bodies(), crossing(), _custo(), _dir_of(), giro_da_mira(), _head_mask(), _item() (+8 more)

### Community 44 - "torno"
Cohesion: 0.17
Nodes (6): aneis(), brota(), ninho(), pinta(), sino(), torno()

### Community 45 - "re"
Cohesion: 0.12
Nodes (17): O Fluxo (descoberta progressiva), chega(), dados(), le(), main(), conta(), liga(), mundo() (+9 more)

### Community 46 - "build_sprites.py"
Cohesion: 0.06
Nodes (29): Feio, Os 10 consertos que mais melhoram o jogo, build(), creature_48(), deline(), derive_death(), derive_hop(), derive_hurt() (+21 more)

### Community 47 - "glob"
Cohesion: 0.11
Nodes (15): clean(), extract(), frames_of(), grid_err(), palette(), sample(), main(), olhos() (+7 more)

### Community 48 - "Passos aplicados ao humano (dude), para repetir nos outros personagens"
Cohesion: 0.08
Nodes (19): 3. Correr (Ctrl), 4. Dash (F), 5. Transição entre direções (só no código, vale para todas as espécies), 7. Andar com joelho, 8. Corrida em 6 quadros e velocidade do andar, 9. Molde global (2026-12-17), aprovado: "esse molde global ta bom demais", Já aplicado, Passos aplicados ao humano (dude), para repetir nos outros personagens (+11 more)

### Community 49 - "TODO"
Cohesion: 0.06
Nodes (31): 2026-12-18 (tarde), Animações (2026-12-23), Armas, armaduras e ataque especial por espécie (usuário, 2026-12-23), Casais, famílias e amigos (usuário, 2026-12-22), Conteúdo baixado (assets_src/) — 2026-12-16, Conversas, parte 1 (2026-12-22), Conversas (usuário, 2026-12-22), Decisões do usuário (2026-12-23) (+23 more)

### Community 50 - "ref_human.py"
Cohesion: 0.31
Nodes (4): frames(), grid_img(), preview(), walk_frame()

### Community 51 - "pack_ruas.py"
Cohesion: 0.16
Nodes (10): night_overlay(), contrato(), folha_piso(), folha_rua(), main(), marcas(), objeto(), piso() (+2 more)

### Community 52 - "ruido"
Cohesion: 0.06
Nodes (28): brasao(), cobertura(), coroa(), engrenagem(), escurece(), espigao(), estandarte(), grava() (+20 more)

### Community 53 - "degraus"
Cohesion: 0.13
Nodes (11): _casca(), _copa(), degraus(), espelha(), estufa(), _folhas(), _gravetos(), _liso() (+3 more)

### Community 54 - "Ruina"
Cohesion: 0.07
Nodes (4): capas_f(), cor(), macio(), Ruina

### Community 55 - "pack_modelos.py"
Cohesion: 0.06
Nodes (21): aberta(), acende(), asa(), assenta(), _cobra(), _cortina(), _escama(), feixes() (+13 more)

### Community 56 - "chibify.py"
Cohesion: 0.11
Nodes (21): 1.6 Interagir (fechar, subir, cavar...), apply(), _apply(), _components(), flat(), ground(), ground_tiles(), walk() (+13 more)

### Community 57 - "humano_molde.py"
Cohesion: 0.27
Nodes (4): extract(), paint(), region(), views()

### Community 58 - "mapa_simbolos.py"
Cohesion: 0.19
Nodes (16): arvore(), brejo(), cacto(), casa(), cidade(), copa(), duna(), montanha() (+8 more)

### Community 59 - "risco"
Cohesion: 0.13
Nodes (9): boca_dente(), cabeca_metal(), crista_ferro(), nariz_longo(), pele_urso(), pintura(), rachaduras(), fn() (+1 more)

### Community 60 - "Guia para inventar missões densas"
Cohesion: 0.25
Nodes (7): 1. A regra de ouro: o jogador descobre, o jogo não manda, 2. O que o jogo sabe fazer (use à vontade), 3. Estrutura de uma missão densa (15 a 30 minutos), 4. Modelo para preencher, 5. Dicas para ficar denso, e não chato, 6. Exemplo pronto, Guia para inventar missões densas

### Community 61 - "math"
Cohesion: 0.05
Nodes (27): beast_tail(), bird_legs(), bird_tail(), chain(), claw_marks(), coroa(), farrapo(), fur_collar() (+19 more)

### Community 62 - "math"
Cohesion: 0.08
Nodes (23): apara(), beiras(), caminho(), chegada(), curva(), denso(), emenda(), estradas() (+15 more)

### Community 63 - "novo"
Cohesion: 0.13
Nodes (16): cascas(), chao(), cor(), estante(), parede(), topo(), balcao(), banca() (+8 more)

### Community 64 - "Continent"
Cohesion: 0.07
Nodes (8): chaikin(), Continent, add(), fixa(), densify(), log(), main(), stamp()

### Community 65 - "town_styles.py"
Cohesion: 0.12
Nodes (15): _front(), _icon(), _over(), stall(), build_base(), clean_bricks(), _fill_from_neighbors(), _hls() (+7 more)

### Community 68 - "Interior"
Cohesion: 0.13
Nodes (3): Interior, mistura(), blocos()

### Community 70 - "Memória e mundo vivo: análise (parte 1, 22/12)"
Cohesion: 0.15
Nodes (12): Casais, famílias, amigos e mais gente por casa, Como é hoje, Custo, Custo, antes e depois (100 dias, 376 fatos na matriz), Limites de hoje, Memória e mundo vivo: análise (parte 1, 22/12), Missões, Os 10 piores defeitos (+4 more)

### Community 71 - ".n"
Cohesion: 0.12
Nodes (4): fn(), f(), f(), f()

### Community 72 - "mina_fora.py"
Cohesion: 0.09
Nodes (8): beirada(), exporta(), Mina, pedacos(), pinta(), _planta(), trilhos(), collision_rects()

### Community 73 - "sorte"
Cohesion: 0.14
Nodes (9): enterra(), escamas(), lajes(), pedras(), _perto(), _pontos(), relevo(), sorte() (+1 more)

### Community 74 - ".mobilia"
Cohesion: 0.08
Nodes (8): ferramenta(), f(), f(), pilha(), monolito(), prisma(), rochedo(), _pedra()

### Community 75 - "mage"
Cohesion: 0.15
Nodes (13): Cabelos, Campos, Distribuição, Exemplo, Pele, olhos e cor da roupa (opcionais), Prompt para a IA dos NPCs: gênero, cabelo e roupa, Roupas, 4. Memória do mundo: o que já pode ser usado (+5 more)

### Community 76 - "muro"
Cohesion: 0.07
Nodes (16): abertura(), agulha(), balaustrada(), cachorros(), chamine(), contraforte(), cornija(), enxaimel() (+8 more)

### Community 77 - "4. O que escrever"
Cohesion: 0.17
Nodes (11): 1. O que o jogo já faz, 2. Contexto e condições novas, 3. Efeitos novos (em tópicos e falas), 4.1 NPCs líderes, 4.2 Bancos de fala (intents), 4.3 Tópicos de conversa com o líder, 4.4 Missões de vila (`data/quests/`), 4.5 Fofoca sobre o jogador julgado (+3 more)

### Community 79 - "menir"
Cohesion: 0.20
Nodes (5): deitado(), _escorre(), menir(), _racha(), _torto()

### Community 80 - "degrau_pedra"
Cohesion: 0.10
Nodes (11): anjo(), capa(), coluna(), cristal(), curva(), degrau_pedra(), neva(), pecapack() (+3 more)

### Community 81 - "pontos.py"
Cohesion: 0.22
Nodes (3): alicerce(), pedreira(), santuario()

### Community 82 - "colorsys"
Cohesion: 0.38
Nodes (3): filled(), height_in_atlas(), stats()

### Community 83 - "pack_interior.py"
Cohesion: 0.06
Nodes (40): apaga(), aperta(), arma(), balcao(), banco(), bancos(), barril(), boca() (+32 more)

### Community 84 - "flora.py"
Cohesion: 0.29
Nodes (3): arvores(), cor_da_folha(), _tronco()

### Community 85 - "path_textures.py"
Cohesion: 0.17
Nodes (12): cor(), folhas(), main(), ossos(), osso(), pedrinhas(), pegadas(), par() (+4 more)

### Community 86 - "ruinas.py"
Cohesion: 0.06
Nodes (19): barra(), exporta(), _faixas(), mina(), acende(), entalha(), estalagmite(), riscos() (+11 more)

### Community 87 - "4. Enredo (mínimo de 15 minutos), no formato novo: docs/prompts/ia_formato_v3.md"
Cohesion: 0.33
Nodes (6): 4. Enredo (mínimo de 15 minutos), no formato novo: docs/prompts/ia_formato_v3.md, Caminho aberto, Dentro da mina, Fins, Osvaldo tem agenda (`schedules`), Outros caminhos para descobrir a mesma coisa

### Community 88 - "forest.py"
Cohesion: 0.25
Nodes (4): _dilate(), _grass_fraction(), Noise, plant()

### Community 89 - "check_dialogos.py"
Cohesion: 0.24
Nodes (12): acha(), capitulos(), cita(), dados(), fluxo(), anda(), frases(), jogo() (+4 more)

### Community 90 - "liso_"
Cohesion: 0.25
Nodes (4): brilho(), cobre(), junta(), liso_()

### Community 92 - "pois.py"
Cohesion: 0.13
Nodes (7): build(), clareira(), lugar(), obra(), ruina(), santuario(), Spot

### Community 93 - "trave"
Cohesion: 0.17
Nodes (5): f(), f(), f(), f(), trave()

### Community 94 - "random"
Cohesion: 0.09
Nodes (16): body_for(), choose_role(), choose_species(), main(), make_npc(), personality_for(), pick_name(), slug() (+8 more)

### Community 95 - "Prompt para a IA de falas: correção geral + variedade"
Cohesion: 0.22
Nodes (8): 1. Conversa sobre identidade (prioridade máxima), 2. Nomes de pessoas escritos direto no texto, 3. Acontecimentos que o jogo consegue detectar, 5. Variedade: bancos com pouquíssimas falas diferentes, 6. Variedade nas conversas do menu (`topics.json`), 7. NPCs: menos figurantes genéricos, alguns NPCs de peso, Checklist de entrega, Prompt para a IA de falas: correção geral + variedade

### Community 96 - "tom"
Cohesion: 0.25
Nodes (4): grava_(), rodelas(), sulcos(), tom()

### Community 97 - "check_places.py"
Cohesion: 0.27
Nodes (5): check(), houses(), main(), stubs(), table()

### Community 99 - "goblins.py"
Cohesion: 0.28
Nodes (7): acoes(), _custo(), folha(), _giro(), linhas(), _montado(), quadros()

### Community 100 - "2. O que escrever"
Cohesion: 0.22
Nodes (8): 0. Por que este pedido, 2.1 Consertar "Sombras na mina velha" e as conversas de Brasa, 2.2 Uma SUPER MISSÃO principal (história do mundo), 2.3 Missões secundárias com desafio, 2.4 Mercador vende o mapa, 2. O que escrever, 3. Conferência, Prompt para a IA de falas: missões com ação, super missão e conversas que levam à missão

### Community 101 - "portao"
Cohesion: 0.10
Nodes (13): divisas(), escreve(), folha_portao(), centro(), main(), mureta(), peca(), piso_barro() (+5 more)

### Community 102 - "Prompt para a IA de falas: conversas que evoluem"
Cohesion: 0.17
Nodes (11): 10. ATUALIZAÇÃO: nomes, fofoca de pessoas e paradeiro (2026-12-17), 1. Estado que o jogo guarda (use nas condições), 2. Condições (mesmo vocabulário em todo lugar), 3. Efeitos, 4. `topics.json`: o que o jogador pode dizer, 5. `facts.json`: o que se descobre, 6. O que eu preciso que você escreva, 8. ATUALIZAÇÃO: pergunta repetida no mesmo dia (+3 more)

### Community 103 - "Mina velha (sombras_mina): o local agora existe no mapa"
Cohesion: 0.40
Nodes (4): 1. Posições (data/quests/sombras_mina.json), 2. Mancha no rio (já funciona no jogo), 3. Falas (data/dialogue), Mina velha (sombras_mina): o local agora existe no mapa

### Community 104 - "pack_fm.py"
Cohesion: 0.29
Nodes (4): pedras(), plantas(), main(), tight()

### Community 105 - "check_dados.py"
Cohesion: 0.08
Nodes (42): 1. Como a história chega ao jogador, 2. O diário, 3. Missão começa sem anúncio, 4. O que refazer agora em sombras_mina, Missões implícitas (regra para TODAS as missões, a começar por sombras_mina), 1.1 Objetivos novos: qualquer ação do jogo conta, A gente dele (casais, famílias, amigos), A ordem de uma conversa (+34 more)

### Community 106 - "7. ATUALIZAÇÃO: conversa viva, não menu genérico (prioridade máxima)"
Cohesion: 0.40
Nodes (5): 7.1 Continuação dentro da própria fala (novo), 7.2 Abertura conforme a situação (no lugar de "Conversar"), 7.3 Contexto novo disponível (condições, tags e `when`), 7.4 Regras de escrita, 7. ATUALIZAÇÃO: conversa viva, não menu genérico (prioridade máxima)

### Community 107 - "hand_anchors.py"
Cohesion: 0.39
Nodes (5): _hand(), main(), rows_for(), _visible(), _hands()

### Community 108 - "1. O que o código já aceita (novo)"
Cohesion: 0.33
Nodes (6): 1.2 Monstros e chefes da missão (`spawn_enemy`), 1.3 Pistas (`hint`): o jogador nunca fica perdido, 1.4 Missão anônima (sem spoiler), 1.5 Outros recursos, 1.8 Plantação e sementes, 1. O que o código já aceita (novo)

### Community 110 - "beast_head"
Cohesion: 0.29
Nodes (4): beast_head(), face_mask(), night_mask(), venda()

### Community 111 - "ruido"
Cohesion: 0.08
Nodes (15): basalto(), bloco(), brasas(), calor(), casco(), chapa(), couro(), facetas() (+7 more)

### Community 113 - "pack_doors.py"
Cohesion: 0.47
Nodes (3): find_door(), main(), open_door()

### Community 114 - "._build_town"
Cohesion: 0.22
Nodes (4): fits(), house_sheet(), house_size(), house_tiles()

### Community 118 - "os"
Cohesion: 0.08
Nodes (15): _preview(), _write(), frames(), main(), cell(), check(), load(), main() (+7 more)

### Community 119 - "deoutline.py"
Cohesion: 0.47
Nodes (3): near(), process(), sheet()

### Community 120 - "Vagas"
Cohesion: 0.09
Nodes (7): greedy_rects(), grava(), mede(), raso(), todas(), chato(), Vagas

### Community 133 - "Dados do jogo"
Cohesion: 0.22
Nodes (7): Cidade nova, Dados do jogo, Laço, Lugar é sempre pelo nome, NPC, kind(), main()

### Community 135 - "place"
Cohesion: 0.20
Nodes (10): 1. `schedules`: o NPC vai a um lugar em um horário, 2. `convos`: NPCs conversam entre si, em balões, 3. `notices`: o jogador nota algo e pensa em voz alta, 4. Notas para ler (`interact` com `"kind": "note"`), 5. Ser notado (regra GLOBAL), 6. "Onde está fulano?", 7. Objetivos novos, Formato v3 das missões: agenda de NPC, conversas, pensamentos, notas, ser notado (+2 more)

### Community 141 - "cola"
Cohesion: 0.06
Nodes (19): cola(), deque(), encolhe(), ervas(), estacas(), feno(), floreira(), janela() (+11 more)

### Community 147 - "Revisão das animações (2026-12-22)"
Cohesion: 0.25
Nodes (7): Detalhe, Está bom, não mexer, O que foi visto e o que não foi, Outros defeitos, Quebrado, Revisão das animações (2026-12-22), Suspeita antiga do anão (peça solta acima da cabeça)

## Knowledge Gaps
- **32 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Interior` connect `Interior` to `.mobilia`, `.crava`, `ruinas.py`?**
  _High betweenness centrality (0.042) - this node is a cross-community bridge._
- **Should `chibi.py` be split into smaller, more focused modules?**
  _Cohesion score 0.02534435261707989 - nodes in this community are weakly interconnected._
- **Why does `mage()` connect `mage` to `chibi.py`, `Rig`, `fn`, `fx`?**
  _High betweenness centrality (0.038) - this node is a cross-community bridge._
- **Should `Rig` be split into smaller, more focused modules?**
  _Cohesion score 0.1024390243902439 - nodes in this community are weakly interconnected._
- **Why does `place()` connect `place` to `Continent`, `mina_site.py`, `Mina velha (sombras_mina): o local agora existe no mapa`, `check_dados.py`, `re`, `4. Enredo (mínimo de 15 minutos), no formato novo: docs/prompts/ia_formato_v3.md`?**
  _High betweenness centrality (0.029) - this node is a cross-community bridge._
- **Should `draco_ref.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08019323671497584 - nodes in this community are weakly interconnected._
- **Should `fx` be split into smaller, more focused modules?**
  _Cohesion score 0.0735632183908046 - nodes in this community are weakly interconnected._