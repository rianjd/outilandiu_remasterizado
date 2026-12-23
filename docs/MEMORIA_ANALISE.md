# Memória e mundo vivo: análise (parte 1, 22/12)

Nada do jogo mudou. Medi com `tests/Memoria.tscn` no mundo antigo (459 NPCs; Brasa tem 53).
**Resumo:** o NPC quase não tem memória própria. Quem "sabe" é a vila inteira de uma vez, pelo lugar onde a coisa aconteceu. Daí vem a maior parte dos defeitos.

## Como é hoje
- **Matriz** (`WorldMemory`): os últimos 600 fatos que os NPCs podem saber, mais um contador que nunca apaga. Os dois discordam: a conversa esquece em 7 dias, a fala de rua nunca.
- **Registro do jogador** (`PlayerLog`): tudo o que você faz, e uma "fama" que vale na hora em qualquer vila, sem testemunha.
- **Cada NPC** (`NpcState`): relação, confiança, perguntas feitas e uma lista de lembranças.
- **Gravado e nunca lido:** essa lista de lembranças; os fatos "acordo", "espionou" e "vila te odeia".
- **Lido e nunca gravado:** 13 falas sobre "visita" e 2 respostas do líder sobre a colheita.
- **Guardado em mais de um lugar:** morte (três), reputação e fama, "já te conheço".
- **Preço e rotina** ignoram o que você fez: preço só muda com fome ou fartura; rotina, só com missão.

## Os 10 piores defeitos
| | O que o jogador vê | Prova |
|---|---|---|
| 1 | **Todos sabem do crime que ninguém viu.** Matei um morador sozinho: no dia seguinte Brasa inteira sabe que fui eu; em 2 dias, também os 35 da vila aliada. Mesmo assim a reputação fica em 0 e nenhum guarda age. Calar a testemunha de um roubo também não adianta: a vila inteira sabe. | `NpcManager.gd:1510`, `WorldMemory.gd:68` |
| 2 | **O NPC erra o que você fez.** Em 119 de 295 conversas (40%), um acontecimento da vila virou feito seu, com frase quebrada: "Chegou notícia do seu combate com o ." Se o guarda mata 3 ogros, o elogio é seu. | `NpcManager.gd:2910`, `WorldMemory.gd` (`known_counts`) |
| 3 | **O NPC não lembra do que viveu com você.** Nenhuma fala consulta a lista de lembranças, e 20 conversas apagam dela a sua ajuda. Assassinato, roubo e ajuda a outra pessoa nunca são comentados ao abrir a conversa (0 de 8 NPCs em cada caso). | `NpcState.gd:57`, `NpcManager.gd:1896` |
| 4 | **O que acontece perto da vila não chega nela.** Dois moradores salvos logo depois do limite de Brasa: 30 dias depois, só 3 de 53 sabem. E 35 pessoas de Tharion souberam, porque a região tem o mesmo nome da cidade (são 8 casos assim). | `WorldMemory.gd:68` olha o lugar, não quem viu |
| 5 | **Ninguém muda de assunto.** Em 30 dias, 284 falas de rua usaram 2 frases; 100 dias depois, a mesma. A reputação não volta sozinha. Ao carregar o jogo, o NPC repete o comentário que já fez. | `NpcManager.gd:3117` e `2919` |
| 6 | **Quebrar promessa não custa nada.** 24 das 26 missões podem ser abandonadas, sem notícia nem perda de reputação (hoje só a da mina está ligada, e ela não pode). Pedido aceito espera para sempre; largar não muda a relação. | `QuestSystem.gd:260`, `NpcManager.gd:2672` |
| 7 | **Morto continua na vila.** Só 39 de 3.120 falas de luto (1%) deram o nome certo; as outras citam um vizinho qualquer ou um "Tomas" que não existe na vila. Com metade da vila morta por você, 52 de 93 acontecimentos foram com mortos. O líder morto segue líder. Brida, morta antes da missão da mina, reviveu quando ela começou. | `bank_world_reaction.json`, `WorldDirector.gd:262`, `NpcManager.gd:180` e `652` |
| 8 | **O mundo só anda onde você está.** 100 dias em Brasa: 93 acontecimentos lá e de 1 a 5 em cada outra vila, criados quando você chega. Nenhum envolve duas pessoas. 9 dos 18 tipos (incêndio, festa, poço envenenado) são só texto. | `WorldDirector.gd:96`, `events.json` |
| 9 | **Reencarnar ainda não existe.** Hoje você cai e volta em 3 segundos; personagem novo zera mortos, reputação e história. Nenhum fato diz em qual vida foi feito, então o NPC acusaria seu corpo novo. | `Player.gd:582`, `GameData.gd:92` |
| 10 | **Fato grave some.** Depois de mais 600 fatos quaisquer (43 dias no ritmo do teste), o juiz esquece o assassinato e pode perdoar; a vila ainda lembra. | `WorldMemory.gd:14`, `Justice.gd:242` |

