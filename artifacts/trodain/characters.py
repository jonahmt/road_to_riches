"""Rebuild the four court miniatures with Blender 4.5, from the project root.

blender -b --factory-startup -t 2 --python-exit-code 1 --python artifacts/trodain/characters.py

The editable Blender master keeps hand-painted materials. For the runtime GLBs
we bake the palette to vertex colors and keep a separate tintable Owner material.
"""

import json
import math
import random
import struct
from math import cos, pi, sin
from math import radians as rad
from pathlib import Path

import bpy
from mathutils import Matrix as M
from mathutils import Vector as V

root = Path("artifacts/trodain").resolve()
web = Path("web/public/trodain").resolve()
random.seed(34)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
rnd = random.uniform
paint = "Owner"
ink = "Ink"
white = "Limestone"
navy = "Midnight"
swatch = {
    paint: "939393",
    white: "f8e9ca",
    navy: "23304e",
    ink: "11162c",
    "Chalk": "fffee8",
    "Ginger": "cc6322",
    "Sun": "ffae19",
    "Butter": "fff08a",
    "Honey": "ffd33f",
    "Steel": "8aafcd",
    "Silk": "c8e2ed",
    "Umber": "7b4937",
    "Boot": "402c3e",
    "Apricot": "ebaa71",
    "Peach": "ffca98",
    "Chin": "723629",
    "Copper": "a8492c",
    "Velvet": "622944",
    "Rust": "993c48",
    "Turquoise": "68d8c7",
    "Rose": "ec7f79",
    "Aqua": "32bccf",
}


