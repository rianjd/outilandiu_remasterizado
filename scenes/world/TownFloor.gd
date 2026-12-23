class_name TownFloor
extends RefCounted
## Piso das ruas da cidade mais perto do jogador, no shader do chão (shaders/ground.gdshaderinc).
## Cada cidade tem um mapa de ruas (tools/world/ruas.py) e duas folhas de peças (data/world/ruas.json);
## só as de uma cidade ficam na memória.

const TABLE := "res://data/world/ruas.json"
const LOAD_PX := 1300.0            # distância da beira do mapa da cidade em que o piso carrega
const DROP_PX := 2400.0            # e em que é solto

var material: ShaderMaterial
var current := ""                  # cidade no shader
var _maps := {}                    # cidade -> {rect: Rect2 (px), piso, file, w, h}
var _dir := ""
var _table := {}
var _task := -1
var _loading := ""
var _got := {}

func _init(data: WorldData, mat: ShaderMaterial) -> void:
	material = mat
	_dir = data.dir
	_table = JSON.parse_string(FileAccess.get_file_as_string(TABLE))
	var villages: Dictionary = data.manifest.get("villages", {})
	for id in villages:
		var m: Dictionary = villages[id].get("ruas", {})
		if not m.is_empty():
			_maps[id] = {"rect": Rect2(m.x, m.y, m.w * m.cell, m.h * m.cell), "piso": str(m.piso), "file": str(m.file), "w": int(m.w), "h": int(m.h)}

## `now`: espera a leitura (entrada no mundo, teleporte)
func follow(p: Vector2, threads: bool, now := false) -> void:
	if _task >= 0 and (now or WorkerThreadPool.is_task_completed(_task)):
		finish()
		_show(_loading, _got)
	var near := ""
	var best := LOAD_PX
	for id in _maps:
		var d := _dist(_maps[id].rect, p)
		if d < best:
			best = d
			near = id
	if near == "" and current != "" and _dist(_maps[current].rect, p) > DROP_PX:
		_show("", {})
	if _task < 0 and near != "" and near != current:
		_loading = near
		if threads and not now:
			_task = WorkerThreadPool.add_task(_read.bind(near), false, "piso")
		else:
			_read(near)
			_show(near, _got)

func finish() -> void:
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1

static func _dist(r: Rect2, p: Vector2) -> float:
	return p.distance_to(p.clamp(r.position, r.end))

func _read(id: String) -> void:
	var m: Dictionary = _maps[id]
	var raw := FileAccess.get_file_as_bytes(_dir.path_join(m.file)).decompress(m.w * m.h * 4, FileAccess.COMPRESSION_DEFLATE)
	_got = {"map": Image.create_from_data(m.w, m.h, false, Image.FORMAT_RGBA8, raw)}
	if m.piso != "":
		var piso: Dictionary = _table[m.piso].piso
		_got.sheet = load("res://" + str(piso.folha))
		_got.pieces = load("res://" + str(piso.peca))
		_got.edge = piso.beira

func _show(id: String, got: Dictionary) -> void:
	current = id
	_got = {}
	var edge: Dictionary = got.get("edge", {})
	var r: Rect2 = _maps[id].rect if id != "" else Rect2(0, 0, 1, 1)
	var u := {
		"town_mode": 0 if id == "" else (2 if got.has("sheet") else 1),
		"town_rect": Vector4(r.position.x, r.position.y, r.size.x, r.size.y),
		"town_map": ImageTexture.create_from_image(got.map) if id != "" else null,
		"town_sheet": got.get("sheet"), "town_pieces": got.get("pieces"),
		"town_bed": float(edge.get("leito", 0.3)), "town_shadow": bool(edge.get("sombra", true)),
		"town_edge": float(edge.get("teto", 0.0)),
	}
	for k in u:
		material.set_shader_parameter(k, u[k])
