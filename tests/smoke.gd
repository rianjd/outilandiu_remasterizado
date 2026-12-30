extends Node
# Teste de fumaça: carrega o World e verifica os sistemas principais.

# antes do World: o jogo liga só as missões de _ativas.json, o teste liga todas
func _enter_tree() -> void:
	QuestDB.reload_all(true, ["res://tests/missoes/"])

# --parte=a,b roda só essas partes (vazio = tudo). Partes: corpos, mundo, combate, npcs,
# missoes, regras, hold. Cada uma monta o próprio estado; ver tools/testes.py
var _partes: PackedStringArray = []
var _mudo := false      # roda só para montar o estado de que a parte seguinte precisa: não conta

# relógio do jogo (não o da parede): com --fixed-fps os quadros rodam mais rápido que o relógio
var _reloj := 0.0

func _process(delta: float) -> void:
	_reloj += delta

func _agora_ms() -> float:
	return _reloj * 1000.0

func _quer(parte: String) -> bool:
	return _partes.is_empty() or parte in _partes

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parte="):
			_partes = a.substr(8).split(",", false)
	# O World tem autosave: nunca rodar contra os saves reais
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(2)
		return
	_run.call_deferred()
	get_tree().create_timer(150.0).timeout.connect(func(): print("TIMEOUT"); get_tree().quit(1))

# a legenda está mostrando (ou vai mostrar) algo com essa voz
func _caption_has(world: Node, voice: String) -> bool:
	var cap: Caption = world.hud.get_node("Caption")
	return ([cap._now] + cap._queue).any(func(e): return e.get("voice") == Caption._cfg.vozes[voice])

func _check(label: String, ok, extra = "") -> void:
	if _mudo:
		return
	print(("[OK]   " if bool(ok) else "[FAIL] ") + label + ("  " + str(extra) if str(extra) != "" else ""))

# Todo corpo (espécie × estágio × elemento) existe e resolve todas as ações
func _check_sprites() -> void:
	var stale := SpriteLibrary.stale_breath()      # senão a carga volta a travar: tools/sprites/bake_breath.gd
	_check("respiração pronta em toda folha", stale.is_empty(), stale)
	var ids: Array = []
	for t in EnemyConfig.ENEMIES:      # inimigo com vários visuais: "sprites"
		for sid in EnemyConfig.ENEMIES[t].get("sprites", [t]):
			ids.append(sid)
	for sp in SpeciesConfig.todas():
		var els: Array = ElementConfig.all() if SpeciesConfig.rules(sp).body_by_element else ["fogo"]
		for st in range(1, SpeciesConfig.max_stage(sp) + 1):
			for el in els:
				for of in SpeciesConfig.outfits(sp):
					var bid := SpeciesConfig.body_id(sp, st, el, of)
					_check("roupa tem folha: %s %s" % [sp, of], of == "" or bid.ends_with("_" + of), bid)
					if not bid in ids:
						ids.append(bid)
	for id in ids:
		_check("sprite padronizado: " + id, SpriteLibrary.exists(id))
		var chr := SpriteLibrary.load_character(id)
		var missing := []
		for action in ["idle", "walk", "attack", "hurt"]:
			for dir in SpriteLibrary.DIR_NAMES:
				var a := SpriteLibrary.resolve(chr.frames, action, dir, "left" if dir == "left" else "right")
				if not chr.frames.has_animation(a) or (action in ["idle", "walk"] and not a.begins_with(action)):
					missing.append("%s_%s" % [action, dir])
		_check("  animações resolvem (%s)" % id, missing.is_empty(), missing)

# Folha de inimigo com linha "right" própria (arma na mão certa) não é a esquerda
# espelhada; quem só tem a esquerda, é. Origem: assets_src/criaturas/<id>.json; os
# goblins (tools/sprites/goblins.py) têm sempre a sua
func _check_lados() -> void:
	for t in EnemyConfig.ENEMIES:
		for id in EnemyConfig.ENEMIES[t].get("sprites", [t]):
			var origem := "res://assets_src/criaturas/%s.json" % id
			var goblin := str(id).begins_with("goblin_")
			if not goblin and not FileAccess.file_exists(origem):
				continue
			var proprio: bool = goblin or (JSON.parse_string(FileAccess.get_file_as_string(origem)).rows as Array).any(func(r): return r[0] == "attack_right")
			var chr := SpriteLibrary.load_character(id)
			var fotos := ["attack_left", "attack_right"].map(func(a): return (chr.frames.get_frame_texture(a, 0) as AtlasTexture).get_image())
			fotos[0].flip_x()
			var espelho := true
			for y in fotos[0].get_height():
				for x in fotos[0].get_width():        # a cor de ponto transparente não conta (a importação mexe nela)
					var c: Color = fotos[0].get_pixel(x, y)
					espelho = espelho and (c == fotos[1].get_pixel(x, y) or c.a + fotos[1].get_pixel(x, y).a == 0.0)
			_check("golpe para a direita (%s): %s" % [id, "linha própria" if proprio else "espelho da esquerda"], espelho != proprio)

# Todo inimigo: o golpe dura o que a animação dura, o dano sai no quadro do acerto, e o
# corpo fica até a morte acabar
func _test_golpes(player: Player, spawner: Node, day_night: Node) -> void:
	_check_lados()
	var mgr = spawner.world.npc_manager       # só os dois na luta: guarda de passagem vira alvo da criatura
	mgr.process_mode = Node.PROCESS_MODE_DISABLED
	mgr._despawn_all()
	var onde := player.global_position    # bicho largo nasce encostado e empurra o jogador: devolve no fim
	for t in EnemyConfig.ENEMIES:
		player.health = player.max_health
		player.is_noc = false
		day_night.freeze_hour = 23.0 if EnemyConfig.ENEMIES[t].get("luz", {}).get("dia", false) else 12.0    # quem some de dia, à noite
		day_night.set_hour(day_night.freeze_hour)
		PlayerLog.hour = day_night.freeze_hour       # o registro só acerta a hora de tempo em tempo
		await get_tree().process_frame       # fora da física: ele se ajeita no chão livre antes de atacar
		var e: Enemy = spawner.spawn_at(t, player.global_position + Vector2(14, 0), {"tag": "teste_golpe"})
		e.attack_damage = 5.0 + player.stat_total("defense")
		e.cfg = e.cfg.merged({"attack_rest": 1.0}, true)      # um golpe só, para medir
		Instinto.irrita(e, player)
		if Instinto.temperamento(e).has("encurralado"):       # quem foge de gente só bate encurralado
			e.acuado[player.get_instance_id()] = Time.get_ticks_msec() + 60000
		for i in 120:
			if e.is_attacking:
				break
			await get_tree().process_frame
		var fr := e.sprite.sprite_frames
		if e.sabe("attack") or fr.has_animation("attack"):    # bicho manso não tem golpe
			var anim := String(e.sprite.animation)
			var dura := SpriteLibrary.duration(fr, anim)
			var acerto := SpriteLibrary.hit_time(fr, anim)
			var t0 := _agora_ms()
			var hp := player.health
			var visto := -1.0
			var quem := ""
			var de := [e.global_position, player.global_position]
			while e.is_attacking and _agora_ms() - t0 < 4000:
				await get_tree().process_frame
				if quem == "" and _agora_ms() - t0 >= acerto * 1000.0:
					quem = "a %.0f px (%.0f no começo; ele andou %.0f, eu %.0f)" % [e.global_position.distance_to(player.global_position), de[0].distance_to(de[1]), e.global_position.distance_to(de[0]), player.global_position.distance_to(de[1])]
				if visto < 0.0 and player.health < hp:
					visto = (_agora_ms() - t0) / 1000.0
			var real := (_agora_ms() - t0) / 1000.0
			_check("golpe de %s dura o que a animação dura" % t, anim.begins_with("attack") and absf(real - dura) < 0.12, "%s: %.2f s de %.2f s" % [anim, real, dura])
			_check("golpe de %s tira vida no quadro do acerto" % t, absf(visto - acerto) < 0.12, "%.2f s de %.2f s, %s" % [visto, acerto, quem])
			_check("golpe de %s sem virar a folha" % t, not e.sprite.flip_h)
		e.set_physics_process(false)
		e.take_damage(99999.0)
		var morte := SpriteLibrary.duration(fr, "death")
		await get_tree().create_timer(morte - 0.15).timeout
		_check("morte de %s: o corpo fica até a animação acabar" % t, is_instance_valid(e) and e.modulate.a == 1.0 and String(e.sprite.animation).begins_with("death"), "%.2f s" % morte)
		if is_instance_valid(e):
			e.queue_free()
	day_night.freeze_hour = -1.0
	player.global_position = onde
	player.health = player.max_health
	player.is_noc = false
	mgr.process_mode = Node.PROCESS_MODE_INHERIT

# Corpo mais largo que um tile (ogro, minotauro): a pegada inteira cabe no caminho
func _check_pegadas(nav: NavService, base: Vector2, rng: RandomNumberGenerator) -> void:
	for t in EnemyConfig.ENEMIES:
		var ag := NavAgent.com_pegada(EnemyConfig.ENEMIES[t].footprint)
		if not ag.large:
			continue
		var rotas := 0
		var pontos := 0
		var raspa := 0
		for i in 400:
			if rotas >= 12:
				break
			var a := base + Vector2(rng.randf_range(-500, 500), rng.randf_range(-500, 500))
			var b := base + Vector2(rng.randf_range(-500, 500), rng.randf_range(-500, 500))
			if not nav.walkable(a, true) or not nav.walkable(b, true):
				continue
			nav._spent_usec = 0
			var pts := nav.find_path(a, b, true, {}, ag.meio)
			if pts.size() < 3 or not range(1, pts.size()).all(func(k): return nav._grid.ray_free(pts[k - 1], pts[k], true)):
				continue              # sem passagem larga: vai pela estreita, raspando
			rotas += 1
			for k in range(1, pts.size() - 1):      # o 1º e o último ponto são os sorteados, colados onde for
				for q in [Vector2(-1, 0), Vector2(1, 0)]:
					pontos += 1
					raspa += int(not nav.walkable(pts[k - 1] + q * (ag.meio.x - 1.0))) if k > 1 else 0
		_check("caminho cabe a pegada: " + t, rotas > 0 and raspa <= pontos * 0.05, "%d rotas, %d de %d pontos raspam" % [rotas, raspa, pontos])

# Modos de jogo e tabela de nascimento (data/world/nascimentos.json)
func _check_nascimentos() -> void:
	var tabela: Array = VillageConfig.modo("misterio").nascimentos
	var soma := 0.0
	var vezes := {}
	for n in tabela:
		soma += n.chance
	_check("nascer: as chances do ??? somam 100", soma == 100.0, soma)
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	for i in 20000:
		var r := VillageConfig.reincarnate(rng)
		vezes[[r.species, r.village]] = vezes.get([r.species, r.village], 0) + 1
	var fora := tabela.filter(func(n): return absf(vezes.get([n.especie, n.lugar], 0) / 200.0 - n.chance) >= 1.0)
	_check("nascer: o sorteio segue a tabela", vezes.size() == tabela.size() and fora.is_empty(), vezes)
	_check("nascer: fada e draco só no Arcade", not VillageConfig.especies("misterio").any(func(e): return e in ["fairy", "dragon"])
		and VillageConfig.especies("arcade").has("fairy") and VillageConfig.especies("arcade").has("dragon"))
	var sem := []
	for m in VillageConfig.modos():
		for e in VillageConfig.especies(m):
			if not SpeciesConfig.INFO.has(e) or not Aparencia.regras(e).has("usa") or not SpriteLibrary.exists(SpeciesConfig.body_id(e, 1, "fogo")):
				sem.append(e)
	_check("nascer: toda espécie jogável tem ficha, regras e corpo", sem.is_empty(), sem)
	var pontos := {}
	for l in VillageConfig.lugares():
		pontos[GameData.start_position(l)] = l
	_check("nascer: cada lugar tem o seu ponto de partida", pontos.size() == VillageConfig.lugares().size()
		and VillageConfig.lugares().size() == GameData.world_manifest().villages.size(), pontos)

# Peças: toda arte de item existe para quem pode usá-lo, e equipar muda camadas e atributos
func _check_gear(player: Player) -> void:
	var missing := []
	for id in ItemConfig.ITEMS:
		if not ItemConfig.is_equipment(id):
			continue
		if ItemConfig.is_held(id):           # tocha: folha própria, presa à mão
			if not ResourceLoader.exists(ItemConfig.get_icon(id)) or not SpriteLibrary.exists(ItemConfig.held_sheet(id)):
				missing.append("ícone ou folha: " + ItemConfig.item_name(id))
			continue
		if not ResourceLoader.exists(ItemConfig.get_icon(id)):
			missing.append("ícone " + ItemConfig.art(id))
		for sp in SpeciesConfig.todas():
			if ItemConfig.can_equip(id, sp) and not SpriteLibrary.exists("equip/%s_%s" % [ItemConfig.art(id), sp]):
				missing.append("%s_%s" % [ItemConfig.art(id), sp])
	_check("folhas e ícones de todos os itens", missing.is_empty(), missing)
	for sp in SpeciesConfig.todas():
		_check("nasce sem equipamento: " + sp, SpeciesConfig.starter_equip(sp).is_empty())
		var layers := SpeciesConfig.layer_ids(sp, 1, "agua", SpeciesConfig.starter_equip(sp))
		_check("camadas iniciais existem: " + sp, layers.all(func(l): return SpriteLibrary.exists(l)), layers)
	var gorro := SpeciesConfig.layer_ids("mage", 1, "agua", {"helmet": ItemConfig.ID.WIZARD_HAT}, "gorro")
	var hat := "equip/" + ItemConfig.art(ItemConfig.ID.WIZARD_HAT)
	_check("gorro: sem cabelo e sem chapéu", not gorro.any(func(l): return l.begins_with("equip/hair_") or l.begins_with(hat)), gorro)
	_check("místicos não equipam", not ItemConfig.can_equip(ItemConfig.ID.IRON_SWORD, "dragon")
		and not ItemConfig.can_equip(ItemConfig.ID.IRON_ARMOR, "fairy"))
	_check("espécie: cada uma usa só o que cabe nela", not ItemConfig.can_equip(ItemConfig.ID.SHORT_BOW, "anao")
		and not ItemConfig.can_equip(ItemConfig.ID.IRON_ARMOR, "mage") and ItemConfig.can_equip(ItemConfig.ID.LEATHER_VEST, "mage")
		and not ItemConfig.can_equip(ItemConfig.ID.AXE, "verdanos") and not ItemConfig.can_equip(ItemConfig.ID.IRON_DAGGER, "ferano"))
	_check("espécie: guarda mago troca ferro por couro", ItemConfig.cabe({"armor": ItemConfig.ID.IRON_ARMOR, "shield": ItemConfig.ID.IRON_SHIELD}, "mage")
		== {"armor": ItemConfig.ID.LEATHER_VEST}, ItemConfig.cabe({"armor": ItemConfig.ID.IRON_ARMOR}, "mage"))
	_test_aparencia()
	_test_draco()
	_check("anão não usa magia", SpeciesConfig.magic("anao") == "")
	_check("draco evolui em 3 estágios", SpeciesConfig.stage_for_level("dragon", 1) == 1
		and SpeciesConfig.stage_for_level("dragon", 15) == 2 and SpeciesConfig.stage_for_level("dragon", 35) == 3)
	_check("humano e anão não evoluem", SpeciesConfig.stage_for_level("dude", 20) == 1
		and SpeciesConfig.stage_for_level("anao", 20) == 1)

	var def0 := player.stat_total("defense")
	player.collect_item(ItemConfig.ID.IRON_SHIELD)
	_check("escudo coletado é equipado", player.equipped("shield") == ItemConfig.ID.IRON_SHIELD)
	_check("escudo dá defesa", player.stat_total("defense") > def0, "%s -> %s" % [def0, player.stat_total("defense")])
	var layers := SpriteLibrary.layer_ids_of(player.sprite)
	_check("camada do escudo", "equip/escudo_ferro_dude" in layers, layers)
	player.collect_item(ItemConfig.ID.SHORT_BOW)
	player.equip_item(ItemConfig.ID.SHORT_BOW)
	_check("arco tira o escudo (duas mãos)", player.equipped("shield") == 0 and player.strike_kind() == "bow")
	player.collect_item(ItemConfig.ID.IRON_DAGGER)
	player.equip_item(ItemConfig.ID.IRON_DAGGER)
	_check("golpe segue a arma", player.strike_kind() == "dagger")
	player.collect_item(ItemConfig.ID.IRON_HELMET)
	layers = SpriteLibrary.layer_ids_of(player.sprite)
	_check("elmo esconde o cabelo", not layers.any(func(l): return str(l).begins_with("equip/hair_")), layers)
	player.unequip("helmet")
	layers = SpriteLibrary.layer_ids_of(player.sprite)
	_check("sem elmo, cabelo volta", layers.any(func(l): return str(l).begins_with("equip/hair_")), layers)
	player._play_anim(player._anim("attack_dagger"), true)
	var synced := true
	for c in player.sprite.get_children():
		if c.has_meta(SpriteLibrary.LAYER_META) and c.visible and c.animation != player.sprite.animation:
			synced = false
	_check("camadas seguem a animação do corpo", synced, player.sprite.animation)
	var lvl := player.level
	player.gain_xp(1000)
	_check("XP sobe de nível", player.level > lvl, player.level)

# Trabalho vira para o alvo antes de animar; colher tem gesto próprio; o golpe
# do inimigo diz em que quadro acerta.
# Cores de cada indivíduo: jogáveis e monstros (data/world/especies.json).
# Que cada cor existe nas folhas e não é de arma nem armadura: tools/check_dados.py
func _test_aparencia() -> void:
	var ruins := []
	for quem in SpeciesConfig.todas() + ["ogre", "wolf"]:
		var n := 0
		for t in Aparencia.tracos(quem):
			var tr: Dictionary = Aparencia.tracos(quem)[t]
			n += tr.de.reduce(func(soma, rampa): return soma + rampa.size(), 0)
			var look := Aparencia.natural(quem)
			if not Aparencia.tabela(quem, look).is_empty():
				ruins.append("%s:%s: a 1ª opção não é a da folha" % [quem, t])
			look[t] = tr.opcoes[-1][0]
			if not tr.de.is_empty() and Aparencia.tabela(quem, look).is_empty():
				ruins.append("%s:%s: não muda nada" % [quem, t])
		if n > Aparencia.MAX_CORES:
			ruins.append("%s: %d cores" % [quem, n])
	_check("aparência: a 1ª opção é a da folha, as outras mudam, e as cores cabem no shader", ruins.is_empty(), ruins)
	var corpos := (NpcDef.RACAS.data.races as Array).filter(func(r): return r.has("body"))
	var errados := []
	for r in corpos:                       # o corpo escrito para humano não vale: usa o da raça, m e f, e só veste o que cabe
		for sexo in ["m", "f"]:
			var d := NpcDef.from_dict({"id": "x", "species": r.id, "sex": sexo, "look": {"body": "dude", "hair_style": "coque", "equip": {"helmet": ItemConfig.ID.IRON_HELMET}}})
			var visto := VillagerNpc.look_of(d, "fogo")
			if visto.body_id != "_".join([r.body] + (["f"] if sexo == "f" else []) + Aparencia.corpos(r.body, visto.look)) or visto.layers.any(func(l): return "hair" in l or "elmo" in l):
				errados.append([r.id, sexo, visto.body_id, visto.layers])
	_check("aparência: morador usa o corpo da raça dele", corpos.size() >= 9 and errados.is_empty(), errados)
	_check("aparência: folha sem regras fica como é", Aparencia.tabela("skeleton_1", Aparencia.completa("skeleton_1", {}, "x")).is_empty())
	_check("aparência: o shader troca as cores", "de[%d]" % Aparencia.MAX_CORES in Aparencia.SHADER.code and "para[%d]" % Aparencia.MAX_CORES in Aparencia.SHADER.code)

	var fora := []                         # tom é da própria cor: não vira outra
	for quem in ["fairy", "dragon", "ogre", "wolf"]:
		for o in Aparencia.tracos(quem).pele.opcoes:
			var look := Aparencia.natural(quem)
			look.pele = o[0]
			for par in Aparencia.tabela(quem, look):
				if par[0].s > 0.1 and absf(wrapf(par[1].h - par[0].h, -0.5, 0.5)) > 0.06:
					fora.append("%s:%s:%s" % [quem, o[0], par[0].to_html(false)])
	_check("aparência: fada, draco, ogro e lobo só mudam de tom", fora.is_empty(), fora)
	var poucas := (SpeciesConfig.todas() + ["ogre", "wolf"]).filter(func(q): return Aparencia.tracos(q).pele.opcoes.size() < 3)
	_check("aparência: toda espécie com folha própria tem 3 peles ou mais", poucas.is_empty(), poucas)
	for quem in ["dude", "ogre", "wolf", "dragon", "anao"]:
		var a := Aparencia.completa(quem, {}, "semente")
		var varios := {}
		for i in 40:
			varios[Aparencia.completa(quem, {}, "semente%d" % i)] = true
		_check("aparência: a mesma semente dá o mesmo indivíduo, outra dá outro: " + quem,
			a == Aparencia.completa(quem, {}, "semente") and a == Aparencia.completa(quem, a, "outra") and varios.size() > 4, varios.size())

	var semfolha := []                     # peça da espécie: toda opção tem folha em todo corpo, e sem look vale a 1ª
	for quem in SpeciesConfig.todas():
		for t in Aparencia.tracos(quem).keys().filter(func(k): return Aparencia.tracos(quem)[k].has("peca")):
			for sexo in Aparencia.sexos(quem) if not Aparencia.sexos(quem).is_empty() else ["m"]:
				for st in range(1, SpeciesConfig.max_stage(quem) + 1):
					var folha := SpeciesConfig.outfit_key(quem, sexo, "")
					var corpo := SpeciesConfig.body_id(quem, st, "terra", folha)
					var todas := []
					for o in Aparencia.tracos(quem)[t].opcoes:
						todas.append("equip/%s_%s_%s" % [t, corpo, o[0]])
						if not todas[-1] in SpeciesConfig.layer_ids(quem, st, "terra", {}, folha, {t: o[0]}):
							semfolha.append(todas[-1])
					if not todas[0] in SpeciesConfig.layer_ids(quem, st, "terra", {}, folha):
						semfolha.append("%s sem look" % corpo)
	_check("aparência: todo estilo de peça tem folha, e quem não escolhe tem a 1ª", semfolha.is_empty(), semfolha)
	semfolha.clear()                       # corpo por opção (animal do ferano): folha própria, também com tocha
	for quem in SpeciesConfig.todas():
		for t in Aparencia.tracos(quem).keys().filter(func(k): return Aparencia.tracos(quem)[k].has("corpo")):
			for sexo in ["m", "f"]:
				var comum := SpeciesConfig.body_id(quem, 1, "terra", SpeciesConfig.outfit_key(quem, sexo, ""))
				for o in Aparencia.tracos(quem)[t].opcoes:
					var quer: String = comum + ("" if o == Aparencia.tracos(quem)[t].opcoes[0] else "_" + str(o[0]))
					for eq in [{}, {"shield": ItemConfig.ID.TORCH}]:
						var tem := SpeciesConfig.body_id(quem, 1, "terra", SpeciesConfig.outfit_key(quem, sexo, "", {t: o[0]}), eq)
						if tem != quer + ("" if eq.is_empty() else "_tocha"):
							semfolha.append([quer, tem])
	_check("aparência: todo animal do ferano tem corpo próprio, com e sem tocha", semfolha.is_empty(), semfolha)
	_check("aparência: ferano salvo antes dos animais continua lobo", GameData.look_de({"species": "ferano", "look": {"sexo": "f", "pele": "escuro"}}).animal == "lobo")

	var salvo := Aparencia.completa("dude", {"sexo": "f"}, "salvo")
	_check("aparência: o save guarda o look", GameData.look_de(JSON.parse_string(JSON.stringify({"species": "dude", "look": salvo}))) == salvo)
	_check("aparência: save antigo fica como era", GameData.look_de({"species": "dude"}) == Aparencia.natural("dude"))
	var velho := GameData.look_de({"species": "pedrino", "look": {"sexo": "m", "estilo": "", "pele": "azulado"}})
	_check("aparência: tom que saiu vira o que entrou no lugar, e traço novo fica natural", velho == Aparencia.natural("pedrino").merged({"pele": "vivo"}, true), velho)

