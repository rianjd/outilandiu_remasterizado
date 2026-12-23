extends Node
# Tomadas do teaser, gravadas do jogo de verdade. Cada linha de ABRE e TOMADAS é uma tomada;
# refazer uma é mudar a linha dela e gravar só ela. Passo a passo em docs/TEASER_PASSOS.md:
#   python tests/teaser.py grava <pasta> abre_01,ogro
# (tests/teaser.py abre o Godot com --write-movie e o override.cfg temporário do tamanho certo.)
# Entre uma tomada e outra a tela fica MARCA (carregando); tests/teaser.py corta por essa cor,
# monta na batida da música e põe os textos.
# Duração em BATIDAS da música (75 bpm: 0,8 s, 48 quadros). Golpe, explosão e tombo caem nos
# múltiplos de BATIDA: o .log traz "ACERTO tomada quadro" para conferir.
# Zoom, aqui, é sempre "px da tela de 1280 por px do mundo".

const MARCA := Color(1, 0, 1)
const BATIDA := 48
const TELA := Vector2(1280, 720)
const PE := Vector2(0, -22)            # a câmera mira um pouco acima do pé

# ─── Abertura ────────────────────────────────────────────────────────────────
# O jogador no centro, sempre para a direita. O passo é uma conta do tempo do vídeo (_passo):
# cada troca é outra tomada e, mesmo assim, o pé continua de onde estava.
const ANDA := {"anim": "walk_right", "vel": 40.0, "ciclo": 0.75}
const CORRE := {"anim": "run_right", "vel": 120.0, "ciclo": 0.5}
const PERTO := 4.0                     # zoom da abertura
const CORRE_EM := 3.2                  # s do vídeo em que deixa de andar e corre (batida 4)
const ABRE := {
	"abre_01": {"em_t": 0.0, "dura": 1.0, "em": Vector2(24909, 22668), "quem": "dude", "usa": [101, 119]},   # mata em flor
	"abre_02": {"em_t": 1.0, "dura": 1.0, "em": Vector2(38953, 29324), "quem": "cauri", "usa": [102, 120], "hora": 19.5},   # praia à noite
	"abre_03": {"em_t": 2.0, "dura": 1.0, "em": Vector2(57505, 7060), "quem": "glaciani", "usa": [101, 112]},   # neve na beira da água
	"abre_04": {"em_t": 3.0, "dura": 1.0, "em": Vector2(8957, 8572), "quem": "musgari", "usa": [103, 120], "hora": 19.2},   # cogumelos acesos
	"abre_05": {"em_t": 4.0, "dura": 1.0, "em": Vector2(26269, 35172), "quem": "verdanos", "usa": [106]},   # mata de outono
	"abre_06": {"em_t": 5.0, "dura": 0.5, "em": Vector2(51905, 3340), "quem": "lunari", "usa": [114, 120], "hora": 19.5},   # neve à noite
	"abre_07": {"em_t": 5.5, "dura": 0.5, "em": Vector2(32809, 26284), "quem": "salino", "usa": [101, 119]},   # praia de dia
	"abre_08": {"em_t": 6.0, "dura": 0.5, "em": Vector2(57405, 28104), "quem": "ignari", "usa": [106, 120], "hora": 19.2},   # lava à noite
	"abre_09": {"em_t": 6.5, "dura": 0.5, "em": Vector2(7845, 13412), "quem": "pedrino", "usa": [101, 112]},   # mata fechada, beira do rio
	"abre_10": {"em_t": 7.0, "dura": 0.5, "em": Vector2(28189, 26484), "quem": "mage", "usa": [114, 120], "nivel": 5, "hora": 19.5},   # ruína em flor à noite
	"abre_11": {"em_t": 7.5, "dura": 0.5, "em": Vector2(76157, 32844), "quem": "marechal", "usa": [102]},   # terra vermelha
	"capital": {"em_t": 10.0, "dura": 3.0, "em": Vector2(37090, 27806), "quem": "dude", "usa": [106, 112, 110], "sobe": true},
}

