# MORTES DE TODOS, QUEDA DA ÁRVORE, OGRO RARO E LOBO NOVO (usuário, 2026-12-25)
**Quem faz:** um agente só, `arte` (Opus), na cópia `animacoes`: prévia, folhas e ligação no jogo. Coordenador: revisa cada prévia antes do usuário.

"Animações de morte para todos os seres do jogo e para a queda de árvore. Os monstros já estão morrendo de forma única, os novos, mas os NPCs ainda não. A árvore parece um PNG caindo, destoa do tronco que fica. O ogro vai virar mob raro, lobo vira animal de bando, os dois recebem rework visual no estilo do projeto."

Leia antes: `REGRAS.md`, `ANIMACAO.md`, `docs/ARTE.md`, `docs/PERSONAGENS_PASSOS.md`, `docs/ROUPAS_PASSOS.md`, `docs/REVISAO_ANIMACOES.md`, `docs/systems/CRIATURAS.md`, `TAREFA_ANIMAIS.md` (o lobo e os bandos).

## Como está (conferido em 25/12)
- **Morador morto não cai:** `VillagerNpc._fall` toca `idle` e apaga o corpo em 0,8 s. Nem usa a `death` que a folha tem. Vale igual para quem só desmaia (monstro bateu) e volta no outro dia.
- **Folhas de gente:** todos os povos, e fada, draco, mago, anão e humano, têm uma `death` só, sem direção. As criaturas do lote 1 e 2 têm 8.
- **Jogador:** toca a `death` única. No modo ???, em que a morte é definitiva, é o momento mais importante do jogo.
- **Ogro, lobo, minotauro, goblins, esqueletos:** também uma `death` só. Ogro e lobo têm 4 direções; o lobo nem tem correr nem apanhar.
- **Árvore (`ChoppableTree._fall`):** o desenho inteiro, com raiz e tudo, gira 90 graus e some; o toco é outra peça, do pack, que aparece embaixo. São 101 variantes, todas com toco.
- **Ogro** nasce em 10 dos 12 biomas com peso 1 ou 2. **Lobo** é monstro comum, sem bando.

## 1. Morte de gente
- **Um corpo que cede**, não um desenho girado: joelho, tronco, braço que tenta segurar, cabeça por último, e o assentar depois da batida. Em 8 direções (espelhar onde o corpo permite). No último quadro tem de parecer morto em 1x.
- **Cada povo do seu jeito**, tirado do corpo e da lore dele, sem explicar nada. Proposta a mostrar em tabela antes de fazer todos. Exemplos de caminho, não ordem: Pedrino desaba e racha; Glaciani trinca; Ignari apaga por dentro; Velado murcha no pano; Fada perde o voo e cai; Draco cai pesado, com asa e cauda; Ferrugem trava e tomba. O humano é a morte de base, e povos de corpo parecido podem partir dela com peso e tempo próprios.
- **Digno e sem sangue exagerado.** Nada cômico.
- Roupa, cabelo, chapéu, asa, cauda, arma e tocha na mão acompanham em todos os quadros; a arma escapa da mão e fica ao lado. Corpo do anão é ajustado à mão pelo usuário: nunca gerar de novo, só mover as peças.
- **Desmaio** usa a mesma queda, com um final diferente e legível (respira), e ele levanta ou some da vista como hoje.
- Sombra acompanha; poeira quando o corpo bate, conforme o peso.
- **O corpo fica** um tempo no chão antes de sumir (proposta: até o jogador sair de perto ou uns 60 s, o mesmo tempo das coisas que ele larga). Nada muda em `WorldMemory`, túmulos e saque: só o que se vê.

## 2. Morte de criatura antiga
Goblins, chefe goblin e minotauro: morte própria, 8 direções, no nível do lote 1. Os esqueletos já desmontam e foram aprovados: só conferir as direções. Antes, ver se goblin e minotauro no jogo ainda são os reprovados (TODO, "Criaturas"); se forem, avisar o coordenador e não animar morte em corpo que vai ser trocado.

## 3. Queda da árvore
- **O que cai é a árvore cortada, e o que fica é o resto dela mesma:** o corte separa o próprio desenho em toco e tronco, na altura do machado, com a madeira clara nos dois lados do corte. Mesma cor, mesma largura, sem trocar de peça.
- A queda em partes: estala e inclina, racha no corte, cai acelerando com a copa atrasada em relação ao tronco, bate, a copa amassa e quica de leve, folhas e galhos saltam, poeira. Depois o tronco deitado fica um instante e vira a madeira que cai. Nada de girar o desenho inteiro.
- O tronco deitado é visto na perspectiva do jogo (3/4 de cima), não como a árvore em pé virada.
- Serve para as 101 variantes por regra, não à mão: larga, pinheiro, seca, salgueiro, palmeira ou cacto se houver. Cada família tem seu jeito: pinheiro cai inteiro e duro, copa larga amassa, seca quebra em pedaços, neve cai da copa.
- Os golpes antes da queda abrem um talho que cresce no lugar em que o machado bate.
- O toco novo vale também para chunk recarregado e para a rebrota. Custo: medir com várias quedas juntas.

