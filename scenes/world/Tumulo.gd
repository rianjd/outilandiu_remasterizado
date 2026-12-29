extends Node2D
class_name Tumulo
# Um túmulo do mundo: a lápide ou a cruz que já está no mapa (World._on_chunk_loaded; dados em
# data/world/tumulos.json; docs/systems/RELACOES_NO_JOGO.md). Interagir lê o nome em voz alta e,
# lido, deixa algo; roubar (tecla de roubo, NpcManager) leva o que está em cima.
# world_flags.tumulos {"x,y": {m: quem está ali, o: item em cima (0 = nada), dia: quando mudou}}
#   m = "p<n>" (mortos), "v<n>" (vida passada do jogador), id de NPC, "" = ainda sem nome

const ARQUIVO := "res://data/world/tumulos.json"
const GRUPO := "tumulos"

static var _d := {}
var mgr: NpcManager
var cruz := false
var _icone: Sprite2D
var _lido := -1                    # dia em que o jogador leu, nesta visita

static func dados() -> Dictionary:
	if _d.is_empty():
		_d = JSON.parse_string(FileAccess.get_file_as_string(ARQUIVO))
		_d.ofertas = _d.ofertas.map(func(k): return ItemConfig.ID[k])
	return _d

static func e_tumulo(peca: String) -> bool:
	return peca in dados().pedras or peca in dados().cruzes

func _ready() -> void:
	add_to_group("interactables")
	add_to_group(GRUPO)
	_icone = Sprite2D.new()
	_icone.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_icone.position = Vector2(5, 1)
	_icone.z_index = 1
	add_child(_icone)
	mostra()

# ─── O que está guardado ─────────────────────────────────────────────────────

func _chave() -> String:
	return "%d,%d" % [roundi(global_position.x), roundi(global_position.y)]

# Só entra no save o túmulo que o jogador viu de perto
func dele() -> Dictionary:
	var todos: Dictionary = GameData.world_flags.get("tumulos", {})
	GameData.world_flags["tumulos"] = todos
	var k := _chave()
	if not todos.has(k):
		todos[k] = {"m": "", "o": _sorteia() if randf_de("cheia") < float(dados().cheia) else 0, "dia": -1}
	var t: Dictionary = todos[k]
	if str(t.m) == "":
		t.m = _quem(todos)
	if int(t.o) == 0 and int(t.dia) >= 0 and mgr.day_number() - int(t.dia) >= int(dados().repoe):
		t.o = _sorteia()
	return t

# O mesmo número para o mesmo túmulo, sempre
func randf_de(sal: String) -> float:
	return absi(hash(_chave() + sal)) % 1000 / 1000.0

func _sorteia() -> int:
	return dados().ofertas[int(randf_de("oferta") * dados().ofertas.size())]

func _quem(todos: Dictionary) -> String:
	var usados := todos.values().map(func(t): return str(t.m))
	var lista: Array = range(dados().mortos.size()).map(func(i): return "p%d" % i)
	if cruz:
		lista = range(GameData.world_flags.get("vidas", []).size()).map(func(i): return "v%d" % i)
		for id in GameData.npc_states:
			if not bool(GameData.npc_states[id].get("alive", true)) and mgr.def_of(str(id)):
				lista.append(str(id))
	var livres := lista.filter(func(m): return not m in usados)
	return "" if lista.is_empty() or cruz and livres.is_empty() else str(livres[0] if not livres.is_empty() else lista[int(randf_de("quem") * lista.size())])

func inscricao() -> String:
	var t := dados().textos as Dictionary
	var m := str(dele().m)
	if m == "":
		return t.sem_nome
	if not cruz:
		var x: Dictionary = dados().mortos[int(m.substr(1))]
		return "%s. %s" % [x.nome, x.linha]
	if mgr.def_of(m):
		return t.gente.format({"nome": mgr.def_of(m).display_name})
	return t.vida.format({"nome": GameData.world_flags.vidas[int(m.substr(1))].nome})

func oferta() -> int:
	return int(dele().o)