## Casais, famílias, amigos e mais gente por casa
**As casas aguentam; a memória e os boatos, não.** As casas testadas têm de 4 a 10 vagas, e várias já têm mais de um morador. Mas quem mora junto sabe das coisas no mesmo dia que um estranho, um irmão em vila sem ligação não soube da morte nem 100 dias depois, e ninguém reage ao que acontece com o parente. Os laços de hoje são uma palavra ("confia"): 62 de 70 valem só para um lado, e a fala usa apenas o primeiro. A casa é dada pela porta mais perto, não pela família. **O item 2 da proposta precisa vir antes dos casais.**

## Custo
Supondo 12 abates, 15 conversas e 60 outras ações por dia, o save tem 1,0 MB em 30 dias (4 h de jogo) e 1,6 MB em 100 dias (13 h). Montá-lo a cada 2 minutos leva cerca de 50 ms. Com 516 NPCs iria a cerca de 1,65 MB: cada NPC conhecido ocupa 0,6 KB e o resto tem limite. Quase metade é o registro do jogador, do qual o diário mostra só as últimas 300 entradas. Consultar a memória é rápido: 0,15 ms por NPC, 2,7 ms para abrir a conversa.

## Proposta, em ordem de valor
| | O que muda para quem joga | Trabalho | Risco |
|---|---|---|---|
| 1. Fato certo na boca certa (2, parte do 5 e do 7) | Acabam a frase quebrada, o crédito errado, a repetição ao carregar e o luto com nome trocado | Pequeno | Baixo; as falas com "Tomas" são do agente de conversas |
| 2. O boato sai de quem viu (1, 4) | Sem testemunha, acham o corpo, não o culpado. A notícia passa por casa, família, amigos e trabalho, e leva dias. Calar a testemunha funciona | Médio | Médio: missões e testes que contam com "a vila sabe amanhã" |
| 3. Lembrança pessoal (3) | O NPC retoma ajuda, roubo, resposta e promessa; conversa à toa não apaga o que marcou | Médio | Baixo; precisa de falas novas |
| 4. Promessa vale (6) | Pedido e missão com prazo combinado; faltar custa confiança e vira assunto | Pequeno | Médio: não punir quem só demorou |
| 5. Esquecer por peso (5, 10) | Coisa pequena some em dias, morte fica; a reputação volta devagar | Pequeno | Médio: equilíbrio |
| 6. Uma só marca de morte (7) | Morto não age, a família sente, a vila ganha outro líder | Médio | Médio: missões que precisam de alguém vivo |
| 7. Vidas (9) | Cada feito guarda a vida em que foi feito. Com você ficam fatos, pessoas e lugares; no mundo, mortos, notícias e túmulo. Relação e reconhecimento zeram | Médio | Alto: mexe no save |
| 8. Mundo entre pessoas (8) | Brigas, visitas e ajudas entre NPCs em toda vila enquanto você joga; incêndio e festa mudam algo | Grande | Alto: fazer depois dos casais |
| 9. Save mais leve | Pausa menor ao salvar | Pequeno | Baixo |

Dos três registros do modo ???, **Conhecimento** existe (fatos aprendidos), **Descoberta** existe em parte (marcas do que você tocou) e **Conexão** não existe.

## Preciso da sua decisão
1. Morte sem testemunha: a vila só acha o corpo ou desconfia de quem foi visto por perto? Sugiro desconfiar, sem acusar.
2. A reputação ruim melhora com o tempo? Sugiro que sim, menos por assassinato.
3. Com o jogo aberto, as vilas longe podem viver os dias que passaram? Sugiro que sim. Com o jogo fechado, tudo continua parado.

---

# Parte 2: itens 1 a 6 feitos (22/12)

