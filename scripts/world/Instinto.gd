class_name Instinto
# O que um bicho faz ao sentir uma pessoa ou outro bicho: "ataca", "foge", "avisa" (para e encara)
# ou "ignora". É a única conta disso no jogo. Com gente valem os `temperamentos` de
# data/world/criaturas.json; com bicho, o `teme` de cada um e a presa que o bando escolheu.
# O que ele guarda contra alguém está em Enemy.raiva, e contra quem o encurralou em Enemy.acuado.

static func temperamento(bicho: Enemy) -> Dictionary:
	var todos: Dictionary = EnemyConfig.dados().temperamentos
	var t: Dictionary = todos[bicho.cfg.get("temperamento", "hostil")]
	return todos[t.so] if t.has("so") and bicho.bando and bicho.bando.vivos().size() < 2 else t

static func reacao(bicho: Enemy, outro: Node2D) -> String:
	var t := temperamento(bicho)
	var d := bicho.global_position.distance_to(outro.global_position)
	if Time.get_ticks_msec() < int(bicho.acuado.get(outro.get_instance_id(), 0)) and d < 90.0:
		return str(t.encurralado)
	if outro is Enemy:
		if bicho.bando and bicho.bando.presa == outro and bicho.bando.estado == Bando.PERSEGUE:
			return "ataca"
		return "foge" if d < medo(bicho, outro) else "ignora"
	if t.has("ferido") and bicho.health < bicho.max_health * float(t.ferido[0]) and d < bicho.detection_range:
		return str(t.ferido[1])
	if com_raiva(bicho, outro):
		return str(t.get("apanhou", t.longe))
	for p in t.get("perto", []):
		if d < float(p[0]):
			return str(p[1])
	return str(t.longe)

# A que distância este animal foge daquele bicho (0 = não teme): menos de quem chega de mansinho ou
# se está de cabeça baixa, mais se é o vigia
static func medo(bicho: Enemy, outro: Enemy) -> float:
	if bicho.bando == null or bicho.bando == outro.bando:
		return 0.0
	var m: Dictionary = EnemyConfig.dados().medo
	var px = bicho.cfg.get("teme", {}).get(outro.enemy_type, 0.0 if outro.cfg.get("animal", false) else float(m.fluxo))
	if px is Array:                      # só com o bando pequeno
		px = float(px[0]) if bicho.bando.vivos().size() <= int(px[1]) else 0.0
	if outro.bando and outro.bando.estado == Bando.ESPREITA:
		px *= float(m.espreita)
	return float(px) * float(m.vigia if bicho == bicho.bando.vigia and bicho._faz == "vigia" else (m.pastando if bicho._faz == "come" else 1.0))

static func com_raiva(bicho: Enemy, pessoa: Node2D) -> bool:
	return Time.get_ticks_msec() < int(bicho.raiva.get(pessoa.get_instance_id(), 0))

# Apanhou dele, ou está brigando com ele: não esquece por um tempo
static func irrita(bicho: Enemy, pessoa: Node) -> void:
	if is_instance_valid(pessoa):
		bicho.raiva[pessoa.get_instance_id()] = Time.get_ticks_msec() + int(float(temperamento(bicho).get("raiva", 0.0)) * 1000.0)

# Quem está mais perto e provoca esta reação, gente ou bicho (null = ninguém)
static func quem(bicho: Enemy, qual: String) -> Node2D:
	var perto: Node2D = null
	var menor := bicho.detection_range
	var todos: Array = [bicho.player] + bicho.get_tree().get_nodes_in_group("npcs")
	if bicho.bando and qual != "avisa":
		todos += bicho.get_tree().get_nodes_in_group("enemies")
	for p: Node2D in todos:
		var d := bicho.global_position.distance_to(p.global_position)
		if d < menor and p != bicho and not p.get("is_dead") and not (p is VillagerNpc and not p.can_be_hit()) and reacao(bicho, p) == qual:
			menor = d
			perto = p
	return perto
