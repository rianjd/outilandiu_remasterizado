extends RefCounted
class_name Rebirth
# Outra vida (modo "???"): o jogador morre e renasce. Ele lembra, o mundo não o
# reconhece.
#   fica   o que ele sabe: descobertas, conhecimentos, conexões, fatos, nomes; e o
#          mundo como estava (mortos, acontecimentos, a vida de cada NPC)
#   some   o que era da pessoa que ele foi: relação, confiança, conversas,
#          promessas, reputação, e a autoria do que fez
# Quem chama (a tela de renascer) sorteia espécie e vila depois disto.

# Do estado de um NPC, o que é dele e não da relação com o jogador
const DO_NPC := ["died_at", "dead_cause", "down_day", "injured_day", "essential_hp", "newborn", "shop", "spotted_block", "vila_dita", "customer_day"]

static func renasce(mgr: NpcManager) -> void:
	# quem ele foi, para quem o conheceu poder descrever (espécie, corpo, cabelo, pele)
	GameData.world_flags["vidas"] = GameData.world_flags.get("vidas", []) + [{"vida": GameData.life,
		"nome": GameData.player_name, "especie": GameData.player_species, "look": GameData.player_look.duplicate()}]
	GameData.life += 1
	for id in GameData.npc_states.keys() + mgr.states.keys():
		var s := mgr.state(str(id))
		_esquece(s)
		mgr.commit(s)
	GameData.village_rep = {}
	GameData.village_grave = {}
	GameData.rep_day = -1
	for k in ["avisos", "recados", "estrada"]:
		GameData.world_flags.erase(k)
	# o feito continua na boca do povo, mas foi outra pessoa que fez
	for ev in GameData.world_log:
		if WorldMemory.about_player(ev):
			ev.data["by"] = "outra_vida"
			ev.data.erase("suspect")
	WorldMemory.forget_views()
	mgr.crimes.clear()

static func _esquece(s: NpcState) -> void:
	s.relation_to_player = 0
	s.trust = 0
	s.talk_days = 0
	s.asked = {}
	s.memory.clear()
	for k in s.flags.keys():
		if not k in DO_NPC:
			s.flags.erase(k)
