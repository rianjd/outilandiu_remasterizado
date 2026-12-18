# Prompt para a IA de falas: conversas que evoluem

O jogo mudou o jeito de conversar com NPCs. **Não existe mais menu fixo.**
O jogador chega perto do NPC e aperta Espaço. Aparecem no máximo 5 opções discretas ao lado do NPC, e o jogo **não pausa**. O item "Tchau" vem além dessas 5 opções e é sempre o último.
A pergunta escolhida sai num balão sobre o jogador. A resposta do NPC sai num balão sobre o NPC. Depois da resposta aparecem as próximas opções.

As opções dependem do estado de cada NPC: amizade, confiança, conversas anteriores, o que o jogador já sabe, hora, humor e profissão.
Deve parecer uma conversa com uma pessoa:
- Um desconhecido desconfia e responde curto.
- Só depois de algumas conversas ele conta novidades.
- Às vezes conta algo sozinho, no meio de um "Conversar", sem o jogador perguntar.

Exemplo do que precisa sair dos dados:

```
[desconhecido] opções: Conversar · E o tempo? · Quem é você? · Tchau
  jogador: "Precisa de alguma coisa?"   (só aparece depois de conversar um pouco)
  NPC:     "Como assim? Por que você quer saber?"
    → opções: "Só quero ajudar." · "Deixa pra lá."
       "Só quero ajudar."  → NPC: "Hm... tá. Me traz 3 madeiras?"   (+confiança)
       "Deixa pra lá."     → NPC: "Tá."                              (nada muda)
[amigo] "Precisa de alguma coisa?" → NPC já fala direto o que precisa
[amigo, confiança alta] "Conversar" → às vezes: "Vou te contar uma coisa: vi luz na mina velha de noite." (o jogador aprende um fato)
  → depois disso aparece "Sobre a luz na mina..." com quem conhece o assunto
```

Você continua escrevendo as falas nos bancos `data/dialogue/bank_<intent>.json`, no mesmo formato de sempre.
Agora você também escreve **dois arquivos novos**: `data/dialogue/topics.json`, que diz o que o jogador pode perguntar e como o NPC reage, e `data/dialogue/facts.json`, com as coisas que o jogador pode descobrir.

---

## 1. Estado que o jogo guarda (use nas condições)

**Por NPC:**

| chave | o que é |
|---|---|
| `relation` | amizade. Rótulos: `stranger` < `acquaintance` < `friend` < `close`, e `rival` (negativo). Começa em 0 (stranger). Sobe +1 na primeira conversa de cada dia e com efeitos `relation`. Limites: acquaintance ≥3, friend ≥12, close ≥30, rival ≤ −10. |
| `trust` | confiança, de 0 a 100. Começa em 0 (desconfiado). Só muda com efeitos `trust`. Use para destravar o que é pessoal, segredo ou novidade. |
| `talk_days` | em quantos dias diferentes o jogador conversou com ele. |
| `asked` | quantas vezes o jogador escolheu cada tópico com esse NPC, e se foi hoje. |
| `flags` | marcadores livres do NPC que você define com efeitos (`"flag": {"contou_da_mina": true}`). |
| `introduced` | se o NPC já disse o nome. Antes disso, o jogo mostra só a profissão sobre a cabeça dele. |
| `has_request`, `request_ready`, `helped_today` | pedido de item em aberto; se o jogador já tem os itens; se ajudou hoje. |

**Do jogador (vale com todos os NPCs):**

| chave | o que é |
|---|---|
| `knows` | fatos que o jogador descobriu (ids de `facts.json`). |
| `world_flags` | marcadores globais definidos por efeitos (`"world_flag": {...}`). |

**Contexto de sempre:** `role`, `species`, `sex`, `personality`, `mood`, `phase` (dawn/day/dusk/night), `weather`, `biome`, `village`, `npc_id`, `threat_nearby`.

---

