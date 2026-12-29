# "Visita come primeiro" aprofundada (APROVADA pelo usuário em 28/12) — no JSON da cópia `combate`, branch `rubro_fundo`

## Resumo
1. Ossel, velho vultari, come na roda de Forte Rubro. Visita come antes de explicar.
2. Deixa sob a tigela um nome: foi Hurko, o morto de lança honrada, quem disse onde o acampamento dormia.
3. Isso é metade. Há vinte anos estavam com o filho de Hurko; ele disse o lugar para ter o menino de volta.
4. O menino é Lobato, hoje guarda, que noiva por estes dias e vai pôr a mão na lança do pai.
5. A irmã de Hurko, Safa, sabe e calou. Uma tira de pulso de criança está costurada dentro do punho da lança.
6. Hurko mandou Ossel voar com o aviso "saiam daí". Ossel chegou a tempo.
7. Sentaram-no para comer primeiro. Ele comeu duas tigelas, e o ataque chegou.
8. O jogador decide o que vai à mesa: nada, o nome, o nome e o porquê, ou tudo. Ou entrega o papel ao filho.
9. Dias depois vem a consequência. No caminho mais fundo, o costume da roda muda.
10. O talho da lança continua fechando sozinho. Ninguém explica.

## Personagens e o que cada um quer
| Quem | Quer | Esconde |
|---|---|---|
| Ossel (72, vultari) | desamarrar o último nó e tirar a culpa da gente de pena | que comeu duas tigelas com o aviso na boca |
| Safa (curtidora) | que o sobrinho nunca se sinta o preço | o porquê, e a tira no punho |
| Lobato (guarda, filho de Hurko) | noivar debaixo da lança do pai, com o nome limpo | nada; só lembra de uma corda e acha que é sonho |
| Torak | o clã inteiro numa roda | sabe quem é o velho e não diz |
| Brak | cuidar da lança | não entende o cabo que fecha |
| Miu, Uivo, Ashen, Mika, Rasga | parentesco, cantiga, panela, portão | |

## Caminhos
- Servir, dar carne, ler o recado (como hoje). Bater ou matar o velho também passa da fome.
- Antes de decidir (tudo opcional): perguntar à Miu quem é o filho; abrir o couro do punho; perguntar à Safa; espiar Safa com o velho nas horas de comer (ela cala se você chega perto); contar os nós; perguntar ao velho.
- Pular: quem só quer resolver diz o nome ou queima, como hoje, sem investigar.
- Calar: ficando com o papel cinco dias, o velho diz o nome sozinho.

## Finais (10)
| id | Como chega | O que muda | Grava |
|---|---|---|---|
| duas_rodas | disse o nome, esperou 3 dias | roda partida, Lobato come fora | rubro_duas_rodas |
| prato_do_filho | disse o nome, levou prato ao Lobato | ele senta na roda menor com a tia | rubro_prato_do_filho |
| roda_emendada | disse o nome e depois contou o porquê ao Lobato | a roda volta inteira, ele leva a lança | rubro_roda_junta |
| culpa_de_pena | queimou; serviu o noivo ou esperou 4 dias | tudo como antes, vultari leva a culpa | rubro_noivado_feito |
| segredo_guardado | queimou sabendo o porquê e falou com a Safa | só vocês dois sabem | rubro_segredo_guardado |
| o_preco | disse o nome e o porquê, esperou 3 dias | roda inteira e calada, Lobato leva a lança para casa | rubro_lanca_lobato |
| tigela_de_hurko | disse o porquê e pôs uma tigela para Hurko | toda refeição tem uma tigela a mais | rubro_tigela_hurko |
| visita_fala_antes | contou tudo, até o nó (1 dia) | o costume muda: visita com recado fala antes de comer | rubro_fala_antes |
| filho_sabe | papel ao Lobato e o porquê (por você ou pela Safa) | o filho diz na roda | rubro_filho_sabe |
| filho_so | papel ao Lobato, 2 dias sem o porquê | ele diz sozinho, roda partida | rubro_filho_so |

