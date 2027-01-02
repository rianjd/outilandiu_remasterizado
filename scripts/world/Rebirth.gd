extends RefCounted
class_name Rebirth
# Outra vida (modo "???"): o jogador morre e renasce. Ele lembra, o mundo não o
# reconhece.
#   fica   o que ele sabe: descobertas, conhecimentos, conexões, fatos, nomes; e o
#          mundo como estava (mortos, acontecimentos, a vida de cada NPC)
#   some   o que era da pessoa que ele foi: relação, confiança, conversas,
#          promessas, reputação, e a autoria do que fez
# morre() é o começo de tudo (docs/systems/REENCARNACAO.md): reparte as coisas, dá a notícia,
# esquece, sorteia e salva, no mesmo quadro da queda. A tela (DeathScreen) só mostra; nasce() é
# a última coisa, e o mundo abre de novo a partir do GameData.

# Do estado de um NPC, o que é dele e não da relação com o jogador
const DO_NPC := ["died_at", "dead_cause", "down_day", "injured_day", "essential_hp", "newborn", "shop", "spotted_block", "vila_dita", "customer_day", "conheceu"]
# Das marcas do mundo (world_flags), as que eram com ele: avisos, recados levados, brigas na estrada, perdões
const PAUSA := 0.9          # s de silêncio entre um pensamento e outro
# "comeco_": missão e marcas do começo valem uma vida; quem nasce não herda (concluída ou não)
const COMECO := "comeco_"
const DA_PESSOA := [COMECO, "avisos", "recados", "estrada", "respeito", "pardoned_", "favores", "premios"]

# A regra do personagem, copiada do modo quando ele nasceu (save antigo: "volta")
static func definitiva() -> bool:
	return GameData.death_rule == "renasce"

static func vidas() -> Array:
	return GameData.world_flags.get("vidas", [])

static func morre(mgr: NpcManager) -> void:
	var onde: Vector2 = mgr.world.outside_position()
	var vila := mgr.village_at(onde)
	if vila == "" or mgr.living(vila).is_empty():
		vila = WorldMemory.nearest_village(onde)
	var dentro = mgr.world.interior
	var viu: Array = mgr.building_inside(str(dentro.building.get("id", ""))) if dentro else mgr.viram(onde).map(func(n): return n.def.id)
	var v := _vida(mgr, onde, vila)
	var achado := viu.is_empty()
	var partes := Heranca.reparte(mgr, vila, onde, viu)
	var dado := {"id": GameData.life, "vida": GameData.life, "nome": GameData.player_name, "village": vila, "faltou": partes.faltou, "by": "outra_vida"}
	if achado:       # ninguém viu: dão com ele horas depois
		dado["reason"] = "achado"
		viu = partes.donos.keys()
	mgr.record_event("vida_acabou", dado, mgr._village(vila).center, viu, true)
	PlayerLog.add("vida_acabou", {"id": GameData.life, "nome": GameData.player_name, "village": vila})
	for id in partes.donos:
		Heranca.anuncia(mgr, mgr.def_of(id), partes.donos[id], GameData.life, viu, achado)
	_missoes()
	renasce(mgr, v)
	if v.has("cova"):
		var tumulos: Dictionary = GameData.world_flags.get("tumulos", {})
		tumulos["%d,%d" % v.cova] = {"m": "v%d" % (vidas().size() - 1), "o": 0, "dia": -1}
		GameData.world_flags["tumulos"] = tumulos
	GameData.between_lives = {"nasce": VillageConfig.reincarnate()}
	_grava()

static func _grava() -> void:
	if GameData.current_slot >= 0:
		SaveManager.write_slot(GameData.current_slot, GameData.to_dict())

# Da primeira morte ou das outras, em roda
static func _falas(tipo: String) -> Array:
	var f: Dictionary = DialogueHeranca.textos()[tipo]
	return f.primeira if vidas().size() == 1 else f.depois

# O que a voz diz a quem acabou de morrer
static func voz() -> Array:
	var l := _falas("voz")
	return l if l[0] is String else l[(vidas().size() - 2) % l.size()]

# Ouviu até o fim: é o primeiro contato com o Fluxo, e daqui em diante o jogo abre na escolha
static func ouviu() -> void:
	if GameData.between_lives.get("ouviu", false):
		return
	GameData.between_lives["ouviu"] = true
	PlayerLog.day = int(vidas()[-1].fim)
	PlayerLog.add("voz", {"ref": "voz_escuro"})
	_grava()

# A vida nova, no corpo sorteado
static func nasce(nome: String, look: Dictionary) -> void:
	var n: Dictionary = GameData.between_lives.nasce
	GameData.new_body(nome, str(n.species), str(n.village), "", look)
	GameData.between_lives = {}
	GameData.world_flags["vida"] = {"dia": int(vidas()[-1].fim), "contas": _contas(), "chega": true}
	PlayerLog.add("nasceu", {"id": GameData.life, "village": GameData.player_village})
	SaveManager.save_game()

