# MONSTROS: umas 20 espécies, sem contar as subespécies (usuário, 24/12)
**Aranha aprovada em 25/12** (`previas/monstros/lote2/`), feita sem a skill codixel, que fica fora de vez. Antes de entrar no jogo: o fio não pode trocar de lado de repente do parado para o andar, de frente. Peças em `lote2/folhas/`; o fio esticado se desenha em código (`fio()` de `monstros_fx.py`).
**Lote 2 inteiro APROVADO em 25/12** (aranha, morcego, caranguejo e jacaré nas duas versões, besouro). **No jogo e na `main` em 25/12.** Depois os 8 animais comuns, com tarefa própria (`TAREFA_ANIMAIS.md`: desenho, lugar, bandos e predadores, um agente só), e o lote 3.
**Quem faz (25/12):** `arte`: prancha, animação, efeito do especial e GIF de cada lote. `codigo`: ligar no jogo o lote aprovado, copiando o caminho do lote 1 (`docs/systems/CRIATURAS.md`), e os testes. Coordenador: compara cada criatura com as do lote 1 antes de mostrar e revisa o código.
"quero ter umas 20 especies de monstros, sem contar com as subespecies."
Leia antes: `REGRAS.md`, `docs/ARTE.md`, `docs/REVISAO_ANIMACOES.md` (defeitos que não podem voltar). Animação: `ANIMACAO.md`, sem a skill codixel. Não confundir com os 25 povos: monstro não é gente, e nenhum pode parecer um povo do jogo (feranos são animais, vultaris são aves, sibilantes são serpentes).

## Como está (conferido em 24/12)
- 5 espécies: goblin (e chefe), esqueleto, ogro, minotauro, lobo.
- `scenes/world/EnemySpawner.gd` tem a tabela bioma -> inimigos **no código**, no máximo 6 vivos. Campina, prado, planície vermelha, deserto, cinzas e pântano só têm ogro; a neve só tem lobo.
- `scenes/enemies/Enemy.gd` é um só para todos: persegue, bate de perto, ruge, morre.

## Proposta: 5 que existem + 15 novas = 20 (o usuário ainda não viu a lista)
| # | Espécie | Onde | O que faz de diferente | Subespécies |
|---|---|---|---|---|
| 1 | Goblin* | floresta, colinas, mina | bando, foge ferido | guerreiro, caçador, venenoso, bárbaro, rei |
| 2 | Esqueleto* | terras amaldiçoadas, ruínas | desmonta ao morrer | os 4 visuais atuais |
| 3 | Ogro* | campina, colinas | lento, pancada em área | da mata, cinzento, das cinzas |
| 4 | Minotauro* | ruínas, planície vermelha | investida, atordoa se bate na parede | rubro, de gelo |
| 5 | Lobo* | mata, neve | matilha que cerca | cinza, branco, negro |
| 6 | Javali de espinho | campina, prado, colinas | investida reta, dá para desviar | pardo, rubro |
| 7 | Aranha | mata escura, mina | teia que deixa lento | parda, viúva, de cristal |
| 8 | Morcego | mina, ruínas, noite | nuvem que entra e sai | da mina, de cinza, branco |
| 9 | Escorpião | deserto, planície vermelha | veneno, pinça de frente | da areia, negro |
| 10 | Verme da areia | deserto | some no chão, a terra avisa onde sai | da areia, das cinzas |
| 11 | Sapo do brejo | pântano | língua que puxa | do brejo, venenoso |
| 12 | Jacaré | pântano, rios | parece tronco, bote da água | do mangue, pálido |
| 13 | Caranguejo | litoral, mangue | casco na frente, fraco por trás | da costa, de coral |
| 14 | Grifo | montanha, colinas | sobrevoa e mergulha, sombra no chão avisa | dourado, da neve |
| 15 | Urso | floresta, neve | aguenta muito, defende território | pardo, branco |
| 16 | Troll | montanha, neve | se cura se ninguém o acerta | de pedra, de gelo |
| 17 | Salamandra | cinzas, vulcões | rastro de brasa no chão | rubra, azul |
| 18 | Besouro couraçado | planície vermelha, cinzas, mina | couraça que quebra | de ferro, de brasa |
| 19 | Espectro | terras amaldiçoadas, noite | some e volta, teme a luz | pálido, sombrio |
| 20 | Planta carnívora | floresta, pântano | não anda, arma o bote | verde, roxa |
(* já no jogo.) Subespécie é linha no dado (cor, vida, dano, bioma, um detalhe de corpo), nunca folha desenhada de novo sem necessidade.

