# TODO antigo (arquivado em 01/01/2027). A lista viva é o `TODO.md` da raiz; aqui ficam os detalhes das decisões.

## >>> PAROU AQUI (28/12/2026): ler `docs/agentes/resumos/coordenador.md`

### Estado em 23/12 e fila completa
**No jogo e testado (640 OK, save antigo abre):** 25 espécies com corpo próprio, uma espécie por cidade (só a capital mistura), machado novo, desenho novo dos goblins, queda da morte corrigida, conversa de longe com quem atende em balcão, bancada ou barraca.

**Juntado em 23/12 à noite (casa):**
- `criaturas`: ogro, minotauro, morte dos esqueletos e goblins na mina, com o dano no quadro do acerto.
- `relacoes`, parte 1: lore e tabela dos 25 povos. **Grade aprovada pelo usuário.** Ele achou pouco só 5 pontos e pediu uns 100: estão em `docs/lore/CEM_PONTOS_DOS_POVOS.md`, **aprovados em 24/12**.
- **Relações entre povos: os 100 pontos estão no jogo desde 24/12** (`docs/systems/RELACOES_NO_JOGO.md`): as 8 mecânicas e as falas dos 25 povos (`data/dialogue/especies.json`). Som de bater no metal aprovado. Os 29 apelidos entre povos: **aprovados em 28/12**. Sem teste: save de mapa antigo.

Tudo sobre os agentes (regras, tarefas, estado): `docs/agentes/PASSAGEM.md`.

**Fila, nesta ordem (até 2 agentes por vez, sempre com prévia antes de arte):**
0. ~~Índice do código do jogo~~: feito em 28/12 (`tools/indice_codigo.py`, resumo em `docs/agentes/resumos/indice.md`).
1. ~~Arco~~: feito em 23/12, no jogo.
2. Estilos dos 25 povos: no jogo desde 23/12 (feranos = seis animais: urso, felino, lobo, raposa, javali, cervo).
   - **Draco novo no jogo desde 24/12**: 3 estágios, chifres Curvo, Carneiro, Lança e Coroa, magia saindo da boca. Sem gênero, decidido em 28/12: draco não precisa de fêmea. Cone de fogo fica para o especial (E), em `TAREFA_ESPECIAIS.md`. A ver: a ficha ainda diz "descendente mutado de elfos escuros"; no retrato do HUD o pleno fica pequeno por causa da asa.
   - **Efeitos e sensação das ações** (usuário, 24/12): "falta efeitos especiais, mais fumaça no dash, tremidas se encaixar, efeitos de tela, efeito de velocidade, hoje tá tudo meio estático"; satisfatório e suave. **Na `main` desde 25/12**, com a fumaça e a freada do dash aprovadas (freada em todos os povos). Corpo branco no golpe: **aprovado em 28/12**. Riscos na borda da tela: **saem**, e entra um borrão de movimento (usuário, 28/12), leve o bastante para a placa fraca do trabalho; `arte`, depois do lote 3, com prévia. A conferir depois: sons (ninguém ouviu), neve, deserto, noite, dentro de casa.
3. **Teclas (X magia, C cura, E especial) e o especial de cada povo**: `docs/agentes/TAREFA_ESPECIAIS.md`, `docs/systems/ESPECIAIS.md`. **5 primeiros aprovados e na `main` em 25/12** (humano, anão, mago, salino, cauri). **Os outros 20 aprovados e na `main` em 25/12.** Junto entrou a regra dos elementos: só mago, fada, draco e humano escolhem elemento (Arcade); dez povos têm elemento fixo e os outros onze nenhum (`elementos` em `nascimentos.json`). **Guarda usando o golpe do povo dele e elementos novos (luz do aurino, natureza dos povos da floresta) aprovados e na `main` em 25/12.** Fada pode ser de natureza (usuário, 25/12): cor B aprovada em 25/12 (cabelo de flor com folhas); **folhas na `main`**; a escolha na criação abre com o feitiço básico (`TAREFA_MAGIAS.md`). Falta vê-la no jogo. **Ícones da tecla E na `main` em 25/12.** Falta: som de cada golpe e morador comentando. Elementos novos (natureza, trevas proibida, raio, tempo, tóxico): na `TAREFA_MAGIAS.md`.
4. **Reencarnar no modo ???**: `docs/agentes/TAREFA_REENCARNACAO.md`, `docs/systems/REENCARNACAO.md`. **Aprovado e na `main` em 25/12**, com a voz do mundo. Falta: morrer dentro de casa e na mina, save antigo de verdade e som. Consequências por reencarnação: **não terá lista** (usuário, 28/12: "só aleatório mesmo"); fica só o sorteio.
   - **Câmera e vento da corrida travados** (usuário, 25/12): `docs/agentes/TAREFA_CAMERA_E_VENTO.md`, na primeira vaga.
   - **PRÓXIMO DA FILA (usuário, 25/12): animais comuns**, desenho, lugar, bandos e quem foge de quem, um agente só: `docs/agentes/TAREFA_ANIMAIS.md`. Vem antes da trilha da curiosidade.
