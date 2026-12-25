# DRACO: rework para combinar com os outros povos (só prévia; nada no jogo antes do OK)
Usuário (23/12): "add um rework no draco para proximo da fila, esta meio fora da estetica dos outros".

## O que comparar
O draco atual veio direto de uma imagem de referência (`tools/sprites/draco_ref.py`, `assets_src/draco_ref`), por outro caminho que o dos 24 povos (`chibi.py`). Primeiro ponha os 3 estágios ao lado de cauri, ferano, salino e vultari, em 1x e ampliado, e MEÇA a diferença: altura e largura, tamanho da cabeça em relação ao corpo, tons por material, contraste, pixels soltos, espessura das pontas, claridade média. O que as medidas e o olho apontarem é o que o rework conserta. Suspeitas de partida, a confirmar: escuro demais, pontas finas demais, detalhe miúdo que vira ruído, rosto que some, proporção diferente.

## O que fazer
- Mesma família visual dos povos aprovados: molde e esqueleto dos humanoides, cabeça e olhos legíveis a ~30 px, 3 a 4 tons por material em áreas limpas, sem contorno escuro, luz de cima à esquerda, paleta do pack.
- Continua inconfundível como draco: herdeiro de elfo escuro com dragão. Escamas em placa, chifres, pupila vertical, asas, cauda, veios da cor do elemento. Sinistro e imponente, não fofo. O usuário já elogiou isto e tem de sobreviver: "olha o draco, mesmo com roupa parece uma espécie e não um humano colorido".
- 3 estágios (draco, desperto, pleno) que cresçam em silhueta e poder. Os 4 estilos aprovados de chifre e asa (Curvo, Carneiro, Lança, Coroa) redesenhados no corpo novo. 5 tons da própria cor e a cor do elemento.
- Macho e fêmea, 8 direções, e TODAS as ações que o draco tem hoje (parado, andar, correr, golpe, sopro, magia, dano, morte, nadar, voar se houver), com 6 quadros no golpe e 8 na corrida. Animação de referência: a humana aprovada.
- Mesma área de colisão e altura do efeito de sopro, ou ajuste por dado. Por dado, sem `if` por espécie. Save antigo abre igual.
- Skill codixel vale aqui.

## Entregar, em duas etapas
1. `draco_1.png`: antes e depois do estágio 1 parado (frente, lado, costas), ao lado de 3 povos. Olhe como crítico e refaça o que destoar. PARE para o usuário aprovar o rumo.
2. Depois do OK: os 3 estágios, estilos, tons, m/f, folha das ações e GIF de andar, golpe e sopro. PARE de novo antes de gravar.
