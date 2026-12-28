# Lote 3 (verme, grifo, troll, espectro, planta): arte pronta, espera o OK do usuário
Cópia `~/.cache/outilandiu-agentes/lote3`, branch `lote3`, sem commit. Prévias em `~/.cache/outilandiu-agentes/previas/monstros/lote3/`.

## Estado
- Os 5 têm folha, GIF e folha de quadros. Nenhum foi gravado em `images/sprites`; nada está ligado no jogo.
- Falta por monstro: só o OK e a ligação. Não conferido: animação da segunda cor de cada um (das cinzas, da neve, de gelo, sombrio, roxa), emenda dos ciclos por medição, `anim_check.py`, teste no Godot, e na imagem o último acerto da cena do verme (o alvo agora é desenhado na frente do monte de terra).

## Comandos (na raiz da cópia; P = pasta das prévias)
- GIF, quadros e folhas: `.venv/bin/python tools/sprites/monstros_gif.py P verme grifo troll espectro planta`
- Efeitos: `.venv/bin/python tools/sprites/monstros_fx.py P/folhas` (grava fx_lote1 e fx_lote3)
- Imagem única: `.venv/bin/python tools/sprites/monstros_lote3.py P/comparacao.png`
- Arte em `monstros.py` (uma função por espécie); poses, tempos e `EVENTOS` em `monstros_anim.py`, seção "Lote 3".

## Quadro do acerto (conta do 0) e alcance de pé a pé
- verme: attack 5, 36 px. Especial: `special`, `special_vai` 110 px/s, `special_fim` acerta no 5 (derruba).
- grifo: attack 5, 34 px; mergulho 6; special 8 (marcas no 2, três raios com 0,09 s entre eles, atordoa).
- troll: attack 5, 38 px; special 6 (derruba em volta).
- espectro: attack 5, 34 px. Especial sem quadro de acerto: acerta ao cruzar o alvo em `special_vai` 240 px/s (lento).
- planta: attack 5, 37 px; special 8, prende até o 12, 56 px.

## Para ligar no jogo
- Verme: `some` antes de andar, `sai` antes de atacar; o alvo fica na frente da terra em `special_vai` e nos quadros 0 a 3 de `special_fim`.
- Grifo: `run` é o voo; `decola` antes, `freia` é o pouso. Planta: sem walk/run; `arma`, `armada` (ciclo), `desarma`.
- Eventos novos sem código: jorro, marca, raios, runa_chao, veu_frio, penas_raio. Partículas novas em `PARTICULAS` (monstros_fx.py): estalo_raio, areia_jorra, penas_raio, veu_frio; copiar para `data/world/efeitos.json`. Drops marcados `falta` em `data/world/drops.json`.
- Célula e âncora mudam por folha: ler do JSON. A sombra vem do JSON, nunca da folha.

## Serve aos próximos
`Bicho.veu` (transparência geral), `soma` em ESPECIES (pernas de lado somadas à pose), `CELULA`/`tela(grupo)` nos efeitos, `golpes()`, `acerta(sobe=)` e `ALTURA` no GIF, `fonte()` que funciona no Linux.

## Defeitos conhecidos
- Golpes para cima leem pouco no verme, no espectro e na planta: o corpo cobre o ataque.
- Folha do grifo com 1272x10400 (uns 50 MB na memória): dividir, ou erguer o voo por código.
- A morte do troll, de joelhos, pode parecer que ele só se agachou.
- No GIF o derrubado é o boneco girado (usar a queda do jogo) e o "lento" é só partícula.

## Tentou e não deu certo
Asa do grifo de perfil exato, de frente vira vareta (inclinar as penas); véu do espectro sem inclinar aponta para cima; boca da planta muito aberta vira prato; pairar acima de 24 px corta na tela.

## Não é preciso ler
`monstros_motor.py`, `monstros_prancha.py`, `escultor.py`, `TAREFA_MONSTROS_20.md`, nem as funções dos lotes 1 e 2.