5. **Mortes, árvore, ogro e lobo** (usuário, 25/12): `docs/agentes/TAREFA_MORTES.md`. Morte própria para todos os seres, queda da árvore refeita, ogro raro (só ganha a morte, o visual já está refeito) e lobo em bando, com visual novo.
   **Monstros, 20 espécies**: `docs/agentes/TAREFA_MONSTROS_20.md`. **Lote 1 aprovado e na `main` em 25/12.** **Lote 2 na `main` em 25/12;** depois os 8 animais comuns, junto com o lugar em que nascem, os bandos e quem foge de quem, num agente só (`docs/agentes/TAREFA_ANIMAIS.md`), e o lote 3.
6. **Trilha da curiosidade** (usuário, 25/12): `docs/agentes/TAREFA_DESCOBERTAS.md`. **28/12:** a missão do sapo era só exemplo e fica desligada; a mecânica do branch `descobertas` serve às missões iniciais, começando pela mina de Brasa. Ver já é descobrir; descoberta vira dúvida, conversa, lenda, lugar, e a missão começa no lugar. Base das missões.
   - **Missões dúvida** (usuário, 25/12): `docs/agentes/TAREFA_MISSOES_DUVIDA.md`. Começam por 1 a 3 anotações. Ordem: sapo e rio (piloto), mina de Brasa ajustada (modelo), lote 1, secundárias aprovadas (urso, terra morna, chave, boato, túmulo, salamandra).
   - **Missões iniciais**, todas no formato dúvida: `docs/agentes/TAREFA_MISSOES_INICIAIS.md`. **11 sinopses aprovadas em 25/12**, cada uma com um fio do Fluxo. Lote 1: Ravendell, Areal, Brisa, Forte Rubro, logo depois da trilha.
7. **Drops lógicos em tudo** (usuário, 25/12): `docs/agentes/TAREFA_DROPS.md`. Cai o que a coisa tinha; entram carne, comer, assar e saquear morto. **Na `main` em 25/12**; faltam os 15 ícones e as falas.
8. **Povos e bichos** (usuário, 25/12): `docs/agentes/TAREFA_POVOS_E_BICHOS.md`. Cada bicho sente cada povo de um jeito: draco assusta todos, humano não assusta vaca, ferano não assusta nada, umbrali não é atacado por criatura do Fluxo. Pode começar. Primeiro a tabela, para ele trocar.
9. **Magias, muitas** (usuário, 25/12): `docs/agentes/TAREFA_MAGIAS.md`. Acervo comum por elemento, e conjuração e magias só de mago, fada, draco e aurino. Primeiro a lista, para ele cortar.
10. Armas e armaduras por povo: `docs/agentes/TAREFA_GOLPES.md`.
11. Interiores por tipo de casa e povo: `docs/agentes/TAREFA_INTERIORES_2.md`. Não depende dos outros.
12. Roupas, 3 exclusivas por povo: `docs/agentes/TAREFA_ROUPAS.md`. Depois das armaduras.
13. Retoques no mapa (postos de guarda, barracas: `arte`) e lua cheia a cada 8 dias (`codigo`).
14. Entrar no escuro (portões, mina, grutas): `docs/agentes/TAREFA_ENTRAR_NO_ESCURO.md`.
15. Revisão das animações de ataque com armas: `docs/agentes/TAREFA_REVISAO_ATAQUES.md`. Sempre por último.

**Um modelo para cada trabalho (usuário, 25/12: economizar sem perder qualidade).** Agentes em `.claude/agents/`, regras em `docs/agentes/REGRAS.md`; cada tarefa diz no topo quem faz cada parte.
| Agente | Modelo | Faz |
|---|---|---|
| `arte` | Opus | tudo que se desenha ou se mexe, pela página `docs/agentes/ANIMACAO.md` (no lugar da skill codixel) |
| `codigo` | Sonnet | código comum, tabelas, testes, ligar no jogo a arte aprovada |
| `historia` | Sonnet | falas, missões, lore |
| `apoio` | Haiku | conferências e trabalho repetitivo |
| coordenador | Opus | revisa tudo antes do usuário ver, código delicado, juntar na `main` |

