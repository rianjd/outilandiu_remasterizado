// Grimórios (ícone, mundo, com vinhas, no pedestal e na laje), peixe (ícone,
// assado, na mão) e feixe de trigo na mão. Tudo recortado/recolorido de arte do
// projeto (docs/ARTE.md): livro e gemas de images/items/icons, livro do mundo de
// images/world/mina/objetos, musgo/moita/pedestal/laje do pack, peixe a partir da
// silhueta de folha_seca, feixe com os talos de images/farm/wheat1.png.
// Uso: node tools/world/pack_grimorios.js   (CODIXEL = caminho do core/pixel.js)
const path = require("path");
const os = require("os");
const fs = require("fs");
const P = require(process.env.CODIXEL || path.join(os.homedir(), ".claude/skills/codixel/core/pixel.js"));
const R = path.resolve(__dirname, "../..") + "/";
const save = (b, rel) => { fs.mkdirSync(path.dirname(R + rel), { recursive: true }); P.save(b, R + rel); console.log(rel); };
const icon = (n) => P.load(R + "images/items/icons/" + n + ".png");
const OL = [46, 34, 47];
const eq = (a, b) => a[0] === b[0] && a[1] === b[1] && a[2] === b[2];
const lum = (c) => c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11;
const pack = (c) => ((((c[3] ?? 255) & 255) << 24) | (c[2] << 16) | (c[1] << 8) | c[0]) >>> 0;
{ const op = P.Buf.prototype.pset; P.Buf.prototype.pset = function (x, y, c) { op.call(this, x, y, Array.isArray(c) ? pack(c) : c); };
  P.Buf.prototype.getc = function (x, y) { const v = this.get(x, y); return v >>> 24 ? [v & 255, (v >>> 8) & 255, (v >>> 16) & 255, v >>> 24] : null; }; }
const copy = (b) => { const o = new P.Buf(b.w, b.h); o.sprite(b, 0, 0); return o; };

function over(dst, src, X, Y) {
  for (let y = 0; y < src.h; y++) for (let x = 0; x < src.w; x++) {
    const c = src.getc(x, y); if (!c) continue;
    const d = dst.getc(X + x, Y + y) || [0, 0, 0, 0];
    const a = c[3] / 255, oa = Math.max(d[3], c[3]);
    dst.pset(X + x, Y + y, [Math.round(c[0] * a + d[0] * (1 - a)), Math.round(c[1] * a + d[1] * (1 - a)), Math.round(c[2] * a + d[2] * (1 - a)), oa]);
  }
  return dst;
}
const grassSheet = P.load(R + "images/pack/Grass.png");
const ground = (w, h) => { const g = new P.Buf(w, h); for (let y = 0; y < h; y += 32) for (let x = 0; x < w; x += 32) g.sprite(P.crop(grassSheet, 32, 32, 32, 32), x, y); return g; };
const onGrass = (b, pad = 6) => over(ground(b.w + pad * 2, b.h + pad * 2), b, pad, pad);
// ── rampas (sempre de cores já usadas no projeto) ─────────────────────────
const COVER = [[94, 53, 67], [123, 68, 74], [143, 82, 82], [160, 92, 83], [186, 97, 86]];
const RAMPS = {
  fogo:   COVER,
  agua:   [[66, 66, 91], [91, 82, 128], [96, 116, 171], [107, 154, 207], [139, 189, 230]],      // pocao_azul/diamante
  terra:  [[61, 66, 63], [78, 79, 59], [97, 91, 62], [109, 107, 80], [140, 141, 106]],          // folha_seca
  ar:     [[91, 82, 128], [122, 122, 153], [148, 157, 168], [180, 190, 194], [221, 230, 224]],  // cristal
  sombra: [[47, 44, 64], [55, 54, 71], [66, 66, 91], [91, 82, 128], [122, 122, 153]],          // pocao_azul
};
const GEM = { fogo: "rubi", agua: "diamante", terra: "esmeralda", ar: "pena", sombra: "cranio" };
const ELS = Object.keys(RAMPS);

function recolor(b, from, to) {
  const o = copy(b);
  for (let y = 0; y < b.h; y++) for (let x = 0; x < b.w; x++) {
    const c = b.getc(x, y); if (!c || c[3] === 0) continue;
    const i = from.findIndex((f) => eq(f, c));
    if (i >= 0) o.pset(x, y, [...to[i], c[3]]);
  }
  return o;
}
const book = icon("livro");
// acento roxo (140,63,93) vira o 2º tom da rampa
const COVER_ALL = [...COVER, [140, 63, 93]];

function emblem(el) {
  const g = icon(GEM[el]);
  const s = P.resize(P.trim(g, 0), 9, 9, { mode: true });
  return s;
}
function grimoire(el) {
  const r = RAMPS[el];
  const b = recolor(book, COVER_ALL, [...r, r[1]]);
  const e = emblem(el);
  b.sprite(e, 12, 7);
  return b;
}

