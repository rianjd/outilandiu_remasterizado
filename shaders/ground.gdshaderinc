// Chão do mundo, pixel a pixel em coordenadas de mundo (nada segue a grade de 16 px):
//
//  1) grama: a cor-chave GRASS_KEY (verde dos tiles de grama, marcado por
//     tools/tiles/chibify.py) vira a textura contínua grass_tex (tools/tiles/grass_texture.py);
//  2) costa: water_sdf = distância com sinal até a costa, em tiles (terra +, água -),
//     gerada por tools/world/build_world.py. Filtro bilinear + ondulação de ruído:
//     a margem sai suave, sem degraus. Ao longo da costa uma mancha de ruído escolhe
//     entre PRAIA (areia, conchas raras, ondinha que vai e volta) e BARRANCO (degrau
//     de terra da grama para a água, mais alto onde a água fica embaixo);
//  3) água por profundidade (mesmos limites de scenes/world/Water.gd): raso claro
//     (a areia aparece), fundo, alto mar escuro; ondinhas que andam no fundo;
// Tudo usa o pixel inteiro do mundo (floor + 0.5): bordas nítidas de pixel art.

uniform sampler2D grass_tex : filter_nearest, repeat_enable;
uniform sampler2D beach_decor : filter_nearest;
uniform sampler2D water_sdf : filter_linear, repeat_disable;
uniform vec2 water_cells = vec2(1.0, 1.0);
uniform vec2 water_range = vec2(-8.0, 4.0);
uniform bool has_water = false;
// ladrilho das ruas (cores do topo do bloco de tijolo do EPIC RPG) e a franja de
// grama das bordas (images/pack/road_fringe.png: pé da muralha achatado em 3 px)
uniform sampler2D road_fringe : filter_nearest, repeat_enable;
// Ruas da cidade por perto (TownFloor.gd; mapa: tools/world/ruas.py)
uniform int town_mode = 0;                                      // 0 nenhuma, 1 ladrilho, 2 folha de peças
uniform vec4 town_rect = vec4(0.0, 0.0, 1.0, 1.0);              // x, y, largura, altura (px)
uniform sampler2D town_map : filter_linear, repeat_disable;     // r força, g tipo + 1, b força sem esmaecer, a tipos por perto (bits)
uniform sampler2D town_sheet : filter_nearest, repeat_disable;  // principal, principal n-s, ruela, ruela n-s, praça, borda
uniform sampler2D town_pieces : filter_nearest, repeat_disable; // por pixel: rg = até o meio da peça (+128), b = limiar
uniform float town_bed = 0.3;                                   // > 1: sem terra embaixo
uniform bool town_shadow = true;
uniform float town_edge = 0.0;                                  // fiada da borda: até que força vai (0 = não tem)
uniform sampler2D snow_tex : filter_nearest, repeat_enable;     // neve contínua (como a grama)
uniform sampler2D snow_mask : filter_linear, repeat_disable;   // snow.bin: região de neve
uniform bool has_snow = false;
uniform bool animate = true;
// água do Forgotten Memories (tools: images/TilesetGrass/water_fm.png): 6 quadros x 3
// variantes de 32x32; só as linhas de cáustica entram, por cima das cores de profundidade
uniform sampler2D water_fm : filter_nearest, repeat_disable;
uniform bool has_water_fm = false;
const vec3 WFM_BASE = vec3(76.0, 141.0, 157.0) / 255.0;
const vec3 WFM_REF = vec3(110.0, 163.0, 153.0) / 255.0;   // raso da grama: lá a cáustica entra inteira
// continente (tools/world/gen_continent.py): bioma por célula, altitude e tons por bioma
uniform sampler2D biome_mask : filter_nearest, repeat_disable;   // biome.bin (índice+1)
uniform sampler2D height_map : filter_linear, repeat_disable;    // height.bin
uniform sampler2D biome_atlas : filter_nearest, repeat_disable;  // tools/tiles/biome_textures.py: 4x4 células
const float BIOME_CELL = 512.0;
uniform sampler2D trail_mask : filter_linear, repeat_disable;    // trail.bin: estradas de terra
uniform bool has_trail = false;
// ambiente por bioma (data/world/ambiente.json, posto por scenes/world/BiomeAmbience.gd)
uniform sampler2D path_atlas : filter_nearest, repeat_disable;       // tools/tiles/path_textures.py: 4x4 células
uniform float path_blend[15];                                        // quanto a beira da estrada se mistura ao chão
uniform sampler2D border_map : filter_nearest, repeat_disable;        // r, g = biomas da divisa mais perto; 0 = longe
uniform sampler2D noise_map : filter_linear, repeat_enable;
uniform vec4 edge_patch[15];                                         // forma com que o chão avança (tabela "borda")
uniform vec4 edge_block[15];
uniform vec2 edge_grain[15];
uniform float biome_spread[15];                                      // quanto o chão do bioma se espalha na divisa
uniform sampler2DArray tint_map : filter_linear, repeat_disable;     // cores de água e margem, já misturadas entre biomas
const float PATH_CELL = 256.0;
const float T_SHALLOW = 0.0;      // camadas do tint_map (= BiomeAmbience.LAYERS)
const float T_DEEP = 1.0;
const float T_SEA = 2.0;
const float T_SHINE = 3.0;
const float T_FOAM = 4.0;
const float T_SAND_LIGHT = 5.0;
const float T_SAND = 6.0;
const float T_SAND_DARK = 7.0;
const float T_SAND_WET = 8.0;
const float T_BANK = 9.0;
const float T_BANK_DARK = 10.0;
const float T_FLOAT = 11.0;       // rgb = o que boia na beira, a = quanto cobre
// mancha da mina velha (tools/world/mina_site.py): máscara num retângulo do mundo
uniform sampler2D stain_mask : filter_linear, repeat_disable;
uniform vec4 stain_rect = vec4(0.0, 0.0, 1.0, 1.0);   // x, y, largura, altura (px)
uniform float stain_cinza = 0.0;                       // 0 = sujeira escura (rio de Brasa) .. 1 = pó cinza (lago de Tharion)
uniform float stain_amount = 0.0;                      // 0 = rio limpo .. 1 = mancha cheia
uniform bool has_biome = false;
uniform int b_grass = 1;
uniform int b_snow = 12;
uniform int b_lava = 10;
uniform int b_peak = 14;
uniform int b_ash = 9;

