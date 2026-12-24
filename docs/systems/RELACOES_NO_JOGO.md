# Relações entre povos: o que acontece no jogo

A história está em `docs/lore/RELACOES_ENTRE_POVOS.md`, os cem pontos em `docs/lore/CEM_PONTOS_DOS_POVOS.md` e todo número
em `data/world/relacoes.json`. Este texto diz o que o jogo grava, quem fica sabendo e o que muda. Não há caso de povo no
código: povo novo, ofensa nova ou presente novo é linha no JSON. Confere: `tools/relacoes.py` (chamado por `check_dados.py`).

| Arquivo | Papel |
|---|---|
| `scripts/npc/Relacoes.gd` | a conta: valor do par, afeição de agora, faixa, preço, assuntos, conversa fechada |
| `scripts/npc/DialoguePovos.gd` | o que se diz por causa disso: presente, sinais, verdade, o lado de cada povo, notícia, bolsa |
| `scripts/world/Forasteiros.gd` | o que acontece na rua: guarda que olha, segue ou barra; escolta; o que se vê; encontros |
| `scenes/world/GiftSpot.gd` | o lugar onde se deixa um presente |

## A afeição

Uma função só, `Relacoes.afeicao(mgr, def)`. Nada disso vai para o save: sai do que já era gravado, e por isso o save
antigo abre igual e já com a relação certa.

```
de onde parte   par (povo do NPC -> povo do jogador), senão o temperamento; mesma espécie: 25
                + as verdades que ESTA pessoa ouviu
o que mudou     pessoa   relation_to_player x 2
                cidade   reputação da vila dela x 0,3
                notícia  o que ela SABE que o jogador fez (WorldMemory.known), a um povo dela ou irmão do dela; até 15
                amigo    alguém da casa ou dos laços dela é amigo do jogador: 5
                sinais   o jogador sabe os sinais do povo dela: 5
                (o que subiu x ganho do temperamento, o que desceu x perda; mesma espécie x 1)
limite          teto do par e minimo/maximo das regras
```

A pessoa pesa quase sete vezes o que pesa a cidade: ela muda antes do povo. O valor cai numa faixa (`faixas`), e a faixa diz
preço, se atende, assuntos e até onde a relação aparece na conversa. Temperamento que não fala (`gesto`, `silencio`) fecha a
conversa abaixo de `fala_min`: legenda de gesto no rodapé, e só o que está em `regras.fechado`.

**Nunca bloqueado:** `regras.sempre` (missão, julgamento, rendição, socorro, porta-voz). Fato de que uma missão precisa conta
como missão. Quem está com missão numa cidade não é posto para fora dela. Quem nasceu na cidade, ou é do povo dela, não é
forasteiro: ninguém barra, segue nem escolta.

## O que cada mecânica grava

`PlayerLog.add` já passa por toda ação do jogador; agora avisa também `NpcManager.on_act`, que procura em `reacoes` e em
`chaves` quem escuta aquele gatilho. Testemunha é a regra de sempre: perto, acordada, com visão livre (`sees`, 260 px).

| Mecânica | PlayerLog | WorldMemory (testemunhas; alcance; dias) | No NPC | Como os outros sabem e reagem |
|---|---|---|---|---|
| Ofensa ou conquista | já era o gatilho | `ofendeu` / `agradou` {povo, valor, marca, village} só se `vale: povo` (quem viu; vila; 15 / 20) | relação de quem viu, uma vez por dia (`flags.reacoes`) | pela rede de sempre (casa, laços, praça); quem é do povo, ou irmão dele, muda de afeição |
| Presente | `presente` {npc ou lugar, item, povo, village} | `presente` (quem viu e quem ganhou; vila; 20) | relação do dono, `flags.presente_dia` | comentam; passe livre na vila naquele dia; deixado no lugar, a praça toda fica sabendo |
| Troca | `buy`, `sell` (já existiam) | nada: é rotina | relação, `flags.fregues` {dias, dia, hoje} | só o vendedor |
| Cuidado | `plant` (já existia) | `agradou` (quem viu; vila; 20) | relação de quem viu | povos que têm a chave `cuidado` |
| Árvore no chão | `arvore` {place} | `ofendeu` (quem ouviu, 420 px; vila; 15) | relação de quem ouviu | param e se viram para o som |
| Sinais | `sinais` {id do povo}: etiqueta para sempre | `agradou`, se o povo escuta | nada | todo o povo entende o jogador, em qualquer vida |
| O lado de um povo | `ouviu_lado` {id, lado} | nada | assunto já feito | no diário: o que cada povo conta |
| Verdade ouvida | `prova` {id} | nada | assunto já feito | só serve na vida em que foi ouvida |
| Verdade contada | `verdade` {npc, prova} | `verdade` (quem ouviu; perto; 30) | `flags.provas` | muda aquela pessoa, também com os vizinhos desse povo |
| Aviso | `avisado` {village, n} | `avisado` (quem viu; perto; 5) | nada | o guarda conta para a casa e o trabalho |
| Recuou depois do aviso | `recuou` {village, avisos, npc} | `agradou`, se o povo escuta | relação do guarda | idem |
| Escolta para fora | `expulso` {village} | `expulso` (quem viu; ligadas; 20) | nada | a vila e as ligadas comentam; naquele dia, um aviso só |
| Fugir da escolta, ou deixar os guardas esperando 20 s | `escort_fled` (já existia) | `escort_fled` (já existia) | nada | reputação cai e os guardas caçam; render-se continua valendo |
| Largar a conversa | `largou` {npc, como, no_meio} | nada | `flags.largou` (já existia) | só a pessoa |
| Notícia de fora | `noticia` {npc, de} | nada | relação | só a pessoa |
| Mostrar a bolsa | `mostrou` {npc} | nada | relação | passe livre na vila naquele dia |
| Encontro de dois NPCs | nada | nada: é o costume dos dois | nada | quem gosta mais fala primeiro; quem não gosta se afasta |