## 2. Condições (mesmo vocabulário em todo lugar)

Valem em `requires` (tópico), em `when` (resposta) e em `conditions` de qualquer fala dos bancos.

```json
{
  "relation": ["friend", "close"],
  "relation_min": "acquaintance",
  "relation_max": "acquaintance",
  "trust_min": 20,
  "trust_max": 9,
  "talk_days_min": 2,
  "asked": ["need_help"],
  "not_asked": ["intro_name"],
  "asked_today": ["need_help"],
  "not_asked_today": ["need_help"],
  "knows": ["luz_mina_velha"],
  "not_knows": ["luz_mina_velha"],
  "flag": {"contou_da_mina": true},
  "not_flag": {"contou_da_mina": true},
  "world_flag": {"ponte_quebrada": true},
  "not_world_flag": {"ponte_quebrada": true},
  "introduced": true,
  "has_request": false,
  "request_ready": true,
  "request_done_today": false,
  "helped_today": true,
  "role": ["farmer", "guard"],
  "personality": ["grumpy"],
  "mood": ["happy"],
  "phase": ["night"],
  "village": ["brasa"],
  "npc_id": ["brasa_tome"],
  "threat_nearby": false,
  "chance": 0.3
}
```

- Listas significam "qualquer um destes"; valor único é comparação direta.
- Todas as chaves do objeto precisam ser verdadeiras (E).
- `relation_max` usa a ordem stranger < acquaintance < friend < close; `rival` só casa com `relation: ["rival"]`.
- `talk_days_max` limita o número de dias diferentes em que o jogador já conversou com o NPC.
- `request_done_today` testa se o pedido desse NPC já foi concluído hoje.
- `not_world_flag` passa quando nenhum dos marcadores globais informados está ativo com o valor indicado.
- `chance` é sorteada a cada vez que o tópico ou a resposta é avaliado.

---

## 3. Efeitos

Valem em `effects` de uma resposta de tópico e em `effects` de uma fala dos bancos. Os efeitos de uma fala só são aplicados se ela for dita numa conversa.

```json
{
  "relation": 2,
  "trust": 5,
  "learn": "luz_mina_velha",
  "flag": {"contou_da_mina": true},
  "world_flag": {"ponte_quebrada": true},
  "introduce": true,
  "mood": "happy",
  "start_request": true,
  "cancel_request": true,
  "complete_request": true,
  "end": true
}
```

- `learn` aceita um id ou uma lista de ids de `facts.json`. O jogador recebe o aviso "Você descobriu: …".
- `introduce` faz o NPC passar a mostrar o nome.
- `start_request` cria um pedido de item. O item vem de `effects.request_item_id` da fala `request_item`, como já é hoje. Os ids possíveis são madeira, couro, trigo e poção.
- `cancel_request` desiste do pedido em aberto e o remove do estado do NPC.
- `complete_request` entrega os itens e paga. Use só quando `request_ready` for true.
- `end` encerra a conversa depois dessa fala.

---

## 4. `topics.json`: o que o jogador pode dizer

```json
{
  "version": 1,
  "topics": [
    {
      "id": "need_help",
      "label": "Precisa de alguma coisa?",
      "say": "Precisa de alguma coisa?",
      "requires": {"talk_days_min": 1, "has_request": false, "not_asked_today": ["need_help"]},
      "priority": 40,
      "replies": [
        {"when": {"relation": ["stranger"], "trust_max": 9},
         "intent": "need_suspicious",
         "next": ["need_explain", "drop_it"]},
        {"when": {"chance": 0.4},
         "intent": "request_none"},
        {"intent": "request_item", "effects": {"start_request": true}}
      ]
    },
    {
      "id": "need_explain",
      "label": "Só quero ajudar.",
      "follow_only": true,
      "replies": [
        {"when": {"personality": ["grumpy"]}, "intent": "refuse_soft", "effects": {"trust": 1}},
        {"intent": "request_item", "effects": {"start_request": true, "trust": 3}}
      ]
    },
    {
      "id": "drop_it",
      "label": "Deixa pra lá.",
      "follow_only": true,
      "replies": [{"intent": "shrug"}]
    }
  ]
}
```

