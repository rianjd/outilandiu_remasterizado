shader_type canvas_item;
// Todo personagem. 1) Troca de cores (Aparencia.pinta): cada cor de[i] da folha vira
// para[i] (pele, olhos, barba...). 2) Dentro d'água: abaixo da linha d'água o corpo quase some
// (vulto fraco tingido de água), na linha um risquinho claro de superfície.
// Posto no AnimatedSprite2D do corpo; as camadas (cabelo, roupa) herdam
// (use_parent_material). A origem do nó é o pé: y local negativo = acima do pé.
uniform float water_line = 0.0;          // px acima do pé (0 = fora d'água)
uniform float under_alpha = 0.2;         // vulto embaixo d'água
uniform vec3 water_tint : source_color = vec3(0.35, 0.56, 0.56);
uniform vec3 surface : source_color = vec3(0.86, 0.96, 0.94);

uniform float clarao : hint_range(0.0, 1.0) = 0.0;   // 3) Levou um golpe: some no branco (Efeitos.gd)

uniform int cores = 0;                   // quantas trocas valem
uniform vec3 de[48];                     // cor como está na folha (Aparencia.MAX_CORES)
uniform vec3 para[48];

varying float ly;

void vertex() {
	ly = VERTEX.y;
}

void fragment() {
	vec3 folha = texture(TEXTURE, UV).rgb;
	for (int i = 0; i < cores; i++) {
		vec3 d = abs(folha - de[i]);
		if (d.r + d.g + d.b < 0.006) {
			COLOR.rgb *= para[i] / max(folha, vec3(0.004));     // conserva o tom do nó (modulate)
			break;
		}
	}
	COLOR.rgb = mix(COLOR.rgb, vec3(1.0, 0.97, 0.9), clarao);
	if (water_line > 0.0) {
		float h = -ly;
		if (h < water_line - 0.5) {
			COLOR.rgb = mix(COLOR.rgb, water_tint, 0.6);
			COLOR.a *= under_alpha;
		} else if (h < water_line + 0.5) {
			COLOR.rgb = mix(COLOR.rgb, surface, 0.55);
		}
	}
}
