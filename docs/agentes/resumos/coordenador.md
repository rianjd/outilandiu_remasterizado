# Para o chat novo (28/12, PC do trabalho)
Leia só isto e as regras (`MEMORY.md`, `agentes-curtos`, `chat-stays-free`). O usuário liberou seguir a fila em 28/12, até 2 agentes por vez.

## Feito em 28/12
- Testes completos: Smoke 1170 OK, 0 falhas. Mina, descobertas e testes rápidos copiados da cópia `missoes` para o projeto; conferidos aqui (mina 84, curiosidade 24 e 33 OK, dados 0 erros).
- Consertado na conferência: fato `marcas_carroca` repetido; conversa `q_mina_ja_ouviu` (Brida, para quem já ouviu o boato da luz; fala escrita pelo coordenador).
- Antes da cópia: `~/.cache/outilandiu-backup/antes_mina_2812`. Otimização: `git apply -R ~/.cache/outilandiu-backup/otimizacao_2812.patch`.

## Estado (28/12, tarde)
- Commits locais: f8d2f99 e **47f386f** (combate, empurrão, borrão, Ravendell). Envio: o usuário clica em Sync Changes.
- **Aprovado por ele em 28/12:** 12 frases de Éter e Caos; história, nomes e falas de Forte Rubro; conserto das ruínas e da muralha (sentir na placa dele; se pesar, desfazer); nível do mundo.
- Commit **ea37411** (níveis, éter, mapa, desenho dos itens). Sem commit no projeto: "Sempre dia" desligado por padrão (`DebugMenu.gd`), `TAREFA_GUARDA_LEMBRA.md`.
- **Junção `colisoes`/`juntar`** = projeto + troll/espectro + crime por vila + quem participou lembra + relógio andando; bateria final rodando. Passou: `git diff --binary da6981f juntar` no projeto.
- **Aprovado (15h):** textos da mina (`ficha_mina_eter.md`, branch `mina_eter` da cópia `combate`, com as falas da Sera), avisos de tecla (já em `juntar`), e a **mochila na tecla I**: itens de um lado, equipamento do outro, estilo do diário, com prévia antes do código final. É a etapa 1 de `ITENS_E_FORJA.md` (variações na mochila e no save).
- Rodando: `codigo` da cova, parte 1 (cópia `forte_rubro`, `cova_jogo`) e `arte` da mina (cópia `combate`). Magia só com grimório (memória `magic-only-by-grimoire`).
- **Próximo:** `codigo` da cova: cópia `forte_rubro`, branch `cova_jogo` (história, visitantes e arte aprovadas; listas em `ficha_pedra_em_branco.md` e `arte_cova.md`). Dividir em dois agentes: (1) visitantes, interação com `when`, peças no mapa; (2) quarto, feridos, dinheiro, finais no tempo e teste. A branch também tem Forte Rubro ligada: desligar em `_ativas.json` ao levar para o projeto.
- **Aprovado (28/12, 14h20):** falas de notícia do crime, falas de `lembranca_de_quem_participou.md`, Brida entrega o mapa, mina ensina o Éter (ver, sentir, usar), `TAREFA_DIRECAO_LEVE.md`, e a história da cova (`ficha_pedra_em_branco.md`, cópia `combate`, branch `cova`, 55682eb). Depois: arte das peças (com prévia) e código (lista no fim da ficha).
- Save dele `slot_1` (dia 67) sumiu da pasta; cópia em `~/.cache/outilandiu-backup/saves_2812/`.
- **Cova de Ravendell (`pedra_em_branco`) refeita:** corpo com Ashel e algo escondido no quarto do Murk; a passagem leva a um acampamento na estrada onde está quem perseguia o morto (lutar, conversar ou espiar); a pedra pode ser gravada cedo, com consequência; dias depois chega alguém: nome verdadeiro = perseguidor aperta quem ajudou; inventado = a irmã não o acha e o jogador decide se conta; lisa = os dois perguntam. Texto completo passa por ele antes do código.
- Projeto só abre depois de o editor registrar os arquivos novos (clicar na janela do Godot).
- Ele ainda não jogou: mina nova, Ravendell, nível do mundo.

## Fila
0. **Régua: a mina** (memória `mina-is-the-bar`; mina 11 nós, 4 finais; cova nova 18 e 10). Ordem: (a) `historia`: mina ensina o Éter, mapa da Brida e pensamentos; (b) `arte` e depois `codigo` da cova; (c) `historia`: **aprofundar Forte Rubro**, que tem 6 nós e 2 finais, abaixo da régua (não ligar no projeto antes disso, sem dizer a ele); (d) `codigo`: teclas na hora do uso.
1. Lote 3 (acima) e Forte Rubro. 2. Missões de Areal e Brisa; fichas de Nerath, Velmora, Maré, Porto do Sal, Limoeiro, Pedrafria e Vale da Lua.
3. **Itens e forja:** aprovado; seguir as etapas da seção 10 de `docs/systems/ITENS_E_FORJA.md`, uma por agente, a partir da 1 (variação na mochila, no equipado e no save).
4. Experiência das missões no ritmo novo (45 de recompensa ficou pouco): propor números. Boato de região perigosa (falas e fato).
5. Documentos técnicos ainda dizem "Fluxo" (`apoio`); notas internas nos dados também.
- Gasto medido (mil tokens): 72 a 158 por agente; textos perto de 115, código perto de 150.

## Falhas conhecidas nos testes
- `criaturas`: "nascem no bioma delas" e "10 vivas do lote 2 cabem no quadro"; às vezes "levanta e volta a andar".
- `colisoes`: 6 depois do conserto (eram 40), lista em `resumos/colisoes.md`.
- `conversas` e `memoria` terminam sem erro, mas não contam OK.

## Cuidados
Cópias em uso: `combate` (era `testes`), `forte_rubro`, `colisoes`, `conferir` (igual ao projeto), `lote3` (arte já levada para `combate`) e `ravendell` (era `missoes`); o que havia nas duas últimas está no `git stash` delas. Disco com uns 8 GB livres. Rodar Godot sempre por `tools/testes.py`, um por vez. Missão do sapo (`agua_acesa`) fica desligada em `data/quests/_ativas.json`.
