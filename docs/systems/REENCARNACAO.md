# Morrer e renascer no modo ???

Quem morre no ??? não volta: cai, o corpo se desfaz em Fluxo, a vida que acabou aparece em poucas linhas, uma voz diz por que ainda
não acabou, ele escolhe reviver, o Fluxo toma outra forma e o jogador acorda no MESMO mundo, que não o reconhece. No Arcade, morrer continua como sempre foi.

| Arquivo | Papel |
|---|---|
| `data/world/nascimentos.json` `modos[].morte` | `renasce` ou `volta`: a única coisa que decide |
| `data/world/morte.json` | números: o que some, quantos ficam com as coisas, o que cada missão faz, o que entra no resumo |
| `data/dialogue/outra_vida.json` | todas as falas: a tela, o jogador, e a voz de cada povo |
| `scripts/world/Rebirth.gd` | a ordem da morte, o esquecimento, a vida nova, a cova |
| `scripts/world/Heranca.gd` | o que era do morto e com quem está |
| `scripts/npc/DialogueHeranca.gd` | falar do morto, perguntar por um item, pedir, comprar, trocar, provar |
| `scenes/ui/DeathScreen.gd` | a tela: resumo, voz, escolha e roleta |
| `scenes/effects/Fluxo.gd`, `shaders/fluxo_*.gdshader` | o Fluxo que se vê: o corpo que se desfaz, o escuro vivo, a forma que nasce |

## Quem pode morrer de vez

A regra é copiada do modo para o save quando o personagem nasce (`GameData.death_rule`, no save `death_rule`). **Save sem esse
campo vale `volta`**, tenha ou não um modo gravado: antes disso, abrir e salvar um save antigo já carimbava "???" nele, então o
modo sozinho não prova que o jogador escolheu uma vida só. Ninguém que já existia morre de vez.

## A ordem, tudo no mesmo quadro da queda

1. `player_down`, como já era.
2. A bolsa e o equipamento são repartidos (`Heranca.reparte`) e a cova é escolhida.
3. `vida_acabou` e um `herdou` por pessoa entram na matriz.
4. Missão em andamento: `morte.json` `missoes_fecham`.
5. `Rebirth.renasce`: a vida vai para `world_flags.vidas`, `GameData.life` soma 1, o mundo esquece.
6. A vida nova é sorteada **já aqui** e guardada em `GameData.between_lives`.
7. O save é gravado.

Fechar o jogo em qualquer ponto depois disso (queda, resumo, voz, escolha, roleta, nome) leva outra vez à escolha, e a roleta para no
mesmo lugar: não dá para fechar até sair um nascimento melhor. Quem fechou antes de ouvir a voz até o fim passa pelo resumo e por ela
primeiro (`between_lives.ouviu`); quem já ouviu abre direto na escolha. Enquanto `between_lives` tem algo, `capture_from` não lê o boneco caído:
salvar por outro caminho não ressuscita ninguém. O mundo fica parado enquanto a tela está aberta.

## A voz e a escolha

queda → o corpo se desfaz em Fluxo → escuro com o Fluxo correndo → resumo → a voz → **Reviver** ou **Ainda não** → a roleta, em que o
Fluxo toma a forma sorteada → vida nova → o personagem pensa em voz alta.

- A voz é texto na tela escura, uma linha por vez; qualquer tecla ou clique adianta. Nunca balão: não é gente. A primeira morte explica
  (`voz.primeira`); as outras são curtas e mudam com o número de vidas (`voz.depois`).
- Ela diz uma coisa só: o Fluxo não se desfaz, se transforma. Não fala de totem nem de rede, não diz por que ele lembra, e nenhum NPC
  passa a saber disso.
- "Ainda não": "O escuro espera.", e o jogo volta ao título. "Continuar" abre na escolha. "Voltar", na roleta, também volta à escolha.
  Nada disso troca o destino sorteado nem devolve a vida antiga.
- Ouvir até o fim é o primeiro contato com o Fluxo: `voz` {ref: voz_escuro} no PlayerLog, e daí a descoberta `voz_escuro` (`primeira`) em
  `descobertas.json`, pelo caminho de sempre (Discovery.confere). Vale para a vida que vai nascer.
