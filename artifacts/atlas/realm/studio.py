"""Hand-built mesh tools for the nine northern provinces. Blender 4.5."""

import json
import math
import random
import struct
from contextlib import contextmanager
from functools import lru_cache
from math import cos, pi, sin, tau
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

root = Path(__file__).resolve().parent
web = root.parents[2] / "web/public/atlas/realms"
web.mkdir(exist_ok=True, parents=True)
rng = random.Random()
pick = rng.choice
r = rng.uniform
ink = "293044"
gold = "e4a34a"
ivory = "ffedba"
timber = "643d37"
world = Matrix.Identity(4)
batches = {}
current = "Landscape"


@lru_cache(None)
def rgb(code):
    return tuple(((int(code[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4))


def tint(col, k):
    return tuple(min(1, x * k) for x in (rgb(col) if isinstance(col, str) else col))


def blend(a, b, t):
    return tuple(x * (1 - t) + y * t for x, y in zip(rgb(a), rgb(b)))


@contextmanager
def at(x=0, y=0, z=0, rot=0, scale=1, axis="Z"):
    global world
    saved = world
    world = world @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, axis)
    if scale != 1:
        world = world @ Matrix.Diagonal(
            Vector((*(scale if isinstance(scale, tuple) else [scale] * 3), 1))
        )
    try:
        yield
    finally:
        world = saved


@contextmanager
def layer(name, origin=(0, 0, 0)):
    global current
    saved = current
    current = name
    batches.setdefault(name, ([], [], [], Vector(origin)))
    try:
        yield
    finally:
        current = saved


def mesh(vertices, faces, c):
    points, polys, colors, _ = batches.setdefault(current, ([], [], [], Vector()))
    n = len(points)
    points.extend(world @ Vector(v) for v in vertices)
    for i, face in enumerate(faces):
        polys.append(tuple(n + j for j in face))
        col = c[i] if isinstance(c, list) else c
        colors.append(rgb(col) if isinstance(col, str) else col)


def flat(points, c):
    mesh(points, [tuple(range(len(points)))], c)


def slab(path, z, d, c):
    n = len(path)
    mesh(
        [(x, y, height) for height in (z, z + d) for x, y in path],
        [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
        + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)],
        c,
    )


def wall(path, y, d, c):
    # Outline points in (x,z), extrude toward +Y.
    with at(0, y + d, 0, pi / 2, axis="X"):
        slab(path, 0, d, c)


def box(x, y, z, w, d, h, c):
    a = w * 0.5
    b = d * 0.5
    slab([(x - a, y - b), (x + a, y - b), (x + a, y + b), (x - a, y + b)], z, h, c)


def rect(x, y, z, w, d, c):
    a = w * 0.5
    b = d * 0.5
    flat([(x - a, y - b, z), (x + a, y - b, z), (x + a, y + b, z), (x - a, y + b, z)], c)


def surface(a, b, c):
    n = len(a)
    mesh([*a, *b], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], c)


def circ(x, y, z, radius, n, phi=0, sy=1):
    return [
        (x + radius * cos(phi + i * tau / n), y + sy * radius * sin(phi + i * tau / n), z)
        for i in range(n)
    ]


def disk(x, y, z, radius, c, n=12, sy=1):
    flat(circ(x, y, z, radius, n, 0, sy), c)


def ring(x, y, z, radius, thick, c, n=24):
    surface(circ(x, y, z, radius, n), circ(x, y, z, radius - thick, n), c)


def profile(x, y, outline, c, n=10, phi=0):
    pts = [circ(x, y, h, a, n, phi) for a, h in outline]
    flat(pts[0][::-1], c)
    for a, b in zip(pts, pts[1:]):
        surface(a, b, c)
    flat(pts[-1], c)


def cyl(x, y, z, radius, h, c, n=10, top=None, phi=0):
    profile(x, y, [(radius, z), (radius if top is None else top, z + h)], c, n, phi)


def beam(a, b, w, c, d=None, n=4):
    global world
    axis = Vector(b) - Vector(a)
    saved = world
    world = (
        world @ Matrix.Translation(Vector(a)) @ axis.to_track_quat("Z", "Y").to_matrix().to_4x4()
    )
    if n == 4:
        box(0, 0, 0, w, d or w, axis.length, c)
    else:
        cyl(0, 0, 0, w * 0.5, axis.length, c, n)
    world = saved


def line(pts, w, c, n=4):
    for a, b in zip(pts, pts[1:]):
        beam(a, b, w, c, n=n)


