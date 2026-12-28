"""Step 2 of 3. Models the parts and renders each one straight from above.
blender -b --factory-startup -P scene.py -- <work folder> [name prefix ...]
Every part gets <name>.png (neutral metal, transparent around it) and <name>_id.png:
red = takes the plate, ring or button colour, green = takes the case colour."""
import bpy, json, os, sys
import numpy as np

ARGS = sys.argv[sys.argv.index('--') + 1:]
WORK, ONLY = ARGS[0], ARGS[1:]
SAMPLES = int(os.environ.get('SPP', 256))
INFO = json.load(open(os.path.join(WORK, 'inside.json')))
FIELDS = np.load(os.path.join(WORK, 'outlines.npz'))
rng = np.random.default_rng(4)


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(x, y, seed=0):
    def h(i, j):
        v = np.sin(i * 127.1 + j * 311.7 + seed * 17.3) * 43758.5453
        return v - np.floor(v)
    i, j = np.floor(x), np.floor(y)
    u, v = smooth(0, 1, x - i), smooth(0, 1, y - j)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v


# ---------------------------------------------------------------- studio
def reset():
    for block in (bpy.data.objects, bpy.data.meshes, bpy.data.materials):
        for b in list(block):
            block.remove(b)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'OPTIX'
    p.get_devices()
    for d in p.devices:
        d.use = d.type == 'OPTIX'
    s.cycles.device = 'GPU'
    s.cycles.samples = SAMPLES
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 10
    s.cycles.transparent_max_bounces = 12
    s.cycles.sample_clamp_indirect = 6
    s.render.film_transparent = True
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA'
    s.render.resolution_percentage = 100
    w = bpy.data.worlds.get('room') or bpy.data.worlds.new('room')
    s.world = w
    s.view_settings.exposure = 0
    w.use_nodes = True
    # The room gets darker towards the floor, which gives every ball a dark rim.
    t = w.node_tree
    if 'sky' not in t.nodes:
        g, x, r = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeSeparateXYZ'), t.nodes.new('ShaderNodeValToRGB')
        r.name = 'sky'
        for k, (at, v) in enumerate([(0.0, 0.02), (0.35, 0.05), (0.62, 0.30)]):
            c = r.color_ramp.elements[k] if k < 2 else r.color_ramp.elements.new(at)
            c.position, c.color = at, (v * 0.94, v * 0.98, v * 1.04, 1)
        t.links.new(g.outputs['Generated'], x.inputs[0])
        t.links.new(x.outputs['Z'], r.inputs[0])
        t.links.new(r.outputs[0], t.nodes['Background'].inputs[0])
    t.nodes['Background'].inputs[1].default_value = 1


def card(size=1.0):
    """One large light table over the bench: a softbox top left, a strip bottom right, grey between.
    It is close, so every point of a flat plate mirrors another part of it."""
    im = bpy.data.images.get('card')
    if not im:
        n = 512
        v, u = np.mgrid[0:n, 0:n] / (n - 1) * 16 - 8  # u right, v up
        val = 0.56 + 0.30 * np.clip((-u + v) / 5, -1.2, 1.2)
        val += 3.4 * smooth(2.3, 1.3, abs(u + 2.9)) * smooth(2.0, 1.0, abs(v - 3.1))
        a, b = (u + v) * 0.707, (u - v) * 0.707
        val += 1.5 * smooth(0.9, 0.45, abs(b - 4.6)) * smooth(3, 2, abs(a))
        k = smooth(8, 5.0, np.hypot(u, v))
        val = val * k + 0.28 * (1 - k)
        px = np.ones((n, n, 4), np.float32)
        px[..., :3] = val[..., None] * np.array([1.0, 0.985, 0.965])
        im = bpy.data.images.new('card', n, n, float_buffer=True)
        im.colorspace_settings.name = 'Non-Color'
        im.pixels.foreach_set(px.ravel())
        im.pack()
    me = bpy.data.meshes.new('card')
    me.from_pydata(np.array([(-8, -8, 5), (8, -8, 5), (8, 8, 5), (-8, 8, 5)]) * size, [], [(0, 3, 2, 1)])
    me.uv_layers.new().data.foreach_set('uv', [0, 0, 0, 1, 1, 1, 1, 0])
    m = bpy.data.materials.new('card')
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    e, o, i = t.nodes.new('ShaderNodeEmission'), t.nodes.new('ShaderNodeOutputMaterial'), t.nodes.new('ShaderNodeTexImage')
    i.image = im
    e.inputs[1].default_value = 1.0
    t.links.new(i.outputs[0], e.inputs[0])
    t.links.new(e.outputs[0], o.inputs[0])
    me.materials.append(m)
    ob = bpy.data.objects.new('card', me)
    bpy.context.collection.objects.link(ob)
    ob.visible_camera = False
    ob['card'] = 1


