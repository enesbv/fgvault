// Runs the game on a hand-cranked clock, so it also works while the Browser pane is hidden.
// await __crank('index.html?dev=1&targets=screws') then __step(60). __play('vault', stop) shoots until stop(state).
window.__crank = async (url) => {
  const [path, query] = url.split('?');
  const html = await (await fetch(path + '?x=' + Date.now())).text();
  history.replaceState(null, '', path + '?' + query);
  const shim = `<script>(()=>{let q=[],t=performance.now();performance.now=()=>t;window.requestAnimationFrame=(cb)=>{q.push(cb);return q.length};
    window.__step=(n=1)=>{for(let i=0;i<n;i++){t+=1000/60;const r=q;q=[];r.forEach((f)=>f(t))}return t};})();<\/script>`;
  document.open(); document.write(html.replace('<head>', '<head>' + shim)); document.close();
};
window.__play = (stop, tries = 40) => {
  const s = __fv.state, c = document.getElementById('vaultCanvas');
  const ev = (type, x, y) => { const R = c.getBoundingClientRect(); c.dispatchEvent(new PointerEvent(type, { clientX: R.left + x, clientY: R.top + y, pointerId: 77, bubbles: true, isPrimary: true, pointerType: 'touch' })); };
  for (let n = 0; n < tries; n++) {
    s.omega = 190;
    const left = s.nodes.filter((o) => !o.unlocked && o.kind !== 'booster');
    const t = left.find((o) => o.kind !== 'door') || left[0];
    if (t) {
      const a = Math.atan2(t.y - s.y, t.x - s.x);
      ev('pointerdown', s.x, s.y);
      for (let i = 1; i <= 5; i++) { __step(); ev('pointermove', s.x - Math.cos(a) * 20 * i, s.y - Math.sin(a) * 20 * i); }
      ev('pointerup', s.x, s.y);
    }
    for (let i = 0; i < 90; i++) { __step(); if (stop(s)) return { n, i, wave: s.wave }; }
  }
  return 'never';
};