# Draco: chifre é traço, o save de antes dele abre com o Curvo, e a magia sai da boca
func _test_draco() -> void:
	var velho := GameData.look_de({"species": "dragon", "look": {"sexo": "m", "estilo": "", "pele": "escuro", "olhos": "ambar", "cor_roupa": "vivo"}})
	_check("draco: save antigo abre com o chifre Curvo e as cores que tinha",
		velho.chifres == "curvo" and velho.pele == "escuro" and velho.olhos == "ambar" and velho.cor_roupa == "vivo", velho)
	_check("draco: dá para escolher entre os quatro chifres", Aparencia.escolhas("dragon", velho).any(func(e): return e.chave == "chifres" and e.opcoes.size() == 4))
	var bocas := []
	var quadros := []
	for st in [1, 2, 3]:
		for el in ["fogo", "agua", "terra", "ar"]:
			var chr := SpriteLibrary.load_character(SpeciesConfig.body_id("dragon", st, el))
			bocas.append(chr.cast_height)
			if chr.frames.get_frame_count("run_down") != 8 or chr.frames.get_frame_count("attack_down") != 6 or chr.lids.is_empty():
				quadros.append(chr.id)
	_check("draco: a magia sai da boca, mais alta a cada estágio", bocas == [12.0, 12.0, 12.0, 12.0, 15.0, 15.0, 15.0, 15.0, 17.0, 17.0, 17.0, 17.0], bocas)
	_check("draco: corrida de 8 quadros, golpe de 6 e olho que fecha em todo elemento", quadros.is_empty(), quadros)
	var dude := SpriteLibrary.load_character("dude")
	_check("sem altura própria, a magia sai do meio do corpo", dude.cast_height == dude.body_height * 0.5, dude.cast_height)
	var d := NpcDef.from_dict({"id": "drakthar_guard_03_ashra", "species": "dragon", "sex": "f", "look": {"body": "dragon"}})
	var visto := VillagerNpc.look_of(d, "fogo")
	_check("draco: morador tem chifre, e sempre o mesmo", visto.layers.size() == 1 and visto == VillagerNpc.look_of(d, "fogo"), visto)

func _check_actions(player: Player) -> void:
	var tree := Node2D.new()
	tree.position = player.position + Vector2(-14, 0)
	player._face_now(Vector2.RIGHT)
	player.perform(tree, "chop", 0.1)
	_check("trabalho: olha para o alvo", player.sprite.animation == &"chop_left", player.sprite.animation)
	player.is_attacking = false
	tree.free()
	var plot := FarmPlot.new()
	plot.position = player.position + Vector2(14, 0)
	plot.grow = 2
	player.plant(plot)
	_check("colher: gesto de colher", player.sprite.animation == &"harvest_right", player.sprite.animation)
	player.is_attacking = false
	plot.free()
	for par in [["wolf", 0.4], ["ogre", 0.72], ["minotaur", 0.84]]:
		var quando := SpriteLibrary.hit_time(SpriteLibrary.load_character(par[0]).frames, "attack_down")
		_check("golpe acerta no quadro da folha: " + par[0], absf(quando - par[1]) < 0.01, quando)
	_check_strike_times()

# O dano do jogador cai no quadro do acerto, tenha a linha quantos quadros tiver
func _check_strike_times() -> void:
	var off := []
	for id in ["dude", "anao", "mage_1"]:
		var fr := SpriteLibrary.load_character(id).frames
		var want := {"chop": Player.CHOP_IMPACT, "attack": Player.STRIKES[""].delay}
		for kind in ItemConfig.WEAPON_KINDS:
			want[ItemConfig.WEAPON_KINDS[kind].anim] = Player.STRIKES[kind].delay if Player.STRIKES.has(kind) else 0.0
		for anim in want:
			if (fr.get_meta(SpriteLibrary.HITS_META, {}) as Dictionary).has(anim + "_down") \
					and absf(SpriteLibrary.hit_time(fr, anim + "_down") - float(want[anim])) > 0.02:
				off.append([id, anim, SpriteLibrary.hit_time(fr, anim + "_down"), want[anim]])
	_check("golpe do jogador: dano no quadro do acerto", off.is_empty(), off)

# NavService: grade única dos caminhos. Pares aleatórios perto do jogador:
# todo trecho do caminho suavizado passa só por tiles livres, e um agente
# simulado (NavAgent) chega ao destino contornando o que há no meio.
func _check_nav(world: Node, player: Player) -> void:
	var nav: NavService = world.nav
	_check("NavService existe", nav != null and NavService.find(get_tree()) == nav)
	if nav == null:
		return
	_check("NavService montou a grade", nav.has_grid(), "%.1f ms" % (nav.stat_build_usec / 1000.0))
	if not nav.has_grid():
		return
	while not nav._grid.queue.is_empty():     # chunks que chegaram nestes quadros
		nav._write_chunk(nav._grid, nav._grid.queue.pop_front())
	var tl := Time.get_ticks_usec()
	nav._grid.label_step(1 << 62)
	print("  áreas rotuladas em %.1f ms" % ((Time.get_ticks_usec() - tl) / 1000.0))
	_check("nav: áreas conectadas rotuladas (bolsão fora da principal)", not nav._grid.area.is_empty() and nav._grid.main > 0 \
		and nav._grid.in_main(nav.cell_of(nav.nearest_free(player.global_position)).x, nav.cell_of(nav.nearest_free(player.global_position)).y), nav._grid.main)
	_check("spawn do player na grade", nav.covers(player.global_position) and nav.walkable(nav.nearest_free(player.global_position)))
	var rng := RandomNumberGenerator.new()
	rng.seed = 1234
	var base := player.global_position
	var tried := 0
	var blocked_pairs := 0
	var bad_seg := 0
	var no_path := 0
	var worst_ms := 0.0
	var sims := 0
	var sim_ok := 0
	var sim_wall := 0
	for i in 400:
		if tried >= 40:
			break
		var a := base + Vector2(rng.randf_range(-600, 600), rng.randf_range(-600, 600))
		var b := base + Vector2(rng.randf_range(-600, 600), rng.randf_range(-600, 600))
		if not nav.walkable(a) or not nav.walkable(b) or a.distance_to(b) < 200.0:
			continue
		nav._spent_usec = 0
		if nav.clear_line(a, b):
			continue                  # só interessa quem tem obstáculo no meio
		tried += 1
		var t0 := Time.get_ticks_usec()
		var pts := nav.find_path(a, b)
		worst_ms = maxf(worst_ms, (Time.get_ticks_usec() - t0) / 1000.0)
		if pts.is_empty() or pts[pts.size() - 1].distance_to(b) > 24.0:
			no_path += 1              # destino num bolsão fechado: aceitável
			continue
		blocked_pairs += 1
		var prev := a
		for p in pts:
			if not nav._grid.ray_free(prev, p, false):
				bad_seg += 1
			prev = p
		# agente simulado a 60 px/s, 60 quadros/s
		if sims < 12:
			sims += 1
			var ag := NavAgent.new()
			var pos := a
			for step in 4000:
				nav._spent_usec = 0
				var dir := ag.steer(nav, pos, b, 1.0 / 60.0)
				if dir == Vector2.ZERO:
					break
				pos += dir
				if not nav.walkable(pos):
					sim_wall += 1
			if pos.distance_to(b) <= 8.0:
				sim_ok += 1
	_check("caminhos com obstáculo no meio testados", blocked_pairs >= 5, "%d de %d pares (sem saída: %d)" % [blocked_pairs, tried, no_path])
	_check("caminho suavizado só por tiles livres", bad_seg == 0, bad_seg)
	_check("find_path rápido (pior < 25 ms)", worst_ms < 25.0, "%.2f ms" % worst_ms)
	_check("agente contorna e chega", sims > 0 and sim_ok == sims, "%d/%d" % [sim_ok, sims])
	_check("agente não entra em tile bloqueado", sim_wall == 0, sim_wall)
	# grande (ogro/chefe): rota pela grade grande também só por tiles livres dela
	var big_bad := 0
	var big_n := 0
	var big_strict := 0
	for i in 200:
		if big_n >= 10:
			break
		var a := base + Vector2(rng.randf_range(-500, 500), rng.randf_range(-500, 500))
		var b := base + Vector2(rng.randf_range(-500, 500), rng.randf_range(-500, 500))
		if not nav.walkable(a, true) or not nav.walkable(b, true):
			continue
		nav._spent_usec = 0
		var pts := nav.find_path(a, b, true)
		if pts.is_empty():
			continue
		big_n += 1
		# pela grade grande; sem passagem larga cai para a pequena (vale nela)
		var prev := a
		var ok_big := true
		for p in pts:
			ok_big = ok_big and nav._grid.ray_free(prev, p, true)
			if not nav._grid.ray_free(prev, p, false):
				big_bad += 1
			prev = p
		if ok_big:
			big_strict += 1
	_check("caminho de corpo grande válido", big_n > 0 and big_bad == 0 and big_strict > 0,
		"%d rotas (%d só por passagem larga), %d trechos ruins" % [big_n, big_strict, big_bad])
	_check_pegadas(nav, base, rng)
	# árvore em pé bloqueia o tile do tronco nos caminhos; cortada, libera
	var tree: ChoppableTree = null
	for t in get_tree().get_nodes_in_group("trees"):
		var tp: Vector2 = t.global_position + Vector2(0, -3)
		if t.is_standing() and nav.covers(tp) and world.is_walkable(tp):
			tree = t
			break
	if tree:
		var tp := tree.global_position + Vector2(0, -3)
		var blocked_up := not nav.walkable(tp)
		tree._set_solid(false)
		var free_down := nav.walkable(tp)
		tree._set_solid(true)
		_check("árvore em pé bloqueia o caminho e cortada libera", blocked_up and free_down and not nav.walkable(tp), tp)
	else:
		_check("árvore em pé bloqueia o caminho e cortada libera", false, "nenhuma árvore perto")
	# multidão (NavAgent.chase): dois perseguidores de frente, cada um para o
	# lado do outro, não se atravessam e os dois chegam
	var lane := Vector2.INF
	for k in 40:
		var c := nav.nearest_free(player.global_position + Vector2(rng.randf_range(-300, 300), rng.randf_range(-300, 300)))
		if nav.clear_line(c + Vector2(-70, 0), c + Vector2(70, 0), false) and nav.clear_line(c + Vector2(-70, -24), c + Vector2(70, 24), false):
			lane = c
			break
	if lane == Vector2.INF:
		_check("nav: perseguidores de frente passam sem se atravessar", false, "sem faixa livre")
	else:
		var bods: Array[Node2D] = []
		var ags: Array[NavAgent] = []
		for i in 2:
			var b := Node2D.new()
			add_child(b)
			b.global_position = lane + Vector2(-60 if i == 0 else 60, 0)
			var ag := NavAgent.new()
			ag.body = b
			ag.id = "t%d" % i
			ag.radius = 14.0
			ag.priority = 1
			nav.register(ag)
			bods.append(b)
			ags.append(ag)
		var goals := [lane + Vector2(60, 0), lane + Vector2(-60, 0)]
		var min_d := INF
		for f in 360:
			for i in 2:
				var v := ags[i].chase(nav, goals[i], 1.0 / 60.0, 60.0)
				bods[i].global_position += v / 60.0
			min_d = minf(min_d, bods[0].global_position.distance_to(bods[1].global_position))
		var arrived := bods[0].global_position.distance_to(goals[0]) < 12.0 and bods[1].global_position.distance_to(goals[1]) < 12.0
		_check("nav: perseguidores de frente passam sem se atravessar", min_d >= 14.0 * 0.8 and arrived, [min_d, bods[0].global_position - goals[0], bods[1].global_position - goals[1]])
		for i in 2:
			nav.unregister(ags[i])
			bods[i].queue_free()

