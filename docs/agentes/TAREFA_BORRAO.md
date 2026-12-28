# BORRÃO DE MOVIMENTO no lugar dos riscos da tela (usuário, 2026-12-28)
**Quem faz:** `arte` (Opus). "ao inves de riscos usar algum blur de movimento."
Leia só: `REGRAS.md`, `scenes/effects/Vento.gd`, `scenes/effects/vento.gdshader`, `_passa_tela` em `scenes/effects/Efeitos.gd` e a parte de vento de `data/world/efeitos.json`.

1. Tirar os riscos da borda da tela, na corrida e no dash, e o código que ficar sem uso.
2. No lugar, um borrão leve na direção do movimento, só na borda da tela: o jogador, a luta e o centro ficam nítidos. Quase nada na corrida, mais claro no dash; entra e sai macio, sem saltar ao virar.
3. Leve: o PC do trabalho tem placa fraca. No máximo umas 5 leituras de tela por pixel, nada quando parado, e medir o tempo de quadro com e sem.
4. Poeira, fumaça, freada, tremida e corpo branco no golpe foram aprovados: não mudam. A opção de tremida em zero também desliga o borrão.

**Entregar e PARAR para o OK:** um vídeo curto com corrida, virada, parada e dash, hoje e depois, e o tempo de quadro. `EfeitosRegras` sem falha.