Duas vagas: uma de `arte` (segue 5, 9, 10, 11, 12) e uma de `codigo` ou `historia` (segue 6, 7, 8 e o que a arte aprovada liberar). Trabalho que não sair bom no modelo menor volta para o Opus.

Teaser: aprovado em 23/12 (`docs/TEASER_PASSOS.md`); regravar só quando o usuário pedir.

**Agentes curtos (usuário, 28/12):** uma tarefa pequena por agente, resumo em `docs/agentes/resumos/` e fim perto de 100 mil tokens. Regra em `docs/agentes/REGRAS.md`.

**Próximos agentes, já divididos:** 0) testes rápidos (`codigo`, `TAREFA_TESTES_RAPIDOS.md`, rodando em 28/12); 1) mina de Brasa (dados prontos, `codigo` testando em 28/12); 2) **combate**: empurrão, vida e dano (`codigo`, `TAREFA_COMBATE.md`, pedido de 28/12), depois que a otimização entrar; 3) ligar o lote 3, **aprovado em 28/12** (`codigo`, `TAREFA_LOTE3_NO_JOGO.md`); 4) borrão de movimento (`arte`, `TAREFA_BORRAO.md`); 5) uma cidade por agente (`historia`), e o que cada ficha pede ao `codigo`.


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
- [~] **(c) NPCs da vila no NavService** (2026-12-20, Linux):
  - [x] Grade única: `NpcNav` apagado; `NpcManager._nav_for` devolve `world.nav` e o `VillagerNpc.nav` é o `NavService`. Sem grades por vila nem reconstrução por chunk. `NavService.find_path` ganhou `avoid` ({tile: custo}, pesos voltam depois; o atalho suavizado não corta esses tiles) e a API dos NPCs: `path()` (fora da grade vai reto até o destino), `path_avoiding()`. Smoke: "npcs: caminham na grade global", "npcs: desvio do trecho de outro NPC" (427 OK).
  - [x] Bolsão (regra única da grade): `NavService.Grid` rotula as áreas conectadas aos poucos (~28 ms no total, dentro do orçamento; refaz quando um tile muda) e `free_near`/`nearest_free` só devolvem tile da área principal (a maior). Vale para todos.
  - [x] Multidão num lugar só (`NavAgent`, seção "Multidão"; lista em `NavService.register/near/body_at`): trecho à frente, quem cede (prioridade: escolta 3-slot > fuga/perseguição 1 > rotina 0; empate: id), contorno em volta do trecho do outro (custo na grade), espera, passo que não entra em ninguém (`step_toward`), contorno ao empacar, `make_way`, `unstack`. Rotina, escolta, fuga e perseguição do guarda usam o MESMO passo (`VillagerNpc._walk_status` → `NavAgent.follow`). Apagados do `NpcManager`: `free_step`, `separated_step`, `_steer`, `npc_at`, `_blocked_by_npc`, `crowded`; do `VillagerNpc`: `_escort_sidestep`, conflito/progresso/make_way próprios e o "vai reto se for missão". Jogador e inimigos entram na lista como corpos (NPCs desviam deles).
  - [x] Inimigos na mesma regra (`NavAgent.chase`: caminho/linha de visão do `steer` + `yield_scan` + `step_toward` + `make_way`, devolve a velocidade para a física; perseguindo = prioridade 1, o alvo pode ser alcançado). Indo reto ao alvo, o trecho à frente é a reta até ele. Smoke: "nav: perseguidores de frente passam sem se atravessar".
  - Instável (já era): "npcs: ao se cruzarem não tremem" falha ~1 em 3 rodadas (3 trocas/s).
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
- [ ] **Novos golpes e magias para as evoluções (2026-12-21).** Cada estágio de
      evolução (mago, fada, draco) ganha golpes e magias próprios, não só o visual.
- [ ] **Evolução de todos os feitiços.** Cada feitiço (fogo, água, terra, ar e os
      que vierem) terá níveis próprios: arte maior e mais elaborada, mais dano e
      mais velocidade a cada nível.
  - Feito: nível 2 existe (`spells/<elemento>_2`, gerado por
    `python3 tools/sprites/chibi.py --spells`). Por enquanto só é usado ao
    conjurar com cajado, que adianta um nível (`Player.spell_tier`).
  - Falta: definir como cada feitiço sobe de nível (uso, nível do personagem,
    aprendizado), o nível 3+ e se o cajado soma +1 a qualquer nível.

