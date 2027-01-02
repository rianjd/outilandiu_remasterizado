shader_type canvas_item;
// Correnteza de um trecho de rio, por cima da água do chão: risquinhos de luz e uma folha
// rara que andam ao longo do leito. A textura é um MAPA (tools/world/agua_sobe.py), não um
// desenho: r + g*256 = px ao longo do leito, morro acima; b = px do meio do leito (1/4 px,
// 128 = meio); a = força. Quem manda no sentido é "anda", em px somados: crescendo a água
// sobe, diminuindo desce, parado ela para. Emenda sozinho a cada VOLTA px.
uniform float anda = 0.0;
uniform float forca : hint_range(0.0, 1.0) = 1.0;
uniform vec3 brilho : source_color = vec3(0.690, 0.890, 0.900);    // espuma da margem, puxada para o frio
uniform vec3 folha : source_color = vec3(0.788, 0.482, 0.153);     // árvore de outono do pack
const float CELA = 40.0;
const float RAIA = 4.0;
const float VOLTA = 10240.0;       // fmod de "anda": 64 celas na raia mais lenta

float h2(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void fragment() {
	vec4 m = floor(texture(TEXTURE, UV) * 255.0 + 0.5);
	float s = m.r + m.g * 256.0;
	float l = (m.b - 128.0) / 4.0;
	float raia = floor(l / RAIA);
	float passo = 1.0 + 0.25 * floor(h2(vec2(raia, 3.0)) * 3.0);     // cada raia no seu passo
	float q = s - floor(anda * passo) + floor(h2(vec2(raia, 8.0)) * CELA);
	vec2 cela = vec2(mod(floor(q / CELA), 64.0), raia);
	float dentro = mod(q, CELA);
	float tam = 6.0 + floor(h2(cela + 5.0) * 15.0);
	float x = dentro - floor(h2(cela + 9.0) * (CELA - tam));
	float fila = l - raia * RAIA - (0.6 + h2(cela + 2.0) * (RAIA - 1.2));
	// reflexo largo e fraco, que dá corpo ao movimento
	float larga = floor((l + 2.0) / 9.0);
	float r = s - floor(anda) + floor(h2(vec2(larga, 21.0)) * 64.0);
	vec2 rc = vec2(mod(floor(r / 64.0), 32.0), larga);
	vec2 e = vec2((mod(r, 64.0) - 32.0) / (12.0 + 16.0 * h2(rc + 4.0)), (l + 2.0 - larga * 9.0 - 4.5) / 3.6);
	vec4 c = vec4(brilho, h2(rc) < 0.6 && dot(e, e) < 1.0 ? 0.15 : 0.0);
	if (h2(cela) < 0.62 && x >= 0.0 && x < tam && abs(fila) < 0.56) {
		float meio = 1.0 - abs(x / tam * 2.0 - 1.0);
		c = vec4(brilho, meio > 0.35 ? 0.58 : 0.30);
	}
	// a folha: uma a cada 256 px, balançando de lado
	float f = s - floor(anda) + 96.0;
	float n = mod(floor(f / 256.0), 40.0);
	vec2 d = vec2(mod(f, 256.0) - 128.0, l - (h2(vec2(n, 31.0)) - 0.5) * 10.0 - sin(s * 0.06) * 2.5);
	if (abs(d.x) + abs(d.y) * 1.3 < 2.6) {
		c = vec4(d.y > 0.4 ? folha * 0.72 : folha, 1.0);
	}
	COLOR = vec4(c.rgb, c.a * m.a / 255.0 * forca);
}
