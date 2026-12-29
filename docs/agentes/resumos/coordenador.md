# Para o chat novo (28/12, PC do trabalho)
Leia só isto e as regras (`MEMORY.md`, `agentes-curtos`, `chat-stays-free`). O usuário liberou seguir a fila em 28/12, até 2 agentes por vez.

## Feito em 28/12
- Testes completos: Smoke 1170 OK, 0 falhas. Mina, descobertas e testes rápidos copiados da cópia `missoes` para o projeto; conferidos aqui (mina 84, curiosidade 24 e 33 OK, dados 0 erros).
- Consertado na conferência: fato `marcas_carroca` repetido; conversa `q_mina_ja_ouviu` (Brida, para quem já ouviu o boato da luz; fala escrita pelo coordenador).
- Antes da cópia: `~/.cache/outilandiu-backup/antes_mina_2812`. Otimização: `git apply -R ~/.cache/outilandiu-backup/otimizacao_2812.patch`.

## Estado (28/12, tarde)
- Commits locais: f8d2f99 e **47f386f** (combate, empurrão, borrão, Ravendell). Envio: o usuário clica em Sync Changes.
- **Aprovado por ele em 28/12:** 12 frases de Éter e Caos; história, nomes e falas de Forte Rubro; conserto das ruínas e da muralha (sentir na placa dele; se pesar, desfazer); nível do mundo.
- Commit **2839954** (28/12, 15h): crime por vila, participante lembra, troll e espectro, "+" no diário, avisos de tecla, nível dentro da mina. 5 commits sem envio.
- **Último commit (28/12, noite):** mochila na tecla I; mina com o Éter; cova de Ravendell nova ligada (`pedra_em_branco_nova`; save que começou a antiga segue nela); consertos (texto "Pressione F" que sobrava, pergunta do Éter sem texto na segunda vida, visitante que ia embora e nascia de novo, grito por guardas só dentro de vila, `na_vila` no contexto).
- **Igual ao projeto:** cópia `colisoes`, branch `juntar3`. Usar como base das próximas.
- **Rodando:** (1) `codigo` liga os objetos do chão (aprovados), cópia `forte_rubro`, branch `objetos_chao`. (2) `codigo` itens etapa 1, cópia `ravendell`, branch `itens_1`.
- **Fila, sem precisar de OK:** `historia`: falas de Éter pedidas por ele (perguntar da "voz no escuro" na segunda vida, moradores comentando que você canalizou: `PlayerLog` `canalizou`), com OK das falas antes de entrar; `arte`: refazer `trouxa` e `caderno_coberto` (mesmos nomes de arquivo).
- **Aprovada em 28/12 (noite):** história e todas as falas do Forte Rubro (`ficha_rubro_fundo.md`, cópia `combate`, branch `rubro_fundo`, 19 nós, 10 finais). Falta, nesta ordem: `arte` (Ossel sentado com o cordão de nós, tigela cheia com colher, punho da lança aberto, canto do Lobato; com prévia), depois `codigo` (lista no fim da ficha; refazer `tests/rubro_missao.gd` para os 10 finais) e só então ligar em `_ativas.json`.
- **Ordem dos próximos agentes livres:** 1) `arte` do Forte Rubro junto com `trouxa` e `caderno_coberto`; 2) `historia` das falas do Éter; 3) `codigo` do Forte Rubro; 4) itens etapa 2.
- **28/12, 16h:** objetos do chão no jogo e no commit. Itens etapa 1 (`itens_1`) juntos em `forte_rubro`, branch `objetos_junto`. Rodando: `codigo` das portas (cópia `colisoes`, branch `portas`) e `arte` do Forte Rubro (cópia `combate`, branch `rubro_arte`). **Aprovado: telinha de escolha** (item especial nunca é gasto sem perguntar: missão, presente e pedido); fazer com a etapa 2 dos itens.
- **28/12, 18h, no projeto e SEM commit (ele ainda não respondeu):** itens etapa 1, dicas e mapa da cova, mina e portas (= `colisoes`, branch `juntar4`). Esperando OK dele: telinha de escolha e preços (`forte_rubro`, `itens_2`, testada) e abrir o desenho do 2 na letra. Rodando: `historia` nas conversas da cova (`ravendell`, `dicas_cova`) e `codigo` nas ruínas e muralha (`forte_rubro`, `pes_ruinas`).
- **Cova (28/12, aprovado):** dicas em todas as etapas (cópia `ravendell`, branch `dicas_cova`) e **a xícara de chá como fio do Éter**: tarefa `docs/agentes/TAREFA_XICARA.md` na mesma cópia; `historia` escreve, ele lê, depois `codigo`. Desenhos do Forte Rubro aprovados (`combate`, `rubro_arte`), lança aberta no suporte; falta `codigo`. Itens etapa 2 rodando (`forte_rubro`, `itens_2`). Itens etapa 1 já está no projeto, sem commit.
- Junção por `git merge` repete campos no JSON da mina: `check_dialogos.py` agora acusa.
- **Aprovado (28/12, 14h20):** falas de notícia do crime, falas de `lembranca_de_quem_participou.md`, Brida entrega o mapa, mina ensina o Éter (ver, sentir, usar), `TAREFA_DIRECAO_LEVE.md`, e a história da cova (`ficha_pedra_em_branco.md`, cópia `combate`, branch `cova`, 55682eb). Depois: arte das peças (com prévia) e código (lista no fim da ficha).
- Save dele `slot_1` (dia 67) sumiu da pasta; cópia em `~/.cache/outilandiu-backup/saves_2812/`.
- **Cova de Ravendell (`pedra_em_branco`) refeita:** corpo com Ashel e algo escondido no quarto do Murk; a passagem leva a um acampamento na estrada onde está quem perseguia o morto (lutar, conversar ou espiar); a pedra pode ser gravada cedo, com consequência; dias depois chega alguém: nome verdadeiro = perseguidor aperta quem ajudou; inventado = a irmã não o acha e o jogador decide se conta; lisa = os dois perguntam. Texto completo passa por ele antes do código.
- Projeto só abre depois de o editor registrar os arquivos novos (clicar na janela do Godot).
- Ele ainda não jogou: mina nova, Ravendell, nível do mundo.

