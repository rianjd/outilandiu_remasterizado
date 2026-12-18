# Prompt para a IA de falas: correção geral + variedade

Você escreve os dados de fala e NPCs (`data/dialogue/`, `data/npcs/`, `data/quests/`). O código é de outra IA e você não mexe nele. Este pedido reúne o que o jogador notou jogando e o que um levantamento automático encontrou nos bancos. Faça na ordem abaixo: **1 a 4 corrigem erros, 5 e 6 dão variedade, 7 é estrutura.**

Antes de começar, leia também `docs/prompts/ia_falas_conversas.md`, seções 7 e 8 (conversa viva e memória do mundo).

---

## 1. Conversa sobre identidade (prioridade máxima)

O jogador reclamou desta sequência, que quebra a imersão:

> Jogador: "Quem é você?" → NPC: "Não te conheço. Fala." → opção: "Enfim... quem é você?"

**O que corrigir:**
- **`who_are_you`**: na resposta desconfiada (`who_suspicious`), o NPC devolve a pergunta, então a continuação natural é o jogador **se apresentar**. Coloque `my_name` como **primeira** opção do `next`. `ask_again_name` só faz sentido como insistência ("Perguntei primeiro."), nunca como resposta a "fala você".
- **`ask_again_name`**: reescreva o rótulo para algo que soe como insistir de verdade, por exemplo "Perguntei primeiro." ou "Você não respondeu.".
- **`_open` com `first_meet`**: o `next` oferece "Deixa pra lá" logo depois de um cumprimento, e isso soa como cortar a pessoa. Troque por algo como "Só de passagem." ou remova.
- **Pedir o nome**: nenhuma fala que pede o nome do jogador ou diz "não te conheço" pode valer quando o NPC já sabe quem ele é. Em fala de topics, use `"when": {"player_name_known": false}`. Nos bancos `first_meet`, `wary_greeting`, `who_suspicious` e `need_suspicious`, a mesma condição vai em `conditions`.
  - O código já filtra essas falas por texto, mas é um remendo. A condição nos dados é o certo.
- **Quem já sabe o nome**: escreva falas de `wary_greeting` para NPCs que sabem o nome mas ainda desconfiam ("{player}. De novo por aqui.").

## 2. Nomes de pessoas escritos direto no texto

O banco `world_reaction` tem **576 falas** com nome fixo, por exemplo "Um bicho entrou aqui e feriu o Darian.". Os outros bancos têm menos:

| Banco | Falas com nome fixo |
|---|---|
| `rumor` | 15 |
| `personal` | 10 |
| `small_talk` | 5 |
| `gossip` | 3 |
| `village_talk` | 3 |

O problema é que esse Darian não existe na vila onde a fala sai. O código hoje **descarta** essas falas.

**O que fazer:**
- Troque os nomes fixos pelos marcadores que o jogo preenche:
  - `{about_name}` / `{about_role}`: outro morador da mesma vila;
  - `{healer_name}`: o curandeiro da vila;
  - `{bond_name}`: alguém com laço com o NPC;
  - `{name}`: o próprio NPC;
  - `{player}`: o jogador;
  - `{village}`: a vila.
- Quando não precisar de nome, deixe sem ("Um bicho feriu um dos nossos.").
- Os nomes dos 3 NPCs feitos à mão de Brasa (Tomé, Osvaldo, Brida) podem continuar, mas só em falas com `"village": "brasa"` nas tags.

## 3. Acontecimentos que o jogo consegue detectar

`world_reaction` usa a tag `event` e a condição `event_recent`. Hoje o jogo dispara só dois eventos:

| `event` | Quando o jogo dispara |
|---|---|
| `monster_attack` | o jogador matou um monstro perto da vila (dias seguintes) |
| `stranger_arrived` | primeira visita do jogador à vila |

As falas de `npc_died`, `fire`, `festival`, `harvest_good`, `harvest_bad`, `theft` e `birth` **nunca aparecem**. Elas são 800 só de `npc_died`. Não apague; apenas não gaste esforço nelas por enquanto.

Escreva mais falas para os dois eventos que existem:
- **`stranger_arrived`** (hoje só 72):
  - falas sobre o jogador, de quem viu chegar ou ouviu falar;
  - variações pela `relation` de quem fala.

As falas de `world_reaction` sem a tag `event` também **nunca saem**, porque o código exige a tag para não inventar acontecimento. Dê `event` a elas ou mova para `rumor`/`gossip`.

## 4. Memória do mundo: o que já pode ser usado

Detalhes na seção 8 de `ia_falas_conversas.md`. Resumo:

- **Bancos novos para criar:**
  - **`bank_deed_remark.json`**: comentário sobre o que o NPC soube.
    - tags `deed` (`kill`/`visit`/`player_down`/`quest_done`), `deed_seen` (true/false) e `seer`;
    - marcadores `{mem_enemy}`, `{mem_place}`, `{mem_when}`;
    - escreva pelo menos 40 falas, cobrindo viu, ouviu e vidente.
  - **`bank_heard_of_player.json`**: o NPC ouviu falar do jogador antes de conhecê-lo, pelo menos 20 falas.
- **Condições disponíveis**: `player_name_known`, `knows_player_name`, `heard_player_name`, `remembers`, `saw`, `seer` e `mem_kills`.
- **NPC vidente**: o papel `mage`/`seer`/`oracle`/`witch`/`sage`/`priest`, ou `"knowledge": ["all_seeing"]`, sabe de tudo o que o jogador fez. Hoje não existe nenhum nas vilas. Crie **1 vidente** em pelo menos 3 vilas.