**Campos de um tópico:**

| campo | o que é |
|---|---|
| `id` | id único. |
| `label` | texto da opção (curto, até ~28 caracteres). |
| `say` | balão do jogador. Se omitido, usa `label`. `""` = sem balão. |
| `requires` | condições para a opção aparecer. |
| `follow_only` | `true` = só aparece como continuação, pelo `next` de uma resposta, e nunca na lista inicial. |
| `priority` | ordem na lista (maior aparece antes). O jogo mostra no máximo 5 opções. Tópicos com `follow_only` vêm antes; "Tchau" é sempre a última. |
| `replies` | lista em ordem. Vale **a primeira** cujo `when` for verdadeiro (sem `when` = sempre). Por isso a última deve ser sem `when`, como resposta padrão. |

**Campos de uma resposta (`replies[]`):**

| campo | o que é |
|---|---|
| `intent` | o jogo escolhe uma fala desse banco pelas tags e condições, como hoje. Pode ser uma lista de intents; nesse caso o jogo sorteia uma delas. Se o banco não tiver nenhuma fala que sirva, ele tenta o próximo intent da lista e depois a próxima resposta da lista. |
| `text` | fala fixa, para coisas roteirizadas de um NPC específico. Pode ser uma lista; nesse caso o jogo sorteia um texto. Se uma resposta trouxer `intent` junto com `text`, `text` funciona como reserva e é usado quando nenhum intent do banco tiver fala que sirva. |
| `effects` | efeitos (seção 3). |
| `next` | ids de tópicos que aparecem logo depois. Eles somem se o jogador escolher outra coisa. Os `requires` deles também precisam passar. |
| `keep_menu` | `true` = além do `next`, mostra também as opções normais. O padrão é `false` quando há `next`. |

**Tópicos especiais (ids reservados):**

| id | quando roda |
|---|---|
| `_open` | quando a conversa começa. O NPC fala primeiro (cumprimento). Use `when` para variar: desconhecido desconfiado, amigo animado, ajudou hoje, pedido pronto... |
| `_close` | quando o jogador escolhe "Tchau". O label "Tchau" é do jogo. |
| `_walk_away` | quando o jogador sai andando no meio da conversa. Pode ser vazio. Um NPC ofendido pode reagir aqui (`"relation": -1`). |
| `_idle` | quando o jogador passa perto sem falar (balão solto). As respostas aqui são só intents de bark, sem `next`. |

**Placeholders aceitos no texto:**

| placeholder | vira |
|---|---|
| `{name}` | nome do NPC |
| `{role_label}` | profissão do NPC |
| `{player}` | nome do jogador. O código filtra qualquer fala de banco com `{player}` enquanto `player_name_known` for false (exceto `intent` `introduce_player_reply`). Para o NPC passar a saber, use o tópico "Meu nome é…" (`my_name`) com `requires.player_name_known: false` e `"effects": {"flag": {"knows_player_name": true}}`. |
| `{about_name}`, `{about_role}` | outro morador da mesma vila (fofoca) |
| `{item}`, `{qty}` | pedido em aberto |

---

## 5. `facts.json`: o que se descobre

```json
{
  "version": 1,
  "facts": [
    {"id": "luz_mina_velha", "title": "Luz na mina velha",
     "text": "Um morador da Brasa viu luz na mina velha de noite.",
     "village": "brasa"}
  ]
}
```

