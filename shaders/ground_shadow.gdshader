// Sombra no chão: corpo (elipse) + dois pés que acompanham a passada.
// Degraus de pixel (sem degradê liso), cor puxada para o roxo.
shader_type canvas_item;

uniform vec4 tint : source_color = vec4(0.10, 0.07, 0.14, 1.0);
uniform float strength = 0.34;
uniform vec2 size_px = vec2(24.0, 12.0);
uniform vec2 body_r = vec2(7.0, 2.5);     // raio do corpo (px)
uniform vec2 foot_r = vec2(2.5, 1.4);     // raio de cada pé (px)
uniform vec2 foot_a = vec2(-2.0, 0.0);    // centro dos pés, a partir do centro (px)
uniform vec2 foot_b = vec2(2.0, 0.0);
uniform float size_a = 1.0;               // pé erguido encolhe
uniform float size_b = 1.0;
uniform vec2 centro = vec2(0.0);          // do corpo (criatura: muda a cada quadro)
uniform float giro = 0.0;                 // do corpo, em radianos
uniform vec2 borda = vec2(1.25, 1.5);     // até onde vão os dois degraus de fora

float band(float d) {
	return d < 1.0 ? 1.0 : (d < borda.x ? 0.45 : (d < borda.y ? 0.2 : 0.0));
}

void fragment() {
	vec2 p = floor(UV * size_px) + 0.5 - size_px * 0.5;
	vec2 q = p - centro;
	q = vec2(q.x * cos(giro) + q.y * sin(giro), q.y * cos(giro) - q.x * sin(giro));
	float a = band(length(q / body_r));
	a = max(a, band(length((p - foot_a) / (foot_r * max(size_a, 0.01)))));
	a = max(a, band(length((p - foot_b) / (foot_r * max(size_b, 0.01)))));
	COLOR = vec4(tint.rgb, a * strength);
}
