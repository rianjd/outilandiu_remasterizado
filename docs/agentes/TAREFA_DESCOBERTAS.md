# TRILHA DA CURIOSIDADE: descobrir, perguntar, ir atrás (usuário, 2026-12-25)
**Quem faz:** `codigo` (Sonnet): plano, mecânica, testes. `historia` (Sonnet): anotações, falas e lendas. Coordenador (Opus): aprova o plano antes do código e revisa a conversa no jogo.
Leia antes: `REGRAS.md`, `docs/systems/NPC_DIALOGUE_SYSTEM.md`, `scripts/world/Discovery.gd`, `data/world/descobertas.json`, `data/dialogue/assuntos.json`, `DialogueFlow._perguntas`, `scenes/ui/QuestJournal.gd` (aba Achados), `PlayerLog.gd`.

## O pedido, nas palavras dele
"Quando passo na frente de um sapo de fluxo: Descobriu sapo bla bla bla, e aí posso comentar ou falar sobre isso com NPCs, talvez algum me diga sobre um rio brilhante de uma lenda, aí descubro do rio, posso ir procurar ou perguntar do rio, aí perguntando alguém me conta, tipo um curandeiro, aí indo até lá começa uma missão secundária qualquer. Não todas nesse layout, mas tô te dando a ideia da ocasionalidade. Missão não começa em diálogo normalmente, mas pode gerar dúvida no player em anotação e ele pode ir atrás por vontade ou curiosidade."

## O que isso quer dizer
1. **Ver já é descobrir.** Criatura, lugar ou coisa estranha que entra na tela perto do jogador, na primeira vez, vira descoberta: aviso curto ("Descobriu: Sapo do brejo") e uma anotação na voz dele, que termina em dúvida, não em tarefa.
2. **Descoberta vira conversa.** O que ele descobriu aparece, às vezes, como comentário ou pergunta. Quem sabe responder depende de ofício, povo e cidade; quem não sabe diz algo de gente que não sabe. Nunca a mesma pergunta em todo NPC.
3. **Resposta abre outra ponta.** Uma pessoa certa liga aquilo a uma lenda ou lugar ("lembra o rio que brilha"). A ponta nova também entra nas anotações e pode ser perguntada.
4. **Dá para pular etapas.** Quem anda pelo mapa acha o rio sem perguntar a ninguém. A ordem não importa e nada trava.
5. **A missão começa no lugar,** pelo que se vê ou se faz ali, quase nunca no diálogo. Conversa dá dúvida, direção ou lenda.
6. **Ocasional.** Nem toda descoberta leva a algo; muitas só rendem uma boa resposta. As correntes têm formas e tamanhos diferentes (criatura para lenda para lugar; objeto para pessoa; boato para criatura; lugar para nada, por enquanto).
7. O diário nunca diz "vá", "fale com" ou "objetivo". Só o que ele viu, ouviu e não entendeu.

## Regras
- Usar o que existe: `Discovery`, `assuntos.json`, `knows`, `triggers` de missão. Dado, não código: descoberta nova é uma linha.
- Não misturar com a trilha do Fluxo: ver um sapo não acende os marcos do Fluxo nem explica nada. As duas podem se cruzar em uma resposta.
- Aviso discreto, na legenda ou no canto; nunca pausa o jogo, e não empilha quando há muita coisa nova na tela.
- Ver de verdade: perto, na tela, sem parede no meio, por um instante. No escuro da mina, só com luz.
- `PlayerLog` guarda o que viu e onde; `WorldMemory`, que perguntou de tal coisa a tal pessoa. Outro morador pode comentar.
- Reencarnação: segue a regra de hoje, em que o que ele sabe fica. Save antigo abre, e o que já foi visto não dispara tudo de uma vez.

## Etapas
1. **Plano de uma página, sem código:** formato do dado, o que muda em cada arquivo, o que grava, como o acaso escolhe quem puxa o quê e quando, e três correntes de exemplo com formas diferentes. A primeira é a do sapo e do rio brilhante. **PARE: o coordenador revisa.**
2. Mecânica com a corrente do sapo inteira, do encontro até a missão começar no rio, e testes. Vídeo curto do jogo. **PARE para o OK do usuário.**
3. `historia`: descobertas das criaturas e lugares que já existem, em lotes.

## Etapa 1 revisada pelo coordenador em 25/12: plano aceito
Plano: `docs/agentes/PLANO_DESCOBERTAS.md`. Valem as quatro recomendações dele. Ajustes:
1. O `retoma` (alguém puxa por acaso o que o jogador já descobriu) é parte do pedido, não um extra: entra na etapa 2, com teste.
2. Conte no teste quantas vezes a pergunta aparece de verdade no menu, falando com 30 moradores de vilas diferentes. Se quem sabe responder não a mostrar sempre, reserve uma vaga.
3. A missão começa na margem mesmo para quem chega sem ter visto o aviso; de dia a margem mostra o pote, mas a água só acende à noite.
4. Quem descobre várias coisas numa caminhada recebe um aviso por vez, e nenhum durante luta: guarda e mostra depois.
5. As falas do plano são provisórias: o `historia` reescreve.
Ordem: `historia` (dados do sapo e a missão curta) → `codigo` (etapa 2) → `arte` (luz na água) → vídeo para o usuário.
