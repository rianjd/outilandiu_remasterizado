# Mesa da xícara do morto, estalagem de Ravendell (branch `xicara`, 29/12)
Foto no jogo: `previas/cova/xicara_na_mesa.png` (6 estados + riscos + pires, nas duas estalagens).

## Como ficou
- Móveis em `pack_interior.py` `moveis()`: `mesinha` (mesa do pack estreitada), `cadeira_mesa` (de lado) e `cadeira_porta` (de frente), de `cadeira()`: o banco estreitado + ripas do mesmo recorte. Sempre na sala, sólidas.
- Peças em `objetos_chao.py`: `xicara_vapor` (tira de 6 quadros, 0,18 s), `xicara_vazia`, `xicara_cheia`, `xicara_pele`, `riscos_mesa`, `pires_vela`. Desenho novo (não havia xícara no pack), nos tons de linho/barro do pack.
- Ponto em cima do móvel: o 4º e 5º números do ponto (`lie`, o mesmo da cama) dizem onde a peça pousa; quem mexe fica no ponto. `Interior._add_quest_interacts` -> `QuestInteract.pousa`. O brilho sai da peça.
- Pontos novos: `xicara` (da mesinha), `riscos` (da `mesa_bar`), `vela` (sala, entre as duas primeiras camas).
- Dado da missão: `"quadros": n` anima a tira; `"moveis": {"cadeira_mesa": "cadeira_porta"}` troca o desenho do móvel enquanto o ponto aparece (`_troca_moveis`). A colisão não muda.

## Conferir
`tools/testes.py cova`. Fotos: `CovaMissao.tscn -- --saves-dir=X --foto=<pasta> --mesa` (com janela ou xvfb-run).

## Cuidado
- `room_inn_cottage`: a mesinha encosta no balcão e sobra um corredor de um tile (x 184) até a lareira. Mudar 6 px para baixo fecha a passagem; `confere` só avisa ponto inalcançável, não caminho mais longo.
- Missão já terminada num save guarda o ponto antigo: a xícara aparece na mesa com o desenho `caneca`.