Onde está guardado no save: `npc_states[].flags` (`reacoes`, `presente_dia`, `provas`, `fregues`), `world_flags.avisos`
{vila: {dia, n, fora, passe}} e `player_tags`. Renascer apaga o que era da pessoa (relação, provas, avisos) e fica
com o que é memória (sinais, lados ouvidos). O olhar muda sozinho, porque a conta lê a espécie de agora. Nada corre com o jogo
fechado: aviso e escolta contam segundos de jogo, e dia é dia de jogo.

## As oito mecânicas

São do mundo, por dado: valem com qualquer povo, item ou lugar que o dado aponte. O povo do ponto só reage mais forte, por
uma linha em `reacoes`. Nenhuma vira missão nem entra na lista do diário: ficam no registro do que o jogador fez.

| Mecânica | Dados | PlayerLog | WorldMemory (testemunhas; alcance; dias) | Onde fica no save | Quem sabe e como reage |
|---|---|---|---|---|---|
| Pechinchar (19) | `relacoes.json` `pechincha` e o número `pechincha` de cada temperamento | `pechinchou` {npc, item, como, village} | nada: é entre os dois | `flags.pechincha` {dia, itens} | só quem vende. Aceita, faz contraproposta, recusa ou se ofende (preço sobe até amanhã, relação -1; o mestre anão -2). A resposta diz o que pesou |
| Recado (38, 95) | `data/dialogue/lacos.json` `recados` | `recado_pego`, `recado` {npc, de, como} | `recado_torto` {npc, de, como} (os dois da conversa; perto; 20), só quando descobrem | `world_flags.recados` {quem mandou: {para, id, dia, como}} | quem recebe reage na hora; quem mandou agradece no outro dia. Escondeu, mudou ou não entregou: os dois descobrem quando se falam, a confiança cai, e a casa e o trabalho ficam sabendo |
| Água na estrada (44) | `data/world/estrada.json` | `encheu`, `deu_agua` {npc, village} | `agua` (quem bebeu, e só ao chegar em casa; vila; 20); `passou` (quem bebeu; perto; 8), só se ele viu o jogador com água | `world_flags.estrada` {id, x, y, dia, como, chega} | o povo do viajante comenta; o cauri mais |
| Calendário (99) | `data/world/calendario.json` | `data` {id}, `numero` {id, povo} | nada: todo mundo sabe que dia é | `world_flags.calendario` {inicio} | na véspera e no dia, a gente comenta; cada povo diz a sua conta; as luzes da praça se apagam |
| Túmulo (61) | `data/world/tumulos.json` | `tumulo_leu`, `tumulo_deixou`, `tumulo_pegou`, `tumulo_desrespeito` {id, village} | `tumulo_deixou`, `tumulo_pegou` (quem viu; vila; 20) | `world_flags.tumulos` {"x,y": {m, o, dia}}, `world_flags.respeito` | quem viu; o cinzento muito mais (pontos 61 e 62). Barulho: a primeira vez no dia é um olhar, insistir ofende |
| Bater no metal (80) | `data/world/batida.json` | `batida` {npc, certo} | nada: é entre os dois | `flags.batida_dia` | só quem bateu: +1, o ferrugem +5. Errar não custa nada |
| Carregar junto (86) | `data/world/carga.json` | `carregou` {npc, como: chegou, largou, abandonou} | nada | `flags.carga_dia` | quem carregou; o marechal gosta mesmo de ajuda pela metade; ir embora com ele segurando é notado |
| O nome no frasco (98) | `relacoes.json` `mudancas` | `nome_certo` {npc} | `nome_certo` (todos; mundo; sempre) | `world_flags.mudancas` {id: {dia, npc, vida}} | sibilante passa a cumprimentar o âmbaro, até o teto, e gosta de quem fez; 35% dos âmbaros não gosta |

