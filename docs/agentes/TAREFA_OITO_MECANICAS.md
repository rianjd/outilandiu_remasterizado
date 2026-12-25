# As 8 mecânicas que faltavam nos 100 pontos

Usuário (23/12): "8 que nao funcionam, gostei das mecanicas, add ao jogo". Todas as 8 entram. Vêm antes das falas por espécie (parte 3), que vão citá-las.

## Regras
- Antes do código, acrescente em `docs/systems/RELACOES_NO_JOGO.md` o que cada uma grava em `WorldMemory` e `PlayerLog`, com testemunhas e alcance, e como os NPCs ficam sabendo e reagem.
- Cada mecânica é do MUNDO, por dado: funciona com qualquer povo, item ou lugar que os dados apontem. O povo do ponto original só reage mais forte. Nenhum `if` por espécie.
- Reaproveite o que existe (ações do jogador, interagíveis, inventário, balão, legenda, loja, diário). Nada de menu novo se a conversa ou o interagir resolvem.
- Arte: só peça que já existe no projeto (veja `tools/world/ruas_modelos.json`, `modelos.json`, `images/pack`). O que precisar de arte nova: use a peça mais próxima e liste no relatório; não desenhe.
- Mapa: não regere o continente. Lugares saem dos dados (vilas, ruas, pontos), postos em tempo de execução ou em arquivo de dado próprio, nunca sobre rua, casa ou água.
- Save antigo abre igual. O mundo não anda com o jogo fechado. Missão nunca fica bloqueada. Ninguém explica o Fluxo.

## As mecânicas
1. **Pechinchar (19).** Na loja, pedir desconto num item. O resultado sai da relação, do ofício e do povo de quem vende: aceita, faz contraproposta, recusa ou se ofende e sobe o preço (mestre de ofício; o anão explica cada moeda). Uma tentativa por item por dia. Sem dado escondido: a reação dá pista da próxima.
2. **Recado (38, e a parte de recado do 95).** Um morador pede para levar uma notícia a alguém que ele conhece de verdade (`lacos.json`), às vezes com uma parte ruim. Na entrega o jogador escolhe: contar tudo, esconder a parte ruim, mudar ou não entregar. Quem recebe reage na hora; se descobrir depois, a confiança cai, com fofoca. Entregar inteiro vale mais com vultari. Não vira tarefa no diário: só anotação, como as missões implícitas.
3. **Água na estrada (44).** O jogador enche um recipiente em poço, rio ou fonte. Na estrada aparece, às vezes, viajante parado e com sede (gente do mundo, não criatura; um por vez, longe de vila, sem nascer à vista da câmera). Dar água é um feito que o povo dele fica sabendo ao chegar; passar direto só é notado se ele viu.
4. **Túmulo e oferenda (61).** Lugares de túmulo com oferendas em cima. Dá para olhar o nome, deixar algo, ou pegar o que está lá. Pegar é roubo de morto: pesa com quem viu, e muito com cinzento. Deixar algo ou dizer o nome conta a favor. "Rir" vira: correr, lutar ou soltar feitiço ali perto. Use mortos que já existem nos dados ou os acontecimentos da lore; e o herói morto do jogador, se o registro já guardar isso.
5. **Bater no metal (80).** O jogador responde uma batida curta (2 a 4 toques, forte ou fraco) no metal mais perto: bigorna, sino, poste ou panela. É ouvir e repetir, sem barra na tela, com tolerância folgada e uma pista na legenda para quem joga sem som. Acertar cumprimenta o ferrugem do jeito dele; errar vira graça, não punição. Só som que o projeto já tem.
6. **Carregar junto (86).** Um morador leva carga pesada entre dois lugares do trabalho dele. O jogador pega do outro lado e anda junto, devagar, até o destino. Largar no meio é permitido; largar de propósito é notado. Ajudar rende afeição e uma conversa no caminho. Usa o andar da `NavAgent`, sem atravessar ninguém.
7. **O nome no frasco (98).** Quem souber a verdade da febre (`provas`: `nome_no_frasco`) pode levá-la a quem faz os rótulos em Limoeiro e pedir que o nome certo entre. Precisa de confiança de um âmbaro e de quem confirme. Consequência que fica no mundo: o frasco passa a trazer os dois nomes, o sibilante passa a cumprimentar (respeitando o teto), e parte dos âmbaros não gosta. Não vira missão listada.
8. **Calendário (99).** O mundo conta dias (salvo no save; save antigo começa no dia 1). Datas por dado em `data/world/calendario.json`: a primeira é o aniversário da Noite da Água, quando Tharion apaga as luzes da praça, cada povo diz o seu número de mortos e os cinzentos não discutem. O diário mostra o dia. Avise um dia antes por comentário de NPC. Já decidido pelo usuário: lua cheia a cada 8 dias; exponha a fase no calendário para outros sistemas usarem, sem criar efeito novo agora.

## Conferir
Teste novo por mecânica no smoke (caminho bom, caminho ruim, o que gravou, NPC que reagiu, save e recarga), `check_dados.py` e `check_dialogos.py` em 0, Smoke, Capital e Mundo sem FAIL novo. Fotos na tela das 8 (janela fora da área visível, nunca `--headless`). Atualize a tabela dos 100 pontos. Commit por mecânica. Se uma ficar ruim de jogar, diga qual e por quê, em vez de entregar pela metade.