# ─── O resto: nome -> {dura: batidas, hora} ──────────────────────────────────
const TOMADAS := {
	"noite": {"dura": 2, "hora": 19.6},
	"conversa": {"dura": 2, "hora": 11.0},
	"nado": {"dura": 1, "hora": 12.0},
	"arvore": {"dura": 2, "hora": 9.0},
	"goblins": {"dura": 3, "hora": 10.0},
	"esqueleto": {"dura": 2, "hora": 12.0},
	"ogro": {"dura": 2, "hora": 11.0},
	"minotauro": {"dura": 3, "hora": 12.0},
	"mapa": {"dura": 1, "hora": 12.0},
	"mina": {"dura": 2, "hora": 12.0},
	"fim": {"dura": 3, "hora": 21.0},
}

var world: Node2D
var player: Player
var cam: Camera2D
var _capa: ColorRect
var _treme := 0.0
var _bichos: Array[Enemy] = []
var _calados := true                   # sem balões nem nomes na tela

func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		get_tree().quit(2)
		return
	process_mode = Node.PROCESS_MODE_ALWAYS
	_run.call_deferred()

func _run() -> void:
	seed(7)
	var root := get_tree().root
	root.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_EXPAND
	root.content_scale_size = Vector2i(TELA)
	var capa := CanvasLayer.new()
	capa.layer = 1024
	_capa = ColorRect.new()
	_capa.color = MARCA
	_capa.set_anchors_preset(Control.PRESET_FULL_RECT)
	capa.add_child(_capa)
	add_child(capa)
	world = load("res://scenes/world/World.tscn").instantiate()
	root.add_child(world)
	player = world.get_node("Player")
	while not world.npc_manager.loaded:
		await get_tree().process_frame
	world.enemy_spawner.spawn_timer.stop()
	world.hud.visible = false
	for n in world.get_children():
		if n is QuestJournal:
			n.visible = false
	for som in [world.day_night.ambient_player, world.day_night.night_player, world.day_night.music_player]:
		som.stream = null
	cam = Camera2D.new()
	world.add_child(cam)
	cam.make_current()
	if OS.get_environment("LUGARES") != "":
		await _lugares()
		get_tree().quit()
		return
	var todas := ABRE.keys() + TOMADAS.keys()
	var quais := OS.get_environment("QUAIS").split(",", false)
	for nome in (quais if not quais.is_empty() else todas):
		await _grava(nome)
	for i in 3: await get_tree().process_frame
	get_tree().quit()

func _grava(nome: String) -> void:
	var t: Dictionary = ABRE.get(nome, TOMADAS.get(nome, {}))
	var n := roundi(t.dura * BATIDA)
	_vidas = -1.0
	world.day_night.freeze_hour = t.get("hora", 11.0)
	world.day_night.set_hour(t.get("hora", 11.0))
	_calados = true
	_treme = 0.0
	# nada da tomada anterior passa para esta: cada uma sai igual em qualquer ordem
	seed(7)
	player.visible = true
	player.run_toggled = false
	player._run_blend = 0.0
	player.set_physics_process(false)
	player.is_attacking = false
	player.take_damage_filter = func(_d): return false
	var quadro: Callable = _abre.bind(t) if ABRE.has(nome) else Callable(self, "_" + nome)
	if ABRE.has(nome):
		await _vai(t.em)
		_veste(t.quem, t.usa, t.get("nivel", 1))
		if t.has("sobe"):               # visto de cima cabe mais chão do que o jogo carrega
			var c: Vector2i = world.streamer.chunk_of(t.em)
			for dy in range(-ChunkStreamer.KEEP_RADIUS, ChunkStreamer.KEEP_RADIUS + 1):
				for dx in range(-ChunkStreamer.KEEP_RADIUS, ChunkStreamer.KEEP_RADIUS + 1):
					world.streamer._ensure_now(c + Vector2i(dx, dy))
	else:
		await call("_arma_" + nome)
	quadro.call(0)
	player._update_water()               # quem nadou na anterior já está em terra
	for i in 4: await get_tree().process_frame
	print("TOMADA ", nome, " ", n)
	for i in n:
		quadro.call(i)
		cam.offset = Vector2(randf_range(-1, 1), randf_range(-1, 1)) * _treme
		_treme *= 0.86
		if _calados:
			_cala()
		_capa.visible = false
		await get_tree().process_frame
		_anota(nome, i)
	_capa.visible = true
	Engine.time_scale = 1.0
	for a in ["move_left", "move_right", "move_up", "move_down"]:
		Input.action_release(a)
	for b in _bichos:
		if is_instance_valid(b):
			b.queue_free()
	_bichos.clear()
	if has_method("_solta_" + nome):
		await call("_solta_" + nome)
	await get_tree().process_frame

