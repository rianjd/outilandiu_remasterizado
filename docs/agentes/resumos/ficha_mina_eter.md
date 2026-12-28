# Mina de Brasa ensina o Éter (historia, 28/12): para aprovar
Dado em `data/quests/sombras_mina.json`. Nenhum id de nó, objetivo ou assunto mudou ou sumiu.

## Ver, sentir, usar
**Ver** (obrigatório, no corredor antes do fundo). Ao texto do corredor entrou:
> Um morcego, de asa molhada, se arrasta até o fio d'água e bebe. A luz sobe pela rachadura e passa por ele. O bicho incha, solta fumaça preta pelo couro e abre os olhos, azuis. Sai voando torto, batendo na parede, como se não soubesse mais o que é.

Pensamento depois: "Ele bebeu, a luz passou, e virou outra coisa. É isso que vai pro rio... a Brida precisa saber."

**Sentir** (monólito, opcional). As falas da pedra não mudaram. Depois delas:
> Entrou pela palma e subiu o braço, quente e depois gelado. Tirei a mão, e um pouco ficou.

Quem pula a pedra ainda vê o morcego e pode perguntar à Brida (**E aquela luz, o que era?**):
> Sei lá. O povo diz energia mágica, minha mãe dizia bruxaria. Bicho que bebe daquilo não volta a ser bicho; gente, eu nunca quis ver.

**Usar** (dois finais).
- Fechar sem alarde, na porta da entrada: "A porta de pedra emperra no meio. Um clarão azul sai da sua mão, e ela desce." / "Empurrei sem força nenhuma sobrando. Alguma coisa subiu do chão, passou pelo braço e saiu pela mão."
- Levar ao Doran: **mudou**. Antes acabava na conversa; agora há um passo, "A laje rachada", no corredor.
  - Doran acrescenta: "E você vai junto: é quem sabe o caminho."
  - Diário: "Doran mandou a guarda fechar a passagem e tirar o Osvaldo dos negócios da vila. As cunhas não pegam na laje rachada, no fim do corredor: a luz empurra de volta. Disseram que quem sabe o caminho sou eu."
  - Ação "Pôr a mão na laje": "A luz puxa de volta. Depois corre pelo seu braço, e a rachadura se fecha." / "Não fiz força. Deixei passar, do jeito que a água passa, e apontei pra fenda."
  - Texto final: "Entreguei o livro-caixa a Doran. Osvaldo foi afastado dos negócios da vila e Lia sumiu antes que alguém a achasse. As cunhas da guarda não seguraram a laje; ela só fechou debaixo da minha mão."
- Depois, com a vidente Sera (**A minha mão fechou a pedra da mina.**): "Foi o lugar. Ali o Éter sobe e passa por quem encosta. Longe da mina a sua mão é só mão. Quem quer levar isso consigo aprende em grimório, ou já nasceu dele, como os magos." Se ela puxa: "Você voltou da mina com cheiro de chuva na mão. Já passou, não foi? Passa mesmo."
- Vender e demorar demais: sem mudança. Prêmios e marcas do mundo: os mesmos.

## O mapa
Entregue no fim da fala, só a quem não tem mapa.
- Brida, ao contar ou confirmar a luz: "Toma o risco que eu fiz do morro. Guarda gosta de papel."
- Brida, se você chega já tendo achado a mina: "E leva isto: risquei o caminho, pra você não subir no chute."
- Tomé, se você o procura antes da missão: "Se for olhar, leva esse papel. Risquei com carvão: a roça aqui, o morro lá em cima."
- Save em andamento, ou quem não recebeu: assunto **Me mostra onde fica a mina?** "Dá aqui. A vila, o rio, o morro... Bonito não ficou, mas serve." (com mapa: "Você já tem mapa. É subir pro norte, o resto é perna.")

Manchas: Tomé, Osvaldo e a mina em "A luz azul"; a mina também em "Quem usa a mina?"; a Brida na hora de decidir.

## Pensamentos (na ordem; vale o primeiro que servir)
**A mina velha**
- "Marca nova numa mina que dizem largada. Posso olhar a porta de perto, ou perguntar pra Brida, da guarda."

**A luz azul**
- sem Osvaldo: "Ela falou do Osvaldo e da loja que fecha cedo. Eu devia passar lá antes de escurecer."
- sem Tomé: "Quem viu a luz foi o Tomé. De dia ele vive na roça."
- já ouviu os dois: "Já ouvi os dois. Falta ver a mina com meus olhos, subindo o morro ao norte."
- objetivo ver a mina: "Ao norte da vila, morro acima. Pra olhar o chão, nem preciso esperar a noite."

**Quem usa a mina?**
- Osvaldo me pegou: "O Osvaldo me viu. Se ele tem o que esconder, vai se apressar."
- leu o bilhete: "O bilhete fala em depois das nove. É a essa hora que eu tenho que estar lá em cima, quieto."
- viu a luz: "A luz eu já vi. Falta ver quem anda perto dela."
- viu a porta: "Corrente presa por dentro. Quem usa a mina vem escondido, então eu volto depois que escurecer."
- Osvaldo desconversou: "O Osvaldo desconversou. Se de noite a casa dele fica vazia, ele está em algum lugar, e eu quero ver onde."
- nenhum dos acima: "As marcas são de ontem. Quem vem aqui não vem de dia."
- objetivo descobrir quem: "Ainda não sei quem é. De noite, lá em cima e sem barulho, eu descubro."

**Os guardiões da passagem**
- porta fechada: "Pra ver lá dentro tenho que passar da porta. A corrente é nova, mas com força ela cede."
- depois: "O que escondem deve estar bem no fundo. Caixa não anda sozinha."
- objetivo das caixas: "Goblin não guarda caixa à toa. Onde eles estiverem em bando, é ali."

**O caminho escondido**: "Se a carga sai por outro lado, é de lá que a luz vem." / objetivo: "Passo a ponte, sigo pro leste e desço com os trilhos."
**A decisão**: "A Brida tem que ouvir isso primeiro. O Doran é quem manda na vila, e a prova está comigo." / objetivo: "Dá pra fechar sem alarde ou contar tudo pro prefeito. Quero ouvir a Brida antes."
**Fechar a passagem**: "Os guardas esperam na entrada da mina. A porta quem desce sou eu."
**A laje rachada**: "A laje fica no fim do corredor, passando a ponte. Os guardas não vão dar conta sozinhos." / objetivo: "As cunhas não seguram. Talvez a minha mão segure."

---
## codigo
- Juntar com a tela de `pensamentos` (até lá o `check_dados` acusa o campo como não lido).
- `selar_portao` e `fechar_laje` NÃO ensinam feitiço (regra dele: magia só com grimório; só nascido do Éter sabe as básicas). Gravar no PlayerLog que canalizou.
- Morcego mudando na frente do jogador, no corredor.
- Teste: final do Doran agora passa por `fechar_doran`; conferir Brida morta antes de decidir.
## arte
- Morcego bebendo, inchando, olhos azuis.
- Clarão azul da mão; porta descendo sozinha; rachadura da laje se fechando.
