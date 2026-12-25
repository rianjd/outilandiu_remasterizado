shader_type canvas_item;
render_mode unshaded;
#include "res://shaders/fluxo.gdshaderinc"
// Um corpo entre a carne e o Fluxo (CanvasGroup de Fluxo.gd: o corpo e tudo o que ele veste).
// `t`: cada ponto tem a sua vez, na `ordem`; antes dela é corpo, na vez dela acende, e depois
//   some (desfaz) ou, com `vira`, era Fluxo e passa a ser corpo.
uniform sampler2D tela : hint_screen_texture, repeat_disable, filter_nearest;
uniform sampler2D ordem : repeat_enable, filter_nearest;
uniform vec2 pe = vec2(0.0);         // a origem do corpo, no espaço do grupo
uniform float cel = 1.0;             // tamanho de um ponto do desenho
uniform float t = -0.3;
uniform float tempo = 0.0;
uniform bool vira = false;

varying vec2 aqui;

void vertex() {
	aqui = VERTEX;
}

vec3 tom(float k) {
	return TOM[int(clamp(k, 0.0, 4.0))];
}

void fragment() {
	vec4 c = textureLod(tela, SCREEN_UV, 0.0);
	if (c.a > 0.0001) {
		c.rgb /= c.a;
	}
	vec2 p = floor((aqui - pe) / cel);
	float falta = texture(ordem, (p + 48.5) / 96.0).r - t;
	float claro = dot(c.rgb, vec3(0.3, 0.59, 0.11));
	float corre = camadas(p * 0.16 + vec2(tempo * 0.3, tempo * 1.1));
	if (vira) {
		if (falta > 0.0) {      // ainda é Fluxo: a luz corre por dentro da forma
			c.rgb = tom(floor(claro * 2.6 + corre * 2.8 - 0.4 + ponto(p + 64.0) * 0.5));
		} else if (falta > -0.1) {
			c.rgb = tom(falta > -0.05 ? 4.0 : 3.0);
		}
	} else if (falta < 0.0) {
		c.a = 0.0;
	} else if (falta < 0.24) {
		c.rgb = tom(floor(4.9 - falta * 16.0 + ponto(p + 64.0) * 0.5 + (claro - 0.5) * 1.2));
	}
	COLOR = c;
}
