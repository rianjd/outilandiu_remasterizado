# Arte dos três momentos do Éter na mina (28/12): ESPERA O OK DO USUÁRIO
Prévia: `previas/mina_eter/` (`1_morcego.gif`, `2_mao.gif`, `3_laje.gif`, `quadros.png`). Nada ligado no jogo. Folhas atuais não mudaram. Somadas: 3,75 MB na memória.
Refazer (segundos, sem Godot): `python3 tools/sprites/eter_fx.py`, `python3 tools/world/mina_laje.py`, `python3 tools/world/mina_eter_previa.py <pasta>`.
Todo `_brilho` aparece sem luz nenhuma (material sem sombra, como `mina_brilho`). `eter_mao` inteira também.

## 1. Morcego: `images/sprites/fx/mina_morcego(.png, _brilho.png, .json)`
- Cena única, 43 quadros, 3,9 s a 12 fps com `times` (duração de cada quadro). Grade de `cols` colunas, não uma linha por ação.
- Lugar: `bebe` de `mina_laje.json` (2108, 1209) + `caminho[i]`; âncora em `anchor`. `estados`: arrasta, bebe, luz, incha, olhos, voa, bate, some.
- `brilho` = quais quadros têm brilho; a folha `_brilho` só tem esses, na mesma ordem e com a mesma célula.
- Começar o `pulso` da laje e do fio 4 quadros antes de `estados.luz`. A partir de `olhos`, desenhar por cima da laje.
- Som e fumaça: `fumo_some` (efeitos.json) no começo de `incha`; pancada leve em `bate`.
- Os olhos são azuis, como na história. O morcego de fumaça do jogo tem olho de brasa: se a cena terminar criando um inimigo, a cor troca. Deixar que ele suma no escuro.

## 2. Clarão na mão: `images/sprites/fx/eter_mao(.png, .json)`
- 16 quadros a 12 fps (1,3 s). Linha `chao` + uma `mao_<direção>` tocam juntas.
- `chao`: âncora `anchor_chao` no pé, atrás do corpo. `mao_<dir>`: âncora `anchor` na mão, na frente do corpo.
- A mão: `hands[mao[dir]]["cast_<dir>"][5]` do JSON do corpo (`mao` diz se é main ou off). Fixa, não seguir quadro a quadro.
- O corpo toca `cast` pelos quadros de `corpo`. A luz deixa a palma no quadro `sai` (10): é aí que a laje começa a fechar ou a porta a descer.
- Conferido em humano, fada, ferano e draco. O anão não tem `hands` em `cast`: usar as de `idle` ou gerar.

## 3. Laje: `images/interior/mina_laje(.png, _brilho.png, .json)`, `mina_fio(.png, _brilho.png)`
- **Não havia laje nem fio d'água desenhados no corredor, só no texto.** São peças novas, por cima do chão atual.
- `pos` (2144, 1194), encostada na parede do norte; `solid` barra o pé. Ordena pela base, como as peças da mina.
- Ações: `aberta` (volta), `pulso` (8), `fecha` (7, com `times`; o último já é o final), `fechada` (parada). `luz`: raio e `energia` por quadro de `fecha`.
- `fio.pos`: no chão, abaixo de tudo. `fio.brilho`: `pos` e `cell` próprios; quadro 0 parado, 1 a 8 o pulso. Apagar junto com `fecha`.
- O ponto `corredor` (2090, 1232) fica a uns 65 px: para "Pôr a mão na laje", melhor um ponto novo em (2127, 1211), virado para up_right. `mina_dentro.py` precisa dele em `PONTOS` se a mina for gerada de novo.

## Porta da entrada
Só há `mina_aberta` e `mina_selada`. Falta o meio da descida (emperrada e descendo). Não desenhei.
