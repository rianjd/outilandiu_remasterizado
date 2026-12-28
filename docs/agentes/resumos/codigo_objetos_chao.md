# Objetos do chão ligados no jogo (28/12), branch `objetos_chao`
Base: `colisoes/juntar3` juntada. Os 7 pontos de `arte_objetos_chao.md` feitos.
- Caminho da peça: `ItemConfig.CHAO` e `ItemConfig.chao_do_item`. Ponto de missão: `QuestInteract._refresh`. Item caído: `ItemDrop._ready`.
- Ordem de desenho: `Drops.deita` (peça de `chao/` vale na ordem por y pela borda de cima; sem isso a tábua cobria as pernas do jogador).
- Nota lida agora chama `_refresh` (antes o `after` de nota nunca aparecia).
- Brilho: `QuestInteract._liga_brilho`/`pisca`, só peça de `chao/` por usar, a menos de 120 px, por Timer.
- `objetos_chao.py`: peças de item de `icons`, `equip` e dos ícones que ItemConfig aponta fora (144). `check_dados.chao()` acusa item sem peça.
- Testes: `tests/cova_missao.gd` (`_quarto`, `_chao`). mina 151/0, cova 91/0, smoke-missoes 108/0, smoke-corpos 303/0, mochila 23/0, smoke-mundo 94/1.
- Já falhavam na base: smoke-mundo "peças: base e pé" (cova_acampamento; rodar `tools/world/pegada.py`) e check_dados 1 (`variacoes.json: caos`).
- Visto e não mexido: pegar arma ao encostar dá erro "flushing queries" (`Player._setup_sprite` dentro de `ItemDrop._on_body_entered`).
- Capturas: `~/.cache/outilandiu-agentes/previas/objetos_chao/jogo/`.
