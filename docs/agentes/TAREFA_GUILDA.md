# Guilda de aventureiros e a mina por acaso (historia, depois codigo; arte só se faltar a placa)
Pedido do usuário (30/12). Vem depois de `TAREFA_COMECOS_MOTIVO.md` e `TAREFA_PORTAO_THARION.md`.
- **Guilda em Tharion:** usar um prédio que já existe, com placa própria, balcão e gente (1 responsável e 2 ou 3 frequentadores com falas).
- Acabado o começo do jogador (`comeco_feito`), a pessoa da guilda **aparece com "?"** e oferece a licença: cuidar de uns monstros perto do lago. Sem começo feito, ela conversa e não oferece.
- **Missão da licença** (tipo favor/checklist, curta): bichos criados pela missão, na área da mina do lago, no nível de quem está começando. O jogador vai até o portão com as armas devolvidas. Volta e recebe a licença: item ou papel no diário, marca `licenca_aventureiro`, e o portão passa a deixar entrar armado. Os guardas reagem à licença.
- **A mina do lago vira descoberta:** muda o `tipo`, sai a chamada que manda para lá, e ela começa ao chegar perto (já existe `lago_achado`). Os monstros ficam num ponto de onde a boca da mina ou a luz se vê sem ninguém apontar. Os comentários da cidade sobre a água ficam só como clima. Ninguém da guilda cita a mina antes.
- Quem achar a mina antes da licença não trava. Save com a mina em andamento continua.
- História para o usuário aprovar em 6 linhas antes do código.
