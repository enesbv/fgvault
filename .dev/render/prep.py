"""Step 1 of 3. Reads the outline of every pocket EDC from its photo.
python prep.py <work folder>   ->  outlines.npz, inside.json"""
import json, os, re, sys
import numpy as np
from PIL import Image
from scipy import ndimage

DEMO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
html = open(os.path.join(DEMO, 'index.html'), encoding='utf-8').read()
block = html[html.index('const EDCS = ['):]
block = block[:block.index('\n  ];')]
fields, info = {}, {}
for m in re.finditer(r"\{\s*id: '(\w+)', type: '(\w+)'.*?perk:", block, re.S):
    text = m.group(0)
    num = lambda k: int(re.search(r'\b%s: (\d+)' % k, text).group(1))
    e = dict(id=m.group(1), type=m.group(2), w=num('w'), h=num('h'))
    yy, xx = np.mgrid[0:e['h'], 0:e['w']] + 0.5
    if e['type'] == 'coin':
        x, y, w, h = map(int, re.search(r'dial: \{ x: (\d+), y: (\d+), w: (\d+), h: (\d+)', text).groups())
        dist = w / 2 - np.hypot(xx - x - w / 2, (yy - y - h / 2) * w / h)
        e['box'] = [x, y, w, h]
    else:
        im = np.asarray(Image.open(os.path.join(DEMO, 'assets/edc/%s_base.webp' % e['id'])).convert('RGBA').resize((e['w'], e['h']))).astype(float)
        solid = ndimage.binary_opening(im[..., 3] > 127, iterations=3)
        names, n = ndimage.label(solid)
        solid = names == 1 + np.argmax(ndimage.sum(solid, names, range(1, n + 1)))
        ys, xs = np.where(solid)
        e['box'] = [int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)]
        if e['type'] == 'fan':
            # An odd shape: signed distance to the cut-out, smoothed so the milled edge does not repeat stray pixels.
            dist = ndimage.distance_transform_edt(np.pad(solid, 1))[1:-1, 1:-1] - ndimage.distance_transform_edt(~solid)
            dist = ndimage.gaussian_filter(dist, 3.5)
        else:
            # A block with round corners. The edges sit where most of the cut-out ends, not at its furthest pixel.
            ends = lambda a: (np.median(a.argmax(1)[a.any(1)]), a.shape[1] - np.median(a[:, ::-1].argmax(1)[a.any(1)]))
            (x0, x1), (y0, y1) = ends(solid), ends(solid.T)
            e['box'] = [int(round(x0)), int(round(y0)), int(round(x1 - x0)), int(round(y1 - y0))]
            cx, cy, hw, hh = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
            filled, best = ndimage.binary_fill_holes(solid), None
            for r in np.arange(0.2, 1.001, 0.02) * hw:
                qx, qy = abs(xx - cx) - hw + r, abs(yy - cy) - hh + r
                d = r - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)
                miss = np.sum((d > 0) != filled)
                if best is None or miss < best:
                    best, dist, e['corner'] = miss, d, round(float(r / hw), 2)
        # The colour it was photographed in, from the end that shows.
        end = np.zeros_like(solid)
        end[int(ys.max() - e['box'][3] * 0.22):] = True
        see = solid & end & (dist > 12) & (im[..., :3].sum(-1) > 150)
        e['tint'] = [int(v) for v in im[see][:, :3].mean(0)]
        if e['type'] == 'fan':
            e['pivot'] = list(map(int, re.search(r'pivot: \[(\d+), (\d+)\]', text).groups()))
    fields[e['id']] = dist.astype(np.float32)
    info[e['id']] = e
np.savez_compressed(os.path.join(OUT, 'outlines.npz'), **fields)
json.dump(info, open(os.path.join(OUT, 'inside.json'), 'w'), indent=1)
print(json.dumps(info))
