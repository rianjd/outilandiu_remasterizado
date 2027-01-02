extends RefCounted
class_name Paradeiro
# "Onde esta pessoa está agora?" (docs/systems/CONTINUIDADE.md). O nó some do mundo
# (longe, entrou numa casa, saiu de uma sala) e aqui fica onde ela foi vista por
# último; na volta a resposta é: dali, andando pelo caminho na velocidade dela pelo
# tempo que passou. Nunca salta. Sem registro, parte do lugar do bloco anterior.
# Acontecimentos (morto, preso, viajando...) vêm da agenda e de quem pergunta.

const DADOS := "res://data/world/paradeiro.json"
const PARADO := 6.0      # mais perto que isto do destino: já está nele
static var _dados := {}

var mgr: NpcManager
var vistos := {}          # id -> {t, bloco, pos, alvo, anda, dentro, porta}
var _antes := {}          # "id|bloco" -> [lugar do bloco anterior, construção, começo dele]

static func dados() -> Dictionary:
	if _dados.is_empty():
		_dados = JSON.parse_string(FileAccess.get_file_as_string(DADOS))
	return _dados

func _init(m: NpcManager) -> void:
	mgr = m
	for id in GameData.world_flags.get("paradeiro", {}):
		var r: Dictionary = GameData.world_flags.paradeiro[id].duplicate()
		r.pos = Vector2(r.pos[0], r.pos[1])
		r.alvo = Vector2(r.alvo[0], r.alvo[1]) if r.alvo is Array else Vector2.INF
		vistos[id] = r

# Vai para o save: só os vistos há menos tempo
func grava() -> void:
	var ids := vistos.keys()
	ids.sort_custom(func(a, b): return float(vistos[a].t) > float(vistos[b].t))
	var out := {}
	for id in ids.slice(0, int(dados().no_save)):
		var r: Dictionary = vistos[id].duplicate()
		r.pos = [r.pos.x, r.pos.y]
		r.alvo = [r.alvo.x, r.alvo.y] if r.alvo != Vector2.INF else null
		out[id] = r
	GameData.world_flags["paradeiro"] = out

# Guarda onde o corpo estava na hora `t` (hora de jogo desde o começo)
func anota(n: VillagerNpc, t: float) -> void:
	var id: String = n.def.id
	if not n.state.alive or mgr.def_of(id) == null:      # morto ou fora do mundo: não se lembra lugar
		vistos.erase(id)
		return
	if vistos.has(id) and float(vistos[id].t) > t:       # já há notícia mais nova
		return
	var r := {"t": t, "bloco": n._block_id, "pos": n.position, "alvo": Vector2.INF, "anda": false, "dentro": "", "porta": ""}
	if n.room:           # numa sala: lá fora é a porta da construção
		var bid := str(n.room.building.get("id", ""))
		r.pos = mgr.door_of(bid)
		if r.pos == Vector2.INF:
			return
		if n._room_leaving:
			r.porta = bid
			r.anda = true
			r.bloco = VillagerNpc.block_key(mgr.block_for(n.def, mgr.hour()))
		else:
			r.dentro = bid
	elif n.inside:
		var door := mgr.door_of(n._in_building)
		if door != Vector2.INF:
			r.dentro = n._in_building
			r.pos = door
	elif not n._path.is_empty():
		r.anda = true
		r.alvo = n.mover.goal
	vistos[id] = r

