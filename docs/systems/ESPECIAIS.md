# Especial de cada povo (tecla E)
Um golpe crítico próprio do corpo de cada povo. Não é magia (X) e não se escolhe: vem com o povo. Pedido do usuário em 24 e 25/12.

## Onde está
- `data/world/especiais.json`: a regra igual para todos (fôlego, espera, resistência de chefe), o golpe de cada povo e os estados.
- `scripts/world/Especial.gd`: quem é pego e o que acontece com ele. Serve para o jogador e para NPC.
- `scripts/world/Estados.gd`: atordoa, derruba, sangra, provoca. Inimigo e morador têm um (`estados`).
- `Player._especial`: prepara, dá o bote, acerta, recupera.
- Desenho: linha `especial_*` da folha do povo (`ESPECIAL` e `pose_especial` em `tools/sprites/chibi.py`), 6 quadros. O acerto é o quadro `hit`; o código lê o tempo dele na folha, não há número repetido no JSON. Depois de mudar a pose: `python tools/sprites/linha_nova.py especial <povo>`, importar, `BakeBreath.tscn`, importar.
- Impacto: `golpe_critico` em `efeitos.json` (pausa maior, tremida e clarão fraco), só quando pega alguém.

## Os cinco primeiros
| Povo | Golpe | Deixa no alvo |
|---|---|---|
| Humano | soco forte | atordoado 0,6 s |
| Anão | cabeçada | derrubado 1 s |
| Mago | soco com Fluxo | jogado longe; o próximo feitiço custa metade |
| Salino | giro de cauda, em volta | sangrando 3 s |
| Cauri | cabeçada com o chifre | só enxerga o cauri 0,8 s; ele recebe metade do dano nesse tempo |

O giro não pega morador que não está brigando. Chefe recebe 35% do tempo de cada estado.

## O que grava e como o mundo reage
- `PlayerLog`: a ação `especial`, a cada uso.
- `WorldMemory`: nada próprio. Bater em morador e matar já gravam agressão e morte, e os vizinhos reagem a isso, com especial ou sem.
- Falta (etapa 2, com os outros 20 povos): morador que viu o golpe comenta; NPC usa o dele em briga, com aviso antes, nunca em quem está em paz.

## Conferir
`res://tests/EspecialRegras.tscn -- --saves-dir=<pasta nova>`.