def shoot(name, half_w, half_h, res_x, cx=0.0, cy=0.0, res_y=None, light=0.7):
    card(light)
    s = bpy.context.scene
    c = bpy.data.cameras.new('cam')
    c.type = 'ORTHO'
    c.ortho_scale = 2 * max(half_w, half_h)
    c.clip_end = 100
    ob = bpy.data.objects.new('cam', c)
    ob.location = (cx, cy, 20)
    bpy.context.collection.objects.link(ob)
    s.camera = ob
    s.render.resolution_x = res_x
    s.render.resolution_y = res_y or round(res_x * half_h / half_w)
    s.view_settings.view_transform = 'Standard'
    s.cycles.samples = SAMPLES
    s.cycles.use_denoising = True
    s.render.filepath = os.path.join(WORK, 'out', name + '.png')
    bpy.ops.render.render(write_still=True)
    # Second pass: which colour each point takes.
    swapped = []
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or 'card' in o:
            continue
        for slot in o.material_slots:
            swapped.append((slot, slot.material))
            slot.material = flat(tuple(slot.material.get('id', (0, 0, 0))))
    s.view_settings.view_transform = 'Raw'
    s.cycles.samples = 24
    s.cycles.use_denoising = False
    s.render.filepath = os.path.join(WORK, 'out', name + '_id.png')
    bpy.ops.render.render(write_still=True)
    for slot, m in swapped:
        slot.material = m
    print('DONE', name, flush=True)


def flat(rgb):
    key = 'id%s' % (rgb,)
    m = bpy.data.materials.get(key)
    if not m:
        m = bpy.data.materials.new(key)
        m.use_nodes = True
        t = m.node_tree
        t.nodes.clear()
        e, o = t.nodes.new('ShaderNodeEmission'), t.nodes.new('ShaderNodeOutputMaterial')
        e.inputs[0].default_value = (*rgb, 1)
        t.links.new(e.outputs[0], o.inputs[0])
    return m


# ---------------------------------------------------------------- materials
def material(name, rgb, metal=1.0, rough=0.3, ident=(0, 0, 0), grain=None, aniso=0.0, coat=0.0, image=None, bump=0.05, sss=0.0):
    """grain: 'brush' long straight marks, 'turn' lathe lines, 'blast' fine and even."""
    m = bpy.data.materials.new(name)
    m['id'] = ident
    m.use_nodes = True
    t = m.node_tree
    p = t.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*rgb, 1)
    p.inputs['Metallic'].default_value = metal
    p.inputs['Roughness'].default_value = rough
    p.inputs['Coat Weight'].default_value = coat
    p.inputs['Coat Roughness'].default_value = 0.04
    if sss:
        p.inputs['Subsurface Weight'].default_value = sss
        p.inputs['Subsurface Radius'].default_value = (0.06, 0.05, 0.035)
    pos = t.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    if grain:
        n = t.nodes.new('ShaderNodeTexNoise')
        n.inputs['Detail'].default_value = 3
        n.inputs['Scale'].default_value = 1
        v = t.nodes.new('ShaderNodeVectorMath')
        v.operation = 'MULTIPLY'
        if grain == 'turn':
            # Only the distance from the axis matters, so the marks are circles.
            f = t.nodes.new('ShaderNodeVectorMath')
            f.operation = 'MULTIPLY'
            f.inputs[1].default_value = (1, 1, 0)
            t.links.new(pos, f.inputs[0])
            l = t.nodes.new('ShaderNodeVectorMath')
            l.operation = 'LENGTH'
            t.links.new(f.outputs[0], l.inputs[0])
            t.links.new(l.outputs['Value'], v.inputs[0])
            v.inputs[1].default_value = (95, 0, 0)
        else:
            t.links.new(pos, v.inputs[0])
            v.inputs[1].default_value = (70, 1.6, 1) if grain == 'brush' else (60, 60, 60)
        t.links.new(v.outputs[0], n.inputs['Vector'])
        b = t.nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = bump
        b.inputs['Distance'].default_value = 0.02
        t.links.new(n.outputs[0], b.inputs['Height'])
        t.links.new(b.outputs[0], p.inputs['Normal'])
        r = t.nodes.new('ShaderNodeMapRange')
        r.inputs['To Min'].default_value = rough * 0.8
        r.inputs['To Max'].default_value = rough * 1.2
        t.links.new(n.outputs[0], r.inputs['Value'])
        t.links.new(r.outputs[0], p.inputs['Roughness'])
    if aniso:
        p.inputs['Anisotropic'].default_value = aniso
        g = t.nodes.new('ShaderNodeTangent')
        g.direction_type = 'RADIAL'
        g.axis = 'Z'
        t.links.new(g.outputs[0], p.inputs['Tangent'])
    if image:
        i = t.nodes.new('ShaderNodeTexImage')
        i.image = bpy.data.images.load(image)
        q = t.nodes.new('ShaderNodeVectorMath')
        q.operation = 'MULTIPLY_ADD'
        q.inputs[1].default_value = (0.5, 0.5, 0)
        q.inputs[2].default_value = (0.5, 0.5, 0)
        t.links.new(pos, q.inputs[0])
        t.links.new(q.outputs[0], i.inputs['Vector'])
        t.links.new(i.outputs[0], p.inputs['Base Color'])
    return m


def oil(name, tint, ident):
    """A clear film: what lies under it shows through in its colour, and it mirrors the room."""
    m = bpy.data.materials.new(name)
    m['id'] = ident
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    clear, shine, mix = t.nodes.new('ShaderNodeBsdfTransparent'), t.nodes.new('ShaderNodeBsdfGlossy'), t.nodes.new('ShaderNodeMixShader')
    body, first = t.nodes.new('ShaderNodeBsdfDiffuse'), t.nodes.new('ShaderNodeMixShader')
    fres, o = t.nodes.new('ShaderNodeFresnel'), t.nodes.new('ShaderNodeOutputMaterial')
    clear.inputs[0].default_value = (*tint, 1)
    body.inputs[0].default_value = (*[c * 0.8 for c in tint], 1)
    first.inputs[0].default_value = 0.12
    shine.inputs['Roughness'].default_value = 0.05
    fres.inputs[0].default_value = 1.6
    t.links.new(clear.outputs[0], first.inputs[1])
    t.links.new(body.outputs[0], first.inputs[2])
    t.links.new(fres.outputs[0], mix.inputs[0])
    t.links.new(first.outputs[0], mix.inputs[1])
    t.links.new(shine.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], o.inputs[0])
    return m


