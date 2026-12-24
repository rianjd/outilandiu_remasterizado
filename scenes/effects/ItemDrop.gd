extends Area2D
# Item largado por inimigo; some depois de um tempo se ninguém pegar

const LIFETIME := 60.0

var item_id: int = 0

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

	body_entered.connect(_on_body_entered)
	get_tree().create_timer(LIFETIME).timeout.connect(queue_free)

func _on_body_entered(body: Node2D) -> void:
	if body is Player and not body.is_dead:
		body.collect_item(item_id, 1)
		Efeitos.toca(self, "pega_item", {"alvo": body, "alt": 4.0})
		set_deferred("monitoring", false)
		queue_free()
