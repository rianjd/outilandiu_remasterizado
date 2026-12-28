## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- When graphify-out/graph.json exists, run `graphify query "<question>"` before your first grep, search or source-file read for a codebase question, and put this rule in every subagent prompt that explores code. Read raw files only for lines the graph or an earlier read already located. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
- A committed graphify-out/graph.json is rewritten whole on every build, so a large diff to it in a pull request is expected. Do not flag it as churn or suggest skipping the graph rebuild or its hooks.

## Regras do usuário

As regras e preferências que o usuário deu ao Claude estão em `docs/agentes/memoria/` (índice: `docs/agentes/memoria/MEMORY.md`). É uma cópia da memória do Claude, que não viaja com o git.

- No começo da sessão, leia o índice; abra a regra inteira quando o assunto aparecer.
- Regra nova ou mudada: grave na memória e atualize a cópia aqui no próximo commit. Se as duas divergirem, vale a mais recente.
- O repositório é público: nada de senha, e-mail ou dado pessoal na cópia.
- O grafo do graphify não tem o código do jogo (não lê `.gd`): para GDScript, use `python tools/indice_codigo.py busca <palavras>`; `graphify` só para Python e documentos.
- Regras dos agentes: `docs/agentes/REGRAS.md`. O que cada um deixou para o próximo: `docs/agentes/resumos/`. Onde o trabalho parou: `docs/agentes/resumos/coordenador.md` (chat novo começa por ele), depois `TODO.md`.
