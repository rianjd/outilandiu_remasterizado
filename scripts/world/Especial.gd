class_name Especial
# O ataque especial de cada povo (tecla E). Tudo em data/world/especiais.json; aqui só a
# conta de quem é pego e o que acontece com ele. Serve para o jogador e para NPC.

const DADOS := "res://data/world/especiais.json"
const ICONE := "res://images/items/icons/especial_%s.png"   # por povo, 20x20
static var _d: Dictionary

static func dados() -> Dictionary:
	if _d.is_empty():
		_d = JSON.parse_string(FileAccess.get_file_as_string(DADOS))
	return _d

static func de(especie: String) -> Dictionary:
	return dados().povos.get(especie, {})

# Todos que um golpe de `quem` pode pegar. Morador só acerta criatura e o jogador com quem briga
static func vivos(quem: Node2D) -> Array:
	if quem is VillagerNpc:
		var l := quem.get_tree().get_nodes_in_group("enemies").filter(func(n): return not n.is_dead)
		var j = quem.fight_target
		return l + [j] if j is Player and quem._target_alive(j) else l
	return (quem.get_tree().get_nodes_in_group("enemies") + quem.get_tree().get_nodes_in_group("npcs")).filter(func(n):
		return n != quem and n.get("hurtbox") and (not n.is_dead if n is Enemy else n.can_be_hit()))

static func caixa(n: Node2D) -> Rect2:
	if n is Player:
		return Rect2(n.global_position - Vector2(8, n.body_height), Vector2(16, n.body_height))
	var cs: CollisionShape2D = n.hurtbox.get_child(0)
	return Rect2(cs.global_position - cs.shape.size / 2.0, cs.shape.size)

# Quem está ao alcance: conta o corpo inteiro, não só o pé
static func alvos(quem: Node2D, e: Dictionary, dir: Vector2, alcance := 0.0) -> Array:
	var centro := quem.global_position - Vector2(0, Efeitos.altura(quem) * 0.5)
	var volta: bool = e.forma == "volta"
	return vivos(quem).filter(func(n):
		if volta and n is VillagerNpc and n.fight_target != quem:
			return false
		var c := caixa(n)
		if centro.distance_to(centro.clamp(c.position, c.end)) > maxf(alcance, float(e.alcance)):
			return false
		if volta or c.has_point(centro):
			return true
		# no leque estreito conta o corpo dele, não só o meio
		var folga := atan2(minf(c.size.x, c.size.y) * 0.5, centro.distance_to(c.get_center()))
		return absf(dir.angle_to(c.get_center() - centro)) <= deg_to_rad(float(e.abre)) / 2.0 + folga)

# Acerta todos eles. Devolve quantos
static func bate(quem: Node2D, e: Dictionary, dir: Vector2, ataque: float) -> int:
	var pegos := alvos(quem, e, dir)
	for n in pegos:
		acerta(quem, n, e, ataque)
	return pegos.size()

static func acerta(quem: Node2D, n: Node2D, e: Dictionary, ataque: float) -> void:
	var dano := ataque * mult(quem, e)
	if n is Enemy:
		n.take_damage(dano, quem, float(e.empurra))
	elif n is Player:
		if n.is_dodging or n.is_dead:        # o dash atravessa o golpe
			return
		n.take_damage(dano, quem, float(e.empurra))
		PlayerLog.add("especial_sofrido", {"npc": quem.def.id, "povo": quem.especie})
	else:
		n.take_hit(dano, quem, float(e.empurra))
	var estados = n.get("estados")
	if e.has("estado") and estados:
		estados.poe(str(e.estado.tipo), float(e.estado.s), quem, ataque)

# Parte do ataque; em quem luta melhor ferido, cresce conforme a vida cai
static func mult(quem: Node2D, e: Dictionary) -> float:
	var falta := 0.0
	if e.has("ferido") and quem is Player:
		falta = 1.0 - quem.health / maxf(quem.max_health, 1.0)
	elif e.has("ferido") and quem is VillagerNpc:
		falta = 1.0 - quem.state.health
	return float(e.mult) * (1.0 + float(e.get("ferido", 0.0)) * falta)

# Quanto dano o golpe tira ao todo de um alvo, em partes do ataque (para comparar os povos)
static func dano_total(e: Dictionary) -> float:
	var d := float(e.mult) * (2.0 if e.get("tiro", {}).get("volta", false) else 1.0)
	if e.has("estado"):
		var i: Dictionary = dados().estados[e.estado.tipo]
		if i.has("tique"):
			d += float(i.dano) * floorf(float(e.estado.s) / float(i.tique))
	return d

static func noite() -> bool:
	return PlayerLog.hour < 6.0 or PlayerLog.hour >= 19.0
