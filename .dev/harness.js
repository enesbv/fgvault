// Playtest harness for FidgetVault demo (requires ?dev=1). Usage: await window.__H.zen() etc.
window.__H = (() => {
  const F = window.__fv, s = F.state;
  const c = document.getElementById('vaultCanvas');
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  let id = 1000;
  const ev = (type, x, y, pid) => {
    const R = c.getBoundingClientRect();
    c.dispatchEvent(new PointerEvent(type, { clientX: R.left + x, clientY: R.top + y, pointerId: pid, bubbles: true, isPrimary: true, pointerType: 'touch', buttons: type === 'pointerup' ? 0 : 1 }));
  };
  const rpm = () => Math.round(Math.abs(s.omega) * 60 / (2 * Math.PI));
  async function spinUp(target) {
    for (let k = 0; k < 30 && rpm() < target; k++) {
      const rad = s.outerRadius * 0.85; let a = s.theta % (2 * Math.PI); const pid = ++id;
      ev('pointerdown', s.x + rad * Math.cos(a), s.y + rad * Math.sin(a), pid);
      for (let i = 1; i <= 6; i++) { a += 0.5; await sleep(12); ev('pointermove', s.x + rad * Math.cos(a), s.y + rad * Math.sin(a), pid); }
      ev('pointerup', s.x + rad * Math.cos(a), s.y + rad * Math.sin(a), pid); await sleep(15);
    }
    return rpm();
  }
  async function shoot(tx, ty) {
    const dx = tx - s.x, dy = ty - s.y, d = Math.hypot(dx, dy) || 1; const pid = ++id; const sx = s.x, sy = s.y;
    ev('pointerdown', sx, sy, pid);
    for (let i = 1; i <= 8; i++) { await sleep(10); ev('pointermove', sx - dx / d * i * 13, sy - dy / d * i * 13, pid); }
    ev('pointerup', sx - dx / d * 104, sy - dy / d * 104, pid);
  }
  function mode(m) { document.querySelector(`.mode-btn[data-mode=${m}]`).click(); }
  // Spin in zen and return when fast (for motion blur screenshot)
  async function zen(target = 2400) { mode('zen'); await sleep(300); return spinUp(target); }
  // Shoot the first target and return the moment the first unlock/impact text appears
  async function hit() {
    mode('vault'); await sleep(400);
    await spinUp(2000);
    const t = s.nodes.find((n) => !n.unlocked && n.kind !== 'booster' && n.kind !== 'door');
    if (!t) return 'no target';
    const before = s.floatingTexts.length;
    await shoot(t.x, t.y);
    const t0 = performance.now();
    while (performance.now() - t0 < 3000) {
      if (s.sparks.length > 8 || s.floatingTexts.length > before) return { ms: Math.round(performance.now() - t0), sparks: s.sparks.length };
      await sleep(5);
    }
    return 'no hit';
  }
  // Slingshot pulled and held (for tension screenshot)
  async function pull() {
    mode('vault'); await sleep(300); await spinUp(1500);
    const pid = ++id; const sx = s.x, sy = s.y; ev('pointerdown', sx, sy, pid);
    for (let i = 1; i <= 10; i++) { await sleep(10); ev('pointermove', sx + i * 3, sy + i * 11, pid); }
    return { tension: s.tensionLevel, release: () => ev('pointerup', sx + 30, sy + 110, pid) };
  }
  return { spinUp, shoot, mode, zen, hit, pull, rpm, s };
})();
'harness ready';