func _run() -> void:
	if _quer("corpos"):                    # pele que não é a da folha: tem de entrar no mundo já pintada
		GameData.player_look = Aparencia.natural(GameData.player_species)
		GameData.player_look.pele = Aparencia.tracos(GameData.player_species).pele.opcoes[-1][0]
	var world: Node2D = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child.call_deferred(world)
	for i in 5:
		await get_tree().process_frame

	var player: Player = world.get_node("Player")
	if _quer("corpos"):
		var trocas := Aparencia.tabela(player.species, GameData.player_look).size()
		_check("aparência: o jogador entra no mundo com as cores escolhidas",
			trocas > 0 and (player.sprite.material as ShaderMaterial).get_shader_parameter("cores") == trocas, trocas)
		_check_nascimentos()
		_check_sprites()
		_check_gear(player)
	_mudo = not _quer("mundo")
	# Mundo em chunks (ChunkStreamer): só a vizinhança do player fica carregada
	var streamer: ChunkStreamer = world.streamer
	var st := streamer.stats()
	_check("chunks carregados em volta do player", st.chunks > 0 and st.chunks <= 49, st)
	_check("chunk do player carregado", world.is_area_loaded(player.global_position))
	_check("colisão dos chunks (retângulos mesclados)", st.collision_rects > 0, st.collision_rects)
	_check("bioma no spawn do player", world.biome_at(player.global_position) != "", world.biome_at(player.global_position))
	_check("spawn do player andável", world.is_walkable(player.global_position))
	_check("animações do player", player.sprite.sprite_frames.get_animation_names().size(), str(player.sprite.sprite_frames.get_animation_names()))

	# Colisão do mapa: acha uma célula sólida (pico, lava, pedra) nos chunks
	# carregados e anda contra ela
	var blocked := 0
	var wall := Vector2.INF
	var r0 := Rect2(player.global_position - Vector2(700, 700), Vector2(1400, 1400))
	for yy in range(int(r0.position.y), int(r0.end.y), 16):
		for xx in range(int(r0.position.x), int(r0.end.x), 16):
			var ci := streamer.cell_info(Vector2(xx, yy))
			if ci > 0 and ci & WorldData.INFO_SOLID and streamer.cell_info(Vector2(xx - 48, yy)) & WorldData.INFO_SOLID == 0:
				wall = Vector2(xx, yy)
				break
		if wall != Vector2.INF:
			break
	if wall != Vector2.INF:
		var t := Transform2D(0.0, wall - Vector2(40, 0))
		if player.test_move(t, Vector2.RIGHT * 60.0):
			blocked = 1
	_check("player colide com o mapa (célula sólida)", blocked > 0, wall)

	# Objetos do Tiled são só marcadores: o único corpo do mapa é a colisão dos chunks
	var bad := 0
	for b in world.get_node("TileMap").find_children("*", "StaticBody2D", true, false):
		if not b.has_meta("chunk_collision"): bad += 1
	_check("objetos do Tiled sem colisão", bad == 0, bad)
	var objs := 0
	for c in streamer.loaded_chunks():
		objs += streamer.chunk_objects(c).size()
	_check("objetos do Tiled nos chunks carregados", objs > 0, objs)
	_check_nav(world, player)
	_check_actions(player)
	_mudo = not _quer("combate")

	# Força um spawn e testa o combate
	var spawner = world.get_node("EnemySpawner")
	# monstro não nasce dentro da vila: força o spawn do lado de fora (leste) e volta
	var home_pos := player.global_position
	var vb: Dictionary = GameData.world_manifest().villages.brasa
	player.global_position = Vector2(float(vb.center[0]) + float(vb.radius[0]) + 700.0, float(vb.center[1]))
	streamer.update_now()
	for i in 10:
		spawner._spawn_enemy()
	await get_tree().physics_frame
	var enemies := get_tree().get_nodes_in_group("enemies").filter(func(e): return not e.is_queued_for_deletion() and (e.bando == null or e.bando.casa.is_empty()))
	_check("inimigos spawnados", enemies.size() > 0, enemies.size())
	for en in enemies:
		var p: Vector2 = en.global_position
		print("  inimigo ", p, " bioma=", world.biome_at(p), " info=", streamer.cell_info(p), " walk=", world.is_walkable(p))

	if enemies.size() > 0:
		var e: Enemy = enemies[0]
		# conta drops na hora em que nascem: inimigo fraco pode morrer antes e o player recolher
		var drops_seen := [0]
		world.child_entered_tree.connect(func(n): if n is Area2D and "item_id" in n and n.has_method("_on_body_entered"): drops_seen[0] += 1)
		_check("inimigo com animações", e.sprite.sprite_frames.has_animation("walk_left"))
		_check("inimigo em tile andável", world.is_walkable(e.global_position), e.global_position)
		player.global_position = home_pos
		streamer.update_now()
		# Coloca o inimigo ao lado do player e ataca com a espada
		e.global_position = player.global_position + Vector2(0, 18)
		player.direction = "down"
		var hp_before := e.health
		await player.sword.golpe("down", 10.0)
		_check("espada causa dano", e.health < hp_before, "%s -> %s" % [hp_before, e.health])
		_check("inimigo tem hurtbox do corpo", e.hurtbox != null)
		# golpe para cima acerta quem está logo acima; longe demais não acerta
		await get_tree().create_timer(0.6).timeout
		e.global_position = player.global_position + Vector2(0, -16)
		await get_tree().physics_frame
		var hp_up := e.health
		await player.sword.golpe("up", 10.0, 15.0, 0.0)
		_check("golpe para cima acerta inimigo acima", e.health < hp_up, "%s -> %s" % [hp_up, e.health])
		await get_tree().create_timer(0.6).timeout
		e.global_position = player.global_position + Vector2(60, 0)
		await get_tree().physics_frame
		var hp_far := e.health
		await player.sword.golpe("right", 10.0, 15.0, 0.0)
		_check("golpe não acerta inimigo longe", e.health == hp_far, "%s -> %s" % [hp_far, e.health])

		# Bola de fogo (espera o knockback da espada terminar)
		await get_tree().create_timer(0.6).timeout
		e.global_position = player.global_position + Vector2(60, 0)
		player.direction = "right"
		player._cast_fireball()
		await get_tree().process_frame
		for fb in world.find_children("*", "Fireball", false, false):
			print("  fireball em ", fb.global_position, " inimigo em ", e.global_position, " player ", player.global_position)
			fb.body_entered.connect(func(b): print("  fireball tocou: ", b.name, " (", b.get_class(), ") em ", fb.global_position, " vel=", fb._velocity))
		var hp2 := e.health
		for i in 90:
			await get_tree().physics_frame
		_check("bola de fogo causa dano ou mata", not is_instance_valid(e) or e.is_dead or e.health < hp2, "morto" if not is_instance_valid(e) else e.health)

		if _quer("combate"):
			e.global_position += Vector2(900, 0)          # o das provas de cima sai da luta: só os dois
			e.process_mode = Node.PROCESS_MODE_DISABLED
			await _test_golpes(player, spawner, world.day_night)
			if is_instance_valid(e):
				e.process_mode = Node.PROCESS_MODE_INHERIT
				e.global_position = player.global_position + Vector2(60, 0)
		# Cajado: feitiço nível 2 saindo da ponta
		player.collect_item(ItemConfig.ID.OAK_STAFF)
		player.equip_item(ItemConfig.ID.OAK_STAFF)
		player.is_attacking = false
		player.stamina_percentage = 100.0
		player._cast_fireball()
		await get_tree().process_frame
		_check("cajado conjura pela ponta", str(player.sprite.animation).begins_with("cast_staff"), player.sprite.animation)
		var t2 := world.find_children("*", "Fireball", false, false).filter(func(f): return str(f.art).ends_with("_2"))
		_check("cajado: feitiço nível 2", t2.size() > 0, t2.size())
		await get_tree().create_timer(0.8).timeout

		# Arco: o golpe vira uma flecha
		player.collect_item(ItemConfig.ID.SHORT_BOW)      # a parte "corpos" é quem o pegava antes
		player.equip_item(ItemConfig.ID.SHORT_BOW)
		player.is_attacking = false
		player._sword_attack()
		var arrows := []
		for i in 40:      # a flecha sai no quadro de soltar: espera por ela em quadros, não em segundos
			await get_tree().process_frame
			arrows = world.find_children("*", "Fireball", false, false).filter(func(f): return f.art == "flecha")
			if not arrows.is_empty():
				break
		_check("arco atira flecha", arrows.size() > 0, arrows.size())
		await get_tree().create_timer(0.3).timeout

		if is_instance_valid(e) and not e.is_dead:
			e.take_damage(999)
		for i in 10:
			await get_tree().physics_frame
		var drops := world.find_children("*", "Area2D", false, false).filter(func(n): return n.has_method("_on_body_entered") and "item_id" in n)
		_check("drop criado ao morrer", drops.size() > 0 or drops_seen[0] > 0, "%d (vistos %d)" % [drops.size(), drops_seen[0]])

	_mudo = false
	if _quer("mundo"):
		# Água: profundidade (water.bin), níveis, nado só de humanoides, alto mar fechado
		var lm: Dictionary = streamer.data.manifest.get("landmarks", {})   # lago mais perto do spawn
		var shore_land := Vector2(lm.shore[0], lm.shore[1])
		var shore_deep := Vector2(lm.deep_water[0], lm.deep_water[1])
		_check("água: terra perto da costa", streamer.water_depth(shore_land) > 0.0, streamer.water_depth(shore_land))
		_check("água: ponto fundo", Water.level(streamer.water_depth(shore_deep)) == Water.DEEP_WATER, streamer.water_depth(shore_deep))
		_check("água não é andável para inimigos", not world.is_walkable(shore_deep))
		var dude_frames := SpriteLibrary.load_character("dude").frames
		_check("animação de nadar (humanoide)", dude_frames.has_animation("swim_down") and dude_frames.has_animation("swim_idle_left"))
		_check("draco não nada", not SpriteLibrary.load_character(SpeciesConfig.body_id("dragon", 1, "fogo")).frames.has_animation("swim_down"))
		_check("linha d'água sobe com a profundidade",
			Water.water_line(-0.2, 30, false) < Water.water_line(-1.5, 30, false) and Water.water_line(-1.5, 30, false) < Water.water_line(-3.0, 30, true))
		var pos_before: Vector2 = player.global_position
		player.global_position = shore_deep
		for i in 3:
			await get_tree().physics_frame
		_check("player nada no fundo", player.swimming, player.water_depth)
		_check("nada: só cabeça e ombros (linha alta)", player._water_mat.get_shader_parameter("water_line") > player.body_height * 0.35)
		_check("alto mar bloqueado", not player._water_allowed(Water.SEA - 0.5) and player._water_allowed(Water.DEEP - 0.5))
		player.global_position = pos_before
		for i in 3:
			await get_tree().physics_frame
		_check("fora d'água sem corte", not player.swimming and float(player._water_mat.get_shader_parameter("water_line")) == 0.0)

		# Trabalho: árvores e canteiros do mapa
		# só os dos chunks carregados existem como nós: espera os de volta ao ponto de partida
		for i in 600:
			if get_tree().get_nodes_in_group("trees").size() > 0 and get_tree().get_nodes_in_group("farm_tiles").size() > 0:
				break
			await get_tree().process_frame
		var trees := get_tree().get_nodes_in_group("trees")
		_check("árvores cortáveis no mapa", streamer.data.totals.tree > 1000 and trees.size() > 0,
			"%d no mapa, %d carregadas" % [streamer.data.totals.tree, trees.size()])
		var plots := get_tree().get_nodes_in_group("farm_tiles")
		_check("canteiros no mapa", streamer.data.totals.farm >= 12 and plots.size() > 0,
			"%d no mapa, %d carregados" % [streamer.data.totals.farm, plots.size()])
		for sp in ["dude", "anao", "mage"]:
			var f := SpriteLibrary.load_character(sp).frames
			_check("animações de trabalho: " + sp, f.has_animation("chop_down") and f.has_animation("plant_up_left"))
		_check("camada do machado de lenhador", "equip/machado_lenhador_dude" in SpriteLibrary.layer_ids_of(player.sprite))
		if trees.size() > 0:
			# a mais perto ganha: uma árvore sem outra coisa de interagir ao lado
			var others := get_tree().get_nodes_in_group("interactables")
			var tree: ChoppableTree = trees[trees.find_custom(func(t):
				return others.all(func(o): return o == t or o.global_position.distance_to(t.global_position + Vector2(0, 14)) > 60.0))]
			player.global_position = tree.global_position + Vector2(0, 14)
			player.is_attacking = false
			for i in 3:
				await get_tree().physics_frame
			_check("árvore vira alvo de interação", player.interact_target == tree, player.interact_target)
			for i in ChoppableTree.HITS:
				player.is_attacking = false
				player.chop(tree)
				await get_tree().process_frame
				if i == 0:
					_check("anima cortando", str(player.sprite.animation).begins_with("chop"), player.sprite.animation)
					var axe_on := false
					for c in player.sprite.get_children():
						if c.has_meta(SpriteLibrary.LAYER_META) and c.visible and "machado_lenhador" in str(c.get_meta(SpriteLibrary.LAYER_META)):
							axe_on = true
					_check("machado aparece ao cortar", axe_on)
				await get_tree().create_timer(0.5).timeout
			_check("árvore derrubada", not tree.is_standing())
			while not tree._madeira.is_empty():      # a madeira cai quando ela, já no chão, se desfaz
				await get_tree().process_frame
			for i in 3:
				await get_tree().physics_frame
			# a madeira cai no chão (ou já foi pega, se caiu em cima do jogador)
			var wood := world.find_children("*", "Area2D", false, false).filter(func(n): return "item_id" in n and n.item_id == ItemConfig.ID.WOOD)
			_check("árvore solta madeira", wood.size() + player._inventory_count(ItemConfig.ID.WOOD) > 0, "%d no chão, %d na mochila" % [wood.size(), player._inventory_count(ItemConfig.ID.WOOD)])
		# a roça pode estar num chunk que já descarregou (o teste andou até a árvore)
		var fplot: Array = GameData.world_manifest().villages.brasa.farm.plots[0]
		player.global_position = Vector2(float(fplot[0]), float(fplot[1]) + 8.0)
		streamer.update_now()
		await get_tree().physics_frame
		plots = get_tree().get_nodes_in_group("farm_tiles")
		if plots.size() > 0:
			var plot: FarmPlot = plots[0]
			player.global_position = plot.global_position + Vector2(0, 8)
			player.is_attacking = false
			player.collect_item(ItemConfig.ID.SEED_TRIGO, 1)
			player.plant(plot)
			await get_tree().process_frame
			_check("anima plantando", str(player.sprite.animation).begins_with("plant"), player.sprite.animation)
			await get_tree().create_timer(0.8).timeout
			_check("canteiro plantado", plot.grow == 1, plot.grow)
			plot.grow = 2
			var wheat := player._inventory_count(ItemConfig.ID.WHEAT)
			player.plant(plot)
			await get_tree().create_timer(0.8).timeout
			_check("colheita dá trigo", player._inventory_count(ItemConfig.ID.WHEAT) > wheat and plot.grow == 0)

	# NPCs da vila (sistema vivo): identidades lidas numa thread, nós só perto do jogador
	if _quer("npcs") or _quer("missoes"):
		await _check_npcs(world, player)
	if _quer("npcs"):
		_check_villages(world)
	for r in ["memoria_regras", "conversa_regras", "fluxo_regras", "curiosidade_regras", "lacos_regras", "povos_regras", "povos_vida", "reencarnacao_regras"]:
		if _quer("regras") or _quer("regras-" + r):
			load("res://tests/%s.gd" % r).new(_check, world.npc_manager).roda()
	if _quer("hold"):
		await _check_hold(world, player)

	if _quer("mundo"):
		# Streaming: vai para o outro lado do mapa e volta; a árvore derrubada continua toco
		var home := player.global_position
		var felled_pos := Vector2.INF
		for t in get_tree().get_nodes_in_group("trees"):
			if not t.is_standing():
				felled_pos = t.global_position
				t.felled_msec = Time.get_ticks_msec()   # conta de agora: com a máquina carregada, os testes acima passam dos 90 s do rebrote
		player.global_position = Vector2(7700, 1800)
		for i in 3:
			await get_tree().process_frame
		# (o chão ali não tem "type" no Tiled, então o bioma é "" — basta a grade estar carregada)
		_check("teleporte carrega o chunk de destino", world.is_area_loaded(player.global_position) and streamer.cell_info(player.global_position) >= 0, streamer.cell_info(player.global_position))
		_check("chunks antigos descarregados", not world.is_area_loaded(home) and streamer.stats().chunks <= 49, streamer.stats())
		player.global_position = felled_pos if felled_pos != Vector2.INF else home   # volta para perto do toco
		for i in 3:
			await get_tree().process_frame
		if felled_pos != Vector2.INF:
			var back := get_tree().get_nodes_in_group("trees").filter(func(t): return t.global_position == felled_pos and not t.is_queued_for_deletion())
			_check("árvore derrubada continua toco ao voltar", back.size() == 1 and not back[0].is_standing(), back.size())
		player.global_position = home
		for i in 3:
			await get_tree().process_frame

		# Dano e morte do player
		player.take_damage(5, null)
		_check("player toma dano", player.health < player.max_health, player.health)
		var filtro: Callable = player.take_damage_filter
		player.take_damage_filter = func(_d): return false      # os guardas do teste de combate ainda perseguem o jogador
		player.cure("max")
		var cheio := false                     # monstro perto pode bater logo depois da cura
		var ate := _agora_ms() + 1500
		while not cheio and _agora_ms() < ate:
			await get_tree().process_frame
			cheio = player.health == player.max_health
		player.take_damage_filter = filtro
		_check("poção cura", cheio, "%s, poções=%d" % [player.health, player.health_potions])

		_check_colisao(world, player)
		await _check_map(world, player)
		await _check_sleep(world, player)
	print("FIM DO TESTE")
	get_tree().quit()

# Segurar (ItemConfig.hold_pose): cajado e tocha trocam corpo e camadas pela mesma regra
func _check_hold(world: Node, player: Player) -> void:
	const I := ItemConfig.ID
	var bad := []
	for sp in SpeciesConfig.todas():
		for id in [I.OAK_STAFF, I.CRYSTAL_STAFF, I.TORCH].filter(func(i): return ItemConfig.can_equip(i, sp)):
			var eq := {ItemConfig.slot_of(id): id}
			var can := SpeciesConfig.can_equip(sp)
			var tail := "_" + ItemConfig.hold_pose(id) if can else ""
			for stg in range(1, SpeciesConfig.max_stage(sp) + 1):
				for sex in ["m", "f"]:
					for of in SpeciesConfig.outfits(sp, sex):
						var key := SpeciesConfig.outfit_key(sp, sex, of)
						var plain := SpeciesConfig.body_id(sp, stg, "fogo", key)
						var held := SpeciesConfig.body_id(sp, stg, "fogo", key, eq)
						var fa := SpriteLibrary.load_character(plain).frames
						var fb := SpriteLibrary.load_character(held).frames
						var same := held == plain + tail
						for a in fa.get_animation_names():
							same = same and fb.has_animation(a) and fa.get_frame_count(a) == fb.get_frame_count(a)
						if not same:
							bad.append(held)
			var ls := SpeciesConfig.layer_ids(sp, 1, "fogo", eq)
			var want := "held/tocha" if id == I.TORCH else "equip/%s_%s_cajado" % [ItemConfig.art(id), sp]
			if (want in ls) != (can or id == I.TORCH):
				bad.append([sp, ls])
	_check("segurar: corpo e camada na pose em toda espécie, estágio e roupa", bad.is_empty(), bad)
	var livres := SpriteLibrary.ociosas().size()      # abriu a de todas as espécies: só as últimas ficam
	_check("folhas: a que ninguém usa sai da memória", livres > 0 and livres <= SpriteLibrary.OCIOSAS + 1, [livres, SpriteLibrary._cache.size()])

	var before := player.equip.duplicate()
	var sprite := player.sprite
	var plain_id := SpeciesConfig.body_id(player.species, player.stage, player.element, GameData.player_outfit)
	for id in [I.OAK_STAFF, I.TORCH]:
		player._set_inventory_count(id, player._inventory_count(id) + 1)
	player.equip = {}
	player._on_equipment_changed()
	var face := SpeciesConfig.portrait(player.species, player.stage, player.element, player.equip).get_image()
	sprite.play("walk_left")
	sprite.set_frame_and_progress(3, 0.5)
	player.equip_item(I.OAK_STAFF)
	var staff := "equip/cajado_carvalho_%s_cajado" % player.species
	_check("cajado: equipar troca corpo e camada", player._chr.id == plain_id + "_cajado" and staff in SpriteLibrary.layer_ids_of(sprite),
		[player._chr.id, SpriteLibrary.layer_ids_of(sprite)])
	_check("cajado: a troca não corta a animação", sprite.animation == &"walk_left" and sprite.frame == 3 and sprite.frame_progress >= 0.5,
		[sprite.animation, sprite.frame, sprite.frame_progress])
	_check("cajado: retrato muda", SpeciesConfig.portrait(player.species, player.stage, player.element, player.equip).get_image().get_data() != face.get_data())
	var layer: AnimatedSprite2D = null
	for c in sprite.get_children():
		if c.get_meta(SpriteLibrary.LAYER_META, "") == staff:
			layer = c
	var off := []
	for act in ["idle", "walk", "run", "dash", "hurt", "attack_staff", "cast_staff"]:
		for d in SpriteLibrary.DIR_NAMES:
			sprite.play("%s_%s" % [act, d])
			for f in sprite.sprite_frames.get_frame_count(sprite.animation):
				sprite.frame = f
				if not layer.visible or layer.animation != sprite.animation or layer.frame != f:
					off.append([sprite.animation, f])
	_check("cajado: a camada segue todo quadro (andar, golpe, magia, dash)", off.is_empty(), off)
	sprite.play("swim_down")
	_check("cajado: guardado no nado", not layer.visible)
	player.is_attacking = false
	player._sword_attack(Vector2.DOWN)
	_check("cajado: golpe próprio", String(sprite.animation).begins_with("attack_staff") and layer.visible, sprite.animation)
	while player.is_attacking:
		await get_tree().process_frame
	player.equip_item(I.TORCH)
	var ids := SpriteLibrary.layer_ids_of(sprite)
	_check("tocha: guarda o cajado e usa a mesma regra", player.equipped("weapon") == 0 and player._chr.id == plain_id + "_tocha"
		and ids[-2] == "held/tocha" and ids[-1] == plain_id + "_tocha_mao", [player._chr.id, ids])
	sprite.play("idle_down")
	var torch: AnimatedSprite2D = sprite.get_child(-2)
	var h := SpriteLibrary.hand_at(sprite.sprite_frames, "off", "idle_down", 0)
	_check("tocha: acesa, com o cabo na mão", torch.visible and torch.is_playing() and not torch.show_behind_parent
		and torch.offset == (Vector2(h[0], h[1]) + Vector2(1, -4)).round(), [torch.offset, h])
	sprite.play("idle_up")
	_check("tocha: de costas fica atrás do corpo", torch.visible and torch.show_behind_parent)
	player.unequip("shield")
	_check("tirar volta ao corpo comum", player._chr.id == plain_id and not "held/tocha" in SpriteLibrary.layer_ids_of(sprite), player._chr.id)
	for id in [I.OAK_STAFF, I.TORCH]:
		player._set_inventory_count(id, player._inventory_count(id) - 1)
	player.equip = before
	player._on_equipment_changed()

	# NPC: mesma regra, e o golpe é o da arma que ele leva
	var npc := VillagerNpc.new()
	npc.def = world.npc_manager.def_of("mare_healer_0004_aura")
	npc._build_body()
	_check("npc com cajado usa a mesma pose", npc.body_id.ends_with("_cajado") and SpriteLibrary.layer_ids_of(npc.sprite).any(func(l): return str(l).ends_with("_cajado")), npc.body_id)
	npc.free()
	_check("golpe segue a arma (jogador e guarda)", ItemConfig.attack_anim(I.IRON_SWORD) == "attack_sword" and ItemConfig.attack_anim(0) == "attack")

