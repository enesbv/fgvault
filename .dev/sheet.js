// Contact sheet of forged parts for visual checks (needs ?dev=1): __sheet() covers the page.
window.__sheet = () => {
  const F = window.__fv, B = F.DEFAULT_BUILD, V = F.STOCK_SERVICE;
  const el = document.createElement('div');
  el.id = '__sheet';
  el.style.cssText = 'position:fixed;inset:0;z-index:9999;background:#1b1c20;display:flex;flex-wrap:wrap;align-content:flex-start;gap:6px;padding:6px';
  document.getElementById('__sheet')?.remove();
  document.body.append(el);
  const times = {};
  const put = (name, make, css = 180) => {
    const t = performance.now(); const c = make(); times[name] = Math.round(performance.now() - t);
    c.style.cssText = `width:${css}px;height:${css}px`; el.append(c);
  };
  const body = (b, S = 512) => () => { const x = { ...B, ...b }; const c = F.forgeBody(x, V, { S }); c.getContext('2d').drawImage(F.forgeCap(x, { S }), 0, 0); return c; };
  put('body', body({})); put('polish', body({ finish: 'polish', metal: 'ss' })); put('blue', body({ bodyColour: '#4676e8' })); put('stone', body({ finish: 'stone', button: 'cu', shape: 'quad' }));
  put('bearing', () => F.forgeBearing({ ...V, lube: 'dry' }, { S: 360 })); put('steel', () => F.forgeBearing({ ...V, bearing: 'steel', lube: 'dry' }, { S: 360 }));
  put('ceramic', () => F.forgeBearing({ ...V, bearing: 'ceramic', balls: '10', lube: 'dry' }, { S: 360 })); put('shield', () => F.forgeBearing({ ...V, cover: 'shield' }, { S: 360 }));
  for (const lube of ['thin', 'thick', 'grease', 'film']) put(lube, () => F.forgeBearing({ ...V, lube, drops: '2' }, { S: 360, zoom: 2.3, cy: -0.76 }));
  return times;
};
