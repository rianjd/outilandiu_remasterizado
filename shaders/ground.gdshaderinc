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
uniform sampler2D path_mask : filter_linear, repeat_disable;   // 1 = caminho (path.bin)
uniform bool has_path = false;
uniform sampler2D snow_tex : filter_nearest, repeat_enable;     // neve contínua (como a grama)
uniform sampler2D snow_mask : filter_linear, repeat_disable;   // snow.bin: região de neve
uniform bool has_snow = false;
uniform bool animate = true;
// água do Forgotten Memories (tools: images/TilesetGrass/water_fm.png): 6 quadros x 3
// variantes de 32x32; só as linhas de cáustica entram, por cima das cores de profundidade
uniform sampler2D water_fm : filter_nearest, repeat_disable;
uniform bool has_water_fm = false;
const vec3 WFM_BASE = vec3(76.0, 141.0, 157.0) / 255.0;
// continente (tools/world/gen_continent.py): bioma por célula, altitude e tons por bioma
uniform sampler2D biome_mask : filter_nearest, repeat_disable;   // biome.bin (índice+1)
uniform sampler2D height_map : filter_linear, repeat_disable;    // height.bin
uniform sampler2D biome_atlas : filter_nearest, repeat_disable;  // tools/tiles/biome_textures.py: 4x4 células
const float BIOME_CELL = 512.0;
uniform sampler2D trail_mask : filter_linear, repeat_disable;    // trail.bin: estradas de terra
uniform bool has_trail = false;
// mancha da mina velha (tools/world/mina_site.py): máscara num retângulo do mundo
uniform sampler2D stain_mask : filter_linear, repeat_disable;
uniform vec4 stain_rect = vec4(0.0, 0.0, 1.0, 1.0);   // x, y, largura, altura (px)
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

const vec3 SAND = vec3(0.86, 0.79, 0.58);
const vec3 SAND_DARK = vec3(0.76, 0.68, 0.48);
const vec3 SAND_LIGHT = vec3(0.93, 0.88, 0.70);
const vec3 SAND_WET = vec3(0.66, 0.60, 0.45);
const vec3 BANK = vec3(0.50, 0.40, 0.30);
const vec3 BANK_DARK = vec3(0.34, 0.28, 0.25);
const vec3 W_SHALLOW = vec3(0.43, 0.64, 0.60);
const vec3 W_DEEP = vec3(0.29, 0.47, 0.47);
const vec3 W_SEA = vec3(0.18, 0.34, 0.41);
const vec3 FOAM = vec3(0.90, 0.97, 0.95);
const vec3 SHINE = vec3(0.62, 0.84, 0.80);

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

float sdf(vec2 wp) {
	return mix(water_range.x, water_range.y, texture(water_sdf, wp / TILE / water_cells).r);
}

// praia (1) ou barranco (0) neste trecho da costa
float beachness(vec2 p) {
	return smoothstep(0.36, 0.66, gt_noise(p / 150.0 + 11.3));   // transição longa
}

