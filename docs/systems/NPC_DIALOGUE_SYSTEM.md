# Sistema de NPC / Diálogo / Mundo Vivo (design + base implementada)

## Objetivo
Dar vida a NPCs únicos (e bosses/monstros) com:
- identidade fixa (quem o NPC é)
- rotina por hora/condição
- árvore de possibilidades de interação (seleção por contexto)
- memória/estado salvo
- “consciência do mundo”: eventos continuam enquanto o player está fora (simulação no load)

Decisão de projeto: **híbrido**. O jogo decide o que acontece (determinístico, salvo, offline). O texto é selecionado de um banco tagueado (e no futuro pode ser gerado por IA como ferramenta de autoria/tempero, nunca como fonte de verdade).

## Princípios (alinhados à lore)
- O mundo existe independentemente do jogador (`docs/lore/OUTLANDIU_Biblia_do_Mundo_Volume_I.md`).
- NPCs têm vida, rotina, objetivos e reagem ao que acontece.
- Nada de destino central: eventos emergem de regras + seed.
- **Tom natural**: falas curtas e faladas ("E aí", "Tudo certo?", "Tô sem paciência"), não narração/ambientação literária. O mundo aparece por contexto (bioma/clima/evento), não por texto descritivo genérico.

## Peças

### 1) Identidade (estática) — `scripts/npc/NpcDef.gd` (Resource)
Um `.tres` por NPC. Campos: `id`, `display_name`, `species`, `sex`, `age`, `role`, `village`, `personality` (eixos 0..1: courage/humor/sociability/honesty/temper/generosity), `values`, `bonds`, `knowledge`, `limits`, `seed_phrases`, `schedule` (blocos por hora).

### 2) Estado (dinâmico, salvo) — `scripts/npc/NpcState.gd`
Por `npc_id`: `mood`, `relation_to_player`, `health`, `alive`, `location`, `current_routine`, `flags`, `memory[]`, `last_seen_playtime`. Serializa em dict para o save.

### 3) Banco de diálogo tagueado — `data/dialogue/`
- `index.json`: índice (total, intents, tag_keys, arquivos).
- `actions.json`: catálogo de ações (interligado às falas).
- `bank_<intent>.json`: entradas por intenção.
- `bank_all.json`: tudo junto (consulta/debug).
- Gerador: `tools/gen_dialogue_bank.py` (determinístico; re-rodar regenera).

Formato de entrada:
```json
{
  "id": "greet_abcd1234",
  "intent": "greeting",
  "text": "E aí! Tudo certo?",
  "tags": {"species":"human","sex":"m","phase":"day","relation":"friend","biome":"grass","role":"farmer"},
  "weight": 2,
  "actions": ["wave", "nod"],
  "conditions": {"player_hp_below": 0.35},
  "effects": {"relation_delta": 1, "offer_quest": "generic_fetch"}
}
```

Seletor: `scripts/npc/DialogueBank.gd`.
- `pick(intent, ctx, seed)` filtra por `conditions`, pontua por match de `tags` contra `ctx`, desempata por `weight` com RNG seedado.
- `pick_many` evita repetição.
- `actions_for_entry(e)` resolve ids para definições de `actions.json`.
- Contexto (`ctx`) vem do NPC + mundo: `species,sex,role,biome,phase,weather,relation,mood,personality,event_recent,player_hp_below,threat_nearby,...`

### 4) Ações (interligadas) — `data/dialogue/actions.json`
O algoritmo pode disparar ação junto com a fala. Cada ação: `id, type, label, weight, tags, anim, effects`.
Exemplos: `scared_startle` (susto), `flee` (correr pra longe), `backoff` (recuar), `hide`, `call_guard`, `threaten`, `wave`, `whisper`, `offer_quest`, `trade_open`, `give_item`, etc.
As entradas do banco trazem `actions: [...]` escolhidas por contexto (medo+coward+ameaça -> `flee`; morte recente -> `cry/pray/sigh`; rival -> `cross_arms/threaten`; etc.). O brain pode também escolher ação direto por score.

### 5) Eventos do mundo — `scripts/world/WorldEvent.gd`
`{id,time,type,actors,place,data}`. Tipos previstos: `npc_died, monster_attack, harvest_good, harvest_bad, stranger_arrived, theft, birth, festival, npc_helped, item_given,...`

