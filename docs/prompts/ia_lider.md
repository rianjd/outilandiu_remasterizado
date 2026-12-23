# Prompt para a IA de falas: o líder de cada vila (prefeito, chefe, rei)

Este pedido complementa `ia_falas_conversas.md`, `ia_falas_reputacao.md` e `ia_missoes.md`. Os formatos são os mesmos de sempre:

- NPCs: `data/npcs/<vila>.json`;
- falas: `data/dialogue/bank_<intent>.json`, com entradas `{id, intent, text, tags, weight, conditions, effects, actions}`;
- tópicos de conversa: como nos tópicos atuais;
- missões: `data/quests/`.

Depois de criar arquivos de fala, atualize `index.json`.

Regras de sempre:
- Cada texto aparece uma única vez.
- Falas curtas, de 4 a 14 palavras, que caibam num balão. As do julgamento podem ter até 30 palavras, porque aparecem numa caixa própria.
- Português do Brasil, tom de fantasia rústica.

## 1. O que o jogo já faz

**Um líder em cada vila.** O papel do NPC é `"role": "leader"`. O título depende da vila:

| Vila | Título |
|---|---|
| Aldeia (`kind: village`) | Chefe da aldeia |
| Cidade (`kind: city`) | Prefeito ou Prefeita |
| Capital de região (a vila tem o mesmo id da região, ex. `tharion`) | Rei ou Rainha |

Enquanto a vila não tiver líder no JSON, o código cria um provisório com id `<vila>_lider` e nome sorteado. Quando você escrever o líder de verdade, o provisório some sozinho. Use o id que quiser, desde que o papel seja `leader`.

**Onde ele fica.** A rotina do líder é a seguinte; se quiser outra, escreva um bloco `"leader"` em `data/world/routines.json`:

| Horário | Onde |
|---|---|
| 7h às 12h e 13h às 20h | em frente à sede (`location: "hall"`), que hoje é o quartel |
| 12h às 13h | passeia pela vila |
| 20h às 7h | dorme em casa |

O código põe o ponto `hall` na frente do quartel quando a vila tem um. Nas suas `places`, inclua `hall`, `village` e `home`.

**Rendição e julgamento** (já funciona, as falas abaixo dão a voz):

1. Com guardas atrás do jogador, ele aperta **Espaço** e se rende.
2. Até 2 guardas o escoltam até o líder, e o jogador tem de segui-los.
3. Se ficar longe da escolta por 3 segundos, conta como fuga: a reputação cai 10 e a caçada volta.
4. Ao chegar, o líder julga. As opções são:
   - pagar multa (3 × a reputação negativa, entre 30 e 400 moedas);
   - pedir perdão (só uma vez por vila; nunca depois de uma morte denunciada, nem com reputação ≤ −80);
   - passar a noite na cela: o tempo pula para as 7h e a reputação sobe para −10;
   - recusar: a caçada volta.

**Matriz.** Tudo entra na matriz (`WorldMemory`) e a vila fica sabendo:
- `surrender`;
- `escort_fled`;
- `judged`, com `outcome` igual a `fine`, `pardon`, `pardon_denied`, `cell` ou `refuse`;
- `deal`, para acordos feitos pelas falas.

Os NPCs podem comentar esses fatos pelas condições `remembers` e `saw`, por exemplo `"remembers": ["judged"]`.

## 2. Contexto e condições novas

| Nome | Tipo | Uso |
|---|---|---|
| `village_rep` | número | reputação do jogador na vila do NPC (−100 a 100) |
| `village_rep_min` / `village_rep_max` | condição | ex. `{"village_rep_max": -15}` |
| `rep` | faixa | `hated`, `distrusted`, `neutral`, `liked`, `hero` |
| `player_money` / `player_money_min` | número / condição | dinheiro do jogador |
| `pardoned_here` | bool | o líder desta vila já perdoou o jogador uma vez |
| `remembers` / `saw` | lista | inclui `surrender`, `judged`, `escort_fled`, `deal` |

## 3. Efeitos novos (em tópicos e falas)

| Efeito | O que faz |
|---|---|
| `"pay": 50` | cobra 50 moedas. Use junto com a condição `player_money_min: 50`. |
| `"rep": 10` | soma 10 à reputação do jogador na vila do NPC |
| `"rep_min": -10` | sobe a reputação para no mínimo −10 (paz, perdão) |

O efeito também grava um evento `deal` na matriz, e o registro do jogador mostra "Acordo com X".

## 4. O que escrever

### 4.1 NPCs líderes

Escreva um líder para **cada vila com NPCs**: brasa, pedrafria, vale_lua, raiz, brisa, mare, limoeiro, areal, forjapreta e porto_sal. Para cada um:

