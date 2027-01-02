# Começo de Porto do Sal: "Rede por um banco" (01/01/2027, não testado no jogo)

## Pronto
- `data/quests/comeco_porto_sal.json` (id pela vila `porto_sal`; 43 tópicos). NÃO está em `_ativas.json`.
- 13 fatos `porto_sal_*` em `facts.json`; 3 curiosidades em `descobertas.json`. Nenhum morador mudou.
- `check_dialogos.py` = 0 (também com a missão ligada só para conferir). Godot não rodado.
- Passos: barco (luta) | longe -> rede (pedido da Selma) | longe_rede -> estrada -> capital -> fim_aceita | fim_recusa.
- Aceita: 2 dias depois, ponto `fardo_aberto` no cais (`while: sempre`), armas; reações de Selma, Talon, Mika, Aren. Recusa: 3 dias, o casaco.

## Lugares (off de `porto_sal`, CHUTADOS pela grade de água: a costa fica a leste)
- `barco` [464, 72] (gatilho em [416, 96], raio 260), `cesto` [416, 136], `cais` [400, 200].
- Tharion: `capital` [0, 56], `barraca` [64, 88] (conferir que é perto do Aren, `tharion_barraca_6`).

## Arte que falta
- Barco COM banco à vista e barco no lugar (`barco_seco` existe em `images/world/comecos`, mas nenhum ponto o põe de cenário).
- `fardo` (amarrado) e `fardo_aberto` (com lâminas): compor.
- `rede_rasgada` e `cesto_peixes` já existem.

## Código que falta
- Id em `_ativas.json`; `Rebirth` limpar `comeco_porto_sal_*`; testes de chamada/marcas/smoke-missoes.
- `peca` nos pontos: conferir se aparece (no começo de Velmora não era lida); sem barco no chão a cena não se entende.
- Testar: 3 `caranguejo_comum` no `barco` são mansos (`beliscao`) e fogem espalhando; ver se dá para matar sem correr atrás e se não caem na água.
- `when` com `world_flag` + `flag_dias_min` num ponto (`fardo_aberto`): conferir em jogo.

## Propostas de fato novo (a confirmar)
- Soren já viu caranguejo tomar um barco assim. Aren mandou recado antes, oferecendo a rede.
- Aceita: um sujeito busca o fardo de noite; Talon amarra longe. Recusa: Bruma compra o casaco.
