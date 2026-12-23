extends RefCounted
class_name EnemyConfig

# Inimigos que uma missão pode pôr no mundo (spawn_enemy / objetivos kill e boss).
const SCENES := {
	"ogre": "res://scenes/enemies/Ogre.tscn", "wolf": "res://scenes/enemies/Wolf.tscn",
	"skeleton": "res://scenes/enemies/Skeleton.tscn", "goblin": "res://scenes/enemies/Goblin.tscn",
	"goblin_chief": "res://scenes/enemies/GoblinChief.tscn",
}

# "sprites" = visuais sorteados ao nascer (sem ele: o próprio tipo). Só entra aqui arte
# oficial, no estilo do jogo. Goblins e esqueletos dos packs são modelos ainda não
# adequados ("model_sprites"): até lá não nascem no mundo (EnemySpawner.ENEMY_SCENES)
# e, nas missões, usam o visual de um inimigo oficial.
const ENEMIES: Dictionary = {
	"ogre": {
		"max_health":     25.0,
		"attack_damage":  10.0,
		"move_speed":     20.0,
		"chase_speed":    80.0,
		"detection_range": 200.0,
		"attack_range":   20.0,
		"drop_item_id":   4,     # couro
		"xp":             12,
		"footprint":      Vector2(17, 8),
		"roar_sound":     "res://audio/enemies/ogre_roar.mp3",
		"spawn_biome":    "grass",
	},
	"wolf": {
		"max_health":     20.0,
		"attack_damage":  8.0,
		"move_speed":     30.0,
		"chase_speed":    100.0,
		"detection_range": 250.0,
		"attack_range":   18.0,
		"drop_item_id":   4,
		"xp":             10,
		"footprint":      Vector2(15, 8),
		"roar_sound":     "res://audio/enemies/wolf_roar.wav",
		"spawn_biome":    "snow",
	},
	# Skeletons Pack #1 (assets_src/skeletons): 4 modelos
	"skeleton": {
		"sprites":        ["wolf"],
		"model_sprites":  ["skeleton_1", "skeleton_2", "skeleton_3", "skeleton_4"],
		"max_health":     22.0,
		"attack_damage":  9.0,
		"move_speed":     22.0,
		"chase_speed":    55.0,
		"detection_range": 220.0,
		"attack_range":   20.0,
		"drop_item_id":   6,     # osso
		"xp":             12,
		"footprint":      Vector2(14, 7),
		"spawn_biome":    "cursed",
	},
	# Goblin Pack #1 (assets_src/goblin): bando comum e chefes (bárbaro/rei)
	"goblin": {
		"sprites":        ["ogre"],
		"model_sprites":  ["goblin_warrior", "goblin_hunter", "goblin_rogue", "goblin_poison"],
		"max_health":     16.0,
		"attack_damage":  7.0,
		"move_speed":     28.0,
		"chase_speed":    65.0,
		"detection_range": 230.0,
		"attack_range":   20.0,
		"drop_item_id":   7,     # bugiganga goblin
		"xp":             9,
		"footprint":      Vector2(12, 6),
		"spawn_biome":    "forest",
	},
	"goblin_chief": {
		"sprites":        ["ogre"],
		"model_sprites":  ["goblin_barbarian", "goblin_king"],
		"max_health":     45.0,
		"attack_damage":  14.0,
		"move_speed":     20.0,
		"chase_speed":    48.0,
		"detection_range": 220.0,
		"attack_range":   26.0,
		"drop_item_id":   7,
		"xp":             30,
		"footprint":      Vector2(18, 8),
		"spawn_biome":    "hills",
	},
}

static func for_type(enemy_type: String) -> Dictionary:
	return ENEMIES.get(enemy_type, {})

const NAMES_PT := {"ogre": "ogro", "wolf": "lobo", "skeleton": "esqueleto", "goblin": "goblin", "goblin_chief": "chefe goblin"}

static func display_name(enemy_type: String) -> String:
	return str(NAMES_PT.get(enemy_type, enemy_type))
