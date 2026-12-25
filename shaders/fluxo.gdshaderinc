// O Fluxo que se vê (scenes/effects/Fluxo.gd): a cor da pedra da mina, em faixas chapadas; só um
// fio de pontilhado onde duas faixas se encontram.
const vec3 TOM[5] = {vec3(0.173, 0.290, 0.439), vec3(0.243, 0.424, 0.573), vec3(0.376, 0.596, 0.706), vec3(0.463, 0.698, 0.808), vec3(0.745, 0.902, 0.933)};

float sorte(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float ruido(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(sorte(i), sorte(i + vec2(1.0, 0.0)), f.x), mix(sorte(i + vec2(0.0, 1.0)), sorte(i + vec2(1.0)), f.x), f.y);
}

float camadas(vec2 p) {
	return ruido(p) * 0.55 + ruido(p * 2.03 + 17.0) * 0.3 + ruido(p * 4.1 + 41.0) * 0.15;
}

// -0,5 a 0,5, em xadrez 4 x 4
float ponto(vec2 p) {
	ivec2 q = ivec2(p) & ivec2(3);
	int m[16] = {0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5};
	return (float(m[q.y * 4 + q.x]) + 0.5) / 16.0 - 0.5;
}
