"""Blender 4.5 polygon miniatures for the floating game board.

Run at the project root. After --, "draft" writes a small proof under .runtime
without changing the published models or master. See design/atlas_pieces.md.
"""

import json
import struct
import sys
from contextlib import contextmanager
from math import atan2, cos, hypot, pi, radians, sin
from pathlib import Path
from random import Random

import bpy
from mathutils import Euler
from mathutils import Matrix as M
from mathutils import Vector as V

draft = "draft" in sys.argv
plates = "plates" in sys.argv
master_only = "master" in sys.argv
family = next((name for name in ("curios", "vehicles", "dice") if name in sys.argv), "cabinet")
pitch = 26 if draft and "low" in sys.argv else 82 if draft and "top" in sys.argv else 58
if family == "dice" and pitch == 58:
    pitch = 34
root = Path("artifacts/atlas/pieces").resolve()
web = Path("web/public/atlas/pieces").resolve()
web.mkdir(parents=True, exist_ok=True)
lab = Path(".runtime/piece-review").resolve()
lab.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0

# All forms including the outlines are real meshes. The master has separate
# artist swatches, the runtime has one painted material and optional tints.
ink = "12182e"
night = "253657"
shadow = "34405a"
iron = "8ca2b9"
silver = "c2d6e7"
ice = "f6ffff"
chalk = "fff2d5"
stone = "d5b896"
earth = "895344"
mahogany = "502b37"
wood = "d68244"
honey = "fac273"
orange = "e98729"
gold = "ffbf30"
sun = "ffdf63"
lemon = "fff2a5"
rose = "ef4752"
red = "a32846"
plum = "6b2755"
jade = "22ac85"
pine = "156058"
sea = "62d6a1"
mint = "abfbe3"
blue = "367ed3"
violet = "884495"
owner = "Owner"
portal = "Portal"
glass = "Glass"
sky, pink, yellow, leaf = "56cfff", "ff6aae", "ffd84d", "74df67"
swatch = {owner: "99a4b0", portal: sky, glass: "77e3ff"}
suits = dict(spade=sky, heart=pink, diamond=yellow, club=leaf)
rng = Random(4532)
tau = 2 * pi


def linear(c):
    s = swatch.get(c, c)
    a = [int(s[i : i + 2], 16) / 255 for i in [0, 2, 4]]
    return tuple(v / 12.92 if v < 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in a) + (1.0,)


def enamel(m):
    m.surface_render_method = "BLENDED"
    m.use_backface_culling = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Alpha"].default_value = 0.18
    bs.inputs["Roughness"].default_value = 0.38


def mat(c):
    if c in palette:
        return palette[c]
    m = bpy.data.materials.new(c)
    m.diffuse_color = linear(c)
    m.use_nodes = True
    n = m.node_tree.nodes
    link = m.node_tree.links.new
    bs = n.get("Principled BSDF")
    bs.inputs["Roughness"].default_value = 0.97
    bs.inputs["Specular IOR Level"].default_value = 0.06
    bs.inputs[0].default_value = linear(c)
    if c == glass:
        enamel(m)
    elif c not in (ink, "284366"):
        uv = n.new("ShaderNodeTexCoord")
        uv.location = (-1350, 100)
        prev = None
        if c == owner:
            op = n.new("ShaderNodeObjectInfo")
            op.location = (-960, 400)
            prev = op.outputs["Color"]
        for i, (scale, low, high) in enumerate(((3, 0.67, 1.22), (92, 0.60, 1.15))):
            tex = n.new("ShaderNodeTexNoise")
            tex.inputs["Scale"].default_value = scale
            tex.inputs["Detail"].default_value = 2.0
            tex.location = (-1140, -370 * i)
            link(uv.outputs["Object"], tex.inputs["Vector"])
            ramp = n.new("ShaderNodeValToRGB")
            ramp.location = (-900, -370 * i)
            for e, x, v in zip(ramp.color_ramp.elements, (0.3, 0.7), (low, high)):
                e.position = x
                e.color = (v, v, v, 1)
            link(tex.outputs["Fac"], ramp.inputs[0])
            mix = n.new("ShaderNodeMixRGB")
            mix.location = (-605 + 210 * i, -180 * i)
            mix.blend_type = "MULTIPLY"
            mix.inputs[0].default_value = 1.0
            if prev:
                link(prev, mix.inputs[1])
            else:
                mix.inputs[1].default_value = linear(c)
            link(ramp.outputs[0], mix.inputs[2])
            prev = mix.outputs[0]
        link(prev, bs.inputs[0])
    palette[c] = m
    return m


@contextmanager
def at(x=0, y=0, z=0, rx=0, ry=0, rz=0, s=1):
    global transform
    old = transform
    rot = Euler(tuple(map(radians, (rx, ry, rz)))).to_matrix().to_4x4()
    transform = old @ M.Translation((x, y, z)) @ rot @ M.Scale(s, 4)
    try:
        yield
    finally:
        transform = old


def mesh(v, f, c):
    start = len(vertices)
    vertices.extend(transform @ V(p) for p in v)
    faces.extend(tuple(start + j for j in inds) for inds in f)
    colors.extend([c] * len(f) if isinstance(c, str) else c)


def loft(rows, c, caps=True):
    n = len(rows[0])
    pts = sum(rows, [])
    f = []
    for k in range(0, len(pts) - n, n):
        for j in range(n):
            a, b = k + j, k + (j + 1) % n
            f.append((a, b, b + n, a + n))
    if caps:
        f.extend([tuple(reversed(range(n))), tuple(range(len(pts) - n, len(pts)))])
    mesh(pts, f, c)


def rect(w, d, z=0):
    return [(i * w / 2, j * d / 2, z) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def circle(x, y, z, r, n=12, phase=0):
    return [
        (x + r * cos(tau * i / n + phase), y + r * sin(tau * i / n + phase), z) for i in range(n)
    ]


def rod(a, b, r, c, n=8, r2=None):
    p, q = V(a), V(b)
    R = (q - p).to_track_quat("Z", "Y").to_matrix()
    loft(
        [
            [center + R @ V(pt) for pt in circle(0, 0, 0, radius, n)]
            for center, radius in ((p, r), (q, r2 or r))
        ],
        c,
    )


def stroke(pts, w=0.018, c=ink, closed=False):
    # Vary the nib and overshoot each join to break up ruler-straight edges.
    for a, b in zip(pts, pts[1:] + pts[: int(closed)]):
        p, q = V(a), V(b)
        tip = (q - p).normalized() * w * 0.48
        rod(p - tip, q + tip, w * rng.uniform(0.90, 1.19), c, 4, w * rng.uniform(0.76, 1.05))


def box(x, y, z, w, d, h, c, top=None, edge=0):
    with at(x, y, z):
        lo = rect(w, d)
        hi = rect(*(top or (w, d)), h)
        loft([lo, hi], c)
        if edge:
            stroke(hi, edge, closed=True)
            stroke(lo[:2], edge)
            for a, b in zip(lo[:2], hi[:2]):
                stroke([a, b], edge)


def wheel(x, y, z, r, d, c, n=16):
    lathe(x, y, z, [(0, r), (d, r)], c, n)


def lathe(x, y, z, profile, c, n=16, phase=0):
    loft([circle(x, y, z + h, r, n, phase) for h, r in profile], c)


def gem(x, y, z, w, d, h, c, n=8):
    loft(
        [
            [
                (x + w * rr * cos(tau * i / n), y + d * rr * sin(tau * i / n), z + h * zz)
                for i in range(n)
            ]
            for rr, zz in ((0.23, -0.95), (0.82, -0.62), (1, 0), (0.82, 0.62), (0.23, 0.95))
        ],
        c,
    )


def winding(poly):
    if sum(x * Y - y * X for (x, y), (X, Y) in zip(poly, poly[1:] + poly[:1])) < 0:
        return list(reversed(poly))
    return poly


def relief(poly, z, h, c):
    loft([[(x, y, a) for x, y in winding(poly)] for a in (z, z + h)], c)


def scale(poly, k):
    return [(x * k, y * k) for x, y in poly]


def emblem(poly, c, rim=ink, ratio=1.13, h=0.054):
    relief(scale(poly, ratio), 0, h * 0.60, rim)
    relief(poly, h * 0.595, h * 0.5, c)


def rounded(w, d, r):
    return [
        (
            i * (w / 2 - r) + r * cos(pi * (k / 2 + j / 6)),
            q * (d / 2 - r) + r * sin(pi * (k / 2 + j / 6)),
        )
        for k, (i, q) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)))
        for j in range(4)
    ]


def star(n=5, r=0.382):
    return [(sin(pi * j / n) * s, cos(pi * j / n) * s) for j, s in enumerate([1, r] * n)]


def badge(n=5, c=gold, other=orange):
    poly = winding(star(n))
    relief(scale(poly, 1.045), -0.12, 0.13, ink)
    for i, ((x, y), (a, b)) in enumerate(zip(poly, poly[1:] + poly[:1])):
        mesh([(x, y, 0.018), (a, b, 0.018), (0, 0, 0.31)], [(0, 1, 2)], c if i % 2 else other)


def coin(x, y, z, r, stamp=True):
    with at(x, y, z, s=r):
        lathe(0, 0, 0, [(-0.24, 0.96), (-0.22, 1), (-0.03, 1), (0, 0.94)], orange, 18)
        wheel(0, 0, -0.03, 0.96, 0.07, sun, 18)
        wheel(0, 0, 0.033, 0.78, 0.022, gold, 18)
        if stamp:
            box(0, 0, 0.052, 0.11, 1.25, 0.026, earth)
            stroke(
                [
                    (0.29, 0.36, 0.12),
                    (-0.18, 0.36, 0.12),
                    (-0.27, 0.25, 0.12),
                    (-0.26, 0.09, 0.12),
                    (0.22, -0.1, 0.12),
                    (0.28, -0.24, 0.12),
                    (0.16, -0.37, 0.12),
                    (-0.31, -0.37, 0.12),
                ],
                0.115,
                mahogany,
            )


def bolt(x, y, z, r=0.045):
    gem(x, y, z, r, r, r, sun, 6)


def strips(w, d, z, c, delta=0.06):
    box(0, 0, z, w, d, delta, ink)
    box(0, 0, z + delta, w - 0.055, d - 0.055, delta, c)


def banner(x, y, z, w=0.56, d=0.35, c=rose):
    rod((x, y, z), (x, y, z + d + 0.23), 0.033, mahogany)
    bolt(x, y, z + d + 0.23, 0.061)
    with at(x, y, z + 0.12, rx=90):
        relief(
            [
                (0, 0),
                (0.4 * w, 0.11 * d),
                (w, -0.13 * d),
                (0.72 * w, d * 0.49),
                (w, d * 0.88),
                (0.4 * w, d * 1.12),
                (0, d),
            ],
            -0.02,
            0.04,
            c,
        )
        box(0.08, 0, 0.022, 0.058, d, 0.008, sun)


def base(r=0.81):
    lathe(0, 0, 0, [(0, r * 0.91), (0.07, r), (0.19, r), (0.25, r * 0.86)], ink, 18)
    wheel(0, 0, 0.087, r * 1.02, 0.063, gold, 18)
    wheel(0, 0, 0.246, r * 0.86, 0.032, sun, 18)
    wheel(0, 0, 0.274, r * 0.67, 0.012, night, 18)


def cannon():
    # Barrel points diagonally across the face to show both muzzle and breech.
    with at(rz=-29):
        box(0, 0.0, 0.37, 1.78, 0.94, 0.32, night, (1.55, 1.01), 0.02)
        for side in (-1, 1):
            with at(0, side * 0.44, 0, rx=90):
                relief(
                    [(-0.82, 0.56), (-0.73, 0.79), (-0.27, 1.22), (0.35, 1.16), (0.74, 0.55)],
                    -0.1,
                    0.2,
                    iron,
                )
                for x in (-0.63, 0.6):
                    bolt(x, 0.64, 0.13, 0.064)
            with at(-0.11, side * 0.69, 0.55, rx=-90 * side):
                wheel(0, 0, -0.14, 0.55, 0.26, ink)
                wheel(0, 0, -0.12, 0.555, 0.18, orange)
                wheel(0, 0, 0.07, 0.51, 0.078, gold)
                wheel(0, 0, 0.14, 0.39, 0.023, earth)
                for angle in range(0, 180, 45):
                    with at(rz=angle):
                        box(0, 0, 0.157, 0.084, 0.88, 0.032, sun)
                wheel(0, 0, 0.186, 0.186, 0.09, ink, 10)
                wheel(0, 0, 0.269, 0.098, 0.025, silver, 8)
        with at(-0.09, 0, 1.19, ry=58):
            lathe(
                0,
                0,
                0,
                [
                    (-1, 0.14),
                    (-0.86, 0.38),
                    (-0.57, 0.49),
                    (-0.1, 0.497),
                    (0.75, 0.395),
                    (1.21, 0.42),
                ],
                pine,
                18,
            )
            lathe(0, 0, 0, [(-0.59, 0.51), (-0.34, 0.524), (0.80, 0.412), (1.05, 0.431)], jade, 18)
            for z, r in ((-0.66, 0.52), (-0.35, 0.536), (0.75, 0.445)):
                wheel(0, 0, z, r, 0.088, ink, 18)
                wheel(0, 0, z + 0.02, r + 0.012, 0.047, gold, 18)

            # Hollow bore with a dark interior, flared lip and double engraved bands.
            def loop(z, r):
                return circle(0, 0, z, r, 18)

            loft(
                [
                    loop(0.98, 0.436),
                    loop(1.11, 0.56),
                    loop(1.37, 0.56),
                    loop(1.42, 0.51),
                    loop(1.42, 0.393),
                    loop(1.17, 0.39),
                ],
                sum(([c] * 18 for c in [ink, iron, silver, ice, ink]), []),
                False,
            )
            wheel(0, 0, 1.15, 0.4, 0.075, ink, 18)
            wheel(0, 0, 1.157, 0.569, 0.067, night, 18)
            wheel(0, 0, -1.12, 0.144, 0.16, gold, 8)
            gem(0, 0, -1.142, 0.158, 0.158, 0.141, orange)
            stroke([(0.05, -0.496, -0.19), (0.05, -0.426, 0.59)], 0.026, mint)
            for s in (-1, 1):
                with at(0, s * 0.47, 0.14, rx=-90 * s, s=0.244):
                    badge()


def stockbroker():
    strips(2.91, 1.78, 0, stone)
    strips(2.75, 1.63, 0.12, chalk)
    box(0, 0.18, 0.24, 2.35, 1.08, 1.21, pine, edge=0.018)
    box(0, -0.39, 0.25, 2.25, 0.14, 1.19, night)
    for i in range(6):
        x = (i - 2.5) * 0.431
        wheel(x, -0.568, 0.224, 0.18, 0.121, sea, 8)
        lathe(x, -0.568, 0.34, [(0, 0.14), (0.088, 0.115), (0.75, 0.096), (0.815, 0.15)], mint, 10)
        wheel(x, -0.568, 1.112, 0.141, 0.096, gold, 8)
        box(x, -0.568, 1.207, 0.317, 0.337, 0.127, sea)
    box(0, 0, 1.315, 2.68, 1.57, 0.15, jade, edge=0.018)
    box(0, 0, 1.46, 2.82, 1.64, 0.075, gold)
    with at(0, 0.8, 1.524, rx=90):
        tri = [(-1.37, 0), (1.37, 0), (0, 0.78)]
        relief(tri, 0, 1.65, pine)
        relief([(-1.19, 0.055), (1.19, 0.055), (0, 0.685)], 1.645, 0.044, sea)
        stroke([(-1.37, 0, 1.68), (0, 0.78, 1.68), (1.37, 0, 1.68)], 0.043, mint)
        stroke(
            [
                (-0.52, 0.145, 1.714),
                (-0.22, 0.343, 1.714),
                (0.02, 0.196, 1.714),
                (0.31, 0.42, 1.714),
            ],
            0.067,
            night,
        )
        relief([(0.135, 0.432), (0.398, 0.46), (0.34, 0.20)], 1.71, 0.08, night)
    for s in (-1, 1):
        with at(0, 0, 2.34, ry=s * 29.6):
            box(0.794 * s, 0, -0.09, 1.65, 1.84, 0.135, jade, edge=0.019)
            for j in (-0.67, -0.34, 0, 0.34, 0.67):
                box(0.783 * s, j, 0.039, 1.52, 0.078, 0.032, sea)
            box(0.77 * s, -0.83, 0.041, 1.61, 0.12, 0.055, mint)
    rod((0, -0.97, 2.36), (0, -0.63, 2.36), 0.066, sun)
    rod((0, 0.127, 2.36), (0, 0.97, 2.36), 0.066, sun)
    # The chart repeats on a sloped roof plaque, visible in the overhead shot.
    with at(0, -0.20, 2.376, rx=12):
        box(0, 0, 0, 1.61, 0.81, 0.082, ink, edge=0.019)
        box(0, 0, 0.079, 1.54, 0.736, 0.04, pine)
        stroke(
            [
                (-0.59, -0.21, 0.154),
                (-0.19, 0.107, 0.154),
                (0.059, -0.086, 0.154),
                (0.511, 0.221, 0.154),
            ],
            0.076,
            sun,
        )
        relief([(0.233, 0.249), (0.58, 0.27), (0.506, -0.028)], 0.12, 0.126, sun)


