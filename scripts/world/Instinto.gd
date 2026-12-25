class_name Instinto
# O que um bicho faz ao sentir uma pessoa: "ataca", "foge", "avisa" (para e encara) ou "ignora".
# É a única conta disso no jogo: serve ao jogador e a NPC. Os números estão em `temperamentos`
# de data/world/criaturas.json; o que ele guarda contra alguém, em Enemy.raiva.

static func temperamento(tipo: String) -> Dictionary:
	return EnemyConfig.dados().temperamentos[EnemyConfig.for_type(tipo).get("temperamento", "hostil")]

static func reacao(bicho: Enemy, pessoa: Node2D) -> String:
	var t := temperamento(bicho.enemy_type)
	var d := bicho.global_position.distance_to(pessoa.global_position)
	if t.has("ferido") and bicho.health < bicho.max_health * float(t.ferido[0]) and d < bicho.detection_range:
		return str(t.ferido[1])
	if com_raiva(bicho, pessoa):
		return str(t.get("apanhou", t.longe))
	for p in t.get("perto", []):
		if d < float(p[0]):
			return str(p[1])
	return str(t.longe)

static func com_raiva(bicho: Enemy, pessoa: Node2D) -> bool:
	return Time.get_ticks_msec() < int(bicho.raiva.get(pessoa.get_instance_id(), 0))

# Apanhou dele, ou está brigando com ele: não esquece por um tempo
static func irrita(bicho: Enemy, pessoa: Node) -> void:
	if is_instance_valid(pessoa):
		bicho.raiva[pessoa.get_instance_id()] = Time.get_ticks_msec() + int(float(temperamento(bicho.enemy_type).get("raiva", 0.0)) * 1000.0)

# A pessoa mais perto que provoca esta reação (null = ninguém)
static func quem(bicho: Enemy, qual: String) -> Node2D:
	var perto: Node2D = null
	var menor := bicho.detection_range
	for p: Node2D in [bicho.player] + bicho.get_tree().get_nodes_in_group("npcs"):
		var d := bicho.global_position.distance_to(p.global_position)
		if d < menor and not p.get("is_dead") and not (p is VillagerNpc and not p.can_be_hit()) and reacao(bicho, p) == qual:
			menor = d
			perto = p
	return perto
