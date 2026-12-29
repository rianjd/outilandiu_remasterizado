extends Area2D
# Item largado no chão (Drops); some depois de um tempo se ninguém pegar.
# De morador morto ("de") não se pega ao encostar: é "Pegar", como os outros interactables.

const LIFETIME := 60.0
const ALCANCE := 24.0

var item_id: Variant = 0     # chave do item (ItemConfig.chave)
var qtd := 1
var de := ""                  # morador morto que largou isto (NpcManager.saque)

func _ready() -> void:
	var icon_path := ItemConfig.get_icon(item_id)
	var path := ItemConfig.chao_do_item(icon_path)
	if icon_path != "" and ResourceLoader.exists(path):     # parado, 1 px de arte = 1 px do mundo
		var sprite := Sprite2D.new()
		sprite.texture = load(path)
		sprite.centered = false
		sprite.offset = -(sprite.texture.get_size() / 2.0).floor()
		add_child(sprite)
		Drops.deita(self, sprite)

	if de == "":
		body_entered.connect(_on_body_entered, CONNECT_DEFERRED)     # pegar troca o corpo do jogador: fora do passo da física
	else:
		add_to_group("interactables")
	get_tree().create_timer(LIFETIME).timeout.connect(queue_free)

func _on_body_entered(body: Node2D) -> void:
	if body is Player and not body.is_dead:
		_pega(body)

func interact_label() -> String:
	return "Pegar"

func can_interact(player: Node2D) -> bool:
	return global_position.distance_to(player.global_position) <= ALCANCE

func interact(player: Node2D) -> void:
	_pega(player)
	if de != "":
		get_tree().call_group("npc_manager", "saque", de, global_position)

func _pega(player: Node2D) -> void:
	player.collect_item(item_id, qtd)
	Efeitos.toca(self, "pega_item", {"alvo": player, "alt": 4.0})
	remove_from_group("interactables")
	set_deferred("monitoring", false)
	queue_free()