func _check_npcs(world: Node, player: Player) -> void:
	var mgr: NpcManager = world.npc_manager
	_mudo = not _quer("npcs")      # sem a parte "npcs", esta metade só monta o estado da "missoes"
	for i in 600:
		if mgr.loaded:
			break
		await get_tree().process_frame
	_check("npcs: identidades lidas", mgr.loaded and mgr.total_defs > 0 and mgr.villages.size() > 0,
		"%d npcs, %d vilas" % [mgr.total_defs, mgr.villages.size()])
	# casas de Brasa: cada NPC mora numa, o "home" é a porta, a casa é sólida
	var with_house := 0
	var door_ok := true
	for d in mgr.villages.get("brasa", {}).get("npcs", []):
		if d.building != "":
			with_house += 1
			door_ok = door_ok and d.places.home[0] == mgr.buildings[d.building].door
	_check("casas: NPCs de Brasa moram numa casa (home = porta)", with_house > 0 and door_ok, [with_house, mgr.buildings.size()])
	if not mgr.buildings.is_empty():
		var b0: Dictionary = mgr.buildings["brasa_b01"]
		_check("casas: corpo da casa é sólido e a porta é livre",
			not world.is_walkable(b0.base - Vector2(0, 24)) and world.is_walkable(b0.door), [b0.id, b0.base])
	# categorias: loja/serviços com placa; quem trabalha em loja entra nela
	var uses := {}
	for b in mgr.buildings.values():
		uses[b.use] = int(uses.get(b.use, 0)) + 1
	_check("construções: Brasa tem loja, estalagem e moradias", uses.has("shop") and uses.has("inn") and uses.has("house"), uses)
	var merchant: NpcDef = null
	for d in mgr.villages.get("brasa", {}).get("npcs", []):
		if d.role == "merchant":
			merchant = d
	if merchant:
		var shop: Dictionary = mgr.buildings.get(merchant.work_building, {})
		var bl := NpcRoutine.block_at("merchant", 10.0)
		_check("construções: mercador trabalha DENTRO da loja (entra pela porta)",
			shop.get("use", "") == "shop" and merchant.places.market[0] == shop.door and NpcRoutine.inside_for(merchant, bl)
			and merchant.id in mgr.building_inside(shop.id) and mgr.virtual_pos(merchant, 10.0) == null, [shop.get("id"), merchant.work_loc])
		_check("construções: mercador dorme em casa, não na loja", merchant.building != merchant.work_building
			and mgr.buildings[merchant.building].use in NpcManager.HOME_USES, merchant.building)
	var farm = GameData.world_manifest().get("villages", {}).get("brasa", {}).get("farm")
	_check("fazenda: campo cercado com porteira livre", farm is Dictionary and farm.plots.size() == 48
		and world.is_walkable(Vector2(farm.gate[0], farm.gate[1])) and world.is_walkable(Vector2(farm.gate[0], farm.gate[1] + 24))
		and not world.is_walkable(Vector2(farm.rect[0] + 8, farm.rect[1] + 8)), farm)
	for d in mgr.villages.get("brasa", {}).get("npcs", []):
		if d.role == "farmer":
			_check("fazenda: lavrador trabalha nos canteiros e mora na casa da roça",
				d.places.farm.size() == 48 and mgr.buildings[d.building].use in ["farmhouse", "house"], [d.places.farm.size(), mgr.buildings[d.building].use])
			break
	# portas e interior: entra pela porta, sala comum, sai pela soleira
	for i in 3:
		await get_tree().process_frame
	var all_doors := world.get_children().filter(func(c): return c is BuildingDoor and mgr.buildings.has(c.building_id))     # só as das casas das vilas
	# o resto testa em Brasa
	var doors := all_doors.filter(func(c): return mgr.buildings[c.building_id].village == "brasa")
	var mine_doors := world.get_children().filter(func(c): return c is BuildingDoor and c.building_id == "mina_velha")
	# encontro noturno: alvo de conversa ou não, às 21h a agenda leva Osvaldo e Lia à mina
	var q_snap: Dictionary = GameData.quests.duplicate(true)
	GameData.quests["sombras_mina"] = {"status": "active", "node": "investigar_mina", "actors": {}}
	var mina_p := WorldMove.point(Vector2(14168, 6078), 1)       # posições do mapa antigo
	var osv_t: Vector2 = mgr.spawn_target(mgr.def_of("brasa_osvaldo"), 22.13)
	var lia_t: Vector2 = mgr.spawn_target(mgr.def_of("brasa_villager_lia"), 22.13)
	_check("mina: encontro das 21h põe Osvaldo e Lia na mina",
		osv_t.distance_to(mina_p) < 60.0 and lia_t.distance_to(mina_p) < 60.0, [osv_t, lia_t])
	GameData.quests = q_snap
	_check("mina: boca tem porta, fechada até forçar", mine_doors.size() == 1 and str(mine_doors[0].lock.call()) == "Melhor não entrar aqui ainda.", mine_doors.size())
	var pre_mine_pos := player.global_position
	if mine_doors.size() == 1:
		GameData.world_flags["mina_portao_aberto"] = true
		world.enter_building.call_deferred("mina_velha")
		await get_tree().create_timer(0.1).timeout
		for i in 100:
			if world.interior and not world._entering:
				break
			await get_tree().create_timer(0.05).timeout
		var mi = world.interior
		_check("mina: interior escuro com corredores", mi is MineInterior and mi.size.x > 1000 and world.get_node("CanvasModulate").color.v < 0.05, mi)
		if mi:
			var tags_bak: Dictionary = GameData.player_tags.duplicate(true)
			GameData.player_tags.erase("found_point:monolito_mina")
			var hints: PointHints = world.hud.get_node("PointHints")
			hints.refresh()
			var seen: Array = hints._near.map(func(q): return q.id)
			var mono: Vector2 = mi.spot_pos("fundo")
			var on_edge: Vector2 = hints.edge_point(hints.size / 2.0, hints.size / 2.0 + (mono - player.global_position) * 100.0)
			var back := player.global_position
			player.global_position = mono + Vector2(0, 40)
			hints.refresh()
			_check("guia: mancha aponta o monólito desde a entrada e para depois de achado", seen == ["monolito_mina"]
				and Rect2(Vector2.ZERO, hints.size).grow(0.5).has_point(on_edge) and on_edge.x > hints.size.x / 2.0
				and hints._near.is_empty() and PlayerLog.has_tag("found_point:monolito_mina"), [seen, on_edge, hints.size])
			var cap: Caption = world.hud.get_node("Caption")
			var rock: Node2D = mi.get_children().filter(func(c): return c is Node2D)[0]
			player.global_position = rock.global_position
			cap._queue.clear()
			Caption.say("Fala da pedra 1", "objeto", rock, 120.0)
			Caption.say("Fala da pedra 2", "objeto", rock, 120.0)
			await get_tree().create_timer(0.4).timeout
			var heard := _caption_has(world, "objeto") and rock.find_children("*", "SpeechBubble", true, false).is_empty()
			player.global_position = rock.global_position + Vector2(400, 0)
			await get_tree().create_timer(0.8).timeout
			_check("legenda: objeto fala no rodapé e cala quando o jogador se afasta", heard and not _caption_has(world, "objeto"),
				[heard, cap._now, cap._queue])
			player.global_position = back
			GameData.player_tags = tags_bak
			var wt = mi.get_children().filter(func(c): return c is WallTorch)
			var had_shield: int = player.equipped("shield")
			player.unequip("shield")
			var dark_before: bool = not player.has_light()
			if wt.size() == 1:
				wt[0].interact(player)
			await get_tree().create_timer(0.1).timeout
			_check("mina: tocha na entrada, pegar equipa e ilumina", wt.size() == 1 and dark_before and player.has_light() and mi._lamp.visible, [wt.size(), dark_before, player.has_light()])
			# duas mãos: tocha vai na do escudo, a arma fica; o corpo "com tocha" acha a mão "off"
			var sword_before := player.equipped("weapon")
			var swords := player._inventory_count(ItemConfig.ID.IRON_SWORD)
			player._set_inventory_count(ItemConfig.ID.IRON_SWORD, swords + 1)
			player.equip_item(ItemConfig.ID.IRON_SWORD)
			player.equip_item(ItemConfig.ID.TORCH)
			var dchr := SpriteLibrary.load_character("dude")
			var idl := dchr.frames.get_frame_count("idle_down")
			_check("idle: 3 quadros (alto, baixo, mais baixo, baixo) com mãos", idl == 4
				and dchr.frames.get_frame_texture("idle_down", 1) == dchr.frames.get_frame_texture("idle_down", 3)
				and (dchr.hands.get("main", {}).get("idle_down", []) as Array).size() == 4, idl)
			var both := SpriteLibrary.layer_ids_of(player.sprite)
			_check("mãos: tocha e espada juntas, tocha na mão off", "equip/espada_ferro_dude" in both and "held/tocha" in both
				and SpriteLibrary.load_character("held/tocha").hand == ItemConfig.hands_of(ItemConfig.ID.TORCH)[0] and player._chr.hands.has("off"), both)
			player.unequip("weapon")
			player._set_inventory_count(ItemConfig.ID.IRON_SWORD, swords)
			if sword_before != 0:
				player.equip_item(sword_before)
			player.unequip("shield")
			player._set_inventory_count(ItemConfig.ID.TORCH, 0)
			if had_shield != 0:
				player.equip_item(had_shield)
			GameData.world_flags.erase("mina_tocha_pega")
			world.exit_building.call_deferred()
			await get_tree().create_timer(0.1).timeout
			for i in 100:
				if world.interior == null and not world._entering:
					break
				await get_tree().create_timer(0.05).timeout
		GameData.world_flags.erase("mina_portao_aberto")
		player.global_position = pre_mine_pos      # sair da mina deixa o jogador lá; o resto testa na vila
	_check("interior: toda construção tem porta", all_doors.size() == mgr.buildings.size() and doors.size() > 0, [all_doors.size(), mgr.buildings.size()])
	if not doors.is_empty():
		var door0: BuildingDoor = doors[0]
		for dd in doors:
			if dd.use == "shop" and door0.use != "shop":   # a 1ª loja
				door0 = dd
		world.day_night.set_hour(10.0)
		var back_pos := player.global_position
		player.global_position = door0.global_position + Vector2(0, 4)
		player.global_position = door0.global_position + Vector2(0, 4)
		world.streamer.update_now()
		for i in 3:
			await get_tree().process_frame
		var house: PackSprite = world.house_node(mgr.buildings[door0.building_id].base)
		world.enter_building.call_deferred(door0.building_id)
		await get_tree().create_timer(0.1).timeout
		_check("interior: a porta abre quando alguém entra", house != null and house.door_open(), house)
		for i in 300:
			if world.is_in_interior() and not world._entering:
				break
			await get_tree().process_frame
		var inside_ok: bool = world.is_in_interior() and world.interior.rect().grow(4).has_point(player.global_position) \
			and not world.streamer.is_in_group(ChunkStreamer.GROUP) and world.outside_position() == door0.global_position \
			and not world.work_spots.visible and player.is_physics_processing()
		_check("interior: entra pela porta (sala comum, mundo pausado)", inside_ok, [player.global_position, world.outside_position()])
		var who: Array = world.interior.people().map(func(n): return n.def.role)
		var room_ok: bool = "merchant" in who
		for n in world.interior.people():
			room_ok = room_ok and n.visible and world.interior.rect().has_point(n.global_position)
		_check("interior: quem está na construção aparece dentro (mercador na loja)", room_ok, who)
		await _check_shopkeepers(world, mgr, player)
		GameData.capture_from(player)
		_check("interior: save lá dentro guarda a porta", Vector2(GameData.player_x, GameData.player_y) == door0.global_position, [GameData.player_x, GameData.player_y])
		await world.exit_building()
		_check("interior: sai pela porta e o mundo volta", not world.is_in_interior() and player.global_position.distance_to(door0.global_position) < 8.0
			and world.streamer.is_in_group(ChunkStreamer.GROUP) and world.work_spots.visible and player.modulate.a > 0.99, player.global_position - door0.global_position)
		player.global_position = back_pos
	_check_rooms(world, mgr)
	# continuidade: quem acabou de sair de casa/loja (sem nó aqui fora, ex.: o
	# jogador estava dentro) nasce na porta, não direto no destino da rotina
	var ex_ok := false
	var ex_info := []
	for vd in mgr.villages.get("brasa", {}).get("npcs", []):
		if vd.building == "" or ex_ok:
			continue
		var bl: Array = NpcRoutine.blocks(vd.role)
		for b in bl:
			var start := float(b.from)
			var prev := mgr.block_for(vd, fposmod(start - 0.01, 24.0))
			var cur := mgr.block_for(vd, fposmod(start + 0.05, 24.0))
			if not NpcRoutine.inside_for(vd, prev) or NpcRoutine.inside_for(vd, cur) or cur.get("from") != b.from:
				continue
			var hh := fposmod(start + 0.1, 24.0)          # 0,1 h = 2 s reais
			var exr: Dictionary = mgr.recent_exit(vd, hh)
			var exl: Dictionary = mgr.recent_exit(vd, fposmod(start + 3.0, 24.0))
			if exr.is_empty():
				ex_info = [vd.id, b.id, "sem saída"]
				break
			var ne: VillagerNpc = mgr._make_spawn(vd)
			ne.come_out_from(str(exr.building), exr.door, float(exr.elapsed))
			var dist: float = ne.position.distance_to(exr.door)
			ex_info = [vd.id, b.id, dist, exr.elapsed]
			ex_ok = exl.is_empty() and dist < 90.0 and not ne.inside and ne.visible
			ne.queue_free()
			break
	_check("continuidade: saiu de casa há pouco nasce perto da porta", ex_ok, ex_info)
	var dn = world.day_night
	dn.set_hour(10.0)
	player.global_position = mgr.villages["brasa"].center + Vector2(0, 72)     # na praça, onde há gente de dia
	# sem quadros no meio: mede onde eles aparecem (andando, dois podem se cruzar)
	for i in 12:
		mgr.refresh_now()
	var n := mgr.npcs.size()
	_check("npcs: aparecem perto do jogador (com teto)", n > 0 and n <= NpcManager.MAX_ACTIVE, n)
	var close := 0
	var keys := mgr.npcs.keys().filter(func(k): return not mgr.npcs[k].inside and mgr.npcs[k].mover.solid)   # dentro de casa ou passando pela porta não é corpo
	for i in keys.size():
		for j in range(i + 1, keys.size()):
			if mgr.npcs[keys[i]].global_position.distance_to(mgr.npcs[keys[j]].global_position) < 8.0:
				close += 1
	_check("npcs: não nascem um em cima do outro", close == 0, close)
	# a grade de caminhos é montada aos poucos depois de um salto do jogador: espera ela chegar
	for i in 600:
		if world.nav.ready_at(player.global_position):
			break
		await get_tree().process_frame
	keys = keys.filter(func(k): return mgr.npcs.has(k) and not mgr.npcs[k].inside and mgr.npcs[k].mover.solid and not mgr.npcs[k]._no_balcao())
	if keys.size() >= 2:
		var a: VillagerNpc = mgr.npcs[keys[0]]
		var b: VillagerNpc = mgr.npcs[keys[1]]
		var old_a := a.global_position
		var old_b := b.global_position
		a.global_position = player.global_position
		b.global_position = player.global_position
		# colados: sai andando (um passo, sem teleporte) para longe do outro (NavAgent.unstack)
		a._path = PackedVector2Array()
		var sep_ok := a.mover.unstack()
		var p0 := a.global_position
		a.mover.follow(1.0 / 60.0, VillagerNpc.SPEED)
		var moved := a.global_position
		_check("npcs: separação desfaz sobreposição andando", sep_ok and moved.distance_to(b.global_position) > 0.1 and moved.distance_to(p0) <= VillagerNpc.SPEED / 60.0 + 0.01,
			[sep_ok, moved - b.global_position, [a, b].map(func(x): return [x.def.id, x.current_action(), x._no_balcao(), x.mover.active(), x.mover.yields, x.fight_target, x.mover.nav != null]),
			a.nav.near(player.global_position, 40.0).map(func(o): return [o.id, o.pos() - player.global_position, o.radius])])
		a._path = PackedVector2Array()
		a.global_position = old_a
		b.global_position = old_b
		# dois parados no mesmo ponto: se separam e param (sem vai-e-volta)
		var pa := a.global_position
		var pb := b.global_position
		var spot := player.global_position + Vector2(0, 60)
		for x in [a, b]:
			x._path = PackedVector2Array()
			x._goal = spot
			x._act_left = 30.0
			x.talking = false
			x._scan_left = 999.0   # só a separação (sem fugir de monstro perto)
			x._flee_left = 0.0
		a.global_position = spot
		b.global_position = spot + Vector2(3, 0)
		var flips := 0
		var last_dx := 0.0
		var prev := a.global_position
		for f in 240:
			a._process(1.0 / 60.0)
			b._process(1.0 / 60.0)
			var dx := a.global_position.x - prev.x
			if dx * last_dx < 0.0:
				flips += 1
			if absf(dx) > 0.001:
				last_dx = dx
			prev = a.global_position
		var sep := a.global_position.distance_to(b.global_position)
		_check("npcs: parados no mesmo ponto se separam sem oscilar", sep >= NpcManager.NPC_RADIUS - 4.0 and flips <= 2, [sep, flips])
		# de frente um para o outro: os dois passam (sem andar em círculo).
		# Trecho reto e livre (sem casa/placa/outro NPC no meio)
		var lane := _open_lane(a.nav, player.global_position, mgr.npcs, [a, b])
		spot = lane
		var l := spot + Vector2(-70, 0)
		var r := spot + Vector2(70, 0)
		a.global_position = l
		b.global_position = r
		a._path = PackedVector2Array([r]); a._goal = r
		b._path = PackedVector2Array([l]); b._goal = l
		a.mover._detours = 0; b.mover._detours = 0
		var walked := 0.0
		var pa0 := a.global_position
		# tremido: trocas de animação (direção ou andar/parado) por segundo
		var seq := {a: [], b: []}
		var last_anim := {a: a.sprite.animation, b: b.sprite.animation}
		for f in 600:
			a._process(1.0 / 60.0)
			b._process(1.0 / 60.0)
			for x in [a, b]:
				if x.sprite.animation != last_anim[x]:
					last_anim[x] = x.sprite.animation
					seq[x].append("%d:%s" % [f, x.sprite.animation])
			walked += a.global_position.distance_to(pa0)
			pa0 = a.global_position
			if a._path.is_empty() and b._path.is_empty():
				break
		_check("npcs: de frente passam um pelo outro (sem círculo)",
			a.global_position.distance_to(r) < 30.0 and b.global_position.distance_to(l) < 30.0 and walked < 140.0 * 1.8,
			[a.global_position.distance_to(r), b.global_position.distance_to(l), walked])
		var worst_flick := maxi(_tremidas(seq[a]), _tremidas(seq[b]))
		_check("npcs: ao se cruzarem não tremem (animação que vai e volta em 1 s)", worst_flick <= 1, [worst_flick, seq[a], seq[b]])
		b.global_position = pb                 # só os dois no vão
		_vao_jogador(a, player, lane)
		# em cruz (um na horizontal, outro na vertical, chegam juntos ao meio):
		# um refaz o caminho em volta do outro; nunca se encostam nem tremem
		var cross_ok := false
		var cross := spot
		for tries in 400:
			var c := player.global_position + Vector2(randf_range(-400, 400), randf_range(-400, 400))
			var free := true
			for k in 13:
				for d in [Vector2(-72 + k * 12, 0), Vector2(0, -72 + k * 12)]:
					for s in [-24, 0, 24]:
						var q: Vector2 = c + d + (Vector2(0, s) if d.y == 0 else Vector2(s, 0))
						if not a.nav.walkable(q):
							free = false
			for id in mgr.npcs:
				var o2 = mgr.npcs[id]
				if o2 != a and o2 != b and o2.global_position.distance_to(c) < 140:
					free = false
			if free:
				cross = c
				cross_ok = true
				break
		if cross_ok:
			for x in [a, b]:
				x._wait_left = 0.0
				x.mover._scan_t = 0.0
				x.mover._detours = 0
				x._stepping_aside = false
				x._heading = Vector2.ZERO
			a.global_position = cross + Vector2(-64, 0)
			b.global_position = cross + Vector2(0, -64)
			a._path = PackedVector2Array([cross + Vector2(64, 0)]); a._goal = cross + Vector2(64, 0)
			b._path = PackedVector2Array([cross + Vector2(0, 64)]); b._goal = cross + Vector2(0, 64)
			var closest := INF
			var cch := {a: [], b: []}
			var cseq := []
			var clast := {a: a.sprite.animation, b: b.sprite.animation}
			for f in 600:
				a._process(1.0 / 60.0)
				b._process(1.0 / 60.0)
				closest = minf(closest, a.global_position.distance_to(b.global_position))
				for x in [a, b]:
					if x.sprite.animation != clast[x]:
						clast[x] = x.sprite.animation
						cch[x].append("%d:%s" % [f, x.sprite.animation])
						cseq.append("%s%d:%s" % ["a" if x == a else "b", f, x.sprite.animation])
				if a._path.is_empty() and b._path.is_empty():
					break
			var cflick := maxi(_tremidas(cch[a]), _tremidas(cch[b]))
			_check("npcs: em cruz chegam sem se encostar e sem tremer",
				a.global_position.distance_to(cross + Vector2(64, 0)) < 30.0 and b.global_position.distance_to(cross + Vector2(0, 64)) < 30.0
					and closest >= NpcManager.NPC_RADIUS - 2.0 and cflick <= 1,
				[a.global_position.distance_to(cross + Vector2(64, 0)), b.global_position.distance_to(cross + Vector2(0, 64)), closest, cflick, cseq])
		# porta: entra subindo e sumindo (animação), depois fica dentro
		var vis0 := a.visible
		a._go_inside()
		var mid_ok: bool = a._door_busy and a.visible and not a.inside
		mgr.set_process(false)          # senão ele recolhe quem entrou em casa, e o teste ainda usa os dois
		await get_tree().create_timer(VillagerNpc.DOOR_TIME + 0.1).timeout
		mgr.set_process(true)
		_check("npcs: entram pela porta com animação", vis0 and mid_ok and a.inside and not a.visible and a.modulate.a > 0.99, [mid_ok, a.inside, a.visible])
		a.inside = false
		a._apply_inside()
		# parado no caminho: abre passagem para quem vem
		a.global_position = l
		b.global_position = spot
		b._path = PackedVector2Array(); b._goal = spot; b._act_left = 30.0; b.mover.make_way_cd = 0.0
		a._path = PackedVector2Array([r]); a._goal = r
		for f in 600:
			a._process(1.0 / 60.0)
			b._process(1.0 / 60.0)
			if a._path.is_empty():
				break
		_check("npcs: quem está parado no caminho abre passagem", a.global_position.distance_to(r) < 30.0, a.global_position.distance_to(r))
		# colado em outro, parado: sai ANDANDO (caminho + animação), não é empurrado
		a._path = PackedVector2Array(); a._goal = spot; a.global_position = spot
		b._path = PackedVector2Array(); b._goal = spot + Vector2(3, 0); b.global_position = spot + Vector2(3, 0)
		var p_before := a.global_position
		a._unstack(1.0 / 60.0)
		var walks_off: bool = not a._path.is_empty() and a.global_position == p_before
		var max_gap := 0.0
		for f in 120:
			a._process(1.0 / 60.0)
			b._process(1.0 / 60.0)
			max_gap = maxf(max_gap, a.global_position.distance_to(b.global_position))
		_check("npcs: colado em outro sai andando, sem deslizar", walks_off and max_gap >= NpcManager.NPC_RADIUS * 0.75,
			[walks_off, max_gap])
		a.global_position = pa
		b.global_position = pb
		# combate: jogador bate num NPC -> ele perde vida, guardas ficam hostis
		var log0 := GameData.world_log.size()
		var hp0: float = a.state.health
		var rel0: int = a.state.relation_to_player
		a._hurt_left = 0.0
		a.take_hit(5.0, player)
		_check("combate: NPC toma dano do jogador", a.state.health < hp0 and a.state.relation_to_player < rel0, a.state.health)
		var g := VillagerNpc.new()
		var gd := NpcDef.new()
		gd.id = "test_guard"
		gd.role = "guard"
		gd.village = a.def.village
		gd.display_name = "Guarda"
		gd.role_label = "Guarda"
		g.def = gd
		g.state = NpcState.new()
		g.manager = mgr
		g.position = player.global_position + Vector2(40, 0)
		mgr._npc_root.add_child(g)
		for c in mgr.crimes:
			c.until = 0   # testemunha denunciou
		mgr._update_crimes()
		_check("combate: guarda fica hostil depois da denúncia", mgr.player_hostile_to(g), mgr._hostile_village)
		var php: float = player.health
		player.is_noc = false
		g._engage(player)
		g._fight_home = g.position
		g.position = player.global_position + Vector2(10, 0)
		g._hit_cd = 0.0
		g._guard_step(0.016)
		_check("combate: guarda bate no jogador", player.health < php, player.health)
		player.health = php
		mgr._hostile_until = 0
		# monstro vê NPC quando o jogador está longe
		var ens := get_tree().get_nodes_in_group("enemies").filter(func(x): return is_instance_valid(x) and not x.is_dead and x.bando == null)
		if ens.size() > 0:
			var en: Enemy = ens[0]
			var ep := en.global_position
			var pp := player.global_position
			var zonas := en.areas
			en.areas = null      # o NPC está na vila, área segura: aqui só se olha o instinto
			player.global_position = a.global_position + Vector2(5000, 0)
			en.global_position = a.global_position + Vector2(30, 0)
			var tg = en._pick_target()
			_check("combate: monstro mira NPC perto", tg is VillagerNpc and tg.global_position.distance_to(en.global_position) <= 31.0, tg)
			en.areas = zonas
			en.global_position = ep
			player.global_position = pp
		g.state.npc_id = "test_guard"
		g._hurt_left = 0.0
		g.take_hit(9999.0, player)
		_check("combate: NPC morto fica morto no save", not bool(GameData.npc_states.get("test_guard", {}).get("alive", true)), GameData.npc_states.get("test_guard", {}))
		GameData.npc_states.erase("test_guard")
		mgr.crimes.clear()
		mgr._hostile_until = 0
		g.queue_free()
		a.state.health = hp0
		a.state.relation_to_player = rel0
		# crime estilo GTA: só conta quando alguém denuncia
		var vid := a.def.village
		var role0 := a.def.role
		a.def.role = "farmer"   # testemunha civil
		GameData.village_rep[vid] = 0
		mgr.crimes.clear()
		mgr._hostile_until = 0
		_check("crime: sem testemunha não existe", mgr.commit_crime(null, "hit_npc", a.global_position + Vector2(9000, 0)) == "unseen" and NpcManager.rep_of(vid) == 0, "")
		mgr.crimes.clear()
		mgr.commit_crime(a, "hit_npc", a.global_position, [a])
		_check("crime: testemunha civil ainda não denunciou", NpcManager.rep_of(vid) == 0 and mgr.crimes.size() == 1, NpcManager.rep_of(vid))
		a.state.health = 0.0
		mgr._update_crimes()
		_check("crime: testemunha calada, sem denúncia", mgr.crimes.is_empty() and NpcManager.rep_of(vid) == 0, mgr.crimes.size())
		a.state.health = hp0
		mgr.commit_crime(a, "steal_caught", a.global_position, [a])
		mgr.crimes[0].until = 0
		mgr._update_crimes()
		_check("crime: denúncia baixa reputação e liga guardas", NpcManager.rep_of(vid) < 0 and mgr._hostile_until > 0, NpcManager.rep_of(vid))
		var r0 := NpcManager.rep_of(vid)
		mgr._hostile_until = 0
		mgr.commit_crime(a, "hit_npc", a.global_position, [g])
		_check("crime: guarda que vê denuncia na hora", NpcManager.rep_of(vid) < r0 and mgr.crimes.is_empty(), NpcManager.rep_of(vid))
		a.state.flags.erase("robbed_day")
		_check("roubo: pego em flagrante", mgr.try_steal(a, 0.99) == "caught", "")
		_check("roubo: um por dia", mgr.try_steal(a, 0.0) == "", "")
		mgr.crimes.clear()
		var r1 := NpcManager.rep_of(vid)
		mgr.on_saved_npc(a)
		_check("reputação: salvar NPC sobe", NpcManager.rep_of(vid) > r1, NpcManager.rep_of(vid))
		mgr._hostile_until = 0
		GameData.village_rep[vid] = -80
		_check("reputação: vila odiada, guarda ataca ao ver", mgr.player_hostile_to(g) if is_instance_valid(g) else true, NpcManager.rep_of(vid))
		_check("reputação: ctx tem rep", str(mgr.context(a).get("rep", "")) == "hated", mgr.context(a).get("rep", ""))
		# visão: parede no meio bloqueia; gente no meio não
		var eye_to := a.global_position + Vector2(90, 0)
		a.direction = "right"
		var wall := StaticBody2D.new()
		var wcs := CollisionShape2D.new()
		var wr := RectangleShape2D.new()
		wr.size = Vector2(16, 60)
		wcs.shape = wr
		wall.add_child(wcs)
		wall.global_position = a.global_position + Vector2(45, -14)
		world.add_child(wall)
		await get_tree().physics_frame
		await get_tree().physics_frame
		_check("visão: parede bloqueia testemunha", not mgr.sees(a, eye_to, 150.0), "")
		wall.queue_free()
		await get_tree().physics_frame
		await get_tree().physics_frame
		_check("visão: sem parede vê", mgr.sees(a, eye_to, 150.0) or not mgr.line_clear(a.global_position + NpcManager.EYE, eye_to + NpcManager.EYE), "")
		a.direction = "left"
		_check("visão: de costas não vê longe", not mgr.sees(a, eye_to, 150.0), "")
		# vila em alarme: todos herdam (rival, assustado) e ninguém conversa
		GameData.village_rep[vid] = 0
		mgr._hostile_village = vid
		mgr._hostile_until = Time.get_ticks_msec() + 60000
		var cx: Dictionary = mgr.context(a)
		_check("vila em alarme: morador herda hostilidade", mgr.village_mood(vid) == "alarm" and cx.relation == "rival" and cx.mood == "scared", [cx.relation, cx.mood])
		a.talking = false
		mgr.talk(a)
		_check("vila em alarme: não abre conversa", not mgr.dialogue.is_open(), "")
		mgr._hostile_until = 0
		GameData.village_rep[vid] = -30
		_check("reputação desconfiada: vila fica 'wary'", mgr.village_mood(vid) == "wary", mgr.village_mood(vid))
		var hud = get_tree().get_first_node_in_group("npc_manager").get_parent().get_node_or_null("HUD")
		if hud and hud.get("_rep_panel"):
			hud._rep_key = ""
			hud._update_rep()
			var rp: Control = hud._rep_panel
			var vin := WorldMemory.place_at(hud.player.global_position)
			_check("HUD: ícone de reputação na vila", (not rp.visible) if str(vin.kind) in ["region", "wild"] else (rp.visible and hud._rep_icon.texture != null and str(rp.tooltip_text).contains("(")), [vin.kind, rp.visible, rp.tooltip_text])
		_check("HUD: tooltip odiado", hud.rep_tooltip("Brasa", -70, "alarm").contains("Odiado") and hud.rep_tooltip("Brasa", -70, "alarm").contains("ALARME"), "")
		GameData.village_rep[vid] = 0
		a.def.role = role0
		GameData.world_log.resize(log0)   # não deixa crimes de teste na memória
		GameData.village_rep[vid] = 0
		a.state.flags.erase("robbed_day")
		a.state.health = hp0
		a.state.relation_to_player = rel0
		mgr._hostile_until = 0
	var farmer: NpcDef = null
	for vid in mgr.villages:
		for d in mgr.villages[vid].npcs:
			if d.role == "farmer":
				farmer = d
				break
		if farmer:
			break
	if farmer:
		# sem casa (vila sem construções) ele fica do lado de fora, nunca "em lugar nenhum"
		_check("npcs: rotina (lavrador dorme em casa às 23h)", (mgr.virtual_pos(farmer, 23.0) == null) == (farmer.building != "") and mgr.virtual_pos(farmer, 9.0) != null, farmer.building)
	if n == 0:
		return
	var npc: VillagerNpc = mgr.npcs[keys[0]]
	_check("npcs: corpo com animações", npc.sprite.sprite_frames != null and npc.sprite.sprite_frames.has_animation("idle_down"), npc.body_id)
	# grade única: NPC anda na mesma grade dos inimigos, e o desvio do trecho de outro NPC é custo
	var gnav: NavService = world.nav
	_check("npcs: caminham na grade global (NavService)", npc.nav == gnav and gnav.covers(npc.global_position), npc.nav)
	if gnav.covers(npc.global_position):
		var a0 := gnav.nearest_free(npc.global_position)
		var b0 := gnav.nearest_free(a0 + Vector2(160, 0))
		var p0 := gnav.path(a0, b0)
		var mid := gnav.cell_of(a0.lerp(b0, 0.5))
		var avoid := {}
		for dy in range(-2, 3):
			avoid[mid + Vector2i(0, dy)] = 20.0
		var p1 := gnav.path_avoiding(a0, b0, avoid)
		var crosses := false
		var prev := a0
		for q in p1:
			crosses = crosses or gnav._crosses(prev, q, avoid)
			prev = q
		_check("npcs: desvio do trecho de outro NPC (custo na grade global)", not p0.is_empty() and not p1.is_empty() and (not crosses or p1 == p0), [p0.size(), p1.size(), crosses])
	var npc_pos := npc.global_position
	npc.global_position = player.global_position + Vector2(0, -280)
	npc.bubble.say("Teste de balão perto da borda.", 3.0)
	var bubble_rect := npc.bubble.screen_rect()
	var viewport_rect := get_viewport().get_visible_rect()
	_check("balão: fica dentro da tela", viewport_rect.encloses(bubble_rect), bubble_rect)
	_check("balão: tamanho acompanha o texto",
		bubble_rect.size.x <= 260.0 and bubble_rect.size.y <= 100.0,
		bubble_rect.size)
	npc.bubble.hide_now()
	npc.global_position = npc_pos
	_mudo = not _quer("missoes")
	if _mudo:
		_mudo = false
		return
	# Estado limpo para exercitar as regras sem depender de conteúdo de um save.
	npc.state.relation_to_player = 0
	npc.state.trust = 0
	npc.state.talk_days = 0
	npc.state.asked.clear()
	npc.state.flags.erase("request")
	GameData.knows.clear()
	GameData.world_flags.clear()
	# ─── missões: árvore do curandeiro do começo ao fim ───
	# dados: tools/check_dados.py é a parte própria "dados" de tools/testes.py (levava 3 min dentro do Smoke)
	var qs: QuestSystem = world.quests
	var report_leader_def: NpcDef = mgr.leader_of("brasa")
	if report_leader_def:
		var quests_before_report: Dictionary = GameData.quests.duplicate(true)
		GameData.quests["t_defesa"] = {"status": "active", "node": "concluir",
			"actors": {"leader": report_leader_def.id}, "obj": {}}
		var report_leader := mgr.force_spawn(report_leader_def, player.global_position + Vector2(24, 0))
		var report_ids: Array = mgr.options_for(report_leader).map(func(t): return str(t.id))
		_check("missão: fala de entrega aparece na primeira conversa",
			not report_ids.is_empty() and report_ids[0] == "q_t_defesa_report", report_ids)
		GameData.quests = quests_before_report
	var old_role: String = npc.def.role
	var saved_npc := npc.state.to_dict()
	var saved_knows := GameData.knows.duplicate(true)
	npc.def.role = "healer"
	npc.state.trust = 1
	GameData.quests.clear()
	var qopts := mgr.options_for(npc).map(func(t): return str(t.id))
	_check("missão: curandeiro oferece conversa da missão", "q_pocao_preocupado" in qopts, qopts)
	var q1: Dictionary = mgr.run_topic(npc, "q_pocao_preocupado")
	var q2: Dictionary = mgr.run_topic(npc, "q_pocao_ajudar")
	var qst := QuestRules.state("t_curandeiro")
	_check("missão: começa na conversa e liga o ator",
		qst.get("status") == "active" and qst.node == "buscar" and qst.actors.get("curandeiro") == npc.def.id
		and "q_pocao_onde" in q2.next and q1.text != "", [q1, q2, qst])
	_check("missão: ingredientes postos no mundo", qst.spawns.size() == 8, qst.spawns.size())
	var onde: Dictionary = mgr.run_topic(npc, "q_pocao_onde")
	_check("missão: fala usa a direção do lugar", not onde.text.contains("{"), onde.text)
	player.collect_item(ItemConfig.ID.ERVA_LUAR, 3)
	player.collect_item(ItemConfig.ID.COGUMELO_AZUL, 2)
	qs.evaluate("t_curandeiro")
	_check("missão: coleta incompleta não avança", QuestRules.node("t_curandeiro") == "buscar")
	player.collect_item(ItemConfig.ID.FLOR_BRASA, 1)
	qs.evaluate("t_curandeiro")
	_check("missão: coleta completa avança para entregar", QuestRules.node("t_curandeiro") == "entregar", qst)
	var ent: Dictionary = mgr.run_topic(npc, "q_pocao_entregar")
	_check("missão: entrega tira os itens e abre escolha",
		player.item_count(ItemConfig.ID.ERVA_LUAR) == 0 and "q_pocao_ajudo" in ent.next, ent)
	mgr.run_topic(npc, "q_pocao_ajudo")
	_check("missão: ramo 'ajudar a preparar'", QuestRules.node("t_curandeiro") == "preparar")
	var early := mgr.options_for(npc).map(func(t): return str(t.id))
	_check("missão: poção ainda não pronta", "q_pocao_ainda" in early and not "q_pocao_pronta" in early, early)
	qst.node_since = QuestSystem.now_hours - 4.0
	qs.evaluate("t_curandeiro")
	var potions := player.item_count(ItemConfig.ID.HEALTH_POTION)
	var money := player.money
	mgr.run_topic(npc, "q_pocao_pronta")
	_check("missão: final aprendiz com recompensas",
		qst.status == "done" and qst.ending == "aprendiz" and player.item_count(ItemConfig.ID.HEALTH_POTION) == potions + 2
		and player.money == money + 15 and GameData.knows.has("receita_febre"), qst)
	# outro ramo: atalho com a poção de vida
	GameData.quests.clear()
	mgr.run_topic(npc, "q_pocao_ajudar")
	mgr.run_topic(npc, "q_pocao_vida")
	_check("missão: ramo poção de vida termina em 'paliativo'", QuestRules.state("t_curandeiro").get("ending") == "paliativo")
	# prazo: 48 h sem voltar falha
	GameData.quests.clear()
	mgr.run_topic(npc, "q_pocao_ajudar")
	QuestRules.state("t_curandeiro").node_since = QuestSystem.now_hours - 49.0
	qs.evaluate("t_curandeiro")
	_check("missão: prazo vencido falha", QuestRules.status("t_curandeiro") == "failed")
	var jr: QuestJournal = world.get_children().filter(func(c): return c is QuestJournal)[0]
	GameData.quests.clear()
	mgr.run_topic(npc, "q_pocao_ajudar")
	jr.open()
	_check("missão: diário abre e pausa", jr.is_open() and get_tree().paused)
	jr.close()
	_check("missão: diário fecha", not jr.is_open() and not get_tree().paused)
	NoteView.open(get_tree(), "Caderno", "Uma frase de teste que enche a página do caderno.\n\n".repeat(30), true)
	var nv: NoteView = get_tree().root.get_node("NoteView")
	_check("nota: caderno longo divide em páginas", get_tree().paused and nv._pages.size() > 1
		and nv._pages.all(func(sp): return sp.all(func(pg): return pg.size() <= Folha.FILEIRAS)), nv._pages.size())
	get_tree().paused = false
	nv.free()
	_check("legenda: texto comprido sai em pedaços inteiros", Array(Caption.pieces("Primeira frase curta. " + "Segunda frase, bem mais longa. ".repeat(6)))
		.all(func(x): return x.length() <= Caption.MAX_CHARS and x.ends_with(".")))
	qs.abandon("t_curandeiro")
	GameData.quests.clear()
	# gatilhos de mundo: achar o lugar inicia a missão sem explicar o motivo
	var saved_knows2 := GameData.knows.duplicate(true)
	var saved_pos := player.global_position
	GameData.knows.clear()
	player.global_position = WorldMove.point(Vector2(14168, 6088), 1)
	qs.check_triggers()
	var tst := QuestRules.state("sombras_mina")
	_check("gatilho: achar a mina inicia missão sem explicação",
		tst.get("status") == "active" and tst.get("node") == "mina_encontrada"
		and qs.is_unknown("sombras_mina") and qs.display_title("sombras_mina") == "A mina velha", tst)
	qs.check_triggers()
	_check("gatilho: não reinicia com a missão ativa", QuestRules.node("sombras_mina") == "mina_encontrada")
	# mina velha: monte no mapa, mancha no rio enquanto não for fechada
	var mine: MineSite = world.get_node_or_null("MineSite")
	var gm: ShaderMaterial = (world.get("streamer") as ChunkStreamer).ground_material
	_check("mina: local existe e mancha ativa", mine != null and MineSite.river_stained()
		and is_equal_approx(float(gm.get_shader_parameter("stain_amount")), 1.0)
		and gm.get_shader_parameter("stain_mask") != null)
	# o monte vem do gerador (gen_continent.py lê mina.json): tiles sólidos nos
	# chunks, sem árvore/objeto em cima, frente da boca livre; nenhum corpo à parte
	var mm := MineSite.meta()
	var wd: WorldData = (world.get("streamer") as ChunkStreamer).data
	var files := wd.open_files()
	var info_at := func(p: Vector2) -> int:
		var c := Vector2i((p / float(wd.chunk_px())).floor())
		var t := Vector2i((p / float(wd.tile_size)).floor()) - c * wd.chunk_size
		return int(wd.read_chunk(c, files).info[t.y * wd.chunk_size + t.x])
	var big: Array = mm.solid[0]
	for r in mm.solid:
		if r[2] * r[3] > big[2] * big[3]:
			big = r
	var mid := Vector2(mm.origin[0] + big[0] + big[2] / 2.0, mm.origin[1] + big[1] + big[3] / 2.0)
	var front := Vector2(mm.hole[0], mm.hole[1] + 32)
	var clear := Rect2(mm.clear[0], mm.clear[1], mm.clear[2], mm.clear[3])
	var on_top := 0
	for cy in range(int(clear.position.y) / wd.chunk_px(), int(clear.end.y) / wd.chunk_px() + 1):
		for cx in range(int(clear.position.x) / wd.chunk_px(), int(clear.end.x) / wd.chunk_px() + 1):
			for o in wd.read_chunk(Vector2i(cx, cy), files).objects:
				if o.kind in ["tree", "prop"] and clear.has_point(o.position):
					on_top += 1
	_check("mina: monte sólido nos chunks, sem árvore em cima, boca alcançável",
		info_at.call(mid) & WorldData.INFO_SOLID != 0 and info_at.call(front) & WorldData.INFO_SOLID == 0
		and on_top == 0 and mine.find_children("*", "StaticBody2D", true, false).is_empty(),
		[mid, front, on_top])
	var mq: Dictionary = GameData.quests["sombras_mina"].duplicate(true)
	var mflags: Dictionary = GameData.world_flags.duplicate()
	var mnodes: Dictionary = QuestDB.get_quest("sombras_mina").nodes
	GameData.world_flags.merge(mnodes.mina_vendida.rewards.world_flag, true)   # o que o JSON grava
	qs.changed.emit("sombras_mina")
	_check("mina: vendida a Osvaldo, mancha fica", MineSite.river_stained() and mine._amount == 1.0)
	GameData.world_flags.merge(mnodes.mina_selada.rewards.world_flag, true)
	qs.changed.emit("sombras_mina")
	mine._apply()
	_check("mina: fechada, mancha some e entrada tapada", not MineSite.river_stained()
		and mine._state == "selada" and mine._pieces.get_child(0).texture.resource_path.contains("pecas_selada"))
	GameData.quests["sombras_mina"] = mq
	GameData.world_flags = mflags
	mine._amount = 1.0
	mine._apply()
	# save antigo (goblins fora da mina, mortos) + JSON novo: o save guarda só o progresso
	var sy_bak: Dictionary = GameData.quests["sombras_mina"].duplicate(true)
	GameData.quests["sombras_mina"].merge({"status": "active", "node": "combate_mina",
		"path": ["combate_mina"], "interacts": [{"id": "livro_caixa", "done": true, "x": 1.0, "y": 1.0}],
		"enemies": [{"tag": "goblins_mina", "enemy": "goblin", "place": "mina", "left": 0, "x": 16756.0, "y": 8622.0}]}, true)
	qs._sync_with_data("sombras_mina")
	var sy: Dictionary = GameData.quests["sombras_mina"]
	var sy_g: Dictionary = sy.enemies.filter(func(e): return e.tag == "goblins_mina")[0]
	var sy_l: Dictionary = sy.interacts.filter(func(e): return e.id == "livro_caixa")[0]
	_check("missão: save antigo segue o JSON e guarda só o progresso",
		sy_g.bid == "mina_velha" and int(sy_g.left) == 0 and not sy_g.has("place")
		and sy_l.done and sy_l.bid == "mina_velha"
		and sy.enemies.any(func(e): return e.tag == "goblins_ponte" and int(e.left) == 3)
		and sy.interacts.any(func(e): return e.id == "caderno_mineiro"), sy.enemies)
	GameData.quests["sombras_mina"] = sy_bak
	# tags: ação especial fica na memória permanente, achável direto pela tag
	var tg_bak: Dictionary = GameData.player_tags.duplicate(true)
	PlayerLog.add("interact", {"id": "monolito_fluxo", "quest": "sombras_mina", "tags": ["monolito", "fluxo"]})
	for _i in PlayerLog.MAX_ENTRIES + 5:
		PlayerLog.add("walk", {"n": _i})
	_check("tags: monólito lembrado depois de o registro encher",
		PlayerLog.has_tag("monolito") and PlayerLog.has_tag("interact:monolito_fluxo")
		and int(PlayerLog.tag_info("fluxo").n) == 1
		and DialogueRules.check({"tag": ["monolito"]}, {"player_tags": GameData.player_tags})
		and not DialogueRules.check({"not_tag": ["monolito"]}, {"player_tags": GameData.player_tags}))
	GameData.player_tags = tg_bak
	# formato v3: agenda, desconfiado/notado, pensamento, "está ali"
	var sch_q: Dictionary = QuestDB._quests["sombras_mina"]
	var sch_qbak := sch_q.duplicate(true)
	var sch_sbak: Dictionary = GameData.quests["sombras_mina"].duplicate(true)
	var boca := WorldMove.point(Vector2(14168, 6040), 1)
	sch_q["schedules"] = [{"actor": "mercador", "from": 21, "to": 24, "x": boca.x, "y": boca.y,
		"offset": [-10, 0], "secret": true, "on_spotted": {"set": {"flagrado": 1}}}]
	sch_q["notices"] = [{"id": "teste_luz", "x": player.global_position.x, "y": player.global_position.y,
		"radius": 50, "text": "Parece que tem uma luz vindo daqui...", "fact": "teste_viu_luz"}]
	qs._sched_cache.clear()
	var sch_b: Dictionary = mgr.block_for(mgr.def_of("brasa_osvaldo"), 22.0)
	_check("agenda: Osvaldo vai à mina à noite", sch_b.has("quest") and bool(sch_b.secret)
		and (sch_b.points[0] as Vector2).distance_to(boca - Vector2(10, 0)) < 1.0, sch_b)
	_check("agenda: de dia segue a rotina", not mgr.block_for(mgr.def_of("brasa_osvaldo"), 10.0).has("quest"))
	# saída a tempo: longe, ele sai antes das 21h (o "from" do bloco vira a hora da saída)
	var osv_d: NpcDef = mgr.def_of("brasa_osvaldo")
	var osv_early := mgr.block_for(osv_d, 20.0)
	_check("agenda: sai cedo para chegar às 21h", osv_early.has("quest") and float(osv_early.from) < 20.0,
		osv_early.get("from"))
	var sch_npc: VillagerNpc = mgr._make_spawn(mgr.def_of("brasa_osvaldo"))
	var sch_snap := sch_npc.state.to_dict()
	sch_npc.block = sch_b
	mgr.spotted(sch_npc)
	_check("notado: grava, reage e roda on_spotted", mgr.spotted_in_block(sch_npc)
		and sch_npc.state.flags.has("spied_day") and str(PlayerLog.recent(1, "spotted")[0].get("d", {}).get("ref", "")) == "mercador"
		and int(QuestRules.state("sombras_mina").vars.get("flagrado", 0)) == 1)
	qs._update_notices()
	_check("pensamento: aparece ao chegar perto", "teste_luz" in QuestRules.state("sombras_mina").get("noticed", [])
		and player._think_bubble != null and player._think_bubble.showing())
	_check("onde está: direção", NpcManager.direction_word(Vector2(100, 0)) == "leste"
		and NpcManager.direction_word(Vector2(0, -100)) == "norte")
	var sch_clean := NpcState.from_dict(sch_snap)
	for k in sch_snap:
		sch_npc.state.set(k, sch_clean.get(k))
	mgr.commit(sch_npc.state)
	mgr.npcs.erase("brasa_osvaldo")
	sch_npc.queue_free()
	GameData.knows.erase("teste_viu_luz")
	QuestDB._quests["sombras_mina"] = sch_qbak
	GameData.quests["sombras_mina"] = sch_sbak
	qs._sched_cache.clear()
	var brida_def: NpcDef = mgr.def_of("brasa_brida")
	var brida: VillagerNpc = mgr.npcs.get("brasa_brida", null)
	var temp_brida := false
	if brida == null and brida_def:
		brida = mgr._make_spawn(brida_def)
		temp_brida = true
	if brida:
		var bsnap := brida.state.to_dict()
		var bopts := mgr.options_for(brida).map(func(t): return str(t.get("id", "")))
		var brep: Dictionary = mgr.run_topic(brida, "q_mina_encontrada")
		_check("gatilho: conversa explica o motivo e revela a missão",
			"q_mina_encontrada" in bopts and not qs.is_unknown("sombras_mina")
			and QuestRules.node("sombras_mina") in ["ouvir_brida", "investigar_mina"]
			and str(QuestRules.state("sombras_mina").get("actors", {}).get("guarda", "")) == "brasa_brida"
			and str(brep.get("text", "")) != "", [bopts, brep])
		var bclean := NpcState.from_dict(bsnap)
		for k in bsnap:
			brida.state.set(k, bclean.get(k))
		if temp_brida:
			brida.queue_free()
	else:
		_check("gatilho: guarda Brida disponível para explicar a mina", false, "brasa_brida")
	player.global_position = saved_pos
	GameData.knows = saved_knows2
	GameData.quests.clear()
	npc.def.role = old_role
	var restored := NpcState.from_dict(saved_npc)
	npc.state.relation_to_player = restored.relation_to_player
	npc.state.trust = restored.trust
	npc.state.asked = restored.asked
	npc.state.flags = restored.flags
	GameData.knows = saved_knows
	mgr.dialogue.open(npc)
	await get_tree().process_frame
	_check("conversa: abre sem pausar e mostra balão",
		mgr.dialogue.is_open() and npc.bubble.showing() and not get_tree().paused)
	mgr.apply_effects(npc, {"promete": "cerca"})
	var req = npc.state.flags.get("request")
	_check("conversa: promessa guarda o que falta trazer", req is Dictionary and int(req.item) > 0, req)
	if req is Dictionary:
		player.collect_item(int(req.item), int(req.qty))
		var money0 := player.money
		var delivered: Dictionary = mgr.run_topic(npc, "entregar")
		_check("conversa: entregar aumenta dinheiro", player.money > money0, delivered)
	var inline_opts: Array = mgr.options_for(npc, [{"label": "Desde quando?", "replies": [{"text": "Faz uma semana."}]}])
	_check("conversa: continuação escrita na própria fala",
		not inline_opts.is_empty() and mgr.topic_label(npc, inline_opts[0]) == "Desde quando?"
		and mgr.run_topic(npc, str(inline_opts[0].id)).text == "Faz uma semana.", inline_opts)
	GameData.knows.erase("x")
	mgr.apply_effects(npc, {"learn": "x"})
	_check("conversa: aprender fato", GameData.knows.has("x"), GameData.knows)
	# memória (matriz): quem sabe o nome não pergunta de novo
	var saved_flags: Dictionary = npc.state.flags.duplicate(true)
	var saved_days := npc.state.talk_days
	var saved_log: Array = GameData.world_log.duplicate(true)
	var saved_log_seq := GameData.world_log_seq
	npc.state.talk_days = 0
	npc.state.flags["knows_player_name"] = true
	var asked_again := []
	for i in 12:
		var o: Dictionary = mgr.flow.abre(npc)
		if NpcManager.asks_name(o.text):
			asked_again.append(o.text)
	_check("memória: sabe o nome e não pergunta quem é", asked_again.is_empty(), asked_again)
	npc.state.trust = 0
	npc.state.flags["introduced"] = false
	_check("memória: detecta pergunta de nome",
		NpcManager.asks_name("Não te conheço. Nome?") and NpcManager.asks_name("E você, quem é?")
		and not NpcManager.asks_name("Bom dia. Tá cedo, hein."))
	# A matriz global não é um diário de ações: dash, visita, dano comum e
	# conversa normal ficam fora dela. A conversa continua registrada no estado
	# individual do NPC (talk_days/flags/memory).
	var matrix_before := GameData.world_log.size()
	for noisy_type in ["dash", "visit", "npc_hurt", "talk", "ask"]:
		mgr.record_event(noisy_type, {}, npc.global_position)
	_check("matriz: ignora ações e conversas comuns", GameData.world_log.size() == matrix_before,
		GameData.world_log.slice(matrix_before))
	var plain_def: NpcDef = null
	for candidate in mgr._village(npc.def.village).npcs:
		if candidate.id != npc.def.id and candidate.role != "leader" and not mgr.is_key_person(candidate.id):
			plain_def = candidate
			break
	if plain_def:
		mgr.record_event("introduced", {"npc": plain_def.id}, npc.global_position, [plain_def.id])
		_check("matriz: conversa com NPC comum não vira notícia", GameData.world_log.size() == matrix_before)
	var key_def: NpcDef = mgr.leader_of(npc.def.village)
	if key_def:
		mgr.record_event("introduced", {"npc": key_def.id}, npc.global_position, [key_def.id])
		_check("matriz: conversa com pessoa chave vira notícia",
			GameData.world_log.any(func(e): return e.type == "introduced" and e.data.get("npc", "") == key_def.id))
	var rep_before := NpcManager.rep_of(npc.def.village)
	GameData.village_rep[npc.def.village] = -49
	mgr.add_rep(npc.def.village, "hit_npc")
	_check("matriz: registra quando a vila passa a odiar", GameData.world_log.any(func(e): return e.type == "hated"), GameData.world_log)
	GameData.village_rep[npc.def.village] = rep_before
	GameData.world_log.resize(matrix_before)
	GameData.world_log_seq = saved_log_seq
	# pilar 5: registro do jogador + diretor do mundo
	GameData.player_log.clear()
	PlayerLog.add("action", {"action": "fireball"})
	PlayerLog.add("action", {"action": "fireball"})
	_check("registro: ações repetidas viram uma entrada com contador",
		GameData.player_log.size() == 1 and int(GameData.player_log[0].get("x", 1)) == 2
		and PlayerLog.count("action:fireball") >= 2.0, GameData.player_log)
	var dir_node = get_tree().get_first_node_in_group("world").get_node_or_null("WorldDirector")
	_check("diretor: events.json lido", dir_node != null and not dir_node.events.is_empty())
	if dir_node:
		var vid0 := npc.def.village
		var today0: int = mgr.day_number()
		GameData.village_sim.erase(vid0)
		dir_node.sim_state(vid0, today0 - 3)
		var got: Array = dir_node.simulate(vid0, today0 - 2, today0, true)
		var got2: Array = dir_node.simulate(vid0, today0 - 2, today0, true)
		_check("diretor: simulação offline registra eventos e é determinística (seed)",
			got.size() == got2.size() and got.size() <= int(dir_node.cfg.max_total)
			and int(GameData.village_sim[vid0].last_day) == today0
			and got.all(func(r): return r.type == "world_event" and r.place == vid0),
			got.map(func(r): return r.data.event))
		_check("registro: eventos do mundo não entram no registro do jogador",
			GameData.player_log.all(func(e): return e.t != "world_event"))
		# pilar 5: morte com causa, visitante, bebê, roubo, comida, comentário
		var rng := RandomNumberGenerator.new()
		rng.seed = 7
		var vdefs: Array = mgr._village(vid0).npcs
		var vill: NpcDef = null
		var merch: NpcDef = null
		for d in vdefs:
			if d.role == "villager" and vill == null and not mgr.is_quest_essential(d.id):
				vill = d
			if d.role == "merchant" and merch == null:
				merch = d
		var cen: Vector2 = mgr._village(vid0).center
		if vill:
			var only := {"id": "npc_died", "roles": ["villager"], "effects": {"remove_actor": true}}
			for d in vdefs:
				var st0: NpcState = mgr.state(d.id)
				st0.flags.erase("injured_day")
				mgr.commit(st0)
			var r0: Dictionary = dir_node._apply(vid0, only, today0, rng, cen, false)
			_check("morte: sem causa ninguém morre", r0.is_empty() and mgr.state(vill.id).alive)
			var sv: NpcState = mgr.state(vill.id)
			sv.flags["injured_day"] = today0 - 1
			mgr.commit(sv)
			var r1: Dictionary = dir_node._apply(vid0, only, today0, rng, cen, false)
			_check("morte: ferido sem cura morre e vai para a matriz",
				not r1.is_empty() and bool(r1.data.get("dead", false)) and r1.data.actor == vill.id
				and not mgr.state(vill.id).alive and mgr._person_dead(vill.id), r1)
			sv.alive = true
			sv.health = 1.0
			sv.flags.erase("dead")
			sv.flags.erase("injured_day")
			mgr.commit(sv)
			var ld0: NpcDef = mgr.leader_of(vid0)
			if ld0:
				var r2: Dictionary = dir_node._apply(vid0, {"id": "npc_died", "roles": ["leader"], "effects": {"remove_actor": true}}, today0, rng, cen, true)
				_check("morte: líder é protegido (vira ferimento)", mgr.state(ld0.id).alive and bool(r2.data.get("injured", false)))
			var r3: Dictionary = dir_node._apply(vid0, {"id": "stranger_arrived", "roles": ["villager"], "effects": {"spawn_visitor": true}}, today0, rng, cen, false)
			var vis_id := str(r3.data.get("visitor", ""))
			_check("visitante: chega com rotina de morador", vis_id != "" and mgr.def_of(vis_id) != null
				and GameData.world_actors.has(vis_id) and not mgr.def_of(vis_id).places.is_empty(), r3.data)
			dir_node._prune_actors(vid0, today0 + dir_node.VISIT_DAYS + 1)
			_check("visitante: vai embora depois de alguns dias", not GameData.world_actors.has(vis_id) and mgr.def_of(vis_id) == null)
			var r4: Dictionary = dir_node._apply(vid0, {"id": "birth", "roles": ["villager"], "effects": {"add_actor": true}}, today0, rng, cen, false)
			var par := str(r4.data.get("actor", ""))
			_check("nascimento: bebê no registro e na família", r4.data.has("baby")
				and mgr.state(par).flags.get("newborn") is Dictionary and "nasceu" in dir_node.event_text(r4), r4.data)
			GameData.world_actors.erase(str(r4.data.get("baby", "")))
		if merch:
			dir_node._apply(vid0, {"id": "theft", "roles": ["merchant"], "effects": {"item_lost": true}}, today0, rng, cen, false)
			_check("roubo: mercador fica sem estoque", WorldDirector.no_stock(vid0, today0))
			GameData.village_sim[vid0].erase("no_stock_until")
		GameData.village_sim[vid0]["food"] = -4
		var hungry_p := NpcManager.sell_price(ItemConfig.ID.WHEAT, vid0)
		GameData.village_sim[vid0]["food"] = 4
		var plenty_p := NpcManager.sell_price(ItemConfig.ID.WHEAT, vid0)
		GameData.village_sim[vid0]["food"] = 0
		_check("comida: fome paga o dobro, fartura metade", hungry_p == 4 and plenty_p == 1, [hungry_p, plenty_p])
	# missões: qualquer ação do jogo cumpre objetivo; chefe criado pela missão; pista; título anônimo
	var qs2 = mgr.quests
	if qs2:
		QuestDB.all()
		QuestDB._quests["_t_super"] = {"id": "_t_super", "title": "Segredo", "tipo": "capitulo", "anonymous": true,
			"start_node": "a", "actors": {}, "nodes": {
				"a": {"title": "Algo estranho", "text": "x", "objectives": [
					{"id": "pega", "type": "pick", "item": "WOOD", "qty": 2},
					{"id": "fala", "type": "event", "event": "map_open"}], "next": [{"to": "b"}]},
				"b": {"title": "Chefe", "places": {"toca": {"x": mgr.player.global_position.x + 200, "y": mgr.player.global_position.y}},
					"on_enter": {"spawn_enemy": [{"enemy": "ogre", "qty": 1, "place": "toca", "tag": "chefe_t", "boss": true, "hp_mult": 2}]},
					"objectives": [{"id": "mata", "type": "boss", "tag": "chefe_t"}], "next": [{"to": "fim"}]},
				"fim": {"end": "success", "title": "Fim", "text": "ok"}}}
		qs2.set_hint("_t_super", "Procure alguém no posto.")
		_check("missão: pista guardada antes de começar", qs2.hint_for("_t_super") != "" and GameData.quest_hints.has("_t_super"))
		qs2.start("_t_super")
		_check("missão anônima: título ??? no nó inicial", qs2.display_title("_t_super") == "???")
		PlayerLog.add("got_item", {"item": ItemConfig.ID.WOOD}, 2.0)
		PlayerLog.add("map_open")
		qs2.evaluate("_t_super")
		_check("missão: pegar item e evento genérico cumprem objetivos e avançam",
			qs2.state("_t_super").node == "b" and qs2.display_title("_t_super") == "Segredo", qs2.state("_t_super").node)
		var boss: Node = null
		for en in get_tree().get_nodes_in_group("enemies"):
			if str(en.get_meta("quest_tag", "")) == "chefe_t":
				boss = en
		_check("missão: spawn_enemy cria o chefe no lugar", boss != null)
		qs2.on_event("kill", {"type": "ogre", "tag": "chefe_t", "boss": true, "by_player": true})
		_check("missão: matar o chefe marcado conclui a missão", qs2.status("_t_super") == "done", qs2.status("_t_super"))
		if boss:
			boss.queue_free()
		# interagir (fechar/subir/cavar): ponto da missão, animação, objetivo e troca de visual
		var pp: Vector2 = mgr.player.global_position
		QuestDB._quests["_t_int"] = {"id": "_t_int", "title": "Portão", "start_node": "a", "actors": {}, "nodes": {
			"a": {"title": "Feche", "text": "x",
				"on_enter": {"interact": [{"id": "portao", "x": pp.x + 20, "y": pp.y, "label": "Fechar", "anim": "plant"}]},
				"objectives": [{"id": "fecha", "type": "interact", "target": "portao"}], "next": [{"to": "fim"}]},
			"fim": {"end": "success", "title": "Fim", "text": "ok"}}}
		qs2.start("_t_int")
		var qi = qs2._interacts.get("_t_int:0")
		_check("interagir: ponto criado com rótulo do JSON", qi != null and qi.interact_label() == "Fechar")
		if qi:
			qi.work_done(mgr.player)
		qs2.evaluate("_t_int")
		_check("interagir: conclui objetivo e fica no save", qs2.status("_t_int") == "done" and bool(qs2.state("_t_int").interacts[0].get("done", false)), qs2.status("_t_int"))
		_check("interagir: entra no registro", PlayerLog.recent(5, "interact").size() > 0)
		if qi and is_instance_valid(qi):
			qi.queue_free()
		GameData.quests.erase("_t_int")
		QuestDB._quests.erase("_t_int")
		_check_espera_e_tipos(world, qs2)
		GameData.quests.erase("_t_super")
		GameData.quest_hints.erase("_t_super")
		QuestDB._quests.erase("_t_super")
	# plantação: semente escolhida, cresce, colhe produto e devolve sementes
	var plot: FarmPlot = null
	for f in get_tree().get_nodes_in_group("farm_tiles"):
		if f is FarmPlot and f.grow == 0:
			plot = f
			break
	if plot:
		var pl2: Player = mgr.player
		pl2.collect_item(ItemConfig.ID.SEED_NABO, 2)
		GameData.seed_choice = "nabo"
		var before := pl2.item_count(ItemConfig.ID.SEED_NABO)
		plot.work_done(pl2)
		var tufted := get_tree().get_nodes_in_group("farm_tiles").filter(func(f): return not f._tufts.is_empty()).size()
		_check("plantação: tufos de grama na borda do campo", tufted > 0, tufted)
		_check("plantação: planta a semente escolhida e gasta 1", plot.crop == "nabo" and plot.grow == 1 and pl2.item_count(ItemConfig.ID.SEED_NABO) == before - 1, plot.crop)
		_check("plantação: rótulo mostra a cultura", plot.interact_label().begins_with("Nabo"), plot.interact_label())
		var nab := pl2.item_count(ItemConfig.ID.NABO)
		plot.grow = 2
		plot.work_done(pl2)
		_check("plantação: colher dá o produto", pl2.item_count(ItemConfig.ID.NABO) > nab and plot.grow == 0)
		pl2.remove_item(ItemConfig.ID.NABO, pl2.item_count(ItemConfig.ID.NABO))
		pl2.remove_item(ItemConfig.ID.SEED_NABO, pl2.item_count(ItemConfig.ID.SEED_NABO))
		GameData.seed_choice = ""
	# rendição: guarda atrás do jogador + espaço -> escolta -> julgamento
	var jus = get_tree().get_first_node_in_group("justice")
	var ldr: NpcDef = mgr.leader_of(npc.def.village)
	_check("líder: toda vila com NPCs tem líder (prefeito/chefe/rei)",
		ldr != null and ldr.role == "leader" and ldr.role_label != "", ldr.role_label if ldr else "")
	var gdef: NpcDef = null
	for d in mgr._village(npc.def.village).npcs:
		if d.role == "guard":
			gdef = d
			break
	var gdefs: Array = []
	for d in mgr._village(npc.def.village).npcs:
		if d.role == "guard":
			gdefs.append(d)
	if gdefs.size() >= 2:
		# escolta: dois guardas mandados nascer no mesmo lugar nascem lado a lado e não se atravessam
		var home0: Vector2 = mgr.player.global_position
		var pp0 := _open_lane(mgr._nav_for(npc.def.village), home0, mgr.npcs, []) - Vector2(80, 0)
		mgr.player.global_position = pp0
		var ga: VillagerNpc = mgr.force_spawn(gdefs[0], pp0 + Vector2(20, 0))
		var gb: VillagerNpc = mgr.force_spawn(gdefs[1], pp0 + Vector2(26, 4))
		var dst: Vector2 = pp0 + Vector2(160, 0)
		ga.start_escort(dst + jus.ESCORT_SLOTS[0], 0)
		gb.start_escort(dst + jus.ESCORT_SLOTS[1], 1)
		var worst := INF
		for f in 240:
			ga._escort_step(1.0 / 60.0)
			gb._escort_step(1.0 / 60.0)
			mgr.player.global_position = (ga.position + gb.position) * 0.5 - Vector2(40, 0)
			worst = minf(worst, ga.position.distance_to(gb.position))
		_check("escolta: os dois guardas não se atravessam", worst >= NpcManager.NPC_RADIUS * 0.75
			and ga.escort_to != gb.escort_to, "%.1f" % worst)
		ga.stop_escort()
		gb.stop_escort()
		mgr.player.global_position = home0
	if jus and gdef:
		var pl = mgr.player
		var g: VillagerNpc = mgr.force_spawn(gdef, pl.global_position + Vector2(30, 0))
		g.fight_target = pl
		# outros guardas podem já estar atrás dele, e mais perto: escoltam os 2 mais próximos
		var atras: Array = jus._chasers()
		atras.sort_custom(func(a, b): return a.global_position.distance_to(pl.global_position) < b.global_position.distance_to(pl.global_position))
		var vez := atras.find(g)
		var ok_s: bool = jus.surrender()
		_check("rendição: aceita, guarda escolta e ninguém ataca",
			ok_s and jus.escorting() and vez >= 0 and atras.slice(0, 2).all(func(x): return x.escort_to != Vector2.INF)
			and atras.slice(2).all(func(x): return x.escort_to == Vector2.INF)
			and atras.all(func(x): return x.fight_target == null and not mgr.player_hostile_to(x)), [vez, atras.size()])
		g = atras[0]
		var hq: String = mgr.hq_of(npc.def.village)
		if hq != "":
			var hq_door: Vector2 = mgr.door_of(hq)
			var locked_other := true
			var hq_open := false
			for dd in get_tree().get_nodes_in_group("interactables"):
				if dd is BuildingDoor and mgr.buildings.get(dd.building_id, {}).get("village", "") == npc.def.village:
					if dd.building_id == hq:
						hq_open = not dd.blocked()
					else:
						locked_other = locked_other and dd.blocked()
			_check("rendição: escolta vai até a porta do quartel e o líder espera lá dentro",
				jus.hq_id() == hq and g.escort_to.distance_to(hq_door) < 48.0
				and ldr.id in mgr.building_inside(hq) and not mgr.npcs.has(ldr.id), [hq, g.escort_to - hq_door])
			_check("rendição: só a porta do quartel abre", hq_open and locked_other)
			# entra no quartel: o líder está lá dentro, parado; não conta como fuga
			var back: Vector2 = pl.global_position
			var npc_def: NpcDef = npc.def
			world.enter_building.call_deferred(hq)
			for i in 300:
				if world.is_in_interior() and not world._entering:
					break
				await get_tree().process_frame
			await get_tree().create_timer(0.5).timeout
			var room_ldr = null
			if world.is_in_interior():
				for rn in world.interior.people():
					if rn.def.id == ldr.id:
						room_ldr = rn
			_check("quartel: o líder está lá dentro esperando",
				room_ldr != null and room_ldr.talking and jus._leader == room_ldr and jus.escorting() and jus._far_t == 0.0,
				[world.is_in_interior(), room_ldr])
			if world.is_in_interior():
				await world.exit_building()
			pl.global_position = back
			if not is_instance_valid(npc):          # o vaivém até o quartel pode tirar o NPC de teste
				npc = mgr.force_spawn(npc_def, back + Vector2(40, 0))
		var m0 := int(pl.money)
		pl.money = 1000
		var leader: VillagerNpc = mgr.force_spawn(ldr, pl.global_position + Vector2(10, 0))
		leader.global_position = pl.global_position + Vector2(10, 0)   # a praça cheia não o empurra para longe
		jus._leader = leader
		leader.talking = true
		_check("julgamento: espera a conversa com o líder sem pausar",
			not get_tree().paused and jus.leader_interaction_target() == leader)
		_check("julgamento: Espaço abre as opções sem pausar",
			jus.interact_with_leader() and jus._court_open and not get_tree().paused)
		jus._choose("fine")
		# O fim da escolta deve limpar qualquer estado transitório que possa
		# ter sobrevivido à rendição/julgamento.
		pl.is_attacking = true
		pl.is_charging = true
		pl.is_dodging = true
		pl.is_noc = true
		jus._finish("fine")
		_check("julgamento: multa paga, escolta encerrada, rep >= -10",
			not jus.escorting() and int(pl.money) < 1000 and NpcManager.rep_of(npc.def.village) >= -10
			and g.escort_to == Vector2.INF)
		_check("julgamento: líder deixa de ser convidado do quartel", not mgr.is_room_guest(ldr.id))
		_check("julgamento: ações do jogador são liberadas ao terminar",
			not get_tree().paused and not pl.is_attacking and not pl.is_charging
			and not pl.is_dodging and not pl.is_noc and pl.velocity == Vector2.ZERO)
		pl.money = m0
		var types := GameData.world_log.map(func(e): return e.type)
		_check("rendição: matriz e registro guardam rendição e julgamento",
			"surrender" in types and "judged" in types
			and not PlayerLog.recent(20, "surrender").is_empty() and not PlayerLog.recent(20, "judged").is_empty(), types)
	# evento visto por perto: a testemunha lembra; outro da vila só no dia seguinte
	GameData.world_log.clear()   # só o evento deste teste
	var ev: Dictionary = mgr.record_event("kill", {"enemy": "ogre"}, npc.global_position)
	var ctx_w: Dictionary = mgr.context(npc)
	_check("memória: testemunha lembra do ogro", "kill" in ctx_w.remembers and "kill" in ctx_w.saw, ctx_w.remembers)
	var other: NpcDef = null
	for d in mgr._village(npc.def.village).npcs:
		if d.id != npc.def.id and not d.id in ev.w:
			other = d
			break
	if other:
		var at := mgr.abs_hour()
		_check("memória: a vila fica sabendo aos poucos",
			not WorldMemory.knows(other, ev, at) and WorldMemory.knows(other, ev, at + 72.0))
	var far := NpcDef.new()
	far.id = "x_far"
	far.village = "nenhuma"
	far.role = "mage"
	_check("memória: vidente sabe de tudo", WorldMemory.knows(far, ev, mgr.abs_hour()))
	npc.state.flags.erase("remarked")
	var remark := mgr.memory_remark(npc)
	_check("memória: comenta o feito ao abrir conversa", remark != "", remark)
	var remark2 := mgr.memory_remark(npc)
	_check("memória: comenta só uma vez", remark2 == "", [remark2, mgr._deeds(npc, true)])
	npc.state.flags = saved_flags
	npc.state.talk_days = saved_days
	GameData.world_log = saved_log
	GameData.world_log_seq = saved_log_seq
	# bancos ligados: combate, acontecimento real, comércio
	var cb: Dictionary = mgr.pick_line("combat_bark", {"speaker": "wolf", "bark": "spot", "hp_state": "high"}, ["!speaker", "!bark"])
	_check("falas: lobo avista o jogador", str(cb.get("tags", {}).get("bark", "")).contains("spot")
		and str(cb.get("tags", {}).get("speaker", "")).contains("wolf"), cb)
	var wr: Dictionary = mgr.pick_line("world_reaction", {"event": "monster_attack", "event_recent": "monster_attack"}, ["!event"])
	_check("falas: reação só ao acontecimento certo", str(wr.get("tags", {}).get("event", "")).contains("monster_attack"), wr)
	var old_role2: String = npc.def.role
	var money0b: int = player.money
	npc.def.role = "merchant"
	player.money = 20
	var pots0: int = player.item_count(ItemConfig.ID.HEALTH_POTION)
	var pot_price := Relacoes.preco(mgr, npc.def, ItemConfig.ID.HEALTH_POTION, true)
	var stock0 := int(mgr.shop_stock(npc).get(ItemConfig.ID.HEALTH_POTION, 0))
	_check("comércio: comprar poção", mgr.shop_buy(npc, ItemConfig.ID.HEALTH_POTION) and player.money == 20 - pot_price
		and player.item_count(ItemConfig.ID.HEALTH_POTION) == pots0 + 1
		and int(mgr.shop_stock(npc).get(ItemConfig.ID.HEALTH_POTION, 0)) == stock0 - 1, player.money)
	player.collect_item(ItemConfig.ID.WOOD, 3)
	var m1: int = player.money
	while mgr.shop_sell(npc, ItemConfig.ID.WOOD):
		pass
	_check("comércio: vender madeira", player.money > m1 and player.item_count(ItemConfig.ID.WOOD) == 0, player.money - m1)
	_check("comércio: registra compra e venda", int(GameData.player_counts.get("buy", 0)) > 0 and int(GameData.player_counts.get("sell", 0)) > 0)
	mgr.run_topic(npc, "trade")
	await get_tree().process_frame
	_check("comércio: conversa abre a banca", mgr.shop != null and mgr.shop.is_open() and get_tree().paused)
	mgr.shop.close()
	_check("comércio: toda profissão com banca", ShopConfig.has_shop("fisher") and ShopConfig.has_shop("blacksmith") and ShopConfig.has_shop("farmer"))
	npc.def.role = old_role2
	player.money = money0b
	var nearby := player.global_position
	player.global_position = npc.global_position + Vector2(100, 0)
	await get_tree().process_frame
	_check("conversa: afastar fecha", not mgr.dialogue.is_open())
	player.global_position = nearby
	mgr.commit(npc.state)
	_check("npcs: estado vai para o save", GameData.to_dict().get("npcs", {}).has(npc.def.id))
	# descoberta de nomes: não oferece dizer o nome se já sabe; deixa perguntar o do NPC
	var saved_conv_flags: Dictionary = npc.state.flags.duplicate(true)
	var saved_conv_asked: Dictionary = npc.state.asked.duplicate(true)
	var saved_conv_rel := npc.state.relation_to_player
	var saved_conv_trust := npc.state.trust
	var saved_conv_days := npc.state.talk_days
	npc.state.flags = {"knows_player_name": true}
	npc.state.asked.clear()
	_check("conversa: não usa {player} antes de conhecer o nome",
		not NpcManager._fits({"intent": "greeting", "text": "Oi, {player}."}, {"player_name_known": false}))
	npc.state.flags = saved_conv_flags
	npc.state.asked = saved_conv_asked
	npc.state.relation_to_player = saved_conv_rel
	npc.state.trust = saved_conv_trust
	npc.state.talk_days = saved_conv_days
	# fofoca e localização de pessoas (Tomé, peça de missão)
	var saved_people: Dictionary = GameData.known_people.duplicate(true)
	var saved_knows3: Dictionary = GameData.knows.duplicate(true)
	var saved_quests3: Dictionary = GameData.quests.duplicate(true)
	var saved_log3: Array = GameData.world_log.duplicate(true)
	GameData.known_people.clear()
	GameData.knows.clear()
	GameData.quests.clear()
	GameData.world_log.clear()
	if mgr.quests:
		mgr.quests.start("sombras_mina", null, "mina_encontrada")
		_check("matriz: achar a mina sozinho não revela Brida nem Osvaldo",
			GameData.quests.has("sombras_mina") and not GameData.known_people.has("brasa_brida")
			and not GameData.known_people.has("brasa_osvaldo"), GameData.known_people)
		GameData.quests.clear()
		GameData.known_people.clear()
		GameData.world_log.clear()
	var tome_def: NpcDef = mgr.def_of("brasa_tome")
	var osv_def: NpcDef = mgr.def_of("brasa_osvaldo")
	var sera_def: NpcDef = mgr.def_of("brasa_seer_sera")
	var osv: VillagerNpc = mgr.npcs.get("brasa_osvaldo", null)
	var temp_osv := false
	if osv == null and osv_def:
		osv = mgr._make_spawn(osv_def)
		temp_osv = true
	if osv:
		var osv_snap := osv.state.to_dict()
		osv.state.relation_to_player = 60
		osv.state.flags = {}
		osv.state.asked.clear()
		mgr.perceive({"npc": "brasa_osvaldo", "text": "O Tomé não larga aquela mina."})
		_check("conversa: pessoa citada fica conhecida, fato ainda não",
			mgr.knows_name("brasa_tome") and not GameData.knows.has("luz_mina_velha"), GameData.known_people)
		var ask_ids: Array = mgr.person_ask_options(osv).map(func(t): return str(t.get("id", "")))
		_check("conversa: quem ouviu falar de Tomé pode perguntar por ele", "ask_about:brasa_tome" in ask_ids, ask_ids)
		var tome_npc: VillagerNpc = mgr.npcs.get("brasa_tome", null)
		var temp_tome := false
		if tome_npc == null and tome_def:
			tome_npc = mgr._make_spawn(tome_def)
			temp_tome = true
		if tome_npc:
			var tome_snap := tome_npc.state.to_dict()
			var tome_known_snap: Dictionary = (GameData.known_people.get("brasa_tome", {}) as Dictionary).duplicate(true)
			tome_npc.state.alive = false
			tome_npc.state.flags["died_at"] = mgr.abs_hour() - 2400.0   # a vila toda já deu falta
			mgr.commit(tome_npc.state)
			tome_npc.state.flags["dead_cause"] = "player"   # o jogador sabe que ele morreu
			var dead_ask: Array = mgr.person_ask_options(osv).filter(func(t): return str(t.id) == "ask_about:brasa_tome")
			var dead_reply: Dictionary = mgr.run_topic(osv, "ask_about:brasa_tome")
			_check("conversa: pergunta por quem morreu vira pergunta sobre a morte, e só uma vez",
				dead_ask.size() == 1 and mgr.topic_label(osv, dead_ask[0]).contains("O que aconteceu")
				and str(dead_reply.text) != ""
				and not mgr.person_ask_options(osv).any(func(t): return str(t.id) == "ask_about:brasa_tome"), [dead_ask, dead_reply])
			GameData.known_people["brasa_tome"] = tome_known_snap
			var tome_dead_clean := NpcState.from_dict(tome_snap)
			for k in tome_snap:
				tome_npc.state.set(k, tome_dead_clean.get(k))
			var lead: Dictionary = mgr.run_topic(tome_npc, "q_mina_rumor")
			_check("fofoca: ir ao Tomé revela o fato e aponta a Brida",
				lead.text.contains("Brida") and GameData.knows.has("luz_mina_velha"), lead)
			PlayerLog.add("npc_said", {"npc": "brasa_tome", "text": str(lead.text)})
			_check("matriz: Tomé citou Brida na fala, Brida fica conhecida por ele",
				str((GameData.known_people.get("brasa_brida", {}) as Dictionary).get("from", "")) == "brasa_tome",
				GameData.known_people.get("brasa_brida", {}))
			mgr.on_talked(tome_npc)
			_check("conversa: falar com a pessoa marca encontro no save",
				mgr._person_met("brasa_tome")
				and bool(((GameData.to_dict().get("known_people", {}) as Dictionary).get("brasa_tome", {}) as Dictionary).get("met", false)),
				GameData.known_people)
			var ask_ids_after: Array = mgr.person_ask_options(osv).map(func(t): return str(t.get("id", "")))
			_check("conversa: depois de achar Tomé não pergunta mais onde ele está",
				not "ask_about:brasa_tome" in ask_ids_after, ask_ids_after)
			var quest_snap: Dictionary = GameData.quests.duplicate(true)
			GameData.quests["sombras_mina"] = {"status": "active", "node": "ouvir_brida", "actors": {}}
			GameData.known_people.erase("brasa_osvaldo")
			PlayerLog.add("quest", {"quest": "sombras_mina", "node": "ouvir_brida", "text": str(QuestDB.get_quest("sombras_mina").nodes.ouvir_brida.text)})
			var qask: Array = mgr.person_ask_options(tome_npc).map(func(t): return str(t.get("id", "")))
			_check("conversa: missão ativa oferece perguntar sobre Osvaldo a Tomé",
				"ask_about:brasa_osvaldo" in qask, qask)
			var tracked_before := str(GameData.quest_tracked)
			GameData.quest_tracked = "sombras_mina"
			GameData.quests["sombras_mina"] = {"status": "active", "node": "ouvir_brida", "actors": {}}
			GameData.quests["t_defesa"] = {"status": "active", "node": "concluir",
				"actors": {"leader": "brasa_lider"}}
			var mission_people: Array = mgr._quest_talk_people("brasa")
			_check("missão: quem a missão seguida procura vem antes dos das outras",
				"brasa_osvaldo" in mission_people and (not "brasa_lider" in mission_people or mission_people.find("brasa_osvaldo") < mission_people.find("brasa_lider")), mission_people)
			GameData.quest_tracked = tracked_before
			GameData.quests["sombras_mina"] = {"status": "active", "node": "ouvir_brida", "actors": {}}
			var essential_def: NpcDef = mgr.def_of("brasa_brida")
			if essential_def:
				var essential_npc: VillagerNpc = mgr.npcs.get(essential_def.id, null)
				var temp_essential := false
				if essential_npc == null:
					essential_npc = mgr._make_spawn(essential_def)
					temp_essential = true
				var essential_snap := essential_npc.state.to_dict()
				essential_npc.state.alive = true
				essential_npc.state.health = 0.01
				essential_npc._hurt_left = 0.0
				var hit_source := Node2D.new()
				essential_npc.take_hit(100.0, hit_source)
				hit_source.free()
				_check("missão: NPC essencial toma dano mas não morre",
					mgr.is_quest_essential(essential_def.id) and essential_npc.state.alive
					and essential_npc.state.health < NpcManager.ESSENTIAL_HP
					and essential_npc.state.health > 0.0, essential_npc.state.health)
				var essential_clean := NpcState.from_dict(essential_snap)
				for k in essential_snap:
					essential_npc.state.set(k, essential_clean.get(k))
				if temp_essential:
					essential_npc.queue_free()
			GameData.quests = quest_snap
			var tclean := NpcState.from_dict(tome_snap)
			for k in tome_snap:
				tome_npc.state.set(k, tclean.get(k))
			if temp_tome:
				tome_npc.queue_free()
		else:
			_check("conversa: Tomé disponível", false, "brasa_tome")
		var oclean := NpcState.from_dict(osv_snap)
		for k in osv_snap:
			osv.state.set(k, oclean.get(k))
		if temp_osv:
			osv.queue_free()
	else:
		_check("fofoca: Osvaldo disponível", false, "brasa_osvaldo")
	var sera: VillagerNpc = mgr.npcs.get("brasa_seer_sera", null)
	var temp_sera := false
	if sera == null and sera_def:
		sera = mgr._make_spawn(sera_def)
		temp_sera = true
	if sera and tome_def:
		var sera_snap := sera.state.to_dict()
		sera.state.flags = {}
		sera.state.asked.clear()
		var where := mgr.whereabout_text(tome_def)
		var where_reply: Dictionary = mgr.run_topic(sera, "ask_about:brasa_tome")
		_check("localização: vidente informa onde Tomé está",
			where.contains("Tomé?") and where.contains("Agora está")
			and where_reply.text.contains(where), [where, where_reply])
		var dunno: Dictionary = mgr._person_where_entry(sera, "brasa_tome", {"relation": "rival"})
		_check("localização: quem não sabe não inventa",
			str(dunno.get("text", "")).contains("Tomé")
			and not str(dunno.get("text", "")).contains("Agora está"), dunno)
		_check("conversa: pessoas conhecidas vão para o save",
			(GameData.to_dict().get("known_people", {}) as Dictionary).has("brasa_tome"))
		var sclean := NpcState.from_dict(sera_snap)
		for k in sera_snap:
			sera.state.set(k, sclean.get(k))
		if temp_sera:
			sera.queue_free()
	else:
		_check("localização: vidente Sera disponível", false, "brasa_seer_sera")
	GameData.known_people = saved_people
	GameData.knows = saved_knows3
	GameData.quests = saved_quests3
	GameData.world_log = saved_log3
	dn.set_hour(12.0)

