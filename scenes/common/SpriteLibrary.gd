extends RefCounted
class_name SpriteLibrary
# Carrega os personagens padronizados por tools/sprites/build_sprites.py:
#   res://images/sprites/<id>.png  — uma animação por linha, células iguais
#   res://images/sprites/<id>.json — célula, âncora (pé) e animações
#
# A origem do nó fica no PÉ do personagem (sprite.offset), então trocar de
# animação nunca faz o boneco "pular", e o y-sort funciona naturalmente.
#
# Nomes padrão: idle_*, walk_*, attack_*, cast_*, hurt_*, death
# (* = down/left/right/up e, nos personagens jogáveis, as diagonais
# down_left/down_right/up_left/up_right). Use resolve() para obter um nome
# que exista: numa diagonal, um boneco de 4 direções usa a vista lateral.

const DIR := "res://images/sprites/"
const FALLBACK_ID := "dude"
const LAVA := preload("res://scenes/player/lava.gdshader")

# Se uma ação não existir, tenta a próxima da lista
const ACTION_FALLBACK := {
	"attack_sword": "attack",
	"attack_dagger": "attack",
	"attack_bow": "attack",
	"attack_staff": "attack",
	"cast_staff": "cast",
	"swim": "walk",
	"run": "walk",         # sem folha de correr: anda
	"swim_idle": "idle",
	"cast": "attack",
	"especial": "attack",
	"attack": "idle",
	"hurt": "idle",
	"freia": "idle",
	"walk": "idle",
	"harvest": "plant",
	"plant": "idle",
	"fish": "idle",
	"fish_cast": "attack",
}

# Animações derivadas: montadas em tempo de jogo a partir dos quadros de outra
# animação da MESMA folha (corpo e camadas), sem folha nova e sem mexer na arte
# ajustada à mão. Vale para todas as direções que a origem tiver; as âncoras das
# mãos ("hands") seguem os mesmos quadros.
#   colher = abaixa e puxa (quadros 0,1,1,0 do plantar)
#   pescar = parado (segura a vara); arremessar = o golpe sem arma
const DERIVED := {
	"harvest": {"from": "plant", "frames": [0, 1, 1, 0], "fps": 6.0, "loop": false},
	"fish": {"from": "idle", "frames": [], "fps": 0.0, "loop": true},
	"fish_cast": {"from": "attack", "frames": [], "fps": 0.0, "loop": false},
}

# Uma folha aberta ocupa uns 20 MB. Só fica na memória a que algum boneco está usando,
# mais as últimas OCIOSAS que ninguém usa (trocar de arma, morador que volta)
const OCIOSAS := 12
static var _cache := {}               # id -> CharacterData, da usada há mais tempo para a mais nova

static func _guarda(id: String, data: CharacterData) -> void:
	var livres := ociosas()
	for k in livres.slice(0, maxi(0, livres.size() - OCIOSAS)):
		_cache.erase(k)
	_cache[id] = data

# As que só a _cache segura: têm tantas referências quanto uma recém-criada
static func ociosas() -> Array:
	var nova := CharacterData.new()
	nova.frames = SpriteFrames.new()
	var sem_uso := _usos(nova)
	return _cache.keys().filter(func(id): return _usos(_cache[id]) == sem_uso)

static func _usos(data: CharacterData) -> int:
	return data.frames.get_reference_count()

class CharacterData:
	var id: String
	var frames: SpriteFrames
	var offset: Vector2       # aplicar em AnimatedSprite2D.offset
	var cell: Vector2i
	var body_height: int      # altura do corpo parado, em pixels do mundo
	var cast_height: float    # altura de onde a magia sai sem cajado (a mão; no draco, a boca)
	var anchor: Vector2i      # pé, dentro da célula
	var res := 1.0            # pixels da textura por pixel do mundo (arte HD = 2)
	var scale := Vector2.ONE  # aplicar em AnimatedSprite2D.scale (= 1/res)
	var lids: Array           # olho fechado: [[x, y, cor], ...] a partir do pé (tools/sprites/eye_anchors.py)
	var hands: Dictionary     # "main"|"off" -> linha -> [[x, y, frente], ...]: cada mão a partir do pé (tools/sprites/hand_anchors.py)
	var extra := {}           # criatura (tools/sprites/monstros_anim.py): passada, ritmo, sombra e eventos por quadro, fio (a fiandeira); volta (efeito em laço)
	var hand: String          # folha presa à mão (tocha): em qual delas; a âncora é o ponto do cabo que fica nela