- Um fato é aprendido com `"learn"` numa resposta de tópico ou numa fala dos bancos. Exemplo: uma fala de `small_talk` com `"conditions": {"relation_min": "friend", "trust_min": 20, "not_knows": ["luz_mina_velha"], "chance": 0.25}` e `"effects": {"learn": "luz_mina_velha"}`. Assim o jogador descobre conversando, sem perguntar.
- Um fato destrava tópicos com `requires.knows`, inclusive com **outros** NPCs. Por exemplo, "Sobre a luz na mina..." para os guardas, que respondem diferente conforme a confiança.

---

## 6. O que eu preciso que você escreva

1. **`topics.json`**, com no mínimo:
   - `_open` com variações:
     - primeiro encontro (`talk_days_min` 0 + `not_asked` qualquer);
     - desconhecido desconfiado;
     - conhecido;
     - amigo;
     - rival;
     - ajudou hoje;
     - pedido pronto para entregar;
     - noite / cansado.
   - `_close`, `_walk_away`, `_idle`.
   - Raiz:
     - **Conversar** (sempre). A resposta é `small_talk`, que às vezes revela fatos;
     - **E o tempo?**;
     - **Qual é o seu nome?** (só se `introduced` for false; aparece mesmo que o NPC já saiba o nome do jogador; efeito `introduce`, com a fala `introduce`);
     - **Meu nome é…** (só se `player_name_known` for false);
     - **Precisa de alguma coisa?** (só depois de ≥1 dia de conversa, com a cadeia "Como assim?" para desconhecidos);
     - **Sobre aquele pedido…** (com `has_request` true: lembrar, entregar se `request_ready`, desistir);
     - **Alguma novidade?** (só com `relation_min` acquaintance **e** `talk_days_min` 2; resposta `rumor`/`gossip`);
     - **Como você está?** (amigo+; `personal`/`mood_line`);
     - **Me conta da vila** (`lore_talk`).
   - Pelo menos 3 cadeias de 2–3 passos que mudam `trust` pra cima ou pra baixo conforme a escolha. Uma resposta grosseira do jogador pode baixar a confiança. Inclua também opções grosseiras ou desconfiadas do jogador.
   - Tópicos destravados por fatos (`requires.knows`).
2. **`facts.json`**, com 15–30 fatos espalhados pelas vilas.
3. **Falas novas nos bancos** para cada intent novo que os tópicos usarem, com tags de `relation`/`personality`/`role`. Exemplos: `need_suspicious`, `shrug`, `refuse_soft`, `introduce_player_reply`, `news_locked`, `first_meet`, `wary_greeting`. Atualize `index.json`.
4. Falas de `small_talk`, `personal` e `rumor` com `conditions` + `effects.learn` (a descoberta "sem perguntar").
5. Quem não confia não conta nada. Para cada tópico que destrava informação, escreva também a resposta para pouca confiança: desconversa, "por que quer saber?".

**Regras de texto:**
- Balão curto: no máximo ~90 caracteres por fala. Se precisar de mais, divida em duas respostas com `next` "…e aí?".
- Português brasileiro falado, simples, sem narração.
- Nada de `refuse`/`cross_arms` em quem não é `rival` ou não tem confiança muito baixa.
- Em `data/npcs`, use só os campos opcionais novos `rumor_lines` e `rumor_fact` (seção 10) quando quiser que a vila mencione alguém; o resto continua como está.
- Não mude a estrutura dos bancos existentes; só acrescente chaves (`conditions`, `effects`).
- Se um campo deste formato não servir para alguma ideia, me diga o campo que falta em vez de inventar um. O jogo ignora chaves que não conhece.

---

## 7. ATUALIZAÇÃO: conversa viva, não menu genérico (prioridade máxima)

O problema atual: "Conversar" leva sempre à mesma pergunta, e "Como assim?" serve para qualquer fala. Parece um robô. Escreva como nos bons RPGs (Disco Elysium, Stardew Valley, Fallout, The Witcher): **as respostas do jogador reagem ao que o NPC acabou de dizer**, e as aberturas dependem de quem é o NPC, do que ele está fazendo e do que está acontecendo na vila.