- [ ] **Grimório ensina de verdade (28/12).** Hoje só o menu de testes chama `learn_spell`; quem não nasceu do Éter não tem como aprender.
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
- [ ] Fada: dois modelos de asa alta saem até 13 px do topo do quadro em todas as animações, até parada (estágios 2 e 3). Aumentar a célula das folhas dela. (visto em 25/12)
- **Próximo da fila, muito importante (usuário 23/12): relações entre as espécies.** Temperamento de cada povo com forasteiros (hostil, preconceituoso, amigável, rústico que não fala, elemental que ignora mortais...), opinião de cada povo sobre os outros com razão na lore (ex.: humano despreza vultari), quase tudo pode melhorar, poucos pares têm teto; e falas por espécie, não só por profissão.
- [ ] Arco: refazer a pose de tiro (arco em pé, corda sempre visível, um braço firme no arco e o outro puxando); a corrida com arco está aprovada. Prévia antes.
- **Roupas das 25 espécies: agente próprio, logo depois do de armas e armaduras.** 3 exclusivas por espécie, do bioma dela, respeitando cauda, chifre, asa etc., combinando com as armaduras; prévia antes.
- [ ] Agente dos interiores (meio da fila, usuário 23/12): interior próprio por tipo de casa e povo (floresta, gelo, areia, lava, mar...), reaproveitando salas e móveis; hoje todas são iguais às da vila humana. Prévia antes.
- **Penúltimo da fila: entrar no escuro.** Em todo buraco sem porta (portões da muralha, boca da mina, grutas, escadas) a pessoa vai escurecendo e apagando pela distância que andou para dentro, e volta aos poucos ao sair. A peça nunca fica transparente (versão reprovada em 2026-12-23). Regra única por dado, para jogador, NPC e criatura; prévia antes de entrar no jogo.
- **Último da fila: revisão das animações de ataque com armas** (todas as espécies e criaturas, todas as armas, 8 direções): mão no cabo, direção do acerto, quadro do dano, roupa e cabelo acompanhando. Prévia antes.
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
- [x] Tocha (assets_src/misc/torch) como item "light" (na mão: pose "tocha" de tools/sprites/hold_arm.py)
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

## Modos de jogo (usuário, 2026-12-22)
Tela inicial: "OUTLANDIU: Escolha como viver neste mundo".

**??? (Experiência original): "Uma vida. Muitas existências."** O nome fica "???" por enquanto: desperta curiosidade.
- [ ] Espécie, nascimento, família e vila aleatórios (tabela em "Nascimento" abaixo).
- [ ] Uma vida por encarnação; ao morrer, reencarna.
- [ ] As memórias permanecem por influência do Fluxo.
- [ ] Relações, reputação e reconhecimento precisam ser reconstruídos.
- [ ] O mundo continua existindo independentemente do jogador.

**Arcade: "Viva Outlandiu do seu jeito."**
- [ ] Escolhe a espécie e onde começar; sem reencarnação; mais livre, sem a pressão de perder uma vida.

**Regras fixas**
1. Memória não é reconhecimento: você lembra das pessoas, elas não necessariamente lembram de você.
2. O mundo não reinicia: cidades, personagens, acontecimentos e consequências continuam depois da sua morte.
3. Reencarnação não é imortalidade conveniente. [ ] Definir como funciona, os limites e se há consequência além de perder relações e reconhecimento.
4. Não reencarna necessariamente na mesma espécie ou região.

**O que isso deve render no jogo:** depois de 80 horas com uma comunidade, você morre e renasce longe, talvez de outra espécie.
O antigo amigo não reconhece seu rosto, o comerciante não confia em você, a família que você ajudou segue a história dela sem
você, e talvez alguém encontre registros da sua encarnação anterior. [ ] Registros da vida anterior no mundo (túmulo, carta, diário, boato).

## Nascimento no modo ??? (usuário, 2026-12-22; soma 100%)
| Cidade | Espécie | Chance |
|---|---|---|
| Brasa | Humanos | 20% |
| Nerath | Anões | 12% |
| Velmora | Magos | 12% |
| Maré | Ribeirinos | 9% |
| Porto do Sal | Salinos | 8% |
| Areal | Cauris | 7% |
| Brisa | Verdanos | 7% |
| Limoeiro | Âmbaros | 6% |
| Ravendell | Cinzentos | 5% |
| Pedrafria | Glacianis | 5% |
| Forte Rubro | Feranos | 5% |
| Vale da Lua | Lunari | 4% |
- [ ] Trocar o sorteio de VillageConfig.reincarnate() por esta tabela (dados, não código).
- [ ] Falta corpo jogável de 9 destas espécies (só há humano, anão, mago, fada e draco): depende do trabalho de "povos".
- [ ] Fadas e dracos só no Arcade (decidido 2026-12-23).
- [ ] Uma missão inicial em cada um dos 12 pontos de nascimento. A de Brasa é a Mina.

