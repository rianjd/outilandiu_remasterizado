# Portões de Tharion (branch portao, sem commit)
Pronto: `scripts/world/Portao.gd` (tudo), `data/world/portoes.json` (entradas, turnos, falas provisórias),
`docs/systems/PORTOES.md`. Ganchos: `NpcManager._block_now` e `block_for` (turno), `World._setup`, `PlayerLog.describe`.
Teste: `python3 -B tools/testes.py portao` (`tests/portao.gd`). Foto: `PROVA=portao_prova` em `_Shots.tscn`
-> `previas/portao/portao_sul.png`.
Decisões: 3 entradas externas (o portão do rei é interno e segue como estava); 3 guardas por posto fazem
3 turnos (6, 14, 22), 2 de serviço e 1 de folga; permissão vale uma passagem; nada na matriz.
Outra cidade murada: só acrescentar em `vilas` (porta e polígono em tiles do centro, posto dos guardas).
Aberto: falas para `historia`; foto só do portão sul.
Não precisa ler: gerador do mundo, DialogueBox.
Testes (01/01): portao 46, portoes 38, capital 60, mina-lago 86, comeco 60, carroca 56, continuidade 11,
smoke-missoes 114, smoke-npcs 78, smoke-mundo 95, mochila 23, todos 0 falhas; itens 65/2 (herança, antigas).
