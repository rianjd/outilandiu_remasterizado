# Conversa de quem está em missão (29/12)

Pronto:
- `DialogueFlow.missoes_dele(npc, ctx)`: missões ativas em que ele é ator (`NpcManager.ator_de`) ou tem tópico a oferecer. Abertura, menu e devolução perguntam só a ela.
- Em missão: tópicos da missão, entregar/recado, "Sabe onde está X?" de gente da missão, dúvida que é da missão (`sobre` da missão ou fato que ela usa), apresentar-se (`my_name`), leis da vila e serviço. Abertura puxa só chamada, missão, socorro e promessa. Sem devolução; resposta de tabela só se ele perguntou.
- Cova: esperas de 72 h para 16 h (espera_nome, inventado, lisa). `chega_*` intacto.

Testes: `python3 -B tools/testes.py cova chamada mina smoke-npcs smoke-missoes`
cova 314/0, chamada 30/0, mina 161/0, smoke-npcs 80/0, smoke-missoes 114/0. Sem a regra, chamada 26/4.
Teste novo: `_em_missao` em tests/chamada_regras.gd (cova e mina). Exemplos: linhas EXEMPLO da saída.

Falta / saber:
- Não jogado na tela pelo dono.
- "o que faz" não tem tópico próprio; só o nome (`my_name`).
- A cova imprime um SCRIPT ERROR `get_height` em null (teste passa); não investigado.
- Em tests/*.gd, erro de parse deixa o Godot parado até o TIMEOUT de 600 s.
