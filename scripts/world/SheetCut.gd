class_name SheetCut
# Pedaço de uma folha de arte como textura, sem copiar pixels: aponta para a
# folha que já está na placa. Regra única de quem desenha peça de folha (casas,
# objetos, árvores, tocos). Nunca usar get_image() da folha para recortar: traz
# a folha inteira de volta da placa e trava o jogo a cada peça nova.

static var _cuts := {}               # caminho -> {Rect2: AtlasTexture}

static func of(path: String, r: Array) -> AtlasTexture:
	var region := Rect2(float(r[0]), float(r[1]), float(r[2]), float(r[3]))
	var sheet: Dictionary = _cuts.get_or_add(path, {})
	var cut: AtlasTexture = sheet.get(region)
	if cut == null:
		cut = AtlasTexture.new()
		cut.atlas = load(path)
		cut.region = region
		sheet[region] = cut
	return cut

# Região da textura dentro da folha que o shader enxerga (UV é da folha inteira)
static func region_of(tex: Texture2D) -> Rect2:
	return (tex as AtlasTexture).region if tex is AtlasTexture else Rect2(Vector2.ZERO, tex.get_size())
