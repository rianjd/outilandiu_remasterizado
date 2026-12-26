class_name Aparencia
extends RefCounted
# O que cada espécie pode usar e o que muda de um indivíduo para outro (pele,
# pelagem, olhos, cabelo, orelhas...). Tudo é dado: data/world/especies.json.
#
# Um "look" é {"sexo": "m"|"f", "estilo": cabelo, <traço>: id da opção}. NPC pode
# trazer "rgb" (cor do cabelo escrita à mão no json dele) no lugar de cor_cabelo.
# As cores são trocadas na hora, no shader: nenhuma folha nova por cor.

const FILE := "res://data/world/especies.json"
const SHADER := preload("res://shaders/personagem.gdshader")
const MAX_CORES := 48           # tamanho dos vetores do shader
const SEM_REGRAS := {"usa": {}, "porque": "", "varia": {}}     # folha sem entrada: não muda
const RGB_NPC := 1.6            # look.hair dos npcs é escrito para esta multiplicação

static var _dados := {}

static func _le(parte: String) -> Dictionary:
	if _dados.is_empty():
		_dados = (load(FILE) as JSON).data
	return _dados[parte]

static var _regras := {}

# Regras de uma espécie ("dude") ou de uma criatura ("wolf"). Traço de cor sem lista
# própria varia nos tons da cor que a folha já tem
static func regras(species: String) -> Dictionary:
	if not _regras.has(species):
		var r := SEM_REGRAS.merged(_le("criaturas").get(species, _le("especies").get(species, {})), true)
		for t in r.varia:
			r.varia[t].merge({"opcoes": _dados.tons_cinza if r.varia[t].get("quase_cinza", false) else _dados.tons})
		_regras[species] = r
	return _regras[species]

# ─── Equipamento ─────────────────────────────────────────────────────────────

static func usa(species: String, slot: String) -> Array:
	return regras(species).usa.get(slot, [])

static func porque(species: String) -> String:
	return str(regras(species).porque)

# ─── O indivíduo ─────────────────────────────────────────────────────────────

static func tracos(species: String) -> Dictionary:
	return regras(species).varia

static func estilos(species: String, sexo: String) -> Array:
	return regras(species).get("cabelo", {}).get(sexo, [])

static func roupas(species: String, sexo: String) -> Array:
	var r: Dictionary = regras(species).get("roupas", {})
	return r.get(sexo, r.get("m", [""]))

static func sexos(species: String) -> Array:
	return ["m", "f"] if regras(species).get("corpo_f", false) else regras(species).get("cabelo", {}).keys()

# Um look inteiro e válido: fica o que `pedido` traz e vale para a espécie; o resto
# sai da semente (sempre igual para a mesma semente)
static func completa(species: String, pedido: Dictionary, semente: String) -> Dictionary:
	var out := {"sexo": str(pedido.get("sexo", "m"))}
	out["estilo"] = _escolhe(estilos(species, out.sexo), pedido.get("estilo"), semente + "#cabelo")
	for t in tracos(species):
		out[t] = _escolhe(tracos(species)[t].opcoes.map(func(o): return o[0]), pedido.get(t), semente + "#" + t)
	if pedido.get("rgb") is Array:
		out["rgb"] = pedido.rgb
	return out

# Os tipos de laço que são parentesco de sangue
static func sangue() -> Array:
	_le("especies")
	return _dados.sangue

# Traço que corre na família: o de quem o texto diz qual é ("pessoas"); senão, o sorteio do 1º
static func de_familia(species: String, parentes: Array) -> Dictionary:
	var out := {}
	for t in tracos(species).keys().filter(func(k): return tracos(species)[k].get("familia", false)):
		var ditos: Dictionary = tracos(species)[t].get("pessoas", {})
		var dito := parentes.filter(func(p): return ditos.has(p))
		out[t] = ditos[dito[0]] if not dito.is_empty() else completa(species, {}, str(parentes[0]))[t]
	return out

# O look como a folha foi desenhada
static func natural(species: String, sexo := "m") -> Dictionary:
	var out := {"sexo": sexo, "estilo": ""}
	for t in tracos(species):
		out[t] = tracos(species)[t].opcoes[0][0]
	return out

# O que dá para escolher ao renascer: [{chave, nome, opcoes: [[id, nome], ...]}], só o
# que tem mais de uma opção
static func escolhas(species: String, look: Dictionary) -> Array:
	var nomeia := func(ids: Array): return ids.map(func(i): return [i, _le("nomes").get(i, i)])
	var out := [{"chave": "sexo", "nome": "Corpo", "opcoes": nomeia.call(sexos(species))},
		{"chave": "estilo", "nome": "Cabelo", "opcoes": nomeia.call(estilos(species, look.sexo))}]
	for t in tracos(species).keys().filter(func(k): return tracos(species)[k].get("renascer", true)):
		out.append({"chave": t, "nome": tracos(species)[t].nome, "opcoes": tracos(species)[t].opcoes})
	return out.filter(func(e): return e.opcoes.size() > 1)

static func _escolhe(opcoes: Array, pedido, semente: String) -> String:
	if opcoes.is_empty():
		return ""
	for id in [pedido, _le("trocados").get(pedido)]:      # a opção pedida, ou a que entrou no lugar dela
		if id in opcoes:
			return str(id)
	return str(opcoes[absi(hash(semente)) % opcoes.size()])

# ─── Folhas e cores ──────────────────────────────────────────────────────────