### 7.1 Continuação dentro da própria fala (novo)
Qualquer fala dos bancos e qualquer resposta de tópico pode ter `next` com tópicos **escritos ali mesmo**. Eles valem mais que o `next` genérico da resposta.
```json
{"id": "small_rio_01", "intent": "small_talk",
 "text": "O rio tá com água escura. O peixe sumiu.",
 "tags": {"village": "brasa", "role": ["fisher"]},
 "next": [
   {"label": "Desde quando?", "replies": [{"text": "Uma semana. Desde a chuva forte.", "next": [
       {"label": "Alguém foi ver a nascente?", "replies": [{"text": "Ninguém tem coragem. Fica perto da mina velha.", "effects": {"learn": "rio_brasa_estranho", "trust": 1}}]},
       {"label": "Que azar.", "replies": [{"text": "Azar nada. Isso tem dono."}]}]}]},
   {"label": "E do que você vive agora?", "replies": [{"intent": "personal"}]},
   {"label": "Hm.", "replies": [{"text": "É. Hm."}]}
 ]}
```
- Uma fala sem `next` encerra o assunto. Assunto encerrado não aparece de novo na mesma conversa (o jogo controla). Use `"repeatable": true` no tópico se ele puder voltar.
- O `next` de uma fala recebe **2 a 3 opções** com tons diferentes: curiosa, empática, seca ou desconfiada. Cada tom tem um efeito diferente em `trust`.
- `chat_after` ("Como assim?") genérico deve **sair**. Toda fala de `small_talk`, `personal`, `rumor`, `gossip`, `lore_talk`, `weather_talk` e `mood_line` que convide resposta precisa do seu próprio `next`.

### 7.2 Abertura conforme a situação (no lugar de "Conversar")
`label` e `say` agora aceitam variantes com condição. Vale a primeira que passar:
```json
"label": [
  {"when": {"activity": ["plant"]}, "text": "Como vai a plantação?"},
  {"when": {"location": ["market"]}, "text": "O que tem de bom hoje?"},
  {"when": {"mood": ["tired"]}, "text": "Você parece cansado."},
  {"when": {"weather": ["snow"]}, "text": "Que frio, hein?"},
  {"when": {"knows": ["cerca_arrombada"], "npc_id": ["brasa_tome"]}, "text": "Soube da sua cerca."},
  "Tudo certo por aqui?"
]
```
Crie também **vários tópicos de raiz específicos**, cada um com `requires`: por profissão, atividade, lugar, fato conhecido, vínculo, valor do NPC e situação do jogador. Assim as opções mudam de NPC para NPC e de momento para momento.

### 7.3 Contexto novo disponível (condições, tags e `when`)
| chave | o que é |
|---|---|
| `activity` | o que ele faz agora: as actions de `routines.json` (`plant`, `chop`, `sell`...), `walking` ou vazio |
| `location` | lugar da rotina agora: `farm`, `market`, `inn`, `forge`, `village`, `home`... |
| `knowledge`, `values` | listas do NPC (`data/npcs`). A condição passa se tiver pelo menos um item em comum: `"knowledge": ["rumores"]` |
| `bonds`, `bond_kinds` | ids e tipos dos vínculos do NPC. Placeholders `{bond_name}` e `{bond_kind}` |
| `age_group` | `young` / `adult` / `old` |
| `player_species`, `player_village`, `player_is_local` | quem é o jogador. Um morador local é tratado diferente de um forasteiro |
| `player_hp` | `low` / `mid` / `high`; `player_weapon`: nome da arma ou `none` |
| `player_has` | `{"WOOD": 3}`: o jogador carrega isso |
| `talked_today`, `days_since_talk`, `days_since_talk_min` | memória: "De novo você?", "Sumiu, hein?" |
| `last_topic` | último assunto de raiz conversado com ele ("E aquela história da mina?") |

Placeholder novo: `{village}` (nome da vila).

