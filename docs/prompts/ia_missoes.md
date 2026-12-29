# Prompt para a IA de falas: missões (data/quests/)

Você escreve missões para o outilandiu. O código já existe: `QuestDB`, `QuestSystem`, `QuestRules` e o diário (tecla J). Seu trabalho é só criar os arquivos JSON. **Use `data/quests/pocao_curandeiro.json` como exemplo completo e funcionando.**

## 1. Arquivos
- Um arquivo por missão: `data/quests/<id>.json`, com um objeto da missão, ou `{"quests": [...]}` com várias.
- Arquivos que começam com `_` são ignorados (servem para rascunho).
- Toda missão diz o tipo: `"tipo"`: `favor`, `checklist`, `capitulo` ou `descoberta` (nomes no diário em data/ui/diario.json).
- Parar a missão até uma hora ou dia: no nó, `"espera": {"ate": {"node_hours_min": 6}, "dica": "por quê"}` (ou `flag_dias_min`). Só o `watch` anda enquanto espera.

## 2. A missão é uma árvore
```json
{
  "id": "pocao_curandeiro",
  "title": "Febre na vila",
  "tipo": "favor",
  "summary": "Texto do diário. Aceita {actor:x}, {var:x}, {dir:lugar}.",
  "actors": {"curandeiro": {"role": "healer", "label": "o curandeiro"}},
  "vars": {"preco": 15},
  "start_node": "buscar",
  "fail_node": "tarde_demais",
  "repeatable": false,
  "can_abandon": true,
  "facts": [{"id": "febre_vila", "title": "A febre", "text": "..."}],
  "nodes": { "...": {} },
  "topics": [ ... ]
}
```

### Atores
Os atores são os papéis da história.
- O molde pode usar `npc` (um id fixo, por exemplo `"brasa_tome"`), `role`, `village` e `species`. Os três últimos aceitam um valor ou uma lista.
- Antes de a missão começar, **qualquer** NPC que encaixe no molde pode oferecer a conversa.
- O efeito `"bind": "curandeiro"` prende aquele NPC ao papel. A partir daí, só ele fala como curandeiro nessa missão.
- Na missão principal, use `npc` fixo para os personagens importantes.

### Nós
```json
"buscar": {
  "title": "Ingredientes na mata",
  "text": "Descrição no diário",
  "done_text": "Como aparece em 'O que aconteceu' depois de passar",
  "places": {"mata": {"type": "trees", "from": "player", "min": 260, "max": 900}},
  "on_enter": { "efeitos" },
  "objectives": [ ... ],
  "complete": "all",
  "on_complete": { "efeitos" },
  "next":  [{"when": {...}, "to": "entregar", "effects": {...}}],
  "watch": [{"when": {"node_hours_min": 48}, "to": "tarde_demais"}]
}
```
- `complete` vale `"all"` ou `"any"`: diz se o nó fecha com todos os objetivos obrigatórios ou com qualquer um.
- `next` é testado quando os objetivos se cumprem. Vale a **primeira** saída cujo `when` passar, e é assim que a árvore se divide.
- `watch` é testado **o tempo todo**. Serve para prazo, atalho, falha e para quando algo muda no mundo.
- Um nó sem `next` só muda por conversa, com o efeito `"goto"`.
- **Nó final:** tem `"end": "success"` ou `"end": "fail"`, mais `title`, `text` e `rewards`. Uma missão pode ter **vários finais**; o diário mostra o final alcançado.
- `places`:
  - `{"at": "brasa.market"}`: um lugar do mapa pelo nome (lista em `data/README.md`), com `"off": [dx, dy]` em px se for ali perto. Nunca escreva coordenada do mundo;
  - ou `{"type":"trees","from":"player","min":..,"max":..}`: um ponto com várias árvores perto, sorteado ao entrar no nó.
  - O lugar é guardado no save. `{dir:mata}` vira, por exemplo, "a nordeste, a uma caminhada".

### Gatilhos de mundo (`triggers`)
Uma missão não precisa nascer só de conversa. `triggers` na raiz dispara quando o jogador chega a um lugar e/ou quando condições valem:
```json
"triggers": [
  {"reach": {"at": "mina_velha", "off": [0, 48], "radius": 170}, "when": {...}, "node": "mina_encontrada", "unknown": true}
]
```
- `reach` é opcional: sem ele o gatilho dispara assim que `when` passar.
- `when` usa o mesmo vocabulário de `requires`/`when` (inclusive `knows`, `world_flag`, `quest_ending`).
- `node` é o nó inicial (padrão `start_node`). Use um nó de descoberta, sem explicar o motivo, só com o que o jogador vê.
- `unknown: true` esconde o título/summary reais no diário e no rastreador enquanto a missão não é explicada; o nó de descoberta aparece pelo título dele. A conversa revela com `{"quest": {"reveal": true, ...}}`.
- `silent: true` não mostra o aviso "Nova missão". O gatilho só dispara com a missão em `none`.
- Depois da descoberta, um tópico com `requires.quest_node` no nó de descoberta explica o motivo e segue a missão: `"effects": {"quest": {"bind": "ator", "reveal": true, "goto": "nó_de_explicacao"}, "learn": "fato"}`.

### Objetivos
Campos comuns a todos: `id`, `type`, `text`. Opcionais: `optional`, `hidden` (só aparece depois de feito), `silent` (sem aviso na tela) e `on_done` (efeitos).

