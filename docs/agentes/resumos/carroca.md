# Carroça das 18h (branch `carroca`)

Pronto: `docs/systems/CARROCA.md`; teste `carroca` (tests/carroca.gd). Favor concluído só vale na vila de quem
pediu (`boatos.json` "quest_done:favor"). Mira e Sera ficam a até 420 px das 7h às 10h e das 13h às 16h: o dado
do favor_frasco não mudou.

Falta / para outros:
- **História:** reescrever `data/world/carroca.json` "falas" (provisórias) e os rótulos dos tópicos
  (`Carroca.topicos`); os ganchos dos 12 começos ainda não existem.
- **Arte:** carroça animada (andando), com cavalo e carroceiro; trocar `peca.andando`. Hoje desliza a peça
  `carroca` de 81x49 (tem moitas nas rodas, parece parada).
- Nada visto na tela (desenho, fade, menu de conversa, F1).
- Não há sede no jogo: só a fome anda na viagem.
- Trecho entre duas ruas dentro de uma vila do caminho usa o NavService; fora da grade, salta.

Arquivo novo com class_name: rodar `--headless --path . --import` antes.