### 7.4 Regras de escrita
- Cada NPC dos arquivos de vila (`brasa_tome`, `brasa_brida`, `brasa_osvaldo`...) ganha pelo menos 1 assunto próprio com 2–3 níveis, usando `npc_id`, a história dele, os `bonds` e os fatos da vila.
- Cada vila tem 3–5 assuntos de vila (problemas, eventos, fofocas) que todo morador comenta de um jeito diferente conforme a profissão ou a personalidade.
- Cada profissão tem 3–5 assuntos de trabalho com `activity`/`location`.
- Uma mesma pergunta nunca deve ter só uma resposta possível: escreva variantes por `relation`, `trust` e `personality`.
- Nada de opção do jogador que não faça sentido com a última fala.

## 8. ATUALIZAÇÃO: pergunta repetida no mesmo dia

O código já reconhece quando o jogador repete um assunto no mesmo dia:
- **2ª vez:** o NPC diz uma frase de "lembrança" e em seguida a resposta normal.
- **3ª vez ou mais:** só a reação, sem nova resposta. A relação cai 1, e da 3ª em diante o assunto some do menu naquele dia.
- **Tópicos `"repeatable": true`** (conversar): o NPC só comenta a insistência às vezes, a partir da 3ª vez.
- **Sempre podem repetir:** `need_help` e `request_status`. Outro tópico que precise disso pode ganhar `"repeat_ok": true`.

Escreva falas nos intents `repeat_question` (genérico) e `repeat_<id_do_topico>` (específico, por exemplo `repeat_weather`). O contexto traz:
- `repeat_level`: 1 = lembra e responde; 2 = já cansou;
- `repeat_topic`: o id do tópico.

Exemplos:
- `{"intent":"repeat_question","when":{"repeat_level":[1],"personality":["grumpy"]},"text":"Já falei. Presta atenção:"}`
- `{"intent":"repeat_weather","when":{"repeat_level":[2],"relation":["friend","close"]},"text":"Ha! Olha pro céu, {player}."}`

Quando o nível é 1, a frase vem **antes** da resposta. Por isso ela deve ser curta e terminar pedindo a continuação ("Como eu disse:", "De novo? Bom…").

## 9. ATUALIZAÇÃO: variantes do rótulo com respostas próprias (urgente)

Problema atual: "Você parece cansado." é uma variante do rótulo do `chat`, mas a resposta vem de `chat.replies`, que é papo genérico. A pergunta e a resposta não combinam, e a conversa não continua.

O código agora:
- usa cada variante do rótulo **uma vez por dia com cada NPC**. Na vez seguinte aparece outra variante que passe no `when`; quando todas foram usadas, o tópico some do menu até o dia seguinte;
- **aceita `replies` dentro da própria variante.** Se a variante escolhida tiver `replies`, só elas valem, no lugar das do tópico.

Faça assim em todo tópico com rótulo em lista (chat, npc_*, work_*, context_*):
```json
"label": [
  {"when": {"mood": ["tired"]}, "text": "Você parece cansado.",
   "replies": [
     {"when": {"role": ["farmer"]}, "text": "Desde as cinco na roça. As costas reclamam.",
      "next": [
        {"label": "Por que tão cedo?", "replies": [{"text": "Antes do sol a terra tá fria. Rende mais."}]},
        {"label": "Descansa um pouco.", "replies": [{"text": "Descanso é luxo de quem tem colheita feita.", "effects": {"trust": 1}}]}
      ]},
     {"when": {"relation": ["stranger"]}, "text": "Cansado eu? Tô bem. Obrigado.", "effects": {"end": true}},
     {"intent": "tired_reply", "next": ["drop_it"]}
   ]},
  {"when": {"weather": ["snow"]}, "text": "Que frio, hein?", "replies": [ ... ]},
  "Tudo certo por aqui?"
]
```
Regras:
- **Toda variante com `when` precisa de `replies` próprias**, coerentes com a pergunta, e de pelo menos uma continuação (`next`) quando a relação permitir.
- Varie as `replies` da variante por papel, relação e personalidade. O estranho corta; o amigo se abre.
- Uma variante sem `when` (texto solto) continua usando as `replies` do tópico.
- Escreva **3–6 variantes com `when` no `chat`**, cobrindo humor, clima, atividade, lugar, hora, fatos que o jogador sabe e flags do mundo. Assim o jogador tem várias aberturas por dia, cada uma com a própria conversa.

