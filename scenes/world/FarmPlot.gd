extends Sprite2D
class_name FarmPlot
# Canteiro (objetos "farm" da camada Trabalho): planta qualquer cultura de
# CropConfig, gastando a semente. Colher dá o produto e devolve sementes.
# grow 0 = terra arada · 1 = plantado, crescendo · 2 = pronto para colher.
# Cresce pelo RELÓGIO DO JOGO (horas da cultura; trigo 40 h ≈ 1,7 dia), passando
# por semente, broto e planta verde. Fica no save: GameData.farm_plots
# "x,y" -> {"h": hora do plantio, "c": cultura} (número solto = trigo, saves antigos).
# Trigo verde e maduro balançam com o vento; a colheita solta espigas.
# Log/matriz: plantar e colher entram no registro do jogador ("plant"/"harvest").

const REACH := 18.0
const CHECK := 2.0

var index: int = 1
var timeout: int = 0
var grow: int = 0:
	set(v):
		var old := grow
		grow = clampi(v, 0, 2)
		if is_inside_tree() and old != grow:
			_store(old)
		_refresh()
var _t := 0.0
var _phase := 0.0
var _stage := ""
var crop := "trigo"

func _ready() -> void:
	add_to_group("farm_tiles")
	add_to_group("interactables")
	_phase = float(absi(hash(_key())) % 1000) / 159.0
	_add_tufts()
	var h = _planted_at()
	if h != null:
		var saved = GameData.farm_plots.get(_key())
		crop = str(saved.get("c", "trigo")) if saved is Dictionary else "trigo"
		grow = 2 if _now() - float(h) >= hours() else 1
	_refresh()

# ─── Borda do campo: tufos de grama por cima da terra onde não há canteiro vizinho
const STEP := 32
static var _all_plots := {}
var _tufts: Array = []

static func _plot_set() -> Dictionary:
	if _all_plots.is_empty():
		var vs = GameData.world_manifest().get("villages", {})
		if vs is Dictionary:
			for vid in vs:
				var farm = vs[vid].get("farm")
				if farm is Dictionary:
					for p in farm.get("plots", []):
						_all_plots[Vector2i(int(p[0]), int(p[1]))] = true
	return _all_plots

const TUFT_SIDES := {Vector2i(0, -1): "n", Vector2i(0, 1): "s", Vector2i(-1, 0): "w", Vector2i(1, 0): "e"}

func _add_tufts() -> void:
	var set := _plot_set()
	var me := Vector2i(position.round())
	if not set.has(me):
		return
	# uma borda por lado (tools/world/pack_farm.py tuft): a grama entra na terra
	for side: Vector2i in TUFT_SIDES:
		if set.has(me + side * STEP):
			continue
		var t := Sprite2D.new()
		t.texture = load("res://images/farm/tuft_%s.png" % TUFT_SIDES[side])
		# irmão (não filho): não balança com o vento nem pega a cor da cultura
		t.position = position + Vector2(side) * 16.0
		t.z_index = 0
		_tufts.append(t)
		get_parent().add_child.call_deferred(t)

func _exit_tree() -> void:
	for t in _tufts:
		if is_instance_valid(t):
			t.queue_free()
	_tufts.clear()

func hours() -> float:
	return float(CropConfig.of(crop).hours)

func _planted_at():
	var v = GameData.farm_plots.get(_key())
	if v is Dictionary:
		return v.get("h")
	return v

func _key() -> String:
	var p := Vector2i(position.round())
	return "%d,%d" % [p.x, p.y]

static func _now() -> float:
	return QuestSystem.now_hours

func _store(old: int) -> void:
	var k := _key()
	match grow:
		0:
			GameData.farm_plots.erase(k)
		1:
			if old == 0 or not GameData.farm_plots.has(k):
				GameData.farm_plots[k] = {"h": _now(), "c": crop}
		2:
			# maduro (colheita feita pelo NPC, debug): conta como plantado há hours()
			var h = _planted_at()
			GameData.farm_plots[k] = {"h": minf(float(h if h != null else _now()), _now() - hours()), "c": crop}

# 0..1 do crescimento
func progress() -> float:
	if grow == 0:
		return 0.0
	if grow == 2:
		return 1.0
	var h = _planted_at()
	return clampf((_now() - float(h)) / hours(), 0.0, 1.0) if h != null else 0.0

func _refresh() -> void:
	var p := progress()
	var st := "soil"
	if grow == 2:
		st = "wheat"
	elif grow == 1:
		st = "seed" if p < 0.15 else ("sprout" if p < 0.55 else "young")
	if st == _stage and texture != null:
		return
	_stage = st
	var i := clampi(index, 1, 3)
	# arte: soil / sprout / wheat (tools/world/pack_farm.py). "seed" = terra com
	# sementes (terra mais escura), "young" = trigo ainda verde.
	var tex: String = {"soil": "soil", "seed": "seed", "sprout": "sprout", "young": "young", "wheat": "wheat"}[st]
	# arte própria da cultura, se existir (images/farm/<cultura>_<fase>.png)
	var own := "res://images/farm/%s_%s.png" % [crop, {"sprout": "sprout", "young": "young", "wheat": "ripe"}.get(st, "")]
	var has_own := st in ["sprout", "young", "wheat"] and crop != "trigo" and ResourceLoader.exists(own)
	texture = load(own) if has_own else load("res://images/farm/%s%d.png" % [tex, i])
	modulate = Color.WHITE
	if not has_own and st in ["young", "wheat"] and crop != "trigo":
		modulate = CropConfig.of(crop).tint
	offset = Vector2(0, -4) if st in ["young", "wheat"] else Vector2.ZERO
	z_index = 0 if st in ["young", "wheat"] else -1   # terra fica embaixo de quem pisa
	skew = 0.0

