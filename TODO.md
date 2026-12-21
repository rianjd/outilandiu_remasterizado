# TODO

Lista única de pendências do projeto. (Antes também havia `.claude/TODO_NPC_SISTEMA.md`; foi juntado aqui.)

## NPCs no jogo
- [~] **Movimento:** (2026-12-19) NPC colado em outro sai ANDANDO até um ponto livre (não é mais empurrado parado) e todos viram para onde de fato andam (sem andar de lado), sem tremer ao se cruzarem (média do movimento, direção segura por 0,35 s, meia-volta vira na hora, andar/parado com folga de 0,25 s). Velocidade global `MoveConfig.SCALE` = 0,8 (jogador, NPCs, monstros; corrida 1,5x). Escolta: guardas com lugar próprio ao lado do líder, o de trás cede, travado dá passo ao lado (sem atravessar). Feito (separação, desvio, sem oscilar, pés sólidos, entram pela porta). Falta validar no jogo, não só no headless: travar, zigue-zague, amontoar, atravessar casas.
- [x] **Fazenda:** campo cercado 6x4 com porteira, caminho, espantalho e feno (`gen_continent.py _farm`, arte `tools/world/pack_farm.py`); lavrador planta e colhe nos canteiros e mora na casa da roça.
- [x] **Construções com categoria** (`use` no world.json): loja, estalagem, clínica, forja, quartel, casa da roça e moradia, com placa na porta. Mercador, estalajadeiro, curandeiro e ferreiro saem de casa e entram na construção de trabalho pela porta.
- [ ] Enquanto não há interiores, quem está dentro da loja não pode ser atendido: decidir (balcão na porta? falar pela porta?).
- [~] Quartel: o líder atende na frente dele (sede). Guardas continuam na ronda.
- [ ] **Rotina:** conferir se cada papel cumpre a agenda de `data/world/routines.json` (lugar certo na hora certa, `places` / `location`).
  - O NPC deve fazer a atividade no lugar: lavrar, martelar, vender, pescar, dormir em casa, com animação de trabalho.
- [~] **Função de cada papel:**
  - [x] Guarda: vê monstro perto, persegue, ataca, volta (coleira); também caça o jogador denunciado ou odiado.
  - [x] Moradores fogem de monstros e, em alarme, do jogador.
  - [ ] Guarda pedir ajuda ou fugir se fraco.
  - [ ] Fazendeiro planta e colhe nos `FarmPlot`. Ferreiro, mercador e estalajadeiro ficam no posto e atendem. Pescador à beira d'água. Curandeiro cura NPC ou jogador ferido.
  - [ ] Pânico de `events.json`.
  - Base provável: um `NpcBrain` por papel (FSM simples: rotina → reação a ameaça → voltar).
- [ ] Testes: "fazendeiro chega à roça às 7h" e "NPC não fica preso por mais de N s".
- [x] **Menos NPCs nos JSON** (Brasa 48–52, outras vilas 25–40). Pedido à IA escritora em `docs/prompts/ia_reduzir_npcs.md`.
- [~] **Interiores:** porta em toda construção (`BuildingDoor`), animação de entrar/sair (jogador e NPCs), sala comum vazia (`scenes/interior/Interior.gd`, arte `tools/world/pack_interior.py`). O mundo fica escondido e pausado lá dentro; o save guarda a porta.
  - [ ] Sala por categoria e tamanho (loja, estalagem, forja...), móveis.
  - [x] Quem a rotina põe na construção aparece dentro (`Interior._spawn`, modo sala do `VillagerNpc`), conversa normal; entra e sai pela porta com o jogador lá dentro.
  - [x] Continuidade (2026-12-19): quem saiu de uma construção há até 30 s (sem nó lá fora: o jogador estava dentro ou longe) nasce na porta e já avançado no caminho (`NpcManager.recent_exit`, `VillagerNpc.come_out_from`), não mais direto no destino da rotina.
  - [x] Porta da casa abre (sprite `images/pack/doors.png`, `tools/world/pack_doors.py`) quando o jogador ou um NPC entra/sai.
  - [ ] Lojista atrás de um balcão (hoje fica andando pela sala); vários do mesmo papel na mesma loja (Brasa tem 5 mercadores).
  - [ ] Luz de noite lá dentro; folhas do vento aparecem no fundo preto.