# ─── Ferramentas ─────────────────────────────────────────────────────────────

func _vai(p: Vector2) -> void:
	player.global_position = p
	cam.global_position = p
	world.streamer.update_now()
	for i in 12:
		world.npc_manager.refresh_now()
		await get_tree().process_frame
	for i in 20: await get_tree().process_frame

func _veste(quem: String, usa: Array, nivel := 1) -> void:
	GameData.player_species = quem
	GameData.player_outfit = ""
	GameData.player_look = Aparencia.natural(quem)
	GameData.player_look.estilo = Aparencia.estilos(quem, "m")[0] if not Aparencia.estilos(quem, "m").is_empty() else ""
	player.species = quem
	player.level = nivel
	player.stage = SpeciesConfig.stage_for_level(quem, nivel)
	player.equip = {}
	for id in usa:
		player.inventory[id] = 1
		player.equip[ItemConfig.slot_of(id)] = id
	player.sprite.animation = &"idle_down"
	player._setup_sprite()

func _olha(p: Vector2, zoom: float) -> void:
	cam.global_position = p
	cam.zoom = Vector2.ONE * zoom * get_tree().root.content_scale_size.x / TELA.x

# 0 -> 1 ao longo de n quadros, saindo e chegando devagar
static func _suave(i: int, n: int) -> float:
	return smoothstep(0.0, 1.0, float(i) / float(maxi(n, 1)))

static func _zoom(a: float, b: float, k: float) -> float:
	return a * pow(b / a, k)

func _cala() -> void:
	SpeechBubble.hide_all_outside(null)
	for n in world.npc_manager.npcs.values():
		if n._name_label:
			n._name_label.self_modulate.a = 0.0

func _bicho(tipo: String, p: Vector2, arte := "", vida := 1.0) -> Enemy:
	var e: Enemy = world.enemy_spawner.spawn_at(tipo, p, {"hp_mult": vida})
	e.died.disconnect(world._on_enemy_died)      # nada caído no chão tapando a luta
	if arte != "":
		var chr := SpriteLibrary.load_character(arte)
		e.sprite.sprite_frames = chr.frames
		e.sprite.offset = chr.offset
		e.sprite.scale = chr.scale
		Aparencia.pinta(e.sprite, arte, Aparencia.natural(arte))
	e.direction = Vector2.LEFT
	e.sprite.play(e._anim("idle"))
	e.set_physics_process(false)
	_bichos.append(e)
	return e

# Em que quadro o golpe acertou (a vida somada dos inimigos caiu)
var _vidas := -1.0
func _anota(nome: String, i: int) -> void:
	if ABRE.has(nome) and not ABRE[nome].has("sobe"):      # prova de que o jogador não sai do lugar
		var p: Vector2 = get_viewport().get_canvas_transform() * player.global_position
		var s := player.sprite
		print("PASSO %s %d %s %.3f %.2f %.2f" % [nome, i, s.animation, s.frame + s.frame_progress, p.x, p.y])
	var v := 0.0
	for b in _bichos:
		if is_instance_valid(b):
			v += maxf(b.health, 0.0)
	if v < _vidas:
		print("ACERTO ", nome, " ", i)
	_vidas = v

