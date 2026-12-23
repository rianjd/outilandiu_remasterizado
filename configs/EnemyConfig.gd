extends RefCounted
class_name EnemyConfig

# Inimigos que uma missão pode pôr no mundo (spawn_enemy / objetivos kill e boss).
const SCENES := {
	"ogre": "res://scenes/enemies/Ogre.tscn", "wolf": "res://scenes/enemies/Wolf.tscn",
	"skeleton": "res://scenes/enemies/Skeleton.tscn", "goblin": "res://scenes/enemies/Goblin.tscn",
	"goblin_chief": "res://scenes/enemies/GoblinChief.tscn", "minotaur": "res://scenes/enemies/Minotaur.tscn",
}

# "sprites" = visuais sorteados ao nascer (sem ele: o próprio tipo). Só entra aqui arte
# oficial, no estilo do jogo.
# "attack_rest" = pausa (s) entre o fim de um golpe e o próximo; o golpe em si dura o
# que a animação dura.
const ENEMIES: Dictionary = {
	"ogre": {
		"max_health":     25.0,
		"attack_damage":  10.0,
		"move_speed":     20.0,
		"chase_speed":    80.0,
		"detection_range": 200.0,
		"attack_range":   27.0,
		"drop_item_id":   4,     # couro
		"xp":             12,
		"footprint":      Vector2(22, 10),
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
		"attack_rest":    0.4,
		"drop_item_id":   4,
		"xp":             10,
		"footprint":      Vector2(15, 8),
		"roar_sound":     "res://audio/enemies/wolf_roar.wav",
		"spawn_biome":    "snow",
	},
	# Machado de cabo longo: pesado, lento e de alcance maior que o do ogro
	"minotaur": {
		"max_health":     60.0,
		"attack_damage":  18.0,
		"move_speed":     18.0,
		"chase_speed":    70.0,
		"detection_range": 220.0,
		"attack_range":   36.0,
		"drop_item_id":   4,
		"xp":             40,
		"footprint":      Vector2(32, 14),
	},
	# Arqueiro, adaga, mago e espadachim (tools/sprites/criaturas.py)
	"skeleton": {
		"sprites":        ["skeleton_1", "skeleton_2", "skeleton_3", "skeleton_4"],
		"max_health":     22.0,
		"attack_damage":  9.0,
		"move_speed":     22.0,
		"chase_speed":    55.0,
		"detection_range": 220.0,
		"attack_range":   20.0,
		"attack_rest":    0.15,
		"drop_item_id":   6,     # osso
		"xp":             12,
		"footprint":      Vector2(14, 7),
		"spawn_biome":    "cursed",
	},
	# Goblins (tools/sprites/goblins.py): bando comum e chefes (bárbaro/rei)
	"goblin": {
		"sprites":        ["goblin_warrior", "goblin_hunter", "goblin_rogue", "goblin_poison"],
		"max_health":     16.0,
		"attack_damage":  7.0,
		"move_speed":     28.0,
		"chase_speed":    65.0,
		"detection_range": 230.0,
		"attack_range":   20.0,
		"attack_rest":    0.6,
		"drop_item_id":   7,     # bugiganga goblin
		"xp":             9,
		"footprint":      Vector2(12, 6),
		"spawn_biome":    "forest",
	},
	"goblin_chief": {
		"sprites":        ["goblin_barbarian", "goblin_king"],
		"max_health":     45.0,
		"attack_damage":  14.0,
		"move_speed":     20.0,
		"chase_speed":    48.0,
		"detection_range": 220.0,
		"attack_range":   26.0,
		"attack_rest":    0.6,
		"drop_item_id":   7,
		"xp":             30,
		"footprint":      Vector2(18, 8),
		"spawn_biome":    "hills",
	},
}

static func for_type(enemy_type: String) -> Dictionary:
	return ENEMIES.get(enemy_type, {})

const NAMES_PT := {"ogre": "ogro", "minotaur": "minotauro", "wolf": "lobo", "skeleton": "esqueleto", "goblin": "goblin", "goblin_chief": "chefe goblin"}

static func display_name(enemy_type: String) -> String:
	return str(NAMES_PT.get(enemy_type, enemy_type))
