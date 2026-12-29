# Limpeza das missões (29/12), branch limpa_missoes (cópia ravendell)
## Saiu
- Missões (27): carga_porto, main_fenda_fluxo, as 20 de missoes_vilas, pedra_em_branco (antiga), pocao_curandeiro,
  ponte_raiz, rio_brasa, visita_come_primeiro. Mais data/quests/ideia2.md (vazio).
- Falas: pista_0127..0132 (bank_npc_chat); o "next" para as q_*_defesa_start em leader_peace (topics.json; a fala fica).
- morte.json missoes_fecham agora vazio; descobertas: "missao:pedra_em_branco".
- tests/pedra_missao.gd + PedraMissao.tscn (60 verificações de finais/peças/falas da cova antiga; as 5 do carroceiro foram para cova_missao).
- Mecanismo "substitui". No lugar: a cova nova não começa se a pedra já foi resolvida (when no trigger, dado).
## Como ficou
- tests/missoes/: t_curandeiro (favor), t_defesa (checklist), visita_come_primeiro (inteira). Só teste:
  QuestDB.reload_all(true, ["res://tests/missoes/"]). check_dados também as confere.
- Campo "tipo" no lugar de "kind"; nomes e ordem em data/ui/diario.json; QuestJournal agrupa (título só com 2+ tipos).
- Espera: nó {"espera": {"ate": <condição>, "dica": "por quê"}} (QuestSystem.em_espera; só o watch anda).
  Diário e rastreador mostram "· Em espera" e a dica. Teste: smoke.gd _check_espera_e_tipos.
- Save: missão sem definição em andamento é apagada ao abrir (QuestSystem._esquece_retiradas); terminada fica no save, fora do diário.
## Ficou por causa de Forte Rubro
- data/world/cenario.json (roda_rubro): a roda continua de cenário em Forte Rubro.
- events.json visitante sangue_visita_ossel (não vem: a missão não está no jogo), assunto velho_de_pena e descoberta visita_de_pena (dormem).
- Ao voltar: mover o json de tests/missoes para data/quests e pôr em _ativas.json.
## Falta
- Ninguém olhou o diário na tela. smoke-fluxo não rodou (estoura memória, já conhecido). graphify não atualizado.
- Sem as defesas, líder desconfiado só diz "faz alguma coisa por esta vila", sem missão para oferecer.
## Testes
`python3 -B tools/testes.py cova mina smoke-missoes smoke-npcs smoke-mundo smoke-memoria reencarnar itens rubro smoke-povos`
