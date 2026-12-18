extends Node2D
class_name WallTorch
# Tocha acesa presa na parede (tile animado do dungeontileset, linha 22).
# Pegar dá o item Tocha (ItemConfig.ID.TORCH); some de vez (world_flags[flag]).

const REACH := 26.0

var flag := ""
var _sprite: AnimatedSprite2D
var _light: PointLight2D

func _ready() -> void:
	if flag != "" and bool(GameData.world_flags.get(flag, false)):
		queue_free()
		return
	add_to_group("interactables")
	_sprite = AnimatedSprite2D.new()
	var sf := SpriteFrames.new()
	sf.set_animation_speed("default", 6.0)
	var tex: Texture2D = load(Player.TORCH_TILE)
	for i in 6:
		var at := AtlasTexture.new()
		at.atlas = tex
		at.region = Rect2(i * 16, 0, 16, 24)
		sf.add_frame("default", at)
	_sprite.sprite_frames = sf
	_sprite.position = Vector2(0, -8)
	add_child(_sprite)
	_sprite.play("default")
	_light = PointLight2D.new()
	_light.texture = NightLights.make_light_texture(64)
	_light.texture_scale = 2.2
	_light.energy = 1.0
	_light.color = Color(1.0, 0.60, 0.28)
	_light.position = Vector2(0, -10)
	add_child(_light)

func interact_label() -> String:
	return "Pegar a tocha"

func can_interact(player: Node2D) -> bool:
	return player.global_position.distance_to(global_position) <= REACH

func interact(player: Node2D) -> void:
	if player.has_method("collect_item"):
		player.collect_item(ItemConfig.ID.TORCH, 1)
	if flag != "":
		GameData.world_flags[flag] = true
	queue_free()
