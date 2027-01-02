# Portões de cidade (`data/world/portoes.json`, `scripts/world/Portao.gd`)

## O que grava
- `PlayerLog`, tipo `portao` `{village, acao}`: `pediu`, `barrado`, `entrou`, `guardou`, `saiu`, `devolveu` (quantidade = armas).
- `WorldMemory`: nada na matriz. Passar no portão é rotina, não é notícia; senão a vila comentaria toda ida à feira.
- Guardas lembram: os guardas do posto guardam no `NpcState` (`remember portao`); da segunda vez a fala muda.
- Crime dentro da cidade segue as regras que já existem.

## No save
`world_flags.portao.<vila>` = `{armas: [[chave, quantos]], mao: chave}`. A chave leva a qualidade do item.
A permissão não vai no save (vale para uma passagem). Licença: marca `world_flags.licenca_aventureiro`.

## Regras
- Dentro = polígono `cidade` ou o vão de uma entrada. Entrou andando pelo vão sem licença: armas guardadas.
- Saiu por qualquer caminho (portão, carroça, teleporte, cena) ou morreu: voltam. Em interior nada muda.
- Teleporte e save antigo que caem dentro: nada é tomado.
- Barreira: só o jogador é empurrado de volta na boca do vão. Sem guarda vivo na entrada, ou rendido em escolta, não há barreira.
- Turnos: os guardas do posto (`trabalho`) se revezam, 2 de serviço por entrada (um de cada lado) e o resto em casa.
