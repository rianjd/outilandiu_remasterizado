# Para o chat novo (30/12, PC do trabalho)
Leia só isto e as regras (`MEMORY.md`, `agentes-curtos`, `chat-stays-free`, `new-opening-capital`). Até 2 agentes por vez.

## Direção (29 e 30/12)
- As 12 missões iniciais pararam. Ligadas (`data/quests/_ativas.json`): mina de Brasa, Amanda (1ª metade) e 6 favores de Brasa. Cova e Forte Rubro: desligadas, tipo `descoberta`. Areal guardado (cópia `combate`, branch `areal_jogo`).
- Abertura nova aprovada: `missoes/abertura_capital.md` (12 começos, carroça às 18h, mina do lago com Baltar e o príncipe Teodoro). Favores: `missoes/favores_brasa.md`.
- Aprovado em 30/12: o pó segura o corpo e não cura, e o velho rei já usou; Baltar avisou e o príncipe mandou continuar; se demorar, a culpa cai na Ala.
- Marcas (30/12): "?" só em quem começa a missão, "!" em missão ativa; quem só dá a dica fica sem marca.

## Rodando ou pronto fora do projeto
- `ravendell`, branch `carroca`: carroça das 18h (`TAREFA_CARROCA.md`).
- `combate`, branch `capital`: `mina_do_lago.json` pronta e desligada (`resumos/mina_do_lago.md`); arte de pessoas e lugar em andamento, precisa do OK dele.
- `forte_rubro`, branch `marcas`: tarefa pronta para começar (`TAREFA_MARCAS.md`), inclui os favores que não chegavam.

## Fila
1. Mina do lago: interior próprio (código e arte), marcas `lago_*`, testes, ligar. A de Brasa vira descoberta fechada; save antigo tem de abrir.
2. Desenho da carroça andando (prévia). 3. Os 12 começos, por cidade, cada um terminando na carroça.
4. Amanda, 2ª metade, depois do retorno dele: peças prontas e não ligadas em `resumos/amanda_arte.md`.
5. Ruínas e muralha (`TAREFA_PES_RUINAS_2.md` na cópia `forte_rubro`); grimório que ensina de verdade; itens por nível, forja e preço do Caos; lote 3 (verme, planta, grifo); XP das missões; "Fluxo" ainda escrito em documentos.
- `check_dados`: 2 avisos conhecidos (`ovo_morno.png` sem peça de chão; cor `b88870`).

## Falhas conhecidas nos testes
- `criaturas`: "nascem no bioma delas" e "10 vivas do lote 2 cabem no quadro"; às vezes "levanta e volta a andar".
- `colisoes`: 6 depois do conserto (eram 40), lista em `resumos/colisoes.md`.
- `conversas` e `memoria` terminam sem erro, mas não contam OK.

## Cuidados
- Rodar Godot por `tools/testes.py` (sem `--help`, sem `flock` em volta). Classe nova só vale depois de `--import`. Folha nova em `images/sprites`: rodar `tools/sprites/BakeBreath.tscn` e `--import`.
- Cópias em `~/.cache/outilandiu-agentes/`: `combate`, `forte_rubro`, `colisoes`, `ravendell`.