## 8. ATUALIZAÇÃO: memória do mundo (a "matriz")

O jogo agora guarda um registro único de tudo o que o jogador faz (`WorldMemory`). Cada NPC só sabe o que a matriz entrega a ele:
- **testemunha**: estava perto e sabe na hora;
- **mesma vila**: a fofoca corre e no dia seguinte a vila inteira sabe;
- **feito grande**: chega ao continente em 3 dias;
- **vidente**: papel `mage`/`seer`/`oracle`/`witch`/`sage`/`priest`, ou `knowledge` com `"all_seeing"`. Sabe de tudo.

Eventos registrados: `kill` (monstro morto), `visit` (entrou numa vila), `introduced` (disse o nome a um NPC), `helped` (entregou pedido), `player_down` (caiu).

**Condições novas** (em `when`/`requires`/`tags`):
- `player_name_known`: true se já sabe o nome, ouviu falar ou é vidente. Nenhuma fala que pergunta o nome aparece quando é true, porque o código filtra.
- `knows_player_name`: o jogador disse o nome diretamente a este NPC.
- `heard_player_name`: só ouviu falar.
- `remembers`: tipos que ele sabe dos últimos 7 dias, ex. `{"remembers": ["kill"]}`.
- `saw`: tipos que ele viu pessoalmente.
- `seer`: o NPC é vidente.
- `mem_kills`: quantos monstros ele sabe que o jogador matou.

**Textos novos:**
- `{mem_enemy}`, `{mem_place}`, `{mem_when}` ("hoje", "ontem", "há 3 dias"): o feito mais recente que o NPC conhece.

**Intents novos** para escrever nos bancos (`bank_deed_remark.json` e `bank_heard_of_player.json`):
- `deed_remark`: comentário ao abrir a conversa sobre algo que ele soube. É dito uma vez por fato. Tags úteis:
  - `deed`: `kill`/`visit`/`player_down`;
  - `deed_seen`: true = viu, false = soube por outros;
  - `seer`.
  - Ex.: `{"intent":"deed_remark","text":"Soube que você derrubou um {mem_enemy} em {mem_place}, {mem_when}.","tags":{"deed":["kill"],"deed_seen":[false]}}`.
- `heard_of_player`: primeira conversa com quem só ouviu falar do jogador. Ex.: "Você é {player}, não é? A vila toda já sabe."

Sem essas falas, o código usa uma frase simples como reserva.

**Regra de escrita:** nunca escreva fala que pergunte o nome sem `player_name_known: false`. A sequência "quem é você → me diz você → enfim quem é você" quebra a imersão: revise `who_are_you`/`ask_again_name` e as falas de `first_meet`/`wary_greeting`.


## 10. ATUALIZAÇÃO: nomes, fofoca de pessoas e paradeiro (2026-12-17)