# Dormir pula a noite (NPCs mudam de lugar): roda por último
# vilas construídas: morador com casa e vaga, ofício com construção, porta livre,
# corpo da casa sólido e destino da rotina com chão livre ao lado (lido dos chunks)
# Colisão e ordem de desenho medidas do desenho (regras em colisao_regras.gd). Todas as
# peças do mundo, andando contra cada uma: tests/Colisoes.tscn
# missão em espera (dado no nó) e o diário separado por tipo
func _check_espera_e_tipos(world: Node, qs: QuestSystem) -> void:
	var bak := GameData.quests.duplicate(true)
	var agora := QuestSystem.now_hours
	var pistas := GameData.quest_hints.duplicate()
	GameData.quests.clear()
	GameData.quest_hints.clear()
	QuestDB._quests["_t_esp"] = {"id": "_t_esp", "tipo": "descoberta", "title": "Porta fechada", "start_node": "a", "actors": {}, "nodes": {
		"a": {"title": "Depois", "text": "x", "espera": {"ate": {"node_hours_min": 6}, "dica": "Ela não quer falar."},
			"watch": [{"when": {"world_flag": {"_t_atalho": true}}, "to": "atalho"}], "next": [{"to": "b"}]},
		"atalho": {"end": "success", "title": "Atalho", "text": "ok"},
		"b": {"title": "Outra hora", "text": "y", "espera": {"ate": {"flag_dias_min": {"_t_marca": 1}}, "dica": "Ainda dói."}, "next": [{"to": "fim"}]},
		"fim": {"end": "success", "title": "Fim", "text": "ok"}}}
	qs.start("_t_esp")
	var jr: QuestJournal = world.get_children().filter(func(c): return c is QuestJournal)[0]
	var le := func(pagina: Control) -> String:
		return "\n".join(pagina.get_children().filter(func(c): return c is Label or c is Button).map(func(c): return str(c.text)))
	jr._selected = "_t_esp"
	jr.open()
	_check("espera: diário mostra Em espera ao lado do título e diz por quê", "Porta fechada · Em espera" in le.call(jr._list)
		and "Ela não quer falar." in le.call(jr._detail) and qs.state("_t_esp").node == "a", [le.call(jr._list), le.call(jr._detail)])
	_check("tipo: um tipo só, sem título de tipo", not "Descobertas" in le.call(jr._list), le.call(jr._list))
	jr.close()
	GameData.quests["t_curandeiro"] = {"status": "active", "node": "buscar", "actors": {}, "path": ["buscar"]}
	jr.open()
	var lista: String = le.call(jr._list)
	_check("tipo: dois tipos, um título para cada, na ordem do dado", "Favores" in lista and lista.find("Favores") < lista.find("Descobertas")
		and lista.find("Descobertas") < lista.find("Porta fechada"), lista)
	jr.close()
	GameData.quests.erase("t_curandeiro")
	qs.state("_t_esp").node_since = QuestSystem.now_hours - 7.0
	QuestSystem.now_hours = float(int(QuestSystem.now_hours / 24.0)) * 24.0 + 12.0
	qs.state("_t_esp").node_since = QuestSystem.now_hours - 7.0
	QuestRules.marca({"_t_marca": true})
	qs.evaluate("_t_esp")
	_check("espera: passada a hora, a missão anda; a do dia segura", qs.state("_t_esp").node == "b" and qs.em_espera("_t_esp") == "Ainda dói.", qs.state("_t_esp").node)
	QuestSystem.now_hours += 24.0
	qs.evaluate("_t_esp")
	_check("espera: no outro dia segue", qs.status("_t_esp") == "done" and qs.em_espera("_t_esp") == "", qs.state("_t_esp").node)
	GameData.quests.erase("_t_esp")
	qs.start("_t_esp")
	GameData.world_flags["_t_atalho"] = true
	qs.evaluate("_t_esp")
	_check("espera: o watch vale mesmo parada", qs.state("_t_esp").node == "atalho", qs.state("_t_esp").node)
	for f in ["_t_atalho", "_t_marca"]:
		GameData.world_flags.erase(f)
		GameData.world_flags.get("dias", {}).erase(f)
	QuestDB._quests.erase("_t_esp")
	QuestSystem.now_hours = agora
	GameData.quests = bak
	GameData.quest_hints = pistas