# Peças que definem a espécie (orelhas, chifres, crista...): o corpo é desenhado sem elas,
# e quem não diz qual tem fica com a 1ª
static func pecas(species: String, body: String, look: Dictionary) -> Array:
	return tracos(species).keys().filter(func(t): return tracos(species)[t].has("peca")) \
		.map(func(t): return "equip/%s_%s_%s" % [t, body, look.get(t, tracos(species)[t].opcoes[0][0])])

# Traço que troca o corpo inteiro ("corpo": o animal de quem é meio bicho): o sufixo da
# folha de cada um; a 1ª opção é a folha comum, sem sufixo
static func corpos(species: String, look: Dictionary) -> Array:
	return tracos(species).keys().filter(func(t): return tracos(species)[t].has("corpo") \
		and look.get(t, tracos(species)[t].opcoes[0][0]) != tracos(species)[t].opcoes[0][0]).map(func(t): return str(look[t]))

static func _vezes(a: Color, f: Color) -> Color:
	return Color(minf(a.r * f.r, 1.0), minf(a.g * f.g, 1.0), minf(a.b * f.b, 1.0), a.a)

static func _razao(para: Color, de: Color) -> Color:
	return Color(para.r / maxf(de.r, 0.004), para.g / maxf(de.g, 0.004), para.b / maxf(de.b, 0.004))

# A cor `c` da folha com a opção escolhida. Opção escrita em hex: é a nova cor de `folha`
# (a principal da rampa) e as outras acompanham; tom ([saturação, brilho]): muda a própria cor
static func _nova(species: String, t: String, look: Dictionary, c: Color, folha: Color) -> Color:
	if t == "cor_cabelo" and look.get("rgb") is Array and look.rgb.size() >= 3:
		return _vezes(c, Color(float(look.rgb[0]), float(look.rgb[1]), float(look.rgb[2])) * RGB_NPC)
	var opcoes: Array = tracos(species)[t].opcoes
	var i := maxi(opcoes.map(func(o): return o[0]).find(look.get(t)), 0)
	var cor = opcoes[i][2]
	if cor is String:
		return _vezes(c, _razao(Color(cor), folha))
	return Color.from_hsv(c.h, minf(c.s * cor[0], 1.0), minf(c.v * cor[1], 1.0))

# [[cor da folha, cor nova], ...] do corpo e das peças que vão com ele. Quem tem a cor
# com que a folha foi desenhada fica como ela é, em todas as rampas
static func tabela(species: String, look: Dictionary) -> Array:
	var out := []
	for t in tracos(species):
		var rampas: Array = tracos(species)[t].get("de", [])
		var por_estagio: bool = tracos(species)[t].get("estagios", false)
		if rampas.is_empty() or _nova(species, t, look, Color(rampas[0][0]), Color(rampas[0][0])).is_equal_approx(Color(rampas[0][0])):
			continue
		for rampa in rampas:
			for c in rampa:
				out.append([Color(c), _nova(species, t, look, Color(c), Color((rampa if por_estagio else rampas[0])[0]))])
	return out

static func troca(c: Color, tab: Array) -> Color:
	for par in tab:
		if absf(par[0].r - c.r) + absf(par[0].g - c.g) + absf(par[0].b - c.b) < 0.006:
			return Color(par[1], c.a)
	return c

static func pinta_imagem(img: Image, tab: Array) -> void:
	if tab.is_empty():
		return
	for y in img.get_height():
		for x in img.get_width():
			var c := img.get_pixel(x, y)
			if c.a > 0.0:
				img.set_pixel(x, y, troca(c, tab))

# Põe as cores num personagem montado (corpo + SpriteLibrary.set_layers). As peças
# herdam o material do corpo.
static func pinta(body: AnimatedSprite2D, species: String, look: Dictionary) -> void:
	var tab := tabela(species, look)
	var m := body.material as ShaderMaterial
	if m == null and not tab.is_empty():
		m = ShaderMaterial.new()
		m.shader = SHADER
		body.material = m
	if m:
		var de := PackedVector3Array()
		var para := PackedVector3Array()
		for par in tab:
			de.append(Vector3(par[0].r, par[0].g, par[0].b))
			para.append(Vector3(par[1].r, par[1].g, par[1].b))
		de.resize(MAX_CORES)
		para.resize(MAX_CORES)
		m.set_shader_parameter("cores", tab.size())
		m.set_shader_parameter("de", de)
		m.set_shader_parameter("para", para)

# Cores que a folha da queda apaga ou desbota: [cor nela, cor de que saiu, para onde foi, quanto].
# Quem tem a cor de origem trocada tem a apagada trocada junto; quem não tem fica com a da folha
static func soma_tons(m: ShaderMaterial, listas: Array) -> void:
	var n := int(m.get_shader_parameter("cores") if m.get_shader_parameter("cores") != null else 0)
	if n == 0:
		return
	var de: PackedVector3Array = m.get_shader_parameter("de")
	var para: PackedVector3Array = m.get_shader_parameter("para")
	for tons in listas:
		for t in tons:
			var nova := _v3(Color(t[0]))
			var era := range(n).filter(func(i): return de[i].distance_to(_v3(Color(t[1]))) < 0.004)
			if n < MAX_CORES and not era.is_empty() and not range(n).any(func(i): return de[i].distance_to(nova) < 0.004):
				de[n] = nova
				para[n] = para[era[0]].lerp(_v3(Color(t[2])), float(t[3]))
				n += 1
	m.set_shader_parameter("cores", n)
	m.set_shader_parameter("de", de)
	m.set_shader_parameter("para", para)

static func _v3(c: Color) -> Vector3:
	return Vector3(c.r, c.g, c.b)
