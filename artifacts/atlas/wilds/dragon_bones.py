"""An expedition to the grave of a colossal mountain drake."""

from math import cos, sin, tau

from sculpt import (
    V,
    beam,
    box,
    choice,
    circ,
    cyl,
    face,
    feather,
    glint,
    gold,
    ink,
    lathe,
    layer,
    line,
    mix,
    pearl,
    place,
    point,
    poly,
    rand,
    ridges,
    rng,
    rock,
    spire,
    strip,
    terrain,
    tint,
)

bone = "fff2cc"
honey = "e5c18a"
sepia = "a87247"
umber = "563140"
shadow = "291d31"
clay = "c96d43"
red = "cb4934"
rope = "754738"
green = "789440"
blue = "287989"


def ground(x, y):
    return 0.41 * cos(y * 0.41) + 0.31 * sin(x * 0.32 + y * 0.17) + 0.21 * cos(x * 0.53)


def tapered(coords, widths, cols, n=9):
    """Sweep a changing section along the ridge of a horn or a rib."""
    pts = list(map(V, coords))
    prev = None
    u = None
    for i, (p, r, c) in enumerate(zip(pts, widths, cols)):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(0, i - 1)]).normalized()
        if u is None:
            u = d.cross(V((0, 1, 0)) if abs(d.y) < 0.93 else V((0, 0, 1))).normalized()
        else:
            u = (u - d * u.dot(d)).normalized()
        v = d.cross(u)
        row = []
        for k in range(n):
            a = tau * k / n
            row.append(point(p + r * (cos(a) * u + sin(a) * v), tint(c, 1 if k % 3 else 0.88)))
        if prev:
            strip(prev, row)
        else:
            face(row[::-1])
        prev = row
    face(prev)


def orbit():
    # The eye sockets taper into a shadowed bowl, framed by a heavy orbital ridge.
    prev = None
    for w, d, c in [
        (1.31, 1.05, honey),
        (1.19, -0.29, bone),
        (0.98, -0.41, pearl),
        (0.88, -0.34, sepia),
        (0.77, -0.11, umber),
        (0.46, 0.32, shadow),
        (0.13, 0.49, shadow),
    ]:
        row = []
        for i in range(18):
            a = tau * i / 18
            x = cos(a) * (1 + sin(a) * 0.19)
            z = sin(a)
            row.append(point((2.24 * w * x, d, 2.04 * w * z), c))
        if prev:
            strip(prev, row)
        prev = row
    face(prev)


