# Agente MONSTROS (junta: minotauro, ogro e esqueleto). O item 1, GOBLIN, passou para o agente PERSONAGENS: pule-o.
# Criaturas, 3a rodada (só prévia; nada entra no jogo antes do OK do usuário)
Base: sua cópia (branch criaturas). Prévia julgada: /home/cda/.cache/outilandiu-backup/previas_23/criaturas_2.png. Recorte ampliado dos defeitos: /tmp/claude-1000/s/294480001595/scratchpad/crit.png
Palavras do usuário:
- ogro: "ficou meio borrado, faltou um polimento na pixel art e na fumaça da pisada mais conectada"
- goblin: "todos ficaram péssimos, prefiro que recrie a espécie do 0, nariguda e orelhuda"
- minotauro: "parece um boneco, anda de lado até de frente, braços e pernas desconectados do corpo, que sempre tá de lado, precisa rework"
- esqueleto: "gostei, animação de morte pode ser ele desmontando"

## Ordem (entregue cada um assim que ficar pronto, em arquivo próprio)
1. GOBLIN do zero (`goblin_novo.png` + GIF). Esqueça os sprites do pack. Espécie nossa, no gerador dos humanoides (chibi.py, molde e esqueleto do humano, corpo menor e curvado, ~22-24 px): nariz comprido que passa do rosto (de lado é a silhueta dele; de frente desce até a boca), orelhas longas e pontudas para os lados, mais largas que a cabeça, que balançam com o passo. Pele em 3 tons, olhos amarelos. Primeiro mostre SÓ um goblin parado, em 4 direções, ao lado do humano, e pare para o usuário aprovar antes de fazer guerreiro, caçador, ladino, veneno, bárbaro e rei (que serão roupa, arma e tamanho sobre esse corpo) e as animações.
2. MINOTAURO, rework (`minotauro_novo.png` + GIF andar/golpe). Mesma altura (66 px), cabeça e paleta atuais podem ser aproveitadas. Refazer o corpo por direção: de frente, tronco simétrico e virado para nós, ombros ligados ao pescoço, braços saindo do ombro, coxas saindo do quadril, cascos apontando para baixo, e no andar as pernas sobem e descem para a frente (nunca abrem para os lados); de costas igual; de lado, um braço na frente e outro atrás. Machado sempre com o cabo dentro das duas mãos ou de uma, em todos os quadros. Partes que se juntam se tocam sem linha escura inteira separando. Mostre primeiro o parado em 3 vistas e o andar.
3. OGRO, polimento (`ogro_novo.png` + GIF). Mesmo tamanho (42 px) e peso aprovados. Repintar em cima do atual, sem girar nem reescalar pixel: bordas limpas, 3 a 4 tons por material em áreas nítidas, sem pixel de mistura, músculos e rosto definidos, orelhas e chifres sem pontas quebradas, mãos segurando o porrete. Poeira da pisada: nasce embaixo do pé que bateu, no quadro do contato, encostada na sola, e abre rente ao chão para os dois lados; cresce e some em 3 ou 4 quadros. Nada de tufos soltos longe do pé. Vale também para o minotauro.
4. ESQUELETO, aprovado: refazer só a morte (`esqueleto_morte.gif`). Ele desmonta: a arma cai, crânio e ossos se soltam e caem com gravidade, quicam uma vez e ficam num montinho que some. Usar as peças do próprio sprite, sem poeira cobrindo. Igual para os 4.

## Regras
- Skill codixel vale aqui (criatura e animação); sem contorno, paleta do pack, luz do topo esquerdo.
- As cores de pele/pelagem não se repetem em roupa nem arma (o jogo troca a cor da pele por indivíduo): liste os hex de pele, olhos e pano no relatório.
- Olhe cada folha ampliada e em 1x antes de entregar; não entregue o que você mesmo acha ruim.
- Commit no seu branch, sem push. Prévias em /home/cda/.cache/outilandiu-backup/previas_23/. Relatório de até 12 linhas.