static func exists(id: String) -> bool:
	return ResourceLoader.exists(DIR + id + ".json")

static func load_character(id: String) -> CharacterData:
	if not exists(id):
		push_warning("Sprite '%s' não padronizado; usando '%s'" % [id, FALLBACK_ID])
		id = FALLBACK_ID
	if id in _cache:
		var pronta: CharacterData = _cache[id]
		_cache.erase(id)
		_cache[id] = pronta           # a mais nova vai para o fim
		return pronta

	var manifest: Dictionary = (load(DIR + id + ".json") as JSON).data
	var texture: Texture2D = load(DIR + id + ".png")
	var cw: int = manifest.cell[0]
	var ch: int = manifest.cell[1]

	var frames := _frames(id, manifest, texture)

	var data := CharacterData.new()
	data.id = id
	data.frames = frames
	data.cell = Vector2i(cw, ch)
	# Com o sprite centralizado, desloca para que a âncora (pé) caia na origem
	data.offset = Vector2(cw / 2.0 - float(manifest.anchor[0]), ch / 2.0 - float(manifest.anchor[1]))
	data.res = float(manifest.get("res", 1))
	data.scale = Vector2.ONE / data.res
	data.body_height = int(round(float(manifest.get("body_height", ch)) / data.res))
	data.cast_height = float(manifest.cast_height) / data.res if manifest.has("cast_height") else data.body_height * 0.5
	data.anchor = Vector2i(int(manifest.anchor[0]), int(manifest.anchor[1]))
	data.hands = _derived_hands(_breathe_hands(manifest.get("hands", {}), BREATH_LOW.get(texture.resource_path, {})))
	data.lids = manifest.get("lids", [])
	data.hand = str(manifest.get("hand", ""))
	for k in ["passada", "sombra", "eventos", "fio"]:
		data.extra[k] = manifest.get(k, {})
	data.extra.tons = manifest.get("tons", [])      # quem apaga ou desbota ao cair (Queda)
	for k in ["ritmo", "volta"]:
		data.extra[k] = {}
		for a in manifest.anims:
			if manifest.anims[a].has(k):
				data.extra[k][a] = manifest.anims[a][k]
	frames.set_meta(HANDS_META, data.hands)
	_guarda(id, data)
	return data

# Onde está o quadro i: na linha da animação ou, na folha de células sem repetição
# ("cells", peças da espécie), na célula que a lista diz
static func _celula(manifest: Dictionary, a: Dictionary, i: int) -> Rect2i:
	var cell := Vector2i(int(manifest.cell[0]), int(manifest.cell[1]))
	var c := Vector2i(i, int(a.get("row", 0)))
	if a.has("cells"):
		c = Vector2i(int(a.cells[i]) % int(manifest.cols), int(a.cells[i]) / int(manifest.cols))
	return Rect2i(c * cell, cell)

# Uma animação por linha do manifesto, recortada da folha (mesma grade para camadas)
static func _frames(id: String, manifest: Dictionary, texture: Texture2D) -> SpriteFrames:
	var cw: int = manifest.cell[0]
	var ch: int = manifest.cell[1]
	var frames := SpriteFrames.new()
	frames.remove_animation("default")
	var hits := {}
	for anim_name in manifest.anims:
		var a: Dictionary = manifest.anims[anim_name]
		var times: Array = a.get("times", [])      # duração de cada quadro, em quadros do fps (sem ela, 1)
		frames.add_animation(anim_name)
		frames.set_animation_speed(anim_name, a.fps)
		frames.set_animation_loop(anim_name, a.loop)
		for i in int(a.frames):
			var atlas := AtlasTexture.new()
			atlas.atlas = texture
			atlas.region = _celula(manifest, a, i)
			frames.add_frame(anim_name, atlas, float(times[i]) if i < times.size() else 1.0)
		if a.has("hit"):
			hits[anim_name] = int(a.hit)
	frames.set_meta(HITS_META, hits)
	_breathe(id, frames, texture, manifest)
	_add_derived(frames)
	return frames

# Idle de 2 quadros vira 3 (alto, baixo, mais baixo, baixo): o que se moveu do
# 1º para o 2º quadro anda mais 1 px no 3º, inteiro (sem esticar). Montado no
# carregamento a partir dos quadros da folha; vale igual para corpo e camadas.
# BREATH_LOW[textura][animação] = linha abaixo da parte que se move (mãos).
static var BREATH_LOW := {}