## Fila
0. **Régua: a mina** (memória `mina-is-the-bar`; mina 11 nós, 4 finais; cova nova 18 e 10). Ordem: (a) `historia`: mina ensina o Éter, mapa da Brida e pensamentos; (b) `arte` e depois `codigo` da cova; (c) `historia`: **aprofundar Forte Rubro**, que tem 6 nós e 2 finais, abaixo da régua (não ligar no projeto antes disso, sem dizer a ele); (d) `codigo`: teclas na hora do uso.
1. Lote 3 (acima) e Forte Rubro. 2. Missões de Areal e Brisa; fichas de Nerath, Velmora, Maré, Porto do Sal, Limoeiro, Pedrafria e Vale da Lua.
3. **Itens e forja:** aprovado; seguir as etapas da seção 10 de `docs/systems/ITENS_E_FORJA.md`, uma por agente, a partir da 1 (variação na mochila, no equipado e no save).
   **Falta grave:** achar ou equipar grimório ainda não ensina feitiço (`GameData.learn_spell` só é chamado pelo menu de testes). Fazer junto da etapa 1 ou 2.
4. Experiência das missões no ritmo novo (45 de recompensa ficou pouco): propor números. Boato de região perigosa (falas e fato).
5. Documentos técnicos ainda dizem "Fluxo" (`apoio`); notas internas nos dados também.
- Gasto medido (mil tokens): 72 a 158 por agente; textos perto de 115, código perto de 150.

## Falhas conhecidas nos testes
- `criaturas`: "nascem no bioma delas" e "10 vivas do lote 2 cabem no quadro"; às vezes "levanta e volta a andar".
- `colisoes`: 6 depois do conserto (eram 40), lista em `resumos/colisoes.md`.
- `conversas` e `memoria` terminam sem erro, mas não contam OK.

## Cuidados
Cópias em uso: `combate` (era `testes`), `forte_rubro`, `colisoes`, `conferir` (igual ao projeto), `lote3` (arte já levada para `combate`) e `ravendell` (era `missoes`); o que havia nas duas últimas está no `git stash` delas. Disco com uns 8 GB livres. Rodar Godot sempre por `tools/testes.py`, um por vez (sem `--help`: roda tudo). Missão do sapo (`agua_acesa`) fica desligada em `data/quests/_ativas.json`.