def rock(x, y, z, a, b, h, c, n=6):
    # Angular, softly irregular hand-built crown.
    bottom = circ(x, y, z - 0.62 * h, a * 0.69, n, 0.15, b / a)
    middle = [(u, v, q + r(-0.16, 0.16) * h) for u, v, q in circ(x, y, z, a, n, 0.4, b / a)]
    top = circ(x + 0.11 * a, y, z + 0.68 * h, a * 0.64, n, 0.6, b / a)
    surface(bottom, middle, tint(c, 0.76))
    surface(middle, top, c)
    mesh(
        [*top, (x - 0.1 * a, y + 0.18 * b, z + h)],
        [(i, (i + 1) % n, n) for i in range(n)],
        tint(c, 1.13),
    )
    flat(bottom[::-1], tint(c, 0.68))


def radial(x, y, z, radius, n, c, ratio=0.4, phi=0):
    p = circ(x, y, z, radius, n * 2, phi)
    q = circ(x, y, z, radius * ratio, n * 2, phi)
    mesh(
        [(x, y, z), *[a if i % 2 == 0 else b for i, (a, b) in enumerate(zip(p, q))]],
        [(0, i + 1, (i + 1) % (n * 2) + 1) for i in range(2 * n)],
        c,
    )


def pine(x, y, z, h, snow=False):
    leaves = pick(
        ["34736b", "31615a", "437860", "28585b", "486f69"]
        if snow
        else ["467849", "488464", "425e47", "648951"]
    )
    cyl(x, y, z, h * 0.044, h * 0.4, timber, 6)
    for i in range(3):
        q = z + h * (0.16 + i * 0.22)
        a = h * (0.224 - 0.042 * i)
        cyl(x, y, q, a, h * 0.4, tint(leaves, 0.7 + 0.19 * i), 7, 0.017 * h, 0.23 * i)
        if snow:
            cyl(x, y, q + h * 0.045, a * 0.98, h * 0.395, "deeff5", 7, 0.016 * h, 0.23 * i)


def hills(start_y, base, palette, peaks=False):
    with layer("Far ridges"):
        for step in range(2):
            for i in range(-6, 7):
                x = i * 15 + r(-4, 4)
                y = start_y + step * 24 + r(-4, 4)
                w = r(14, 21)
                h = r(13, 36) + step * 8
                col = pick(palette)
                skirt = circ(x, y, base - 1, w, 10, 0.14)
                summit = (x + r(-w * 0.28, w * 0.28), y, h + base)
                shelf = [tuple(Vector(summit).lerp(Vector(p), r(0.37, 0.72))) for p in skirt]
                surface(skirt, shelf, col)
                mesh(
                    [*shelf, summit],
                    [(i, (i + 1) % 10, 10) for i in range(10)],
                    "f8fbfe" if peaks else col,
                )


def garland(x1, x2, y, z, dip, colors):
    n = round(abs(x2 - x1) / 1.08)
    pts = [(x1 + (x2 - x1) * i / n, y, z - dip * sin(pi * i / n)) for i in range(n + 1)]
    line(pts, 0.045, ink)
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        flat(
            [a, ((a[0] + b[0]) * 0.5, y - 0.08, (a[2] + b[2]) * 0.5 - 0.81), b],
            colors[i % len(colors)],
        )


def sunburst(x, y, z, rad, n, cols):
    for i in range(n):
        a = i * tau / n
        b = (i + 0.5) * tau / n
        ring1 = [
            (x + u * rad * cos(theta), y + u * rad * sin(theta), z)
            for u, theta in ((0.27, b), (0.52, a), (0.98, a), (0.52, b))
        ]
        flat(ring1, cols[i % len(cols)])


def placard(x, y, z, w, h, c):
    wall(
        [
            (x - w * 0.5, z),
            (x, z - 0.28 * w),
            (x + w * 0.5, z),
            (x + w * 0.5, z + h),
            (x - w * 0.5, z + h),
        ],
        y,
        0.055,
        c,
    )


def acorn(x, y, z, a, c=gold):
    profile(
        x,
        y,
        [
            (0.4 * a, z),
            (0.65 * a, z + 0.17 * a),
            (0.86 * a, z + 0.68 * a),
            (0.55 * a, z + 1.15 * a),
            (0.02 * a, z + 2.2 * a),
        ],
        c,
        7,
    )


def bake_ob(layer_data, name, material, occlusion):
    pts, polys, colors, pivot = layer_data
    if not pts:
        return None
    m = bpy.data.meshes.new(name)
    m.from_pydata([p - pivot for p in pts], [], polys)
    m.update()
    m.materials.append(material)
    attr = m.color_attributes.new(name="Gouache", type="BYTE_COLOR", domain="CORNER")
    shading = []
    # Bake broad, indigo contact occlusion from the sky into each vertex.
    # Direction vectors are shared by all vertices, preserving crisp flat tones.
    for pt in pts:
        count = 0
        origin = pt + Vector((0, 0, 0.052))
        for d in shafts:
            dist = occlusion.ray_cast(origin, d, 3.3)[3]
            if dist is not None:
                count += 1 - dist / 3.3
        shading.append(1 - 0.65 * count / len(shafts))
    for poly, col in zip(m.polygons, colors):
        for j, vi in zip(poly.loop_indices, poly.vertices):
            k = shading[vi]
            attr.data[j].color = (
                *[min(1, v * (k + (1 - k) * i * 0.13)) for i, v in enumerate(col)],
                1,
            )
    ob = bpy.data.objects.new(name, m)
    ob.location = pivot
    bpy.context.scene.collection.objects.link(ob)
    ob.select_set(True)
    return ob


