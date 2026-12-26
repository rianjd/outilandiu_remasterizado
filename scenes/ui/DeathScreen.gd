extends CanvasLayer
class_name DeathScreen
# Morrer no modo que renasce (docs/systems/REENCARNACAO.md): o corpo se desfaz em Fluxo, o escuro
# fecha, a vida que acabou, a voz, a escolha e a roleta (CharacterCreator). Tudo já está gravado
# quando ela aparece: fechar o jogo aqui e continuar depois (TitleScreen) leva à mesma escolha.

const WORLD_SCENE := "res://scenes/world/World.tscn"
const TITLE_SCENE := "res://scenes/ui/TitleScreen.tscn"
const CREATOR := preload("res://scenes/ui/CharacterCreator.tscn")
const ESCURO := preload("res://shaders/fluxo_escuro.gdshader")
const QUEDA := 1.6         # s de queda à vista antes de escurecer
const ESCURECE := 2.2
const LINHA := 0.7         # s entre uma linha do resumo e outra
const SURGE := 0.8         # a voz: s para a linha aparecer, e para sumir
const SOME := 0.5

var _fundo: ColorRect
var _escuro: ShaderMaterial
var _meio: CenterContainer
var _resumo: VBoxContainer
var _seguir: Button
var _fala: Label                   # a linha que a voz está dizendo
var _botoes: HBoxContainer         # Reviver, Ainda não
var _linha_voz := -1
var _tempo := 0.0
var creator: Control
var _tw: Tween

# O jogador acabou de cair
static func caiu(tree: SceneTree, corpo: Queda) -> void:
	var p: Player = tree.get_first_node_in_group("player")
	Rebirth.morre(tree.get_first_node_in_group("world_memory"))
	Fluxo.desfaz(corpo.sprite if corpo else p.sprite)
	_abre(tree, maxf(QUEDA, corpo.dura if corpo else 0.0), ESCURECE, p.get_global_transform_with_canvas().origin)

# Continuar um jogo que parou entre uma vida e outra
static func continua(tree: SceneTree) -> void:
	_abre(tree, 0.0, 0.6, tree.root.get_visible_rect().get_center())

static func _abre(tree: SceneTree, espera: float, escurece: float, origem: Vector2) -> void:
	var t := DeathScreen.new()
	(tree.current_scene if tree.current_scene else tree.root).add_child(t)
	t._comeca(espera, escurece, origem)

func _init() -> void:
	layer = 90                 # sobre a HUD, abaixo da Transition
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_to_group("death_screen")

func _ready() -> void:
	_escuro = ShaderMaterial.new()
	_escuro.shader = ESCURO
	_fundo = ColorRect.new()
	_fundo.material = _escuro
	_fundo.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_fundo.gui_input.connect(_toque)
	add_child(_fundo)
	_meio = CenterContainer.new()
	_meio.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_fundo.add_child(_meio)

func _process(delta: float) -> void:
	_tempo += delta * 1.6
	_escuro.set_shader_parameter("tempo", _tempo)
	_escuro.set_shader_parameter("tamanho", _fundo.size)

# O Fluxo sai de onde o corpo estava e toma a tela; o preto vem atrás
func _comeca(espera: float, escurece: float, origem: Vector2) -> void:
	_escuro.set_shader_parameter("origem", origem)
	_tw = create_tween()
	_tw.tween_interval(espera)
	_tw.tween_method(func(v): _escuro.set_shader_parameter("escuro", v), 0.0, 1.0, escurece).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
	_tw.parallel().tween_method(func(v): _escuro.set_shader_parameter("abre", v), 0.0, 1500.0, escurece * 1.5).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	_tw.tween_callback(_mostra)

func _mostra() -> void:
	get_tree().paused = true      # o mundo não anda enquanto ninguém o vive
	if GameData.between_lives.get("ouviu", false):
		_escolha()
	else:
		_conta()

# ─── A vida que acabou ───────────────────────────────────────────────────────

func _conta() -> void:
	var v: Dictionary = Rebirth.vidas()[-1]
	var t: Dictionary = DialogueHeranca.textos().tela
	_resumo = VBoxContainer.new()
	_resumo.alignment = BoxContainer.ALIGNMENT_CENTER
	_resumo.add_theme_constant_override("separation", 10)
	_resumo.custom_minimum_size.x = 640
	_meio.add_child(_resumo)
	var dias := int(v.dias)
	_linha(t.titulo, 18, &"MutedLabel")
	_retrato(v)
	_linha(v.nome, 44, &"HeaderLabel")
	_linha(str(t.dias[int(dias != 1)]).format({"n": dias}), 24)
	_linha(str(t.onde).format({"especie": SpeciesConfig.display_name(v.especie, int(v.corpo.estagio)), "lugar": Rebirth.lugar(v)}), 20, &"MutedLabel")
	for m in v.marcos:
		_linha(m, 22)
	_seguir = _botao(t.seguir, _ouve)
	var folga := MarginContainer.new()
	folga.add_theme_constant_override("margin_top", 22)
	folga.add_child(_seguir)
	_resumo.add_child(folga)
	_tw = create_tween()
	for c in _resumo.get_children():
		c.modulate.a = 0.0
		_tw.tween_property(c, "modulate:a", 1.0, LINHA).set_trans(Tween.TRANS_SINE)
	_tw.tween_callback(_seguir.grab_focus)

func _botao(texto: String, faz: Callable) -> Button:
	var b := Button.new()
	b.text = texto
	b.theme_type_variation = &"BigButton"
	b.custom_minimum_size = Vector2(220, 0)
	b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	b.pressed.connect(faz)
	return b