- Ao renascer, `pensa`: balões do próprio jogador, com pausa, sem travar o controle. Fechar antes do fim repete na próxima carga.

O Fluxo tem uma cor só no jogo, a da pedra da mina (`tools/world/mina_dentro.py`): `Fluxo.TONS`.

## O que grava

| Momento | PlayerLog | WorldMemory (quem viu; alcance; dias) | No NPC | Quem sabe e como reage |
|---|---|---|---|---|
| A morte | `vida_acabou` {id: vida, nome, village} | `vida_acabou` {vida, nome, village, faltou} (quem viu; ligadas, à vista de todos; sempre). Sem testemunha, `vida_acabou:achado`: o corpo é achado 6 h depois | `flags.conheceu` {vida: {rel, dias}}: quem ele foi para esta pessoa. Passa de vida em vida | quem gostava dele puxa o assunto uma vez; parte dos outros comenta; quem não gostava se cala |
| Cada pessoa que ficou com algo | nada | `herdou` {npc, itens, vida, village} (ela e quem viu; vila; sempre) | nada | vizinho que soube diz com quem está; quem não soube diz que não sabe |
| Ouvir a voz | `voz` {ref: voz_escuro}, e a `descoberta` que nasce dela | nada: ninguém mais ouviu | nada | só o jogador; passa a poder perguntar sobre o Fluxo |
| Nascer | `nasceu` {id: vida, village} | nada: ninguém liga uma coisa à outra | nada | ninguém |
| Saber de um item | `paradeiro` {item, npc, dono} | nada | nada | o nome de quem está com ele abre o "Sabe onde está X?" de sempre |
| Ter de volta | `recuperou` {item, npc, como} | `recuperou` {npc, item, como} (quem viu; perto; 15) | nada | a casa e o trabalho |
| Provar | `estranhou` (já existia) | `estranhou` (já existia) | nada | entrega, assustado, e ninguém explica |

Tudo o que o morto fez já passava a ser de "outra_vida": o feito fica, a autoria não.

No save: `world_flags.vidas` [{vida, nome, especie, look, corpo, dias, fim, vila, marcos, feito, cova}], `world_flags.heranca`
[{item, qtd, vida, nome, vila, dono, missao, sei}], `world_flags.vida` {dia, contas} (quando esta vida começou, para contar só o que é
dela), `between_lives`, `death_rule`.

## As coisas dele

Testemunha primeiro, depois quem estava mais perto de onde ele caiu, até `pessoas`. O que vale mais vai para a primeira. Cada
tipo tem a sua chance de sumir para sempre (`some`); **item de que uma missão aberta precisa nunca some**. Moeda não tem dono: some.
Se a vila inteira morreu, ficam com gente de outra. Se quem guardava morre, passa para alguém da casa, dos laços ou da vila, e isso também vira `herdou`.

O jogador pergunta na cidade onde ele morreu, ou a quem souber da morte. Um item de cada vez, do mais importante ao menos. Com quem
está com ele:

- **pedir**: dá quem gosta do jogador (`pede`, a mesma afeição de `Relacoes`); item de missão, qualquer um dá.
- **comprar**: o preço de `Relacoes.preco`, que já depende de quem ele é agora.
- **trocar**: o item mais barato da bolsa que valha o mesmo.
- **provar**: só com quem o morto conheceu. Se eram amigos, entrega. Se não, desconfia.

## Missões

A missão em andamento volta a "ninguém começou", e o jogador pode achá-la de novo, com o que já sabe. As de `missoes_fecham` acabam
com ele (o prazo ou a palavra eram da pessoa). Concluída continua concluída. `not_knows` conta só o que se ouviu nesta vida: uma conversa
que ensina algo não some porque outra vida já ouviu.

## A cova

Uma cruz com o nome dele na cidade onde morreu, ou na mais perto. Chão livre, fora da rua, longe de casa, de árvore e de onde se nasce ali, o mais perto
possível de onde caiu. É a mesma cruz de Ravendell, lida e respeitada pela mesma regra (`Tumulo.gd`).
