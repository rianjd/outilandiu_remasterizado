# RELAÇÕES: como cada espécie trata as outras, e falas por espécie (pedido do usuário, "muito importante")

Leia antes: `REGRAS.md` (mesma pasta). **Exceção às regras: você PODE editar `data/dialogue`, `data/npcs`, `data/quests`, `data/world` e `docs/lore`.** Sem arte.

## O que o usuário pediu (palavras dele)
"RELAÇÕES PADRAO ENTRE ESPECIE. quase qualquer relação interpessoal pode ser melhorada, mas algumas especies nao se batem; alguma especies sao hostis com forasteiros; algumas só preconceituosas; algumas muito amigaveis; algumas nem falam, pois sao mais rusticas; algumas sao tao elementares que nem se comunicam com mortais; e muito mais coisas e conexoes que voce vai inventar. Atualmente só existem falas por profissao, e nao por especie tambem, entao esse agente vai trabalhar nisso tambem. Esse agente vai unificar as especies na lore de maneira que um humano sabe falar de um vultari com desprezo."

## Parte 1: a lore e a tabela (faça, dê commit e PARE com o relatório da parte 1)
1. Leia `docs/lore/RACAS_E_POVOS.md` inteiro e só os trechos de espécies das duas Bíblias (`grep`). As 25 espécies são as de `data/world/especies.json`; quem mora onde está em `data/world/nascimentos.json` (cada cidade tem uma espécie só; na capital Tharion moram todas as não hostis).
2. Para cada espécie, um **temperamento** (como trata qualquer forasteiro): por exemplo hostil, desconfiado, preconceituoso, indiferente, cortês, muito amigável, rústico (não fala: gesto, grunhido, troca de objeto), elemental (não se comunica com mortais). Invente mais se precisar, mas cada temperamento é DADO (alcance, o que muda, o que destrava), nunca um caso no código.
3. Para cada par **com direção** (A sobre B pode diferir de B sobre A; 25×25, o que não estiver escrito cai no temperamento de A): valor inicial, tom (desprezo, medo, inveja, gratidão, rivalidade, dívida, saudade, reverência, pena, comércio...), **o porquê** (fato histórico, em uma frase) e se tem **teto** (os poucos pares que "não se batem": melhoram até certo ponto, não até amizade). Dado pelo usuário e fixo: **humano fala de vultari com desprezo**.
4. As razões formam uma história só: poucos acontecimentos grandes (guerra, rio represado, peste, pacto, tributo, fuga da Ruptura) que várias espécies lembram, **cada uma do seu lado**. Encaixe na linha do tempo que a lore já tem; não contradiga nada (procure antes) e **não explique o Fluxo**: ninguém o entende.
5. Escreva em `docs/lore/RELACOES_ENTRE_POVOS.md` (texto) e em `data/world/relacoes.json` (dado lido pelo jogo). Gere também `/home/cda/.cache/outilandiu-backup/previas_23/relacoes.png`: grade 25×25 colorida por valor, nomes legíveis, para o usuário ver no celular.
6. Coerência com o que existe: laços de `data/world/lacos.json` entre espécies diferentes (cerca de 50 "amigo") ficam, e a amizade vira exceção pessoal que a fala pode notar. Se uma espécie não fala ou é hostil e tem líder, loja ou missão na cidade dela, diga como o jogador ainda avança (intérprete, presente, feito, alguém da mesma espécie): **nenhuma missão pode ficar impossível**.

## Parte 2: no jogo
1. **Antes do código, decida e escreva no relatório o que grava em `WorldMemory` e `PlayerLog`** e como os NPCs reagem. O mundo não avança com o jogo fechado.
2. Afeição inicial do NPC = temperamento da espécie dele + par (espécie dele, espécie do jogador) + o que já existe (reputação, feitos). UMA função, um lugar. Mesma espécie não é forasteiro. A cidade inteira melhora devagar com os feitos do jogador; a pessoa melhora mais rápido que o povo; respeite o teto do par. Reencarnar em outra espécie muda como tratam o jogador (a memória do povo sobre o morto continua como hoje).
3. O que a relação muda, por dado: cumprimento, assuntos liberados, preço, recusa de serviço, aviso para ir embora, guarda seguindo, expulsão e ataque só depois de aviso claro. Quem nasce numa cidade nunca é atacado nela sem ter feito nada.
4. NPC com NPC: na capital, conversas e reações entre espécies seguem a tabela.
5. Save antigo abre igual, sem quebrar.

## Parte 3: falas
1. Hoje as falas dependem de profissão. Acrescente a **espécie de quem fala** e a **espécie de quem ouve** como condições do banco, do mesmo jeito que profissão já funciona (a mais específica vence; sem casos especiais no código).
2. **Voz de cada espécie** (vocabulário, ritmo, o que preza, do que tem medo, como xinga), curta, no documento de lore. Falas por espécie: cumprimento a estranho, a conhecido, à mesma espécie, a espécie malquista; despedida; recusa; comentário de tempo e lugar.
3. **"O que você acha dos <povo>?"**: assunto novo. Todo NPC sabe opinar sobre os povos que conhece, com o tom e o porquê da tabela; a opinião muda se ele tem amigo daquele povo ou se o jogador provou o contrário. O jogador só pergunta de povos que já viu ou de que ouviu falar.
4. Rústicos e elementais: legenda de gesto ou som, sem balão de fala comum (objeto e narração vão em legenda no rodapé; balão é de NPC).
5. Português do Brasil, falas curtas (até 90 caracteres), sem frase genérica, sem repetir. Preconceito é da personagem, dentro da fantasia: nada que lembre insulto a grupo humano real.

## Conferir
`tools/check_dados.py` e `tools/check_dialogos.py` em 0 (acrescente: toda espécie com temperamento e voz; todo par com razão; nenhuma espécie sem fala; nenhuma missão bloqueada pela relação). `rodar.sh smoke` sem FAIL, com testes novos de: valor inicial por par, teto, melhora, mesma espécie, save antigo.
Leia pouco: consulte com `graphify query`, `grep` e `jq`, imprima totais, nunca um banco inteiro. Commit por parte.

## Depois da parte 1 (23/12, usuário)
Grade aprovada. Ele quer cerca de 100 pontos, não 5: `docs/lore/CEM_PONTOS_DOS_POVOS.md`. Nas partes 2 e 3 eles viram dado (o que ofende, o que conquista, o que não conta), lido por uma regra só, sem caso por povo no código.
