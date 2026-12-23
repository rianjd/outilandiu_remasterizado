extends RefCounted
# Memória dos NPCs: um teste por regra, cada um num mundo sem passado (o estado
# do jogo é trocado por um vazio e devolvido no fim). Chamado pelo smoke.
#   godot ... res://tests/Smoke.tscn

const CAMPOS := ["npc_states", "known_people", "world_flags", "world_log", "world_log_seq", "player_log", "player_counts",
	"player_tags", "village_sim", "village_rep", "village_grave", "knows", "world_actors", "quests", "quest_hints", "clock_offset", "discoveries", "life"]

var ck: Callable
var mgr: NpcManager

func _init(check: Callable, m: NpcManager) -> void:
	ck = check
	mgr = m

func regras() -> Array:
	return [boca_certa, boato, lembranca, promessa, esquecer, mortos]

func roda() -> void:
	for f in regras():
		var keep := {}
		for k in CAMPOS:
			keep[k] = GameData.get(k)
			if keep[k] is Dictionary or keep[k] is Array:
				GameData.set(k, {} if keep[k] is Dictionary else [])
		GameData.discoveries = Discovery.VAZIO.duplicate(true)
		var rep_day := GameData.rep_day
		var states := mgr.states
		var nodes := mgr.npcs
		WorldMemory.reset()
		mgr.states = {}
		mgr.npcs = {}
		f.call()
		for n in mgr.npcs.values():
			if is_instance_valid(n):
				n.free()
		mgr.states = states
		mgr.npcs = nodes
		mgr.crimes.clear()
		mgr._hostile_until = 0
		for k in keep:
			GameData.set(k, keep[k])
		GameData.rep_day = rep_day
		mgr.link_people()
		var dn = mgr.world.day_night
		dn.hour = fposmod(dn._clock_hours() + GameData.clock_offset, 24.0)

func dia(d: int, h := 10.0) -> void:
	GameData.clock_offset += (d - mgr.day_number()) * 24.0
	mgr.world.day_night.set_hour(h)

func gente(n: int, vid := "brasa") -> Array:
	var ds: Array = mgr.living(vid).filter(func(d): return d.role not in ["guard", "leader"]).slice(0, n)
	return ds.map(func(d): return mgr.force_spawn(d, mgr.villages[vid].center))

func centro(vid := "brasa") -> Vector2:
	return mgr.villages[vid].center

# 1. cada fato na boca certa: feito do jogador, do guarda, da vila; luto com o nome do morto
func boca_certa() -> void:
	var n: VillagerNpc = gente(1)[0]
	dia(10)
	var kill := WorldMemory.record("kill", {"enemy": "ogre"}, centro(), 10, 9.0, [n.def.id])
	WorldMemory.record("world_event", {"event": "fire", "tag": "fire", "actor": ""}, centro(), 11, 9.0, [n.def.id])
	dia(12)
	var said := mgr.memory_remark(n)
	ck.call("boca certa: acontecimento da vila não vira feito do jogador", said != "" and not said.contains(" .") and not said.contains("  ")
		and mgr._remarked(n).has(str(kill.n)), said)
	mgr.commit(n.state)
	n.state = NpcState.from_dict(JSON.parse_string(JSON.stringify(GameData.npc_states[n.def.id])))
	ck.call("boca certa: não repete depois de carregar", mgr.memory_remark(n) == "")
	GameData.world_log.clear()
	for i in 3:
		WorldMemory.record("kill", {"enemy": "ogre", "by": "guard"}, centro(), 12, 9.0, [n.def.id])
	dia(14)
	ck.call("boca certa: ogro morto pelo guarda não é elogio ao jogador", mgr.deed_line(n) == "" and mgr.memory_remark(n) == "")
	var dead: NpcDef = gente(2)[1].def
	mgr.kill_by_world(dead.id, "monster")
	WorldMemory.record("world_event", {"event": "npc_died", "tag": "npc_died", "actor": dead.id, "dead": true}, centro(), 14, 9.0, [n.def.id])
	dia(15)
	var bad := []
	for i in 40:
		var t: String = mgr.event_line(n, mgr.context(n))
		if not t.contains(dead.display_name):
			bad.append(t)
	ck.call("boca certa: luto diz o nome de quem morreu", bad.is_empty(), bad.slice(0, 3))
	bad = []
	for i in 200:
		if mgr.fill(n, "{about_name}") == dead.display_name:
			bad.append(i)
	ck.call("boca certa: ninguém cita morto como vivo", bad.is_empty(), bad.size())

