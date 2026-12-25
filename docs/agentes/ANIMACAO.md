# Animação: o que faz a nossa ser boa
Substitui a skill codixel em personagem, criatura e animação (usuário, 25/12): não invoque a skill nem leia o SKILL.md dela. Só em fogo, fumaça, água e magia, se a prévia não convencer, o coordenador pode liberar.
**Testado:** a aranha do lote 2 foi feita assim e aprovada (25/12). Referência: `previas/monstros/lote2/comparacao.png`.
A qualidade vem do gerador do projeto, das referências aprovadas e da conferência no fim desta página.

## Ferramentas (`tools/sprites/`)
| Para | Use |
|---|---|
| Criatura e animal | receita em `monstros.py`, motor `monstros_motor.py`; ações, tempo, sombra e acerto em `monstros_anim.py`; efeitos do especial em `monstros_fx.py` |
| Prévia de criatura | `monstros_prancha.py` (parada) e `monstros_gif.py` (em cena, com sombra e poeira do jogo) |
| Povos e goblins | `chibi.py`; estilos em `estilos.py`; ação nova sem tocar nas outras: `linha_nova.py` |
| Item na mão | `hand_anchors.py`, `hold_arm.py`, `same_hand.py` |
| Medir | `anim_check.py [--detalhe] [filtro]` |

Depois de gravar folha de povo: `--import`, `res://tools/sprites/BakeBreath.tscn`, `--import`. O corpo do anão nunca é gerado de novo.

## Antes de desenhar
1. **Referência primeiro.** Criatura: o bicho de verdade (como apoia, em que ordem pisa, onde dobra) e a do lote 1 mais parecida. Povo: o humano aprovado. Ogro anima como humano.
2. **Escala em números:** px por segundo do jogo, altura em px, quadros por ciclo. O pé no chão recua na velocidade em que o corpo anda.
3. **Uma frase por ação:** o que o corpo faz, com que peso, e o que o jogador tem de entender.

## Corpo
- **Uma coisa só:** membro nasce de dentro do tronco. Nada de bola na articulação, peça solta ou emenda à vista (reprovado na cabra, na vaca e no veado).
- Silhueta que se reconhece em 1x, sem nome, no chão do bioma dela. As versões comum e do Fluxo se distinguem em 1x.
- Sem contorno, 3 ou 4 tons chapados por material, luz em cima e à esquerda em todas as peças. Sombra puxa para o frio, luz para o quente. Nada de degradê, granulado solto ou branco puro grande.
- A magia muda o corpo do bicho; não é enfeite colado.

## Movimento
- **Golpe em três tempos:** preparo que segura e se lê, acerto seco num quadro só, recuperação pesada. O dano sai no quadro do acerto.
- **Especial é outro golpe**, com pose e preparo próprios, tipo golpe crítico. Nunca o ataque comum com brilho.
- **Peso:** recolhe antes de pular, estica no ar, achata ao cair e demora a voltar. Pulo redondo e sem impacto foi reprovado no sapo. Bicho pesado levanta poeira no passo, na freada, no golpe no chão e na queda.
- **Correr não é andar acelerado:** outra ordem de pés, tronco inclinado, momento no ar.
- **Curvas:** nada anda em velocidade constante nem para de estalo. Cauda, orelha, asa e pano atrasam em relação ao corpo. Pare com freada.
- **Queda com gravidade:** devagar no começo, rápida no fim, um quique no máximo. Cada bicho morre do seu jeito.
- **Parado respira.** O ciclo fecha: o último quadro emenda no primeiro.
- **Sombra** sai do corpo: estica na corrida, afasta e clareia no pulo, abre na queda. Nunca desenhada na folha.
- **Fumaça é nuvem:** mesclada, some encolhendo, não só clareando. Efeitos do jogo em `data/world/efeitos.json`: use os prontos.

## Conferir antes de entregar
Olhe você mesmo, com Read. GIF só mostra o primeiro quadro: confira na folha numerada de quadros.
1. **1x e ampliado**, no chão do bioma, ao lado do humano e de uma criatura aprovada. Ficou abaixo dela? Refaça.
2. **As 8 direções**, quadro a quadro: membro que some, pé que patina, cabeça que descola, olho que some, arte cortada na célula, quadro vazio ou repetido.
3. **Emenda:** último quadro ao lado do primeiro.
4. **Medidor:** `anim_check.py` no que mudou. Explique todo aviso que sobrar.
5. **Crítica severa por escrito:** os três piores defeitos que você vê. Conserte e olhe de novo até não achar o próximo. Defeito que você já sabe não chega ao usuário sem estar dito.
6. Consertando uma coisa, compare com a versão anterior para não perder o que estava bom. "Demais" ou "de menos" muda pela metade, não para o outro extremo.

**Entrega:** uma imagem ou GIF por vez, com nome claro, e PARE para o OK.