func mostra() -> void:
	var o := oferta()
	_icone.visible = o != 0
	if o != 0:
		_icone.texture = load(ItemConfig.get_icon(o))
		_icone.scale = Vector2.ONE * 8.0 / _icone.texture.get_width()

# ─── Ler e deixar ────────────────────────────────────────────────────────────

func _na_bolsa(player: Node2D) -> int:
	return player.primeiro_que_tem(dados().ofertas)

func _pode_deixar(player: Node2D) -> bool:
	return _lido == mgr.day_number() and oferta() == 0 and _na_bolsa(player) != 0

func can_interact(player: Node2D) -> bool:
	return player.global_position.distance_to(global_position) <= float(dados().alcance) and (_lido != mgr.day_number() or _pode_deixar(player))

func interact_label() -> String:
	return "Deixar " + ItemConfig.item_name(_na_bolsa(mgr.player)).to_lower() if _pode_deixar(mgr.player) else "Ler o nome"

func interact(player: Node2D) -> void:
	player.perform(self, "idle", 0.6)

func work_done(player: Node2D) -> void:
	var t: Dictionary = dados().textos
	if _pode_deixar(player):
		var it := _na_bolsa(player)
		var plano = await EscolhaItens.escolhe(player, {it: 1})
		if plano == null:
			return
		player.entrega(plano, player.remove_item.bind(it, 1))
		_muda(it)
		Caption.say(t.deixou.format({"item": ItemConfig.item_name(it).to_lower()}))
		feito("deixou")
		return
	_lido = mgr.day_number()
	Caption.say(inscricao())
	if oferta() != 0:
		Caption.say(t.oferta.format({"item": ItemConfig.item_name(oferta()).to_lower()}))
	if str(dele().m) != "":
		feito("leu")

func pega(player: Node2D) -> void:
	var it := oferta()
	_muda(0)
	player.collect_item(it, 1)
	Caption.say(dados().textos.pegou.format({"item": ItemConfig.item_name(it).to_lower()}))
	feito("pegou")

func _muda(item: int) -> void:
	var t := dele()
	t.o = item
	t.dia = mgr.day_number()
	mostra()

# ─── Quem viu ────────────────────────────────────────────────────────────────

func feito(como: String) -> void:
	var aqui: Vector2 = mgr.player.global_position      # o que se vê é o jogador, não a pedra
	var viu := mgr.viram(aqui)
	var tipo := "tumulo_" + como
	var dado := {"id": _chave(), "village": mgr.village_at(aqui)}
	for n in viu:
		n.state.relation_to_player += int(dados().valor[como])
		mgr.commit(n.state)
	if not viu.is_empty() and dados().falas.has(como):
		viu[0].face_at(aqui)
		viu[0].say(mgr.fala(viu[0], dados().falas[como].pick_random()), 3.0)
	# ler é coisa pequena: fica só com quem viu. O resto vira notícia (e o registro sai dela)
	if viu.is_empty() or not WorldMemory.is_significant(tipo):
		PlayerLog.add(tipo, dado)
	else:
		mgr.record_event(tipo, dado, aqui, viu.map(func(n): return n.def.id))

# Correr ou lutar perto de um túmulo. Devolve o que houve: "", "olhar" ou "desrespeito"
static func barulho(m: NpcManager) -> String:
	var p: Vector2 = m.player.global_position
	for t in m.get_tree().get_nodes_in_group(GRUPO):
		if t.global_position.distance_to(p) > float(dados().respeito.px):
			continue
		var viu: Array = m.viram(p)
		if viu.is_empty():
			return ""
		var f: Dictionary = GameData.world_flags.get("respeito", {})
		if int(f.get("dia", -1)) != m.day_number():
			GameData.world_flags["respeito"] = {"dia": m.day_number(), "ate": m.abs_hour() + 0.2, "foi": false}
			viu[0].face_at(p)
			viu[0].say(m.fala(viu[0], dados().falas.desrespeito[0]), 3.0)
			return "olhar"
		if f.foi or m.abs_hour() < float(f.ate):      # avisado agora há pouco: dá tempo de parar
			return ""
		f.foi = true
		t.feito("desrespeito")
		return "desrespeito"
	return ""
