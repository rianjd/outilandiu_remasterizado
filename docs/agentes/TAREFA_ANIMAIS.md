# ANIMAIS COMUNS: o desenho dos 8, onde nascem, em grupo, e quem foge de quem (usuário, 2026-12-25)
**Quem faz:** **um agente só, do começo ao fim: `arte` (Opus)**, desenho e código. O usuário pediu os dois juntos ("no mesmo agente"); não dividir com `codigo`. Coordenador: revisa a prévia, a tabela e o vídeo.

"junto com a geração dos animais, no mesmo agente, arrumar os spawns, para fazer sentido, andar em grupo, fugir de outras espécies, tipo veado fugir de jacaré (exemplo natural)."

**Quando:** PRÓXIMO DA FILA (usuário, 25/12: "subir animais para próximo da fila"), na primeira vaga, na cópia `povos` (livre, igual à `main`). A prévia do desenho não depende de nada; o código começa com o lote 2 já no jogo (o jacaré comum vem dele). O lobo é desenhado em `TAREFA_MORTES.md`: não desenhar outro. Separado de `TAREFA_POVOS_E_BICHOS.md`: lá é bicho com gente, aqui é bicho com bicho.
Leia antes: `REGRAS.md`, `ANIMACAO.md`, `docs/ARTE.md`, `docs/systems/CRIATURAS.md`, e em `TAREFA_MONSTROS_20.md` as partes "Fauna", "APROVADO em 25/12" (o que animar) e "Caçar e os feranos".

## Como está (conferido em 25/12)
- `EnemySpawner.gd`: a cada 5 s sorteia um ponto entre 350 e 1200 px do jogador, fora da vista e das vilas, e uma linha do bioma em `criaturas.json` (`tipo`, `peso`, `hora`, `grupo`).
- O grupo só existe ao nascer: os bichos aparecem juntos (28 a 60 px) e depois cada um anda por si.
- Só cabem 4 animais vivos por perto: não dá um rebanho.
- `Instinto.reacao(bicho, pessoa)` só decide sobre gente. Bicho não teme bicho.
- Nada olha água, mato, toca ou cerca. Fazenda fica dentro da zona das vilas, onde nada nasce.

## Decidido
Os 8: galinha, porco, ovelha, vaca, cabra, pato, coelho, veado. Sem magia, nunca inimigos, fonte de recurso (`TAREFA_DROPS.md`). Os que têm também versão do Fluxo: javali, urso, jacaré, caranguejo. O usuário pediu: nascer onde faz sentido, andar em grupo, fugir do predador natural.

## Tabela APROVADA pelo usuário em 25/12
| Bicho | Onde nasce | Grupo | Foge de |
|---|---|---|---|
| Galinha | fazenda e quintal de vila | 3 a 6, ciscando perto umas das outras | lobo; corre em todas as direções |
| Porco | fazenda, perto do cocho ou da lama | 2 a 4 | lobo, urso |
| Ovelha | pasto de fazenda | 5 a 8, bem juntas | lobo; o rebanho corre como um só |
| Vaca | pasto de fazenda | 2 a 5, espalhadas | lobo, urso; se juntam antes de correr |
| Cabra | fazenda de colina, encosta | 2 a 5 | lobo; sobe a encosta |
| Pato | beira de lago e rio, e na água rasa | 2 a 6, em fila | jacaré, lobo; foge para o lado oposto ao do perigo |
| Coelho | borda da mata, moita | 1 a 3 | quase tudo; para, escuta e dispara em zigue-zague |
| Veado | mata e clareira; bebe na margem cedo e no fim da tarde | 2 a 5, com um de vigia | lobo, urso, jacaré |
| Javali comum | mata, campina | 1 a 3 | urso; de lobo só foge se estiver sozinho |
| Urso comum | mata, neve | 1 | ninguém |
| Jacaré comum | margem de rio e pântano, sempre junto da água | 1 a 2 | ninguém; na terra não persegue longe |
| Caranguejo comum | areia molhada | 2 a 5 | gente e bicho grande; anda de lado |
| Lobo (agora animal, desenho novo em `TAREFA_MORTES.md`) | mata, colinas, neve | matilha de 3 a 5 | urso; caça coelho, veado e ovelha |

Todo animal comum foge também de criatura do Fluxo.

