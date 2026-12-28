# Ficha: Forte Rubro (`sangue`), "Visita come primeiro" (ação: POR À MESA)
Torak é o chefe do clã, Ashen o estalajadeiro. O costume da roda já existe (`sangue_roda`).

## Anotações (1)
| # | id | Nasce | Texto |
|---|---|---|---|
| 1 | `visita_de_pena` | ouvir "tem um de pena na roda, já repetiu" | "Um velho de penas comeu primeiro, repetiu, e ninguém lhe perguntou nada. Aqui a visita come antes de explicar. Mas o que ele veio explicar?" |
Uma só: a missão é curta e começa no lugar, pelo prato.

## Quem sabe
- Guardas (Rasga, Dente) e Ashen: quem ele é pelo traje. Torak sabe e não diz à mesa. Não sabe: crianças e lavradores. Por acaso: um vultari (de outra cidade) comenta que um mais velho saiu a pé rumo às planícies.

## Começa no lugar
O velho vultari está na roda; o jogador, o mais novo, leva o prato. Começa ao servir (interação), não ao falar.

## Fio do Fluxo (1 linha)
A lança do morto, guardada com honra, tem um corte no cabo que fecha sozinho: a madeira cresce de volta. Dúvida anotada, sem resolver.

## Pula tudo
Chega à roda na hora da refeição e serve. A anotação não é necessária.

## Falta (conferido)
- Existem: Torak, Ashen, Rasga, Dente, `sangue_roda`, `race_vultari.json`.
- NÃO existe: nenhum vultari em Forte Rubro (os 4 vultari moram em Brasa, Limoeiro, Vale da Lua e Porto do Sal); o velho mensageiro é NPC novo e visitante (sem mecanismo de visitante nos dados: pede ao código). Cozinheira ferana: não há papel assim (usa Ashen). A lança guardada: objeto no mapa/arte. A mesa/roda como cena do prato: interação nova.
- Fato novo (proposta): o vultari traz o nome de quem disse onde o acampamento dormia.

## Descobertas do lote que servem
`besouro_fornalha` e `salamandra_brasa`: só boa resposta (terra vermelha, brasa); a salamandra não promete a missão "Salamandra na forja".

## Revisão (28/12)
Ficha aceita. Visitante JÁ existe no jogo: `WorldDirector._add_visitor` (forasteiro na vila por `VISIT_DAYS` dias). Estender por dado para a pessoa certa da missão, em vez de criar outro mecanismo.
