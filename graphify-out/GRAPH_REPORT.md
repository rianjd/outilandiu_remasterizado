# Graph Report - outilandiu_remasterizado  (2026-12-20)

## Corpus Check
- 521 files · ~7,076,832 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 1190 file(s) not represented in the graph (top: .import 853, .uid 124, .gd 114)
- WARNING: 1190 of 2806 files seen (42%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 1152 nodes · 2240 edges · 67 communities (62 shown, 5 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 186 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `e857629c`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Mapeamento Phaser → Godot 4
- CLAUDE.md
- chibi.py
- Rig
- draco_ref.py
- Prompt para a IA de falas: conversas que evoluem
- restyle.py
- mina_site.py
- add
- OUTLANDIU_Biblia_do_Mundo_Volume_II.md
- build_world.py
- _spell_frame
- fn
- props.py
- props.py
- TODO
- pack_houses.py
- derive_death
- docs/README.md
- Novas raças / povos (candidatos canônicos)
- Peças
- json
- Prompt para a IA de NPCs: reduzir a quantidade de NPCs
- os
- biome_textures.py
- random
- gen_continent.py
- Dialogue / Actions Data
- Prompt para a IA de falas: reputação, crime e denúncia
- chibify.py
- OUTLANDIU_Biblia_do_Mundo_Volume_I copy.md
- hd_art.py
- 4. O que escrever
- Roupas soltas: passo a passo (capa, manto, casaco, camisa larga)
- mage
- stamp_village.py
- pack_trees.py
- Regras de arte (obrigatórias)
- pack_doors.py
- gen_npcs.py
- LEIAME.md
- Falas entre NPCs (`npc_chat`)
- build_species
- hold_arm.py
- Missões implícitas (regra para TODAS as missões, a começar por sombras_mina)
- build_sprites.py
- fx
- fairy
- math
- ref_human.py
- fx_shift
- mina_interior.py
- 4. Enredo (mínimo de 15 minutos), no formato novo: docs/prompts/ia_formato_v3.md
- Prompt para a IA de falas: correção geral + variedade
- Formato v3 das missões: agenda de NPC, conversas, pensamentos, notas, ser notado
- numpy
- humano_molde.py
- Source
- create_royal_houses.py
- Guia para inventar missões densas
- build
- is_fx_pixel
- deoutline.py
- houses.py
- hand_anchors.py
- ia_fofoca_com_nome.md

## God Nodes (most connected - your core abstractions)
1. `add()` - 31 edges
2. `Rig` - 27 edges
3. `Continent` - 25 edges
4. `species_actions()` - 23 edges
5. `mul()` - 20 edges
6. `Roupas soltas: passo a passo (capa, manto, casaco, camisa larga)` - 19 edges
7. `fn()` - 18 edges
8. `main()` - 17 edges
9. `draw_house()` - 16 edges
10. `TODO` - 15 edges

## Surprising Connections (you probably didn't know these)
- `1.7 A matriz sabe de tudo, em qualquer vila` --references--> `mage()`  [INFERRED]
  docs/prompts/ia_missoes_v2.md → tools/sprites/chibi.py
- `Notas de uso (jogo)` --references--> `dragon()`  [INFERRED]
  docs/lore/RACAS_E_POVOS.md → tools/sprites/chibi.py
- `Roupas soltas: passo a passo (capa, manto, casaco, camisa larga)` --references--> `Rig`  [INFERRED]
  docs/ROUPAS_PASSOS.md → tools/sprites/chibi.py
- `2. Vista de lado = diagonal` --references--> `_frames_for()`  [INFERRED]
  docs/PERSONAGENS_PASSOS.md → tools/sprites/chibi.py
- `9. Molde global (2026-12-17), aprovado: "esse molde global ta bom demais"` --references--> `_frames_for()`  [INFERRED]
  docs/PERSONAGENS_PASSOS.md → tools/sprites/chibi.py

## Import Cycles
- None detected.

## Communities (67 total, 5 thin omitted)

### Community 0 - "Mapeamento Phaser → Godot 4"
Cohesion: 0.40
Nodes (4): Diferenças principais por sistema, Estrutura de pastas no Godot, Fluxo de cenas, Mapeamento Phaser → Godot 4

### Community 2 - "chibi.py"
Cohesion: 0.08
Nodes (26): Para aplicar em outra espécie, decorate(), dissolve(), _frames_for(), human(), impact_star(), pose_bow(), pose_cast_staff() (+18 more)

### Community 3 - "Rig"
Cohesion: 0.07
Nodes (18): 1. Sem contorno, cores do pack e penteado, 2. Vista de lado = diagonal, 3. Correr (Ctrl), 4. Dash (F), 5. Transição entre direções (só no código, vale para todas as espécies), 8. Corrida em 6 quadros e velocidade do andar, 9. Molde global (2026-12-17), aprovado: "esse molde global ta bom demais", Já aplicado (+10 more)

### Community 4 - "draco_ref.py"
Cohesion: 0.09
Nodes (18): white_flash(), anim_rows(), Body, build(), claws(), death_rows(), disc(), load_view() (+10 more)

### Community 5 - "Prompt para a IA de falas: conversas que evoluem"
Cohesion: 0.08
Nodes (20): 10. ATUALIZAÇÃO: nomes, fofoca de pessoas e paradeiro (2026-12-17), 1. Estado que o jogo guarda (use nas condições), 2. Condições (mesmo vocabulário em todo lugar), 3. Efeitos, 4. `topics.json`: o que o jogador pode dizer, 5. `facts.json`: o que se descobre, 6. O que eu preciso que você escreva, 7.1 Continuação dentro da própria fala (novo) (+12 more)

### Community 6 - "restyle.py"
Cohesion: 0.12
Nodes (23): cool_snow(), dirt_sand(), from_lch(), from_oklab(), _gam(), grade(), grass_object_tiles(), ground_palette() (+15 more)

### Community 7 - "mina_site.py"
Cohesion: 0.17
Nodes (13): build_site(), build_stain(), collision_rects(), comps(), depth_px(), entrance(), load_water(), main() (+5 more)

### Community 8 - "add"
Cohesion: 0.12
Nodes (29): 14. Garras, carga do draco, cajado e arco (2026-12-17), add(), antennae(), fx(), draco_parts(), fn(), line_of(), fn() (+21 more)

### Community 9 - "OUTLANDIU_Biblia_do_Mundo_Volume_II.md"
Cohesion: 0.10
Nodes (20): 10. Idiomas e Comunicação, 11. Conflitos e Relações Entre Civilizações, 12. Organizações e Instituições, 13. Viagens e Exploração, 14. Ruínas, Masmorras e Estruturas Antigas, 15. A Vida Cotidiana, 16. Princípios de Construção Regional, 17. Princípios Narrativos Regionais (+12 more)

### Community 10 - "build_world.py"
Cohesion: 0.06
Nodes (14): AtlasSort, Builder, fold_xy(), greedy_rects(), _load_folds(), main(), MapSource, path_field() (+6 more)

### Community 11 - "_spell_frame"
Cohesion: 0.12
Nodes (11): build_spells(), arrow(), Capsule, Dots, Ellipse, item_icon(), C(), item_icons() (+3 more)

### Community 12 - "fn"
Cohesion: 0.12
Nodes (14): 6. Olhos e barba (todas as espécies com `flat`), beard(), fn(), draw_armor(), draw_blade(), draw_bow(), draw_helmet(), fn() (+6 more)

### Community 13 - "props.py"
Cohesion: 0.20
Nodes (6): _foot(), _house_boxes(), place_lamps(), _rule_of(), strip_and_place(), write_meta()

### Community 14 - "props.py"
Cohesion: 0.06
Nodes (29): 1. Arquivos, 2. A missão é uma árvore, 3. Efeitos de missão, 4. Conversas da missão (`topics`), 5. Como escrever bem (o que eu quero), 6. Conferência, Atores, Gatilhos de mundo (`triggers`) (+21 more)

### Community 15 - "TODO"
Cohesion: 0.12
Nodes (15): 2026-12-18 (tarde), Caminhos: NavService (2026-12-19), Conteúdo baixado (assets_src/) — 2026-12-16, Direção (decidida), Magias, Mapa e cidades, Mina velha (2026-12-18), Missões v2 (2026-12-18) (+7 more)

### Community 16 - "pack_houses.py"
Cohesion: 0.09
Nodes (19): brick_tex(), Canvas, draw_back_slope(), draw_barrel(), draw_bench(), draw_compound(), draw_cross_roof(), draw_door() (+11 more)

### Community 17 - "derive_death"
Cohesion: 0.21
Nodes (7): derive_death(), derive_hurt(), derive_lunge(), fx_crouch(), fx_flash(), fx_lean(), opaque_bbox()

### Community 19 - "Novas raças / povos (candidatos canônicos)"
Cohesion: 0.12
Nodes (16): 10. Aurinos (tocados pelo Fluxo luminoso), 1. Umbralis (marcados pela Ruptura), 2. Ribeirinos (povo das águas doces), 3. Vultari (povo das alturas), 4. Musgari (povo-musgo), 5. Cauris (carapaça do deserto), 6. Feranos (povo fera), 7. Pedrinos (sangue de pedra) (+8 more)

### Community 20 - "Peças"
Cohesion: 0.11
Nodes (17): 1) Identidade (estática) — `scripts/npc/NpcDef.gd` (Resource), 2) Estado (dinâmico, salvo) — `scripts/npc/NpcState.gd`, 3) Banco de diálogo tagueado — `data/dialogue/`, 4) Ações (interligadas) — `data/dialogue/actions.json`, 5) Eventos do mundo — `scripts/world/WorldEvent.gd`, 6) (A implementar) WorldDirector, 7) (A implementar) NpcBrain + DialogueRunner, Banco atual (gerado) (+9 more)

