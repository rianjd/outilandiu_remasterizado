class_name GroundShadow
extends Node2D
# Sombra sob o personagem (shader ground_shadow): um corpo e dois pés que
# seguem a passada; encolhe quando o corpo sobe, estica no dash, some na água.
# O Player chama tick() todo quadro.

const SHADER := preload("res://shaders/ground_shadow.gdshader")

var _rect := ColorRect.new()
var _mat := ShaderMaterial.new()
var _scale := Vector2.ONE
var _alpha := 1.0
var _feet := [Vector2.ZERO, Vector2.ZERO]
var _sizes := [1.0, 1.0]

func setup(foot_width: float) -> void:
	var size := Vector2(roundf(foot_width * 3.0) + 8.0, roundf(foot_width * 1.0) + 8.0)
	if _rect.get_parent() == null:
		_mat.shader = SHADER
		_rect.material = _mat
		_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(_rect)
	_rect.size = size
	_rect.position = -size / 2.0
	_rect.pivot_offset = size / 2.0
	_mat.set_shader_parameter("size_px", size)
	_mat.set_shader_parameter("body_r", Vector2(foot_width * 0.5, foot_width * 0.19))
	_mat.set_shader_parameter("foot_r", Vector2(foot_width * 0.32, foot_width * 0.14))

# lift: 0 = pé no chão, 1 = corpo no alto do passo; stretch: escala extra (dash)
# dir: para onde anda (na tela); stride: -1..1 posição da passada; air_a/air_b: quanto cada pé está no ar
func tick(delta: float, lift: float, stretch: Vector2, alpha: float,
		dir: Vector2, stride: float, air_a: float, air_b: float) -> void:
	var k := 1.0 - exp(-delta * 18.0)
	_scale = _scale.lerp(stretch * (1.0 - 0.12 * lift), k)
	_alpha = lerpf(_alpha, alpha, k)
	_rect.scale = _scale
	modulate.a = _alpha
	var d := Vector2(dir.x, dir.y * 0.5)             # chão visto de cima, achatado
	var side := Vector2(-dir.y, dir.x * 0.5) * 2.6   # um pé de cada lado
	var reach := -4.5 * stride        # mesmo sentido das pernas
	var want := [d * reach + side, -d * reach - side]
	var sz := [1.0 - 0.45 * air_a, 1.0 - 0.45 * air_b]
	for i in 2:
		_feet[i] = (_feet[i] as Vector2).lerp(want[i], k)
		_sizes[i] = lerpf(_sizes[i], sz[i], k)
	_mat.set_shader_parameter("foot_a", _feet[0])
	_mat.set_shader_parameter("foot_b", _feet[1])
	_mat.set_shader_parameter("size_a", _sizes[0])
	_mat.set_shader_parameter("size_b", _sizes[1])


# ─── Modo automático (inimigos e NPCs) ───────────────────────────────────────
# Segue um AnimatedSprite2D: lê a ação (walk/run/idle) pelo nome da animação e
# a direção pelo movimento do dono.
var _auto: AnimatedSprite2D
var _last_pos := Vector2.ZERO
var _dir := Vector2.DOWN

static func attach(owner: Node2D, sprite: AnimatedSprite2D, foot_width: float) -> GroundShadow:
	var sh := GroundShadow.new()
	owner.add_child(sh)
	owner.move_child(sh, 0)
	sh.setup(clampf(foot_width, 8.0, 26.0))
	sh._auto = sprite
	sh._last_pos = owner.global_position
	return sh

# Criatura cuja folha diz a sombra de cada quadro (SpriteLibrary: extra.sombra): [x, y, raio
# maior, raio menor, giro, altura no ar]. No ar, ela encolhe e clareia.
var _quadros := {}

static func attach_folha(owner: Node2D, sprite: AnimatedSprite2D, sombra: Dictionary) -> GroundShadow:
	var sh := attach(owner, sprite, 16.0)
	sh._quadros = sombra
	var meia := 0.0
	for a in sombra.values():
		for s in a:
			meia = maxf(meia, float(s[2]) + maxf(absf(s[0]), absf(s[1])))
	var lado := ceilf(meia) * 2.0 + 8.0
	sh._rect.size = Vector2(lado, lado)
	sh._rect.position = -sh._rect.size / 2.0
	var pes_fora := Vector2(9999, 9999)      # sem as manchas dos dois pés
	for par in [["size_px", sh._rect.size], ["borda", Vector2(1.14, 1.14)], ["foot_a", pes_fora], ["foot_b", pes_fora]]:
		sh._mat.set_shader_parameter(par[0], par[1])
	return sh

func _segue_quadro() -> void:
	var a: Array = _quadros.get(String(_auto.animation), [])
	if a.is_empty():
		return
	var s: Array = a[mini(_auto.frame, a.size() - 1)]
	var k := 1.0 - minf(0.5, float(s[5]) / 26.0)
	var vira := -1.0 if _auto.flip_h else 1.0
	_mat.set_shader_parameter("centro", Vector2(float(s[0]) * vira, s[1]))
	_mat.set_shader_parameter("giro", float(s[4]) * vira)
	_mat.set_shader_parameter("body_r", Vector2(float(s[2]) * k + 1.0, maxf(2.0, float(s[3]) * k)))
	modulate.a = k

func _process(delta: float) -> void:
	if _auto == null or not is_instance_valid(_auto) or delta <= 0.0:
		return
	if not _quadros.is_empty():
		_segue_quadro()
		return
	var owner := get_parent() as Node2D
	var moved := owner.global_position - _last_pos
	_last_pos = owner.global_position
	if moved.length() > 0.05:
		_dir = moved.normalized()
	var anim := String(_auto.animation)
	var walking := anim.contains("walk") or anim.contains("run") or (moved.length() / delta > 4.0)
	var frames := _auto.sprite_frames
	var n := maxi(1, frames.get_frame_count(_auto.animation)) if frames else 1
	var phase := (float(_auto.frame) + _auto.frame_progress) / float(n)
	var s := sin(TAU * phase)
	if walking:
		tick(delta, 0.6 * absf(s), Vector2.ONE, 1.0, _dir, cos(TAU * phase), maxf(0.0, -s), maxf(0.0, s))
	else:
		tick(delta, 0.0, Vector2.ONE, 1.0, _dir, 0.0, 0.0, 0.0)
