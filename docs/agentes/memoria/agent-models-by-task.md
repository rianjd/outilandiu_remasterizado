---
name: agent-models-by-task
description: cada agente roda no modelo do seu trabalho (2026-12-25) - arte Opus, codigo e historia Sonnet, apoio Haiku; coordenador Opus revisa tudo
metadata:
  type: feedback
---

Usar os agentes de `.claude/agents/`: `arte` (Opus: animação, criatura, arte, efeito), `codigo` (Sonnet: código comum, tabelas, testes), `historia` (Sonnet: falas, missões, lore), `apoio` (Haiku: conferência e trabalho repetitivo). Dividir a tarefa entre eles por parte; o topo de cada `docs/agentes/TAREFA_*.md` diz quem faz o quê.

**Why:** em 2026-12-25 dois agentes Opus bateram no limite de 5 horas; o usuário aprovou a divisão e disse "não quero perder a qualidade de nada, só economizar".

**How to apply:** se o tipo do agente não aparecer na sessão, usar general-purpose com `model` e mandar ler o arquivo do agente. Revisar o trabalho dos modelos menores antes de mostrar; o que não sair bom volta para o Opus. Continua o limite de [[one-agent-at-a-time]].