### Community 21 - "json"
Cohesion: 0.36
Nodes (5): entry(), hid(), pick_actions(), main(), tight()

### Community 22 - "Prompt para a IA de NPCs: reduzir a quantidade de NPCs"
Cohesion: 0.33
Nodes (5): Checklist, Como cortar, Meta por vila, Por que isso importa, Prompt para a IA de NPCs: reduzir a quantidade de NPCs

### Community 24 - "os"
Cohesion: 0.14
Nodes (7): frames(), main(), fold(), main(), sources(), apply(), main()

### Community 25 - "biome_textures.py"
Cohesion: 0.17
Nodes (32): ash(), bigpebble(), blades(), cursed(), bones(), darkwood(), mush(), desert() (+24 more)

### Community 26 - "random"
Cohesion: 0.07
Nodes (26): hash2(), main(), PNoise, stamps(), fence_h(), fence_v(), gate(), hay() (+18 more)

### Community 27 - "gen_continent.py"
Cohesion: 0.10
Nodes (9): chaikin(), Continent, densify(), fbm(), greedy_rects(), log(), main(), stamp() (+1 more)

### Community 28 - "Dialogue / Actions Data"
Cohesion: 0.40
Nodes (4): Convenções, Dialogue / Actions Data, Intenções (núcleo), Interligação