## MUDOU em 25/12: monstro tem magia, e há animais comuns à parte (usuário, ao ver a prancha 1)
"faltou um pouco de magia, tipo porque são hostis? tipo javali de espinho faz sentido, já os outros só são animais. (...) reaproveite alguns animais para colocar no mundo, para serem animais mesmo, fonte de recurso e não só inimigos."

**Regra:** só de olhar se entende por que aquilo ataca. O bicho do Fluxo (como os dracos, na lore) carrega a mudança no corpo, cada um a sua, nunca o mesmo cristal colado em todos. Ninguém no jogo explica a causa: os NPCs só estranham. Proposta nossa, a aprovar pela prancha 2:

| Monstro | O que a magia fez nele | Por que ataca |
|---|---|---|
| Javali de espinho | fica como está | os espinhos crescem para dentro também: dor |
| Aranha | abdômen translúcido com luz presa, fio de luz | guarda a ninhada que brilha |
| Morcego | corpo que se desfaz em fumaça escura, olhos de brasa | bebe luz: vem na tocha |
| Escorpião | carapaça de areia que virou vidro, ferrão incandescente | caça calor, e gente é quente |
| Verme da areia | fica como está, um brilho no fundo da goela | sente passos |
| Sapo do brejo | papo translúcido com fogos-fátuos engolidos | engole o que brilha e o que anda |
| Jacaré | raiz e mato vivos no dorso: um pedaço de brejo que anda | o brejo defende o brejo |
| Caranguejo | casco é um pedaço de ruína, com uma runa acesa | guarda a pedra que carrega |
| Grifo | penas com faísca de tempestade nas pontas | o céu dali é dele |
| Urso | costelas e ombro abertos em cristal que cresce | não dorme mais: dor |
| Troll | runas acesas entre as pedras do corpo | acorda quando pisam na montanha dele |
| Salamandra | brasa viva sob a pele, chama no dorso | onde deita, queima |
| Besouro | couraça de metal com fornalha acesa por dentro | come metal: vem na armadura e na espada |
| Espectro | fica como está | não sabe que morreu |
| Planta carnívora | isca de luz que imita uma pessoa ou lanterna | arma o bote |

**Fauna (corrigido pelo usuário no mesmo dia):** "quero outros animais normais, animais de fazenda e tal"; "são vários animais, mas só uns 4 são do Fluxo e animais ao mesmo tempo, em duas versões". Todos sem magia e fonte de recurso (ovo, carne, lã, leite, couro). Item novo entra em `ItemConfig`. Escolha nossa das espécies, a aprovar pela prancha 2:
- **Só animal normal:** galinha, porco, ovelha, vaca, cabra, pato, coelho e veado. Nunca inimigos; apanhando, fogem.
- **Nas duas versões (normal e do Fluxo):** javali, urso, jacaré e caranguejo. A normal reaproveita o desenho da prancha 1 (javali sem espinho). Não nasce hostil: avisa e só ataca se chegam perto demais ou se apanha. As duas têm de se distinguir em 1x.
- Os outros 11 monstros só existem na versão do Fluxo.

**Antes do código da fauna:** decidir o que tirar recurso ou matar grava em `WorldMemory` e `PlayerLog` e como a vila reage (animal de fazenda tem dono). O mundo não anda com o jogo fechado: a reposição é por tempo jogado.