# Montar o quadro pede os pixels da folha, e trazê-los da placa custa ~10 ms por
# folha: por isso ele vem pronto de images/sprites/breath/ (tools/sprites/bake_breath.gd,
# que usa este mesmo código). Folha sem o quadro pronto, ou que mudou depois
# dele, é montada na hora.
static func _breathe(id: String, frames: SpriteFrames, texture: Texture2D, manifest: Dictionary) -> void:
	var low := {}
	var mid := {}                     # animação -> textura do quadro mais baixo
	var baked := _baked_breath(id)
	if not baked.is_empty():
		low = baked.low
		var strip: Texture2D = load(baked.path) if not low.is_empty() else null
		for anim_name in low:
			var at := AtlasTexture.new()
			at.atlas = strip
			at.region = Rect2(mid.size() * int(manifest.cell[0]), 0, int(manifest.cell[0]), int(manifest.cell[1]))
			mid[anim_name] = at
	else:
		var made := breath_images(manifest, texture)
		for anim_name in made:
			low[anim_name] = made[anim_name].low
			mid[anim_name] = ImageTexture.create_from_image(made[anim_name].image)
	for anim_name in mid:
		var t1 := frames.get_frame_texture(anim_name, 1)
		frames.add_frame(anim_name, mid[anim_name])
		frames.add_frame(anim_name, t1)
		frames.set_animation_speed(anim_name, frames.get_animation_speed(anim_name) * 2.0)
	if not low.is_empty():
		BREATH_LOW[texture.resource_path] = low

# animação -> {low, image}: o 3º quadro de cada idle de 2 quadros da folha
static func breath_images(manifest: Dictionary, texture: Texture2D) -> Dictionary:
	var out := {}
	var img: Image = null
	var cell := Vector2i(int(manifest.cell[0]), int(manifest.cell[1]))
	for anim_name in manifest.anims:
		var anim: Dictionary = manifest.anims[anim_name]
		if not str(anim_name).begins_with("idle") or int(anim.frames) != 2:
			continue
		if img == null:
			img = texture.get_image()
			if img.is_compressed():
				img.decompress()
		var a := img.get_region(_celula(manifest, anim, 0))
		var b := img.get_region(_celula(manifest, anim, 1))
		var low := _moved_bottom(a, b)
		if low <= 0:
			continue
		var c := Image.create(cell.x, cell.y, false, Image.FORMAT_RGBA8)
		b.convert(Image.FORMAT_RGBA8)
		c.blit_rect(b, Rect2i(0, low, cell.x, cell.y - low), Vector2i(0, low))
		c.blend_rect(b, Rect2i(0, 0, cell.x, low), Vector2i(0, 1))
		out[anim_name] = {"low": low, "image": c}
	return out

# Toda folha do projeto (id = caminho dentro de images/sprites, sem extensão)
static func all_ids(sub := "") -> Array:
	var out := []
	for f in DirAccess.get_files_at(DIR + sub):
		if f.ends_with(".json"):
			out.append(sub + f.get_basename())
	for d in DirAccess.get_directories_at(DIR + sub):
		if DIR + sub + d + "/" != BREATH_DIR:
			out.append_array(all_ids(sub + d + "/"))
	return out

# ids sem o quadro da respiração em dia (rodar tools/sprites/bake_breath.gd)
static func stale_breath() -> Array:
	return all_ids().filter(func(id): return not id.begins_with(Queda.PASTA) and _baked_breath(id).is_empty())     # caído não tem idle

const BREATH_DIR := "res://images/sprites/breath/"
static var _breath_index = null

static func breath_path(id: String) -> String:
	return BREATH_DIR + id.replace("/", "__") + ".png"

# {low, path} do quadro pronto; vazio = não há, ou a folha mudou (só dá para
# conferir onde o PNG de origem existe: rodando do projeto, não no jogo exportado)
static func _baked_breath(id: String) -> Dictionary:
	if _breath_index == null:
		var f := BREATH_DIR + "index.json"
		_breath_index = (load(f) as JSON).data if ResourceLoader.exists(f) else {}
	var e: Dictionary = _breath_index.get(id, {})
	var src := DIR + id + ".png"
	if e.is_empty() or FileAccess.file_exists(src) and FileAccess.get_md5(src) != str(e.md5):
		return {}
	return {"low": e.low, "path": breath_path(id)}

