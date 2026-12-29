# "Pedra em branco", missão refeita (para aprovar) — DESLIGADA, a atual segue no jogo

## Em 5 linhas
Ivo Sarmento, 22, tocava uma balsa de cabo. Na cheia, Tadeu Farias pagou em dobro para o filho Nico atravessar atrás de curandeiro.
Ivo avisou uma vez que a água estava alta, aceitou (o dobro era o ano da irmã na costureira), e o cabo prendeu.
Cortou a corda para a balsa não virar. Virou igual, e o menino não saiu. Ivo fugiu e morreu de cansaço em Ravendell.
Tadeu o segue: quer ouvir que foi Ivo quem matou, porque fui-eu-que-mandei ele não aguenta. Rosa, a irmã, também o procura.

## Passo a passo (nenhum é mandado; ordem livre)
1. Cova: trouxa (nome na gola, passagem até o fim da linha; ele desceu antes).
2. Corpo na Ashel: palmas queimadas de corda. Caminhos: olhar o corpo, ou perguntar a ela.
3. Quarto do Murk: tábua solta com a carta, a corda cortada e 30 moedas. Caminhos: achar sozinho, ou o Murk deixa escapar.
4. Acampamento na estrada: Tadeu. Espiar, conversar, mentir ("seguiu para o porto"), mostrar a carta ou bater. Nunca morre.
5. Pedra: verdadeiro (só depois do nome), inventado ou lisa (desde o começo, sem saber de nada). Pelo Gris ou riscando você mesmo.
6. Três dias depois chega o que a pedra chamou.

## Caminhos e o que muda no mundo
| Pedra | Antes, no acampamento | Depois | Fica no mundo |
|---|---|---|---|
| verdadeira | mostrou a carta | Uma vez bastava | nó de corda na pedra, Tadeu volta para casa |
| verdadeira | bateu | A pedra partida (de noite) | pedra em dois; Gris faz outra, baixa |
| verdadeira | mentiu (porto) | No porto errado | notícia: homem pergunta por balseiro no porto |
| verdadeira | nada | Tadeu acha a pedra e torce o braço do Gris | Gris ferido; então: carta (paz), bater (Em cima do túmulo: má fama em Ravendell) ou 2 dias sem agir (pedra partida) |
| inventada | — | Chega Rosa. Contar ou dar a carta: Os dois nomes | pedra com dois nomes, Rosa fica, dá um vidro de remédio |
| inventada | — | Negar ou esperar: Próxima parada | Rosa segue viagem perguntando |
| lisa | carta antes não muda quem vem | Chegam os dois e perguntam a você | ver abaixo |
| lisa | — | contar aos dois (precisa da carta): o pai pede o ponteiro | nome na pedra, nó de corda, Rosa fica |
| lisa | — | só à irmã | um "I" atrás da pedra, Rosa fica |
| lisa | — | só ao pai | Tadeu sossega, Rosa segue |
| lisa | — | a ninguém | pedra lisa para sempre |

Se bateu ou mentiu cedo, Tadeu não chega (só Rosa). Se bateu, ela conta que viu um homem que apanhou e pergunta "foi você?".
Se a carta já convenceu o pai, ela diz que ele mandou vir "sem pressa".

## Nomes novos
Tadeu Farias (pai), Nico (filho, só citado), Rosa Sarmento (irmã). Já existiam: Ivo Sarmento, Amaro da Estrada.

## Falas principais (texto exato)
- Tadeu, no fogo: "Café eu tenho um só. Caneca, duas. Trouxe duas sem pensar."
- Tadeu: "Meu filho entrou na balsa dele e não saiu do outro lado. Acharam a corda cortada. Quero que ele me diga, olhando para mim, que cortou."
- Tadeu, ouvindo a carta: "... Disse que a água estava alta. Disse. Eu ouvi e botei mais moeda na mão dele. A mulher ardia em febre e eu mandei o menino. Fui eu que mandei."
- Carta de Ivo (legenda): "O homem pagou em dobro para o menino passar na cheia. Eu disse que a água estava alta. Disse uma vez só, porque o dobro era o teu ano na costureira. Devia ter dito duas."
- Ashel: "E as palmas! Queimadas de corda, as duas, de um puxão só. Ele fechava a mão para eu não ver, já sem saber de nada."
- Murk: "Hóspede meu não deixa nada. Deixa esquecido. A terceira tábua, perto da janela, está fazendo um barulho novo. Eu não ouvi."
- Gris, braço torcido: "Perguntou quem riscou. Eu disse que fui eu, para não dizer outro. Torceu o braço até o fim da resposta. Ainda não dei o fim."
- Tadeu, na cova: "Acabou para ele. Deitaram com nome e tudo. O meu, a água não devolveu. Cadê a pedra do meu?"
- Rosa: "Costurei o nome na gola dele, ele disse que era coisa de criança, e usou."
- Rosa, carta: "A letra piora no fim, sempre piorava. O ano na costureira... Burro. Eu já sei costurar. Fiz a gola."

## Inventado além do pedido (decidir)
Ivo balseiro; o nome Nico; a mãe com febre; o braço do Gris; "I" atrás da pedra; Rosa costureira.
A xícara morna continua solta (descoberta à parte), sem mudança.

