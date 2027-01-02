extends Node
# Autoload "GameData": estado da partida em andamento.
# A tela inicial preenche (novo jogo ou save carregado), o Player lê no _ready,
# e o SaveManager grava a partir daqui.

var is_loaded: bool = true
var current_slot: int = -1        # -1 = sem slot (cena rodada direto pelo editor)
var in_game: bool = false         # conta tempo de jogo só dentro do mundo

# Mundo do jogo: continente gerado por tools/world/gen_continent.py.
# Teste/benchmark com outro mundo: -- --world-dir=<pasta>
const WORLD_DIR := "res://world_data/continent"
const WORLD_ID := "continent-1"     # muda quando o mapa muda de forma incompatível com saves antigos
# Reserva se o manifesto não tiver "spawn"
const START_POSITION := Vector2(4264, 4024)
static var _manifest_cache := {}

static func world_dir() -> String:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--world-dir="):
			return arg.get_slice("=", 1)
	return WORLD_DIR

# world.json do mundo atual (spawn, vilas, regiões): lido uma vez
static func world_manifest() -> Dictionary:
	var dir := world_dir()
	if not _manifest_cache.has(dir):
		var m = JSON.parse_string(FileAccess.get_file_as_string(dir.path_join("world.json")))
		_manifest_cache[dir] = m if m is Dictionary else {}
	return _manifest_cache[dir]

# Na frente da sede do lugar onde nasceu; sem lugar, o ponto inicial do mapa
static func start_position(village := "") -> Vector2:
	var sede := WorldPlaces.pontos(village + ".hall") if village != "" else []
	if not sede.is_empty():
		return sede[0]
	var s = world_manifest().get("spawn")
	return Vector2(float(s[0]), float(s[1])) if s is Array and s.size() == 2 else START_POSITION