## Armas, armaduras e ataque especial por espécie (usuário, 2026-12-23)
- [ ] Só começa depois de corpo, cores e estilos das 25 raças prontos.
Pedido: armadura condizente com espécie e bioma (cauri nem precisa); armas preferidas por espécie (salino: lâminas e tridentes); especial próprio com um melhorante.
Teclas: X continua magia (um feitiço só, escolhido no Equipamento) · C vira cura · E sai da cura e vira o especial. Clique/Z/Q = golpe comum.
| Espécie | Especial (E) | Melhorante | Armas preferidas (+15%) | Armadura |
|---|---|---|---|---|
| Humano* | soco forte | atordoa 0,6 s | espada, qualquer | gibão ou ferro |
| Anão* | cabeçada | derruba 1 s, alcance bem curto | machado, martelo (novo) | placas de Nerath |
| Mago* | soco com Fluxo | empurra longe; próximo feitiço custa metade | cajado, adaga | manto de Fluxo |
| Ribeirino | jato d'água com a palma | leque, empurra, lento 2 s | lança de pesca (novo), arco | couro de peixe |
| Salino* | giro de cauda | em volta, sangra 3 s | tridente (novo), lâmina de coral | couraça de conchas |
| Cauri* | cabeçada com o chifre | provoca 0,8 s e recebe metade do dano nesse tempo | cimitarra | nenhuma |
| Verdanos | galhada no chão | raízes prendem 1,2 s | arco, adaga de espinho | casca trançada |
| Âmbaro | cuspe de resina | metade da velocidade 2,5 s | foice de ervas, cajado | nenhuma |
| Cinzento | salto da sombra | surge atrás; alvo perde de vista 1 s | adagas, arco | couro negro |
| Glaciani | sopro de gelo | congela 1 s | lança de gelo, machado | placas de gelo e pele |
| Ferano | bote | salta até o alvo, sangra 3 s | garras de osso (novo tipo) | colete de caça |
| Lunari | feixe da lua | cura parte do dano, mais forte à noite | cajado lunar, adaga crescente | manto estrelado |
| Fada | pó de encanto | adormece em volta 1,2 s | - | - |
| Draco | sopro do elemento | queima 3 s | - | - |
(* definido pelo usuário; o resto proposto por mim, ele pediu "você cria o resto de maneira condizente".) As outras 11 raças: mesma análise, com o corpo delas na mão, antes de codificar.
Código: tudo em dado (data/world/especies.json: `especial`, `prefere`), efeitos genéricos no Enemy/NPC (atordoa, provoca, lento, prende, sangra, dorme), sem if por espécie. Antes: definir o que grava em PlayerLog/WorldMemory (ex.: usar especial na vila) e como NPC reage. NPCs usam o especial e a arma preferida da raça; lojas vendem o do bioma.

## Descoberta progressiva do Fluxo (usuário, 2026-12-22)
Liga as missões locais à grande trama sem campanha linear: primeiro o jogador vive no mundo; depois, se tiver curiosidade, descobre o que há por trás.
- [ ] Começo: ele não sabe dos totens. As vilas têm missões e conflitos próprios; o Fluxo pode ser citado, sem motivo para investigar.
- [ ] Primeiro contato (`fluxo_descoberto`): documento, comentário de NPC, inscrição, pesquisador, manifestação. Libera perguntar sobre o Fluxo.
      **O primeiro exemplo é a missão da Mina, quando ele toca na pedra.**
- [ ] `fluxo_investigacao`: NPCs, documentos e missões dão informações diferentes.
- [ ] `estruturas_conectadas`: percebe semelhanças entre regiões distintas.
- [ ] `rede_fluxo_descoberta`: os totens são parte de uma estrutura muito maior. Depois, a trama se divide em arcos por região.
- [ ] Três registros separados, nunca uma flag só: **Descoberta** (achou uma referência), **Conhecimento** (entendeu um fato), **Conexão**
      (relacionou duas ou mais descobertas). Achar um totem não é saber para que serve; ver que dois se parecem não é saber da rede.
