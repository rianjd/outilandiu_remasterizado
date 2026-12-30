# Missões: tipos, fila das 12 e a missão da Amanda (29/12)
Vale sobre as tarefas antigas de missão. **Nada desta fila espera aprovação do usuário:** texto, dados, código e a arte da própria missão entram no jogo assim que passam nas checagens. Com as 12 no jogo, ele faz a análise.

> **Pausa (usuário, 29/12, depois de jogar as 3):** as 12 iniciais pararam. Só a mina prende ("bem melhor construída: tem totem do Éter, apresenta inimigos e mecânicas"). A cova e o Forte Rubro são boas **secundárias**: continuam `descoberta`, saíram da lista de iniciais e estão **desligadas** em `_ativas.json`. Areal está guardada, sem ligar (cópia `combate`, branch `areal_jogo`). Quem interage com objeto fica parado; gesto de plantar só para plantar. A nova abertura (mina perto da capital, favores) está sendo decidida com ele.

## Os quatro tipos (palavras dele)
| Tipo | O que é | Exemplo dele |
|---|---|---|
| favor | buscar algo para alguém | buscar couro |
| checklist | cumprir uma conta | matar 2 monstros ao redor da vila |
| capítulo | a história grande | ainda não existe |
| descoberta | nasce do que o jogador acha | a do sapo e as 12 iniciais |

Toda missão diz o seu tipo num campo só (`tipo`), e o diário separa por ele. Favor e checklist são curtos, saem da vida do morador que pede (quem é, por que precisa, o que muda para ele) e nunca são cópia trocando o nome da vila.

## Excluir (feito em 29/12, ver `resumos/limpa_missoes.md`)
"exclua todas as missões anteriores, deixe só as novas." **Ficam:** `sombras_mina`, `pedra_em_branco_nova`, `agua_acesa` (o sapo, que ele citou como exemplo). **Saem:** `carga_porto`, `main_fenda_fluxo`, `missoes_vilas` (as 20), `pedra_em_branco` (antiga), `pocao_curandeiro`, `ponte_raiz`, `rio_brasa`, `visita_come_primeiro` (a nova de Forte Rubro entra no lugar). O git guarda tudo. `ideia1.md` é rascunho de texto: não mexer.
Junto saem as falas, assuntos, fatos e testes que só existem por causa delas. Teste que cobria o motor de missões não se perde: passa a usar uma missão nova ou uma pequena, só de teste, dentro de `tests/`. Save com missão excluída em andamento abre e ela some sem erro.

## As 12 iniciais (todas de descoberta)
| # | Cidade | Estado |
|---|---|---|
| 1 | Brasa, Sombras na mina | **no jogo com a profundidade (29/12)** |
| 2 | Ravendell, Pedra em branco | **no jogo com a profundidade (29/12)**; mesa da xícara, riscos e vela desenhados |
| 3 | Forte Rubro, Visita come primeiro | **no jogo com a profundidade (29/12)**; falta ver na tela |
| 4 | Areal, Água para quem chega | escrevendo os dados (cópia `combate`, branch `areal`) |
| 5 | Brisa, Pegadas curtas | sinopse e ficha |
| 6 | Velmora, Ensaio geral | sinopse |
| 7 | Limoeiro, O rótulo | sinopse |
| 8 | Nerath, Dois verões | sinopse |
| 9 | Pedrafria, Onze | sinopse; combinar com a da Amanda (mesmo povo) |
| 10 | Porto do Sal, O lugar vago | sinopse |
| 11 | Maré, Os remos | sinopse |
| 12 | Vale da Lua, Batida no portão | sinopse |

Sinopses: `docs/agentes/missoes/sinopses.md`. Formato dos dados: `docs/agentes/resumos/missoes.md`. Modelo: `sombras_mina.json` e `pedra_em_branco_nova.json`.

### Só está pronta quando tem
1. **Tamanho da mina ou maior:** vários caminhos, lugar próprio, gente com motivo e segredo, perigo, escolha que muda a cidade.
2. **Diálogos:** conversa em passos, com escolha de tom que muda a resposta; a primeira pergunta se explica sozinha; ninguém fala do que não teria como saber.
3. **Descobertas:** 4 a 6 que não são obrigatórias; cada uma abre pergunta nova; pelo menos duas se ligam no diário.
4. **Reação:** durante, no dia seguinte, dias depois e quando vira costume, por escolha; moradores discordando entre si; alguém que muda de vida; a história chega torta em outra cidade.
5. **Fio do Éter**, diferente em cada cidade, que ninguém explica e que não resolve a missão. Feitiço só com grimório.
6. **Direção leve:** dica no diário e lugar no mapa em cada etapa, sem ordem nem lista de tarefas.
7. **Não trava** com NPC morto, espécie do jogador, ordem trocada, hora do dia, save no meio ou reencarnação.
8. **Chamada** (pedido do usuário jogando, 29/12): quem nasce na cidade ouve alguém comentar o caso até a 2ª conversa, sem aviso nem ordem; fica no diário e no mapa. Missão que só começa se o jogador tropeçar no lugar não serve. E nenhuma fala conta o que ainda não aconteceu.
9. Teste próprio: cada final do começo ao fim, um caminho pulando etapas e um com o NPC principal morto. `check_dados` e `check_dialogos` em 0.

