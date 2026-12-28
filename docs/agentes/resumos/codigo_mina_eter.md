# Éter na mina de Brasa ligado no jogo (28/12)
Pronto (mina 151/0, smoke-missoes 108/0, smoke-conversa 37/0, smoke-mundo 95/0, memoria cod 0, check_dados 0):
- Interação com `"eter": "<alvo>"` no JSON -> `Player.canaliza` (scenes/effects/EterMao.gd); o nó do grupo `eter_<alvo>` tem `eter_ponto()` e `eter_fecha()`.
- Laje, fio e morcego: scenes/interior/MineLaje.gd; dados em images/interior/mina_laje.json (`fechada`, `morcego`; gerador tools/world/mina_laje.py).
- Porta descendo: scenes/world/MineSite.gd `eter_fecha` (diferença entre pecas_aberta e pecas_selada).
- PlayerLog: `canalizou` {ref, quest, place} e `viu_cena` (tag `viu:mina_morcego`). Flag `mina_laje_fechada` é reward de `mina_provada`.
- Fotos: `PRANCHA=<pasta/> PROVA=mina_eter_prova [ESPECIE=anao]` em tests/_Shots.tscn (xvfb-run); saída em previas/mina_eter/jogo/.
Atenção:
- `QuestSystem.apply` ignora `world_flag` de interação que encerra a missão (só money/give/xp/learn passam). Por isso a flag da laje está no reward.
  O `mina_portao_aberto: false` do `selar_portao` cai nisso (sem efeito visível: a mina selada já barra a porta).
- Falta: reação de NPC a ter canalizado (não há texto); `mina_encontrada` não tem mancha no mapa (objetivos opcionais escondidos, jogador já está lá).
