// Drives the bench for screenshots. Refuses to run anywhere but the test address, so a real save stays safe.
if (location.host !== '127.0.0.1:5191') throw new Error('wrong address: ' + location.host);
window.__b = {
  tab: (id) => document.querySelector(`#benchTabs [data-tab="${id}"]`).click(),
  item: (id) => { __b.tab('fidget'); document.querySelector(`[data-item="${id}"]`).click(); },
  pick: (set, id = '') => document.querySelector(`[data-part="${set}:${id}"]`).click(),
  paint: (key, value) => { __b.tab('colour'); document.querySelector(`[data-paint="${key}"]`).click(); document.querySelector(`[data-colour="${value}"]`).click(); },
  // A sheet of pictures over the page: rows of [label, canvas].
  sheet: (cells, size = 180) => {
    document.getElementById('__sheet')?.remove();
    const el = document.createElement('div');
    el.id = '__sheet';
    el.style.cssText = 'position:fixed;inset:0;z-index:99999;overflow:auto;background:#777a82;display:flex;flex-wrap:wrap;align-content:flex-start;gap:4px;font:10px monospace';
    cells.forEach(([label, pic]) => { const d = document.createElement('div'); const c = document.createElement('canvas'); c.width = c.height = size * 2; c.style.cssText = `width:${size}px;height:${size}px;display:block`; const k = Math.min(size * 2 / pic.width, size * 2 / pic.height); const g = c.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(pic, size - pic.width * k / 2, size - pic.height * k / 2, pic.width * k, pic.height * k); d.append(c, label); el.append(d); });
    document.body.append(el);
  }
};