O código agora:
- **Descoberta de nomes:** o tópico `who_are_you` (rótulo "Qual é o seu nome?") aparece com `introduced: false`, mesmo que o NPC já saiba o nome do jogador (`player_name_known: true`). O tópico `my_name` exige `player_name_known: false`. Falas de banco com `{player}` são filtradas enquanto `player_name_known` for false (exceto `intent: introduce_player_reply`). Não escreva `{player}` em saudação, reação ou fofoca para quem ainda não sabe o nome.
- **Fofoca de pessoas no `chat`:** depois do ramo de `rival`, o `chat` avalia `{"intent": "person_gossip"}`. O código escolhe uma pessoa da vila que o jogador ainda não conhece e que tenha `rumor_lines` autoradas; atores de objetivo `talk` de missão ativa e NPCs com `rumor_fact` têm prioridade. O morador só fala conforme personalidade/relação (`sociability`, `bonds`, `knowledge`); alguns não falam. A linha sai sempre das `rumor_lines` do alvo — sem `rumor_lines`, não há fofoca inventada, e a mesma pessoa não volta a ser fofocada (é um convite para procurá-la, não um loop). Regra global da matriz: o jogador só passa a conhecer uma pessoa quando um texto que ele viu (fala, fala entreouvida, bilhete, pensamento, texto de nó de missão) cita o `display_name` dela; vale para pessoas da vila de quem fala (ou da vila da missão). Não existe outro jeito de revelar pessoa: não use `heard_person` nem `reveal_actor`. Por isso `display_name` nunca pode ser igual a nome de vila, lugar ou palavra comum (hoje `areal_healer_0197_pira` se chama "Brasa": trocar). A fofoca **não** ensina `rumor_fact`. O fato é contado pela própria pessoa ao ser procurada (ex.: tópico `q_mina_rumor` de Tomé ensina `luz_mina_velha` e aponta a Brida; a Brida, pessoa principal, oferece a missão `sombras_mina`).
- **Perguntar onde está:** depois que o jogador ouviu falar de alguém (ou quando a pessoa é ator de objetivo `talk` de missão ativa), aparece a opção `Sabe onde está <Nome>?` (`id: ask_about:<npc_id>`, gerada por código). A resposta usa `intent: person_where`: vidente sempre sabe; os outros moradores têm chance por vila/dia/personalidade/vínculo/conhecimento. Quem sabe informa lugar atual + direção a partir do centro da vila + ação da rotina (ex.: "Tomé? Agora está na roça, ao nordeste da vila, plantando."); quem não sabe diz que não sabe. A mesma pergunta a um mesmo NPC só volta no dia seguinte. Ao conversar com a pessoa pela primeira vez, `on_talked` grava `known_people[id].met = true` (com `met_day`); a partir daí `Sabe onde está X?` some, mesmo em outro dia, porque o jogador já achou X. Isso libera a pergunta sobre a próxima pessoa prioritária (ex.: Osvaldo após falar com Tomé na missão da mina).
- **`data/npcs/<vila>.json` (campos opcionais):** `rumor_lines` (lista de falas de terceiros mencionando este NPC; sem elas, ninguém o fofoca) e `rumor_fact` (fato que a pessoa conta quando procurada; prioriza o alvo na fofoca, mas não é ensinado pela fofoca). Ex.: Tomé tem `rumor_fact: "luz_mina_velha"` e o tópico `q_mina_rumor` entrega o fato. Use para transformar pessoas ligadas a missões em ganchos que a vila comenta sem iniciar a missão sozinha.
- **`chat`:** a continuação duplicada "Tudo certo então." saiu; "Tem algo errado?" ficou como continuação de "Tudo certo por aqui?".

## Tags: memória permanente de ações especiais

Qualquer objeto, nota ou fala de missão pode ter `"tags": ["monolito", "fluxo"]`. Quando o jogador usa o objeto, o jogo grava cada tag para sempre. Grava também o número de vezes, o primeiro e o último dia e o lugar. Grava ainda `tipo:id` de toda ação com id, por exemplo `interact:monolito_fluxo` e `read_note:bilhete_mina`.

Nas condições de fala (`conditions`, `requires`, `when`):
- `"tag": ["monolito"]`: o jogador já fez algo com essa tag.
- `"not_tag": ["monolito"]`: ainda não fez.

Use isso para que coisas ligadas entre si se lembrem do jogador, mesmo muitos dias depois. Por exemplo, monólitos com consciência compartilhada usam a mesma tag `monolito`.
