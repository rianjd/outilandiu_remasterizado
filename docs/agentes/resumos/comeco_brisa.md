# Começo de Brisa: "Pegadas curtas" (escrito em 01/01/2027, não testado no jogo)

## Pronto
- `data/quests/comeco_brisa.json` (10 nós, 76 tópicos); id em `_ativas.json`; 23 fatos `brisa_*` em `facts.json`; 4 curiosidades `brisa_*` em `descobertas.json`.
- `check_dialogos.py` = 0; `check_dados.py` só os 3 avisos conhecidos. Godot e `tools/testes.py` NÃO rodados.
- Passos: mudas (solta o Bael) -> galpao (pedido) | longe (chegou a Tharion) -> capital (Flora) -> leva_encosta | leva_beira -> plantar -> fica_* (sai entre 4h e 5h30, após 18 h) -> encosta | beira.
- Flora começa a missão (`longe`) para quem foi direto. A frase "na beira não tem laço" está na fala dela antes da escolha.
- Voltas (dias após o fim): encosta: Zeph e Flora 1, Suri e Celina 2, Bael 3, Cinza 8 (manca). Beira: Zeph e Flora 1, Suri e Celina 2, Cinza 3, Bael 4.
- Carvão é opcional: toco na encosta + Bael no galpão; se ele deixar contar, Zeph comenta.

## Para o agente de código ligar
- Posições `places` (off de `brisa`) CHUTADAS: mudas [980,-200], pegadas, laco_vazio, laco [1160,-420], galpao [470,640] (perto da casa de fazenda b15), beira [960,120], encosta [1500,-700]. Conferir chão livre e que "encosta" seja encosta.
- Bael: agenda leva-o de Tharion para `laco` quando a missão começa na conversa. Conferir que ele não surge na tela, que anda (não pula) para o galpão depois de solto e para `beira` em `fica_beira`, e que volta a Tharion sem sumir na frente do jogador.
- `peca` (muda_torta, muda_reta, laco) ainda não é lido por ninguém: sem isso os pontos não têm desenho.
- Javali: `spawn_enemy` de 2 `javali_comum` em `fica_encosta`, opcional; some o nó, conferir se os bichos ficam.
- `QuestSystem.env_for` com `player_village`, e então `"player_village": ["brisa"]` em `chamada.quando` e no trigger (hoje só a espécie).
- `Rebirth`: limpar `comeco_brisa*` e a missão `done`.
- Testes: incluir comeco_brisa em chamada/marcas/smoke-missoes.

## Fatos novos do mundo (aceitar ou recusar)
- Bael fez carvão quando moço; compra saco com a Flora toda primavera.
- Muda amarrada amanhece solta e virada.
- Não mexe na ficha longa `ficha_brisa.md` (mesmo título): este começo a substituiria.
