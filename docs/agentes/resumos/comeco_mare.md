# Começo de Maré: "Breu ou xarope" (escrito em 01/01/2027, não testado no jogo)

## Pronto
- `data/quests/comeco_mare.json` (11 nós, 70 tópicos); id em `_ativas.json`; 15 fatos `mare_*` em `facts.json`; 3 curiosidades `mare_*` em `data/world/descobertas.json`.
- `check_dialogos.py` = 0; `check_dados.py` só os 3 avisos conhecidos. Godot e `tools/testes.py` NÃO rodados.
- Passos: remos -> (praca, após 24 h de jogo) -> velho | longe -> capital -> leva_breu -> noite_breu -> foi_breu (Elio fora 48 h) -> breu; ou leva_xarope -> xarope.
- Voltas: breu, Orien e Vanda 1 dia, Aura 2, Miri 3, Elio 5; xarope, Orien 1, Vanda e Aura 2, Miri 3, Elio mudo até o 4.
- Preço: Elio dá 20; breu (Kira) e xarope (Koa) custam 20. Quem gastou junta de novo. Os finais dão xp e marca, sem moeda.

## Decisão a confirmar
- O morador `mare_fisher_0074_darian` se chama **Elio** no jogo (`display_name`). As falas usam Elio; a proposta dizia Darian.

## Para o agente de código ligar
- Arte (sem aprovação): os pontos `barco_manha`, `barco_dia`, `remos_chao`, `casco_preto` têm o campo `peca` com o nome do desenho em `images/world/comecos/`; ninguém o lê ainda. `remo_encostado`: pôr nas portas depois de `comeco_mare_xarope`, e nas paredes de `places.remos` antes. O barco precisa sumir em `foi_breu` e voltar no fim.
- Posições `places.remos`, `barco`, `pano` (off de `mare` em comeco_mare.json): chutadas, conferir chão livre, costão e distância de água.
- Agenda com `away` (nó foi_breu): conferir que o Elio some e volta sem sumir na frente do jogador (sai entre 4 h e 5h30).
- `QuestSystem.env_for` com `player_village`, e então `"player_village": ["mare"]` em `chamada.quando` e no trigger (hoje só a espécie: ribeirino de outra vila também pega).
- `Rebirth`: limpar `comeco_*` e missões de começo `done` (mesma pendência de Brasa).
- Testes: incluir comeco_mare em chamada/marcas/smoke-missoes.

## Não precisa reler
`comeco_brasa.json`; o gerador do JSON foi um script temporário, edite o JSON direto.
