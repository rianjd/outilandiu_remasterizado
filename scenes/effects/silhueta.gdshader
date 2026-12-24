shader_type canvas_item;
// Só o recorte da folha, na cor do nó (Silhueta.gd).
varying vec4 tom;

void vertex() {
	tom = COLOR;
}

void fragment() {
	COLOR = vec4(tom.rgb, step(0.4, texture(TEXTURE, UV).a) * tom.a);
}