def skull():
    # Occiput, cheek arches and the suture down the snout.
    rock((0, 1.5, 7.48), (6.12, 4.23, 5.46), bone, 14, jitter=0.045, low=honey)
    profile = [
        (2.1, 4.94, 4.5, 7.6),
        (-1.61, 5.17, 4.74, 7.65),
        (-3.2, 2.74, 3.93, 7.68),
        (-5.3, 2.58, 2.84, 6.91),
        (-7.3, 3.23, 2.31, 6.26),
        (-8.81, 3.01, 1.43, 6.02),
        (-9.54, 2.25, 1, 5.71),
    ]
    prev = None
    for y, r, h, z in profile:
        row = []
        for i in range(16):
            a = tau * i / 16
            row.append(
                point((r * cos(a), y, z + h * sin(a)), mix(sepia, bone, 0.53 + 0.47 * sin(a)))
            )
        if prev:
            strip(prev, row)
        else:
            face(row[::-1])
        prev = row
    face(prev)
    tapered(
        [(0, 2, 10), (0, -1, 11.9), (0, -3, 11.39), (0, -6.81, 8.21)],
        [1.41, 1.14, 0.88, 0.31],
        [honey, bone, pearl, honey],
    )
    for j in [-1, 1]:
        # Paired swept horns and small bony spurs behind each orbit.
        tapered(
            [
                (j * 3.48, 2.4, 9),
                (j * 4.75, 2.71, 11.52),
                (j * 6.71, 3.73, 13.74),
                (j * 8.29, 5.37, 15.18),
                (j * 8.84, 6.08, 16.74),
                (j * 8.27, 6.83, 18.61),
            ],
            [2.31, 1.89, 1.52, 1.08, 0.56, 0.034],
            [honey, bone, sepia, honey, bone, pearl],
            11,
        )
        for k in range(3):
            p = (j * (4.67 + k * 0.64), 1.43 + k * 0.41, 10.12 + k * 0.92)
            beam(
                p,
                (p[0] + j * 0.45, p[1] + 0.27, p[2] + 0.43),
                1.89 - 0.16 * k,
                honey,
                12,
                1.71 - 0.16 * k,
                bone,
            )
        for k in range(3):
            p = (5.19 * j, 0.84, 5.91 + k * 1.63)
            tapered(
                [
                    p,
                    (7.27 * j, 1.81, p[2] + 0.61),
                    ((8.53 + k * 0.61) * j, 3.33, p[2] + 1.36 + k * 0.36),
                ],
                [1.31, 0.86, 0.08],
                [honey, bone, pearl],
                7,
            )
        with place((j * 3.78, -3.21, 8.16), j * 0.29, pitch=-0.39, roll=-j * 0.41):
            orbit()
        tapered(
            [
                (j * 1.21, -3.69, 9.63),
                (j * 3.17, -3.09, 11.09),
                (j * 5.36, -2.1, 11.33),
                (j * 6.64, 1, 12.44),
            ],
            [0.78, 0.86, 0.71, 0.052],
            [honey, bone, pearl, bone],
        )
        with place((j * 1.35, -9.01, 7.63), j * 0.24, 0.39, pitch=-0.86, roll=j * 0.54):
            orbit()
        # Mandible, sockets, paired canines and irregular cheek teeth.
        rock((j * 4.78, 0.11, 4.31), (1.78, 2.13, 2.43), honey, 8)
        tapered(
            [
                (j * 4.74, -0.4, 4.92),
                (j * 4.21, -2.06, 2.23),
                (j * 3.11, -6.73, 1.22),
                (j * 2.14, -9.02, 1.36),
                (0, -9.13, 1.41),
            ],
            [1.41, 1.33, 0.86, 0.83, 0.79],
            [honey, bone, honey, bone, pearl],
        )
        for i in range(6):
            y = -8.31 + i * 0.89
            x = j * (2.24 + 0.19 * i)
            spire((x, y, 1.92), 0.36, rand(0.69, 1.23), sepia, bone, 7, (-j * 0.23, 0.24))
            h = 2.27 if i == 0 else rand(0.86, 1.71)
            x = j * (2.54 + 0.36 * sin(i * 1.42))
            tapered(
                [(x, y, 5.49), (x, y - 0.13, 4.51), (x - 0.28 * j, y + 0.27, 4.52 - h)],
                [0.58, 0.42, 0.021],
                [sepia, bone, pearl],
                7,
            )
        for i in range(3):
            x = j * (0.36 + i * 0.64)
            beam((x, -9.27, 5.18), (x, -9.41, 4.22 + rand(-0.41, 0.35)), 0.36, bone, 7, 0.071)
    for i in range(3):
        spire(
            (0, 1 - i * 1.67, 11.61 - i * 0.59),
            1.16 - 0.16 * i,
            3.71 - 0.41 * i,
            honey,
            bone,
            8,
            (0, 1.31),
        )


def vertebra(x, y, a, r, full):
    with place((x, y, 0.37), a, r):
        rock((0, 0, 0), (1.81, 1.26, 1.21), bone, 8, low=sepia)
        spire((0, 0, 0.68), 0.86, 1.91, honey, bone, 7, (0, -1.2))
        for j in [-1, 1]:
            beam((0, 0, 0.11), (j * 2.46, 0.26, 0.83), 0.68, honey, 8, 0.34, bone)
            if not full:
                continue
            h = rand(0.73, 1.11)
            path = [
                (1.17 * j, 0.17, 0.48),
                (4.34 * j, 0.16, 1.11),
                (6.61 * j, -0.03, 2.26 * h),
                (7.24 * j, -0.19, 4.14 * h),
                (6.83 * j, -0.56, 6.01 * h),
                (5.29 * j, -0.88, 7.86 * h),
                (2.94 * j, -1.44, 8.84 * h),
            ]
            if rng.random() < 0.36:
                path = path[:-2]
            tapered(
                path,
                [0.74, 0.59, 0.52, 0.44, 0.39, 0.29, 0.073],
                [sepia, honey, bone, bone, bone, honey, pearl],
                8,
            )