## Caminhos: NavService (2026-12-19)
- [x] **(a) Grade global** (`scripts/world/NavService.gd`, `NavAgent.gd`): AStarGrid2D de 9x9 chunks que segue o jogador (montada aos poucos e trocada quando fica pronta; info dos chunks guardada), classe pequena/grande (corpo > 1 tile não passa em fresta), tile colado em parede custa mais, caminho suavizado por linha de visão com a largura do corpo, orçamento por quadro; fixo = info dos chunks, o que muda em jogo (árvore em pé/cortada) via `set_obstacle`. Inimigos e chefes já usam (perseguição contorna; passeio só para direção livre). F1 › Mundo › "Mostrar caminhos". Smoke: 423 OK.
  - [x] Validado no jogo (2026-12-20): contorno de casa, árvore e água melhorou.
- [~] **(b) Flow field** para perseguição em grupo (um mapa de distâncias por alvo, todos os monstros usam).
  - **PAROU AQUI (2026-12-20).** Código começado em `NavService.gd`, seção "Flow field": classes `Field` (Dijkstra com filas por custo/Dial, montado aos poucos) e `FieldSlot`, `_build_fields()` (já chamado no `_process`), `build_field_now()` (testes), `_fields_touch()`, `flow_waypoint()` (desce o mapa até 10 tiles e pega o ponto mais longe visível). Ainda NÃO usado por ninguém (inofensivo: sem pedido, `_build_fields` sai na hora).
  - Consertar antes de ligar:
    1. `Field.buckets` é Array de `PackedInt32Array`: ler, mexer e regravar copia o vetor (cópia na escrita) → montagem quadrática. Trocar por Array de Array comum.
    2. "Mapa velho" compara `want` com `src`, mas `src` é o `free_near(want)`: alvo em tile bloqueado → remonta sem parar e `build_field_now` entra em laço infinito. Guardar no `Field` o `want` do pedido e comparar com ele; limitar as voltas do `build_field_now`; se `free_near` der NONE, sair.
    3. Chave do dicionário `_fields` é `[key, large]` (Array): trocar por String `"%d%s"` e guardar `large` no `FieldSlot`.
    4. `set_obstacle` ainda não chama `_fields_touch(cell)`.
  - Falta depois: `NavAgent.steer` ganhar parâmetro `key` (instance_id do alvo) e usar `flow_waypoint` a cada ~0,15 s quando não há linha livre; se der INF ou empacar, cai no A* atual. `Enemy._chase` passa `target.get_instance_id()`. Testes no `smoke.gd` (`_check_nav`): agente pelo mapa chega, não entra em tile bloqueado, montagem < X ms, vários monstros = 1 mapa. Depois (c) e (d).
  - Base do smoke antes de mexer: 423 OK, 1 FAIL já existente ("npcs: ao se cruzarem não tremem", 3 trocas/s; olhar depois).
  - Rodar: `G=/c/Users/rianj/Godot/Godot_v4.6.3-stable_win64_console.exe; $G --headless --path . res://tests/Smoke.tscn -- --saves-dir=<pasta temporária>`
- [ ] **(c) NPCs da vila no NavService** (trocar `NpcNav` por vila e os desvios manuais do `VillagerNpc` por desvio local/separação).
- [ ] **(d) HPA\*** (portais entre chunks) para viagens longas fora da janela.
- [x] Árvores nos caminhos (2026-12-19): tronco em pé bloqueia o tile (`ChoppableTree._set_solid` → `NavService.set_obstacle`); cortada libera, rebrotou bloqueia.
- [x] Mina no gerador (2026-12-19): `gen_continent.py` lê `images/world/mina/mina.json`, grava o monte como tiles sólidos (cobertura ≥ 50%) e não põe árvore/objeto em cima (sorteio igual: só 3 chunks mudam). Apagados os remendos: corpo próprio da `MineSite`, `MineSite.blocks_tree` no `World` e `NavService.set_blocker`. Colisão por pedra (2026-12-19): o monte (maior pedaço) bloqueia a silhueta; pedra solta ou grupo: a silhueta inteira também (mesma regra de 50%), e o tile do centro de cada pedra sempre (pedra pequena não fica sem colisão); todas as pedras em pé vão para a camada ordenada pela base (antes as de baixo iam para o chão e o jogador ficava por cima). Arte mudou: `mina_site.py`, `mina_pecas.py` e depois `gen_continent.py`.
- [x] NPCs não se cruzam (2026-12-19): cada NPC andando conhece o trecho à frente dos outros (`VillagerNpc.ahead_points`, ~64 px). Se os trechos se encostam no mesmo instante, o de id menor refaz o caminho uma vez em volta do outro (`NpcNav.path_avoiding`, custo nas células) e segue reto; sem volta, espera parado. Passo da rotina agora é reto (`NpcManager.free_step`), sem escolher ângulo por quadro (era o tremido). Caminhos do `NpcNav` suavizados por linha de visão (a escada de tiles fazia trocar de direção). `separated_step` ficou só para escolta, fuga e guarda. Perseguição usa a animação `run` (inimigo e guarda; folha sem `run` anda).

