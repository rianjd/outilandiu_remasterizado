// Magia "viva": os pixels de dentro da bola (núcleo e borda) escorrem e giram
// como lava, sem mudar a silhueta. Fluxo = curl de um ruído que evolui no tempo,
// medido em pixels da textura (a arte continua pixelada).
shader_type canvas_item;

uniform float amp = 1.6;      // deslocamento máximo, em pixels da arte
uniform float speed = 0.9;
uniform float cell = 3.5;     // tamanho dos redemoinhos, em pixels da arte

float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float n(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h(i), h(i + vec2(1.0, 0.0)), f.x), mix(h(i + vec2(0.0, 1.0)), h(i + vec2(1.0, 1.0)), f.x), f.y);
}
float field(vec2 q, float t) {
	return n(q + vec2(t, -t * 0.6)) + 0.5 * n(q * 2.1 - vec2(t * 1.3, t * 0.4));
}

varying vec4 vcol;
void vertex() { vcol = COLOR; }

void fragment() {
	vec2 px = UV / TEXTURE_PIXEL_SIZE;
	vec4 o = texture(TEXTURE, UV);
	if (o.a <= 0.0) {
		COLOR = o * vcol;
	} else {
		float t = TIME * speed;
		vec2 q = px / cell;
		float e = 0.35;
		float dx = field(q + vec2(e, 0.0), t) - field(q - vec2(e, 0.0), t);
		float dy = field(q + vec2(0.0, e), t) - field(q - vec2(0.0, e), t);
		vec2 d = vec2(dy, -dx) / (2.0 * e) * amp;
		vec2 src = floor(px + d) + 0.5;
		vec4 c = texture(TEXTURE, src * TEXTURE_PIXEL_SIZE);
		COLOR = (c.a > 0.0 ? c : o) * vcol;
	}
}