# Velocidade em volta dos golpes (quadros `acertos`): acelera até o acerto, para 3 quadros,
# segue em câmera lenta e volta ao normal antes da batida seguinte
func _rampa(i: int, acertos: Array, forca: float, lenta := 0.25) -> void:
	var v := 1.0
	for q in acertos:
		var d: int = i - q
		if d == 0:
			_treme = forca
		if d >= -16 and d <= 0:
			v = 1.3
		elif d > 0 and d <= 3:
			v = 0.0
		elif d > 3 and d <= 16:
			v = lenta
		elif d > 16 and d < 28:
			v = lerpf(lenta, 1.0, (d - 16) / 12.0)
	Engine.time_scale = v

func _solta_bichos() -> void:
	for b in _bichos:
		b.set_physics_process(true)

# ─── Abertura ────────────────────────────────────────────────────────────────

static func _passo(t: float) -> float:
	return minf(t, CORRE_EM) / ANDA.ciclo + maxf(t - CORRE_EM, 0.0) / CORRE.ciclo

func _abre(i: int, t: Dictionary) -> void:
	var n := roundi(t.dura * BATIDA)
	var ts: float = (t.em_t * BATIDA + i) / 60.0
	var modo := CORRE if t.em_t * BATIDA / 60.0 >= CORRE_EM - 0.001 else ANDA
	var meio: float = mini(n, BATIDA) / 2.0
	player.global_position = t.em + Vector2(modo.vel * (i - meio) / 60.0, 0)
	player.direction = "right"
	player.is_moving = true
	player.velocity = Vector2(modo.vel, 0)
	var s := player.sprite
	var fase := _passo(ts + 0.0001)
	var passos := s.sprite_frames.get_frame_count(modo.anim)
	s.animation = modo.anim
	s.pause()
	var f := fposmod(fase, 1.0) * passos
	s.set_frame_and_progress(int(f), f - floorf(f))
	player._update_shadow(1.0 / 60.0)
	player._leave_footprints(1.0 / 60.0)
	for npc in world.npc_manager.npcs.values():      # ninguém atravessa a frente dele
		var d: Vector2 = npc.global_position - player.global_position
		npc.modulate.a = 0.0 if absf(d.x) < 60.0 and d.y > -12.0 and d.y < 40.0 else 1.0
	# a última não troca de lugar: a câmera sobe até caber a capital
	var k := 1.0 - pow(1.0 - clampf(i / float(n), 0.0, 1.0), 3.0) if t.has("sobe") else 0.0
	_olha((player.global_position + PE).lerp(Vector2(37500, 27640), k), _zoom(PERTO, 0.5, k))

# ─── Goblins: corre para o bando e gira a espada ─────────────────────────────

const CLAREIRA := Vector2(48690, 17422)

func _arma_goblins() -> void:
	await _vai(CLAREIRA)
	_veste("dude", [106, 112, 110])
	player.attack = 60.0
	player.direction = "right"
	player.global_position = CLAREIRA + Vector2(-66, 0)
	_bicho("goblin", CLAREIRA + Vector2(44, 1), "goblin_warrior")
	_bicho("goblin", CLAREIRA + Vector2(78, -12), "goblin_rogue")
	_bicho("goblin", CLAREIRA + Vector2(98, 14), "goblin_poison")
	player.set_physics_process(true)

func _goblins(i: int) -> void:
	if i == 1:
		_solta_bichos()
		player.run_toggled = true
		player._run_blend = 1.0
		Input.action_press("move_right")
	if i == 28:
		Input.action_release("move_right")
	if i in [40, 88]:
		_golpe()
	_rampa(i, [48, 96], 5.0)
	var k := _suave(i, 144)
	_olha(player.global_position + PE + Vector2(lerpf(34, 14, k), 0), _zoom(3.8, 5.6, k))

# Um golpe no inimigo mais perto (ou para a frente)
func _golpe() -> void:
	var alvo := _perto()
	var v := (alvo.global_position - player.global_position) if alvo else Vector2.RIGHT
	player.stamina_percentage = 100.0
	player.is_attacking = false
	player._face_now(v)
	player._sword_attack(v)

