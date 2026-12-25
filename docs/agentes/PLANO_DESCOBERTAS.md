# Trilha da curiosidade: plano da etapa 1 (sem código). Base: cópia `povos`, 412a4ff

**Ideia central:** ver vira uma linha no PlayerLog (`viu:<id>`). Daí em diante é o que já existe: `Discovery.confere` anota, a condição de conversa abre a pergunta, `learn` abre a ponta nova, `triggers` começa a missão. Sistema novo: nenhum; peça nova: o "olhar".

## 1. O que já existe e serve
| Peça | Onde | Uso |
|---|---|---|
| Anotar uma vez, com dia, lugar e vida; sobrevive à reencarnação | `scripts/world/Discovery.gd:27` | como está |
| Entrada nasce de tag ou fato (`vem`) | `Discovery.gd:42`, `scripts/world/PlayerLog.gd:63-78` | como está |
| Assunto em camadas; resposta por ofício/povo/cidade; sem `vila` vale em qualquer uma; sem `when` = quem não sabe; `fx` na resposta | `scripts/npc/DialogueFlow.gd:100,150,347` | como está |
| Pergunta no menu | `DialogueFlow.gd:479,538,550` | ajustar ordem |
| "Puxar" uma vez, com intervalo | `scripts/npc/DialogueFlux.gd:53` | mesmo jeito, outra lista |
| Estranhar quem lembra de outra vida | `DialogueFlux.gd:70` | incluir curiosidade |
| `learn` numa resposta | `scenes/world/NpcManager.gd:2683` | como está |
| Parede no meio | `NpcManager.gd:1617` `line_clear` | como está |
| Fila de legendas, uma por vez | `scenes/ui/Caption.gd:23` | resolve "não empilhar" |
| Missão que começa no lugar | `scenes/world/QuestSystem.gd:157,181`; `scripts/quest/QuestDB.gd:53` resolve `"at"` | como está |
| Aba Achados | `scenes/ui/QuestJournal.gd:365` | mais uma seção |

### Onde o pedido briga com o código (e a saída)
1. Em `descoberta`, só entra algo depois da primeira do Fluxo (`Discovery.gd:42`) e cada entrada conta nos marcos (`progresso`). Um sapo ali acenderia o Fluxo. **Saída:** quarto registro `curiosidade`, fora de `progresso()` e `lugares()`.
2. `_perguntas` ordena por `knows` e mostra 2; curiosidade ficaria sempre em último. **Saída:** ordenar pelo dia anotado, seja fato ou curiosidade.
3. O aviso de hoje é toast, que empilha. **Saída:** todo aviso do Discovery vai para `Caption.say`.
4. `codigo` não escreve `data/dialogue` nem `data/quests`: antes dos testes da etapa 2, o `historia` precisa entregar as falas e a missão do sapo (esqueleto abaixo).
5. O sapo é uma das "criaturas do Fluxo". Ver ou perguntar dele não grava nada do Fluxo.
6. Não existe rio que brilha: é um rio comum. Precisa de uma luz (seção 7).

## 2. Formato e a corrente do sapo
Falas abaixo são provisórias; quem escreve é o `historia`.
Fluxo: vê sapo → pergunta → (velho/estalajadeiro de Azhara ou Maré) lenda → pergunta do rio → (curandeira sibilante) direção → vê o rio → missão. Quem anda até lá pula direto.