PLATE, CASE = (1, 0, 0), (0, 1, 0)
M = {}


def mats():
    M.clear()
    M.update(
        plate=material('plate', (0.62, 0.62, 0.62), rough=0.36, ident=PLATE, grain='brush', bump=0.10),
        dial=material('dial', (0.62, 0.62, 0.62), rough=0.30, ident=PLATE, grain='turn', aniso=0.55),
        satin=material('satin', (0.80, 0.80, 0.80), metal=0, rough=0.38, ident=PLATE),
        case=material('case', (0.62, 0.62, 0.62), rough=0.34, ident=CASE, grain='blast', bump=0.05),
        groove=material('groove', (0.55, 0.55, 0.55), rough=0.24, ident=PLATE),
        dark=material('dark', (0.018, 0.019, 0.022), metal=0, rough=0.5),
        nickel=material('nickel', (0.72, 0.72, 0.735), rough=0.17, grain='turn', aniso=0.6, bump=0.03),
        disc=material('disc', (0.74, 0.74, 0.755), rough=0.15, grain='turn', aniso=0.85, bump=0.03),
        steel=material('steel', (0.70, 0.71, 0.73), rough=0.24, grain='turn', aniso=0.5),
        race=material('race', (0.62, 0.63, 0.65), rough=0.12),
        chrome=material('chrome', (0.78, 0.79, 0.81), rough=0.035),
        nitride=material('nitride', (0.016, 0.018, 0.024), metal=0, rough=0.04, coat=0.25),
        zirconia=material('zirconia', (0.92, 0.905, 0.87), metal=0, rough=0.08, coat=0.7, sss=0.2),
        zirring=material('zirring', (0.87, 0.85, 0.80), metal=0, rough=0.16, coat=0.5, sss=0.1),
        cage=material('cage', (0.52, 0.53, 0.55), rough=0.28),
        peek=material('peek', (0.50, 0.42, 0.29), metal=0, rough=0.42, sss=0.1),
        moly=material('moly', (0.23, 0.235, 0.25), metal=0.85, rough=0.42, grain='blast', bump=0.10),
        thin=oil('thin', (1.0, 0.70, 0.27), (0.45, 0, 0)),
        thick=oil('thick', (0.95, 0.47, 0.10), (0.25, 0, 0)),
        grease=material('grease', (0.90, 0.865, 0.74), metal=0, rough=0.30, coat=0.35, sss=0.4),
    )


# ---------------------------------------------------------------- shapes
def add(name, verts, faces, mat, sharp=None, index=None):
    me = bpy.data.meshes.new(name)
    verts, faces = np.asarray(verts, np.float32), np.asarray(faces, np.int32)
    n = faces.shape[1]
    me.vertices.add(len(verts))
    me.vertices.foreach_set('co', verts.ravel())
    me.loops.add(faces.size)
    me.loops.foreach_set('vertex_index', faces.ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set('loop_start', np.arange(len(faces), dtype=np.int32) * n)
    me.polygons.foreach_set('use_smooth', np.ones(len(faces), bool))
    for m in mat if isinstance(mat, list) else [mat]:
        me.materials.append(m)
    if index is not None:
        me.polygons.foreach_set('material_index', index.astype(np.int32))
    me.update(calc_edges=True)
    me.validate()
    if sharp:
        me.set_sharp_from_angle(angle=np.radians(sharp))
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def fillet(profile, r, steps=5):
    """Rounds every inner corner of a [(r, z), ...] line."""
    pts = [np.array(p, float) for p in profile]
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u, v = a - b, c - b
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        k = min(r, lu * 0.45, lv * 0.45)
        p, q = b + u / lu * k, b + v / lv * k
        for t in np.linspace(0, 1, steps):
            out.append((1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q)
    out.append(pts[-1])
    return np.array(out)


def lathe(name, profile, mat, at=(0, 0, 0), seg=256, sharp=35, squash=1):
    p = np.asarray(profile, float)
    a = np.arange(seg) / seg * 2 * np.pi
    v = np.stack([np.outer(p[:, 0], np.cos(a)) + at[0], np.outer(p[:, 0], np.sin(a)) * squash + at[1], np.repeat(p[:, 1:2], seg, 1) + at[2]], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(seg), indexing='ij')
    k = (j + 1) % seg
    f = np.stack([i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j], -1).reshape(-1, 4)
    ob = add(name, v, f, mat, sharp)
    return ob


def ball(at, r, mat):
    a = np.linspace(0, np.pi, 49)
    return lathe('ball', np.stack([np.maximum(np.sin(a), 1e-4) * r, np.cos(a) * r], -1), mat, at, 96, None)


def relief(name, x0, x1, y0, y1, step, height, mat, keep=None, index=None):
    """A surface with one height per point. height, keep, index: f(x, y) on arrays."""
    nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
    x, y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
    z = height(x, y)
    i, j = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1))
    k = (j * nx + i).ravel()
    f = np.stack([k, k + 1, k + nx + 1, k + nx], -1)
    mx, my = x.ravel()[k] + step / 2, y.ravel()[k] + step / 2
    if keep is not None:
        on = keep(mx, my)
        f, mx, my = f[on], mx[on], my[on]
    return add(name, np.stack([x, y, z], -1).reshape(-1, 3), f, mat, None, index(mx, my) if index else None)


