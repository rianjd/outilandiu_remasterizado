shader_type canvas_item;
// O que o jogador não explorou: papel em branco, um pouco mais escuro e gasto. A textura é
// a grade de regiões vistas; na beira o desenho acaba em pinceladas secas.

uniform sampler2D folha : filter_linear, repeat_disable;    // map_folha desenhada uma vez
float f_hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float f_noise(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(f_hash(i), f_hash(i + vec2(1.0, 0.0)), u.x), mix(f_hash(i + vec2(0.0, 1.0)), f_hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
float f_fbm(vec2 p) { float v = 0.0; float a = 0.5; for (int i = 0; i < 3; i++) { v += a * f_noise(p); p = p * 2.03 + 11.7; a *= 0.5; } return v / 0.875 * 0.97; }

uniform vec2 folha_size = vec2(864.0, 672.0);
uniform vec2 folha_off = vec2(14.0, 14.0);     // canto da vista dentro da folha
varying vec2 loc;

void vertex() { loc = VERTEX; }

void fragment() {
	vec2 tela = UV / fwidth(UV);
	vec2 cel = UV / TEXTURE_PIXEL_SIZE;          // células da grade (256 px do mundo)
	float s = texture(TEXTURE, UV).r;
	float largo = f_fbm(cel * 0.5);
	float cerda = f_noise(vec2((tela.x + tela.y) / 26.0, (tela.x - tela.y) / 2.6));   // riscos do pincel
	float v = s + (largo - 0.5) * 0.55 * (1.0 - s) + (cerda - 0.5) * 0.34 * (1.0 - abs(2.0 * s - 1.0));
	float a = 1.0 - smoothstep(0.42, 0.58, v);
	vec3 papel = texture(folha, (loc + folha_off) / folha_size).rgb * vec3(0.90, 0.875, 0.84);
	papel *= 1.0 - 0.10 * smoothstep(0.42, 0.7, f_fbm(tela / 95.0 + 2.0));
	COLOR = vec4(papel, a);
}
