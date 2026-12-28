# Índice do código (.gd)
Pronto. Tarefa: docs/agentes/TAREFA_INDICE_CODIGO.md.

- `tools/indice_codigo.py busca <palavras>` -> até 20 linhas `arquivo:linha função — comentário` (~0,25 s). Antes de responder lê os .gd, monta o índice na memória e regrava `docs/indice/` se mudou (sem cache, nunca velho).
- `gera` refaz; `--confere` sai com 1 se `docs/indice/` não bate. Teste: `python tools/test_indice_codigo.py` (9 testes, inclui .gd de exemplo com CRLF, classe interna, assinatura em várias linhas, lambda).
- `docs/indice/`: README.md (2,3 KB, uma linha por assunto), 1 md por pasta (<=15 KB, divide em _1, _2), `dados.md` (JSON de data/, `_doc` do arquivo e quem o lê), `sinonimos.json` (à mão: inimigo=enemy=monstro, nasce=spawn, salva=save...).
- Ranking: IDF; nome da função pesa 4, arquivo 2, comentário 1,6; sinônimo 0,6; raiz grosseira (tira s/r/vogal final, 6 letras).
- Não indexa `const`/`var`/enum: só função, sinal, classe interna. Função sem comentário e nome ruim (`_apply`, `_ensure_now`) só acha pelo arquivo.
- Falha de busca: quase sempre falta um grupo em sinonimos.json; adicione lá, não no código.
- NÃO é preciso ler: tools/indice_codigo.py inteiro; docs/indice/*.md (gerados).
