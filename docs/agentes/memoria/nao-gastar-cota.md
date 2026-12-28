---
name: nao-gastar-cota
description: Gastar o mínimo de tokens; aprovado vai direto para o jogo, sem reler código, repetir testes ou gerar prévia extra
metadata:
  type: feedback
---

Economizar cota é prioridade. Quando algo já está aprovado e o agente relatou os testes passando, juntar direto na `main` local (com a aprovação que ele já deu), sem reler o código inteiro, sem repetir testes e sem abrir várias imagens.

**Why:** em 2026-12-25 ele reclamou: "já gastou 30% da cota e é só colocar no jogo", "você enrola e gasta MUITO token à toa". Eu tinha relido todo o código das mortes e repetido testes que o agente já tinha passado.

**How to apply:**
- Revisão curta: relatório do agente, no máximo uma imagem. Só ir ao código se um teste falhou ou algo parece errado.
- Pedir ao agente relatório curto, sem vídeo nem prévia extra, a não ser que ele peça. Arte nova continua com uma prévia antes.
- Saída de comando sempre cortada; nunca despejar diff ou lista grande no contexto.
- Mensagens curtas; não abrir agente sem necessidade.
- Isto vale acima da revisão completa descrita em [[agent-models-by-task]]. Ver também [[chat-stays-free]] e [[no-agent-output-relay]].