Um agente por peça: `historia` escreve e entrega dados; `arte` só o que não existe no pack; `codigo` liga e testa. Uma cidade por vez.

## A missão da Amanda (descoberta especial, ~60 minutos)
Roteiro do usuário. Ele deu o rumo e pediu para desenvolver as lacunas; o que está aqui não se troca.
1. **A casa.** Uma maga mora sozinha no meio de um campo, longe de tudo. Referência da casa: `~/.cache/outilandiu-agentes/previas/amanda/casa_ref.png` (torre torta de madeira azul gasta, janelas e porta vermelhas, telhado de telha escura, chaminé alta, andar de cima apoiado em escoras, canteiro de flores vermelhas, galpão ao lado). É inspiração: compor com peças do pack, no estilo do jogo, sem copiar.
2. **Primeira visita:** Amanda não está. O jogador anda em volta e acha uma marca de queimado redonda no chão, do tamanho de um dragão. Não sabe o que é e anota nas descobertas. Pega também escamas do chão, sem saber o que são.
3. **As escamas vão na mochila**, e ele pode perguntar a qualquer um. Só sabem responder: curandeiros, magos, dracos, fadas, aurinos e gente de nível alto. Os outros erram, cada um do seu jeito.
4. **É escama de dragão.** Aí a missão aparece no diário: voltar à casa isolada.
5. **Amanda está perto da marca, chorando.** As respostas dela dependem de perguntas e respostas educadas. Se não bastar, ela se fecha, a missão fica **em espera** (aparece assim no diário e nas dicas) e ele tenta de novo outra hora.
6. Ele descobre que **o dragão foi roubado pelos Glacianis** e se oferece para se infiltrar e achar onde o puseram.
7. **Entre os Glacianis:** muito sobre eles, o ódio aos dragões, as guerras. Ganhar confiança, investigar, lutar. O jogador pode **concordar com eles** ou **salvar o dragão**.
8. **Final épico** soltando o dragão. No canto da sala, escondido, **um ovo**: dá para pegar, e some depois da missão se ficar lá.
9. O dragão volta para Amanda. Ela recompensa com **muitos itens fortes** e deixa o jogador **ficar com o ovo** (futura mecânica de bicho de estimação: o ovo só fica guardado, sem promessa na tela).

**História aprovada pelo usuário em 29/12** (`missoes/ficha_amanda.md`, cópia `colisoes`, branch `amanda`). O dragão é menina e se chama **Margot**: sempre "ela". É **preta**, de olho verde, desenho chapado; **desenho aprovado em 29/12 (prova 8)**; dormindo, acordando e sentada animadas e aprovadas (`margot_anima2`); triste, acorrentada, soprando, decolando e voando animadas e aprovadas (`margot_anima3`), já com as correções; o fogo dela é o do sopro do draco (`esp_sopro`), maior e para cima (o da codixel foi reprovado; o aprovado é o meio termo, `estica` 0,5, commit db1d9f67).

Cuidados: o motivo dos Glacianis tem de ser bom o bastante para dar vontade de concordar; combinar com o que já existe deles (os doze presentes, os doze dias de neve, os que não levantaram) e com `docs/lore/RELACOES_ENTRE_POVOS.md`. Dragão verdadeiro não é draco. Quem joga de glaciani, draco ou mago é tratado de outro jeito. Vale a lista "só está pronta quando tem".

## Área segura das missões (pedido dele, 29/12)
Criatura não nasce nem entra, nem perseguindo, no lugar de missão onde há NPC essencial; na vila também não. Quem persegue para na beira e volta. Fora da regra: o que a própria missão põe ali (goblins da mina, emboscada, defesa) e bicho de fazenda. Vale para toda missão nova sem lista à mão.

## Dica nunca some (defeito que ele achou jogando, 29/12)
Quem lia a carta e falava com o homem da fogueira antes da curandeira ficava sem dica e sem mapa. Regra: enquanto falta alguém para ouvir, a dica e a mancha levam até lá, em qualquer ordem; e a última dica de cada etapa vale sempre, com lugar no mapa. `check_dialogos.py` acusa a etapa sem ela.

## NPC de missão focado e espera curta (pedido dele, 29/12)
Jogando a cova inteira: "os npcs de missão, enquanto a missão tá ativa, não devem liberar assuntos muito aleatórios, no máximo se apresentar e tal". Ator de missão em andamento só oferece a missão, a apresentação e o serviço dele; acabou, volta tudo.
"Os parentes de Ivo demoram muito para aparecer": espera em que o jogador não tem o que fazer fica perto de 16 h de jogo (5 minutos reais), nunca mais de um dia (8 minutos). Prazo que o jogador tem para agir pode ser longo.

## Cara da Margot (29/12)
Chapada, no estilo das criaturas do jogo, asas enormes, imponente. Só preto e cinza, chifres mais claros, **olho verde**. Nada de laranja, vermelho nem dourado. O humor aparece no olho e na fumaça.
