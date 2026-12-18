# Missões implícitas (regra para TODAS as missões, a começar por sombras_mina)

O diário de sombras_mina virou um tutorial. Mostra "Ir à mina a norte, longe" e mais seis itens opcionais: ouvir a conversa, ler o caderno, ler o bilhete, notar a luz, ser flagrado, reunir pistas. Isso entrega a solução e mata a vontade de explorar.

**A regra:** o jogador descobre. O jogo não manda.

## 1. Como a história chega ao jogador

- O NPC **comenta** e não dá ordens.
  - Errado: Brida diz "Vá à mina e siga Osvaldo às 21h."
  - Certo: Brida solta **uma fala** de passagem, na conversa normal: "Aquela mina velha voltou a brilhar de noite... e o Osvaldo anda fechando a loja cedo demais." Ela não explica nada e não oferece missão.
- O interesse nasce de outras coisas: o rio sujo, as fofocas entre NPCs (`npc_chat`), a luz vista de longe, a loja fechada. Se o jogador quiser, pergunta mais. Se não quiser, a história segue sem ele.
- Quem pergunta mais recebe mais, mas sempre em pedaços, nunca o mapa completo. O jogador junta as peças.

## 2. O diário

- O diário **não lista tarefas**. O texto de cada nó vira anotação do jogador, em primeira pessoa e no passado, sobre o que ele ouviu:
  - "Brida comentou da mina velha. Disse que brilha de noite."
  - "Osvaldo fechou a loja cedo de novo."
- Objetivo **visível**: no máximo **um** por nó, e vago, por exemplo "Descobrir o que acontece na mina velha". Nada de direção, distância ou hora.
- Objetivos `optional` agora ficam **escondidos** até serem feitos. Quando o jogador faz um, ele aparece marcado, como registro do que descobriu. Por isso o `text` deles deve ser escrito no passado:
  - "Ouvi Osvaldo negociando com um estranho na mina"
  - "Li o caderno de Osvaldo"
- Não escreva "(opcional)" no `text`; o jogo cuida disso.
- `"show": true` em um opcional faz ele aparecer antes de ser feito. Use quase nunca.
- `{dir:...}` no diário só depois que o jogador **já esteve** no lugar ou alguém indicou o caminho com clareza.

## 3. Missão começa sem anúncio

- Nada de "Nova missão!" na primeira fala.
- A missão começa **escondida** (`unknown`) quando o jogador ouve a primeira pista ou vê a luz. O título e o diário vão se formando conforme ele descobre.
- Se o jogador nunca se interessar, os prazos (`watch`) seguem e o mundo muda sem ele. Exemplos:
  - Osvaldo conclui o acordo;
  - o rio piora;
  - a vila comenta depois: "Soube que o Osvaldo enricou de repente...".

## 4. O que refazer agora em sombras_mina

1. **Brida**: o tópico vira uma fala solta no assunto da vila. Ela menciona a mina e Osvaldo uma vez só, de passagem.
2. **`investigar_mina`**:
   - um objetivo visível vago;
   - os caminhos (convo, caderno, bilhete, luz, flagra) como opcionais escondidos, com `text` no passado;
   - avance a missão com `know` ou `cond` sobre **qualquer** um dos fatos.
3. **`ouvir_brida`**: não deve ser "ouvir Tomé e Osvaldo" como lista. Tomé e Osvaldo falam da mina se o jogador puxar o assunto (`topics` da missão com `when`).
4. Espalhe pistas em `npc_chat` (docs/prompts/ia_falas_entre_npcs.md): moradores comentando a luz, a loja fechada, o rio.
5. Revise os textos de nó (`text`, `done_text`) para o tom de anotação pessoal.

Isso vale também para as outras missões (carga_porto, rio_brasa, ponte_raiz...). Quando mexer nelas, aplique a mesma regra.