func _perto() -> Enemy:
	var vivos := _bichos.filter(func(b): return is_instance_valid(b) and not b.is_dead)
	vivos.sort_custom(func(a, b): return a.global_position.distance_to(player.global_position) < b.global_position.distance_to(player.global_position))
	return vivos[0] if not vivos.is_empty() else null

# ─── Ogro: carrega o fogo e solta ────────────────────────────────────────────

const DUNA := Vector2(41110, 37930)

func _arma_ogro() -> void:
	await _vai(DUNA)
	_veste("mage", [114], 5)
	player.power = 80.0
	player.stamina_percentage = 100.0
	GameData.player_spell_slots = ["bola_fogo", ""]
	player.global_position = DUNA + Vector2(-70, 0)
	player._face_now(Vector2.RIGHT)
	_bicho("ogre", DUNA + Vector2(118, 0))

func _ogro(i: int) -> void:
	if i == 0:
		player.is_attacking = true
		player._cast_button = 0
		player._cast_action = "cast_staff"
		player._play_anim(player._anim("cast_staff"), true)
		player._charge_glow(true)
	if i == 1:
		_solta_bichos()
	if i < 34 and player.sprite.frame >= Player.CHARGE_HOLD_FRAME:
		player.sprite.pause()
		player.sprite.frame = Player.CHARGE_HOLD_FRAME
	if i == 34:
		player._charge_glow(false)
		player._cast_fireball(Vector2.RIGHT, 1.0, false)
	_rampa(i, [48], 10.0, 0.9)
	var k := _suave(i - 24, 26)
	var z := _zoom(5.4, 3.8, _suave(i, 40)) if i < 40 else _zoom(3.8, 5.0, _suave(i - 40, 56))
	_olha(DUNA + Vector2(lerpf(-56, 44, k), -26), z)

# ─── Esqueleto: um golpe e ele desmonta ──────────────────────────────────────

const SANTUARIO := Vector2(14216, 25140)

func _arma_esqueleto() -> void:
	await _vai(SANTUARIO)
	_veste("aurino", [101, 119])
	player.attack = 60.0
	player.stamina_percentage = 100.0
	player.global_position = SANTUARIO + Vector2(-70, 0)
	player._face_now(Vector2.RIGHT)
	_bicho("skeleton", SANTUARIO + Vector2(48, 0), "skeleton_4")
	player.set_physics_process(true)

func _esqueleto(i: int) -> void:
	if i == 1:
		_solta_bichos()
		player.run_toggled = true
		player._run_blend = 1.0
		Input.action_press("move_right")
	if i == 30:
		Input.action_release("move_right")
	if i == 40:
		_golpe()
	_rampa(i, [48], 5.0)
	var k := _suave(i, 96)
	_olha(player.global_position + PE + Vector2(lerpf(30, 14, k), 0), _zoom(3.8, 5.8, k))

# ─── Árvore ──────────────────────────────────────────────────────────────────

const POMAR := Vector2(27630, 26367)
var _tronco: ChoppableTree

func _arma_arvore() -> void:
	await _vai(POMAR)
	_veste("brennan", [102])
	var arv := get_tree().get_nodes_in_group("trees").filter(func(a): return a.is_standing())
	arv.sort_custom(func(a, b): return a.global_position.distance_to(POMAR) < b.global_position.distance_to(POMAR))
	_tronco = arv[0]
	_tronco.hits_left = 1
	player.global_position = _tronco.global_position + Vector2(-17, 3)
	player._face_now(Vector2.RIGHT)
	player.chop(_tronco)
	while _tronco.is_standing(): await get_tree().process_frame      # o corte entra na machadada

