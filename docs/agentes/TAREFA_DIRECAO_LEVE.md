# Direção leve (pedido de 28/12, depois de ele jogar a mina)
Regra: memória `light-direction`. Mina de Brasa = primeira missão do humano e introdução ao Éter.

## Apurado
- `QuestJournal.gd` só mostra título, texto do nó e objetivos visíveis. `QuestSystem` já tem `hint_for`/`set_hint` e `search_areas` (mancha no mapa para quem a missão citou), mas o mapa (tecla M) é o item `MAPA`, comprado em loja: sem ele, "Você não tem um mapa." Por isso ele não viu mancha nenhuma.
- Não existe tutorial de teclas.
- `monolito_fluxo` (combate_mina, spot `fundo`) só fala; é opcional e nada acontece com o jogador.

## Partes (uma por agente)
1. **Pensamento no diário (`codigo`)**: cada anotação ou objetivo visível pode ter `pensamento` (lista por `when`, a primeira que vale). Sinal de "+" no diário e no canto da tela; clique ou tecla abre e fecha. Fechado por padrão. Some quando o passo se cumpre. Grava no PlayerLog que abriu.
2. **Teclas na hora (`codigo`)**: tabela por dado (gatilho, tecla lida do InputMap, texto). Uma por vez, pequena, no rodapé; some quando a tecla é usada; nunca repete; desliga nas opções. Gatilhos: andar, falar, primeira anotação (diário), primeiro mapa, primeiro item (inventário), primeira arma (equipar), primeiro inimigo perto (atacar e esquivar), primeira ferida (poção, comer), primeira magia.
3. **Mapa cedo (`historia` + `codigo`)**: Brida risca um mapa e entrega na primeira conversa sobre a mina; mancha "mais ou menos aqui" para Tomé, Osvaldo e a mina.
4. **Mina ensina o Éter (`historia`, com OK dele)**: o jogador entende vivendo, em três momentos (vê, sente, usa).
5. **Pensamentos da mina (`historia`, com OK dele)**, depois das missões já prontas (Ravendell, Forte Rubro).
