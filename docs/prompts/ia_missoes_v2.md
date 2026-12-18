# Prompt para a IA de falas: missões com ação, super missão e conversas que levam à missão

Complementa `ia_missoes.md` (formato base das missões), `ia_falas_conversas.md` e `ia_lider.md`. Tudo continua em JSON: `data/quests/`, `data/dialogue/`, `data/npcs/`.

## 0. Por que este pedido

O jogador terminou "Sombras na mina velha" em 5 minutos, só conversando. Não houve luta, nem desafio, nem foi preciso ir até lá de verdade. O save registrou:

- 357 escolhas em 77 conversas;
- "Outro assunto…" escolhido 80 vezes;
- "Qual é o seu nome?" 29 vezes e "Perguntei primeiro." 17 vezes.

Missões precisam de **ação** (ir, lutar, pegar, roubar, decidir) e as conversas precisam **levar direto** ao próximo passo.

## 1. O que o código já aceita (novo)

### 1.1 Objetivos novos: qualquer ação do jogo conta

Todo objetivo aceita `qty` (padrão 1), `optional`, `hidden`, `silent` e `on_done`. A contagem começa quando o jogador entra no nó.

| type | campos | cumpre quando |
|---|---|---|
| `pick` | `item`, `qty` | pegar itens: do chão, colheita, loot, `give` |
| `boss` | `tag` (do `spawn_enemy`), `enemy` | matar um inimigo chefe |
| `kill` | `enemy` (`ogre`, `wolf`, `skeleton`, `goblin`, `goblin_chief`, `any`), `tag`, `where` | matar monstros; com `tag`, só os criados pela missão; com `where`, só naquele lugar |
| `kill_npc` | `actor`, `npc` ou `role` | matar um morador (vira crime de verdade: reputação e guardas) |
| `steal` | `actor`, `npc` ou `role` | roubar alguém (tecla R) |
| `enter` | `place` (vila/região) ou `building` (`inn`, `shop`, `forge`, `clinic`, `barracks`, `house`) | entrar num lugar ou numa construção |
| `use_item` | `item` | usar, gastar ou entregar um item |
| `equip` | `item`, `slot` | equipar |
| `spell` | `action` (`fireball`, `spell_2`, `sword`) | usar um golpe ou feitiço |
| `learn_spell` | `spell` | aprender um feitiço |
| `level` | `min` | subir de nível |
| `surrender` / `judged` | `outcome` (`fine`, `pardon`, `cell`, `refuse`) | render-se / ser julgado pelo líder |
| `deal` | — | fazer acordo com efeito `pay`/`rep` |
| `save_npc` / `help` | `actor` ou `npc` | salvar alguém de um monstro / ajudar com um pedido |
| `say` | `actor` ou `npc`, `topic` | escolher um assunto com alguém |
| `event` | `event` (qualquer tipo do registro do jogador) + `match: {campo: valor}` | qualquer outra ação, sem precisar de código novo |

Tipos que o `event` aceita:
- `plant`, `harvest`, `map_open`;
- `enter_building`, `exit_building`, `enter_place`, `leave_place`;
- `got_item`, `lost_item`, `money`;
- `hurt`, `healed`, `player_down`;
- `evolved`, `level_up`;
- `theft`, `crime_reported`;
- `escort_fled`;
- `learned_fact`;
- `npc_said`.

Os tipos antigos continuam valendo: `collect`, `talk`, `reach`, `know`, `flag`, `var`, `wait`, `cond`, `manual`.

**Onde a ação acontece:** os objetivos acima aceitam:
- `"where": {"place": "<lugar do nó>", "radius": 200}`, para exigir que a ação seja perto de um lugar da missão;
- `"village": "<vila>"`, para exigir que seja dentro de uma vila.

### 1.2 Monstros e chefes da missão (`spawn_enemy`)

Em qualquer efeito (`on_enter`, `next[].effects`, falas):

```json
"spawn_enemy": [
  {"enemy": "goblin", "qty": 4, "place": "mina", "spread": 70, "tag": "goblins_mina"},
  {"enemy": "goblin_chief", "qty": 1, "place": "mina", "tag": "chefe_mina", "boss": true, "hp_mult": 4, "dmg_mult": 1.5, "scale": 1.3}
]
```

- Os monstros ficam no save. Se o jogador fugir e voltar, os que faltam reaparecem ali.
- O diário e o mapa marcam o lugar com "!".
- Combine com os objetivos:
  - `{"type": "kill", "tag": "goblins_mina", "qty": 4}`;
  - `{"type": "boss", "tag": "chefe_mina"}`.

### 1.3 Pistas (`hint`): o jogador nunca fica perdido

Funciona em qualquer efeito de missão, até numa fala de tópico comum e até **antes** de a missão começar:

