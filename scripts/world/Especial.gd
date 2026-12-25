class_name Especial
# O ataque especial de cada povo (tecla E). Tudo em data/world/especiais.json; aqui só a
# conta de quem é pego e o que acontece com ele. Serve para o jogador e para NPC.

const DADOS := "res://data/world/especiais.json"
static var _d: Dictionary

static func dados() -> Dictionary:
	if _d.is_empty():
		_d = JSON.parse_string(FileAccess.get_file_as_string(DADOS))
	return _d

static func de(especie: String) -> Dictionary:
	return dados().povos.get(especie, {})

# Quem está ao alcance: conta o corpo inteiro, não só o pé
static func alvos(quem: Node2D, e: Dictionary, dir: Vector2) -> Array:
	var centro := quem.global_position - Vector2(0, Efeitos.altura(quem) * 0.5)
	var volta: bool = e.forma == "volta"
	var out := []
	for n in quem.get_tree().get_nodes_in_group("enemies") + quem.get_tree().get_nodes_in_group("npcs"):
		if n == quem or not n.get("hurtbox") or (n.is_dead if n is Enemy else not n.can_be_hit()):
			continue
		if volta and n is VillagerNpc and n.fight_target != quem:
			continue
		var cs: CollisionShape2D = n.hurtbox.get_child(0)
		var caixa := Rect2(cs.global_position - cs.shape.size / 2.0, cs.shape.size)
		if centro.distance_to(centro.clamp(caixa.position, caixa.end)) > float(e.alcance):
			continue
		if volta or caixa.has_point(centro) or absf(dir.angle_to(caixa.get_center() - centro)) <= deg_to_rad(float(e.abre)) / 2.0:
			out.append(n)
	return out

# Acerta todos eles. Devolve quantos
static func bate(quem: Node2D, e: Dictionary, dir: Vector2, ataque: float) -> int:
	var pegos := alvos(quem, e, dir)
	for n in pegos:
		if n is Enemy:
			n.take_damage(ataque * float(e.mult), quem, float(e.empurra))
		else:
			n.take_hit(ataque * float(e.mult), quem, float(e.empurra))
		if e.has("estado"):
			n.estados.poe(str(e.estado.tipo), float(e.estado.s), quem, ataque)
	return pegos.size()
