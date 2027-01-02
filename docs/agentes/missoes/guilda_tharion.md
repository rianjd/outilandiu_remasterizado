# A guilda de aventureiros de Tharion (PROPOSTA, esperando o usuário)

**APROVADA pelo usuário em 01/01/2027.** Cuidado a testar primeiro: as marcas no chão, o fio escuro e a luz azul têm de bastar sozinhos para achar a mina, mesmo se o jogador matar o sapo antes de ele fugir.

Tarefa: `TAREFA_GUILDA.md`. Nada foi para os dados do jogo.

## 1. A guilda
Fica no quartel vazio da rua do mercado (`tharion_b14`, sem morador), com placa na porta, balcão e um quadro de nomes.
Quem cuida é o **Brak** (`villager_0068_brak`, marechal, 63): calmo, honesto, assina como fiador de cada licença.
A guarda cuida do muro para dentro, e os sócios antigos envelheceram ou largaram. Quem chega de fora ainda chega com arma.
Se um licenciado fizer besteira na cidade, é o nome dele que cai. Por isso testa antes de entregar.

Frequentadores:
- **Hilda do Carvalho** (mercadora de roupas): quer levar pano para fora pela beira do lago e precisa do caminho limpo. Esconde que já pagou o pano fiado.
- **Pavel da Ferrugem**: tem licença e nunca mais saiu; culpa o joelho. Voltou correndo da beira e largou a placa lá. Não quer que a Vera, guarda e mulher dele, saiba.
- **Ada do Sal** (18): quer a licença, Brak não dá. Pergunta tudo a quem volta de fora.

## 2. A tarefa da licença ("Nome no quadro", favor)
Só aparece com `comeco_feito`; antes, Brak conversa ("Quadro é pra quem já resolveu a vida que trouxe.") e não oferece.
Caranguejos grandes (`caranguejo`, 5) e sapos (`sapo`, 2) tomaram o córrego que cai no lago: cortam rede e correm com quem vai buscar água.
Criados pela missão perto do ponto `corrego` da mina, em nível de começo. Com a licença pendente, o portão devolve as armas como sempre.
Para achar olhando: presa numa rede rasgada, uma placa de licença roída, com o nome do Pavel.
Decisão: devolver a Pavel calado (ele segue no balcão, deve uma, e um dia diz só "fim de tarde eu já tô em casa") ou pôr no balcão (Brak risca o nome sem falar nada; Pavel some uns dias; Ada ganha a vaga mais tarde).
Entrega: Brak bate o nome do jogador numa plaquinha, escreve no quadro e assina embaixo. Marca `licenca_aventureiro`.

## 3. A mina, por acaso
Os bichos ficam no córrego (`corrego` [3928,-331]), a uns 430 px da porta (`mina` [4330,-540]); o gatilho `lago_achado` [4330,-500], raio 200, fica como está.
- De dia: fio escuro na água clara, fiapo de saco nas pedras (já há `corrego_lago`, fato `lago_fiapo`) e marca de roda na lama subindo o morro.
- De noite: luz azul lá em cima; um carrinho sem lanterna para, e quem puxa conta os sacos (fato `lago_carrinho`).
- O último sapo, ferido, foge morro acima. Quem vai atrás entra no raio; quem não vai, não é cobrado.
Brak, Hilda, Pavel e Ada não dizem mina, morro nem luz. Os comentários da cidade sobre a água ficam só como clima.
Quem achou a mina antes pega a licença normalmente (os bichos são outros, marcados à parte). Mina já terminada: sem luz e sem carrinho.

## 4. O que muda depois
- Guardas: não param mais quem tem a placa; olham a placa, depois a cara, e abrem passagem. Vera pergunta se o jogador viu o Pavel por lá (só se a placa foi devolvida calado).
- Hilda volta a sair e comenta o caminho. Ada pergunta o que havia além do muro. Pavel muda conforme a decisão.
- Não gosta: **Cora** (`villager_0043_cora`, 61): recolhe a roupa e fecha a porta quando passa ferro. Não quer conversa enquanto a arma estiver na mão. Elion, guarda, deixa passar e diz que por ela não deixava.
- Vontade de continuar: o quadro ganha um segundo papel, ainda em branco na parte do pagamento, e Brak diz "Volta quando eu souber quanto vale." (os trabalhos de caça e material vêm depois).

## 5. Amostras
- Brak: "Arma no portão é regra. Nome no meu quadro é outra regra."
- Pavel, ao receber a placa: "Achei que o bicho tinha comido. Bom... a Vera não precisa comer isso também."
- Cora: "Papel na parede não cega faca."

## Para conferir quando virar código
- Se `tharion_b14` (uso `barracks`) serve para entrar e pôr balcão.
- Se de onde os bichos ficam a luz aparece na tela; se não, puxar os bichos para mais perto, fora do raio 200.
- Se luz e carrinho existem como imagem antes de a missão da mina começar.
- Fato novo proposto: Brak é fiador das licenças; o quartel vazio virou a guilda.
