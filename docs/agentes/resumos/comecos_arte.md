# Peças paradas dos começos (01/01): prévia pronta, ESPERA O OK do usuário. Nada ligado no jogo
- Prancha: `previas/comecos_pecas/pecas.png`.
- Gerar: `cd tools/world && ../../.venv/bin/python pecas_comecos.py <prancha.png>` (sem o caminho, só as peças). Prancha em `pecas_comecos_previa.py`.
- Peças em `images/world/comecos/`: `cesto_peixes` (Brasa), `bigorna_antiga` (Nerath), `barco_seco`, `barco_molhado`, `remo_encostado`, `remos_chao` (Maré), `muda_reta`, `muda_torta`, `laco` (Brisa).
- `pecas.json`: `base` = ponto do PNG que encosta no chão; `foot` = largura e fundo que barram o passo (0 = passa por cima).

## Para ligar (depois do OK)
- Escala 1, ordem por y na base. `remos_chao` e `laco` abaixo de quem anda.
- `barco_seco` e `barco_molhado` têm o mesmo tamanho de casco e a mesma base: é só trocar o PNG.
- A praça de Nerath JÁ tem bigorna (`rua_nerath`, peça `bigorna`, de `vila.png` `praca_rocha`). `bigorna_antiga` é ela envelhecida, com a mesma medida: trocar no lugar, não pôr uma segunda.
- `remo_encostado` precisa de parede atrás; a base fica no chão, na frente dela.
- Falta: versão de noite (o resto da rua tem `_night`), conferir no Godot.

## Não deu certo
- Peixes pequenos e muitos (viram mancha); tufo inteiro do pack no pé (faz uma faixa reta: usar `tufos()`, fatia estreita); corda de `pecas_cova` no laço (parecia osso); folha seca sobre o laço (parecia espinho).

## Corvo de Ravendell (01/01): prévia pronta, ESPERA O OK. Nada ligado no jogo
- `images/world/comecos/corvo.png` + `corvo.json` (célula 40x40, `anchor` = pés, `ms` por quadro; `parado`, `fala`, `voa` em ciclo, `decola` uma vez e emenda no `voa` 0; `parado_geada`, `fala_geada`). Olha para a direita; esquerda = espelho.
- Gerar: `cd tools/world && ../../.venv/bin/python -B corvo.py`; prévia `corvo_previa.py <pasta>` (em `previas/corvo/`). Base: corvo parado de `poste_corvo`.
- No ombro do cinzento, pés em relação à base dele: direita (-6,-16), esquerda (+6,-16) espelhado, os dois na frente da pessoa; de frente (+7,-16) ATRÁS da pessoa, senão a cauda tapa o olho. Somar a respiração do cinzento.
- Não deu certo: cinzas iguais aos do corvo do poste (some no piso), asas subindo juntas (viram um triângulo preto: têm de abrir em V). Falta: pouso, costas e frente, conferir no Godot.

## Guilda de Tharion e encosta de Brisa (01/01): prévia pronta, ESPERA O OK. Nada ligado no jogo
- Prancha `previas/guilda_pecas/pecas.png`; gerar: `pecas_comecos.py` (peças) e `pecas_comecos_previa.guilda(<png>)`. Mesma pasta e mesmo `pecas.json`.
- No chão, abaixo de quem anda: `encosta_queimada` (base = meio da mancha), `rede_rasgada`. Com pé: `toco_queimado`, `tronco_queimado`, `tora_queimada`, `fiapo_saco`.
- De parede, sem pé: `placa_guilda` (base = onde o braço prende, a mesma do `placa` de houses_tharion.json); `quadro_nomes` (base = meio da beira de baixo; 54x38, pede parede lisa: nas casas tapa a janela).
- Rastro da mina: NÃO redesenhar. Marca de roda em `mina_lago/mina_chao.png` (RODADO), água em `corrego` de `mina.json` com `mancha_lago.png`; só o fiapo é novo. Não há marca de roda solta para pôr longe da boca.
- Não deu certo: carvão quase preto no chão (os tocos somem nele e parece incêndio de ontem); cinza em mancha grande (vira pedra). Falta: versão de noite, conferir no Godot.
