# Ravendell, "Pedra em branco" (NO JOGO na cópia, 28/12)
## Pronto
- Missão ligada (`data/quests/_ativas.json`). Nós: cova -> nome -> com_nome | outro_nome | lisa. Flags `pedra_nome_verdadeiro` / `pedra_nome_inventado` / `pedra_em_branco`.
- Arte: `python3 tools/world/pecas_ravendell.py images/pack` -> `cova_ravendell.png/_night.png/.json`.
- Cemitério: offset [-900,-240] do centro [26296,9016] (chão limpo, a pé desde a praça). Sem arte de cemitério além das peças.
- Peças por dado: `data/world/cenario.json` + `scripts/world/Cenario.gd` (cova, pedra, trouxa, pá). Estado sai das world_flags, nada novo no save.
- Buraco no chão barra o pé, não a vista: grupo `rasteiro` em `NpcManager.line_clear`.
- Carroceiro brennan: `data/world/events.json` "visitantes" + `WorldDirector._quem_vem`; flag `carroceiro_ravendell`; o boato `passageiro_sumido` pede essa flag.
- `cova_aberta` ganhou `ver` (raio 150).
- Grava: PlayerLog `interact` / `viu cova_aberta`, world_flags dos finais, tópicos `q_pedra_mem_*` lembram; a chegada do brennan entra como `world_event`.
## Testes
- `python3 tools/testes.py pedra` (tests/pedra_missao.gd).
## Falta / limites
- O carroceiro depende do evento sorteado `stranger_arrived`: pode demorar dias de jogo ou não vir. Se o usuário quiser garantido, decidir.
- Pontos de interação sem ícone próprio (o desenho é a peça).
## Não reler
tools/world/pecas_ravendell.py, pedra_em_branco.json inteiro, PLANO_DESCOBERTAS.md.