func _check_colisao(world: Node, player: Player) -> void:
	var regras := preload("res://tests/colisao_regras.gd")
	var t0 := Time.get_ticks_msec()
	var folhas: Array = regras.folhas()
	_check("peças: base e pé batem com o desenho (senão: tools/world/pegada.py)", folhas.is_empty(), folhas.slice(0, 8))
	var velho: Array = regras.mundo_velho(world.streamer.data, GameData.world_manifest().amostra)
	_check("mundo gravado com a colisão das peças de hoje (senão: gen_continent.py)", velho.is_empty(), velho.slice(0, 8))
	var vistas := {}
	var ruins := []
	for no in regras.perto(world, Rect2(player.global_position, Vector2.ZERO).grow(700.0)):
		var id: String = ("tree" if no is ChoppableTree else no.sheet_id) + ":" + no.variant
		if vistas.size() >= 40:
			break
		if not vistas.has(id) and not regras.faixas(no).is_empty():
			vistas[id] = true
			var e: Dictionary = regras.confere(world, no)
			if not e.is_empty():
				ruins.append([id, e])
	_check("peças em volta: colisão e ordem batem com o desenho", vistas.size() > 5 and ruins.is_empty(), [vistas.size(), ruins.slice(0, 4)])
	# a ordem é a do pé de cada um: ninguém que anda pode ter z próprio nem pai sem y-sort
	var altos := []
	for n in [player] + get_tree().get_nodes_in_group("nav_agents") + world.npc_manager.npcs.values():
		var q: Node = n
		while q != world and q is Node2D:
			if q.z_index != 0 or q != n and not q.y_sort_enabled:
				altos.append(n.name)
			q = q.get_parent()
	_check("quem anda ordena pelo pé", altos.is_empty(), altos)
	_check("colisão conferida em menos de 12 s", Time.get_ticks_msec() - t0 < 12000, Time.get_ticks_msec() - t0)

