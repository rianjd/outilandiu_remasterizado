# Forte Rubro "Visita come primeiro" no jogo (branch `rubro_jogo`, 29/12)
## Pronto
- Missão ligada (`_ativas.json`), `tipo: descoberta`. A cópia de teste em `tests/missoes/` foi apagada (mesmo id).
- Arte: Ossel sentado (`folha_assento` no visitante, events.json -> `NpcDef`, `VillagerNpc`), `lanca_aberta` depois de
  abrir o couro, `tigela_cheia`, canto do Lobato (pele e toco). Lobato vai ao canto 11h-22h na roda partida.
- `trust`/`relation` de final valem para ator com `npc` fixo (`QuestSystem._actor_delta`). `Cenario` aceita `knows`.
- Toda etapa: última dica sem `when`, todas com `onde`. `tools/check_dialogos.py` = o do projeto principal.
- Chamada: 4 falas reaproveitadas dos assuntos `velho_de_pena` e `visita_de_pena`; nada novo.
## Testes
`python3 -B tools/testes.py <partes>` (ele já pega o godot.lock: NÃO envolver em `flock`, trava para sempre).
rubro 189/0, chamada 32/0, cova 258/0, mina 161/0, smoke-missoes 114/0, smoke-npcs 80/0, reencarnar 47/0.
check_dados: 5 no TOTAL, todos de `pedra_em_branco_nova` (dica com `when` no fim), nenhum do rubro.
## Falta / não conferido
- Nada visto na tela (arte, mapa, diário).
- Ouvir Safa e o velho depende de sorte: ela nota a 230 (115 de costas), a voz chega a 150 e ela olha em volta.
  O teste segura o "notar". Jogar e decidir se alarga o raio ou tira o `look_around`.
- `punho_aberto` (lança deitada) sem uso: nenhuma cena põe a lança no chão.
- Fim por espera que vence dormindo: Ossel some no mesmo dia; "Desamarrou?" e "Vai embora?" desses finais quase não se ouvem.
## Para `historia`
- Conferir as 4 falas da chamada (eram respostas de assunto, agora puxadas do nada) e aumentar.
- Procurar antes no código: `python3 tools/indice_codigo.py busca`; o `graphify query` não lê `.gd`.
