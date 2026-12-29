# Itens, etapa 1: variação na mochila, no equipado e no save (branch `itens_1`)

Pronto
- Chave do item: comum = o número; variação = "4:eter". Só `configs/ItemConfig.gd` monta e lê
  (`chave`, `tipo`, `variacao_de`, `chaves`, `registro`, `bolsa_de`, `no_id`).
- Dado: `data/world/variacoes.json` (ordem: trabalhada, eter, perfeita, caos; só Couro e Chifres).
- `Player.item_count(chave)` = só aquela (número = comum); `item_total` = qualquer;
  `remove_item(chave, n, missao)`: com `missao`, gasta a mais comum primeiro.
  `equipped()` devolve o número, `equipped_key()` a chave.
- Missão (QuestSystem, QuestInteract, DialogueRules player_has) usa total. Vender, presente,
  comer, túmulo, pedido de NPC, troca de herança: sem escolher, só a comum.
- Loja: uma linha de venda por variação. Mochila: linhas juntas, a comum primeiro (`variacao(id)` saiu:
  o nome vem de `item_name(chave)`).
- PlayerLog/eventos: `item` segue número, mais `variacao` quando há. NPCs reagem como antes.

Falta (próximas etapas): tabela toda, preço por variação (vende pelo da comum), quedas, ícones, forja,
escolha de variação em pedido/presente de NPC (hoje quem só tem especial não entrega pedido).

Teste: `python3 -B tools/testes.py itens mochila ...`; save antigo: copiar um `slot_1.json` para a
pasta `--saves-dir` antes de rodar `tests/ItensRegras.tscn` (34 OK com ele, 32 sem).