const vec3 GRASS_KEY = vec3(128.0, 157.0, 73.0) / 255.0;   // = GRASS_KEY de chibify.py
const vec3 SNOW_KEY = vec3(91.0, 201.0, 250.0) / 255.0;    // = SNOW_KEY de tools/tiles/hd_art.py
const float TILE = 16.0;
const float DEEP = -3.0;     // Water.DEEP
const float SEA = -15.0;     // Water.SEA

float gt_hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float gt_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(gt_hash(i), gt_hash(i + vec2(1.0, 0.0)), f.x),
	           mix(gt_hash(i + vec2(0.0, 1.0)), gt_hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

// pontilhado ordenado 2x2 (0, .5, .75, .25): transição entre tons chapados, como
// em pixel art; nada de degradê contínuo
float bayer2(vec2 p) {
	float v = mod(mod(floor(p.x), 2.0) * 2.0 + mod(floor(p.y), 2.0) * 3.0, 4.0);
	return v / 4.0 + 0.125;
}

vec4 tint(float layer, vec2 p) {
	return texture(tint_map, vec3(p / TILE / water_cells, layer));
}

float sdf(vec2 wp) {
	return mix(water_range.x, water_range.y, texture(water_sdf, wp / TILE / water_cells).r);
}

// praia (1) ou barranco (0) neste trecho da costa
float beachness(vec2 p) {
	return smoothstep(0.36, 0.66, gt_noise(p / 150.0 + 11.3));   // transição longa
}

vec3 water_color(vec2 p, float depth, float beach, float t) {
	// degradê suave entre as profundidades (com um leve granulado por pixel)
	float dj = depth + (gt_hash(p) - 0.5) * 0.35;
	vec3 shallow = tint(T_SHALLOW, p).rgb;
	vec3 w = mix(shallow, tint(T_DEEP, p).rgb, smoothstep(0.8, -DEEP, dj));
	w = mix(w, tint(T_SEA, p).rgb, smoothstep(-DEEP + 1.0, -SEA, dj));
	// raso de praia: a areia aparece por baixo
	w = mix(mix(tint(T_SAND_WET, p).rgb, shallow, 0.5), w, mix(1.0, smoothstep(0.0, 1.2, dj), beach));
	if (has_water_fm && depth > 0.15) {
		vec2 cell = floor(p / 32.0);
		vec2 tp = p - cell * 32.0;
		float row = floor(gt_hash(cell + 3.7) * 3.0);
		float fr = mod(floor(t * 4.0), 6.0);
		vec3 s = texture(water_fm, (vec2(fr * 32.0, row * 32.0) + tp) / vec2(192.0, 96.0)).rgb;
		float k = smoothstep(0.15, 1.2, depth) * (1.0 - 0.6 * smoothstep(-DEEP, -SEA, depth));
		w += (s - WFM_BASE) * 1.1 * k * shallow / WFM_REF;
	}
	// ondinhas "‿" que andam devagar (só onde não é raso de praia)
	if (depth > 0.7) {
		vec2 q = p - floor(vec2(t * 3.0, t * 1.2));
		vec2 cell = floor(q / vec2(13.0, 9.0));
		float hc = gt_hash(cell + 19.3);
		if (hc > 0.62) {
			vec2 spot = floor(vec2(gt_hash(cell + 2.1) * 7.0 + 2.0, gt_hash(cell + 5.9) * 5.0 + 2.0));
			vec2 d = floor(q - cell * vec2(13.0, 9.0)) - spot;
			float life = fract(t * 0.18 + hc * 7.0);
			float wd = life < 0.15 ? 2.0 : (life < 0.55 ? 3.0 : (life < 0.7 ? 2.0 : -1.0));
			bool crest = d.y == 0.0 && abs(d.x) <= wd - 1.0;
			bool tips = d.y == -1.0 && abs(d.x) == wd && wd > 2.0;
			if (crest || tips) {
				w = mix(w, tint(T_SHINE, p).rgb, crest ? 0.5 : 0.3);
			} else if (d.y == 1.0 && abs(d.x) <= wd - 2.0 && wd > 0.0) {
				w = w * 0.88;
			}
		}
	}
	// o que boia encostado na margem (gelo, lentilha, cinza, folha): placas que balançam
	if (depth < 1.6) {
		vec4 fl = tint(T_FLOAT, p);
		vec2 q = p + floor(vec2(sin(t * 0.5 + p.y * 0.02), 0.0) * 1.5);
		float n = gt_noise(q / 9.0) * 0.65 + gt_noise(q / 3.7 + 9.0) * 0.35;
		float lim = 1.0 - fl.a * (1.0 - depth / 1.6) * 0.85;
		if (n > lim) {
			w = n > lim + 0.03 ? fl.rgb : fl.rgb * 0.82;
		}
	}
	return w;
}

vec3 grass_at(vec2 p) {
	vec2 sz = vec2(textureSize(grass_tex, 0));
	return texture(grass_tex, (floor(p) + vec2(5.5, 11.5)) / sz).rgb;   // fora da grade de 8/16 px
}

vec3 snow_at(vec2 p) {
	vec2 sz = vec2(textureSize(snow_tex, 0));
	return texture(snow_tex, (floor(p) + vec2(7.5, 3.5)) / sz).rgb;
}

float snowness(vec2 p) {
	if (!has_snow) {
		return 0.0;
	}
	return step(0.5, texture(snow_mask, p / TILE / water_cells).r);
}

// ─── biomas do continente ────────────────────────────────────────────────────
const vec3 GR0 = vec3(90.0, 123.0, 80.0) / 255.0;
const vec3 GR1 = vec3(118.0, 143.0, 93.0) / 255.0;
const vec3 GR2 = vec3(150.0, 158.0, 96.0) / 255.0;
const vec3 GR3 = vec3(178.0, 186.0, 144.0) / 255.0;

bool same_c(vec3 a, vec3 b) {
	return all(lessThan(abs(a - b), vec3(0.01)));
}

int biome_cell(vec2 q) {
	ivec2 c = clamp(ivec2(floor(q / TILE)), ivec2(0), textureSize(biome_mask, 0) - 1);
	return clamp(int(texelFetch(biome_mask, c, 0).r * 255.0 + 0.5), 0, 14);
}

// noise_map: sorteios prontos (barato). soft = manchas suaves de `size` px; lot = um
// sorteio por célula, com as fiadas desencontradas
vec4 soft(vec2 p, float size) {
	return texture(noise_map, p / size / vec2(textureSize(noise_map, 0))) - 0.5;
}

vec4 lot(vec2 p, vec2 size) {
	vec2 c = p / size;
	c.x += 0.5 * floor(mod(c.y, 2.0));
	return texelFetch(noise_map, ivec2(mod(floor(c), vec2(textureSize(noise_map, 0)))), 0);
}

// os dois biomas da divisa mais perto (0 = longe de qualquer divisa)
ivec2 border_pair(vec2 p) {
	return ivec2(texture(border_map, p / TILE / water_cells).rg * 255.0 + 0.5);
}

// a linha da divisa faz curvas largas (a mesma para o chão e a estrada)
vec2 border_bend(vec2 p) {
	return soft(p, 67.0).xy * 84.0 + soft(p, 23.0).zw * 34.0;
}

// quanto o ponto se desloca antes de ler o bioma, com a forma do material de n (tabela
// "borda"): a parte de n que avança sobre o vizinho sai com o recorte dele
vec2 edge_offset(vec2 p, int n) {
	vec4 patch_ = edge_patch[n];                            // mancha lisa: tamanho, alongada em x, força, fiapo
	vec4 block = edge_block[n];                             // blocos: largura, altura, força, quanto entorta
	vec2 grain = edge_grain[n];                             // grão: tamanho, força
	float jag = patch_.w;                                   // fiapos de capim na borda
	vec2 mid = soft(p, 17.0).yz;
	vec2 blade = floor(vec2(gt_hash(vec2(floor(p.y), floor(p.x / 9.0) + 40.0)), gt_hash(vec2(floor(p.x), floor(p.y / 7.0)))) * jag);
	vec2 q = p + (mid * 16.0 + soft(p, 6.0).zw * 7.0) * block.w + blade;
	vec4 cell = lot(q, block.xy);
	vec4 bit = lot(q + 97.0, vec2(grain.x, max(grain.x * 0.75, 1.0)));
	return vec2(0.0, blade.y)
		+ soft(p / vec2(patch_.y, 1.0), patch_.x).xw * patch_.z
		+ vec2(cos(cell.x * 6.2832), sin(cell.x * 6.2832)) * cell.y * cell.y * block.z
		+ vec2(cos(bit.x * 6.2832), sin(bit.x * 6.2832)) * bit.y * bit.y * bit.y * grain.y;
}

// bioma no ponto. Na divisa um entra no outro, cada um com a forma do seu material
int biome_id(vec2 p) {
	ivec2 pair = border_pair(p);
	if (pair.x == 0) return biome_cell(p);
	vec2 c = p + border_bend(p) * min(biome_spread[pair.x], biome_spread[pair.y]);
	int own = biome_cell(c);
	int n = pair.x == own ? pair.y : pair.x;
	return biome_cell(c + edge_offset(p, n) * min(biome_spread[own], biome_spread[n]));
}

float height_at(vec2 p) {
	return texture(height_map, p / TILE / water_cells).r;
}

vec3 lava_at(vec2 p) {
	float t = animate ? TIME : 0.0;
	float n = gt_noise(p / 11.0 + vec2(t * 0.25, t * 0.1)) * 0.6 + gt_noise(p / 4.0 - vec2(t * 0.4, 0.0)) * 0.4;
	n = floor(n * 5.0) / 5.0;
	vec3 c = mix(vec3(0.55, 0.10, 0.05), vec3(0.95, 0.45, 0.10), n);
	if (n > 0.75) c = vec3(1.0, 0.82, 0.35);
	if (gt_noise(p / 7.0 + 40.0) < 0.22) c = vec3(0.20, 0.10, 0.09);   // crosta
	return c;
}

vec3 biome_color(vec2 p, int b) {
	if (b == b_snow) return snow_at(p);
	if (b == b_lava) return lava_at(p);
	if (b <= b_grass) return grass_at(p);
	int i = b - 1;
	vec2 cell = vec2(float(i % 4), float(i / 4)) * BIOME_CELL;
	vec2 l = mod(floor(p) + vec2(3.0, 9.0), BIOME_CELL);     // fora da grade de 16 px
	return texelFetch(biome_atlas, ivec2(cell + l), 0).rgb;
}

// chão base (sem caminho/água): bioma + relevo sombreado + neve nos cumes
vec3 base_at(vec2 p) {
	if (!has_biome) return grass_at(p);
	int b = biome_id(p);
	vec3 c = biome_color(p, b);
	if (b == b_lava) return c;
	float h = height_at(p);
	float gx = height_at(p + vec2(TILE, 0.0)) - height_at(p - vec2(TILE, 0.0));
	float gy = height_at(p + vec2(0.0, TILE)) - height_at(p - vec2(0.0, TILE));
	float sl = -(gx * 0.7 + gy) * 14.0 + (bayer2(p) - 0.5) * 0.25;
	float k = sl > 0.55 ? 1.12 : (sl > 0.18 ? 1.05 : (sl < -0.55 ? 0.80 : (sl < -0.18 ? 0.91 : 1.0)));
	if (b != b_ash && h + (gt_noise(p / 13.0) - 0.5) * 0.06 > 0.86) {
		c = snow_at(p);                                   // neve nos cumes
	}
	return c * k;
}

vec3 path_texel(vec2 p, int b) {
	int i = b - 1;
	vec2 l = mod(floor(p), PATH_CELL) + vec2(float(i % 4), float(i / 4)) * PATH_CELL;
	return texelFetch(path_atlas, ivec2(l), 0).rgb;
}

float trail_at(vec2 p) {
	return texture(trail_mask, p / TILE / water_cells).r;
}

// Terra com terra: (de, para, quanto em terços). A passagem é larga, em manchas de terra
// pisada esticadas no sentido da estrada, com dois tons do meio, torrões e pedrinhas
ivec3 trail_biomes(vec2 p) {
	if (!has_biome) return ivec3(1, 1, 0);
	ivec2 pair = border_pair(p);
	if (pair.x == 0) return ivec3(clamp(biome_cell(p), 1, 14));
	int a = min(pair.x, pair.y);
	int b = max(pair.x, pair.y);
	vec2 c = p + border_bend(p);
	float w = 0.0;                                          // parte de b em volta
	for (int i = 0; i < 12; i++) {
		float ang = float(i) * 2.4;                         // espiral: raios de 12 a 70 px
		w += biome_cell(c + vec2(cos(ang), sin(ang)) * (12.0 + float(i) * 5.3)) == b ? 1.0 / 12.0 : 0.0;
	}
	if (w < 0.04 || w > 0.96) return ivec3(a, b, w > 0.5 ? 3 : 0);
	// rumo da estrada (ângulo dobrado: ida e volta contam igual)
	vec2 dir = vec2(trail_at(p + vec2(26.0, 0.0)) + trail_at(p - vec2(26.0, 0.0)) - trail_at(p + vec2(0.0, 26.0)) - trail_at(p - vec2(0.0, 26.0)),
		trail_at(p + vec2(18.0, 18.0)) + trail_at(p - vec2(18.0, 18.0)) - trail_at(p + vec2(18.0, -18.0)) - trail_at(p - vec2(18.0, -18.0)));
	float th = 0.5 * atan(dir.y, dir.x + 1e-4);
	vec2 along = vec2(cos(th), sin(th));
	float n = 0.0;
	for (int k = -2; k <= 2; k++) {
		n += soft(p + along * float(k) * 9.0, 9.0).x / 5.0;
	}
	float v = w + n * 1.2 + (gt_hash(p) - 0.5) * 0.05;
	// torrão / pedrinha da outra terra, mais raros longe da passagem
	vec4 clod = lot(p + soft(p, 5.0).xy * 3.0, vec2(4.0, 3.0));
	v += clod.z < 0.16 ? (clod.w - 0.5) * 0.9 : 0.0;
	return ivec3(a, b, int(clamp(floor((v - 0.5) * 5.0 + 2.0), 0.0, 3.0)));
}

// Estrada de terra (fora das vilas): material de cada bioma, beira que se desfaz no chão
vec3 dirt_trail(vec3 c, vec2 p) {
	if (!has_trail) return c;
	float m = texture(trail_mask, p / TILE / water_cells).r;
	if (m < 0.03) return c;
	float e = m + (gt_noise(p / 5.0) - 0.5) * 0.32 + (gt_hash(floor(p / 2.0)) - 0.5) * 0.1;
	if (e < 0.26) return c;
	ivec3 mixed = trail_biomes(p);
	int b = mixed.z == 0 || mixed.z == 1 ? mixed.x : mixed.y;
	float solto = gt_hash(floor(p / 2.0) + 4.9);
	if (e < 0.5) {                                          // torrões soltos fora da beira
		if (solto > (e - 0.26) * path_blend[b]) return c;
	} else if (solto < (0.72 - e) * path_blend[b]) {
		return c;                                           // chão entrando na beira
	}
	vec3 col = mix(path_texel(p, mixed.x), path_texel(p, mixed.y), min(float(mixed.z), 3.0) / 3.0);
	return e > 0.5 && e < 0.57 ? col * 0.86 : col;          // beirada pisada
}

// terra da costa: chão do bioma (ou neve)
vec3 land_at(vec2 p, float sn) {
	if (has_biome) return base_at(p);
	return sn > 0.5 ? snow_at(p) : grass_at(p);
}

vec3 shore(vec3 c, vec2 p, float d, float t) {
	float sn = snowness(p);
	vec3 WET = tint(T_SAND_WET, p).rgb;
	float wob = (gt_noise(p / 9.0) - 0.5) * 0.22 + (gt_noise(p / 31.0 + 3.1) - 0.5) * 0.3;
	float dd = d + wob;
	float beach = beachness(p);
	// barranco: degrau de terra da grama para a água, mais alto onde a água fica
	// embaixo (vista de cima-frente); vai sumindo onde o trecho vira praia
	float gy = sdf(p + vec2(0.0, 3.0)) - sdf(p - vec2(0.0, 3.0));
	float face = (0.07 + 0.24 * clamp(-gy * 3.0, 0.0, 1.0)) * (1.0 - beach);
	float bw = 1.6 * beach;                                 // largura da areia (tiles)
	// borda areia/grama: linha orgânica (ruído de 7 e 19 px), sem chuvisco
	float edge = face + bw + ((gt_noise(p / 7.0) - 0.5) * 0.35 + (gt_noise(p / 19.0 + 5.0) - 0.5) * 0.45) * beach;
	// onda de praia (cartoon): a frente sobe na areia e volta; `along` corre ao
	// longo da costa (tangente do campo) para os gominhos da espuma
	float phase = gt_noise(p / 70.0) * 6.2832 + (p.x + p.y) * 0.004;
	float gx = sdf(p + vec2(3.0, 0.0)) - sdf(p - vec2(3.0, 0.0));
	vec2 tang = normalize(vec2(-gy, gx) + vec2(1e-4, 0.0));
	float along = dot(p, tang);
	float ang = t * 0.8 + phase;
	float wave = 0.5 + 0.5 * sin(ang);
	// vida da espuma: nasce quando a onda sobe, se desfaz logo que ela começa a
	// recuar e some na vazante (dissolve em pontinhos, não de uma vez)
	float life = cos(ang) > 0.0 ? smoothstep(0.05, 0.45, wave) : smoothstep(0.6, 0.97, wave);
	float keep = step(gt_hash(floor(p / 2.0) + 7.7), life);
	float swash = (-0.12 + 0.5 * wave * wave) * beach;      // frente: sobe rápido, desce devagar
	float scallop = 0.08 * abs(sin(along * 0.33));          // gominhos da crista

	if (dd >= 0.0) {
		// a costa suave avança sobre células que eram água/margem: lá vira grama
		if (sdf(floor(p / TILE) * TILE + TILE * 0.5) < 0.0) {
			c = land_at(p, sn);
		}
		if (dd < face) {
			float f = dd / face;                                // 0 na água .. 1 na grama
			c = tint(f + (bayer2(p) - 0.5) * 0.2 < 0.45 ? T_BANK_DARK : T_BANK, p).rgb;
			if (gt_hash(floor(p / 2.0) + 9.1) < 0.12) {
				c *= 0.86;                                      // pedrinhas no barranco
			}
		} else if (bw > 0.05 && dd < edge) {
			float sd = dd - face;                               // distância dentro da areia
			// areia: manchas suaves claras/escuras, grãos e marcas paralelas à água
			float n = gt_noise(p / 6.0);
			float h = gt_hash(p + 0.37);
			vec3 s = tint(T_SAND, p).rgb;
			if (h < 0.05) {
				s = tint(T_SAND_DARK, p).rgb;
			} else if (h > 0.975) {
				s = tint(T_SAND_LIGHT, p).rgb;
			} else if (n > 0.68) {
				s = mix(s, tint(T_SAND_LIGHT, p).rgb, 0.6);
			} else if (n < 0.3) {
				s = mix(s, tint(T_SAND_DARK, p).rgb, 0.35);
			}
			// tufos de grama entrando na areia perto da borda (mescla)
			if (edge - dd < 0.14 && gt_hash(floor(p / 2.0) + 1.7) < 0.4) {
				s = land_at(p, sn);
			}
			// conchas e enfeites raros, sorteados por célula
			vec2 cell = floor(p / TILE);
			float hc = gt_hash(cell + 7.7);
			if (hc < 0.07) {
				vec2 off = floor(vec2(gt_hash(cell + 3.3), gt_hash(cell + 4.4)) * 8.0);
				vec2 lp = floor(p - cell * TILE - off);
				vec2 ctr = cell * TILE + off + 4.0;
				float dc = sdf(ctr);
				if (lp.x >= 0.0 && lp.y >= 0.0 && lp.x < 8.0 && lp.y < 8.0 && dc > face + 0.6 && dc < face + bw - 0.25) {
					float kind = floor(gt_hash(cell + 1.3) * 8.0);
					vec4 dec = texture(beach_decor, (vec2(kind * 8.0, 0.0) + lp + 0.5) / vec2(64.0, 8.0));
					if (dec.a > 0.5) {
						s = dec.rgb;
					}
				}
			}
			c = s;
			float front = swash + scallop;
			if (sd < 0.42 * beach && sd > front) {
				c = mix(s, WET, 0.65);                     // areia molhada (onde a onda chegou)
			}
			if (sd < front) {
				vec3 raso = tint(T_SHALLOW, p).rgb;
				vec3 foam = tint(T_FOAM, p).rgb;
				if (sd > front - 0.12 && keep > 0.5) {
					c = mix(raso, foam, 0.6);              // crista de espuma (discreta)
					if (sd < front - 0.07 && gt_hash(floor(p / 2.0) + floor(t * 3.0)) < 0.35) {
						c = mix(raso, foam, 0.35);         // bolhinhas
					}
				} else {
					c = mix(raso, foam, 0.1);              // película d'água (chapada)
				}
			}
		} else if (bw > 0.05 && dd < edge + 0.25 && gt_hash(floor(p / 2.0) + 3.1) < 0.18 * (1.0 - (dd - edge) / 0.25)) {
			c = mix(tint(T_SAND, p).rgb, c, 0.35);                             // areia salpicada na grama
		} else if (face > 0.03 && dd < face + 0.07) {
			c *= 0.82;                                          // beirada da grama no barranco
		}
		return c;
	}
	// água
	vec3 w = water_color(p, -dd, beach, t);
	if (dd < -1.0) return w;                                   // longe da margem: sem espuma
	float depth_px = -dd * TILE;
	vec3 foam = tint(T_FOAM, p).rgb;
	if (face > 0.05) {
		// barranco: água batendo como antes (espuma rente + linha que vai e volta, picada)
		if (depth_px < 4.0) {
			float al = p.x + p.y;
			float surge = floor(1.5 + 1.5 * sin(t * 1.1 + al * 0.05));      // 0..3 px
			float broken = step(0.3, gt_hash(vec2(floor(al / 3.0), floor(t * 2.0))));
			if (depth_px < 1.0) {
				w = mix(w, foam, 0.35);
			} else if (abs(depth_px - 1.0 - surge) < 0.5 && broken > 0.5) {
				w = mix(w, foam, 0.25);
			}
		}
	} else if (beach > 0.3) {
		// praia: a crista também cobre a beira d'água quando a onda recua
		float front = swash + scallop;
		if (front < 0.0 && dd >= front) {
			w = mix(WET, tint(T_SHALLOW, p).rgb, 0.35);                 // a onda recuou: beira molhada
		} else if (dd < front && dd > front - 0.12 && keep > 0.5) {
			w = mix(w, foam, 0.6);                              // crista sobre a água
		}
		// linha de espuma fina que vem chegando antes da onda
		float inc = 0.35 + 0.35 * (1.0 - wave);
		if (abs(-dd - inc - scallop * 0.5) < 0.04 && gt_hash(vec2(floor(along / 4.0), 3.0)) < 0.75 * (1.0 - life)) {
			w = mix(w, foam, 0.35);
		}
	}
	return w;
}

const vec3 PV_TOP = vec3(213.0, 199.0, 142.0) / 255.0;
const vec3 PV_ALT = vec3(199.0, 184.0, 121.0) / 255.0;
const vec3 PV_GROOVE = vec3(189.0, 176.0, 120.0) / 255.0;
const vec3 PV_CORNER = vec3(171.0, 146.0, 98.0) / 255.0;
const float TOWN_CELL = 256.0;    // px de cada célula da folha de peças
const float PV_S = 8.0;           // altura da fileira e largura média da placa

bool pv_road(vec2 tile) {
	return texture(town_map, ((tile + 0.5) * TILE - town_rect.xy) / town_rect.zw).r > 0.5;
}

// Rua de ladrilho na grama: placas de larguras diferentes, sulco embaixo/à direita, gastas em manchas; em toda borda da rua a franja de grama do muro (3 px).
vec3 paving(vec3 c, vec2 p) {
	vec2 tile = floor(p / TILE);
	if (!pv_road(tile)) {
		return c;
	}
	vec2 f = p - tile * TILE;                       // 0.5 .. 15.5 dentro do tile
	{
		// distância (px) até cada borda que dá para fora da rua; a franja gira com a borda
		vec4 d = vec4(
			pv_road(tile + vec2(0.0, 1.0)) ? 99.0 : TILE - f.y,   // embaixo
			pv_road(tile - vec2(0.0, 1.0)) ? 99.0 : f.y,          // em cima
			pv_road(tile + vec2(1.0, 0.0)) ? 99.0 : TILE - f.x,   // direita
			pv_road(tile - vec2(1.0, 0.0)) ? 99.0 : f.x);         // esquerda
		vec2 along[4] = vec2[4](vec2(p.x, 0.0), vec2(-p.x, 0.0), vec2(-p.y, 0.0), vec2(p.y, 0.0));
		for (int i = 0; i < 4; i++) {
			if (d[i] < 3.0) {
				float row = 2.0 - floor(d[i]);
				vec4 g = texture(road_fringe, (vec2(floor(along[i].x), row) + 0.5) / vec2(textureSize(road_fringe, 0)));
				if (g.a < 0.5) {
					return c;                                     // a grama invade a placa
				}
				if (g.g * 255.0 > g.r * 255.0 + 15.0) {
					return g.rgb;
				}
			}
		}
	}
	// cada fileira começa num ponto seu e junta ou desiguala os pares de placas: sem isso o olho acha a grade
	float row = floor(p.y / PV_S);
	float x = p.x + floor(gt_hash(vec2(row, 7.7)) * 16.0);
	float pair = floor(x / (PV_S * 2.0));
	float px = mod(x, PV_S * 2.0);
	float cut = gt_hash(vec2(pair, row + 0.4));
	cut = cut < 0.2 ? 99.0 : (cut < 0.45 ? PV_S - 2.0 : (cut < 0.7 ? PV_S + 2.0 : PV_S));
	bool second = px > cut;
	vec2 id = vec2(pair * 2.0 + (second ? 1.0 : 0.0), row);
	float w = cut > 90.0 ? PV_S * 2.0 : (second ? PV_S * 2.0 - cut : cut);
	vec2 l = vec2(second ? px - cut : px, mod(p.y, PV_S));
	// gasto: manchas largas e tortas onde o rejunte abriu e o mato pegou; fora delas o piso é limpo
	float worn = gt_noise(p / 52.0 + 11.0) * 0.72 + gt_noise(p / 15.0) * 0.28;
	float k = gt_hash(id + 5.1);
	vec3 s = gt_hash(id + 3.3) < 0.35 + 0.5 * gt_noise(p / 90.0 + 30.0) ? PV_TOP : PV_ALT;
	bool gx = l.x > w - 1.0;
	bool gy = l.y > PV_S - 1.0;
	if ((gx || gy) && worn > 0.6 && gt_noise(p / 3.5 + 50.0) < min(0.55, (worn - 0.6) * 4.0)) {
		return c;                                         // mato no rejunte
	}
	if (gx && gy) {
		s = PV_CORNER;
	} else if (gx || gy) {
		s = PV_GROOVE;
	} else if (worn > 0.5 && k < 0.16) {
		vec2 q = vec2(k < 0.08 ? l.x : w - 1.0 - l.x, fract(k * 50.0) < 0.5 ? l.y : PV_S - 1.0 - l.y);
		if (q.x + q.y + gt_hash(floor(p)) * 1.6 < 1.5 + fract(k * 90.0) * 2.5) {
			s = PV_GROOVE;                                // quina gasta, em qualquer canto
		}
	} else if (k > 0.96) {
		float cx = 2.5 + floor(gt_hash(id + 8.8) * 3.0) + floor(gt_hash(vec2(id.x, id.y + floor(l.y))) * 2.0);
		if (abs(l.x - cx) < 0.5) {
			s = PV_GROOVE;                                // rachadura
		}
	}
	return s;
}

// Peça do piso que cobre p (alfa 0 = nenhuma). Ela aparece inteira ou não aparece: quem decide
// é a força da rua no meio dela, então a beira sai peça a peça.
vec4 town_piece(vec2 p) {
	vec2 cells = vec2(textureSize(town_map, 0));
	vec2 q = p - town_rect.xy;
	int near = int(texelFetch(town_map, ivec2(q / town_rect.zw * cells), 0).a * 255.0 + 0.5);
	vec2 l = mod(floor(p), TOWN_CELL);
	vec4 found = vec4(0.0);
	for (int i = 0; i < 5; i++) {
		int k = i == 0 ? 4 : i - 1;                         // praça, ruas, ruelas
		if (found.a > 0.0 || (near & (1 << k)) == 0) continue;
		ivec2 at = ivec2(l + vec2(float(k) * TOWN_CELL, 0.0));
		vec4 t = texelFetch(town_sheet, at, 0);
		if (t.a < 0.5) continue;
		vec3 piece = texelFetch(town_pieces, at, 0).rgb;
		vec2 uv = (q + floor(piece.rg * 255.0 + 0.5) - 128.0) / town_rect.zw;
		if (texture(town_map, uv).r > piece.b && int(texelFetch(town_map, ivec2(uv * cells), 0).g * 255.0 + 0.5) == k + 1) found = t;
	}
	if (town_edge > 0.0 && (near & 32) != 0) {
		ivec2 at = ivec2(l + vec2(5.0 * TOWN_CELL, 0.0));
		vec4 t = texelFetch(town_sheet, at, 0);
		vec3 piece = texelFetch(town_pieces, at, 0).rgb;
		vec4 m = texture(town_map, (q + floor(piece.rg * 255.0 + 0.5) - 128.0) / town_rect.zw);
		if (t.a > 0.5 && m.b > piece.b && m.b < town_edge && m.r > 0.85 * m.b) found = t;
	}
	return found;
}

vec3 town_floor(vec3 c, vec2 p) {
	vec2 uv = (p - town_rect.xy) / town_rect.zw;
	if (uv.x < 0.0 || uv.y < 0.0 || uv.x >= 1.0 || uv.y >= 1.0) return c;
	vec4 m = texture(town_map, uv);
	if (m.a == 0.0) return c;
	if (town_mode == 1) return paving(c, p);
	if (town_bed < 1.0) {                                   // terra do bioma por baixo das peças
		float e = m.b + (gt_noise(p / 6.0) - 0.5) * 0.34 + (gt_hash(floor(p / 2.0)) - 0.5) * 0.12;
		if (e > town_bed) c = path_texel(p, biome_id(p)) * (e < town_bed + 0.06 ? 0.88 : 1.0);
	}
	vec4 t = town_piece(p);
	if (t.a > 0.0) return t.rgb;
	return town_shadow && town_piece(p - vec2(1.0, 2.0)).a > 0.0 ? c * 0.84 : c;
}

// 3 faixas de escurecimento, pontilhado (Bayer 4x4) só onde uma faixa encontra a outra
vec3 stain(vec3 c, vec2 p) {
	vec2 uv = (p - stain_rect.xy) / stain_rect.zw;
	if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) {
		return c;
	}
	float f = texture(stain_mask, uv).r * stain_amount;
	if (f <= 0.0) {
		return c;
	}
	ivec2 q = ivec2(mod(floor(p), 4.0));
	const float BAYER[16] = float[16](0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);
	float thr = BAYER[q.y * 4 + q.x] / 16.0;
	float lv = clamp(floor(f * 3.0 + thr * 0.9 - 0.25), 0.0, 3.0);
	if (lv <= 0.0) {
		return c;
	}
	vec3 po = mix(c, vec3(dot(c, vec3(0.3, 0.55, 0.15))) * 0.55 + vec3(0.285, 0.305, 0.30), 0.27 * lv);
	return mix(c * (1.0 - 0.13 * lv) * vec3(0.92, 0.95, 1.0), po, stain_cinza);
}

vec3 ground_color(vec3 c, vec2 world_px) {
	vec2 p = floor(world_px) + 0.5;
	float t = animate ? TIME : 0.0;
	if (all(lessThan(abs(c - SNOW_KEY), vec3(0.006)))) {
		c = snow_at(p);
	} else if (all(lessThan(abs(c - GRASS_KEY), vec3(0.006)))) {
		c = has_biome ? base_at(p) : grass_at(p);
		c = dirt_trail(c, p);
		if (town_mode > 0) c = town_floor(c, p);
	}
	if (has_water) {
		float d = sdf(p);
		if (d < 1.7) {
			c = shore(c, p, d, t);
		}
	}
	if (stain_amount > 0.0) {
		c = stain(c, p);
	}
	return c;
}