# Onde ele caiu, para dizer em voz alta
static func lugar(v: Dictionary) -> String:
	return str(v.lugar) if str(v.lugar) != "" else WorldMemory.place_name(str(v.vila))

# Primeira vez que o mundo abre nesta vida: ele pensa em voz alta, com pausa, e já pode andar.
# Quem fecha antes do fim ouve de novo
static func chegada(player: Player) -> void:
	var v: Dictionary = GameData.world_flags.get("vida", {})
	if not v.get("chega", false):
		return
	var tree := player.get_tree()
	while Transition._busy:
		await tree.process_frame
	await tree.create_timer(PAUSA, false).timeout
	for t in _falas("pensa"):
		if not is_instance_valid(player) or player.is_dead:
			return
		var texto := str(t).format({"nome": vidas()[-1].nome, "lugar": lugar(vidas()[-1])})
		player.think(texto)
		await tree.create_timer(SpeechBubble.read_time(texto) + PAUSA, false).timeout
	v.erase("chega")

# ─── A vida que acabou ───────────────────────────────────────────────────────

static func _contas() -> Dictionary:
	var out := {}
	for m in Heranca.dados().marcos:
		for k in m.conta:
			out[k] = PlayerLog.count(k)
	return out

# O que fica escrito dela: quem era, quanto durou, o que fez, onde caiu
static func _vida(mgr: NpcManager, onde: Vector2, vila: String) -> Dictionary:
	var comeco: Dictionary = GameData.world_flags.get("vida", {})
	var antes: Dictionary = comeco.get("contas", {})
	var agora := _contas()
	var hoje := mgr.day_number()
	var marcos := []
	var feito := ""
	for m in Heranca.dados().marcos:
		var n := 0
		for k in m.conta:
			n += int(agora[k]) - int(antes.get(k, 0))
		if n < int(m.min):
			continue
		if feito == "":
			feito = m.feito
		if marcos.size() < int(Heranca.dados().resumo):
			marcos.append(str(m.texto[int(n > 1)]).format({"n": n}))
	var out := {"dias": hoje - int(comeco.get("dia", 0)) + 1, "fim": hoje, "vila": vila, "lugar": str(WorldMemory.place_at(onde).name),
		"marcos": marcos if not marcos.is_empty() else [Heranca.dados().sem_marco], "feito": feito,
		"corpo": {"estagio": GameData.stage(), "elemento": GameData.player_element, "roupa": GameData.player_folha(), "equip": mgr.player.equip.duplicate()}}
	var c := cova(mgr, vila, onde)
	return out if c == Vector2.INF else out.merged({"cova": [roundi(c.x), roundi(c.y)]})

# Missão em andamento não fica presa a quem morreu (morte.json, missoes_fecham)
static func _missoes() -> void:
	for qid in GameData.quests.keys():
		if str(qid).begins_with(COMECO):
			GameData.quests.erase(qid)
			continue
		if QuestRules.status(str(qid)) != "active":
			continue
		if str(qid) in Heranca.dados().missoes_fecham:
			GameData.quests[qid].merge({"status": "failed", "ending": "morte", "spawns": [], "enemies": []}, true)
		else:
			GameData.quests.erase(qid)
	QuestRules.confere_passos()     # o que ficou marcado no meio de uma missão recomeçada
	GameData.quest_tracked = ""

# ─── A cova ──────────────────────────────────────────────────────────────────

