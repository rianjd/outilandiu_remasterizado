extends RefCounted
class_name NpcRoutine
# Rotina por papel (data/world/routines.json): blocos hora -> ações/lugar.
# block_at(role, hour) devolve o bloco ativo; blocos podem virar a meia-noite
# (from > to, ex. 22 -> 6).

const FILE := "res://data/world/routines.json"

static var _routines := {}

static func _load() -> void:
	if not _routines.is_empty():
		return
	var f := FileAccess.open(FILE, FileAccess.READ)
	if f == null:
		return
	var d = JSON.parse_string(f.get_as_text())
	if d is Dictionary:
		_routines = d.get("routines", {})
	if not _routines.has("leader"):
		_routines["leader"] = LEADER_DEFAULT

# rotina do líder até a IA de falas escrever uma em routines.json
const LEADER_DEFAULT := [
	{"from": 7.0, "to": 12.0, "id": "audience", "actions": ["look_around", "talk_gesture"], "location": "hall"},
	{"from": 12.0, "to": 13.0, "id": "walk", "actions": ["look_around"], "location": "village"},
	{"from": 13.0, "to": 20.0, "id": "audience_pm", "actions": ["look_around", "talk_gesture"], "location": "hall"},
	{"from": 20.0, "to": 7.0, "id": "sleep", "actions": ["lie_down"], "location": "home"},
]

static func blocks(role: String) -> Array:
	_load()
	return _routines.get(role, _routines.get("villager", []))

static func block_at(role: String, hour: float) -> Dictionary:
	for b in blocks(role):
		var a := float(b.from)
		var z := float(b.to)
		if (a <= z and hour >= a and hour < z) or (a > z and (hour >= a or hour < z)):
			return b
	return {}

# Animação do corpo para uma ação do catálogo (as que não têm arte ficam paradas)
const WORK_ANIMS := {
	"farm_work": "plant", "farm_plant": "plant", "farm_harvest": "plant", "sweep": "plant",
	"pet_animal": "plant", "set_trap": "plant", "tend_wound": "plant",
	"hammer_work": "chop", "smith_cool": "chop", "chop_wood": "chop",
}

static func anim_for(action: String) -> String:
	return WORK_ANIMS.get(action, "idle")

# Dentro de casa (some do mapa): dormir
static func is_inside(block: Dictionary) -> bool:
	return str(block.get("location", "")) == "home" and "lie_down" in block.get("actions", [])

# Dentro de alguma construção: dormindo em casa ou trabalhando na loja dele
static func inside_for(def, block: Dictionary) -> bool:
	# agenda de missão: "away" = fora do mapa (viajando); "quest" = sempre fora
	if bool(block.get("away", false)):
		return true
	if block.has("quest"):
		return false
	# sem construção (vila sem casas): fica do lado de fora, nunca "em lugar nenhum"
	if is_inside(block):
		return def == null or building_for(def, block) != ""
	return def != null and def.work_building != "" and str(block.get("location", "")) == def.work_loc

# Qual construção (id) para este bloco: a de trabalho ou a casa
static func building_for(def, block: Dictionary) -> String:
	if def.work_building != "" and str(block.get("location", "")) == def.work_loc:
		return def.work_building
	return def.building
