shader_type canvas_item;
// Personagem dentro d'água (Player): abaixo da linha d'água o corpo quase some
// (vulto fraco tingido de água), na linha um risquinho claro de superfície.
// Posto no AnimatedSprite2D do corpo; as camadas (cabelo, roupa) herdam
// (use_parent_material). A origem do nó é o pé: y local negativo = acima do pé.
uniform float water_line = 0.0;          // px acima do pé (0 = fora d'água)
uniform float under_alpha = 0.2;         // vulto embaixo d'água
uniform vec3 water_tint : source_color = vec3(0.35, 0.56, 0.56);
uniform vec3 surface : source_color = vec3(0.86, 0.96, 0.94);

varying float ly;

void vertex() {
	ly = VERTEX.y;
}

void fragment() {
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
