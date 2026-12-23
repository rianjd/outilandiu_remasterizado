extends Label
class_name Caption

# Legenda no rodapé: objeto que fala e narração saem aqui, uma linha de cada vez.
# Balão é de quem está vivo: NPC, criatura e o jogador (fala e pensamento).
# Vozes (cor): data/ui/legendas.json.
#   Caption.say("texto")
#   Caption.say(linha, "objeto", pedra, 120.0)   # cala se o jogador se afastar

const DATA := "res://data/ui/legendas.json"
const GROUP := "caption"
const FADE := 0.25
const MAX_CHARS := 130

static var _cfg: Dictionary = {}
static var _sentence := RegEx.create_from_string("[^.!?]*[.!?]+[\"”]?(?=\\s|$)|.+$")

var _player: Node2D
var _queue: Array = []      # {text, voice, src, reach}
var _now: Dictionary = {}
var _left := 0.0

static func say(line: String, voice := "narracao", src: Node2D = null, reach := INF) -> void:
	for part in pieces(line):
		Engine.get_main_loop().call_group(GROUP, "push", part, voice, src, reach)

# roda `what` quando tudo que já está na fila tiver sido lido
static func after(what: Callable) -> void:
	Engine.get_main_loop().call_group(GROUP, "push_call", what)

# texto comprido vira várias legendas, cortado só em fim de frase ou de parágrafo
static func pieces(line: String) -> PackedStringArray:
	var out := PackedStringArray()
	for par in line.split("\n\n", false):
		var cur := ""
		for m in _sentence.search_all(par.replace("\n", " ")):
			var s := m.get_string().strip_edges()
			if cur != "" and cur.length() + s.length() > MAX_CHARS:
				out.append(cur)
				cur = ""
			cur = (cur + " " + s).strip_edges()
		if cur != "":
			out.append(cur)
	return out

# tira da fila (e da tela) o que `src` ainda ia dizer
static func hush(src: Node2D) -> void:
	Engine.get_main_loop().call_group(GROUP, "drop", src)

func setup(player: Node2D) -> void:
	_player = player

func _ready() -> void:
	if _cfg.is_empty():
		_cfg = JSON.parse_string(FileAccess.get_file_as_string(DATA))
	add_to_group(GROUP)
	var w := float(_cfg.largura)
	set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	offset_left = -w / 2.0
	offset_right = w / 2.0
	offset_bottom = -16.0
	grow_vertical = Control.GROW_DIRECTION_BEGIN
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	add_theme_font_size_override("font_size", int(_cfg.fonte))
	add_theme_constant_override("outline_size", 6)
	add_theme_color_override("font_outline_color", Color(0.04, 0.03, 0.03, 0.85))
	modulate.a = 0.0

func push(line: String, voice: String, src: Node2D, reach: float) -> void:
	if line == "" or _now.get("text", "") == line or _queue.any(func(e): return e.text == line):
		return
	_queue.append({"text": line, "voice": _cfg.vozes[voice], "src": src, "reach": reach, "bound": src != null})

func push_call(what: Callable) -> void:
	_queue.append({"text": "", "src": null, "bound": false, "call": what})

func drop(src: Node2D) -> void:
	_queue = _queue.filter(func(e): return e.src != src)
	if _now.get("src") == src:
		_left = minf(_left, FADE)
		_now.text = ""      # pode ser dita de novo

func showing() -> bool:
	return not _now.is_empty()

# quem falava sumiu ou ficou longe demais para ouvir
func _lost(e: Dictionary) -> bool:
	if not e.bound:
		return false
	return not is_instance_valid(e.src) or not e.src.is_inside_tree() \
		or _player.global_position.distance_to(e.src.global_position) > e.reach

func _process(delta: float) -> void:
	visible = SpeechBubble.focus.is_empty()   # espera a conversa terminar
	if not visible:
		return
	_queue = _queue.filter(func(e): return not _lost(e))
	if _now.is_empty():
		if _queue.is_empty():
			return
		var next: Dictionary = _queue.pop_front()
		if next.has("call"):
			if next.call.is_valid():
				next.call.call()
			return
		_now = next
		_left = 1.8 + _now.text.length() / 16.0 + FADE
		text = _now.text
		add_theme_color_override("font_color", Color(str(_now.voice.cor)))
	if _lost(_now):
		_left = minf(_left, FADE)
	_left -= delta
	modulate.a = move_toward(modulate.a, 1.0 if _left > FADE else 0.0, delta / FADE)
	if _left <= 0.0:
		_now = {}
		modulate.a = 0.0