## Missões v2 (2026-12-18)
- [x] Objetivos por qualquer ação (PlayerLog → `QuestSystem.on_log`): pick, boss, kill (tag/where), kill_npc, steal, enter, use_item, equip, spell, learn_spell, level, surrender, judged, deal, save_npc, help, say, event genérico.
- [x] `spawn_enemy` (monstros/chefes da missão, persistem no save), pistas (`hint`, grupo "Pistas" no diário), missão `anonymous` ("???"), assuntos de missão sem "Outro assunto…", lembrete da pista ao repetir, respostas dos NPCs no registro.
- [x] Mapa como item (`MAPA`, tecla M): vilas, você, "!" de missão, "?" de fatos.
- [x] Correr = Ctrl (liga/desliga e fica), dash = Shift, golpe também no Q; clique em menu não ataca.
- [x] Trigo cresce em ~1,7 dia de jogo, salvo no save, balança no vento, colheita com animação.
- [x] Arte nova da plantação (sem contorno, tufos na borda, 5 fases, cerca/espantalho): aplicada.
- [ ] Dados: pedido à IA em `docs/prompts/ia_missoes_v2.md` (consertar mina/Brida/Tomé, super missão, missões com ação, mapa no mercador).

## Reputação de vila
- [x] Reputação por crime, roubo, ajuda e salvamento; denúncia estilo GTA (só vira bandido se uma testemunha contar a um guarda); humor da vila (alarme, hostil, desconfiada); ícone na HUD com descrição.
- [ ] **Perdão (prefeito e afins).** A caçada (alarme) é temporária e acaba
      sozinha, mas "odiado" é fixo: a reputação não sobe com o tempo. Criar um
      jeito de pedir perdão, por exemplo falar com o prefeito, pagar multa,
      cumprir uma tarefa ou cumprir pena, que devolva a reputação a um nível
      aceitável. Hoje a reputação só sobe ajudando, cumprindo pedidos e
      salvando moradores (`NpcManager.REP`), e com "odiado" ninguém conversa.
- [~] **Rendição e líder (2026-12-17):** guardas atrás + Espaço = rendição; escolta até o líder (seguir ou é fuga: −10 rep e caçada); julgamento: multa, perdão (1x por vila), noite na cela, recusar. Líder por vila (`role: leader`: chefe/prefeito/rei; provisório `<vila>_lider` até a IA escrever). Matriz: `surrender`, `escort_fled`, `judged`, `deal`. Efeitos de fala `pay`/`rep`/`rep_min`; condições `village_rep_min/max`, `player_money_min`.
  - [x] 2026-12-19: vila com sede (quartel/hall): guardas levam até a porta e ficam dos lados; o líder espera DENTRO (`NpcManager.room_guests`), parado no fundo da sala; só a porta da sede abre durante a escolta; dentro dela não conta como fuga; guarda escoltando não é removido pelo spawn. Vila sem sede: como antes (líder lá fora). Fala `guard_escort_enter` (fallback no código) para a IA escritora.
  - Falta: falas/tópicos/missões do líder (pedido em `docs/prompts/ia_lider.md`), cela de verdade (hoje só pula a noite, e acorda dentro do quartel), sede nas outras vilas (só Brasa tem quartel), sala própria do quartel, `_offset` do relógio (cela) não vai no save.
- [ ] **Vila sem guardas:** hoje a testemunha denuncia sozinha depois do prazo mesmo sem guarda vivo. Decidir se vira "vila sem lei" e se dá para tomar a vila.

