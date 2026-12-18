"""Polygon brushes for the Wilds. All paths are in Blender coordinates."""

from collections import OrderedDict
from contextlib import contextmanager
from functools import lru_cache
from math import cos, pi, sin, tau
from random import Random

import bpy
from mathutils import Matrix as M
from mathutils import Vector as V

rng = Random()
rand = rng.uniform
choice = rng.choice
gold = "eeb158"
pearl = "fff4cc"
ink = "1d2446"
groups = OrderedDict()
pose = M.Identity(4)
active = None


def initialize(seed):
    global active, pose
    groups.clear()
    pose = M.Identity(4)
    rng.seed(seed)
    active = select("Ground")


def select(name, pivot=(0, 0, 0), glow=None):
    if name not in groups:
        groups[name] = dict(verts=[], faces=[], cols=[], pivot=V(pivot), glow=glow)
    return groups[name]


@contextmanager
def layer(name, pivot=(0, 0, 0), glow=None):
    global active
    old = active
    active = select(name, pose @ V(pivot), glow)
    yield
    active = old


@contextmanager
def place(center, angle=0.0, scale=1.0, pitch=0.0, roll=0.0):
    global pose
    old = pose
    pose = (
        pose
        @ M.Translation(center)
        @ M.Rotation(angle, 4, "Z")
        @ M.Rotation(pitch, 4, "X")
        @ M.Rotation(roll, 4, "Y")
        @ M.Scale(scale, 4)
    )
    yield
    pose = old


