# FADA DE NATUREZA: gerar as folhas (cor B aprovada pelo usuário em 25/12)
**Quem faz:** `codigo` (Sonnet). A arte já está aprovada: `previas/fada_natureza/fada_natureza_v3.png`, opção B (cabelo cor de flor, duas folhas de cada lado). Não mude o desenho.
Cópia: `C:/Users/rianj/.cache/outilandiu-agentes/efeitos` (branch `especiais`, 412a4ff). Ela tem trabalho sem commit que NÃO se desfaz: os ícones da tecla E (25 PNG, `HUD.gd`, `Especial.gd`, `especial_regras.gd`, `ESPECIAIS.md`), já testados.

## Já feito
- `tools/sprites/chibi.py`: `COMUNS`, `elementos(sid)`, cor `natureza`, `fairy_folhas`; os outros geradores usam `C.elementos(sid)`. Só a fada ganhou o elemento.
- `linha_nova.py`: aceita a ação `death` (uma linha só). **Falta corrigir:** o valor de reserva está com 10 fps, e a queda nas folhas é 8.
- `previas/fada_natureza/gera.py <estágio>`: copia as folhas de terra com o nome `_natureza` e refaz as linhas. **Falta** incluir `death` na lista de ações. Nenhuma folha de natureza foi gerada ainda.
- Conferência (`conf.py`, refazendo a de terra, estágio 1): freia, especial e hurt idênticas; idle, walk, dash e cast diferem em 1 ou 2 px; **run 380 px, attack 62 e death 440 (mais 214 na asa libélula)**.

## Falta
1. Descobrir por que run, attack e death diferem da folha de terra que está no jogo (quais quadros, o que muda) e deixar a de natureza igual à do jogo nesse ponto. Não mexer nas folhas de terra, fogo, água e ar.
2. Gerar os 3 estágios com as 4 asas (12 folhas de asa e 3 de corpo). Partes ao mesmo tempo, uma por estágio.
3. `--import`, `res://tools/sprites/BakeBreath.tscn`, `--import`.
4. Conferir: `anim_check.py` com filtro na fada; prancha de quadros da natureza ao lado da de terra, nas 8 direções, corrida, golpe e queda inclusive; por script, nenhuma cor de cabelo da terra sobrou. As asas altas cortadas na célula são defeito antigo de todas as fadas: não é desta tarefa.
5. **Não abrir a escolha de natureza na criação de personagem:** ela depende do feitiço básico, que vem com `TAREFA_MAGIAS.md`. Teste: a fada carrega o corpo de natureza nos 3 estágios quando o elemento é esse.
6. EspecialRegras, EfeitosRegras e Smoke completos.

Entregar a prancha e PARAR. O commit (ícones e fada juntos) é do coordenador, depois do OK do usuário.