### Community 29 - "Prompt para a IA de falas: reputação, crime e denúncia"
Cohesion: 0.25
Nodes (7): 1. Como o jogo funciona (o que as falas precisam respeitar), 2. Bancos para criar, 3. Memória do mundo (eventos novos que os NPCs podem citar), 4. Regras, 5. Humor da vila (todos os moradores herdam), Checklist de entrega, Prompt para a IA de falas: reputação, crime e denúncia

### Community 30 - "chibify.py"
Cohesion: 0.06
Nodes (31): 1.6 Interagir (fechar, subir, cavar...), _fem_outfit(), fn(), _female(), _outfit(), fn(), filled(), height_in_atlas() (+23 more)

### Community 31 - "OUTLANDIU_Biblia_do_Mundo_Volume_I copy.md"
Cohesion: 0.14
Nodes (13): 10. Pendências para desenvolvimento, 1. Conceito do Mundo, 2. A Origem do Mundo, 3. O Fluxo e a Magia, 4. As Espécies Conhecidas, 5. As Grandes Eras Históricas, 6. A Ruptura, 7. A Diversidade das Civilizações (+5 more)

### Community 32 - "hd_art.py"
Cohesion: 0.60
Nodes (3): _fill(), paint(), _snow()

### Community 33 - "4. O que escrever"
Cohesion: 0.17
Nodes (11): 1. O que o jogo já faz, 2. Contexto e condições novas, 3. Efeitos novos (em tópicos e falas), 4.1 NPCs líderes, 4.2 Bancos de fala (intents), 4.3 Tópicos de conversa com o líder, 4.4 Missões de vila (`data/quests/`), 4.5 Fofoca sobre o jogador julgado (+3 more)

