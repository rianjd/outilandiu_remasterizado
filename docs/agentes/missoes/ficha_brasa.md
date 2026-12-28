# Ficha: Mina de Brasa (`sombras_mina`), missão dúvida modelo

Muda só o começo, até o jogador entrar na missão. Ficam como estão: nós `ouvir_brida` a `decidir_mina`, os quatro finais (`mina_selada`, `mina_provada`, `mina_vendida`, `mina_abandonada`), a pedra `monolito_fluxo`, os saves em andamento.

## Anotações (registro `curiosidade`, voz do jogador, sem "vá")
| # | id | Nasce | Texto |
|---|---|---|---|
| 1 | `luz_morro` | ver a luz do morro à noite (`ver` no ponto da mina, hora 20h a 4h) ou ouvir `luz_mina_velha` | "Uma luz azul no morro, ao norte de Brasa, só de noite. Não pisca como lanterna. Dizem que ninguém sobe lá faz anos. Então quem acende?" |
| 2 | `rio_escuro` | ouvir `rio_brasa_estranho` (pescador) | "Vem lodo na rede e peixe não vem. A água de Brasa anda escura, com cheiro de ferro. Rio não escurece sozinho. O que desce por ele?" |
| 3 | `roda_na_lama` | ouvir `marcas_carroca` (Tomé, fora da missão: assunto novo) | "Marca nova de roda pesada na lama junto ao rio, onde não passa estrada. Carroça carregada de quê, e para onde?" |

Ordem livre. `depois_nao`: 1 não aparece se já tem 2 ou 3; 2 não aparece se já tem 3. Ao começar a missão, as anotações viram parte dela no diário (a dúvida vira nó).

## Quem sabe
- Luz: Tomé viu, Brida ouviu e não acredita (assunto `luz_mina_velha`, já existe). Não sabe: Osvaldo desconversa ("viajante com lanterna"), leigos "fecham a janela mais cedo".
- Rio: o pescador (`rio_brasa_estranho`, já existe). Não sabe: "rio é rio"; velhos puxam o poço velho (`poço_velho_curativo`, já existe) como outra água.
- Roda: Tomé (assunto novo, sem iniciar missão), Brida anota. Não sabe: mercador e Osvaldo desviam.
- Por acaso: `retoma` de quem não é de Brasa (um mercador de passagem fala de "carroça pesada que sumia de noite").

## O que começa a missão no lugar
Chegar à entrada da mina (trigger `reach` de 200 px, que já existe): `mina_encontrada` ("porta de pedra emperrada, pegadas e marcas de roda novas"). Daí a Brida, no tópico `q_mina_encontrada`, liga o resto.

## Fio do Fluxo (ninguém explica)
A luz azul sem lanterna e os bichos que não chegam perto da mina. A missão resolve o contrabando de Osvaldo; a luz fica sem resposta. Dúvida que sobra no diário: "Se era só carga, por que os bichos não chegam perto, e por que a luz não é de lanterna?"

## Quem pula tudo
Sobe o morro direto: `mina_encontrada` abre, a Brida puxa "essa lama na sua bota não é da vila", as anotações 1 a 3 não aparecem depois.

## O que muda nos dados (quando a ficha for aprovada)
1. `q_mina_chamada` (Brida): tira o `quest start`; a conversa só ensina `luz_mina_velha`. Hoje a missão começa em diálogo.
2. `mina_encontrada` não tem `next`: se Brida estiver morta, trava. Dar saída pelo jogador: examinar a porta e as marcas (interação) leva a `investigar_mina`; `q_mina_encontrada` continua como atalho.
3. Novo assunto Brasa para `roda_na_lama` (Tomé, sem iniciar missão); `luz_mina_velha` ganha `base: intriga luz_morro`.
4. `summary` da missão passa a texto de dúvida ("Uma luz azul..." sem afirmar fato).
5. Três entradas `curiosidade` em `descobertas.json`.

## Pede ao código (conferir)
- `ver` com `raio` grande e hora, no ponto `mina_velha`: o ponto precisa estar na tela de longe; senão a anotação 1 nasce só por ouvir.
- `depois_nao` hoje só aceita ids de curiosidade; falta aceitar "missão iniciada" (não anotar o que ficou para trás depois que a missão começa).
- Teste: caminho inteiro, pulando tudo, Brida morta (a missão não pode travar em `mina_encontrada`), e save em andamento em `investigar_mina`.

## Revisão (28/12)
Ficha aceita.