## O que fica gravado e quem reage
- WorldMemory: `stranger_arrived` na chegada; `on_task_complete` no final; bater ou matar o velho é crime comum, só em Forte Rubro.
- PlayerLog: cada prato, tigela, nó e costura (`interact`), cada pergunta (`ask`), conversa ouvida (`overheard`), pancada (`hit_npc`).
- Todas as falas de memória têm `village: sangue`. Outras vilas não comentam.
- Bater no velho: ele sai mancando, a gente cobra ("era meu"), e sem ele não há nó para perguntar.


## Falas e textos novos, por nó


### panela — A panela no fogo
- (pensamento) O prato é meu. A panela está na roda, no meio da praça, e o velho está sentado esperando.

### fome — Ele repete
- (pensamento) Ele ainda está com fome, e na roda se enche a tigela da visita. Carne assada ele não recusa. A Mika sabe o que sobrou na panela.
- (pensamento) Primeiro a tigela dele. Depois a conversa.

### tigela — A tigela virada
- (pensamento) Ele virou a tigela em cima de alguma coisa e olhou para mim. Se ninguém toca na tigela dos outros, foi para mim que ele deixou.

### nome — O nome de Hurko
- (pensamento) Agora sei o que aconteceu dos dois lados da panela. Falta decidir o que vai à mesa, e na frente de quem.
- (pensamento) Sei por que Hurko disse. O que não sei é por que o velho demorou vinte anos. Aquele cordão dele tem nós.
- (pensamento) Sei por que Hurko disse. Falta decidir o que vai à mesa, e na frente de quem.
- (pensamento) Uma tira de pulso de criança dentro do cabo. Quem costura couro aqui é a Safa.
- (pensamento) Hurko. Antes de abrir a boca, eu queria saber quem é dele. A Miu sabe cada parentesco, e alguém cuida do couro daquela lança.
- [Passar o dedo na costura do cabo] A costura cede um pouco. Lá dentro, uma tira de couro pequena, de pulso de criança, roída. A madeira nova já passou por cima de uma ponta dela.
- [Contar os nós do cordão] Ele tirou o cordão para comer. Nó desfeito, nó desfeito, nó desfeito. No fim, um apertado, preto de dedo.
- [Pôr o nome na roda, e o porquê] Disse Hurko, e disse o menino. Ninguém levantou. O Lobato ficou segurando a colher no ar até o caldo esfriar.
- [Contar na roda tudo, até o nó] Disse o menino, disse o aviso, disse as duas tigelas. O velho não corrigiu nada. Torak olhou para a panela como se fosse um bicho.
- (legenda) Depois de tantas tigelas o velho largou a colher e disse o nome ele mesmo.
- Miu, a "Quem é o filho dele?": "O Lobato, do portão! Noiva por estes dias e pega a lança. Irmã aqui só a Safa, que criou ele junto, do couro dela."
- Uivo, a "Você canta o Hurko?": "Canto. Tem um verso que diz que ele não abriu a boca. Rimava bem, deixei."
- Safa, a "Hurko era seu irmão?": "Era. Quer elogiar, elogia para o filho. Eu tenho couro de molho." / puxa: "Mandaram eu levar comida para o velho. Ninguém mandou. Eu levo."
- Safa, a "Tem uma tira de criança no cabo.": "Meteu o dedo na minha costura... Era do Lobato. Amarraram ele com isso. Meu irmão disse o lugar para ter o menino de volta, e correu atrás do que disse. Não voltou."
- Safa, a "E se o Lobato perguntar?": "Ele não pergunta. Passei vinte anos ensinando ele a não perguntar."
- Ossel, a "De quem é o nó que sobrou?": "Do Hurko. 'Saiam daí.' Cheguei com o sol ainda alto. Sentaram-me, encheram a tigela. Eu vinha com fome. Comi duas."
- Ossel, a "Por que só o nome no papel?": "O porquê é de um menino. As duas tigelas são minhas. O nome era o que faltava aos meus."
- Lobato, a "De quem é a lança no suporte?": "Do meu pai. Pegaram ele e não soltou uma palavra. No meu noivado eu ponho a mão nela."
- Lobato, a "Tome. O nome é do seu pai.": "...Quem escreveu? Não. Deixa. Deixa o papel comigo."

