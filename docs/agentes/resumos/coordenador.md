# Para o chat novo (28/12, PC do trabalho)
Leia só isto e as regras (`MEMORY.md`, `agentes-curtos`, `chat-stays-free`). O usuário liberou seguir a fila em 28/12, até 2 agentes por vez.

## Feito em 28/12
- Testes completos: Smoke 1170 OK, 0 falhas. Mina, descobertas e testes rápidos copiados da cópia `missoes` para o projeto; conferidos aqui (mina 84, curiosidade 24 e 33 OK, dados 0 erros).
- Consertado na conferência: fato `marcas_carroca` repetido; conversa `q_mina_ja_ouviu` (Brida, para quem já ouviu o boato da luz; fala escrita pelo coordenador).
- Antes da cópia: `~/.cache/outilandiu-backup/antes_mina_2812`. Otimização: `git apply -R ~/.cache/outilandiu-backup/otimizacao_2812.patch`.

## Estado
- Commit f8d2f99 feito (envio: o usuário clica em Sync Changes). **Otimização aprovada por ele em 28/12 ("ficou bom")**: não medir placa de vídeo nem mexer mais nisso.
- **Combate, vida e dano: no projeto desde 28/12, sem commit** (`resumos/combate.md`); falta ele jogar e dizer se ficou bom. Desfazer: `git apply -R ~/.cache/outilandiu-backup/combate_2812.patch`.
- **Empurrão: no projeto desde 28/12, sem commit** (`resumos/combate.md`; desfazer: `~/.cache/outilandiu-backup/empurrao_2812.patch`, antes do de combate). Falta ele sentir jogando.
- **Ravendell: jogável e no projeto desde 28/12, sem commit** (`resumos/missao_ravendell.md`; pedra 60 OK). O viajante brennan só vem por sorteio: deixado assim.
- **Borrão: aprovado e no projeto desde 28/12, sem commit** (`resumos/borrao.md`; desfazer: `~/.cache/outilandiu-backup/borrao_2812.patch`). Falta medir na placa dele. **Combate e empurrão: aprovados por ele em 28/12.**
- **Nível do mundo, parte A pronta** na cópia `combate` (commit só dela); a parte B roda agora na mesma cópia. Juntar A e B de uma vez, depois dos testes: `git diff <commit do empurrão> HEAD`. O projeto só abre depois de o editor registrar `Cenario.gd` (clicar na janela).
- Missões iniciais, ordem: Ravendell inteira, depois Forte Rubro, Areal, Brisa; por fim as fichas de Nerath, Velmora, Maré, Porto do Sal, Limoeiro, Pedrafria e Vale da Lua.
- Gasto medido (mil tokens): Ravendell textos 119, arte 124, código 154; Forte Rubro textos 113; combate 161, empurrão 101, borrão 114, Éter 72.
- O usuário ainda não jogou a missão nova da mina.
- Rodando também: `codigo` nas 40 peças com colisão ou ordem errada (cópia `colisoes`).

- **Nível do mundo** (pedido de 28/12): `TAREFA_NIVEIS.md`, logo depois do empurrão. Troca a base do combate atual, que acompanha o nível do jogador.
- **Éter e Caos no lugar de Fluxo** (decidido em 28/12): `TAREFA_ETER.md`, `historia`, logo que Ravendell entrar no projeto. Pode rodar junto com o nível do mundo se não tocar em `criaturas.json`.
- **Qualidade dos itens, troca e forja** (pedido de 28/12): `TAREFA_QUALIDADE_E_FORJA.md`, depois do nível do mundo; começa por uma página de desenho para ele aprovar.

## Em espera pelo usuário (saiu para treinar em 28/12; seguir a fila sem isso)
- OK do commit: combate, empurrão, borrão, documentos e Ravendell (já no projeto e ligada).
- **Éter e Caos:** textos prontos na cópia `ravendell`, commit 78db3d3 só da cópia (`resumos/eter.md` lá). Falta ele e a noiva aprovarem as 12 frases; juntar depois com `git diff 6e34bb5 78db3d3`. Frases:
  1. "Éter? Nunca ouvi. E olha que eu ouço tudo nesta vila." (gente comum)
  2. "Isso é bruxaria, ou conversa de mago. Agora, pedra em pé com corte limpo não nasce assim." (desconfiado)
  3. "Éter é o nome que gente estudada dá."
  4. "Sei, e não sei. O Éter está por baixo de tudo. O que eu faço com a mão é só mexer num pouquinho dele." (mago)
  5. "Éter... Faz tempo que ninguém diz isso na minha frente. Os velhos falavam junto com a Ruptura. E tinha outro nome, Caos, que era mais baixo ainda."
  6. "O Éter está por baixo do mundo como a água está por baixo da terra." (pedra antiga)
  7. "ONDE O ÉTER DORME, A PEDRA ESCUTA." (inscrição)
  8. "Em toda Era das Rupturas, a fenda só se abriu quando alguém tentou fazer do Éter uma arma." (texto antigo)
  9. Título "A Fenda do Fluxo" -> "A Fenda sob o Rio"
  10. "Que fenda é essa sob o rio?" (jogador)
  11. "O Éter não se desfaz. Ele se transforma." (voz no escuro)
  12. "Soco com Magia" (golpe do mago)
- **Forte Rubro, "Visita come primeiro":** textos prontos na cópia `forte_rubro`, commit 7bb42b0 (`resumos/missao_forte_rubro.md` lá). Falta o OK da história, dos nomes Ossel (o velho) e Hurko (o morto da lança) e das falas; depois arte e código. Finais: dizer o nome do traidor na roda (a roda se parte e a lança sai) ou queimar o recado (a lança fica e a culpa cai na gente de pena). Falas:
  - Boato: "Tem um de pena na roda. Já repetiu. Agora é meio nosso, que azar."
  - Ashen: "Aquele cordão dele é de recadeiro, do tempo da guerra. Cada nó, uma entrega. Sobrou um nó solto."
  - Brak: "Do Hurko. Todo dia eu passo óleo. Aquele talho no cabo, eu lembro maior. Ou estou ficando velho."
  - Torak: "Senti cheiro desse papel desde que ele sentou. Fala alto. Se sai, sai para todo mundo de uma vez."
  - Velho: "Queime. Vão dizer que fui eu, que foi um dos meus. Já dizem. Eu vim de longe e não faz diferença voltar."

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
Cópias em uso: `lote3`, `combate` (era `testes`) e `ravendell` (era `missoes`); o que havia nas duas últimas está no `git stash` delas. Disco com uns 8 GB livres. Rodar Godot sempre por `tools/testes.py`, um por vez. Missão do sapo (`agua_acesa`) fica desligada em `data/quests/_ativas.json`.