`data/world/descobertas.json`, bloco novo:
```json
{"curiosidade": {
 "sapo_brejo": {"nome": "Sapo do brejo", "ver": {"bicho": "sapo"}, "vem": {"tag": ["viu:sapo_brejo"]},
  "aviso": "Descobriu: Sapo do brejo",
  "texto": "Um sapo do tamanho de um porco, com um fogo frio na boca. Sapo não faz isso. Ou faz, e ninguém me contou?"},
 "rio_ouvido": {"nome": "O rio que brilha", "vem": {"knows": ["rio_que_brilha"]}, "aviso": "",
  "texto": "Contam de um rio no brejo que acende de noite, e que os sapos bebem dele. Parece história para criança. Parece."},
 "rio_visto": {"nome": "A água acesa", "vem": {"tag": ["viu:rio_visto"]},
  "ver": {"at": "azhara", "off": [2544, 2496], "raio": 140, "hora": [19, 5]}, "luz": "agua",
  "aviso": "Descobriu: a água que brilha",
  "texto": "O rio estava aceso. Não era lua: a luz vinha de baixo. Quem mais já viu?"}
}}
```
`data/dialogue/facts.json`:
```json
[{"id": "rio_que_brilha", "title": "O rio que brilha", "text": "Uma lenda do brejo fala de um rio que acende de noite.", "village": "azhara"},
 {"id": "rio_onde", "title": "Onde a água acende", "text": "A curandeira de Azhara diz que é no rio a sudeste da vila, depois de escurecer.", "village": "azhara"}]
```
`data/dialogue/assuntos.json` (sem `puxa`: ninguém conta antes de o jogador ter visto):
```json
[{"id": "sapo_brejo", "base": {"intriga": ["sapo_brejo"]}, "parte": 0.25, "sobre": ["bicho"], "tipo": "conta",
  "camadas": [{"pergunta": "Já viu um sapo com fogo na boca?", "r": [
   {"when": {"village": ["azhara", "mare"], "age_group": ["old"]}, "text": "Minha mãe dizia que sapo assim bebeu do rio que brilha. Eu ria.", "tipo": "misterio", "fx": {"learn": "rio_que_brilha"}},
   {"when": {"role": ["innkeeper"], "village": ["azhara", "mare"]}, "text": "Quem vem do brejo jura que eles bebem de um rio que acende. Juram depois do terceiro copo.", "tipo": "conta", "fx": {"learn": "rio_que_brilha"}},
   {"when": {"role": ["healer"]}, "text": "A baba arde e deixa a perna pesada. De onde vem o fogo, não sei.", "tipo": "conta"},
   {"when": {"role": ["guard"]}, "text": "Vi. Corri. Recomendo.", "tipo": "piada"},
   {"text": "Sapo é sapo. O seu devia estar com azia.", "tipo": "piada"}]}]},
 {"id": "rio_ouvido", "base": {"intriga": ["rio_ouvido"], "not_intriga": ["rio_visto"]}, "parte": 0.2, "sobre": ["lenda"], "tipo": "conta",
  "camadas": [{"pergunta": "Esse rio que brilha existe?", "r": [
   {"when": {"role": ["healer"], "species": ["sibilantes"]}, "text": "Sudeste daqui, onde o rio faz a volta. Só de noite. Não beba.", "tipo": "conta", "fx": {"learn": "rio_onde"}},
   {"when": {"species": ["sibilantes"]}, "text": "Quem cuida de febre sabe essas águas. Eu só sei onde não pisar.", "tipo": "conta"},
   {"when": {"role": ["fisher"]}, "text": "Peixe que brilha eu já vendi. Rio, não. Pergunta a quem mora no brejo.", "tipo": "conta"},
   {"text": "Rio que brilha? Brilha todo rio, com sol.", "tipo": "piada"}]}]},
 {"id": "rio_visto", "base": {"intriga": ["rio_visto"]}, "parte": 0.2, "sobre": ["lenda"], "tipo": "conta",
  "camadas": [{"pergunta": "A água do brejo acendeu. O que é aquilo?", "r": [
   {"when": {"role": ["healer"], "species": ["sibilantes"]}, "text": "Você viu. Minha avó tirava água dali para quem não acordava.", "tipo": "misterio"},
   {"text": "Acendeu? Vai dormir.", "tipo": "piada"}]}]}]
```
`data/quests/agua_acesa.json`, o gatilho e o miolo (o `historia` completa no formato das outras):
```json
{"id": "agua_acesa", "kind": "side", "title": "A água acesa", "start_node": "margem",
 "triggers": [{"when": {"tag": ["viu:rio_visto"]}, "reach": {"at": "azhara", "off": [2544, 2496], "radius": 64}, "silent": true}],
 "nodes": {"margem": {"text": "Tem um pote na margem, amarrado numa raiz. Alguém vem buscar desta água.",
   "objectives": [{"type": "interact", "text": "O pote está cheio até a boca.", "id": "pote_margem"}]}}}
```
O texto do objetivo é observação, nunca ordem. O ponto de interação e o fim seguem o padrão das missões atuais (confirmar os campos na etapa 2).