func _arvore(i: int) -> void:
	if i == 0:
		_treme = 3.0
	Engine.time_scale = 0.0 if i < 3 else (1.2 if i < 48 else 1.0)
	if i == 48:                          # a copa bate no chão
		_treme = 7.0
		print("ACERTO arvore ", i, " giro ", snappedf(rad_to_deg(_tronco.sprite.rotation), 0.1))
		player.set_physics_process(true)
		player.run_toggled = true
		Input.action_press("move_right")     # corre para a madeira
	var z := _zoom(4.0, 3.3, _suave(i, 48)) if i < 48 else _zoom(3.3, 4.8, _suave(i - 48, 48))
	_olha(_tronco.global_position + Vector2(lerpf(-6, 40, _suave(i, 96)), lerpf(-34, -24, _suave(i, 96))), z)

# ─── Nado ────────────────────────────────────────────────────────────────────

const LAGO := Vector2(40925, 26176)

func _arma_nado() -> void:
	await _vai(LAGO)
	_veste("ribeirino", [])
	player.global_position = LAGO + Vector2(-46, 0)
	player.direction = "right"
	Input.action_press("move_right")
	player.set_physics_process(true)
	for i in 20: await get_tree().process_frame

func _nado(i: int) -> void:
	var k := _suave(i, 48)
	_olha(player.global_position + Vector2(lerpf(10, 26, k), lerpf(-12, -58, k)), _zoom(4.6, 2.7, k))

# ─── Minotauro ───────────────────────────────────────────────────────────────

const ARENA := Vector2(71870, 24965)

func _arma_minotauro() -> void:
	await _vai(ARENA)
	_veste("anao", [102, 112])
	player.attack = 90.0
	player.global_position = ARENA + Vector2(-34, 6)
	player._face_now(Vector2.RIGHT)
	player._play_anim(player._anim("idle"), true)
	_bicho("minotaur", ARENA + Vector2(0, 0))
	player.set_physics_process(true)

func _minotauro(i: int) -> void:
	if i == 1:                           # solto aqui, o machado desce na primeira batida
		_solta_bichos()
	if i == 32:
		player.can_dodge = true
		player._face_now(Vector2.LEFT)
		player._dodge(Vector2(-1, 0.25))
	if i == 46:
		player._face_now(Vector2.RIGHT)
	if i == 72:                          # volta por baixo do machado e revida
		player.can_dodge = true
		player._dodge(Vector2(1, -0.2))
	if i == 88:
		_golpe()
	_rampa(i, [48, 96], 9.0)
	var k := _suave(i, 144)
	_olha(ARENA + Vector2(lerpf(-10, -22, k), -28), _zoom(3.4, 5.0, k))

# ─── Vila à noite ────────────────────────────────────────────────────────────

const VELMORA := Vector2(14440, 41464)

func _arma_noite() -> void:
	await _vai(VELMORA)
	player.visible = false

func _noite(i: int) -> void:
	var k := i / 96.0
	_olha(VELMORA + Vector2(lerpf(-270, 210, k), lerpf(-96, -128, k)), _zoom(2.0, 2.5, k))

# ─── Conversa ────────────────────────────────────────────────────────────────

const FALA_EM := Vector2(9195, 8846)      # a fada dos cogumelos
var _quem: VillagerNpc

func _arma_conversa() -> void:
	await _vai(FALA_EM)
	get_tree().root.content_scale_size = Vector2i(TELA * 0.42)
	_veste("dude", [101, 115])
	_calados = false
	var nm = world.npc_manager
	var perto: Array = nm.npcs.values().filter(func(n): return n.visible and not n.inside and n.def.role != "guard")
	perto.sort_custom(func(a, b): return a.global_position.distance_to(FALA_EM) < b.global_position.distance_to(FALA_EM))
	_quem = perto[0]
	_quem.global_position = FALA_EM + Vector2(18, 0)
	player.global_position = FALA_EM + Vector2(-18, 0)
	player._face_now(Vector2.RIGHT)
	player._play_anim(player._anim("idle"), true)
	# ontem o jogador salvou a vida dela; hoje ela lembra: é o que a conversa mostra
	nm.on_talked(_quem)
	_quem.state.flags["introduced"] = true
	nm.on_saved_npc(_quem)
	world.day_night.advance_to_hour(11.0)
	for i in 10: await get_tree().process_frame
	_quem.bubble.hide_now()
	for sorte in 99:                     # a fala é sorteada: fica com a mais curta e forte
		seed(sorte)
		nm.dialogue.open(_quem)
		if _quem.last_line.contains("Isso eu não esqueço"):
			break
		nm.dialogue.close()
		_quem.state.flags.erase("largou")
		for m in _quem.state.memory: m.erase("said")
	print("CONVERSA ", _quem.def.id, " ", _quem.last_line)
	while not nm.dialogue.options_visible():
		await get_tree().process_frame