- `role_label` com o título certo da tabela acima;
- personalidade, `values`; os laços com guardas e figuras da vila vão em `data/world/lacos.json`;
- `story`, `secret`, `rumor_lines`, `seed_phrases`;
- `look`, com roupa de autoridade.

Varie os líderes:
- um justo e cansado;
- um corrupto, que aceita "multa" por fora;
- um velho sábio;
- uma jovem herdeira insegura;
- e assim por diante.

### 4.2 Bancos de fala (intents)

| Intent | Quando | Observações |
|---|---|---|
| `leader_intro` | apresentação: primeira conversa com o líder | Diz nome e título e o que espera de forasteiros. Use `{name}` e `{role_label}`. Varie por `rep` e por `player_is_local`. |
| `leader_judgment` | o jogador chega escoltado | Abre o julgamento. Varie por `remembers` (`kill`, `theft`, `crime_reported`), `rep` e `pardoned_here`. Termina convidando o jogador a se explicar. |
| `leader_fine_paid` | pagou a multa | — |
| `leader_pardon_granted` | perdoou | Deixe claro que é a única vez. |
| `leader_pardon_denied` | negou o perdão | Pede para escolher multa ou cela. |
| `leader_sentence_cell` | mandou para a cela | — |
| `leader_refused` | o jogador recusou o julgamento | Ordena a prisão. |
| `guard_surrender_accept` | o guarda aceita a rendição | Mãos para cima, "siga-me". |
| `guard_escort_wait` | o jogador fica para trás na escolta | Fala curta e repetível: "Anda!". |
| `guard_escort_fled` | o jogador fugiu da escolta | — |
| `leader_deal` | o líder propõe um acordo | Os detalhes estão na seção 4.3. |
| `leader_peace` | fala de paz e perdão fora do julgamento | Para reputação `distrusted` ou `hated`. |
| `leader_village_quest` | o líder oferece trabalho para a vila | Liga a missões, seção 4.4. |
| `leader_bark` | balão solto quando o jogador passa perto | Ordens, preocupações da vila, eventos do `WorldDirector` (colheita, ataque, festa: tag `event`). |

Cada intent precisa de pelo menos 12 falas, variadas por `personality`, `rep` e espécie.

### 4.3 Tópicos de conversa com o líder

Todos os tópicos abaixo levam `requires.role: "leader"`:

1. **"Quem é você?" / apresentação**: usa `leader_intro`.
2. **"Quero fazer as pazes"**: `requires.village_rep_max: -15`.
   - Respostas por faixa de reputação.
   - Uma resposta cobra (`pay` + `player_money_min`) e dá `rep_min: -10`.
   - Outra pede uma tarefa: dispara uma missão de vila.
   - Outra recusa, para `hated` sem dinheiro.
3. **"Peço perdão pelo que fiz"**: `requires.village_rep_max: -15`, `not_world_flag: {"pardoned_<vila>": true}`.
   - Para um líder bondoso: `effects: {"rep_min": -20, "world_flag": {"pardoned_<vila>": true}}`.
   - Para um líder duro: recusa.
4. **"Que acordo podemos fazer?"**: acordos de comércio, proteção e passagem. Exemplos:
   - pagar 100 por "proteção" (`rep` +10);
   - o líder corrupto cobra para "esquecer" um crime.
   Use `pay` e `rep`.
5. **"Tem trabalho para a vila?"**: `leader_village_quest`, iniciando missões da seção 4.4.
6. **"Como vai a vila?"**: comenta os eventos recentes do mundo (colheita, ataques), com a condição `remembers`.
7. **Depois de julgado**: tópico com `requires.remembers: ["judged"]` em que o líder lembra o jogador do julgamento.

### 4.4 Missões de vila (`data/quests/`)

Para cada vila, escreva 2 ou 3 missões com o líder como ator (`actor` ligado ao id do líder):

- **defesa**: matar monstros perto da vila (`kill`);
- **suprimento**: trazer itens (`collect`);
- **diplomacia**: levar recado a outra vila (`talk`/`reach`);
- **redenção**: só para reputação baixa (`requires.village_rep_max: -15`). Ao concluir, dá `rep_min: 0`.

### 4.5 Fofoca sobre o jogador julgado

Escreva falas `deed_remark` e `rep_bark` com:
- `remembers: ["judged"]`, `["surrender"]` e `["escort_fled"]`;
- para quem viu (`saw`) e para quem só ouviu falar.

Exemplos:
- "Vi os guardas te levando ao prefeito."
- "Dizem que fugiu da escolta. Corajoso ou tolo."

## 5. Não fazer

- Não escreva falas que citem pessoas inventadas sem `{placeholder}`.
- Não dê ao líder falas de outros papéis.
- Não crie efeitos além dos listados.
