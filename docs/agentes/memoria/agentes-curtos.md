---
name: agentes-curtos
description: Economia medida em 2026-12-28 - agente curto com resumo no fim, menos passos, uma folha de imagem por rodada, chat novo por assunto
metadata:
  type: feedback
---

O maior gasto é reler a própria conversa a cada passo, não ler arquivo. Regras aprovadas pelo usuário em 2026-12-28:

1. **Agente curto:** uma tarefa pequena por agente (uma cidade, dois ou três monstros, um conserto). Perto de 100 mil tokens de conversa, ele grava `docs/agentes/resumos/<assunto>.md` (até 40 linhas) e termina; outro continua lendo só o resumo.
2. **Menos passos:** juntar comandos; um script roda todos os testes e mostra só o resultado.
3. **Menos imagens:** uma folha só, reduzida, por rodada.
4. **Chat novo a cada assunto,** depois que os agentes ligados ao chat terminarem. Avisar o usuário quando for a hora.

**Why:** medido em 2026-12-28: a otimização leu 204 mil tokens novos e releu 13,8 milhões em 103 passos; o chat releu 7,2 milhões. Ele pediu para gravar e aplicar o mais rápido possível.

**How to apply:** no pedido de cada agente, dizer o tamanho da tarefa, o que ler e o que NÃO ler. Continuar um agente já aberto só se a conversa dele for pequena. Isto troca a ideia de juntar o assunto inteiro num agente só, de [[one-agent-at-a-time]]. O graphify não lê GDScript: código do jogo se procura com `python tools/indice_codigo.py busca <palavras>`. Ver [[nao-gastar-cota]] e [[chat-stays-free]].