def tent(x, y, s):
    with place((x, y, ground(x, y) - 0.56), rand(-0.71, 0.31), s):
        for j in [-1, 1]:
            for i in range(6):
                a = -3.3 + i * 1.11
                c = "ffcd6b" if i % 2 else "ffefc3"
                poly(
                    [
                        (0, a, 4.78),
                        (j * 3.56, a, 0.08),
                        (j * 3.56, a + 1.11, 0.08),
                        (0, a + 1.11, 4.78),
                    ],
                    c,
                )
            poly([(0, -3.31, 4.78), (j * 3.56, -3.31, 0.08), (j * 1.81, -3.31, 0.08)], honey)
            poly([(0, -3.23, 4.71), (j * 1.8, -3.23, 0.08), (0, -3.23, 0.08)], umber)
            beam((-j * 0.51, -3.4, 5.48), (j * 3.56, -3.4, 0.09), 0.123, rope)
            for k in [-1, 1]:
                p = (j * 4.84, k * 3.68, 0.61)
                cyl(p, 0.11, 0.87, rope, 6)
                beam((j * 1.67, k * 3.24, 2.58), p, 0.043, sepia, 4)
        beam((0, -3.49, 4.72), (0, 3.49, 4.72), 0.15, rope)
        cyl((0, -2.46, 4.57), 0.079, 2.36, rope, 6)
        poly([(0, -2.46, 6.92), (0, -2.46, 5.91), (2.72, -2.74, 6.46)], red)


def dig():
    box((0, 0, 0), (10, 8, 0.25), "af7148")
    for i in range(5):
        x = (i - 2) * 2.49
        for j in range(4):
            y = (j - 1.5) * 2.51
            cyl((x, y, 0.06), 0.082, 0.73, rope, 5, top=gold)
            if i:
                beam((x - 2.49, y, 0.68), (x, y, 0.68), 0.031, pearl, 4)
            if j:
                beam((x, y - 2.51, 0.68), (x, y, 0.68), 0.031, pearl, 4)
    with place((0, 0, 0.37), 0.42):
        for j in [-1, 1]:
            p = (2.84 * j, 0, 0)
            beam((0, 0, 0), p, 0.38, honey, 7, 0.53, bone)
            for k in [-1, 1]:
                rock((p[0], k * 0.41, 0.11), (0.64, 0.51, 0.67), bone, 7)
        for i in range(3):
            x = -2 + i * 0.92
            beam((x, -1.64, 0.15), (x + 0.43, -2.74, 0.28), 0.27, bone, 7, 0.07)


