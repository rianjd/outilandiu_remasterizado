extends Area2D
# Item de missão no chão (erva, cogumelo...): brilha de leve e não some sozinho.
# Quem cria e guarda no save é o QuestSystem.

signal picked

var item_id: int = 0

func _ready() -> void:
	z_index = 1
	var shape := CollisionShape2D.new()
	var c := CircleShape2D.new()
	c.radius = 12.0
	shape.shape = c
	add_child(shape)
	var glow := Sprite2D.new()
	var g := GradientTexture2D.new()
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = Vector2(0.5, 0.0)
	g.width = 32
	g.height = 32
	var grad := Gradient.new()
	grad.set_color(0, Color(1, 0.95, 0.6, 0.55))
	grad.set_color(1, Color(1, 0.95, 0.6, 0.0))
	g.gradient = grad
	glow.texture = g
	add_child(glow)
	var icon_path := ItemConfig.get_icon(item_id)
	if icon_path != "" and ResourceLoader.exists(icon_path):
		var sprite := Sprite2D.new()
		sprite.texture = load(icon_path)
		sprite.scale = Vector2.ONE * (16.0 / sprite.texture.get_width())
		add_child(sprite)
		var tw := create_tween().set_loops()
		tw.tween_property(sprite, "position:y", -2.0, 0.8).set_trans(Tween.TRANS_SINE)
		tw.tween_property(sprite, "position:y", 0.0, 0.8).set_trans(Tween.TRANS_SINE)
	var tw2 := create_tween().set_loops()
	tw2.tween_property(glow, "modulate:a", 0.4, 1.0)
	tw2.tween_property(glow, "modulate:a", 1.0, 1.0)
	body_entered.connect(_on_body_entered, CONNECT_DEFERRED)     # pegar troca o corpo do jogador: fora do passo da física

func _on_body_entered(body: Node2D) -> void:
	if body is Player and not body.is_dead:
		body.collect_item(item_id, 1)
		set_deferred("monitoring", false)
		picked.emit()
		queue_free()
