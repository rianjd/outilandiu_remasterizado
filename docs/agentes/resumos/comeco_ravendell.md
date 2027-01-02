# Começo de Ravendell: "Um corvo a menos" (escrito em 01/01/2027, não testado no jogo)

## Pronto
- `data/quests/comeco_ravendell.json` (9 nós); id em `_ativas.json`; 13 fatos `ravendell_*` em `facts.json`; 3 curiosidades em `data/world/descobertas.json`.
- `tharion_guard_0041_gris` agora se mostra **Fosco** (`data/npcs/tharion.json`, id igual). Se `tools/gen_npcs.py` regerar Tharion, o nome volta a ser Gris.
- `check_dialogos.py` = 0; `check_dados.py` 3 avisos. Godot e `tools/testes.py` NÃO rodados.
- Passos: janela -> (viu) contar | (24 h) lenha -> carroca -> capital -> leva -> traz; ou capital -> deixa. Quem vai sem ouvir: longe -> capital. Quem não começou: Fosco abre direto em capital.
- Voltas. traz: corvo mudo na entrega; Velia e Morna 1 dia (Fosco só diz "Pode passar"), Aldo 2, Vesna 3 (o corvo diz "volta"). deixa: Vesna na hora e 2 dias; Velia e Morna 1, Aldo 2, Fosco 3.

## Para o agente de código ligar
- `env_for` com `player_village` e então `"player_village": ["ravendell"]` em `chamada.quando` e no trigger (hoje só a espécie; os tópicos já pedem).
- Posições `places` (arvore, janela, lenha, estrada, capital): chutadas. A janela devia ficar na casa `ravendell_b17` (Vesna), a árvore na árvore da praça.
- Fosco precisa estar achável em Tharion de dia (agenda 7h-19h em longe/capital); conferir que não some na frente do jogador e se bate com o posto da mina do lago.
- `Rebirth`: limpar `comeco_*` (mesma pendência de Brasa e Maré). Incluir em smoke-missoes, chamada, marcas e carroca.
- Campo `peca` (ninguém lê ainda): `corvo_janela`, `parapeito_molhado`, `lenha_parada`, `pena_geada`.

## Para o agente de arte (corvo não tem desenho)
- Pousado: de lado, respira, vira a cabeça; no parapeito com geada branca nas costas.
- Falando: bico abre e fecha 2 ou 3 vezes, garganta arrepia, cabeça inclina. Voando: abre as asas, sai do parapeito e some rumo à estrada (sudeste).
- No ombro: sobre Fosco (e sobre Vesna na volta), menor, acompanha o passo; ao entregar, agarra a farda antes de soltar.

## Não precisa reler
Os outros começos; o gerador foi script temporário, edite o JSON direto.