## 4. Ogro: só a morte, e raro
- **CORRIGIDO pelo usuário em 25/12:** "ogro já tá refeito, tira ele do rework, só add morte." Corpo, cores, tamanho e as outras animações ficam como estão. Entra só a morte própria: desaba com peso, a clava escapa da mão, poeira quando bate.
- **Raro:** sai da lista comum dos biomas e passa a aparecer pouco, sozinho, em poucos lugares que façam sentido (floresta, mata escura, colinas, rocha), nunca perto de vila. Mais vida, golpe que assusta e prêmio que vale, para o encontro ser um acontecimento. Proposta de números a mostrar.
- Conferir que nenhum bioma ficou vazio sem ele: campina, prado, planície vermelha, deserto, cinzas e pântano têm as criaturas do lote 1.

## 5. Lobo novo, animal de bando
- **Visual refeito** no nível do javali e do urso comuns: pelagem do pack, 8 direções, e variações de cor (cinza, branco, negro). Parado, farejar, uivar, andar, correr, golpe, apanhar, morte.
- **É animal comum**, não monstro: `animal` em `criaturas.json`, matilha de 3 a 5, na mata, mata escura, colinas, rocha e neve. Sozinho evita gente; em bando cerca quem chega perto demais ou anda ferido à noite; perdendo o guia, foge.
- O comportamento de bando e de caça é o de `TAREFA_ANIMAIS.md`: não construir outro. Aqui entram o desenho e os dados; a matilha caçando entra lá.
- Matar lobo passa a ser caça, com a regra das terras feranas. Conferir quem usa `wolf` hoje: missões, falas de combate, testes, `Aparencia.gd`.

## Etapas
1. **Prévia 1:** lobo novo parado (lado, frente, costas), ao lado do humano, do urso e do lobo atual; a morte do ogro atual; a morte do humano de lado, de frente e de costas, com roupa e arma; a queda de três árvores (larga, pinheiro, seca) com o toco que fica, antes e depois; e a tabela de como morre cada povo. **PARE para o OK.**
2. **Prévia 2:** lobo completo; morte de 6 povos bem diferentes. **PARE para o OK.**
3. O resto dos povos e das criaturas antigas, em lotes, com uma imagem de comparação cada.
4. Ligar no jogo: morador, jogador, criaturas, árvores, ogro raro, lobo. Vídeo do jogo real. **PARE para o OK.**

## Conferir
Todo ser do jogo tem morte (script que lista quem falta, por direção). Último quadro lido como morto em 1x. Roupa e cabelo não ficam para trás. Morador morto continua morto no save, com túmulo e saque como hoje; o que desmaia volta. Matar em cima de porta, água, ponte e dentro de casa não quebra nada. Árvore: cada uma das 101 tem toco e tronco com a mesma cor e largura no corte; bloqueio e caminho soltam na hora de hoje; save e chunk antigos abrem. Smoke sem FAIL.

## Prévia 1 APROVADA inteira em 25/12 ("sim, tudo aprovado")
Lobo em três cores, morte do humano e do ogro, queda das árvores e a tabela dos povos (`previas/mortes/tabela_povos.md`). Prévia: `previas/mortes/mortes_previa1.png`.
**Ajuste combinado:** morte e desmaio terminam parecidos demais em 1x. O morto fica mais estirado; o desmaiado, mais encolhido, respirando.
**Etapa 2, na próxima vaga (continuar o mesmo agente):** lobo completo em 8 direções; morte de pedrino, ignari, velado, fada, draco e sibilante; diagonais e direita do humano e do ogro. Conferir `snow_tree0` e `snow_tree2` (cor diferente no corte).
**Para ligar no jogo:** tempos e quadros do baque estão no topo dos geradores (`mortes.py`, `ogro_morte.py`, `queda_arvore.py`, cópia `animacoes`). Queda da árvore: shader ou quadros prontos, medindo várias juntas.

## Etapa 2 aprovada pelo usuário (25/12/2026)
- Aprovados: lobo completo (3 cores), mortes e desmaios dos povos da prévia 2, ogro para a direita, árvores de neve com a casca do toco. A queda das árvores já vinha aprovada da Prévia 1.
- Acerto combinado: desmaio do **velado** e do **pedrino** visto de costas ainda parece quase em pé; tem de ler como caído.
- Falta: Etapa 3 (demais povos e criaturas antigas) e Etapa 4 (ligar tudo no jogo: mortes, queda das árvores, lobo em bando de 3 a 5, ogro raro). Nada disso está no jogo ainda.
- Tempos e quadros para o `codigo` (s por quadro; quadros morte/desmaio; impacto da morte): humano 0,1; 11/12; 7. Pedrino 0,1; 10/10; 4-5. Ignari 0,125; 11/11; 7 (escurecer depois da troca de cor). Velado 0,11; 10/11; sem poeira. Fada 0,1; 10/11; 6, sem poeira. Draco 0,125; 13/12; peito 7, cauda 10. Sibilante 0,115; 11/11; 7. Ogro 0,11; 12; 8. Os 4 últimos quadros do desmaio repetem. Lobo: tudo no .json.

## Pedido do usuário no fim de 25/12: "coloque as mortes e a árvore no jogo também, depois para"
Agora: acerto do desmaio, mortes que faltam, ligar no jogo morte de gente, jogador, ogro e criaturas antigas, e a queda da árvore; vídeo e PARE. O lobo novo (corpo, bando) e o ogro raro ficam para depois, porque usam o bando da tarefa dos animais.
- **Prévia 3 aprovada** (17 povos, anão, goblins, rei goblin, minotauro, desmaios corrigidos), com um acerto: âmbaro tomba mais, porque de costas parece em pé.