## 3. Outras correntes
**B. Lugar → pessoa → missão no lugar (Ravendell, "Pedra em branco").** Vê a cova aberta (`cova_aberta`, `ver` por lugar) → "Cova aberta e nenhum nome. Para quem?" → estalajadeiro e curandeira de Ravendell respondem (`fx learn ravendell_visita`, fato que já existe); um brennan de fora só pergunta do passageiro; o resto desconversa → a missão começa ao examinar os objetos na cova. A entrada por ouvir `ravendell_visita` também vale: qualquer ordem. Falta a arte da cova (agente `arte`).

**C. Boato → bicho → nada, por enquanto (urso de cristal, neve).** Ouve que "tem urso que faz barulho de copo" (`learn`, curiosidade `urso_ouvido`) → vê o urso (`urso_visto`) → glaciani caçador ou ferreiro dá uma boa resposta. Não abre lugar nem missão.

## 4. O que muda, em linhas (aproximado)
| Arquivo | Mudança | Linhas |
|---|---|---|
| `scripts/world/Discovery.gd` | registro `curiosidade`, `confere` sem a regra da `primeira` para ele, `WorldPlaces.resolve` nos dados, `ctx.intriga`, aviso na legenda, `de_outra_vida` | +25 |
| `scripts/world/ActivityLogger.gd` | o "olhar", no `POLL` de 0,5 s que já existe | +35 |
| `scripts/npc/DialogueRules.gd` | `intriga` junto de `descobriu` | 1 |
| `scripts/npc/DialogueFlow.gd` | `parte`, ordem por dia, evento `perguntou`, `retoma` (NPC puxa) | +30 |
| `scripts/npc/DialogueFlux.gd` | `estranha` vê `intriga` | 3 |
| `PlayerLog.gd`, `WorldMemory.gd`, `boatos.json` | frases de `viu`/`curiosidade`; tipo `perguntou` | 6 |
| `QuestJournal.gd` | seção "O que me intriga"; aba aparece com curiosidade | 6 |
| `autoloads/GameData.gd` | anotar calado no save antigo | 4 |
| `NightLights.gd`, `World.gd` | tipo de luz `agua` e registrar o ponto com `luz` | 8 |
| `tools/check_dados.py`, `check_dialogos.py` | vocabulário `intriga` | 8 |
| `tests/curiosidade_regras.gd` (novo, no jeito de `fluxo_regras.gd`) | seção 8 | ~80 |

**Ver sem custo por quadro:** a cada 0,5 s, só para entradas com `ver` ainda não anotadas nesta vida (acabaram, custo zero).
- Bicho: varre o grupo `enemies` (no máximo 10 vivos, `criaturas.json: limites`). Lugar: compara uma distância.
- Passa: a até 140 px; dentro do retângulo da tela sem margem; `line_clear`; no interior escuro (`interior.ambient.a > 0`), só com `player.has_light()`; `hora`, se houver.
- "Por um instante": precisa passar em duas olhadas seguidas. Não olha durante conversa ou diário aberto.
- Na prática, 0 a 2 raios por meio segundo.
- Passou: `PlayerLog.add("viu", {"ref": id})`. O resto é automático.
- Noite ao ar livre não exige tocha; a regra da luz vale para interior escuro, como pede a tarefa.

## 5. Acaso
**Jogador puxa:** com a entrada anotada e a camada ainda não perguntada àquela pessoa.
- Quem sabe (a resposta que serve tem `when`) sempre oferece.
- Quem não sabe oferece só se `hash(npc + assunto) % 100 < parte*100` (mesma conta de `DialogueFlux.visao`): sempre as mesmas pessoas, cerca de 1 em 4 ou 5.
- Depois que um leigo respondeu aquele assunto, os outros leigos não oferecem no mesmo dia.
- No máximo 2 perguntas de assunto no menu, como hoje.
- Forasteiro malvisto não pergunta coisa da terra (`Relacoes.pode(ctx, "lugar")`), como hoje.