### nome_dito — A roda partida
- (pensamento) O Lobato está comendo sozinho, fora das duas rodas. Ele só sabe metade, e eu sei a outra.
- (pensamento) O filho de Hurko largou as duas rodas. Aqui ninguém come sozinho por gosto.
- [Pôr um prato na frente do Lobato] Ele não olhou para o prato por um bom tempo. Depois comeu, de costas para as duas rodas.
- Lobato, a "Seu pai disse para te ter de volta.": "De volta de onde? Eu me perdi no mato. A tia disse que eu me perdi no mato... Então a culpa é do tamanho de mim."
- Lobato, a "Você vai comer aí sozinho?": "Numa roda cospem no meu pai, na outra têm dó. Aqui só venta."
- Safa, a "Ele está comendo sozinho.": "Vinte anos eu seguro isso e você solta pela metade. Agora solta o resto para ele. Eu não tenho cara."

### queimado — Culpa de pena
- (pensamento) O papel acabou, mas o que eu sei não queimou. Tem uma pessoa aqui que dorme com isso há vinte anos.
- (pensamento) É o noivado do filho de Hurko. O primeiro prato do noivo alguém tem de levar.
- (pensamento) O papel acabou. O filho de Hurko noiva por estes dias, debaixo da lança do pai.
- [Levar ao noivo o primeiro prato] O Lobato comeu, levantou e jurou na lança do pai que nunca ia sentar com gente de pena.
- Lobato, a "O nome no papel era o do seu pai.": "Cadê o papel? Não tem papel. Então não tem nome, e você não senta perto de mim hoje."
- Safa, a "Queimei o papel, Safa.": "Vi a fumaça. Senta. Não vou agradecer, vou te dar de comer, e você come até eu mandar parar."

### preco_dito — A roda calada
Texto: Ninguém partiu a roda. Ninguém falou também. Come-se depressa, e o lugar de um lado do Lobato fica vazio, e do outro também.
- (pensamento) Ninguém sabe onde pôr o Hurko agora. Nem com honra, nem sem. Visita come primeiro. E morto?
- [Pôr uma tigela cheia para o Hurko] Pus no chão, no lugar que ninguém ocupava. A Safa olhou, levantou, e botou uma colher dentro.

### tudo_dito — A panela parada
Texto: A roda ouviu até o fim. A panela ferveu, secou e grudou, e ninguém levantou para mexer.
- (pensamento) Contei que o costume deles sentou o aviso para comer. O Torak ainda não disse nada. Melhor deixar a noite passar.

### com_o_filho — O papel com o filho
Texto: O Lobato leu duas vezes, dobrou e pôs por dentro do colete. Voltou para o portão sem dizer nada.
- (pensamento) Ele tem o nome e não tem o porquê. Eu tenho. Ou a Safa conta.
- (pensamento) Ele está com o nome na roupa e não sabe o que fazer. Alguém da família devia saber mais que o papel. A Safa é tia dele.
- Safa, a "O Lobato está com o papel.": "Deu a ele? Pela metade, deu. Espera aqui. Se ele vai dizer, diz inteiro, e quem conta sou eu."
- Lobato, a "Seu pai disse para te ter de volta.": "Eu lembro de uma corda. Sempre achei que era sonho... Vem. Vou falar, e você come do meu lado."

### duas_rodas — Duas rodas
Texto: A lança de Hurko saiu do lugar e não voltou. Metade do clã come de um lado do fogo, metade do outro. O Lobato come fora da muralha.

### prato_do_filho — O prato do filho
Texto: O Lobato comeu o que eu pus. No dia seguinte sentou numa das rodas, a menor, e a tia sentou junto. As rodas continuam duas.

### roda_emendada — Roda emendada
Texto: O Lobato foi buscar os troncos um por um e emendou a roda. Pegou a lança na forja e não pediu a ninguém.

