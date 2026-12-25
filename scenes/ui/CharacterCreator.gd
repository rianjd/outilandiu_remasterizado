extends PanelContainer
# Começo de uma vida, num dos modos de data/world/nascimentos.json. No "???" ninguém
# escolhe onde reencarna: o jogador dá o nome e "renasce", com espécie e cidade (que
# define o elemento) sorteadas. No modo que "escolhe" (Arcade), as setas trocam a
# espécie e o lugar. A aparência vem sorteada nos dois, e ele muda o que a espécie
# deixa mudar (Aparencia.escolhas).
# (A cutscene do bebê nascendo entra aqui depois.)

signal confirmed(hero_name: String, species: String, village: String, outfit: String, look: Dictionary, modo: String, elemento: String)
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
var _sorte := {}           # já sorteado: a morte sorteia antes, e fechar o jogo não muda (Rebirth)
var _fluxo: Fluxo          # nesta roleta, o corpo é Fluxo até tomar a forma sorteada
var _rolling := false
var _modo := VillageConfig.MODO_PADRAO
var _botoes := {}         # modo -> botão do topo
var _attack_anim := "attack"
var _look := {}            # aparência que está na tela
var _tracos: GridContainer # uma linha por traço: nome, <, opção, >
var rng := RandomNumberGenerator.new()

func _ready() -> void:
	rng.randomize()
	_sprite = AnimatedSprite2D.new()
	_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	preview.add_child(_sprite)
	%PrevButton.pressed.connect(func(): _troca_especie(-1))
	%NextButton.pressed.connect(func(): _troca_especie(1))
	$VBox/Title.text = "Renascer"
	_build_modos()
	%BackButton.pressed.connect(func(): cancelled.emit())
	start_button.pressed.connect(_on_start)
	name_edit.text_submitted.connect(func(_t): _on_start())
	_build_stat_rows()
	_tracos = GridContainer.new()
	_tracos.columns = 4
	_tracos.add_theme_constant_override("v_separation", 0)
	stats_grid.add_sibling(_tracos)
	_reset()

func open() -> void:
	name_edit.text = ""
	_reset()
	visible = true
	name_edit.grab_focus.call_deferred()

# Outra vida do mesmo jogo: o modo é o dele e a roleta para em quem já foi sorteado
func renasce(sorte: Dictionary, titulo: String) -> void:
	_sorte = sorte
	_modo = GameData.game_mode
	$VBox/Title.text = titulo
	for b in _botoes.values():
		b.visible = false
	_fluxo = Fluxo.forma(_sprite)
	open()
	_on_start()      # ele já escolheu reviver

func _reset() -> void:
	_result = {}
	_look = {}
	_mostra_tracos()
	_rolling = false
	_frames = null
	_sprite.visible = false
	species_label.text = "?"
	counter_label.text = "Lugar desconhecido"
	desc_label.text = VillageConfig.modo(_modo).texto
	start_button.text = "Renascer"
	start_button.disabled = false
	for key in _bars:
		_bars[key].value = 0.0
	for id in _botoes:
		_botoes[id].set_pressed_no_signal(id == _modo)
	var escolhe: bool = VillageConfig.modo(_modo).get("escolhe", false)
	%PrevButton.visible = escolhe
	%NextButton.visible = escolhe
	if escolhe:
		_nasce(VillageConfig.nascimento(VillageConfig.especies(_modo)[0], VillageConfig.lugares()[0]))

# Um botão por modo, no topo
func _build_modos() -> void:
	var linha := HBoxContainer.new()
	linha.alignment = BoxContainer.ALIGNMENT_CENTER
	$VBox/Title.add_sibling(linha)
	for id in VillageConfig.modos():
		var b := Button.new()
		b.text = VillageConfig.modo(id).nome
		b.toggle_mode = true
		b.custom_minimum_size.x = 120
		b.pressed.connect(func():
			_botoes[id].set_pressed_no_signal(id == _modo)
			if not _rolling and id != _modo:
				_modo = id
				_reset())
		linha.add_child(b)
		_botoes[id] = b

func _troca_especie(passo: int) -> void:
	var todas := VillageConfig.especies(_modo)
	_nasce(VillageConfig.nascimento(todas[posmod(todas.find(_result.species) + passo, todas.size())], _result.village))

func _troca_lugar(lugar: String) -> void:
	_result = VillageConfig.nascimento(_result.species, lugar)      # o elemento livre segue o lugar, até ele trocar
	_mostra_nascido()
	_tracos.get_node("lugar").grab_focus()

func _troca_elemento(elemento: String) -> void:
	_result = VillageConfig.nascimento(_result.species, _result.village, elemento)
	_mostra_nascido()
	_tracos.get_node("elemento").grab_focus()

# Quem vai nascer está decidido (sorteado ou escolhido): aparência ao acaso e a ficha
func _nasce(result: Dictionary) -> void:
	_result = result
	_look = Aparencia.completa(result.species, {"sexo": ["m", "f"][rng.randi() % 2]}, str(rng.randi()))
	_mostra_nascido()
	start_button.text = "Começar aventura"

func _mostra_nascido() -> void:
	_show(_result.species, _result.element, true)
	_mostra_tracos()
	var elemento := VillageConfig.elemento_nome(_result.species, _result.element)
	counter_label.text = VillageConfig.display_name(_result.village) + ("  ·  " + elemento if elemento != "" else "")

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
		confirmed.emit(hero_name if hero_name != "" else "Aventureiro", _result.species, _result.village, "", _look, _modo, _result.element)

