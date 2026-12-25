# Drops, comer e assar

## Onde está
- `data/world/drops.json`: a única tabela de quem solta o quê. O dono é o desenho: folha da criatura, variante da árvore ou ofício da pessoa. A `_nota` explica os campos.
- `scripts/world/Drops.gd`: sorteia, aplica o teto (3 coisas; gente, 2) e põe no chão (`ItemDrop`, com quantidade).
- `configs/ItemConfig.gd`: `fome` (quanto enche), `assado` (o que vira no fogo), `icon: ""` = falta o desenho, ainda não cai.
- `configs/ShopConfig.gd`: preço e quem compra.
- Comer: tecla F (`Player.come`), a melhor comida da mochila. Assar: `scenes/world/FireSpot.gd`, nas peças de `assa_em` (lareiras e fogueiras).
- Saquear morador: o que ele deixou só sai com Espaço ("Pegar", `ItemDrop` com `de`), nunca ao encostar; `NpcManager.saque` (roubo de hoje, uma vez por morto).
- Roça (`CropConfig`) e túmulo (`tumulos.json`) continuam nas tabelas deles.

## Como acrescentar
- Item: número novo em `ItemConfig.ID` (nunca reaproveitar), entrada em `ITEMS`, preço e comprador em `ShopConfig`.
- Dono: uma linha em `donos`; `[item, chance %, de, até]`, na ordem de prioridade. Vários desenhos iguais: `desenhos`.
- Criatura que ainda não existe leva `"falta": true`; tire quando entrar.
- Ícone que chegou: ponha o caminho em `ITEMS`; ele passa a cair sozinho.

## Testes
- `tests/DropsRegras.tscn` (env `QUAL`: dados, tabela, origem, bichos, arvore, fome, assar, gente, save), sempre com `--saves-dir`.
- `python tools/check_dados.py`: itens e donos existem, nenhum desenho sem linha.
- `python tests/drops_prova.py <pasta> <saida.gif> [so_monta]` filma o jogo real.