### culpa_de_pena — Culpa de pena
Texto: O papel virou cinza e a lança continua no lugar. Forte Rubro tem certeza de que foi gente de pena. O velho ouviu isso e terminou de comer.

### segredo_guardado — Guardado no couro
Texto: A Safa costurou o punho de novo, com a tira dentro. O sobrinho noivou debaixo da lança do pai. Só nós dois sabemos o que ela pesa.

### o_preco — O preço
Texto: O Lobato tirou a lança do suporte e levou para casa. Ninguém pediu de volta, ninguém disse para levar.

### tigela_de_hurko — Uma tigela a mais
Texto: Agora enchem uma tigela a mais e ela esfria no chão. O Lobato come ao lado. Quem não gosta come depressa e sai.

### visita_fala_antes — Fala antes
Texto: O Torak subiu no tronco e disse uma vez só: visita com recado fala de barriga vazia. Depois come o que quiser. O velho desamarrou o último nó.

### filho_sabe — Na voz do filho
Texto: O próprio Lobato disse na roda o nome do pai e o que pagaram por ele. Sentou e comeu. Levantaram poucos.

### filho_so — Sem o porquê
Texto: O Lobato disse o nome do pai na roda, sozinho, sem saber o resto. Metade levantou. Ele foi comer fora da muralha.

### Conversa ouvida: Safa dá de comer ao velho (nó nome, 11h-14h e 18h-22h)
- Safa: "Come. E fala baixo."
- Ossel: "Você cresceu. Era magra, na porta, com o menino enrolado num couro."
- Safa: "Ele voltou roxo nos dois pulsos. Meu irmão nem viu."
- Ossel: "Seu irmão me disse: estão com o meu filho, eu disse onde. Voa e tira os outros de lá."
- Safa: "O Lobato acha que o pai morreu sem abrir a boca. Vai continuar achando."
- Ossel: "E os meus? Vinte anos apanhando por uma boca que não foi a deles."
- Safa: "Come, velho."
- (pensamento) Estavam com o menino. Hurko disse o lugar para terem o menino de volta. E o menino é o Lobato.

### Anotações do diário
- A tira dentro do couro: Por baixo da costura do cabo da lança de Hurko há uma tira de couro pequena, de pulso de criança, roída até a metade.
- O preço do nome: Hurko disse onde o acampamento dormia porque estavam com o filho dele. O menino voltou de manhã. Era Lobato.
- Um nó amarrado: O cordão do velho tem uma fileira de nós desfeitos e um só ainda apertado. Recado que se entrega, desamarra.
- O recado sentado: O velho chegou ao acampamento a tempo, com o aviso de Hurko. Sentaram-no para comer primeiro. Ele comeu duas tigelas, e o ataque chegou.

