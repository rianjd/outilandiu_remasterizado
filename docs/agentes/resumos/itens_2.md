# Itens, etapa 2: tabela, preço, o que cada banca conhece e telinha de escolha (branch `itens_2`)

Pronto
- `data/world/variacoes.json`: `tipos` (preço 6/10/25/8x), `familias` (8), `bancas`
  (`conhece`, `procura`, `paga_mal`). `check_dados.py` confere (função `variacoes`).
- Preço: tudo sai de `ShopConfig.base(chave)`. `ShopConfig.como_ve(banca, chave)`:
  a chave (conhece), o número (paga o da comum) ou null (não leva).
- Mercador leva todo especial pelo preço da comum; magia leva Éter e Caos de qualquer família;
  curandeira a peçonha coada; as outras, do que já compram, trabalhada/Éter/perfeita (Caos não).
- `scenes/ui/EscolhaItens.gd` (textos `data/ui/escolha.json`):
  `var plano = await EscolhaItens.escolhe(player, {tipo: n})` (null = desistiu) e
  `player.entrega(plano, faz)`; dentro dela `remove_item(tipo, n)` gasta o marcado.
  Fora dela, especial nunca sai (`remove_item` perdeu o `missao`). Registro: PlayerLog `entregou`.
- Caminho novo que tire item: antes de qualquer efeito, pergunte. Na conversa o gate é
  `DialogueBox.choose` -> `NpcManager.vai_levar` (respostas do tópico, `take` do nó do `goto`, fio).

Limite conhecido: `take` disparado sem escolha do jogador (objetivo que avança sozinho) só gasta
comum; se faltar, a missão anda sem levar. Nenhum dado de hoje faz isso.

Falta: quedas (etapa 3), ícones, forja; viajantes e morador com precisão (etapa 9);
fala do mercador ao pagar mal; o item comum ainda se chama "Chifres" (a tabela diz "Chifre").

Testes: `python3 -B tools/testes.py itens`. Foto: `xvfb-run -a godot --path . --resolution 1280x720
res://tests/ItensRegras.tscn -- --saves-dir=<tmp> --fotos=~/.cache/outilandiu-agentes/previas/itens`
(com `flock /tmp/claude-1000/godot.lock`). Script novo com `class_name`: `godot --headless --import` antes,
senão o teste fica parado até o tempo acabar.
