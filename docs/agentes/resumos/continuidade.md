# Continuidade dos moradores (branch `continuidade`)
Pronto:
- `scripts/npc/Paradeiro.gd` (onde cada um está), `NpcManager._cria/monta_cena/recolhe/fora_da_vista`, `VillagerNpc.poe`; números em `data/world/paradeiro.json`; `docs/systems/CONTINUIDADE.md`.
- `recent_exit`, `come_out_from`, `approach_from` saíram. Save antigo abre (sem `world_flags.paradeiro`).
- Parte `continuidade` 11/11: Brasa, 0 nascimentos e 0 sumiços na tela (antes: 4 nascimentos na mesma caminhada).
- Tharion (ms por quadro, sem tela): antes mediana 3,8, p95 6-7, 13-15 moradores; depois 3,9-4,4, p95 9-10, 16-21 moradores.
Falta / atenção:
- Morto por acontecimento à vista fica parado até sair da tela.
- Nada foi visto com janela (só medido).
- A cena agora vem povoada logo depois de um teleporte: teste que ataca perto da praça acerta a guarda (ver `smoke.gd`, combate de NPC).
- As rotinas novas (`TAREFA_ROTINAS.md`) vêm em cima disto: agenda nova precisa de "from" no bloco para a caminhada valer.
Comandos: `python3 -B tools/testes.py continuidade`; `--medir` na cena faz só a caminhada e Tharion.


## Conferência de 01/01 (regressões fechadas, pode juntar)
- 0 falhas: carroca 56, favores 59, continuidade 11, mina-lago 86, mina 161, marcas 36, smoke-mundo 95, capital 60, portoes 38,
  chamada 48, amanda 292, cova 322, mundo 70, rubro 189, smoke-missoes 114, smoke-npcs 79, curiosidade 24.
- Iguais sem a mudança: criaturas 241/4 (sem a mudança: 239/6), smoke-memoria 72/1.
- Carroça: na partida o carroceiro usa `tira_de_cena` (o nó vira o do assento). `recolhe` o deixava andando E sentado.
- `tests/favores.gd` era instável: outra dica na tela decidia se o prêmio já tinha saído; o teste agora para o AvisoTeclas.
- Não rodado depois da mudança: colisoes, quedas, dados, combate e as demais partes smoke; nada visto com janela.
- Risco aberto (sem teste falhando): `Paradeiro._anda` anda em linha reta se `NavService.path` não cobre os pontos.