def vacant():
    box(0, 0, 0, 2.62, 1.82, 0.115, mahogany)
    box(0, 0, 0.096, 2.6, 1.8, 0.078, honey)
    box(0, 0, 0.154, 2.33, 1.54, 0.039, stone)
    for s in (-1, 1):
        for t in (-1, 1):
            box(1.22 * s, 0.824 * t, 0.17, 0.163, 0.158, 0.424, wood, edge=0.015)
            box(1.22 * s, 0.824 * t, 0.58, 0.167, 0.164, 0.068, chalk)
        for j in range(2):
            stroke(
                [
                    (-1.22, 0.824 * s, 0.462 - 0.14 * j),
                    (0, 0.824 * s, 0.356 - 0.121 * j),
                    (1.22, 0.824 * s, 0.462 - 0.14 * j),
                ],
                0.026,
                mahogany,
            )
        stroke(
            [(1.22 * s, -0.824, 0.48), (1.22 * s, 0, 0.37), (1.22 * s, 0.824, 0.48)],
            0.034,
            mahogany,
        )
    box(-0.148, 0.18, 0.17, 0.178, 0.15, 1.165, wood, edge=0.02)
    with at(-0.155, 0.043, 1.29, rx=53, ry=-5, rz=-6):
        box(0, 0, 0, 1.68, 1.085, 0.147, mahogany, edge=0.019)
        box(0, 0, 0.144, 1.538, 0.952, 0.064, chalk)
        coin(0, 0, 0.251, 0.436)
        for x in (-0.675, 0.675):
            for y in (-0.36, 0.36):
                bolt(x, y, 0.2)
    # Parked spade and two small piles of dirt.
    with at(0.84, -0.296, 0.178, rx=68, ry=19):
        box(0, 0.665, 0, 0.098, 1.1, 0.072, mahogany)
        relief(
            [(-0.225, 0.524), (0.225, 0.524), (0.185, 0.14), (0, 0), (-0.185, 0.14)],
            0,
            0.112,
            shadow,
        )
        relief(
            [(-0.188, 0.461), (0.188, 0.461), (0.155, 0.15), (0, 0.04), (-0.155, 0.15)],
            0.105,
            0.055,
            silver,
        )
        box(0, 0.281, 0.15, 0.071, 0.25, 0.033, iron)
        stroke(
            [
                (0, 1.16, 0.06),
                (-0.134, 1.3, 0.06),
                (-0.134, 1.43, 0.06),
                (0.134, 1.43, 0.06),
                (0.134, 1.3, 0.06),
                (0, 1.16, 0.06),
            ],
            0.052,
            iron,
        )
    for x, y, k in ((-0.72, -0.378, 0.29), (-0.39, -0.475, 0.217), (0.422, -0.286, 0.163)):
        gem(x, y, 0.18, k, k, k * 0.68, earth)


def window(x, y, z, w, h):
    box(x, y, z, w, 0.08, h, ink)
    box(x, y - 0.039, z + 0.053, w - 0.098, 0.056, h - 0.112, night)
    box(x, y - 0.077, z + 0.078, 0.032, 0.041, h - 0.15, stone)
    box(x, y - 0.063, z + h * 0.554, w, 0.06, 0.041, stone)
    box(x, y - 0.088, z - 0.041, w + 0.13, 0.161, 0.084, chalk)
    stroke(
        [(x - w * 0.32, y - 0.073, z + 0.53 * h), (x - 0.043, y - 0.073, z + 0.77 * h)], 0.016, iron
    )


def door(x, y, z, w, h):
    box(x, y, z, w, 0.083, h, mahogany, edge=0.016)
    box(x, y - 0.049, z, w - 0.16, 0.081, h - 0.079, wood)
    box(x, y - 0.09, z, 0.032, 0.027, h - 0.08, earth)
    for s in (-1, 1):
        box(x + s * w * 0.25, y - 0.09, z + h * 0.52, w * 0.326, 0.038, h * 0.32, night)
        bolt(x + 0.066 * s, y - 0.126, z + h * 0.37)
    box(x, y, z - 0.023, w + 0.22, 0.44, 0.07, stone)


def awning(x, y, z, w, n, c=owner, d=0.58):
    with at(x, y, z, rx=28):
        for k in range(n):
            xx = ((k + 0.5) / n - 0.5) * w
            col = c if k % 2 == 0 else chalk
            box(xx, -d / 2, 0, w / n, d, 0.083, col)
            with at(xx, -d, 0.034, rx=90):
                relief(
                    [
                        (cos(-pi * i / 6) * w / n * 0.494, sin(-pi * i / 6) * 0.139 - 0.04)
                        for i in range(7)
                    ]
                    + [(w / n * 0.49, 0.038), (-w / n * 0.49, 0.038)],
                    -0.064,
                    0.042,
                    col,
                )
        stroke([(-w / 2, -d, 0.088), (w / 2, -d, 0.088)], 0.013)


def hip(x, y, z, w, d, h, c=owner, top=(0.22, 0.22)):
    box(x, y, z, w, d, 0.088, ink)
    box(x, y, z + 0.088, w, d, h, c, top=top, edge=0.018)
    with at(x, y, z + 0.088):
        stroke([(a, b, 0) for a, b, _ in rect(w, d)], 0.036, honey, True)
        for a, b in zip(rect(w, d), rect(*top, h)):
            stroke([a, b], 0.023)
        box(0, 0, h, top[0] * 1.02, top[1] * 1.02, 0.065, ink)


def checkpoint():
    box(-0.81, 0.137, 0, 1.01, 1.23, 0.179, mahogany)
    box(-0.81, 0.137, 0.179, 0.95, 1.19, 1.13, chalk, edge=0.018)
    box(-0.81, 0.137, 0.249, 0.99, 1.213, 0.311, owner)
    window(-0.81, -0.48, 0.679, 0.662, 0.551)
    for s in (-1, 1):
        box(-0.81 + s * 0.48, 0.137, 0.718, 0.099, 0.633, 0.478, night)
    awning(-0.81, -0.48, 1.373, 1.07, 5, d=0.443)
    hip(-0.81, 0.137, 1.32, 1.28, 1.462, 0.46, top=(0.527, 0.608))
    banner(-0.827, 0.12, 1.91)
    # A raised striped arm reads across the whole tile.
    box(-0.199, -0.488, 0.0, 0.384, 0.478, 0.196, ink)
    box(-0.199, -0.488, 0.18, 0.285, 0.414, 0.57, iron)
    with at(-0.199, -0.616, 0.734, ry=-34):
        box(0.767, 0, -0.115, 1.922, 0.223, 0.231, ink)
        for i in range(9):
            box(i * 0.207 - 0.062, -0.02, -0.093, 0.206, 0.219, 0.217, rose if i % 2 == 0 else ice)
        with at(0, -0.13, 0, rx=90):
            wheel(0, 0, 0, 0.194, 0.089, ink, 12)
            wheel(0, 0, 0.08, 0.127, 0.053, silver, 8)
            bolt(0, 0, 0.15)
    for x in (0.288, 1.175):
        wheel(x, 0.367, 0.0, 0.18, 0.107, ink, 8)
        wheel(x, 0.367, 0.096, 0.128, 0.446, iron, 8)
        wheel(x, 0.367, 0.252, 0.131, 0.148, gold, 8)
        gem(x, 0.367, 0.492, 0.122, 0.122, 0.121, silver)


def tax():
    strips(2.77, 1.633, 0, stone)
    box(0, 0.092, 0.107, 2.492, 1.197, 1.226, chalk, edge=0.019)
    box(0, 0.092, 0.15, 2.535, 1.21, 0.139, stone)
    for s in (-1, 1):
        window(s * 0.898, -0.52, 0.498, 0.421, 0.589)
    door(0, -0.548, 0.108, 0.799, 0.945)
    hip(0, 0.092, 1.187, 2.72, 1.512, 0.393, owner, (1.833, 1.097))
    with at(0, 0.166, 1.928, rx=42):
        wheel(0, 0, -0.09, 0.711, 0.2, night, 18)
        coin(0, 0, 0.21, 0.613)
    # Beam balance with copper pans.
    for s in (-1, 1):
        x = 0.983 * s
        wheel(x, -0.582, 0.93, 0.215, 0.4, night, 8)
        lathe(x, -0.607, 1.282, [(0, 0.22), (0.163, 0.356), (0.217, 0.368)], gold, 12)
        wheel(x, -0.607, 1.461, 0.376, 0.045, sun, 12)
        for dx in (-0.296, 0.296):
            rod((x + dx, -0.688, 1.497), (x, -0.66, 1.881), 0.024, mahogany)
        bolt(x, -0.659, 1.881, 0.089)
        rod((x, -0.659, 1.881), (0, -0.659, 1.901), 0.058, mahogany)
    rod((0, -0.659, 1.036), (0, -0.659, 1.96), 0.061, mahogany)
    bolt(0, -0.659, 1.987, 0.116)


def suit(shape, c=ice, border=ink):
    if shape == "heart":
        poly = [
            (0, 0.583),
            (0.226, 0.871),
            (0.483, 0.974),
            (0.782, 0.87),
            (0.965, 0.616),
            (0.981, 0.294),
            (0.839, -0.075),
            (0.452, -0.55),
            (0, -1),
        ]
        poly += [(-x, y) for x, y in reversed(poly[1:-1])]
    if shape == "diamond":
        poly = [(0, 1), (0.803, 0), (0, -1), (-0.803, 0)]
    if shape == "spade":
        poly = [
            (0, 1.067),
            (0.454, 0.722),
            (0.873, 0.257),
            (0.968, -0.014),
            (0.927, -0.301),
            (0.704, -0.536),
            (0.392, -0.543),
            (0.126, -0.357),
            (0.244, -0.722),
            (0.469, -0.958),
            (-0.469, -0.958),
        ]
        poly += [(-x, y) for x, y in reversed(poly[1:9])]
    if shape == "club":
        poly = [
            (0, 1),
            (0.287, 0.916),
            (0.464, 0.676),
            (0.448, 0.357),
            (0.337, 0.222),
            (0.624, 0.267),
            (0.888, 0.1),
            (1, -0.212),
            (0.851, -0.519),
            (0.512, -0.622),
            (0.151, -0.412),
            (0.196, -0.665),
            (0.417, -0.983),
            (-0.417, -0.983),
        ]
        poly += [(-x, y) for x, y in reversed(poly[1:12])]
    emblem(poly, c, border, 1.196, 0.129)


def cards():
    for i in (-1, 1):
        with at(z=(i + 1) * 0.064, rz=i * 8):
            relief(rounded(1.79, 1.33, 0.155), 0, 0.128, ink)
            relief(rounded(1.805, 1.352, 0.156), 0.043, 0.061, chalk)
    with at(0, 0, 1.285, rx=54, rz=2):
        with at(rz=7):
            relief(rounded(1.963, 2.218, 0.169), -0.126, 0.186, ink)
            relief(rounded(1.85, 2.111, 0.125), 0.052, 0.081, chalk)
            for k, (key, c) in enumerate(suits.items()):
                with at(0.445 * (-1 if k % 2 == 0 else 1), 0.514 * (1 if k < 2 else -1), 0.131):
                    relief(rounded(0.862, 0.971, 0.05), 0, 0.046, c)
                    with at(z=0.043, s=0.333):
                        suit(key)