### Community 34 - "Roupas soltas: passo a passo (capa, manto, casaco, camisa larga)"
Cohesion: 0.08
Nodes (23): 10. Capuz com gorro colocado (`capuz_gorro`), 2026-12-17 (em ajuste), 11. Roupas em camadas (ex.: draco: túnica + capa aberta), 12. Força do movimento (`cloth_amp`), 13. No jogo (2026-12-17), 1. Como a roupa é montada, 2. Tipos prontos (`GARMENTS`), 3. Movimento por ação (`cloth_motion`), 4. Pôr uma roupa num personagem (+15 more)

### Community 35 - "mage"
Cohesion: 0.20
Nodes (10): Cabelos, Campos, Distribuição, Exemplo, Prompt para a IA dos NPCs: gênero, cabelo e roupa, Roupas, 4. Memória do mundo: o que já pode ser usado, 8. ATUALIZAÇÃO: memória do mundo (a "matriz") (+2 more)

### Community 36 - "stamp_village.py"
Cohesion: 0.16
Nodes (5): edge_tile(), main(), Map, ragged_edges(), _wave()

### Community 37 - "pack_trees.py"
Cohesion: 0.24
Nodes (7): base_of(), canopy_line(), components(), fm_cells(), is_leaf(), main(), snowy()

### Community 38 - "Regras de arte (obrigatórias)"
Cohesion: 0.33
Nodes (5): Exemplos no projeto, Fontes baixadas (gratuitas, uso liberado), Personagens a partir das referências do usuário (2026-12-16), Regras, Regras de arte (obrigatórias)

### Community 39 - "pack_doors.py"
Cohesion: 0.47
Nodes (3): find_door(), main(), open_door()

### Community 40 - "gen_npcs.py"
Cohesion: 0.33
Nodes (9): body_for(), choose_role(), choose_species(), main(), make_npc(), personality_for(), pick_name(), places_for() (+1 more)

### Community 42 - "Falas entre NPCs (`npc_chat`)"
Cohesion: 0.29
Nodes (6): Arquivo, Campos, Conversa de missão, Estilo, Falas entre NPCs (`npc_chat`), O que escrever (mínimo de 120 trocas)

### Community 43 - "build_species"
Cohesion: 0.18
Nodes (9): _bbox(), body_id(), build_species(), draw_hair(), hair_style_fn(), fn(), hair_styles(), hair_wind() (+1 more)

### Community 44 - "hold_arm.py"
Cohesion: 0.42
Nodes (6): build_body(), build_items(), _cell(), main(), _render(), _rows()

### Community 45 - "Missões implícitas (regra para TODAS as missões, a começar por sombras_mina)"
Cohesion: 0.33
Nodes (5): 1. Como a história chega ao jogador, 2. O diário, 3. Missão começa sem anúncio, 4. O que refazer agora em sombras_mina, Missões implícitas (regra para TODAS as missões, a começar por sombras_mina)

### Community 46 - "build_sprites.py"
Cohesion: 0.15
Nodes (6): creature_48(), mv_battler(), mv_sv(), side_strip(), skeleton_32(), walk_3x4()

### Community 47 - "fx"
Cohesion: 0.11
Nodes (13): breath(), _diff(), dig_fx(), fx(), dragon(), dragon_parts(), fairy_glow(), one() (+5 more)

### Community 48 - "fairy"
Cohesion: 0.20
Nodes (9): elf_ears(), fairy(), fairy_crown(), fairy_pads(), fairy_wings(), ground_shadow(), halo(), project() (+1 more)

### Community 49 - "math"
Cohesion: 0.13
Nodes (10): 7. Andar com joelho, claw_marks(), claw_sweep(), ground_ring(), _line(), Pix, pose_claw(), pose_walk6() (+2 more)

### Community 50 - "ref_human.py"
Cohesion: 0.31
Nodes (4): frames(), grid_img(), preview(), walk_frame()

### Community 51 - "fx_shift"
Cohesion: 0.22
Nodes (6): derive_hop(), derive_spell(), fx_dissolve(), fx_overlay(), fx_shift(), _padded()

### Community 52 - "mina_interior.py"
Cohesion: 0.18
Nodes (11): bfs(), carve_layout(), chamber(), floor_tex(), layout(), main(), preview(), render() (+3 more)

### Community 53 - "4. Enredo (mínimo de 15 minutos), no formato novo: docs/prompts/ia_formato_v3.md"
Cohesion: 0.18
Nodes (10): 1. Posições (data/quests/sombras_mina.json), 2. Mancha no rio (já funciona no jogo), 3. Falas (data/dialogue), 4. Enredo (mínimo de 15 minutos), no formato novo: docs/prompts/ia_formato_v3.md, Caminho aberto, Dentro da mina, Fins, Mina velha (sombras_mina): o local agora existe no mapa (+2 more)

