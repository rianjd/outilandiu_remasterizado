extends Node2D
# Efeito de cura (healing.png, 64x64, frames 0-10)

func _ready() -> void:
	z_index = 3
	var sprite := AnimatedSprite2D.new()
	sprite.sprite_frames = SpriteSheet.build(preload("res://images/healing.png"), Vector2i(64, 64), {
		"heal": [0, 10, 15, false],
	})
	sprite.scale = Vector2(0.75, 0.75)
	add_child(sprite)
	sprite.play("heal")
	await sprite.animation_finished
	queue_free()
