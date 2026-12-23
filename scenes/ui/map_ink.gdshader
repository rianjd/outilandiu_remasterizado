shader_type canvas_item;
// Terreno do mapa (WorldMap) a bico de pena sobre a folha: só tinta e uma aguada fraca do
// bioma. Costa, rios, estradas e ruas saem das grades do mundo (1 célula = 1 tile), então
// o traço é exato em qualquer zoom; um tremor de 1 a 2 px tira o ar de desenho técnico.

uniform sampler2D agua : filter_linear, hint_default_white;      // distância até a costa (terra +, água -)
uniform vec2 agua_faixa = vec2(-8.0, 4.0);                       // tiles em 0 e em 1
uniform sampler2D trilha : filter_linear, hint_default_black;    // estradas e ruas
uniform sampler2D bioma : filter_nearest, hint_default_black;    // índice + 1
uniform vec3 aguada[24] : source_color;                          // cor por bioma (data/ui/mapa.json)
uniform float tile_px = 1.0;                                     // px de tela por tile

const vec3 TINTA = vec3(0.24, 0.155, 0.09);

float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
float fbm(vec2 p) { float v = 0.0; float a = 0.5; for (int i = 0; i < 3; i++) { v += a * noise(p); p *= 2.03; a *= 0.5; } return v * 1.1; }
float linha(float v, float w) { return 1.0 - smoothstep(w * 0.5, w * 0.5 + 0.9, abs(v)); }

void fragment() {
	vec2 passo = fwidth(UV);
	vec2 tela = UV / passo;
	vec2 treme = (vec2(noise(tela / 13.0), noise(tela / 13.0 + 40.0)) - 0.5) * 2.6;
	vec2 uv = UV + treme * passo;
	float pena = 0.72 + 0.5 * noise(tela / 21.0 + 9.0);          // a pena carrega e descarrega
	float seco = 0.78 + 0.3 * noise(tela / 2.3);

	float d = mix(agua_faixa.x, agua_faixa.y, texture(agua, uv).r) * tile_px;   // px até a costa
	float mar = smoothstep(0.5, -0.5, d);

	// aguada: pigmento fraco e desigual, com a beira do bioma borrada pela água
	vec2 borra = (vec2(fbm(tela / 34.0), fbm(tela / 34.0 + 17.0)) - 0.5) * 46.0 * passo;
	int b = int(texture(bioma, UV + borra).r * 255.0 + 0.5) - 1;
	vec3 cor = b >= 0 ? aguada[min(b, 23)] : vec3(0.6, 0.5, 0.35);
	float pig = fbm(tela / 60.0 + 3.0);
	float a_cor = (0.12 + 0.26 * smoothstep(0.25, 0.75, pig)) * (1.0 - mar);
	float granulado = 0.85 + 0.3 * noise(tela / 1.6);
	a_cor *= granulado;
	// sombra de aguada na terra junto da água
	a_cor += 0.10 * (1.0 - mar) * (1.0 - smoothstep(0.0, 9.0, d));

	// água: papel limpo, um azul bem fraco e riscos deitados que rareiam longe da margem
	float fundo = -d;
	cor = mix(cor, vec3(0.33, 0.42, 0.44), mar);
	a_cor = mix(a_cor, 0.16 + 0.12 * pig, mar);
	float fio = linha(mod(tela.y + 1.6 * sin(tela.x / 17.0) + treme.y, 5.0) - 2.5, 0.35);
	float risco = fio * smoothstep(0.34, 0.5, noise(vec2(tela.x / 24.0, floor(tela.y / 5.0) * 3.7)));
	float perto_margem = smoothstep(26.0, 3.0, fundo + 14.0 * noise(vec2(tela.x / 40.0, floor(tela.y / 5.0))));
	float onda = mar * risco * perto_margem * 0.62;

	// caminhos exatos, só quando um tile já tem tamanho na tela: dois traços e papel no meio
	float perto = smoothstep(1.7, 2.2, tile_px);
	float cam = texture(trilha, uv).r;
	float dc = (cam - 0.5) * tile_px * 1.6;
	float dentro = smoothstep(-0.5, 0.5, dc) * perto;
	a_cor *= 1.0 - dentro * 0.92;
	float beira = linha(dc, 0.7) * perto * smoothstep(0.12, 0.34, fwidth(cam) * tile_px);

	float costa = linha(d, 1.0 * pena);
	float t = max(max(costa * 0.95, onda), beira * 0.85) * seco * min(pena + 0.25, 1.0);
	// tinta por cima da aguada
	float a = t + a_cor * (1.0 - t);
	COLOR = vec4(mix(cor, TINTA, t / max(a, 0.001)), a);
}