# ---------------------------------------------------------------- inside a pocket EDC
WALL, GAP = 0.10, 0.135  # the case wall and the gap around the plate, in half widths


def base(e, satin):
    """The milled case with its contact plate. One unit is half the width of the base."""
    bx, by, bw, bh = e['box']
    U = bw / 2
    F = FIELDS[e['id']]
    cx, cy = e['w'] / 2, e['h'] / 2

    def edge(x, y):
        u, v = np.clip(x * U + cx - 0.5, 0, e['w'] - 1.001), np.clip(cy - y * U - 0.5, 0, e['h'] - 1.001)
        i, j = u.astype(int), v.astype(int)
        a, b = u - i, v - j
        return ((F[j, i] * (1 - a) + F[j, i + 1] * a) * (1 - b) + (F[j + 1, i] * (1 - a) + F[j + 1, i + 1] * a) * b) / U
    mx, my = (bx + bw / 2 - cx) / U, (cy - by - bh / 2) / U
    tall = e['type'] in ('slider', 'stack') and bh / bw > 1.3
    coin = e['type'] == 'coin'

    def hole(x, y):  # 1 at the lip of the slot or bore, less inside
        if tall:
            return np.hypot(x - mx, np.maximum(np.abs(y - my) - 0.75, 0)) / 0.085
        return np.hypot(x - mx, y - my) / 0.16 if coin else np.full_like(x, 9.0)

    def height(x, y):
        d, h = edge(x, y), hole(x, y)
        z = 0.045 * smooth(-0.004, 0.03, d) - 0.24 * smooth(WALL - 0.022, WALL, d)
        lift = smooth(GAP - 0.004, GAP + 0.016, d)
        z = np.where(d > (WALL + GAP) / 2, -0.195 + 0.165 * lift, z)
        k = 0.085 if tall else 0.16
        z = np.where(d > GAP + 0.03, z - 0.012 * smooth(1 + 0.022 / k, 1, h) - 0.20 * smooth(1, 1 - 0.016 / k, h), z)
        return z

    def index(x, y):
        d, h = edge(x, y), hole(x, y)
        return np.where(d < WALL - 0.002, 0, np.where((d < GAP + 0.001) | (h < 0.93), 2, 1))
    x0, x1 = (bx - cx) / U - 0.03, (bx + bw - cx) / U + 0.03
    y1, y0 = (cy - by) / U + 0.03, (cy - by - bh) / U - 0.03
    relief('base', x0, x1, y0, y1, 0.0035, height, [M['case'], M['satin' if satin else 'dial' if coin else 'plate'], M['dark']], lambda x, y: edge(x, y) > -0.002, index)
    if tall:  # the pin that guides the lid
        lathe('pin', fillet([(0.0001, -0.045), (0.028, -0.045), (0.034, -0.03), (0.058, -0.03), (0.066, -0.045), (0.066, -0.2)], 0.008), M['nickel'], (mx, my + 0.35, 0))
    if coin:  # the axle
        lathe('axle', fillet([(0.0001, -0.07), (0.045, -0.07), (0.05, -0.02), (0.105, -0.02), (0.118, -0.04), (0.118, -0.2)], 0.012), M['nickel'], (mx, my, 0))
    if coin:  # turned round its own middle
        for o in bpy.context.scene.objects:
            if o.type == 'MESH' and 'card' not in o:
                o.data.transform(__import__('mathutils').Matrix.Translation((-mx, -my, 0)))
                o.location = (mx, my, 0)
    return cx / U, cy / U


def magnet():
    """One plated disc pressed into its hole. One unit is the radius of the disc."""
    lathe('hole', fillet([(2.2, 0), (1.17, 0), (1.085, -0.07), (1.085, -0.8)], 0.012), M['groove'])
    lathe('gap', [(1.09, -0.45), (0.0001, -0.45)], M['dark'], seg=90)
    lathe('disc', fillet([(0.0001, -0.02), (0.9, -0.02), (1.0, -0.12), (1.0, -0.8)], 0.04), M['disc'])


def lubed(glide, r, z, seat, spots, extra=0.0):
    """Oil or grease lying in a groove. seat(x, y): how far a point is from the groove's middle line."""
    if glide not in ('thin', 'thick', 'grease'):
        return None

    def height(x, y):
        q = np.full_like(x, 9.0)
        for a, b in spots:
            q = np.minimum(q, np.hypot(x - a, y - b))
        q = q / r - 1
        n = noise(x / r * 0.8 + 11, y / r * 0.8 + 5) + 0.5 * noise(x / r * 1.7, y / r * 1.7, 2) - 0.75
        if glide == 'grease':
            return z + r * (0.46 + extra + 0.50 * n + 0.22 * smooth(0.5, 0, q))
        level = {'thin': -0.42, 'thick': -0.02}[glide] + extra
        creep = {'thin': 0.55, 'thick': 0.42}[glide]
        wall = 0.25 * smooth(0.25, 0.0, 1.32 - seat(x, y) / r)
        return z + r * (level + 0.12 * n + creep * np.exp(-np.maximum(q, 0) / 0.16) + wall)
    return height