**Pechinchar.** Uma tentativa por item por dia. A conta não tem sorteio: afeição + `pechincha` do temperamento + freguês
(por dia de compra) + ofício (mestre que vende o que fez). O número cai numa linha de `respostas`. O que mais puxou para baixo
(`motivo`: ofício, pouca intimidade, jeito dele) escolhe a fala, e a fala é a pista: quem ouve "volta mais vezes" sabe o que
fazer. O desconto vale para aquele item, com aquela pessoa, até o fim do dia.

**Recado.** Só entre gente com laço escrito, que não mora na mesma casa. Um por vez por pessoa, dois ao todo. Quem não quer
levar diz que não, sem custo. Na entrega o jogador escolhe: tudo, só a parte boa, outra coisa, ou guarda para si. Passado o
prazo, conta como não entregue. Os dois se falam depois de alguns dias (`descobre`; de vila para vila, mais), e aí aparece.

**Água na estrada.** O viajante é um morador de verdade, fora de casa por algumas horas: tem nome, laços e memória, e o
desvio usa a mesma agenda das missões (`_agenda`). Um por vez, no traçado de uma rua entre vilas, longe das duas, fora da
câmera. Quem é de missão ou porta-voz não viaja. Quem conversou e disse que não tem água não ofende.

**Túmulo.** São as lápides e cruzes que já estão no mapa (Ravendell). Interagir lê o nome; depois de ler, dá para deixar flor, erva,
trigo ou cogumelo. Levar o que está em cima é com a tecla de roubo (R), a mesma de sempre. Pedra tem morto da história; cruz é de
quem morreu no jogo: a vida passada do jogador ou gente do mundo. O que foi levado, alguém repõe em 5 dias.

**Bater no metal.** Perto de um metal (`pecas`), quem é do povo ou do ofício (`quem`) bate de 2 a 4 toques. O ritmo aparece no balão
e na legenda. O jogador responde no metal mais perto: toque é fraco, segurar é forte. O que ele já bateu aparece na dica. São duas chances.

**Carregar junto.** De dia, na vila, alguém para ao lado de uma carga da cidade. O jogador pega do outro lado e os dois andam juntos
(o mesmo andar da escolta, `VillagerNpc.start_escort`). Quem fica para trás faz o outro esperar. Largar é na mesma tecla.

**O nome no frasco.** O assunto só aparece com quem faz os rótulos (mercador âmbaro de Limoeiro ou a chefia), para quem ouviu a verdade
(`provas`). Pede a voz de outro povo que conte igual e confiança 25. O rótulo aparece na loja. Vale para as vidas seguintes.

**Calendário.** `Calendario.dia()` conta desde `inicio` (o primeiro dia do jogo; num save antigo, o dia em que ele foi aberto).
`Calendario.fase()` dá a lua (cheia a cada 8 dias) e está no contexto das falas como `lua`, sem efeito nenhum ainda.

## Guarda

`temperamentos.guarda`: `olha` vira o rosto; `segue` anda atrás de longe (um por vez); `barra` avisa `avisos` vezes, com
`aviso_espera` segundos entre um e outro (conversar para o relógio), e então dois guardas levam até o portão. Quem anda junto sai
em paz. Quem foge deles ou não sai do lugar é caçado, e só então. Cada jeito vale até a afeição dita em `guardas`: um draco que
chega a "neutro" passa a só seguir, e a "benquisto" deixa em paz. Presente no portão, missão na cidade ou ter nascido ali: passe livre.

## Os cem pontos

`jogo` = funciona agora. `fala` = espera a parte 3, porque o ponto é uma fala (o efeito `gatilho` de uma resposta já dispara a
regra: na parte 3 é só dado). `falta` = depende de algo que o jogo não tem. `tools/relacoes.py` confere: ponto que ofende ou
conquista só pode dizer `jogo` se tiver reação no JSON, do povo certo.

