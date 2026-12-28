# Para o chat novo (28/12, PC do trabalho)
Leia só isto e as regras (`MEMORY.md`, `agentes-curtos`, `chat-stays-free`). Nenhum agente está aberto; abrir só quando o usuário liberar.

## Feito em 28/12
- Testes completos: Smoke 1170 OK, 0 falhas. Mina, descobertas e testes rápidos copiados da cópia `missoes` para o projeto; conferidos aqui (mina 84, curiosidade 24 e 33 OK, dados 0 erros).
- Consertado na conferência: fato `marcas_carroca` repetido; conversa `q_mina_ja_ouviu` (Brida, para quem já ouviu o boato da luz; fala escrita pelo coordenador).
- Antes da cópia: `~/.cache/outilandiu-backup/antes_mina_2812`. Otimização: `git apply -R ~/.cache/outilandiu-backup/otimizacao_2812.patch`.

## Terminar primeiro
1. Commit, se `git status` ainda mostrar isso pendente: **pedir o OK**. Envio: o usuário clica em Sync Changes.
2. Perguntar se o jogo ficou liso com a otimização (ainda não respondeu). Próximo suspeito: placa de vídeo (FirePro W2100 contra a Intel UHD 630), não medida.
3. O usuário ainda não jogou a missão nova da mina.

## Falhas conhecidas nos testes
- `criaturas`: "nascem no bioma delas" e "10 vivas do lote 2 cabem no quadro"; às vezes "levanta e volta a andar".
- `colisoes`: 14 coberto, 20 por_cima, 6 parede. Igual sem a mina; não medido sem a otimização. Ninguém olhou ainda.
- `conversas` e `memoria` terminam sem erro, mas não contam OK.

## Depois, quando ele liberar (até 2 agentes, um assunto pequeno cada)
1. `codigo`: `TAREFA_COMBATE.md` (pedido dele: empurrão, vida e dano, está muito fácil). Medir os tokens gastos: ele quer saber quanto economizou.
2. `codigo`: `TAREFA_LOTE3_NO_JOGO.md` (os 5 monstros foram aprovados). Arte em `~/.cache/outilandiu-agentes/lote3`, **sem commit: não apagar**; resumo em `resumos/lote3.md`.
3. `arte`: `TAREFA_BORRAO.md` (borrão no lugar dos riscos da tela).
4. `historia`: missão de Ravendell; depois Forte Rubro, Areal e Brisa. Um agente por cidade: lê `resumos/missoes.md`, a ficha e a sinopse dela.
5. `codigo`: monstro nascendo no bioma errado, peso de 10 monstros do lote 2 vivos, e as colisões acima.
6. Testes: paralelo, "já passou, não repete" e pico automático estão escritos em `tools/testes.py`, sem teste.

## Cuidados
Cópias: `lote3` em uso; `missoes` e `testes` podem sair depois do commit (perguntar). Disco com uns 8 GB livres. Rodar Godot sempre por `tools/testes.py`, um por vez. Missão do sapo (`agua_acesa`) fica desligada em `data/quests/_ativas.json`.