---
## Para `codigo` (dados prontos em `data/quests/pedra_em_branco_nova.json`; visitantes em `data/world/events.json`)
1. Visitante com `missao` (pedido em `missao_forte_rubro.md`), lendo também `id`, `at`+`off`, `age` numérico; `when` reavaliado (sai quando deixa de passar); Tadeu e Rosa juntos (hoje um por vez). Tadeu nunca morre.
2. Interação com `when` (condição): sem isso as três pedras continuam clicáveis depois de uma escolha, e `gravar_nome` não some.
3. PlayerLog `hit_npc` {npc} quando o jogador bate num morador (objetivo `event`). Ver que a briga no acampamento, sem testemunha, não vira fama em toda vila.
4. Ferir o Gris de verdade a partir de `gris_ferido` (hoje só fala).
5. Dinheiro negativo (dar as 30 a Rosa): toast sai "+-30" e não confere saldo.
6. `building: work:estalajadeiro/curandeira`: conferir ponto dentro (sem `spot`) e com o NPC morto. Conferir chão do acampamento [-1500,520] e da cova.
7. Ao ligar: tirar a antiga de `_ativas.json` (flags das três pedras são as mesmas; save com a antiga em andamento precisa abrir). Teste no molde de `tests/pedra_missao.gd`.
8. Vitória/pancada em `ravendell_pancada_tumulo` não mexe em reputação sozinha: decidir o valor.
9. Fim no tempo (72 h/48 h) usa `watch`: conferir que é reavaliado sem ação do jogador.

## Para `arte` (compor com o pack, prévia antes)
- Acampamento: fogueira com chaleira e duas canecas, manta/saco de dormir, mochila, boné de criança, toco para sentar, moita/pedra para espiar (~96x64).
- Quarto: tábua solta; carta, pedaço de corda cortada e saquinho (16x16).
- Cemitério: pedra com nó de corda; pedra partida; pedra com dois nomes; pedra com "I" atrás (variações de `pecas_ravendell.py`, com linhas em `cenario.json` para `pedra_no_de_corda`, `pedra_ivo_quebrada`, `pedra_dois_nomes`, `pedra_letra`).
- Tadeu (humano ~44) e Rosa (~19): corpo humano do jogo; braço do Gris em tipoia, opcional.

---
## Conversas e a xícara (branch `dicas_cova`, 29/12; texto corrido em `cova_falas.md`)
Feito, só dados: conversas em árvore (Gris, Ashel, Murk, Tadeu, Rosa, líder), comentário da escolha (tópicos `opens`), `cova_aberta` e
`xicara_do_viajante` por pedra, xícara como objeto na estalagem (`xicara_ivo*`, nas três esperas), dica nova, dúvida `xicara_e_pedra`.
`sobre` da missão agora é morto/enterro. `python3 -B tools/check_dialogos.py` e `check_dados.py` em 0.
`tools/testes.py cova`: 134 OK, 3 FAIL de propósito (`_dicas`, "some quando não há mais o que achar"): agora sobra a dica da xícara.
Não jogado: ver a xícara dentro da estalagem, as horas, a dúvida no diário.

### Para `codigo`
1. Objeto de missão dentro de casa some quando a missão acaba (`QuestSystem.interacts_in` só olha as ativas): a xícara precisa continuar
   depois do fim (o dado `"while": "sempre"` já está no `xicara_ivo_paz`).
2. `fim_paz`: a xícara cheia e fria é do **dia seguinte**; hoje vale assim que `tadeu_paz` liga.
3. Horas: noite é `hour_min 19`, manhã é `hour_max 12` (entre 12 h e 19 h não há xícara). O desenho não se atualiza se a hora vira com o jogador dentro.
4. Cadeira (puxada; virada para a porta na pedra lisa) e mesa: não há objeto. A xícara usa o ícone `caneca` no lugar padrão da casa; falta um `spot` próprio.
5. Atualizar as 3 checagens de `tests/cova_missao.gd` `_dicas` (depois de `tadeu_enganado`, esperar a dica da xícara, ou ensinar `xicara_ivo_vista` antes).
6. Depois de `fim_irma_sabe` a pedra tem os dois nomes, mas a xícara segue a regra do nome inventado (decisão a confirmar).

---
## Profundidade (29/12; texto corrido em `cova_profundidade.md`)
Só dados: 5 pontos para olhar (`marcas_cova`, `pao_ivo`, `riscos_murk`, `vela_ivo`, `flor_cova`), 3 anotações que juntam duas,
9 perguntas novas, conversas de gente parada (2 com a cova aberta, 3 por pedra), agendas, falas soltas por fase, boato em Brasa.

### Para `codigo` / `arte` (e o que se vê sem isso)
1. Pontos sem desenho: só aparece o rótulo ao chegar perto. Falta peça de pegadas, pão no pano, riscos, pires com cera, muda (`arte`).
2. Riscos e vela usam os lugares "seat" e "bed" da estalagem: conferir na tela se não caem sobre a xícara ou um móvel.
3. Agendas só valem com a missão ativa: depois do fim o Gris volta à rotina comum; a mudança fica só nas falas.
4. Não há dormir na estalagem: o "quarto do morto" é só pergunta ao Murk.
5. Não há criança no jogo: Tio Liso só é citado por adulto. A família não desvia o caminho na tela, só fala.
6. A guarda não vê quando se mexe na trouxa; a Bruma repara no nó quando o jogador passa, das 9 às 17.
7. Falas soltas usam `chance` e saem também como cumprimento na conversa; conferir a frequência jogando.

### Inventado (decidir)
Gris vai descalço (é ele também que planta a muda, segredo que já estava na ficha dele); Murk conta dias numa mesa que trouxe;
crianças do lenhador ("Tio Liso"); Brasa como vila do boato; o meio pão ficou na trouxa (o quarto já não tinha como guardá-lo).
