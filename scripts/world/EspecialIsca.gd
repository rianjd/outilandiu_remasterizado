class_name EspecialIsca
extends Node2D
# O véu que o velado deixa para trás: os inimigos por perto atacam o pano por um tempo.

const VISTA := 110.0
var dura := 2.0
var _t := 0.0

static func deixa(de: Node2D, s: float) -> EspecialIsca:
	var i := EspecialIsca.new()
	i.dura = s
	i.position = de.position
	var copia := AnimatedSprite2D.new()          # o próprio corpo, parado e esbranquiçado
	copia.sprite_frames = de.sprite.sprite_frames
	copia.offset = de.sprite.offset
	copia.scale = de.sprite.scale
	copia.play(SpriteLibrary.resolve(copia.sprite_frames, "idle", de.direction, "left" if "left" in de.direction else "right"))
	copia.modulate = Color(1.15, 1.15, 1.3, 0.75)
	i.add_child(copia)
	de.get_parent().add_child(i)
	for n in de.get_tree().get_nodes_in_group("enemies"):
		if not n.is_dead and n.global_position.distance_to(i.global_position) < VISTA:
			n.provocado(i, s)
	return i

func _process(delta: float) -> void:
	_t += delta
	var pano: Node2D = get_child(0)
	pano.modulate.a = 0.75 * clampf((dura - _t) / 0.4, 0.0, 1.0)
	pano.position.x = roundf(sin(_t * 5.0))
	if _t >= dura:
		queue_free()

# O que Enemy espera de um alvo
func can_be_hit() -> bool:
	return _t < dura

func take_hit(_damage: float, de: Node, _empurra := 0.0) -> void:
	Efeitos.toca(self, "esp_veu", {"dir": de.global_position.direction_to(global_position), "alt": 14.0, "forca": 0.5})
