# Portas e passagens (28/12, branch `portas`, de `juntar3`)
## Pronto
- D: `"passos": {"flag": "nó"}` na missão; `QuestRules.confere_passos()` ao começar, carregar e renascer.
- A (mina): `tools/world/mina_fora.py ordena()` (`python3 mina_fora.py ordem`) corta os pedaços em faixas para
  nenhuma coluna passar à frente de onde se pisa. Desenho igual pixel a pixel. Colisão e mundo não mudaram.
  Roda uma vez sobre os pedaços originais (73 -> 132). Porta: `World._player_door_anim` usa z_index 1.
- C só da mina: `tests/mina_missao.gd _pes_descobertos` (parte `mina`).
- Fotos: `previas/porta_mina/depois.png` (na cópia; `tests/porta_prova.gd` não está no git).
## Falta (B e o resto de C)
- Medida: `SOME=1` em `tests/Colisoes.tscn` (`Regras.some`, erro "some"). 690 peças conferidas, 201 acusam
  (árvore 79, ruínas 110, muralha 4, móveis de rua 6, casa 1 = hall_casco, fonte 1). Total ~8 min.
- Vistas na prancha (`PONTOS=1 PROVA=colisoes_prancha`): defeito real no chão de ruina_26, mirante_00,
  santuario_91, sulcos da fazenda_34 e soleira do arco da muralha (wall_83). Árvore (rock_pine1) parece
  falso positivo (atrás do tronco): a medida precisa descartar isso antes de virar teste.
- Ideia não tentada: a mesma regra da mina (linha = fim da colisão na coluna; parte baixa sem colisão
  = chão) no gerador das ruínas e do tharion (`ruinas._fatias`). Mexe em regerar o mundo: medir antes.
## Atenção
- `mina_fora.py` sem argumento (exporta) já quebrava antes: `Mina.batido`, `self.gasto` None.
- `Player.test_move(ZERO)` não acusa sobreposição rasa: para "cabe aqui?" use `Regras._barra`.
- A colisão do jogador é `SpeciesConfig.footprint` (12x6, draco 17x8) acima da posição, não a do Player.tscn.
- Flag de missão antiga: save já em `combate_mina` na 2ª vida com a flag velha não se distingue.