Regras em `data/world/boatos.json` (peso, prazo, alcance de cada fato, laços, promessa, volta da reputação) e falas em `bank_lembranca.json`. Casais e famílias entram só como laço no dado do NPC.
Medido com `tests/Memoria.tscn` no mundo novo (517 NPCs), antes e depois. Os itens marcados com (smoke) têm teste em `tests/memoria_regras.gd`.

| | Defeito | Antes | Depois |
|---|---|---|---|
| 1 | Todos sabem do crime que ninguém viu | vizinho acusa no dia seguinte, e 100 dias depois | ninguém sabe quem foi; acham o corpo em 6 h, a notícia leva de 2 a 4 dias; só desconfiam de quem foi visto por perto |
| 2 | O NPC erra o que você fez | 119 de 295 comentários trocados | 0 de 282 |
| 3 | Não lembra do que viveu com você | ajuda some após 20 conversas; morte, roubo e ajuda nunca comentados | retoma cada coisa uma vez; ajuda, roubo e morte comentados por 8 de 8 |
| 4 | O que acontece perto da vila não chega nela | o fato ia para Tharion | chega com quem viu (smoke) |
| 5 | Ninguém muda de assunto | 284 falas de rua, 2 frases; repete ao carregar | 236 falas, 8 frases; não repete; a reputação volta 1 ponto por dia (assassinato, 1 a cada 5 dias) |
| 6 | Quebrar promessa não custa nada | nada mudava | avisar custa 3 de confiança; sumir custa 8 e 3 de relação, e vira assunto (smoke) |
| 7 | Morto continua na vila | 41 de 3.120 falas de luto com o nome certo; 52 de 93 acontecimentos com mortos; líder morto segue líder | 3.120 de 3.120; 0 de 93; a vila ganha outro líder |
| 8 | O mundo só anda onde você está | 93 em Brasa, 1 a 5 nas outras | igual (item 8, depois dos casais) |
| 9 | Reencarnar não existe | não existe | igual (item 7, vidas) |
| 10 | Fato grave some | o juiz esquece com 601 fatos | não esquece |

O irmão em vila sem ligação nunca sabia da morte; agora sabe em 60 h.

## Missões
- Nenhuma missão usa fama, "a vila sabe" nem lembrança: o boato lento não mudou nenhuma.
- Abandonar missão agora pesa com quem pediu. Missão que falha pela história não conta como promessa quebrada. A da mina e a da Fenda continuam sem poder ser abandonadas.
- Quem é preciso para uma missão ativa ou por começar não morre em acontecimento do mundo. Morto não volta mais quando a missão começa.

## Para o agente de conversas
- `bank_world_reaction` cita "Tomas" e outros nomes que não existem. O código deixa essas falas de fora; trocar por `{about_name}`.
- `bank_village_talk`: 5 falas usam `{about_name}` no lugar do nome da vila ("{about_name} é poeira e sol", "Porto {about_name}...").
- 13 falas de "visita" nunca aparecem: nada grava esse fato.
- As 20 falas de `crime_unseen` misturam roubo com sumiço e ferido. Hoje só o roubo as usa.
- "morreu enquanto você tava fora" sai mesmo com o jogador na vila.
- Só 4 falas de luto e 8 de rua: vale escrever mais em `bank_lembranca` (marcas `mem` e `deed`). Contexto novo: `grieving`.
- "Sei não. Tomé vive mudando de lugar." é a resposta de quem ainda não soube da morte.

## Limites de hoje
- A reputação oficial, e com ela o tom de rival, muda para a vila toda na hora da denúncia.
- Videntes continuam sabendo de tudo.
- O líder substituto assume na hora.

## Custo, antes e depois (100 dias, 376 fatos na matriz)
| | Antes | Depois |
|---|---|---|
| Tick dos NPCs (4 por segundo) | 1,7 ms | 1,7 a 1,9 ms |
| Abrir conversa | 2,6 ms | 1,5 ms |
| O que um NPC sabe, primeira consulta | 0,15 ms | 0,95 ms; repetida na mesma hora, 0,002 ms |
| Virada do dia | 0,04 ms | 1,4 ms |
| Calcular os boatos, só ao carregar | não havia | cerca de 135 ms |
| Save, 30 e 100 dias | 1.073 e 1.641 KB | 1.072 e 1.581 KB |

O boato não roda por quadro: cada fato calcula o caminho uma vez (até 1 ms).
