# Guilda de Tharion (história feita em 01/01, branch `comecos2`; nada rodado no Godot)
Pronto: `data/quests/guilda_licenca.json` ("Nome no quadro", checklist), em `_ativas.json`, fatos `guilda_*`, curiosidade `quadro_brak`, falas do portão.
Fluxo: Brak (`comeco_feito`) -> matar 5 caranguejo + 2 sapo (tags `guilda_*`, valem onde morrerem) -> contar -> `licenca_aventureiro`, `guilda_feita`, fato `guilda_minha_placa`.
Placa do Pavel: `guilda_placa_pavel` | `guilda_placa_balcao` | nunca achar. Reações em `flag_dias_min`.
Mina (`mina_do_lago.json`): `descoberta` + `sem_chamada`, sem chamada, saíram `q_lago_rumor`/`q_lago_chamada`; Ala e Maga só falam se o jogador já viu; 3 falas de água em `q_lago_agua_*`.

## Código
- `Rebirth.gd` `DA_PESSOA`: juntar "licenca_" e "guilda_" (hoje a licença passa para a próxima vida).
- Prédio `tharion_b14` (quartel, porta em tharion + [514,832]): placa na porta, balcão, quadro com ponto de olhar (segundo papel, sem preço); Brak trabalhar ali de dia. Sem isso as falas funcionam onde ele estiver.
- Sapo que foge (não feito). Regra geral: no `spawn_enemy`, `"foge": {"place": p, "abaixo": 0.3, "ultimo": true}`; o último da tag, com vida abaixo disso, anda até `place` em vez de atacar; morrer no caminho conta igual.
- Conferir no jogo: pontos com `when` de hora; pontos `while: sempre` depois do fim; se save novo vê os de luz só de noite.

## Arte
Rede rasgada com plaquinha (`guilda_rede`), placa da porta, quadro/balcão, luz azul visível de noite, fio/fiapo/marca de roda.
Posições (`places`) estimadas: conferir que estão em chão andável e fora do raio 200 de `mina`.

## Falta
- Só Brasa, Maré e Brisa estão ligados: os outros começos não dão `comeco_feito`, então não há licença para eles.
- Pavel "some uns dias" virou fala seca (agenda não tem prazo em dias). Cora não detecta arma na mão: reage à licença.
- Testes `smoke-missoes marcas chamada portao` não rodados.