- [ ] Cada nascimento chega à trama por um caminho: Nerath numa escavação, Velmora em registros de pesquisa, Coração da Floresta em histórias da natureza, Brasa na mina.
- [ ] Referência não libera a mesma conversa em todos: depende de personalidade, profissão, cultura e experiência. O ferreiro sabe de minerais
      estranhos, o pesquisador sabe de teorias, ninguém sabe tudo. A flag autoriza o jogador a investigar, não faz o mundo todo saber.

## Conversas (usuário, 2026-12-22)
- [ ] Corrigir diálogos tortos, sem nexo e nomes que o jogador nunca viu.
- [ ] O que dá para perguntar vem direto do que o jogador sabe ou descobriu.
- [ ] Assunto de missão tem prioridade com o NPC, sem precisar ficar puxando conversa.

## Mina (usuário, 2026-12-22)
- [ ] Reconstruir a mina da missão (única ativa), por fora e por dentro, no novo estilo de construções do mapa. Prévia antes.

## Guia por mancha na borda da tela (usuário, 2026-12-22)
- [x] Mecânica global pronta (scenes/ui/PointHints.gd, dados em data/world/guia.json). Ligada só na mina por dentro, a pedido dele.
- [ ] Ligar no mundo quando ele quiser: pôr os tipos em "ativos" no guia.json. Para os pontos soltos, o gerador grava "points" (id, kind, x, y) no world.json.

## Legenda no rodapé (2026-12-22)
- Objeto que fala e narração saem em legenda (`scenes/ui/Caption.gd`, cores em `data/ui/legendas.json`). Balão continua para NPC, criatura e o jogador (fala e pensamento).
- Nos JSON de missão: `say` do objeto (`voice` escolhe a cor), e `toast` (algo que acontece no mundo) vão para a legenda. Texto do nó e pistas são do diário: nunca na legenda. Avisos do sistema ("Nova missão", "+moedas") continuam no aviso pequeno.
- Folhas (aprovadas e no jogo): `scripts/ui/Folha.gd` + `ui/shaders/folha.gdshader`. Bilhete solto, caderno (vira página) e diário (J) usam a mesma folha. O tipo de cada nota fica em `data/ui/folhas.json` (`nota`, `caderno` ou `narracao`, que sai na legenda); nota nova sem linha lá vira bilhete.
- `{dir:lugar}` nos textos de missão agora funciona também para lugares do nível da missão; o registro mostra o título da missão.

## Área de busca das missões no mapa (2026-12-22)
- Mapa (M): cada missão ativa mostra manchas vermelhas onde procurar (`scripts/quest/SearchArea.gd`, `QuestSystem.search_areas`). Em vila a mancha junta o alvo e as casas mais perto (3 ao todo); fora de vila é um círculo deslocado do ponto. Clique diz o que é ("casa de Osvaldo", "trabalho de Osvaldo"), Enter marca destino.
- Sai dos dados do objetivo (`actor`, `place`, `target`/`ref`, `tag`, itens a pegar). Pessoa já citada no texto da missão também ganha mancha. Quem sabe só "descobrir" (sem alvo nos dados) fica sem mancha.
- De perto o mapa desenha as casas das vilas vistas e as de dentro das manchas; o zoom máximo vale para qualquer tamanho de mundo.
- Mapa refeito a bico de pena sobre papel velho (`WorldMap.gd`, `map_folha`, `map_paper`, `map_ink`, `map_fog`). O usuário não quer cara de colagem: só tinta, hachura e aguada fraca; nada de cor chapada, peça com fundo ou arte exata do jogo. O não explorado é papel em branco, sem nome, vila, estrada nem relevo (as manchas de missão aparecem mesmo assim). Estradas, ruas, rios e costa saem das grades do mundo. Símbolos e aguada por bioma em `data/ui/mapa.json`; ícones em `images/ui/mapa_simbolos.*` (`tools/ui/mapa_simbolos.py`).

## Casais, famílias e amigos (usuário, 2026-12-22)
- [ ] Casais que moram juntos, têm lembranças em comum e falam dos outros NPCs; amigos com relacionamento.
- [ ] NPCs extras nas vilas, morando nas casas que já existem (424 das 470 casas ocupadas têm 1 morador). Não criar casa nem mexer no mapa.
- [ ] Os outros NPCs ganham relações entre si, inclusive família em outras vilas.

