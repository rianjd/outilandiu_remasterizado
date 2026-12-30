extends Node2D
class_name BuildingDoor
# Porta de uma construção (NpcManager.buildings): o jogador perto aperta a
# tecla de interação e entra (World.enter_building).

const REACH := 20.0
const LABELS := {"shop": "Entrar na loja", "inn": "Entrar na estalagem", "clinic": "Entrar na clínica",
	"forge": "Entrar na forja", "barracks": "Entrar no quartel", "farmhouse": "Entrar", "house": "Entrar", "mine": "Entrar na mina",
	"hall": "Entrar na casa do rei", "church": "Entrar na catedral"}

var building_id := ""
var use := "house"
var shop := ""            # tipo da loja (ShopConfig): o rótulo diz qual é
var world: Node
var rotulo := ""          # texto próprio (senão, o do uso)
var chega := ""           # ponto do interior onde se aparece
var quando := {}          # condição (falas) para a porta existir; {} = sempre

func _ready() -> void:
	add_to_group("interactables")

func interact_label() -> String:
	if rotulo != "":
		return rotulo
	if shop != "":
		return "Entrar: " + str(ShopConfig.SHOPS[shop].title)
	return LABELS.get(use, "Entrar")

# Porta trancada: lock() devolve o que o jogador pensa ao tentar ("" = aberta).
var lock := func() -> String: return ""

# Trancada: ainda dá pra tentar (o jogador lê o porquê), mas qualquer ação
# possível por perto vem antes dela (Player._update_interact_target)
func blocked() -> bool:
	return str(lock.call()) != ""

func can_interact(player: Node2D) -> bool:
	return player.global_position.distance_to(global_position) <= REACH and JsonInterior.vale(quando)

func interact(player: Node2D) -> void:
	var why: String = lock.call()
	if why != "":
		if player.has_method("think"):
			player.think(why)
		return
	if world:
		world.vai(building_id, chega)