# quantos da vila (sem contar vidente nem morto) sabem do fato `horas` depois
func sabem(ev: Dictionary, horas: float, vid := "brasa") -> float:
	var ds := mgr.living(vid).filter(func(d): return not WorldMemory.is_seer(d))
	return float(ds.filter(func(d): return WorldMemory.knows(d, ev, WorldMemory.hour_of(ev) + horas)).size()) / ds.size()

func mata(n: VillagerNpc) -> void:
	n.state.health = 0.0
	n.state.alive = false
	mgr.on_npc_down(n, true)

func fato(tipo: String) -> Dictionary:
	for e in GameData.world_log:
		if e.type == tipo:
			return e
	return {}

# 2. o boato sai de quem viu e anda por casa, laço, trabalho, praça e vila ligada
func boato() -> void:
	dia(10)
	var v: VillagerNpc = gente(1)[0]
	mata(v)
	var truth := fato("npc_dead")
	var body := fato("crime_unseen")
	ck.call("boato: morte sem testemunha, ninguém sabe quem foi", sabem(truth, 24) == 0.0 and sabem(truth, 24 * 30) == 0.0, sabem(truth, 24 * 30))
	ck.call("boato: o corpo é achado horas depois e a vila fica sabendo aos poucos",
		sabem(body, 2) == 0.0 and sabem(body, 24) < 0.9 and sabem(body, 96) > 0.9, [2, 12, 24, 48, 96].map(func(h): return snappedf(sabem(body, h), 0.01)))
	ck.call("boato: sem culpado não há castigo", NpcManager.rep_of("brasa") == 0 and mgr.crimes.is_empty() and not body.data.has("suspect"), body.data)
	var morto := v.def.display_name
	mgr.npcs.erase(v.def.id)
	v.free()
	dia(15)
	var o: VillagerNpc = gente(1)[0]
	var ditas := {}
	for i in 20:
		ditas[mgr.event_line(o, mgr.context(o))] = true
	ck.call("boato: quem soube do corpo diz quem morreu, sem falar de ladrão",
		ditas.keys().all(func(t): return t.contains(morto)), ditas.keys().slice(0, 3))
	mgr.npcs.erase(o.def.id)
	o.free()
	dia(10)
	# visto por perto: a notícia leva a desconfiança, e só ela
	GameData.world_log.clear()
	var two := gente(3)
	two[0].state.flags["talked_at"] = mgr.abs_hour() - 1.0
	two[0].global_position += Vector2(3000, 0)
	two[2].global_position += Vector2(3000, 0)
	mata(two[1])
	body = fato("crime_unseen")
	ck.call("boato: quem falou com o jogador há pouco faz a vila desconfiar, sem punir", body.data.get("suspect", "") == "player"
		and sabem(fato("npc_dead"), 200) == 0.0 and NpcManager.rep_of("brasa") == 0 and mgr.crimes.is_empty(), body.data)
	# testemunha calada antes de contar; e viva, contando
	GameData.world_log.clear()
	var w: NpcDef = two[0].def
	var ev := WorldMemory.record("theft", {"npc": "x"}, centro(), 10, 10.0, [w.id])
	ck.call("boato: testemunha viva conta para a vila", sabem(ev, 96) > 0.9, sabem(ev, 96))
	WorldMemory.person_died(w.id, WorldMemory.hour_of(ev) + 1.0)
	ck.call("boato: testemunha calada a tempo não conta", sabem(ev, 24 * 20) <= 1.0 / mgr.living("brasa").size() + 0.001, sabem(ev, 24 * 20))
	WorldMemory.reset()
	# fora do limite da vila: quem viu leva a notícia para casa
	var out := centro()
	while WorldMemory.place_at(out).id == "brasa":
		out.x += 16.0
	ev = WorldMemory.record("saved_npc", {"npc": w.id}, out + Vector2(64, 0), 10, 10.0, [w.id])
	ck.call("boato: o que houve fora da vila chega com quem viu", sabem(ev, 96) > 0.9, [WorldMemory.place_at(out).id, sabem(ev, 96)])
	# laço: o irmão em vila sem ligação sabe; a vila dele, que não é avisada, não
	var de_verdade := {}      # os parentes de verdade atrapalham a conta: aqui só vale o irmão inventado
	for vid in mgr.villages:
		for d in mgr.villages[vid].npcs:
			de_verdade[d] = d.bonds
			d.bonds = {}
	mgr.link_people()
	var brother: NpcDef = null
	for vid in mgr.villages:
		if vid != "brasa" and not WorldMemory.allied("brasa", vid):
			brother = mgr.villages[vid].npcs.filter(func(d): return not WorldMemory.is_seer(d))[0]
			break
	ck.call("boato: vila sem ligação não sabe", sabem(ev, 24 * 30, brother.village) == 0.0, brother.village)
	w.bonds = {brother.id: {"kind": "irmão"}}
	mgr.link_people()
	ck.call("boato: laço leva a notícia a outra vila, nos dois sentidos", WorldMemory.knows(brother, ev, WorldMemory.hour_of(ev) + 100)
		and WorldMemory._people[brother.id].l.has(w.id))
	# morto não conta nada: quem soube da morte avisa os de laço com ele
	var other: NpcDef = mgr.living("brasa").filter(func(d): return d != w and not WorldMemory.is_seer(d) and mgr.buildings[d.building].residents.size() > 1)[0]
	ev = WorldMemory.record("npc_dead", {"npc": w.id, "by": "monster"}, centro(), 10, 10.0, [other.id])
	WorldMemory.person_died(w.id, WorldMemory.hour_of(ev))
	ck.call("boato: a notícia da morte chega ao irmão em outra vila", not WorldMemory.knows(brother, ev, WorldMemory.hour_of(ev) + 24)
		and WorldMemory.knows(brother, ev, WorldMemory.hour_of(ev) + 100), float(WorldMemory.heard(ev).get(brother.id, INF)) - WorldMemory.hour_of(ev))
	for d in de_verdade:
		d.bonds = de_verdade[d]
	mgr.link_people()
	# quem mora com a testemunha sabe antes da vila
	var home: Array = mgr.living("brasa").filter(func(d): return d != w and d != other and d.building == other.building)
	if not home.is_empty():
		ck.call("boato: quem mora junto sabe primeiro", WorldMemory.knows(home[0], ev, WorldMemory.hour_of(ev) + 4) and sabem(ev, 4) < 0.5, sabem(ev, 4))
	# dentro de casa não se vê a rua
	var ins: VillagerNpc = gente(4)[3]
	ins.inside = true
	var k := mgr.record_event("kill", {"enemy": "ogre"}, ins.global_position)
	ck.call("boato: quem está dentro de construção não vê a rua", not ins.def.id in k.w, k.w)
	ins.inside = false