var game_mode: String = VillageConfig.MODO_PADRAO      # "misterio" (???) ou "arcade"
var death_rule := "volta"             # "renasce" = quem morre não volta (nascimentos.json); save sem isto: "volta"
var between_lives := {}               # morreu e ainda não nasceu: {nasce: {species, village, element}} (Rebirth)
var player_name: String = "Aventureiro"
var player_species: String = "dude"
var player_outfit: String = ""       # roupa opcional da espécie (SpeciesConfig.outfits)
var player_look: Dictionary = {}      # sexo, cabelo, pele, olhos... (Aparencia)
var player_x: float = start_position().x
var player_y: float = start_position().y
var player_max_health: float = 100.0
var player_health: float = 100.0
var player_hunger: float = 100.0
var player_attack: float = 10.0
var player_defense: float = 5.0
var player_power: float = 5.0
var player_attack_speed: float = 500.0
var player_speed: float = 100.0
var player_money: int = 0
var player_level: int = 1
var player_xp: int = 0
var player_stage: int = 1       # o estágio já alcançado: mudar a regra não o tira
var player_inventory: Dictionary = {15: 3}   # 15 = poção de vida
var player_equip: Dictionary = {}           # espaço ("weapon", "armor"...) -> chave do item (ItemConfig.chave)
var player_village: String = "brasa"        # onde nasceu (define o elemento)
var player_element: String = "fogo"
var player_spells: Array = ["bola_fogo"]    # feitiços conhecidos (grimório): ids de SpellConfig
var player_spell: String = "bola_fogo"       # feitiço escolhido para o X ("" = nenhum)
var player_runes: Array = [0, 0, 0]          # espaços de runa (ids de item; 0 = vazio)
var player_grimoire: int = 0                 # grimório equipado (id de item; 0 = nenhum)
var playtime: float = 0.0          # segundos
var clock_offset: float = 0.0      # horas puladas (dormir, cela, debug) sobre o relógio do playtime
var npc_states: Dictionary = {}    # id do NPC -> NpcState.to_dict() (relação, humor, memória...)
var knows: Dictionary = {}         # fatos descobertos conversando (id -> {day, from, vida})
var discoveries: Dictionary = Discovery.VAZIO.duplicate(true)   # o que juntou sobre o Fluxo (Discovery)
var life := 1                      # em que vida o jogador está (Rebirth)
var known_people: Dictionary = {}  # pessoas mencionadas em fofoca (id -> {day, from})
var world_flags: Dictionary = {}   # marcadores globais definidos por falas
var world_log: Array = []          # a "matriz": tudo que aconteceu (WorldMemory)
var world_log_seq: int = 0
var player_log: Array = []         # registro completo do que o jogador fez (PlayerLog)
var player_counts: Dictionary = {} # totais por tipo de ação ("kill:ogre" -> 12)
var player_tags: Dictionary = {}   # tag -> {n, first, last, place} (PlayerLog.tag_info; nunca truncado)
var world_actors: Dictionary = {}  # id -> {kind: visitor|baby, village, day, until, def} (WorldDirector)
var village_sim: Dictionary = {}   # vila -> {last_day, last_playtime, food} (WorldDirector)
var last_sim_playtime: float = 0.0 # playtime da última simulação do mundo
var village_rep: Dictionary = {}   # vila -> reputação do jogador (-100..100)
var village_grave: Dictionary = {} # vila -> quanto da má reputação veio de assassinato (passa devagar)
var rep_day: int = -1              # último dia em que a má reputação diminuiu (-1 = começa hoje)
var quests: Dictionary = {}        # id da missão -> estado (QuestSystem: nó, vars, atores...)
var quest_tracked: String = ""
var seed_choice: String = ""      # semente escolhida para plantar (FarmPlot, tecla T)
var farm_plots: Dictionary = {}    # "x,y" do canteiro -> hora de jogo do plantio (FarmPlot)
var quest_hints: Dictionary = {}   # missão -> pista mostrada no diário (antes ou durante a missão)     # missão mostrada na HUD
var map_marks: Array = []          # marcas do jogador no mapa ([x, y] em pixels do mundo; WorldMap)
var map_dest: Array = []           # destino marcado no mapa ([] ou [x, y]; WorldMap)
var fazendas: Dictionary = {}      # "vila:pasto" -> {n: bichos mortos, dia: o último} (EnemySpawner)
var map_seen: String = ""         # regiões vistas (WorldMap: grade comprimida em base64)

signal stats_loaded

func _process(delta: float) -> void:
	if in_game:
		playtime += delta

func new_game(slot: int, hero_name: String, species: String, village: String = "brasa", outfit: String = "",
		look: Dictionary = {}, modo := VillageConfig.MODO_PADRAO, elemento := "") -> void:
	game_mode         = modo
	current_slot      = slot
	death_rule        = VillageConfig.morte(modo)
	between_lives     = {}
	new_body(hero_name, species, village, outfit, look, elemento)
	playtime          = 0.0
	npc_states        = {}
	knows             = {}
	discoveries       = Discovery.VAZIO.duplicate(true)
	life              = 1
	known_people      = {}
	world_flags       = {}
	world_log         = []
	world_log_seq     = 0
	WorldMemory.reset()
	player_log        = []
	player_counts     = {}
	player_tags       = {}
	clock_offset      = 0.0
	village_sim       = {}
	world_actors      = {}
	last_sim_playtime = 0.0
	village_rep       = {}
	village_grave     = {}
	rep_day           = -1
	quests            = {}
	quest_tracked     = ""
	quest_hints       = {}
	farm_plots        = {}
	fazendas          = {}
	seed_choice       = ""
	map_marks         = []
	map_dest          = []
	map_seen          = ""

