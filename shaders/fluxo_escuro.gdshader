shader_type canvas_item;
render_mode unshaded;
#include "res://shaders/fluxo.gdshaderinc"
// O escuro entre uma vida e outra (DeathScreen): veias de Fluxo que correm devagar, mais fundas
// atrás do texto. Nasce de onde o corpo caiu.
uniform vec2 tamanho = vec2(900.0, 700.0);
uniform vec2 origem = vec2(450.0, 350.0);
uniform vec3 fundo : source_color = vec3(0.043, 0.035, 0.055);
uniform float px = 2.0;
uniform float tempo = 0.0;
uniform float escuro = 0.0;          // 0 a 1: o preto
uniform float abre = 0.0;            // px: até onde o Fluxo já chegou
uniform float pulso = 0.0;           // 0 a 1: a voz

void fragment() {
	vec2 p = floor(UV * tamanho / px);
	vec2 q = p * 0.0125;
	vec2 torce = vec2(camadas(q * 1.2 + vec2(0.0, tempo * 0.035)), camadas(q * 1.2 + vec2(5.2, -tempo * 0.03)));
	float n = camadas(q * vec2(0.8, 1.25) + torce * 1.9 + vec2(tempo * 0.02, tempo * 0.05));
	float veia = pow(max(1.0 - abs(n - 0.5) * 6.5, 0.0), 1.6);
	veia *= smoothstep(0.32, 0.68, camadas(q * 0.7 + vec2(9.0, tempo * 0.03)));      // some e volta: não é uma rede inteira
	float de_longe = length((UV * tamanho - origem) * vec2(1.0, 1.15)) + (n - 0.5) * 190.0;
	float chegou = 1.0 - smoothstep(abre * 0.72, abre + 1.0, de_longe);
	float texto = smoothstep(0.3, 0.92, length((UV - 0.5) * vec2(1.9, 1.7)));
	float v = veia * chegou * mix(0.36, 1.0, texto) * (0.78 + 0.22 * pulso) * mix(8.5, 5.2, escuro) + chegou * 0.35 * n;
	float k = floor(v + ponto(p) * 0.4);
	if (k < 1.0) {
		COLOR = vec4(fundo, escuro);
	} else {
		// sobre o mundo, só os fios, acesos; o halo e o fundo de cada um vêm com o escuro
		vec3 c = k < 2.0 ? mix(fundo, TOM[0], 0.38) : (k < 3.0 ? mix(fundo, TOM[0], 0.8) : (k < 4.0 ? TOM[1] : TOM[2]));
		vec3 aceso = k < 3.0 ? TOM[2] : (k < 4.0 ? TOM[3] : TOM[4]);
		COLOR = k < 2.0 ? vec4(c, escuro) : vec4(mix(aceso, c, smoothstep(0.35, 1.0, escuro)), 1.0);
	}
}