# 3. o NPC lembra do que viveu com o jogador e comenta o que soube dos outros
func lembranca() -> void:
	dia(10)
	var l := gente(3)
	var n: VillagerNpc = l[0]
	n.state.flags["request"] = {"item": 1, "qty": 1, "historia": "cerca"}
	mgr.player.collect_item(1)
	mgr.complete_request(n)
	for i in 30:
		mgr.on_talked(n)
		n.state.remember({"type": "answer", "day": 10 + i, "text": "Sim."})
	ck.call("lembrança: a ajuda fica guardada, conversa à toa não apaga", n.state.memory.any(func(m): return m.type == "helped"), n.state.memory.size())
	ck.call("lembrança: não retoma no mesmo dia", mgr.personal_remark(n) == "")
	dia(12)
	var a: String = mgr.flow.abre(n).text
	var b: String = mgr.flow.abre(n).text
	ck.call("lembrança: quem foi ajudado retoma o assunto noutro dia, uma vez", a != "" and a != b and not a.contains("{"), [a, b])
	# roubado: hostil, e diz por quê
	mgr.try_steal(l[1], 0.99)
	dia(13)
	a = mgr.flow.abre(l[1]).text
	ck.call("lembrança: quem foi roubado diz por que está bravo", mgr.context(l[1]).relation == "rival" and a != "" and not a.contains("{"), a)
	GameData.village_rep.clear()
	# cada tipo de feito com outra pessoa vira assunto de quem soube
	var mute := []
	var hole := []
	for t in ["npc_dead", "theft", "helped", "saved_npc", "boss_kill", "fed_village", "deal", "quest_done", "crime_unseen", "crime_reported", "escort_fled", "judged"]:
		GameData.world_log.clear()
		l[2].state.flags.erase("remarked")
		var data := {"npc": l[1].def.id, "enemy": "ogre", "village": "brasa"}
		if t == "crime_unseen":
			data.merge({"reason": "kill_npc", "by": "unknown", "suspect": "player"})
		WorldMemory.record(t, data, centro(), 13, 11.0, [l[0].def.id])
		dia(18)
		var said := mgr.memory_remark(l[2])
		if said == "":
			mute.append(t)
		if said.contains("{") or said.contains("  ") or said.contains(" ."):
			hole.append(said)
		dia(13)
	ck.call("lembrança: todo feito que a vila soube tem fala", mute.is_empty(), mute)
	ck.call("lembrança: nenhuma fala com buraco", hole.is_empty(), hole)
	# desconfiança só de quem não sabe a verdade
	GameData.world_log.clear()
	WorldMemory.record("npc_dead", {"npc": l[1].def.id, "by": "player"}, centro(), 13, 9.0, [l[2].def.id])
	WorldMemory.record("crime_unseen", {"npc": l[1].def.id, "reason": "kill_npc", "by": "unknown", "suspect": "player"}, centro(), 13, 9.0, [l[2].def.id])
	dia(14)
	ck.call("lembrança: quem viu a morte não fala em suspeita", mgr._deeds(l[2]).map(func(e): return e.type) == ["npc_dead"], mgr._deeds(l[2]).size())