## Mundo novo no jogo (2026-12-22)
- [x] Mapa 5120x4000, 21 cidades com estilo, ruas e enfeites próprios, capital murada, mina nova por dentro e por fora, pontos de interesse irregulares, mapa a pena lendo as ruas novas. Testes: 461 OK, missão da mina 12/12, capital 60 OK.
- [x] Vila Brasa menor: 24 casas (`homes` em `tools/world/continent.json`; antes 52).
- [x] Save do mapa antigo é convertido ao abrir (`WorldMove.gd`).
- [x] Mina: monolito numa sala afastada, no fim de um corredor próprio com o papel; o gerador recusa layout em que a pedra apareça de outra parte da mina.
- [ ] Teste "ao se cruzarem não tremem" falha de vez em quando (1 em 4 rodadas): achar a causa.
- [ ] 10 cidades ainda sem moradores escritos.
- [x] Colisão e ordem de desenho medidas do desenho em todas as peças (2026-12-23, `tools/world/pegada.py`, docs/REVISAO_COLISOES.md). Restam 27 ruínas com falhas de poucos pixels; em `ruina_33`, `ruina_83` e `ruina_98` o NPC não chega ao meio.

## Memória dos NPCs, parte 2 (2026-12-22)
- [x] Itens 1 a 6 de `docs/MEMORIA_ANALISE.md`: fato certo na boca certa, boato a partir de quem viu (`data/world/boatos.json`), lembrança pessoal (`bank_lembranca.json`), promessa com prazo, esquecer por peso, uma só marca de morte.
- [ ] Item 7 (vidas/reencarnação): junto com os modos de jogo. Item 8 (mundo entre pessoas, vilas longe vivendo os dias): depois dos casais. Item 9 (save mais leve).
- [ ] A reputação oficial ainda muda para a vila toda na hora da denúncia; vidente sabe tudo.
- [ ] Teste "conversar não repete a mesma fala" falhou 1 vez: causa não investigada.

## Conversas, parte 1 (2026-12-22)
- [x] Resposta nasce da última fala (`data/dialogue/respostas.json`), NPC pergunta de volta, ponte entre assuntos, histórias em capítulos (`historias.json`), pergunta só do que se sabe, nome só depois de ouvido, missão no topo. Verificador: `tools/check_dialogos.py`.
- [x] Parte 1B: 117 casais, famílias e amigos (`data/world/lacos.json`, `tools/gen_familias.py`), 69 NPCs novos, cada família na mesma casa, capital com gente na rua.
- [x] Parte 2 (descoberta do Fluxo): três registros e quatro marcas calculadas, aba "Achados" no diário, conversas sobre o assunto só depois da descoberta (`data/world/descobertas.json`, `data/dialogue/fluxo.json`). Passou nos testes; falta ver na tela.
- [ ] `Rebirth.renasce` pronto, mas nada chama ainda (vem com os modos de jogo). Primeira descoberta própria para Nerath, Velmora e os outros nascimentos: uma linha cada em `descobertas.json`.
- [ ] A pergunta "anda por essas estradas sem medo?" repete demais entre NPCs (3 de 5 na amostra).

## Formato novo dos dados (2026-12-23)
- [x] NPC diz `casa` e `trabalho` por id; coordenada só no mapa (`world.json`, por `tools/world/lugares.py`), traduzida por `WorldPlaces.gd`. Laços só em `data/world/lacos.json`. Guia: `data/README.md`. Verificador: `tools/check_dados.py` (o smoke chama; sem Python, avisa e segue).
- [x] Portão do rei e barraca do comerciante em Tharion: 1 e 0 falhas em 22 rodadas (antes perto de metade).
- [x] Portão sudeste: o NPC que encontra o jogador de frente contorna ou recua (Capital 6 de 6).

## Moradores das 10 cidades (2026-12-23)
- [x] 271 pessoas em Nerath, Velmora, Ravendell, Forte Rubro (`sangue`), Kragdor, Boreal, Drakthar, Azhara, Cinzas e Coração da Floresta (`eterna`). Textos em `tools/moradores/<cidade>.txt`; depois de mudar, `tools/gen_moradores.py --refaz`.
- [x] Líderes aprovados pelo usuário (id `<cidade>_lider`).
- [ ] Essas plantas não têm posto de portão nem barraca. Cada pessoa tem 1 capítulo próprio só.
- [x] Banco geral de falas limpo (resposta ligada ao assunto, sem boato repetido) e nome contido em outro nome corrigido ("Sal" em "Brak do Sal").

