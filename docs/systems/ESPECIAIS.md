# Especial de cada povo (tecla E)
Um golpe crítico próprio do corpo de cada povo. Não é magia (X) e não se escolhe: vem com o povo. Pedido do usuário em 24 e 25/12.

## Onde está
- `data/world/especiais.json`: a regra igual para todos (fôlego, espera, resistência de chefe), o golpe de cada povo e os estados.
- `scripts/world/Especial.gd`: quem é pego e o que acontece com ele. Serve para o jogador e para NPC.
- `scripts/world/Estados.gd`: os 14 estados. O que cada um faz está no JSON: `para`, `passo` (quanto anda), `tique` e `dano`, `recebe`, `cego`, `vaga`, `acorda`, `tom` (cor no corpo), `desenho` (`EstadoDesenho.gd`). Inimigo e morador têm um (`estados`).
- `scripts/world/EspecialTiro.gd`: o golpe que sai voando (`tiro`). `scripts/world/EspecialIsca.gd`: o véu que atrai (`isca`).
- Campos do golpe: `bote` (s do avanço), `salta` (px), `surge` (px até onde acha o alvo), `segura` (s na pose), `guarda.devolve`, `cura` e `noite`, `ferido`, `ligeiro`, `cor: "elemento"`.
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

## Os outros vinte
| Povo | Golpe | Efeito |
|---|---|---|
| Ribeirino | jato d'água | lento 2,0 s |
| Verdanos | galhada no chão | preso por raízes 1,2 s |
| Âmbaro | cuspe de resina | grudado, quase não anda 2,5 s |
| Cinzento | salto da sombra | cego, perde o alvo 1,0 s; aparece atrás do alvo |
| Glaciani | sopro de gelo | congelado 1,0 s |
| Ferano | bote | sangrando 3,0 s |
| Lunari | feixe da lua | ela recupera 30% do dano, o dobro de noite |
| Musgari | nuvem de esporos, em volta | andando sem rumo 1,5 s |
| Marechal | pisão, em volta | derrubado 0,8 s |
| Ignari | estouro da chama, em volta | queimando 1,2 s; quanto mais ferido, mais forte |
| Ferrugem | vapor | recebendo 30% a mais de dano 3,0 s |
| Umbrali | cacos | acerta na ida e na volta |
| Pedrino | vira rocha, em volta | fica 1,5 s de pedra: quase não sente e devolve metade do golpe |
| Aurino | clarão, em volta | cego, perde o alvo 1,5 s |
| Brennan | arremesso do fardo | atordoado 0,6 s; depois anda mais rápido por 2 s |
| Velado | véu | salta para trás e deixa um véu que atrai os inimigos por 2 s |
| Sibilante | bote com as presas | envenenado 4,0 s |
| Vultari | mergulho, em volta | joga longe |
| Fada | pó de encanto, em volta | dormindo; acorda se apanhar 1,6 s |
| Draco | sopro | queimando 3,0 s; na cor do elemento dele |

Golpe em volta não pega morador que não está brigando. Chefe recebe 35% do tempo de cada estado.

## O que grava e como o mundo reage
- `PlayerLog`: a ação `especial`, a cada uso.
- `WorldMemory`: nada próprio. Bater em morador e matar já gravam agressão e morte, e os vizinhos reagem a isso, com especial ou sem.
- `PlayerLog`: `especial_sofrido` (npc, povo), quando um guarda acerta o jogador.
- Falta: morador que viu o golpe comenta (as falas são da outra IA).

## Na mão do guarda
- `scripts/world/EspecialNpc.gd`. Só quem briga usa, e hoje quem briga é o guarda. Os números estão em `regra.npc`: 2 a 4 s até o primeiro, 8 a 12 s entre um e outro, 0,45 s de aviso.
- **Aviso:** o anel no chão fecha e ele para na pose de preparo. A direção já está decidida: quem sai da frente escapa, e o dash atravessa. Bater nele durante o aviso corta o golpe; se o jogador se rende, o golpe não sai.
- Só pega criatura e o jogador com quem ele briga. Nunca outro morador, nunca o jogador em paz.

## Ícone (tecla E)
Um por povo, mostrando o golpe: `images/items/icons/especial_<povo>.png`, 20x20 (aprovados em 25/12). Povo novo precisa do seu: o teste cobra. O do draco é de fogo para todos os elementos.

## Equilíbrio
O dano total (golpe mais o que queima, sangra ou envenena) do mais forte não passa do dobro do mais fraco; o teste confere. Quem bate menos controla mais.

## Conferir
`res://tests/EspecialRegras.tscn -- --saves-dir=<pasta nova>`. Com `SO=povos`, `SO=estados` ou `SO=guardas` no ambiente, roda só aquela parte.
