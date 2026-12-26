extends Area2D
# Item largado no chão (Drops); some depois de um tempo se ninguém pegar.
# De morador morto ("de") não se pega ao encostar: é "Pegar", como os outros interactables.

const LIFETIME := 60.0
const ALCANCE := 24.0

var item_id: int = 0
var qtd := 1
var de := ""                  # morador morto que largou isto (NpcManager.saque)

func _ready() -> void:
	var icon_path := ItemConfig.get_icon(item_id)
	if icon_path != "" and ResourceLoader.exists(icon_path):
		var sprite := Sprite2D.new()
		sprite.texture = load(icon_path)
		sprite.scale = Vector2.ONE * (16.0 / sprite.texture.get_width())   # ícones de tamanhos variados
		add_child(sprite)
		var tw := create_tween().set_loops()
		tw.tween_property(sprite, "position:y", -3.0, 0.6).set_trans(Tween.TRANS_SINE)
		tw.tween_property(sprite, "position:y", 0.0, 0.6).set_trans(Tween.TRANS_SINE)

	if de == "":
		body_entered.connect(_on_body_entered)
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
