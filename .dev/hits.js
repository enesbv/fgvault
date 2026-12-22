// __hits(cases): contact sheet of what a hit looks like, one row per case, one column per moment after it.
// Needs stepper.js running (__crank first). case: { look, kind, hp, omega, combo } or { wall: true }
window.__hits = (cases, frames = [1, 4, 8, 14, 22, 34, 50]) => {
  const s = __fv.state, c = document.getElementById('vaultCanvas');
  const box = 190;
  const sheet = document.createElement('canvas');
  sheet.width = box * frames.length; sheet.height = box * cases.length;
  const g = sheet.getContext('2d');
  const k = c.width / c.clientWidth;
  cases.forEach((t, row) => {
    __step(200);
    const W = c.clientWidth;
    if (t.wall) { // throw it at the right edge instead
      const R = s.outerRadius, x0 = W - box, y0 = 420 - box / 2;
      s.nodes = [Object.assign({}, s.nodes[0], { x: 40, y: 790, baseX: 40, orbitAmp: 0, unlocked: false })];
      Object.assign(s, { x: W - R - 60, y: 420, vx: 700, vy: -40, omega: t.omega || 170, inFlight: true, wallBouncesThisThrow: 0 });
      s.floatingTexts.length = s.sparks.length = s.impacts.length = s.coins.length = 0;
      for (let i = 0; i < 200 && !s.impacts.length; i++) __step(1);
      let seen = 0;
      frames.forEach((f, col) => { __step(f - seen); seen = f; g.drawImage(c, x0 * k, y0 * k, box * k, box * k, col * box, row * box, box, box); });
      return;
    }
    const tx = W * 0.5, ty = 330;
    const n = Object.assign({}, s.nodes.find((o) => o.kind !== 'booster') || s.nodes[0], { x: tx, y: ty, baseX: tx, orbitAmp: 0, unlocked: false, hitCooldown: 0, spawnScale: 1, maxHp: t.hp || 1, hp: t.hp || 1, look: t.look, kind: t.kind || 'chime' });
    // A second target far away keeps the layer from clearing.
    s.nodes = [n, Object.assign({}, n, { x: 40, y: 760, baseX: 40, kind: 'chime', hp: 1, maxHp: 1 })];
    Object.assign(s, { x: tx + 30, y: ty + 190, vx: -60, vy: -640, omega: t.omega || 170, inFlight: true, throwCombo: t.combo || 0, wallBouncesThisThrow: 0, throwId: (s.throwId || 0) + 1 });
    s.floatingTexts.length = s.sparks.length = s.impacts.length = s.coins.length = 0;
    const hp = n.hp; let i = 0;
    while (n.hp === hp && i++ < 200) __step(1);
    let at = 0;
    frames.forEach((f, col) => {
      __step(f - at); at = f;
      g.drawImage(c, (tx - box / 2) * k, (ty - box / 2 - 10) * k, box * k, box * k, col * box, row * box, box, box);
    });
  });
  document.body.replaceChildren(sheet);
  sheet.style.cssText = `position:fixed;left:0;top:0;width:${sheet.width}px;z-index:9999`;
  return [sheet.width, sheet.height];
};
