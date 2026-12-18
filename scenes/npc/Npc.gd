extends CharacterBody2D
class_name Npc
# Substitui npc.js
# Farmer.gd e Fisherman.gd herdam e sobrescrevem apenas o comportamento específico

@export var npc_type: String = "farmer"
@export var move_speed: float = 20.0
@export var home_position: Vector2

@onready var sprite: AnimatedSprite2D = $AnimatedSprite2D

var closest_work_target: Node2D
var is_working: bool = false
var is_active: bool = true
var direction: Vector2 = Vector2.RIGHT

func _ready() -> void:
	GroundShadow.attach(self, sprite, 12.0)   # subclasses chamam super._ready()

func _physics_process(_delta: float) -> void:
	if not is_active:
		return

	if is_working:
		velocity = Vector2.ZERO
	elif is_instance_valid(closest_work_target):
		_move_to_target()
	else:
		_wander()

	move_and_slide()
	_play_anim()

func _move_to_target() -> void:
	var delta := closest_work_target.position - position
	direction = delta.normalized()

	if delta.length() < 5.0:
		on_reach_target()
	else:
		velocity = direction * move_speed

func on_reach_target() -> void:
	pass  # sobrescrito por Farmer, Fisherman, etc.

func _wander() -> void:
	velocity = Vector2.ZERO

func _play_anim() -> void:
	if velocity == Vector2.ZERO:
		sprite.play(npc_type + "_turn")
	elif abs(direction.x) > abs(direction.y):
		sprite.play(npc_type + "_side")
		sprite.flip_h = direction.x > 0
	elif direction.y < 0:
		sprite.play(npc_type + "_up")
	else:
		sprite.play(npc_type + "_down")

func deactivate() -> void:
	is_active = false
	hide()

func activate() -> void:
	is_active = true
	show()