# 4. prometer vale: quem só demora é cobrado, quem some perde a confiança
func promessa() -> void:
	dia(10)
	var l := gente(4)
	for n in l:
		n.state.trust = 30
	mgr.apply_effects(l[0], {"promete": "cerca"})
	mgr.apply_effects(l[0], {"cancel_request": true})
	ck.call("promessa: recusar na hora não custa nada", l[0].state.trust == 30 and l[0].state.memory.is_empty(), l[0].state.trust)
	mgr.apply_effects(l[0], {"promete": "cerca"})
	mgr.apply_effects(l[1], {"promete": "cerca"})
	dia(13)
	mgr.new_day(13)
	mgr.apply_effects(l[0], {"cancel_request": true})
	ck.call("promessa: desistir avisando custa pouco e não vira boato", l[0].state.trust in range(20, 30) and GameData.world_log.is_empty(), l[0].state.trust)
	dia(17)
	mgr.new_day(17)
	ck.call("promessa: atrasou, ele só cobra", l[1].state.trust == 30 and l[1].state.flags.has("request") and mgr.flow.abre(l[1]).text != "", l[1].state.memory)
	dia(21)
	mgr.new_day(21)
	var ev := fato("promise_broken")
	ck.call("promessa: sumiu, a confiança cai e a vila comenta dias depois", not l[1].state.flags.has("request") and l[1].state.trust < 25
		and NpcManager.rep_of("brasa") < 0 and not ev.is_empty() and sabem(ev, 6) == 0.0 and sabem(ev, 96) > 0.9, [l[1].state.trust, NpcManager.rep_of("brasa")])
	dia(26)
	ck.call("promessa: quem esperou e quem só soube falam disso", mgr.personal_remark(l[1]) != "" and mgr.memory_remark(l[2]).contains(l[1].def.display_name))
	# missão largada
	GameData.world_log.clear()
	var rep := NpcManager.rep_of("brasa")
	QuestDB._quests["_t_prom"] = {"id": "_t_prom", "title": "x", "start_node": "a", "actors": {}, "nodes": {"a": {"objectives": [{"id": "z", "type": "pick", "item": "WOOD", "qty": 99}]}}}
	mgr.quests.start("_t_prom", l[3])
	mgr.quests.abandon("_t_prom")
	ck.call("promessa: abandonar missão custa com quem pediu", l[3].state.trust < 30 and not fato("promise_broken").is_empty()
		and NpcManager.rep_of("brasa") < rep, [mgr.quests.status("_t_prom"), l[3].state.trust])
	QuestDB._quests.erase("_t_prom")
	# save antigo: pedido sem data
	l[2].state.flags["request"] = {"item": 1, "qty": 1}
	mgr.commit(l[2].state)
	mgr.check_promises(26)
	ck.call("promessa: pedido de save antigo começa o prazo agora", int(l[2].state.flags.request.day) == 26)

