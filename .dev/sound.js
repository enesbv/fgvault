// Offline sound checks (requires ?dev=1). Renders the real engine without speakers and measures it.
// Usage: await __snd.bearing({ lube: 'dry' }, {}, 3000)   await __snd.shot((e) => e.launchSnap(1))
window.__snd = (() => {
  const F = window.__fv;
  const SR = 48000;
  async function render(seconds, frame, start) {
    const ctx = new OfflineAudioContext(2, SR * seconds, SR);
    const engine = new F.Engine();
    engine.muted = false;
    engine.init(ctx);
    if (start) start(engine);
    if (frame) {
      frame(engine, 0);
      for (let t = 1 / 60; t < seconds - 0.02; t += 1 / 60) ctx.suspend(t).then(() => { frame(engine, t); ctx.resume(); });
    }
    return ctx.startRendering();
  }
  function fft(re) {
    const n = re.length, im = new Float64Array(n);
    for (let i = 1, j = 0; i < n; i++) { let b = n >> 1; for (; j & b; b >>= 1) j ^= b; j ^= b; if (i < j) [re[i], re[j]] = [re[j], re[i]]; }
    for (let len = 2; len <= n; len <<= 1) for (let i = 0; i < n; i += len) for (let k = 0; k < len / 2; k++) {
      const a = (-2 * Math.PI * k) / len, c = Math.cos(a), s = Math.sin(a), p = i + k, q = p + len / 2;
      const x = re[q] * c - im[q] * s, y = re[q] * s + im[q] * c;
      re[q] = re[p] - x; im[q] = im[p] - y; re[p] += x; im[p] += y;
    }
    return re.map((v, i) => Math.hypot(v, im[i]));
  }
  function measure(buf, from = 0) {
    const d = buf.getChannelData(0), r = buf.getChannelData(1), a = Math.floor(from * SR);
    let peak = 0, sum = 0, bad = 0;
    for (let i = a; i < d.length; i++) { const v = Math.max(Math.abs(d[i]), Math.abs(r[i])); if (!Number.isFinite(v)) bad++; peak = Math.max(peak, v); sum += d[i] * d[i]; }
    const N = 16384, w = new Float64Array(N);
    for (let i = 0; i < N && a + i < d.length; i++) w[i] = d[a + i] * (0.5 - 0.5 * Math.cos((2 * Math.PI * i) / N));
    const m = fft(w); let num = 0, den = 0;
    const bands = [0, 0, 0, 0]; // <500, 500-2k, 2k-6k, >6k
    for (let i = 1; i < N / 2; i++) { const f = (i * SR) / N, p = m[i] ** 2; num += f * p; den += p; bands[f < 500 ? 0 : f < 2000 ? 1 : f < 6000 ? 2 : 3] += p; }
    const db = (x) => Math.round(20 * Math.log10(x + 1e-9) * 10) / 10;
    // Time until the level stays 40 dB under the peak.
    let last = a; for (let i = a; i < d.length; i++) if (Math.abs(d[i]) > peak * 0.01) last = i;
    return { peakDb: db(peak), rmsDb: db(Math.sqrt(sum / (d.length - a))), centroid: Math.round(num / den), bands: bands.map((b) => Math.round((100 * b) / den)).join('/'), ringMs: Math.round(((last - a) / SR) * 1000), bad };
  }
  // The first spinner with some parts swapped, the way the bench does it.
  const make = (mods) => ({ ...F.PIECES[0], ...F.tunedPiece(F.PIECES[0], { ...F.NO_MODS, ...mods }) });
  async function bearing(service = {}, build = {}, rpm = 3000, opts = {}) {
    const piece = make(build);
    const tune = F.deriveTune({ ...F.STOCK_SERVICE, ...service });
    return measure(await render(1.6, (e) => e.update(rpm, opts.scrape || 0, opts.brake || 0, piece, tune, opts.warp || 0)), 0.8);
  }
  async function shot(play, metal = 'ti', seconds = 1.6) { return measure(await render(seconds, null, (e) => { e.metal = F.METALS[metal]; play(e); })); }
  return { render, measure, bearing, shot, make };
})();
'sound ready';
// Every number the sound balance is judged on, in one call.
window.__sndReport = async () => {
  const F = window.__fv, S = window.__snd, T = F.STOCK_SERVICE, out = {};
  const f = (m) => `pk ${m.peakDb} rms ${m.rmsDb} cen ${m.centroid} [${m.bands}] ${m.ringMs}ms${m.bad ? ' BAD' : ''}`;
  for (const [n, s] of [['stock', {}], ['steelDry', { bearing: 'steel', lube: 'dry' }], ['hybDry', { lube: 'dry' }], ['cerDry', { bearing: 'ceramic', lube: 'dry' }], ['cerDryDusty', { bearing: 'ceramic', lube: 'dry', dirt: 1 }], ['thick', { lube: 'thick' }], ['steelGrease', { bearing: 'steel', lube: 'grease' }]]) {
    for (const rpm of [120, 1000, 3000, 7000]) out[`${n}@${rpm}`] = f(await S.bearing(s, {}, rpm));
  }
  const ti = S.make({});
  for (const m of Object.keys(F.METALS)) { const p = S.make({ metal: m }); out['clink ' + m] = f(await S.shot((e) => e.clink(p, 600, 'obsidian', null))); }
  for (const s of ['silver', 'obsidian', 'glass', 'pin']) out['ti on ' + s] = f(await S.shot((e) => e.clink(ti, 600, s, null)));
  for (const [n, fn] of Object.entries({ chime: (e) => e.chime(3, false), bearingHit: (e) => e.scatter('bearing', 8), bearingDoor: (e) => e.scatter('bearing', 18), magnetHit: (e) => e.scatter('magnet', 7), magnetDoor: (e) => e.scatter('magnet', 18), lid: (e) => e.lid(), catchBall: (e) => { for (let i = 0; i < 7; i++) e.catchBall(i); }, launch: (e) => e.launchSnap(1), tension: (e) => e.tensionClick(3), tick: (e) => e.tick(), tap: (e) => e.tap('ss'), wash: (e) => e.bench('wash'), oil: (e) => e.bench('oil') })) out[n] = f(await S.shot(fn));
  const br = S.make({ metal: 'br' }), loud = F.deriveTune({ ...T, bearing: 'ceramic', lube: 'dry', dirt: 1 });
  out.worstMix = f(S.measure(await S.render(2, (e, t) => {
    e.update(6500, 1, 0, br, loud, 1);
    if (Math.round(t * 60) % 6 === 0) { e.clink(ti, 900, 'glass', null); e.scatter('magnet', 18); e.scatter('bearing', 18); e.chime(8, true); }
  }), 0.2));
  return out;
};