| Ponto | Estado | Mecânica | O que fica de fora |
|---|---|---|---|
| 1 | jogo | verdade contada (`provas`) | a fala própria do humano |
| 2 | jogo | guarda `barra`, avisos, escolta | |
| 3 | jogo | conversa fechada (`fala_min`) | |
| 4 | jogo | conversa fechada + troca + porta-voz | |
| 5 | fala | par humano -> vultari já vale; a origem é contada | |
| 6 | jogo | pesos pessoa e cidade | |
| 7 | jogo | parcela "amigo" | ele falar bem em voz alta |
| 8 | jogo | notícia pela rede de WorldMemory | |
| 9 | jogo | notícia pesada pelo par (`irmao`) | |
| 10 | fala | precisa do assunto "o que acha dos..." | |
| 11 | jogo | verdade só entra com `prova_min` | |
| 12 | jogo | lado de cada povo, no diário | |
| 13 | jogo | a conta lê a espécie de agora; a matriz guarda a de antes | |
| 14 | fala | apelidos | |
| 15 | fala | o morador que discorda | |
| 16 | fala | | |
| 17 | jogo | reação a `talk` | |
| 18 | fala | | |
| 19 | jogo | pechinchar + reação a `pechinchou` | |
| 20 | jogo | reação a `helped` sem cobrança | o livro de dívidas |
| 21 | fala | | |
| 22 | jogo | reação a `action` | |
| 23 | jogo | reação a `asked_flux` | |
| 24 | fala | | |
| 25 | jogo | reação a `visto` (arma na mão) | as luzes: afastam-se as fadas, e a legenda conta |
| 26 | jogo | presente no lugar | |
| 27 | fala | | |
| 28 | jogo | reação a `visto` (correndo), gasta um aviso | |
| 29 | jogo | reação a `recuou` + presente no portão | |
| 30 | fala | | |
| 31 | jogo | reação a `largou` na primeira conversa | não há gesto de olhar e recuar sem falar |
| 32 | jogo | reação a `visto` (parado perto) | ele puxar conversa no outro dia |
| 33 | fala | | |
| 34 | fala | | |
| 35 | jogo | presente (peixe) | o jogador ainda não pesca |
| 36 | fala | | |
| 37 | fala | | |
| 38 | jogo | recado + reação a `recado` | |
| 39 | fala | | |
| 40 | jogo | reação a `arvore` | |
| 41 | jogo | reação a `plant` | plantar no toco e regar não existem |
| 42 | fala | | |
| 43 | fala | | |
| 44 | jogo | viajante com sede + reação a `deu_agua` | |
| 45 | fala | | |
| 46 | fala | | |
| 47 | jogo | reação a `buy` (comida duas vezes na estalagem) | o prato oferecido de graça |
| 48 | fala | | |
| 49 | jogo | reação a `largou` | refazer os gestos do começo |
| 50 | jogo | sinais | |
| 51 | fala | | |
| 52 | fala | | |
| 53 | jogo | reação a `buy` (freguês de três dias) | o conselho antes do preço |
| 54 | fala | | |
| 55 | fala | | |
| 56 | jogo | presente no lugar (o mar) | |
| 57 | fala | | |
| 58 | fala | | |
| 59 | fala | | |
| 60 | fala | | |
| 61 | jogo | túmulo: pegar a oferta, correr ou lutar ali perto | |
| 62 | jogo | reação a `ask` sobre um morto | |
| 63 | fala | | |
| 64 | jogo | reação a `largou` calado | |
| 65 | fala | | |
| 66 | fala | | |
| 67 | fala | | |
| 68 | jogo | reação a `visto` (horas na cidade, de madrugada) | |
| 69 | fala | | |
| 70 | jogo | reação a `visto` (luz, de noite) | janela não fecha: só a legenda conta |
| 71 | jogo | reação a `visto` (sem luz, de noite) | |
| 72 | fala | | |
| 73 | fala | | |
| 74 | jogo | notícia de fora | a notícia que ele dá em troca |
| 75 | fala | | |
| 76 | jogo | reação a `visto` (madeira na bolsa) | |
| 77 | jogo | mostrar a bolsa | |
| 78 | fala | | |
| 79 | jogo | reação a `theft` | |
| 80 | jogo | bater no metal + reação a `batida` | |
| 81 | fala | | |
| 82 | fala | | |
| 83 | fala | | |
| 84 | fala | | |
| 85 | jogo | reação a `promise_broken` | pagar pela metade não existe: vale a promessa quebrada |
| 86 | jogo | carregar junto + reação a `carregou` | |
| 87 | fala | | |
| 88 | fala | | |
| 89 | fala | | |
| 90 | fala | | |
| 91 | jogo | encontros | |
| 92 | fala | | |
| 93 | fala | a verdade contada já muda o encontro dos dois | |
| 94 | jogo | teto do par | |
| 95 | jogo | recado do anão e do ribeirino | a moeda não vai junto, só o recado |
| 96 | jogo | teto do par + encontros | |
| 97 | fala | | |
| 98 | jogo | `mudancas.nome_certo` | |
| 99 | jogo | calendário: noite da data, praça sem luz, a conta de cada povo | |
| 100 | jogo | lados no diário; a prova só vale na vida em que foi ouvida | |

Funcionam 52, esperam a fala 48, não cabem ainda 0.