# ─── Carga em segundo plano ───────────────────────────────────────────────────
# Pede as folhas a threads e devolve true quando TODAS já podem ser usadas sem
# travar. Quem cria personagem perto do jogador (NpcManager) pergunta antes, a
# cada verificação. wait = espera agora (testes, teleporte).
static var _asked := {}               # id -> [caminhos pedidos]

static func request(ids: Array, wait := false) -> bool:
	var faltam := ids.filter(func(id): return not _cache.has(id) and exists(id))
	if not wait:
		for id in faltam:
			if not _asked.has(id):
				_asked[id] = [DIR + id + ".json", DIR + id + ".png", breath_path(id)].filter(func(p): return ResourceLoader.exists(p))
				for p in _asked[id]:
					ResourceLoader.load_threaded_request(p)
		if faltam.any(func(id): return _asked[id].any(func(p): return ResourceLoader.load_threaded_get_status(p) == ResourceLoader.THREAD_LOAD_IN_PROGRESS)):
			return false
	for id in faltam:                 # todas juntas: nenhuma é solta antes de o boneco nascer
		var held: Array = _asked.get(id, []).map(func(p): return ResourceLoader.load_threaded_get(p))   # segura até montar
		load_character(id)
		held.clear()
		_asked.erase(id)
	return true

# primeira linha abaixo de tudo que mudou entre os dois quadros (0 = nada mudou)
static func _moved_bottom(a: Image, b: Image) -> int:
	for y in range(a.get_height() - 1, -1, -1):
		for x in a.get_width():
			if a.get_pixel(x, y) != b.get_pixel(x, y):
				return y + 1
	return 0

# "plant_up" -> ("plant", "_up"); "death" -> ("death", "")
static func _derived_names(source: String) -> Array:
	var out := []
	for d in DERIVED:
		var from: String = DERIVED[d].from
		var suffix := source.substr(from.length())
		if source.begins_with(from) and (suffix == "" or suffix.substr(1) in DIR_NAMES and suffix[0] == "_"):
			out.append([d, d + suffix])
	return out

static func _add_derived(frames: SpriteFrames) -> void:
	for src in frames.get_animation_names():
		for pair in _derived_names(src):
			var spec: Dictionary = DERIVED[pair[0]]
			var name: String = pair[1]
			if frames.has_animation(name):
				continue
			var n := frames.get_frame_count(src)
			var order: Array = spec.frames if not (spec.frames as Array).is_empty() else range(n)
			frames.add_animation(name)
			frames.set_animation_speed(name, spec.fps if spec.fps > 0.0 else frames.get_animation_speed(src))
			frames.set_animation_loop(name, spec.loop)
			for i in order:
				var at := mini(int(i), n - 1)
				frames.add_frame(name, frames.get_frame_texture(src, at), frames.get_frame_duration(src, at))

# mãos do idle de 3 quadros: no 3º, a mão que estava na parte que se move desce 1 px
static func _breathe_hands(hands: Dictionary, lows: Dictionary) -> Dictionary:
	for side in hands:
		var rows: Dictionary = hands[side]
		for anim_name in lows:
			var row: Array = rows.get(anim_name, [])
			if row.size() != 2:
				continue
			var h: Array = (row[1] as Array).duplicate()
			if int(h[1]) < int(lows[anim_name]):
				h[1] = int(h[1]) + 1
			rows[anim_name] = [row[0], row[1], h, row[1]]
	return hands

static func _derived_hands(hands: Dictionary) -> Dictionary:
	for side in hands:
		var rows: Dictionary = hands[side]
		for src in rows.keys():
			for pair in _derived_names(src):
				if rows.has(pair[1]):
					continue
				var spec: Dictionary = DERIVED[pair[0]]
				var row: Array = rows[src]
				var order: Array = spec.frames if not (spec.frames as Array).is_empty() else range(row.size())
				rows[pair[1]] = order.map(func(i): return row[mini(int(i), row.size() - 1)])
	return hands

# Devolve o nome de animação mais adequado que exista.
#   action: "idle", "walk", "attack", "cast", "hurt", "death"
#   dir:    "down", "left", "right", "up"
#   facing_h: último lado horizontal ("left"/"right"), usado quando não há
#             arte para cima/baixo (ex.: battlers laterais)
static func resolve(frames: SpriteFrames, action: String, dir: String, facing_h: String = "right") -> String:
	var parts := dir.split("_")          # "down_left" -> ["down", "left"]
	var horizontal: String = parts[parts.size() - 1]
	var vertical: String = parts[0]
	var current := action
	while current != "":
		for candidate in [
			"%s_%s" % [current, dir],
			"%s_%s" % [current, horizontal],
			"%s_%s" % [current, vertical],
			"%s_%s" % [current, facing_h],
			current,
			"%s_down" % current,
		]:
			if frames.has_animation(candidate):
				return candidate
		current = ACTION_FALLBACK.get(current, "")
	return "idle_down"

