# Continuidade dos moradores: ninguém surge na tela (código)

Regra do usuário (30/12, **segunda vez que pede**): "o spawn dos NPCs está fazendo um pop na tela, já falei que spawn é fora da tela. NPC x lugar:
saiu do meu campo de renderização -> fica congelado, última posição X; quando eu retornar, o algoritmo calcula, baseado no horário, tempo
que saí (exemplo 2h no jogo) e acontecimentos (morreu, por exemplo), e coloca ele em uma posição, **sendo proibido colocar no campo de visão**.
Dá a sensação de continuidade, diferente de quando entro em uma casa e o NPC está lá, vejo ele saindo, e quando saio na rua ele já está no
trabalho no outro lado da vila."

## Como está (`scenes/world/NpcManager.gd`)
- `_tick` apaga o nó e **não guarda onde a pessoa estava**; ao voltar, ela nasce no destino da rotina (`spawn_target`).
- `recent_exit` só cobre 30 s depois de sair de uma construção e põe a pessoa já adiantada no caminho (`come_out_from`), **mesmo que o ponto
  esteja na tela**: é um pop. Quem mora longe do trabalho leva mais de 30 s a pé, e aí aparece direto no destino.
- Quem tem `assento` aparece sentado na tela. Só a entrada pela rotina comum usa `_approach_start` (fora da tela).

## O que fazer
1. **Um lugar só que responde "onde esta pessoa está agora?"** (classe nova, por exemplo `scripts/npc/Paradeiro.gd`): guarda, ao sumir o nó e ao entrar
   ou sair de construção, `{pos, dentro de qual casa, hora absoluta}`; na volta, calcula: parte da última posição conhecida (ou do lugar do bloco
   anterior, se passou mais de um bloco), anda pelo caminho real na velocidade dela pelo tempo decorrido, e dá a posição no meio do caminho ou o
   destino. Nunca salta: o tempo é sempre o de andar. Pouco tempo fora = quase no mesmo lugar, na mesma atividade.
2. **Acontecimentos mandam**: morto, caído, preso, ferido, viajando (missão, estrada, carroça, visita), foi embora.
3. **Proibido nascer no campo de visão** (com folga de `SCREEN_SPAWN_PAD`), sem exceção no meio do jogo. Se a posição calculada cai na tela,
   nasce no ponto do próprio caminho logo antes de entrar nela e entra andando; se não há caminho por fora da tela, ou sai pela porta de uma construção
   que esteja à vista (abrindo a porta, do começo, não adiantado), ou espera. Sumir na tela também é proibido: só pela porta ou fora da vista.
4. **Tela escura é a única hora de montar a cena**: entrar no mundo, sair de construção, teleporte, dormir, viagem de carroça. Ali todos são
   postos onde o cálculo diz, inclusive na tela, **antes** de clarear, e a porta só clareia com a cena pronta (sem esperar mais de ~0,5 s).
   Quem o jogador viu sair da casa tem de estar na rua, a poucos passos da porta, andando para o destino.
5. O mesmo ao contrário: quem entrou numa casa na rua aparece lá dentro se o jogador entra atrás; quem ainda está a caminho chega depois pela porta.
6. Guardar as últimas posições de quem foi visto há pouco no save (poucos, com limite), para abrir o jogo na mesma cena. O mundo continua parado
   com o jogo fechado.
7. Bichos e criaturas: conferir e aplicar a mesma proibição de surgir ou sumir na tela.

## Provar
Parte nova de teste `continuidade`, medindo **a cada quadro** em Brasa, andando, entrando e saindo de casas por vários minutos simulados, em horas de
troca de rotina: zero nascimentos e zero sumiços dentro da tela fora de tela escura ou porta. Mais os casos do usuário: (a) vê alguém sair da
casa, sai atrás e a pessoa está perto da porta; (b) volta depois de 2 h de jogo e a pessoa está onde deveria; (c) volta depois de 10 s e está no mesmo lugar;
(d) morreu no meio: não volta. Medir o tempo por quadro com a vila cheia (Tharion) antes e depois: não pode piorar.
Rodar junto: `favores marcas chamada mina amanda carroca smoke-npcs smoke-missoes smoke-mundo smoke-povos-vida`.
Documento curto `docs/systems/CONTINUIDADE.md`; resumo `docs/agentes/resumos/continuidade.md`. As rotinas novas (`TAREFA_ROTINAS.md`) vêm **depois**, em cima disto.