**NPC puxa (etapa 2):** campo `"retoma": {"quem": {...}, "puxa": [...], "reage": [...]}` no assunto.
- Só se o jogador já anotou e `quem` confere (povo, ofício, cidade, podendo ser outra).
- Cada `retoma` uma vez por vida, no mínimo 2 dias entre uma e outra, nunca na primeira conversa com a pessoa.
- Entra em `_materia`, ao lado de `fluxo.lenda`, depois de missão, promessa e acontecimentos.

**Sem pergunta sem sentido:** `base` some com a pergunta velha (`not_intriga`); o que a própria pessoa contou não se pergunta de volta (`_camada`); o bicho comum não entra em `ver`.

**Aviso:** um por vez pela fila da legenda.

## 6. O que grava
| Quando | PlayerLog | WorldMemory |
|---|---|---|
| Vê | `viu {ref}` (dia, hora, lugar; tag `viu:<id>`) | nada |
| Anota | `curiosidade {ref}` | nada |
| Pergunta | `ask` (já existe) | `perguntou {npc, about}`: peso 1, 10 dias, alcance perto, como `asked_flux` |
| Aprende a lenda | `learned_fact` (já existe) | nada |

- Outro morador comenta por `retoma` com `"knows_event_min": {"perguntou": 1}`; sem sistema novo.
- **Save antigo:** `VAZIO.merged` cria o registro. Não há anotação retroativa de bicho visto ou morto. Entradas por `knows` já sabidas entram caladas ao carregar. Missão nenhuma dispara sem `viu`.
- **Reencarnação:** a anotação fica; ver de novo atualiza a vida sem avisar; quem lembra de outra vida pode causar estranheza, pela regra de hoje.

## 7. O rio
Rio real do continente, no brejo de Azhara: margem em **(25512, 53432)** = `azhara` + `off [2544, 2496]`, cerca de 224 tiles a sudeste do centro (meio minuto correndo, estimativa). Célula da margem com profundidade +0,86 (terra), bioma `swamp`, onde já nascem sapos (peso 3).
- Falta: a luz na água. Na etapa 2, um tipo `agua` em `NightLights.KINDS` (só luz, à noite); o aspecto passa por prévia do agente `arte` e OK do usuário.
- Falta conferir no jogo: árvore ou pedra sobre o ponto, caminho até lá e a vista à noite.

## 8. Testes e riscos
**Testes (cada um com número no Smoke):**
1. Sapo perto, na tela, sem parede: uma anotação e um aviso só.
2. Atrás de parede, longe, por uma olhada só, ou no escuro sem tocha: nada.
3. Ver sapo não muda `progresso()` nem `descoberta`.
4. Corrente inteira: ver → perguntar → `rio_que_brilha` → perguntar → `rio_onde` → ver o rio de noite → missão ativa.
5. Pulando etapas: direto ao rio começa a missão.
6. Leigos: a pergunta aparece em parte deles, sempre os mesmos; dez coisas novas juntas saem uma por vez.
7. Save sem `curiosidade` abre e não avisa nada; reencarnado não recebe aviso repetido.
8. `check_dados.py`, `check_dialogos.py`, Smoke (base: 1046 OK, 0 falhas).

**Riscos:**
- O menu corta em 3 (`MENU_MAX`): Fluxo, povos e laços vêm antes e a curiosidade pode sumir. Medir em teste; se sumir, reservar 1 vaga.
- Azhara tem uma curandeira só; morta, `rio_onde` não se aprende. Não trava: o rio se acha andando.
- Sapo só nasce em brejo: quem nasce longe demora a ver. É aceitável para uma corrente ocasional.
- Sapo ataca enquanto o aviso aparece; a legenda não pausa nem cobre o centro.
- `check_dialogos.py` pode exigir `vila` ou `puxa` em assunto; conferir na etapa 2.
- `triggers` não olha a hora aqui: depois de visto, a missão pode começar de dia.

**Ordem da etapa 2:** (a) `historia` escreve os dados do sapo; (b) olhar e registro, com testes 1 a 3; (c) conversa; (d) rio, luz e missão; (e) vídeo. `retoma` por último.