# 5. esquecer por peso: o leve some, o grave fica, o assunto muda, a má fama passa
func esquecer() -> void:
	dia(10)
	var n: VillagerNpc = gente(1)[0]
	var w := [n.def.id]
	WorldMemory.record("saved_npc", {"npc": "x"}, centro(), 10, 9.0, w)
	WorldMemory.record("npc_dead", {"npc": "x", "by": "player"}, centro(), 10, 9.0, w)
	WorldMemory.record("helped", {"npc": "x"}, centro(), 10, 9.0, w)
	var said := []
	for d in range(11, 41):
		dia(d)
		var t := mgr.deed_line(n)
		if t != "":
			said.append(t)
	var uniq := {}
	for t in said:
		uniq[t] = true
	ck.call("esquecer: na rua o assunto muda e às vezes não há assunto", uniq.size() >= 4 and said.size() < 15, [said.size(), uniq.size()])
	dia(60)
	mgr.new_day(60)
	ck.call("esquecer: o leve some e a morte fica", GameData.world_log.map(func(e): return e.type) == ["npc_dead"], GameData.world_log.size())
	ck.call("esquecer: lista do que já disse não cresce para sempre", mgr._remarked(n).size() <= 1, mgr._remarked(n))
	WorldMemory.record("crime_reported", {"reason": "kill_npc", "village": "brasa"}, centro(), 60, 9.0, w)
	for i in 900:
		WorldMemory.record("kill", {"enemy": "ogre", "by": "guard"}, centro(), 60, 9.0)
	mgr.justice._vid = "brasa"
	ck.call("esquecer: lista cheia tira o mais leve; o juiz ainda sabe do assassinato", GameData.world_log.size() <= WorldMemory.MAX_EVENTS
		and mgr.justice._killed_here(), GameData.world_log.size())
	mgr.justice._vid = ""
	# reputação
	GameData.rep_day = 60
	GameData.village_rep = {"brasa": 0, "raiz": 0, "mare": 20}
	mgr.add_rep("brasa", "steal_caught")
	mgr.add_rep("raiz", "kill_npc")
	mgr.heal_rep(80)
	ck.call("esquecer: a má fama de roubo passa; a de assassinato quase não andou; a boa fica",
		NpcManager.rep_of("brasa") == 0 and NpcManager.rep_of("raiz") == -36 and NpcManager.rep_of("mare") == 20, GameData.village_rep)
	mgr.heal_rep(300)
	ck.call("esquecer: até a de assassinato passa um dia", NpcManager.rep_of("raiz") == 0, GameData.village_rep)

# 6. uma só marca de morte: morto não age, ninguém o ressuscita, a família sente
func mortos() -> void:
	dia(10)
	var ds: Array = mgr.villages.raiz.npcs.duplicate()
	var dir: WorldDirector = mgr.world.get_node("WorldDirector")
	for i in range(0, ds.size(), 2):
		if ds[i].role != "leader":
			mgr.die(ds[i].id, "player")
	dir.sim_state("raiz", 10)
	var evs := dir.simulate("raiz", 11, 60)
	var bad := evs.filter(func(e): return str(e.data.actor) != "" and not bool(e.data.get("dead", false)) and float(mgr.state(e.data.actor).flags.get("died_at", INF)) <= 240.0 + 10.0)
	ck.call("mortos: nenhum acontecimento com quem já morreu", evs.size() > 5 and bad.is_empty(), [evs.size(), bad.size()])
	# quem é de missão por fazer não morre pelo mundo; quem morreu não volta
	var active := QuestDB.all().has("sombras_mina")
	ck.call("mortos: gente de missão que ainda não começou está protegida", active and mgr.is_quest_essential("brasa_brida"))
	mgr.die("brasa_brida", "wounds")
	mgr.ensure_essential_state("brasa_brida")
	ck.call("mortos: missão não ressuscita ninguém", not mgr.is_alive("brasa_brida"))
	# líder
	var old := mgr.leader_of("raiz")
	var role := {}
	for d in ds:
		role[d.id] = [d.role, d.role_label, d.places.duplicate()]
	mgr.die(old.id, "player")
	var heir := mgr.leader_of("raiz")
	ck.call("mortos: a vila ganha outro líder, vivo", heir != null and heir != old and mgr.is_alive(heir.id) and heir.role_label == NpcManager.leader_title("raiz", heir.sex)
		and mgr.villages.raiz.npcs.filter(func(d): return d.role == "leader").size() == 1, heir.display_name if heir else "")
	for d in ds:
		d.role = role[d.id][0]
		d.role_label = role[d.id][1]
		d.places = role[d.id][2]
	# luto: quem tem laço sente, o resto da vila não
	var l := gente(3)
	var b0: Dictionary = l[0].def.bonds
	l[0].def.bonds = {l[1].def.id: {"kind": "casal"}}
	mgr.link_people()
	mgr.kill_by_world(l[1].def.id, "monster")
	WorldMemory.record("world_event", {"event": "npc_died", "tag": "npc_died", "actor": l[1].def.id, "dead": true}, centro(), 10, 11.0)
	dia(13)
	var t := mgr.personal_remark(l[0])
	ck.call("mortos: a família sente e fala de quem perdeu", mgr.context(l[0]).mood == "sad" and t.contains(l[1].def.display_name), t)
	ck.call("mortos: quem não tem laço segue a vida", mgr.grief(l[2]) == null or l[2].def.building == l[1].def.building)
	l[0].def.bonds = b0
	# o jogador só pergunta "o que aconteceu" se souber que morreu
	ck.call("mortos: a pergunta não entrega a morte", mgr._make_ask_topic(l[1].def).label.begins_with("Sabe onde"), mgr._make_ask_topic(l[1].def).label)
