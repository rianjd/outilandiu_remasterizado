# Mina do lago por dentro (arte) e dois ajustes

Lugar e pessoas **aprovados pelo usuário em 30/12**, com dois ajustes (fazer primeiro, sem nova prévia grande):
1. Os sacos amarrados (carroça e chão) parecem peças de xadrez: sacos comuns, cheios e tombados, com o selo pintado no pano.
2. A rainha não parece doente: pele mais pálida, olheira, cabelo mais opaco. Sem virar monstro.

## Interior
Base: a mina de Brasa por dentro (`mina_interior.*`, `mina_pecas`, `mina_laje`, `mina_fio`, `MineInterior.gd`, `MineLaje.gd`, e a
ferramenta em `tools/` que a gera). É a régua de qualidade, mas **a planta e a cara têm de ser outras**: esta foi obra do castelo.
- Entrada de cantaria, com arcos e a torre do paço; depois a pedra bruta, onde a obra parou. Canal de água cortado no chão, que
  acompanha a galeria e é o córrego que sai do morro; represa velha de pedra; ponte sobre o canal; trilhos que descem até a laje.
- Depósito em uso: caixotes e sacos com o selo, balança, pás, a mesa com o livro-caixa, colchões de quem raspa o pó.
- Pó cinza assentado perto da laje rachada, de onde sai a luz azul. Um canto antigo com ossos e a marca do velho rei (fecharam a mina depois dele).
- Lugares que os dados usam (mesmos nomes): `caixas`, `curva`, `ponte`, `descida`, `canto_no`, `galeria`, `corredor`, mais totem, tocha e
  porta. Confira todos os `spot` com `building: mina_lago` em `data/quests/mina_do_lago.json`; chão andável, colisão e luzes
  no mesmo formato da mina de Brasa. Caminho principal largo para lutar (goblin chefe), e um desvio opcional com recompensa.
- Arquivos novos (`mina_lago_*`); nada da mina de Brasa muda.

Regras: composição com texturas e peças do projeto, top-down 3/4, sem contorno, paleta do pack.
Prévia única: `previas/mina_lago/dentro.png` (planta inteira iluminada como no jogo, com pessoa para escala, e um recorte 3x da laje).
Resumo em `docs/agentes/resumos/mina_do_lago_arte.md` (o que `codigo` precisa).
