extends RefCounted
class_name SpeciesConfig
# Espécies jogáveis e suas regras. A arte vem de tools/sprites/chibi.py em
# camadas ("peças de lego"): um corpo por espécie/estágio/elemento e uma folha
# por peça (cabelo, itens, brilho da magia), todas com a mesma célula.
#
# Lore: ninguém escolhe onde reencarna. Você nasce bebê de uma espécie, com o
# elemento da sua vila (ver VillageConfig).

const DEFAULT_FOOTPRINT := Vector2(12, 6)   # sprites a 75% (~30 px de altura)

const FOOTPRINT := {
	"dragon": Vector2(17, 8),
}

const PLAYABLE: Array[String] = ["dude", "anao", "mage", "fairy", "dragon"]

# equip:  usa equipamento (armas, armadura, capacete, escudo)
# magic:  "learn" aprende magias · "element" só a do seu elemento · "" nenhuma
# stages: estágios de evolução (1 = não evolui)
# body_by_element: o corpo muda de cor com o elemento (seres místicos)
const RULES := {
	"dude":   {"equip": true,  "magic": "learn",   "stages": 1, "body_by_element": false},
	"anao":   {"equip": true,  "magic": "",        "stages": 1, "body_by_element": false},
	"mage":   {"equip": true,  "magic": "learn",   "stages": 3, "body_by_element": false},
	"fairy":  {"equip": false, "magic": "element", "stages": 3, "body_by_element": true},
	"dragon": {"equip": false, "magic": "element", "stages": 3, "body_by_element": true},
}

const STAGE_NAMES := {
	"mage":   ["Aprendiz", "Mago", "Arquimago"],
	"fairy":  ["Fada", "Fada luminosa", "Fada radiante"],
	"dragon": ["Draco", "Draco desperto", "Draco pleno"],
}

# Nível em que cada estágio é alcançado (estágio 1 = nível 1)
const EVOLUTION_LEVELS := [1, 5, 10]

const INFO: Dictionary = {
	"dude": {
		"name": "Humano",
		"description": "Equilibrado. Usa qualquer arma e pode aprender magias.",
		"stats": {"max_health": 100.0, "attack": 10.0, "defense": 5.0, "power": 5.0, "speed": 100.0},
	},
	"anao": {
		"name": "Anão",
		"description": "Resistente e forte no corpo a corpo. Usa armas, mas nenhuma magia.",
		"stats": {"max_health": 130.0, "attack": 12.0, "defense": 9.0, "power": 0.0, "speed": 85.0},
	},
	"mage": {
		"name": "Mago",
		"description": "Frágil, mas aprende magias, usa equipamento e evolui até arquimago.",
		"stats": {"max_health": 80.0, "attack": 7.0, "defense": 3.0, "power": 12.0, "speed": 95.0},
	},
	"fairy": {
		"name": "Fada",
		"description": "Veloz. Não usa equipamento: só a magia do seu elemento; a evolução é de poder e muda o visual.",
		"stats": {"max_health": 75.0, "attack": 8.0, "defense": 3.0, "power": 9.0, "speed": 125.0},
	},
	"dragon": {
		"name": "Draco",
		"description": "Descendente mutado de elfos escuros. Seu poder cresce em estágios, mudando o corpo; garras, sopro elemental e grande resistência.",
		"stats": {"max_health": 150.0, "attack": 14.0, "defense": 7.0, "power": 9.0, "speed": 80.0},
	},
}

# Bônus a cada estágio de evolução (somado aos atributos)
const STAGE_BONUS := {"max_health": 25.0, "attack": 3.0, "defense": 2.0, "power": 3.0}

const STAT_MAX := {"max_health": 150.0, "attack": 14.0, "defense": 9.0, "power": 12.0, "speed": 125.0}

static func footprint(species: String) -> Vector2:
	return FOOTPRINT.get(species, DEFAULT_FOOTPRINT)

static func rules(species: String) -> Dictionary:
	return RULES.get(species, RULES["dude"])

static func can_equip(species: String) -> bool:
	return rules(species).equip

static func magic(species: String) -> String:
	return rules(species).magic

# Quem nasce sabendo magia: seres místicos (a do elemento) e o mago.
# O humano "aprende" (ainda não implementado: ver TODO.md); o anão nunca.
static func starting_spells(species: String, element: String) -> Array:
	var m := magic(species)
	if m == "element" or (m == "learn" and species == "mage"):
		return [SpellConfig.basic_for(element)]
	return []

static func max_stage(species: String) -> int:
	return rules(species).stages

static func display_name(species: String, stage: int = 1) -> String:
	if STAGE_NAMES.has(species):
		return STAGE_NAMES[species][clampi(stage, 1, 3) - 1]
	return INFO.get(species, {}).get("name", species.capitalize())

static func stats_for(species: String) -> Dictionary:
	return INFO.get(species, INFO["dude"]).stats

# Estágio que corresponde a um nível
static func stage_for_level(species: String, level: int) -> int:
	var st := 1
	for i in range(max_stage(species)):
		if level >= EVOLUTION_LEVELS[i]:
			st = i + 1
	return st

# ─── Camadas do sprite ────────────────────────────────────────────────────────

# Roupas opcionais (folhas do corpo com sufixo; ver docs/ROUPAS_PASSOS.md).
# "" = roupa padrão. "gorro" cobre a cabeça: sem cabelo e sem capacete.
const OUTFITS := {
	"dude": ["", "tunica"],
	"mage": ["", "capuz", "gorro"],
}

