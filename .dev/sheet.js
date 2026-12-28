// Contact sheet of forged parts for visual checks (needs ?dev=1): await __sheet() covers the page.
window.__sheet = async (again) => {
  const F = window.__fv, V = F.STOCK_SERVICE;
  const el = document.createElement('div');
  el.id = '__sheet';
  el.style.cssText = 'position:fixed;inset:0;z-index:9999;background:#1b1c20;display:flex;flex-wrap:wrap;align-content:flex-start;gap:6px;padding:6px';
  document.getElementById('__sheet')?.remove();
  document.body.append(el);
  const times = {};
  const put = (name, make, css = 180) => {
    let c; const t = performance.now(); try { c = make(); } catch (_) { return; } // its picture is still loading
    times[name] = Math.round(performance.now() - t);
    c.style.cssText = `width:${css}px;height:${css}px`; el.append(c);
  };
  const body = (mods, S = 512) => () => F.wholePic(F.PIECES[0], { ...F.NO_MODS, ...mods }, S);
  put('body', body({})); put('polish', body({ finish: 'polish', metal: 'ss' })); put('blue', body({ bodyColour: '#4676e8' })); put('stone', body({ finish: 'stone', button: 'agate' }));
  put('bearing', () => F.forgeBearing({ ...V, lube: 'dry' }, { S: 360 })); put('steel', () => F.forgeBearing({ ...V, bearing: 'steel', lube: 'dry' }, { S: 360 }));
  put('ceramic', () => F.forgeBearing({ ...V, bearing: 'ceramic', balls: '10', lube: 'dry' }, { S: 360 })); put('shield', () => F.forgeBearing({ ...V, cover: 'shield' }, { S: 360 }));
  for (const lube of ['thin', 'thick', 'grease', 'film']) put(lube, () => F.forgeBearing({ ...V, lube, drops: '2' }, { S: 360, zoom: 2.3, cy: -0.76 }));
  if (!again) { await new Promise((r) => setTimeout(r, 1500)); return __sheet(true); }
  return times;
};
