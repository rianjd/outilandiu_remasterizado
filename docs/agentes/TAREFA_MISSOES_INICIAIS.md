# MISSÕES: uma inicial em cada nascimento, e ligar as que estão desligadas
**Quem faz (25/12):** `historia`: sinopses, textos e dados das missões. `codigo`: testes do começo ao fim e o que a missão pedir de novo no jogo. Coordenador: lê as sinopses antes de mostrar e joga cada missão em teste.
Depende de `TAREFA_REENCARNACAO.md` (é a vida nova que cai nessas missões). Leia antes: `REGRAS.md`, `docs/GUIA_MISSOES.md` (o modelo é a mina de Brasa) e, em `docs/lore/`, só os trechos da cidade e do povo. Exceção às regras: pode editar `data/quests`, `data/dialogue` e `data/npcs`.

## Como está (conferido em 24/12)
- `data/quests/_ativas.json` liga só `sombras_mina`.
- Escritas e desligadas: `carga_porto`, `pocao_curandeiro`, `ponte_raiz`, `rio_brasa`, `main_fenda_fluxo` (24 nós) e 20 em `missoes_vilas.json`, estas quase cópias umas das outras ("Fogueiras perto de X" em 10 vilas, "Depósito vazio", "Uma carta para X", "Portas fechadas").
- Dos 12 nascimentos do ???, só Brasa tem missão inicial. Faltam 11: Nerath, Velmora, Maré, Porto do Sal, Areal, Brisa, Limoeiro, Ravendell, Pedrafria, Forte Rubro e Vale da Lua.

## O que o usuário decidiu
- Missão implícita: o NPC comenta de passagem, o diário não dá tarefa, o opcional fica escondido.
- Lugares escolhidos: ruínas do costão em Maré, cisterna no Areal, fogueira no Vale da Lua. Têm de entrar no mapa, perto da vila.
- Ninguém entende nem explica o Fluxo.

**Todas são MISSÕES DÚVIDA** (usuário, 25/12): formato, fichas e ordem em `TAREFA_MISSOES_DUVIDA.md`. A mina de Brasa é ajustada primeiro e vira o modelo.

## APROVADO em 25/12: as 11 sinopses e o primeiro lote
Sinopses em `docs/agentes/missoes/sinopses.md`. Primeiro lote: **Ravendell, Areal, Brisa e Forte Rubro**.
"missões aprovadas, começam simples e evoluem para algo do fluxo em algum momento, mesmo que secundário":
- Cada missão começa pequena e humana e, em algum ponto, encosta no Fluxo: um sinal, uma marca, um bicho, um efeito que ninguém explica. Pode ser só um fio ao lado da história, nunca o que resolve o problema dela. O fio tem de ser diferente em cada cidade e deixar uma dúvida anotada.
- Antes de escrever os dados do lote, uma linha por cidade dizendo qual é o fio do Fluxo e onde aparece. O coordenador revisa.
- Missão normalmente **não começa em diálogo**: começa no lugar, pelo que se vê ou se faz. A mecânica é a de `TAREFA_DESCOBERTAS.md`, que vem antes do lote.

## Descoberta que leva à missão (usuário, 25/12)
"Descobriu algo, e a partir da descoberta o player pode perguntar sobre aquilo às vezes, se fizer sentido com a espécie ou o contexto, cidade ou missão, ou aparecer aleatoriamente, e a partir daí pode levar o player pra missões."
- **Já existe** (conferido em 25/12): `assuntos.json` tem 60 assuntos em 20 cidades; o que o jogador aprende (`GameData.knows`) vira pergunta (`DialogueFlow._perguntas`), filtrada por ofício e contexto, e o NPC também solta o assunto. O Fluxo tem trilha própria (`descobertas.json`, `fluxo.json`).
- **Falta 1:** levar a missões. Só 5 missões têm ligação com um assunto, e só `sombras_mina` está ligada. Toda missão, inicial ou não, passa a ter um assunto que a abre: ouvir, ver ou perguntar é uma das entradas, nunca a única.
- **Falta 2:** o povo pesar. Nenhum dos 60 assuntos olha a espécie do NPC nem a do jogador: há pergunta que só um povo sabe responder, ou só aceita ouvir de certos povos.
- **Falta 3:** o acaso. De vez em quando, a pessoa certa puxa um assunto que o jogador já descobriu em outro lugar, e isso aponta para uma missão que ele ainda não viu. Sem aviso e sem virar tarefa no diário.
- Usar as peças que existem; sistema novo não.

## Um agente por cidade (usuário, 28/12)
Cada missão é um agente `historia` novo, que lê só: `REGRAS.md`, `resumos/missoes.md`, `missoes/ficha_<cidade>.md` e a sinopse daquela cidade em `missoes/sinopses.md`. Não relê este arquivo inteiro, nem o plano, nem as outras fichas. Depois, um `codigo` recebe a ficha e a lista do que falta programar. Ordem: mina de Brasa, Ravendell, Forte Rubro, Areal, Brisa.

## O que fazer
1. **Sinopses primeiro:** as 11, com três linhas cada (o que está errado na cidade, a virada, os finais), cada uma nascida da história daquele povo e com uma ação principal diferente das outras. Diga também o que aproveitar das desligadas e o que descartar. **PARE para o usuário escolher.**
2. Depois do OK, em lotes de 3 ou 4 cidades, uns 15 minutos de jogo cada, com pelo menos dois finais que mudem algo na cidade e que ela lembre.
3. Ligar as desligadas uma a uma, cada uma só depois de jogada do começo ao fim em teste.
4. Nenhuma missão pode travar por NPC morto, relação ruim, espécie do jogador ou reencarnação no meio.
5. Monstro da missão sai do que existe no jogo; se pedir um da lista de `TAREFA_MONSTROS_20.md`, só depois de ele entrar.

## Conferir
`tools/check_dados.py` e `tools/check_dialogos.py` sem erro; um teste por missão que percorre cada final; Smoke sem FAIL.
