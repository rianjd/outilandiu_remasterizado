shader_type canvas_item;
// Folha velha do mapa (WorldMap), com a beira queimada e rasgada. Nenhuma textura salva.

uniform sampler2D folha : filter_linear, repeat_disable;    // map_folha desenhada uma vez
float f_hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float f_noise(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(f_hash(i), f_hash(i + vec2(1.0, 0.0)), u.x), mix(f_hash(i + vec2(0.0, 1.0)), f_hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
float f_fbm(vec2 p) { float v = 0.0; float a = 0.5; for (int i = 0; i < 3; i++) { v += a * f_noise(p); p = p * 2.03 + 11.7; a *= 0.5; } return v / 0.875 * 0.97; }

uniform vec2 size = vec2(800.0, 600.0);   // tamanho da folha em pixels de tela
uniform bool so_moldura = false;           // só a beira, para o desenho sumir antes do fim do papel
uniform vec2 margem = vec2(46.0, 62.0);    // moldura: px sem desenho nos lados e em cima/embaixo

void fragment() {
	vec2 px = UV * size;
	vec3 papel = texture(folha, UV).rgb;
	vec2 d = min(px, size - px);
	float e = min(d.x, d.y) + (f_fbm(px / 22.0) - 0.5) * 18.0;
	float queima = 1.0 - smoothstep(0.0, 60.0, e);
	papel = mix(papel, vec3(0.40, 0.27, 0.15), queima * queima * 0.85);
	float a = smoothstep(0.0, 3.0, e);
	if (so_moldura) {
		vec2 k = d / margem + (f_fbm(px / 34.0 + 3.0) - 0.5) * 0.55;
		a *= 1.0 - smoothstep(0.75, 1.25, min(k.x, k.y));
	}
	COLOR = vec4(papel, a);
}