# {} = fora do mundo. Senão {pos, chegou, dest, bid (destino é dentro), de (de onde
# veio), porta (saiu desta construção)}. `caminho` falso: estimativa em linha reta.
func onde(d: NpcDef, caminho := true, blocks := {}) -> Dictionary:
	var h := mgr.hour()
	var agora := mgr.abs_hour()
	var b := mgr.block_for(d, h, blocks)
	if b.is_empty() or bool(b.get("away", false)):
		return {}
	var key := VillagerNpc.block_key(b)
	var bid := NpcRoutine.building_for(d, b) if NpcRoutine.inside_for(d, b) else ""
	var dest: Vector2 = mgr.door_of(bid) if bid != "" else (mgr.lugar_do_bloco(d, b) if caminho else mgr._block_point(d, b))
	if dest == Vector2.INF:
		return {}
	var comeco := agora - fposmod(h - float(b.from), 24.0) if b.has("from") else -INF
	var r: Dictionary = vistos.get(d.id, {})
	if not r.is_empty() and float(r.t) > agora + 0.001:
		r = {}
	# "ja_la": quem não foi visto neste bloco já está no lugar dele, sem caminhada
	if bool(b.get("ja_la", false)) and r.get("bloco", "") != key:
		return {"pos": dest, "chegou": true, "dest": dest, "bid": bid, "de": dest, "porta": ""}
	var antes := []
	if not r.is_empty() and r.bloco != key and float(r.t) < comeco:
		antes = _bloco_antes(d, b, comeco)
		if float(r.t) < float(antes[2]):      # passou mais de um bloco: vale o anterior
			r = {}
	var de := dest
	var sai := agora
	var porta := ""
	if not r.is_empty():
		de = r.pos
		sai = float(r.t)
		porta = r.porta if r.porta != "" else r.dentro
		if r.dentro != "" and r.dentro == bid:
			return {"pos": dest, "chegou": true, "dest": dest, "bid": bid, "de": dest, "porta": ""}
		if r.bloco == key:
			if not r.anda and porta == "":     # mesmo lugar, mesma atividade
				return {"pos": r.pos, "chegou": true, "dest": r.pos, "bid": bid, "de": r.pos, "porta": "", "lembrado": true}
			if r.alvo != Vector2.INF and bid == "":
				dest = r.alvo
		elif sai < comeco:          # visto no bloco anterior: termina o que ia fazer até a saída
			if r.anda and r.alvo != Vector2.INF:
				de = _anda(d, r.pos, r.alvo, comeco - sai, caminho).pos
				porta = ""
			sai = comeco
	elif comeco > -INF:
		if antes.is_empty():
			antes = _bloco_antes(d, b, comeco)
		if antes[0] != Vector2.INF:
			de = antes[0]
			porta = antes[1]
			sai = comeco
	var out := _anda(d, de, dest, agora - sai, caminho)
	out.merge({"dest": dest, "bid": bid, "de": de, "porta": porta})
	return out

func _bloco_antes(d: NpcDef, b: Dictionary, comeco: float) -> Array:
	var chave := "%s|%s" % [d.id, VillagerNpc.block_key(b)]
	if not _antes.has(chave):
		var from := float(b.from)
		var a := mgr.block_for(d, fposmod(from - 0.01, 24.0))
		var at: Vector2 = mgr._block_point(d, a)
		var bid := NpcRoutine.building_for(d, a) if at != Vector2.INF and NpcRoutine.inside_for(d, a) else ""
		var dura := fposmod(from - float(a.get("from", from)), 24.0)
		_antes[chave] = [at, bid, dura]
	var v: Array = _antes[chave]
	return [v[0], v[1], comeco - float(v[2])]

func _anda(d: NpcDef, de: Vector2, para: Vector2, horas: float, caminho: bool) -> Dictionary:
	var px := horas * mgr.secs_per_hour() * VillagerNpc.SPEED
	var reta := de.distance_to(para)
	if reta < PARADO or px >= reta * float(dados().volta) or not caminho and px >= reta:
		return {"pos": para, "chegou": true}
	if not caminho:
		return {"pos": de.lerp(para, px / reta), "chegou": false}
	var at := de
	for q in mgr.rota(d, de, para):
		var seg := at.distance_to(q)
		if seg > px:
			return {"pos": at.move_toward(q, px), "chegou": false}
		px -= seg
		at = q
	return {"pos": para, "chegou": true}