@lru_cache(None)
def linear(s):
    return tuple(((int(s[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4))


def rgb(c):
    return linear(c) if isinstance(c, str) else c


def tint(c, k):
    return tuple(a * k for a in rgb(c))


def mix(c, d, t):
    return tuple(a + (b - a) * t for a, b in zip(rgb(c), rgb(d)))


def point(p, c):
    v = active["verts"]
    v.append(tuple(pose @ V(p) - active["pivot"]))
    active["cols"].append((*rgb(c), 1.0))
    return len(v) - 1


def face(indices):
    active["faces"].append(tuple(indices))


def poly(pts, c):
    face([point(p, c) for p in pts])


def strip(a, b, wrap=True, flip=False):
    for i in range(len(a) if wrap else len(a) - 1):
        j = (i + 1) % len(a)
        f = (a[i], a[j], b[j], b[i])
        face(f[::-1] if flip else f)


def circ(origin, r, a, z=0):
    x, y, h = origin
    return (x + r * cos(a), y + r * sin(a), h + z)


def wheel(origin, r, a, y=0):
    x, t, h = origin
    return (x + r * cos(a), t + y, h + r * sin(a))


def lathe(center, rows, n=12, a=0, cap=True, aspect=1, twist=0):
    """Profile rows give height, radius, color. Optional fourth item offsets the axis."""
    x, y, z = center
    prev = None
    for k, row in enumerate(rows):
        h, r, c = row[:3]
        dx, dy = row[3] if len(row) > 3 else (0, 0)
        ring = []
        for i in range(n):
            b = a + i * tau / n + k * twist
            ring.append(point((x + dx + r * cos(b), y + dy + r * sin(b) * aspect, z + h), c))
        if prev:
            strip(prev, ring)
        elif cap:
            face(ring[::-1])
        prev = ring
    if cap:
        face(prev)


def cyl(center, r, h, c, n=12, r2=None, a=0, aspect=1, top=None):
    lathe(center, [(0, r, c), (h, r if r2 is None else r2, top or c)], n, a, aspect=aspect)


def box(center, sz, c, a=0):
    x, y, z = center
    w, d, h = sz
    lathe(
        (x, y, z - h * 0.5),
        [(0, w * 0.70710678, c), (h, w * 0.70710678, c)],
        4,
        pi / 4,
        aspect=d / w,
    ) if not a else oriented_box(center, sz, c, a)


def oriented_box(center, sz, c, a):
    with place(center, a):
        box((0, 0, 0), sz, c)


def beam(p, q, r, c, sides=6, tip=None, top=None):
    p, q = V(p), V(q)
    axis = (q - p).normalized()
    u = axis.cross(V((0, 0, 1)) if abs(axis.z) < 0.97 else V((1, 0, 0))).normalized()
    v = axis.cross(u)
    a = []
    b = []
    for i in range(sides):
        d = u * cos(i * tau / sides) + v * sin(i * tau / sides)
        a.append(point(p + r * d, c))
        b.append(point(q + (tip if tip is not None else r) * d, top or c))
    face(a[::-1])
    strip(a, b)
    face(b)


def line(path, r, c, n=5):
    """Parallel transport the section to avoid twisting when a path turns."""
    pts = list(map(V, path))
    a = None
    u = None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(0, i - 1)]).normalized()
        if u is None or abs(d.dot(u)) > 0.98:
            u = d.cross(V((0, 0, 1)) if abs(d.z) < 0.98 else V((1, 0, 0))).normalized()
        else:
            u = (u - d * u.dot(d)).normalized()
        v = d.cross(u)
        b = [point(p + r * (u * cos(t * tau / n) + v * sin(t * tau / n)), c) for t in range(n)]
        if a:
            strip(a, b)
        else:
            face(b[::-1])
        a = b
    face(b)


def arc(center, r, t, c, start=0, end=tau, n=32, vertical=False, sides=5):
    f = wheel if vertical else circ
    line([f(center, r, start + i * (end - start) / n) for i in range(n + 1)], t, c, sides)


def band(center, r, w, c, start=0, end=tau, n=24, vertical=False):
    f = wheel if vertical else circ
    inner = []
    outer = []
    for i in range(n + 1):
        a = start + i * (end - start) / n
        inner.append(point(f(center, r - w * 0.5, a), c))
        outer.append(point(f(center, r + w * 0.5, a), c))
    strip(outer, inner, False)


def rock(center, sz, c, n=7, detail=1, jitter=0.13, low=None):
    x, y, z = center
    w, d, h = sz
    low = low or tint(c, 0.55)
    a = rand(0, tau)
    b = None
    samples = (
        [(-0.96, 0.2), (-0.28, 0.98), (0.58, 0.8), (0.97, 0.32)]
        if detail == 1
        else [(-0.81, 0.48), (0.06, 1), (0.9, 0.51)]
    )
    for k, (zh, r) in enumerate(samples):
        new = []
        for i in range(n):
            az = a + i * tau / n + 0.24 * k
            rr = r * (1 + rand(-jitter, jitter))
            new.append(
                point(
                    (
                        x + w * rr * cos(az),
                        y + d * rr * sin(az),
                        z + h * (zh + rand(-jitter * 0.65, jitter * 0.65)),
                    ),
                    tint(mix(low, c, (zh + 1) * 0.5), rand(0.92, 1.055)),
                )
            )
        if b:
            strip(b, new)
        else:
            face(new[::-1])
        b = new
    face(b)


def spire(base, r, h, c, top, n=6, lean=(0, 0)):
    dx, dy = lean
    lathe(
        base,
        [(0, r, c), (0.74 * h, r * 0.91, top, (0.7 * dx, 0.7 * dy)), (h, r * 0.03, top, lean)],
        n,
        rand(0, tau),
    )


def carpet(center, r, c, n=48):
    base = [point(circ(center, r, i * tau / n), c) for i in range(n)]
    face(base)


def terrain(elevation, color, steps=54, span=52):
    """A sparse distant band extends the ground beyond the view frustum."""
    coords = (
        [-157, -95, -67] + [-span + i * 2 * span / steps for i in range(steps + 1)] + [67, 95, 157]
    )
    last = None
    for j, Y in enumerate(coords):
        row = []
        for i, X in enumerate(coords):
            x = X + rand(-0.52, 0.52)
            y = Y + rand(-0.52, 0.52)
            z = elevation(x, y)
            row.append(point((x, y, z), tint(color(x, y, z), rand(0.91, 1.045))))
        if last:
            strip(last, row, False)
        last = row


def star(center, r, inner, c, n=4, a=0, vertical=False):
    f = wheel if vertical else circ
    p = point(center, c)
    ring = [point(f(center, r if i % 2 == 0 else inner, a + i * pi / n), c) for i in range(2 * n)]
    for j, i in enumerate(ring):
        face((p, i, ring[(j + 1) % len(ring)]))


def glint(center, r, c):
    x, y, z = center
    for dx, dy in [(1, 0), (0, 1)]:
        tip = point((x, y, z + r), c)
        b = [point((x + t * dx * r * 0.66, y + t * dy * r * 0.66, z), c) for t in (-1, 1)]
        root = point((x, y, z - r), c)
        face([tip, *b])
        face([root, *b[::-1]])


def feather(p, q, w, c, vein=None, bow=0.12):
    """Folded lanceolate leaf or pennant."""
    d = V(q) - V(p)
    perp = V((-d.y, d.x, 0)).normalized() * w
    root = point(p, tint(c, 0.65))
    m = V(p) + d * 0.48 + V((0, 0, bow))
    a, b, h = [point(m + offset, c) for offset in (perp, -perp, V((0, 0, w * 0.45)))]
    end = point(q, vein or c)
    face([root, b, h])
    face([root, h, a])
    face([h, b, end])
    face([h, end, a])


def ridges(palette, n=34, d=55, h=12):
    for i in range(n):
        a = i * tau / n
        x, y, _ = circ((0, 0, 0), d + rand(-5, 5), a)
        size = rand(0.54, 1.9)
        k = size * h * (0.2 + 0.8 * max(0, sin(a)))
        r = rand(3, 8) * size
        lathe(
            (x, y, -5),
            [
                (0, r * 1.8, palette[0]),
                (k * 0.58 + 3, r * 0.84, palette[1]),
                (k + 4, r * 0.05, palette[2], (r * 0.31, 0)),
            ],
            7,
            a,
            twist=0.16,
        )


def finish():
    for name, g in groups.items():
        if not g["verts"]:
            continue
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(g["verts"], [], g["faces"])
        mesh.update()
        if mesh.validate(verbose=False):
            raise RuntimeError(f"Invalid polygon in {name}")
        attr = mesh.color_attributes.new(name="Wash", type="BYTE_COLOR", domain="POINT")
        for q, c in zip(attr.data, g["cols"]):
            q.color = c
        ob = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = g["pivot"]
        key = "Luminescence " + (g["glow"] or "none")
        mat = bpy.data.materials.get(key)
        if mat is None:
            mat = bpy.data.materials.new(key)
            mat.use_nodes = True
            bs = mat.node_tree.nodes.get("Principled BSDF")
            bs.inputs["Roughness"].default_value = 0.98
            bs.inputs["Specular IOR Level"].default_value = 0.06
            vertex = mat.node_tree.nodes.new("ShaderNodeVertexColor")
            vertex.layer_name = "Wash"
            vertex.location = (-300, 300)
            mat.node_tree.links.new(vertex.outputs["Color"], bs.inputs["Base Color"])
            if g["glow"]:
                bs.inputs["Emission Color"].default_value = (*linear(g["glow"]), 1)
                bs.inputs["Emission Strength"].default_value = 0.7
        mesh.materials.append(mat)
    groups.clear()
    bpy.context.view_layer.update()
