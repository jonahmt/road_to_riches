"""Blender mesh authoring. Use -b -t 2 -P artifacts/atlas/meridian/build.py -- <slugs> render."""

import random
import sys
from functools import lru_cache
from math import cos, hypot, pi, sin, tau
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
OUTPUT = ROOT / "web/public/atlas/realms"
OUTPUT.mkdir(parents=True, exist_ok=True)
rng = random.Random()
rand, pick = rng.uniform, rng.choice
V = Vector
Z = V((0, 0, 1))
X = V((1, 0, 0))
Y = V((0, 1, 0))
verts, faces, pigments = [], [], []


@lru_cache(None)
def rgb(s):
    return tuple(((int(s[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4))


def paint(name, glow=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    wash = nodes.new("ShaderNodeVertexColor")
    wash.layer_name = "Ink"
    wash.location = (-530, 60)
    bs = nodes.get("Principled BSDF")
    mat.node_tree.links.new(wash.outputs[0], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 0.94
    bs.inputs["Specular IOR Level"].default_value = 0.09
    if glow:
        mat.node_tree.links.new(wash.outputs[0], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = glow
    return mat


def face(coords, c, k=1):
    # Local ink modulation. Vary the wash across broad faces and band the joints.
    start = len(verts)
    faces.append(tuple(range(start, start + len(coords))))
    base = rgb(c)
    m = k * rand(0.961, 1.035)
    for p in coords:
        verts.append(p)
        a = m * rand(0.963, 1.033) * (1 + 0.034 * sin(0.62 * p[0] + 0.18 * p[1] + p[2]))
        pigments.extend([min(v * a, 1) for v in base] + [1])


def bake(name, pivot=(0, 0, 0), bright=False):
    mesh = bpy.data.meshes.new(name)
    origin = V(pivot)
    mesh.from_pydata([V(p) - origin for p in verts], [], faces)
    mesh.update()
    assert not mesh.validate(), name
    c = mesh.color_attributes.new(name="Ink", type="BYTE_COLOR", domain="CORNER")
    c.data.foreach_set("color", pigments)
    mesh.materials.append(glaze if bright else matte)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = origin
    scene.collection.objects.link(obj)
    verts.clear()
    faces.clear()
    pigments.clear()
    return obj


def at(x, y, z, r, a):
    return V((x + r * cos(a), y + r * sin(a), z))


def ring(x, y, z, r, n=32, a=0):
    return [at(x, y, z, r, a + i * tau / n) for i in range(n)]


def seam(p, q, c, k=1):
    for i in range(len(p)):
        face([p[i - 1], p[i], q[i], q[i - 1]], c, k)


def lathe(x, y, rows, n=16, off=0, cap=True):
    last = None
    prev = None
    for z, r, c in rows:
        new = ring(x, y, z, r, n, off)
        if last:
            seam(last, new, prev)
        last, prev = new, c
    if cap:
        face(last, prev)


def disk(x, y, z, r, c, n=24):
    face(ring(x, y, z, r, n), c)


def annulus(x, y, z, r, w, c, n=48):
    seam(ring(x, y, z, r, n), ring(x, y, z, r - w, n), c)


def corners(x, y, z, w, d, a=0):
    u, v = V((cos(a), sin(a), 0)) * w * 0.5, V((-sin(a), cos(a), 0)) * d * 0.5
    o = V((x, y, z))
    return [o - u - v, o + u - v, o + u + v, o - u + v]


def slab(x, y, z, w, d, h, c, a=0, top=None):
    p = corners(x, y, z, w, d, a)
    q = [v + Z * h for v in p]
    seam(p, q, c)
    face(q, top or c)
    face(p[::-1], c, 0.72)


def beam(p, q, r, c, n=6, R=None):
    p, q = V(p), V(q)
    axis = (q - p).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    circle = [u * cos(i * tau / n) + v * sin(i * tau / n) for i in range(n)]
    lo = [p + t * r for t in circle]
    hi = [q + t * (r if R is None else R) for t in circle]
    seam(lo, hi, c)
    face(hi, c)
    face(lo[::-1], c, 0.8)


def oval(p, r, c, n=10, s=6):
    x, y, z = p
    a, b, h = r if isinstance(r, tuple) else (r, r, r)
    prev = None
    for j in range(s + 1):
        angle = -pi / 2 + pi * j / s
        m = max(0.012, cos(angle))
        row = [
            (x + a * m * cos(i * tau / n), y + b * m * sin(i * tau / n), z + h * sin(angle))
            for i in range(n)
        ]
        if j:
            seam(prev, row, c, 0.79 + 0.22 * j / s)
        prev = row
    face(row, c)


def streak(x, y, z, w, h, c, a=0):
    face(corners(x, y, z, w, h, a), c)


def star(x, y, z, r, n, color, a=0, ratio=0.48):
    p = ring(x, y, z, r, n, a)
    q = ring(x, y, z, ratio * r, n, a + pi / n)
    for i, t in enumerate(p):
        face([(x, y, z), q[i - 1], t, q[i]], color)


def softdisk(x, y, z, r, c, n=24):
    # Two feathered painted bands at the base of a landmark.
    disk(x, y, z, r, c, n)
    for i in range(6):
        a = rand(0, tau)
        streak(
            x + r * 0.98 * cos(a),
            y + r * 0.98 * sin(a),
            z + 0.006,
            r * rand(0.19, 0.36),
            0.055,
            c,
            a + pi / 2,
        )


def tube(p, u, v, r, w, c, n=60, s=6):
    p, u, v = V(p), V(u), V(v)
    axis = u.cross(v)
    prev = None
    for i in range(n + 1):
        a = i * tau / n
        d = cos(a) * u + sin(a) * v
        row = [p + (r + w * cos(k * tau / s)) * d + w * sin(k * tau / s) * axis for k in range(s)]
        if i:
            seam(prev, row, c)
        prev = row


def arch(x, y, z, w, h, c, edge, inner):
    # A shallow recessed pointed arch facing south. Nested silhouettes form
    # the architrave, its accent thread and the deep floor of the alcove.
    for depth, f, tone in [(0.0, 1, c), (-0.028, 0.88, edge), (-0.056, 0.81, inner)]:

        def profile(i):
            t = i / 10
            return (
                x + 0.5 * w * f * cos(pi * t),
                y + depth,
                z + h * f * (0.54 + 0.28 * sin(pi * t) + 0.18 * (1 - abs(1 - 2 * t)) ** 3),
            )

        profile_points = [(x - 0.5 * w * f, y + depth, z), (x + 0.5 * w * f, y + depth, z)]
        face(profile_points + [profile(i) for i in range(11)], tone)


def scenery(sky, alt, aim, radius, lens, sunpower=2.4):
    scene.world = bpy.data.worlds.new("Sky wash")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (*sky, 1)
    bpy.ops.object.light_add(type="SUN", location=(-18, -12, 29))
    sun = bpy.context.object
    sun.data.energy = sunpower
    sun.data.angle = 0.16
    sun.data.color = (1, 0.83, 0.69)
    sun.rotation_euler = (-sun.location).to_track_quat("-Z", "Y").to_euler()
    a = alt * pi / 180
    bpy.ops.object.camera_add(location=V(aim) + V((0, -radius * cos(a), radius * sin(a))))
    cam = scene.camera = bpy.context.object
    cam.data.lens = lens
    cam.data.clip_end = 420
    cam.rotation_euler = (V(aim) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.use_stamp_filename = False
    scene.render.use_stamp_date = False
    scene.render.engine = "CYCLES"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.cycles.samples = 5
    scene.cycles.max_bounces = 2
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = -0.35
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "FILE_BROWSER" and space.params is not None:
                    space.params.directory = b"/" * len(space.params.directory)
                    space.params.directory = b"//"
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.shading.color_type = "VERTEX"
                space.clip_end = 450
                space.overlay.show_overlays = False
                space.region_3d.view_perspective = "CAMERA"


# Sun Dunes — a caravanserai at a spring. Nested turquoise and brass ribs,
# striped canvas, rolled carpets, sandstone, date palms and a shallow canal.
ink = "372940"
gold = "e89a3a"
lemon = "ffe6a3"
sea = "12818c"
peacock = "1b5269"
white = "ffe1b3"
sand = "dc9b68"
shadow = "8e5051"
rose = "c1474b"


def finial(x, y, z, r):
    lathe(
        x,
        y,
        [
            (z, r * 0.12, ink),
            (z + r * 0.12, r * 0.13, gold),
            (z + r * 0.16, r * 0.07, gold),
            (z + r * 0.75, r * 0.024, lemon),
        ],
        8,
    )
    oval((x, y, z + r * 0.31), r * 0.135, lemon, 8, 4)
    oval((x, y, z + r * 0.62), r * 0.08, gold, 8, 4)


def dome(x, y, z, r, main=sea, n=20):
    lathe(
        x,
        y,
        [
            (z - 0.25 * r, r * 0.91, peacock),
            (z - 0.17 * r, r * 0.91, gold),
            (z - 0.138 * r, r * 0.96, white),
            (z - 0.08 * r, r * 0.98, ink),
            (z, r, gold),
            (z + 0.062 * r, 1.025 * r, main),
            (z + 0.28 * r, r * 0.996, main),
            (z + 0.47 * r, 0.925 * r, main),
            (z + 0.64 * r, 0.805 * r, main),
            (z + 0.82 * r, 0.585 * r, main),
            (z + 0.98 * r, 0.26 * r, main),
            (z + 1.13 * r, 0.086 * r, gold),
        ],
        n,
    )
    for j in range(0, n, 2):
        a = tau * j / n
        q = None
        for k, (h, d) in enumerate(
            [
                (0.06, 1.024),
                (0.28, 0.996),
                (0.47, 0.925),
                (0.64, 0.805),
                (0.82, 0.585),
                (0.98, 0.26),
                (1.13, 0.086),
            ]
        ):
            p = at(x, y, z + r * h, r * d, a)
            if k:
                beam(q, p, 0.016 * r, gold, 4)
            q = p
        face(
            [
                at(x, y, z + r * h, d * r, a + t * tau / n)
                for d, h, t in [
                    (1.032, 0.08, 1),
                    (0.969, 0.42, 1.51),
                    (0.81, 0.647, 1),
                    (0.969, 0.42, 0.49),
                ]
            ],
            lemon,
        )
    finial(x, y, z + r * 1.1, r)


def turret(x, y, h, r):
    rows = [
        (-0.4, 1.15, shadow),
        (0.05, 1.15, white),
        (0.13, 1, sand),
        (0.55, 0.86, shadow),
        (0.58, 1, white),
        (0.64, 1, peacock),
        (0.675, 0.86, gold),
        (0.695, 0.86, sand),
        (0.775, 0.83, shadow),
        (0.8, 1.28, white),
        (0.84, 1.31, gold),
        (0.854, 1.32, peacock),
        (0.865, 0.88, ink),
        (0.977, 0.87, white),
        (0.995, 1.1, gold),
        (1.01, 1.06, sea),
    ]
    lathe(x, y, [(h * z, r * rr, c) for z, rr, c in rows], 12, pi / 12)
    for i in range(12):
        a = tau * i / 12
        p = at(x, y, h * 0.86, r * 0.86, a)
        beam(p, p + Z * h * 0.126, r * 0.088, lemon, 6)
        if i % 2 == 0:
            q = at(x, y, h * 0.26, r * 0.98, a)
            beam(q, q + Z * h * 0.17, 0.105 * r, ink, 5, 0.071 * r)
    dome(x, y, h * 1.05, r * 0.894, sea, 12)


def roof(x, y, z, w, d, c=white):
    slab(x, y, z - 0.29, w + 0.26, d + 0.26, 0.13, shadow)
    slab(x, y, z - 0.16, w + 0.51, d + 0.5, 0.16, c)
    slab(x, y, z, w - 0.3, d - 0.3, 0.03, sand)
    for side in (-1, 1):
        for i in range(int(w / 1.2)):
            dx = w * (i + 0.5) / int(w / 1.2) - w * 0.5
            slab(x + dx, y + side * d * 0.49, z, 0.52, 0.42, 0.41, c)
            slab(x + dx, y + side * d * 0.49, z + 0.41, 0.4, 0.39, 0.12, lemon)


def palace():
    for s in [-1, 1]:
        for j in range(4):
            x = s * (7.25 + 4.41 * j)
            y = 24 + 0.47 * j
            h = 6.7 + (j % 2) * 0.73
            slab(x, y, -0.4, 4.41, 5, h + 0.4, pick([sand, "d49264", "e6a66e"]))
            arch(x, y - 2.51, 0.05, 3.28, 5.5, white, peacock, ink)
            slab(x, y - 2.6, 0.18, 1.84, 0.08, 2.62, shadow)
            slab(x, y - 2.67, 0.2, 0.1, 0.09, 2.62, lemon)
            roof(x, y, h, 4.41, 5)
            if j % 2 == 0:
                dome(x, y, h + 0.28, 1.73, sea if j == 0 else rose, 16)
            slab(x, y - 2.61, 5.9, 4.35, 0.1, 0.28, sea)
            for q in range(6):
                slab(x - 1.8 + q * 0.72, y - 2.68, 5.91, 0.3, 0.05, 0.24, lemon)
        turret(s * 5.83, 21.28, 14.6, 1.19)
        turret(s * 21.25, 23, 19, 1.62)
        turret(s * 13.7, 30, 15.2, 1.43)
        for j in range(7):
            x = s * (25.5 + j * 0.8)
            y = 17 - 4.41 * j
            slab(x, y, -0.3, 5, 4.42, 5.4, sand)
            roof(x, y, 5.1, 5, 4.45)
            if j in [0, 4]:
                dome(x, y, 5.45, 1.85)
            for m in (-1, 1):
                arch(x + m, y - 2.23, 0.8, 1.25, 3.35, white, sea, ink)
    # Gatehouse. The arch rises in four courses of glazed tile.
    slab(0, 28, 0, 16, 10, 10.85, sand)
    roof(0, 28, 10.85, 16, 10)
    dome(0, 27, 11.7, 5.64, sea, 32)
    slab(0, 22, -0.35, 10.2, 6, 12.39, "af6050")
    roof(0, 22, 12.04, 10.2, 6)
    for w, h, c, k in [
        (9.87, 11.58, white, 0),
        (9.04, 11.27, peacock, 1),
        (8.72, 10.95, gold, 2),
        (8.13, 10.46, sea, 3),
    ]:
        arch(0, 18.96 - 0.1 * k, 0, w, h, c, lemon, ink)
    slab(0, 18.49, 0.09, 4.9, 0.13, 4.32, "7a3a40")
    arch(0, 18.32, 0.1, 4.82, 6.34, gold, ink, "602f3c")
    for i in range(12):
        slab((i - 5.5) * 0.321, 18.19, 0.1, 0.302, 0.09, 3.28, "873f38")
    for s in (-1, 1):
        for i in range(3):
            slab(s, 18.12, 0.38 + 1.37 * i, 1.92, 0.14, 0.153, gold)
        oval((s * 0.31, 18.02, 1.81), 0.146, lemon, 8, 4)
        for i in range(15):
            z = 0.69 + i * 0.744
            slab(s * 4.71, 18.77, z, 0.36, 0.08, 0.4, peacock)
        for j in range(4):
            slab(s * 3.39, 18 - j * 0.47, 0, 2.45, 0.48, 0.57 - 0.12 * j, white)
    bake("Crown of the saffron coast")


def palm(x, y, h):
    softdisk(x, y, 0.115 + 0.13 * (h % 1), h * 0.148, "986349")
    for i in range(8):
        a = i * 2.4
        p = at(x, y, 0.26, h * 0.086, a)
        oval(p, (0.43, 0.32, rand(0.25, 0.43)), pick(["495a36", "718a48", "43694a"]), 6, 3)
        if i % 2:
            oval(p + Z * 0.29, 0.142, pick([gold, "f66654", lemon]), 5, 2)
    lean = rand(0, tau)
    p = V((x, y, 0))
    for j in range(7):
        q = at(x, y, h * (j + 1) / 7, h * 0.096 * ((j + 1) / 7) ** 1.8, lean)
        beam(
            p,
            q,
            h * 0.049 * (1 - 0.055 * j),
            "764134" if j < 3 else "98603b",
            7,
            h * 0.033 * (1 - 0.045 * j),
        )
        p = q
    for i in range(12):
        a = i * 2.4 + lean
        u = V((cos(a), sin(a), 0))
        v = Z.cross(u)
        length = h * rand(0.34, 0.57)
        tone = pick(["26735d", "3e8860", "749e4d", "246056", "6b913e"])
        C = L = R = None
        for j in range(6):
            t = j / 5
            center = p + length * (t * u + (0.69 * t - 0.97 * t * t + i * 0.046 * t) * Z)
            w = length * (0.03 + 0.142 * sin(pi * t) ** 0.68)
            left, right = center - w * v - w * 0.49 * Z, center + w * v - w * 0.49 * Z
            if j:
                face([L, left, center, C], tone, 0.74)
                face([C, center, right, R], tone, 1.25)
            L, C, R = left, center, right
    for i in range(3):
        oval(
            p - Z * (h * 0.08) + V((rand(-0.21, 0.21), -0.1, rand(0, 0.22))),
            h * 0.058,
            "a74728",
            6,
            3,
        )


def stall(x, y, a, w, cloth):
    def pt(i, j, z):
        return V((x + i * cos(a) - j * sin(a), y + i * sin(a) + j * cos(a), z))

    for i in (-w / 2, w / 2):
        for j in (-1.14, 1.14):
            beam(pt(i, j, 0), pt(i, j, 2.98 + 0.2 * j), 0.072, shadow)
        beam(pt(i, 0, 2.68), pt(i, 0, 3.6), 0.066, ink)
    slab(x, y, 0.07, w, 1.93, 0.71, "873f31", a, sand)
    for i in range(8):
        left, right = w * (i / 8 - 0.5), w * ((i + 1) / 8 - 0.5)
        c = cloth if i % 2 == 0 else white
        steps = [
            (-1.21, 2.29),
            (-1.21, 2.68),
            (-0.7, 2.83),
            (0, 3.5),
            (0.84, 3),
            (1.25, 3.17),
            (1.25, 2.81),
        ]
        for j, (u, z) in enumerate(steps[1:]):
            m, k = steps[j]
            face([pt(left, m, k), pt(right, m, k), pt(right, u, z), pt(left, u, z)], c)
        face([pt(left, -1.21, 2.3), pt((left + right) / 2, -1.21, 2.08), pt(right, -1.21, 2.3)], c)
    for i in [-1, 0, 1]:
        m = pt(i * w * 0.324, -1.05, 0)
        tone = pick([gold, rose, "92ab48", "612c43"])
        slab(m.x, m.y, 0.27, w * 0.3, 1.08, 0.53, shadow, a)
        for k in range(6):
            q = pt(i * w * 0.324 + (k % 3 - 1) * 0.27, -1.38 + (k // 3) * 0.32, 0.89)
            oval(q, 0.19, tone, 6, 3)
    m = pt(0, -2.28, 0)
    for j, c in enumerate([ink, gold, cloth, lemon, cloth]):
        streak(m.x, m.y, 0.097 + j * 0.008, w * 0.76 - 0.21 * j, 1.48 - 0.17 * j, c, a)


def oasis():
    rng.seed(20012)

    # Windswept ridges and distant mesas, with flat bazaar floor kept independent.
    def point(i, j):
        x, y = i * 4.7 + rand(-0.65, 0.65), j * 4.7 + rand(-0.65, 0.65)
        d = max(0, min(1, (hypot(x, y) - 29) / 28))
        z = -0.73 + d * (
            3.8
            + 2.6 * sin(x * 0.29 + y * 0.085)
            + 2.3 * cos(y * 0.27)
            + 1.64 * cos(x * 0.15 + y * 0.32)
        )
        return (x, y, z)

    grid = {(i, j): point(i, j) for i in range(-24, 25) for j in range(-24, 25)}
    for i in range(-24, 24):
        for j in range(-24, 24):
            p = [grid[i + dx, j + dy] for dx, dy in [(0, 0), (1, 0), (1, 1), (0, 1)]]
            face(p[:3], "e1a06b")
            face([p[0], p[2], p[3]], "e8ac70")
    for i in range(54):
        a = rand(-0.6, pi + 0.6)
        x, y = cos(a) * rand(44, 81), sin(a) * rand(44, 81)
        h, r = rand(7, 29), rand(4, 10)
        lathe(
            x,
            y,
            [
                (-1, r * 1.5, "9d534a"),
                (h * 0.58, r, "bb684d"),
                (h * 0.68, r * 0.88, "cb744f"),
                (h * 0.83, r * 0.76, "b15c47"),
                (h, r * 0.69, "e4925a"),
            ],
            8,
            a,
        )
    bake("Windfold mesas")
    disk(0, 0, 0.01, 33, "d79f72", 64)
    for i in range(2100):
        x, y = rand(-28, 28), rand(-29, 23)
        if hypot(x, y) > 31:
            continue
        streak(
            x,
            y,
            0.019,
            rand(0.08, 0.68),
            rand(0.025, 0.087),
            pick(["f2c792", "d89660", "bf825c"]),
            rand(-0.4, 0.4),
        )
    # Geometric pavement and four tiled promenades, bisected by the water.
    for i in range(32):
        for j in range(5):
            a = i * tau / 32
            r = 10.7 + j * 1.92
            p = [
                at(0, 0, 0.036, r + rr, a + aa * tau / 32)
                for rr, aa in [(0, 0), (1.88, 0), (1.88, 0.99), (0, 0.99)]
            ]
            face(p, pick(["dbac7b", "ebb484", "edbe86", "db9c69"]))
    for r, c, w in [
        (20.42, shadow, 0.32),
        (20.2, lemon, 0.17),
        (17.22, "a25a48", 0.52),
        (17.12, white, 0.085),
        (13.37, shadow, 0.31),
        (13.19, lemon, 0.115),
    ]:
        annulus(0, 0, 0.061, r, w, c, 80)
    for i in range(48):
        a = i * tau / 48
        p = at(0, 0, 0.074, 15, a)
        star(*p, 1, 6, shadow, a)
        star(p.x, p.y, 0.082, 0.78, 6, lemon, a)
    bake("Mosaic of the merchants")
    lathe(
        0,
        0,
        [(0.07, 11.8, shadow), (0.27, 11.77, white), (0.37, 11.6, peacock), (0.46, 11.52, lemon)],
        64,
    )
    for r, z, c in [
        (11.11, 0.47, sea),
        (10.69, 0.485, "71c8bb"),
        (10.3, 0.51, "34b4ae"),
        (9.47, 0.53, "26a3ab"),
        (8.55, 0.545, "1a92a1"),
        (6.97, 0.55, sea),
    ]:
        disk(0, 0, z, r, c, 64)
    for a in (0, pi):
        for j in range(2):
            x = (17.71 + j * 5.38) * cos(a)
            slab(x, 0, 0.035, 5.38, 4, 0.37, shadow, 0, white)
            slab(x, 0, 0.41, 5.38, 3.25, 0.032, sea, 0, "42b9b7")
        for j in range(9):
            slab(
                17.8 * cos(a),
                (j - 4) * 0.5,
                0.46,
                3.81,
                0.484,
                0.27 - 0.011 * (j - 4) ** 2,
                "7e5041",
                0,
                "b37853",
            )
        for i in range(15):
            k = 10 + i
            slab(k * cos(a), 1.9, 0.32, 0.97, 0.62, 0.25, sand, 0, white)
            slab(k * cos(a), -1.9, 0.32, 0.97, 0.62, 0.25, sand, 0, white)
        slab(12.26 * cos(a), 0, 0.34, 5.52, 3.24, 0.18, sea, 0, "3db8b4")
    for i in range(95):
        a, r = rand(0, tau), rand(4, 10.52)
        p = at(0, 0, 0.586, r, a)
        streak(
            *p,
            rand(0.18, 1.21),
            rand(0.027, 0.103),
            pick(["92eee2", "a4e2c8", "63cfd0"]),
            rand(-0.12, 0.12),
        )
    for i in range(16):
        a = tau * i / 16
        p = at(0, 0, 0.594, 4.92, a)
        face(
            [
                at(0, 0, 0.594, r, a + t)
                for r, t in [(2.6, 0), (4.3, -0.15), (7.48, 0), (4.3, 0.15)]
            ],
            peacock,
        )
        face(
            [
                at(0, 0, 0.607, r, a + t)
                for r, t in [(3.3, 0), (4.3, -0.098), (6.55, 0), (4.3, 0.098)]
            ],
            lemon,
        )
    lathe(
        0,
        0,
        [
            (0.61, 3.22, peacock),
            (0.83, 3.1, lemon),
            (0.98, 3.32, sand),
            (1.04, 3.33, white),
            (1.1, 2.94, "5de0cf"),
            (1.17, 2.81, sea),
            (1.23, 1, peacock),
            (1.74, 0.62, gold),
            (2.11, 0.82, white),
            (2.35, 1.71, peacock),
            (2.71, 1.86, lemon),
            (2.85, 1.91, "50cac6"),
            (2.91, 0.5, sea),
            (3.75, 0.23, gold),
        ],
        16,
        pi / 16,
    )
    finial(0, 0, 3.78, 1.3)
    bake("Spring of sixteen wishes")
    for i in range(12):
        a = tau * i / 12
        q = None
        for j in range(6):
            t = j / 6
            p = at(0, 0, 2.84 + 0.39 * sin(pi * t) - 1.7 * t * t, 1.86 + t * 0.88, a)
            if j:
                beam(q, p, 0.062, "a6f1ea", 4, 0.043)
            q = p
    bake("Cascade")
    palace()
    for s in (-1, 1):
        for i in range(6):
            a = (0.60, 0.93, 1.275, 1.865, 2.21, 2.55)[i]
            x, y = s * 18.4 * sin(a), 18.4 * cos(a)
            stall(x, y, -s * a, 4.1, pick([rose, peacock, "b76b32", "a82d4c"]))
        for x, y, h in [
            (13.7, 5.7, 6.85),
            (14.2, 7.2, 5.31),
            (9.6, -9.35, 5.79),
            (10.81, -9.14, 4.28),
            (11.57, 13.71, 6.43),
            (7.09, 15.7, 5.1),
            (20, -16.65, 6.1),
            (23, 7, 7.95),
            (24.6, -5.5, 7.23),
            (25.3, -5.18, 5.46),
            (19.1, 18.25, 6.2),
            (22.7, -21, 5.3),
        ]:
            palm(s * x, y, h * rand(0.88, 1.07))
        for j in range(3):
            stall(s * (6 + j * 5), -18.9 - j * 0.5, pi + s * 0.11, 4.5, [sea, rose, peacock][j])
        bake(("Western" if s < 0 else "Eastern") + " silks and dates")
    for j in range(3):
        for i in range(12):
            x, y = rand(-30, 30), rand(-25, 22)
            if hypot(x, y) < 20 or abs(y) < 2.6:
                continue
            lathe(
                x,
                y,
                [
                    (0.02, 0.31, shadow),
                    (0.48, 0.45, rose),
                    (0.74, 0.37, sand),
                    (0.9, 0.22, shadow),
                    (0.94, 0.274, gold),
                    (1.04, 0.262, ink),
                ],
                8,
            )
    bake("Glazed vessels")
    scenery((0.88, 0.77, 0.69), 32, (0, 6.6, 5.6), 85, 39, 2.55)


midnight = "151732"
lapis = "253e76"
jade = "38969f"
pearl = "dedaf2"
marble = "8584b6"
gilt = "d89d4e"
brass = "985630"
shine = "ffe692"
azure = "6bdeff"


def spur(p, r, c):
    for u, v in [(X, Z), (X, Y)]:
        a = V(p)
        for i in range(4):
            b = u * cos(i * pi / 2) + v * sin(i * pi / 2)
            d = u * cos(i * pi / 2 + pi / 2) + v * sin(i * pi / 2 + pi / 2)
            face([a, a + b * r, a + (b + d) * r * 0.17, a + d * r], c)


def firmament():
    # A theatre of layered violet nebulae, punctured with tiny stars.
    for i, col in enumerate(
        [
            "342858",
            "383166",
            "423775",
            "534384",
            "655096",
            "564383",
            "453477",
            "302656",
            "201d4c",
            "121530",
            "101129",
        ]
    ):
        a = ring(0, 0, -62 + i * 12, 118, 48)
        b = ring(0, 0, -50 + i * 12, 118, 48)
        seam(b, a, col)
    disk(0, 0, -44, 145, "29224f", 48)
    for i in range(92):
        x, y = rand(-65, 65), rand(-37, 88)
        if y < 19 and abs(x) < 28:
            continue
        z = rand(-19, -8) + (y - 36) * 0.29
        c = pick(["373373", "453477", "363872", "504584", "705095"])
        oval((x, y, z), (rand(7, 19), rand(6, 13), rand(5, 10)), c, 10, 5)
    bake("The violet sea")
    for i in range(790):
        p = at(0, 0, rand(-42, 49), rand(36, 110), rand(0, tau))
        # Keep the southern viewing corridor clear even with the portrait lens.
        if p.y < -20 and abs(p.x) < 19:
            p.x += 40 if p.x >= 0 else -40
        spur(
            p,
            rand(0.05, 0.23) * (2 if i % 18 == 0 else 1),
            pick(["b1cfff", "b59aea", "818dd6", "ffdd93"]),
        )
    for i in range(10):
        x = rand(-54, 54)
        y = rand(36, 54)
        z = rand(-10, 35)
        for j in range(5):
            p = V((x, y, z))
            x += rand(1, 4)
            z += rand(-3.8, 3.8)
            beam(p, (x, y, z), 0.019, "b1b1ec", 4)
            spur(p, rand(0.2, 0.48), "fff1ce")
        spur((x, y, z), 0.42, "fff1ce")
    bake("Stellar cartography", bright=True)


def tower(x, y, z, r, roof=True):
    n = 12
    lathe(
        x,
        y,
        [
            (-18, r * 0.13, midnight),
            (-6, r * 0.73, lapis),
            (-5.7, r * 0.86, gilt),
            (-5.34, r * 0.78, marble),
            (z - 3.52, r * 0.8, pearl),
            (z - 1.4, r * 0.81, brass),
            (z - 0.98, r, lapis),
            (z - 0.51, r, gilt),
            (z - 0.34, r * 0.99, pearl),
            (z, r * 0.99, lapis),
        ],
        n,
        pi / n,
    )
    for i in range(n):
        a = i * tau / n
        p = at(x, y, z - 5.14, r * 0.77, a)
        slab(*p, 0.25 * r, 0.1, 3.43, midnight, a - pi / 2)
        slab(*(p + Z * 3.43), 0.15 * r, 0.11, 0.27, midnight, a - pi / 2)
        beam(
            at(x, y, z - 5.53, r * 0.812, a + pi / n),
            at(x, y, z - 1, r * 0.812, a + pi / n),
            0.13,
            pearl,
            6,
        )
    if roof:
        lathe(
            x,
            y,
            [
                (z, r * 0.91, "365193"),
                (z + r * 0.22, r * 0.82, "303b77"),
                (z + r * 1.23, r * 0.39, lapis),
                (z + r * 1.35, r * 0.37, gilt),
                (z + r * 1.47, r * 0.34, "48669e"),
                (z + r * 2.19, 0.1, gilt),
                (z + r * 2.53, 0.07, shine),
            ],
            n,
            pi / n,
        )
        for a in [pi / n + i * tau / 6 for i in range(6)]:
            beam(
                at(x, y, z + r * 0.23, r * 0.82, a),
                at(x, y, z + 1.24 * r, r * 0.39, a),
                0.045,
                gilt,
            )
        oval((x, y, z + r * 2.23), 0.19, shine, 8, 4)
    else:
        for rr in [0.89, 0.66, 0.39]:
            annulus(x, y, z + 0.018, r * rr, 0.085, gilt, 32)


def telescope(x, y, z, direction):
    tower(x, y, z, 4.6, False)
    lathe(
        x,
        y,
        [
            (z, 2.3, brass),
            (z + 0.38, 2.3, gilt),
            (z + 0.71, 1.64, lapis),
            (z + 1.07, 1.61, midnight),
            (z + 1.32, 1.39, pearl),
            (z + 4.2, 0.7, gilt),
            (z + 4.5, 0.8, brass),
        ],
        16,
    )
    axis = V((direction * 0.79, -0.23, 0.57)).normalized()
    pole = axis.cross(Z).normalized()
    bend = pole.cross(axis)
    p = V((x, y, z + 5.22))
    for a, b, r, R, c in [
        (-5, -4.3, 0.44, 0.44, midnight),
        (-4.37, -4, 0.68, 0.71, gilt),
        (-4, -2.4, 0.68, 0.81, brass),
        (-2.4, -2, 0.97, 0.99, shine),
        (-2, 1.9, 1, 1.31, gilt),
        (1.9, 2.35, 1.5, 1.58, brass),
        (2.35, 6.5, 1.52, 1.91, lapis),
        (6.5, 7.28, 2.23, 2.3, gilt),
        (7.28, 7.39, 1.96, 1.96, midnight),
        (7.39, 7.42, 1.83, 1.83, azure),
    ]:
        beam(p + axis * a, p + axis * b, r, c, 20, R)
    for i in range(12):
        t = i * tau / 12
        u = cos(t) * pole + sin(t) * bend
        beam(p + axis * 2.32 + u * 1.51, p + axis * 6.62 + u * 1.94, 0.057, gilt)
    for k in [2.55, 2.92, 5.94, 6.31]:
        tube(p + axis * k, pole, bend, 1.54 + 0.094 * (k - 2.4), 0.085, shine, 24)
    for s in [-1, 1]:
        beam(p + pole * s * 0.65 - Z * 3.35, p + pole * s * 1.56, 0.29, brass)
        beam(p + pole * s * 1.03, p + pole * s * 1.75, 0.76, gilt, 12)
        beam(p + pole * s * 1.74, p + pole * s * 1.86, 0.44, jade, 12)


def armillary():
    x, y = 0, 24.9
    tower(x, y, 5.7, 8.7, False)
    lathe(
        x,
        y,
        [
            (5.72, 4.64, marble),
            (6, 4.62, pearl),
            (6.38, 4.1, gilt),
            (6.55, 4.08, lapis),
            (7.27, 3.22, gilt),
            (7.38, 3.22, pearl),
            (7.93, 2.01, gilt),
            (8.83, 1.71, brass),
        ],
        24,
    )
    center = V((0, y, 16.36))
    tube(center, X, Z, 7.83, 0.42, brass, 80)
    tube(center - Y * 0.31, X, Z, 7.9, 0.14, shine, 80)
    for i in range(48):
        d = X * cos(i * tau / 48) + Z * sin(i * tau / 48)
        beam(
            center + d * 7.88 - Y * 0.446,
            center + d * (7.52 if i % 4 else 7.12) - Y * 0.446,
            0.056,
            shine,
            5,
        )
    for s in [-1, 1]:
        p = center + s * 7.94 * X
        oval(p, 0.76, gilt)
        beam(p, X * 6.34 * s + V((0, y, 6)), 0.51, marble, 10, 0.86)
        beam(p + Z * 0.42, p + Z * 3.4, 0.28, gilt, 8, 0.032)
    spur(center + Z * 9.25, 1.74, shine)
    bake("The great orrery · fixed meridian")
    axis = Quaternion(Y, 0.33)
    for i, (a, r, col) in enumerate(
        [
            (0.28, 6.91, gilt),
            (1.31, 6.65, shine),
            (-0.94, 6.18, gilt),
            (2.26, 4.65, brass),
            (-0.33, 3.37, gilt),
        ]
    ):
        plane = axis @ Quaternion(X, a) @ Quaternion(Z, 0.3 * i)
        u = plane @ X
        v = plane @ Y
        tube(center, u, v, r, 0.18 if i < 2 else 0.115, col, 64)
        k = 0.43 + i * 1.44
        q = center + (cos(k) * u + sin(k) * v) * r
        R = [0.76, 0.98, 0.53, 0.67, 0.5][i]
        oval(q, R, ["61a7dd", "9cc1db", "c591ed", "fa9075", "56d6d4"][i], 16, 8)
        tube(q, u, v, R * 1.19, 0.063, shine, 24)
        if i == 1:
            tube(q, u, v, 1.57, 0.14, pearl, 24)
    beam(center - axis @ Z * 7.31, center + axis @ Z * 7.31, 0.107, gilt)
    bake("Orbiter_Armillary", center)
    oval(center, 1.7, "fba63c", 20, 10)
    for i in range(16):
        d = X * cos(i * tau / 16) + Z * sin(i * tau / 16)
        beam(center + d * 1.63, center + d * (2.53 if i % 2 else 2.85), 0.29, shine, 5, 0.01)
    bake("Solar heart", center, True)


def observatory():
    rng.seed(50171)
    firmament()
    armillary()
    for s in [-1, 1]:
        for i, (x, y, z, r) in enumerate(
            [
                (11.4, 25.6, 9.7, 3.31),
                (16.93, 30.5, 13.3, 3.64),
                (26, 24.1, 4.1, 3.61),
                (30.5, 27.8, 11, 2.83),
                (29.4, -7, 1.3, 2.9),
                (23, -19.1, -2.6, 2.26),
                (7, 37, 2.1, 3.12),
            ]
        ):
            tower(x * s, y, z + s * 0.43 * (i % 4), r)
        for y, x in [(15.6, 12.3), (-3.5, 21.73), (-15.34, 14.7)]:
            tower(s * x, y, -0.81, 2.68, False)
            lathe(
                x * s,
                y,
                [
                    (-0.79, 1.25, marble),
                    (-0.5, 1, gilt),
                    (-0.2, 0.72, pearl),
                    (2.65, 0.51, gilt),
                    (2.93, 0.8, brass),
                    (3.33, 0.6, jade),
                    (3.47, 0.24, pearl),
                ],
                12,
            )
            tube((x * s, y, 4.41), X, Z, 1.04, 0.09, shine, 24)
            spur((x * s, y, 4.41), 0.88, shine)
        bake(("West" if s < 0 else "East") + " · map rooms")
    telescope(-21, 12.1, 5.6, -1)
    bake("Astronomer’s telescope")
    tower(22, 12, 7.4, 4.32, False)
    oval((22, 12, 7.19), (4.18, 4.18, 4.5), "45529b", 24, 12)
    for i in range(8):
        d = cos(i * pi / 8) * X + sin(i * pi / 8) * Y
        tube((22, 12, 7.56), d, Z, 4.11, 0.065, gilt, 32, 5)
    beam((22, 12, 11), (22, 12, 12.53), 0.42, gilt, 10, 0.26)
    before = prev = None
    for i in range(26):
        a = (0.24 + 1.52 * i / 25) * pi
        p = V((22 + cos(a) * 2.88, 12, 15.28 + sin(a) * 2.88))
        w = 0.02 + 0.82 * sin(i * pi / 25)
        if i:
            beam(prev, p, before, "fdd37a", 8, w)
        prev = p
        before = w
    spur((23, 12, 15.54), 1.56, "ffecae")
    bake("House of the crescent")
    lathe(
        0,
        0,
        [
            (-18, 6, lapis),
            (-9, 15, midnight),
            (-8.6, 15.7, gilt),
            (-7, 16, lapis),
            (-2, 18, midnight),
            (-1.58, 20.3, brass),
            (-1, 20.34, marble),
            (-0.61, 19.96, pearl),
            (-0.1, 19.63, gilt),
            (0, 19.56, lapis),
        ],
        64,
    )
    for i in range(8):
        a = i * pi / 4
        x, y = 12.15 * cos(a), 12.15 * sin(a)
        slab(x, y, -1.77, 24.18, 3.74, 1.54, lapis, a, marble)
        for s in [-1, 1]:
            slab(x - 1.88 * s * sin(a), y + 1.88 * s * cos(a), -1.76, 24.18, 0.23, 1.62, gilt, a)
        for j in range(4):
            p = at(0, 0, -0.21, 20 + j * 1.2, a)
            streak(*p, 0.15, 3.4, gilt, a)
    for r, c in [
        (18.91, "292952"),
        (17.7, lapis),
        (16.1, "242859"),
        (13.47, "254979"),
        (10.6, midnight),
        (8.54, "302b6b"),
        (5.75, "212447"),
    ]:
        disk(0, 0, 0.088 - r * 0.004, r, c, 96)
        annulus(0, 0, 0.146 - r * 0.004, r, 0.104, gilt, 96)
        annulus(0, 0, 0.146 - r * 0.004, r - 0.29, 0.035, shine, 96)
    for i in range(96):
        a = i * tau / 96
        length = 1.11 if i % 4 == 0 else 0.51 if i % 2 == 0 else 0.29
        p = at(0, 0, 0.122, 15.57 - length * 0.5, a)
        streak(*p, length, 0.102, shine, a)
        if i % 4 == 0:
            p = at(0, 0, 0.112, 17.04, a)
            star(*p, 0.58, 4, gilt, a, 0.48)
            p = at(0, 0, 0.124, 9.57, a)
            star(*p, 0.56, 4, "9edcf5", a, 0.34)
    for i in range(12):
        a = i * tau / 12
        points = [at(0, 0, 0.17, rand(11.25, 12.86), a + 0.1 * j) for j in range(5)]
        for j, p in enumerate(points):
            disk(*p, 0.135, shine, 8)
            if j:
                beam(points[j - 1], p, 0.031, pearl, 4)
    for i in range(16):
        a = i * tau / 16
        A = at(0, 0, 0.106, 3.34, a - pi / 16)
        B = at(0, 0, 0.106, 8 if not i % 2 else 5.24, a)
        C = at(0, 0, 0.106, 3.34, a + pi / 16)
        face([(0, 0, 0.12), A, B], gilt)
        face([(0, 0, 0.12), B, C], shine)
    lathe(0, 0, [(0.12, 2.96, gilt), (0.32, 2.86, lapis), (0.52, 2.45, "12204d")], 32)
    disk(0, 0, 0.545, 2.18, jade, 48)
    star(0, 0, 0.586, 2.14, 8, shine)
    bake("Celestial almanac")
    scenery((0.20, 0.26, 0.56), 30, (0, 7, 6.7), 86, 39, 1.83)


leaf = "548151"
maize = "f9b637"
wax = "ffdb76"
cream = "fff0c1"
clay = "b85e38"
pine = "305544"
plum = "613846"


def sunflower(x, y, h, r, az):
    p = V((x, y, h))
    u = X * cos(az) + Y * sin(az)
    v = V((-sin(az) * 0.61, cos(az) * 0.61, 0.7924))
    axis = u.cross(v)
    beam((x, y, 0.01), p, r * 0.075, pine, 5)
    for s in [1, -1]:
        a = V((x, y, h * (0.42 + s * 0.11)))
        b = a + r * (u * 1.24 * s + Z * 0.58)
        q = (a + b) / 2 + Z * r * 0.18
        face([a, q + v * 0.38 * r, b, q - v * 0.21 * r], leaf)
        face([a, q - v * 0.21 * r, b, q - v * 0.54 * r], "99b855")
    for i in range(13):
        k = i * tau / 13
        ray = u * cos(k) + v * sin(k)
        tang = u * sin(k) - v * cos(k)
        q = p + r * ray * 0.71
        face(
            [
                p + r * ray * 0.23,
                q + tang * r * 0.17,
                p + r * ray * 1.12 + axis * 0.23 * r,
                q - tang * r * 0.17,
            ],
            maize if i % 2 else wax,
        )
    beam(p - axis * 0.18 * r, p + axis * 0.11 * r, r * 0.47, plum, 12, r * 0.4)
    beam(p + axis * 0.115 * r, p + axis * 0.19 * r, r * 0.31, "ac5a35", 10, r * 0.23)


def bee(x, y, z, a, r):
    p = V((x, y, z))
    b = V((cos(a), sin(a), 0))
    v = V((-sin(a), cos(a), 0))
    body = [
        (-1.15, 0.004, ink),
        (-0.83, 0.32, maize),
        (-0.57, 0.54, plum),
        (-0.29, 0.59, wax),
        (0.02, 0.57, plum),
        (0.3, 0.46, maize),
        (0.47, 0.32, ink),
    ]
    last = prev = tone = None
    for i, (d, k, c) in enumerate(body):
        if i:
            beam(p + b * (prev * r), p + b * (d * r), last * r, tone, 10, r * k)
        prev, last, tone = d, k, c
    oval(p + b * 0.57 * r, 0.49 * r, plum, 10, 6)
    for s in [-1, 1]:
        oval(p + b * 0.85 * r + v * s * 0.3 * r + Z * r * 0.046, 0.135 * r, ink, 7, 5)
        oval(p + b * 0.91 * r + v * s * 0.377 * r + Z * r * 0.088, 0.053 * r, cream, 6, 4)
        q = p + Z * 0.58 * r + s * 0.38 * r * v + 0.83 * r * b
        beam(p + Z * 0.22 * r + b * 0.41 * r, q, 0.034 * r, plum)
        oval(q, 0.099 * r, maize, 6, 4)
        wing = p + v * s * 0.77 * r + Z * 0.67 * r
        beam(p + Z * 0.21 * r, wing, 0.19 * r, "a6dae2", 8, 0.33 * r)
        oval(wing, (0.41 * r, 0.4 * r, 0.6 * r), "fff7df", 10, 5)


def skep(x, y, r):
    lathe(
        x,
        y,
        [
            (0, r, pine),
            (0.24 * r, 1.19 * r, plum),
            (0.39 * r, 1.2 * r, brass),
            (0.52 * r, 1.05 * r, gilt),
        ],
        12,
    )
    for i in range(7):
        z = (0.49 + i * 0.245) * r
        d = (1.02 - 0.017 * i * i) * r
        lathe(
            x,
            y,
            [
                (z, d * 0.94, brass),
                (z + 0.073 * r, d, maize),
                (z + 0.22 * r, d, wax),
                (z + 0.26 * r, 0.94 * d, gilt),
            ],
            12,
        )
    oval((x, y, 2.176 * r), (0.4 * r, 0.4 * r, 0.19 * r), maize, 12, 5)
    tube((x, y, 2.47 * r), X, Z, 0.195 * r, 0.068 * r, brass, 14)
    beam((x, y - r * 0.93, r * 0.98), (x, y - r * 1.052, r * 0.98), r * 0.321, plum, 12)
    slab(x, y - 1.14 * r, r * 0.71, 0.76 * r, 0.6 * r, 0.09 * r, brass, 0, lemon)


def apiary():
    # A kiln-like honeycomb inn. Seven hollow cells nest in a high gable.
    slab(0, 24, -0.09, 14.3, 8, 10.36, plum)
    for i in range(9):
        slab(0, 19.91, 0.35 + 1.07 * i, 14.33, 0.32, 1.015, "c76e41", 0, maize)
    for x in [-6.84, -2.5, 2.5, 6.84]:
        slab(x, 19.45, 0, 0.51, 0.75, 10, brass)
        for z in [0, 5.34, 9.3]:
            slab(x, 19.39, z, 0.76, 0.8, 0.67, gilt)
    for s in [-1, 1]:
        slab(s * 9.56, 23, 0, 4.85, 7.5, 6.32, clay)
        slab(s * 9.56, 22.7, 5.74, 5.41, 8.42, 0.6, plum)
        for i in range(4):
            w = 5.65 - i * 0.89
            slab(s * 9.56, 22.7, 6.31 + 0.76 * i, w, 8.6 - i * 0.7, 0.83, "2f6d72", 0, "45898a")
        skep(s * 9.6, 22.48, 1.31)
        for x in [4.61, 9.51]:
            arch(x * s, 19.19, 0.72, 3.05, 4.26, wax, plum, "284258")
            for k in [-1, 1]:
                slab(x * s + k * 0.49, 19.04, 0.75, 0.13, 0.11, 3.11, gilt)
            slab(x * s, 19.05, 2.7, 2.48, 0.1, 0.135, gilt)
            slab(x * s, 18.9, 0.53, 3.51, 0.56, 0.48, brass, 0, lemon)
    arch(0, 19.2, 0.05, 4.5, 5.68, plum, maize, "753b38")
    for s in [-1, 1]:
        slab(s * 0.82, 18.91, 1.34, 1.52, 0.17, 0.25, gilt)
        slab(s * 0.82, 18.91, 3.13, 1.52, 0.17, 0.25, gilt)
        oval((s * 0.35, 18.7, 2.31), 0.14, wax)
    slab(0, 18.99, 0.04, 0.115, 0.18, 4.2, ink)
    for s in [-1, 1]:
        # A stack of crackle-glazed jars by each sill.
        for i, (x, y) in enumerate([(7.69, 18.28), (8.44, 17.81), (9.26, 18.11)]):
            h = rand(0.91, 1.46)
            lathe(
                s * x,
                y,
                [
                    (0, 0.27, plum),
                    (0.21 * h, 0.39, peacock),
                    (0.66 * h, 0.41, sea),
                    (0.8 * h, 0.34, lemon),
                    (0.91 * h, 0.26, brass),
                    (h, 0.31, maize),
                ],
                10,
            )
    for j in range(3):
        slab(0, 17.09 + j * 0.61, 0, 5.9 - j * 0.64, 0.64, 0.16 + j * 0.164, brass, 0, "c99458")
    face([(-7.1, 19.89, 9.6), (7.1, 19.89, 9.6), (0, 19.89, 17.96)], plum)
    for s in [-1, 1]:
        for j in range(13):
            x = j * 0.652
            z = 18.31 - x * 1.14
            if s == 1 or j:
                slab(s * x, 23.4, z, 0.87, 10.46, 0.54, pine, 0, "408084")
            beam((s * x, 18.1, z + 0.45), (s * (x + 0.68), 18.1, z - 0.32), 0.28, gilt, 8)
    for i in range(7):
        x = 0 if i == 0 else 2.94 * cos((i - 1) * tau / 6)
        z = 9.92 if i == 0 else 9.92 + 2.94 * sin((i - 1) * tau / 6)
        for j, (r, c) in enumerate(
            [(1.69, "8f472d"), (1.53, maize), (1.32, "6c3932"), (1.09, "24384b")]
        ):
            q = V((x, 18.04 - j * 0.045, z))
            face(
                [
                    q + X * cos(k * tau / 6 + pi / 6) * r + Z * sin(k * tau / 6 + pi / 6) * r
                    for k in range(6)
                ],
                c,
            )
    bee(0, 17.19, 9.89, -0.42, 1.34)
    bake("The seven-cell inn")


def honeyvale():
    rng.seed(92040)
    disk(0, 0, -0.27, 137, "93aa56", 48)
    for i in range(91):
        a = i * 2.40
        d = rand(51, 82)
        x, y = d * cos(a), d * sin(a)
        r = rand(9, 18)
        oval((x, y, -1), (r, r, rand(8, 25)), pick(["8ab058", "819955", "a2b662", "678958"]), 12, 6)
    for i in range(190):
        a = i * 2.399
        d = rand(28, 49)
        x, y = d * cos(a), d * sin(a)
        if abs(x) < 13 and y > 0:
            continue
        h = rand(4.5, 12.1)
        if y < 0:
            h *= 0.49
        beam((x, y, -0.38), (x, y, h * 0.82), h * 0.09, plum, 6, h * 0.042)
        oval(
            (x, y, h * 0.68),
            (h * 0.31, h * 0.34, h * 0.47),
            pick(["669149", "81a950", "a6b547", leaf, pine]),
            8,
            5,
        )
    bake("Apple orchards")
    disk(0, 0, 0.01, 34, "94b54e", 64)
    for i in range(3600):
        a = rand(0, tau)
        p = at(0, 0, 0.012 + rand(0, 0.011), rand(0.5, 32), a)
        streak(
            *p,
            rand(0.15, 0.8),
            rand(0.032, 0.145),
            pick(["7ea343", "bad053", "688744", "a8c460"]),
            a * 0.54,
        )
    for i in range(440):
        a = i * 1.71
        d = rand(7, 30)
        x, y = d * cos(a), d * sin(a)
        if abs(x) < 4:
            continue
        for j in range(3):
            p = at(x, y, 0.046 + rand(0.01, 0.04), rand(0.14, 0.76), j * 2.217)
            disk(*p, rand(0.08, 0.21), pick([cream, maize, "ffc79d", "ed7f65", "c998cd"]), 5)
    # A shallow stream with alternating paper-cut banks.
    for layer, (margin, c) in enumerate(
        [(1.24, "6d9846"), (0.81, "996644"), (0.59, "eab069"), (0.22, "387e7e"), (0, "64b9ae")]
    ):
        after = before = None
        for i in range(87):
            x = -52 + i * 1.2
            y = 3.4 * sin(0.155 * x + 0.6) - 2.23
            d = 2.43 + margin + 0.41 * cos(0.48 * x)
            lo = (x, y - d, 0.088 + 0.033 * layer)
            hi = (x, y + d, 0.088 + 0.033 * layer)
            if i:
                face([before, lo, hi, after], c)
            before, after = lo, hi
    for i in range(290):
        x = rand(-40, 40)
        y = 3.4 * sin(0.155 * x + 0.6) - 2.23
        streak(
            x,
            y + rand(-1.83, 1.83),
            rand(0.247, 0.26),
            rand(0.15, 1.06),
            rand(0.02, 0.096),
            pick(["8fdfce", "86c5af", "c2edcb"]),
            0.43 * cos(0.155 * x + 0.6),
        )
    old = None
    for i in range(-6, 7):
        y = i * 0.696
        z = 0.34 + 0.8 * (1 - (i / 7) ** 2)
        slab(0, y, z, 4.73, 0.658, 0.33, brass, 0, "cc7c47" if i % 2 else "cf8652")
        if i % 3 == 0:
            for s in [-1, 1]:
                beam((s * 2.31, y, 0.27), (s * 2.31, y, z + 1.61), 0.146, plum)
                oval((s * 2.31, y, z + 1.69), 0.224, maize, 8, 4)
                if i > -6:
                    beam((s * 2.31, y - 2.088, old + 0.96), (s * 2.31, y, z + 0.96), 0.128, brass)
            old = z
    for i in range(-12, 9):
        y = 5.34 + i * 1.51
        if abs(y) < 5:
            continue
        x = 1.37 * sin(y * 0.171)
        for j in range(-1, 2):
            disk(
                x + j * 1.25,
                y + 0.51 * (j % 2),
                0.09,
                0.698,
                pick(["e9b15f", "e3a454", "fad58a"]),
                6,
            )
    bake("The clover brook")
    apiary()
    for s in [-1, 1]:
        for x, y, r in [
            (6.71, 9.71, 1.86),
            (13.41, 12.82, 2.08),
            (16.21, -10.8, 2.2),
            (9.25, -12.41, 1.71),
            (21.7, 7.38, 1.89),
        ]:
            skep(x * s, y, r * rand(0.83, 1.14))
        for x, y in [
            (17, 17),
            (22, 15),
            (24, 19),
            (25, 12.5),
            (17.48, -17),
            (14, -19),
            (20, -21),
            (3, 14),
            (24, -6),
            (23, -15),
            (4, -9),
            (7, -18),
            (14, 8),
        ]:
            h = rand(2.9, 7.91)
            if y > 14:
                h += 3
            sunflower(s * x, y, h, h * 0.245, rand(-0.61, 0.61))
        for j in range(49):
            x, y = rand(3.8, 27), rand(-24, 19)
            if abs(y - 3.4 * sin(0.155 * s * x + 0.6) + 2.23) < 3.26:
                continue
            for k in range(4):
                p = at(x * s, y, 0.012, k * 0.194, k * 2.1)
                q = p + Z * rand(0.52, 1.31) + X * rand(-0.32, 0.32)
                beam(p, q, 0.056, leaf, 4, 0.021)
                beam(
                    q - Z * 0.139,
                    q + Z * 0.22,
                    0.126,
                    pick(["bc7fcb", "966dbd", "e6add2"]),
                    5,
                    0.048,
                )
        for i in range(24):
            p = V((s * (22.07 - 2.4 * cos(i * 0.21)), i * 1.46 - 17.73, 0.12))
            if abs(p.y - 3.4 * sin(0.155 * p.x + 0.6) + 2.23) < 3.25:
                prev = None
                continue
            slab(*p, 0.217, 0.43, 1.49, cream)
            beam(p + Z * 1.49, p + Z * 1.78, 0.25, cream, 4, 0.002)
            if i and prev is not None:
                for z in [0.56, 1.19]:
                    beam(prev + Z * z, p + Z * z, 0.14, cream, 4)
            prev = p
        bake(("West" if s < 0 else "East") + " · hives and lavender")
    for i, (x, y, z, a, r) in enumerate(
        [
            (5, 2, 4.5, 0.2, 0.86),
            (-6, 1, 3.7, 3.4, 0.63),
            (13, -6, 5.2, 1.94, 0.82),
            (-14, 9, 6.8, -1.62, 0.95),
            (-9, -12, 4, 0.41, 0.7),
        ]
    ):
        bee(x, y, z, a, r)
        bake("Bee_" + str(i), (x, y, z))
    scenery((0.74, 0.83, 0.71), 32, (0, 5.1, 6.61), 82, 39, 2.37)


parchment = "f9e3b5"
vellum = "fff1cf"
wine = "9e3954"
indigo = "30385d"
boxwood = "864542"
copper = "c4774f"
pistachio = "70b1a1"
binding = ["973957", "be5437", "167c82", "c69954", "43677d", "56426e", "bb6965"]


def volume(x, y, z, w, d, h, a, c):
    slab(x, y, z, w, d, 0.12 * h, c, a)
    slab(x, y, z + 0.114 * h, w * 0.963, d * 0.91, 0.78 * h, "dfbe8c", a)
    slab(x, y, z + 0.88 * h, w, d, 0.12 * h, c, a)
    u = X * cos(a) + Y * sin(a)
    P = V((x + 0.453 * d * sin(a), y - 0.453 * d * cos(a), z + 0.49 * h))
    slab(*P - Z * (0.412 * h), w, 0.108 * d, 0.844 * h, c, a)
    for s in [-1, 1]:
        for t in [0.33, 0.414]:
            q = P + s * w * u * t - Z * h * 0.407
            slab(*q, 0.029 * w, d * 0.118, h * 0.82, shine, a)
    slab(*(P - Z * 0.229 * h), 0.39 * w, d * 0.126, h * 0.469, gilt, a)
    slab(*(P - Z * 0.15 * h), 0.377 * w, d * 0.136, h * 0.301, indigo, a)


def lectern(x, y, z, rows, w, a):
    u = X * cos(a) + Y * sin(a)
    v = Y * cos(a) - X * sin(a)
    p = V((x, y, z))
    slab(*(p + v * 0.57), w, 0.31, rows * 1.89, indigo, a)
    for s in [-1, 1]:
        q = p + s * (w * 0.5 - 0.21) * u
        slab(*q, 0.416, 1.62, rows * 1.91, boxwood, a)
        slab(*q - Z * 0.12, 0.61, 1.79, 0.5, copper, a)
        slab(*q + Z * (rows * 1.9 - 0.31), 0.54, 1.73, 0.31, gilt, a)
        oval(q + Z * (rows * 1.9 + 0.54), 0.27, gilt, 8, 4)
    for j in range(rows + 1):
        q = p + Z * j * 1.89
        slab(*q, w, 1.62, 0.211, boxwood, a, copper)
        slab(*(q - v * 0.81), w, 0.062, 0.084, gilt, a)
        if j == rows:
            continue
        dx = 0.34 - w / 2
        while dx < w / 2 - 0.64:
            d = rand(0.31, 0.61)
            h = rand(0.91, 1.64)
            b = q + u * (dx + d * 0.51) + Z * 0.215 - v * rand(0.15, 0.268)
            color = pick(binding)
            slab(*b, d * 0.918, 0.94, h, color, a, gilt)
            if rand(0, 1) < 0.66:
                slab(*(b - v * 0.479 + Z * (h * 0.64)), d * 0.784, 0.043, 0.11, lemon, a)
            dx += d


def bookwing(p, u, v, s, r, opening, c):
    up = u.cross(v).normalized()
    g = u * (s * cos(opening)) + up * sin(opening)
    norm = g.cross(v) * s

    def leafpoint(x, y, z):
        return p + r * (g * x + v * y + norm * (z + 0.117 * sin(pi * x)))

    for i, (z, c2, length) in enumerate(
        [
            (-0.164, plum, 1.06),
            (-0.134, c, 1.05),
            (-0.104, gilt, 1.031),
            (-0.087, "e4c89c", 1),
            (-0.044, "e9d4aa", 1),
            (0.017, vellum, 1),
        ]
    ):
        w = 0.764 if i < 3 else 0.69
        for j in range(8):
            t = length * j / 8
            f = length * (j + 1) / 8
            pts = [leafpoint(t, -w, z), leafpoint(f, -w, z), leafpoint(f, w, z), leafpoint(t, w, z)]
            if i == 5:
                face(pts if s == 1 else pts[::-1], vellum)
            if i == 0:
                face(pts if s == -1 else pts[::-1], c)
            if i < 5:
                z2 = [-0.134, -0.104, -0.087, -0.044, 0.017][i]
                w2 = 0.764 if i < 2 else 0.69
                n2 = [1.05, 1.031, 1, 1, 1][i]
                upper = [
                    leafpoint((j + q) * n2 / 8, m * w2, z2)
                    for q, m in [(0, -1), (1, -1), (1, 1), (0, 1)]
                ]
                for k in [0, 1, 2] if j == 7 else [0, 2]:
                    face([pts[k], pts[(k + 1) % 4], upper[(k + 1) % 4], upper[k]], c2)

    for t in [0.069, 0.913]:
        beam(leafpoint(t, -0.592, 0.035), leafpoint(t, 0.592, 0.035), r * 0.011, copper, 4)
    for y in [0.59, -0.59]:
        for i in range(6):
            beam(
                leafpoint(0.07 + 0.14 * i, y, 0.035),
                leafpoint(0.21 + 0.14 * i, y, 0.035),
                0.011 * r,
                copper,
                4,
            )
    for i in range(11):
        y = -0.489 + i * 0.097
        if s < 0 and i > 2:
            continue
        x0 = 0.149 if i % 3 else 0.223
        x1 = rand(0.69, 0.845)
        if s > 0 and i > 7:
            x0 = 0.49
        for j in range(4):
            beam(
                leafpoint(x0 + (x1 - x0) * j / 4, y, 0.042),
                leafpoint(x0 + (x1 - x0) * (j + 1) / 4, y, 0.042),
                r * 0.014,
                indigo,
                4,
            )
    if s < 0:
        prev = None
        for i in range(32):
            a = i * tau / 32
            q = leafpoint(0.49 + 0.295 * cos(a), 0.109 + 0.299 * sin(a), 0.046)
            if i:
                beam(prev, q, 0.0095 * r, gilt, 4)
            if i % 4 == 0:
                beam(q, leafpoint(0.49, 0.109, 0.051), r * 0.018, wine, 5, 0.053 * r)
            prev = q
        beam(leafpoint(0.49, 0.109, 0.048), leafpoint(0.49, 0.109, 0.06), r * 0.121, gilt, 16)
    else:
        beam(leafpoint(0.313, 0.41, 0.036), leafpoint(0.313, 0.41, 0.058), r * 0.14, wine, 6)
        beam(leafpoint(0.313, 0.41, 0.061), leafpoint(0.313, 0.41, 0.065), r * 0.081, gilt, 6)


def archives():
    rng.seed(6012)
    disk(0, 0, -41, 170, "adb7dc", 64)
    for i in range(180):
        a = i * 2.3999
        d = rand(30, 85)
        x, y = d * cos(a), d * sin(a)
        z = rand(-18, -9) + max(0, (y - 28) * 0.63)
        r = rand(6, 14)
        oval(
            (x, y, z),
            (r * 1.51, r, r * 0.81),
            pick(["e7e6f0", "f5dae5", "d4d9f1", "b9c4e5"]),
            11,
            6,
        )
    for i in range(24):
        a = rand(0, pi)
        x, y = cos(a) * rand(42, 57), sin(a) * rand(42, 57)
        z = rand(5, 21)
        lathe(
            x,
            y,
            [
                (-17, 1, marble),
                (-2, 3.01, pearl),
                (z, 2.48, gilt),
                (z + 1.2, 2.83, pearl),
                (z + 1.54, 2.79, "e3c195"),
            ],
            10,
        )
        for k in range(4):
            volume(x, y, z + 1.54 + 1.17 * k, 4.61, 3.77, 1.16, rand(-0.54, 0.51), pick(binding))
    bake("A sea of cumulus")
    lathe(
        0,
        0,
        [
            (-17, 10, peacock),
            (-5, 18, wine),
            (-3.71, 20, brass),
            (-3, 20.51, indigo),
            (-1.4, 22, copper),
            (-0.95, 22.4, parchment),
            (-0.41, 22.2, gilt),
            (0, 22.17, "ad6445"),
        ],
        48,
    )
    for i in range(48):
        for j in range(5):
            r = j * 4.22 + 1
            a = i * tau / 48
            face(
                [
                    at(0, 0, 0.018, rr, a + q * tau / 48)
                    for rr, q in [(r, 0), (r + 4.18, 0), (r + 4.18, 0.991), (r, 0.991)]
                ],
                pick(["d39467", "c38459", "dca576", "d89d68"]),
            )
    for r, c, w in [
        (20.6, indigo, 0.24),
        (19.9, gilt, 0.27),
        (15.52, boxwood, 0.21),
        (10.34, gilt, 0.19),
        (9.8, wine, 0.21),
    ]:
        annulus(0, 0, 0.039, r, w, c, 96)
    for w, c, z in [
        (8.7, plum, 0.04),
        (8.48, wine, 0.047),
        (7.78, gilt, 0.059),
        (7.52, wine, 0.072),
        (6.81, "b64355", 0.082),
    ]:
        streak(0, 0, z, w, 39.7, c)
    for i in range(34):
        for s in [-1, 1]:
            streak(s * 3.59, -18.95 + 1.14 * i, 0.094, 0.214, 0.215, lemon, pi / 4)
    # Central bookplate mosaic, with a quill on each side of the binding.
    for i, (r, c) in enumerate(
        [
            (8.86, boxwood),
            (8.53, gilt),
            (8.31, indigo),
            (7.97, pistachio),
            (7.69, peacock),
            (6.61, indigo),
        ]
    ):
        disk(0, 0, 0.104 + i * 0.012, r, c, 64)
    for i in range(32):
        a = i * tau / 32
        p = at(0, 0, 0.169, 7.1, a)
        star(*p, 0.41, 4, lemon, a, 0.31)
    for s in [-1, 1]:
        for j in range(3):
            a = -s * 0.092
            streak(
                2.31 * s,
                -j * 0.21,
                0.171 + (2 - j) * 0.011,
                4.37,
                6.33,
                [vellum, "c28b6d", wine][j],
                a,
            )
        for j in range(8):
            y = 2.21 - 0.65 * j
            streak(
                2.31 * s,
                y,
                0.23,
                rand(2.44, 3.32),
                0.113,
                gilt if j % 4 == 0 else copper,
                -s * 0.092,
            )
    bake("First folio · reading floor")
    for s in [-1, 1]:
        for i, (x, y, h, a) in enumerate(
            [
                (5.4, 23.1, 7, 0.05),
                (14.91, 21.1, 10, 0.37),
                (23.92, 11.31, 7, 0.93),
                (23.4, 1.2, 6, 1.23),
                (21.5, -8.77, 4, 1.15),
                (15.71, -16.74, 3, 0.98),
            ]
        ):
            a *= -s if i >= 2 else s
            x *= s
            lathe(
                x,
                y,
                [
                    (-15, 1.6, peacock),
                    (-3, 3.79, pearl),
                    (-2, 5.27, brass),
                    (-0.43, 5.64, pearl),
                    (0, 5.47, boxwood),
                ],
                16,
            )
            lectern(x, y, 0.03, h, 10.22, a)
            for k in [-1, 1]:
                p = V((x, y, 0.03)) + (X * cos(a) + Y * sin(a)) * k * 5.21
                lathe(
                    p.x,
                    p.y,
                    [
                        (0, 0.61, copper),
                        (0.55, 0.56, gilt),
                        (1, 0.42, parchment),
                        (h * 1.9, 0.41, gilt),
                        (h * 1.91 + 0.34, 0.66, copper),
                        (h * 1.93 + 0.54, 0.56, pearl),
                    ],
                    8,
                )
        for i in range(6):
            x = 12.3 * s
            y = 10.73 - i * 4.26
            slab(x, y, 0.09, 4.79, 1.73, 0.92, boxwood, 0, copper)
            for dx in [-1.6, 0.45]:
                for j in range(2 if dx < 0 else 1):
                    volume(
                        x + dx,
                        y,
                        1.01 + j * 0.337,
                        1.33,
                        1.04,
                        0.334,
                        rand(-0.23, 0.21),
                        pick(binding),
                    )
            lathe(
                x + 1.62,
                y,
                [
                    (1.02, 0.26, plum),
                    (1.16, 0.21, gilt),
                    (2.15, 0.071, brass),
                    (2.28, 0.47, pistachio),
                    (2.71, 0.23, shine),
                ],
                10,
            )
        bake(("History" if s < 0 else "Poetry") + " · stacks")
    lathe(
        0,
        18.91,
        [
            (0, 4.79, plum),
            (0.68, 4.39, gilt),
            (1, 3.93, boxwood),
            (4.3, 2.28, brass),
            (5.19, 2.28, peacock),
            (6, 3.98, gilt),
            (6.6, 4.24, wine),
        ],
        16,
    )
    for i in range(4):
        volume(0, 18.96, 6.6 + 0.95 * i, 8.11, 5.11, 0.95, 0.3 * sin(i * 3 + 1), binding[i])
    for s in [-1, 1]:
        bookwing(V((0, 20.91, 16.34)), X, V((0, 0.302, 0.9533)), s, 9.01, 0.21, wine)
        for j in range(3):
            spur((s * (8.27 + j * 0.63), 17.33, 12.5 + 3.8 * j), 0.68 + 0.25 * j, shine)
    # A curling scarlet bookmark under the floating manuscript.
    before = None
    for i in range(16):
        p = V((0.69 * i, 16.05 + 0.73 * sin(i * 0.81), 10.6 - 0.39 * i + 0.76 * cos(i * 0.6)))
        if i:
            face([before - 0.62 * Z, p - 0.62 * Z, p + 0.62 * Z, before + 0.62 * Z], wine)
            beam(before + 0.47 * Z, p + 0.47 * Z, 0.043, gilt, 5)
        before = p
    bake("The illuminated manuscript")
    for i, (x, y, h, a) in enumerate(
        [(-9, 5, 6.4, -0.47), (7, -8, 4.7, 0.49), (13, 9, 7.3, -0.26), (-16, -6, 4.4, -0.11)]
    ):
        p = V((x, y, h))
        for s in [-1, 1]:
            bookwing(p, V((cos(a), sin(a), 0)), V((-sin(a), cos(a), 0)), s, 1.87, 0.49, binding[i])
        bake("FlyingBook_" + str(i), p)
    scenery((0.84, 0.83, 0.96), 35, (0, 6.1, 7.1), 84, 39, 2.13)


chocolate = "7d3835"
biscuit = "c7713d"
fudge = "a75335"
taffy = "e85c85"
sugar = "fff2dd"
mint = "59beae"
berry = "d1315c"
jam = "8e304a"
drops = [taffy, berry, mint, wax, "bb7ab6", "64bde2"]


def confection(x, y, z, r, col):
    lathe(
        x,
        y,
        [
            (z, r * 0.91, jam),
            (z + 0.14 * r, r, col),
            (z + 0.76 * r, r * 0.86, col),
            (z + 1.1 * r, r * 0.63, col),
            (z + 1.23 * r, r * 0.31, col),
        ],
        8,
    )
    oval((x - r * 0.35, y - r * 0.4, z + r * 1.06), (0.16 * r, 0.1 * r, 0.106 * r), sugar, 5, 3)


def cake(x, y, z, r, h, col, detail=20):
    detail = max(9, int(detail * 0.71))
    lathe(
        x,
        y,
        [
            (z - h, r * 0.88, chocolate),
            (z - 0.87 * h, r, biscuit),
            (z - 0.62 * h, r, sugar),
            (z - 0.55 * h, r * 1.016, jam),
            (z - 0.42 * h, r, biscuit),
            (z - 0.2 * h, r, col),
            (z - 0.15 * h, r * 1.025, col),
            (z - 0.079 * h, r * 1.023, col),
            (z, r * 0.99, col),
        ],
        detail * 2,
    )
    for i in range(detail):
        p = at(x, y, z - 0.141 * h, r * 0.981, i * tau / detail)
        oval(p, (min(0.24, r * 0.092), min(0.24, r * 0.092), rand(0.19, 0.41) * h), col, 6, 3)


def swirl(x, y, z, r, color):
    P = V((x, y, z))
    beam(P + Y * 0.21 * r, P - Y * 0.286 * r, r, sugar, 24)
    tube(P - Y * 0.21 * r, X, Z, r * 0.89, r * 0.136, color, 36)
    for j in range(3):
        old = None
        for i in range(21):
            a = j * tau / 3 + i * 0.189
            p = P - Y * 0.314 * r + (X * cos(a) + Z * sin(a)) * r * (0.13 + 0.039 * i)
            if i:
                beam(old, p, r * 0.118, color, 6)
            old = p
    oval(P - Y * 0.37 * r, 0.223 * r, sugar, 8, 5)


def cane(x, y, z, h, r, d):
    for i in range(11):
        beam(
            (x, y, z + h * i / 11),
            (x, y, z + h * (i + 1) / 11),
            0.228 * r,
            berry if i % 2 else sugar,
            7,
        )
    prev = None
    for i in range(11):
        a = i * pi / 10
        p = V((x + d * r * (1 - cos(a)), y, z + h + r * sin(a)))
        if i:
            beam(prev, p, 0.228 * r, berry if i % 2 else sugar, 7)
        oval(p, 0.226 * r, berry if i % 2 else sugar, 6, 3)
        prev = p


def cookie_house(x, y, z, w, c):
    depth = 0.73 * w
    slab(x, y, z, w, depth, 0.691 * w, biscuit)
    sy = y - depth * 0.5
    face(
        [(x - w * 0.5, sy, z + w * 0.69), (x + w * 0.5, sy, z + w * 0.69), (x, sy, z + w * 1.17)],
        biscuit,
    )
    for s in [-1, 1]:
        beam((x + s * 0.491 * w, sy, z), (x + s * 0.491 * w, sy, z + 0.732 * w), 0.034 * w, sugar)
        for j in range(5):
            slab(
                x + s * (0.067 + 0.111 * j) * w,
                y,
                z + (1.086 - 0.108 * j) * w,
                0.145 * w,
                0.91 * w,
                0.115 * w,
                c,
            )
            for k in range(6):
                p = (
                    x + s * (0.066 + 0.113 * j) * w,
                    y + (0.385 - 0.156 * k) * w,
                    z + (1.172 - 0.108 * j) * w,
                )
                oval(p, (0.095 * w, 0.095 * w, 0.066 * w), sugar, 6, 3)
                if k % 2 == j % 2:
                    confection(p[0], p[1], p[2] + w * 0.018, w * 0.058, pick(drops))
        beam(
            (x, sy - w * 0.102, z + 1.245 * w),
            (x + s * 0.611 * w, sy - w * 0.102, z + 0.661 * w),
            w * 0.048,
            sugar,
        )
        arch(
            x + s * 0.329 * w,
            sy - w * 0.011,
            z + w * 0.16,
            w * 0.234,
            w * 0.32,
            sugar,
            chocolate,
            indigo,
        )
        slab(
            x + s * 0.329 * w, sy - w * 0.026, z + w * 0.16, w * 0.018, w * 0.058, w * 0.216, sugar
        )
        slab(
            x + s * 0.329 * w, sy - w * 0.026, z + w * 0.249, w * 0.171, w * 0.063, w * 0.016, sugar
        )
    beam((x, sy - 0.11 * w, z + 1.167 * w), (x, sy + 0.802 * w, z + 1.167 * w), 0.071 * w, sugar, 8)
    arch(x, sy - w * 0.011, z, 0.37 * w, 0.532 * w, sugar, c, chocolate)
    oval((x + 0.071 * w, sy - 0.082 * w, z + 0.21 * w), 0.03 * w, wax)
    swirl(x, sy - 0.079 * w, z + w * 0.81, 0.141 * w, c)


def sugar_isles():
    rng.seed(34209)
    disk(0, 0, -0.46, 166, chocolate, 64)
    for i in range(1650):
        x, y = rand(-51, 51), rand(-40, 59)
        streak(
            x,
            y,
            -0.41 + rand(0, 0.062),
            rand(0.23, 2),
            rand(0.032, 0.142),
            pick(["935145", "914937", "6c2f35"]),
            sin(0.15 * x + 0.12 * y) * 0.2,
        )
    for i in range(47):
        a = i * 2.4
        d = rand(40, 59)
        x, y = d * cos(a), d * sin(a)
        r = rand(4, 10)
        h = rand(6, 23)
        lathe(x, y, [(-5, r, jam), (0.75 * h, r, pick(drops)), (h, r * 0.87, sugar)], 10)
        oval((x, y, h), (r * 0.94, r * 0.94, r * 0.66), pick([sugar, "ffd5ca", "ffdfde"]), 10, 5)
        confection(x, y, h + r * 0.54, r * 0.23, pick(drops))
    bake("Hot cocoa and gumdrop cliffs")
    cake(0, 24, 0.99, 12.86, 3.8, sugar, 34)
    cookie_house(0, 24.31, 1, 14.74, berry)
    for s in [-1, 1]:
        x = s * 12.9
        cake(x, 22.61, 1.39, 5.81, 4.13, "ffd5ca")
        cookie_house(x, 22.46, 1.39, 7.85, mint)
        cane(s * 18.7, 22.7, 1, 10.5, 1.83, s)
        for j, (xx, y, r) in enumerate(
            [(24, 13, 3.3), (27, 2, 2.43), (26, -10, 2.3), (19, -20, 1.84)]
        ):
            cake(xx * s, y, 1.05, 1.49 * r, 3.34, sugar)
            z = rand(2.31, 3.5) * r
            beam((s * xx, y, 0.98), (s * xx, y, z), 0.134 * r, fudge, 10)
            swirl(s * xx, y, z, r, pick(drops))
            for i in range(6):
                p = at(xx * s, y, 1.05, 1.09 * r, i * tau / 6)
                confection(*p, 0.28 * r, pick(drops))
    for s in [-1, 1]:
        for i in range(2):
            confection(s * (3.46 + i * 1.65), 14.11, 0.99, 0.68, drops[i])
    for i in range(7):
        disk(0, 14.18 + i * 0.65, 0.998, 0.296, fudge, 8)
    bake("Fondant village")
    cake(0, -1, 0.76, 11.26, 3.46, "f8979b", 48)
    cake(0, -1, 1.46, 9.6, 1.2, "ffd5bc", 44)
    for i in range(28):
        p = at(0, -1, 1.47, 8.86, i * tau / 28)
        confection(*p, 0.63, drops[i % 6])
    for i in range(12):
        prev = None
        for j in range(12):
            a = tau * i / 12
            ray = 2.21 + j * 0.453
            b = a + 0.56 * cos(ray * 0.24)
            q = at(0, -1, 1.49, ray, b)
            if j:
                beam(prev, q, 0.21, sugar if i % 2 else berry, 6, 0.23)
            prev = q
    cake(0, -1, 2.61, 2.96, 1.46, sugar)
    oval((0, -1, 3.35), 1.23, berry, 14, 8)
    oval((-0.41, -2, 3.87), 0.22, sugar, 8, 5)
    beam((0, -1, 4.46), (0.72, -1, 6.13), 0.123, pine, 6, 0.076)
    face([(0.52, -1, 5.66), (1.57, -1.42, 6.16), (2.56, -1.5, 5.78), (1.37, -1.6, 5.3)], leaf)
    for s in [-1, 1]:
        for i in range(7):
            slab(s * 0.88, 10.28 + i * 1.08, 0.36, 1.71, 1, 0.51, chocolate, 0, fudge)
        for i in range(4):
            x = s * (15.71 + rand(-2.16, 1.23))
            y = -15.11 + i * 8.8
            cake(x, y, 0.55, 3.26, 2.37, sugar if i % 2 else "f18caa", 15)
            cane(x, y, 0.55, rand(3.86, 6.71), 1.24, -s)
            for j in range(4):
                p = at(x, y, 0.55, 2.27, j * 0.92 + 2.98)
                confection(*p, 0.56, pick(drops))
        for j in range(2):
            x = s * (4.15 + j * 8.1)
            y = -17.86 - j * 2.64
            for k in range(3):
                r = rand(2.14, 2.75)
                cake(x, y, 0.76 + k * 1.13, r, 1.22, pick(drops), 13)
            confection(x, y, 3.03, 1.18, pick(drops))
    bake("The strawberry cake")
    for i, (x, y, a) in enumerate(
        [(-10, 9, 0.7), (10, -9.71, -0.31), (19, 2, 0.14), (-20, -6, 1.3), (-6, -13, -0.2)]
    ):
        p = V((x, y, -0.09))
        u = X * cos(a) + Y * sin(a)

        oval(p, (2.1, 1.15, 0.82), biscuit, 10, 4)
        slab(*(p + Z * 0.46), 3.31, 1.41, 0.26, chocolate, a)
        beam(p, p + Z * 3.83, 0.081, brass)
        for j in range(3):
            a1 = p + Z * (1.08 + j * 0.88)
            a2 = a1 + Z * 0.88
            face(
                [a1, a1 + u * (1.73 - 0.514 * j), a2 + u * (1.73 - 0.514 * (j + 1)), a2],
                taffy if j == 1 else sugar,
            )
        face([p + Z * 3.94, p + Z * 3.45, p + Z * 3.7 - u * 1.21], mint)
        bake("WaferBoat_" + str(i), p)
    scenery((0.96, 0.79, 0.79), 33, (0, 6.1, 7.45), 84, 39, 2.36)


moss = "668259"
limestone = "c1b672"
turquoise = "37b7ac"
basalt = "425854"
night = "192e3b"


def frond(x, y, z, d, n=9):
    p = V((x, y, z))
    for i in range(n):
        a = tau * i / n + rand(-0.23, 0.23)
        u = X * cos(a) + Y * sin(a)
        v = Y * cos(a) - X * sin(a)
        r = d * rand(0.67, 1.27)
        h = rand(0.32, 1.09)
        c = pick(["408357", "77ae49", "257457", "317c59", "76aa52", "215748"])
        old = olds = oldw = None
        for j in range(5):
            t = j / 4
            m = r * (0.016 + 0.24 * sin(pi * t))
            q = p + u * t * r + Z * h * r * (t + 0.33 * sin(1.32 * pi * t))
            s = q + m * v - Z * m * 0.49
            w = q - m * v - Z * m * 0.49
            if j:
                face([old, oldw, w, q], c, 0.91)
                face([olds, old, q, s], c, 1.12)
            old, olds, oldw = q, s, w


def orchid(x, y, z, r, col):
    p = V((x, y, z))
    for i in range(6):
        u = cos(i * tau / 6) * X + sin(i * tau / 6) * Y
        v = Z.cross(u)
        a = p + u * r * 0.57 + Z * r * 0.31
        face([p, a - v * r * 0.36, p + r * u + Z * r * 0.37, a + v * r * 0.36], col)
    oval(p + Z * 0.22 * r, 0.26 * r, maize, 6, 4)


def carved_head(x, y, z, r):
    slab(x, y, z, r * 1.91, r * 1.54, r * 1.74, basalt, 0, moss)
    slab(x, y - 0.21 * r, z, r * 2.16, r * 2.21, r * 0.39, "75866d", 0, limestone)
    slab(x, y - 0.38 * r, z + 0.4 * r, r * 1.77, r * 1.81, r * 0.25, night)
    slab(x, y - 0.42 * r, z + 0.62 * r, r * 1.91, r * 1.91, r * 0.41, "78927a", 0, "8d9c69")
    slab(x, y - 0.92 * r, z + r, 0.93 * r, 1.03 * r, 0.48 * r, moss, 0, limestone)
    for s in [-1, 1]:
        slab(x + 0.21 * r * s, y - 1.439 * r, z + 1.09 * r, 0.16 * r, 0.041 * r, 0.21 * r, night)
        slab(x + 0.68 * r * s, y - 0.82 * r, z + 1.014 * r, 0.41 * r, 0.23 * r, 0.51 * r, night)
        slab(
            x + 0.68 * r * s, y - 0.982 * r, z + 1.12 * r, 0.24 * r, 0.074 * r, 0.24 * r, turquoise
        )
        slab(x + 0.66 * r * s, y - 0.91 * r, z + 1.47 * r, 0.81 * r, 0.53 * r, 0.24 * r, limestone)
        a = V((x + 0.61 * r * s, y - 1.36 * r, z + 0.687 * r))
        beam(a, a - Z * 0.342 * r, 0.154 * r, parchment, 5, 0.028 * r)
        tube((x + s * 0.86 * r, y - 0.69 * r, z + 1 * r), X, Z, r * 0.342, r * 0.092, gilt, 12, 5)
    slab(x, y, z + 1.72 * r, 2.18 * r, 1.86 * r, 0.286 * r, moss, 0, limestone)
    for i in range(7):
        slab(
            x + 0.286 * r * (i - 3),
            y - 0.91 * r,
            z + 1.74 * r,
            0.22 * r,
            0.086 * r,
            0.21 * r,
            turquoise if i % 2 else night,
        )
    frond(x, y, z + 2 * r, r * 0.83)


def waterfall(s):
    # Three curved whitewater ribbons spill into stepped lagoons.
    x = s * 16.42
    for i in range(22):
        u = (i - 10.5) * 0.241
        depth = rand(0.03, 0.46)
        top = 13.67 + rand(-0.27, 0.59)
        c = pick(["589aa1", "63babe", "8bd8d1", "8bdbe1", "b4ebea"])
        prev = None
        for j in range(13):
            t = j / 12
            p = V((x + u * (1 + 0.216 * t), 22.83 - depth - 4 * t, top * (1 - t * t) + 0.53))
            if j:
                face([prev - X * 0.149, p - X * 0.179, p + X * 0.179, prev + X * 0.149], c)
            prev = p
    for i in range(34):
        oval((x + rand(-3.71, 3.71), rand(16.93, 19.42), 0.612), rand(0.31, 0.88), "a8e8d9", 7, 4)
    for i in range(32):
        p = V((x + rand(-3.73, 3.73), rand(15.93, 18.34), rand(0.79, 2.49)))
        oval(p, rand(0.027, 0.104), vellum, 5, 3)
    bake("Drifter_Foam" + str(s))


def jade_temple():
    for j in range(9):
        z = j * 1.21
        w = 26.55 - 1.77 * j
        y = 22.75 + 0.57 * j
        d = 17.46 - j * 1.27
        slab(0, y, z, w, d, 1.18, basalt, 0, moss)
        slab(0, y, z + 0.71, w + 0.21, d + 0.13, 0.41, "83916b", 0, limestone)
        for i in range(18 - j):
            x = (i / (17 - j) - 0.5) * (w - 1.12)
            slab(
                x,
                y - d * 0.5 - 0.066,
                z + 0.075,
                0.91,
                0.143,
                0.57,
                pick(["657357", "708c60", moss, basalt]),
            )
    for i in range(22):
        slab(0, 11.41 + i * 0.613, i * 0.493, 5.19, 1.12, 0.524, basalt, 0, limestone)
    for s in [-1, 1]:
        for x in [2.86, 3.44]:
            p = V((x * s, 10.71, 0.27))
            beam(
                p,
                p + V((0, 13.81, 10.95)),
                0.423 if x == 2.86 else 0.41,
                limestone if x == 2.86 else basalt,
                4,
            )
        carved_head(s * 3.64, 10.69, 0.081, 1.34)
        carved_head(s * 9.66, 13.66, 0.091, 2.41)
    slab(0, 26.62, 10.87, 10.43, 6.51, 5.16, moss)
    for j in range(6):
        slab(
            0,
            26.62,
            15.97 + j * 0.77,
            12.12 - j * 1.74,
            7.32 - j * 0.59,
            0.79,
            "889362",
            0,
            limestone,
        )
    slab(0, 23.28, 10.88, 5.71, 0.29, 4.83, limestone)
    slab(0, 23.08, 10.89, 4.75, 0.19, 4.52, night)
    for x in [-4.17, 4.17]:
        slab(x, 23.03, 11.17, 1.33, 0.85, 4.62, basalt)
        for j in range(5):
            slab(x, 22.88, 11.19 + j * 0.92, 1.39, 0.96, 0.47, "75906c")
            slab(x, 22.35, 11.19 + j * 0.92, 0.49, 0.171, 0.45, turquoise)
    p = V((0, 22.11, 17.74))
    for i in range(18):
        a = i * tau / 18
        q = X * cos(a) + Z * sin(a)
        beam(p + q * 1.72, p + q * (2.71 if i % 2 else 3.16), 0.319, gilt, 4, 0.121)
    beam(p + Y * 0.36, p - Y * 0.08, 2.11, gilt, 24)
    beam(p - Y * 0.11, p - Y * 0.26, 1.81, night, 24)
    beam(p - Y * 0.28, p - Y * 0.44, 1.56, turquoise, 8)
    beam(p - Y * 0.46, p - Y * 0.53, 0.88, peacock, 4)
    beam(p - Y * 0.54, p - Y * 0.61, 0.55, shine, 4)
    bake("The jade sun")


def jungle():
    rng.seed(171120)
    disk(0, 0, -0.23, 133, "568462", 64)
    for i in range(93):
        a = i * 2.4
        d = rand(48, 71)
        x, y = d * cos(a), d * sin(a)
        r = rand(3, 11)
        h = rand(11, 31) * (1 if y > 0 else 0.28)
        lathe(
            x,
            y,
            [(-4, r * 1.31, basalt), (0.57 * h, r * 0.94, "426256"), (h, r * 0.76, "3a7856")],
            8,
        )
        for _ in range(2):
            oval(
                (x + rand(-4, 4), y + rand(-4, 4), h),
                (r, r, r * 0.61),
                pick([pine, "32715b", "548d52", "6d9654"]),
                9,
                4,
            )
    disk(0, 0, 0.014, 36, "628443", 64)
    for s in [-1, 1]:
        for j in range(8):
            x = s * rand(20.8, 30.1)
            y = 23 - j * 5
            h = rand(3.64, 8.61)
            lathe(x, y, [(0, 1.17, plum), (0.26 * h, 0.51, brass), (h, 0.33, "8e6251")], 7)
            frond(x, y, h, 3.78, 13)
        for x in [14, 17.91, 21.7]:
            lathe(
                x * s, 26.32, [(-0.22, 4.43, basalt), (8.79, 3.71, "577764"), (14.2, 3.71, pine)], 9
            )
            frond(x * s, 26.32, 14.2, 3.4)
    bake("Canopy and limestone bluffs")
    jade_temple()
    for s in [-1, 1]:
        old_d = old_x = None
        for i in range(39):
            x = 16.32 * s + s * 1.56 * sin(i * 0.29)
            y = 22 - i * 1.08
            d = 3.85 + 0.72 * sin(0.71 * i)
            if i:
                for j, c in enumerate(["416852", peacock, "2f8d8f", "3ea5a1"]):
                    z = 0.066 + 0.032 * j
                    a, b = old_d - j * 0.227, d - j * 0.227
                    face(
                        [
                            (old_x - a, y + 1.08, z),
                            (x - b, y, z),
                            (x + b, y, z),
                            (old_x + a, y + 1.08, z),
                        ],
                        c,
                    )
            old_d, old_x = d, x
            for j in range(6):
                streak(
                    x + rand(-2.44, 2.44),
                    y + rand(-0.5, 0.5),
                    0.166,
                    rand(0.21, 0.84),
                    0.045,
                    pick([turquoise, "9ad8b6", "7cbeb1"]),
                )
        for y in [-8, 5.7]:
            for i in range(18):
                u = (i - 8.5) * 0.591
                slab(
                    16.23 * s + u,
                    y,
                    0.31 + 1.28 * cos(0.29 * u),
                    0.535,
                    3.16,
                    0.28,
                    brass,
                    0,
                    pick(["b47545", "92533b"]),
                )
            for a in [-1, 1]:
                old = None
                for i in range(6):
                    u = (i - 2.5) * 1.87
                    p = V((16.23 * s + u, y + 1.46 * a, 1.44 + 1.28 * cos(0.29 * u)))
                    beam(p - Z * 1.15, p + Z * 0.21, 0.108, plum)
                    if i:
                        beam(old, p, 0.067, lemon)
                    old = p
        bake("Jungle streams " + str(s))
        waterfall(s)
    for i in range(-5, 6):
        for j in range(-10, 6):
            x, y = i * 1.945, j * 1.925
            z = rand(0.118, 0.241)
            slab(
                x,
                y,
                0.025,
                1.89,
                1.86,
                z,
                basalt,
                0,
                pick(["b6a06f", "a19e6a", "92a264", "859455"]),
            )
            if (i + j) % 3 == 0:
                streak(x, y, 0.032 + z, 0.73, 0.73, "7a885a", pi / 4)
    for i, (r, c) in enumerate(
        [
            (8.55, basalt),
            (8.28, limestone),
            (7.94, pine),
            (6.8, gilt),
            (6.43, peacock),
            (5.85, night),
            (5.16, turquoise),
            (4.93, "3f7263"),
            (3.34, night),
            (2.66, gilt),
        ]
    ):
        disk(0, -2, 0.29 + i * 0.025, r, c, 48)
    for i in range(32):
        a = tau * i / 32
        p = at(0, -2, 0.434, 7.35, a)
        streak(*p, 0.7, 0.7, turquoise if i % 2 else limestone, a + pi / 4)
        p = at(0, -2, 0.515, 4.12, a)
        streak(*p, 0.986, 0.36, "9bb18d", a)
    star(0, -2, 0.543, 3.14, 8, lemon)
    star(0, -2, 0.554, 2.73, 8, "277a6b")
    for s in [-1, 1]:
        for x, y, d in [
            (11, 8, 2.12),
            (11, -11, 1.72),
            (22, 3, 2.8),
            (23, -14, 2.57),
            (10.4, -18, 1.63),
        ]:
            carved_head(s * x, y, 0.04, d)
        for i in range(47):
            x = pick([rand(9.1, 12.21), rand(21.26, 28.21)]) * s
            y = rand(-21, 15)
            r = rand(0.71, 2.4)
            frond(x, y, 0.03, r, 6)
            if i % 2 == 1:
                orchid(x, y, 0.4 * r, r * 0.56, pick(["e24d69", "ff9b43", "f1789c"]))
    bake("The carved causeway")
    scenery((0.62, 0.81, 0.77), 33, (0, 6.33, 6.76), 86, 39, 2.61)


def publish(slug, make):
    global scene, matte, glaze
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = slug
    matte = paint("Gouache")
    glaze = paint("Starlight", 1.35)
    make()
    assert not faces
    n = 0
    for m in bpy.data.meshes:
        m.calc_loop_triangles()
        n += len(m.loop_triangles)
    print(slug, n, "triangles", flush=True)
    scene.render.filepath = "//" + slug + ".png"
    bpy.ops.wm.save_as_mainfile(
        filepath=str(HERE / (slug + ".blend")), compress=True, relative_remap=False
    )
    bpy.ops.export_scene.gltf(
        filepath=str(OUTPUT / (slug + ".glb")),
        export_format="GLB",
        export_yup=True,
        export_vertex_color="MATERIAL",
        export_animations=False,
        export_texcoords=False,
        export_cameras=False,
        export_lights=False,
    )
    if "render" in sys.argv:
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if "sun-dunes" in sys.argv:
        publish("sun-dunes", oasis)
    if "starfall" in sys.argv:
        publish("starfall", observatory)

    if "honeyvale" in sys.argv:
        publish("honeyvale", honeyvale)
    if "cloud-library" in sys.argv:
        publish("cloud-library", archives)
    if "sugar-isles" in sys.argv:
        publish("sugar-isles", sugar_isles)
    if "jungle-temple" in sys.argv:
        publish("jungle-temple", jungle)
