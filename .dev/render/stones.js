// Draws the three stones for the buttons. node stones.js <work folder>  ->  stone_<name>.ppm
const fs = require('fs'), path = require('path');
const smooth = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const hash2 = (x, y) => { const h = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return h - Math.floor(h); };
function valueNoise(x, y) {
  const ix = Math.floor(x), iy = Math.floor(y);
  const fx = smooth(0, 1, x - ix), fy = smooth(0, 1, y - iy);
  const a = hash2(ix, iy) + (hash2(ix + 1, iy) - hash2(ix, iy)) * fx;
  const b = hash2(ix, iy + 1) + (hash2(ix + 1, iy + 1) - hash2(ix, iy + 1)) * fx;
  return a + (b - a) * fy;
}
const mix = (a, b, t) => a.map((c, i) => c + (b[i] - c) * t);
const STONES = {
  agate(x, y) {
    const f = Math.hypot(x + 0.2, y - 0.16) * 9 + 1.5 * valueNoise(x * 9 + 3, y * 9 + 8);
    const t = 0.5 + 0.5 * Math.sin(f * 7);
    return mix([20, 21, 25], [176, 176, 182], Math.pow(t, 7) * smooth(0.25, 0.75, valueNoise(f * 1.3, 4)));
  },
  tiger(x, y) {
    const u = x * 0.45 + y;
    const t = 0.5 + 0.5 * Math.sin(u * 62 + 7 * valueNoise(x * 7 + 2, y * 11));
    const sheen = 0.8 + 0.75 * Math.exp(-(((x - 0.35 * y + 0.04) / 0.075) ** 2));
    return mix([84, 44, 16], [214, 142, 48], t * 0.8 + 0.2 * valueNoise(x * 60, y * 9)).map((c) => c * sheen);
  },
  meteor(x, y) {
    // Three families of crystal bands crossing at 60 degrees.
    const pick = Math.floor(valueNoise(x * 11 + 5, y * 11 + 1) * 3.6) % 3;
    const a = (pick * Math.PI) / 3 + 0.3;
    const u = (x * Math.cos(a) + y * Math.sin(a)) * 34;
    const band = hash2(Math.floor(u), pick);
    const edge = smooth(0.12, 0, Math.min(u - Math.floor(u), Math.ceil(u) - u));
    return [150, 152, 158].map((c) => c * (0.72 + 0.4 * band) + 50 * edge);
  }
};

const S = 1024;
for (const id of Object.keys(STONES)) {
  const out = Buffer.alloc(S * S * 3);
  for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) STONES[id]((i / S * 2 - 1) * 0.3, (j / S * 2 - 1) * 0.3).forEach((c, n) => { out[(j * S + i) * 3 + n] = Math.max(0, Math.min(255, c)); });
  fs.writeFileSync(path.join(process.argv[2], `stone_${id}.ppm`), Buffer.concat([Buffer.from(`P6 ${S} ${S} 255\n`), out]));
}
