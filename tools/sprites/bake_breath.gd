extends Node
# Deixa pronto o 3º quadro da respiração de cada folha (images/sprites/breath/),
# para o jogo não precisar trazer a folha da placa ao carregar. Mesmo código do
# jogo (SpriteLibrary.breath_images). Rodar depois de mudar qualquer folha:
#   godot --headless --path . res://tools/sprites/BakeBreath.tscn   (e depois --import)
# Só refaz o que mudou (md5 do PNG); o Smoke acusa folha sem quadro em dia.

func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(SpriteLibrary.BREATH_DIR)
	var index_path := SpriteLibrary.BREATH_DIR + "index.json"
	var old = JSON.parse_string(FileAccess.get_file_as_string(index_path)) if FileAccess.file_exists(index_path) else {}
	var index := {}
	var made := 0
	for id in SpriteLibrary.all_ids().filter(func(i): return not i.begins_with(Queda.PASTA)):      # caído não tem idle
		var md5 := FileAccess.get_md5(SpriteLibrary.DIR + id + ".png")
		if str(old.get(id, {}).get("md5", "")) == md5:
			index[id] = old[id]
			continue
		var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(SpriteLibrary.DIR + id + ".json"))
		var imgs := SpriteLibrary.breath_images(manifest, load(SpriteLibrary.DIR + id + ".png"))
		var low := {}
		if not imgs.is_empty():
			var cell := Vector2i(int(manifest.cell[0]), int(manifest.cell[1]))
			var strip := Image.create(cell.x * imgs.size(), cell.y, false, Image.FORMAT_RGBA8)
			for anim in imgs:
				strip.blit_rect(imgs[anim].image, Rect2i(Vector2i.ZERO, cell), Vector2i(low.size() * cell.x, 0))
				low[anim] = imgs[anim].low
			strip.save_png(SpriteLibrary.breath_path(id))
		index[id] = {"md5": md5, "low": low}
		made += 1
	FileAccess.open(index_path, FileAccess.WRITE).store_string(JSON.stringify(index, " ", false))
	print("respiração: %d folhas, %d refeitas" % [index.size(), made])
	get_tree().quit()
