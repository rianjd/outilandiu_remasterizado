shader_type canvas_item;
// Vinheta colorida nas bordas da tela (dano / vida baixa / tela inicial).

uniform vec4 tint : source_color = vec4(0.55, 0.04, 0.04, 1.0);
uniform float intensity : hint_range(0.0, 1.0) = 0.0;
uniform float inner = 0.35;   // raio onde a vinheta começa
uniform float outer = 0.85;   // raio onde chega à opacidade máxima

void fragment() {
	vec2 p = UV - 0.5;
	p.x *= 1.15;                       // tela levemente mais larga que alta
	float d = length(p) * 1.4;
	float a = smoothstep(inner, outer, d) * intensity;
	COLOR = vec4(tint.rgb, a * tint.a);
}