## Como construir
1. **Tudo em dado**, em `criaturas.json`, sem `if` por espécie: lugar (perto de água, mato, pasto, areia, com distância), jeito do grupo, quem teme e a que distância, quem caça.
2. **Lugar:** o ponto sorteado precisa servir ao bicho; se não serve, tenta outro. Nenhum nasce em rua, plantação, pedra ou água funda.
3. **Grupo de verdade:** o bando tem um guia. Os outros pastam perto, seguem quando ele muda de lugar, não se empilham nem andam em passo igual. Quem ficou para trás corre até o bando. Nasce e some inteiro, nunca metade.
4. **Medo passa pelo bando:** o vigia levanta a cabeça, os outros param e olham, e fogem juntos para o lado oposto. Contornam casa, cerca e água, param quando estão longe, respiram e voltam a pastar. Encurralado não treme no lugar.
5. **Predador:** com fome, espreita e corre atrás do mais fraco ou do mais afastado; às vezes erra e desiste. Se pega, come e fica calmo por um tempo. Não limpa o mapa: há limite de caças por tempo de jogo. Caça só entre bichos não conta como morte do jogador nem dá item a ele de graça; a carcaça que sobra segue a regra dos drops.
6. **A decisão continua num lugar só** (`Instinto.gd`), que passa a responder também bicho com bicho. `TAREFA_POVOS_E_BICHOS.md` vai usar a mesma função.
7. **Fazenda:** os bichos dela têm dono e lugar fixo, dentro da cerca ou perto do curral, e se recolhem à noite. Só em vila que tenha fazenda, curral ou pasto; onde faltar lugar, listar para o coordenador, sem mexer no mapa. O que tirar ou matar grava está abaixo.
8. **Limite:** trocar os 4 animais vivos por limite de bandos e de bichos, medindo o tempo de quadro antes e depois. Bicho longe pensa menos vezes por segundo. Os biomas não ficam lotados: andar um tempo sem ver nada também é normal.
9. **Hora e tempo:** veado e coelho no começo e no fim do dia; lobo à noite; com chuva o rebanho se junta. O mundo não anda com o jogo fechado.
10. Conferir também o que já nasce hoje (lobo, goblin, ogro e as criaturas do lote 1): bioma, hora e grupo fazem sentido? Mudar só o que estiver errado e listar cada mudança.

## O que grava (antes do código)
- `PlayerLog`: a primeira vez que viu o bicho, e caçar, como já é.
- `WorldMemory`: matar ou levar animal de fazenda é roubo contra o dono se alguém viu. Lobo que pegou ovelha pode virar comentário de passagem do dono.
- Animal selvagem morto por outro bicho não grava nada.

## Etapas
1. **Prévia do desenho**: os 8 animais, com GIF de parado, pastar ou ciscar, andar, correr, apanhar e morrer, em 8 direções, ao lado do humano, com sombra. As figuras já aprovadas na prancha são a base; corpo de uma peça só, sem bolas nas juntas. **PARE para o OK.**
2. **Código** do lugar, grupo, medo e predador, e os 8 no jogo.
3. **Vídeo do jogo real**: rebanho pastando e mudando de lugar; veados na margem fugindo do jacaré; matilha atrás de um bando; galinhas da fazenda. **PARE para o OK.**

## Conferir
`CriaturasRegras` com casos novos: cada bicho só nasce no lugar dele, o bando continua junto depois de um minuto, cada par da tabela foge ou não foge, o bando foge junto, ninguém atravessa cerca, casa ou água funda, ninguém fica preso no canto, predador não esvazia a área em 10 minutos de jogo, animal de fazenda volta ao lugar, save antigo abre. Tempo de quadro com o máximo de vivos. Smoke sem FAIL.

## Resposta do usuário à prévia (25/12/2026)

- Desenho aprovado, menos a corrida da **cabra** e do **veado**: "para ser mais saltitante".
- Acertos do coordenador na morte: ovelha cai de lado com a lã à vista; cascos da vaca, porco, cabra e veado não aparecem como bolinhas sobre o corpo.
- Ordem: prévia da corrida e das mortes corrigidas, depois a Etapa 2 (código) no mesmo agente, depois o vídeo com PARE.
- Corrida saltitante e mortes corrigidas: **aprovadas** (25/12/2026). Entram no jogo junto com a Etapa 2.
