# Direção leve, parte 1: pensamento no diário (branch `direcao`)

## Pronto
"+" no diário (J) e no quadro do canto; tecla H (ação `pensamento`, Player._set_keys). Fechado por padrão;
texto novo (passo ou progresso) volta fechado; não vai para o save. Abrir grava `pensamento` no PlayerLog
({quest, node[, obj]} ou {ref}); não vira notícia e nenhum NPC reage.

## Formato do dado (para quem for escrever os textos)
`pensamentos` num nó da missão, num objetivo, ou numa anotação de data/world/descobertas.json:

    "pensamentos": [
      {"when": {"quest_not_obj": {"sombras_mina": ["osvaldo"]}}, "text": "..."},
      {"text": "sem when = sempre vale"}
    ]

`when` usa as condições das falas (DialogueRules, inclusive quest_*, knows, hour_*). Vale o primeiro que
passa; nenhum = sem "+". Objetivo cumprido ou escondido não mostra pensamento (o do nó aparece sempre:
não citar caminho escondido nele).

## Onde
- `QuestSystem.pensamento(qid, fonte)`; `scenes/ui/QuestJournal.gd` (seção Pensamentos).
- Cor "pensamento" em data/ui/folhas.json; `Folha.italico()`.
- Teste: `tests/mina_missao.gd` `_pensamentos` (roda por último: mexe na posição do jogador).

## Falta
- Texto de `mina_encontrada` (sem pensamento até aprovação) e das outras missões.
- Texto 2 de `ouvir_brida` diz que Tomé está na roça: só é verdade 06:30-11:30 e 13:00-17:30.
- Partes 2 a 5 de docs/agentes/TAREFA_DIRECAO_LEVE.md.
- smoke-missoes: 3 falhas "memória:" que já existiam sem esta mudança.

Testes: `python3 -B tools/testes.py mina smoke-missoes`. Prévia: ../previas/direcao/pensamento.png

# Parte 2: avisos de tecla (branch `teclas`)
Pronto: `data/ui/teclas.json` (tabela) + `scenes/ui/AvisoTeclas.gd` (posto no World). Um por vez no
rodapé, 12 s, no máximo 2 vezes; some ao usar. Gatilhos são funções nomeadas em `_gatilhos`.
Grava `aviso_tecla:id` e `ensinou:id` nas tags do PlayerLog (já vão no save); sem notícia nem reação.
Save antigo: nível >= 4 não recebe nada; abaixo disso, pula o que o `ja_fez` acusa.
Opção "Avisos de tecla" (Settings.avisos_tecla). Z/Q trocaram de ordem em Player (aparece Q, como na HUD).

Não existe tela de inventário no jogo: só "Equipamento" no menu de pausa (aviso "Esc Equipamento",
que só some ao equipar ou em 12 s). Falta: decidir se o inventário será criado.

Testes: `python3 -B tools/testes.py teclas mina smoke-missoes`. Fotos:
`xvfb-run -a ... res://tests/TeclasRegras.tscn -- --saves-dir=<p> --fotos=<p>` (--rendering-driver opengl3).
Prévia: ../previas/direcao/teclas.png
