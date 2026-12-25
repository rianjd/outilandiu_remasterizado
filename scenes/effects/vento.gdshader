shader_type canvas_item;
// Riscos de velocidade nas bordas da tela (Efeitos.gd): correm contra o movimento, em pixels
// do mundo, e deixam o meio livre para se ver a luta.
uniform vec2 rumo = vec2(1.0, 0.0);
uniform float forca = 0.0;
uniform float px = 1.6;                  // px da tela por px do mundo
uniform float corre = 0.0;               // px do mundo já percorridos
uniform vec3 cor : source_color = vec3(0.95, 0.94, 0.88);

float sorte(float n) {
	return fract(sin(n * 127.1) * 43758.5453);
}

void fragment() {
	vec2 meia = 0.5 / SCREEN_PIXEL_SIZE / px;
	vec2 p = floor(UV / SCREEN_PIXEL_SIZE / px);
	vec2 c = p - floor(meia);
	float faixa = floor(dot(c, vec2(-rumo.y, rumo.x)));
	float h = sorte(faixa);
	float comp = 150.0 + 190.0 * sorte(faixa + 31.0);
	float s = fract((dot(c, rumo) + corre * (0.8 + 0.5 * h)) / comp + sorte(faixa + 7.0));
	float traco = step(0.9, h) * smoothstep(0.0, 0.16, s) * step(s, 0.2);
	float borda = smoothstep(0.45, 1.0, length(c / meia));
	COLOR = vec4(cor, traco * borda * forca);
}
