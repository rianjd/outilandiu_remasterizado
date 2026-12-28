# Ficha: Ravendell, "Pedra em branco" (ação: DAR NOME a um morto)
Fiel à sinopse aprovada. Cinzento não enterra sob pedra em branco; Murk, estalajadeiro e ex-ladrão (`_secret` já no dado), sabe que o morto fugia.

## Anotações (2)
| # | id | Nasce | Texto |
|---|---|---|---|
| 1 | `cova_aberta` | ver a cova aberta (lugar) | "Uma cova aberta e a pedra sem nome. Cavaram para alguém que ninguém sabe dizer quem era." |
| 2 | `xicara_morna` | ouvir `ravendell_visita` e o que se faz com a xícara | "Servem chá a uma cadeira vazia e deixam a xícara até de manhã. Perguntei. Disseram que amanhece morna e vazia. Ninguém bebeu." |
Ordem livre. Se já viu a cova, a 2 ainda pode nascer; se já entrou na missão, nenhuma nasce depois.

## Quem sabe
- Coveiro Gris (`ravendell_villager_03_gris`): quem é o morto e o que fizeram. Murk (`ravendell_innkeeper_05_murk`): sabe, não diz cedo. Ashel (curandeira): viu o corpo. Velia (líder): a regra da pedra.
- Não sabe: guardas, mercador, lavradores falam do costume, não do morto. Por acaso: um brennan (de qualquer cidade) pergunta por um passageiro que desceu da carroça e sumiu.

## Começa no lugar
Examinar os pertences do morto e a pedra em branco, na cova (interação). Quem não ouviu ninguém começa igual.

## Fio do Fluxo (1 linha)
A xícara posta ao morto amanhece morna e vazia, sem ninguém ter bebido. Dúvida anotada; a missão não a resolve.

## Pula tudo
Vai ao cemitério, acha a cova, examina. A anotação 1 aparece ao ver; a 2 não é necessária.

## Falta (conferido nos dados)
- Existem: Murk, Velia, Gris, Ashel, túmulos (`tumulos.json`, pedras e cruzes), `ravendell_visita`.
- NÃO existe: cova aberta (nenhuma ocorrência em dados ou lugares), ponto do cemitério em `lugares.json` (Ravendell não consta), objetos do morto como interação, assunto para o brennan de fora. Arte: cova aberta e pedra em branco. Código: nenhum se o ponto vier em `at`+`off` da cidade.
- Fato novo (proposta): o morto fugia de perseguidores; o nome certo os leva à família.

## Descobertas do lote que servem
`morcego_fumaca` e `esqueleto_andante`: só boa resposta (cemitério, cinzento). A xícara é do assunto `ravendell_visita`, não de bicho.

## Revisão (28/12)
Ficha aceita. Visitante JÁ existe no jogo: `WorldDirector._add_visitor` (forasteiro na vila por `VISIT_DAYS` dias). Estender por dado para a pessoa certa da missão, em vez de criar outro mecanismo.
