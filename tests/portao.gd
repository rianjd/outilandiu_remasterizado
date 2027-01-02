extends Node
# Portões de cidade (docs/systems/PORTOES.md): guardas em turnos, barreira, conversa, armas
# guardadas e devolvidas, licença e os casos que não podem falhar. Sai 1 se algo falhar.
#   godot --headless --path . res://tests/Portao.tscn -- --saves-dir=<pasta nova>

const V := "tharion"
var world: Node
var player: Player
var mgr: NpcManager
var portao: Portao
var ok := 0
var fail := 0
var espada: Variant
const MACHADO := int(ItemConfig.ID.AXE)
const ESCUDO_NAO_ARMA := int(ItemConfig.ID.TORCH)

func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		get_tree().quit(2); return
	GameData.current_slot = 0
	Favores.dados().ritmo.media_s = 1.0e12
	Carga.dados().media_s = 1.0e12
	Estrada.dados().viajante.media_s = 1.0e12
	_run.call_deferred()

func _check(nome: String, vale: bool, info = "") -> void:
	ok += int(vale)
	fail += int(not vale)
	print("[OK]   " if vale else "[FAIL] ", nome, "  ", info)

func _quadros(n: int) -> void:
	for i in n: await get_tree().physics_frame

func _salta(p: Vector2) -> void:
	player.global_position = p
	world.streamer.update_now()
	await _quadros(4)

# Anda até `alvo` pelo passo do jogador (a barreira empurra de volta no mesmo quadro)
func _anda(alvo: Vector2, passo := 3.0) -> Vector2:
	var n := int(player.global_position.distance_to(alvo) / passo) + 20
	for i in n:
		player.health = player.max_health
		player.global_position = player.global_position.move_toward(alvo, passo)
		await get_tree().physics_frame
		await get_tree().process_frame
	return player.global_position

func _fora(e: Dictionary, d := 40.0) -> Vector2:
	return Vector2(e.bloco.get_center().x, e.boca + e.s * d)

func _no_meio(e: Dictionary, d := 60.0) -> Vector2:      # já dentro, passado o vão
	return Vector2(e.bloco.get_center().x, e.boca - e.s * (e.bloco.size.y + d))

func _arma_o_jogador() -> void:
	GameData.world_flags.erase("portao")
	player.inventory = {}
	player.equip = {}
	for par in [[espada, 1], [MACHADO, 1], [ESCUDO_NAO_ARMA, 2]]:
		player._set_inventory_count(par[0], par[1])
	player.equip["weapon"] = espada
	player._on_equipment_changed()

func _armado() -> bool:
	return player.item_count(espada) == 1 and player.item_count(MACHADO) == 1 and player.equipped_key("weapon") == espada

func _sem_armas() -> bool:
	return player.item_count(espada) == 0 and player.item_count(MACHADO) == 0 and not player.has_weapon()

func _entra(e: Dictionary) -> void:
	await _salta(_fora(e))
	await _anda(_no_meio(e))
	if portao.conversando():
		portao.pede()
		await _anda(_no_meio(e))

func _run() -> void:
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(world)
	await get_tree().process_frame
	mgr = world.npc_manager
	while not mgr.loaded:
		await get_tree().process_frame
	player = world.get_node("Player")
	portao = world.get_node("Portao")
	DialogueBox.pace = 0.0
	espada = ItemConfig.chave(ItemConfig.ID.IRON_SWORD, ItemConfig.variacoes()[0].id)
	var g := Portao.geo(V)
	var E: Array = g.entradas
	_check("3 entradas, vãos diferentes", E.size() == 3 and E[0].bloco != E[1].bloco and E[1].bloco != E[2].bloco, E.map(func(e): return e.bloco))
	_guardas_turnos(E)
	await _guardas_na_rua(E)
	await _barreira(E)
	await _armas(E)
	await _licenca(E)
	await _casos(E)
	await _morte(E)
	print("portao: %d OK, %d falhas" % [ok, fail])
	print("FIM DO TESTE")
	get_tree().quit(1 if fail else 0)

