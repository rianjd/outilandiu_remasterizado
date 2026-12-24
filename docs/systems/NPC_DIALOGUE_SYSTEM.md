# Conversas

Como uma conversa é montada, onde ficam os textos e como escrever mais. Tudo é regra e dado: não existe caso
especial para um NPC, uma vila ou uma missão.

## Quem faz o quê

| Arquivo | Papel |
|---|---|
| `scenes/ui/DialogueBox.gd` | a caixa: abre, mostra as opções, despede |
| `scripts/npc/DialogueFlow.gd` | o fio: o que o NPC diz ao abrir e o que o jogador tem motivo para dizer |
| `scripts/npc/DialogueReplies.gd` | a ligação: tipo da fala -> respostas, pergunta de volta, ponte |
| `scripts/npc/DialogueTopics.gd` | tópicos (`topics.json`, `facts.json`, conversas das missões) |
| `scripts/npc/DialogueRules.gd` | as condições (`when`, `requires`, `quem`, `tags`) |
| `scripts/npc/DialogueBank.gd` | bancos de falas soltas (`bank_*.json`) |
| `scenes/world/NpcManager.gd` | contexto, efeitos, memória, e a frase pronta (`fala` e `dita`) |
| `tools/check_dialogos.py` | verificador: sem argumento lê os dados; com um `.jsonl` lê conversas simuladas |

## A ordem de uma conversa

`DialogueFlow.abre` = cumprimento + **uma** matéria, a primeira que existir: missão; jogador ferido; promessa em
aberto; o que os dois viveram ou o que ele soube do jogador; o que ele viu; a vida dele; o que a vila comenta;
como acabou uma história antiga. Quem detesta o jogador só fala de missão.

### Da fala dele para a minha

Toda fala do NPC tem `tipo` (parabens, agradece, acusacao, cobranca, luto, queixa, confissao, piada, alegria, aviso,
misterio, conta, noticia, pergunta_nome, pergunta_origem...) e `sobre` (pessoas, lugares, temas). É dado da fala, ao
lado do texto; nunca se adivinha pelo texto. `DialogueFlow.opcoes` monta a lista:

1. as respostas escritas na própria fala (`next`); com duas ou mais, só elas;
2. senão, as de `respostas.json` para aquele `tipo`: uma pelo tom, depois as que tocam no assunto (`sobre` da fala, em
   `tipos.assunto`; a pergunta tem que se entender sozinha, sem "isso" nem "ela"). `um_de` = jeitos de dizer a mesma
   coisa, cada um com as respostas que só cabem nele. `ferido` é o corpo do jogador; `preocupacao` é um assunto;
3. depois, outros assuntos (`menu`), com ponte: "Falando no Osvaldo..." se a pessoa é a mesma, "Falando nisso..." se
   há outra marca de `sobre` em comum, "Mudando de assunto..." se não há nada. Sem ponte quando a fala já fechou o assunto (`fecha`) ou quando um dos dois
   não tem `sobre` (serviço, nome). Se ele fez uma pergunta, só respostas.

Quando o assunto esfria (`esfriam`), o NPC pode perguntar algo de volta (`devolve`): uma pergunta por conversa, cada
uma uma vez na vida; entre as que cabem, a que o jogador menos ouviu.

Fala do NPC com mais de um jeito de ser dita: sai a menos ouvida nesta vida, de qualquer boca
(`DialogueFlow.menos_ouvida`, em `world_flags.ouvidas`). Fala do jogador é fixa por NPC e dia. Resposta com `guarda` ele lembra em outro dia.

`DialogueFlow.menu` = missão (sempre no topo, sem gastar paciência), entrega do que foi prometido, convite para a
história do dia, perguntas sobre fatos que o jogador sabe, gente que ele procura. No máximo 3, fora serviço
(comprar, hospedar) e despedida. A paciência vem do jeito do NPC (falante 4 assuntos, calado 2, os outros 3).

## Nomes

Só `NpcManager.fala` (NPC) e `dita` (jogador) decidem como alguém é chamado. O NPC que cita um desconhecido diz quem
é ("a Brida, a guarda,"); o jogador só usa o nome depois de ouvir (`knows_name`). Escreva sempre o nome puro.

## Arquivos de texto (`data/dialogue/`)

* `respostas.json`: `tipos`, `com_assunto` (tipos que aceitam pergunta sobre o assunto), `devolve`, `pontes`.
* `conversa.json`: cumprimentos (com `tipo`), convites, despedidas. Listas de `texto` ou
  `{"when": {...}, "text": "...", "peso": n}`; vale a variante mais específica.
* `historias.json`: a vida do NPC. `grupo` `oficio` ou `casa`, `quem` (condição), `capitulos` (um por dia; `abre`,
  `next` com `id`, `fala`, `r`, `fx`, `next`; cada `r` com `tipo`), `pedido` (o que ele aceita receber), `depois`. O capítulo seguinte lê
  o que o jogador respondeu: `"when": {"disse": "id"}`, `{"cumpriu": true}`, `{"faltou": true}`.
* `assuntos.json`: fatos do mundo. `base` (o que o jogador precisa ter; sem ela, saber o próprio fato), `vila`,
  `requer`, `fonte` (quem viu), `boato` (quem comenta), `puxa` (como o NPC conta), `reage`, `camadas` (perguntas,
  cada uma mais funda que a anterior, com respostas por ofício, jeito ou pessoa).