func _conversa(i: int) -> void:
	_quem.face_at(player.global_position)
	_quem._play("idle")
	world.npc_manager.dialogue._side = 2   # respostas embaixo, sem tapar ninguém
	for n in world.npc_manager.npcs.values():      # ninguém passa por trás do balão
		n.modulate.a = 1.0 if n == _quem else 0.0
	var k := _suave(i, 96)
	_olha(FALA_EM + Vector2(lerpf(-26, 14, k), -26), _zoom(3.3, 4.8, k))

func _solta_conversa() -> void:
	world.npc_manager.dialogue.close()
	for n in world.npc_manager.npcs.values():
		n.modulate.a = 1.0
	get_tree().root.content_scale_size = Vector2i(TELA)

# ─── Mapa a pena ─────────────────────────────────────────────────────────────

func _arma_mapa() -> void:
	await _vai(Vector2(37448, 27830))
	var m: WorldMap = world.get_node("WorldMap")
	player.inventory[ItemConfig.ID.MAPA] = 1
	m.toggle()
	m._seen_img.fill(Color.WHITE)
	m._seen_tex.update(m._seen_img)

func _mapa(i: int) -> void:
	var m: WorldMap = world.get_node("WorldMap")
	var k := _suave(i, 48)
	m._zoom = _zoom(8.0, 1.8, k)
	m.center_on(Vector2(37448, 27830).lerp(m._world_size * Vector2(0.5, 0.42), k))

func _solta_mapa() -> void:
	world.get_node("WorldMap").close()

# ─── Mina ────────────────────────────────────────────────────────────────────

const GALERIA := [Vector2(1884, 1112), Vector2(1936, 1196), Vector2(2099, 1234), Vector2(2240, 1192)]   # dentro da mina
var _rumo := 0

func _arma_mina() -> void:
	await _vai(MineSite.center() + Vector2(0, 40))
	_veste("dude", [106, 120, 115])
	player.set_physics_process(true)
	await world.enter_building("mina_velha")
	for i in 30: await get_tree().process_frame
	cam.make_current()
	player.global_position = world.interior.position + GALERIA[0]
	player.direction = "down_right"
	_rumo = 1

# segue os trilhos correndo, com a tocha na mão
func _segue_trilho() -> void:
	var d: Vector2 = world.interior.position + GALERIA[_rumo] - player.global_position
	if d.length() < 10.0 and _rumo < GALERIA.size() - 1:
		_rumo += 1
	d = d.normalized()
	for par in [["move_left", -d.x], ["move_right", d.x], ["move_up", -d.y], ["move_down", d.y]]:
		if par[1] > 0.0: Input.action_press(par[0], par[1])
		else: Input.action_release(par[0])
	player.run_toggled = true

func _mina(i: int) -> void:
	_segue_trilho()
	var k := _suave(i, 96)
	_olha(player.global_position + PE + Vector2(lerpf(0, 30, k), 0), _zoom(4.2, 5.4, k))

func _solta_mina() -> void:
	await world.exit_building()
	cam.make_current()

# ─── Fim: a cidade da lua, para o nome entrar por cima ───────────────────────

const LUA := Vector2(31832, 17096)

func _arma_fim() -> void:
	await _vai(LUA)
	player.visible = false

func _fim(i: int) -> void:
	var k := i / 144.0
	_olha(LUA + Vector2(0, lerpf(20, -60, k)), _zoom(1.9, 1.3, k))