func _guardas_turnos(E: Array) -> void:
	for e in E:
		var el := Portao.elenco(mgr, V, e.guardas)
		var cobre := true
		var trabalha := {}
		for h in 24:
			var lados := {}
			for d in el:
				var b := mgr.block_for(d, float(h) + 0.01)
				if b.get("posto", false):
					lados[b.points[0]] = d.id
					trabalha[d.id] = true
			cobre = cobre and lados.has(e.postos[0]) and lados.has(e.postos[1])
		_check("%s: um de cada lado nas 24 horas" % e.guardas, cobre, el.map(func(d): return d.id))
		_check("%s: em turnos, todos folgam" % e.guardas, trabalha.size() == el.size() and el.all(func(d):
			return range(24).any(func(h): return mgr.block_for(d, float(h)).get("id", "") == "folga")))
	# quem vai render sai de casa antes; quem está de serviço não larga antes
	var el := Portao.elenco(mgr, V, E[0].guardas)
	var entra: NpcDef = el.filter(func(d): return not Portao.escala(mgr, V, E[0].guardas, 0).has(d.id))[0]
	var sai_antes := mgr.block_for(entra, 13.9)
	_check("quem rende sai a caminho antes da troca", sai_antes.get("posto", false) and float(sai_antes.from) < 14.0, sai_antes.get("from"))
	var servindo: String = Portao.escala(mgr, V, E[0].guardas, 0).keys()[0]
	_check("de serviço fica até a hora", mgr.block_for(mgr.def_of(servindo), 13.9).get("posto", false))
	# morto o guarda, outro assume
	var antes := mgr.state(servindo).alive
	mgr.state(servindo).alive = false
	var esc := Portao.escala(mgr, V, E[0].guardas, 0)
	_check("morto um, os dois lados seguem cobertos", esc.size() == 2 and not esc.has(servindo), esc)
	mgr.state(servindo).alive = antes

func _guardas_na_rua(E: Array) -> void:
	for e in E:
		await _salta(_fora(e, 90.0))
		world.day_night.set_hour(10.0)
		await _quadros(4)
		mgr.monta_cena()
		await _quadros(10)
		var perto := 0
		var onde := []
		for d in Portao.elenco(mgr, V, e.guardas):
			var n: VillagerNpc = mgr.npcs.get(d.id)
			if n == null or n.inside:
				continue
			for p in e.postos:
				if n.global_position.distance_to(p) < 40.0:
					perto += 1
			onde.append((n.global_position - e.bloco.get_center()).round())
		_check("%s: dois guardas no portão, de dia" % e.guardas, perto >= 2, onde)

func _barreira(E: Array) -> void:
	GameData.world_flags.erase("portao")
	for i in E.size():
		var e: Dictionary = E[i]
		await _salta(_fora(e))
		var p := await _anda(_no_meio(e))
		_check("entrada %d: sem permissão não passa" % i, not Portao.dentro(V, p) and (p.y - e.boca) * e.s >= 0.0, p.y - e.boca)
		_check("entrada %d: o guarda chama, uma opção" % i, portao.conversando() and portao._botao.text != "", portao._text.text)
		await _salta(_fora(e, 200.0))
		_check("entrada %d: afastou, a conversa fecha" % i, not portao.conversando())
	await _salta(_fora(E[0]))
	await _anda(_no_meio(E[0]), 10.0)
	_check("nem correndo (passo de dash)", not Portao.dentro(V, player.global_position))
	_check("log: barrado", GameData.player_log.any(func(x): return x.t == "portao" and x.d.acao == "barrado"))

func _armas(E: Array) -> void:
	_arma_o_jogador()
	await _entra(E[0])
	_check("pediu e passou", Portao.dentro(V, player.global_position))
	_check("armas guardadas, mão e mochila; machado é arma", _sem_armas() and portao.guardado(V).armas.size() == 2, portao.guardado(V))
	_check("o que não é arma fica", player.item_count(ESCUDO_NAO_ARMA) == 2)
	for a in ["pediu", "entrou", "guardou"]:
		_check("log: " + a, GameData.player_log.any(func(x): return x.t == "portao" and x.d.acao == a))
	_check("guarda lembra", Portao.elenco(mgr, V, E[0].guardas).any(func(d): return mgr.state(d.id).memory.any(func(x): return x.get("type", "") == "portao")))
	# vai no save, com a qualidade
	GameData.capture_from(player)
	var salvo: Dictionary = JSON.parse_string(JSON.stringify(GameData.to_dict()))
	GameData.world_flags.erase("portao")
	GameData.apply_dict(salvo)
	portao._dentro.clear()       # save carregado dentro
	await _quadros(6)
	_check("carregar dentro: continuam guardadas", _sem_armas() and portao.guardado(V).armas.size() == 2, portao.guardado(V))
	# sai por outro portão
	await _salta(_no_meio(E[1]))
	await _anda(_fora(E[1]))
	_check("saiu por outro portão: devolvidas no mesmo lugar, com qualidade", _armado() and portao.guardado(V).is_empty(), [player.inventory, player.equip])
	_check("log: devolveu", GameData.player_log.any(func(x): return x.t == "portao" and x.d.acao == "devolveu"))
	await _anda(_no_meio(E[1]))
	_check("voltar exige pedir de novo", not Portao.dentro(V, player.global_position))

