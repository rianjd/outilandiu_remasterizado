extends Node2D
class_name GiftSpot
# Lugar onde se deixa um presente para um povo inteiro (povos.deixa em
# data/world/relacoes.json): o portão dos dracos, a árvore das fadas, a beira do mar.
# Uma vez por dia. Quem cria: Forasteiros.

const ALCANCE := 40.0

var mgr: NpcManager
var povo := ""
var vila := ""
var nome := ""

func _ready() -> void:
	add_to_group("interactables")

func interact_label() -> String:
	return nome

func can_interact(player: Node2D) -> bool:
	return player.global_position.distance_to(global_position) <= ALCANCE and Relacoes.jogador() != povo \
		and mgr.flow.povos.aceita(povo) >= 0 and not mgr.rua.tem_passe(vila)

func interact(player: Node2D) -> void:
	player.perform(self, "idle", 0.8)

func work_done(player: Node2D) -> void:
	var it := mgr.flow.povos.aceita(povo)
	var plano = await EscolhaItens.escolhe(player, {it: 1})
	if plano == null:
		return
	player.entrega(plano, player.remove_item.bind(it, 1))
	Caption.say("Você deixa %s e dá um passo para trás." % ItemConfig.item_name(it).to_lower())
	mgr.da_presente({"reason": "lugar", "lugar": true, "item": it, "povo": povo, "village": vila,
		"valor": int(Relacoes.dados().chaves.presente.valor)}, global_position)
