# Dados do jogo

Depois de mexer em qualquer coisa: `python3 tools/check_dados.py` (tem que dar 0). Ele aponta o arquivo, o id e o que está errado. O smoke também roda.

| Pasta | O que é |
|---|---|
| `npcs/<cidade>.json`, `npcs/race_*.json`, `npcs/familias.json` | a gente. O arquivo é só organização: vale o `village` de cada um |
| `world/lacos.json` | quem é ligado a quem |
| `world/relacoes.json` | como cada povo trata os outros (`docs/lore/RELACOES_ENTRE_POVOS.md`; `tools/relacoes.py` confere e desenha a grade) |
| `world/routines.json` | o que cada ofício faz a cada hora, e em que lugar |
| `world/boatos.json`, `events.json`, `guia.json`, `races.json`, `ambiente.json`, `ruas.json` | regras do mundo |
| `quests/` | missões (`docs/prompts/ia_missoes.md`); `_ativas.json` diz quais estão ligadas |
| `dialogue/` | falas (`docs/systems/NPC_DIALOGUE_SYSTEM.md`) |

Campo que começa com `_` é nota para quem escreve: o jogo não lê. Id nunca muda, porque os saves guardam o id.

## NPC

```json
{"id": "nerath_ferreira_bruna", "display_name": "Bruna", "village": "nerath", "species": "dwarf", "sex": "f", "age": 41,
 "role": "blacksmith", "role_label": "ferreira", "casa": "nerath_b07", "trabalho": "nerath_b03",
 "personality": {"courage": 0.6, "humor": 0.4, "sociability": 0.5, "honesty": 0.8, "temper": 0.5, "generosity": 0.4},
 "values": ["ofício"], "knowledge": ["metais"], "limits": ["não entrega arma ruim"], "seed_phrases": ["Metal não mente."],
 "look": {"body": "anao", "equip": {"armor": 115}, "hair": [0.2, 0.18, 0.14], "hair_style": "coque", "outfit": ""}}
```

- Raça com `body` em `races.json` (ribeirino, ferano...) usa sempre o corpo dela: de um `look` escrito para outro corpo só vale o `equip`, e o que não cabe na espécie é trocado sozinho.
- `look` também aceita, e nenhum é obrigatório: `pele`, `olhos` e `cor_roupa`, com o id de uma opção do corpo dele (`look.body`) em `data/world/especies.json`; traço sem lista usa os `tons` do mesmo arquivo. Sem eles, o jogo sorteia pelo id da pessoa: sempre igual, e quem tem `mora_com` puxa a pele da família.
- `role`: farmer, fisher, guard, merchant, innkeeper, villager, blacksmith, healer, leader ou seer. `sex`: `m`, `f` ou `null` (fada e dragão podem não ter).
- `casa` e `trabalho` são **opcionais**. Sem eles o jogo escolhe: casa vazia (ou com vaga) e a loja, forja, estalagem ou clínica com menos gente. O mesmo vale se o mapa mudar e o id não servir mais.
- `trabalho` pode ser uma construção ou um posto (barraca, portão). Lavrador, pescador e guarda sem posto não precisam dele. O tipo da loja vem do mapa.
- Opcionais: `mora_com` (id de quem já mora lá), `rumor_lines`, `rumor_fact`.

## Lugar é sempre pelo nome

Nenhum arquivo daqui guarda coordenada do mundo. Quem sabe onde fica é o mapa (`world_data/continent/world.json`, gerado por `tools/world/lugares.py`), e quem traduz é `scripts/world/WorldPlaces.gd`:

| Nome | Onde |
|---|---|
| `nerath` | centro da cidade |
| `nerath.village`, `.passeio`, `.market`, `.gate`, `.farm`, `.hall` | praça, voltas longe da praça, feira, portões, canteiros, frente da sede |
| `nerath_b07` | porta da construção |
| `tharion_barraca_2`, `tharion_portao_1` | posto |
| `mina_velha`, `ruina_19` | ponto do mapa |

Missão: `{"at": "brasa.market", "off": [40, 0], "radius": 120}` (`off` em px, opcional). Só objeto **dentro** de construção usa `x` e `y`, os da sala.

Ver as construções de uma cidade:
`python3 -c "import json; [print(b['id'], b['use'], b['cap'], b.get('shop','')) for b in json.load(open('world_data/continent/world.json'))['villages']['nerath']['buildings']]"`

## Laço

Um registro por par em `world/lacos.json`; vale para os dois lados. `kind` é o que **b é de a**.

- Com história: `{"a": "x", "b": "y", "kind": "filho", "desde": 20, "mem": ["..."], "mora": true}`. Tipos e lembranças em `dialogue/lacos.json`.
- Só o nome: `{"a": "x", "b": "y", "kind": "aprendiz"}`. A tabela `simples` diz a volta (`aprendiz` -> `mestra`; `""` = de um lado só).

## Cidade nova

1. `npcs/<cidade>.json` com `{"version": 1, "village_id": "<cidade>", "element": "fogo", "npcs": [...]}`. Pode partir de `tools/gen_npcs.py`: ponha a cidade em `VILLAGES` e rode; ele não toca em arquivo que já existe.
2. Não passe das vagas (o verificador avisa) e escreva um `leader`; sem ele o jogo inventa um.
3. Famílias e amigos: rode `tests/Gente.tscn` e depois `tools/gen_familias.py` (instruções no topo do arquivo). Ele só completa quem é novo.

Arquivo no formato antigo (`places`, `bonds`, `x`/`y` em missão): `python3 tools/migra_npcs.py`.