## Mapa e cidades
- [x] Continente procedural 2048x1600 (`tools/world/gen_continent.py`, `tools/world/continent.json`), biomas, rios, lagos, estradas. Saída em `world_data/continent/`.
- [x] Brasa com casas, portas e moradores (regra fundamental: casa nunca sobre rua ou caminho).
- [ ] Casas nas outras vilas; casas grandes de várias partes (grand, hall); arte de casas por espécie.
- [ ] Cidades sem NPCs (tharion, nerath, boreal, kragdor, drakthar, azhara, sangue, cinzas, ravendell, eterna, velmora): pedir à IA escritora.
- [ ] Inimigos por bioma (hoje só ogro e lobo).
- [ ] Minimapa / mapa-mundi (`preview.png` + regiões e vilas do world.json), com "?" nos fatos que tenham `map: {x, y}` e marcadores dos lugares da missão.
- [ ] Pontes visuais nos vaus.
- [ ] `world_data/map1` e `build_world.py` estão obsoletos (`stream_bench` ainda usa `map1.tmj`).

## Magias
- [ ] **Evolução de todos os feitiços.** Cada feitiço (fogo, água, terra, ar e os
      que vierem) terá níveis próprios: arte maior e mais elaborada, mais dano e
      mais velocidade a cada nível.
  - Feito: nível 2 existe (`spells/<elemento>_2`, gerado por
    `python3 tools/sprites/chibi.py --spells`). Por enquanto só é usado ao
    conjurar com cajado, que adianta um nível (`Player.spell_tier`).
  - Falta: definir como cada feitiço sobe de nível (uso, nível do personagem,
    aprendizado), o nível 3+ e se o cajado soma +1 a qualquer nível.

- [ ] **Grimório de feitiços (2026-12-17).** Cada elemento tem seu básico
      (`SpellConfig`): fogo/água/pedra = bola (projétil), ar = sopro (cone que
      empurra), raio = descarga elétrica, luz e sombra = feixe. Botões X e C,
      cada um com o feitiço escolhido no Equipamento (seção Magia, com grimório
      e 3 runas).
  - Feito: feitiços, botões X/C, carga sempre em movimento, tela de equipamento.
  - Falta: arte definitiva de sopro/raio/feixe (refs do usuário), itens de
    grimório e runas (hoje só os espaços), mais feitiços por elemento para
    aprender, elementos raio/luz/sombra como elementos de personagem/vila.

- [ ] **Humano aprender magia.** O humano nasce sem magia (sem o botão X) e
      precisa aprender; definir como (professor, livro, missão). Para testar,
      use o menu de debug (F1 › Personagem › "Aprender a magia do elemento").

## Sistemas de NPC (pilares)
- [x] **1) Identidade:** feita em JSON, não em `.tres` (`data/npcs/<vila>.json` → `NpcDef`).
  - Personalidade, valores, vínculos, conhecimentos, visual, `places`.
  - NPCs genéricos por vila e espécie; NPCs únicos no piloto Brasa (Tomé, Brida, Osvaldo).
- [x] **2) Estado dinâmico salvo:** `NpcState` em `GameData.npc_states`.
  - Humor, relação, confiança, `talk_days`, `asked` (com contagem do dia), flags, memória, pedidos.
- [~] **3) Rotina:** existe (`NpcRoutine` e `routines.json` por papel; spawn por hora e por célula; aproximação de fora da tela; limite por papel).
  - **Comportamento no jogo ainda a validar → ver "NPCs no jogo".**
- [x] **4) Interação:** conversa viva.
  - **Caixa de diálogo:** `DialogueBox` não pausa o jogo, as opções ficam discretas e as falas saem em balões.
  - **Tópicos:** `DialogueTopics`. Os tópicos têm `requires`/`when` (`DialogueRules`), continuações escritas dentro da própria fala e variantes de rótulo com respostas próprias (cada uma uma vez por dia).
  - **Seleção de falas:** `DialogueBank.pick_fresh` (sem repetir) por intent e tags.
  - **Memória da conversa:** assunto encerrado sai do menu; quem repete a pergunta no mesmo dia ouve "já te falei" e, da 3ª vez em diante, o assunto some.
  - **Conhecimento:** fatos (`facts.json` e fatos de missões) em `GameData.knows`; aviso "Você descobriu".
  - **Pedidos simples** de item (REQUESTS).
  - **Nomes:** `who_are_you` vira "Qual é o seu nome?" e aparece mesmo sabendo o nome do jogador; `my_name` some com `player_name_known`; falas de banco com `{player}` são filtradas antes do nome conhecido.
  - **Fofoca de pessoas e paradeiro:** `chat` só usa `rumor_lines` autoradas (sem frase genérica/loop), registra em `GameData.known_people` e não entrega `rumor_fact`; depois oferta "Sabe onde está X?" (`ask_about:<id>` / `person_where`) com localização pela rotina/construção/direção/ação; nem todos sabem ou falam. A pessoa procurada conta o próprio fato (Tomé → Brida inicia a missão). Falar com a pessoa marca `known_people[id].met = true` no save e remove a pergunta sobre ela, liberando a próxima prioridade.
  - Prompts: `docs/prompts/ia_falas_conversas.md` (seções 1–10).