* `topics.json`: serviços e tópicos fixos. `facts.json`: título dos fatos no diário.
* `bank_<intenção>.json`: falas soltas. Toda tag é exigência; as que abrem conversa têm `tipo`.
* Conversas de missão ficam na missão (`data/quests`, `topics`). `puxa` é o que o NPC deixa escapar antes de o
  jogador perguntar.

Variáveis: `{player}`, `{village}`, `{o}` (o/a de quem fala), `{pedido}`, `{about_name}`, `{mem_*}`, `{dir:lugar}`,
`{actor:papel}`.

## A gente dele (casais, famílias, amigos)

- `data/world/lacos.json`: quem é ligado a quem. Um registro por laço, vale nos dois sentidos
  (`kind` = o que b é de a; `desde` = anos; `mem` = lembranças; `mora` = dividem a casa).
  `tools/gen_familias.py` completa quem é novo e não mexe no que está escrito; quem chegou para
  morar com alguém fica em `data/npcs/familias.json` (`mora_com`).
- `data/dialogue/lacos.json`: como se chama (`tipos`), as lembranças com a versão de cada um
  (`a`/`b`), o que se pergunta (`geral`), o que o jogador fez com a pessoa (`feitos`) e o luto (`perdas`).
- Tipo novo de laço: uma linha em `tipos`, `lembrancas` e `perdas`, e as horas da notícia em
  `data/world/boatos.json` (`rede.lacos`).
- Grava em `NpcState.flags.laco[outro]` o que ele já contou e se já disse quem é; no diário do
  jogador, `laco` e `lembranca`. Só o que foi ouvido vira pergunta com o outro.
- Chama pelo vínculo ("minha mulher"); pelo nome, só depois que o jogador sabe quem é.
- Código: `NpcBonds.gd` (carga e casa) e `DialogueBonds.gd` (fala). Regras em `tests/lacos_regras.gd`.

## Os povos

A relação entre as espécies (`docs/systems/RELACOES_NO_JOGO.md`) dá às condições: `afeicao_min`/`afeicao_max` (número),
`faixa` (odiado, malvisto, neutro, benquisto, de_casa), `cumprimento` (hostil, frio, comum, bom, de_casa), `do_povo` (povo de
quem fala), `ouve` (povo do jogador), `mesmo_povo`, `forasteiro`, `fechado` (só gestos). Qualquer número do contexto aceita `_min` e `_max`. O efeito
`{"gatilho": "nome"}` numa resposta dispara a ofensa ou conquista escrita em `reacoes` (`data/world/relacoes.json`).
As falas de presente, sinais, verdade, avisos e os gestos ficam em `conversa.json`, `povos`. O jeito de cada povo falar fica em `especies.json`.

## O Fluxo (descoberta progressiva)

- `data/world/descobertas.json` + `Discovery.gd`: três registros separados. `descoberta` (achou uma referência: nasce de
  uma tag do PlayerLog ou de um fato aprendido; só uma `primeira` abre a trilha), `conhecimento` (alguém explicou; efeito
  `entende` ou `versao`), `conexao` (o jogador juntou duas descobertas e quem ouviu reconheceu; efeito `liga`).
  Os marcos (`fluxo_descoberto`, `fluxo_investigacao`, `estruturas_conectadas`, `rede_fluxo_descoberta`) são contas em
  `progresso`: missão nenhuma os liga à mão. Lugar novo = uma linha em `descoberta` com a tag ou o fato que a missão já grava.
- `data/dialogue/fluxo.json` + `DialogueFlux.gd`: `visoes` diz de onde cada NPC olha para o assunto (ofício, povo, idade,
  jeito); `assuntos` é o que o jogador puxa; `lendas`, o que o NPC solta. Antes da primeira descoberta as lendas saem e
  o jogador pode reagir ao que ouviu, mas nem pergunta nem resposta fala do Fluxo.
- Condições novas: `descobriu`, `entende`, `ligou` (tem todos), `fluxo` (marco), `visao`, `povo`, `versoes`. `not_` na frente
  de qualquer condição a inverte.
- O que grava: PlayerLog `descoberta`, `conhecimento`, `conexao`; WorldMemory `asked_flux` (quem mora ou trabalha com o NPC fica
  sabendo que o jogador pergunta por isso) e `estranhou`.
- Outra vida (`Rebirth.renasce`): ficam os três registros, os fatos e os nomes; somem relação, confiança, conversas e
  reputação. Quem é da vila de uma coisa que o jogador só conhece de outra vida estranha a pergunta antes de responder.

## Regras para escrever

* Opção é uma frase inteira que o jogador diria, nascida do que foi dito ou do que ele sabe.
* Cada opção de um mesmo nível leva a resposta e consequência diferentes.
* Fala curta, português simples, sem travessão. Nada de "missão" na tela.
* Quem não sabe responde do jeito dele; ninguém sabe tudo.
* Adjetivo de quem fala usa `{o}`.
* Rode `python3 tools/check_dialogos.py` (tem que dar 0) e o smoke (`tests/conversa_regras.gd`).
