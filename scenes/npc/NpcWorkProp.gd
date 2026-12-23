extends Node2D
class_name NpcWorkProp
# O que o NPC tem na mão enquanto trabalha, preso à âncora da mão "main" do
# quadro atual do corpo (manifesto "hands", tools/sprites/hand_anchors.py), na
# frente ou atrás do corpo conforme a âncora:
#  - carga: feixe de trigo da colheita, peixe pescado (arte do item no mundo,
#    images/items/world/<nome>.png; sem arte ainda, não desenha nada)
#  - pesca: vara, linha e boia desenhadas em código (madeira do graveto, boia
#    vermelha e branca), no ciclo arremessa → espera → belisca → fisga → segura.
# Só visual: trabalho de rotina de NPC não grava WorldMemory nem PlayerLog (são
# para acontecimentos e para o que o jogador faz); quem vende peixe é a banca do
# pescador (ShopConfig). As falas reagem pela ação da rotina ("fish_work",
# "farm_harvest") que já vai no contexto do NPC.

const CARRY_DIR := "res://images/items/world/"
const ROD_LEN := 14.0
const ROD_COLS := [Color8(94, 53, 67), Color8(143, 82, 82)]
const LINE_COL := Color8(180, 190, 194, 150)
const BOB_COLS := [Color8(179, 56, 49), Color8(221, 230, 224)]
const ROD_REST := -0.75          # rad: vara erguida para a frente
const CAST_FROM := -2.2          # rad: vara para trás no começo do arremesso
const CAST_TO := -0.5
const WAIT := Vector2(4.0, 10.0) # espera pela beliscada (s)
const BITE := 0.7
const REEL := 0.5
const HOLD := 1.4

var body: AnimatedSprite2D
var hands: Dictionary
var res := 1.0
var play: Callable               # (anim: String): o NPC toca a animação do corpo

var _carry: Texture2D
var _fishing := false
var _water := Vector2.ZERO       # boia (local ao NPC)
var _state := ""
var _left := 0.0
var _dur := 1.0
var _hand := Vector2.ZERO
var _front := true
var _fish_tex: Texture2D

static func carry_texture(name: String) -> Texture2D:
	var p := CARRY_DIR + name + ".png"
	return load(p) if ResourceLoader.exists(p) else null

func _ready() -> void:
	_fish_tex = carry_texture("peixe")
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST

func carry(tex: Texture2D) -> void:
	_carry = tex
	queue_redraw()

func is_fishing() -> bool:
	return _fishing

# water: ponto da boia em coordenadas locais do NPC
func start_fishing(water: Vector2) -> void:
	_fishing = true
	_water = water.round()
	_carry = null
	_set_state("cast")

func stop_fishing() -> void:
	if not _fishing:
		return
	_fishing = false
	_state = ""
	queue_redraw()

func _set_state(s: String) -> void:
	_state = s
	match s:
		"cast":
			play.call("fish_cast")
			_dur = maxf(0.2, SpriteLibrary.duration(body.sprite_frames, body.animation))
		"wait":
			play.call("fish")
			_dur = randf_range(WAIT.x, WAIT.y)
		"bite":
			_dur = BITE
		"reel":
			_dur = REEL
		"hold":
			_dur = HOLD
	_left = _dur

func _process(delta: float) -> void:
	if body == null:
		return
	# andou, lutou, caiu: larga a vara (parado olhando o jogador continua pescando)
	if _fishing and not (String(body.animation).begins_with("fish") or String(body.animation).begins_with("idle")):
		stop_fishing()
	if not _fishing and _carry == null:
		return
	_update_hand()
	if _fishing:
		_left -= delta
		if _left <= 0.0:
			match _state:
				"cast": _set_state("wait")
				"wait": _set_state("bite")
				"bite": _set_state("reel")
				"reel": _set_state("hold")
				"hold": _set_state("cast")
	queue_redraw()

func _update_hand() -> void:
	var row: Array = (hands.get("main", {}) as Dictionary).get(String(body.animation), [])
	var h: Array = row[mini(body.frame, row.size() - 1)] if not row.is_empty() else [0.0, -10.0, 1]
	_hand = (Vector2(float(h[0]), float(h[1])) / res).round()
	_front = int(h[2]) == 1
	z_index = 1 if _front else -1

func _u() -> float:
	return 1.0 - _left / maxf(_dur, 0.001)

func _rod_angle() -> float:
	match _state:
		"cast": return lerpf(CAST_FROM, CAST_TO, _u())
		"bite": return ROD_REST + 0.15 * sin(_u() * TAU * 3.0)
		"reel", "hold": return -1.4
	return ROD_REST

func _draw() -> void:
	if _fishing and _state != "hold":
		var fwd := (_water - _hand).normalized() if _water != _hand else Vector2.RIGHT
		var a := _rod_angle()
		var tip := (_hand + fwd * cos(a) * ROD_LEN + Vector2(0.0, sin(a) * ROD_LEN)).round()
		var mid := _hand.lerp(tip, 0.35).round()
		_seg(_hand, mid, ROD_COLS[0])
		_seg(mid, tip, ROD_COLS[1])
		match _state:
			"wait", "bite":
				var dip := 0.0
				if _state == "bite":
					dip = 1.0 + float(int(_u() * 6.0) % 2)
				elif int(Time.get_ticks_msec() / 900) % 3 == 0:
					dip = 1.0
				var bob := _water + Vector2(0.0, dip)
				_sag(tip, bob, 3.0)
				draw_rect(Rect2(bob + Vector2(0, -1), Vector2.ONE), BOB_COLS[1])
				draw_rect(Rect2(bob, Vector2.ONE), BOB_COLS[0])
			"reel":
				var fish := _water.lerp(_hand + Vector2(0, -6), _u()).round()
				_sag(tip, fish, 1.0)
				if _fish_tex:
					draw_texture(_fish_tex, fish - Vector2(_fish_tex.get_width() / 2.0, 0.0).round())
	var held := _carry
	if _fishing and _state == "hold":
		held = _fish_tex
	if held:
		draw_texture(held, (_hand - Vector2(held.get_width() / 2.0, held.get_height() - 4.0)).round())

# linha de 1 px, pixel a pixel (sem serrilhado nem meio pixel)
func _seg(a: Vector2, b: Vector2, c: Color) -> void:
	var n := int(maxf(absf(b.x - a.x), absf(b.y - a.y)))
	for i in n + 1:
		var t := float(i) / maxf(1.0, float(n))
		draw_rect(Rect2(a.lerp(b, t).round(), Vector2.ONE), c)

func _sag(a: Vector2, b: Vector2, sag: float) -> void:
	var prev := a
	for i in range(1, 13):
		var t := float(i) / 12.0
		var p := (a.lerp(b, t) + Vector2(0.0, sin(PI * t) * sag)).round()
		_seg(prev, p, LINE_COL)
		prev = p