- [x] **Missões:** árvore com vários caminhos e finais (`QuestDB`, `QuestRules`, `QuestSystem`, `QuestPickup`, `QuestJournal`).
  - **Objetivos:** collect, talk, reach, know, flag, var, kill, wait, cond, manual. **Saídas:** `next` e `watch`.
  - **Gatilhos de mundo:** `triggers` (reach/when) iniciam missões sem conversa; nó `unknown` mostra só a descoberta até o NPC explicar (`reveal`). Ex.: mina, ponte e cais.
  - **Atores** ligados a um NPC; efeitos de missão também nas falas; itens no chão.
  - **Na tela:** rastreador na HUD com caixinhas; diário na tecla J.
  - Missão teste: `data/quests/pocao_curandeiro.json`. Prompt: `docs/prompts/ia_missoes.md`.
- [~] **5) WorldDirector / simulação offline (2026-12-17):**
  - Feito: `WorldDirector` lê `data/world/events.json`, sorteia eventos por vila com seed (slot + dia + vila), tick ao virar o dia com o jogador na vila, simulação "enquanto você estava fora" ao voltar (até 3 dias, `max_total`), `village_sim` e `last_sim_playtime` no save. Eventos entram na matriz (`world_event`) e os NPCs reagem com `world_reaction`.
  - Feito: **registro completo do jogador** (`PlayerLog` + `ActivityLogger`): lugares, construções, caminhada, conversas e cada pergunta, itens pegos/usados, dinheiro, equipar/desequipar, golpes e feitiços, dano/cura, nível, feitiços aprendidos, missões, reputação, fatos, crimes, mortes, saves. Totais em `player_counts`. Aba "Registro" no diário (J).
  - Feito 2026-12-18: morte de NPC com causa (monstro no dia ou ferido há até 3 dias; líder/missão protegidos), visitante (3 dias), bebê, roubo deixa mercador sem estoque, comida (fome paga o dobro pela comida, fartura metade; vender comida na fome = "fed_village"), NPC comenta o que a matriz sabe do jogador (player_deed). Sem simulação com o jogo fechado (decidido).
  - Falta: falas dos dados para player_deed / food_mood (IA escritora).
- [ ] **6) Mente de combate (boss/monstro):** não começou.
  - FSM em `Enemy` (patrulha, busca, ataca, foge, chama ajuda, enrage), personalidade por tipo, boss com fases.
  - NPC e inimigo já se enxergam (guarda luta, monstro ataca NPC); falta a FSM do inimigo.

## Pendências menores
- [ ] Trocar a missão acompanhada sem abrir o diário (tecla).
- [ ] Achados da auditoria de falas para a IA escritora:
  - cumprimento de estranho sem variedade;
  - `danger_warning` repetitivo;
  - uma fofoca com mais de 90 caracteres (`goss_44cc672969`);
  - falas do banco ainda sem `next` próprio;
  - variantes do `chat` sem `replies`.
- [ ] Cadeia de eventos do piloto ("enquanto você estava fora"), que depende do pilar 5.

## Direção (decidida)
- **Híbrido:** núcleo determinístico (simulação, conteúdo autoral, RNG com seed). A IA entra só como tempero ou ferramenta de autoria.
- **Regra:** o jogo decide o que acontece; o texto narra, selecionado do banco.
- A IA runtime NÃO é o núcleo. **Divisão de trabalho:** outra IA escreve os dados (`data/npcs`, `data/dialogue`, `data/quests`); este lado escreve só o código e os prompts em `docs/prompts/`.

