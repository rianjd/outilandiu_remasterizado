# Dialogue / Actions Data

- `bank_all.json` — todas as entradas (fonte de consulta/debug)
- `bank_<intent>.json` — entradas por intenção (usado pelo jogo)
- `topics.json` — opções da conversa, condições, efeitos e continuações
- `facts.json` — fatos descobertos pelo jogador
- `index.json` — índice (total, intents, tag_keys, arquivos)
- `actions.json` — catálogo de ações (gesto/emote/move/social/combat/trade/quest/work/magic/world/stealth)

Gerador: `python3 tools/gen_dialogue_bank.py` (determinístico; reescreve bancos).

## Convenções
- `text`: fala natural/curta (sem “Olá, tudo bem?” genérico, sem ambientação literária).
- `tags`: contexto usado pelo seletor (score). Ver `tag_keys` no índice.
- `conditions`: filtro duro (ex.: `player_hp_below`, `event_recent`, `threat_nearby`).
- `actions[]`: ids de `actions.json` disparados junto com a fala.
- `effects`: efeito declarativo (relação, quest, item, flag, evento).
- `next`: continuações específicas escritas dentro da fala, com opções próprias.
- `conditions`: também aceita contexto de rotina (`activity`, `location`), vínculos, valores, conhecimento, origem e memória do jogador.

## Intenções (núcleo)
`greeting, farewell, small_talk, mood_line, weather_talk, time_flavor, ask_for_help, request_item, task_complete, rumor, gossip, lore_talk, danger_warning, night_warning, suspicious_sound, world_reaction, panic_flee, confront, player_low_health, personal, species_flavor, merchant_buy, merchant_sell, react_player_*, combat_bark, boss_line`.

## Interligação
O `NpcBrain` (a implementar) escolhe intenção pelo contexto → `DialogueBank.pick(intent, ctx, seed)` escolhe a linha por score+peso+seed → executa `actions[]` → aplica `effects`.
