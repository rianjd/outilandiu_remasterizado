shader_type canvas_item;
// Fundo do menu de pausa: o jogo congelado, dessaturado e escurecido.

uniform sampler2D screen_tex : hint_screen_texture, filter_nearest;
uniform float desaturate : hint_range(0.0, 1.0) = 0.75;
uniform float darken : hint_range(0.0, 1.0) = 0.5;

void fragment() {
	vec3 c = texture(screen_tex, SCREEN_UV).rgb;
	float g = dot(c, vec3(0.299, 0.587, 0.114));
	vec3 tinted = mix(c, vec3(g) * vec3(0.92, 0.88, 1.0), desaturate);
	COLOR = vec4(tinted * (1.0 - darken), 1.0);
}
