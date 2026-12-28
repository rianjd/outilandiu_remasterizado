class_name CameraJogador
extends Camera2D
# Segue o jogador com uma mola só, que nunca passa do ponto: arranca, vira e para sem solavanco.
# `adianta`: quantos segundos à frente do passo ela mira, até `teto` px. mola x adianta = 2 deixa quem
# corre no meio da tela; menos que isso, ele vai um pouco à frente dela.
# Anda no passo da física, junto com o jogador, e o motor desliza os dois de um passo ao outro.
# A tremida e o coice são o `offset`, de Efeitos.gd.

var _v := Vector2.ZERO
var andar := Vector2.ZERO        # px/s da câmera neste passo, sem a tremida: o borrão da borda (Efeitos.gd)
@onready var _quem := get_parent() as Player

func _ready() -> void:
	top_level = true
	corta()

# Já aparece no lugar, sem correr até lá (porta, teletransporte)
func corta() -> void:
	global_position = _mira()
	_v = Vector2.ZERO
	andar = Vector2.ZERO
	reset_physics_interpolation()

func _physics_process(delta: float) -> void:
	var m := float(Efeitos.camera().mola)
	var alvo := _mira()
	var falta := global_position - alvo
	if falta.length() > get_viewport_rect().size.x / zoom.x:      # mais longe que uma tela: teletransporte
		corta()
		return
	var x := (_v + falta * m) * delta
	var some := exp(-m * delta)
	_v = (_v - x * m) * some
	var novo := alvo + (falta + x) * some
	andar = (novo - global_position) / delta
	global_position = novo

# Dentro do mapa (ou do cômodo): na beirada, a mola freia antes de encostar
func _mira() -> Vector2:
	var c := Efeitos.camera()
	var p := _quem.global_position + (_quem.velocity * float(c.adianta)).limit_length(float(c.teto)) * Settings.tremida
	var meia := get_viewport_rect().size / zoom * 0.5
	return p.clamp(Vector2(limit_left, limit_top) + meia, (Vector2(limit_right, limit_bottom) - meia).max(Vector2(limit_left, limit_top) + meia))
