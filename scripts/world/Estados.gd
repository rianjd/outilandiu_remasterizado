class_name Estados
# O que um golpe deixa no corpo de quem apanhou: atordoado, caído, sangrando... Serve a criatura
# e a NPC; o que cada estado faz está em data/world/especiais.json. Não vai para o save.

var dono: Node2D
var ativos := {}          # tipo -> {s, de, ataque, tique, efeito, foi}
var _virado := false
var _desenhos := {}      # tipo -> EstadoDesenho

func _init(d: Node2D) -> void:
	dono = d

func tem(tipo: String) -> bool:
	return ativos.has(tipo)

# Algum estado ativo tem esta marca (para, cego, vaga...)
func marca(campo: String) -> bool:
	return ativos.keys().any(func(t): return Especial.dados().estados[t].get(campo, false))

func parado() -> bool:
	return marca("para")

# Quanto do passo normal sobra (preso = 0)
func passo() -> float:
	return ativos.keys().reduce(func(p, t): return minf(p, float(Especial.dados().estados[t].get("passo", 1.0))), 1.0)

# Quanto do dano entra, e quem dormia acorda
func apanha(dano: float) -> float:
	for t in ativos.keys():
		var i: Dictionary = Especial.dados().estados[t]
		dano *= float(i.get("recebe", 1.0))
		if i.get("acorda", false):
			_sai(t)
	return dano

func _sai(tipo: String) -> void:
	ativos.erase(tipo)
	var i: Dictionary = Especial.dados().estados[tipo]
	if i.get("deita", false):
		_vira(false)
	if i.get("duro", false) and dono.sprite:
		dono.sprite.play()
	if i.has("tom"):
		_pinta()
	if is_instance_valid(_desenhos.get(tipo)):
		_desenhos[tipo].saindo = true
	_desenhos.erase(tipo)

# A cor do estado no corpo e em tudo que ele veste
func _pinta() -> void:
	var cor := Color.WHITE
	for t in ativos:
		cor = Color(Especial.dados().estados[t].get("tom", cor))
	var s: Node = dono.get("sprite")
	if s:
		for n in [s] + s.get_children():
			if n is CanvasItem:
				n.self_modulate = cor

func limpa() -> void:
	for t in ativos.keys():
		_sai(t)
	_vira(false)

# desenhado = false: quem pôs o estado já desenha o que prende
func poe(tipo: String, s: float, de: Node2D, ataque := 0.0, desenhado := true) -> void:
	var i: Dictionary = Especial.dados().estados[tipo]
	if dono.get("is_dead") or (dono is VillagerNpc and dono.state.health <= 0.0):
		return
	if dono is Enemy and (dono.cfg.get("boss", false) or dono.has_meta("quest_boss")):
		s *= float(Especial.dados().regra.chefe)
	var a: Dictionary = ativos.get(tipo, {"s": 0.0, "tique": float(i.get("tique", 0.0)), "efeito": 0.0})
	a.merge({"s": maxf(a.s, s), "de": de, "ataque": ataque, "foi": 0.0}, true)
	ativos[tipo] = a
	if i.has("tom"):
		_pinta()
	if i.has("desenho") and desenhado and not _desenhos.has(tipo):
		_desenhos[tipo] = EstadoDesenho.new()
		dono.add_child(_desenhos[tipo])
	if i.get("deita", false) and dono.sprite.sprite_frames.has_animation("death"):
		dono.sprite.play("death")
		dono.sprite.pause()
		_vira(de != null and de.global_position.x < dono.global_position.x)
	if i.get("mira", false) and dono.has_method("provocado"):
		dono.provocado(de, s)

const TEMPO_CAIR := 0.2
static var _deitado := {}         # SpriteFrames -> quadro

# Cai e levanta com o desenho da morte, até o último quadro em que o corpo ainda está inteiro
# (depois dele, a folha o desfaz)
func _deita(foi: float, falta: float) -> void:
	var s: AnimatedSprite2D = dono.sprite
	if s.animation == &"death":
		var fim := quadro_deitado(s.sprite_frames)
		s.frame = clampi(roundi(fim * minf(foi, falta) / TEMPO_CAIR), mini(1, fim), fim)

static func quadro_deitado(sf: SpriteFrames) -> int:
	if not _deitado.has(sf):
		var antes := 0
		var fim := 0
		for i in sf.get_frame_count("death"):
			var im := sf.get_frame_texture("death", i).get_image()
			var n := 0
			for y in im.get_height():
				for x in im.get_width():
					n += int(im.get_pixel(x, y).a > 0.0)
			if n < antes * 0.7:
				break
			antes = n
			fim = i
		_deitado[sf] = fim
	return _deitado[sf]

# O desenho cai sempre para a esquerda: espelhado, cai para longe de quem bateu
func _vira(v: bool) -> void:
	if v != _virado:
		_virado = v
		dono.sprite.flip_h = v
		dono.sprite.offset.x *= -1.0

# A cada quadro do dono. true = ele não pode agir
func passa(delta: float) -> bool:
	for tipo in ativos.keys():
		var i: Dictionary = Especial.dados().estados[tipo]
		var a: Dictionary = ativos.get(tipo, {})
		if a.is_empty():
			continue                # morreu num tique, limpou tudo
		var de: Node2D = a.de if is_instance_valid(a.de) else null
		a.s -= delta
		a.efeito -= delta
		if a.efeito <= 0.0:
			a.efeito = float(i.cada)
			Efeitos.toca(dono, str(i.efeito), {"alt": Efeitos.altura(dono)})
		if i.has("tique"):
			a.tique -= delta
			if a.tique <= 0.0:
				a.tique += float(i.tique)
				dono.sofre(float(a.ataque) * float(i.dano), de, str(i.get("elemento", "")))
		a.foi += delta
		if i.get("duro", false):
			dono.sprite.pause()
		if i.get("deita", false):
			_deita(a.foi, a.s)
		if a.s <= 0.0:
			_sai(tipo)
	return parado()
