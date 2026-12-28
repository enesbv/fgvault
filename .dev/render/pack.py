"""Step 3 of 3. Cuts the renders out and packs them for the game.
python pack.py <work folder>   ->  ../../assets/render/*.webp
A file is a column of equal cells: the picture, then one black cell per colour whose alpha says where it goes."""
import json, os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image

WORK = sys.argv[1]
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'render'))
os.makedirs(OUT, exist_ok=True)
INFO = json.load(open(os.path.join(WORK, 'inside.json')))
load = lambda n: np.asarray(Image.open(os.path.join(WORK, 'out', n + '.png')).convert('RGBA')).astype(np.float32) / 255


def coords(im, half_w, half_h, cy=0):
    h, w = im.shape[:2]
    y, x = np.mgrid[0:h, 0:w] + 0.5
    return (x / w * 2 - 1) * half_w, -(y / h * 2 - 1) * half_h + cy, w / (2 * half_w)


def save(name, pics, masks=(), cut=None, q=88):
    cells = []
    for p in pics:
        p = p.copy()
        if cut is not None:
            p[..., 3] *= cut
        cells.append(p)
    for m, ch in masks:
        c = np.zeros_like(pics[0])
        c[..., 3] = m[..., ch] * cells[0][..., 3]
        cells.append(c)
    im = Image.fromarray((np.concatenate(cells) * 255 + 0.5).clip(0, 255).astype(np.uint8))
    path = os.path.join(OUT, name + '.webp')
    im.save(path, quality=q, method=5, alpha_quality=90)


def targets():
    """Every target in one picture, so they all arrive together. Prints the order for TARGET_KEYS in the game."""
    cell, cols = 256, 6
    names = sorted(f[7:-4] for f in os.listdir(os.path.join(WORK, 'out')) if f.startswith('target_') and not f.endswith('_id.png'))
    if not names:
        return
    sheet = Image.new('RGBA', (cell * cols, cell * -(-len(names) // cols)))
    for i, n in enumerate(names):
        p = load('target_' + n)
        if n == 'oil':  # a thin bead lets some of the tray through
            p[..., 3] *= 0.93
        p[..., :3] *= p[..., 3:]  # premultiplied, or the resize would drag dark edges in
        q = np.stack([np.asarray(Image.fromarray(p[..., k]).resize((cell, cell), Image.LANCZOS)) for k in range(4)], -1).clip(0, 1)
        q[..., :3] /= np.maximum(q[..., 3:], 1e-4)
        sheet.paste(Image.fromarray((q.clip(0, 1) * 255 + 0.5).astype(np.uint8)), (i % cols * cell, i // cols * cell))
    sheet.save(os.path.join(OUT, 'targets.webp'), quality=90, method=6, alpha_quality=95)
    print(names)


def pack(n):
    kind = n.split('_')[0]
    if kind == 'base':
        if n.endswith('_satin'):
            return
        m = load(n + '_id')
        save('in_' + n.split('_')[1], [load(n), load(n.replace('_metal', '_satin'))], [(m, 0), (m, 1)])
        return
    p = load(n)
    if kind == 'bearing':
        save(n, [p])
        return
    m = load(n + '_id')
    edge = lambda d, px: np.clip(d * px + 0.5, 0, 1)
    if kind == 'magnet':
        x, y, px = coords(p, 1.25, 1.25)
        cut = edge(1.165 - np.hypot(x, y), px)
    elif kind == 'track':
        half = (int(n.split('_')[1]) - 1) / 2 * 0.34
        x, y, px = coords(p, 0.2, half + 0.2)
        cut = edge(0.125 * 1.35 * 1.07 - np.hypot(x, np.maximum(abs(y) - half, 0)), px)
    elif kind == 'ring':
        x, y, px = coords(p, 0.92, 0.92)
        cut = edge(0.075 * 1.35 * 1.07 - abs(np.hypot(x, y) - 0.78), px)
    elif kind == 'arc':
        x, y, px = coords(p, 0.62, 0.2, -0.03)
        e = INFO['poker']
        R = 0.66 * 0.9 * e['h'] / (e['box'][2] / 2)
        a = np.clip(np.arctan2(x, y + R), -0.2, 0.2)
        cut = edge(0.075 * 1.35 * 1.07 - np.hypot(x - np.sin(a) * R, y + R - np.cos(a) * R), px)
    elif kind == 'lip':
        x, y, px = coords(p, 1.16, 1.16)
        cut = np.clip((1.14 - np.hypot(x, y)) / 0.05, 0, 1)
    else:
        cut = None
    save(n, [p], [(m, 0)], cut)


if __name__ == '__main__':
    only = sys.argv[2:]
    names = [f[:-4] for f in sorted(os.listdir(os.path.join(WORK, 'out'))) if f.endswith('.png') and not f.endswith('_id.png')]
    if not only or 'targets' in only:
        targets()
    names = [n for n in names if not n.startswith('target_')]
    with Pool(6) as pool:
        pool.map(pack, [n for n in names if not only or any(n.startswith(o) for o in only)], 4)
    files = [os.path.join(OUT, f) for f in os.listdir(OUT)]
    print('%d files, %.2f MB' % (len(files), sum(map(os.path.getsize, files)) / 1e6))
