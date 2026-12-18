# Falas entre NPCs (`npc_chat`)

Quando dois NPCs estão parados perto um do outro e o jogador passa por perto, eles trocam falas em balões. Hoje o jogo usa `small_talk` nessas trocas, e essas falas são escritas para o jogador ("você..."). Por isso soam erradas entre dois NPCs.

Escreva um banco próprio. Não mexa em código.

## Arquivo

Crie `data/dialogue/bank_npc_chat.json` no mesmo formato dos outros bancos. O jogo o carrega sozinho.

```json
{
  "intent": "npc_chat",
  "entries": [
    {
      "id": "chat_rio_0001",
      "intent": "npc_chat",
      "tags": {"village": "brasa", "phase": ["day", "dusk"]},
      "conditions": {"river_stained": true},
      "with": {"role": ["farmer", "fisher"]},
      "lines": [
        {"who": "a", "text": "Viu a cor do rio hoje, {other}?"},
        {"who": "b", "text": "Vi. Nem os peixes querem ficar."},
        {"who": "a", "text": "Isso vem lá de cima, da mina. Escreve o que eu digo."}
      ],
      "weight": 1
    }
  ]
}
```

## Campos

| Campo | O que faz |
|---|---|
| `lines` | A troca, de 2 a 4 falas. `"who": "a"` é quem puxa o assunto; `"b"` é quem responde. |
| `tags` / `conditions` | Valem para **A**, com as mesmas chaves e regras dos outros bancos: `role`, `sex`, `species`, `village`, `phase`, `mood`, `rep`, `river_stained`, `village_food`, `has_newborn`, `deed`... |
| `with` | Filtro para **B**: `role`, `species`, `mood`, `sex`, `village`... aceitando um valor ou uma lista. Dois campos são especiais:<br>• `"same_village": true` ou `false`;<br>• `"bond": "confia"` (ou uma lista), o vínculo de A com B em `bonds`. |
| `weight` | Opcional. Mais peso faz a troca sair mais vezes. |

Marcadores nas falas:
- `{other}` vira o nome de quem ouve;
- `{me}` vira o nome de quem fala;
- os marcadores de sempre, como `{village}`, também valem.

## O que escrever (mínimo de 120 trocas)

- **Falas entre eles, não para o jogador.** Nada de "você, forasteiro". Eles falam da vida deles.
- **Por profissão**, com uma troca entre profissões diferentes:
  - lavrador com lavrador, sobre a terra e a chuva;
  - guarda com guarda, sobre a ronda e o turno;
  - mercador com freguês, sobre o preço;
  - ferreiro e cliente;
  - pescador e lavrador.
- **Por hora**: manhã com sono, tarde de trabalho, fim do dia cansado, noite com medo de monstro.
- **Pelo estado do mundo**, usando as chaves que já existem:
  - comida da vila (`village_food`);
  - nascimento (`has_newborn`);
  - mortes recentes;
  - fama do jogador (`rep`, `deed`): eles comentam o que o jogador fez **sem saber que ele está ouvindo**, e isso vale para crimes e para heroísmos;
  - rio sujo (`river_stained`), em Brasa.
- **Fofoca e boato**: um conta, o outro duvida.
- **Por vínculo** (`bond`): amigos brincam, rivais se alfinetam, família se cuida.
- **Por espécie**: anão com anão, humano com elfo, e assim por diante, com o jeito de cada um falar.
- **Pistas de missão**: algumas trocas com `conditions` de missão (`quest`, `quest_node`, iguais às dos tópicos) ou de fatos (`knows`) que soltam pista sem entregar a resposta. Exemplo: "Osvaldo de novo saiu tarde ontem..." Assim o jogador que fica escutando a vila descobre coisas.

## Estilo

- Cada fala deve render um balão de até 2 linhas, com no máximo cerca de 70 caracteres.
- A troca tem começo e fim: pergunta e resposta, ou comentário e reação. Não deixe no ar.
- Use voz própria de cada vila e espécie, conforme `docs/lore`.
- Não repita a mesma piada entre vilas; varie.

## Conversa de missão

Conversa fixa de missão (Osvaldo com o pirata) não vai aqui. Ela vai em `convos`, no JSON da missão, conforme docs/prompts/ia_formato_v3.md.