## APROVADO em 25/12 (pranchas 2 e 3) e o que animar
"ficou bem bem melhor, aprovado, não esqueça das sombras, especiais, animação de corrida, morte, ataque se tiver, fumaça se for muito pesado e etc."

**Todos, monstro e animal, em 8 direções:** parado com respiração, andar, **correr** (não é o andar acelerado), apanhar, **morte** própria do bicho. **Sombra** no chão que acompanha o corpo: estica na corrida, afasta e clareia no pulo e no voo, abre quando ele cai; nunca some nem fica desenhada na folha.
**Quem ataca** (15 do Fluxo; javali, urso, jacaré e caranguejo comuns): golpe comum com preparo legível antes do acerto. Os do Fluxo têm também um **especial** tirado da magia que carregam. Proposta nossa, a aprovar pelos GIFs:
| Monstro | Especial | Deixa no alvo |
|---|---|---|
| Javali de espinho | investida em linha, espinhos abertos | sangra; se bate em pedra, ele fica tonto |
| Escorpião | ferrão incandescente que desce de cima | queima |
| Sapo do brejo | cospe o fogo-fátuo, que quica no chão | lento |
| Salamandra | deixa rastro de brasa por onde corre | queima quem pisa |
| Urso | patada no chão, cristais nascem em linha | derruba |
| Aranha | fio de luz que puxa | prende |
| Morcego | vira fumaça e reaparece do outro lado | cega por instantes |
| Caranguejo | fecha-se no casco de ruína e a runa estoura | empurra |
| Jacaré | bote com raízes saindo do chão | prende |
| Besouro | solta o vapor da fornalha em leque | queima |
| Verme da areia | some e sai embaixo do alvo | derruba |
| Grifo | bate as asas e caem três raios marcados no chão | atordoa |
| Troll | soco no chão com as runas acesas | derruba em volta |
| Espectro | atravessa o alvo | lento |
| Planta carnívora | a isca pisca, e o bote vai mais longe | prende |

**Só animal:** a vaca, a ovelha, a cabra e o veado pastam; o porco fuça; a galinha e o pato ciscam; o coelho senta. Fogem correndo; não atacam (cabra dá uma cabeçada se encurralada).
**Peso:** urso, troll, vaca, jacaré, javali correndo, besouro e caranguejo do Fluxo levantam poeira no passo pesado, na freada, no golpe no chão e na queda. Usa os efeitos que já existem (`passo`, `pancada`, `peso` em `efeitos.json`, já na `main`); fumaça como nuvem, some encolhendo.
**Ordem:** lote 1 = javali e urso (as duas versões), escorpião, sapo, salamandra. Depois os 8 animais. Depois lotes 2 e 3.

**Caçar e os feranos (decidido pelo usuário em 25/12):** caçar animal só incomoda os feranos **no território deles**: o Forte Rubro (`sangue`) e as terras em volta. Fora dali, ninguém se importa. Vale só para animal normal; criatura do Fluxo pode matar em qualquer lugar.
- Proposta de tamanho: raio em volta da vila, como dado (não no código), que chegue até as primeiras matas de caça.
- Grava: `PlayerLog` = caçou, que animal e onde; `WorldMemory` = caça em terra ferana, com quem viu. Sem testemunha, ninguém sabe.
- Reação: o ferano que viu avisa na primeira vez, de passagem e sem explicar regra; se repetir, a confiança dos feranos cai aos poucos. Não vira briga por um coelho. Jogador ferano ou aceito por eles pode caçar.

