class_name MineLaje
extends Node2D
# A laje rachada do corredor da mina e o fio de água que sai dela (as folhas "interior"laje* e
# "interior"fio* de data/world/minas.json), com o morcego que bebe a luz (fx/mina_morcego) na 1ª vez que o
# jogador chega perto. Fechada quando o mundo tem uma das flags "fechada" (quem marca é a missão).
# O morcego visto fica no PlayerLog (a tag do json da laje) e no fim some no escuro.

const FX := "res://images/sprites/fx/"

var meta: Dictionary
var fechada := false
var morcego: Sprite2D
var _bat: Dictionary
var _player: Node2D
var _laje: Sprite2D
var _laje_luz: Sprite2D
var _fio: Sprite2D
var _luz: PointLight2D
var _morcego_luz: Sprite2D
var _anim := "aberta"
var _t := 0.0
var _q := -1            # quadro do morcego (-1: não está em cena)
var _qt := 0.0
var _unshaded := CanvasItemMaterial.new()

static func dados(mina := "") -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(str(MineSite.dados(mina).interior) + "laje.json"))

static func esta_fechada(d: Dictionary) -> bool:
	return d.fechada.any(func(f): return bool(GameData.world_flags.get(f, false)))

# ground: a camada do chão (o fio fica abaixo de quem anda); luz: o degradê do interior
func setup(prefixo: String, ground: Node2D, player: Node2D, luz: PointLight2D) -> void:
	meta = JSON.parse_string(FileAccess.get_file_as_string(prefixo + "laje.json"))
	_player = player
	fechada = esta_fechada(meta)
	_unshaded.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	position = Vector2(meta.pos[0], meta.pos[1])
	var cell := Vector2(meta.cell[0], meta.cell[1])
	_laje = _sprite(prefixo + "laje.png", cell, self)
	_laje.offset = -Vector2(meta.anchor[0], meta.anchor[1])
	_laje_luz = _sprite(prefixo + "laje_brilho.png", cell, _laje)
	_laje_luz.offset = _laje.offset
	_laje_luz.material = _unshaded
	var agua := _sprite(prefixo + "fio.png", Vector2(meta.fio.size[0], meta.fio.size[1]), ground)
	agua.position = Vector2(meta.fio.pos[0], meta.fio.pos[1])
	_fio = _sprite(prefixo + "fio_brilho.png", Vector2(meta.fio.brilho.cell[0], meta.fio.brilho.cell[1]), ground)
	_fio.position = Vector2(meta.fio.brilho.pos[0], meta.fio.brilho.pos[1])
	_fio.material = _unshaded
	_luz = luz
	_luz.position = Vector2(meta.luz.pos[0], meta.luz.pos[1])
	add_child(_luz)
	_toca("fechada" if fechada else "aberta")
	add_to_group("eter_laje")

func _sprite(path: String, cell: Vector2, parent: Node) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = load(path)
	s.centered = false
	s.region_enabled = true
	s.region_rect = Rect2(Vector2.ZERO, cell)
	parent.add_child(s)
	return s

func eter_ponto() -> Vector2:
	return global_position

func eter_fecha() -> void:
	if not fechada:
		fechada = true
		_toca("fecha")

func _toca(nome: String) -> void:
	_anim = nome
	_t = 0.0
	_quadro(0)

# Quadro i da animação atual na laje, no fio e na luz
func _quadro(i: int) -> void:
	var a: Dictionary = meta.anims[_anim]
	var x := (int(a.from) + i) * int(meta.cell[0])
	_laje.region_rect.position.x = x
	_laje_luz.region_rect.position.x = x
	var f: Array = meta.fio.brilho.pulso
	var fq := int(f[0]) + mini(i, int(f[1]) - int(f[0])) if _anim == "pulso" else int(meta.fio.brilho.parado)
	_fio.region_rect.position.x = fq * int(meta.fio.brilho.cell[0])
	var e: Array = meta.luz.energia
	var forca: float = e[i] if _anim == "fecha" else (e[-1] if _anim == "fechada" else e[0])
	_luz.energy = forca
	_luz.visible = forca > 0.0
	_fio.modulate.a = forca / float(e[0])

func _process(delta: float) -> void:
	var a: Dictionary = meta.anims[_anim]
	_t += delta
	var t := _t * float(a.fps)
	var i := 0
	var times: Array = a.get("times", [])
	if times.is_empty():
		i = int(t)
	else:
		while i < times.size() and t >= float(times[i]):
			t -= float(times[i])
			i += 1
	if i < int(a.frames):
		_quadro(i)
	elif a.loop:
		_quadro(i % int(a.frames))
	else:
		_toca("fechada" if _anim != "pulso" else "aberta")
	_morcego(delta)

func _morcego(delta: float) -> void:
	if _q < 0:
		var m: Dictionary = meta.morcego
		if fechada or _player == null or PlayerLog.has_tag(m.tag) \
				or _player.global_position.distance_to(global_position) > float(m.raio):
			return
		PlayerLog.add("viu_cena", {"tags": [m.tag]})      # já no começo: carregar no meio não repete
		_entra()
		return
	_qt += delta
	var passo := float(_bat.times[_q]) / float(_bat.fps)
	if _qt < passo:
		return
	_qt -= passo
	_q += 1
	if _q >= int(_bat.frames):
		morcego.queue_free()         # some no escuro: não vira bicho
		morcego = null
		_q = -1
		return
	_cena()

func _entra() -> void:
	_bat = JSON.parse_string(FileAccess.get_file_as_string(FX + "mina_morcego.json"))
	var cell := Vector2(_bat.cell[0], _bat.cell[1])
	morcego = _sprite(FX + "mina_morcego.png", cell, get_parent())
	_morcego_luz = _sprite(FX + "mina_morcego_brilho.png", cell, morcego)
	_morcego_luz.material = _unshaded
	_q = 0
	_qt = 0.0
	_cena()

func _cena() -> void:
	var cell := Vector2(_bat.cell[0], _bat.cell[1])
	var cols := int(_bat.cols)
	morcego.region_rect.position = Vector2(_q % cols, _q / cols) * cell
	# ordena pelo chão onde bebe (à frente da laje); o voo é só o desenho que sobe
	var c := Vector2(_bat.caminho[_q][0], _bat.caminho[_q][1])
	morcego.position = Vector2(meta.bebe[0] + c.x, meta.bebe[1])
	morcego.offset = Vector2(-_bat.anchor[0], c.y - _bat.anchor[1])
	_morcego_luz.offset = morcego.offset
	var b: int = _bat.brilho.map(func(v): return int(v)).find(_q)
	_morcego_luz.visible = b >= 0
	if b >= 0:
		_morcego_luz.region_rect.position = Vector2(b % cols, b / cols) * cell
	var est: Dictionary = _bat.estados
	if _q == int(est.luz[0]) - 4 and not fechada:
		_toca("pulso")
	var onde := {"em": get_parent().to_global(morcego.position), "alt": -c.y + 16.0}
	if _q == int(est.incha[0]):
		Efeitos.toca(self, "fumo_some", onde)
	elif _q == int(est.bate[0]):
		Efeitos.toca(self, str(Efeitos.dados().acerto.leve), onde)
