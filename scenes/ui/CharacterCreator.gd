extends PanelContainer
# Renascimento: ninguém escolhe onde reencarna. O jogador dá o nome e
# "renasce" — a espécie e a vila (que define o elemento) são sorteadas.
# (A cutscene do bebê nascendo entra aqui depois.)

signal confirmed(hero_name: String, species: String, village: String, outfit: String)
signal cancelled

const STAT_LABELS := {
	"max_health": "Vida",
	"attack": "Ataque",
	"defense": "Defesa",
	"power": "Magia",
	"speed": "Velocidade",
}
const STAT_COLORS := {
	"max_health": Color("c8433a"),
	"attack": Color("d9902e"),
	"defense": Color("8a9bb0"),
	"power": Color("9a6ad6"),
	"speed": Color("6fae55"),
}
# O retrato gira mostrando todas as direções e termina com um ataque
const TURN_ORDER := [["walk", "down"], ["walk", "down_left"], ["walk", "left"], ["walk", "up_left"],
	["walk", "up"], ["walk", "up_right"], ["walk", "right"], ["walk", "down_right"],
	["attack", "down_right"], ["cast", "down_left"]]
const TURN_TIME := 1.1
const PREVIEW_MAX_SCALE := 4
const ROULETTE_TIME := 1.6

@onready var preview: TextureRect   = %Preview
@onready var species_label: Label   = %SpeciesLabel
@onready var counter_label: Label   = %CounterLabel
@onready var desc_label: Label      = %DescLabel
@onready var name_edit: LineEdit    = %NameEdit
@onready var stats_grid: GridContainer = %StatsGrid
@onready var start_button: Button   = %StartButton

var _frames: SpriteFrames
var _sprite: AnimatedSprite2D
var _scale := 3
var _step := -1
var _anim_time := 0.0
var _bars := {}
var _result := {}          # {species, village, element} depois do sorteio
var _rolling := false
var _attack_anim := "attack"
var rng := RandomNumberGenerator.new()

func _ready() -> void:
	rng.randomize()
	_sprite = AnimatedSprite2D.new()
	_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	preview.add_child(_sprite)
	# não há o que escolher: sem setas de espécie
	%PrevButton.visible = false
	%NextButton.visible = false
	$VBox/Title.text = "Renascer"
	%BackButton.pressed.connect(func(): cancelled.emit())
	start_button.pressed.connect(_on_start)
	name_edit.text_submitted.connect(func(_t): _on_start())
	_build_stat_rows()
	_reset()

func open() -> void:
	name_edit.text = ""
	_reset()
	visible = true
	name_edit.grab_focus.call_deferred()

func _reset() -> void:
	_result = {}
	_rolling = false
	_frames = null
	_sprite.visible = false
	species_label.text = "?"
	counter_label.text = "Vila desconhecida"
	desc_label.text = "Ninguém escolhe onde renasce. Você vai nascer de uma espécie qualquer, " \
		+ "com o elemento da vila onde nascer."
	start_button.text = "Renascer"
	start_button.disabled = false
	for key in _bars:
		_bars[key].value = 0.0

func _build_stat_rows() -> void:
	for key in STAT_LABELS:
		var lbl := Label.new()
		lbl.text = STAT_LABELS[key]
		lbl.theme_type_variation = &"MutedLabel"
		lbl.add_theme_font_size_override("font_size", 15)
		stats_grid.add_child(lbl)

		var bar := ProgressBar.new()
		bar.custom_minimum_size = Vector2(190, 12)
		bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		bar.show_percentage = false
		bar.max_value = SpeciesConfig.STAT_MAX[key]
		var fill := StyleBoxFlat.new()
		fill.bg_color = STAT_COLORS[key]
		bar.add_theme_stylebox_override("fill", fill)
		stats_grid.add_child(bar)
		_bars[key] = bar

func _on_start() -> void:
	if _rolling:
		return
	if _result.is_empty():
		_roll()
	else:
		var hero_name := name_edit.text.strip_edges()
		confirmed.emit(hero_name if hero_name != "" else "Aventureiro", _result.species, _result.village,
			str(_result.get("outfit", "")))

# Roleta: passa pelas espécies e para na sorteada
func _roll() -> void:
	_rolling = true
	start_button.disabled = true
	var result := VillageConfig.reincarnate(rng)
	var t := 0.0
	var wait := 0.06
	var i := 0
	var elements := ElementConfig.all()
	while t < ROULETTE_TIME:
		_show(SpeciesConfig.PLAYABLE[i % SpeciesConfig.PLAYABLE.size()], elements[i % elements.size()], false)
		await get_tree().create_timer(wait).timeout
		t += wait
		wait *= 1.12
		i += 1
	_result = result
	_result["outfit"] = SpeciesConfig.random_outfit(result.species, rng)   # a roupa também é sorteada
	_show(result.species, result.element, true, _result.outfit)
	counter_label.text = "%s  ·  %s" % [VillageConfig.display_name(result.village),
		ElementConfig.display_name(result.element)]
	start_button.text = "Começar aventura"
	start_button.disabled = false
	start_button.grab_focus()
	_rolling = false

func _show(species: String, element: String, final: bool, outfit: String = "") -> void:
	var info: Dictionary = SpeciesConfig.INFO[species]
	species_label.text = SpeciesConfig.display_name(species, 1)
	var chr := SpriteLibrary.load_character(SpeciesConfig.body_id(species, 1, element, outfit))
	var starter := SpeciesConfig.starter_equip(species)
	_frames = chr.frames
	_sprite.visible = true
	_sprite.sprite_frames = _frames
	_sprite.offset = chr.offset
	SpriteLibrary.set_layers(_sprite, SpeciesConfig.layer_ids(species, 1, element, starter, outfit))
	var kind := ItemConfig.weapon_kind(int(starter.get("weapon", 0)))
	_attack_anim = ItemConfig.WEAPON_KINDS[kind].anim if ItemConfig.WEAPON_KINDS.has(kind) else "attack"
	# o maior inteiro que cabe no painel
	_scale = clampi(int(150.0 / (chr.body_height * chr.res)), 1, PREVIEW_MAX_SCALE)
	_sprite.scale = Vector2.ONE * _scale
	_step = -1
	_anim_time = 0.0
	if not final:
		_sprite.play(SpriteLibrary.resolve(_frames, "idle", "down"))
		return
	desc_label.text = info.description
	for key in _bars:
		var tw := create_tween()
		tw.tween_property(_bars[key], "value", float(info.stats[key]), 0.35) \
			.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	preview.pivot_offset = preview.size / 2.0
	preview.scale = Vector2(0.8, 0.8)
	create_tween().tween_property(preview, "scale", Vector2.ONE, 0.3) \
		.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

func _process(delta: float) -> void:
	if not visible or _frames == null:
		return
	_sprite.position = Vector2(preview.size.x / 2.0, preview.size.y - 28.0)
	if _rolling or _result.is_empty():
		return
	_anim_time += delta
	var step := int(_anim_time / TURN_TIME) % TURN_ORDER.size()
	if step != _step:
		_step = step
		var t: Array = TURN_ORDER[step]
		var action: String = _attack_anim if t[0] == "attack" else t[0]
		_sprite.play(SpriteLibrary.resolve(_frames, action, t[1], t[1]))
	# ataques não fazem loop: depois do golpe volta a ficar parado
	if not _sprite.is_playing():
		var t: Array = TURN_ORDER[_step]
		_sprite.play(SpriteLibrary.resolve(_frames, "idle", t[1], t[1]))

func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		cancelled.emit()