## O que fazer, em etapas
1. **Prancha das 15 novas**: parada, de lado e de frente, ao lado do humano e do ogro para a escala, com a lista acima. **PARE para o usuário aprovar, trocar ou cortar.**
2. **Dado antes de monstro**: a tabela de biomas sai do `EnemySpawner.gd` para JSON, com peso, hora do dia, tamanho do grupo e subespécies; os comportamentos novos (investida, bando, bote, distância, enterrado, voo, imóvel) viram peças do `Enemy.gd` escolhidas por dado, sem `if` por espécie. Os 5 atuais continuam iguais.
3. **Lote 1**, os biomas vazios: javali, escorpião, sapo, salamandra, urso. **Lote 2:** aranha, morcego, caranguejo, jacaré, besouro. **Lote 3:** verme, grifo, troll, espectro, planta. Cada lote: folha e GIF, **PARE para o OK**, depois o jogo.
4. Cada espécie: parado (com respiração), andar, ataque com aviso legível antes do golpe, dano, morte, em 8 direções; grandes com 8 a 10 quadros; dano no quadro do acerto; sombra; som só do que já existe no projeto.
5. O resto do jogo sabe dela: o que grava em `PlayerLog`/`WorldMemory`, NPC que comenta e foge, guarda que ataca, o que deixa ao morrer, menu de debug.
6. Usa os efeitos de impacto do agente `efeitos`, sem fazer outros. Veneno, lento, atordoado e afins são os de `TAREFA_ESPECIAIS.md`.

## Conferir
Teste por espécie: nasce só no bioma dela, nunca em vila nem à vista, persegue, acerta, morre, deixa o item; nenhum bioma com menos de 3 espécies no fim. Tempo de quadro com o máximo de vivos. Smoke sem FAIL.

## Ligar o lote 2 no jogo (`codigo`), na cópia `personagens`
Folhas e gerador já estão lá, sem commit. Copiar o caminho do lote 1 (`docs/systems/CRIATURAS.md`); nada de `if` por espécie.
- Quadro do acerto: golpe comum 4 em todos. Especial: morcego `special_fim` 5, caranguejo 7, jacaré 6 (raízes saem no 4), besouro 6; aranha, na folha dela.
- Especial do morcego em três partes: `special`, `special_vai` (230 px/s), `special_fim` (já virado para o outro lado).
- Pôr `fumo_some` e `fumo_chamine` (em `PARTICULAS`, `monstros_fx.py`) em `data/world/efeitos.json`. EVENTOS aceitam um 4º valor, a altura. `runa_estoura`, `raizes` e `bafo` (3 `esp_vapor` em leque + `brasa_sai`) só existem na cena da prévia: fazer no jogo com os mesmos desenhos.
- A célula da folha de efeitos passou de 64x64 (âncora 32,44) para 96x80 (âncora 48,54): conferir quem lê `images/sprites/fx/bichos.json`, inclusive o lote 1. Célula e âncora dos bichos saem do JSON da folha.
- Caranguejo anda de lado: para esquerda e direita aparece de frente; para cima e baixo, de perfil; vira pela diagonal ao sair e ao parar.
- O fio da aranha esticado é desenhado em código (`fio()` de `monstros_fx.py`).
- Efeito no alvo, bioma e temperamento: tabelas acima. Jacaré e caranguejo comuns são animais (avisam, só brigam se chegar perto demais ou se apanham).
- O que cada um solta já está em `data/world/drops.json` (cópia `povos`), marcado `falta`: tirar a marca.
- `anim_check.py` está quebrado (procura `ATTACK_TIME` em `Enemy.gd`, não lê camada recortada): consertar junto.
- Testes como no lote 1, vídeo do jogo real, e PARE para o OK.

## Lote 2 na `main` em 25/12: o que sobrou
- `cego` não faz nada no jogador além das partículas (o morcego usa); `sem_rumo` idem. Tarefa curta de `codigo`.
- Aranha e morcego não soltam nada até os ícones dos drops existirem.
- Não feitos: caranguejo fraco por trás, couraça do besouro que quebra.
- O mapa não separa rio, lago e mar (jacaré e caranguejo nascem na beira de qualquer água). Interessa a `TAREFA_ANIMAIS.md`.
- Não conferido: especiais novos contra NPC, som de ouvido.
