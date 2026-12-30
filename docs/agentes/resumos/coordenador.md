# Para o chat novo (30/12, PC do trabalho)
Leia só isto e as regras (`MEMORY.md`, `agentes-curtos`, `chat-stays-free`, `new-opening-capital`). Até 2 agentes por vez.

## Direção (29 e 30/12)
- As 12 missões iniciais pararam. Ligadas (`data/quests/_ativas.json`): mina de Brasa, Amanda (1ª metade) e 6 favores de Brasa. Cova e Forte Rubro: desligadas, tipo `descoberta`. Areal guardado (cópia `combate`, branch `areal_jogo`).
- Abertura nova aprovada: `missoes/abertura_capital.md` (12 começos, carroça às 18h, mina do lago com Baltar e o príncipe Teodoro). Favores: `missoes/favores_brasa.md`.
- Aprovado em 30/12: o pó segura o corpo e não cura, e o velho rei já usou; Baltar avisou e o príncipe mandou continuar; se demorar, a culpa cai na Ala.
- Marcas (30/12): "?" só em quem começa a missão, "!" em missão ativa; quem só dá a dica fica sem marca.

## No projeto desde 30/12 (com commit)
- Carroça das 18h com o boi aprovado (todas as direções, "Subir" na própria carroça), marcas "?" e "!", Amanda com a roupa certa, favores de confiança em Pedrafria (2 de 5) e conversas que tocam dentro da Casa Morna (`QuestSystem._na_cena`).

- Também com commit: mina do lago ligada (`resumos/mina_do_lago_codigo.md`; Tharion é lugar "manso" em `criaturas.json`), "!" nas falas (`Marcas.anda`), "Sabe onde está X?" para quem a missão procura em outra vila, bicho de missão conta onde cair.

## Rodando nas cópias
- `combate`, branch `comecos` (base 9bbf08e7): começo de Brasa **aprovado** (`comeco_brasa.json`, `resumos/comecos_molde.md`); só entra no jogo com a água subindo desenhada. Falta também o teste `chamada` (6 linhas de Brasa esperam a mina velha). Depois, os outros 11 pelo molde.
- `colisoes`, branch `continuidade` (base do projeto 66f4e6da): morador não surge nem some na tela; fechando regressões. Depois, em cima dela, `TAREFA_ROTINAS.md` (praça cheia).
  - Atualização 30/12: `continuidade` isolado passou (11 OK, 0 falhas). A rodada `tudo` não iniciou nenhuma parte: o runner aguardou memória livre e foi interrompido com 4,3 GB disponíveis e swap quase cheio. Segue **não juntar** até fechar regressões e conseguir a rodada de conferência; resumo: `resumos/continuidade.md`.

## Fila (ordem do usuário, 30/12; regra em `memoria/tharion-gates-guild.md`)
0. Juntar a continuidade, que é a base das tarefas 2 e 3.
1. `TAREFA_COMECOS_MOTIVO.md`: cada começo com motivo próprio, **nenhum por causa da mina**; aprovar Brasa e a tabela dos 12. Depois ligar Brasa com a água desenhada.
2. `TAREFA_PORTAO_THARION.md`: guardas, pedir para entrar, armas no portão.
3. `TAREFA_GUILDA.md`: licença e a mina do lago achada por acaso.
4a. `TAREFA_MAPA_MARCAS.md`: "?" e "!" no mapa (independente: pode ir ao lado das outras).
4b. `TAREFA_ROTINAS.md` (praça cheia); os outros 11 começos; mina de Brasa vira descoberta fechada; `historia` revê o jarro do velho rei.
5. Amanda: Orla em ronda, moradores dormindo na Casa Morna, arte da cesta e do nome no gelo, peças prontas e não ligadas (`resumos/amanda_arte.md`).
6. Ruínas e muralha (`TAREFA_PES_RUINAS_2.md` na cópia `forte_rubro`); grimório que ensina de verdade; itens por nível, forja e preço do Caos; lote 3 (verme, planta, grifo); XP das missões; "Fluxo" ainda escrito em documentos.
- `check_dados`: 2 avisos conhecidos (`ovo_morno.png` sem peça de chão; cor `b88870`).

## Falhas conhecidas nos testes
- `criaturas`: "nascem no bioma delas" e "10 vivas do lote 2 cabem no quadro"; às vezes "levanta e volta a andar".
- `colisoes`: 6 depois do conserto (eram 40), lista em `resumos/colisoes.md`.
- `conversas` e `memoria` terminam sem erro, mas não contam OK.

## Cuidados
- Rodar Godot por `tools/testes.py` (sem `--help`, sem `flock` em volta). Classe nova só vale depois de `--import`. Folha nova em `images/sprites`: rodar `tools/sprites/BakeBreath.tscn` e `--import`.
- Cópias em `~/.cache/outilandiu-agentes/`: `combate`, `forte_rubro`, `colisoes`, `ravendell`.
