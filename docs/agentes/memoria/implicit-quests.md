---
name: implicit-quests
description: Missões devem ser implícitas — NPC comenta de passagem, diário sem lista de tarefas, jogador descobre sozinho
metadata:
  type: feedback
---
Missões são implícitas: o NPC solta UMA fala de passagem (ex.: Brida comenta a mina e Osvaldo), sem tutorial nem lista de passos; o jogador explora se quiser. Diário = anotações do jogador; opcionais escondidos até feitos (código já faz isso no QuestJournal).

**Why:** usuário rejeitou o diário de sombras_mina com 7 objetivos "(opcional)" — "o jogador vai querer explorar algo que ele nem se interessa".
**How to apply:** em prompts para a IA de missões e em qualquer UI de missão, nunca expor caminhos/soluções. Regra escrita em docs/prompts/ia_missao_implicita.md. Ver [[npc-system-split]].

**2026-12-25:** missão normalmente não começa em diálogo. Ver algo já é descobrir (aviso e anotação em dúvida); dali o jogador comenta ou pergunta, alguém liga a uma lenda, e a missão começa no lugar, por curiosidade. Ocasional, nem toda corrente no mesmo formato. Toda missão começa simples e em algum ponto encosta no Fluxo, mesmo que de lado. Detalhes em `docs/agentes/TAREFA_DESCOBERTAS.md`.
O usuário chama isso de **missões dúvida**: começam por 1 a 3 anotações até o começo da missão. As primeiras missões de cada povo e cidade são todas assim, inclusive a mina de Brasa ajustada. Lista e regras em `docs/agentes/TAREFA_MISSOES_DUVIDA.md`.
