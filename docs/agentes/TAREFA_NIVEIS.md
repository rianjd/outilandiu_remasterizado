# NÍVEL DO MUNDO (usuário, 2026-12-28)
**Quem faz:** `codigo`. **Fila:** depois do empurrão (mexem em `Enemy.gd` e `criaturas.json`). Em 2 agentes: A (nível e luta), B (lugares, experiência e tela).

"queria algo tipo, nv de mundo, tipo monstros de mundo aberto são aleatórios, posso encontrar um cervo 1 ou um cervo 15, mesma coisa pra criaturas, porém em algumas áreas (as que o jogador não nasce) o nv fica ainda maior, podendo encontrar criaturas de nv 25 e 50. nv máximo do jogo vai ser 50 por enquanto, com evolução progressiva, cada vez mais difícil de evoluir, inclusive os primeiros níveis."

O que é dele: nível próprio e sorteado para bichos e criaturas; áreas sem nascimento mais fortes, com 25 a 50; máximo 50; cada nível mais difícil que o anterior e os primeiros já difíceis. O resto abaixo é proposta do coordenador, **aprovada em 28/12**.

Leia só: `REGRAS.md`, `resumos/combate.md` e as linhas citadas.

## A. Nível e luta
1. Todo bicho e criatura nasce com `nivel` (1 a 50), guardado no nó. Sai a conta pelo nível do jogador (`GameData.player_level` em `Enemy.vale_o_golpe` e `peso_no_jogador`): as faixas de `combate.tipos` passam a valer para luta **do mesmo nível**.
2. Diferença de nível: um fator por nível em `combate` (proposta 1,07, uns 10 níveis = o dobro), na vida do monstro e no golpe dele, para cima e para baixo. Um golpe só nunca mata o **jogador** com a vida cheia (teto por dado, 70% da vida); os outros não têm teto.
3. `combate.referencia` vai até 50. Conferir o que cresce no jogador hoje (+5 de vida por nível; o dano só vem da arma): se arma nenhuma sustenta até 50, o ataque cresce um pouco por nível, por dado.
4. Bicho de caça também tem nível (vida, golpe de quem reage, experiência). Entre bichos, moradores e guardas, o nível conta do mesmo jeito. Guarda não pode perder para bicho comum da região dele.
5. Monstro e chefe de missão: nível no dado da missão; sem ele, o do lugar.
6. Nível do jogador para em 50. Save antigo: mantém o nível (acima de 50 vira 50) e a experiência.

## B. Lugares, experiência e tela
1. Faixa por lugar, em dado, pela distância ao nascimento mais perto (`nascimentos.json`) e ao caminho entre cidades: em volta de quem nasce, 1 a 15 com peso forte nos baixos (o 15 é raro); no meio, 8 a 25; longe de todo nascimento, 25 a 50. Passagem gradual, sem linha no chão. Bando nasce com níveis próximos.
2. O modo ??? tem morte definitiva: ao redor da cidade em que se nasce, nada muito acima chega perto sem dar tempo de ver e fugir.
3. Experiência pelo nível e tipo do monstro; muito abaixo do jogador rende quase nada, acima rende mais. Curva em dado: em lutas do mesmo nível, umas 8 a 10 para o nível 2, subindo sempre, até uns 60 a 80 no fim. Hoje são só 2 ou 3 para o nível 2 (`GameData.xp_to_next`: 20 + 10 por nível). Mostrar a tabela dos 50 níveis. Conferir a experiência das missões nesse ritmo novo.
   - **Evolução** (usuário, 28/12: "devem ser difíceis mesmo, ainda vão ter outras condições no futuro"): `EVOLUTION_LEVELS` passa de 5 e 10 para 15 e 35 (aprovado), em dado, com lugar para outras condições além do nível, sem inventar nenhuma agora. Quem já evoluiu num save antigo não volta atrás.
4. Tela: "Nv 15" junto da barra de vida, com cor quando está bem acima do jogador.
5. Morador comenta região perigosa pelo que já existe (boatos); não criar sistema. Log: o nível entra no registro de morte e de vitória em `PlayerLog` e `WorldMemory`.

## Entregar
Tabela de lutas (jogador 1, 5, 15, 30 e 50 contra diferença de -10, 0, +5, +10 e +20), mapa ou tabela das faixas por cidade, curva dos 50 níveis, testes na parte `combate`, `criaturas` e Smoke por partes sem falha nova.