| type | campos | cumpre quando |
|---|---|---|
| collect | item, qty | tiver os itens na mochila; desmarca se perder |
| talk | actor, topic (opcional) | conversar com o ator (sobre esse tópico) |
| reach | place ou x,y; radius | chegar perto |
| know | fact (ou lista) | souber o fato |
| flag | flag: {k: v} | world_flag igual |
| var | var, min, max | variável da missão no intervalo |
| kill | enemy (tipo ou "any"), qty | matar inimigos depois de entrar no nó |
| wait | hours | horas de jogo desde que entrou no nó |
| cond | when: {...} | qualquer condição |
| manual | — | só pelo efeito `complete_obj` |

Itens: use o nome de `ItemConfig.ID` (`"ERVA_LUAR"`, `"HEALTH_POTION"`, `"WOOD"`...). Se precisar de um item novo, peça a mim: tenho que criar o ícone.

## 3. Efeitos de missão
Os efeitos vão em `on_enter`, `on_complete`, `rewards`, `next[].effects` e `on_done`. Nas falas, entram como `"effects": {"quest": {...}}`.
```json
{"id": "outra_missao",
 "start": true,
 "goto": "nó",
 "bind": "ator",
 "set": {"preco": 25}, "add": {"pistas": 1},
 "take": {"ERVA_LUAR": 3}, "give": {"HEALTH_POTION": 2},
 "money": 15,
 "xp": 50, "learn": ["fato"], "world_flag": {"febre_curada": true},
 "relation": {"curandeiro": 5}, "trust": {"curandeiro": 2},
 "spawn": [{"item": "FLOR_BRASA", "qty": 1, "place": "mata", "spread": 70}],
 "complete_obj": "entregar",
 "fail": true, "abandon": true, "track": true, "toast": "texto"}
```
- `id` é opcional: sem ele, vale a missão do tópico.
- `start` vale `true` ou `"nó"`.
- `reveal: true` tira o estado `unknown` de uma missão descoberta pelo mundo (junto com o efeito vai normalmente `"goto"` e `"bind"`).
- `bind`: o NPC da conversa passa a ocupar esse papel.
- `money` aceita um número ou `"var:preco"`, que paga o valor combinado na conversa.
- `spawn` põe itens brilhando no chão, que o jogador recolhe.

## 4. Conversas da missão (`topics`)
Usam o mesmo formato de `topics.json` (ver `ia_falas_conversas.md`). Diferenças:
- Já entram com prioridade 95 e não sofrem a reação de "pergunta repetida".
- Toda opção de missão precisa de `"quest_actor": {"<missão>": "<ator>"}` no `requires`. Sem isso, a opção aparece para qualquer NPC.
- Condições novas, que valem em qualquer `when` ou `requires`, inclusive em topics.json e nos bancos:
  - `quest: {"id": ["none","active","done","failed"]}`
  - `quest_node` / `quest_not_node: {"id": ["nó"]}`
  - `quest_ending: {"id": ["final"]}` (por onde terminou)
  - `quest_visited` / `quest_not_visited: {"id": ["nó"]}`
  - `quest_var_min` / `quest_var_max: {"id.var": n}`
  - `quest_obj` / `quest_not_obj: {"id": ["objetivo"]}`
  - `quest_node_hours_min` / `quest_node_hours_max: {"id": horas}`
  - Formas curtas, só dentro da própria missão: `var_min`, `var_max`, `obj_done`, `obj_not_done`, `node_hours_min`, `node_hours_max`.
- Placeholders nas falas: `{dir:lugar}`, `{actor:x}`, `{var:x}`, além dos normais (`{player}`, `{name}`...).

## 5. Como escrever bem (o que eu quero)
- **A missão nasce da conversa — ou do mundo.** Nada de "aceitar missão": o NPC conta um problema e o jogador se oferece, ou o jogador descobre o lugar primeiro e uma missão sem explicação começa (`triggers` + nó de descoberta + `unknown`), para a conversa explicar depois. Use `requires` de relação e confiança e `knows` para que só apareça depois de algum papo.
- **Pelo menos 2 caminhos e 2 finais por missão secundária**, por exemplo: ajudar até o fim × só cobrar; atalho com item; prazo que falha.
- **Escolhas mudam o mundo:**
  - `world_flag` que outros NPCs comentam em topics.json, com `when: {"world_flag": {...}}`;
  - relação e confiança com os atores;
  - fatos novos;
  - destravar outra missão (requires `quest_ending`).
- **Ligue missões a fatos existentes.** Exemplo: quem já sabe do rio escuro (`knows: rio_brasa_estranho`) ouve outra versão da história.
- **Missão principal:**
  - atos em sequência, cada um com seus nós;
  - atores com `npc` fixo;
  - `watch` reagindo a `world_flag`s de missões secundárias (o que o jogador fez antes muda o caminho);
  - `can_abandon: false`.
- Falas curtas (até ~90 caracteres) e no tom de cada personalidade. Use variantes com `when`, como em topics.json.
- **Fatos** (`facts`) continuam sendo o conhecimento do jogador. Pode incluir `"map": {"at": "mina_velha"}` num fato que aponta um lugar: no futuro, o minimapa vai mostrar um "?" ali.

## 6. Conferência
O smoke test valida todas as missões: nó inexistente, item desconhecido, tipo de objetivo errado, ator desconhecido. Rode-o (ou me peça para rodar) depois de escrever.