```json
"effects": {"quest": {"id": "sombras_mina", "hint": "Procure Brida no posto e fale sobre a luz."}}
```

- Aparece um aviso "Pista: …".
- No diário (J), a pista fica no grupo **Pistas** enquanto a missão não começou, com o título `hint_title` da missão ou "???".
- Com a missão ativa, a pista aparece no detalhe.
- Se o jogador repetir um assunto da missão, o NPC acrescenta "Já te disse: <pista>".
- `"hint": ""` apaga a pista.

### 1.4 Missão anônima (sem spoiler)

- `"anonymous": true` na raiz: a missão aparece como **"???"** no diário, no rastreador e no aviso "Nova missão" enquanto estiver no nó inicial.
- Ela ganha o título real ao sair do nó inicial, num nó com `"reveal_title": true` ou com o efeito `{"quest": {"reveal": true}}`.
- `"anonymous": true` num nó específico mantém o "???" nesse nó.

### 1.5 Outros recursos

- **Item Mapa:** `MAPA`, abre com a tecla M.
  - Quem não tem o mapa não consegue abrir.
  - Dê o mapa por `give` (recompensa ou compra).
  - Fatos com `"map": {"x", "y"}` aparecem como "?" no mapa.
- **Assuntos que não ficam escondidos:**
  - tópicos com `quest_id`, `"important": true` ou `priority` ≥ 90 aparecem logo depois de cada resposta, sem passar por "Outro assunto…";
  - use isso para todo passo de missão.
- **Respostas dos NPCs no registro:** tudo o que o NPC diz fica no registro (`npc_said`). Com isso dá para ler onde uma conversa travou.
- **Plantação:** o trigo leva cerca de 1,7 dia de jogo para amadurecer. Dá para usar `{"type": "event", "event": "harvest", "qty": 5}`.
- **Limite:** não há limite de nós, finais, atores ou missões. Escreva quantos quiser.

### 1.6 Interagir (fechar, subir, cavar...)

Efeito `interact` cria um ponto no mapa; no jogo aparece o rótulo que você escrever:

```json
"on_enter": {"interact": [{"id": "portao_mina", "place": "mina", "label": "Fechar o portão",
  "anim": "plant", "time": 1.2, "needs": {"WOOD": 3}, "consume": true,
  "after": "res://images/...png", "solid_after": true,
  "toast": "O portão range e fecha.", "effects": {"quest": {"id": "sombras_mina", "hint": "Volte a Brida."}}}]}
```
- Objetivo: `{"type": "interact", "target": "portao_mina"}`.
- `anim`: animação do jogador (`plant`, `chop`...; se não existir, usa `plant`).
- `sprite`/`after`: visual antes/depois (a troca fica no save); `solid`/`solid_after`: bloqueia a passagem.

### 1.7 A matriz sabe de tudo, em qualquer vila

Condições novas em `requires`, para qualquer fala ou tópico:
- `knows_event_min` / `knows_event_max`: `{"npc_dead": 1}` — o NPC sabe (pela matriz) de ao menos/no máximo n eventos do tipo. Prefixo `far:` = aconteceu em **outra** vila: `{"far:npc_dead": 1}`.
- Quem sabe o quê: a própria vila no dia seguinte; vilas **aliadas** (mesma região, ou `world_flag` `ally_<a>_<b>`; `war_<a>_<b>` desfaz) em 2 dias, para fatos graves (`npc_dead`, `boss_kill`, `escort_fled`, `judged`, `quest_done`, `hated`); feitos `world` em 3 dias; videntes (`mage`, `seer`, `oracle`, `witch`, `sage`, `priest`) sabem tudo na hora.
- Fama: `fame_min`, `fame_max`, `fame_good_min`, `fame_bad_min`, `fame_from_other` (true = a fama veio de outra vila), `fame_deed` (ato mais comum: `kill`, `npc_dead`, `theft`...).
- Exemplo: o rei de outra cidade, com `{"fame_from_other": true, "fame_good_min": 20}`, diz "Em Brasa falam de você".

### 1.8 Plantação e sementes

Culturas: `trigo`, `nabo`, `erva_luar`, `flor_brasa`, `mandragora`. Itens de semente: `SEED_TRIGO`, `SEED_NABO`, `SEED_ERVA`, `SEED_BRASA`, `SEED_MANDRA`; produtos novos `NABO` e `MANDRAGORA`. Sem semente não se planta: escreva lavradores e mercadores que vendem/dão sementes (`give`, `money`), e use `{"type": "event", "event": "harvest", "match": {"crop": "nabo"}}`.

## 2. O que escrever

### 2.1 Consertar "Sombras na mina velha" e as conversas de Brasa

