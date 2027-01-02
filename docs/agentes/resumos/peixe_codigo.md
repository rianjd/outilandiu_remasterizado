# "O peixe do morro" ligado no jogo (01/01, branch peixe)

## Regras gerais (valem para os outros 11 começos)
- Missão/marca com prefixo `comeco_` vale uma vida: `Rebirth.COMECO` apaga marcas (entra em `DA_PESSOA`) e missões de qualquer status.
- Quem nasceu onde: condição `"player_village": ["x"]` (agora em `QuestSystem.env_for`), em `chamada.quando`, no trigger e no tópico direto.
- Lugar `"at": "<vila>.parada"` = `Carroca.parada(vila)` (`WorldPlaces.pontos`).
- Ponto de missão com `"so_na_hora": true`: desenhado e barra o passo só enquanto o `when` passa e a missão está ativa.
- Fenômeno do lugar: `data/world/fenomenos.json` + `scripts/world/Fenomeno.gd` (janela, rampa, peças fixas, animação ao usar um ponto). Não grava nada; vale sem missão.

## Cesto (espera OK do usuário)
- Tirar: apagar a linha `"sprite"` do ponto `cesto_chega` em `data/quests/comeco_brasa.json`.
- `places.parada` off [36, 8] (ao lado da carroça, que ali fica virada para baixo). `places.rastro` x -672 -> -664 (caía em chão fechado).

## Testes
- `tests/comeco_regras.gd` (parte `comeco`). Fotos: `PROVA=comeco_prova` em `tests/_Shots.tscn`.
- Fim (01/01): comeco 60/0, chamada 48/0, smoke-missoes 114/0 (uma rodada deu 5 falhas de rendicao, a seguinte 0), marcas 36/0, carroca 56/0, continuidade 11/0; check_dialogos 0; check_dados 3 avisos conhecidos.
- Falham igual sem a mudanca: reencarnar 2, smoke-reencarnacao 1, favores 1.
- `curiosidade` da chamada de Brasa e `agua_morro` (chamada_regras ajustado).
