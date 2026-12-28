# Desempenho: picos de quadro (28/12)
Medido headless, 60 fps, jogador andando 15 s e correndo 15 s a partir da sede de brasa. Sem janela: custo de desenho e shader NÃO medido.
## Causas achadas (maior para menor) e o que mudou
1. NavService.Grid.label_step: o flood fill de áreas conectadas não checava o relógio dentro de uma área -> 25-38 ms. Agora é retomável (LABEL_STEP tiles por passo) e sem alocar array por tile. scripts/world/NavService.gd
2. EnemySpawner.serve varria TODAS as árvores do grupo "trees" (x14 tentativas) -> 19 ms. Agora ChunkStreamer.tree_near olha só os chunks em volta (mesmo resultado).
3. NpcManager._gather (lista de candidatos) 12 ms de uma vez numa vila cheia. Agora feita aos poucos, GATHER_BUDGET_MS por quadro (_gather_begin/_gather_step); _tick usa a lista anterior até a nova ficar pronta.
4. Enemy._pick_target: sem alvo, rodava todo quadro e chamava Instinto.reacao em todo NPC. Agora confere a distância antes (mesmo resultado): 1563 -> 458 ms por 30 s.
5. VillagerNpc: block_for (60% do process) a cada quadro. Agora a cada BLOCK_CHECK (0.2 s) com defasagem por NPC, como a sala já fazia.
6. Primeira fala de bicho: DialogueBank lido na hora (14 ms). Agora lido na thread de carga (_load_all).
## Números: ver relatório do agente (tests/stream_bench.gd --game).
## Tentado e retirado
- SpriteLibrary.request montando 1 folha/quadro (orçamento): -8 ms no _look_ready, mas o pico de memória do teste Mundo subiu ~600 MB (4,2 -> 4,8 GB). Retirado. Opção: orçamento com limite no cache.
## Próximos suspeitos (não mexidos)
- _look_ready: montar SpriteFrames de NPC novo, 2-9 ms na thread principal.
- ChunkStreamer._apply + World._on_chunk_loaded: 3-6 ms por chunk (árvores, luzes).
- Bando._fugindo 3 ms; Enemy/VillagerNpc steady ~1,5 ms/quadro cada; GroundShadow 50 mil chamadas.
- Desenho, shader no primeiro uso, Intel x AMD (DRI_PRIME), save grande: sem medir.
## Repetir
`godot --headless --path . res://tests/StreamBench.tscn -- --saves-dir=<pasta> --game [--hour=12|22] [--walk=15] [--run=15] [--census]`
Cuidado: Mundo e Smoke pedem >4,5 GB; use MEMO>=5500M.