def track(spots, r, seat, bounds, glide, step):
    """A groove milled into the plate, with a row of balls."""
    wt, z = r * 1.35, -0.155 * r / 0.125 + r
    zp = -0.03

    def height(x, y):
        t = seat(x, y)
        inside = zp - (0.02 + 1.02 * wt * np.sqrt(np.clip(1 - (t / wt) ** 2, 0, 1))) * (t < wt)
        return np.where(t < wt, inside, zp - 0.022 * smooth(wt * 1.10, wt, t))
    dry = glide == 'film'
    relief('groove', *bounds, step, height, [M['groove'], M['moly' if dry else 'groove'], ], None, lambda x, y: (seat(x, y) < wt).astype(int))
    for a, b in spots:
        ball((a, b, z), r, M['moly' if dry else 'chrome'])
    f = lubed(glide, r, z, seat, spots)
    if f:
        relief('lube', *bounds, step, f, M[glide], lambda x, y: seat(x, y) < wt * 0.995)


# ---------------------------------------------------------------- bearings. One unit is the outer radius.
R188 = dict(bore=0.5, pitch=0.76)
SIZES = {
    '8': dict(R188, count=8, ball=0.15), '10': dict(R188, count=10, ball=0.122),
    '608': dict(bore=0.364, pitch=0.7, count=7, ball=0.18), '688': dict(bore=0.5, pitch=0.755, count=10, ball=0.138),
    '6704': dict(bore=0.74, pitch=0.868, count=18, ball=0.064)
}


def bearing(size, kind, lube, drops, shield):
    s = SIZES[size]
    b, p, n = s['ball'], s['pitch'], s['count']
    z = -1.35 * b
    ring = M['zirring' if kind == 'ceramic' else 'steel']
    race = M['moly'] if lube == 'film' else M['zirring' if kind == 'ceramic' else 'race']
    balls = M['moly'] if lube == 'film' else M[{'steel': 'chrome', 'hybrid': 'nitride', 'ceramic': 'zirconia'}[kind]]
    lip, f = b * 0.86, min(0.03, b * 0.2)
    lathe('inner', fillet([(s['bore'], -0.5), (s['bore'], 0), (p - lip, 0), (p - lip, z + b * 0.55)], f), ring, seg=360)
    lathe('outer', fillet([(p + lip, z + b * 0.55), (p + lip, 0), (1, 0), (1, -0.5)], f), ring, seg=360)
    if shield:
        w = lip * 2
        lathe('shield', fillet([(p - lip, -0.02 - b * 0.1), (p - lip + 0.10 * w, -0.012), (p + lip - 0.30 * w, -0.012), (p + lip - 0.24 * w, -0.012 - b * 0.22), (p + lip - 0.12 * w, -0.012 - b * 0.22), (p + lip, -0.004)], 0.012), M['steel'], seg=360)
        return
    # Raceways: the groove the balls run in, seen past the lips.
    a = np.linspace(np.pi * 0.5 + 0.55, np.pi * 1.5 - 0.0, 24)
    for side in (1, -1):
        prof = np.stack([p + side * np.cos(a) * b * 1.05, z + np.sin(a) * b * 1.05], -1)
        lathe('race', prof if side > 0 else prof[::-1], race, seg=360)
    lathe('floor', [(p - b * 1.2, z - b * 1.1), (p + b * 1.2, z - b * 1.1)], M['dark'], seg=90)
    spots = [(np.sin(k / n * 2 * np.pi) * p, np.cos(k / n * 2 * np.pi) * p) for k in range(n)]
    for x, y in spots:
        ball((x, y, z), b, balls)
    # A crown cage: one ring with a pocket for every ball.
    w = b * 0.46
    cage = lathe('cage', fillet([(p - w, z - b * 0.5), (p - w, z + b * 0.42), (p + w, z + b * 0.42), (p + w, z - b * 0.5), (p - w, z - b * 0.5)], b * 0.1), M['moly'] if lube == 'film' else M['peek' if kind == 'ceramic' else 'cage'], seg=720)
    v = np.array([tuple(q.co) for q in cage.data.vertices])
    near = np.min([np.linalg.norm(v - (x, y, z), axis=1) for x, y in spots], 0)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(cage.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.where(near < b * 1.10)[0]], context='VERTS')
    bm.to_mesh(cage.data)
    bm.free()
    for x, y in spots:  # the rim of each pocket
        t = np.linspace(0, 2 * np.pi, 13)
        top = z + b * 0.42
        rr = np.sqrt((b * 1.10) ** 2 - (b * 0.42) ** 2)
        rim = lathe('rim', np.stack([rr + np.cos(t) * b * 0.05, np.sin(t) * b * 0.05], -1), cage.data.materials[0], (x, y, top), 96, None)
        q = np.array([tuple(c.co) for c in rim.data.vertices])
        bm = bmesh.new()
        bm.from_mesh(rim.data)
        bm.verts.ensure_lookup_table()
        far = np.abs(np.hypot(q[:, 0], q[:, 1]) - p) > w * 1.0
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.where(far)[0]], context='VERTS')
        bm.to_mesh(rim.data)
        bm.free()
    if lube in ('thin', 'thick', 'grease'):
        extra = {1: 0.48, 2: 0.78, 3: 1.05}[drops] if lube == 'thin' else {1: 0.38, 2: 0.55, 3: 0.72}[drops] if lube != 'grease' else 0.02
        seat = lambda x, y: np.abs(np.hypot(x, y) - p) * 1.32 * b / lip
        h = lubed(lube, b, z, seat, spots, extra)
        relief('lube', -1, 1, -1, 1, 0.0035, h, M[lube], lambda x, y: np.abs(np.hypot(x, y) - p) < lip * 1.02)