vec3 water_color(vec3 c, vec2 p, float depth, float beach, float t) {
	// degradê suave entre as profundidades (com um leve granulado por pixel)
	float dj = depth + (gt_hash(p) - 0.5) * 0.35;
	vec3 w = mix(W_SHALLOW, W_DEEP, smoothstep(0.8, -DEEP, dj));
	w = mix(w, W_SEA, smoothstep(-DEEP + 1.0, -SEA, dj));
	// raso de praia: a areia aparece por baixo
	w = mix(mix(SAND_WET, W_SHALLOW, 0.5), w, mix(1.0, smoothstep(0.0, 1.2, dj), beach));
	if (has_water_fm && depth > 0.15) {
		vec2 cell = floor(p / 32.0);
		vec2 tp = p - cell * 32.0;
		float row = floor(gt_hash(cell + 3.7) * 3.0);
		float fr = mod(floor(t * 4.0), 6.0);
		vec3 s = texture(water_fm, (vec2(fr * 32.0, row * 32.0) + tp) / vec2(192.0, 96.0)).rgb;
		float k = smoothstep(0.15, 1.2, depth) * (1.0 - 0.6 * smoothstep(-DEEP, -SEA, depth));
		w += (s - WFM_BASE) * 1.1 * k;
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
				w = mix(w, SHINE, crest ? 0.5 : 0.3);
			} else if (d.y == 1.0 && abs(d.x) <= wd - 2.0 && wd > 0.0) {
				w = w * 0.88;
			}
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

// bioma no ponto: borda orgânica (ruído) com pixels soltos na fronteira
int biome_id(vec2 p) {
	vec2 w = vec2(gt_noise(p / 29.0), gt_noise(p / 29.0 + 17.3)) - 0.5;
	vec2 j = vec2(gt_hash(floor(p / 2.0)), gt_hash(floor(p / 2.0) + 3.1)) - 0.5;
	vec2 q = p + w * 22.0 + j * 5.0;
	ivec2 sz = textureSize(biome_mask, 0);
	ivec2 c = clamp(ivec2(floor(q / TILE)), ivec2(0), sz - 1);
	return int(texelFetch(biome_mask, c, 0).r * 255.0 + 0.5);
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

// Terra batida das estradas (fora das vilas): cor do material de cada bioma
// (índice = id do bioma; 0 = sem bioma)
const vec3 DIRT[15] = vec3[15](
	vec3(0.50, 0.41, 0.29),   // -
	vec3(0.50, 0.41, 0.29),   // grass: terra
	vec3(0.43, 0.35, 0.25),   // forest: terra escura
	vec3(0.55, 0.45, 0.31),   // meadow
	vec3(0.31, 0.28, 0.27),   // darkwood
	vec3(0.33, 0.28, 0.31),   // cursed
	vec3(0.57, 0.48, 0.33),   // hills
	vec3(0.49, 0.28, 0.20),   // redland: argila
	vec3(0.75, 0.56, 0.36),   // desert: areia batida
	vec3(0.17, 0.15, 0.15),   // ash: cascalho escuro
	vec3(0.17, 0.15, 0.15),   // lava
	vec3(0.42, 0.40, 0.40),   // rock: cascalho
	vec3(0.69, 0.73, 0.79),   // snow: neve pisada
	vec3(0.33, 0.29, 0.22),   // swamp: lama
	vec3(0.33, 0.32, 0.35)    // peak
);

vec3 dirt_trail(vec3 c, vec2 p) {
	if (!has_trail) return c;
	float m = texture(trail_mask, p / TILE / water_cells).r;
	if (m < 0.03) return c;
	float e = m + (gt_noise(p / 5.0) - 0.5) * 0.32 + (gt_hash(floor(p / 2.0)) - 0.5) * 0.1;
	if (e < 0.5) return c;
	int b = has_biome ? clamp(biome_id(p), 0, 14) : 1;
	vec3 d = DIRT[b];
	float n = gt_noise(p / 8.0 + 3.7);
	vec3 col = n > 0.66 ? d * 1.07 : (n < 0.3 ? d * 0.92 : d);
	float h = gt_hash(floor(p) + 0.37);
	if (h < 0.035) col = d * 0.72;                          // pedrinhas
	else if (h > 0.985) col = d * 1.22;
	if (e < 0.57) col *= 0.86;                              // beirada pisada
	return col;
}

// terra da costa: chão do bioma (ou neve)
vec3 land_at(vec2 p, float sn) {
	if (has_biome) return base_at(p);
	return sn > 0.5 ? snow_at(p) : grass_at(p);
}

vec3 shore(vec3 c, vec2 p, float d, float t) {
	float sn = snowness(p);
	vec3 WET = mix(SAND_WET, vec3(0.66, 0.72, 0.80), sn);           // na neve: gelo úmido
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
			c = f + (bayer2(p) - 0.5) * 0.2 < 0.45 ? mix(BANK_DARK, vec3(0.40, 0.44, 0.52), sn) : mix(BANK, vec3(0.58, 0.62, 0.70), sn);
			if (gt_hash(floor(p / 2.0) + 9.1) < 0.12) {
				c *= 0.86;                                      // pedrinhas no barranco
			}
		} else if (bw > 0.05 && dd < edge) {
			float sd = dd - face;                               // distância dentro da areia
			// areia: manchas suaves claras/escuras, grãos e marcas paralelas à água
			float n = gt_noise(p / 6.0);
			vec3 s = n > 0.68 ? mix(SAND, SAND_LIGHT, 0.6) : (n < 0.3 ? mix(SAND, SAND_DARK, 0.35) : SAND);
			float h = gt_hash(p + 0.37);
			if (h < 0.05) {
				s = SAND_DARK;
			} else if (h > 0.975) {
				s = SAND_LIGHT;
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
			if (sn > 0.5) {
				s = mix(s, snow_at(p) * vec3(0.93, 0.95, 0.98), 0.85);   // praia de neve compactada
			}
			c = s;
			float front = swash + scallop;
			if (sd < 0.42 * beach && sd > front) {
				c = mix(s, WET, 0.65);                     // areia molhada (onde a onda chegou)
			}
			if (sd < front) {
				if (sd > front - 0.12 && keep > 0.5) {
					c = mix(W_SHALLOW, FOAM, 0.6);              // crista de espuma (discreta)
					if (sd < front - 0.07 && gt_hash(floor(p / 2.0) + floor(t * 3.0)) < 0.35) {
						c = mix(W_SHALLOW, FOAM, 0.35);         // bolhinhas
					}
				} else {
					c = mix(W_SHALLOW, FOAM, 0.1);              // película d'água (chapada)
				}
			}
		} else if (bw > 0.05 && dd < edge + 0.25 && gt_hash(floor(p / 2.0) + 3.1) < 0.18 * (1.0 - (dd - edge) / 0.25)) {
			c = mix(SAND, c, 0.35);                             // areia salpicada na grama
		} else if (face > 0.03 && dd < face + 0.07) {
			c *= 0.82;                                          // beirada da grama no barranco
		}
		return c;
	}
	// água
	vec3 w = water_color(c, p, -dd, beach * (1.0 - sn), t);
	float depth_px = -dd * TILE;
	if (face > 0.05) {
		// barranco: água batendo como antes (espuma rente + linha que vai e volta, picada)
		if (depth_px < 4.0) {
			float al = p.x + p.y;
			float surge = floor(1.5 + 1.5 * sin(t * 1.1 + al * 0.05));      // 0..3 px
			float broken = step(0.3, gt_hash(vec2(floor(al / 3.0), floor(t * 2.0))));
			if (depth_px < 1.0) {
				w = mix(w, FOAM, 0.35);
			} else if (abs(depth_px - 1.0 - surge) < 0.5 && broken > 0.5) {
				w = mix(w, FOAM, 0.25);
			}
		}
	} else if (beach > 0.3) {
		// praia: a crista também cobre a beira d'água quando a onda recua
		float front = swash + scallop;
		if (front < 0.0 && dd >= front) {
			w = mix(WET, W_SHALLOW, 0.35);                 // a onda recuou: beira molhada
		} else if (dd < front && dd > front - 0.12 && keep > 0.5) {
			w = mix(w, FOAM, 0.6);                              // crista sobre a água
		}
		// linha de espuma fina que vem chegando antes da onda
		float inc = 0.35 + 0.35 * (1.0 - wave);
		if (abs(-dd - inc - scallop * 0.5) < 0.04 && gt_hash(vec2(floor(along / 4.0), 3.0)) < 0.75 * (1.0 - life)) {
			w = mix(w, FOAM, 0.35);
		}
	}
	return w;
}

// Lajes do pack: pedras grandes chapadas (bege), borda de baixo mais escura
// (espessura), fiapos de grama caindo sobre a borda e grama entre as pedras.
// Cada pedra existe ou não conforme a máscara no centro dela: a borda do
// caminho sai pedra a pedra, irregular.
const vec3 ST_FACE = vec3(189.0, 177.0, 138.0) / 255.0;
const vec3 ST_FACE2 = vec3(180.0, 162.0, 126.0) / 255.0;
const vec3 ST_LIGHT = vec3(201.0, 191.0, 153.0) / 255.0;
const vec3 ST_SIDE = vec3(157.0, 135.0, 112.0) / 255.0;
const vec3 ST_DARK = vec3(133.0, 106.0, 88.0) / 255.0;
const vec3 GR_DARK = vec3(90.0, 123.0, 80.0) / 255.0;

// Pedras em Voronoi: cada célula de ~ST_CELL px tem um ponto sorteado; o pixel
// pertence ao ponto mais perto (com peso sorteado: pedras de tamanhos diferentes).
// Perto da fronteira entre duas pedras fica a junta de grama. Nada de grade.
const float ST_CELL = 11.0;

vec2 st_point(vec2 c) {
	vec2 o = vec2(gt_hash(c + 0.17), gt_hash(c + 5.31));
	return (c + 0.12 + o * 0.76) * ST_CELL;
}

// xy = id da pedra, z = folga até a junta (d2 - d1)
vec3 st_cell(vec2 p) {
	vec2 g = floor(p / ST_CELL);
	float d1 = 1e9;
	float d2 = 1e9;
	vec2 best = g;
	for (int j = -1; j <= 1; j++) {
		for (int i = -1; i <= 1; i++) {
			vec2 c = g + vec2(float(i), float(j));
			vec2 d = (p - st_point(c)) * vec2(0.85, 1.1);            // pedras mais largas que altas
			float dist = length(d) - gt_hash(c + 2.2) * 3.5;        // tamanhos variados
			if (dist < d1) {
				d2 = d1;
				d1 = dist;
				best = c;
			} else if (dist < d2) {
				d2 = dist;
			}
		}
	}
	return vec3(best, d2 - d1);
}

float st_gap(vec2 p) {
	return 1.6 + gt_hash(floor(p) + 0.71) * 0.9;                    // junta com pixels soltos
}

bool st_same(vec2 p, vec2 id) {
	vec3 q = st_cell(p);
	return q.xy == id && q.z > st_gap(p);
}

vec3 path_stones(vec3 c, vec2 p) {
	if (texture(path_mask, p / TILE / water_cells).r < 0.02) {
		return c;
	}
	vec3 q = st_cell(p);
	vec2 id = q.xy;
	if (q.z <= st_gap(p)) {
		return c;
	}
	float m = texture(path_mask, st_point(id) / TILE / water_cells).r;
	if (m < 0.5 + (gt_hash(id + 9.9) - 0.5) * 0.6) {
		return c;
	}
	float tone = gt_hash(id + 7.7);
	vec3 face = tone < 0.3 ? ST_FACE2 : (tone > 0.85 ? ST_LIGHT : ST_FACE);
	vec3 s = face;
	bool b1 = st_same(p + vec2(0.0, 1.0), id);
	bool b2 = st_same(p + vec2(0.0, 2.0), id);
	if (!b1) {
		s = ST_DARK;                                                 // espessura da laje
	} else if (!b2 || !st_same(p + vec2(1.0, 0.0), id)) {
		s = ST_SIDE;
	} else if (!st_same(p - vec2(0.0, 1.0), id)) {
		s = ST_LIGHT;                                                // luz no alto
	} else if (gt_hash(floor(p / 2.0) + id) < 0.035) {
		s = ST_FACE2;                                                // granulado leve
	}
	// fiapos de grama caindo sobre a borda de baixo
	if (!b2) {
		float blade = gt_hash(vec2(floor(p.x), id.y + 0.5));
		if (blade < 0.22) {
			s = blade < 0.09 ? GR_DARK : land_at(p, 0.0);
		}
	}
	return s;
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
	return c * (1.0 - 0.13 * lv) * vec3(0.92, 0.95, 1.0);
}

vec3 ground_color(vec3 c, vec2 world_px) {
	vec2 p = floor(world_px) + 0.5;
	float t = animate ? TIME : 0.0;
	if (all(lessThan(abs(c - SNOW_KEY), vec3(0.006)))) {
		c = snow_at(p);
	} else if (all(lessThan(abs(c - GRASS_KEY), vec3(0.006)))) {
		c = has_biome ? base_at(p) : grass_at(p);
		c = dirt_trail(c, p);
		if (has_path) {
			c = path_stones(c, p);
		}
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