### Dias depois (memória da vila)
- Lobato, a "E o prato?": "Comi. Não quer dizer nada. Amanhã, se sobrar, pode trazer."
- Safa, a "Ele sentou?": "Na roda pequena. Sentei junto para a pequena não ficar só com quem tem dó."
- Torak, a "A roda voltou?": "Voltou torta. Tem tronco que não encaixa mais. Sentam assim mesmo, joelho com joelho."
- Lobato, a "E a lança?": "Está comigo. Meu pai correu atrás do que disse. Isso dá para carregar."
- Brak, a "Deu a lança ao Lobato?": "Não dei, ele pegou. Deixei. Desembrulhou e o talho era um risco, quase nada."
- Safa, a "O noivado foi bom?": "Ele bateu na lança e chorou de orgulho. Comi três pratos para não abrir a boca." / puxa: "Costurei um couro duas vezes na vida. Os dois no mesmo lugar."
- Lobato, a "Parabéns pelo noivado.": "Valeu. A tia cismou de gostar de você. Ela não gosta de ninguém."
- Lobato, a "Como foi o noivado?": "Jurei na lança. Pena não passa do meu portão sem eu cheirar até a alma."
- Torak, a "Alguém falou do Hurko?": "Ninguém. Meu pai dizia que briga na roda passa. Silêncio eu não sei mandar embora."
- Safa, a "Como está o Lobato?": "Me perguntou como era a corda. Respondi. Faz tempo que não me chama de tia tão baixo."
- Brak, a "E aquele cabo?": "Lisinho quase. Tira de couro comida pela madeira. Não conto a ninguém que eu não entendo."
- Ashen, a "Ainda se come calado?": "Come e sai. Nunca lavei tanta tigela tão cedo."
- Gente da vila, a "E o Hurko?": "Eu também tenho um filho. Não me pergunta o que eu dizia."
- Mika, a "Essa tigela é de quem?": "Do Hurko. Encho por último, com o fundo da panela, que é o mais grosso."
- Miu, a "Onde ele fica na sua conta?": "No mesmo lugar! Pai do Lobato, irmão da Safa. Parente não muda de galho porque falou!"
- Torak, a "O costume mudou?": "Um pedaço. Visita come primeiro. Visita com recado fala primeiro. Já sentou um só de recado falso para fugir da pergunta." / puxa: "Agora pergunto na porta. Acho uma falta de modos, e pergunto."
- Ashen, a "E quem chega com pressa?": "Pergunto da boca do fogão: traz recado? Se traz, nem puxo o banco."
- Rasga, a "O portão mudou?": "Mudou. Quem chega eu cheiro e pergunto. Pena, casco ou chifre."
- Ossel, a "Desamarrou?": "Desamarrei. O cordão ficou liso. Não sei o que se faz com um cordão liso."
- Lobato, a "Foi pesado falar?": "Falei com a boca seca. A tia falou o resto. Comi depois, foi a melhor parte."
- Safa, a "Você está bem?": "Dormi. Não pergunta mais que isso, que eu durmo mal de novo."
- Lobato, a "Vai voltar para a roda?": "Que roda? Falei o nome do meu pai e não soube dizer mais nada."
- Safa, a "Você não vai falar com ele?": "Ele falou sem mim. Deixo o prato do lado de fora e ele finge que não viu quem foi."
- Torak, a "E o velho de pena?": "Saiu mancando da minha roda. Comeu aqui, era meu. Você bateu no que era meu."
- Ashen, a "Sobrou sopa?": "Para você, no balcão. Na roda você espera me passar a raiva."

## Inventado, para você confirmar
- Safa irmã de Hurko e Lobato filho dele (guarda de 29; a guerra foi há uns vinte anos).
- O motivo de Hurko: estavam com o menino. E a tira no punho da lança.
- Ossel chegou a tempo e comeu primeiro. É a virada: o costume do título custou o acampamento.
- O costume pode mudar para sempre. O noivado com a mão na lança do pai. A cantiga do Uivo.

## Para `codigo`
1. `tests/rubro_missao.gd` vai falhar: dizer e queimar agora levam a nó intermediário, não ao fim. Refazer `_final` e `_conversa` e cobrir os 10 finais.
2. Conferir que `places` da missão com `at`+`off` (roda, canto) resolve, e que o canto [-112,150] e os pontos novos são chão livre.
3. Conferir a conversa da Safa com o visitante sentado (agenda + `secret` + `visto`): os dois a menos de 90, balão nos dois.
4. Conferir `hit_npc` no visitante, e que ele sai caindo (`cai`, já posto em `events.json`).
5. Conferir `trust`/`relation` nos finais (só valem para ator já ligado) e o `wait` do `tudo_dito`.
6. Opcional: efeito de dado para gravar a escolha na matriz (hoje só o fim da missão grava).

## Para `arte`
- Ossel sentado (já pedido) e o cordão de nós no peito.
- Tigela cheia com colher no chão, para `rubro_tigela_hurko` (linha em `cenario.json`).
- Opcional: punho da lança com a costura aberta; lugar do Lobato sozinho (pele ou toco no canto).

## Conferido
`check_dialogos.py` e `check_dados.py` com 0 erros. Godot não rodado.
