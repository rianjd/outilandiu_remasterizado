# CÂMERA E VENTO DA CORRIDA: tirar o travado (usuário, 2026-12-25)
**Quem faz:** `arte` (Opus): é sensação de movimento. **Fila:** primeira vaga, antes das mortes e das anotações.
"achei as animações de câmera de correr e os efeitos de vento meio travados, não gostei muito."

## Onde está
`scenes/effects/Efeitos.gd` (`_passa_camera`, `_passa_tela`), `scenes/effects/vento.gdshader`, `camera` em `data/world/efeitos.json`, `Camera2D` em `scenes/player/Player.tscn` (zoom 1,6, suavização de posição 8).

## Suspeitas do coordenador (medir antes de mudar)
1. O jogador anda no passo da física (60 por segundo) e a câmera e o vento, no quadro da tela. Em monitor de 120 ou 144 Hz isso treme. O projeto não usa interpolação de física, e o notebook do usuário tem tela rápida.
2. Duas suavizações somadas: a da `Camera2D` e a mola do olhar adiante. Ao virar, a câmera atrasa e depois corre.
3. O vento gira de uma vez quando o jogador muda de direção (`rumo` salta entre 8 direções), e os riscos são refeitos no lugar: parecem piscar.
4. A velocidade dos riscos muda com a força, com pixel do mundo inteiro (1,6 px de tela): anda aos pulinhos.

## O que fazer
1. **Medir:** posição do jogador na tela e da câmera, quadro a quadro, a 60 e a 144 quadros por segundo, correndo reto, virando, parando e no dash. Dizer com números onde trava.
2. **Câmera:** contínua, sem solavanco ao começar, virar e parar. Pode ser menos: na dúvida, movimento menor e mais macio. O personagem não pode tremer contra o chão.
3. **Vento:** refazer. Na corrida, propor quase nada ou nenhum risco de tela, e deixar o vento no mundo (poeira do pé, capim e folha que se mexem); no dash, poucos traços finos que nascem, correm e afinam, sem saltar ao virar. Mostrar duas opções.
4. Poeira, freada e fumaça do dash foram aprovadas: não mudam.
5. O ajuste de tremida nas opções continua valendo, e zero desliga tudo.

## Entregar
Vídeo do jogo real a 60 quadros por segundo (MP4), hoje e as duas opções, com corrida reta, viradas, parada e dash. Gráfico ou tabela curta do antes e depois. **PARE para o OK.** EfeitosRegras e Smoke sem FAIL.