### 6) (A implementar) WorldDirector
- Mantém `EventLog` e `last_sim_playtime` (salvo).
- Tick em jogo: emite eventos reais.
- No load: simula `delta = now_playtime - last_sim_playtime` em fatias determinísticas (seed = slot+dia) → gera eventos plausíveis (limites: morte rara/causada; NPC essencial protegido).
- NPC consulta log para reagir (“enquanto você estava fora...”).

### 7) (A implementar) NpcBrain + DialogueRunner
- Brain: escolhe rotina atual (schedule + condições) e intenção de fala (score).
- DialogueRunner/UI: mostra opções, percorre árvore, aplica `effects` (relação, item, flag, quest) e dispara `actions`.

## Banco atual (gerado)
Total: **35596** linhas, 27 intents (ver `data/dialogue/index.json`), + `actions.json` (26 ações).

| intent | qtd | uso |
|---|---:|---|
| weather_talk | 7680 | clima por bioma/tempo/papel/sexo/fase/relação |
| small_talk | 6336 | conversa natural por papel/humor/fase |
| mood_line | 5760 | fala por humor (happy/sad/angry/scared/tired/neutral) |
| greeting | 4352 | saudação natural por fase/relação/papel/bioma/espécie |
| panic_flee | 1536 | reação de medo com fuga/susto (threat_nearby) |
| world_reaction | 1464 | reage a eventos “enquanto você estava fora” |
| request_item | 1024 | pede item (madeira/couro/trigo/poção) |
| farewell | 960 | despedida natural |
| ask_for_help | 800 | pedido/quest por papel |
| rumor | 672 | rumores |
| gossip | 576 | fofoca sobre outro papel da vila |
| personal | 576 | relação (amigo/íntimo/rival) |
| lore_talk | 576 | lore (Fluxo/Ruptura/Eras/espécies) |
| suspicious_sound | 512 | ouviu algo (noite/bioma) -> olhar/susto/sussurrar |
| danger_warning | 432 | perigo por bioma |
| confront | 384 | reação corajosa a ameaça (defender/encarar) |
| night_warning | 320 | avisos noturnos |
| merchant_buy/sell | 320 | comércio |
| task_complete | 240 | conclusão de tarefa |
| time_flavor | 128 | hora do dia |
| player_low_health | 120 | reage a player ferido |
| combat_bark | 126 | barks combate (ogre/wolf/bandit/skeleton) |
| boss_line | 6 | falas de boss (intro/fases/derrota) |
| react_player_* | 24 | reage a ações recentes do player |

## Tags suportadas (ctx)
`species, sex, role, biome, phase, weather, relation, mood, personality, event, about_role, wants, player_hp_below, player_recent, event_recent, threat_nearby, speaker, bark, hp_state, phase_kind`.

## Como expandir
1. Editar `tools/gen_dialogue_bank.py` (adicionar intent/tags/linhas/ações) e rodar `python3 tools/gen_dialogue_bank.py`.
2. Ou adicionar JSON manual em `data/dialogue/bank_<intent>.json` e registrar em `index.json`.
3. Adicionar/ajustar ações em `data/dialogue/actions.json`.
4. Para fala manual de um NPC único: usar `seed_phrases` no `NpcDef` ou intent específica com tag `npc_id` (convencionar).

## Integração prevista no projeto (próximos passos)
- Hook em `SaveManager`/`GameData` para salvar `npc_states`, `world_event_log`, `last_sim_playtime`.
- `World`/`DayNightCycle` alimenta ctx (hora/fase/biome/ameaça).
- `Npc.gd`/`NpcManager.gd` recebem `NpcDef`+`NpcState` e consultam `DialogueBank`.
- Primeiro piloto: Vila Brasa, 3 NPCs únicos, 1 cadeia de evento offline.

## Dados de mundo (novos)
- `data/world/races.json` — catálogo de raças/povos (20+; inclui Umbrali, Ribeirino, Vultari, Musgari, Cauri, Ferano, Pedrino, Âmbaro, Salino, Aurino, Cinzento, Ignari, Glaciani, Lunari, Verdanos, Ferrugem, Velados, Marechal, Sibilantes, Brennan + base).
- `data/world/events.json` — tipos de evento do mundo + regras de simulação offline (WorldDirector).
- `data/world/routines.json` — templates de rotina por papel (blocos hora→ação/local), com overrides por condição.
- `docs/lore/RACAS_E_POVOS.md` — lore das raças/povos (traços, cultura, ganchos).

## Estado atual do conteúdo
- Diálogo: 52252 entradas / 28 intents (`data/dialogue/index.json`)
- Ações: 153 (`data/dialogue/actions.json`)
- Raças: 25 (`data/world/races.json`)
