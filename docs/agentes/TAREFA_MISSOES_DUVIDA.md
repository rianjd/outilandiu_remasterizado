# MISSÕES DÚVIDA (nome dado pelo usuário, 2026-12-25)
**Quem faz:** `historia` (Sonnet): anotações, falas, missões. `codigo` (Sonnet): a mecânica (`TAREFA_DESCOBERTAS.md`, `PLANO_DESCOBERTAS.md`) e os testes. `arte` (Opus): peça que faltar. Coordenador: revisa cada corrente antes do usuário ver.

"gostei de todas, vamos chamar de missões dúvidas, pois começam por meio de anotações, algumas podem passar por 3 etapas de anotações até chegar no começo da missão. As primeiras missões de cada espécie e cidade vão ser missões dúvidas, tipo a da mina (ajustar para virar uma)."

## O que é
- Começa por **anotação**: o jogador vê, faz, ouve, volta ou morre, e escreve uma dúvida. A missão só começa depois, no lugar, pelo que ele encontra ou faz.
- **De 1 a 3 anotações** até o começo. Cada uma responde um pedaço e abre outra dúvida; nunca repete a anterior. O número varia: nem toda corrente tem 3.
- As etapas não são obrigatórias: quem chega direto ao lugar começa a missão, e as anotações puladas não aparecem depois.
- O diário mostra a corrente junta, na voz dele, sem "vá", "fale com" nem contagem de etapas. Quando a missão começa, a dúvida vira parte dela.
- Dúvida parada não some nem cobra. Alguém pode puxar o assunto por acaso.
- No código, é o registro `curiosidade` do plano; no jogo e nos documentos, "dúvida".

## Quais
1. **As primeiras missões de cada povo e cidade são todas missões dúvida.** As 12 dos nascimentos do modo ???: a mina de Brasa mais as 11 sinopses aprovadas (`TAREFA_MISSOES_INICIAIS.md`). As outras cidades ganham a sua depois delas.
2. **A mina de Brasa (`sombras_mina`) é ajustada para o formato**, sem perder o que já funciona: caminhos, finais, a pedra que abre a trilha do Fluxo e os saves em andamento. Muda só o começo, até o jogador entrar nela. É a primeira a ser feita depois da corrente do sapo, e vira o modelo das outras.
3. **Secundárias, aprovadas em 25/12:**

| Missão | Começa | Evolui | Fio do Fluxo |
|---|---|---|---|
| Sapo e o rio que brilha | vê o sapo | a lenda do rio, a curandeira, a margem | a água acesa (corrente piloto) |
| O urso que tilinta | ouve barulho de copo na neve | um ferreiro compra o cristal, e as peças que faz racham | o cristal cresce depois de cortado |
| Terra morna | a plantação cresce rápido demais num canteiro só | o vizinho quer a terra, e a colheita dá febre | algo corre por baixo do canteiro |
| O que ele deixou | saqueia um morto e acha uma chave | abre a casa de alguém que ainda espera por ele | na parede, o mesmo risco das ruínas |
| Boato errado | contam algo que ele fez, e não foi ele | alguém usa o nome dele em outra cidade | esse alguém sonha com a vida dele |
| Meu próprio túmulo | reencarnado, acha onde foi enterrado | alguém leva flores e estranha o que ele sabe | "nada se desfaz", disse a voz |
| Salamandra na forja | a cidade está quente e ninguém compra carvão | o ferreiro esconde uma viva no forno | não come, não dorme, não apaga |

Dependências: O que ele deixou usa o saque de mortos (`TAREFA_DROPS.md`); Terra morna, o plantio; Meu próprio túmulo e Boato errado, a reencarnação e os boatos.

## Formas, para não ficarem iguais
- **Começar:** ver, fazer, ouvir, voltar a um lugar que mudou, morrer.
- **Evoluir:** para o lado (o problema era outro), para trás (a culpa vem de um avô ou de outra vida), para longe (outra cidade tem o pedaço que falta), para nada (só uma boa resposta), para o Fluxo (o mesmo sinal em dois lugares).
- Cidades vizinhas não começam nem evoluem do mesmo jeito.

## Para cada missão, antes dos dados
Uma ficha curta: as anotações escritas (1 a 3), onde nasce cada uma, quem sabe responder e quem não sabe, o que começa a missão no lugar, o fio do Fluxo, e a entrada de quem pula tudo. **O coordenador revisa as fichas do lote antes dos dados.**

## Conferir
Teste por missão: pelo caminho inteiro das anotações, pulando todas e com o NPC principal morto. Nenhuma dispara sozinha em save antigo.
