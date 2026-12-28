# Ficha: Areal, "Água para quem chega" (ação: SEGUIR o rastro no leito seco)
Dalva (`areal_lider`) já tem no dado "sabe onde fica a cisterna antiga que ninguém mais encontra". Recusar água é recusar a casa.

## Anotações (2)
| # | id | Nasce | Texto |
|---|---|---|---|
| 1 | `cisterna_seca` | voltar à cisterna que estava cheia, ou ouvir `areal_cisterna_seca` | "A cisterna amanheceu seca, sem rachadura. O guarda desceu e disse que o fundo está morno e liso. Água não some para baixo sem deixar caminho." |
| 2 | `varrer_areia` | ver a vassoura marcada no leito (lugar) ou ouvir "meu avô varre areia" | "Um velho varre o leito seco de manhã, onde nem rio tem. Não é para a vila. Para quem varre?" |
Ordem livre. Quem vê o rastro primeiro não recebe a 1 (`depois_nao`).

## Quem sabe
- Velhos cauri: Khet (74), Pluma (64), Sahara (64, estalajadeira). Dalva sabe tudo, e só conta a quem aceitou a água dela. Não sabe: mercadora Rim, guardas jovens, lavrador Raku (17).
- Por acaso: um brennan lembra que um cauri lhe deu água longe de qualquer poço.

## Começa no lugar
Seguir as marcas de vassoura no leito até onde a areia não foi varrida: a cisterna antiga. Fazer, não ouvir.

## Fio do Fluxo (1 linha)
O fundo da cisterna é morno e liso como se a água tivesse corrido para baixo e para dentro da pedra; por que secou fica sem resposta (a sinopse já pede isso).

## Pula tudo
Anda o leito seco sem falar com ninguém, acha a cisterna antiga e a pouca água.

## Falta (conferido)
- Existem: Dalva, Khet, Pluma, Sahara, `areal_cisterna_seca` e `areal_areia_move`, descoberta `cisterna_areal` (Fluxo, outra coisa).
- NÃO existe: cisterna antiga no mapa, marcas de vassoura/rastro no chão, o ponto no leito. Areal tem pontos em `lugares.json` só para rua e feira. Arte: marca de vassoura, boca da cisterna antiga. Código: ponto de mapa `at`+`off` no deserto e rastro como sprite.
- Fato novo (proposta): os velhos mantêm o leito limpo até a cisterna e guardam a pouca água para quem ficar no caminho.

## Descobertas do lote que servem
`escorpiao_vidro` (a sinopse cita o bicho): só boa resposta, não vira anotação da missão.

## Revisão (28/12)
Ficha aceita.
