# Mina do lago no jogo (código)

História, lugar, pessoas e interior **aprovados pelo usuário em 30/12**. Primeiro, juntar o projeto atual a esta branch (o coordenador já faz).
Leia `docs/agentes/resumos/mina_do_lago.md` e `mina_do_lago_arte.md` (listas "Para código" e tabela de posições certas).
1. Posições certas em `mina_do_lago.json` e `events.json`. 2. `MineInterior`, `MineLaje` e `MineSite` por dado, com duas minas; marcas `lago_*`.
3. Mapa: córrego, colisão, clareira (`gen_continent.py`); mancha no lago pela mina mais perto. 4. Roupas dos visitantes: use `look.pecas`
(lista de peças que não são item; já existe em `VillagerNpc.look_of`), sem criar itens; a rainha precisa vestir o aro. 5. **Volta grande de cima
estava comprida e vazia**: pôr um inimigo diferente e uma pista do velho rei (texto curto, provisório) antes do baú.
6. Testes do caminho inteiro, sem `goto`, nos 4 finais; mina de Brasa idêntica (161 OK). 7. Ligar em `_ativas.json` só quando tudo passar.
