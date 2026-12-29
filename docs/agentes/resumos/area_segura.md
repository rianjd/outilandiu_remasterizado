# Área segura (29/12, branch area_segura)
Pronto: criatura solta do mundo (solitário ou bando sem casa) não nasce nem entra em vila nem em
lugar de missão com NPC essencial. Persegue até a beira, desiste e volta; apanhando de dentro,
foge; jogada para dentro (golpe, tranco) volta; se a área nasce em volta, sai andando.

- Zonas: `scenes/world/EnemySpawner.gd` (`is_safe`, `refaz_zonas` a cada 1 s, `RAIO_MISSAO` 200 px).
  Saem dos `actors` das missões pendentes + `NpcManager.onde_essencial` (morto, recolhido ou fora
  do mundo: sem área). Lugar da missão (`places`) a menos de 200 px do NPC ganha círculo igual.
- Regra no bicho: `scenes/enemies/Enemy.gd` (`areas`, `_barra`, `_afasta`, `RECUA` 3 s).
  `areas == null` = isento (`spawn_at`: missão, chefe, emboscada; bicho de fazenda).
- "Essencial" é o `is_quest_essential` de sempre (inclui quem é o objetivo de conversa do nó).
- Não grava nada em PlayerLog/WorldMemory nem no save.
- Teste: `QUAL=area` em `tests/criaturas_regras.gd` (falha sem a regra: 5).
- Não conferido: visto na tela; NPC andando com a área; especiais que teleportam.
- A conferência anda um ator por quadro (tudo de uma vez custava ~8 ms).
- `tests/smoke.gd` "monstro mira NPC perto": o bicho do teste vira isento (o NPC está na vila).
- Falhas que sobram em `criaturas` (bioma, novas, pato, especial de guarda, tempo de quadro,
  na mata) aparecem também sem a mudança ou variam com a carga. Rodar: `python3 -B tools/testes.py criaturas`.
- No projeto (29/12): a conferência não recomeça enquanto a volta anterior não acabou (com mais de ~60 atores a área nunca se formava). `criaturas`: 3 falhas iguais com e sem a mudança; a de "especial de guarda" só sob carga (2 rodadas sozinha: tudo certo).