# ---------------------------------------------------------------- buttons. One unit is the radius.
def button(style):
    turned = material('turned', (0.62, 0.62, 0.62), rough=0.23, ident=PLATE, grain='turn', aniso=0.62, bump=0.035)
    bright = material('bright', (0.62, 0.62, 0.62), rough=0.16, ident=PLATE)
    r = np.linspace(0.0001, 0.9, 400)
    edge = [(0.93, 0.0), (0.985, -0.03), (1.0, -0.075), (1.0, -0.4)]
    if style in ('agate', 'tiger', 'meteor'):
        lathe('bezel', fillet([(0.79, -0.2), (0.80, 0.0), (0.835, 0.035), *edge], 0.02), bright, seg=360)
        c = np.linspace(0, 0.795, 120)
        dome = 0.17 * np.sqrt(np.clip(1 - (c / 0.86) ** 2, 0, 1)) - 0.075
        m = material(style, (1, 1, 1), metal=0.75 if style == 'meteor' else 0, rough=0.3, coat=1, image=os.path.join(WORK, 'stone_%s.ppm' % style))
        c[0] = 0.0001
        lathe('stone', np.stack([c, dome], -1), m, seg=360, sharp=None)
        return
    if style == 'cu':  # knurled
        def height(x, y):
            q = np.hypot(x, y)
            u, v = (x + y) * 15.5, (x - y) * 15.5
            tri = lambda t: np.abs(((t / np.pi) % 1) * 2 - 1)
            z = 0.05 * (np.minimum(1 - tri(u), 1 - tri(v)) * 1.0) - 0.045
            z = z * smooth(0.82, 0.80, q)
            return np.where(q > 0.82, 0.012 * smooth(0.82, 0.85, q) - 0.06 * smooth(0.93, 1.0, q) ** 2, z)
        relief('knurl', -1, 1, -1, 1, 0.004, height, bright, lambda x, y: np.hypot(x, y) < 0.996)
        return
    if style == 'ss':
        z = -0.17 * smooth(0.9, 0.0, r)
    elif style == 'ti':
        z = 0.30 * np.sqrt(np.clip(1 - (r / 1.02) ** 2, 0, 1)) - 0.14
    elif style == 'br':
        z = -0.024 * (0.5 - 0.5 * np.cos(r / 0.9 * 9 * 2 * np.pi)) ** 1.6
    else:
        z = -0.03 * smooth(0.84, 0.82, r)
    lathe('top', np.concatenate([np.stack([r, z], -1), np.array(edge)]), turned, seg=360)


def seat():
    """The turned face the button hides. One unit is its radius."""
    m = material('turned', (0.62, 0.62, 0.62), rough=0.27, ident=PLATE, grain='turn', aniso=0.6)
    lathe('seat', fillet([(0.0001, -0.02), (0.9, -0.02), (0.93, 0.0), (0.975, 0.0), (1.0, -0.03), (1.0, -0.3)], 0.012), m, seg=360)


def lip():
    """The step around a pressed-in bearing. One unit is the bearing's radius."""
    m = material('lip', (0.62, 0.62, 0.62), rough=0.2, ident=PLATE)
    lathe('lip', fillet([(1.2, 0), (1.12, 0), (1.10, -0.035), (1.02, -0.035), (1.012, -0.05), (1.012, -0.5)], 0.008), m, seg=360)
    lathe('gap', [(1.02, -0.3), (0.0001, -0.3)], M['dark'], seg=90)


# ---------------------------------------------------------------- targets. One unit is the target's radius.
SPAN = 1.32  # half width of the picture, the same as TARGET_SPAN in the game
ONE_ROW = [(0.7, 0.2, 8)]
DOOR_ROWS = [(0.835, 0.115, 18), (0.575, 0.115, 12), (0.32, 0.1, 7)]


def paints():
    # The tray throws light back up, so black balls keep an outline on the dark one.
    for e, v in zip(bpy.data.worlds['room'].node_tree.nodes['sky'].color_ramp.elements, (0.12, 0.17, 0.34)):
        e.color = (v * 0.97, v * 0.985, v * 1.02, 1)
    bpy.context.scene.view_settings.exposure = 0.3
    M.update(
        white=material('white', (0.93, 0.92, 0.895), metal=0, rough=0.07, coat=1, sss=0.1),
        black=material('black', (0.026, 0.027, 0.031), metal=0, rough=0.09, coat=1),
        titan=material('titan', (0.52, 0.53, 0.555), rough=0.14),
        amber=material('amber', (1.0, 0.40, 0.03), metal=0, rough=0.07, coat=1, sss=0.1),
        whitering=material('whitering', (0.92, 0.91, 0.885), metal=0, rough=0.22, coat=0.4),
        blackring=material('blackring', (0.125, 0.128, 0.14), rough=0.28, grain='turn', aniso=0.5, bump=0.03),
        rim=material('rim', (0.70, 0.71, 0.73), rough=0.20, grain='turn', aniso=0.4),
        well=material('well', (0.035, 0.036, 0.041), metal=0.6, rough=0.35),
    )
    for k in ('white', 'black', 'amber'):
        M[k].node_tree.nodes['Principled BSDF'].inputs['Coat IOR'].default_value = 2.0


