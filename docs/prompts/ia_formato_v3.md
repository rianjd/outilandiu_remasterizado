# Formato v3 das missões: agenda de NPC, conversas, pensamentos, notas, ser notado

Este formato **soma** ao ia_missoes.md e ao ia_missoes_v2.md, que continuam valendo. Não mexa em código. Tudo abaixo vai no JSON da missão (data/quests/*.json).

Coordenadas: use `place` (um nome de `places` de algum nó já visitado) ou `x`/`y`. Horas vão de 0 a 24 e podem virar a noite, por exemplo `"from": 22, "to": 3`.

---

## 1. `schedules`: o NPC vai a um lugar em um horário

Lista no topo da missão. Enquanto a missão estiver ativa, cada item substitui a rotina normal do NPC. Ele sai andando, mesmo para fora da vila.

```json
"schedules": [
  {"actor": "contrabandista", "nodes": ["vigiar_osvaldo"], "from": 21, "to": 24,
   "place": "mina", "offset": [-14, 6], "actions": ["small_talk"],
   "secret": true, "with": "pirata", "convo": "acordo_mina",
   "on_spotted": {"goto": "osvaldo_flagrado"}},
  {"actor": "pirata", "nodes": ["vigiar_osvaldo"], "from": 21, "to": 24,
   "place": "mina", "offset": [14, 6], "secret": true, "with": "contrabandista"},
  {"actor": "pirata", "away": true}
]
```

| Campo | O que faz |
|---|---|
| `actor` | Ator da missão (de `actors`). |
| `nodes` | Opcional. A agenda vale só com a missão nesses nós. Sem o campo, vale enquanto a missão estiver ativa. |
| `from` / `to` | Opcional. Janela de horas. Sem os dois, vale o dia todo. |
| `place` ou `x`/`y` | Para onde o NPC vai. |
| `building` | Em vez de lugar: `"home"` ou `"work"` leva o NPC até a porta da casa ou do trabalho dele. |
| `offset` | Opcional, `[dx, dy]` em px, para dois NPCs no mesmo lugar não ficarem um em cima do outro. |
| `actions` | Opcional. Ações do catálogo (`small_talk`, `look_around`, `carry_goods`...). |
| `away` | `true` = o NPC some do mapa ("saiu da vila"). Serve para quem só aparece em uma cena, como o pirata. Coloque como **último** item do ator, sem horário. |
| `secret` | `true` = o NPC está fazendo algo escondido e fica **desconfiado** (veja a seção 5). |
| `with` | Ator com quem ele se encontra. |
| `convo` | Id de uma conversa de `convos`. Ela toca quando os dois estiverem juntos. |
| `on_spotted` | Efeitos de missão (o mesmo formato de `effects`) se o NPC notar o jogador durante esta agenda. |

Vale o **primeiro** item que casar. Os NPCs perguntados com "onde está fulano?" respondem de acordo, por exemplo "saiu pra resolver alguma coisa ao norte da vila".

## 2. `convos`: NPCs conversam entre si, em balões

```json
"convos": {
  "acordo_mina": {
    "radius": 150,
    "fact": "ouviu_acordo_mina",
    "effects": {"goto": "decidir_flagra"},
    "lines": [
      {"who": "pirata", "text": "Trouxe o que combinamos?"},
      {"who": "contrabandista", "text": "Metade. A guarda anda farejando a mina."},
      {"who": "pirata", "text": "Metade paga metade, Osvaldo."}
    ]
  }
}
```

- A conversa começa quando os dois chegam ao lugar da agenda. As falas aparecem em balão sobre quem fala, uma de cada vez.
- Ela se repete em ciclo enquanto a agenda durar, com uma pausa entre as rodadas.
- O jogador **ouviu** a conversa se ficou dentro de `radius` (em px, padrão 150) durante a maior parte das falas. Nesse caso:
  - aprende o `fact`;
  - recebe os `effects`;
  - o PlayerLog grava `overheard`.
- Escreva de 3 a 8 falas curtas. Cada uma deve render um balão de até 2 linhas.
- Os NPCs também trocam falas soltas entre si sozinhos: duas pessoas paradas conversando na vila trocam balões com o jogador perto. Para isso o jogo usa o banco de diálogo `small_talk`, então você não precisa escrever nada novo.

## 3. `notices`: o jogador nota algo e pensa em voz alta

```json
"notices": [
  {"id": "luz_mina", "place": "mina", "radius": 90, "nodes": ["vigiar_osvaldo"],
   "from": 20, "to": 4,
   "text": "Parece que tem uma luz vindo daqui...", "fact": "viu_luz_mina"}
]
```

- Quando o jogador chega a menos de `radius` do lugar, aparece um balão de pensamento sobre ele. Isso acontece uma vez só. Já o que um objeto diz (`say`) e a narração (`toast`) saem como legenda no rodapé da tela. O `text` do nó e as pistas ficam só no diário.
- Depois:
  - aprende o `fact`, se houver;
  - recebe os `effects`, se houver;
  - o PlayerLog grava `noticed`.
- `nodes`, `from` e `to` são opcionais.
- Um `interact` também pode ter `"think": "texto"`. O pensamento aparece ao terminar a ação, por exemplo "Isto está quente. Alguém esteve aqui há pouco."

## 4. Notas para ler (`interact` com `"kind": "note"`)

```json
{"interact": [
  {"id": "agenda_osvaldo", "kind": "note", "label": "Ler", "building": "home:contrabandista",
   "title": "Caderno de Osvaldo",
   "text": "Terça, 21h — mina. Levar o pó.\n\nQuinta — Brida desconfia. Mudar o caminho.",
   "fact": "leu_agenda_osvaldo", "think": "Ele vai à mina às nove da noite..."}
]}
```

- A nota abre como bilhete, como caderno ou, se não for papel (risco na parede, inscrição), como legenda. O tipo de cada `id` fica em `data/ui/folhas.json`; sem linha lá, é bilhete. Use `\n\n` para separar parágrafos.
- Ao ler:
  - aprende o `fact`;
  - roda os `effects`;
  - mostra o `think`;
  - o PlayerLog grava `read_note`.
- Uma nota pode ser lida de novo, por isso não precisa de `once`.
- Para escolher onde a nota fica:
  - `"building": "home:<ator>"` ou `"work:<ator>"` coloca a nota **dentro** da casa ou do trabalho daquele ator. O jogador entra pela porta e lê;
  - `place` ou `x`/`y` coloca a nota no mapa: um bilhete no chão, uma placa, um diário na mina.
- Notas contam a história aos poucos: cartas, recibos, diários, horários.
- Para obrigar a leitura, use o objetivo `{"type": "read", "ref": "agenda_osvaldo"}`.

## 5. Ser notado (regra GLOBAL)

- Todo NPC enxerga com linha de visão. Casas, muros, árvores, pedras e o monte da mina **tapam** a visão.
  - De noite ele vê mais perto.
  - De costas, só percebe quem está bem perto.
  - Isso já valia para crimes e boas ações. Agora vale também para a presença do jogador.
- O NPC fica **desconfiado** quando está em uma agenda `secret`. Desconfiado, ele nota o jogador mais longe:
  1. Primeiro aparece um "?" sobre ele, o que dá um tempo para o jogador se esconder.
  2. Se continuar vendo o jogador, aparece "!" e ele diz uma fala do banco `spotted_spy`.
  3. Então:
     - a conversa para;
     - rodam os `on_spotted`;
     - o WorldMemory grava `spied`, e a vila pode fofocar a respeito;
     - o PlayerLog grava `spotted`.
- Nova chave de contexto: `spied_on_me` (bool). Vale `true` para o NPC que pegou o jogador espiando. Escreva falas para ela ("Você estava me seguindo?").
- Escreva também `data/dialogue/bank_spotted_spy.json`, com o intent `spotted_spy`: de 8 a 12 falas de susto ou raiva, por exemplo "Quem está aí?!" e "Apareça!".
- O jogador pode esperar os NPCs saírem. Quando a janela da agenda acaba, cada um volta à própria rotina.

## 6. "Onde está fulano?"

Se a pessoa perguntada estiver perto de quem responde, a resposta vira "Está ali, ó" e o nome dela pisca na tela. Não precisa escrever nada.

## 7. Objetivos novos

| type | Conclui quando | Campo |
|---|---|---|
| `overhear` | o jogador ouviu a conversa | `ref`: id da convo |
| `read` | o jogador leu a nota | `ref`: id da nota |
| `notice` | o jogador notou algo | `ref`: id do notice |
| `spotted` | algum NPC desconfiado pegou o jogador | `ref` opcional: ator |

**Regra principal: veja docs/prompts/ia_missao_implicita.md.** O diário não lista tarefas. Objetivos `optional` ficam escondidos até serem feitos, por isso escreva o `text` deles no passado.

As missões abertas devem dar **caminhos sem especificar**. Exemplo: a guarda diz "fique de olho em Osvaldo, se quiser", e o objetivo é só "Investigue a mina e Osvaldo". O jogador descobre sozinho, por um destes caminhos:
- segue o NPC no horário certo;
- lê a nota em casa dele;
- nota a luz;
- pergunta por aí.

Use objetivos `cond` ou `know` com vários `fact`, para que qualquer um desses caminhos avance a missão.
