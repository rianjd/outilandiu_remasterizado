shader_type canvas_item;
// A folha velha do mapa, em px da folha: fibras, manchas, ferrugem e vincos. O WorldMap
// desenha isto uma vez só numa textura; a folha (map_paper) e o que não foi explorado
// (map_fog) usam a mesma, por isso o não explorado parece papel em branco.

uniform vec2 size = vec2(864.0, 672.0);

float f_hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float f_noise(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(f_hash(i), f_hash(i + vec2(1.0, 0.0)), u.x), mix(f_hash(i + vec2(0.0, 1.0)), f_hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
float f_fbm(vec2 p) { float v = 0.0; float a = 0.5; for (int i = 0; i < 5; i++) { v += a * f_noise(p); p = p * 2.03 + 11.7; a *= 0.5; } return v; }

// vinco: sombra de um lado, luz do outro, mais gasto em alguns trechos
float f_vinco(float d, float gasto) { return (smoothstep(3.0, 0.0, abs(d - 1.0)) * -0.075 + smoothstep(3.0, 0.0, abs(d + 2.0)) * 0.05) * (0.45 + gasto); }

vec3 folha(vec2 px) {
	vec3 papel = vec3(0.845, 0.765, 0.60);
	papel *= 0.87 + 0.24 * f_fbm(px / 150.0);
	papel *= 1.0 + 0.055 * (f_noise(px / 1.7) - 0.5) + 0.03 * (f_hash(floor(px)) - 0.5);
	// fibras em duas direções
	papel *= 1.0 - 0.05 * smoothstep(0.62, 1.0, f_noise(vec2(px.x / 46.0 + px.y / 90.0, px.y / 1.5)));
	papel *= 1.0 - 0.035 * smoothstep(0.66, 1.0, f_noise(vec2(px.x / 1.6, px.y / 38.0)));
	// manchas de umidade, com a beira mais escura
	float m = f_fbm(px / 210.0 + 7.3);
	papel = mix(papel, papel * vec3(0.86, 0.77, 0.62), smoothstep(0.52, 0.66, m) * 0.6);
	papel *= 1.0 - 0.09 * smoothstep(0.022, 0.0, abs(m - 0.54)) * f_noise(px / 30.0);
	// pontinhos de ferrugem
	vec2 c = floor(px / 34.0);
	vec2 o = vec2(f_hash(c), f_hash(c + 9.1)) * 30.0 + 2.0;
	float r = f_hash(c + 3.7);
	papel = mix(papel, vec3(0.52, 0.34, 0.18), step(0.86, r) * smoothstep(1.0 + r * 1.6, 0.0, length(px - c * 34.0 - o)) * 0.5);
	// dobras de quem guardou o mapa no bolso
	float g = f_noise(px / 40.0) * 1.1;
	papel += f_vinco(px.x - size.x * 0.5 + 2.0 * f_noise(vec2(px.y / 60.0, 1.0)), g);
	papel += f_vinco(px.x - size.x * 0.25, g * 0.7) * 0.6;
	papel += f_vinco(px.x - size.x * 0.75, g * 0.7) * 0.6;
	papel += f_vinco(px.y - size.y * 0.5 + 2.0 * f_noise(vec2(px.x / 60.0, 4.0)), g);
	return papel;
}

void fragment() { COLOR = vec4(folha(UV * size), 1.0); }