// ── vinhas: talo em linha pixel-perfect + folhas com a textura do arbusto do pack
const plants = P.load(R + "images/pack/Plants.png");
const bush = P.crop(plants, 704, 40, 26, 22);          // moita pequena (verde)
const props = P.load(R + "images/pack/Props.png");
const STEM = [[90, 123, 80], [62, 84, 62]];             // musgo do pack / tom escuro
const LEAF_SHAPES = [
  [[0, 0], [1, 0], [0, 1], [1, 1], [2, 1]],
  [[1, 0], [0, 1], [1, 1], [2, 1], [1, 2]],
  [[0, 0], [1, 0], [1, 1], [2, 1]],
];
function vines(b, paths, seed, mask) {
  const rnd = P.rng(seed);
  const ok = (x, y) => !mask || (mask.getc(x, y) && mask.getc(x, y)[3] > 0);
  for (const pts of paths) {
    for (let k = 0; k < pts.length - 1; k++) {
      const [x0, y0] = pts[k], [x1, y1] = pts[k + 1];
      const n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0));
      for (let i = 0; i <= n; i++) {
        const x = Math.round(x0 + (x1 - x0) * i / n), y = Math.round(y0 + (y1 - y0) * i / n);
        if (ok(x, y)) b.pset(x, y, [...STEM[1], 255]);
        if (i % 2 === 1 && rnd() < 0.8) {
          const sh = LEAF_SHAPES[Math.floor(rnd() * LEAF_SHAPES.length)];
          const ox = x + (rnd() < 0.5 ? -2 : 1), oy = y + (rnd() < 0.5 ? -2 : 0);
          const sx = Math.floor(rnd() * 20), sy = Math.floor(rnd() * 16);
          for (const [dx, dy] of sh) {
            const c = bush.getc(sx + dx + 2, sy + dy + 2);
            if (c && c[3] > 0 && ok(ox + dx, oy + dy)) b.pset(ox + dx, oy + dy, c);
          }
        }
      }
    }
  }
  return b;
}
// caminhos na capa do ícone (seguindo a face de cima e caindo pela lombada)
const ICON_VINES = [
  [[4, 23], [8, 17], [13, 13], [19, 9], [24, 7]],
  [[10, 24], [14, 19], [20, 15], [26, 13], [28, 16]],
  [[6, 18], [7, 22], [9, 26]],
];
function vined(b, seed) { return vines(copy(b), ICON_VINES, seed, b); }

// ── versão do mundo: sem contorno (contorno vira o tom escuro de dentro ou some
// por fora em cima/esquerda), 20 px, sombra padrão (alpha 60, 3 px, embaixo/direita)
function deoutline(b, dark) {
  const o = copy(b);
  for (let y = 0; y < b.h; y++) for (let x = 0; x < b.w; x++) {
    const c = b.getc(x, y); if (!c || c[3] === 0 || !eq(c, OL)) continue;
    const solid = (dx, dy) => { const q = b.getc(x + dx, y + dy); return q && q[3] > 0 && !eq(q, OL); };
    const inner = solid(-1, 0) && solid(1, 0) || solid(0, -1) && solid(0, 1);
    const lowright = solid(-1, 0) || solid(0, -1);       // borda de baixo/direita: escurece
    if (inner || lowright) o.pset(x, y, [...dark, 255]); else o.pset(x, y, [0, 0, 0, 0]);
  }
  return o;
}
function shadow(b, pad = 4) {
  const o = new P.Buf(b.w + pad, b.h + pad);
  const has = (x, y) => { const c = b.getc(x, y); return c && c[3] > 0; };
  for (let y = 0; y < o.h; y++) for (let x = 0; x < o.w; x++) {
    if (has(x, y)) continue;
    let s = false;
    for (const [dx, dy] of [[1, 3], [2, 2], [0, 3], [2, 3], [1, 2]]) if (has(x - dx, y - dy)) s = true;
    if (s) o.pset(x, y, [0, 0, 0, 60]);
  }
  o.sprite(b, 0, 0);
  return o;
}
const half = (b) => { const t = P.trim(b, 0); return P.resize(t, Math.ceil(t.w / 2), Math.ceil(t.h / 2), { mode: true }); };
// mundo: parte do livro do mundo já aprovado (images/world/mina/objetos/livro.png),
// sem a sombra; capa recolorida; emblema 3x3 com as 2 cores principais da gema
const wbook = (() => { const b = P.load(R + "images/world/mina/objetos/livro.png"); const o = new P.Buf(b.w, b.h);
  for (let y = 0; y < b.h; y++) for (let x = 0; x < b.w; x++) { const c = b.getc(x, y); if (c && c[3] === 255) o.pset(x, y, c); } return o; })();
