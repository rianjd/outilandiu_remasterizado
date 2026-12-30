# Marcas "?" e "!" sobre os moradores, e favores que não chegavam

Pedido do usuário depois de jogar: "não consegui achar nenhum favor na vila"; quer **"?" na cabeça de quem
tem fala ou missão não iniciada e "!" em quem é o próximo passo de missão ativa**.

## 1. Favores que não chegam (`scripts/quest/Favores.gd`, `data/world/favores.json`)
Ele andou ~4 min em Brasa, do começo do jogo até 18h30, e nada chegou. Motivo provável: o dono tem de
estar entre 60 e 260 px, a espera média é de 90 s, e a hora acaba às 18.
- Quem **corre** pode vir de longe (~700 px; ajuste `esquece` e `espera_s` junto) e a primeira chegada da
  vida vem cedo (~20 a 40 s depois de estar livre na vila). Ritmo normal depois. Tudo em dado.
- **O favor não depende mais só da chegada**: quem tem favor que serve agora (tudo menos a distância e o
  sorteio) mostra "?", e falar com essa pessoa abre o pedido na hora. Um por dia continua valendo.
- Medir por simulação, em Brasa, jogo novo, várias sementes: em quantos segundos chega o primeiro e quantos
  dos 6 ficam oferecíveis no 1º dia. Diga os números. Se uma pessoa nunca está na rua, corrija no dado.

## 2. Marcas (nó novo, por dado em `data/ui/marcas.json`)
- **"?"**: SÓ em quem **começa** a missão: falar com essa pessoa é o que inicia (favor, checklist, capítulo que
  abre em conversa). Missão que começa num ponto do mapa (tipo `descoberta`, mina de Brasa, Amanda) **não dá
  "?" a ninguém**, nem a quem conta a dica. Regra do usuário: é para isso que existe o tipo de missão. Decida
  pelo dado (tipo da missão e quem a inicia), nunca por lista de nomes. Papo comum e pista não ganham marca.
- **"!"**: é a pessoa com quem falar no nó atual de missão ativa (inclui entregar/voltar). Se as duas valem, "!".
- Aparece até ~260 px, some durante a conversa, em luta, dormindo e dentro de casa se ele está fora.
- Atualiza quando algo muda (missão, fato, hora), não todo quadro: não pesar com a vila cheia.
- Desenho: sinal pequeno de pixel no tamanho do jogo, tom dourado do pack ("!" mais vivo, "?" mais claro),
  sobe e desce 1 px devagar. Fica acima da cabeça de cada corpo (anão, ogro, chapéu), não cobre o balão de fala.
- Opção para desligar no menu de opções ("Marcas nos moradores"), ligada por padrão.
- O "!" vale para toda missão ativa, também as que começaram no mapa (mina de Brasa, Amanda).

Teste: parte nova `marcas`; rode junto `favores chamada amanda mina teclas smoke-missoes smoke-npcs`.
Foto do jogo com janela, uma só imagem com "?" e "!" lado a lado, ampliada 3x:
`~/.cache/outilandiu-agentes/previas/marcas/marcas.png`.
Resumo `docs/agentes/resumos/marcas.md`; atualizar `docs/systems/FAVORES.md`.
