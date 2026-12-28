# Cova de Ravendell, código, partes 1 e 2 (branch cova_jogo)

## Pronto (missão `pedra_em_branco_nova` LIGADA nesta cópia, no lugar da antiga em `_ativas.json`)
- Parte 1: visitas Tadeu/Rosa (`events.json`), acampamento, espiar o fogo, interação com `when`, PlayerLog `hit_npc`, Tadeu não morre.
- `chega_lisa`: objetivo `bateu_cova` (marca `tadeu_ferido`).
- Carta do Murk: spot `tabua` em `room_inn(.cottage).json` + `"spot"` na interação.
- Gris: efeito genérico `wound` {ator:{health,hours}} (NpcManager.wound, flag `ferido_ate`: dormir não sara). Em `chega_nome`: 0.35 por 96 h.
- Dinheiro: `money` em resposta de fala não fazia nada (apply_effects); agora vai por `qs.apply`. Saldo nunca fica negativo.
- Túmulo: efeito genérico `crime` {reason,witness,victim} (NpcManager.denuncia) em `fim_corrido`; o coveiro leva a Ravendell, uma vez só.
- Save antigo: `_ativas.json` só decide o que começa; missão desligada que o save tem continua (QuestDB). `"substitui": "pedra_em_branco"` impede recomeçar.
- Prazos `espera_*`/`chega_*`: sem mudança de código, testados (dormir, salvar e carregar).

## Teste
`python3 -B tools/testes.py cova rubro mina memoria smoke-missoes smoke-conversa smoke-npcs smoke-memoria smoke-combate pedra`
Capturas: `xvfb-run -a godot --path . res://tests/CovaMissao.tscn -- --saves-dir=<tmp> --foto=<pasta>`.

## Falta / avisos
- smoke-conversa: 1 falha em `velho_de_pena` (dado do Forte Rubro, exige flag `velho_na_roda`).
- Tadeu, ao apanhar, fala a linha de chamar guardas (fala padrão de testemunha) antes de sumir.
- Sem arte própria: tábua solta (usa ícone de papel), braço do Gris em tipoia.
- Ashel: `corpo_ivo` fica no ponto padrão da sala (perto da porta).

## Não reler
tests/cova_missao.gd (salvo para acrescentar casos), pecas_cova.py.