function gemCols(el) {
  const g = icon(GEM[el]); const n = new Map();
  for (let y = 0; y < 32; y++) for (let x = 0; x < 32; x++) { const c = g.getc(x, y); if (!c || eq(c, OL)) continue; const k = c.slice(0, 3).join(); n.set(k, (n.get(k) || 0) + 1); }
  const top = [...n.entries()].sort((a, b) => b[1] - a[1]).slice(0, 3).map((e) => e[0].split(",").map(Number)).sort((a, b) => lum(a) - lum(b));
  return [top[0], top[top.length - 1]];
}
function world(b, el) {
  const r = RAMPS[el];
  const o = deoutline(recolor(wbook, COVER_ALL, [...r, r[1]]), r[0]);
  const [d, l] = gemCols(el);
  for (const [x, y] of [[7, 3], [6, 4], [8, 4], [7, 5]]) o.pset(x, y, [...d, 255]);
  o.pset(7, 4, [...l, 255]);
  return shadow(o);
}
const MOSS = [[62, 84, 62], [90, 123, 80], [118, 143, 93], [150, 158, 96]];
function worldVines(w, seed) {
  const b = copy(w); const rnd = P.rng(seed);
  const solid = (x, y) => { const c = w.getc(x, y); return c && c[3] === 255; };
  const paths = [[[1, 8], [4, 6], [8, 3], [11, 2]], [[2, 10], [6, 8], [10, 6], [13, 6]], [[11, 7], [11, 11]]];
  for (const pts of paths) for (let k = 0; k < pts.length - 1; k++) {
    const [x0, y0] = pts[k], [x1, y1] = pts[k + 1], n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0));
    for (let i = 0; i <= n; i++) {
      const x = Math.round(x0 + (x1 - x0) * i / n), y = Math.round(y0 + (y1 - y0) * i / n);
      if (!solid(x, y)) continue;
      b.pset(x, y, [...MOSS[0], 255]);
      if (rnd() < 0.45) { const lx = x + (rnd() < 0.5 ? -1 : 1), ly = y - 1;
        if (solid(lx, ly)) b.pset(lx, ly, [...MOSS[2], 255]);
        if (solid(lx + 1, ly) && rnd() < 0.5) b.pset(lx + 1, ly, [...MOSS[3], 255]); }
    }
  }
  return b;
}

// ── tiles 32x32: no chão de pedra e no pedestal musgoso do pack
const pedestal = P.trim(P.crop(props, 208, 198, 31, 46), 0);
const slab = P.trim(P.crop(props, 229, 341, 40, 28), 0);
function onPedestal(w) {
  const t = new P.Buf(32, 56);
  t.sprite(pedestal, Math.round((32 - pedestal.w) / 2), 56 - pedestal.h);
  over(t, w, Math.round((32 - w.w) / 2) + 1, 56 - pedestal.h - 9);
  return t;
}
function onSlab(w) {
  const t = new P.Buf(32, 32);
  t.sprite(slab, Math.round((32 - slab.w) / 2), 32 - slab.h - 2);
  over(t, w, Math.round((32 - w.w) / 2), 32 - slab.h - 4);
  return t;
}