# Chão livre na cidade, o mais perto de onde ele caiu: fora da rua, longe de casa, árvore, outra cova e
# de onde se nasce ali
static func cova(mgr: NpcManager, vila: String, onde: Vector2) -> Vector2:
	var r: Dictionary = Heranca.dados().cova
	var data: WorldData = mgr.world.streamer.data
	var v: Dictionary = GameData.world_manifest().villages[vila]
	var meio := Vector2(v.center[0], v.center[1])
	var raio := Vector2(v.radius[0], v.radius[1]) * float(r.beira)
	var para := (onde - meio) / raio
	var alvo := meio + para.limit_length(1.0) * raio
	var m: Dictionary = v.get("ruas", {})
	var ruas: Image = null
	if not m.is_empty():
		ruas = Image.create_from_data(int(m.w), int(m.h), false, Image.FORMAT_RGBA8,
			FileAccess.get_file_as_bytes(data.dir.path_join(m.file)).decompress(int(m.w) * int(m.h) * 4, FileAccess.COMPRESSION_DEFLATE))
	var trilha := data.grid_image("trail")
	var roca: Array = v.farm.get("rect", []) if v.get("farm") is Dictionary else []      # nem toda cidade planta
	var outras: Array = [GameData.start_position(vila)] + vidas().filter(func(x): return x.has("cova")).map(func(x): return Vector2(x.cova[0], x.cova[1]))
	var arquivos := data.open_files()
	var lidos := {}
	var pedaco := func(p: Vector2) -> Dictionary:
		var c := Vector2i((p / float(data.chunk_px())).floor())
		if not lidos.has(c):
			lidos[c] = data.read_chunk(c, arquivos)
		return lidos[c]
	var livre := func(p: Vector2) -> bool:
		for dx in [-24, -8, 8, 24]:
			for dy in [-16, 0, 14]:
				var q := p + Vector2(dx, dy)
				var ch: Dictionary = pedaco.call(q)
				if ch.is_empty():
					return false
				var t := Vector2i((q / data.tile_size).floor())
				var i: int = ch.info[posmod(t.y, data.chunk_size) * data.chunk_size + posmod(t.x, data.chunk_size)]
				if i & (WorldData.INFO_SOLID | WorldData.INFO_WATER) or not i & WorldData.INFO_BIOME or trilha.get_pixelv(t).r > 0.02:
					return false
				if ruas:
					var k := Vector2i(((q - Vector2(m.x, m.y)) / float(m.cell)).floor())
					if Rect2i(0, 0, ruas.get_width(), ruas.get_height()).has_point(k) and ruas.get_pixelv(k).r > 0.02:
						return false
		if not roca.is_empty() and Rect2(roca[0], roca[1], roca[2], roca[3]).grow(24).has_point(p) or outras.any(func(o): return o.distance_to(p) < float(r.entre)):
			return false
		for dx in [-120, 0, 120]:
			for dy in [-40, 0, 140]:
				for o in pedaco.call(p + Vector2(dx, dy)).get("objects", []):
					var f: Array = r.livre.get(str(o.kind), [])
					var d: Vector2 = o.position - p
					if not f.is_empty() and absf(d.x) < f[0] and d.y > -f[1] and d.y < f[2]:
						return false
		return true
	var passo := float(r.passo)
	for anel in range(0, int(float(r.ate) / passo)):
		var pontos := maxi(1, anel * 6)
		for i in pontos:
			var p := (alvo + Vector2.from_angle(TAU * i / pontos) * anel * passo).round()
			if livre.call(p):
				return p
	return Vector2.INF

# As cruzes das vidas passadas: poucas, e sempre no mundo (World._setup)
static func poe_covas(mundo: Node) -> void:
	var r: Dictionary = Heranca.dados().cova
	for v in vidas():
		if not v.has("cova"):
			continue
		var cruz := PackSprite.new()
		cruz.sheet_id = r.folha
		cruz.variant = r.peca
		cruz.position = Vector2(v.cova[0], v.cova[1])
		mundo.work_spots.add_child(cruz)
		var t := Tumulo.new()
		t.mgr = mundo.npc_manager
		t.cruz = true
		cruz.add_child(t)
		var corpo := StaticBody2D.new()
		for q in PackSprite.pegada("%s:%s" % [r.folha, r.peca]).r:
			var area := Rect2(q[0], q[1], q[2], q[3])
			corpo.shape_owner_add_shape(corpo.create_shape_owner(corpo), ChunkStreamer.rect_shape(area.size))
			corpo.shape_owner_set_transform(corpo.get_shape_owners()[-1], Transform2D(0.0, area.get_center()))
			for c in mundo.nav.cells_of(Rect2(cruz.position + area.position, area.size)):
				mundo.nav.set_obstacle(c, true)
		cruz.add_child(corpo)

# ─── O esquecimento ──────────────────────────────────────────────────────────

static func renasce(mgr: NpcManager, mais := {}) -> void:
	# quem ele foi, para quem o conheceu poder descrever (espécie, corpo, cabelo, pele)
	GameData.world_flags["vidas"] = vidas() + [{"vida": GameData.life, "nome": GameData.player_name,
		"especie": GameData.player_species, "look": GameData.player_look.duplicate()}.merged(mais)]
	for id in GameData.npc_states.keys() + mgr.states.keys():
		var s := mgr.state(str(id))
		_esquece(s)
		mgr.commit(s)
	GameData.life += 1
	GameData.village_rep = {}
	GameData.village_grave = {}
	GameData.rep_day = -1
	for k in GameData.world_flags.keys():
		if DA_PESSOA.any(func(c): return str(k).begins_with(c)):
			GameData.world_flags.erase(k)
	# o feito continua na boca do povo, mas foi outra pessoa que fez
	for ev in GameData.world_log:
		if WorldMemory.about_player(ev):
			ev.data["by"] = "outra_vida"
			ev.data.erase("suspect")
	WorldMemory.forget_views()
	mgr.crimes.clear()

static func _esquece(s: NpcState) -> void:
	# a pessoa guarda quem ele foi; só não sabe que é a mesma
	if s.talk_days > 0:
		s.flags["conheceu"] = s.flags.get("conheceu", {}).merged({str(GameData.life): {"rel": s.relation_to_player, "dias": s.talk_days}})
	s.relation_to_player = 0
	s.trust = 0
	s.talk_days = 0
	s.asked = {}
	s.memory.clear()
	for k in s.flags.keys():
		if not k in DO_NPC:
			s.flags.erase(k)
