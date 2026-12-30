# Portões de Tharion (codigo; falas provisórias, `historia` revê)
Pedido do usuário (30/12). Mecânica por dado: `data/world/portoes.json`, qualquer cidade murada pode ter.
- Toda entrada de Tharion tem **sempre** guardas dos dois lados (número por lado no dado; hoje 1 por lado), dia e noite, em turnos, sem surgir nem sumir na tela (`CONTINUIDADE.md`). Morto o guarda, outro assume no turno seguinte.
- **Pedir para entrar é obrigatório**, numa conversa curta: uma fala e uma opção (aprovado). Sem permissão, uma barreira invisível segura o jogador na linha do portão; ao encostar, o guarda chama. Só o jogador é barrado: moradores, carroça e bichos passam.
- **Ao entrar, todas as armas ficam no portão**: as da mão e as da mochila, com qualidade e encaixes intactos, guardadas no save. Voltam sozinhas em qualquer saída, para o mesmo lugar em que estavam. Grimório, escudo e ferramenta que não é arma ficam; o machado é arma e fica no portão (avisar na fala).
- Com a licença da guilda (marca `licenca_aventureiro`, `TAREFA_GUILDA.md`): passa direto, armado.
- Log e memória primeiro (`memoria/mechanics-log-matrix-first.md`): pediu, entrou, foi barrado, armas guardadas e devolvidas; o que os guardas lembram. Crime em Tharion segue as regras que já existem.
- Casos que não podem falhar: chegar de carroça (desce **do lado de fora**), save antigo já dentro da cidade (nada é tomado até sair), carregar save dentro, morrer dentro (armas entram na herança como hoje), teleporte do F1, entrar por qualquer portão e sair por outro, mochila cheia na volta, as cenas da mina do lago dentro da cidade.
- Testes para cada caso acima e foto dos portões. Entra depois da branch `continuidade`.