// ── peixe: silhueta da folha seca, rabo no lugar do talo, rampa cinza-azulada
const FISH = [[55, 54, 71], [91, 82, 128], [122, 122, 153], [148, 157, 168], [180, 190, 194], [221, 230, 224]];
const ROAST = [[106, 32, 21], [143, 57, 35], [170, 67, 23], [209, 102, 38], [227, 148, 75], [249, 191, 128]];
function autoOutline(b) {
  const o = copy(b);
  for (let y = 0; y < b.h; y++) for (let x = 0; x < b.w; x++) {
    if (b.getc(x, y)) continue;
    if ([[1, 0], [-1, 0], [0, 1], [0, -1]].some(([dx, dy]) => b.getc(x + dx, y + dy))) o.pset(x, y, [...OL, 255]);
  }
  return o;
}
function fish(ramp) {
  const leaf = icon("folha_seca");
  const b = new P.Buf(32, 32);
  // eixo da folha: (6,20) cabeça -> (22,12) rabo; "side" > 0 = barriga
  const ax = 22 - 6, ay = 12 - 20, L = Math.hypot(ax, ay), ux = ax / L, uy = ay / L;
  const paint = (x, y) => {
    const rx = x - 6, ry = y - 20, along = (rx * ux + ry * uy) / L, side = rx * -uy + ry * ux;
    const v = Math.max(0, Math.min(1, 0.5 + side * 0.11 - along * 0.12));
    b.pset(x, y, [...ramp[P.band(v, ramp.length, x, y, 0.08)], 255]);
  };
  for (let y = 0; y < 32; y++) for (let x = 0; x < 32; x++) {
    const c = leaf.getc(x, y); if (!c || eq(c, OL)) continue;
    if (x >= 22 && y <= 10) continue;                  // talo fora
    paint(x, y);
  }
  // rabo: leque a partir do fim do corpo, com o entalhe no meio (dois lobos)
  const base = Math.atan2(uy, ux);
  for (let y = 0; y < 32; y++) for (let x = 0; x < 32; x++) {
    const dx = x - 21, dy = y - 12, d = Math.hypot(dx, dy); if (d < 1 || d > 6.5) continue;
    let da = Math.atan2(dy, dx) - base; da = Math.atan2(Math.sin(da), Math.cos(da));
    const half = 0.2 + d * 0.09;
    if (Math.abs(da) > half) continue;
    if (d > 4.2 && Math.abs(da) < 0.22) continue;     // entalhe
    b.pset(x, y, [...ramp[d > 5 ? 0 : (da < 0 ? 1 : 2)], 255]);
  }
  const o = autoOutline(b);
  // olho, guelra e barbatana dorsal (1 passo de rampa)
  o.pset(8, 18, [...OL, 255]); o.pset(9, 17, [...ramp[5], 255]);
  for (const [x, y] of [[11, 19], [11, 20]]) o.pset(x, y, [...ramp[2], 255]);
  for (const [x, y] of [[13, 14], [14, 13], [15, 13], [16, 12]]) o.pset(x, y, [...ramp[0], 255]);
  return o;
}
// feixe de trigo: talos da arte da fazenda (images/farm/wheat1.png) juntos e amarrados com a cor da corda
function sheaf() {
  const w = P.load(R + "images/farm/wheat1.png");
  const WH = ["210,194,128", "180,160,82", "150,131,37", "122,104,40", "128,136,58", "96,108,48", "160,160,84"];
  const isW = (c) => c && WH.includes(c.slice(0, 3).join());
  const cols = [];
  for (let x = 0; x < w.w && cols.length < 7; x++) { let n = 0; for (let y = 2; y < 16; y++) if (isW(w.getc(x, y))) n++; if (n >= 9) cols.push(x); }
  const b = new P.Buf(11, 15);
  cols.forEach((cx, i) => {
    for (let y = 0; y < 14; y++) {
      const c = w.getc(cx, y + 2); if (!isW(c)) continue;
      const spread = y < 8 ? (8 - y) / 8 : 0;
      b.pset(Math.round(5 + (i - 3) * (0.7 + spread * 0.8)), y, c);
    }
  });
  for (let x = 3; x <= 7; x++) b.pset(x, 9, [x < 5 ? 156 : 123, x < 5 ? 128 : 98, x < 5 ? 126 : 104, 255]);
  return P.trim(b, 0);
}
// vara (a do jogo é desenhada em código, NpcWorkProp.gd; esta é só referência)
function rod() {
  const g = icon("graveto");
  const W = [[94, 53, 67], [143, 82, 82], [184, 126, 108]];
  const b = new P.Buf(20, 20);
  for (let i = 0; i < 19; i++) {                       // de baixo-esq (cabo) a cima-dir (ponta)
    const x = 1 + Math.round(i * 0.95), y = 18 - i;
    b.pset(x, y, [...W[i < 6 ? 0 : 1], 255]);
    if (i < 6) b.pset(x + 1, y, [...W[1], 255]);
  }
  return b;
}
const handWorld = (n, w, dark) => deoutline(P.resize(P.trim(icon(n), 0), w, { mode: true }), dark);

// ── saída nos caminhos do jogo ─────────────────────────────────────────────
for (const el of ELS) {
  const g = grimoire(el), seed = 9 + el.length;
  save(g, `images/items/icons/grimorio_${el}.png`);
  save(vined(g, 3 + el.length), `images/items/icons/grimorio_${el}_vinhas.png`);
  const w = world(g, el), wv = worldVines(w, seed);
  save(w, `images/world/grimorios/${el}.png`);
  save(wv, `images/world/grimorios/${el}_vinhas.png`);
  save(onPedestal(w), `images/world/grimorios/pedestal_${el}.png`);
  save(onPedestal(wv), `images/world/grimorios/pedestal_${el}_vinhas.png`);
  save(onSlab(w), `images/world/grimorios/laje_${el}.png`);
  save(onSlab(wv), `images/world/grimorios/laje_${el}_vinhas.png`);
}
const fi = fish(FISH);
save(fi, "images/items/icons/peixe.png");
save(fish(ROAST), "images/items/icons/peixe_assado.png");
save(deoutline(P.resize(P.trim(fi, 0), 12, { mode: true }), FISH[0]), "images/items/world/peixe.png");
save(sheaf(), "images/items/world/feixe_trigo.png");
