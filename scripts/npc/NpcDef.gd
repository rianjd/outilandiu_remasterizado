extends Resource
class_name NpcDef

@export var id: String = ""
@export var display_name: String = ""
@export var species: String = "human"
@export var sex: String = "m"
@export var age: int = 30
@export var role: String = "villager"
@export var village: String = "brasa"
@export var personality: Dictionary = {
	"courage": 0.5,
	"humor": 0.5,
	"sociability": 0.5,
	"honesty": 0.5,
	"temper": 0.5,
	"generosity": 0.5,
}
@export var values: Array[String] = []
@export var bonds: Dictionary = {}
@export var knowledge: Array[String] = []
@export var limits: Array[String] = []
@export var seed_phrases: Array[String] = []
@export var rumor_lines: Array[String] = []
@export var rumor_fact: String = ""
@export var schedule: Array[Dictionary] = []

func context_tags() -> Dictionary:
	return {
		"species": species,
		"sex": sex,
		"role": role,
		"village": village,
	}

# Visual e lugares (data/npcs/*.json)
var role_label: String = ""
var look: Dictionary = {}       # {"body": "dude", "equip": {slot: id}, "hair": [r, g, b]}
var places: Dictionary = {}     # location da rotina -> Array[Vector2] (px do mundo)
var building: String = ""        # casa onde mora (world.json villages.<v>.buildings); "" = sem casa no mapa
var work_building: String = ""   # loja/forja/estalagem/clínica onde trabalha (entra pela porta)
var work_loc: String = ""        # location da rotina que acontece dentro dela (ex. "market")

static func from_dict(d: Dictionary) -> NpcDef:
	var n := NpcDef.new()
	n.id = str(d.get("id", ""))
	n.display_name = str(d.get("display_name", n.id))
	n.species = str(d.get("species", "human"))
	n.sex = str(d.get("sex", "m"))
	n.age = int(d.get("age", 30))
	n.role = str(d.get("role", "villager"))
	n.role_label = str(d.get("role_label", n.role))
	n.village = str(d.get("village", "brasa"))
	var p: Dictionary = d.get("personality", {})
	for k in p:
		n.personality[k] = float(p[k])
	n.values.assign(d.get("values", []))
	n.bonds = d.get("bonds", {})
	n.knowledge.assign(d.get("knowledge", []))
	n.limits.assign(d.get("limits", []))
	n.seed_phrases.assign(d.get("seed_phrases", []))
	n.rumor_lines.assign(d.get("rumor_lines", []))
	n.rumor_fact = str(d.get("rumor_fact", ""))
	n.look = d.get("look", {})
	var pl: Dictionary = d.get("places", {})
	for k in pl:
		var pts: Array[Vector2] = []
		for xy in pl[k]:
			pts.append(Vector2(float(xy[0]), float(xy[1])))
		n.places[str(k)] = pts
	return n

# Traço mais forte da personalidade (tag "personality" do banco de falas)
func dominant_trait() -> String:
	var best := ""
	var best_v := -1.0
	for k in personality:
		var v: float = absf(float(personality[k]) - 0.5)
		if v > best_v:
			best_v = v
			best = k
	return best