# ─── Procurar lugar para a abertura ──────────────────────────────────────────
# LUGARES="mata,6424,12648;praia,32664,26280,m": em volta de cada ponto acha até 2 faixas onde
# dá para correr 130 px sem bater nem passar atrás de árvore ("m" = com água perto) e
# fotografa cada uma de dia (11h) e de noite (19h30, com tocha) em FOTOS/<nome>_<n>_<hora>.jpg.
# A linha "LUGAR" traz o centro, que é o campo "em" de ABRE.
const FAIXA := 130.0

func _lugares() -> void:
	player.set_physics_process(false)
	_capa.visible = false
	for item in OS.get_environment("LUGARES").split(";", false):
		var p: PackedStringArray = item.split(",")
		world.day_night.freeze_hour = 11.0
		world.day_night.set_hour(11.0)
		await _vai(Vector2(float(p[1]), float(p[2])))
		for i in 4: await get_tree().physics_frame
		var bons := _faixas(player.global_position, p.size() > 3)
		for n in bons.size():
			print("LUGAR ", p[0], "_", n, " Vector2(", bons[n].x, ", ", bons[n].y, ")")
			for h in [11.0, 19.5]:
				world.day_night.freeze_hour = h
				world.day_night.set_hour(h)
				await _vai(bons[n])
				_veste("dude", [101] if h < 12.0 else [101, 120])
				_abre(12, {"em_t": 6.0, "dura": 0.5, "em": bons[n]})
				_cala()
				for k in 6: await get_tree().process_frame
				await RenderingServer.frame_post_draw
				get_viewport().get_texture().get_image().save_jpg("%s/%s_%d_%d.jpg" % [OS.get_environment("FOTOS"), p[0], n, int(h)])

func _faixas(c: Vector2, agua: bool) -> Array:
	var espaco: PhysicsDirectSpaceState2D = world.get_world_2d().direct_space_state
	var pecas: Array = world.work_spots.get_children().filter(func(n): return n is Node2D)
	var achados := []
	for gy in range(-420, 420, 8):
		for gx in range(-460, 400, 20):
			var a := c + Vector2(gx, gy)
			var meio := a + Vector2(FAIXA / 2, 0)
			var livre := true
			for k in 7:                      # water_depth: > 0 é terra, < 0 é água, em tiles
				var w: float = world.streamer.water_depth(a + Vector2(FAIXA * k / 6.0, 0))
				if w < 0.6 or (agua and w > 3.2): livre = false
			if not livre or (agua and world.streamer.water_depth(meio + Vector2(0, 75)) > -1.5 \
					and world.streamer.water_depth(meio - Vector2(0, 90)) > -1.5):
				continue
			var q := PhysicsShapeQueryParameters2D.new()
			q.shape = ChunkStreamer.rect_shape(Vector2(FAIXA, 12))
			q.transform = Transform2D(0, meio - Vector2(0, 3))
			q.collision_mask = 1
			q.exclude = [player.get_rid()]
			if not espaco.intersect_shape(q, 1).is_empty(): continue
			var nota := 0.0                  # coisa bonita atrás soma; coisa na frente tapa o jogador
			for n in pecas:
				var d: Vector2 = n.position - meio
				if absf(d.x) > 190 or absf(d.y) > 210: continue
				var arv: bool = n is ChoppableTree
				if d.y < -4 and d.y > -110: nota += 2.0 if arv else 1.2
				elif d.y >= 0 and absf(d.x) < 105 and d.y < (125 if arv else 45): nota -= 5.0
				elif d.y >= 0 and d.y < 170: nota += 1.0
			if nota > 0: achados.append([minf(nota, 14.0) + randf(), meio])
	achados.sort_custom(func(x, y): return x[0] > y[0])
	var bons := []
	for s in achados:
		if bons.size() < 2 and bons.all(func(b): return b.distance_to(s[1]) > 200): bons.append(s[1])
	return bons
