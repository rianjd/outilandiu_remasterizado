# Regras de arte (obrigatórias)

Toda arte nova do mundo (cenário, construções, props, placas, interiores, ícones
de mundo) segue **estritamente** a estética do pack que o jogo usa
(`images/pack/`: Props.png, Plants.png, Grass.png, houses.png):

**pixel art top-down 3/4, sem contorno, sombreado suave, paleta dessaturada, 32 px.**

## Regras
1. **Vista 3/4 de cima:** aparece o topo e a frente das coisas (paredes,
   telhados, móveis), com profundidade, nunca só a fachada.
2. **Sem contorno:** nada de linha escura em volta. A forma vem do sombreado:
   luz em cima e à esquerda, tom escuro só embaixo e à direita, e o pé
   encostando no chão.
3. **Só a paleta do pack:** os tons vêm de `images/pack/` (madeira, pedra,
   grama, telhados). Nada de cor saturada ou "pura" (vermelho vivo, azul
   forte, branco ou preto puros).
4. **Poucos tons por material** (3 ou 4 na rampa) e um granulado leve,
   trocando entre tons da própria rampa.
5. **Escala:** 1 px de arte = 1 px do mundo, na mesma densidade dos
   personagens (~30 px). Construções grandes e generosas.
6. **Personagens** (`tools/sprites/chibi.py`; referência principal: os **goblins**
   de `assets_src/goblin`): cor **chapada**, **sem anel de contorno** — a borda
   escura fica dentro da peça, só embaixo/à direita, com sombra puxada para o roxo;
   beirada de cima acesa; nada de degradê de esfera ("boneco de massinha").
   Proporção **menos chibi/kawaii**: cabeça menor e mais quadrada, corpo mais
   longo, olho em traço (`PROPORTION`, `SQUARE`).
   - Draco: dragão de pé, **sombrio mas sem cara de mau** (escama escura, focinho curto
     sem presas, chifre inteiriço, olho em fenda na cor do elemento, asas a partir do estágio 2).
   - Fada: **misteriosa** (cores apagadas e escuras, olhos que brilham, sem antenas).
   **Proporção:** humano ~30 px; goblin menor que humano; esqueleto do tamanho de
   humano; chefes maiores. Se a arte baixada destoar, reescalar.
   **Exceção:** ícones de inventário/HUD (`images/items/icons/`) podem ter contorno.
7. **Conferir antes de usar:** pôr a peça nova lado a lado com um recorte do
   pack na mesma escala; se destoar (contorno, cor, contraste), refazer.

## Luz, sombra e tecido (usuário, 02/01/2027)
Três regras para o visual em movimento. Ainda por fazer; prévia antes de entrar no jogo.
- **Tecido simulado (fica para o final, usuário, 02/01):** a roupa solta reage ao corpo e ao vento na hora (velocidade, virada, parada). O topo fica preso e só a barra se move, como em `ROUPAS_PASSOS.md`. Mesmo vento das plantas (`shaders/ambient_wind.gdshader`). Roupa que hoje está desenhada dentro da folha precisa virar camada separada; a capa é a primeira.
- **Sombras suaves:** borda que se desfaz, em degraus de pixel (como `shaders/ground_shadow.gdshader`), nunca borrão liso por cima da pixel art. Direção, comprimento e força seguem a hora do `DayNightCycle`. Sem sombra dupla onde a peça já tem a sua desenhada.
- **Luz volumétrica:** raios e feixes no ar, também em degraus. Um shader de tela só, alimentado pela hora e pelas luzes do `NightLights`.
- **Peso:** o jogo usa o modo `gl_compatibility` e tem de rodar no PC fraco do trabalho. Medir antes e depois, e cada efeito com opção de desligar.

## Fontes baixadas (gratuitas, uso liberado)
Ficam em `assets_src/` (fora do Godot, `.gdignore`); as ferramentas geram `images/`.
- Forgotten Memories: árvores (`tools/world/pack_trees.py`), arbustos e pedras
  (`tools/world/pack_fm.py`), água (`images/TilesetGrass/water_fm.png`, shader do chão)
- EPIC RPG World Pack (demo Ancient Ruins, `assets_src/epic_rpg`): pedras, lajes, coluna,
  bloco de muro, fonte, santuários e torre (`tools/world/pack_epic.py` → images/pack/epic.png/json);
  lajotas de rua (autotile 16 peças, tile 16 px) → images/pack/epic_terrain.png. Usar sempre
  que precisar de pedra/calçamento/fonte.
- Icons32x32: `tools/ui/pack_icons.py`
- Skeletons / Goblin Pack: `tools/sprites/build_sprites.py`, `tools/sprites/goblin_strips.py`

## Exemplos no projeto
- Casas: `tools/world/pack_houses.py`
- Fazenda e placas: `tools/world/pack_farm.py` (a paleta está no topo do arquivo)
- Interior: `tools/world/pack_interior.py`
- Grimórios (ícone, mundo, com vinhas, pedestal, laje), peixe e feixe na mão:
  `node tools/world/pack_grimorios.js` → images/items/icons/{grimorio_*,peixe*}.png,
  images/world/grimorios/, images/items/world/ (vara/linha/boia: código em scenes/npc/NpcWorkProp.gd)

## Personagens a partir das referências do usuário (2026-12-16)
Novo caminho: os pixels de frente vêm **literalmente** das imagens de referência do usuário
(assets_src/*_ref/), limpos (paleta reduzida, sem armas) e as outras vistas saem editando esses
pixels (costas = sem olhos; 3/4 = espelho + lado de longe comprimido + olhos deslocados).
- Draco (refeito em 2026-12-24): `draco()` em tools/sprites/chibi.py → dragon_{1..3}_{elemento}; chifres em estilos.py.
- Próximos: fada (fada_ref), magos (mago_ref), humanos (humano_ref). A referência do draco (assets_src/draco_ref) fica guardada.
- Desenhar personagem "de cabeça" em mapa de letras ficou feio: não repetir.