# Shared palette and explicit polygon-mesh primitives.
def col(c):
    return tuple(((int(c[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in [0, 2, 4]) + (1,)


def material(name, c, wash=True):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = col(c)
    n = m.node_tree.nodes
    link = m.node_tree.links.new
    bs = n.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = col(c)
    bs.inputs["Roughness"].default_value = 0.94
    bs.inputs["Specular IOR Level"].default_value = 0.05
    if wash and name != ink:

        def node(typ, x, y):
            t = n.new("ShaderNode" + typ)
            t.location = (x, y)
            return t

        tc = node("TexCoord", -1250, 0)
        prev = None
        if name == paint:
            info = node("ObjectInfo", -920, 285)
            info.label = "Color per shop"
            prev = info.outputs["Color"]
        for i, (scale, a, b) in enumerate([(2.9, 0.63, 1.22), (77, 0.56, 1.22)]):
            y = -i * 380
            tex = node("TexNoise", -1010, y)
            tex.inputs["Scale"].default_value = scale
            tex.inputs["Detail"].default_value = 2
            link(tc.outputs["Object"], tex.inputs[0])
            ramp = node("ValToRGB", -763, y)
            link(tex.outputs[0], ramp.inputs[0])
            for e, p, k in zip(ramp.color_ramp.elements, [0.31, 0.69], [a, b]):
                e.position = p
                e.color = (k, k, k, 1)
            mix = node("MixRGB", -460 + i * 188, y)
            mix.blend_type = "MULTIPLY"
            mix.inputs[0].default_value = 1
            if prev:
                link(prev, mix.inputs[1])
            else:
                mix.inputs[1].default_value = col(c)
            link(ramp.outputs[0], mix.inputs[2])
            prev = mix.outputs[0]
        link(prev, bs.inputs[0])
    return m


def add(points, faces, c):
    start = len(vs)
    vs.extend(points)
    fs.extend([tuple(start + j for j in face) for face in faces])
    cs.extend([c] * len(faces))


def rings(rows, c):
    n = len(rows[0])
    verts = sum(rows, [])
    m = len(verts)
    faces = [list(reversed(range(n))), list(range(m - n, m))]
    for i in range(0, m - n, n):
        for j in range(n):
            k = (j + 1) % n
            faces.append((i + j, i + k, i + n + k, i + n + j))
    add(verts, faces, c)


def pen(p, q, r=0.019):
    p = V(p)
    q = V(q)
    ax = (q - p).normalized()
    mat = ax.to_track_quat("Z", "Y").to_matrix()
    p -= ax * rnd(0, 0.028)
    q += ax * rnd(0, 0.024)

    def tri(center, w):
        return [center + mat @ V((w * cos(a), w * sin(a), 0)) for a in [0, 2 * pi / 3, 4 * pi / 3]]

    rows = [tri(p, r * rnd(0.84, 1.26))]
    if (p - q).length > 1.25:
        rows.append(
            tri((p + q) * 0.5 + V([rnd(-0.014, 0.014) for i in range(3)]), r * rnd(0.79, 1.29))
        )
    rows.append(tri(q, r * rnd(0.84, 1.26)))
    rings(rows, ink)


def loop(row, r=0.019):
    for p, q in zip(row, row[1:] + row[:1]):
        pen(p, q, r)


def rect(x, y, z, w, d):
    return [(x + i * w / 2, y + j * d / 2, z) for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]


def block(x, y, z, w, d, h, c=paint, edge=False, top=None):
    low = rect(x, y, z, w, d)
    high = rect(x, y, z + h, *(top or (w, d)))
    rings([low, high], c)
    if edge:
        for p, q in zip(low, high):
            pen(p, q, 0.024)
        loop(high, 0.022)


def quad(v, c, line=0):
    add(v, [(0, 1, 2, 3)], c)
    if line:
        loop(v, line)


def setup(name, tilt, width, height, span, target, samples=7):
    sc = bpy.data.scenes.new(name)
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = True
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 2
    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.exposure = -0.682
    sc.world = world
    studio = bpy.data.collections.new("Studio · " + name)
    sc.collection.children.link(studio)

    def put(k, data, p):
        ob = bpy.data.objects.new(k, data)
        studio.objects.link(ob)
        ob.location = p
        return ob

    cam = bpy.data.cameras.new(name)
    cam.type = "ORTHO"
    cam.ortho_scale = span
    direction = V((0, -cos(rad(tilt)), sin(rad(tilt))))
    sc.camera = put(name, cam, V(target) + direction * 55)
    sc.camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    for d, power, h in [
        ((-4, -5, 8), 2.35, "fff3df"),
        ((6, -1, 5), 0.699, "c4ddff"),
        ((1, 5, 8), 1.179, "fff8f2"),
    ]:
        data = bpy.data.lights.new("Daylight", "SUN")
        data.angle = 0.361
        data.energy = power
        data.color = col(h)[:3]
        ob = put("Daylight", data, d)
        ob.rotation_euler = (-V(d)).to_track_quat("-Z", "Y").to_euler()
    plane = bpy.data.meshes.new("Backdrop")
    plane.from_pydata(rect(0, 0, -0.009, 135, 135), [], [(0, 1, 2, 3)])
    plane.materials.append(backdrop)
    put("Backdrop", plane, (0, 0, 0))
    sc.render.filepath = "//" + name + ".png"
    return sc


mats = {k: material(k, v) for k, v in swatch.items()}

world = bpy.data.worlds.new("Daylight")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = col("e9efff")
bg.inputs[1].default_value = 0.98
backdrop = material("Slate blue", "304860", False)
old = bpy.context.scene
sc = setup("The Royal Party", 34, 1232, 448, 6.85, (0, 0, 0.936), 5)
sc.render.threads = 2
sc.view_settings.exposure = -0.5
bpy.context.window.scene = sc
bpy.data.scenes.remove(old)


def latent(x, y, z, rx, ry, profile, c, n=16):
    rings(
        [
            [
                (
                    x + rx * r * cos((i + 0.5) * 2 * pi / n),
                    y + ry * r * sin((i + 0.5) * 2 * pi / n),
                    z + h,
                )
                for i in range(n)
            ]
            for h, r in profile
        ],
        c,
    )


def puck(x, y, z, r, h, c, n=16):
    latent(x, y, z, r, r, [(0, 1), (h, 1)], c, n)


def orb(x, y, z, rx, ry, rz, c, n=12):
    latent(
        x,
        y,
        z,
        rx,
        ry,
        [
            (rz * h, r)
            for h, r in [
                (-0.98, 0.2),
                (-0.68, 0.743),
                (-0.09, 1),
                (0.48, 0.879),
                (0.86, 0.52),
                (0.99, 0.16),
            ]
        ],
        c,
        n,
    )


def extrude(shape, fn, levels, c):
    if sum(shape[j - 1][0] * y - x * shape[j - 1][1] for j, (x, y) in enumerate(shape)) < 0:
        shape = list(reversed(shape))
    rings([[fn(r * x, r * y, t) for x, y in shape] for r, t in levels], c)


def turn(start, a, b=0, h=0):
    mat = M.Rotation(rad(b), 3, "Z") @ M.Rotation(rad(a), 3, "X")
    vs[start:] = [mat @ V(v) + V((0, 0, h)) for v in vs[start:]]


def bead(x, y, z, r, c, n=8):
    orb(x, y, z, r, r, r, c, n)


def jewel(x, y, z, w, h, c):
    a = [(x - w, y, z), (x, y, z - h), (x + w, y, z), (x, y, z + h)]
    add(a + [(x, y - 0.064, z)], [(i, (i + 1) % 4, 4) for i in range(4)], c)
    loop(a, 0.011)


def eyes(y, z, dx=0.188):
    for s in [-1, 1]:
        orb(dx * s, y, z, 0.055, 0.031, 0.098, ink, 10)
        orb(dx * s - 0.016, y - 0.029, z + 0.04, 0.018, 0.012, 0.023, "Chalk", 6)


def crown(x, y, z, r, height, c, jewelry):
    # Hammered band, indented star-shaped rim, individual crown points.
    latent(x, y, z, r, r, [(0, 0.92), (0.043, 1), (0.077, 1.015)], "Ginger", 16)
    n = 16

    def row(d, h, peaks=0):
        return [
            (
                x + (d + peaks * (i % 2 == 0) * 0.24) * sin(i * pi / 8),
                y - (d + peaks * (i % 2 == 0) * 0.24) * cos(i * pi / 8),
                z + h + peaks * (i % 2 == 0),
            )
            for i in range(n)
        ]

    low = row(r, 0.045)
    top = row(r * 1.032, height * 0.5, height * 0.5)
    inner = row(r * 0.876, height * 0.5, height * 0.5)
    for i in range(n):
        j = (i + 1) % n
        quad([low[i], low[j], top[j], top[i]], c)
        quad([top[i], top[j], inner[j], inner[i]], "Butter")
        quad([inner[i], inner[j], low[j], low[i]], "Ginger")
    loop(low, 0.013)
    loop(top, 0.009)
    for i in range(0, n, 2):
        bead(*top[i], 0.023, "Honey", 5)
    jewel(0, -r * 1.083, z + height * 0.376, r * 0.186, height * 0.261, jewelry)


def human(princess):
    skin = "Peach" if princess else "Apricot"
    if princess:
        latent(
            0,
            0,
            0.01,
            0.484,
            0.433,
            [(0, 0.925), (0.054, 1), (0.136, 0.956), (0.392, 0.572), (0.486, 0.473)],
            paint,
            14,
        )
        latent(0, 0, 0.053, 0.489, 0.436, [(0, 1), (0.048, 0.995)], "Honey", 14)
        for s in [-1, 1]:
            pen((s * 0.182, -0.401, 0.11), (s * 0.071, -0.22, 0.464), 0.014)
    else:
        for s in [-1, 1]:
            latent(
                s * 0.153,
                -0.037,
                0,
                0.143,
                0.2,
                [(0, 0.933), (0.072, 1), (0.202, 0.856)],
                "Boot",
                10,
            )
        latent(0, 0.119, 0.085, 0.486, 0.259, [(0, 1), (0.54, 0.946), (0.65, 0.43)], paint, 12)
        latent(0, 0, 0.161, 0.337, 0.263, [(0, 1), (0.33, 0.767)], navy, 12)
    latent(
        0, 0, 0.361, 0.29, 0.256, [(0, 0.84), (0.084, 0.906), (0.218, 1), (0.344, 0.826)], paint, 12
    )
    latent(0, 0, 0.353, 0.302, 0.246, [(0, 0.924), (0.066, 0.921)], "Honey", 12)
    for s in [-1, 1]:
        orb(s * 0.35, -0.024, 0.528, 0.137, 0.16, 0.164, "Chalk" if princess else paint, 9)
        orb(s * 0.343, -0.121, 0.373, 0.11, 0.116, 0.121, skin, 8)
        if not princess:
            orb(s * 0.286, -0.102, 0.634, 0.192, 0.192, 0.11, white, 9)
    if not princess:
        puck(-0.468, -0.137, 0.105, 0.036, 0.834, "Honey", 8)
        bead(-0.468, -0.137, 0.911, 0.122, "Honey")
        jewel(-0.468, -0.239, 0.916, 0.065, 0.089, paint)
    orb(0, -0.262, 0.58, 0.091, 0.06, 0.115, "Sun", 8)
    jewel(0, -0.311, 0.58, 0.056, 0.082, "Aqua" if princess else paint)
    b = len(vs)
    if princess:
        orb(0, 0.094, -0.055, 0.496, 0.47, 0.511, "Velvet", 14)
        for s in [-1, 1]:
            hair = [
                (0.383, -0.051, -0.084, 0.138),
                (0.443, 0.003, -0.374, 0.141),
                (0.489, -0.082, -0.576, 0.079),
                (0.36, -0.134, -0.644, 0.013),
            ]
            rings(
                [
                    [(x * s + r * cos(i * pi / 5), y + r * sin(i * pi / 5), z) for i in range(10)]
                    for x, y, z, r in hair[::-1]
                ],
                "Rust",
            )
    else:
        latent(
            0,
            -0.014,
            0,
            0.47,
            0.433,
            [
                (-0.526, 0.13),
                (-0.402, 0.62),
                (-0.276, 0.94),
                (-0.115, 1),
                (0.19, 0.984),
                (0.31, 0.628),
            ],
            "Chin",
            14,
        )
    latent(
        0,
        -0.071,
        0,
        0.448,
        0.427,
        [
            (-0.317, 0.314),
            (-0.254, 0.707),
            (-0.135, 0.96),
            (0.017, 1),
            (0.123, 0.986),
            (0.289, 0.88),
            (0.391, 0.576),
        ],
        skin,
        16,
    )
    eyes(-0.456, 0.034)
    for s in [-1, 1]:
        bead(0.421 * s, -0.094, -0.034, 0.087, skin)
        if princess:
            jewel(0.444 * s, -0.215, -0.146, 0.056, 0.096, "Aqua")
            orb(s * 0.258, -0.417, -0.058, 0.062, 0.016, 0.033, "Rose", 6)
            pen((s * 0.207, -0.472, 0.071), (s * 0.259, -0.468, 0.107), 0.018)
        else:
            pen((s * 0.128, -0.473, 0.136), (s * 0.268, -0.419, 0.16), 0.029)
            # Twin curled moustache locks.
            orb(s * 0.121, -0.49, -0.126, 0.156, 0.074, 0.084, "Copper", 9)
            extrude(
                [
                    (s * 0.113, -0.115),
                    (s * 0.225, -0.207),
                    (s * 0.325, -0.162),
                    (s * 0.347, -0.081),
                    (s * 0.294, -0.113),
                    (s * 0.2, -0.074),
                ],
                lambda x, z, t: (x, -0.474 - t, z),
                [(1, -0.031), (1, 0.045)],
                "Copper",
            )
    if princess:
        for s in [-1, 1]:
            pen((0, -0.475, -0.132), (s * 0.061, -0.469, -0.109), 0.017)
        orb(0, 0.007, 0.221, 0.505, 0.459, 0.289, "Rust", 14)
        for s in [-1, 1]:
            t = len(vs)
            orb(0.22 * s, -0.368, 0.282, 0.271, 0.124, 0.127, "Rust", 10)
            mat = M.Rotation(rad(18 * s), 3, "Y")
            vs[t:] = [
                mat @ (V(v) - V((0.22 * s, -0.368, 0.282))) + V((0.22 * s, -0.368, 0.282))
                for v in vs[t:]
            ]
        crown(0, 0, 0.396, 0.257, 0.263, paint, "Aqua")
    else:
        orb(0, -0.5, -0.046, 0.084, 0.064, 0.068, skin, 9)
        orb(0, 0.015, 0.292, 0.364, 0.356, 0.238, paint, 12)
        crown(0, 0, 0.21, 0.455, 0.381, "Honey", paint)
    turn(b, -31, h=1.086)


def dragon():
    for s in [-1, 1]:
        latent(
            s * 0.205,
            -0.069,
            0,
            0.166,
            0.242,
            [(0, 0.89), (0.066, 1), (0.149, 0.952), (0.239, 0.585)],
            paint,
            10,
        )
        for j in [-1, 1]:
            orb(0.209 * s + 0.054 * j, -0.285, 0.079, 0.043, 0.061, 0.055, "Butter", 6)
        wing = [
            (0.185, 0.333),
            (0.313, 0.866),
            (0.644, 1.069),
            (0.596, 0.779),
            (0.654, 0.586),
            (0.489, 0.624),
            (0.49, 0.447),
            (0.343, 0.539),
        ]
        extrude(
            [(x * s, z) for x, z in wing],
            lambda x, z, t: (x, 0.279 - t, z),
            [(1, -0.041), (1, 0.016)],
            "Turquoise",
        )
        loop([(x * s, 0.259, z) for x, z in wing], 0.018)
        pen((0.253 * s, 0.459, 0.463), (0.604 * s, 0.26, 0.778), 0.016)
    orb(0, 0.047, 0.474, 0.388, 0.331, 0.47, paint, 14)
    orb(0, -0.151, 0.437, 0.287, 0.195, 0.345, "Butter", 10)
    for z in [0.337, 0.459]:
        pen((-0.194, -0.311, z), (0, -0.351, z - 0.023), 0.013)
        pen((0.194, -0.311, z), (0, -0.351, z - 0.023), 0.013)
    for s in [-1, 1]:
        orb(s * 0.334, -0.115, 0.493, 0.121, 0.162, 0.204, paint, 9)
    b = len(vs)
    for s in [-1, 1]:
        # Swept horns and side fins.
        rings(
            [
                [(s * x + r * cos(i * pi / 4), y + r * sin(i * pi / 4), z) for i in range(8)]
                for x, y, z, r in [
                    (0.302, 0.047, 0.236, 0.145),
                    (0.404, 0.096, 0.399, 0.105),
                    (0.486, 0.155, 0.574, 0.067),
                    (0.481, 0.203, 0.737, 0.009),
                ]
            ],
            "Honey",
        )
        fin = [(0.404, 0.073), (0.673, 0.202), (0.636, 0.043), (0.476, -0.124)]
        extrude(
            [(x * s, z) for x, z in fin],
            lambda x, z, t: (x, -0.1 - t, z),
            [(1, -0.088), (1, 0.069)],
            "Turquoise",
        )
        loop([(x * s, -0.171, z) for x, z in fin], 0.015)
    latent(
        0,
        0,
        0,
        0.531,
        0.472,
        [
            (-0.36, 0.36),
            (-0.207, 0.867),
            (-0.036, 1),
            (0.139, 0.988),
            (0.286, 0.838),
            (0.422, 0.49),
            (0.465, 0.137),
        ],
        paint,
        14,
    )
    latent(
        0,
        -0.283,
        -0.214,
        0.32,
        0.302,
        [(-0.179, 0.44), (-0.114, 0.861), (-0.031, 0.992), (0.031, 1)],
        "Butter",
        12,
    )
    latent(0, -0.361, -0.152, 0.374, 0.312, [(-0.101, 0.821), (-0.054, 1)], ink, 12)
    orb(0, -0.371, -0.108, 0.379, 0.316, 0.135, "Turquoise", 12)
    eyes(-0.457, 0.113, 0.221)
    for s in [-1, 1]:
        pen((s * 0.132, -0.458, 0.194), (s * 0.305, -0.358, 0.244), 0.029)
        orb(s * 0.159, -0.616, -0.058, 0.034, 0.017, 0.039, ink, 7)
    jewel(0, -0.368, 0.275, 0.084, 0.134, "Honey")
    turn(b, -30, h=1.056)


def king():
    human(False)


def princess():
    human(True)


def knight():
    # Traveling knight. Chunky boots, cape, tunic, oversized casque and flowing crest.
    for s in [-1, 1]:
        latent(
            s * 0.177,
            -0.052,
            0,
            0.163,
            0.229,
            [(0, 0.933), (0.066, 1), (0.139, 0.952), (0.214, 0.676)],
            "Boot",
            10,
        )
    latent(0, 0.158, 0.114, 0.472, 0.212, [(0, 1), (0.456, 0.743), (0.648, 0.45)], paint, 12)
    latent(
        0, 0, 0.125, 0.347, 0.279, [(0, 1), (0.307, 0.838), (0.527, 0.89), (0.599, 0.556)], paint
    )
    latent(0, 0, 0.293, 0.326, 0.268, [(0, 1), (0.083, 0.97)], "Umber")
    block(0, -0.254, 0.289, 0.114, 0.042, 0.11, "Honey")
    for s in [-1, 1]:
        orb(s * 0.359, -0.022, 0.471, 0.122, 0.133, 0.198, navy, 10)
        orb(s * 0.392, -0.119, 0.349, 0.141, 0.15, 0.142, "Steel", 10)
        orb(s * 0.366, -0.002, 0.571, 0.153, 0.178, 0.114, "Silk", 10)
    latent(0, 0, 0.541, 0.375, 0.32, [(0, 0.879), (0.091, 1), (0.197, 0.864)], paint)
    orb(0, -0.308, 0.623, 0.059, 0.054, 0.059, "Sun", 8)
    # Visor raised towards the player and top-down camera.
    b = len(vs)
    latent(
        0,
        0,
        0,
        0.525,
        0.464,
        [
            (-0.36, 0.661),
            (-0.233, 0.935),
            (-0.077, 1),
            (0.199, 0.976),
            (0.312, 0.86),
            (0.414, 0.597),
            (0.476, 0.24),
        ],
        "Steel",
        20,
    )
    for s in [-1, 1]:
        orb(0.491 * s, 0, -0.047, 0.092, 0.145, 0.154, navy, 10)
        orb(0.542 * s, -0.012, -0.046, 0.059, 0.102, 0.104, "Honey", 10)

    def panel(rx, ry, bot, top, c):
        def pos(a, z):
            return (rx * sin(a), -ry * cos(a), z)

        for j in range(12):
            a, t = [(v - 6) * 0.184 for v in (j, j + 1)]
            quad(
                [
                    pos(a, bot + 0.075 * abs(a)),
                    pos(t, bot + 0.075 * abs(t)),
                    pos(t, top - 0.048 * abs(t)),
                    pos(a, top - 0.048 * abs(a)),
                ],
                c,
            )

    panel(0.546, 0.488, -0.276, 0.187, ink)
    panel(0.564, 0.501, 0.124, 0.205, "Silk")
    for s in [-1, 1]:
        orb(s * 0.171, -0.464, -0.055, 0.047, 0.03, 0.099, "Chalk", 10)
    latent(
        0,
        0,
        0.187,
        0.524,
        0.474,
        [(0, 1), (0.045, 0.972), (0.177, 0.726), (0.245, 0.491), (0.289, 0.185)],
        "Silk",
        20,
    )
    latent(0, 0, 0.171, 0.542, 0.496, [(0, 1), (0.057, 0.985)], navy, 20)
    for i in [-1, 1]:
        a = i * 0.098
        pen((a, -0.473, 0.221), (a, -0.246, 0.435), 0.009)
    block(0, -0.477, 0.129, 0.121, 0.087, 0.098, "Honey")
    turn(b, -30, h=1.026)
    puck(0, 0.17, 1.451, 0.117, 0.112, "Sun", 10)
    p = [
        (-0.057, 1.519),
        (-0.124, 1.692),
        (-0.054, 1.802),
        (0.081, 1.872),
        (0.306, 1.847),
        (0.527, 1.713),
        (0.391, 1.716),
        (0.471, 1.628),
        (0.305, 1.679),
        (0.339, 1.617),
        (0.134, 1.697),
        (0.049, 1.529),
    ]
    extrude(p, lambda x, z, t: (x, 0.126 - t, z), [(1, -0.099), (1, 0.121)], paint)
    loop([(x, 0.005, z) for x, z in p], 0.009)
    pen((0, 0.002, 1.535), (0.061, 0.002, 1.748), 0.012)
    pen((0.061, 0.002, 1.748), (0.351, 0.002, 1.766), 0.011)


obs = []
for i, build in enumerate([dragon, king, princess, knight]):
    key = build.__name__
    x = (i - 1.5) * 1.7
    vs = []
    fs = []
    cs = []
    build()
    lo, hi = [V([f(v[i] for v in vs) for i in range(3)]) for f in (min, max)]
    origin = V(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    radius = max(math.hypot(v[0] - origin.x, v[1] - origin.y) for v in vs)
    # Stay inside each visitor's slot even during a full turn.
    factor = min(1.9 / (hi.z - lo.z), 0.666 / radius)
    mesh = bpy.data.meshes.new(key)
    mesh.from_pydata([(V(v) - origin) * factor for v in vs], [], fs)
    assert not mesh.validate(verbose=True)
    assert len(mesh.loop_triangles) < 4000
    mesh.update()
    used = list(dict.fromkeys(cs))
    for k in used:
        mesh.materials.append(mats[k])
    for f, c in zip(mesh.polygons, cs):
        f.material_index = used.index(c)
    ob = bpy.data.objects.new(key, mesh)
    ob.location = (x, 0, 0)
    ob.color = col(["377bdc", "de4044", "f9b625", "26aa67"][i])
    sc.collection.objects.link(ob)
    obs.append(ob)
    print("MODEL", key, (hi - lo) * factor, radius * factor, len(mesh.loop_triangles), flush=True)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            sp = area.spaces.active
            sp.region_3d.view_perspective = "CAMERA"
            sp.overlay.show_overlays = False
            sp.shading.color_type = "MATERIAL"
sc.render.filepath = "//characters.png"
bpy.ops.wm.save_as_mainfile(filepath=str(root / "characters.blend"), compress=True)
bpy.ops.object.select_all(action="DESELECT")
mats[paint].name = "Owner shader"


def pbr(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    shader = m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (1, 1, 1, 1)
    shader.inputs["Roughness"].default_value = 0.92
    m.use_backface_culling = False
    return m


fixed = pbr("Fixed")
own = pbr("Owner")
for ob in obs:
    q = ob.copy()
    q.data = ob.data.copy()
    sc.collection.objects.link(q)
    m = q.data
    attr = m.color_attributes.new(name="Wash", type="BYTE_COLOR", domain="CORNER")
    face = []
    for f in m.polygons:
        mat = m.materials[f.material_index]
        owner = mat == mats[paint]
        face.append(int(owner))
        for j in f.loop_indices:
            rgb = mat.diffuse_color
            pt = m.vertices[m.loops[j].vertex_index].co
            k = (
                0.968
                + 0.036 * sin(pt.x * 4.316 + pt.z * 2.66)
                + 0.023 * sin(pt.y * 12 + pt.z * 19 + pt.x * 6)
            )
            attr.data[j].color = (1, 1, 1, 1) if owner else tuple(v * k for v in rgb[:3]) + (1,)
    m.materials.clear()
    m.materials.append(fixed)
    m.materials.append(own)
    for f, i in zip(m.polygons, face):
        f.material_index = i
    q.location = (0, 0, 0)
    q.select_set(True)
    bpy.context.view_layer.objects.active = q
    bpy.context.view_layer.update()
    path = web / (ob.name + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=str(path),
        use_selection=True,
        export_format="GLB",
        export_vertex_color="ACTIVE",
        export_all_vertex_colors=True,
        export_normals=True,
        export_yup=True,
        export_animations=False,
    )
    q.select_set(False)
    q.hide_render = True
    buf = path.read_bytes()
    doc = json.loads(buf[20 : 20 + struct.unpack_from("<I", buf, 12)[0]])
    assert len(doc["nodes"]) == len(doc["meshes"]) == 1
    assert {t["name"] for t in doc["materials"]} == ({"Fixed", "Owner"})
    prim = doc["meshes"][0]["primitives"]
    assert all("COLOR_0" in p["attributes"] for p in prim)
    assert sum(doc["accessors"][p["indices"]]["count"] for p in prim) == 3 * len(m.loop_triangles)
    pos = [doc["accessors"][p["attributes"]["POSITION"]] for p in prim]
    assert abs(min(a["min"][1] for a in pos)) < 1e-5
    for j in (0, 2):
        assert abs(min(a["min"][j] for a in pos) + max(a["max"][j] for a in pos)) < 1e-5
    print("VERIFIED", path, flush=True)

sc.render.filepath = str(root / "characters.png")
bpy.ops.render.render(write_still=True)