def target_bearing(rows, ring, balls, empty=0):
    """Rings with rows of balls between them. empty: how many rows, from the outside, have lost theirs."""
    paints()
    bore = 0.17 if len(rows) > 1 else 0.4
    walls = [1.0]
    for p, b, _ in rows:
        walls += [p + b * 0.93, p - b * 0.93]
    walls.append(bore)
    for outer, inner in zip(walls[::2], walls[1::2]):
        lathe('ring', fillet([(inner, -0.5), (inner, 0), (outer, 0), (outer, -0.5)], min(0.03, (outer - inner) * 0.3)), M[ring], seg=360)
    for k, (p, b, n) in enumerate(rows):
        a = np.linspace(-0.35, np.pi + 0.35, 40)
        lathe('race', np.stack([p + np.cos(a)[::-1] * b * 1.03, -0.85 * b - np.sin(a) * b * 1.03], -1), M['race' if balls == 'black' and k >= empty else 'well'], seg=360)
        for i in range(n if k >= empty else 0):
            t = i / n * 2 * np.pi
            ball((np.sin(t) * p, np.cos(t) * p, -0.80 * b), b * 0.97, M[balls])


def target_lid(bore):
    """A closed bearing: one black shield in a thin titanium rim."""
    paints()
    lathe('shield', fillet([(bore, -0.4), (bore, 0.0), (bore + 0.05, 0.0), (bore + 0.075, -0.03), (0.86, -0.03), (0.885, -0.005), (0.925, -0.005), (0.935, -0.06)], 0.014), M['blackring'], seg=360)
    lathe('rim', fillet([(0.93, -0.06), (0.945, 0.012), (1.0, 0.012), (1.0, -0.4)], 0.014), M['rim'], seg=360)


def target_shield():
    """The shield on its own, after it has come off."""
    paints()
    lathe('shield', fillet([(0.47, -0.05), (0.47, 0.0), (0.52, 0.0), (0.545, -0.03), (0.85, -0.03), (0.875, 0.0), (0.94, 0.0), (0.94, -0.05)], 0.014), M['blackring'], seg=360)


def target_magnets(rings, b, colours, caged=False):
    """Magnet balls packed in a hexagon, one colour per ring of balls."""
    paints()
    for q in range(-rings, rings + 1):
        for s in range(max(-rings, -q - rings), min(rings, -q + rings) + 1):
            k = max(abs(q), abs(s), abs(q + s))
            ball(((q + s / 2) * b * 2, -s * b * 1.732, 0), b, M[colours[k]])
    if caged:
        t = np.linspace(0, 2 * np.pi, 33)
        lathe('cage', np.stack([1.155 + np.cos(t) * 0.036, np.sin(t) * 0.036], -1), M['rim'], seg=360)


def target_dish():
    """The shallow dish a cluster sat in."""
    paints()
    r = np.linspace(0.0001, 0.42, 60)
    dish = np.stack([r, -0.09 * np.sqrt(np.clip(1 - (r / 0.43) ** 2, 0, 1)) - 0.012], -1)
    lathe('dish', dish, M['well'], seg=256)
    lathe('rim', fillet([(0.42, -0.03), (0.432, 0.0), (0.49, 0.0), (0.5, -0.03)], 0.012), M['rim'], seg=256)


def target_ball(colour):
    paints()
    ball((0, 0, 0), 1, M[colour])


def target_oil():
    """A round bead of amber oil: clear glass on a lit amber ground, so the light gathers on the far side."""
    paints()
    m = bpy.data.materials.new('bead')
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (1.0, 0.93, 0.75, 1)
    p.inputs['Transmission Weight'].default_value = 1
    p.inputs['Roughness'].default_value = 0.0
    p.inputs['IOR'].default_value = 1.47
    a = np.linspace(0, np.pi / 2, 60)
    top = np.stack([np.maximum(np.sin(a), 1e-4) * 0.88, np.cos(a) ** 0.8 * 0.50], -1)
    lathe('bead', top[::-1], m, seg=256, sharp=60)
    g = material('ground', (1, 1, 1), metal=0, rough=0.6)
    n = g.node_tree.nodes
    pos, dot, ramp = n.new('ShaderNodeNewGeometry'), n.new('ShaderNodeVectorMath'), n.new('ShaderNodeValToRGB')
    dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = (0.42, -0.50, 0)
    add_ = n.new('ShaderNodeMath')
    add_.inputs[1].default_value = 0.5
    for e, at, rgb in zip(ramp.color_ramp.elements, (0.12, 0.95), ((0.42, 0.125, 0.004, 1), (1.0, 0.60, 0.075, 1))):
        e.position, e.color = at, rgb
    l = g.node_tree.links
    l.new(pos.outputs['Position'], dot.inputs[0])
    l.new(dot.outputs['Value'], add_.inputs[0])
    l.new(add_.outputs[0], ramp.inputs[0])
    p = n['Principled BSDF']
    l.new(ramp.outputs[0], p.inputs['Base Color'])
    l.new(ramp.outputs[0], p.inputs['Emission Color'])
    p.inputs['Emission Strength'].default_value = 0.28
    lathe('ground', [(0.879, 0.0), (0.0001, 0.0)], g, seg=256)


