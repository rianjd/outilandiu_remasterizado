shader_type canvas_item;
render_mode unshaded;
// Borrão de movimento só na borda da tela (Efeitos.gd). O meio fica como está e não lê a tela;
// na borda são 5 leituras por pixel, e o borrão cresce do meio para fora.

uniform sampler2D tela : hint_screen_texture, repeat_disable, filter_linear;
uniform vec2 rastro;                       // px da tela, no rumo do movimento: de ponta a ponta
uniform vec2 borda = vec2(0.5, 1.1);       // onde começa e onde é cheio (0 = meio, 1 = beirada)

void fragment() {
	float m = smoothstep(borda.x, borda.y, length(SCREEN_UV * 2.0 - 1.0));
	if (m <= 0.0) {
		discard;
	}
	vec2 p = rastro * SCREEN_PIXEL_SIZE * m * 0.25;
	vec3 c = texture(tela, SCREEN_UV).rgb * 2.0;
	c += (texture(tela, SCREEN_UV + p).rgb + texture(tela, SCREEN_UV - p).rgb) * 2.0;
	c += texture(tela, SCREEN_UV + p * 2.0).rgb + texture(tela, SCREEN_UV - p * 2.0).rgb;
	COLOR = vec4(c / 8.0, 1.0);
}