func _check_villages(world: Node) -> void:
	var mgr: NpcManager = world.npc_manager
	var data: WorldData = world.streamer.data
	var files := data.open_files()
	var infos := {}
	var free := func(p: Vector2) -> bool:
		var c := Vector2i((p / data.chunk_px()).floor())
		if not infos.has(c):
			infos[c] = data.read_chunk(c, files).get("info", PackedByteArray())
		var t := Vector2i((p / data.tile_size).floor()) - c * data.chunk_size
		var i: int = 0 if infos[c].is_empty() else infos[c][t.y * data.chunk_size + t.x]
		return i & WorldData.INFO_BIOME > 0 and i & (WorldData.INFO_SOLID | WorldData.INFO_WATER) == 0
	var built := {}
	var full := []
	var walls := []
	for b in mgr.buildings.values():
		if not mgr.villages.has(b.village):
			continue               # cidade ainda sem moradores escritos: só casas e portas
		built[b.village] = built.get(b.village, []) + [b.use]
		if b.residents.size() > b.cap:
			full.append([b.id, b.residents.size(), b.cap])
		if not free.call(b.door) or free.call(b.base - Vector2(0, 8)) and free.call(b.base - Vector2(0, 24)):
			walls.append(b.id)
	var homeless := []
	var stuck := []
	for vid in built:
		for d in mgr.villages[vid].npcs:
			if not GameData.world_actors.has(d.id) and (not mgr.buildings.has(d.building) or (NpcManager.WORK_USE.has(d.role) and not d.stall and d.work_building == "")):      # visita não mora aqui
				homeless.append(d.id)
			for h in range(0, 24, 3):
				var p = mgr.virtual_pos(d, h)
				if p == null or p.distance_to(mgr.villages[vid].center) > 3000.0:
					continue       # dentro de casa, ou em outra vila
				var near := false
				for y in range(-3, 4):
					for x in range(-3, 4):
						near = near or free.call(p + Vector2(x, y) * data.tile_size)
				if not near:
					stuck.append([d.id, h, p])
	_check("vilas: as 11 com moradores têm casas, loja, estalagem, cura e forja", built.size() >= 11
		and built.values().all(func(u): return ["house", "shop", "inn", "clinic", "forge"].all(func(k): return k in u)), built.keys())
	_check("vilas: todo morador tem casa com vaga e todo ofício tem construção", full.is_empty() and homeless.is_empty(), [full, homeless])
	_check("vilas: porta livre e corpo da casa sólido em todas", walls.is_empty(), walls)
	_check("vilas: lugar da rotina tem chão livre ao lado (ninguém nasce na parede)", stuck.is_empty(), stuck.slice(0, 6))