static func outfits(species: String) -> Array:
	return OUTFITS.get(species, [""])

# Mulheres: roupas próprias (o humano tem corpo feminino: dude_f, dude_f_vestido...)
const FEMALE_OUTFITS := {
	"dude": ["", "tunica", "vestido", "saia"],
	"mage": ["", "capuz", "gorro"],
}
const HAIR_STYLES := {
	"m": ["curto", "raspado", "careca", "moicano", "cacheado", "espetado", "longo_m", "rabo", "coque"],
	"f": ["curto", "longo", "chanel", "rabo", "coque", "trancas"],
}

static func outfits_for(species: String, sex: String) -> Array:
	if sex == "f" and FEMALE_OUTFITS.has(species):
		return FEMALE_OUTFITS[species]
	return outfits(species)

# Roupa escolhida -> sufixo da folha do corpo: humano mulher + "vestido" -> "f_vestido"
static func outfit_key(species: String, sex: String, outfit: String) -> String:
	if sex == "f" and species == "dude":
		return "f" if outfit == "" else "f_" + outfit
	return outfit

# Aparência de um NPC: usa o que o json pede (look.outfit, look.hair_style) se
# for válido; senão sorteia fixo pela semente. Devolve {"outfit": chave, "hair_style": estilo}.
static func npc_appearance(species: String, sex: String, look: Dictionary, seed_text: String) -> Dictionary:
	var opts := outfits_for(species, sex)
	var want := str(look.get("outfit", ""))
	var of: String = want if look.has("outfit") and want in opts else str(opts[absi(hash(seed_text)) % opts.size()])
	var styles: Array = HAIR_STYLES.get(sex, HAIR_STYLES["m"])
	var hs := str(look.get("hair_style", ""))
	if not (hs in styles):
		hs = str(styles[absi(hash(seed_text + "#cabelo")) % styles.size()])
	return {"outfit": outfit_key(species, sex, of), "hair_style": hs}

# Sorteia uma roupa da espécie (renascer, NPCs)
static func random_outfit(species: String, rng: RandomNumberGenerator) -> String:
	var all := outfits(species)
	return str(all[rng.randi() % all.size()])

# Roupa fixa a partir de uma semente (NPC sempre igual)
static func outfit_for_seed(species: String, seed_text: String) -> String:
	var all := outfits(species)
	return str(all[absi(hash(seed_text)) % all.size()])

# Id da folha do corpo: dude, mage_2, dragon_1_fogo, mage_1_capuz...
static func body_id(species: String, stage: int, element: String, outfit: String = "") -> String:
	var id := species
	if max_stage(species) > 1:
		id += "_%d" % clampi(stage, 1, max_stage(species))
	if rules(species).body_by_element:
		id += "_" + ElementConfig.valid(element)
	if outfit != "" and SpriteLibrary.exists(id + "_" + outfit):
		id += "_" + outfit
	return id

# Folhas que vão por cima do corpo, de trás para a frente:
# cabelo, armadura, capacete, escudo, arma e o brilho da magia.
static func layer_ids(species: String, stage: int, element: String, equip: Dictionary, outfit: String = "",
		hair_style: String = "", sex: String = "") -> Array[String]:
	var out: Array[String] = []
	if not can_equip(species):
		return out
	var helmet := int(equip.get("helmet", 0))
	var hair := "equip/hair_" + body_id(species, stage, element, outfit)
	if hair_style != "":      # estilo escolhido: hair_<corpo>_<estilo> (rabo/coque de mulher: _f)
		for cand in ([hair + "_" + hair_style + "_f"] if sex == "f" else []) + [hair + "_" + hair_style]:
			if SpriteLibrary.exists(cand):
				hair = cand
				break
	if hair_style != "careca" and (helmet == 0 or not ItemConfig.hides_hair(helmet)) and SpriteLibrary.exists(hair):
		out.append(hair)
	for slot in ["armor", "helmet", "shield", "weapon"]:
		if slot == "helmet" and outfit == "gorro":
			continue          # o gorro já cobre a cabeça
		var id := int(equip.get(slot, 0))
		if id != 0:
			var sheet := "equip/%s_%s" % [ItemConfig.art(id), species]
			if SpriteLibrary.exists(sheet):
				out.append(sheet)
	# ferramenta de trabalho: só aparece na animação de cortar
	var tool := "equip/machado_lenhador_" + species
	if SpriteLibrary.exists(tool):
		out.append(tool)
	if magic(species) != "":
		out.append("fx/cast_%s_%s" % [ElementConfig.valid(element), species])
	return out

# Retrato da UI: corpo + peças, parado de frente
static func portrait(species: String, stage: int, element: String, equip = null, outfit: String = "") -> Texture2D:
	if not equip is Dictionary:
		equip = starter_equip(species)
	return SpriteLibrary.portrait(body_id(species, stage, element, outfit), layer_ids(species, stage, element, equip, outfit))

# Quem equipa nasce com uma arma simples (o mago, com cajado e chapéu);
# seres místicos não equipam nada
static func starter_equip(species: String) -> Dictionary:
	match species:
		"dude": return {"weapon": ItemConfig.ID.IRON_SWORD}
		"anao": return {"weapon": ItemConfig.ID.AXE}
		"mage": return {"weapon": ItemConfig.ID.OAK_STAFF, "helmet": ItemConfig.ID.WIZARD_HAT}
	return {}