# ─── Direções ────────────────────────────────────────────────────────────────

const DIR_NAMES := ["right", "down_right", "down", "down_left", "left", "up_left", "up", "up_right"]

# Vetor (pode ser diagonal) -> nome da direção em 8 setores
static func dir_name(v: Vector2) -> String:
	var sector := wrapi(roundi(v.angle() / (PI / 4.0)), 0, 8)
	return DIR_NAMES[sector]

static func dir_vector(name: String) -> Vector2:
	var v := Vector2.ZERO
	if "left" in name: v.x -= 1.0
	if "right" in name: v.x += 1.0
	if "up" in name: v.y -= 1.0
	if "down" in name: v.y += 1.0
	return v.normalized() if v != Vector2.ZERO else Vector2.DOWN

static func duration(frames: SpriteFrames, anim: String) -> float:
	return time_until(frames, anim, frames.get_frame_count(anim)) if frames.has_animation(anim) else 0.0

# Segundos do começo da animação até entrar no quadro (cada um tem a sua duração)
static func time_until(frames: SpriteFrames, anim: String, frame: int) -> float:
	var t := 0.0
	for i in frame:
		t += frames.get_frame_duration(anim, i)
	return t / maxf(frames.get_animation_speed(anim), 0.001)

# Segundos até o golpe acertar; folha que não diz o quadro: no último
static func hit_time(frames: SpriteFrames, anim: String) -> float:
	if not frames.has_animation(anim):
		return 0.0
	var last := frames.get_frame_count(anim) - 1
	return time_until(frames, anim, mini(frames.get_meta(HITS_META, {}).get(anim, last), last))

# ─── Camadas (peças de lego) ─────────────────────────────────────────────────
# Personagens jogáveis: corpo + folhas por cima (cabelo, itens, brilho da magia),
# todas com os mesmos nomes de animação e o pé no mesmo lugar (a célula pode ser menor). As camadas são filhas
# do sprite do corpo e só copiam a animação e o quadro dele (herdam posição,
# escala e cor — o piscar de dano vale para tudo). A folha presa à mão (tocha) é
# a exceção de grade: anima sozinha (a chama) e segue a mão do quadro do corpo.

const LAYER_META := &"sprite_layer"
const HAND_META := &"sprite_hand"      # na camada: a mão em que está presa
const HITS_META := &"sprite_hits"      # nos quadros do corpo: animação -> quadro em que o golpe acerta ("hit" da folha)
const HANDS_META := &"sprite_hands"    # nos quadros do corpo: CharacterData.hands

static func set_layers(body: AnimatedSprite2D, ids: Array) -> void:
	for c in body.get_children():
		if c.has_meta(LAYER_META):
			body.remove_child(c)
			c.queue_free()
	for id in ids:
		if not exists(id):
			push_warning("Camada '%s' não existe" % id)
			continue
		var chr := load_character(id)
		var layer := AnimatedSprite2D.new()
		layer.set_meta(LAYER_META, id)
		layer.sprite_frames = chr.frames
		layer.offset = chr.offset
		layer.texture_filter = body.texture_filter
		layer.use_parent_material = true    # corte na linha d'água etc. vale para as peças
		if chr.hand != "":
			layer.set_meta(HAND_META, chr.hand)
			layer.play()
		if id.begins_with("fx/cast_") and not id.begins_with("fx/cast_terra"):
			var m := ShaderMaterial.new()      # carga da magia viva desde a criação (mãos ou cajado)
			m.shader = LAVA
			layer.material = m
			layer.use_parent_material = false
		body.add_child(layer)
	if not body.has_meta(&"layers_synced"):
		body.set_meta(&"layers_synced", true)
		body.frame_changed.connect(func(): sync_layers(body))
		body.animation_changed.connect(func(): sync_layers(body))
	sync_layers(body)

