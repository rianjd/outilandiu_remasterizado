# Continuidade dos moradores

Regra do usuário: ninguém surge nem some na tela; quem saiu da vista continua a vida dele.

## Onde está (`scripts/npc/Paradeiro.gd`)
- Quando o corpo sai do mundo (longe, entrou numa casa, saiu de uma sala) fica anotado onde estava, para onde ia e a hora de jogo.
- `onde(d)`: parte do último lugar visto (ou do lugar do bloco anterior, se não há registro ou passou mais de um bloco) e anda o caminho real, na velocidade do NPC, pelo tempo que passou. Visto parado no mesmo bloco: está no mesmo lugar.
- Os mais recentes vão no save (`world_flags.paradeiro`, limite em `data/world/paradeiro.json`). O mundo continua parado com o jogo fechado.
- `"ja_la": true` no bloco de agenda de missão: quem o jogador não viu desde antes do bloco já está no lugar, sem caminhada (preso no laço). Quem está à vista continua andando.
- Morto, caído, preso, viajando: continuam mandando a agenda e o estado, como antes.

## Aparecer e sumir (`NpcManager`)
- Tela à vista: se o lugar calculado aparece, o NPC nasce no próprio caminho, antes de entrar na tela; senão sai pela porta de onde veio (abrindo), ou entra andando de fora, ou espera.
- Tela nova (entrar no mundo, sair de construção, dormir, salto do jogador no escuro como a carroça): `monta_cena()` põe cada um no lugar antes de clarear. Teleporte à vista (menu F1) não monta: eles chegam andando.
- `recolhe(id)`: tira alguém da rua; à vista, ele sai andando e só some fora dela.
- Interior: quem a rotina manda para dentro só está lá depois de chegar; entra pela porta.
- Bichos de pasto também não nascem à vista (`EnemySpawner._fazendas`): o rebanho nasce inteiro fora da tela; numa tela nova (`monta_cena`) o pasto já vem cheio.

## Nada novo em `PlayerLog`/`WorldMemory`
Não é ação do jogador: não há o que gravar nem a comentar.

## Prova
`python3 tools/testes.py continuidade` (mede a cada quadro em Brasa). `--medir` faz só a caminhada e o quadro em Tharion.

## Falta
O motorista da carroça ainda some na tela ao embarcar (`Carroca._some`); morto por acontecimento à vista fica parado até sair da tela.