func _linha(texto: String, tamanho: int, estilo := &"") -> void:
	var l := Label.new()
	l.text = texto
	l.theme_type_variation = estilo
	l.add_theme_font_size_override("font_size", tamanho)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_resumo.add_child(l)

func _retrato(v: Dictionary) -> void:
	var r := TextureRect.new()
	var c: Dictionary = v.corpo
	r.texture = SpeciesConfig.portrait(v.especie, int(c.estagio), str(c.elemento), GameData.read_equip(c.equip, v.especie), str(c.roupa), v.look)
	r.custom_minimum_size = Vector2(112, 112)
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	r.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	r.self_modulate = Color(0.62, 0.6, 0.7)
	_resumo.add_child(r)

# Qualquer tecla ou clique adianta: o resumo aparece inteiro, a voz passa à linha seguinte
func _unhandled_input(ev: InputEvent) -> void:
	if ev.is_pressed() and not ev.is_echo():
		get_viewport().set_input_as_handled()
		_adianta()

func _toque(ev: InputEvent) -> void:
	if ev is InputEventMouseButton and ev.pressed:
		_adianta()

func _adianta() -> void:
	if creator or _tw == null or not _tw.is_running():
		return
	if _linha_voz >= 0:
		_diz(_linha_voz + 1)
	elif _resumo:
		_tw.custom_step(100.0)

# ─── A voz ───────────────────────────────────────────────────────────────────

func _limpa() -> void:
	for c in _meio.get_children():
		c.queue_free()
	_resumo = null
	_botoes = null
	_fala = null
	creator = null

func _ouve() -> void:
	if _tw.is_running():
		_adianta()
		return
	_tw = create_tween()
	_tw.tween_property(_resumo, "modulate:a", 0.0, SOME)
	_tw.tween_callback(func(): _diz(0))

func _nova_fala(texto: String) -> void:
	_limpa()
	_fala = Label.new()
	_fala.text = texto
	_fala.add_theme_font_size_override("font_size", 30)
	_fala.add_theme_color_override("font_color", Fluxo.TONS[-1])
	_fala.add_theme_color_override("font_outline_color", Color("0b090e"))
	_fala.add_theme_constant_override("outline_size", 8)
	_fala.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_fala.modulate.a = 0.0
	_meio.add_child(_fala)
	if _tw:
		_tw.kill()
	_tw = create_tween()
	_tw.tween_property(_fala, "modulate:a", 1.0, SURGE).set_trans(Tween.TRANS_SINE)
	_tw.parallel().tween_method(_pulsa, 1.0, 0.0, SURGE * 2.0)      # o escuro responde a cada frase

func _pulsa(v: float) -> void:
	_escuro.set_shader_parameter("pulso", v)

# A última linha é a pergunta: fica na tela, com a escolha embaixo
func _diz(i: int) -> void:
	var falas := Rebirth.voz()
	if i >= falas.size() - 1:
		_escolha()
		return
	_linha_voz = i
	_nova_fala(falas[i])
	_tw.tween_interval(maxf(0.0, SpeechBubble.read_time(falas[i]) - SURGE - SOME))
	_tw.tween_property(_fala, "modulate:a", 0.0, SOME)
	_tw.tween_callback(_diz.bind(i + 1))

# ─── A escolha ───────────────────────────────────────────────────────────────

func _escolha() -> void:
	_linha_voz = -1
	Rebirth.ouviu()
	_nova_fala(Rebirth.voz()[-1])
	var t: Dictionary = DialogueHeranca.textos().tela
	var coluna := VBoxContainer.new()
	coluna.add_theme_constant_override("separation", 34)
	_meio.add_child(coluna)
	_fala.reparent(coluna)
	_botoes = HBoxContainer.new()
	_botoes.alignment = BoxContainer.ALIGNMENT_CENTER
	_botoes.add_theme_constant_override("separation", 18)
	_botoes.add_child(_botao(t.reviver, _roleta))
	_botoes.add_child(_botao(t.ainda, _ainda))
	_botoes.modulate.a = 0.0
	coluna.add_child(_botoes)
	_trava(true)
	_tw.tween_interval(0.3)
	_tw.tween_property(_botoes, "modulate:a", 1.0, SOME)
	_tw.tween_callback(func():      # quem vinha adiantando não escolhe sem querer
		_trava(false)
		_botoes.get_child(0).grab_focus())

func _trava(sim: bool) -> void:
	for b in _botoes.get_children():
		b.disabled = sim

func _ainda() -> void:
	_nova_fala(DialogueHeranca.textos().voz.ainda)
	_tw.tween_interval(1.4)
	_tw.tween_callback(func(): Transition.change_scene(TITLE_SCENE))

# ─── A roleta ────────────────────────────────────────────────────────────────

func _roleta() -> void:
	_limpa()
	creator = CREATOR.instantiate()
	_meio.add_child(creator)
	creator.cancelled.connect(_escolha)
	creator.confirmed.connect(_nasce)
	creator.renasce(GameData.between_lives.nasce, DialogueHeranca.textos().tela.renascer)

func _nasce(nome: String, _especie: String, _lugar: String, _roupa: String, look: Dictionary, _modo: String, _elemento: String) -> void:
	if GameData.between_lives.is_empty():
		return
	Rebirth.nasce(nome, look)
	GameData.in_game = true
	Transition.change_scene(WORLD_SCENE)
