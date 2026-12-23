shader_type canvas_item;
// Clarão discreto na borda da tela (PointHints.gd): luz difusa que sai de fora
// do quadro, sem borda, respirando devagar.

const int MAX_SPOTS = 4;
uniform vec4 spots[MAX_SPOTS];    // x, y (px da tela), raio (px), força 0..1
uniform vec4 tints[MAX_SPOTS];    // rgb
uniform vec2 screen = vec2(900.0, 700.0);
uniform float pixel = 3.0;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
		mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

void fragment() {
	vec2 p = (floor(UV * screen / pixel) + 0.5) * pixel;
	vec3 rgb = vec3(0.0);
	float a = 0.0;
	for (int i = 0; i < MAX_SPOTS; i++) {
		if (spots[i].w <= 0.0) {
			continue;
		}
		float n = noise(p * 0.012 + vec2(TIME * 0.12, float(i) * 9.0 - TIME * 0.08));
		float d = length(p - spots[i].xy) / (spots[i].z * (0.85 + 0.3 * n));
		float v = clamp(1.0 - d, 0.0, 1.0);
		v = v * v * (3.0 - 2.0 * v) * spots[i].w * (0.88 + 0.12 * sin(TIME * 1.6 + float(i)));
		if (v > a) {
			a = v;
			rgb = tints[i].rgb;
		}
	}
	COLOR = vec4(rgb, a);
}