def compose():
    terrain(
        ground, lambda x, y, z: mix("789943", "e9b75f", 0.52 + 0.42 * cos(0.52 * x + 0.13 * y)), 56
    )
    with layer("Banded canyon"):
        ridges([umber, "a25949", "bf704c"], 52, 54, 21)
        for i in range(89):
            a = tau * i / 89
            x, y, z = circ((0, 0, -1), rand(26, 41), a)
            if y < -13 and abs(x) < 25:
                continue
            if y > 14 and abs(x) < 16:
                y += 9.6
            r = rand(3.26, 7.34)
            h = rand(6, 18) * (0.81 + 0.48 * sin(a))
            lathe(
                (x, y, z),
                [
                    (0, r * 1.23, umber),
                    (0.28 * h, r, "ab503a"),
                    (0.38 * h, r * 0.87, clay),
                    (0.41 * h, r * 0.86, "f79c4e"),
                    (0.47 * h, r * 0.91, "aa4931"),
                    (0.7 * h, 0.77 * r, "e28646"),
                    (0.79 * h, 0.71 * r, clay),
                    (0.92 * h, 0.62 * r, "c85b38"),
                    (h, 0.67 * r, "ef9255"),
                ],
                8,
                a,
                twist=0.064,
            )
    with layer("The horned skull"), place((-1.54, 22, 0.24), 0.49, 1.02):
        skull()
    with layer("Spine"):
        for j in range(18):
            a = j * 0.28
            x = 3.66 * cos(a + 1.72)
            y = 12 - j * 2.31
            vertebra(
                x,
                y,
                0.42 * sin(a + 1.72),
                max(0.34, 1.02 - 0.07 * max(0, j - 7)),
                j in range(2, 10),
            )
        for x, y in [(12, -4), (-13, -6)]:
            with place((x, y, 0.61), 0.78 if x < 0 else -0.78, 1.21):
                for j in [-1, 1]:
                    beam((0, 0, 0), (0, j * 4, 0.42), 0.49, bone, 7, 0.91, honey)
                    rock((0, 4 * j, 0.54), (1.13, 1.41, 1.04), bone, 8)
                    if j > 0:
                        for k in range(-2, 3):
                            tapered(
                                [(0, 3.71, 0.41), (k * 0.86, 5.36, 0.21), (k * 1.36, 6.41, 0.16)],
                                [0.43, 0.32, 0.11],
                                [honey, bone, pearl],
                            )
    with layer("Camp"):
        for p in [(13, 13, 1.31), (21, 9, 0.87), (-17, 8, 0.91), (-21, 2, 0.74), (-16, -12, 0.91)]:
            tent(*p)
        for x, y in [(18, 4), (-14, 2), (11, -12)]:
            box((x, y, 1.43), (3.61, 2.31, 0.21), rope)
            box((x, y, 1.55), (2.71, 1.61, 0.07), pearl, 0.13)
            with place((x, y, 1.61), 0.13):
                for j in [-1, 1]:
                    beam((1.31 * j, -0.91, 0), (1.31 * j, 0.9, 0), 0.16, honey, 7)
                    box((0.6, -0.08, 0.02), (0.47, 0.061, 0.04), red, j * 0.71)
                line(
                    [
                        (-0.98, 0.42, 0.01),
                        (-0.56, 0.24, 0.01),
                        (-0.66, -0.34, 0.01),
                        (0.45, -0.08, 0.01),
                    ],
                    0.037,
                    ink,
                )
            for j in [-1, 1]:
                for k in [-1, 1]:
                    cyl((x + 1.53 * j, y + 0.91 * k, -0.61), 0.14, 2.13, umber, 6)
            for j in range(3):
                p = (x + rand(-3, 3), y + rand(1.71, 3.8), 0.81)
                box(p, (1.49, 1.51, 1.36), rope)
                for u in [-0.53, 0, 0.53]:
                    box((p[0] + u, p[1], 0.84), (0.41, 1.54, 1.38), sepia)
        with place((12, -18, 0.72), -0.18):
            dig()
        with place((11, 4, 0.74), 0.18, 0.71):
            dig()
    with layer("Expedition tools"):
        for x, y in [(14, 2.4), (-14, 4), (17, -15), (6, -12)]:
            with place((x, y, 0.74), rand(-1.11, 1.11)):
                cyl((0, 0, -0.53), 0.76, 1.51, rope, 10, 0.91)
                for z in [0.23, 0.78]:
                    cyl((0, 0, z), 0.94, 0.1, ink, 10)
                for j in [-1, 1]:
                    beam((0, j * 0.24, 0.97), (j * 0.41, j * 0.26, 3.41), 0.079, sepia)
                    tapered(
                        [
                            (j * 0.41 - 0.78, j * 0.26, 3.11),
                            (j * 0.41, j * 0.26, 3.38),
                            (j * 0.41 + 0.78, j * 0.26, 3.11),
                        ],
                        [0.069, 0.21, 0.033],
                        [ink, "779387", ink],
                    )
        for x, y in [(6, 6), (-17, -6), (9, -13), (-9, 11), (-8, -16)]:
            cyl((x, y, -0.6), 0.11, 3.66, rope, 7)
            cyl((x, y, 2.84), 0.42, 0.15, umber, 7)
            cyl((x, y, 2.94), 0.34, 0.81, gold, 7)
            cyl((x, y, 3.71), 0.51, 0.37, blue, 7, 0.06)
    with layer("Tall grass"):
        for i in range(526):
            x = rand(-28, 28)
            y = rand(-28, 23)
            if abs(x) < 9 and rng.random() < 0.79:
                continue
            if (abs(x - 12) < 6 and abs(y + 18) < 5) or (abs(x - 11) < 4 and abs(y - 4) < 3):
                continue
            p = (x, y, ground(x, y) - 0.11)
            r = rand(0.64, 1.41)
            if i % 4 == 0:
                rock(p, (r, r * 0.86, r * 0.76), choice([clay, sepia, "a78657"]), 7, 0)
                continue
            for j in range(7):
                a = j * 2.397
                feather(
                    p,
                    circ(p, r * 0.61, a, rand(0.54, 1.73)),
                    0.19,
                    green,
                    choice([gold, "a3bf49", "b4d56b"]),
                )
    with layer("Drifter_Dust", glow="e4a961"):
        for i in range(147):
            glint((rand(-24, 24), rand(-22, 18), rand(1, 8)), rand(0.04, 0.18), gold)
    with layer("Drifter_Falcons"):
        for i in range(10):
            with place(
                (rand(-19, 18), rand(-11, 12), rand(8, 10.68)), rand(-1, 1), rand(0.72, 1.32)
            ):
                beam((0, -0.42, 0), (0, 0.68, 0), 0.16, umber, 6, 0.061)
                for j in [-1, 1]:
                    poly([(0, -0.29, 0), (j, 0.13, 0.36), (0, 0.52, 0)], umber)
                    poly([(j, 0.13, 0.36), (j * 1.67, -0.24, 0.11), (0, 0.52, 0)], shadow)
