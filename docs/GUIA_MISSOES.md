# Guia para inventar missões densas

Escreva a história em texto livre, seguindo este guia. Eu converto para o JSON do jogo.
O guia mostra o que o jogo já sabe fazer. Assim a história usa tudo e não depende de algo que não existe.

---

## 1. A regra de ouro: o jogador descobre, o jogo não manda

- Ninguém dá ordem. O NPC **comenta**, e o jogador decide se vai atrás.
- O diário é o **caderno do jogador**: anotações em primeira pessoa, sobre o que ele já viu e ouviu.
- Cada etapa tem no máximo **um** objetivo visível, e vago: "Descobrir quem usa a mina", e não "Ir à mina às 21h".
- Quanto mais caminhos levam à mesma descoberta, melhor. Exemplos: ler a nota **ou** ouvir a conversa **ou** seguir o NPC.

---

## 2. O que o jogo sabe fazer (use à vontade)

| Ferramenta | Como aparece no jogo | Exemplo |
|---|---|---|
| **Conversa com escolhas** | Menu de falas do jogador. Cada resposta abre novas perguntas | Brida → "Que luz?" / "E o Osvaldo?" / "Não é nada" |
| **NPC com agenda** | O NPC vai a um lugar num horário. A agenda vale só enquanto a missão está naquela etapa | Osvaldo vai à mina das 21h às 24h |
| **Conversa entre NPCs** | Balões de fala entre dois NPCs. O jogador ouve se estiver perto | Osvaldo e Lia negociando |
| **Ser notado** | Se o NPC está fazendo algo errado e te vê, ele reage, e isso muda a história | "Você estava me seguindo?" |
| **Esconder-se** | Ficar atrás de objetos corta a visão do NPC | Espiar atrás das pedras |
| **Pensamento do jogador** | Balão azul quando ele chega perto de algo | "Tem uma luz azul vindo lá de dentro..." |
| **Nota para ler** | Papel aberto em tela cheia. Pode ficar no mapa ou dentro de uma casa | Caderno do Osvaldo, na casa dele |
| **Interação no mapa** | Ação com animação: examinar, forçar, fechar, cavar | "Forçar o portão", "Fechar a passagem" |
| **Inimigos e chefe** | Aparecem num lugar quando a etapa começa | 4 goblins e um chefe |
| **Prazo** | Se o jogador demora, o mundo segue sem ele | Em 4 dias, eles fogem |
| **Suspeita / pontos** | Cada pista soma pontos. Ao juntar o bastante, a história avança | Nota +2, conversa +3, luz +1 |
| **Finais** | Vários desfechos, cada um com flags do mundo, relação e confiança | Fechar, entregar ao prefeito, vender |
| **Depois do fim** | NPCs comentam o desfecho para sempre | Brida: "Você voltou sem respostas." |
| **Mundo visual** | O mapa muda com o resultado | A mancha no rio some se a mina for fechada |

**Ainda não existe** (se precisar, me avise antes de escrever em volta disso):
- interior de caverna;
- NPC que segue o jogador sozinho por uma missão inteira;
- cutscene com câmera;
- item novo com sprite novo;
- NPC que muda de lugar no mapa para sempre.

---

## 3. Estrutura de uma missão densa (15 a 30 minutos)

Pense em **5 atos**. Cada ato precisa de pelo menos **duas fontes** de informação diferentes.

1. **O gancho** (2 min)
   - Um comentário solto de alguém: um boato ou uma estranheza no mundo.
   - Pelo menos 2 NPCs mencionam o assunto, cada um de um jeito.
2. **A investigação** (5 a 10 min)
   - 3 a 6 pistas espalhadas, de tipos diferentes: conversa, nota, algo visto no mapa, NPC agindo à noite.
   - Cada pista entrega um **pedaço**. Nenhuma entrega tudo.
   - Pelo menos uma depende de **horário** ("só de noite").
   - Pelo menos uma depende de **lugar escondido** ("a casa dele fica vazia de noite").
3. **A confirmação** (3 a 5 min)
   - O jogador vê com os próprios olhos: o encontro secreto, o flagrante, a luta.
4. **A revelação** (2 min)
   - Uma nota ou cena que junta as peças: "O selo, a luz, o rio sujo: é tudo a mesma coisa."
