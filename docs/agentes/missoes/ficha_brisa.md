# Ficha: Brisa, "Pegadas curtas" (ação: DESARMAR armadilhas)
Celina (`brisa_lider`) já "deixou uma rota aberta para proteger alguém"; o vigia é Zeph. Os laços são dos vigias; as mudas, dos anões.

## Anotações (3)
| # | id | Nasce | Texto |
|---|---|---|---|
| 1 | `pegadas_curtas` | ver pegadas pequenas na beira da mata (lugar), no outono | "Pegadas curtas na lama da beira da mata, fundas de carga. Alguém pequeno anda por aqui, e não é criança." |
| 2 | `mudas_sem_dono` | ouvir o vigia ("trezentas e doze mudas") | "Mudas novas aparecem todo outono, em fileira. Os vigias contam e anotam. Ninguém da vila plantou nenhuma." |
| 3 | `fogo_serra` | ouvir `brisa_fogo_na_serra` | "Fogo parado na serra, sem lua. De manhã, sem cinza. Onde uma coisa queima e não deixa cinza, o que sobra?" |
Ordem livre. A missão pode começar sem nenhuma.

## Quem sabe
- Zeph (guarda) e lavradores Suri, Cinza, Carro: pegadas e mudas. Celina sabe de quem é a ordem de não subir. Não sabe: mercadoras Tara e Talia, falam do preço da muda.
- Por acaso: um anão de Nerath (qualquer cidade) pergunta, sem motivo, se as mudas pegaram.

## Começa no lugar
Pisar num laço na mata (interação ou perigo) e ver que é feito pelos vigias, com a marca deles. Fazer, não ouvir.

## Fio do Fluxo (1 linha)
As mudas plantadas onde o fogo da serra passou crescem todas tortas para o mesmo lado, contra o vento, como se olhassem para alguma coisa. Dúvida: "Planta torta se deita com o vento. Estas, não. Para onde elas estão se virando?" (Trocado na revisão: "morno" já é o sinal de Ravendell e do Areal.)

## Pula tudo
Anda na mata, acha um laço, desarma, acha os anões. As três anotações não nascem.

## Falta (conferido)
- Existem: Celina, Zeph, lavradores, `brisa_fogo_na_serra`, Pacto da Raiz (lore), verdanos.
- NÃO existe: anões plantando (Brisa não tem anão em `brisa.json`), mudas em fileira, laço como objeto/interação (nem sprite), prazo dos laços (existe `prazo` de missão no guia), trilha de pegadas curtas. Arte: laço, muda, pegada. Código: interação com perigo (laço ferindo o NPC no final 3); NPCs convidados.
- Fato novo (proposta): os anões plantam pelo que queimaram; Celina sabe.

## Descobertas do lote que servem
`javali_espinhos` e `lobo_noite`: só boa resposta (sinopse cita javali e lobo no que se aprende).

## Revisão (28/12)
Ficha aceita. Visitante JÁ existe no jogo: `WorldDirector._add_visitor` (forasteiro na vila por `VISIT_DAYS` dias). Estender por dado para a pessoa certa da missão, em vez de criar outro mecanismo.
