shader_type canvas_item;
// Vento nas plantas (aplicado por AmbientFx.gd). Desloca a amostra da textura em
// pixels inteiros na horizontal; nada de sub-pixel. A onda é em espaço de mundo,
// então plantas vizinhas balançam fora de fase, e de vez em quando passa uma rajada.
//  mode 0 = copa de árvore de vários tiles: o tile inteiro anda `weight * amplitude`
//           (lê o tile vizinho do atlas, que é a continuação da árvore)
//  mode 1 = planta de 1 tile: cisalhamento ancorado no pé do tile
//  mode 2 = sprite (ChoppableTree): cisalhamento acima de `anchor_y` px do pedaço `region`
// Sem render_mode unshaded: CanvasModulate e Light2D continuam valendo.

uniform int mode = 0;
uniform float weight = 1.0;
uniform float amplitude = 2.0;
uniform float tile_size = 16.0;
uniform float anchor_y = 30.0;
uniform vec4 region = vec4(0.0);   // mode 2: pedaço da folha (px: x0, y0, x1, y1)

varying vec2 world;
varying vec4 vmod;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	vmod = COLOR;
}

float wind(vec2 w) {
	float t = TIME;
	float base = sin(t * 1.25 - w.x * 0.011 - w.y * 0.006) * 0.6
		+ sin(t * 2.3 - w.x * 0.027 + w.y * 0.013) * 0.25;
	// rajada: frente larga que atravessa o mapa a cada ~30 s
	float gust = smoothstep(0.6, 1.0, sin(t * 0.2 - w.x * 0.0022 - w.y * 0.001));
	return base * (0.55 + 0.7 * gust) + gust * 0.6;
}

void fragment() {
	vec2 px = floor(UV / TEXTURE_PIXEL_SIZE);
	vec2 wp = floor(world);
	float w = weight;
	vec2 lo = vec2(-1e6);
	vec2 hi = vec2(1e6);
	if (mode == 1) {
		vec2 tbase = floor(px / tile_size) * tile_size;
		float ly = px.y - tbase.y;
		w = weight * clamp((tile_size - 1.0 - ly) / (tile_size - 1.0), 0.0, 1.0);
		lo = tbase;
		hi = tbase + tile_size;
	} else if (mode == 2) {
		w = weight * clamp((anchor_y - (px.y - region.y)) / anchor_y, 0.0, 1.0);
		w = sqrt(w);
		lo = region.xy;
		hi = region.zw;
	}
	float s = floor(amplitude * w * wind(wp) + 0.5);
	vec2 sp = px - vec2(s, 0.0);
	vec4 c;
	if (sp.x < lo.x || sp.x >= hi.x) {
		c = vec4(0.0);
	} else {
		c = texture(TEXTURE, (sp + 0.5) * TEXTURE_PIXEL_SIZE);
	}
	COLOR = c * vmod;
}
