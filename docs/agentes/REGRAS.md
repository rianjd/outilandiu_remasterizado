# Regras comuns dos agentes (Outilandiu, Godot 4.6.3)

Você é um de vários agentes rodando ao mesmo tempo. O coordenador junta tudo no final por merge do git.

## Onde trabalhar
- Sua cópia do projeto: `/home/cda/.cache/outilandiu-agentes/<SEU NOME>` (branch com o seu nome; o commit "base dos agentes" é o ponto de partida).
- **O `cd` NÃO fica entre chamadas.** Comece TODO comando Bash com `cd /home/cda/.cache/outilandiu-agentes/<SEU NOME> && …`, e use caminhos absolutos da SUA cópia em Read/Edit/Write.
- **Nunca escreva em `/home/cda/Projects/rian/outilandiu`** (projeto do usuário, com o editor aberto) nem na cópia de outro agente.
- Rascunhos, prévias e prints: `/tmp/claude-1000/agents/<SEU NOME>/` (é RAM: nada de arquivo gigante).
- Faça commit na sua cópia a cada parte pronta: `git add -A && git -c user.name=agente -c user.email=agente@local commit -qm "…"`. Nada de push.
- Não rode `graphify update` (o coordenador roda no fim). `graphify query "…"` antes de procurar no código é regra do projeto e economiza leitura.

## Proibido
- Abrir outros agentes, publicar Artifact/Docs, mandar e-mail, usar a internet, perguntar ao usuário (decida, e anote a decisão no relatório).
- Ler `~/Downloads` ou qualquer pasta fora do projeto e do seu rascunho: tem documento pessoal. Toda arte-fonte já está em `assets_src/` e `images/`.
- Tocar em `~/.local/share/godot/app_userdata` (saves do usuário). O `rodar.sh` já usa uma pasta de saves sua.
- `pkill`, `killall`, `pgrep -f`; parar processo que não é seu; fechar o editor do Godot.
- Editar `data/dialogue`, `data/npcs`, `data/quests` e `docs/lore`: são de outra IA. Precisa de fala/dado novo? Escreva o pedido no relatório (ou em `docs/prompts/` se for longo). Exceção: `data/npcs/tharion.json`, que é gerado por `tools/gen_tharion_npcs.py`.
- Sobrescrever `audio/world/chop.wav` (o erro de importação dele é antigo: ignore).
- Export web.

## Rodar coisas (máquina com pouca RAM: tudo pesado vai pela fila)
`/tmp/claude-1000/s/294480001595/scratchpad/orq/rodar.sh smoke | import | mundo | shots "nome,x,y;…" | cena res://…` — de dentro da sua cópia, com `timeout: 600000` no Bash.
- `smoke`: ~25 s. A base tem **450 OK**. A única falha que já existia é a intermitente "npcs: ao se cruzarem não tremem" (~1 em 3). Qualquer outra é sua.
- `mundo`: gera o continente, os NPCs de Tharion e importa (~2-3 min). Só quem mexe no gerador precisa.
- `shots`: prints do jogo de verdade; olhe com Read. Coordenadas em px do mundo (tile = 16).
- "FILA CHEIA": faça outra parte e tente depois. Nunca chame o Godot por fora do `rodar.sh`.
- Python: `.venv/bin/python` (numpy, scipy, PIL).

## Código
- **"sem if, sem gambiarra, sem exceção"**: conserte a causa com UMA regra que valha para todos, não um caso especial. Apague o código que a regra nova torna inútil.
- Imite o estilo em volta: comentários curtos em português, sem arquivo novo se um existente serve.
- Mecânica nova: antes, decida o que ela grava em `WorldMemory`/`NpcManager.record_event` e `PlayerLog`, e como os NPCs ficam sabendo e reagem. O mundo NÃO avança com o jogo fechado.
- Teste novo no `tests/smoke.gd`: uma função própria e uma linha de chamada (outros agentes mexem no mesmo arquivo; não reformate nada).

## Arte (leia `docs/ARTE.md` antes)
- **Nunca do zero**: recorte, componha ou recolora arte que já existe no projeto. Diga de onde veio cada parte e o que você precisou inventar.
- Top-down 3/4, **sem contorno escuro**, cor chapada, paleta do pack, luz em cima/esquerda. Escala: humano ~30 px.
- Telhado só em cor de material (barro, madeira, ardósia): nada de azul/amarelo/roxo; casa nunca monocromática.
- Geometria exata: meça em pixels antes de dizer que alinhou.
- Ferramentas: PIL/numpy. Skill codixel (`~/.claude/skills/codixel`): SÓ para personagem, criatura, animação e efeito. Cenário, tiles, casas, interiores, ícones e UI: NÃO invocar nem ler o SKILL.md. Prévia antes, sempre.
- Olhe TODA imagem que gerar (Read), em 1x e ampliada, ao lado de um recorte do pack, e conserte o que ver de errado antes de entregar.
- Arte nova só entra no jogo depois do OK do usuário. Na sua cópia pode gerar, mas em commit separado, com a mensagem começando por `ARTE:`.
- **Casa (o sprite inteiro) nunca fica sobre rua, caminho, muro ou água.** Pedra de calçamento só dentro de vila; ladrilho só dentro das muralhas de Tharion.
- O corpo do anão é ajustado à mão: nunca gerar de novo.

## Não entrar em loop
- Mesma abordagem falhou 3 vezes: pare, escreva a causa provável em uma frase e mude de caminho, ou entregue o que tem dizendo o que faltou.
- Não refine sem critério: cada rodada tem de melhorar um número ou um defeito que você nomeou.
- Orçamento: ~150 chamadas de ferramenta. Passou de 200, feche o que está pronto e relate.
- Um agente vigia lê sua transcrição e pode te avisar de um loop. Leve a sério: diga o que vai mudar, e mude.

## Relatório final (é a sua última mensagem; só o coordenador lê; português; até 30 linhas)
1. O que ficou pronto (com números). 2. Como você conferiu (saída do smoke, prints com caminho completo). 3. O que NÃO ficou pronto, defeito conhecido ou não testado: seja franco. 4. Decisões que tomou. 5. `git diff --stat` da base até o fim, sem graphify-out. 6. Arte que espera aprovação (caminho completo da prévia).
