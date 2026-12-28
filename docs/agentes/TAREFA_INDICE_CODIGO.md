# ÍNDICE DO CÓDIGO DO JOGO (usuário, 2026-12-28)
**Quem faz:** `codigo` (Sonnet). **Fila:** entra assim que a otimização terminar.

**Por quê:** o graphify instalado (0.9.95) não lê GDScript: dos 4.671 itens do grafo, nenhum é `.gd`. O agente consulta, não acha nada do jogo e abre arquivos inteiros (só `NpcManager.gd` são uns 39 mil tokens). O índice diz em que arquivo e linha está cada coisa, para ler só o trecho.

## O que fazer
1. `tools/indice_codigo.py`, só biblioteca padrão, sem IA e sem rodar o Godot. Lê os `.gd` de `autoloads`, `configs`, `scenes`, `scripts` e `ui` (fora `addons`) e grava em `docs/indice/`. Funciona igual em Windows e Linux: caminho com `/`, UTF-8, fim de linha `\n`, ordem fixa.
2. Para cada arquivo: caminho, número de linhas, o que é (o comentário do topo ou o `class_name`), sinais, e cada função com a linha inicial e final, a assinatura e o comentário que já existe em cima ou ao lado. Funções triviais (`_ready`, getters de uma linha) ficam juntas em uma linha só. Função sem comentário sai só com a assinatura: não inventar descrição.
3. Um arquivo por assunto, pela pasta, com no máximo uns 4 mil tokens (15 KB) cada; passou disso, divide. `docs/indice/README.md` com menos de 1 mil tokens: uma linha por assunto, dizendo o que procurar em cada um.
4. Busca direta: `python tools/indice_codigo.py busca <palavras>` mostra até 20 linhas `arquivo:linha função — comentário`, sem abrir o índice. Ignora maiúsculas e acentos e separa `CamelCase` e `snake_case`. É o caminho principal dos agentes.
5. Nunca desatualizado: a `busca` confere o que mudou (tamanho e data, ou hash) e refaz o necessário antes de responder. `--confere` sai com erro se `docs/indice/` não bate com o código.
6. JSON de `data/` fica fora, menos uma lista curta: arquivo, para que serve (se o próprio arquivo disser) e quem o lê no código.

## Não fazer
- Mudar `.gd`, mexer nos hooks do graphify ou em `CLAUDE.md`. No relatório, proponha o texto que troca a regra do graphify em `REGRAS.md` para o código do jogo.

## Conferir
- Teste do script com um `.gd` pequeno de exemplo: função estática, função em classe interna, assinatura em várias linhas, comentário em cima e ao lado.
- Dez perguntas reais (ex.: onde nasce inimigo, quem monta o chunk, onde a pergunta entra no menu de conversa, quem grava o save, onde se calcula o dano): a resposta certa tem de estar entre as 5 primeiras linhas. Mostre a tabela com os erros.
- Tempo da `busca` abaixo de 1 segundo com o índice em dia, e o tamanho de cada arquivo gerado.