## Notas / riscos
- Determinismo: RNG com seed (slot + dia + id) na simulação e na escolha de falas.
- Simulação offline em fatias ou resumo, não frame a frame.
- NPCs essenciais protegidos (morte só com regra narrativa).
- Conteúdo escala por dados (JSON), não por código.
- Testes sempre com `--saves-dir`. O smoke está em 344 OK.

## Conteúdo baixado (assets_src/) — 2026-12-16
- [x] Ícones Icons32x32 → images/items/icons/ (madeira, couro, trigo, erva, cogumelo-azul, osso…)
- [x] Árvores Forgotten Memories (rust/teal/birch/fir/willow) nas paletas das regiões
- [x] Arbustos (5 cores) e pedrinhas espalhados pelo mundo (images/pack/fm.*)
- [x] Água com cáustica animada do Forgotten Memories (shader do chão)
- [x] Esqueletos (4 visuais) e goblins (4 + 2 chefes) como inimigos
- [x] Personagens chapados, sem contorno, menos chibi (referência: goblins)
- [x] Draco meio-dragão meio-elfo sinistro; fada misteriosa
- [ ] Dragão de verdade como ser lendário (futuro; o Draco jogável é o meio-elfo)
- [ ] Usar os outros 78 ícones (lingotes, gemas, comida…) quando houver itens
- [x] Tocha (assets_src/misc/torch) como item "light" (na mão: corpo _tocha de tools/sprites/torch_arm.py)
- [ ] Goblins/esqueletos só têm vista de lado/diagonal: ataque à distância do caçador
- [ ] Tileset do Forgotten Memories (penhascos, ponte, cercas) ainda não usado
- [ ] Animais (assets_src/misc) só referência: estilo com contorno grosso

## Personagens pelas referências do usuário — 2026-12-16
- [x] Draco (3 estágios × 4 elementos) a partir de assets_src/draco_ref (tools/sprites/draco_ref.py)
- [ ] Fada (assets_src/fada_ref), magos (assets_src/mago_ref), humanos (assets_src/humano_ref)
- [ ] Ver o draco novo andando no jogo (só conferido em prévia)
- [x] Bonecos (humano, anão, magos, fadas, equip, fx, feitiços) voltaram à versão de 2026-12-15; tentativas de hoje guardadas fora do projeto

## 2026-12-18 (tarde)
- [x] Corrida desliga ao parar; Ctrl religa.
- [x] Missões: efeito `interact` (rótulo/animação/troca de visual) + objetivo `interact`.
- [x] Matriz indexada (GameData.world_tally): known_counts por vila/aliadas/vidente em ~0,15 ms; condições knows_event_*, fame_*.
- [x] Plantação: 5 culturas (CropConfig), sementes, tecla T troca semente; arte nova sem contorno, fases seed/young, tufos na borda.
- [x] NPCs perto do jogador sempre aparecem; sem casa = fica do lado de fora.
- [x] Ogro e lobo sem contorno (tools/sprites/deoutline.py via build_sprites "deoutline").
- [ ] Arte própria por cultura (images/farm/<cultura>_<fase>.png) e ícones de semente.
- [ ] Mercador/lavrador vendem sementes (IA de falas, ia_missoes_v2.md 1.8).

## Mina velha (2026-12-18)
- [ ] Usuário: a mina não existe no mapa, sem "fechar", sem explorar, sem NPC contando a história, sem trama; história de ~15 min. Prévia da arte (entrada aberta/fechada, caverna) em aprovação. Depois: entrada no mapa, caverna com salas, lugares da missão dentro, NPC posto pela missão, prompt da trama para a IA escritora.
- [x] Entrada no mapa (tools/world/mina_site.py -> images/world/mina/, scenes/world/MineSite.gd): monte de pedra do Wall.png recolorido, buraco, pedras soltas, trilha apagada, sem árvores em cima, colisão. Versão selada troca sozinha quando a missão termina em mina_selada.
- [x] Mancha fina no rio (shader do chão: stain_mask/stain_amount) até Brasa; some só com mina_selada; com Osvaldo fica. ctx `river_stained` p/ falas.
- [ ] Dados da missão (outra IA): docs/prompts/ia_mina_velha.md — mover place para a boca (16756, 8584), ação "fechar", falas river_stained, trama 15 min.
- [ ] Interior da caverna com salas (prévia da arte antes).
