# Tarefa (arte): a casa da Amanda e o campo em volta (parte 1 de 3)
Cópia `colisoes`, branch `amanda`. História: `docs/agentes/missoes/ficha_amanda.md` (ler só as seções 1, 3-A, 9 e 10). Regras: `docs/ARTE.md`, `docs/agentes/REGRAS.md` ("Arte") e as memórias `pack-style-global-reference`, `art-from-existing-assets`, `pack-art-no-outlines`, `ground-objects-blend` em `docs/agentes/memoria/`. Sem pedir aprovação: entra direto na branch.

Referência que o usuário deu para a casa: `~/.cache/outilandiu-agentes/previas/amanda/casa_ref.png`. Pegar a ideia, não copiar: torre alta e torta de madeira azul gasta, andar de cima maior que o de baixo e apoiado em escoras, janelas e porta vermelhas desencontradas, sacada pequena, telhados de telha escura com pontas, chaminé alta torta, remendos de tábua, flores vermelhas na frente, galpão de teto curvo ao lado. No jogo: câmera 3/4 de cima, 32 px, sem contorno, luz e paleta do pack, composta de peças do pack.

1. **Casa** (~9x11 tiles): dia e janela acesa. É a peça que o jogador vai lembrar: silhueta reconhecível de longe, torta mas de pé, com sinal de quem mora só e cuida (lenha empilhada, vasos, colher gigante encostada).
2. **Galpão** de teto curvo (~5x4), porta grande demais, de onde o dragão já não cabe.
3. **Canteiro** de flores vermelhas (peças que se repetem e emendam), intacto.
4. **Marca queimada** (~9x7): redonda, de quem dorme em roda, borda certa; versão com geada num canto. Tem de se ler como cama queimada, não como fogueira nem buraco.
5. **Sulcos de trenó com geada** (3 ângulos, emendam), **escama no chão** (3 variações) e **ícone** da escama, **riscos no batente** com alturas (peça de perto), **panela** de mingau grande.
6. **Prancha** `previas/amanda/casa.png` (na pasta de prévias): o campo montado como no jogo, com um personagem do jogo para medida, de dia e de noite com a janela acesa; e a casa ao lado da referência.

Cada peça com `.json` de partes, pegada e colisão no padrão do pack (`tools/world/pegada.py`), feita por script em `tools/world/`, com linha em `data/world/cenario.json` no ponto da ficha (27150, 20750). Peça baixa não cobre os pés do jogador (regra em `docs/agentes/resumos/portas.md`).
Conferir: olhar a prancha e retocar por defeito nomeado; `python3 -B tools/check_dados.py`. Entrega: commit na cópia; `docs/agentes/resumos/amanda_arte.md` até 25 linhas. Perto de 100 mil tokens, terminar a peça do meio, gravar e parar.