### Community 54 - "Prompt para a IA de falas: correção geral + variedade"
Cohesion: 0.22
Nodes (8): 1. Conversa sobre identidade (prioridade máxima), 2. Nomes de pessoas escritos direto no texto, 3. Acontecimentos que o jogo consegue detectar, 5. Variedade: bancos com pouquíssimas falas diferentes, 6. Variedade nas conversas do menu (`topics.json`), 7. NPCs: menos figurantes genéricos, alguns NPCs de peso, Checklist de entrega, Prompt para a IA de falas: correção geral + variedade

### Community 55 - "Formato v3 das missões: agenda de NPC, conversas, pensamentos, notas, ser notado"
Cohesion: 0.22
Nodes (8): 1. `schedules`: o NPC vai a um lugar em um horário, 2. `convos`: NPCs conversam entre si, em balões, 3. `notices`: o jogador nota algo e pensa em voz alta, 4. Notas para ler (`interact` com `"kind": "note"`), 5. Ser notado (regra GLOBAL), 6. "Onde está fulano?", 7. Objetivos novos, Formato v3 das missões: agenda de NPC, conversas, pensamentos, notas, ser notado

### Community 56 - "numpy"
Cohesion: 0.27
Nodes (7): clean(), extract(), frames_of(), grid_err(), palette(), sample(), cut()

### Community 57 - "humano_molde.py"
Cohesion: 0.27
Nodes (4): extract(), paint(), region(), views()

### Community 58 - "Source"
Cohesion: 0.28
Nodes (3): foot_anchor(), palette_of(), Source

### Community 59 - "create_royal_houses.py"
Cohesion: 0.30
Nodes (13): crown(), dwarf_house(), elf_house(), human_house(), leaf(), line(), main(), medallion() (+5 more)

### Community 60 - "Guia para inventar missões densas"
Cohesion: 0.25
Nodes (7): 1. A regra de ouro: o jogador descobre, o jogo não manda, 2. O que o jogo sabe fazer (use à vontade), 3. Estrutura de uma missão densa (15 a 30 minutos), 4. Modelo para preencher, 5. Dicas para ficar denso, e não chato, 6. Exemplo pronto, Guia para inventar missões densas

### Community 61 - "build"
Cohesion: 0.33
Nodes (4): build(), deline(), _preview(), _write()

### Community 62 - "is_fx_pixel"
Cohesion: 0.33
Nodes (3): is_fx_pixel(), is_glow(), pixel_resize()

### Community 63 - "deoutline.py"
Cohesion: 0.47
Nodes (3): near(), process(), sheet()

### Community 64 - "houses.py"
Cohesion: 0.38
Nodes (3): _components(), _house_kind(), strip_and_place()

### Community 66 - "hand_anchors.py"
Cohesion: 0.26
Nodes (8): _hand(), main(), rows_for(), _visible(), build(), _layers(), main(), _render()

## Knowledge Gaps
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Rig` connect `Rig` to `chibi.py`, `add`, `fn`, `Roupas soltas: passo a passo (capa, manto, casaco, camisa larga)`, `mage`, `fx`, `fairy`?**
  _High betweenness centrality (0.050) - this node is a cross-community bridge._
- **Should `chibi.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07641196013289037 - nodes in this community are weakly interconnected._
- **Why does `mage()` connect `mage` to `chibi.py`, `Rig`, `fn`, `props.py`, `fairy`?**
  _High betweenness centrality (0.030) - this node is a cross-community bridge._
- **Should `Rig` be split into smaller, more focused modules?**
  _Cohesion score 0.07400555041628122 - nodes in this community are weakly interconnected._
- **Why does `dragon()` connect `fx` to `chibi.py`, `Rig`, `Novas raças / povos (candidatos canônicos)`, `fairy`?**
  _High betweenness centrality (0.029) - this node is a cross-community bridge._
- **Should `draco_ref.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0946969696969697 - nodes in this community are weakly interconnected._
- **Should `Prompt para a IA de falas: conversas que evoluem` be split into smaller, more focused modules?**
  _Cohesion score 0.082010582010582 - nodes in this community are weakly interconnected._