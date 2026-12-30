# Tarefa (codigo): portas, passagens e pés de peça por cima do jogador; mina aberta da vida passada
Cópia `~/.cache/outilandiu-agentes/colisoes`, branch nova `portas` a partir de `juntar3`. O usuário jogando (28/12): "na mina tô nascendo no meio das pedras, está dando de entrar antes da hora?" e "colisão de portas e passagem ainda sobre o player".
Imagens: `previas/porta_mina/antes.png` (fotos do jogo) e `colisao_antes.png` (vermelho = morro sólido, azul = pedras soltas sólidas). Roteiro de fotos: `tests/porta_prova.gd` (`PROVA=porta_prova PRANCHA=<pasta/> xvfb-run -a godot --path . --rendering-driver opengl3 res://tests/_Shots.tscn -- --saves-dir=<pasta>`; save de prova em `~/.cache/outilandiu-backup/save_porta/`, usar CÓPIA).

## Medido (coordenadas dentro da imagem da mina, origem 42234,16964)
1. **Boca da mina:** a colisão acaba em y 292, mas o pedaço `039.png` (moldura e soleira) ordena por base 304. De 292 a 304 o jogador anda e some atrás da soleira. Vale também para a animação de entrar.
2. **Monte de rejeito (e outros pés):** a saia desenhada passa da colisão. O jogador pisa nela e fica coberto (save dele em 268,410; pedaço `062.png` base 416): parece nascer dentro das pedras.
3. **Entrar antes da hora:** `mina_portao_aberto` é gravado no nó `combate_mina`. Ele morreu, a missão recomeçou (`Rebirth._missoes` apaga a missão em andamento) e a flag ficou: na 2ª vida a porta está aberta, enquanto o texto diz "Corrente nova, e presa por dentro".

## Fazer
A. **Regra geral, não remendo da mina:** onde o jogador consegue pisar, nenhum pedaço cuja base está atrás ou no pé dele pode cobri-lo. Na mina, em `tools/world/mina_fora.py`: base da boca = fim da colisão no vão; pé do monte e das pedras = a colisão cobre a saia desenhada, ou a saia vai para a camada do chão (escolha o que ficar mais natural). Se mudar colisão, regerar o que `gen_continent.py` grava só no que for preciso; medir tempo e memória antes (PC fraco).
B. **Conferir as outras portas e passagens pela mesma medida**, por script: portas de casa e loja, portões e muralhas das vilas, arcos, escadas, entradas de caverna. Para cada uma: posições pisáveis em volta em que o jogador some. Consertar a causa comum. Passar por baixo de arco com o jogador coberto pelo alto do arco está certo; coberto pela soleira ou pelo pé, não.
C. **Teste que acusa:** em `tests/colisao_regras.gd` (ou parte própria), para mina e uma de cada tipo do ponto B.
D. **Passo de missão que ficou de outra vida:** por dado na missão (ex.: `"passos": {"mina_portao_aberto": "combate_mina"}`): a flag só vale se esta tentativa passou por aquele nó, ou se a missão já terminou. Conferir ao começar, ao carregar e ao renascer (conserta também o save dele). Terminada (selada, provada, vendida) nada muda. Ver se `mina_tocha_pega` (tocha da parede) precisa do mesmo para não deixar a 2ª vida no escuro.
E. Fotos depois, no mesmo enquadramento, em `previas/porta_mina/depois.png`, mais uma casa e um portão. Olhar com os próprios olhos.

Testes: `mina`, `colisoes` (6 falhas antigas conhecidas em `resumos/colisoes.md`; não pode subir), `smoke-mundo`, `smoke-missoes`, `reencarnar`, `cova`, `smoke-npcs`.
