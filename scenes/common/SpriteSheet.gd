extends RefCounted
class_name SpriteSheet
# Equivalente ao `anims.generateFrameNumbers(key, {start, end})` do Phaser.
# Monta SpriteFrames em código a partir de uma spritesheet em grade, o que
# permite trocar a espécie do player em tempo de execução (vem do servidor).

# anims: { "nome": [inicio, fim, fps, loop] }
static func add_anims(frames: SpriteFrames, texture: Texture2D, frame_size: Vector2i, anims: Dictionary) -> SpriteFrames:
	var columns: int = maxi(1, texture.get_width() / frame_size.x)
	var rows: int = maxi(1, texture.get_height() / frame_size.y)
	var total := columns * rows

	for anim_name in anims:
		var spec: Array = anims[anim_name]
		var first: int = spec[0]
		var last: int = mini(spec[1], total - 1)
		if frames.has_animation(anim_name):
			frames.remove_animation(anim_name)
		frames.add_animation(anim_name)
		frames.set_animation_speed(anim_name, spec[2])
		frames.set_animation_loop(anim_name, spec[3])

		for i in range(first, last + 1):
			var atlas := AtlasTexture.new()
			atlas.atlas = texture
			atlas.region = Rect2(
				(i % columns) * frame_size.x,
				(i / columns) * frame_size.y,
				frame_size.x,
				frame_size.y
			)
			frames.add_frame(anim_name, atlas)
	return frames

static func build(texture: Texture2D, frame_size: Vector2i, anims: Dictionary) -> SpriteFrames:
	var frames := SpriteFrames.new()
	if frames.has_animation("default"):
		frames.remove_animation("default")
	return add_anims(frames, texture, frame_size, anims)