static func sync_layers(body: AnimatedSprite2D) -> void:
	for c in body.get_children():
		if not c.has_meta(LAYER_META):
			continue
		var layer := c as AnimatedSprite2D
		if layer.has_meta(HAND_META):
			_follow_hand(body, layer)
			continue
		var has := layer.sprite_frames.has_animation(body.animation)
		layer.visible = has
		if has:
			if layer.animation != body.animation:
				layer.animation = body.animation
			layer.frame = mini(body.frame, layer.sprite_frames.get_frame_count(body.animation) - 1)
			if layer.flip_h != body.flip_h:       # corpo que cai para o outro lado (Estados)
				layer.flip_h = body.flip_h
				layer.offset.x *= -1.0

# A mão do quadro: [x, y, frente] a partir do pé; vazio = o corpo não tem mãos nesta animação
static func hand_at(frames: SpriteFrames, side: String, anim: String, frame: int) -> Array:
	var row: Array = frames.get_meta(HANDS_META, {}).get(side, {}).get(anim, [])
	return row[mini(frame, row.size() - 1)] if not row.is_empty() else []

# Vai pelo offset (e não pela posição) para a linha d'água do corpo valer também aqui
static func _follow_hand(body: AnimatedSprite2D, layer: AnimatedSprite2D) -> void:
	var h := hand_at(body.sprite_frames, layer.get_meta(HAND_META), body.animation, body.frame)
	layer.visible = not h.is_empty()
	if layer.visible:
		var grip := load_character(layer.get_meta(LAYER_META)).offset
		layer.offset = (grip + Vector2(h[0], h[1])).round()
		layer.show_behind_parent = int(h[2]) == 0    # mão coberta pelo corpo: atrás dele

static func layer_ids_of(body: AnimatedSprite2D) -> Array:
	var out := []
	for c in body.get_children():
		if c.has_meta(LAYER_META):
			out.append(c.get_meta(LAYER_META))
	return out

# ─── Retrato ─────────────────────────────────────────────────────────────────

static var _portraits := {}

# Quadro de idle_down (corpo + camadas) recortado num quadrado — retrato da UI
# cores: ver Aparencia.tabela
static func portrait(id: String, layers: Array = [], cores: Array = []) -> Texture2D:
	var key := "%s|%s|%s" % [id, ",".join(layers), cores]
	if key in _portraits:
		return _portraits[key]
	var data := load_character(id)
	var anim := resolve(data.frames, "idle", "down")
	var side := float(data.body_height + 6) * data.res
	var local := Rect2(data.anchor.x - side / 2.0, data.anchor.y + 2 * data.res - side, side, side)
	local = Rect2i(local.intersection(Rect2(Vector2.ZERO, Vector2(data.cell))))
	var img := _frame_image(data, anim, local)
	Aparencia.pinta_imagem(img, cores)
	for layer_id in layers:
		if not exists(layer_id):
			continue
		var l := load_character(layer_id)
		var h := hand_at(data.frames, l.hand, anim, 0)
		if not h.is_empty():       # presa à mão: a âncora da folha cai nela
			var part := _frame_image(l, l.frames.get_animation_names()[0], Rect2i(Vector2i.ZERO, l.cell))
			var at := data.anchor + Vector2i(Vector2(h[0], h[1]).round()) - l.anchor - Vector2i(local.position)
			img.blend_rect(part, Rect2i(Vector2i.ZERO, l.cell), at)
		elif l.frames.has_animation(anim):
			var desvio := l.anchor - data.anchor                 # a peça tem célula própria: vale o pé
			var visto := Rect2i(Vector2i(local.position) + desvio, Vector2i(local.size)).intersection(Rect2i(Vector2i.ZERO, l.cell))
			var part := _frame_image(l, anim, visto)
			Aparencia.pinta_imagem(part, cores)
			img.blend_rect(part, Rect2i(Vector2i.ZERO, part.get_size()), visto.position - desvio - Vector2i(local.position))
	var tex := ImageTexture.create_from_image(img)
	_portraits[key] = tex
	return tex

static func _frame_image(data: CharacterData, anim: String, local: Rect2i) -> Image:
	var frame: AtlasTexture = data.frames.get_frame_texture(anim, 0)
	var sheet := frame.atlas.get_image()
	if sheet == null:               # sem janela (testes) a folha montada na hora não tem imagem
		return Image.create_empty(maxi(1, local.size.x), maxi(1, local.size.y), false, Image.FORMAT_RGBA8)
	if sheet.is_compressed():
		sheet.decompress()
	sheet.convert(Image.FORMAT_RGBA8)
	return sheet.get_region(Rect2i(Vector2i(frame.region.position) + local.position, local.size))
