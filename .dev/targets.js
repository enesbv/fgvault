// Contact sheet of every target sprite on both trays (requires ?dev=1). Usage: __targets()
window.__targets = () => {
  const { TARGET_ART, targetSprite } = window.__fv;
  const box = document.createElement('div');
  box.style.cssText = 'position:fixed;inset:0;z-index:9999;overflow:auto;font:10px sans-serif';
  const t0 = performance.now();
  for (const [bg, ink] of [['#1c1d20', '#aaa'], ['#dcdde0', '#444']]) {
    const row = document.createElement('div');
    row.style.cssText = `background:${bg};color:${ink};display:flex;flex-wrap:wrap;gap:6px;padding:10px`;
    for (const key of Object.keys(TARGET_ART)) {
      const cell = document.createElement('div'), img = new Image();
      img.src = targetSprite(key).toDataURL();
      img.width = key.includes('door') ? 110 : key.startsWith('ball') ? 34 : 76;
      cell.append(img, document.createElement('br'), key);
      row.append(cell);
    }
    box.append(row);
  }
  document.body.append(box);
  return Math.round(performance.now() - t0) + ' ms';
};
