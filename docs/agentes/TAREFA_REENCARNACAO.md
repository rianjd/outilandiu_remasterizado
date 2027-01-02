# REENCARNAR NO MODO ??? (ideia central do modo; o usuário pôs na fila em 24/12)
Leia antes: `REGRAS.md`, no `docs/TODO_ANTIGO.md` as seções "Modos de jogo" e "Nascimento no modo ???", e `docs/systems/RELACOES_NO_JOGO.md`. Exceção às regras: pode editar `data/dialogue` e `data/world`.

## Como está (conferido em 24/12)
- `Player.die()` só mostra "Você morreu...", espera 3 s e devolve o jogador ao ponto de nascimento. Ninguém morre de verdade, em modo nenhum.
- `scripts/world/Rebirth.gd`, `renasce(mgr)`, está pronto: guarda a vida passada em `world_flags.vidas`, soma `GameData.life`, apaga relação, confiança e reputação, e passa os feitos para "outra_vida". **Ninguém chama.**
- `CharacterCreator.gd` já faz a roleta do nascimento, com as chances em `data/world/nascimentos.json`.
- As cruzes dos túmulos já leem as vidas passadas (`scenes/world/Tumulo.gd`).

## O que o usuário decidiu
- No ???, morrer é definitivo e reencarnar é obrigatório: espécie, cidade e elemento sorteados. Reencarnações ilimitadas.
- Memória não é reconhecimento: o jogador lembra, os NPCs não. O mundo não reinicia.
- A vila fala do herói morto. Os itens dele ficam com moradores: o jogador pergunta onde foi parar cada coisa. Alguns somem para sempre.
- Arcade não tem reencarnação: morrer continua como hoje.
- O mundo não anda com o jogo fechado. Ninguém explica o Fluxo.

## MUDOU em 25/12: a voz do mundo explica por que se renasce (usuário, ao ver as fotos)
"a reencarnação tem que explicar porque aparece, tipo um efeito de fluxo, te explicando como uma voz do mundo falando que o fluxo não se desfaz, ele se transforma e você escolhe reviver, aí quando renasce seu personagem fala que lembra de tudo por algum motivo que você não sabe."

Isto vale mais que o "Ninguém explica o Fluxo" acima, mas só para a voz e só nesta frase: NPC continua sem saber, e a voz não fala de totens, de rede nem diz por que ele lembra.

**Ordem:** queda → o corpo se desfaz em Fluxo → escuro com o Fluxo se movendo → resumo da vida → a voz → a escolha → roleta (o Fluxo toma a forma sorteada) → vida nova → o personagem fala.

**Voz, 1ª morte** (texto na tela escura, uma linha por vez, dá para adiantar; nunca em balão):
1. "Acabou. Pode soltar."
2. "O que vivia em você é Fluxo."
3. "O Fluxo não se desfaz. Ele se transforma."
4. "Já foi rio, bicho, pedra. Já foi você."
5. "Quer ser de novo?"

Botões: **Reviver** e **Ainda não**. "Ainda não": a voz diz "O escuro espera." e volta ao menu; "Continuar" abre de novo na escolha. Nunca devolve a vida antiga.

**Voz, da 2ª em diante** (curta, variando pelo número de vidas): "Você de novo." / "Nada se perdeu. Só mudou." / "Outra forma, então?"

**O personagem, ao renascer** (balão de pensamento do jogador, com pausa entre as falas, sem travar o controle):
- 1ª vez: "Estas mãos... não são as minhas." / "Eu era {nome}. Caí em {lugar}. Eu lembro de tudo." / "Por que eu lembro?"
- depois: "De novo." / "Lembro de {nome}. Lembro de todos." / "Ninguém devia lembrar."

**Descoberta:** ouvir a voz conta como primeiro contato com o Fluxo (`fluxo_descoberto`, "manifestação"), pelo sistema de `descobertas.json`. Proposta nossa: dizer ao usuário.

## O que fazer
1. **Antes do código**, escreva em `docs/systems/` o que a morte grava em `PlayerLog` e `WorldMemory`, quem fica sabendo e como reage.
2. Morte no ???: queda, tela escurece, a vida que acabou em poucas linhas (nome, dias, o que fez de marcante), roleta, vida nova no mesmo mundo. O modo decide por dado, num lugar só.
3. Salvar no meio não pode dar atalho nem estragar: fechar o jogo durante a morte volta à roleta, nunca à vida antiga nem a um save sem dono. **Save antigo sem modo gravado continua voltando ao ponto de nascimento**: o personagem de ninguém morre de vez por surpresa.
4. O que era do morto: bolsa e equipamento vão para moradores de perto de onde ele caiu (testemunha primeiro) e uma parte some. Item de que uma missão precisa nunca some. Perguntar pelo item usa os assuntos que já existem, sem sistema novo de conversa.
5. Missão em andamento da vida passada: decida por dado o que continua no mundo e o que fecha; nenhuma pode ficar presa.
6. Túmulo com o nome dele na cidade onde morreu.

## Proposta para o usuário (não codificar antes do OK)
~~Lista curta de consequências, mais duras a cada reencarnação.~~ Descartada em 28/12: "só aleatório mesmo". Fica só o sorteio.

## Conferir
Testes: morrer no ??? e renascer, três vidas seguidas, morrer no Arcade, fechar no meio da morte, save antigo, item de missão, túmulo. Smoke sem FAIL.
PARE e mostre um vídeo ou fotos da morte e do renascimento antes de juntar na `main`.
