# Carroça de boi ligada no jogo (branch `carroca_boi`, 30/12)

Pronto:
- Arte: passo a 65 px/s (`anda4` com duty 0.55), boi mais à frente ao subir (`BOI_CIMA`), carroceiro mais baixo de
  costas, célula 144x120. Gerador `tools/sprites/carroca_boi.py`.
- `scenes/world/Carroca.gd`: sombra/folha/carroceiro/`frente_`, direção pelo rumo, caixa sólida, espera se o jogador
  está na frente, morador sentado com balão próprio, parada acertada ao chão (`lugar`, `ajuste_px`).
- De carroceiro, só fala da viagem (`DialogueFlow`: abre/opcoes/menu); tecla de interagir na carroça abre `TelaCarroca`
  (parada ou na estrada).
- `NpcManager.tira_de_cena`: o morador que partiu voltava da lista de candidatos (duplicado).

Conferir: `python3 -B tools/testes.py carroca favores marcas smoke-mundo smoke-npcs`; fotos:
`PROVA=carroca_prova PRANCHA=<pasta>/ xvfb-run -a godot --rendering-driver opengl3 --path . res://tests/_Shots.tscn -- --saves-dir=<tmp>`.

Não visto: noite, teclado/mouse na telinha, capital com as 12 vilas na tela, andar real do boi em movimento (só quadros).
NPCs não desviam da carroça (só o jogador esbarra). Não precisa ler: `monstros_motor.py`.
