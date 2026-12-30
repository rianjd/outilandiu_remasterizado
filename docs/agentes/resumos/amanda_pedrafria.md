# Amanda em Pedrafria: confiança por favores (30/12, branch `pedrafria`)

## Pronto (tudo em `data/quests/casa_amanda.json` e `data/world/events.json`)
- Nó `confianca` entre oferta/recusa e `infiltrar`. Dois de cinco favores: Feld (8 madeira), Gel (3 peixes), Cindra
  (sacudir cobertor), Kira (ficar de companhia), Helena (troll). Cada um dá um pedaço; o segundo conta da Casa Morna
  (`casa_morna_dita`, `abriu_<quem>`, `goto infiltrar` com 1 sinal, então uma noite na esteira já abre o alçapão).
- Perguntar direto fecha a cara; porta sem convite cala a sala (`casa_calada`); Teo/turnos/chaminé valem já em `confianca`.
- Dentro: recepção de Orla por quem falou, 3 falas por visita (Nive, Sárvio, Orla, Teo), Sárvio mais perto de Orla.
- Chegada às 19h (Kira e Nive) e saída às 6h (Cindra e Sárvio) na porta, na rua.
- Depois: fala própria de quem confiou em `fim_solto` (traído) e `fim_preso`.
- `amanda_infiltra` agora é marcada no `on_enter` de `infiltrar`. Save em `infiltrar`/`descer` segue (parte `antigo` do teste).
- Teste: `tests/amanda_missao.gd`, partes `confianca` e `antigo` novas (se "Carroca not declared", rodar `--import` antes); `_ate_porao` faz dois favores de verdade.

## Falta código (o dado já está no formato)
1. **Conversas na sala não tocam**: `QuestSystem._run_convo` procura o corpo só em `npcs.npcs`; dentro de casa ele está
   em `world.interior._people[id]`. Com isso tocam `casa_nomes`, `casa_nomes_depois`, `casa_olho`, `casa_batida`,
   `casa_mingau` (formato de sempre: `actor`, `with`, `nodes`, `when`, `lines`). É o "NPCs parados".
2. Orla rondando entre fogo e porta: sala só tem um ponto fixo; pede algo como `"ronda": ["fogo","porta"]` no `sala`.
3. Morador (Kira, Feld) dormir dentro da Casa Morna: `sala` só vale para visitante.

## Falta arte
Cesto de cobertor e o nome no gelo (hoje são pontos sem peça, em pedrafria off [-220,90] e [60,62]).

## Não visto na tela
Posições novas e balões: só por teste.
