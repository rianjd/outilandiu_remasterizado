# TEASER do jogo (usuário, 22/12): rápido e barato
Palavras dele: "um teaser curto do jogo, com pedaços de gameplay em vários biomas, e não só umas filmagens estáticas sem graça: ângulos, zoom, corte com texto. Minha ideia para os primeiros segundos era mostrar o player centralizado andando, o fundo mudando entre os biomas, lugares e cidades (os mais bonitos), e também trocando a espécie e as armas; o resto você inventa. Quero isso rapidinho sem gastar muito."

Vídeo: 30 a 40 s, 1280x720, 60 fps, H.264 + AAC, até ~30 MB. Tudo gravado do jogo de verdade.

## Abertura (~10 s), a ideia dele
O jogador fica CENTRALIZADO, andando sempre para a direita no mesmo ponto da tela, sem pular nem um pixel e sem o passo da animação reiniciar nos cortes. A cada batida (~0,8 s) troca tudo de uma vez: lugar, espécie e arma. 10 a 12 trocas, acelerando no fim. O corte é seco, o corpo continua no mesmo quadro do passo.
Lugares bem diferentes entre si: grama (brasa), neve (pedrafria/boreal), floresta (raiz), flores (brisa/valeflor), deserto (areal), amaldiçoadas, cinza/lava (cinzas), pântano (azhara), vale_lua, velmora, e a praça ou a rua principal de Tharion. Escolha trechos bonitos e livres, com casa, ponte ou árvore em volta.

## Resto (~25 s), seu roteiro
Clipes de 1,5 a 3 s com movimento de câmera em TODOS: aproximação ou afastamento (zoom), travelling, câmera lenta curta no golpe, tremida leve no impacto. Ideias: a capital de cima abrindo do zoom na praça até as muralhas; combate com espada e com bola de fogo contra ogro ou lobo; derrubar árvore; nadar; vila de noite com as luzes acesas; conversa com um NPC (balão e escolhas na tela); a entrada da mina e o corredor escuro com a tocha; o mapa a pena abrindo; o brilho azul no fim. Fecha com o nome OUTILANDIU.
Textos curtos em cartela entre os cortes (fonte do jogo em ui/fonts, letra grande, fundo escuro ou por cima da imagem), 4 ou 5 no máximo, sem travessão, tom de mistério. Ex.: "Você não escolhe onde nasce." / "Cada pessoa lembra do que você fez." / "Morrer é para sempre. Ou quase." Só prometa o que já existe: memória dos NPCs, vilas com famílias, mundo grande, magia, mina. Reencarnação ainda NÃO existe, então nada que a mostre como pronta.
Som: música audio/ambient/song.mp3 (corte e volume com fade), batidas da abertura casadas com o ritmo dela, e efeitos do jogo nos golpes.

## Como
- Cópia: /home/cda/.cache/outilandiu-agentes/teaser (branch teaser). Tudo num script só (tests/teaser.gd + cena), que lê uma lista de tomadas (lugar, hora, espécie, arma, câmera, duração): refazer uma tomada tem que ser mudar uma linha.
- Grave com o gravador do Godot (`--write-movie arquivo.avi --fixed-fps 60 --resolution 1280x720`), que não depende da janela aparecer; HUD escondido, menos na conversa e no mapa. Antes de cada tomada espere o mundo carregar ali (streamer.update_now, NPCs prontos) e descarte esses quadros. Pixels inteiros: zoom da câmera só entre múltiplos que não borram, ou suave com filtro nearest.
- Monte com ffmpeg. Arquivos de trabalho em /tmp/claude-1000/agents/teaser (apague os .avi no fim). Vídeo final em /home/cda/.cache/outilandiu-agentes/teaser/saida/teaser.mp4.
- Godot sempre na fila: `flock -w 900 /tmp/claude-1000/godot.lock …` e SEMPRE com `-- --saves-dir=/tmp/claude-1000/agents/teaser/saves`. Uma rodada curta por vez; há outro agente testando.
- NÃO mostrar: goblins e esqueletos (arte provisória), monolito de perto (surpresa da missão), erro, jogador preso em parede, NPC de costas para a câmera na conversa, letra cortada.
- Sem arte nova, sem internet, sem mexer no jogo (só o script do teaser).

## Economia
Primeiro grave tudo numa passada em baixa (640x360, 30 fps), monte, e olhe UMA folha com um quadro a cada ~0,7 s. Anote os defeitos, conserte todos de uma vez, grave em 1280x720 e olhe mais uma folha. No máximo 3 rodadas de gravação e ~60 chamadas. Entregue com relatório de até 10 linhas: duração, roteiro em uma linha por tomada e o que ficou fraco.
