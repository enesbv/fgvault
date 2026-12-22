// Fast-forward playtest bot (requires ?dev=1). Drives the real game loop on a fake clock.
// Usage: await window.__soak('vault', 300)  -> plays 300 game-seconds and reports problems.
window.__soak = async (mode, seconds, opts = {}) => {
  const s = window.__fv.state;
  const c = document.getElementById('vaultCanvas');
  const realRaf = window.requestAnimationFrame;
  const realNow = performance.now.bind(performance);
  const dt = opts.dt || 1000 / 60;
  let clock = realNow();
  let queue = [];
  window.requestAnimationFrame = (cb) => { queue.push(cb); return 0; };
  while (!queue.length) await new Promise((r) => setTimeout(r, 30)); // until the game loop is ours
  performance.now = () => clock;
  const problems = [];
  const onError = (e) => problems.push('error: ' + e.message);
  window.addEventListener('error', onError);
  const frame = () => { clock += dt; const q = queue; queue = []; q.forEach((cb) => cb(clock)); };
  const ev = (type, x, y) => {
    const R = c.getBoundingClientRect();
    c.dispatchEvent(new PointerEvent(type, { clientX: R.left + x, clientY: R.top + y, pointerId: 77, bubbles: true, isPrimary: true, pointerType: 'touch' }));
  };
  document.querySelector(`.mode-btn[data-mode=${mode}]`).click();
  const stage = () => s.wave;
  const left = () => s.nodes.filter((n) => !n.unlocked && n.kind !== 'booster').length;
  let shots = 0, stageShots = 0, worst = 0, lastStage = stage(), stages = 0;
  const end = clock + seconds * 1000;
  while (clock < end && problems.length < 5) {
    // Spin up with rim swipes, like a player.
    for (let k = 0; k < 25 && Math.abs(s.omega) < (opts.omega || 160); k++) {
      const rad = s.outerRadius * 0.85; let a = s.theta;
      ev('pointerdown', s.x + rad * Math.cos(a), s.y + rad * Math.sin(a));
      for (let i = 0; i < 6; i++) { a += 0.5; frame(); ev('pointermove', s.x + rad * Math.cos(a), s.y + rad * Math.sin(a)); }
      ev('pointerup', s.x, s.y); frame();
    }
    const list = s.nodes.filter((n) => !n.unlocked && n.kind !== 'booster' && (n.kind !== 'door' || left() === 1));
    const t = list[Math.floor(Math.random() * list.length)];
    if (t) {
      const j = (Math.random() - 0.5) * 0.25;
      const ang = Math.atan2(t.y - s.y, t.x - s.x) + j;
      const pull = 40 + Math.random() * 80;
      ev('pointerdown', s.x, s.y);
      for (let i = 1; i <= 5; i++) { frame(); ev('pointermove', s.x - Math.cos(ang) * pull * i / 5, s.y - Math.sin(ang) * pull * i / 5); }
      ev('pointerup', s.x, s.y); shots++; stageShots++;
    }
    for (let i = 0; i < 110; i++) {
      frame();
      const W = c.clientWidth, H = c.clientHeight;
      if (![s.x, s.y, s.vx, s.vy, s.omega, s.theta].every(Number.isFinite)) problems.push('NaN spinner');
      if (s.x < 0 || s.x > W || s.y < 0 || s.y > H) problems.push(`spinner out ${s.x},${s.y}`);
      if (problems.length > 5) break;
    }
    if (stage() !== lastStage) { stages++; lastStage = stage(); stageShots = 0; }
    worst = Math.max(worst, stageShots);
    if (mode === 'blitz' && !s.blitzActive) document.getElementById('blitzReplayBtn').click();
    if (stageShots > 90 && mode !== 'blitz') { problems.push(`stuck on ${stage()} with ${left()} left: ` + JSON.stringify(s.nodes.map((o) => [o.kind, Math.round(o.x), Math.round(o.y), o.unlocked]))); break; }
  }
  window.removeEventListener('error', onError);
  performance.now = realNow;
  window.requestAnimationFrame = realRaf;
  queue.forEach((cb) => realRaf(cb));
  return { mode, shots, stagesCleared: stages, stage: stage(), worstShotsOnOneStage: worst, nodes: s.nodes.length, flux: window.__fv.getFlux(), problems };
};
'soak ready';