func _licenca(E: Array) -> void:
	_arma_o_jogador()
	GameData.world_flags["licenca_aventureiro"] = true
	await _salta(_fora(E[2]))
	await _anda(_no_meio(E[2]))
	_check("licença: passa direto, armado, sem conversa", Portao.dentro(V, player.global_position) and _armado() and not portao.conversando())
	GameData.world_flags.erase("licenca_aventureiro")
	await _anda(_fora(E[2]))

func _casos(E: Array) -> void:
	var c: Vector2 = mgr.villages[V].center
	# carroça: a parada é do lado de fora
	var parada := Carroca.parada(V)
	_check("carroça deixa do lado de fora", not Portao.dentro(V, parada), parada - E[0].bloco.get_center())
	# save antigo já dentro / teleporte para dentro
	_arma_o_jogador()
	await _salta(_fora(E[0], 300.0))
	await _salta(c)
	_check("teleporte (ou save antigo) dentro: nada é tomado", _armado())
	await _salta(_no_meio(E[0]))
	await _anda(_fora(E[0]))
	_check("e sai normalmente, armado", _armado() and not Portao.dentro(V, player.global_position))
	await _entra(E[0])
	await _salta(_fora(E[2], 600.0))
	_check("teleporte para fora devolve", _armado())
	# mochila cheia, e arma nova comprada lá dentro
	await _entra(E[0])
	for i in 200:
		player._set_inventory_count(1000 + i, 99)
	player._set_inventory_count(espada, 1)
	player._set_inventory_count(int(ItemConfig.ID.IRON_DAGGER), 1)
	player.equip["weapon"] = int(ItemConfig.ID.IRON_DAGGER)
	await _anda(_fora(E[0]))
	_check("mochila cheia: tudo volta; a mão ocupada fica como está", player.item_count(espada) == 2 and player.item_count(MACHADO) == 1
		and player.equipped("weapon") == int(ItemConfig.ID.IRON_DAGGER) and portao.guardado(V).is_empty())
	# interior dentro da cidade (casa, mina, cena): nada muda; saindo, segue guardado
	_arma_o_jogador()
	await _entra(E[0])
	var casa: Array = mgr.buildings.values().filter(func(b): return b.village == V)
	await world.enter_building(casa[0].id)
	await _quadros(4)
	var la_dentro := _sem_armas()
	await world.exit_building()
	await _quadros(4)
	_check("interior na cidade: continuam guardadas", la_dentro and _sem_armas() and not portao.guardado(V).is_empty())
	await _anda(_no_meio(E[0]))
	await _salta(_no_meio(E[0]))
	await _anda(_fora(E[0]))
	_check("e voltam na saída", _armado())
	# chegada de começo: Mauro (Brasa) está dentro, alcançável pedindo no portão
	var mauro: Array = mgr.villages[V].npcs.filter(func(d): return d.display_name == "Mauro")
	_check("Mauro mora dentro da cidade", not mauro.is_empty() and Portao.dentro(V, mgr.door_of(mauro[0].building)), mauro.map(func(d): return d.id))
	# sem guarda vivo, ninguém fica preso do lado de fora
	var el := Portao.elenco(mgr, V, E[0].guardas)
	for d in el:
		mgr.state(d.id).alive = false
	await _salta(_fora(E[0]))
	await _anda(_no_meio(E[0]))
	_check("sem guarda vivo não há barreira", Portao.dentro(V, player.global_position))
	await _anda(_fora(E[0]))
	for d in el:
		mgr.state(d.id).alive = true

func _morte(E: Array) -> void:
	_arma_o_jogador()
	await _entra(E[0])
	var na_hora := []
	player.died.connect(func(): na_hora.append(_armado()), CONNECT_ONE_SHOT)
	player.die()
	await _quadros(6)
	_check("morreu dentro: as armas voltam antes da herança", na_hora == [true] and portao.guardado(V).is_empty(), na_hora)