def dial(key=None):
    base()
    with at(0, 0, 1.231, rx=51):
        wheel(0, 0, -0.14, 1.104, 0.219, ink, 24)
        wheel(0, 0, 0.073, 1.05, 0.069, gold, 24)
        wheel(0, 0, 0.132, 0.929, 0.043, night, 24)
        for k in range(12):
            bolt(0.996 * cos(k * pi / 6), 0.996 * sin(k * pi / 6), 0.15, 0.041)
        for s in (-1, 1):
            with at(z=0.172, rz=90 + 90 * s):
                angles = [radians(i * 10 - 82) for i in range(11)]
                band = [
                    (r * cos(t), r * sin(t))
                    for r, order in ((0.704, angles), (0.864, angles[::-1]))
                    for t in order
                ]
                relief(band, 0.001, 0.052, chalk)
                with at(0.762, 0.236, 0, rz=18):
                    relief([(-0.214, 0), (0, 0.333), (0.214, 0)], 0.002, 0.052, chalk)
        if key:
            with at(z=0.179, s=0.549):
                suit(key, suits[key], ink)
        else:
            for j, (name, c) in enumerate(suits.items()):
                with at((j % 2 - 0.5) * 0.55, (0.5 - j // 2) * 0.551, 0.18, s=0.225):
                    suit(name, c)


def die():
    # Hand-beveled cube with individually modeled pips. Positions show 1, 2, 3.
    with at(0, 0, 1, rz=-26):

        def octagon(w, b, z):
            return [
                (x, y, z)
                for x, y in [
                    (-w + b, -w),
                    (w - b, -w),
                    (w, -w + b),
                    (w, w - b),
                    (w - b, w),
                    (-w + b, w),
                    (-w, w - b),
                    (-w, -w + b),
                ]
            ]

        loft(
            [
                octagon(0.876, 0.089, -1),
                octagon(1, 0.161, -0.878),
                octagon(1, 0.161, 0.878),
                octagon(0.876, 0.089, 1),
            ],
            shadow,
        )
        for rx, ry, v in ((0, 0, 1), (90, 0, 2), (0, 90, 3), (0, -90, 4), (-90, 0, 5), (180, 0, 6)):
            with at(rx=rx, ry=ry):
                relief(rounded(1.859, 1.859, 0.198), 0.934, 0.091, ink)
                relief(rounded(1.774, 1.774, 0.173), 1.017, 0.042, chalk)
                if v % 2:
                    wheel(0, 0, 1.054, 0.324 if v == 1 else 0.161, 0.025, ink, 12)
                if v >= 2:
                    for i in (-1, 1):
                        wheel(0.502 * i, -0.489 * i, 1.054, 0.174, 0.025, ink, 12)
                        if v >= 4:
                            wheel(0.502 * i, 0.489 * i, 1.054, 0.174, 0.025, ink, 12)
                        if v == 6:
                            wheel(0.502 * i, 0, 1.054, 0.174, 0.025, ink, 12)


def swirl():
    # Eight separately swept teardrops with a negative-space opening.
    for j in range(8):
        with at(rz=45 * j):
            poly = [
                (0.292, -0.055),
                (0.393, -0.119),
                (0.568, -0.109),
                (0.764, -0.036),
                (0.934, 0.118),
                (0.995, 0.246),
                (0.978, 0.321),
                (0.919, 0.352),
                (0.834, 0.313),
                (0.726, 0.202),
                (0.586, 0.124),
                (0.405, 0.11),
                (0.293, 0.054),
            ]
            relief(poly, 0, 0.119, portal)


def backstreet():
    lathe(0, 0, 0, [(0, 0.797), (0.146, 0.822), (0.28, 0.966), (0.336, 1.003)], shadow, 24)
    wheel(0, 0, 0.321, 1.074, 0.101, ink, 24)
    wheel(0, 0, 0.408, 1.048, 0.039, silver, 24)
    wheel(0, 0, 0.418, 1.011, 0.066, night, 24)
    with at(z=0.467, s=0.933):
        swirl()


def doorway():
    box(0, 0, 0, 2.496, 1.123, 0.176, ink)
    box(0, 0, 0.167, 2.44, 1.073, 0.125, stone)
    with at(0, 0, 1.356, rx=67):
        arch = [
            (-1.103, -1.226),
            (-1.103, 0.05),
            (-1.031, 0.41),
            (-0.874, 0.711),
            (-0.607, 0.976),
            (0, 1.399),
            (0.607, 0.976),
            (0.874, 0.711),
            (1.031, 0.41),
            (1.103, 0.05),
            (1.103, -1.226),
        ]
        relief(arch, -0.199, 0.253, ink)
        relief(scale(arch, 0.971), 0.052, 0.172, ice)
        relief(scale(arch, 0.824), 0.223, 0.026, silver)
        relief(scale(arch, 0.771), 0.248, 0.044, ink)
        for x, y in ((0, 0.434), (-0.413, -0.342), (0.413, -0.342)):
            with at(x, y, 0.286, s=0.385):
                swirl()
        with at(0, 1.087, 0.221, s=0.084):
            suit("diamond", gold, earth)
        for i in (-1, 1):
            stroke([(i * 0.926, 0.244, 0.227), (i * 1.071, 0.278, 0.227)], 0.019, iron)
            stroke([(i * 0.773, 0.623, 0.227), (i * 0.894, 0.716, 0.227)], 0.019, iron)


def switch():
    lathe(0, 0, 0, [(0, 0.926), (0.148, 1.044), (0.331, 1.044), (0.447, 0.962)], shadow, 24)
    wheel(0, 0, 0.095, 1.062, 0.064, ink, 24)
    wheel(0, 0, 0.227, 1.049, 0.092, iron, 24)
    wheel(0, 0, 0.402, 0.996, 0.047, silver, 24)
    wheel(0, 0, 0.443, 0.875, 0.028, ink, 24)
    for j in range(8):
        x, y = 0.928 * cos(j * pi / 4), 0.928 * sin(j * pi / 4)
        wheel(x, y, 0.448, 0.046, 0.025, shadow, 8)
    lathe(0, 0, 0.457, [(0, 0.761), (0.212, 0.772), (0.295, 0.728)], orange, 24)
    wheel(0, 0, 0.721, 0.73, 0.055, gold, 24)
    lathe(0, 0, 0.762, [(0, 0.727), (0.06, 0.641)], yellow, 24)
    stroke([(0.588 * cos(t / 6), 0.588 * sin(t / 6), 0.826) for t in range(10, 16)], 0.03, lemon)


def boom():
    base()
    with at(0, 0, 1.26, rx=53, s=1.276):
        with at(z=-0.144, rz=180):
            badge(5, "f05a28", red)
        with at(z=0.073):
            badge(5, gold, sun)


"""Additional vacant-plot sculpts, built with the piece cabinet palette and tools."""


def circus():
    # Six scalloped awning panels, a high silk peak and two parted curtains.
    for j in range(12):
        a, b = pi * j / 6, pi * (j + 1) / 6
        c = owner if j % 2 else chalk
        panel = []
        for z, r in (
            (0, 1.071),
            (0.992, 1.02),
            (1.06, 1.235),
            (1.176, 1.171),
            (1.452, 0.702),
            (1.937, 0.146),
            (2.08, 0.074),
        ):
            panel.extend([(r * cos(t), r * sin(t) * 0.77, z) for t in (a, b)])
        mesh(panel, [(i, i + 1, i + 3, i + 2) for i in range(0, len(panel) - 2, 2)], c)
        stroke(panel[4::2], 0.013)
        left, right = V(panel[4]), V(panel[5])
        middle = (left + right) * 0.5
        verts = [left.lerp(right, i / 8) + V((0, 0, -sin(i * pi / 8) * 0.207)) for i in range(9)]
        mesh(verts, [tuple(range(9))], c)
        stroke(verts, 0.022, gold)
        bolt(middle.x, middle.y, middle.z - 0.213, 0.044)
    with at(0, -0.826, 0, rx=90):
        relief([(-0.542, 0), (0.542, 0), (0.24, 0.807), (0, 1), (-0.24, 0.807)], 0, 0.022, ink)
        for s in (-1, 1):
            relief(
                [
                    (0.645 * s, 0),
                    (0.418 * s, 0.495),
                    (0.492 * s, 0.959),
                    (0.032 * s, 0.954),
                    (0.318 * s, 0.468),
                    (0.501 * s, 0),
                ],
                0.021,
                0.066,
                red,
            )
            box(0.407 * s, 0.453, 0.065, 0.167, 0.098, 0.037, gold)
        with at(0, 0.925, 0.14, s=0.254):
            badge()
    wheel(0, 0, 1.968, 0.188, 0.097, gold, 12)
    banner(0, 0, 2.02, 0.752, 0.373, rose)


def balloonport():
    # Airship envelope with an indigo equatorial pennant belt.
    profile = [
        (0.919, 0.243),
        (1.039, 0.435),
        (1.311, 0.699),
        (1.586, 0.843),
        (1.857, 0.848),
        (2.136, 0.754),
        (2.421, 0.515),
        (2.554, 0.193),
    ]
    pts = []
    for z, r in profile:
        for j in range(24):
            a = tau * j / 24
            rr = r * (1 if j % 2 else 0.965)
            pts.append((rr * cos(a), rr * sin(a), z))
    faces = []
    color = []
    for i in range(len(profile) - 1):
        for j in range(24):
            k, a = i * 24 + j, i * 24 + (j + 1) % 24
            faces.append((k, a, a + 24, k + 24))
            color.append(owner if (j // 2) % 2 else chalk)
    mesh(pts, faces, color)
    for j in range(0, 24, 2):
        stroke(pts[j::24], 0.013)
    wheel(0, 0, 2.519, 0.26, 0.068, ink, 12)
    wheel(0, 0, 2.579, 0.246, 0.086, gold, 12)
    bolt(0, 0, 2.656, 0.108)
    lathe(0, 0, 1.446, [(0, 0.791), (0.24, 0.868)], ink)
    for i in range(12):
        with at(rz=15 + 30 * i):
            with at(0, -0.843, 1.576, rx=107, s=0.093):
                suit("diamond", gold, ink)
    lathe(0, 0, 0.874, [(0, 0.265), (0.131, 0.311)], gold, 12)
    for i in range(4):
        with at(rz=45 + 90 * i):
            rod((0, -0.387, 0.393), (0, -0.249, 0.881), 0.026, mahogany)
    box(0, 0, 0.094, 0.495, 0.495, 0.31, wood, (0.634, 0.634), 0.017)
    box(0, 0, 0.403, 0.716, 0.716, 0.075, mahogany)
    for i in range(7):
        box(0.286 * (i - 3), 0, 0, 0.278, 1.281, 0.095, honey if i % 2 else wood)
    for x in (-0.819, 0.819):
        for y in (-0.477, 0.477):
            wheel(x, y, 0.08, 0.12, 0.371, earth, 8)
            wheel(x, y, 0.32, 0.127, 0.063, gold, 8)
            wheel(x, y, 0.444, 0.114, 0.024, honey, 8)


def shrine():
    strips(2.688, 1.776, 0, stone)
    box(0, 0.132, 0.12, 2.36, 1.231, 0.097, rose)
    box(0, 0.132, 0.213, 1.182, 0.941, 0.959, mahogany)
    for side in (-1, 1):
        for y in (-0.449, 0.607):
            wheel(0.923 * side, y, 0.21, 0.11, 1.179, red, 8)
            wheel(0.923 * side, y, 0.25, 0.153, 0.117, night, 8)
            wheel(0.923 * side, y, 1.093, 0.149, 0.109, gold, 8)
        box(0.548 * side, -0.407, 0.21, 0.117, 0.121, 1.01, red)
    for s in (-1, 1):
        box(0.239 * s, -0.378, 0.216, 0.437, 0.063, 0.954, wood)
        box(0.239 * s, -0.415, 0.411, 0.323, 0.064, 0.554, night)
        for x in (-0.08, 0, 0.08):
            box(0.239 * s + x, -0.449, 0.415, 0.023, 0.022, 0.541, honey)
        for z in (0.578, 0.791):
            box(0.239 * s, -0.454, z, 0.323, 0.022, 0.022, honey)
    box(0, 0.067, 1.171, 2.666, 1.399, 0.174, mahogany)
    # Splayed eaves with upturned corners and gold ridge ornaments.
    for z, k in ((1.367, 1), (1.985, 0.649)):
        with at(z=z, s=k):
            rows = []
            for i, (w, d, h, tip) in enumerate(
                (
                    (2.822, 1.803, 0, 0.215),
                    (2.81, 1.801, 0.093, 0.209),
                    (2.26, 1.226, 0.369, 0.075),
                    (1.57, 0.331, 0.581, 0.015),
                )
            ):
                rows.append(
                    [
                        (x * w, y * d, h + p * tip)
                        for x, y, p in [
                            (-0.5, -0.5, 1),
                            (-0.27, -0.5, 0.031),
                            (0.27, -0.5, 0.031),
                            (0.5, -0.5, 1),
                            (0.5, 0.5, 1),
                            (0.27, 0.5, 0.031),
                            (-0.27, 0.5, 0.031),
                            (-0.5, 0.5, 1),
                        ]
                    ]
                )
            loft(rows, [night] * 8 + [owner] * 16 + [mahogany, owner])
            stroke(rows[1], 0.046, gold, True)
            stroke(rows[2], 0.022, ink, True)
            for j in (0, 3, 4, 7):
                stroke([row[j] for row in rows[1:]], 0.037)
            box(0, 0, 0.555, 1.896, 0.356, 0.12, night, edge=0.017)
            for s in (-1, 1):
                bolt(0.917 * s, 0, 0.692, 0.079)
    gem(0, 0, 2.54, 0.135, 0.135, 0.176, gold)
    stroke([(-0.919, -0.635, 1.145), (0, -0.655, 0.979), (0.919, -0.635, 1.145)], 0.044, gold)
    for j in (-2, -1, 0, 1, 2):
        with at(0.3 * j, -0.65, 0.947 + 0.063 * abs(j), rx=90):
            relief(
                [
                    (-0.063, 0.088),
                    (0.072, 0.088),
                    (0.05, -0.066),
                    (0.104, -0.075),
                    (0.037, -0.224),
                    (-0.077, -0.224),
                    (-0.017, -0.095),
                    (-0.104, -0.094),
                ],
                0,
                0.039,
                chalk,
            )


def gable(x, y, z, w, d, h, c, front=chalk):
    with at(x, y, z):
        with at(y=d / 2, rx=90):
            relief([(-w * 0.46, 0), (w * 0.46, 0), (0, h * 0.944)], 0, d, front)
            stroke([(-w * 0.46, 0, d), (0.46 * w, 0, d)], 0.043, mahogany)
        for s in (-1, 1):
            a = atan2(h, w * 0.5) * 180 / pi
            width = hypot(h, w * 0.5) + 0.073
            with at(w * 0.25 * s, 0, h / 2, ry=a * s):
                box(0, 0, -0.068, width, d + 0.244, 0.107, mahogany, edge=0.017)
                box(0, 0, 0.035, width + 0.03, d + 0.167, 0.082, c, edge=0.016)
                for j in (-0.239, 0, 0.239):
                    box(j * width, 0, 0.116, 0.026, d + 0.157, 0.016, night)
                box(0, -d / 2 - 0.092, 0.037, width + 0.042, 0.066, 0.087, stone)
        rod((0, -d * 0.5 - 0.149, h + 0.078), (0, d * 0.5 + 0.149, h + 0.078), 0.1, night)


def home():
    box(0, 0.06, 0, 2.431, 1.413, 0.181, stone)
    box(0, 0.06, 0.173, 2.336, 1.364, 1.123, chalk, edge=0.019)
    for s in (-1, 1):
        box(s * 1.101, -0.628, 0.174, 0.122, 0.128, 1.149, earth)
        window(0.783 * s, -0.653, 0.53, 0.456, 0.563)
    door(0, -0.678, 0.139, 0.787, 0.919)
    gable(0, 0.078, 1.261, 2.669, 1.641, 0.986, owner)
    with at(0, -0.752, 1.684, rx=90):
        wheel(0, 0, 0, 0.25, 0.044, mahogany, 12)
        wheel(0, 0, 0.041, 0.188, 0.038, night, 12)
        for i in (0, 90):
            with at(rz=i):
                box(0, 0, 0.067, 0.041, 0.397, 0.029, honey)
    box(0.822, 0.365, 1.418, 0.344, 0.422, 0.934, earth, edge=0.019)
    box(0.822, 0.365, 2.348, 0.446, 0.512, 0.129, stone, edge=0.018)
    box(0.822, 0.365, 2.477, 0.218, 0.282, 0.033, night)
    for x in (-1.03, 0.941):
        box(x, -0.759, 0.207, 0.58, 0.28, 0.191, mahogany)
        for dx in (-0.165, 0, 0.165):
            gem(x + dx, -0.77, 0.416, 0.128, 0.143, 0.107, pine)
        for dx in (-0.161, 0.118):
            gem(x + dx, -0.805, 0.488, 0.085, 0.08, 0.097, rose)


def woodshop():
    box(0.216, 0.087, 0, 2.12, 1.425, 1.325, earth, edge=0.027)
    box(0.216, -0.644, 0.166, 1.831, 0.113, 1.06, night)
    for x in (-0.722, 1.16):
        box(x, -0.609, 0.064, 0.158, 0.269, 1.342, honey, edge=0.018)
    hip(0.214, 0.093, 1.285, 2.423, 1.675, 0.491, owner, (1.561, 0.573))
    for x, y, z, w in (
        (-1.084, 0.117, 0.289, 0.298),
        (-0.523, 0.117, 0.289, 0.303),
        (-0.817, 0.117, 0.805, 0.313),
        (0.104, 0.038, 0.255, 0.251),
        (0.612, 0.038, 0.255, 0.261),
        (0.33, 0.038, 0.664, 0.224),
    ):
        with at(x, y, z, rx=90):
            wheel(0, 0, -0.645, w, 0.949, mahogany, 10)
            lathe(0, 0, 0.239, [(0, w), (0.829, w)], earth, 10)
            wheel(0, 0, 1.057, w * 0.82, 0.037, honey, 10)
            wheel(0, 0, 1.089, w * 0.378, 0.016, wood, 10)
            stroke(
                [(0.027, 0.017, 1.107), (0.107, 0.052, 1.107), (0.155, 0.188, 1.107)], 0.013, earth
            )
    # A saw-blade trade sign, tipped to read from above.
    with at(0, -0.482, 1.727, rx=56, s=0.806):
        wheel(0, 0, -0.123, 0.914, 0.137, ink, 18)
        poly = [
            (r * cos(tau * (j + i * 0.152) / 15), r * sin(tau * (j + i * 0.152) / 15))
            for j in range(15)
            for i, r in enumerate((0.826, 1))
        ]
        emblem(poly, silver, ink, 1.086, 0.133)
        wheel(0, 0, 0.147, 0.669, 0.025, iron, 20)
        wheel(0, 0, 0.17, 0.226, 0.087, ink, 10)
        wheel(0, 0, 0.25, 0.115, 0.029, gold, 8)


def pet_shop():
    box(0, 0.129, 0, 2.151, 1.283, 0.178, mahogany)
    box(0, 0.129, 0.17, 2.041, 1.235, 1.111, chalk, edge=0.019)
    door(0.37, -0.513, 0.151, 0.752, 0.864)
    window(-0.51, -0.536, 0.39, 0.637, 0.64)
    awning(0, -0.468, 1.256, 2.202, 7)
    hip(0, 0.13, 1.219, 2.39, 1.55, 0.278, owner, (1.773, 0.899))
    # Cat-shaped dormer framing a raised gilt paw.
    with at(0, -0.143, 1.72, rx=50):
        face = [
            (-0.829, -0.157),
            (-0.737, 0.731),
            (-0.332, 0.495),
            (0, 0.557),
            (0.331, 0.495),
            (0.737, 0.731),
            (0.829, -0.157),
            (0.727, -0.357),
            (0.509, -0.51),
            (0, -0.589),
            (-0.509, -0.51),
            (-0.727, -0.357),
        ]
        emblem(face, night, ink, 1.086, 0.175)
        for s in (-1, 1):
            relief([(0.455 * s, 0.425), (0.665 * s, 0.578), (0.719 * s, 0.198)], 0.191, 0.036, pink)
        gem(0, -0.192, 0.217, 0.316, 0.239, 0.096, sun)
        for x, y in ((-0.41, 0.049), (-0.151, 0.238), (0.151, 0.238), (0.41, 0.049)):
            gem(x, y, 0.226, 0.115, 0.147, 0.086, sun)
        for s in (-1, 1):
            for y in (-0.017, -0.172, -0.327):
                stroke(
                    [(0.593 * s, y, 0.229), (0.976 * s, y + (y + 0.172) * 0.471, 0.24)],
                    0.022,
                    chalk,
                )
    for x in (-0.896, 0.875):
        lathe(x, -0.739, 0.02, [(0, 0.161), (0.212, 0.222)], red, 10)
        wheel(x, -0.739, 0.217, 0.191, 0.022, sky, 10)


# Curios are display miniatures and carry no gameplay behavior.
def treasure():
    # Lacquered trunk with an arched, hinged lid and a faceted brass keyplate.
    box(0, 0, 0.064, 2.339, 1.243, 0.752, mahogany, edge=0.022)
    for j in range(3):
        box(0, 0, 0.084 + j * 0.232, 2.357, 1.287, 0.212, (red, "bf3944", red)[j])
    for z in (0.069, 0.741):
        box(0, 0, z, 2.46, 1.344, 0.131, gold, edge=0.022)
    box(0, 0, 0.871, 2.221, 1.108, 0.046, plum)
    for s in (-1, 1):
        x = 0.87 * s
        box(x, 0, 0, 0.223, 1.398, 0.9, orange, edge=0.021)
        box(x, -0.699, 0.013, 0.173, 0.043, 0.857, sun)
        for z in (0.149, 0.651):
            bolt(x, -0.733, z, 0.061)
    with at(0, -0.72, 0.472, rx=90):
        relief(rounded(0.545, 0.584, 0.125), -0.07, 0.143, mahogany)
        relief(rounded(0.464, 0.505, 0.119), 0.062, 0.062, gold)
        wheel(0, 0.057, 0.111, 0.108, 0.042, ink, 10)
        relief([(-0.104, -0.167), (0.104, -0.167), (0, 0.086)], 0.124, 0.024, ink)
    with at(0, 0.623, 0.851, rx=-110):
        # The lid's cross section is swept from one end of the coffer to the other.
        arch = [(-0.641 + 0.641 * cos(j * pi / 8), 0.41 * sin(j * pi / 8)) for j in range(9)]
        for x, w, scale_factor, c in [
            (0, 2.369, 1, red),
            (-0.87, 0.233, 1.067, gold),
            (0.87, 0.233, 1.067, gold),
        ]:
            with at(x, 0, 0, ry=90):
                relief([(-a * scale_factor, b) for b, a in arch], -w / 2, w, c)
        box(0, -0.637, -0.106, 2.423, 1.294, 0.114, gold, edge=0.028)
        box(0, -0.637, -0.146, 2.158, 1.074, 0.043, mahogany)
        box(0, -0.637, -0.153, 2.073, 0.984, 0.022, red)
        for s in (-1, 1):
            with at(0.799 * s, -0.763, -0.17, rx=180, s=0.128):
                badge(4)
        with at(0, -0.824, -0.162, rx=180, s=0.321):
            badge(5, sun, gold)
    # Outer faces of coins and a few cut stones are pitched toward the camera.
    gem(0, -0.067, 0.91, 1.128, 0.566, 0.285, orange)
    for x, y, z, rx, ry in [
        (-0.83, -0.093, 1.034, 8, -21),
        (-0.56, 0.216, 1.187, 24, -6),
        (0.761, -0.051, 1.12, 10, 24),
        (0.397, 0.179, 1.189, -13, 0),
        (0.461, -0.291, 1.147, 12, 23),
        (-0.343, -0.253, 1.132, 33, 12),
        (0.01, -0.404, 1.119, 26, 14),
    ]:
        with at(x, y, z, rx=rx, ry=ry):
            coin(0, 0, 0, 0.264, False)
    for x, y, z, c1, c2, k in [
        (-0.762, -0.313, 1.241, sky, blue, 0.253),
        (0.809, -0.245, 1.25, pink, red, 0.242),
        (0, 0.019, 1.439, sea, jade, 0.454),
    ]:
        with at(x, y, z, rx=33, ry=14, s=k):
            lathe(
                0,
                0,
                0,
                [(-1.1, 0.149), (0.132, 1), (0.598, 0.545)],
                [c2] * 7 + [c1] * 7 + [pine if c2 == jade else c2, c1],
                7,
            )
            stroke(
                [(-0.502, 0.131, 0.621), (-0.257, 0.433, 0.638), (0.124, 0.479, 0.635)], 0.046, ice
            )


def hourglass():
    # The hourglass tilts in a brass cradle. Its sand and glass are separate surfaces.
    base(0.911)
    for s in (-1, 1):
        x = 0.833 * s
        lathe(
            x,
            0,
            0.149,
            [(0, 0.153), (0.255, 0.166), (0.336, 0.081), (1.104, 0.076), (1.215, 0.125)],
            gold,
            8,
        )
        wheel(x, 0, 0.464, 0.093, 0.698, night, 8)
        rod((0.651 * s, 0, 1.633), (0.926 * s, 0, 1.633), 0.128, orange)
        rod((x, 0, 1.352), (x, 0, 1.633), 0.091, night)
        gem(x, 0, 1.633, 0.192, 0.197, 0.192, sun)
    with at(0, 0, 1.633, rx=-29):
        for s in (-1, 1):
            with at(rx=90 + 90 * s):
                lathe(0, 0, 0.929, [(0, 0.758), (0.082, 0.808), (0.201, 0.766)], night, 18)
                wheel(0, 0, 0.978, 0.819, 0.051, gold, 18)
                wheel(0, 0, 1.128, 0.687, 0.051, gold, 18)
                wheel(0, 0, 1.177, 0.607, 0.029, pine, 18)
                with at(z=1.237, s=0.411):
                    badge(8, sun, gold)
        for i in (0, 180):
            with at(rz=i):
                rod((0.671, 0, -0.944), (0.671, 0, 0.944), 0.058, orange)
                for j in (-1, 1):
                    wheel(0.671, 0, j * 0.817 - 0.124, 0.098, 0.247, sun, 8)
        upper = [(0.112, 0.161), (0.276, 0.37), (0.509, 0.541), (0.729, 0.564), (0.966, 0.521)]
        profile = [(-z, r) for z, r in reversed(upper)] + [(0, 0.104)] + upper
        lathe(0, 0, 0, profile, glass, 18)
        for sides in (-1, 1):
            stroke([(r * sides, 0, z) for z, r in profile], 0.027, night)
        for angle in (-143, -39):
            a = radians(angle)
            for s in (-1, 1):
                stroke(
                    [((r + 0.012) * cos(a), (r + 0.012) * sin(a), z * s) for z, r in upper[1:4]],
                    0.025,
                    ice,
                )
        lathe(
            0,
            0,
            0,
            [(0.018, 0.062), (0.117, 0.13), (0.275, 0.323), (0.507, 0.488), (0.639, 0.527)],
            gold,
            16,
        )
        wheel(0, 0, 0.625, 0.521, 0.016, sun, 16)
        wheel(0, 0, 0.641, 0.095, 0.015, orange, 12)
        lathe(0, 0, 0, [(-0.939, 0.487), (-0.81, 0.506), (-0.535, 0.051)], gold, 16)
        rod((0, 0, -0.581), (0, 0, 0.021), 0.024, sun)
        for x, y, z in ((0.103, -0.01, -0.439), (-0.062, 0, -0.271), (0.037, -0.067, -0.172)):
            gem(x, y, z, 0.044, 0.04, 0.05, sun, 5)


def dragon_egg():
    # A hatching seam is cut into each polygonal ring of the egg.
    base(0.926)
    wheel(0, 0, 0.272, 0.74, 0.092, mahogany, 12)
    n = 16
    rows = []
    for z, r, h in [
        (0.243, 0.307, 0),
        (0.361, 0.632, 0),
        (0.672, 0.821, 0),
        (0.978, 0.885, 0),
        (1.303, 0.858, 0.092),
        (1.424, 0.823, 0.102),
        (1.731, 0.738, 0),
        (2.103, 0.514, 0),
        (2.292, 0.328, 0),
        (2.381, 0.134, 0),
    ]:
        rows.append(
            [(x, y, z + h * (-1) ** j) for j, (x, y, _) in enumerate(circle(0, 0, z, r, n))]
        )
    loft(
        rows,
        [pine] * n
        + ["159676"] * n
        + [jade] * n
        + [jade] * n
        + [ink] * n
        + ["27b98d"] * n
        + [sea] * n
        + [sea] * n
        + [mint] * n
        + [pine, mint],
    )
    stroke(rows[4], 0.023, ink, True)
    stroke(rows[5], 0.019, ink, True)
    # Tiered scallops with flecks of turquoise.
    for j in range(8):
        with at(rz=j * 45):
            with at(0, -0.86, 0.932, rx=83, s=0.276):
                emblem(
                    [
                        (-0.913, 0.406),
                        (0, 0.868),
                        (0.913, 0.406),
                        (0.684, -0.349),
                        (0, -0.844),
                        (-0.684, -0.349),
                    ],
                    pine,
                    night,
                    1.118,
                    0.144,
                )
                stroke(
                    [(-0.554, 0.204, 0.177), (0, 0.538, 0.167), (0.566, 0.181, 0.152)], 0.09, jade
                )
            with at(0, -0.711, 1.781, rx=64, s=0.195):
                suit("diamond", mint, jade)
        if j % 2 == 0:
            with at(rz=45 * j):
                # Recurved talons cradle the egg.
                rod((0, -0.644, 0.176), (0, -0.939, 0.499), 0.161, orange, 8, 0.136)
                rod((0, -0.939, 0.489), (0, -0.88, 0.813), 0.143, gold, 8, 0.027)
    wheel(0, 0, 2.314, 0.304, 0.072, pine, 12)
    with at(0, -0.006, 2.388, s=0.309):
        badge(6, gold, sun)
    for s in (-1, 1):
        with at(0.416 * s, -0.022, 2.001, ry=s * 32):
            rows = []
            for x, z, r in (
                (0, 0, 0.199),
                (0.066, 0.273, 0.176),
                (0.089, 0.464, 0.134),
                (0.061, 0.629, 0.082),
                (-0.015, 0.78, 0.017),
            ):
                rows.append(circle(s * x, 0, z, r, 8))
            loft(rows, [orange] * 8 + [gold] * 8 + [sun] * 8 + [lemon] * 8 + [orange, lemon])
    with at(0, -0.818, 1.459, rx=73):
        emblem(
            [
                (-0.436, 0.077),
                (-0.124, 0.263),
                (0.099, 0.296),
                (0.397, 0.166),
                (0.456, 0.008),
                (0.231, -0.188),
                (-0.124, -0.188),
                (-0.39, -0.098),
            ],
            night,
            ink,
            1.06,
            0.091,
        )
        gem(0, 0.036, 0.119, 0.272, 0.212, 0.141, gold, 12)
        gem(0.003, 0.047, 0.241, 0.078, 0.202, 0.06, ink, 8)
        gem(-0.061, 0.121, 0.283, 0.047, 0.048, 0.041, ice)


def bottle():
    for x in (-0.89, 0.515):
        box(x, 0, 0.061, 0.278, 1.296, 0.29, earth, edge=0.018)
        box(x, 0, 0, 0.331, 1.376, 0.142, mahogany)
        for s in (-1, 1):
            rod((x, 0.49 * s, 0.19), (x, 0.74 * s, 0.617), 0.091, gold, 8)
            bolt(x, 0.74 * s, 0.618, 0.109)
    box(-0.184, 0, 0.066, 1.783, 0.72, 0.125, wood)
    with at(0, 0, 1.03, rx=-34):
        # Glass bottle with cyan rim strokes and a fluted cork.
        profile = [
            (-1.473, 0.717),
            (-1.36, 0.874),
            (0.417, 0.874),
            (0.673, 0.819),
            (0.911, 0.631),
            (1.01, 0.346),
            (1.192, 0.32),
            (1.325, 0.32),
        ]
        with at(ry=90):
            lathe(0, 0, 0, profile, glass, 20)
            for x, r in ((-1.437, 0.785), (-1.374, 0.873), (1.19, 0.366), (1.312, 0.374)):
                wheel(0, 0, x - 0.033, r, 0.068, pine, 20)
                wheel(0, 0, x - 0.02, r + 0.007, 0.041, sea, 20)
            lathe(0, 0, 1.308, [(0, 0.273), (0.192, 0.296), (0.239, 0.254)], wood, 12)
            wheel(0, 0, 1.536, 0.245, 0.027, honey, 12)
            wheel(0, 0, 1.186, 0.328, 0.156, jade, 14)
        for s in (-1, 1):
            stroke([(x, 0, s * r) for x, r in profile], 0.038, pine)
            stroke([(x, -r * 0.317, s * r * 0.953) for x, r in profile[1:-1]], 0.026, mint)
        stroke(
            [(-1.199, -0.569, 0.675), (-0.927, -0.584, 0.664), (-0.606, -0.578, 0.665)], 0.038, ice
        )
        stroke([(0.606, -0.551, 0.618), (0.734, -0.509, 0.54), (0.834, -0.467, 0.483)], 0.032, ice)
        # Hand-carved waves, climbing toward the bow.
        with at(0, 0.199, 0, rx=90):
            relief(
                [
                    (-1.31, -0.361),
                    (-1.079, -0.464),
                    (-0.912, -0.31),
                    (-0.554, -0.449),
                    (0.282, -0.411),
                    (0.512, -0.277),
                    (0.779, -0.367),
                    (0.422, -0.751),
                    (-1.27, -0.742),
                ],
                0,
                0.471,
                blue,
            )
            stroke(
                [
                    (-1.282, -0.476, 0.479),
                    (-1.014, -0.536, 0.48),
                    (-0.755, -0.44, 0.472),
                    (-0.374, -0.521, 0.483),
                    (0.368, -0.48, 0.486),
                    (0.584, -0.382, 0.464),
                ],
                0.05,
                sky,
            )
            stroke(
                [(-0.864, -0.604, 0.477), (-0.412, -0.618, 0.478), (-0.229, -0.562, 0.481)],
                0.025,
                mint,
            )
        with at(-0.272, 0.158, 0.061, rx=90):
            hull = [
                (-0.912, -0.18),
                (-0.511, -0.273),
                (0.474, -0.264),
                (0.966, -0.143),
                (0.593, -0.557),
                (-0.737, -0.583),
            ]
            relief(hull, 0, 0.347, mahogany)
            stroke([(x, y, 0.361) for x, y in hull[:4]], 0.052, honey)
            for x in (-0.571, -0.235, 0.09, 0.453):
                wheel(x, -0.393, 0.349, 0.071, 0.035, gold, 8)
            for x, b, h in ((-0.344, 0.806, 0.766), (0.309, 0.456, 0.587)):
                rod((x, -0.292, 0.181), (x, h, 0.181), 0.044, earth)
                with at(x - 0.048, -0.133, 0.247, s=b):
                    # Cloth bows forward to catch the wind.
                    poly = [
                        (-0.375, 0.027),
                        (0.418, 0.023),
                        (0.474, 0.214),
                        (0.429, 0.574),
                        (0.294, 0.77),
                        (-0.52, 0.79),
                        (-0.372, 0.518),
                        (-0.319, 0.291),
                    ]
                    emblem(poly, chalk, night, 1.098, 0.119)
                    relief(
                        [
                            (-0.091, 0.045),
                            (0.13, 0.053),
                            (0.113, 0.375),
                            (0.026, 0.772),
                            (-0.192, 0.778),
                            (-0.095, 0.473),
                        ],
                        0.121,
                        0.022,
                        rose,
                    )
            relief(
                [(-0.351, 0.483), (-0.832, 0.721), (-0.702, 0.798), (-0.329, 0.723)],
                0.184,
                0.048,
                rose,
            )


def spellbook():
    # Bowed leaves include a hand-inked lunar diagram and a studded bookmark.
    with at(rx=20):
        box(0, 0, -0.058, 0.356, 1.961, 0.342, mahogany, edge=0.029)
        for s in (-1, 1):
            with at(ry=-s * 9):
                box(s * 0.684, 0, -0.037, 1.381, 2.011, 0.098, violet, edge=0.03)
                box(s * 0.675, 0, 0.063, 1.271, 1.862, 0.136, stone)
                box(s * 0.686, 0, 0.169, 1.293, 1.892, 0.046, honey)
                box(s * 0.669, 0, 0.2, 1.252, 1.84, 0.099, chalk)
            profile = [
                (0, 0.302),
                (0.136, 0.437),
                (0.391, 0.533),
                (0.671, 0.558),
                (0.936, 0.542),
                (1.23, 0.531),
            ]
            points = [(s * x, y, z) for x, z in profile for y in (-0.929, 0.929)]
            for i in range(0, len(points) - 2, 2):
                quad = [points[k] for k in (i, i + 2, i + 3, i + 1)]
                if s < 0:
                    quad.reverse()
                mesh(quad, [(0, 1, 2, 3)], chalk)
                edge = points[i : i + 3 : 2]
                mesh(
                    edge + [(x, y, 0.275 + 0.175 * abs(x)) for x, y, z in edge],
                    [(0, 1, 3, 2)],
                    stone,
                )
            for j in (0, 1):
                stroke(points[j::2], 0.018, earth)
            for a in (-0.809, 0.806):
                stroke([(x, a, z + 0.016) for x, _, z in points[::2]][1:], 0.017, orange)
        stroke([(0, -0.914, 0.347), (0, 0.919, 0.347)], 0.036, mahogany)
        with at(-0.644, 0.015, 0.579):
            # Crescent and stars.
            crescent = [
                (0.204, 0.436),
                (-0.033, 0.459),
                (-0.301, 0.357),
                (-0.435, 0.148),
                (-0.417, -0.183),
                (-0.251, -0.389),
                (0.035, -0.458),
                (0.292, -0.323),
                (0.41, -0.113),
                (0.26, -0.182),
                (0.039, -0.178),
                (-0.075, -0.046),
                (-0.103, 0.153),
                (0.022, 0.344),
            ]
            emblem(crescent, blue, night, 1.117, 0.065)
            with at(0.224, 0.17, 0.014, s=0.179):
                badge(4)
            for x, y in ((-0.32, -0.529), (0.296, 0.563), (-0.288, 0.583), (0.362, -0.429)):
                bolt(x, y, 0.019, 0.047)
        with at(0.612, 0.557, 0.584, s=0.192):
            badge(6, sun, gold)
        for i, width in enumerate((0.669, 0.853, 0.818, 0.478, 0.763, 0.735, 0.549)):
            y = 0.257 - i * 0.148
            stroke(
                [
                    (0.228, y, 0.49),
                    (0.404, y - 0.018, 0.556),
                    (0.591, y, 0.573),
                    (0.226 + width, y + 0.018, 0.561),
                ],
                0.023,
                mahogany,
            )
        # Folded scarlet bookmark.
        points = [
            (0.866, -0.267, 0.617),
            (0.822, -0.726, 0.592),
            (0.864, -0.961, 0.577),
            (0.926, -1.041, 0.288),
            (0.823, -1.154, 0.098),
        ]
        mesh(
            [(x + dx, y, z) for x, y, z in points for dx in (0, 0.181)],
            [(j, j + 2, j + 3, j + 1) for j in range(0, 8, 2)],
            red,
        )
        with at(0.954, -0.414, 0.626, s=0.071):
            badge(4)
        for x, y, z, k in (
            (-0.243, 0.535, 0.891, 0.123),
            (0.412, -0.066, 0.97, 0.148),
            (-0.774, -0.146, 1.178, 0.081),
        ):
            with at(x, y, z, rx=23, s=k):
                badge(4, sun, gold)


def catapult():
    # A wheeled counterweight engine, with a ball cradled in the long arm.
    with at(rz=-16):
        for s in (-1, 1):
            box(0, 0.432 * s, 0.373, 2.341, 0.148, 0.277, earth, edge=0.016)
            rod((-0.958, 0.432 * s, 0.567), (0.168, 0.432 * s, 1.337), 0.113, wood)
            rod((0.811, 0.432 * s, 0.588), (0.168, 0.432 * s, 1.337), 0.118, honey)
            box(0.168, 0.432 * s, 0.532, 0.178, 0.179, 0.886, wood, edge=0.016)
            for x in (-0.833, 0.833):
                with at(x, 0.567 * s, 0.391, rx=-90 * s):
                    wheel(0, 0, -0.084, 0.395, 0.217, ink, 12)
                    wheel(0, 0, -0.057, 0.404, 0.148, iron, 12)
                    wheel(0, 0, 0.109, 0.351, 0.06, earth, 12)
                    for j in (0, 60, 120):
                        with at(rz=j):
                            box(0, 0, 0.166, 0.076, 0.691, 0.043, honey)
                    wheel(0, 0, 0.19, 0.138, 0.064, mahogany, 8)
                    bolt(0, 0, 0.257, 0.071)
        for x in (-0.833, 0.833):
            rod((x, -0.634, 0.391), (x, 0.634, 0.391), 0.132, mahogany)
        rod((0.168, -0.644, 1.319), (0.168, 0.644, 1.319), 0.109, night)
        for s in (-1, 1):
            bolt(0.168, 0.653 * s, 1.319, 0.106)
        with at(0.167, 0, 1.322, ry=34):
            box(-0.324, 0, -0.089, 2.216, 0.243, 0.188, honey, edge=0.018)
            for x in (-1.127, -0.23, 0.408):
                box(x, 0, -0.119, 0.105, 0.29, 0.233, iron)
            with at(-1.338, 0, 0.013, ry=-34):
                lathe(
                    0,
                    0,
                    -0.132,
                    [(0, 0.116), (0.154, 0.264), (0.265, 0.403), (0.421, 0.476)],
                    red,
                    12,
                )
                wheel(0, 0, 0.213, 0.478, 0.102, gold, 12)
                gem(0, 0, 0.392, 0.384, 0.388, 0.383, night, 10)
                stroke(
                    [(-0.297, -0.177, 0.543), (-0.171, -0.266, 0.586), (0.031, -0.253, 0.642)],
                    0.044,
                    iron,
                )
            # Four tightly wound coils at the counterweight.
            for i in range(4):
                with at(0.526 + i * 0.073, 0, 0, ry=90):
                    wheel(0, 0, 0, 0.184, 0.061, stone, 10)
            box(0.836, 0, -0.224, 0.397, 0.571, 0.456, night, edge=0.022)
            box(0.849, 0, -0.228, 0.082, 0.59, 0.476, gold)
        for s in (-1, 1):
            stroke([(-0.96, 0.11 * s, 1.996), (-0.841, 0.19 * s, 0.577)], 0.031, stone)
        box(-0.955, 0, 0.626, 0.143, 1.13, 0.099, iron)


def well():
    # Staggered wedge masonry. The bucket hangs from a wooden winding drum.
    wheel(0, 0, 0, 0.925, 0.092, night)
    wheel(0, 0, 0.088, 0.691, 0.329, blue)
    wheel(0, 0, 0.417, 0.679, 0.028, sky)
    for z in (0.455, 0.496):
        stroke(
            [(0.434 * cos(j * 0.26), 0.434 * sin(j * 0.26), z) for j in range(-9, -4)], 0.016, mint
        )
    for course in range(3):
        count = 12
        for j in range(count):
            a = tau * (j + course * 0.5) / count
            sector = [
                (r * cos(a + t), r * sin(a + t))
                for r, sign in ((0.628, 1), (0.914 + 0.059 * (course == 2), -1))
                for t in (sign * 0.249, -sign * 0.249)
            ]
            relief(
                sector, 0.072 + course * 0.216, 0.206, [stone, chalk, "e8c9a6"][(j + course) % 3]
            )
    for s in (-1, 1):
        x = 0.741 * s
        box(x, 0, 0.139, 0.181, 0.242, 1.764, earth, edge=0.017)
        box(x, 0, 1.423, 0.198, 0.247, 0.137, wood)
        box(x, 0, 1.801, 0.274, 0.338, 0.126, gold)
    rod((-0.903, 0, 1.35), (1.102, 0, 1.35), 0.084, mahogany)
    rod((1.076, 0, 1.35), (1.076, -0.27, 1.113), 0.057, iron)
    rod((1.066, -0.27, 1.113), (1.326, -0.27, 1.113), 0.08, wood)
    for j in range(5):
        x = 0.082 * (j - 2)
        rod((x, 0, 1.35), (x + 0.072, 0, 1.35), 0.127, honey)
    stroke([(0, -0.087, 1.346), (0, -0.087, 1.119)], 0.034, wood)
    for s in (-1, 1):
        rod((s * 0.236, -0.114, 0.919), (0, -0.087, 1.157), 0.033, night)
    lathe(0, -0.122, 0.579, [(0, 0.197), (0.344, 0.25)], wood, 10)
    wheel(0, -0.122, 0.806, 0.25, 0.073, iron, 10)
    wheel(0, -0.122, 0.913, 0.224, 0.019, pine, 10)
    # A small copper half-canopy leaves the water in view.
    with at(0, 0.366, 1.771):
        for s in (-1, 1):
            with at(0.518 * s, 0, 0.246, ry=s * 26):
                box(0, 0, -0.051, 1.247, 1.124, 0.123, mahogany, edge=0.022)
                for i in range(5):
                    box(0, 0.215 * (i - 2), 0.07, 1.224, 0.209, 0.083, (red, rose)[i % 2])
        rod((0, -0.529, 0.561), (0, 0.633, 0.561), 0.103, gold)
    with at(0, -0.412, 2.116, rx=57):
        wheel(0, 0, -0.071, 0.428, 0.123, mahogany, 14)
        coin(0, 0, 0.109, 0.394)
    for s in (-1, 1):
        for i in (-2, -1, 0, 1):
            x, y = (0.89 + 0.044 * sin(i * 2)) * s, 0.21 * i
            gem(x, y, 0.149, 0.191, 0.168, 0.184, jade if i % 2 else pine)
            if i % 2:
                gem(x, y, 0.304, 0.083, 0.079, 0.082, pink)


def drawbridge():
    # Twin watchtowers frame a recessed gate. The lowering bridge crosses a moat.
    box(0, 0, 0, 2.737, 1.842, 0.112, pine, edge=0.017)
    box(0, -0.478, 0.114, 2.696, 0.847, 0.033, sky)
    box(0, 0.416, 0.111, 2.561, 0.924, 0.172, stone)
    box(0, 0.442, 0.261, 1.794, 0.728, 1.231, chalk, edge=0.018)
    with at(0, 0.064, 0.251, rx=90):
        arch = [
            (-0.512, 0),
            (-0.511, 0.702),
            (-0.436, 0.886),
            (-0.241, 1.046),
            (0, 1.108),
            (0.241, 1.046),
            (0.436, 0.886),
            (0.511, 0.702),
            (0.512, 0),
        ]
        relief(scale(arch, 1.103), -0.094, 0.128, stone)
        relief(arch, 0.027, 0.065, ink)
        for i in range(-2, 3):
            box(0.159 * i, 0.723, 0.074, 0.051, 0.396 - abs(i) * 0.073, 0.064, iron)
        box(0, 0.899, 0.122, 0.923, 0.071, 0.044, iron)
    for x in (-0.397, 0, 0.397):
        box(x, 0.431, 1.459, 0.258, 0.718, 0.224, stone, edge=0.014)
    for s in (-1, 1):
        x = 0.966 * s
        lathe(
            x, 0.321, 0.219, [(0, 0.479), (0.227, 0.466), (0.299, 0.39), (1.343, 0.383)], stone, 10
        )
        wheel(x, 0.321, 0.661, 0.394, 0.838, chalk, 10)
        wheel(x, 0.321, 1.436, 0.443, 0.107, gold, 10)
        wheel(x, 0.321, 1.54, 0.469, 0.132, night, 10)
        lathe(x, 0.321, 1.663, [(0, 0.541), (0.236, 0.397), (0.786, 0.052)], blue, 10)
        wheel(x, 0.321, 1.694, 0.533, 0.061, sky, 10)
        for j in range(0, 10, 2):
            t = tau * j / 10
            rod((x + 0.512 * cos(t), 0.321 + 0.512 * sin(t), 1.72), (x, 0.321, 2.486), 0.017, night)
        banner(x, 0.321, 2.416, 0.432, 0.189)
        box(x, -0.076, 0.889, 0.154, 0.064, 0.308, night)
        for yy in (-0.707, -0.467):
            stroke(
                [(x - 0.222, yy, 0.164), (x - 0.022, yy + 0.049, 0.162), (x + 0.177, yy, 0.162)],
                0.022,
                mint,
            )
        stroke(
            [(0.556 * s, -0.022, 0.876), (0.484 * s, -0.381, 0.451), (0.476 * s, -0.888, 0.247)],
            0.035,
            night,
        )
        bolt(0.556 * s, -0.022, 0.876, 0.073)
    with at(0, 0.011, 0.26, rx=4):
        for j in range(6):
            box(0, -0.169 * j - 0.103, -0.081, 1.042, 0.158, 0.101, honey if j % 2 else wood)
        for s in (-1, 1):
            box(0.438 * s, -0.524, 0.009, 0.089, 1.05, 0.046, earth)
            for y in (-0.897, -0.448, -0.164):
                bolt(0.434 * s, y, 0.057, 0.04)


def owl():
    # The face is tipped up toward the overhead player. A wax seal pins the letter.
    gem(0, 0.066, 0.826, 0.776, 0.572, 0.897, earth, 12)
    gem(0, -0.193, 0.835, 0.718, 0.536, 0.722, stone, 12)
    for s in (-1, 1):
        with at(0.826 * s, 0.056, 0.88, ry=s * 21):
            gem(0, 0, 0, 0.381, 0.484, 0.788, pine, 10)
            for i in (-1, 0, 1):
                with at(i * 0.164, -0.269, 0, ry=-10 * i):
                    gem(0, 0, -0.163 + 0.115 * i * s, 0.151, 0.196, 0.57, jade, 7)
        for i in (-1, 0, 1):
            gem(0.343 * s + 0.136 * i, -0.277, 0.143, 0.099, 0.247, 0.141, gold)
    with at(0, -0.721, 0.519, rx=49, rz=-6):
        relief(rounded(1.584, 0.842, 0.055), -0.106, 0.113, mahogany)
        relief(rounded(1.462, 0.731, 0.041), -0.019, 0.066, chalk)
        for s in (-1, 1):
            stroke([(0.724 * s, -0.343, 0.052), (0, 0.091, 0.057)], 0.023, stone)
        relief([(-0.731, 0.362), (0.731, 0.362), (0, -0.109)], 0.059, 0.052, stone)
        relief([(-0.724, 0.365), (0.729, 0.365), (0, -0.035)], 0.106, 0.016, chalk)
        wheel(0, -0.057, 0.12, 0.167, 0.051, red, 10)
        wheel(0, -0.057, 0.162, 0.131, 0.032, rose, 10)
        with at(0, -0.057, 0.199, s=0.083):
            badge()
    gem(0, 0.122, 1.612, 0.961, 0.69, 0.832, wood, 12)
    with at(0, -0.287, 1.612, rx=46):
        for s in (-1, 1):
            crest = [(0.522, 0.51), (0.915, 0.749), (1.071, 0.984), (0.981, 0.493), (0.878, 0.257)]
            relief([(s * x, y) for x, y in crest], -0.248, 0.309, earth)
            gem(0.354 * s, 0.037, 0.101, 0.579, 0.559, 0.216, mahogany, 12)
            gem(0.354 * s, 0.069, 0.184, 0.55, 0.529, 0.231, chalk, 12)
            wheel(0.401 * s, 0.061, 0.347, 0.353, 0.092, earth)
            wheel(0.401 * s, 0.061, 0.435, 0.308, 0.069, yellow)
            gem(0.387 * s, 0.062, 0.512, 0.248, 0.274, 0.084, ink, 12)
            gem(0.387 * s - 0.091, 0.164, 0.597, 0.076, 0.077, 0.035, ice)
            gem(0.387 * s + 0.121, 0.017, 0.588, 0.034, 0.04, 0.023, ice, 6)
            stroke(
                [
                    (0.123 * s, 0.358, 0.444),
                    (0.34 * s, 0.461, 0.437),
                    (0.656 * s, 0.463, 0.439),
                    (0.844 * s, 0.612, 0.367),
                ],
                0.057,
                mahogany,
            )
            for j in range(2):
                gem((0.512 + j * 0.145) * s, -0.337, 0.231, 0.045, 0.081, 0.023, honey, 6)
        # Gold folded beak.
        mesh(
            [
                (-0.146, -0.092, 0.402),
                (0.146, -0.092, 0.402),
                (0, -0.116, 0.667),
                (0, -0.374, 0.462),
                (0, 0.016, 0.411),
            ],
            [(0, 3, 2), (2, 3, 1), (0, 2, 4), (2, 1, 4)],
            [orange, gold, sun, gold],
        )
        with at(0.003, 0.655, 0.216, ry=-5):
            gem(0, 0.149, -0.088, 0.766, 0.431, 0.393, night, 12)
            box(0, 0.026, 0.074, 1.232, 0.318, 0.261, blue, edge=0.026)
            gem(0, -0.154, 0.278, 0.699, 0.113, 0.285, night, 12)
            stroke([(-0.563, -0.046, 0.346), (0, -0.071, 0.419), (0.56, -0.046, 0.346)], 0.031, sun)
            with at(0, 0.103, 0.358, s=0.143):
                badge()


def feather():
    # Two rows of angular vanes wrapped around a curved shaft.
    with at(-0.822, -0.513, 0.14, rx=61, rz=-34):
        contour = [
            (-0.081, 0.375),
            (-0.372, 0.53),
            (-0.61, 0.908),
            (-0.316, 0.801),
            (-0.624, 1.182),
            (-0.672, 1.553),
            (-0.522, 1.952),
            (-0.39, 1.611),
            (-0.334, 2.143),
            (-0.083, 2.593),
            (-0.051, 2.196),
            (0.188, 2.759),
            (0.414, 2.983),
        ]
        opposite = [
            (0.108, 0.342),
            (0.391, 0.688),
            (0.724, 0.814),
            (0.91, 1.141),
            (0.578, 1.03),
            (1.026, 1.43),
            (1.169, 1.864),
            (0.911, 1.658),
            (1.011, 2.093),
            (0.914, 2.452),
            (0.743, 2.23),
            (0.761, 2.637),
            (0.414, 2.983),
        ]
        spine = [
            (0, 0, 0.041),
            (0.016, 0.483, 0.117),
            (0.056, 0.957, 0.214),
            (0.191, 1.484, 0.272),
            (0.345, 1.956, 0.283),
            (0.396, 2.532, 0.209),
            (0.414, 2.983, 0.019),
        ]
        shape = contour + opposite[-2::-1]
        relief(
            [((x - 0.21) * 1.074 + 0.21, (y - 1.5) * 1.051 + 1.5) for x, y in shape],
            -0.124,
            0.136,
            mahogany,
        )
        for side, cols, steps in (
            (
                contour,
                (red, rose, "fb6850", orange),
                (0.58, 0.86, 1.09, 1.37, 1.96, 2.34, 2.76, 3.02, 3.49, 3.96, 4.17, 5.11),
            ),
            (
                opposite,
                ("b32448", red, rose, "ff694a"),
                (0.58, 0.76, 0.96, 1.21, 1.49, 1.94, 2.29, 2.74, 3.42, 3.91, 4.2, 4.71),
            ),
        ):
            mids = []
            for t in steps:
                a = int(t)
                mids.append(V(spine[a]).lerp(V(spine[a + 1]), t - a))
            for j in range(11):
                a, b = (V((*pt, 0.027)) for pt in side[j : j + 2])
                p, q = mids[j], mids[j + 1]
                # Separate adjacent vanes at the warm gold core.
                part = j // 3
                u, v = a.lerp(p, 0.61), b.lerp(q, 0.61)
                mesh(
                    [a, b, u, v, p, q],
                    [(0, 1, 3, 2), (2, 3, 5, 4)],
                    [cols[part], orange if j < 6 else gold],
                )
                if j in (1, 4, 8):
                    stroke([b, v, q], 0.025, red)
            mesh([(*side[11], 0.027), (*side[-1], 0.027), mids[11]], [(0, 1, 2)], gold)
        for j, (p, q) in enumerate(zip(spine, spine[1:])):
            rod(p, q, 0.074 - 0.008 * j, sun, 8, 0.069 - 0.008 * j)
        for x, y, z, k in [
            (-0.706, 0.295, 0.14, 0.109),
            (-1.087, 1.304, 0.13, 0.223),
            (0.826, 0.234, 0.124, 0.18),
            (1.322, 1.019, 0.193, 0.113),
            (-0.477, 2.731, 0.162, 0.097),
        ]:
            with at(x, y, z, s=k):
                badge(4, sun, gold)


# All token bows and front bumpers point east (+X) in the runtime mesh.
def axle(x, y, r, metal=gold, c=mahogany, spokes=True):
    rod((x, -y, r), (x, y, r), r * 0.27, ink)
    for s in (-1, 1):
        with at(x, s * y, r, rx=-90 * s, s=r):
            wheel(0, 0, -0.218, 1, 0.406, ink, 12)
            wheel(0, 0, -0.137, 1.01, 0.244, metal, 12)
            wheel(0, 0, 0.173, 0.871, 0.079, metal, 12)
            wheel(0, 0, 0.233, 0.749, 0.036, c, 12)
            if spokes:
                for angle in (0, 45, 90, 135):
                    with at(rz=angle):
                        box(0, 0, 0.265, 0.118, 1.614, 0.062, metal)
            wheel(0, 0, 0.274, 0.32, 0.175, ink, 10)
            wheel(0, 0, 0.413, 0.217, 0.099, metal, 8)


def coach():
    axle(-0.802, 0.817, 0.563)
    axle(0.952, 0.817, 0.419)
    box(0.026, 0, 0.474, 2.402, 1.218, 0.192, mahogany, edge=0.029)
    box(0.933, 0, 0.676, 0.496, 1.134, 0.188, gold)
    box(0.939, 0, 0.843, 0.421, 1.091, 0.076, red)
    box(-1.017, 0, 0.583, 0.496, 0.976, 0.391, earth, edge=0.037)
    with at(-0.106, 0, 0.621):
        # Coachwork swells below the sill and recedes at the roof.
        rows = []
        for w, d, z in (
            (1.227, 1.041, 0),
            (1.88, 1.397, 0.311),
            (1.975, 1.396, 0.62),
            (1.676, 1.251, 1.321),
            (1.883, 1.369, 1.395),
            (1.342, 0.837, 1.609),
            (0.581, 0.482, 1.72),
        ):
            rows.append([(x, y, z) for x, y in rounded(w, d, 0.203)])
        loft(
            rows,
            [gold] * 16
            + [owner] * 16
            + [night] * 16
            + [gold] * 16
            + [owner] * 32
            + [mahogany, owner],
        )
        for j in (1, 2, 3, 4):
            stroke(rows[j], 0.037, gold if j % 2 else ink, True)
        for j in (0, 3, 4, 7, 8, 11, 12, 15):
            stroke([row[j] for row in rows[1:4]], 0.037, sun)
        for s in (-1, 1):
            for x in (-0.319, 0.319):
                rod((x, 0.696 * s, 0.592), (x, 0.628 * s, 1.34), 0.041, gold)
                rod((0.964 * s, x, 0.599), (0.843 * s, x, 1.312), 0.033, gold)
            with at(0, -s * 0.713, 0.497, rx=90 * s, s=0.163):
                badge(5, gold, sun)
            for x in (-0.708, 0.708):
                rod((x, 0.784 * s, 0.874), (x, 0.734 * s, 1.214), 0.069, ink)
                gem(x, 0.795 * s, 1.056, 0.119, 0.112, 0.143, lemon)
        # Six-pointed raised crown on the roof.
        wheel(0, 0, 1.69, 0.331, 0.131, gold, 12)
        wheel(0, 0, 1.794, 0.257, 0.054, red, 12)
        crest = [
            (x, y, 2.14 if j % 2 else 1.896)
            for j, (x, y, _) in enumerate(circle(0, 0, 0, 0.398, 12))
        ]
        loft([circle(0, 0, 1.781, 0.301), crest], gold, False)
        stroke(crest, 0.023, orange, True)
        for i in range(1, 12, 2):
            bolt(*crest[i], 0.058)
        gem(0, 0, 1.863, 0.251, 0.251, 0.231, red, 12)


def carpet():
    # Each woven band shares its curved seam with the adjoining band.
    stations = [
        (-1.324, 0.528),
        (-1.21, 0.421),
        (-1.093, 0.278),
        (-0.885, 0.193),
        (-0.578, 0.184),
        (-0.313, 0.246),
        (0, 0.355),
        (0.347, 0.417),
        (0.543, 0.39),
        (0.884, 0.27),
        (1.121, 0.348),
        (1.288, 0.591),
        (1.368, 0.861),
    ]
    bands = [-0.814, -0.748, -0.662, -0.567, 0, 0.567, 0.662, 0.748, 0.814]
    rows = [[(x, y, z + 0.067 * y * y) for y in bands] for x, z in stations]
    for i in range(len(rows) - 1):
        for j in range(len(bands) - 1):
            distance = min(j, len(bands) - j - 2, i, len(rows) - i - 2)
            c = (ink, gold, night, owner)[distance]
            mesh(
                [rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]], [(0, 1, 2, 3)], c
            )
    for edge in (0, -1):
        stroke([row[edge] for row in rows], 0.031, plum)
        stroke(rows[edge], 0.034, gold)
        for j in range(7):
            x, z = stations[edge]
            y = (j - 3) * 0.238
            d = 1 if edge < 0 else -1
            p = (x, y, z)
            q = (x + 0.127 * d, y, z - 0.104)
            rod(p, q, 0.026, gold)
            rod(q, (x + 0.211 * d, y * 0.98, z - 0.3), 0.026, sun, 6, 0.069)
            bolt(*q, 0.05)
        for i in range(3, 9):
            x, z = stations[i]
            bolt(x, 0.624 * (1 if edge < 0 else -1), z + 0.031, 0.042)
    with at(0, 0, 0.434, ry=-16, s=0.554):
        with at(rz=45):
            emblem(star(8, 0.677), gold, night, 1.175, 0.118)
        with at(z=0.093, s=0.758):
            badge(8, sun, lemon)
        gem(0, 0, 0.359, 0.19, 0.19, 0.145, rose, 6)
    for x, z in ((-0.732, 0.244), (0.672, 0.437)):
        with at(x, 0, z, s=0.151):
            badge(4)
    for x, y, z, k in (
        (-1.018, 0.49, 0.849, 0.202),
        (0.783, -0.573, 0.838, 0.183),
        (-0.717, -0.656, 0.652, 0.098),
    ):
        with at(x, y, z, rx=31, s=k):
            badge(4, lemon, gold)


def hull(c, border):
    # Fold a keel up to both swept ends.
    ends = [
        (-1.466, 0.022, 0.712),
        (-1.112, 0.408, 0.236),
        (-0.675, 0.602, 0.093),
        (0.294, 0.612, 0.074),
        (0.827, 0.501, 0.141),
        (1.181, 0.289, 0.251),
        (1.487, 0.026, 0.749),
    ]
    rows = []
    for width, h, bend in (
        (0.116, 0, 1),
        (0.833, 0.226, 0.796),
        (1, 0.492, 0.72),
        (0.803, 0.506, 0.681),
        (0.712, 0.211, 0.707),
    ):
        ring = [
            (x, d * s * width, h + t * bend)
            for s, side in ((-1, ends), (1, ends[::-1]))
            for x, d, t in side
        ]
        rows.append(ring)
    loft(rows, [ink] * 14 + [c] * 14 + [border] * 14 + [earth] * 14 + [mahogany, wood])
    stroke(rows[2], 0.043, border, True)
    return rows


def gondola():
    hull(night, gold)
    # Pleated owner-colored canopy above a plush bench.
    box(-0.213, 0, 0.466, 1.032, 0.781, 0.129, red, edge=0.029)
    box(-0.672, 0, 0.579, 0.152, 0.823, 0.38, plum)
    for s in (-1, 1):
        for x in (-0.699, 0.147):
            rod((x, 0.459 * s, 0.465), (x, 0.443 * s, 1.244), 0.036, gold)
        with at(-0.278, 0.524 * s, 1.22, rx=-90 * s):
            for k in range(4):
                x = (k - 1.5) * 0.267
                gem(x, -s * 0.019, 0.02, 0.147, 0.121, 0.055, gold if k % 2 else lemon)
    for j in range(5):
        x = -0.867 + 0.242 * j
        poly = [(x, y, 1.391 - 0.497 * y * y) for y in (-0.581, -0.339, 0, 0.339, 0.581)]
        outline = poly + [(a + 0.241, y, z) for a, y, z in poly[::-1]]
        mesh(outline, [(j, j + 1, 8 - j, 9 - j) for j in range(4)], owner if j % 2 == 0 else chalk)
        stroke(poly, 0.017, night)
    box(0.666, 0, 0.381, 0.172, 0.768, 0.092, honey)
    with at(0, -0.011, 0, rx=90):
        relief(
            [
                (1.347, 0.617),
                (1.557, 1.168),
                (1.512, 1.394),
                (1.318, 1.577),
                (1.547, 1.617),
                (1.752, 1.483),
                (1.683, 1.375),
                (1.596, 1.201),
                (1.469, 0.779),
            ],
            0,
            0.098,
            silver,
        )
        for j in range(3):
            box(1.568 - j * 0.026, 1.196 - j * 0.129, 0.034, 0.282, 0.066, 0.076, gold)
        stroke(
            [(-1.373, 0.749, 0.026), (-1.526, 1.135, 0.026), (-1.434, 1.423, 0.026)], 0.062, gold
        )
        bolt(-1.449, 1.437, 0.024, 0.081)
    rod((-0.943, -0.776, 0.057), (0.988, -0.387, 0.854), 0.043, wood)
    rod((-1.36, -0.868, 0.018), (-0.873, -0.761, 0.107), 0.123, earth, 6, 0.065)


def minecart():
    for x in (-0.784, 0.784):
        axle(x, 0.598, 0.391, silver, shadow, False)
    box(0, 0, 0.436, 2.476, 1.482, 0.137, iron, edge=0.036)
    box(0, 0, 0.558, 1.747, 1.169, 0.953, owner, (2.406, 1.498), 0.044)
    for s in (-1, 1):
        for x in (-0.651, 0.656):
            rod((x, 0.573 * s, 0.568), (x, 0.786 * s, 1.489), 0.069, night, 6)
            for z, y in ((0.769, 0.678), (1.364, 0.822)):
                gem(x, y * s, z, 0.069, 0.069, 0.069, silver, 6)
        with at(0, 0.69 * s, 1.037, rx=-78 * s, s=0.322):
            emblem([(0, 0.954), (-0.88, 0.011), (0, -0.89), (0.857, 0.006)], sun, ink, 1.19, 0.122)
            stroke(
                [(-0.409, 0.339, 0.158), (-0.071, 0.397, 0.158), (0.42, 0.269, 0.158)], 0.098, ink
            )
            stroke([(0, 0.42, 0.158), (0.209, -0.483, 0.158)], 0.086, ink)
    box(0, 0, 1.484, 2.508, 1.585, 0.126, shadow, edge=0.04)
    box(0, 0, 1.609, 2.424, 1.498, 0.046, owner, edge=0.014)
    box(0, 0, 1.652, 2.226, 1.312, 0.027, ink)
    for x, y, k in (
        (-0.821, -0.246, 0.314),
        (-0.516, 0.331, 0.422),
        (-0.314, -0.24, 0.464),
        (0.681, 0.311, 0.445),
        (0.857, -0.239, 0.363),
    ):
        gem(x, y, 1.621, k, k, k * 0.78, night, 7)
    for x, y, z, k, c, tip, rx, ry in (
        (-0.724, 0.101, 1.743, 0.346, sky, ice, -23, -44),
        (0.511, -0.142, 1.64, 0.306, sea, mint, 22, 29),
        (0.021, 0.079, 1.753, 0.48, blue, sky, -11, 9),
        (-0.18, -0.372, 1.741, 0.281, pink, "ffd0e1", 27, -23),
    ):
        with at(x, y, z, rx=rx, ry=ry, s=k):
            lathe(
                0,
                0,
                0,
                [(-0.591, 0.61), (1.146, 0.601), (1.925, 0.03)],
                [c] * 6 + [tip] * 6 + [night, tip],
                6,
            )
            stroke([(-0.264, -0.532, 0.148), (-0.264, -0.532, 0.925)], 0.042, ice)


def sleigh():
    # Curled gilt runners and changing tapers on the carved cheeks.
    for s in (-1, 1):
        y = 0.68 * s
        stroke(
            [
                (-1.344, y, 0.099),
                (-1.121, y, 0.055),
                (0.879, y, 0.055),
                (1.239, y, 0.153),
                (1.459, y, 0.402),
                (1.457, y, 0.623),
                (1.319, y, 0.697),
                (1.182, y, 0.604),
            ],
            0.071,
            gold,
        )
        for x in (-0.811, 0.7):
            rod((x, y, 0.055), (x + 0.125, y, 0.593), 0.044, orange)
            rod((x, y, 0.055), (x - 0.249, y, 0.593), 0.044, gold)
        with at(0, y, 0, rx=-90 * s):

            def side(x, z):
                return (x, -s * z)

            outline = [
                (-1.113, 0.395),
                (0.895, 0.411),
                (1.046, 0.512),
                (1.145, 0.921),
                (1.006, 1.011),
                (0.797, 1.056),
                (0.578, 0.761),
                (0.311, 0.767),
                (-0.174, 1.002),
                (-0.648, 1.411),
                (-0.921, 1.565),
                (-1.271, 1.581),
                (-1.393, 1.466),
                (-1.197, 1.324),
            ]
            relief([side(x, y) for x, y in outline], -0.071, 0.136, owner)
            stroke([(*side(x, y), 0.063) for x, y in outline], 0.05, gold, True)
            for x, z, k in ((-0.718, 1.036, 0.245), (-0.256, 0.749, 0.113), (0.666, 0.629, 0.104)):
                with at(x, -s * z, 0.097, s=k):
                    badge(6, chalk, lemon)
    box(-0.129, 0, 0.481, 2.096, 1.342, 0.146, mahogany)
    box(0.068, 0, 0.615, 1.569, 1.202, 0.137, red)
    box(1.016, 0, 0.523, 0.163, 1.386, 0.427, owner, edge=0.018)
    rod((1.013, -0.761, 0.977), (1.013, 0.776, 0.977), 0.079, gold)
    rod((-1.193, -0.719, 1.497), (-1.193, 0.716, 1.497), 0.111, chalk)
    box(-1.067, 0, 0.561, 0.183, 1.356, 0.836, owner)
    for x, y, w, h, c, trim, rz in (
        (-0.598, -0.297, 0.562, 0.656, blue, sun, -9),
        (-0.573, 0.261, 0.662, 0.918, jade, rose, 8),
        (0.134, 0.108, 0.572, 0.521, rose, lemon, -14),
    ):
        with at(x, y, 0.722, rz=rz):
            box(0, 0, 0, w, w, h, c, edge=0.017)
            for angle in (0, 90):
                with at(rz=angle):
                    box(0, 0, 0.011, w + 0.034, 0.109, h + 0.01, trim)
                    stroke(
                        [
                            (0, 0, h),
                            (0.131, 0.012, h + 0.113),
                            (0.174, 0.026, h + 0.048),
                            (0, 0, h + 0.017),
                        ],
                        0.029,
                        trim,
                    )
            bolt(0, 0, h + 0.075, 0.067)


def airship():
    # Tapered silk gasbag with a pair of brass hoop races.
    with at(0, 0, 1.415, ry=90):
        profile = [
            (-1.452, 0.106),
            (-1.241, 0.344),
            (-0.881, 0.564),
            (-0.338, 0.708),
            (0.318, 0.732),
            (0.741, 0.652),
            (1.05, 0.526),
            (1.293, 0.311),
            (1.353, 0.066),
        ]
        rings = [circle(0, 0, z, r, 12, pi / 12) for z, r in profile]
        loft(rings, [owner, chalk, owner, owner, chalk, owner] * 16 + [gold, gold])
        for j in range(12):
            stroke([ring[j] for ring in rings], 0.016, night)
        for i in (2, 5):
            z, r = profile[i]
            lathe(0, 0, z, [(-0.088, r + 0.023), (0.088, r + 0.039)], gold, 16)
            lathe(0, 0, z, [(-0.044, r + 0.033), (0.032, r + 0.041)], mahogany, 16)
        gem(0, 0, 1.319, 0.195, 0.194, 0.139, gold)
        for k in (0, 90, 180, 270):
            with at(rz=k):
                fin = [(0, -1.236), (-0.639, -1.636), (-0.673, -1.249), (-0.455, -0.803)]
                with at(rx=90):
                    relief(fin, -0.041, 0.082, night)
                    stroke([(x, z, 0.044) for x, z in fin], 0.019, gold, True)
    box(-0.077, 0, 0.023, 1.23, 0.626, 0.368, earth, (1.713, 0.729), 0.024)
    box(-0.077, 0, 0.355, 1.756, 0.788, 0.088, gold)
    box(-0.14, 0, 0.447, 0.982, 0.539, 0.262, night)
    for s in (-1, 1):
        for x in (-0.463, -0.222, 0.018, 0.258):
            with at(x, 0.344 * s, 0.249, rx=-90 * s):
                wheel(0, 0, 0, 0.077, 0.046, gold, 8)
                wheel(0, 0, 0.044, 0.053, 0.041, sky, 8)
        for dx in (-0.784, 0.652):
            rod((dx, 0.329 * s, 0.393), (dx, 0.544 * s, 1.254), 0.037, mahogany)
            # Outrigger and two-bladed paddle propeller.
        rod((0, 0, 0.406), (0, 0.801 * s, 0.514), 0.057, gold)
        with at(0, 0.814 * s, 0.542, rx=-90 * s):
            for j in (0, 120, 240):
                with at(rz=j):
                    relief(
                        [
                            (-0.04, 0),
                            (-0.131, 0.251),
                            (-0.095, 0.429),
                            (0.041, 0.442),
                            (0.096, 0.296),
                            (0.035, 0),
                        ],
                        0,
                        0.051,
                        wood,
                    )
            gem(0, 0, 0.033, 0.126, 0.125, 0.123, gold)


def locomotive():
    # Short-wheelbase steam locomotive. The owner tint spans the boiler and cab.
    for x in (0.776, 0.192, -0.684):
        axle(x, 0.624, 0.308 if x > 0 else 0.443, iron, red)
    for s in (-1, 1):
        y = 0.851 * s
        rod((-0.69, y, 0.416), (0.788, y, 0.306), 0.061, silver)
        for x in (0.776, 0.192, -0.684):
            gem(x, y, 0.331 - 0.079 * x, 0.096, 0.051, 0.102, orange, 8)
    box(-0.069, 0, 0.477, 2.597, 1.316, 0.202, night, edge=0.028)
    box(-0.071, 0, 0.676, 2.581, 1.351, 0.1, rose)
    with at(0, 0, 1.124, ry=90):
        wheel(0, 0, -0.416, 0.451, 1.593, owner)
        for z in (-0.173, 0.133, 0.831, 1.125):
            wheel(0, 0, z, 0.466, 0.072, ink)
            wheel(0, 0, z + 0.021, 0.481, 0.032, gold)
        wheel(0, 0, 1.189, 0.436, 0.089, iron)
        wheel(0, 0, 1.255, 0.371, 0.077, night)
        wheel(0, 0, 1.328, 0.254, 0.034, shadow)
        bolt(0, 0, 1.369, 0.116)
    box(-0.83, 0, 0.745, 1.136, 1.266, 0.637, owner, edge=0.017)
    box(-0.83, 0, 1.345, 1.156, 1.29, 0.657, ink, edge=0.018)
    for s in (-1, 1):
        for x in (-1.247, -0.819, -0.402):
            box(x, 0.642 * s, 1.331, 0.083, 0.093, 0.661, gold)
        box(-0.831, 0.656 * s, 1.847, 0.868, 0.044, 0.089, gold)
        box(-0.247, 0.449 * s, 1.545, 0.069, 0.239, 0.314, sky)
        with at(-0.849, 0.656 * s, 1.058, rx=-90 * s, s=0.184):
            badge()
    box(-0.838, 0, 1.934, 1.311, 1.546, 0.131, night, (1.21, 1.361), 0.024)
    box(-0.838, 0, 2.043, 1.21, 1.356, 0.109, owner, (1.091, 1.227), 0.017)
    for x in (-1.211, -0.945, -0.696, -0.429):
        box(x, 0, 2.143, 0.057, 1.211, 0.051, gold)
    lathe(0.762, 0, 1.467, [(0, 0.219), (0.293, 0.175), (0.551, 0.353), (0.62, 0.363)], night, 12)
    wheel(0.762, 0, 2.067, 0.367, 0.083, gold, 12)
    wheel(0.762, 0, 2.136, 0.292, 0.041, ink, 12)
    wheel(0.147, 0, 1.528, 0.165, 0.126, orange, 12)
    gem(0.147, 0, 1.681, 0.202, 0.2, 0.174, gold, 10)
    with at(1.131, 0, 1.568, ry=90):
        wheel(0, 0, -0.068, 0.182, 0.218, night, 12)
        wheel(0, 0, 0.138, 0.139, 0.038, lemon, 12)
    # Slatted iron cowcatcher.
    for j in range(-3, 4):
        rod((1.482 - 0.043 * abs(j), j * 0.195, 0.182), (1.173, j * 0.155, 0.571), 0.053, red, 6)
    stroke([(1.331, -0.564, 0.177), (1.519, 0, 0.138), (1.332, 0.564, 0.177)], 0.047, ink)


def longship():
    hull(earth, gold)
    for s in (-1, 1):
        for j in range(4):
            x = -0.789 + 0.462 * j
            with at(x, 0.571 * s, 0.506, rx=-87 * s):
                wheel(0, 0, 0, 0.255, 0.052, ink, 12)
                wheel(0, 0, 0.046, 0.216, 0.046, owner if j % 2 else rose, 12)
                bolt(0, 0, 0.107, 0.076)
    # Gilded dragon head with an open jaw, horn and dark eye.
    with at(0, -0.084, 0, rx=90):
        head = [
            (1.143, 0.593),
            (1.295, 1.111),
            (1.126, 1.397),
            (1.268, 1.517),
            (1.143, 1.718),
            (1.453, 1.574),
            (1.647, 1.432),
            (1.867, 1.42),
            (1.969, 1.269),
            (1.89, 1.139),
            (1.539, 1.228),
            (1.532, 0.709),
        ]
        relief(head, -0.036, 0.186, gold)
        relief([(1.45, 1.246), (1.838, 1.044), (1.784, 0.972), (1.304, 1.04)], 0, 0.116, orange)
        for z in (-0.069, 0.146):
            wheel(1.474, 1.369, z, 0.081, 0.04, night, 8)
        stroke(
            [
                (-1.243, 0.674, 0.034),
                (-1.49, 0.964, 0.035),
                (-1.492, 1.189, 0.033),
                (-1.314, 1.263, 0.034),
                (-1.229, 1.095, 0.035),
            ],
            0.093,
            orange,
        )
    rod((-0.088, 0, 0.296), (0.051, 0.591, 2.34), 0.061, mahogany)
    banner(0.051, 0.591, 2.31, 0.61, 0.243)
    with at(-0.1, -0.094, 1.081, rx=63, rz=-11):
        # Bowed square sail, cut from seven broad vertical panels.
        for j in range(7):
            x = (j - 3.5) * 0.283
            rows = [
                [(a, y + 0.126 * a * a, z - 0.117 * a * a) for a in (x, x + 0.283)]
                for y, z in ((-0.124, 0.133), (0.318, 0.368), (0.768, 0.399), (1.362, 0.066))
            ]
            points = sum(rows, [])
            mesh(
                points,
                [(i, i + 1, i + 3, i + 2) for i in (0, 2, 4)],
                owner if j % 2 == 0 else chalk,
            )
            stroke(points[::2], 0.014)
            for row in (rows[0], rows[-1]):
                stroke(row, 0.031, gold)
        rod((-1.108, 1.45, -0.033), (1.102, 1.45, -0.033), 0.042, earth)
        with at(0, 0.622, 0.406, s=0.349):
            badge(6, sun, gold)


# Six identical flat landing rims carry the load. The themed illustrations and
# pips are thin inlays below the rims, so no ornament changes the roll envelope.
# Theme = body, bezel, inset face, primary accent, secondary accent, pips.
die_styles = {
    "ivory": (earth, honey, chalk, "c88446", red, ink),
    "royal": ("201247", gold, "2540a2", sun, sky, ice),
    "fire": ("3e1025", "f25b1b", "a32029", gold, rose, lemon),
    "glacier": ("156b97", ice, "77ddf6", ice, "2b94d4", "132559"),
    "floral": ("831351", pink, "fff2e0", "e84b87", pine, "ac1758"),
    "celestial": ("1a1036", violet, "24204e", sun, "9859dc", mint),
    "haunted": ("101229", jade, "352447", "78f097", "825cc9", "d5ffe3"),
    "mechanical": ("191d31", "cf8e56", "364255", gold, iron, lemon),
}


def inlay(points, z, c):
    poly = winding(points)
    mesh([(x, y, z) for x, y in poly], [tuple(range(len(poly)))], c)


def oval(x, y, r, s, z, c, n=14):
    inlay([(x + r * cos(tau * j / n), y + s * sin(tau * j / n)) for j in range(n)], z, c)


def illustration(style, a, b, number):
    # Three thin planes above the lacquer. The single pip has a heraldic frame.
    if number == 1:
        if style == "ivory":
            for s in (-1, 1):
                for j in range(7):
                    with at(rz=s * (27 + j * 18)):
                        with at(0, -0.478, 0, rz=-s * 38):
                            inlay([(-0.066, 0.015), (0, 0.161), (0.067, 0), (0, -0.179)], 0.971, a)
            inlay(scale(star(4), 0.411), 0.974, b)
        if style == "royal":
            crest = [
                (-0.582, 0.645),
                (-0.311, 0.433),
                (0, 0.672),
                (0.311, 0.433),
                (0.582, 0.645),
                (0.404, 0.28),
                (-0.404, 0.28),
            ]
            inlay(crest, 0.971, a)
            inlay([(0, 0.588), (-0.092, 0.46), (0, 0.329), (0.092, 0.46)], 0.973, red)
            inlay(
                [(-0.514, 0.226), (-0.421, -0.338), (0, -0.608), (0.421, -0.338), (0.514, 0.226)],
                0.973,
                b,
            )
            inlay(
                [(-0.414, 0.216), (-0.336, -0.27), (0, -0.508), (0.336, -0.27), (0.414, 0.216)],
                0.975,
                blue,
            )
        if style == "fire":
            outer = [
                (-0.48, -0.313),
                (-0.581, 0.067),
                (-0.457, 0.416),
                (-0.356, 0.183),
                (-0.142, 0.453),
                (-0.18, 0.734),
                (0.11, 0.578),
                (0.317, 0.227),
                (0.429, 0.501),
                (0.559, 0.087),
                (0.454, -0.315),
                (0.327, -0.521),
                (0.015, -0.646),
                (-0.272, -0.558),
            ]
            inlay(outer, 0.971, "ff6223")
            inlay(scale(outer, 0.759), 0.974, a)
        if style == "glacier":
            for j in range(6):
                with at(rz=60 * j):
                    inlay(
                        [
                            (-0.057, 0),
                            (-0.057, 0.381),
                            (-0.193, 0.48),
                            (-0.183, 0.552),
                            (-0.053, 0.489),
                            (0, 0.694),
                            (0.053, 0.489),
                            (0.183, 0.552),
                            (0.193, 0.48),
                            (0.057, 0.381),
                            (0.057, 0),
                        ],
                        0.972 + 0.00021 * j,
                        a,
                    )
            inlay(scale(star(6, 0.762), 0.362), 0.976, b)
        if style == "floral":
            for j in range(5):
                with at(rz=j * 72):
                    inlay(
                        [
                            (0, 0.137),
                            (-0.228, 0.418),
                            (-0.183, 0.567),
                            (-0.062, 0.628),
                            (0, 0.557),
                            (0.082, 0.626),
                            (0.181, 0.589),
                            (0.219, 0.412),
                        ],
                        0.97 + 0.0004 * j,
                        a,
                    )
                    inlay(
                        [(0, 0.138), (-0.097, 0.325), (0.02, 0.482), (0.096, 0.303)],
                        0.975 + 0.0004 * j,
                        pink,
                    )
            oval(0, 0, 0.321, 0.321, 0.979, gold)
        if style == "celestial":
            moon = [
                (0.147, 0.612),
                (-0.204, 0.561),
                (-0.462, 0.372),
                (-0.613, 0.128),
                (-0.56, -0.267),
                (-0.304, -0.539),
                (0.017, -0.611),
                (0.314, -0.512),
                (0.566, -0.234),
                (0.439, -0.316),
                (0.118, -0.379),
                (-0.153, -0.235),
                (-0.282, -0.045),
                (-0.257, 0.245),
                (-0.042, 0.517),
            ]
            inlay(moon, 0.973, a)
            with at(0.388, 0.357):
                inlay(scale(star(4), 0.174), 0.974, ice)
            with at(0.552, 0.114):
                inlay(scale(star(4), 0.063), 0.975, b)
        if style == "haunted":
            wing = [
                (0.014, 0.18),
                (0.219, 0.349),
                (0.473, 0.38),
                (0.652, 0.55),
                (0.637, 0.322),
                (0.519, 0.143),
                (0.653, 0.092),
                (0.489, -0.02),
                (0.349, -0.081),
                (0.466, -0.172),
                (0.251, -0.216),
                (0.104, -0.143),
            ]
            for s in (-1, 1):
                inlay([(x * s, y) for x, y in wing], 0.972, a)
            inlay(
                [
                    (-0.309, 0.131),
                    (-0.213, 0.363),
                    (0, 0.475),
                    (0.213, 0.363),
                    (0.309, 0.131),
                    (0.238, -0.164),
                    (0.101, -0.435),
                    (0, -0.56),
                    (-0.101, -0.435),
                    (-0.238, -0.164),
                ],
                0.975,
                b,
            )
            inlay(
                [(-0.226, 0.197), (-0.145, 0.598), (-0.016, 0.232), (0.156, 0.60), (0.246, 0.153)],
                0.977,
                b,
            )
        if style == "mechanical":
            gear = [
                (r * cos(tau * j / 40), r * sin(tau * j / 40))
                for j, r in enumerate([0.483, 0.641, 0.641, 0.483] * 10)
            ]
            inlay(gear, 0.973, a)
            oval(0, 0, 0.399, 0.399, 0.977, wood, 20)
            oval(0, 0, 0.361, 0.361, 0.978, mahogany, 20)
    else:
        # Slender ornaments stay between the pips on every numbered face.
        for s in (0, 180):
            with at(rz=s):
                if style == "ivory":
                    inlay([(-0.21, 0.656), (0, 0.593), (0.21, 0.656), (0, 0.711)], 0.975, a)
                if style == "royal":
                    inlay(
                        [
                            (-0.241, 0.667),
                            (0, 0.401),
                            (0.241, 0.667),
                            (0.122, 0.618),
                            (0, 0.717),
                            (-0.122, 0.618),
                        ],
                        0.975,
                        a,
                    )
                    inlay([(-0.086, 0.589), (0, 0.472), (0.086, 0.589), (0, 0.667)], 0.977, b)
                if style == "fire":
                    inlay(
                        [
                            (-0.333, 0.72),
                            (-0.119, 0.649),
                            (-0.201, 0.468),
                            (-0.066, 0.507),
                            (0.007, 0.322),
                            (0.193, 0.671),
                            (0.343, 0.701),
                        ],
                        0.971,
                        "ff6c24",
                    )
                    inlay([(-0.142, 0.716), (-0.039, 0.447), (0.119, 0.713)], 0.973, a)
                if style == "glacier":
                    inlay([(0, 0.355), (-0.128, 0.643), (0, 0.735), (0.128, 0.643)], 0.975, b)
                    inlay([(0, 0.457), (-0.076, 0.637), (0, 0.699), (0.076, 0.637)], 0.977, a)
                if style == "floral":
                    for d in (-1, 1):
                        inlay(
                            [(0, 0.525), (0.103 * d, 0.617), (0.205 * d, 0.638), (0.163 * d, 0.53)],
                            0.973,
                            b,
                        )
                    with at(0, 0.604):
                        inlay(scale(star(5, 0.618), 0.123), 0.976, a)
                if style == "celestial":
                    with at(0, 0.584):
                        inlay(scale(star(4, 0.269), 0.155), 0.976, a)
                    for d in (-1, 1):
                        inlay([(0.052 * d, 0.61), (0.237 * d, 0.646), (0.14 * d, 0.585)], 0.974, b)
                if style == "haunted":
                    inlay(
                        [
                            (-0.239, 0.708),
                            (-0.119, 0.489),
                            (0, 0.593),
                            (0.124, 0.471),
                            (0.241, 0.708),
                            (0.078, 0.645),
                            (0, 0.72),
                            (-0.08, 0.651),
                        ],
                        0.975,
                        a,
                    )
                if style == "mechanical":
                    for j in (-1, 0, 1):
                        with at(j * 0.111, 0.582):
                            inlay(
                                [
                                    (-0.027, 0.094),
                                    (-0.033, -0.094),
                                    (0.033, -0.094),
                                    (0.031, 0.094),
                                ],
                                0.97,
                                a,
                            )


def themed_die(style):
    body, bezel, field, a, b, pip = die_styles[style]
    # The same cut-corner body and landing rings on every style.
    box(0, 0, -0.885, 1.77, 1.77, 1.77, body)
    for rx, ry, n in ((90, 0, 1), (0, 0, 2), (0, 90, 3), (0, -90, 4), (180, 0, 5), (-90, 0, 6)):
        with at(rx=rx, ry=ry):

            def edge(w, c, z):
                return [
                    (x, y, z)
                    for x, y in (
                        (w - c, w),
                        (-w + c, w),
                        (-w, w - c),
                        (-w, -w + c),
                        (-w + c, -w),
                        (w - c, -w),
                        (w, -w + c),
                        (w, w - c),
                    )
                ]

            rows = [
                edge(w, c, z)
                for w, c, z in (
                    (0.885, 0.174, 0.872),
                    (0.865, 0.164, 0.961),
                    (0.838, 0.144, 1),
                    (0.764, 0.128, 1),
                    (0.737, 0.118, 0.965),
                )
            ]
            loft(rows, [body] * 8 + [bezel] * 16 + [body] * 8 + [body, field])
            # Details at the corners of each bezel.
            for j in range(4):
                with at(rz=j * 90):
                    if style in ("ivory", "royal", "celestial"):
                        inlay([(-0.29, 0.725), (0, 0.695), (0.29, 0.725)], 0.968, a)
                        with at(0.613, 0.616):
                            inlay(scale(star(4), 0.089), 0.969, a)
                    elif style in ("glacier", "fire", "floral"):
                        inlay(
                            [(0.372, 0.721), (0.711, 0.39), (0.724, 0.598), (0.593, 0.723)],
                            0.969,
                            b,
                        )
                        inlay(
                            [(0.514, 0.72), (0.721, 0.531), (0.689, 0.619), (0.606, 0.699)],
                            0.971,
                            a,
                        )
                    elif style == "haunted":
                        inlay(
                            [
                                (0.263, 0.725),
                                (0.602, 0.614),
                                (0.722, 0.254),
                                (0.714, 0.583),
                                (0.594, 0.723),
                            ],
                            0.973,
                            b,
                        )
                    else:
                        oval(0.623, 0.622, 0.087, 0.087, 0.971, b, 8)
                        inlay(
                            [(0.55, 0.604), (0.561, 0.573), (0.699, 0.632), (0.69, 0.678)],
                            0.973,
                            ink,
                        )
            illustration(style, a, b, n)
            dots = []
            if n % 2:
                dots.append((0, 0))
            if n >= 2:
                for d in (-1, 1):
                    dots.append((0.397 * d, -0.397 * d))
                    if n >= 4:
                        dots.append((0.397 * d, 0.397 * d))
                    if n == 6:
                        dots.append((0.397 * d, 0))
            r = (0, 0.208, 0.174, 0.158, 0.158, 0.147, 0.142)[n]
            color = red if style == "ivory" and n == 1 else pip
            name = "Pips_" + color
            swatch[name] = color
            for x, y in dots:
                if style in ("royal", "fire", "mechanical", "celestial", "haunted"):
                    oval(x, y, r + 0.046, r + 0.046, 0.986, ink)
                    oval(x, y, r + 0.022, r + 0.022, 0.989, body)
                else:
                    oval(x, y, r + 0.029, r + 0.029, 0.987, ice)
                oval(x, y, r, r, 0.994, name, 16)


# BUILD COLLECTION
sc = bpy.context.scene
sc.name = "The piece cabinet"
palette = {}
models = []
keys = {
    "cannon": cannon,
    "stockbroker": stockbroker,
    "vacant-plot": vacant,
    "checkpoint": checkpoint,
    "tax-office": tax,
    "doorway": doorway,
    "switch": switch,
    "roll-on": die,
    "change-of-suit": dial,
    "suit-yourself": cards,
    "boom": boom,
    "backstreet": backstreet,
}
keys.update(
    {
        "circus": circus,
        "balloonport": balloonport,
        "shrine": shrine,
        "home": home,
        "woodshop": woodshop,
        "pet-shop": pet_shop,
    }
)
keys.update({"change-of-suit-" + key: lambda key=key: dial(key) for key in suits})
groups = [4, 4, 4, 3, 3, 4]
if family == "curios":
    sc.name = "The curios"
    keys = {
        "treasure-chest": treasure,
        "hourglass": hourglass,
        "dragon-egg": dragon_egg,
        "ship-in-a-bottle": bottle,
        "spellbook": spellbook,
        "catapult": catapult,
        "wishing-well": well,
        "drawbridge": drawbridge,
        "postal-owl": owl,
        "phoenix-feather": feather,
    }
    groups = [3, 4, 3]
if family == "vehicles":
    sc.name = "The carriages"
    keys = {
        "royal-carriage": coach,
        "flying-carpet": carpet,
        "gondola": gondola,
        "minecart": minecart,
    }
    keys.update(
        {"sleigh": sleigh, "airship": airship, "locomotive": locomotive, "longship": longship}
    )
    groups = [4, 4]
if family == "dice":
    sc.name = "Dice"
    keys = {"die-" + style: lambda style=style: themed_die(style) for style in die_styles}
    groups = [4, 4]
coords = [(row, j - (n - 1) * 0.5) for row, n in enumerate(groups) for j in range(n)]
assert len(coords) == len(keys)
rows = len(groups)
elevation = sin(radians(pitch))
gap = 3.87 if pitch < 58 else 3.72
for i, (key, build) in enumerate(keys.items()):
    vertices, faces, colors = [], [], []
    transform = M.Identity(4)
    build()
    lo, hi = [V([fn(p[j] for p in vertices) for j in range(3)]) for fn in (min, max)]
    origin = V(((lo.x + hi.x) * 0.5, (lo.y + hi.y) * 0.5, lo.z))
    k = min(a / b for a, b in zip((2.944, 2.114, 2.692), hi - lo))
    k = 1 if family == "dice" else min(1.11, k)
    m = bpy.data.meshes.new(key)
    m.from_pydata([(v - origin) * k for v in vertices], [], faces)
    assert not m.validate(verbose=True), key
    m.update()
    used = list(dict.fromkeys(colors))
    for c in used:
        m.materials.append(mat(c))
    for f, c in zip(m.polygons, colors):
        f.material_index = used.index(c)
    ob = bpy.data.objects.new(key, m)
    sc.collection.objects.link(ob)
    row, col = coords[i]
    ob.location = (col * 3.88, ((rows - 1) * 0.5 - row) * gap / elevation, 0.0)
    if family == "vehicles":
        ob.rotation_euler.z = radians(-19)
    if family == "dice":
        ob.rotation_euler.z = radians(-24)
    ob.color = linear([blue, rose, jade, violet][i % 4])
    models.append(ob)
    print("MODEL", key, (hi - lo) * k, len(m.loop_triangles), flush=True)

# Orthographic contact sheet matching the 58-degree board view.
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 3 if draft else 7
sc.cycles.max_bounces = 2
sc.cycles.use_denoising = True
sc.render.threads_mode = "FIXED"
sc.render.threads = 2
sc.render.resolution_x = 1024 if draft else 1600
sc.render.resolution_y = int(sc.render.resolution_x * (rows * gap + 0.65) / 15.58)
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "Standard"
sc.view_settings.exposure = -0.53
world = sc.world = bpy.data.worlds.new("Sky")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = linear("eff5ff")
world.node_tree.nodes["Background"].inputs[1].default_value = 1.02
studio = bpy.data.collections.new("Contact sheet")
sc.collection.children.link(studio)


def put(name, data, pos):
    ob = bpy.data.objects.new(name, data)
    studio.objects.link(ob)
    ob.location = pos
    return ob


for d, power, h in [
    ((-4, -5, 8), 2.23, "fff5e0"),
    ((6, -1, 5), 0.62, "cde5ff"),
    ((1, 5, 8), 1.12, "fff8e2"),
]:
    lamp = bpy.data.lights.new("Soft sky", "SUN")
    lamp.angle = 0.35
    lamp.energy = power
    lamp.color = linear(h)[:3]
    sunlight = put("Soft sky", lamp, d)
    sunlight.rotation_euler = (-V(d)).to_track_quat("-Z", "Y").to_euler()
cam = bpy.data.cameras.new("Play angle")
cam.type = "ORTHO"
cam.ortho_scale = 15.58 * max(1, sc.render.resolution_y / sc.render.resolution_x)
direction = V((0, -cos(radians(pitch)), elevation))
sc.camera = put(f"{pitch} degrees", cam, V((0, 0, 1.01 if pitch < 58 else 0.36)) + direction * 55)
sc.camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
ground = bpy.data.meshes.new("Velvet")
ground.from_pydata(rect(82, 82, -0.003), [], [(0, 1, 2, 3)])
ground.materials.append(mat("284366"))
put("Velvet", ground, (0, 0, 0))
for ob in models:
    t = bpy.data.curves.new(ob.name + " caption", "FONT")
    t.size = 0.215
    t.align_x = "CENTER"
    t.align_y = "CENTER"
    t.space_character = 1.09
    t.body = ob.name.replace("-", " ").upper()
    if family == "dice":
        t.body = t.body.removeprefix("DIE ") + " DIE"
    if t.body.startswith("CHANGE OF SUIT "):
        t.body = t.body.replace("CHANGE OF SUIT ", "DIAL   /   ")
    t.materials.append(mat(chalk))
    name = put(t.body, t, ob.location + V((0, -1.47, 0.019)))
    if family == "dice":
        name.rotation_euler.x = radians(90 - pitch)
        name.location += V((0, -0.521, 0.107))
    name.visible_shadow = False
sc.render.use_stamp_filename = False
sc.render.use_stamp_date = False
sc.render.filepath = f"//{family}.png"
if not draft and not plates:
    # Remove unused startup editors, which otherwise retain local directories.
    sc.sequence_editor_clear()
    workspaces = [w for w in bpy.data.workspaces if w != bpy.context.workspace]
    bpy.data.batch_remove(ids=workspaces)
    bpy.data.orphans_purge(do_recursive=True)
    for area in bpy.context.screen.areas:
        for sp in area.spaces:
            if sp.type == "VIEW_3D":
                sp.region_3d.view_perspective = "CAMERA"
                sp.overlay.show_overlays = False
                sp.shading.color_type = "MATERIAL"
            if sp.type == "FILE_BROWSER" and sp.params:
                sp.params.directory = b"//"
    bpy.ops.wm.save_as_mainfile(filepath=str(root / f"{family}.blend"), compress=True)

if not draft and not plates and not master_only:
    bpy.ops.object.select_all(action="DESELECT")
    for c in (owner, portal, glass):
        if c in palette:
            palette[c].name = c + " (wash)"
    out = {}
    for c in ("Paint", "Pips", owner, portal, glass):
        m = bpy.data.materials.new(c)
        m.use_nodes = True
        bs = m.node_tree.nodes["Principled BSDF"]
        bs.inputs[0].default_value = linear("ffffff" if c in ("Paint", "Pips") else c)
        bs.inputs["Roughness"].default_value = 0.95
        if c == glass:
            enamel(m)
        out[c] = m
    for ob in models:
        o = ob.copy()
        m = o.data = ob.data.copy()
        sc.collection.objects.link(o)
        attr = m.color_attributes.new(name="Pigment", type="BYTE_COLOR", domain="CORNER")
        slots = []
        tagged = []
        for f in m.polygons:
            c = m.materials[f.material_index]
            tag = next((name for name in (owner, portal, glass) if c == palette.get(name)), "Paint")
            if c.name.startswith("Pips_"):
                tag = "Pips"
            if tag not in slots:
                slots.append(tag)
            tagged.append(slots.index(tag))
            for j in f.loop_indices:
                p = m.vertices[m.loops[j].vertex_index].co
                k = (
                    0.969
                    + 0.034 * sin(3.7 * p.x + 4 * p.y + p.z)
                    + 0.02 * sin(17 * p.x + 13 * p.y + 23 * p.z)
                )
                attr.data[j].color = (
                    tuple(x * k for x in c.diffuse_color[:3]) + (1.0,)
                    if tag in ("Paint", "Pips")
                    else (1, 1, 1, 1)
                )
        m.materials.clear()
        for slot in slots:
            m.materials.append(out[slot])
        for f, idx in zip(m.polygons, tagged):
            f.material_index = idx
        o.location = (0, 0, 0)
        o.rotation_euler = (0, 0, 0)
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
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
        o.select_set(False)
        o.hide_render = True
        buf = path.read_bytes()
        doc = json.loads(buf[20 : 20 + struct.unpack_from("<I", buf, 12)[0]])
        assert len(doc["nodes"]) == len(doc["meshes"]) == 1
        prim = doc["meshes"][0]["primitives"]
        assert all("COLOR_0" in p["attributes"] for p in prim)
        assert {m["name"] for m in doc["materials"]} == set(slots)
        assert all(
            (m.get("alphaMode") == "BLEND") == (m["name"] == glass) for m in doc["materials"]
        )
        assert len(prim) <= 2
        assert sum(doc["accessors"][p["indices"]]["count"] for p in prim) == 3 * len(
            m.loop_triangles
        )
        pos = [doc["accessors"][p["attributes"]["POSITION"]] for p in prim]
        assert abs(min(a["min"][1] for a in pos)) < 1e-5
        for axis, limit in enumerate((2.95, 2.7, 2.12)):
            a, b = min(d["min"][axis] for d in pos), max(d["max"][axis] for d in pos)
            assert b - a <= limit
            if axis != 1:
                assert abs(a + b) < 1e-5
        print("VERIFIED", ob.name, len(buf), slots, flush=True)


def thumbnails():
    # Fit the painted silhouette, including banners and held items, with 6% margins.
    output = web.parent / "plates"
    output.mkdir(parents=True, exist_ok=True)
    for ob in studio.objects:
        if ob.type not in ("LIGHT", "CAMERA"):
            ob.hide_render = True
    for ob in models:
        ob.hide_render = True
    width, height = 180, 146
    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = "RGBA"
    sc.cycles.samples = 9
    angle = radians(32 if family == "dice" else 49)
    eye = V((0, -cos(angle), sin(angle)))
    up = V((0, sin(angle), cos(angle)))
    sc.camera.rotation_euler = (-eye).to_track_quat("-Z", "Y").to_euler()
    for ob in models:
        ob.hide_render = False
        orientation = ob.rotation_euler.to_matrix()
        points = [orientation @ p.co for p in ob.data.vertices]
        y = [p.dot(up) for p in points]
        x = [p.x for p in points]
        center = ob.location + up * ((min(y) + max(y)) / 2) + V(((min(x) + max(x)) / 2, 0, 0))
        sc.camera.location = center + eye * 35
        cam.ortho_scale = max(max(x) - min(x), (max(y) - min(y)) * width / height) * 1.137
        sc.render.filepath = str(output / (ob.name + ".png"))
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(sc.render.filepath, check_existing=False)
        assert tuple(img.size) == (width, height) and img.channels == 4
        alpha = img.pixels[:][3::4]
        assert max(alpha) > 0.98
        for i, a in enumerate(alpha):
            if a > 0:
                assert 3 <= i % width < width - 3 and 3 <= i // width < height - 3, ob.name
        bpy.data.images.remove(img)
        ob.hide_render = True


if plates:
    thumbnails()
elif not master_only:
    sc.render.filepath = str((lab if draft else root) / f"{family}.png")
    bpy.ops.render.render(write_still=True)

# Confirm that the editable master opens on its own with the right scene.
if not draft and not plates:
    bpy.ops.wm.open_mainfile(filepath=str(root / f"{family}.blend"))
    scene = bpy.context.scene
    assert scene.camera and scene.world
    assert all(scene.objects[key].type == "MESH" for key in keys)
    print("REOPENED", family, len(keys), flush=True)