# Um corpo novo, no lugar onde ele nasce: o que é da pessoa, sem tocar no mundo (Rebirth.nasce)
func new_body(hero_name: String, species: String, village: String, outfit: String, look: Dictionary, elemento := "") -> void:
	var stats := SpeciesConfig.stats_for(species)
	player_name       = hero_name
	player_species    = species
	player_look       = Aparencia.completa(species, look, "%s %d" % [hero_name, randi()])
	player_outfit     = outfit if outfit in SpeciesConfig.outfits(species, player_look.sexo) else ""
	player_x          = start_position(village).x
	player_y          = start_position(village).y
	player_max_health = stats.max_health
	player_health     = stats.max_health
	player_hunger     = 100.0
	player_attack     = stats.attack
	player_defense    = stats.defense
	player_power      = stats.power
	player_speed      = stats.speed
	player_money      = 0
	player_level      = 1
	player_xp         = 0
	player_stage      = 1
	player_inventory  = {15: 3}
	player_equip      = SpeciesConfig.starter_equip(species)
	player_village    = village
	player_element    = VillageConfig.nascimento(species, village, elemento).element
	# quem usa magia já nasce sabendo a do seu elemento
	player_spells     = SpeciesConfig.starting_spells(species, player_element)
	player_spell      = first_spell(player_spells)
	player_runes      = [0, 0, 0]
	player_grimoire   = 0
	for gear_slot in player_equip:
		player_inventory[player_equip[gear_slot]] = 1
	player_attack_speed = 500.0
	map_dest          = []
	seed_choice       = ""

# Folha do corpo do jogador: a roupa no corpo do sexo dele
func player_folha() -> String:
	return SpeciesConfig.outfit_key(player_species, player_look.get("sexo", "m"), player_outfit, player_look)

# Aparência de um save (o que o antigo não tem fica como a folha foi desenhada)
static func look_de(d: Dictionary) -> Dictionary:
	var sp := str(d.get("species", "dude"))
	var visto := Aparencia.natural(sp)
	return Aparencia.completa(sp, visto.merged(d.look, true), "") if d.get("look") is Dictionary else visto

# Lê o estado atual do player vivo no mundo
func capture_from(player: Node) -> void:
	if not between_lives.is_empty():      # o boneco caído já não é ninguém
		return
	player.get_tree().call_group("npc_manager", "guarda_paradeiro")
	# dentro de uma construção: salva na porta (o interior fica fora do mapa)
	var w := player.get_tree().get_first_node_in_group("world") if player.is_inside_tree() else null
	var pos: Vector2 = w.call("outside_position") if w and w.has_method("outside_position") else player.global_position
	player_x       = pos.x
	player_y       = pos.y
	player_health  = player.health
	player_max_health = player.max_health
	player_hunger  = player.hungry_percentage
	player_money   = player.money
	player_inventory = player.inventory.duplicate()
	player_equip     = player.equip.duplicate()
	player_level     = player.level
	player_xp        = player.xp
	player_stage     = player.stage

func to_dict() -> Dictionary:
	return {
		"name": player_name,
		"species": player_species,
		"outfit": player_outfit,
		"look": player_look,
		"position": {"x": player_x, "y": player_y},
		"world": WORLD_ID,
		"map_version": WorldMove.version(),
		"stats": {
			"max_health": player_max_health,
			"health": player_health,
			"hunger": player_hunger,
			"attack": player_attack,
			"defense": player_defense,
			"power": player_power,
			"speed": player_speed,
			"attack_speed": player_attack_speed,
		},
		"money": player_money,
		"level": player_level,
		"xp": player_xp,
		"stage": stage(),
		"inventory": player_inventory,
		"equip": player_equip,
		"mode": game_mode,
		"death_rule": death_rule,
		"between_lives": between_lives,
		"village": player_village,
		"element": player_element,
		"spells": player_spells,
		"spell": player_spell,
		"runes": player_runes,
		"grimoire": player_grimoire,
		"playtime": playtime,
		"npcs": npc_states,
		"knows": knows,
		"discoveries": discoveries,
		"life": life,
		"known_people": known_people,
		"world_flags": world_flags,
		"world_log": world_log,
		"world_log_seq": world_log_seq,
		"player_log": player_log,
		"player_counts": player_counts,
		"player_tags": player_tags,
		"clock_offset": clock_offset,
		"village_sim": village_sim,
		"world_actors": world_actors,
		"last_sim_playtime": last_sim_playtime,
		"village_rep": village_rep,
		"village_grave": village_grave,
		"rep_day": rep_day,
		"quests": quests,
		"quest_tracked": quest_tracked,
		"quest_hints": quest_hints,
		"farm_plots": farm_plots,
		"fazendas": fazendas,
		"seed_choice": seed_choice,
		"map_marks": map_marks,
		"map_dest": map_dest,
		"map_seen": map_seen,
	}