func _check_sleep(world: Node, player: Player) -> void:
	# dormir: uma regra (World.sleep) — pula até 6h do dia seguinte, cura, registra e salva o relógio
	var sl_dn = world.day_night
	var sl_off := GameData.clock_offset
	var sl_freeze: float = sl_dn.freeze_hour
	sl_dn.freeze_hour = -1.0
	sl_dn.set_hour(22.0)
	var sl_day: int = sl_dn.day_number()
	for e in get_tree().get_nodes_in_group("enemies"):
		e.queue_free()
	await get_tree().process_frame
	world.npc_manager.end_hostility()   # o alarme dos crimes encenados acima: guarda não bate em quem dorme
	player.health = 1
	var sl_ok: bool = await world.sleep()
	_check("dormir: acorda 6h do dia seguinte, curado e registrado",
		sl_ok and sl_dn.day_number() == sl_day + 1 and absf(sl_dn.hour - 6.0) < 0.05
		and player.health == player.max_health and PlayerLog.has_tag("dormiu")
		and GameData.to_dict().get("clock_offset", null) != null, [sl_dn.day_number(), sl_day, sl_dn.hour])
	GameData.clock_offset = sl_off
	sl_dn.freeze_hour = sl_freeze

# Mapa (tecla M): abre com o item, zoom, clique em vila, marca e destino no save
func _check_map(world: Node, player: Player) -> void:
	var wmap: WorldMap = world.get_node("WorldMap")
	if player.item_count(ItemConfig.ID.MAPA) <= 0:
		player.collect_item(ItemConfig.ID.MAPA)
	wmap.toggle()
	await get_tree().process_frame
	_check("mapa abre e pausa", wmap.is_open() and get_tree().paused)
	_check("mapa: região do jogador vista", wmap.is_seen(player.global_position))
	var z0 := wmap.zoom_level()
	wmap.zoom_at(Vector2(100, 100), 2.0)
	_check("mapa: zoom in", wmap.zoom_level() > z0, wmap.zoom_level())
	for i in 40:
		wmap.zoom_at(Vector2(100, 100), 0.5)
	_check("mapa: zoom out limitado", is_equal_approx(wmap.zoom_level(), WorldMap.ZOOM_MIN), wmap.zoom_level())
	var vs: Dictionary = GameData.world_manifest().get("villages", {})
	var vc = vs[vs.keys()[0]].center
	var vw := Vector2(float(vc[0]), float(vc[1]))
	var unseen: Array = vs.keys().filter(func(id): return not wmap.is_seen(Vector2(vs[id].center[0], vs[id].center[1])))
	var shown: Array = wmap.features().filter(func(f): return f.kind in ["city", "village"])
	_check("mapa: vila não explorada não aparece", unseen.size() > 0 and shown.size() == vs.size() - unseen.size(), [shown.size(), unseen.size()])
	wmap.reveal(vw)
	wmap.zoom_at(Vector2.ZERO, 4.0)
	wmap.center_on(vw)
	var npcs: NpcManager = world.npc_manager
	var animal := {}                       # ferano: o mesmo do parente de sangue, e o que o nome ou a fala diz
	var ferano: Dictionary = Aparencia.tracos("ferano").animal
	for vid in npcs.villages:
		for d in npcs.villages[vid].npcs:
			if str(d.look.get("body")) == "ferano":
				animal[d.id] = VillagerNpc.look_of(d, "terra").look.animal
	var trocados := animal.keys().filter(func(id):
		var laco: Dictionary = npcs.def_of(id).bonds
		return ferano.pessoas.get(id, animal[id]) != animal[id] or laco.keys().any(func(o): return laco[o].kind in Aparencia.sangue() and animal.get(o, animal[id]) != animal[id]))
	var bichos := {}
	for id in animal:
		bichos[animal[id]] = bichos.get(animal[id], 0) + 1
	_check("aparência: feranos de todo animal, igual entre parentes de sangue", trocados.is_empty() and bichos.size() == ferano.opcoes.size(), [trocados, bichos])
	print("feranos: ", bichos)
	var doors: Array = npcs.buildings.values().map(func(b): return b.door)
	var counts := doors.map(func(d):
		var a := SearchArea.around(d, doors)
		return doors.filter(func(o): return o.distance_to(a.world) <= a.r).size() if d.distance_to(a.world) <= a.r else -1)
	_check("mapa: a mancha de busca contém o alvo e poucas casas", counts.min() >= 1 and counts.max() <= 5,
		[counts.count(1), counts.count(2), counts.count(3), counts.count(4), counts.count(5), counts.max()])
	var quests_bak: Dictionary = GameData.quests.duplicate(true)
	GameData.quests.clear()
	var who: NpcDef = npcs.def_of("brasa_osvaldo")
	world.quests.start("sombras_mina")
	var areas: Array = world.quests._areas_of("sombras_mina", {"actor": "contrabandista"})
	_check("mapa: missão com pessoa marca a casa e o trabalho dela", areas.size() >= 1 and areas.any(func(a):
		return a.world.distance_to(npcs.door_of(who.building)) <= a.r) and world.quests.search_areas("sombras_mina").size() >= 1, areas)
	GameData.quests = quests_bak
	var sel := wmap.click_at(wmap.to_view(vw))
	_check("mapa: clique escolhe a vila", str(sel.get("kind", "")) in ["city", "village"], sel)
	var spot := wmap.to_view(vw) + Vector2(60, 40)
	var n := GameData.map_marks.size()
	wmap.mark_at(spot)
	_check("mapa: marca salva no GameData", GameData.map_marks.size() == n + 1 and GameData.to_dict().map_marks.size() == n + 1)
	wmap.set_dest(wmap.to_world(spot))
	_check("mapa: destino marcado", GameData.map_dest.size() == 2 and GameData.to_dict().map_dest.size() == 2)
	wmap.mark_at(spot)
	_check("mapa: botão direito na marca apaga", GameData.map_marks.size() == n)
	wmap.set_dest(wmap.to_world(spot))
	_check("mapa: destino desmarcado", GameData.map_dest.is_empty())
	_check("mapa: regiões vistas no save", str(GameData.to_dict().map_seen) != "")
	wmap.toggle()
	_check("mapa fecha e despausa", not wmap.is_open() and not get_tree().paused)

# meio de um trecho reto de 170 x 80 px sem parede e sem NPC por perto
# Tremido é ir e voltar: a mesma animação de novo em menos de 1 s (60 quadros).
# Virar aos poucos numa curva (cima, direita, parado) não conta. seq = ["quadro:animação"]
static func _tremidas(seq: Array) -> int:
	var n := 0
	var last := {}
	for x in seq:
		var f := int(str(x).get_slice(":", 0))
		var anim := str(x).get_slice(":", 1)
		if f - int(last.get(anim, -99)) < 60:
			n += 1
		last[anim] = f
	return n

# Jogador e NPC de frente num vão de 3 tiles e num de 1: o jogador empurra (ou fica parado
# no meio); o NPC cede ou contorna em até 1 s, sem atravessar e sem empurrar (NavAgent._recua)
func _vao_jogador(n: VillagerNpc, player: Player, onde: Vector2) -> void:
	var nav: NavService = n.nav
	var c := nav.cell_of(onde)
	var meio := nav.center_of(c)
	var de := player.global_position
	var pes: Node2D = n.get_node("Feet")
	for caso in [["3 tiles, jogador empurrando", 2, 1.5, 0], ["3 tiles, jogador correndo fora do meio", 2, 3.0, 6],
			["1 tile, jogador empurrando", 1, 1.5, 0], ["3 tiles, jogador parado", 2, 0.0, 0]]:
		var muro: Array[Vector2i] = []
		for x in range(-2, 3):
			for y in range(caso[1], 7):
				muro.append_array([c + Vector2i(x, y), c + Vector2i(x, -y)])
		for k in muro:
			nav.set_obstacle(k, true)
		var chega := meio + Vector2(80, 0)
		n.global_position = meio + Vector2(-70 if caso[2] == 0.0 else -30, 0)
		player.global_position = meio + Vector2(0 if caso[2] == 0.0 else 50, caso[3])
		n.mover.stop()
		n.mover._detours = 0
		n.mover.go(chega)
		pes.force_update_transform()
		var preso := 0
		var pior := 0
		var dentro := 0
		var empurrou := 0.0
		var q := 0
		var chegou := false
		var hesita := 0
		var pior_npc := 0
		while q < 1800 and (not chegou or caso[2] > 0.0 and player.global_position.x > meio.x - 90.0):
			var antes := player.global_position
			if antes.x > meio.x - 90.0 and caso[2] > 0.0:
				player.move_and_collide(Vector2(-caso[2], 0))
				preso = preso + 1 if antes.x - player.global_position.x < 0.3 else 0
				pior = maxi(pior, preso)
			empurrou = maxf(empurrou, maxf(player.global_position.x - antes.x, absf(player.global_position.y - antes.y)))
			var n0 := n.global_position
			n._process(1.0 / 60.0)
			hesita = 0 if chegou or n.global_position != n0 else hesita + 1
			pior_npc = maxi(pior_npc, hesita)
			pes.force_update_transform()       # a física vê o passo dele sem esperar o quadro
			dentro += int(Rect2(n.global_position - Vector2(5.5, 5.5), Vector2(11, 5)).intersects(Rect2(player.global_position - Vector2(5.5, 5.5), Vector2(11, 5))))
			q += 1
			chegou = chegou or n.global_position.distance_to(chega) <= 20.0
		_check("npc cede ao jogador de frente em 1 s (%s)" % caso[0], q < 1800 and pior <= 60 and dentro == 0 and empurrou < 0.5,
			{"quadros": q, "npc parado (quadros)": pior_npc, "jogador barrado (quadros)": pior, "um dentro do outro": dentro, "empurrou": empurrou, "perto": nav.near(n.global_position, 30.0, n.mover).map(func(x): return [x.id, x.pos() - meio]), "npc": n.global_position - meio, "rumo dele": n.mover.goal - meio, "fala": n.talking, "jogador": player.global_position - meio})
		for k in muro:
			nav.set_obstacle(k, false)
	player.global_position = de
	n.mover.stop()

func _open_lane(nav, around: Vector2, npcs: Dictionary, skip: Array) -> Vector2:
	for tries in 1200:
		var c := around + Vector2(randf_range(-500, 500), randf_range(-500, 500))
		var free := true
		for k in 16:
			for dy in [-40, -24, -8, 8, 24, 40]:
				free = free and nav.walkable(c + Vector2(-90 + k * 12, dy))
		for id in npcs:
			free = free and (npcs[id] in skip or npcs[id].global_position.distance_to(c) >= 120.0)
		if free:
			return c
	return around

# Dentro da loja, de dia e à noite: cada vendedor no seu posto, venda por cima
# do balcão, quem chega vai para o posto, fim do expediente, luz e folhas
func _check_shopkeepers(world: Node2D, mgr: NpcManager, player: Player) -> void:
	var room: Interior = world.interior
	var bid: String = room.building.id
	var sellers: Array = room.people().filter(func(n): return n.def.work_building == bid)
	var at_post := func(n) -> bool: return n.position.distance_to(n._room_spot.pos) < 1.0 and is_same(n._room_spot.get("by"), n)
	var apart := func(list: Array) -> bool:
		for i in list.size():
			for k in i:
				if list[i].position.distance_to(list[k].position) < NpcManager.NPC_RADIUS:
					return false
		return true
	var where: Array = sellers.map(func(n): return n.position)
	for n in sellers:
		for i in 6:
			n._act_left = 0.0          # próxima ação do bloco: o posto é o mesmo
			n._room_process(0.02)
	_check("loja: vendedores no posto, sem se amontoar nem passear", sellers.size() > 1 and sellers.all(at_post)
		and apart.call(sellers) and sellers.map(func(n): return n.position) == where, where)
	var s: VillagerNpc = sellers[0]
	player.global_position = s.position + Vector2(0, 70)
	_check("balcão: dá para falar de longe com quem atende", s.attending() and s.can_interact(player), s.position.distance_to(player.global_position))
	player.move_and_collide(Vector2(0, -70))
	await get_tree().physics_frame
	var item := ItemConfig.ID.HEALTH_POTION
	var had: int = player.item_count(item)
	var coins: int = player.money
	player.money = 100
	var reach: bool = s.can_interact(player)
	mgr.run_topic(s, "trade")
	await get_tree().process_frame
	var opened: bool = mgr.shop != null and mgr.shop.is_open() and mgr.shop.npc == s
	mgr.shop._trade(item, true)
	mgr.shop.close()
	_check("loja: compra por cima do balcão", reach and opened and player.item_count(item) == had + 1 and player.money < 100,
		[reach, opened, player.global_position - s.position])
	player.remove_item(item, 1)
	player.money = coins
	# quem a rotina traz com o jogador lá dentro entra pela porta e vai para o posto livre
	var sid: String = s.def.id
	s.free()
	player.global_position = room.entry      # não fica no meio do caminho
	room._spawn(sid, true)
	var back: VillagerNpc = room._people[sid]
	await get_tree().create_timer(VillagerNpc.DOOR_TIME * 2.0 + 0.1).timeout
	for i in 600:
		back._room_process(0.05)
	_check("loja: quem chega pela porta anda até o posto", at_post.call(back) and apart.call(room.people()), back.position - room.position)
	var leaves: Node2D = player.find_children("AmbientLeaves", "CPUParticles2D", true, false)[0]
	_check("interior: folhas do vento ficam lá fora", not leaves.is_visible_in_tree())
	world.day_night.set_hour(23.0)
	for i in 20:
		await get_tree().process_frame
	var flames: Array = room.get_children().filter(func(c): return c is PackSprite and not c.lights().is_empty())
	world.day_night.lights._refresh_pool()
	_check("interior: à noite a cor é a da sala e as chamas acendem", world.get_node("CanvasModulate").color.is_equal_approx(room.night)
		and world.day_night.lights.visible and (flames.is_empty() or world.day_night.lights.active_count() > 0), flames.size())
	for n in room.people():
		n._room_check = 0.0
		n._room_process(0.02)
	_check("loja: fechou, os vendedores vão embora pela porta", room.people().all(func(n): return n._room_leaving))
	world.day_night.set_hour(10.0)

# Toda sala usada no mundo: folha certa para a categoria, pontos no chão livre e
# alcançáveis a partir da porta (com os móveis de cada tamanho de família),
# moradores deitados à noite, cada um na sua cama
func _check_rooms(world: Node2D, mgr: NpcManager) -> void:
	var seen := {}
	var bad := []
	for b in mgr.buildings.values():
		var key := "%s_%s" % [b.use, b.kind]
		var tipo := "%s_%d" % [key, b.residents.size()]
		if seen.has(tipo):
			continue
		var id := Interior.room_of(b)
		seen[tipo] = id
		if id != key and id != b.use:
			bad.append([key, id])
		var room := Interior.new(b, mgr)
		world.add_child(room)
		for spot in room.spots:
			for s in room.spots[spot]:
				var path: PackedVector2Array = room.nav.path(room.entry, s.pos)
				var feet := Rect2(s.pos - Vector2(6, 6), Vector2(12, 6))
				if not room.nav.walkable(s.pos) or path.is_empty() or path[-1].distance_to(s.pos) > 1.0 \
						or room._solids.any(func(r): return feet.intersects(r)):
					bad.append([id, spot, s.pos - room.position])
		# uma cama por morador, todas na mesma fileira junto da parede do fundo
		if b.use in NpcManager.HOME_USES:
			var camas: Array = room.spots.get("bed", []).map(func(c): return c.pos.y - room.position.y)
			if camas.size() != b.residents.size() or camas.any(func(y): return y != camas[0] or y > 128.0):
				bad.append([id, "camas", b.residents.size(), camas])
		# entrada e saída livres: da soleira até onde o jogador aparece, sem parede nem móvel
		for y in range(int(room.entry.y), int(room.door_point().y), 2):
			if room._solids.any(func(r): return r.intersects(Rect2(room.entry.x - 8, y - 6, 16, 6))):
				bad.append([id, "porta", y])
		room.free()
	# cômodo separado: o jogador vê e enquadra só aquele em que está
	var grande: Array = mgr.buildings.values().filter(func(b): return b.use == "hall")
	var casa := Interior.new(grande[0], mgr)
	world.add_child(casa)
	var de: Vector2 = mgr.player.global_position
	var visto := []
	for ponto in [casa.entry, casa.spots["bed"][0].pos]:
		mgr.player.global_position = ponto
		casa._process(1.0)
		visto.append(casa._covers.map(func(c): return c[1].modulate.a == 0.0))
		visto.append(casa.rect().has_point(ponto) and casa.rect().size.x < casa.size.x)
	mgr.player.global_position = de
	casa.free()
	_check("salas: quarto da família real separado da sala do trono", visto == [[true, false], true, [false, true], true], visto)
	# e a soleira de fora de toda construção: há chão livre na frente da porta
	for b in mgr.buildings.values():
		if not world.nav.walkable(b.door + Vector2(0, 14)) and world.nav.nearest_free(b.door).distance_to(b.door) > 24.0:
			bad.append([b.id, "porta na rua"])
	_check("salas: folha da categoria, pontos livres e alcançáveis da porta", bad.is_empty() and seen.size() > 5, bad if bad else seen)
	world.day_night.set_hour(23.5)
	var late := []
	for b in mgr.buildings.values():
		if b.use in NpcManager.HOME_USES and b.village == "brasa" and not mgr.building_inside(b.id).is_empty():
			var room := Interior.new(b, mgr)
			world.add_child(room)
			var beds: int = room.spots.get("bed", []).size()
			var inside: Array = room.people()
			var lying := inside.filter(func(n): return n._lying and n.position == n._pillow())
			if lying.size() < mini(beds, inside.filter(func(n): return n._action == "lie_down").size()) \
					or lying.any(func(n): return not n._room_spot.dono in ["", n.def.id]) \
					or lying.any(func(n): return n.sprite.animation != "idle_down" or n.sprite.frame != 0 or not n._lids.visible \
						or SpriteLibrary.load_character(n.body_id).lids.is_empty()):
				late.append([b.id, beds, inside.size(), lying.size()])
			room.free()
	_check("salas: quem dorme está na cama, de frente e de olho fechado", late.is_empty(), late)
	world.day_night.set_hour(10.0)
