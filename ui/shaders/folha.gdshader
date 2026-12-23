shader_type canvas_item;
// Folha de papel em pixel de 2x2: nota solta (tipo 0) ou caderno aberto (tipo 1). Cores: data/ui/folhas.json.
uniform vec2 size = vec2(420.0, 300.0);
uniform int tipo = 0;
uniform float pauta = 24.0;      // distância entre as linhas do caderno
uniform float topo = 62.0;       // onde a primeira linha fica
uniform float semente = 0.0;
uniform vec3 papel[5] : source_color;     // papel, do claro ao escuro
uniform vec3 couro[3] : source_color;

float hash(vec2 p) { p += semente; return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
}
float fbm(vec2 p) { float v = 0.0; float a = 0.5; for (int i = 0; i < 4; i++) { v += a * noise(p); p *= 2.03; a *= 0.5; } return v; }
// tom em faixas chapadas, com pontilhado só na divisa
vec3 faixa(float v, vec2 c) {
	float s = clamp(v, 0.0, 0.999) * 5.0;
	float f = fract(s);
	float xad = mod(c.x + c.y, 2.0);
	float i = floor(s) + ((f > 0.93 && xad > 0.5) ? 1.0 : 0.0);
	return papel[int(clamp(i, 0.0, 4.0))];
}
float caixa(vec2 p, vec2 meio, float r) { vec2 q = abs(p) - meio + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }

void fragment() {
	vec2 c = floor(UV * size / 2.0);
	vec2 px = c * 2.0 + 1.0;
	vec2 d2 = min(px, size - px);
	float e = min(d2.x, d2.y);
	vec4 o = vec4(0.0);
	float mancha = smoothstep(0.56, 0.74, fbm(px / 120.0 + 3.7));
	if (tipo == 0) {
		// beira rasgada: poucos dentes, de tamanhos diferentes
		float corte = 2.0 + 8.0 * smoothstep(0.5, 0.85, noise(px / 26.0)) + 2.5 * noise(px / 9.0);
		float v = 0.10 + 0.24 * fbm(px / 70.0) + 0.26 * mancha;
		v += 0.42 * (1.0 - smoothstep(0.0, 26.0, e - corte));
		vec2 dobra = abs(px - size * vec2(0.5, 0.5));
		v += 0.14 * (1.0 - step(2.0, dobra.y)) - 0.12 * (1.0 - step(2.0, abs(px.y - size.y * 0.5 - 2.0)));
		if (e > corte) o = vec4(faixa(v, c), 1.0);
	} else {
		vec2 m = px - size * 0.5;
		float capa = caixa(m, size * 0.5, 10.0);
		float lx = abs(m.x);
		if (capa < 0.0) {
			float g = fbm(px / 9.0);
			o = vec4(couro[capa > -4.0 ? 2 : (g > 0.55 ? 0 : 1)], 1.0);
			if (lx < 12.0) o.rgb = couro[2];
		}
		// miolo: as folhas de baixo aparecem na beira de fora
		float miolo = caixa(m, size * 0.5 - vec2(12.0, 10.0), 4.0);
		if (miolo < 0.0) {
			float beira = size.x * 0.5 - 12.0 - lx;
			float fundo = size.y - 10.0 - px.y;
			float lado = min(beira, fundo);
			if (lado < 8.0) {
				o = vec4(papel[mod(floor(lado / 2.0), 2.0) < 0.5 ? 3 : 1], 1.0);
			} else {
				float v = 0.06 + 0.22 * fbm(px / 80.0) + 0.24 * mancha;
				v += 0.62 * pow(1.0 - smoothstep(0.0, 34.0, lx), 1.6);                 // sombra da lombada
				v += 0.16 * (1.0 - smoothstep(0.0, 14.0, min(lado - 8.0, px.y - 10.0)));
				vec3 cor = faixa(v, c);
				float ly = px.y - topo;
				if (ly > -1.0 && mod(ly, pauta) < 2.0 && lx > 22.0 && beira > 22.0 && fundo > 26.0)
					cor = mix(cor, papel[3], 0.55);
				if (lx < 2.0) cor = papel[4] * 0.7;
				o = vec4(cor, 1.0);
			}
		}
	}
	COLOR = o;
}
