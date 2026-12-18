extends Node2D
# Fumaça do dash (dash_smoke.png / dash_smoke_top.png, 48x32, frames 0-8)

func play(dir: Vector2) -> void:
	var horizontal: bool = absf(dir.x) >= absf(dir.y)
	var texture: Texture2D = preload("res://images/dash_smoke.png") if horizontal else preload("res://images/dash_smoke_top.png")
	var sprite := AnimatedSprite2D.new()
	sprite.sprite_frames = SpriteSheet.build(texture, Vector2i(48, 32), {
		"smoke": [0, 8, 15, false],
	})
	sprite.flip_h = dir.x > 0.0
	sprite.flip_v = dir.y > 0.0 and not horizontal
	add_child(sprite)
	sprite.play("smoke")
	await sprite.animation_finished
	queue_free()
