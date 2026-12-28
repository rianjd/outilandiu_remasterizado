# Mochila (tecla I) - branch `mochila`, aguarda OK da prévia

Pronto
- `scenes/ui/EquipmentPanel.gd` virou a Mochila (caderno como o diário): itens, ouro, personagem, atributos, 4 espaços, magia, detalhe do item apontado. É a mesma tela pela tecla I e pelo menu de pausa (botão "Mochila").
- `PauseMenu.gd`: tecla I, Esc; não abre sobre pausa, diário, mapa, loja, conversa ou morte.
- `Player.come(id)` aceita a comida escolhida (F continua comendo a melhor).
- Textos novos (proposta): `data/ui/mochila.json`; aviso "equipar" de `teclas.json` agora mostra I; toast diz "(I: mochila)".
- Variação: `EquipmentPanel.variacao(id)` devolve "" e a fileira e o detalhe já têm o lugar.

Teste: `python3 -B tools/testes.py mochila teclas smoke-missoes`.
Prévia: `xvfb-run -a godot --path . --resolution 1280x720 res://tests/MochilaRegras.tscn -- --saves-dir=<tmp> --fotos=~/.cache/outilandiu-agentes/previas/mochila` (com `flock /tmp/claude-1000/godot.lock`).

Não testado: controle (gamepad), roda do mouse à mão, espécies que não equipam (só lido no código), runas/grimório preenchidos.
No jogo, a espécie humana é "dude".
