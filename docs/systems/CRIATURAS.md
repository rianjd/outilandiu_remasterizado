# Criaturas e animais
Monstros do Fluxo e animais comuns saem da mesma tabela. Nenhum `if` por espécie: o jeito de cada um é dado.

## Onde está
- `data/world/criaturas.json`: números, temperamento, especial e biomas. A `_nota` do arquivo explica cada campo.
- `configs/EnemyConfig.gd`: lê a tabela (`ENEMIES`, `for_type`, `do_bioma`, `nova`).
- `scripts/world/Instinto.gd`: `reacao(bicho, pessoa)` devolve `ataca`, `foge`, `avisa` ou `ignora`. É o único lugar que decide isso.
- `scripts/world/EspecialBicho.gd`: as formas do especial (`golpe`, `fila`, `projetil`, `corrida`, `fio`, `travessia`, `cerco`, `leque`). `scenes/enemies/Perigo.gd`: o que fica no mundo e machuca (brasa, cristal, fogo-fátuo, runa) e o que é só desenho (casulo, raízes).
- `scenes/enemies/Enemy.gd`: anda na passada desenhada na folha; sombra e área que leva golpe seguem a pose.
- `scenes/world/EnemySpawner.gd`: onde, quando e quantos nascem, e a caça. Linha de bioma com `agua` só vale na beira (rio, lago ou mar: o mapa não os separa); `lugares` soma linhas perto da mina e das ruínas.
- `de_lado` (caranguejo): a folha já mostra o corpo virado; `Enemy.gd` passa pela diagonal ao sair e ao parar.
- Desenho: `tools/sprites/monstros*.py`. Folha em `images/sprites/<id>`, com `passada`, `sombra` e `eventos` no json.

## Espécie nova
Folha importada, `BakeBreath.tscn`, uma entrada em `criaturas`, linhas em `biomas`, uma linha em `data/world/drops.json` (ver `DROPS.md`). Subespécie: `base` e só o que muda.

## Caça em terra ferana
- Vale para animal comum morto pelo jogador dentro de `caca.terras`. Ferano, ou quem eles já aceitam, pode caçar.
- `PlayerLog` guarda o bicho e o lugar. `WorldMemory` guarda `cacou` com quem viu; sem testemunha ninguém sabe.
- A reação está em `relacoes.json` (gatilho `cacou`): na primeira vez o ferano que viu só comenta; se repetir, a confiança cai aos poucos. Não vira briga.

## Testes
- `tests/CriaturasRegras.tscn` (env `QUAL`: dados, nascem, golpes, especiais, animais, caca, jogador, tempo), sempre com `--saves-dir`.
- `python tests/criaturas_prova.py <pasta> <saida.gif> [tomadas]` filma o jogo real.