# Roleta: passa pelas espécies e para na sorteada
func _roll() -> void:
	_rolling = true
	if _fluxo:
		_fluxo.gira()
	_look = {}
	start_button.disabled = true
	var result: Dictionary = _sorte if not _sorte.is_empty() else VillageConfig.reincarnate(rng)
	var t := 0.0
	var wait := 0.06
	var i := 0
	var elements := ElementConfig.all()
	var especies := VillageConfig.especies(_modo)
	while t < ROULETTE_TIME:
		_show(especies[i % especies.size()], elements[i % elements.size()], false)
		await get_tree().create_timer(wait).timeout
		t += wait
		wait *= 1.12
		i += 1
	_nasce(result)
	if _fluxo:
		_fluxo.toma_forma()
	start_button.disabled = false
	if name_edit.text == "":      # quem já está escrevendo o nome continua
		start_button.grab_focus()
	_rolling = false

func _show(species: String, element: String, final: bool) -> void:
	var info: Dictionary = SpeciesConfig.INFO[species]
	species_label.text = SpeciesConfig.display_name(species, 1)
	var starter := SpeciesConfig.starter_equip(species)
	var folha := SpeciesConfig.outfit_key(species, _look.get("sexo", "m"), "", _look)
	var chr := SpriteLibrary.load_character(SpeciesConfig.body_id(species, 1, element, folha, starter))
	_frames = chr.frames
	_sprite.visible = true
	_sprite.sprite_frames = _frames
	_sprite.offset = chr.offset
	SpriteLibrary.set_layers(_sprite, SpeciesConfig.layer_ids(species, 1, element, starter, folha, _look))
	Aparencia.pinta(_sprite, species, _look)
	_attack_anim = ItemConfig.attack_anim(int(starter.get("weapon", 0)))
	# o maior inteiro que cabe no painel
	_scale = clampi(int(152.0 / (chr.body_height * chr.res)), 1, PREVIEW_MAX_SCALE)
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

# Uma linha por traço que a espécie deixa mudar; as setas (da tela ou, com a linha
# em foco, do teclado) trocam na hora
func _mostra_tracos() -> void:
	for c in _tracos.get_children():
		_tracos.remove_child(c)
		c.queue_free()
	if _look.is_empty():
		return
	if VillageConfig.modo(_modo).get("escolhe", false):
		_linha("lugar", "Lugar", VillageConfig.lugares().map(func(l): return [l, VillageConfig.display_name(l)]),
			_result.village, _troca_lugar)
		if VillageConfig.elemento_do_povo(_result.species) == "livre":
			_linha("elemento", "Elemento", ElementConfig.all().map(func(e): return [e, ElementConfig.display_name(e)]),
				_result.element, _troca_elemento)
	for e in Aparencia.escolhas(_result.species, _look):
		_linha(e.chave, e.nome, e.opcoes, str(_look.get(e.chave)), _muda.bind(e.chave))

func _linha(chave: String, nome_linha: String, opcoes: Array, atual: String, ao_mudar: Callable) -> void:
	var ids: Array = opcoes.map(func(o): return o[0])
	var i := ids.find(atual)
	var nome := Label.new()
	nome.text = nome_linha
	nome.theme_type_variation = &"MutedLabel"
	nome.add_theme_font_size_override("font_size", 15)
	var valor := Label.new()
	valor.text = str(opcoes[maxi(i, 0)][1])
	valor.add_theme_font_size_override("font_size", 15)
	valor.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	valor.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	valor.name = chave
	valor.focus_mode = Control.FOCUS_ALL
	valor.gui_input.connect(func(ev: InputEvent):
		var passo := int(ev.is_action_pressed("ui_right", true)) - int(ev.is_action_pressed("ui_left", true))
		if passo != 0:
			valor.accept_event()
			ao_mudar.call(ids[posmod(i + passo, ids.size())]))
	_tracos.add_child(nome)
	_tracos.add_child(_seta("<", ids, i - 1, ao_mudar))
	_tracos.add_child(valor)
	_tracos.add_child(_seta(">", ids, i + 1, ao_mudar))

func _seta(texto: String, ids: Array, i: int, ao_mudar: Callable) -> Button:
	var b := Button.new()
	b.text = texto
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size", 14)
	b.custom_minimum_size.x = 28
	for estado in ["normal", "hover", "pressed"]:      # sem moldura: a linha fica da altura do texto
		b.add_theme_stylebox_override(estado, StyleBoxEmpty.new())
	b.pressed.connect(func(): ao_mudar.call(ids[posmod(i, ids.size())]))
	return b

func _muda(opcao: String, chave: String) -> void:
	_look[chave] = opcao
	_look = Aparencia.completa(_result.species, _look, "")      # mudou o corpo: o cabelo tem de valer para ele
	_show(_result.species, _result.element, true)
	_mostra_tracos()
	_tracos.get_node(chave).grab_focus()

func _process(delta: float) -> void:
	if not visible or _frames == null:
		return
	_sprite.position = Vector2(preview.size.x / 2.0, preview.size.y - 28.0)
	if _fluxo:
		_fluxo.acerta(_scale)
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