## 5. Variedade: bancos com pouquíssimas falas diferentes

O levantamento mostrou bancos enormes com quase tudo repetido. O mesmo texto aparece centenas de vezes, só com tags diferentes:

| Banco | Entradas | Textos diferentes | Meta de textos diferentes |
|---|---|---|---|
| `panic_flee` | 1864 | **10** | 60 |
| `suspicious_sound` | 896 | **7** | 40 |
| `player_low_health` | 608 | **10** | 50 |
| `danger_warning` | 696 | **15** | 50 |
| `world_reaction` | 2208 | 70 | 120 nos eventos que existem |
| `combat_bark` | 382 | 42 | 120 |
| `species_flavor` | 12480 | 102 | 300 |

**Regras de variedade:**
- **Um texto, uma entrada.** Não duplique o mesmo texto para cada combinação de tags. Use listas nas tags (`"phase": ["dusk","night"]`) ou deixe a tag de fora quando a fala serve para todos.
- **Varie de verdade**: tamanho (de 2 a 12 palavras), tom pela `personality` e `mood`, e vocabulário pelo `role` e pela `species`.
  - um guarda em pânico fala diferente de uma criança;
  - um anão fala diferente de uma fada.
- **`combat_bark`**: cada monstro (`speaker`) com voz própria.
  - Lobo não fala, rosna e uiva: use *ações entre asteriscos*.
  - Ogro fala pouco e grosso.
  - Bandido provoca.
  - Esqueleto range.
  - Para cada `speaker`, cubra todos os `bark`: `spot`, `attack`, `hurt`, `low_hp`, `die`.
  - Hoje `ogre` tem só 42 falas e `hurt`/`low_hp`/`die` têm de 15 a 24 no total.
- **`player_low_health`**:
  - curandeiros oferecem cura com `"effects": {"action": "heal"}`, e o código cura o jogador;
  - os outros sugerem procurar o curandeiro **pelo nome**, com `{healer_name}` (o código põe o curandeiro da vila, ou "o curandeiro" se não houver);
  - escreva variações por `relation` (um estranho é seco, um amigo se preocupa).
- **`species_flavor`**: 102 textos para 25+ espécies dá cerca de 4 por espécie. A meta é 12 por espécie, ligados ao bioma e à cultura.

## 6. Variedade nas conversas do menu (`topics.json`)

- **`label` em lista**: rótulos muito usados viram listas de variantes, para a pergunta não ser sempre igual. São eles:
  - "Precisa de alguma coisa?"
  - "Alguma novidade?"
  - "E o tempo?"
  - "Como você está?"
  - "Me conta da vila"

  Exemplo: `"label": ["Precisa de alguma coisa?", "Posso ajudar em algo?", "Tá precisando de uma mão?"]`.
- **Respostas `text` fixas** (listas de 2): passe para um banco próprio `bank_<id_do_tópico>.json`, com pelo menos 8 falas e tags.
  - O código já usa o banco com o nome do tópico no lugar do texto fixo, como fez com `weather_more`.
  - Comece por `accept_request`, `how_care`, `drop_it` e `village_more`.
- **`bank_request_none.json`** (sem necessidade): o NPC agora responde que não precisa de nada em cerca de 70% dos casos. Precisa de bem mais variedade (meta 40), por `role` e `mood`. Exemplos: "Tô bem, obrigado." / "Já arranjei quem ajude." / "Hoje não, mas lembro de você."

## 7. NPCs: menos figurantes genéricos, alguns NPCs de peso

São 6983 NPCs com id único, mas só **1892 nomes diferentes** ("Bramo" aparece 48 vezes, "Kira" 45). Fora os 3 de Brasa, nenhum tem história própria.

**O que fazer:**
- **Nomes por espécie**: listas de nomes próprias de cada espécie, com som próprio (anão ≠ fada ≠ salino). Um nome não deve se repetir dentro da mesma vila, e no mundo todo deve aparecer no máximo 5 vezes.
- **NPCs de peso**: em cada vila, de 5 a 10 NPCs com:
  - `story` (2 ou 3 frases) e um `secret`. São campos novos: o código ainda não os lê e vai passar a usar como contexto;
  - laços (`bonds`) entre eles;
  - pelo menos 1 tópico próprio em `topics.json` (`requires: {"npc_id": "..."}`);
  - e, em 2 ou 3 deles, uma **missão secundária** em `data/quests/`.

  O código já faz "Precisa de alguma coisa?" levar à missão quando o NPC tem uma para começar.
- **Missões**: hoje há só 5. A meta é 2 a 3 missões secundárias por vila, variadas:
  - buscar algo;
  - investigar;
  - escolher um lado num conflito;
  - escoltar;
  - entregar uma mensagem.

  Não faça todas virarem "traga X itens".
- **Cidades novas**: as 11 cidades do continente ainda não têm moradores (tharion, nerath, boreal, kragdor, drakthar, azhara, sangue, cinzas, ravendell, eterna, velmora).
  - Ids, nomes e região estão em `world_data/continent/world.json`, chave `villages`, `kind: "city"`.
  - Cidades são maiores que vilas: de 300 a 500 moradores, com o mesmo padrão de NPCs de peso.

---

## Checklist de entrega

- [ ] Itens 1 a 4 feitos (sem falas que contradizem a memória e sem nomes inventados).
- [ ] Nenhum texto duplicado dentro de um mesmo banco.
- [ ] Todo JSON válido, com as mesmas chaves de hoje (`id`, `intent`, `text`, `tags`, `weight`, `conditions`, `effects`, `actions`).
- [ ] Lista, no fim, do que foi criado ou mudado por arquivo, para o código ser conferido.