5. **A escolha** (2 a 5 min)
   - 2 a 4 caminhos, todos com custo. Nenhum é "o certo".
   - Pelo menos um final tem uma **ação física** (fechar, destruir, entregar), não só uma fala.
   - Mais o final de **fracasso** por demora.

---

## 4. Modelo para preencher

```
# NOME DA MISSÃO
Vila:
Duração alvo:

## Personagens
- Nome (papel): personalidade em 1 linha. O que quer. O que esconde.

## Lugares
- Lugar (perto de onde): o que tem lá. Muda de dia/noite?

## Ato 1 — Gancho
Quem comenta e onde (fala solta, sem ordem):
- NPC A: "..."
- NPC B: "..."

## Ato 2 — Pistas
Para cada pista:
- O quê (conversa / nota / pensamento / interação / encontro noturno):
- Onde e quando:
- O que revela:
- Peso (1 = pequena, 3 = decisiva):

Conversas com escolha (escreva como árvore):
- Jogador: "pergunta 1"
  - NPC: "resposta"
    - Jogador: "pergunta 1a" → NPC: "..."
    - Jogador: "pergunta 1b" → NPC: "..."

Agenda de NPC (se houver):
- NPC vai a LUGAR das XXh às YYh, com QUEM, conversa: (falas)
- Se notar o jogador: reação / consequência

## Ato 3 — Confirmação
O que o jogador vê ou enfrenta:

## Ato 4 — Revelação
Texto da nota ou cena que junta tudo:

## Ato 5 — Escolha
Para cada final:
- Como escolhe (falar com quem / fazer o quê):
- Diálogo:
- Ação física (se houver):
- Consequência no mundo (quem gosta, quem odeia, o que muda no mapa):
- O que os NPCs dizem depois:

Final de fracasso (prazo):
- Quanto tempo:
- O que acontece:

## Diário (anotações do jogador, uma por etapa)
- Etapa 1: "..."
- Etapa 2: "..."
```

---

## 5. Dicas para ficar denso, e não chato

- **Toda conversa importante é árvore, não monólogo.** Dê ao jogador 2 ou 3 perguntas, e cada resposta abre outras.
- **Personagens mentem.** O mercador desconversa, e quem ouviu outra versão percebe. Escreva a mentira e o que a desmente.
- **Uma pista aponta para a próxima.**
  - O bilhete diz "depois das nove", e o jogador volta à noite.
  - Brida diz "a casa dele fica vazia", e o jogador entra lá.
- **Notas são onde cabe texto longo.** Diário, carta, livro-caixa, inscrição. Use para lore e detalhe, com datas, valores e nomes.
- **Pensamentos do jogador ligam os pontos** em uma frase: "Nove da noite, na mina... e não é para trabalhar."
- **O mundo reage.** Ser visto espiando muda a conversa seguinte. O desfecho muda o mapa e as falas dos NPCs.
- **Escolha moral tem preço dos dois lados.**
  - Expor o culpado mexe com a vila.
  - Calar resolve hoje, mas o culpado fica livre.
  - Vender dá dinheiro, mas trai quem confiou.
- **Não explique o caminho.** Se a dúvida é "o jogador vai saber ir lá?", a resposta é: algum NPC menciona o lugar com uma referência ("ao norte, subindo o morro").
- **Evite**:
  - ordens ("vá", "fale com", "traga");
  - objetivos com hora e lugar exatos;
  - prova que qualquer inimigo derruba;
  - etapas que avançam sozinhas sem o jogador ter descoberto nada.

---

## 6. Exemplo pronto

`data/quests/sombras_mina.json`, "Sombras na mina velha":

| Ato | O que acontece |
|---|---|
| 1. Gancho | Tomé está preocupado. Brida comenta a luz e Osvaldo fechando cedo, numa conversa com 3 escolhas |
| 2. Investigação | Tomé: árvore de 4 falas. Osvaldo: desconversa em 4 falas. Brida: aponta a casa dele e a noite. Na mina: portão trancado, bilhete, luz à noite. Na casa: caderno do Osvaldo |
| 3. Confirmação | 21h: Osvaldo e Lia negociam na mina (9 falas). Se te virem, há reação |
| 4. Revelação | Goblins guardam a entrada. Nas caixas, o livro-caixa. No corredor, o selo rachado e a água escura que vai pro rio |
| 5. Escolha | Brida aconselha. Fechar o portão você mesmo / entregar ao Doran (árvore de 3 falas) / vender ao Osvaldo (árvore de 4 falas). Fracasso: eles fogem |