1. **Tomé dá uma instrução clara.** Quando Tomé revela a pista da luz, a resposta leva `"effects": {"quest": {"id": "sombras_mina", "hint": "Procure Brida no posto e fale sobre a luz."}}`.
2. **Brida vira a porta da missão.**
   - Depois da pista de Tomé, o tópico sobre a luz com Brida (`requires.knows` do fato de Tomé, `quest_actor` = Brida) leva direto a "Investigar a mina": `{"quest": {"start": true, "bind": "guarda"}}`.
   - Ele não pode cair numa resposta genérica.
   - Marque o tópico com `"important": true`.
3. **A mina precisa ter ação.** Novo nó depois de "ir até a mina":
   - `on_enter` com `spawn_enemy` de goblins e um chefe (`boss`) na entrada;
   - objetivos `kill` (tag) e `boss`;
   - um objetivo `pick` de uma prova (um item que o chefe deixa via `spawn`, ou `give` no `on_done`).
4. **Uma escolha moral** antes do final:
   - entregar a prova ao líder (`ia_lider.md`);
   - ou vender ao contrabandista (`deal`/`money`).
   Cada escolha leva a um final diferente e mexe em `world_flag` e reputação.
5. **Prazo:** `watch` com `node_hours_min`. Se o jogador demorar, os contrabandistas fogem e a missão vai para outro final.
6. **Repetição:** cada tópico de missão precisa de uma variante `when` por nó (`quest_node`). Assim, a mesma pergunta em outro momento diz algo novo ou empurra para o próximo passo. Nunca repita a mesma resposta genérica.
7. **Nome:**
   - "Qual é o seu nome?" e "Perguntei primeiro." não devem aparecer em toda conversa;
   - use `requires.not_asked` / `talk_days_max` e encerre o assunto com um `flag` quando o nome já foi trocado;
   - NPCs que já sabem o nome (`player_name_known`) não perguntam.

### 2.2 Uma SUPER MISSÃO principal (história do mundo)

Crie `data/quests/main_<nome>.json` com `"kind": "main"`, `"anonymous": true` e `"can_abandon": false`. Use os arquivos `docs/lore/` como base da história.

- **Atos:** 3 ou mais, cada um com 4 a 8 nós.
- **Ação em todo ato:** cada ato tem pelo menos uma luta (`spawn_enemy` + `kill`/`boss`), uma exploração (`reach`/`enter`) e uma descoberta (`know`/`pick`).
- **NPCs essenciais:**
  - atores com `npc` fixo e diálogos longos, com tópicos encadeados por `next`, 3 a 6 trocas por conversa;
  - ao menos 2 NPCs novos, escritos em `data/npcs/<vila>.json` (história, segredo, `look`).
- **Escolhas que ramificam:**
  - pelo menos 3 decisões;
  - ao menos uma delas pede um ato duro: `steal`, `kill_npc` ou trair um aliado (`relation`);
  - ao menos 3 finais, com `world_flag`s que outros NPCs comentam em `topics.json`.
- **Ligação com o resto:**
  - `watch` reage a missões secundárias concluídas (`quest_ending`) e à reputação (`village_rep_max`);
  - o líder da vila (`ia_lider.md`) participa de um ato;
  - ser preso e julgado (`judged`) pode abrir um caminho alternativo.
- **Sem spoiler:**
  - o primeiro nó é uma descoberta ("Algo estranho no rio") e o título real só aparece no ato 1 (`reveal_title`);
  - use `hint` em cada passo em que o jogador poderia se perder.
- **Recompensas:** um feitiço novo (`learn_spell` no futuro: por ora `xp`, `money`, itens), o `MAPA` no ato 1 e fatos com `map`.

### 2.3 Missões secundárias com desafio

Revise `missoes_vilas.json`, `carga_porto.json`, `ponte_raiz.json` e `rio_brasa.json`. Cada missão precisa de pelo menos:

- um objetivo de ação: `kill` com `tag`, `boss`, `pick`, `steal`, `enter` ou `event`;
- uma decisão com 2 finais;
- `hint`s claros.

Exemplos:
- **"Defesa de brasa":** `spawn_enemy` de 5 goblins perto da fazenda + um `goblin_chief` chefe.
- **"Suprimento":** `pick` de 10 trigo, `event: harvest`.

### 2.4 Mercador vende o mapa

Tópico com `requires.role: "merchant"`, `player_money_min: 30` e o efeito de missão `{"give": {"MAPA": 1}, "money": -30}`. Coloque o efeito dentro de `quest` com o `id` de qualquer missão sua; o efeito `give`/`money` funciona mesmo sem a missão ativa.

## 3. Conferência

Rode o smoke test (ou me peça). Ele valida:
- nós inexistentes;
- itens;
- tipos de objetivo;
- inimigos de `kill`/`boss`/`spawn_enemy`;
- atores.
