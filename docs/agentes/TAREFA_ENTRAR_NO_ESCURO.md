# ÚLTIMO da fila (grupo MUNDO, depois de todo o resto): entrar no escuro
**Quem faz (25/12):** coordenador (Opus): luz, troca de lugar e mapa são delicados. `codigo`: testes. `arte`: peça que faltar.
Pedido do usuário (2026-12-23): "não quero esse fade do PORTÃO, é o fade do player, como se entrasse em um lugar escuro, mesma coisa na mina, ou qualquer lugar sem porta que só tem um buraco". Antes: "user não pode sumir, tem que ir fade quando passar".
- A peça (portão, boca da mina, gruta) NUNCA fica transparente. Quem muda é a pessoa: ao entrar no buraco ela vai escurecendo e apagando aos poucos, pela distância já andada para dentro (não por tempo), como quem entra na sombra; ao sair do outro lado, volta aos poucos. Parar no meio = fica no meio do fade. Nunca some de um quadro para o outro.
- Uma regra global por dado, sem if por lugar: toda abertura escura sem porta é um retângulo com o lado da entrada (o gerador já grava `passagens` em world.json; a mina, cavernas, escadas e ruínas entram na mesma lista). Vale para jogador, NPC, criatura, sombra no chão, capa, arma e luz na mão.
- Onde o buraco leva a outro lugar (mina), a troca de lugar acontece com a pessoa já apagada, e do outro lado ela surge do escuro.
- No portão o corredor tem ~112 px atrás da muralha: decida como a câmera e o nome/balão se comportam enquanto a pessoa está no escuro e mostre no GIF.
- Primeiro liste todos os buracos sem porta do jogo. Prévia (GIF do portão e da mina, de dia e de noite) para o usuário aprovar ANTES de entrar no jogo.
- A versão reprovada (peça transparente, VerAtraves.gd) está em ecfad5d; não reaproveitar o efeito. `tests/Portoes.tscn` já prova colisão das aberturas.
- Junto, se der: portas pintadas 14 e 15 barram a ~65 px do muro (achar o que é); portão oeste sem estrada de terra do lado de fora.