## Animações (2026-12-23)
- [x] Parte 1: ogro e lobo atacam de frente, dano no quadro do golpe, jogador vira para o alvo, colheita com o gesto certo.
- [~] Parte 2 (machado, espada, cajado, soco, tocha, olho, franja): APROVADA em 2026-12-23. Falta corrigir o pulo do cajado (magia para cima e à esquerda) e levar ao jogo. O usuário liberou mexer no braço do anão SÓ nos 6 quadros do soco.

## Decisões do usuário (2026-12-23)
- [x] Interiores: 15 tipos de sala para as 468 construções, quarto do rei e do casarão separados, quem dorme de frente e de olho fechado.
- [ ] Interiores, acabamento: quarto do casarão vazio à direita com pouca gente; lugar vago na cama de casal quando o par está fora.
- [x] NPCs almoçam e jantam em casa: rua mais vazia das 12h às 14h e das 18h às 22h.
- [ ] Nove espécies aprovadas; refazer o Âmbaro e o Lunari de costas. **Versão feminina já agora.**
- [ ] Goblins, esqueletos e minotauro: animações completas, em todas as direções. Ogro MAIOR e com movimento pesado; minotauro também.
- [ ] Missões iniciais: a primeira opção (a recomendada) dos 11 nascimentos, em IDEIAS_MISSOES_INICIAIS.
- [~] Quadros das animações: golpes com 6 quadros e corrida com 8 APROVADOS para humano, anão e mago. **Machado reprovado** (levanta a outra mão; no fim o cabo sai da mão): corrigir. Ogro e minotauro 8 a 10. Espécies e criaturas nascem nesse padrão.
- [~] Muralha e portões refeitos: versão 2 APROVADA (clarear a diagonal direita); falta levar ao gerador e ao jogo (agente de colisões).
- **O Fluxo nunca foi compreendido: ninguém esconde as pedras de propósito.** A pedra raspada de Velmora vira briga de copistas; o homem da carta do Limoeiro enterrou por medo, não por ordem de quem sabia.
- Outras pessoas lembram de outras vidas, mas são raras.
- A trilha do Fluxo pode começar em qualquer nascimento.
- Ao reencarnar, as missões em andamento somem do diário e o mundo guarda o que foi feito.
- [ ] Reencarnar não tem limite, mas **as consequências ficam mais duras a cada vez** (propor quais ao usuário).
- [ ] Lua cheia a cada 8 dias de jogo.
- [ ] Pôr no mapa, perto de cada vila: ruínas do costão de Maré, cisterna do Areal, fogueira do Vale da Lua.
- [ ] **Criaturas (prévia criaturas_2 julgada):** esqueletos APROVADOS, trocar a morte por eles desmontando. Ogro: tamanho e peso ok, falta polir (borrado) e ligar a poeira ao pé. Minotauro REPROVADO: refazer o corpo por direção, membros ligados ao tronco. Goblins REPROVADOS: recriar a espécie do zero, nariguda e orelhuda, no molde dos humanoides.
- [x] Animações novas (golpes 6, corrida 8) no jogo, menos o machado (segue o antigo até corrigir).
- [~] Aparência: toda espécie, jogável ou não, varia pele, olhos, cabelo e roupa; regras de arma e armadura por espécie (`data/world/especies.json`).
- [ ] **Espécies, uma por vez (pedido 2026-12-23):** corpo próprio no nível do draco, roupas exclusivas, "penteados" da espécie (chifres, barbatanas, cascos, brânquias), golpes próprios (só animação), 5 tons da própria cor. Nunca humano pintado nem cabelo humano. Começa por Âmbaro (saiu calvo), depois Lunari.

## Teaser (usuário, 2026-12-22): por último, quando o resto estiver pronto
- [ ] 30 a 40 s de jogo de verdade. Abertura: jogador centralizado andando enquanto lugar, espécie e arma trocam a cada batida; depois clipes com zoom, câmera em movimento e textos curtos. Script começado em `tests/teaser.gd` (cópia do agente, fora do jogo).

## Anotado pelo usuário jogando (25/12/2026), ainda não consertado
- **Memória entre vilas embaralhada:** numa vila lunari onde ele nunca foi julgado, a moradora disse "A vila viu você sair do julgamento", e o menu ofereceu "Eu errei. Quero consertar isso." e "Paguei o que devia.". O julgamento deve valer só na vila onde aconteceu (ou chegar como boato, com outra fala).
- **Pergunta da mina fora do lugar:** falando com outra espécie, em outro lugar, apareceu a pergunta sobre a mina. Ver quem pode receber essa pergunta (vila, distância, quem teria como saber).
