extends Node2D
class_name Fenomeno
# Coisa que o lugar faz, com hora marcada (data/world/fenomenos.json): vale para quem passar, antes,
# durante e depois de qualquer missão. Só desenho: não grava nada (o que o jogador faz ali é a missão
# que grava). "sempre": marca no chão, a toda hora; "corrente": água que anda só na janela, entrando
# e saindo aos poucos ("rampa", em horas do jogo); "toca": {peça: ponto de interação} animação que roda
# uma vez quando o jogador usa o ponto. As peças e onde caem ficam no json delas ("pecas").

const ARQUIVO := "res://data/world/fenomenos.json"
const VIRA := 1.5          # horas depois de "de" até o rio acabar de virar: a rampa inteira já passou

var f: Dictionary
var d: Dictionary
var mundo: Node
var centro: Vector2
var agua: ShaderMaterial
var _corrente: Sprite2D
var _anims := {}           # ponto -> Sprite2D da animação
var _anda := 0.0
var _area := Rect2()

static func poe(no_mundo: Node) -> void:
	for spec in JSON.parse_string(FileAccess.get_file_as_string(ARQUIVO)).values():
		var n := Fenomeno.new()
		n.f = spec
		n.mundo = no_mundo
		no_mundo.add_child(n)

func _ready() -> void:
	add_to_group("fenomenos")
	z_index = -1           # no chão: a ordem é a de entrada (a leira por baixo do fio)
	var dir := str(f.pecas).get_base_dir()
	d = JSON.parse_string(FileAccess.get_file_as_string(str(f.pecas)))
	var c: Array = GameData.world_manifest().villages[d.vila].center
	centro = Vector2(c[0], c[1])
	if f.has("corrente"):
		var peca: Dictionary = d[f.corrente]
		_corrente = _peca(dir, f.corrente)
		agua = ShaderMaterial.new()
		agua.shader = load(peca.shader)
		_corrente.material = agua
	for nome in f.get("sempre", []):
		_peca(dir, nome)
	for nome in f.get("toca", {}):
		var s := _peca(dir, nome)
		s.hframes = int(d[nome].colunas)
		s.vframes = ceili(float(d[nome].quadros) / d[nome].colunas)
		s.visible = false
		_anims[str(f.toca[nome])] = [s, d[nome]]
	acerta(0.0)

func _peca(dir: String, nome: String) -> Sprite2D:
	var s := Sprite2D.new()
	s.name = nome
	s.texture = load(dir.path_join(d[nome].file))
	s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	s.centered = false
	s.position = centro + Vector2(d[nome].off[0], d[nome].off[1])
	add_child(s)
	var r := Rect2(s.position, s.texture.get_size())
	_area = r if not _area.has_area() else _area.merge(r)
	return s

# Quanto da água está ali nesta hora (0 a 1): sobe na entrada, some na saída
func forca(h: float) -> float:
	var r := float(f.rampa)
	return smoothstep(float(f.de), float(f.de) + r, h) * (1.0 - smoothstep(float(f.ate) - r, float(f.ate), h))

# px por segundo: chega descendo como todo córrego, para e vira morro acima
func passo(h: float) -> float:
	var p: Dictionary = d[f.corrente]
	var de := float(f.de)
	return lerpf(float(p.desce), float(p.sobe), smoothstep(de + float(f.rampa), de + VIRA, h))

func _process(delta: float) -> void:
	acerta(delta)

# Longe da tela nada é desenhado nem atualizado
func acerta(delta: float) -> void:
	var p := get_tree().get_first_node_in_group("player") as Node2D
	visible = p == null or _area.grow(float(f.perto)).has_point(p.global_position)
	if not visible or _corrente == null:
		return
	var h: float = mundo.day_night.hour
	var fo := forca(h)
	_corrente.visible = fo > 0.0
	if not _corrente.visible:
		return
	_anda = fposmod(_anda + passo(h) * delta, float(d[f.corrente].volta))
	agua.set_shader_parameter("anda", _anda)
	agua.set_shader_parameter("forca", fo)

# O jogador usou o ponto: a animação dele roda uma vez
func toca(ponto: String) -> void:
	if not _anims.has(ponto):
		return
	var s: Sprite2D = _anims[ponto][0]
	var peca: Dictionary = _anims[ponto][1]
	s.frame = 0
	s.show()
	var t := create_tween()
	t.tween_method(func(q: float): s.frame = int(q), 0.0, float(peca.quadros) - 0.01, float(peca.quadros) / float(peca.fps))
	t.tween_callback(s.hide)
