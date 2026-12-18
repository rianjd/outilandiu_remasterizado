shader_type canvas_item;
// Camada de chão inteira (o ChunkStreamer põe no layer_root do chão; os chunks herdam):
// grama contínua, costa suave, praias, barrancos e a água com profundidade.
// Sem render_mode unshaded: CanvasModulate e Light2D (dia/noite, tochas) continuam valendo.
#include "res://shaders/ground.gdshaderinc"

varying vec2 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	// COLOR já chega como textura x modulate
	COLOR.rgb = ground_color(COLOR.rgb, world);
}
