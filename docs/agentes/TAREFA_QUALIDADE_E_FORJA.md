# QUALIDADE DOS ITENS, TROCA E FORJA (usuário, 2026-12-28)
**Fila:** depois do nível do mundo. Primeiro só o desenho do sistema em uma página, com PARADA para o OK dele; código depois, em agentes curtos.

"os itens também vão ter raridades, mas não tipo raro, lendário, mas sim tipo: chifre comum, chifre refinado, chifre do fluxo, chifre perfeito, com variações específicas de cada item, pois o sistema de troca e crafting com o ferreiro vai ser uma das partes mais complexas do grinding, é basicamente um jogo de grinding."

## O que é dele
- O jogo é de **grinding**: caçar, juntar, trocar e forjar é o centro.
- Qualidade tem nome de matéria, nunca "raro", "épico" ou "lendário". Exemplo dele: chifre comum, refinado, do fluxo, perfeito.
- As variações são **próprias de cada item**: couro, chifre, minério e madeira não usam a mesma lista de palavras.
- Troca e forja com o ferreiro serão das partes mais complexas.

**Nomes mudaram em 28/12:** a magia é o **Éter**; o **Caos** é a arte das trevas, que está dentro dele e corrompe o animal despreparado (`TAREFA_ETER.md`). "Do Fluxo" abaixo vira "do Éter". Criatura corrompida solta a variação do Caos (forte, com um preço para quem usa): mostrar na página de desenho.

## Proposta do coordenador: APROVADA pelo usuário em 28/12
1. Item na mochila = tipo + variação. A lista de variações, o nome, o valor e o que ela serve ficam no dado do item, não numa escala global. Item sem lista continua como hoje.
2. O que cai depende do nível e do tipo do bicho (`TAREFA_NIVEIS.md`): variação melhor pede bicho mais forte; a do Fluxo só vem de criatura do Fluxo.
3. Variação não é só "mais forte": muda o que dá para fazer com ela. A do Fluxo tem algo que ninguém explica.
4. Parte se consegue caçando, parte trabalhando a peça no ferreiro (várias comuns e trabalho viram uma refinada). A perfeita não se fabrica, só se acha.
5. O ferreiro é gente: o que ele sabe fazer, aceita e cobra depende da cidade, do povo e da relação com o jogador. Cada forja conhece coisas diferentes, o que dá motivo para viajar. Troca também vale com moradores e viajantes.
6. Sem lista pronta de receitas: descobre-se conversando, tentando e vendo, como o resto do jogo.

## Base que já existe
`data/world/drops.json`, `Drops.gd`, `configs/ItemConfig.gd` (número por item, nunca reaproveitar), `configs/ShopConfig.gd` (`docs/systems/DROPS.md`); as cidades já têm forja e ferreiro. Conferir antes: mochila e save guardam só número e quantidade? Se sim, a variação entra sem quebrar save antigo (sem variação = a comum).
Antes de código: o que grava em `PlayerLog` e `WorldMemory` e como o ferreiro e os outros reagem.
