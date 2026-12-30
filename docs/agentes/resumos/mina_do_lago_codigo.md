# Mina do lago no jogo (branch `capital`): LIGADA em `_ativas.json`
`mina-lago` 85 OK, `mina` 161, `amanda` 292, `marcas` 29, `carroca` 34, smoke-missoes 114, smoke-npcs 80, smoke-mundo 95; 0 falhas.
Fotos: `previas/mina_lago/no_jogo.png` (refazer: `tests/mina_lago_prova.gd`, `PROVA=mina_lago_prova` + `_Shots.tscn` sob `xvfb-run`).

## Como ficou
- Minas por dado: `data/world/minas.json` (arte de fora, prefixo do interior, marcas, mancha). `MineSite`, `MineInterior`, `MineLaje` e `World` leem dali; `Player.canaliza` escolhe a porta/laje mais perto.
- Mapa: `minas_depois` em `tools/world/continent.json`; `gen_continent.py` põe córrego, limpeza e colisão SOBRE o mundo pronto (o resto sai byte a byte igual; ~7 min).
- Córrego é água rasa (molha e atrasa, não barra), como todo riacho do mapa.
- Visitantes vestidos por `look.pecas`/`equip`; Baltar, Teodoro e Isaura ganharam `fica` (sem isso sumiam ao acabar a missão).
- Volta grande: ponto `volta`, 2 sapos do brejo e o jarro de prata do velho rei (`jarro_rei_lago`, fato `lago_rei_bebeu`), texto provisório.
- Rainha e Teodoro saíram de trás das torres: [0, -300] e [15, -200].

## Falta
- `historia`: revisar o texto do jarro e a reação de alguém a ele (nenhum NPC comenta ainda).
- Sem ponto `mina_lago` no guia/mapa (`points` de world.json), de propósito: não estava na tarefa.
- Não visto na tela: laje fechando, porta descendo, praça, mancha no lago de perto, retratos.
- Os 12 começos, a carroça das 18h e os favores (fora desta tarefa).
