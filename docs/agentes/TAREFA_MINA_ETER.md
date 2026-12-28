# Tarefa (codigo): ligar o Éter na mina de Brasa
Cópia: `~/.cache/outilandiu-agentes/colisoes`, branch `mina_junta` (textos e arte já juntos; mina 104/0, smoke-missoes 108/0, dados 0 antes da arte). Arte e textos APROVADOS pelo usuário em 28/12.
Ler só: `docs/agentes/REGRAS.md`, `docs/agentes/resumos/arte_mina_eter.md` (tempos, âncoras, lugares), o fim de `docs/agentes/resumos/ficha_mina_eter.md`.

1. **Laje e fio d'água** no corredor, com o brilho; ponto novo (2127, 1211) para "Pôr a mão na laje".
2. **Morcego:** toca uma vez, na primeira vez que o jogador chega perto da laje. No fim ele SOME no escuro, não vira inimigo (decidido). Fica gravado para não repetir ao carregar.
3. **Clarão na mão** em `fechar_laje` e `selar_portao`; no quadro `sai` a laje começa a fechar ou a porta a descer. Anão: usar a mão de `idle`.
4. **Porta da entrada descendo:** não há desenho do meio. Fazer a `mina_selada` descer deslizando por trás do vão, sem arte nova.
5. PlayerLog grava que canalizou (missão, lugar). NÃO ensina feitiço: magia só com grimório.
6. Laje fechada e porta selada continuam assim ao salvar e carregar; save antigo com a mina já resolvida abre certo.
7. Testes em `tests/mina_missao.gd`: final pelo `fechar_doran`, o mesmo com a Brida morta antes da decisão, entrega do mapa (Tomé e Brida; quem já tem mapa), as manchas no mapa, e os pontos 1 a 6.
Regra: tudo por dado (JSON), sem `if` por missão, sem exceção, sem gambiarra.
Fim: `mina`, `smoke-missoes`, `memoria`, `smoke-conversa`, `check_dados` (passa de 100 s: em segundo plano), capturas reais da laje, do morcego e do clarão em `previas/mina_eter/jogo/`, commit local e resumo curto.
