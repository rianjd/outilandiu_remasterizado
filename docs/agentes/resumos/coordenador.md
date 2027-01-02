# Para o chat novo (01/01/2027, PC do trabalho)
Leia só isto e as regras (`MEMORY.md`, `agentes-curtos`, `chat-stays-free`, `new-opening-capital`). Até 2 agentes por vez.

## Direção (29 e 30/12)
- As 12 missões iniciais pararam. Ligadas (`data/quests/_ativas.json`): mina de Brasa, Amanda (1ª metade) e 6 favores de Brasa. Cova e Forte Rubro: desligadas, tipo `descoberta`. Areal guardado (cópia `combate`, branch `areal_jogo`).
- Abertura nova aprovada: `missoes/abertura_capital.md` (12 começos, carroça às 18h, mina do lago com Baltar e o príncipe Teodoro). Favores: `missoes/favores_brasa.md`.
- Aprovado em 30/12: o pó segura o corpo e não cura, e o velho rei já usou; Baltar avisou e o príncipe mandou continuar; se demorar, a culpa cai na Ala.
- Marcas (30/12): "?" só em quem começa a missão, "!" em missão ativa; quem só dá a dica fica sem marca.

## No projeto desde 30/12 (com commit)
- Carroça das 18h com o boi aprovado (todas as direções, "Subir" na própria carroça), marcas "?" e "!", Amanda com a roupa certa, favores de confiança em Pedrafria (2 de 5) e conversas que tocam dentro da Casa Morna (`QuestSystem._na_cena`).

- Também com commit: mina do lago ligada (`resumos/mina_do_lago_codigo.md`; Tharion é lugar "manso" em `criaturas.json`), "!" nas falas (`Marcas.anda`), "Sabe onde está X?" para quem a missão procura em outra vila, bicho de missão conta onde cair.

## Fim do dia 01/01: o que está no projeto
Com commit e push: moradores contínuos, começo de Brasa, portões de Tharion, "?" e "!" no mapa, começos de **Maré** e **Brisa** (com a encosta queimada; lugar mudado para perto da vila, [898, -367], porque o antigo caía em cima de um rio).

## Nas cópias (`~/.cache/outilandiu-agentes/`, só neste PC, tudo com commit; nenhum agente rodando)
- **No GitHub, para continuar de casa** (as duas saem da `main` de 01/01): `comecos-textos` = a `comecos2` (textos, guilda e peças; não juntar na `main` antes de ligar a guilda) e `ravendell-corvo` = o código de Ravendell da `peixe`.
- `combate`, branch `comecos2` (b0ed0cf7): todos os textos aprovados. Escritos em 01/01: Nerath, Velmora, Porto do Sal (`comeco_porto_sal`), Areal, Limoeiro, Pedrafria, Forte Rubro (`comeco_sangue`), Vale da Lua (`comeco_vale_lua`) e a guilda (`guilda_licenca.json`, `resumos/guilda.md`). Um resumo por vila em `resumos/comeco_*.md`. Peças da guilda **aprovadas em 01/01** (placa, quadro, rede rasgada, fiapo de saco; o quadro pede parede lisa).
- `peixe`, branch `peixe` (3b675b68): **Ravendell ligada**, com o corvo (`scripts/quest/QuestBicho.gd`). Falta: conferir o conserto do Fosco no portão (1 falha), fotos, bateria final, arte `parapeito_molhado`, `lenha_parada`, `pena_geada`. Está sem a encosta queimada: primeiro juntar nela o projeto atual.
- `mapa`, branch `mapa_marcas`: igual ao projeto.

## Próximos passos, na ordem
1. Terminar Ravendell (`peixe`), juntar no projeto. O teste `comeco` inteiro com ela passa dos 600 s de `tools/testes.py`: dividir por vila.
2. Ligar Nerath (o lugar `rurik` cai em chão fechado) e a guilda: `"licenca_"` e `"guilda_"` em `Rebirth.DA_PESSOA`, prédio `tharion_b14`, sapo que foge (`"foge"`), Pavel some uns dias pela agenda `away`, mina achada sem ninguém apontar. Quem nasceu em vila sem começo ligado fica sem licença: ligar os 12 é prioridade.
3. Regra geral "morador passa um dia em outra vila" (Nessa em Velmora, Kash em Areal).
4. Uma prancha com a arte que falta dos começos (lista em cada resumo). A mais importante é a fumaça da respiração, em Pedrafria.
5. Os outros começos, um por agente. Conferir: caranguejos de Porto do Sal dão luta? Kerr fica no balcão? Vitor e Bertoldo dividem a casa (`b11`): o ferrolho tranca os dois. Lobato e Rina são irmãos em `lacos.json`, mas a missão longa diz filho único.
6. Forte Rubro: as "três madrugadas" viraram três raspagens na mesma madrugada (aprovado).
7. Falhas antigas de teste (lista no `TODO.md`) e etapa 2.

## Fila
A ordem é a do `TODO.md` (aprovada em 01/01; regra em `memoria/core-first-priority.md`). Um agente no jogo e outro fora dele.
- `check_dados`: 3 avisos conhecidos (`ovo_morno.png`, cor `b88870`, `cor_vestido`).

## Falhas conhecidas nos testes
- `criaturas`: "nascem no bioma delas" e "10 vivas do lote 2 cabem no quadro"; às vezes "levanta e volta a andar".
- `colisoes`: 6 depois do conserto (eram 40), lista em `resumos/colisoes.md`.
- `conversas` e `memoria` terminam sem erro, mas não contam OK.

## Cuidados
- Rodar Godot por `tools/testes.py` (sem `--help`, sem `flock` em volta). Classe nova só vale depois de `--import`. Folha nova em `images/sprites`: rodar `tools/sprites/BakeBreath.tscn` e `--import`.
- Cópias em `~/.cache/outilandiu-agentes/`: `combate`, `forte_rubro`, `colisoes`, `ravendell`.