func apply_dict(d: Dictionary) -> void:
	d = WorldMove.save(d)      # save de um tamanho antigo do mapa: posições convertidas
	var pos: Dictionary = d.get("position", {})
	var st: Dictionary = d.get("stats", {})
	player_name       = d.get("name", "Aventureiro")
	player_species    = d.get("species", "dude")
	player_outfit     = str(d.get("outfit", ""))
	player_look       = look_de(d)
	if not player_outfit in SpeciesConfig.outfits(player_species, player_look.sexo):
		player_outfit = ""
	player_x          = pos.get("x", start_position().x)
	player_y          = pos.get("y", start_position().y)
	if str(d.get("world", "")) != WORLD_ID:
		# save de um mapa antigo: a posição não vale mais, volta para a vila inicial
		var inicio := start_position(str(d.get("village", "")))
		player_x = inicio.x
		player_y = inicio.y
	player_max_health = st.get("max_health", 100.0)
	player_health     = st.get("health", player_max_health)
	player_hunger     = st.get("hunger", 100.0)
	player_attack     = st.get("attack", 10.0)
	player_defense    = st.get("defense", 5.0)
	player_power      = st.get("power", 5.0)
	player_speed      = st.get("speed", 100.0)
	player_attack_speed = st.get("attack_speed", 500.0)
	player_money      = int(d.get("money", 0))
	player_level      = mini(int(d.get("level", 1)), int(EnemyConfig.regra_nivel().max))
	player_xp         = int(d.get("xp", 0))
	# save antigo não traz o estágio: vale o que a regra de antes já tinha dado
	player_stage      = int(d.get("stage", SpeciesConfig.stage_for_level(str(d.get("species", "dude")), int(d.get("level", 1)), "antes")))
	player_inventory  = ItemConfig.bolsa_de(d.get("inventory", {}))
	player_equip      = read_equip(d.get("equip"), player_species)
	player_village    = str(d.get("village", "brasa"))
	game_mode         = str(d.get("mode", VillageConfig.MODO_PADRAO))
	death_rule        = str(d.get("death_rule", "volta"))
	var bl = d.get("between_lives", {})
	between_lives     = bl.duplicate(true) if bl is Dictionary else {}
	player_element    = ElementConfig.valid(str(d.get("element", VillageConfig.element_of(player_village))))
	var spells = d.get("spells")
	if spells is Array:
		player_spells = SpellConfig.migrate(spells)
	else:
		player_spells = SpeciesConfig.starting_spells(player_species, player_element)
	if d.has("spell"):
		player_spell = str(d.spell) if player_spells.has(str(d.spell)) else ""
	else:                       # save de quando eram dois botões (X e C): fica o do X
		var antes = d.get("spell_slots")
		player_spell = first_spell(antes.filter(func(s): return player_spells.has(s)) if antes is Array else player_spells)
	var runes = d.get("runes")
	player_runes = [0, 0, 0]
	if runes is Array:
		for i in mini(runes.size(), SpellConfig.RUNE_SLOTS):
			player_runes[i] = int(runes[i])
	player_grimoire = int(d.get("grimoire", 0))
	playtime          = d.get("playtime", 0.0)
	var npcs = d.get("npcs", {})
	npc_states        = npcs.duplicate(true) if npcs is Dictionary else {}
	var kn = d.get("knows", {})
	knows             = kn.duplicate(true) if kn is Dictionary else {}
	life              = int(d.get("life", 1))
	discoveries       = Discovery.VAZIO.merged(d.get("discoveries", {}), true).duplicate(true)
	var kp = d.get("known_people", {})
	known_people      = kp.duplicate(true) if kp is Dictionary else {}
	var wf = d.get("world_flags", {})
	world_flags       = wf.duplicate(true) if wf is Dictionary else {}
	var wl = d.get("world_log", [])
	world_log         = wl.duplicate(true) if wl is Array else []
	world_log_seq     = int(d.get("world_log_seq", world_log.size()))
	WorldMemory.reset()
	var pl = d.get("player_log", [])
	player_log        = pl.duplicate(true) if pl is Array else []
	var pc = d.get("player_counts", {})
	player_counts     = pc.duplicate(true) if pc is Dictionary else {}
	var ptg = d.get("player_tags", {})
	player_tags       = ptg.duplicate(true) if ptg is Dictionary else {}
	if not d.get("discoveries", {}).has("curiosidade"):
		Discovery.calado()      # depois de knows e tags: o que já sabia não dispara aviso
	clock_offset      = float(d.get("clock_offset", 0.0))
	var vs = d.get("village_sim", {})
	village_sim       = vs.duplicate(true) if vs is Dictionary else {}
	var wa = d.get("world_actors", {})
	world_actors      = wa.duplicate(true) if wa is Dictionary else {}
	last_sim_playtime = float(d.get("last_sim_playtime", playtime))
	var vr = d.get("village_rep", {})
	village_rep       = vr.duplicate(true) if vr is Dictionary else {}
	var vg = d.get("village_grave", {})
	village_grave     = vg.duplicate(true) if vg is Dictionary else {}
	rep_day           = int(d.get("rep_day", -1))
	var qs = d.get("quests", {})
	quests            = qs.duplicate(true) if qs is Dictionary else {}
	quest_tracked     = str(d.get("quest_tracked", ""))
	var qh = d.get("quest_hints", {})
	quest_hints       = qh.duplicate(true) if qh is Dictionary else {}
	var fp = d.get("farm_plots", {})
	farm_plots        = fp.duplicate(true) if fp is Dictionary else {}
	fazendas          = (d.get("fazendas", {}) as Dictionary).duplicate(true)
	seed_choice       = str(d.get("seed_choice", ""))
	var mm = d.get("map_marks", [])
	map_marks         = mm.duplicate(true) if mm is Array else []
	var md = d.get("map_dest", [])
	map_dest          = md.duplicate() if md is Array and md.size() == 2 else []
	map_seen          = str(d.get("map_seen", ""))
	# saves antigos não tinham a arma no inventário
	for slot in player_equip:
		var id = player_equip[slot]
		if int(player_inventory.get(id, player_inventory.get(str(id), 0))) <= 0:
			player_inventory[id] = 1
	# Um save de quem morreu não deve começar morto
	if player_health <= 0.0:
		player_health = player_max_health

# ─── Nível e evolução ────────────────────────────────────────────────────────

func stage() -> int:
	return SpeciesConfig.estagio(player_species, player_level, player_stage)

static func xp_to_next(level: int) -> int:
	return EnemyConfig.xp_para_subir(level)

# O equipamento vem do JSON (chaves texto, números float). Saves antigos
# guardavam uma lista vazia: esses ganham a arma da espécie, como antes.
func read_equip(raw, species: String) -> Dictionary:
	if not raw is Dictionary:
		return SpeciesConfig.starter_equip(species)
	var out := {}
	for slot in raw:
		var id = ItemConfig.chave(raw[slot])
		if ItemConfig.tipo(id) != 0 and ItemConfig.can_equip(ItemConfig.tipo(id), species):
			out[str(slot)] = id
	return out

static func first_spell(spells: Array) -> String:
	return str(spells[0]) if not spells.is_empty() else ""

# Aprende um feitiço (grimório); vai para o X se não havia nenhum escolhido
func learn_spell(id: String) -> void:
	if not SpellConfig.exists(id) or player_spells.has(id):
		return
	player_spells.append(id)
	if player_spell == "":
		player_spell = id