func _process(delta: float) -> void:
	# vento: só o trigo alto balança, cada canteiro no seu tempo
	if _stage in ["young", "wheat"]:
		var t := Time.get_ticks_msec() / 1000.0
		skew = sin(t * 1.4 + _phase) * 0.05 + sin(t * 3.1 + _phase * 2.0) * 0.015
	_t += delta
	if _t < CHECK:
		return
	_t = 0.0
	if grow == 1 and progress() >= 1.0:
		grow = 2
	else:
		_refresh()

# ─── Interação ────────────────────────────────────────────────────────────────

func interact_label() -> String:
	var name := str(CropConfig.of(crop).name)
	if grow == 1:
		return "%s crescendo… %d%%" % [name, int(progress() * 100.0)]
	if grow == 2:
		return "Colher %s" % name.to_lower()
	var pl := get_tree().get_first_node_in_group("player")
	var choice := _seed_choice(pl) if pl else ""
	if choice == "":
		return "Plantar (sem sementes)"
	var n := CropConfig.seeds_owned(pl).size()
	return "Plantar %s%s" % [str(CropConfig.of(choice).name).to_lower(), "  (T troca)" if n > 1 else ""]

# semente escolhida (GameData.seed_choice) se ainda tiver; senão a primeira que tiver
static func _seed_choice(pl: Node) -> String:
	var owned := CropConfig.seeds_owned(pl)
	if owned.is_empty():
		return ""
	return GameData.seed_choice if GameData.seed_choice in owned else str(owned[0])

static func cycle_seed(pl: Node) -> void:
	var owned := CropConfig.seeds_owned(pl)
	if owned.size() < 2:
		return
	var i := owned.find(_seed_choice(pl))
	GameData.seed_choice = str(owned[(i + 1) % owned.size()])
	pl.get_tree().call_group("hud", "show_toast", "Semente: %s (%d)" % [CropConfig.of(GameData.seed_choice).name, pl.item_count(int(CropConfig.of(GameData.seed_choice).seed))])

func can_interact(player: Node2D) -> bool:
	return player.position.distance_to(position) <= REACH

func interact(player: Node2D) -> void:
	if grow == 1:
		var left := int(ceil((1.0 - progress()) * hours()))
		get_tree().call_group("hud", "show_toast", "Ainda está crescendo (umas %d horas)" % left)
		return
	if grow == 0 and _seed_choice(player) == "":
		get_tree().call_group("hud", "show_toast", "Você não tem sementes. Compre com o mercador ou colha plantas.")
		return
	player.plant(self)

# Chamado pelo jogador ao fim da animação de plantar/colher
func work_done(player: Node2D) -> void:
	match grow:
		0:
			var c := _seed_choice(player)
			if c == "" or not player.remove_item(int(CropConfig.of(c).seed), 1):
				return
			crop = c
			grow = 1
			PlayerLog.add("plant", {"item": int(CropConfig.of(c).product), "crop": c})
		2:
			var cd := CropConfig.of(crop)
			_harvest_fx(player)
			var got := randi_range(int(cd["yield"][0]), int(cd["yield"][1]))
			var back := randi_range(int(cd.seeds_back[0]), int(cd.seeds_back[1]))
			var harvested := crop
			grow = 0
			player.collect_item(int(cd.product), got)
			if back > 0:
				player.collect_item(int(cd.seed), back)
			PlayerLog.add("harvest", {"item": int(cd.product), "crop": harvested}, float(got))
			crop = "trigo"

# Lavrador (NPC) no fim da animação: "farm_plant" semeia trigo na terra arada,
# "farm_harvest" colhe o maduro (espigas voam até ele, volta a terra arada).
# Não dá item nem grava PlayerLog: é a rotina da vila, não ação do jogador.
# true = mudou o canteiro.
func npc_work(npc: Node2D, action: String) -> bool:
	match action:
		"farm_plant":
			if grow != 0:
				return false
			crop = "trigo"
			grow = 1
			return true
		"farm_harvest":
			if grow != 2:
				return false
			_harvest_fx(npc)
			grow = 0
			crop = "trigo"
			return true
	return false

# espigas saltam do canteiro e voam até quem colheu
func _harvest_fx(to: Node2D) -> void:
	var tex := texture
	for i in 5:
		var s := Sprite2D.new()
		s.texture = tex
		s.region_enabled = true
		s.region_rect = Rect2(randi_range(4, 24), 0, 4, 10)
		s.global_position = global_position + Vector2(randf_range(-12, 12), randf_range(-14, -4))
		s.z_index = 5
		get_parent().add_child(s)
		var up := s.global_position + Vector2(randf_range(-6, 6), -14)
		var tw := s.create_tween()
		tw.tween_property(s, "global_position", up, 0.18).set_ease(Tween.EASE_OUT)
		tw.tween_property(s, "global_position", to.global_position + Vector2(0, -10), 0.28).set_ease(Tween.EASE_IN)
		tw.parallel().tween_property(s, "modulate:a", 0.0, 0.28)
		tw.tween_callback(s.queue_free)
