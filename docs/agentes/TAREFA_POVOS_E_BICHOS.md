# POVOS E BICHOS: cada bicho sente cada povo de um jeito (usuário, 2026-12-25)
**Quem faz (25/12):** `codigo`: tabela, função única, reações e testes, com as animações que já existem. `arte`: pose de reação que faltar. `historia`: boatos e falas. Coordenador: revisa a tabela e o vídeo.
"igual tem a relação entre espécies, tem a relação entre espécies e animais, tipo um draco bota medo em qualquer animal, já o humano não assusta vacas, feranos não assustam nada e aquele roxo de cabeça rachada não é nem atacado por criaturas corrompidas e por aí vai com diversos comportamentos."

**Na fila:** logo depois do lote 1 dos monstros no jogo (item 5), quando já houver animal e criatura do Fluxo andando. Vale também para os lotes 2 e 3 sem código novo.
Bicho com bicho e bandos: `TAREFA_ANIMAIS.md`, que vem antes; usar a mesma função e o mesmo bando. Leia antes: `REGRAS.md`, `docs/lore/RACAS_E_POVOS.md`, `docs/lore/RELACOES_ENTRE_POVOS.md`, `docs/systems/RELACOES_NO_JOGO.md`, `TAREFA_MONSTROS_20.md` (as espécies e "Caçar e os feranos").

## O que o usuário decidiu (não muda)
- **Draco:** bota medo em qualquer animal.
- **Humano:** não assusta vaca (bicho acostumado com gente fica tranquilo).
- **Ferano:** não assusta bicho nenhum.
- **Umbrali** (roxo, cabeça rachada, marcado pela Ruptura): criatura corrompida pelo Fluxo nem o ataca.

## Como construir
1. **Uma tabela só**, `data/world/bichos_e_povos.json`, no modelo de `relacoes.json`: o que o povo passa (cheiro, tamanho, calor, silêncio, Fluxo) de um lado, o que o bicho sente do outro, e exceções escritas por par. Par sem linha cai no padrão do temperamento. Nada de `if` por espécie.
2. **Temperamento do bicho:** manso (vaca, ovelha, cabra, porco, galinha, pato), arisco (coelho, veado), bravo (javali, urso, jacaré), corrompido (os do Fluxo), e gente-monstro (goblin, ogro, esqueleto, minotauro), que segue como hoje.
3. **Reações, peças genéricas:** ignora; repara (levanta a cabeça e olha); chega perto; segue; recua devagar; foge em bando; avisa antes (bufa, rosna, bate a pata); ataca; não ataca, só acompanha com os olhos; abre caminho.
4. **Distância e jeito contam.** Andar devagar chega mais perto; correr, dash, golpe, feitiço, sangue de caça e tocha acesa mudam a reação. Quem bateu perde a paz com aquele bicho e com os que viram.
5. **Uma função só** decide (bicho, pessoa) -> reação, usada para o jogador e para NPC: a vaca da fazenda de um humano não foge do dono, e o draco morador faz as galinhas saírem do caminho.

## Proposta para os 25 povos (as linhas com * são do usuário)
| Povo | Animais mansos e ariscos | Animais bravos | Criaturas do Fluxo |
|---|---|---|---|
| Humano* | mansos nem ligam; ariscos fogem de perto | atacam se chegar perto | atacam |
| Anão | mansos nem ligam; cheiro de fumaça espanta o arisco | atacam | atacam |
| Mago | mansos reparam | atacam | sentem de mais longe |
| Fada | chegam perto e seguem | não atacam se ela não bater | sentem de mais longe |
| Draco* | **todos fogem** | **recuam e abrem caminho** | hesitam, avisam antes |
| Umbrali* | ficam inquietos e se afastam | avisam mais | **não atacam**; se ele bater, só aquela revida |
| Ferano* | **nada se assusta** | reparam e deixam passar; brigam se ele bater | atacam |
| Verdanos | chegam perto; veado não foge | deixam passar | atacam |
| Musgari | nem percebem parado; pastam perto | nem percebem parado | demoram a perceber |
| Âmbaro | seguem pelo cheiro doce | reparam; urso segue | atacam |
| Ribeirino, Salino | normais; pato chega perto | jacaré e caranguejo comum ignoram | atacam; as da água hesitam |
| Cauri | normais | escorpião e outros de casca ignoram | atacam |
| Vultari | galinha, pato e coelho fogem de longe | normais | atacam |
| Sibilante | galinha, pato, coelho e sapo fogem | avisam mais | veneno delas não pega |
| Cinzento, Velado | percebem bem mais tarde | percebem mais tarde | percebem mais tarde |
| Lunari | à noite ficam calmos perto | à noite não atacam primeiro | atacam |
| Pedrino | nem ligam; pássaro pousa | nem ligam parado | demoram a perceber |
| Marechal | reparam no passo pesado, saem do caminho | recuam uma vez, depois atacam | atacam |
| Ignari | têm medo do calor | não chegam perto | as de fogo ignoram |
| Glaciani | normais | normais | as de fogo evitam |
| Ferrugem | o barulho espanta o arisco | estranham e avisam | atacam |
| Aurino | chegam perto da luz | ficam calmos | são atraídas de longe e atacam primeiro |
| Brennan | mansos o seguem (vive de rebanho) | normais | atacam |

## O que grava e quem repara (antes do código)
- `PlayerLog`: bicho que o seguiu, que fugiu dele, criatura que não o atacou. Só a primeira vez de cada par e quando algum morador viu.
- `WorldMemory`: boato pequeno por vila. Exemplos do tom: fazendeiro reclama que as galinhas não botam desde que o draco chegou; guarda estranha que o bicho da mina passou reto pelo umbrali, e a desconfiança que já existe com umbralis cresce ali.
- Ninguém explica o motivo. O jogador descobre observando; nada de aviso na tela.
- Missão: nenhuma pode travar porque o bicho não ataca ou foge. Alvo de missão tem saída escrita.
- Umbrali em caverna de criatura do Fluxo: não pode ficar fácil demais. Bater numa acorda as que viram, e chefe ataca sempre.

## Etapas
1. Tabela dos 25 povos com as 10 reações e as exceções. **PARE para o usuário trocar o que quiser.**
2. Código com a função única, e um vídeo curto com draco, humano, ferano e umbrali passando pelos mesmos bichos. **PARE para o OK.**
3. NPCs, boatos e falas; depois os bichos de cada lote novo só ganham linhas na tabela.

## Conferir
Teste que passa os 25 povos por cada temperamento e confere a reação; bater quebra a paz; bando foge junto e não atravessa cerca, casa nem água; fugir não prende bicho no canto; NPC dono não espanta o próprio rebanho; tempo de quadro com o máximo de vivos. Save antigo. Smoke sem FAIL.
Regras de sempre: sem commit, testes com `--saves-dir`, não tocar nos saves do usuário, animação só a que já existe (se faltar uma de reparar ou recuar, prévia antes).