def target_jobs():
    W3, W3K, DOOR = ['white'] * 3, ['white', 'white', 'black'], ['white', 'white', 'titan', 'black']
    small = {
        'oil': (target_oil,),
        'bearing-chime': (target_bearing, ONE_ROW, 'whitering', 'black'),
        'bearing-gold': (target_bearing, ONE_ROW, 'whitering', 'amber'),
        'bearing-open': (target_bearing, ONE_ROW, 'whitering', 'black', 1),
        'bearing-armored-2': (target_lid, 0.4),
        'bearing-armored-1': (target_bearing, ONE_ROW, 'blackring', 'white'),
        'bearing-armored-0': (target_bearing, ONE_ROW, 'blackring', 'white', 1),
        'bearing-lid': (target_shield,),
        'magnet-chime': (target_magnets, 1, 0.33, W3),
        'magnet-gold': (target_magnets, 1, 0.33, ['amber', 'white']),
        'magnet-armored-2': (target_magnets, 2, 0.212, W3K),
        'magnet-armored-1': (target_magnets, 1, 0.212, W3),
        'magnet-open': (target_dish,),
    }
    large = {'bearing-door': (target_lid, 0.17), 'magnet-door': (target_magnets, 3, 0.152, ['black'] * 4, True)}
    for hp in range(4):
        large['bearing-door-%d' % hp] = (target_bearing, DOOR_ROWS, 'blackring', 'white', 3 - hp)
        if hp:
            large['magnet-door-%d' % hp] = (target_magnets, hp, 0.152, DOOR)
    balls = {'ball-' + c: (target_ball, c) for c in ('white', 'black', 'titan', 'amber')}
    for group, res in ((small, 384), (large, 512), (balls, 128)):
        for name, (build, *args) in group.items():
            yield 'target_' + name, lambda b=build, a=args, r=res: (b(*a), dict(half_w=SPAN, half_h=SPAN, res_x=r, light=0.5))[1]


# ---------------------------------------------------------------- the list
GLIDES = ['dry', 'film', 'thin', 'thick', 'grease']


def jobs():
    for e in INFO.values():
        U = e['box'][2] / 2
        for kind in ('metal', 'satin'):
            yield 'base_%s_%s' % (e['id'], kind), lambda e=e, U=U, kind=kind: (base(e, kind == 'satin'), dict(half_w=e['w'] / 2 / U, half_h=e['h'] / 2 / U, res_x=e['w'], res_y=e['h']))[1]
    yield 'magnet', lambda: (magnet(), dict(half_w=1.25, half_h=1.25, res_x=256, light=0.22))[1]
    for g in GLIDES:
        for n in (3, 4, 5):
            def straight(g=g, n=n):
                half = (n - 1) / 2 * 0.34
                spots = [(0, (i - (n - 1) / 2) * 0.34) for i in range(n)]
                track(spots, 0.125, lambda x, y: np.hypot(x, np.maximum(np.abs(y) - half, 0)), (-0.36, 0.36, -half - 0.36, half + 0.36), g, 0.0022)
                return dict(half_w=0.2, half_h=half + 0.2, res_x=160)
            yield 'track_%d_%s' % (n, g), straight
        for n in (6, 8, 12):
            def ring(g=g, n=n):
                spots = [(np.cos(i * 2 * np.pi / n + np.pi / 2) * 0.78, np.sin(i * 2 * np.pi / n + np.pi / 2) * 0.78) for i in range(n)]
                track(spots, 0.075, lambda x, y: np.abs(np.hypot(x, y) - 0.78), (-1, 1, -1, 1), g, 0.0026)
                return dict(half_w=0.92, half_h=0.92, res_x=620)
            yield 'ring_%d_%s' % (n, g), ring
        for n in (3, 4, 5):
            def arc(g=g, n=n):
                # The card's groove, drawn lying down: its middle is at the origin, its pivot below.
                e = INFO['poker']
                R = 0.66 * 0.9 * e['h'] / (e['box'][2] / 2)
                spots = [(np.sin(a) * R, np.cos(a) * R - R) for a in np.linspace(-0.17, 0.17, n)]

                def seat_(x, y):
                    a = np.clip(np.arctan2(x, y + R), -0.2, 0.2)
                    return np.hypot(x - np.sin(a) * R, y + R - np.cos(a) * R)
                track(spots, 0.075, seat_, (-0.68, 0.68, -0.26, 0.2), g, 0.002)
                return dict(half_w=0.62, half_h=0.2, res_x=420, cy=-0.03)
            yield 'arc_%d_%s' % (n, g), arc
    for size in SIZES:
        for kind in ('steel', 'hybrid', 'ceramic'):
            looks = [('dry', 1), ('film', 1), ('thin', 1), ('thin', 2), ('thin', 3), ('thick', 1), ('thick', 2), ('thick', 3), ('grease', 1)]
            for lube, drops in looks:
                yield 'bearing_%s_%s_%s%d' % (size, kind, lube, drops), lambda a=(size, kind, lube, drops, False): (bearing(*a), dict(half_w=1.02, half_h=1.02, res_x=512, light=0.5))[1]
        for kind in ('steel', 'ceramic'):
            yield 'bearing_%s_%s_shield' % (size, kind), lambda a=(size, kind, 'dry', 1, True): (bearing(*a), dict(half_w=1.02, half_h=1.02, res_x=512, light=0.5))[1]
    for style in ('ss', 'ti', 'br', 'cu', 'zr', 'agate', 'tiger', 'meteor'):
        yield 'button_' + style, lambda s=style: (button(s), dict(half_w=1.02, half_h=1.02, res_x=420, light=0.5))[1]
    yield 'seat', lambda: (seat(), dict(half_w=1.02, half_h=1.02, res_x=420, light=0.5))[1]
    yield from target_jobs()
    yield 'lip', lambda: (lip(), dict(half_w=1.16, half_h=1.16, res_x=420))[1]


os.makedirs(os.path.join(WORK, 'out'), exist_ok=True)
for name, build in jobs():
    if ONLY and not any(name.startswith(o) for o in ONLY):
        continue
    reset()
    mats()
    shoot(name, **build())
