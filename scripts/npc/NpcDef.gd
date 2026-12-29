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
var bonds: Dictionary = {}          # outro id -> laço (NpcBonds, data/world/lacos.json)
var mora_com := ""                 # divide a casa com este (NpcBonds)
var parentes: Array = []           # ele e os parentes de sangue, em ordem (NpcBonds)
var viuvo := false
var anda_com := ""                 # passeia com este: mesmos pontos, na mesma ordem (NpcBonds)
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
var casa: String = ""            # onde os dados dizem que mora (id da construção); "" = a que tiver vaga
var trabalho: String = ""        # onde trabalha: construção ou posto (barraca, portão); "" = pelo ofício
# O que sai disso no mapa de agora (NpcManager._assign_homes, WorldPlaces)
var places: Dictionary = {}     # location da rotina -> Array[Vector2] (px do mundo)
var building: String = ""        # casa onde mora (world.json villages.<v>.buildings); "" = sem casa no mapa
var work_building: String = ""   # loja/forja/estalagem/clínica onde trabalha (entra pela porta)
var shop: String = ""            # tipo da loja (ShopConfig.SHOPS); "" = a do papel
var stall: bool = false          # atende numa barraca na rua: trabalha no ponto exato
var assento := Vector2.INF         # lugar certo no chão, sem rotina (visita de missão)
var folha_assento := ""           # folha do sentado no chão (images/sprites): já traz cor e roupa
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
	n.folha_assento = str(d.get("folha_assento", ""))
	n.village = str(d.get("village", "brasa"))
	var p: Dictionary = d.get("personality", {})
	for k in p:
		n.personality[k] = float(p[k])
	n.values.assign(d.get("values", []))
	n.mora_com = str(d.get("mora_com", ""))
	n.knowledge.assign(d.get("knowledge", []))
	n.limits.assign(d.get("limits", []))
	n.seed_phrases.assign(d.get("seed_phrases", []))
	n.rumor_lines.assign(d.get("rumor_lines", []))
	n.rumor_fact = str(d.get("rumor_fact", ""))
	n.look = _look(d.get("look", {}), n.species)
	n.casa = str(d.get("casa", ""))
	n.trabalho = str(d.get("trabalho", ""))
	return n

const RACAS := preload("res://data/world/races.json")
static var _corpos := {}         # raça -> corpo próprio (races.json, "body")

# A raça com corpo próprio usa o dela. Cabelo e roupa escritos para outro corpo não
# valem nele: fica só o que veste (ItemConfig.cabe troca o que não cabe)
static func _look(escrito: Dictionary, raca: String) -> Dictionary:
	if _corpos.is_empty():
		for r in RACAS.data.races:
			_corpos[r.id] = r.get("body", "")
	var corpo: String = _corpos.get(raca, "")
	if corpo == "" or escrito.get("body") == corpo:
		return escrito
	return {"body": corpo, "equip": escrito.get("equip", {})}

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

# O jeito dele, em palavras que as condições das falas entendem ("jeito": ["calado"])
func jeito() -> Array:
	var out: Array = []
	for j in JEITO:
		var v := float(personality.get(j[1], 0.5))
		if v >= float(j[2]) and v <= float(j[3]):
			out.append(j[0])
	return out

const JEITO := [["falante", "sociability", 0.65, 1.0], ["calado", "sociability", 0.0, 0.4], ["bravo", "temper", 0.6, 1.0],
	["brincalhão", "humor", 0.65, 1.0], ["medroso", "courage", 0.0, 0.35], ["corajoso", "courage", 0.7, 1.0],
	["generoso", "generosity", 0.7, 1.0], ["sovina", "generosity", 0.0, 0.35], ["esperto", "honesty", 0.0, 0.4]]

# Em qual dos pontos de um lugar ele começa: um por pessoa, o mesmo para quem anda junto
func ponto(n: int) -> int:
	return absi(hash(anda_com if anda_com != "" else id)) % n

func age_group() -> String:
	return "young" if age < 20 else ("old" if age >= 60 else "adult")

func article() -> String:
	return "a" if sex == "f" else "o"
