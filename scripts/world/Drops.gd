class_name Drops
extends RefCounted
# O que cada coisa solta ao morrer, cair ou ser cortada: data/world/drops.json, a única tabela.
# O dono é o desenho (folha da criatura, variante da árvore, ofício da pessoa).

const DADOS := "res://data/world/drops.json"
const CENA := "res://scenes/effects/ItemDrop.tscn"

static var _d := {}
static var _donos := {}          # desenho -> linha de "donos"

static func dados() -> Dictionary:
	if _d.is_empty():
		_d = JSON.parse_string(FileAccess.get_file_as_string(DADOS))
		for id in _d.donos:
			for desenho in _d.donos[id].get("desenhos", [id]):
				_donos[desenho] = _d.donos[id]
	return _d

static func dono(desenho: String) -> Dictionary:
	dados()
	return _donos.get(desenho, {})

# Uma rodada: [[item, quantidade]] de tudo que passou na chance, sem o teto.
# veste: o que a pessoa usava (só vale para quem é gente)
static func sorteia(desenho: String, queimado := false, veste: Array = []) -> Array:
	var d := dono(desenho)
	var out := []
	for l in d.get("cai", []):
		var item := ItemConfig.id_of(l[0])
		if l.size() > 4 or randf() * 100.0 >= float(l[1]):      # "vivo": só quando houver como colher
			continue
		if d.get("gente", false) and ItemConfig.is_equipment(item) and not item in veste:
			continue
		if queimado:
			if l[0] in dados().queimado_some:
				continue
			if ItemConfig.assado(item) != 0:
				item = ItemConfig.assado(item)
		if ItemConfig.get_icon(item) != "":                      # sem desenho ainda não cai
			out.append([item, randi_range(int(l[2]), int(l[3]))])
	return out

# O que vai para o chão: no máximo "max" coisas, na ordem da tabela
static func cai(desenho: String, queimado := false, veste: Array = []) -> Array:
	var teto := int(dados()["max_gente" if dono(desenho).get("gente", false) else "max"])
	return sorteia(desenho, queimado, veste).slice(0, teto)

# Peça deitada no chão fica por baixo de quem pisa: na ordem por y ela vale pela
# borda de cima, não pela base. O desenho não sai do lugar.
static func deita(no: Node2D, sprite: Sprite2D, deitada := true) -> void:
	var fundo := sprite.texture.get_height() + 4.0 if deitada else 0.0
	no.y_sort_enabled = deitada
	sprite.position.y = -fundo
	sprite.offset.y += fundo

# de = id do morador que deixou (pegar é roubo se alguém vê)
static func no_chao(world: Node, pos: Vector2, coisas: Array, de := "") -> void:
	for i in coisas.size():
		var drop: Node2D = (load(CENA) as PackedScene).instantiate()
		drop.position = pos + (Vector2.ZERO if i == 0 else Vector2(14.0 if i == 1 else -14.0, 5))
		drop.item_id = ItemConfig.chave(coisas[i][0])
		drop.qtd = int(coisas[i][1])
		drop.de = de
		world.add_child.call_deferred(drop)