shafts = [
    Vector((cos(i * tau / 7), sin(i * tau / 7), 0.68 if i % 2 else 1.2)).normalized()
    for i in range(7)
]


def build(slug, generator, ambient, sky):
    global current
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    current = "Landscape"
    batches.clear()
    rng.seed(slug)
    generator()
    mat = bpy.data.materials.new("Gouache")
    mat.use_nodes = True
    ns = mat.node_tree.nodes
    bs = ns.get("Principled BSDF")
    bs.inputs["Roughness"].default_value = 0.96
    bs.inputs["Specular IOR Level"].default_value = 0.06
    color = ns.new("ShaderNodeVertexColor")
    color.layer_name = "Gouache"
    color.location = (-285, 125)
    mat.node_tree.links.new(color.outputs[0], bs.inputs["Base Color"])
    vertices = []
    faces = []
    for ps, fs, cs, pivot in batches.values():
        assert len(fs) == len(cs)
        n = len(vertices)
        faces.extend([tuple(j + n for j in f) for f in fs])
        vertices.extend(ps)
    occlusion = BVHTree.FromPolygons(vertices, faces)
    objects = [bake_ob(data, key, mat, occlusion) for key, data in batches.items() if data[0]]
    del occlusion
    batches.clear()
    sc = bpy.context.scene
    bpy.context.view_layer.objects.active = objects[0]
    bpy.context.view_layer.update()
    out = web / (slug + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=str(out),
        use_selection=True,
        export_format="GLB",
        export_vertex_color="ACTIVE",
        export_normals=True,
        export_yup=True,
        export_animations=False,
    )
    buf = out.read_bytes()
    doc = json.loads(buf[20 : 20 + struct.unpack_from("<I", buf, 12)[0]])
    prim = [p for m in doc["meshes"] for p in m["primitives"]]
    assert all("COLOR_0" in p["attributes"] for p in prim)
    tris = sum(doc["accessors"][p["indices"]]["count"] for p in prim) // 3
    print("GEOMETRY", slug, len(buf), tris, len(prim), [o.name for o in objects], flush=True)
    for o in objects:
        o.select_set(False)
    sc.world = bpy.data.worlds.new("Light")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (*rgb(sky), 1)
    bg.inputs[1].default_value = ambient
    bpy.ops.object.light_add(type="SUN", location=(-30, -20, 55))
    lamp = bpy.context.object
    lamp.data.energy = 2.25
    lamp.data.angle = 0.06
    lamp.data.color = (1, 0.913, 0.787)
    lamp.rotation_euler = Vector((30, 20, -55)).to_track_quat("-Z", "Y").to_euler()
    sc.render.engine = "CYCLES"
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 2
    sc.cycles.samples = 4
    sc.cycles.max_bounces = 2
    sc.cycles.use_denoising = True
    sc.render.resolution_x = 1392
    sc.render.resolution_y = 856
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "Standard"

    def camera(name, angle, distance, center):
        bpy.ops.object.camera_add()
        cam = bpy.context.object
        cam.name = name
        cam.data.lens = 35
        cam.data.clip_end = 380
        a = math.radians(angle)
        cam.location = (0, center[1] - cos(a) * distance, center[2] + sin(a) * distance)
        cam.rotation_euler = (Vector(center) - cam.location).to_track_quat("-Z", "Y").to_euler()
        return cam

    sc.camera = camera("Stage", 39, 81, (0, 2, 8))
    camera("Overhead", 70, 72, (0, 0, 2))
    camera("Play", 58, 32.8, (0, -2.5, 12.8))
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.spaces.active.shading.color_type = "VERTEX"
            area.spaces.active.shading.light = "STUDIO"
    sc.render.use_stamp_filename = False
    sc.render.use_stamp_date = False
    sc.render.filepath = "//" + slug + ".png"
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "FILE_BROWSER" and space.params is not None:
                    # Clear the whole fixed-size home-directory field before saving.
                    space.params.directory = b"/" * len(space.params.directory)
                    space.params.directory = b"//"
    bpy.ops.wm.save_as_mainfile(
        filepath=str(root / (slug + ".blend")), compress=True, relative_remap=False
    )
    sc.render.filepath = str(root / (slug + ".png"))
    return sc
