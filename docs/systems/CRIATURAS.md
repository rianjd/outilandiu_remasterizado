# Criaturas e animais
Monstros do Fluxo e animais comuns saem da mesma tabela. Nenhum `if` por espécie: o jeito de cada um é dado.

## Onde está
- `data/world/criaturas.json`: números, temperamento, especial e biomas. A `_nota` do arquivo explica cada campo.
- `configs/EnemyConfig.gd`: lê a tabela (`ENEMIES`, `for_type`, `do_bioma`, `nova`).
- `scripts/world/Instinto.gd`: `reacao(bicho, outro)` devolve `ataca`, `foge`, `avisa` ou `ignora`, para gente e para bicho. É o único lugar que decide isso.
- `scripts/world/Bando.gd`: todo `animal` tem um, mesmo sozinho. Decide pastar, juntar, fugir, caçar e comer.
- `scripts/world/EspecialBicho.gd`: as formas do especial (`golpe`, `fila`, `projetil`, `corrida`, `fio`, `travessia`, `cerco`, `leque`). `scenes/enemies/Perigo.gd`: o que fica no mundo e machuca (brasa, cristal, fogo-fátuo, runa) e o que é só desenho (casulo, raízes).
- `scenes/enemies/Enemy.gd`: anda na passada desenhada na folha; sombra e área que leva golpe seguem a pose.
- `scenes/world/EnemySpawner.gd`: onde, quando e quantos nascem, e a caça. Linha de bioma com `agua` só vale na beira (rio, lago ou mar: o mapa não os separa); `lugares` soma linhas perto da mina e das ruínas.
- `de_lado` (caranguejo): a folha já mostra o corpo virado; `Enemy.gd` passa pela diagonal ao sair e ao parar.
- Desenho: `tools/sprites/monstros*.py`. Folha em `images/sprites/<id>`, com `passada`, `sombra` e `eventos` no json.

## Jeitos por dado
- `cura`: sem apanhar por um tempo, a vida volta (troll). `some`: brigando, some e volta; sumido não bate nem apanha. `luz`: foge de tocha, lampião, janela e fogueira (`NightLights.fonte`); com `dia`, desaparece ao amanhecer sem item nem XP (espectro).
- Nenhum grava nada em `PlayerLog`/`WorldMemory`: matar registra como qualquer criatura.

## Espécie nova
Folha importada, `BakeBreath.tscn`, uma entrada em `criaturas`, linhas em `biomas`, uma linha em `data/world/drops.json` (ver `DROPS.md`). Subespécie: `base` e só o que muda.

## Vida e dano contra o jogador
Tabela única em `criaturas.json`, `combate`: `vida` e `dano` (fatores gerais), `tipos` (bando, comum, pesado, chefe: golpes para matar e golpes para matar o jogador) e `referencia` (ataque e vida do jogador nos níveis 1, 5, 10). A criatura diz o `luta` dela e, se quiser, os fatores `vida` e `dano`. Sem `luta` (bicho de caça), nada muda. O `max_health` e o `attack_damage` da criatura continuam valendo entre bichos, guardas e moradores; contra o jogador o golpe é convertido (`Enemy.vale_o_golpe`, `Enemy.peso_no_jogador`), crescendo com o nível dele. Arma melhor que a da referência continua ajudando. Teste: `python3 tools/testes.py combate`.

## Bandos, fuga e caça
- Pastam em volta do guia, cada um com o seu canto (`Bando.folga`: o corpo de cada um aparece), e de tempo em tempo mudam de lugar juntos. O guia morreu: outro assume.
- `teme` diz de quem foge e a que distância; vale menos se está de cabeça baixa, mais se é o vigia (`medo`). Um vê, todos correm: `foge` tem o jeito (junta, sobe, espalha, ziguezague).
- Bicho calmo não tranca o caminho de ninguém (`nav_agent.solid`): quem anda passa, e ele dá licença. Quem esbarra em algo que a grade de caminhos não vê dá a volta (`Bando._contorna`).
- Predador (`caca`) tem fome, espreita, corre `folego` s e come. `cacada` limita quantas presas por tempo de jogo. Presa abatida por bicho não solta item, a não ser que o predador largue a carcaça.
- `limites`: quantos vivos por perto e quantos bandos. O bando nasce e some inteiro, só em terra do bioma, fora de vila e de estrada.
- Velocidade: a da passada da folha, vezes o `vigor` do indivíduo. Cabra e veado só avançam nos quadros do salto (`ritmo`).
- Depois de `await`, e a cada quadro, confira `is_instance_valid` em presa, comida e perigo: qualquer um some no meio.

## Fazendas
- `tools/world/pastos.py` grava `data/world/fazendas.json`: um pasto por bicho ao lado da roça de cada vila, com dono. Rodar de novo se o mapa mudar.
- Ficam no pasto de dia e junto da cerca à noite. O que falta fica em `GameData.fazendas`; volta um a cada `RENOVA` dias.
- Matar bicho de fazenda com testemunha é roubo; sem testemunha, crime não visto. Lobo que mata vira `perdeu_bicho` em `WorldMemory`, que só o dono sabe e comenta.

## Caça em terra ferana
- Vale para animal comum morto pelo jogador dentro de `caca.terras`. Ferano, ou quem eles já aceitam, pode caçar.
- `PlayerLog` guarda o bicho e o lugar. `WorldMemory` guarda `cacou` com quem viu; sem testemunha ninguém sabe.
- A reação está em `relacoes.json` (gatilho `cacou`): na primeira vez o ferano que viu só comenta; se repetir, a confiança cai aos poucos. Não vira briga.

## Testes
- `tests/CriaturasRegras.tscn` (env `QUAL`: dados, nascem, golpes, especiais, somem, animais, bandos, medos, fugas, cacadas, fazendas, caca, jogador, tempo), sempre com `--saves-dir`.
- `python tests/criaturas_prova.py <pasta> <saida.gif> [tomadas]` filma o jogo real (bandos: `rebanho,cabras,galinhas,margem,matilha`).
