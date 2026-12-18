"""The Birdcatchers' Isles. Oak-framed Zephyrs moor at floating ports."""

from math import atan2, cos, pi, sin, tau

from sculpt import (
    V,
    arc,
    band,
    beam,
    box,
    carpet,
    choice,
    circ,
    cyl,
    feather,
    gold,
    ink,
    lathe,
    layer,
    line,
    pearl,
    place,
    point,
    poly,
    rand,
    rock,
    spire,
    star,
    strip,
    tint,
)

oak = "a4533f"
oak2 = "dd8949"
umber = "4f2943"
blue = "225776"
canvas = "fff0bc"
bronze = "bc693c"
turq = "35bea8"
vermilion = "dd3d39"


def galleon():
    # Stern, beam, prow. The gold rail follows the curved gunwales.
    for z, w, h, c in [
        (0, 0, 1, umber),
        (0.2, 0.11, 0.78, oak),
        (0.85, 0.04, 0.13, gold),
        (1.22, 0.17, 0.25, umber),
        (1.42, 0.22, 0.23, gold),
        (1.62, 0.26, 0.29, oak2),
    ]:
        lathe((0, 0, z), [(0, 4.95 + w, c), (h, 5.08 + w, c)], 16, pi / 16, aspect=0.32)
    box((-3.5, 0, 2.16), (2.25, 2.3, 1.11), oak)
    for z in [1.76, 2.62]:
        box((-3.5, 0, z), (2.57, 2.4, 0.14), gold)
    for j in (-1, 0, 1):
        box((-3.5 + j * 0.7, -1.17, 2.21), (0.47, 0.09, 0.63), ink)
        box((-3.5 + j * 0.7, -1.23, 2.21), (0.34, 0.04, 0.48), canvas)
    for side in (-1, 1):
        for j in range(9):
            a = 0.37 + j * 0.298
            x = 4.98 * cos(a)
            y = side * 1.61 * sin(a)
            beam((x, y, 0.62), (x + 0.19 * cos(a), y + 0.1 * side, 0.62), 0.21, gold, 9)
            beam((x, y, 0.62), (x + 0.22 * cos(a), y + 0.14 * side, 0.62), 0.131, umber, 9)
            beam((x, y, 1.5), (x * 1.07, y * 1.07, 2.17), 0.064, oak, 5)
        line(
            [
                (5.35 * cos(0.37 + j * 0.298), side * 1.72 * sin(0.37 + j * 0.298), 2.17)
                for j in range(9)
            ],
            0.061,
            pearl,
        )
    beam((3, 0, 1.42), (7.24, 0, 2.53), 0.14, oak, 7, 0.051)
    spire((5.12, 0, 1.62), 0.33, 1.34, gold, pearl)
    for j in (-1, 1):
        line([(3, 1.33 * j, 1.8), (5, 0.51 * j, 1.7), (7.24, 0, 2.53)], 0.04, umber)


def zephyr():
    galleon()
    # Curved broadcloth panels on a timber-framed aerostat.
    rows = [
        (-6.7, 0.23),
        (-6.18, 1.54),
        (-5.2, 2.38),
        (-3.2, 3.08),
        (0, 3.46),
        (3.2, 3.08),
        (5.2, 2.38),
        (6.18, 1.54),
        (6.7, 0.23),
    ]

    def fabric(x, r, a):
        return (x, r * sin(a), 7.62 + r * cos(a))

    for j in range(16):
        c = [blue, "49B8B9", canvas, "f8a73b"][j % 4]
        for k in range(3):
            a, b = [tau * (j + (k + i) / 3) / 16 for i in [0, 1]]
            edge = [point(fabric(x, r, a), tint(c, 0.8 if k == 0 else 1)) for x, r in rows]
            t = [point(fabric(x, r, b), tint(c, 0.74 if k == 2 else 1)) for x, r in rows]
            strip(edge, t, False)
        line([fabric(x, r, j * tau / 16) for x, r in rows], 0.045, gold, 4)
    for u in [1, 2, 3, 5, 6, 7]:
        x, r = rows[u]
        line(
            [fabric(x, r + 0.01, i * tau / 32) for i in range(33)],
            0.07 if u in [3, 5] else 0.05,
            gold,
            5,
        )
    for sign in (-1, 1):
        for side in (-1, 1):
            for x, r, k in [(3.2, 3.08, 3.15), (5.2, 2.38, 4.61)]:
                line(
                    [
                        (sign * k, side * 1.25, 1.92),
                        fabric(sign * x, r, side * 0.67 * pi),
                        fabric(sign * x, r, side * 0.5 * pi),
                    ],
                    0.049,
                    umber,
                    4,
                )
        beam((sign * 6.41, 0, 7.62), (sign * 7.53, 0, 7.62), 0.76, gold, 12, 0.09)
        for j in range(3):
            feather(
                (-6 + j * 1.08, 0, 6.2), (-9.3 + j * 1.16, sign * 5.6, 5.17), 1.06, vermilion, pearl
            )
            feather((-1 + j * 0.92, 0, 1.62), (-2.3 + j * 1.03, sign * 5, 0.9), 0.87, blue, turq)
    for j in [0, 1]:
        trail = [
            (-5, 0.13, 2.44),
            (-7, -0.19, 3.38),
            (-8.12, -0.64, 2.93),
            (-10, -0.32, 3.28),
            (-12.18 - j, 0, 2.52 + 1.24 * j),
        ]
        edge = [point((x, y, z + j * 0.38), vermilion) for x, y, z in trail]
        t = [
            point((x, y, z + j * 0.38 + (0.38 if i < 4 else 0.01)), vermilion)
            for i, (x, y, z) in enumerate(trail)
        ]
        strip(edge, t, False)
    line([(-3, -1, 1.9), (-3, -1.86, 0.97), (-3, -2, -0.64)], 0.034, umber)
    arc((-3, -2, -0.85), 0.23, 0.064, ink, vertical=True, n=12)
    beam((-3, -2, -0.97), (-3, -2, -2.32), 0.079, ink)
    beam((-3.52, -2, -1.2), (-2.48, -2, -1.2), 0.08, ink)
    arc((-3, -2, -1.42), 0.88, 0.108, ink, start=3.42, end=6.04, vertical=True, n=12)
    for k in (-1, 1):
        spire((-3 + k * 0.84, -2, -1.84), 0.23, 0.55, gold, pearl)
    # Compass insignia.
    beam((0, -3, 7.62), (0, -3.59, 7.62), 1.48, ink, 20)
    arc((0, -3.62, 7.62), 1.42, 0.082, gold, vertical=True)
    star((0, -3.66, 7.62), 1.21, 0.42, pearl, 8, vertical=True)
    arc((0, -3.68, 7.62), 0.4, 0.074, gold, vertical=True)


def island(x, y, z, r):
    with place((x, y, z)):
        a = rand(0, tau)
        lathe(
            (0, 0, 0),
            [
                (-r * 1.28, 0.06 * r, "735679"),
                (-r * 0.77, 0.42 * r, "4d4467"),
                (-r * 0.4, 0.83 * r, "8d5662"),
                (-0.64, r, "c77a56"),
                (-0.41, 1.01 * r, "f3ad6c"),
                (0, r * 0.95, "73863b"),
            ],
            11,
            a,
            twist=0.13,
        )
        cyl((0, 0, -0.31), r * 0.96, 0.4, "5c823d", 11, r * 0.9, a + 0.65, top="a1ba61")
        for j in range(10):
            t = rand(0, tau)
            v = rand(0.073, 0.16) * r
            rock(
                circ((0, 0, -0.36), r * 0.85, t),
                (v * 1.24, v, v),
                choice(["79a03d", "60974d", "daa638"]),
                6,
                0,
            )
            if r > 5:
                lathe(
                    circ((0, 0, -0.29), r * 0.82, t),
                    [
                        (-r * rand(0.32, 0.97), 0.13, "744363"),
                        (-v * 1.4, v * 1.21, "bc705c"),
                        (-0.3, v, "c48855"),
                    ],
                    6,
                )
        if r < 4:
            return
        for j in range(4):
            t = a + j * 1.68
            p = circ((0, 0, 0), 0.73 * r, t)
            h = rand(1.21, 3.75)
            cyl(p, 0.21, h * 0.69, umber, 6, 0.12)
            for k in range(3):
                q = circ(p, h * 0.23, t + k * 2, h * rand(0.51, 0.79))
                rock(
                    q,
                    (h * 0.43, h * 0.42, h * 0.46),
                    choice(["ef9139", "ffbd36", "d75033", "afbc37"]),
                    7,
                )
        cyl((0, 0, 0.07), r * 0.6, 0.1, "e1ad74", 16, top="ffe2af")
        for k in range(2):
            band((0, 0, 0.18), r * (0.56 - 0.06 * k), 0.14, bronze)
        star((0, 0, 0.19), r * 0.46, r * 0.17, bronze, 8)
        star((0, 0, 0.2), r * 0.39, r * 0.12, pearl, 8)


def observatory(x, y, z, h, r):
    with place((x, y, z)):
        lathe(
            (0, 0, 0),
            [(0, r * 1.14, oak), (0.64, r, bronze), (0.74, r, canvas), (h, r * 0.91, canvas)],
            12,
            pi / 12,
        )
        for i in range(12):
            with place(circ((0, 0, h * 0.54), r * 0.93, i * tau / 12), i * tau / 12):
                box((0, 0, 0), (0.18, r * 0.26, h * 0.57), blue)
                box((0.09, 0, 0), (0.05, r * 0.11, h * 0.51), ink)
        for u in [1.18, h - 0.42, h]:
            cyl((0, 0, u), r * 1.15, 0.25, bronze, 18, r * 1.17, top=gold)
        lathe(
            (0, 0, h + 0.23),
            [
                (0, r, blue),
                (0.46 * r, 0.89 * r, turq),
                (0.83 * r, 0.58 * r, turq),
                (r, 0.21 * r, canvas),
            ],
            18,
        )
        for i in range(8):
            a = i * tau / 8
            line(
                [
                    circ((0, 0, h + 0.23), r * cos(k * pi / 20), a, r * sin(k * pi / 20))
                    for k in range(11)
                ],
                0.047,
                gold,
                4,
            )
        spire((0, 0, h + r), 0.29, 2, gold, oak2)
        if r > 2:
            with place((0, 0, h + 0.43 * r), 0.97, pitch=-0.37):
                cyl((0, 0, 0), 0.56, r, ink)
                beam((0, 0, 0), (0, -r * 1.91, 0), 0.66, umber, 12, 0.84)
                for k in [1, 1.55, 1.88]:
                    beam((0, -k * r, 0), (0, -k * r - 0.26, 0), 0.93, gold, 12)
                beam((0, -1.88 * r, 0), (0, -1.88 * r - 0.3, 0), 0.72, turq, 12)


def bridge(p, q):
    d = V(q) - V(p)
    count = int(d.length / 0.53)
    a = atan2(d.y, d.x)

    def link(i, j, dz=0):
        t = i / count
        u = V(p) + d * t
        return (u.x - j * sin(a), u.y + j * cos(a), u.z + dz - 1.35 * sin(pi * t))

    for k in range(count + 1):
        box(link(k, 0), (0.5, 2.58, 0.21), choice([oak2, "e29b55", "c98049"]), a)
    for j in (-1, 1):
        for k in range(0, count + 1, 3):
            cyl(link(k, j, -0.28), 0.108, 1.27, umber, 5, top=bronze)
        for z in [-0.16, 0.86]:
            line([link(k, j, z) for k in range(count + 1)], 0.058, umber, 4)


def compose():
    carpet((0, 0, -24), 156, "eda4a2")
    with layer("Peach cumulus"):
        for i in range(91):
            x = rand(-64, 64)
            y = rand(-45, 86)
            z = rand(-21, -15) + max(0, y - 21) * 0.29
            f = rand(6, 15)
            for k in range(3):
                r = f * rand(0.65, 1.1)
                for j in range(2):
                    t = r * (1 if j == 0 else 0.56)
                    rock(
                        (x + k * 6 + j * 3, y - j * 4, z + j * 1.25),
                        (t * 1.42, t, t * 0.74),
                        choice(["fbe3ed", "f7caba", "ffdcbe", "ffe4cf"]),
                        9,
                        jitter=0.075,
                        low="906eac",
                    )
    with layer("Suspended gardens"):
        for i in range(26):
            x = choice([-1, 1]) * rand(28, 60)
            y = rand(-33, 58)
            z = rand(-11, 9) + max(0, y - 28) * 0.19
            island(x, y, z, rand(2, 6))
        for p in [
            (-13, 21, 6, 10),
            (1, 2, 1, 7),
            (21, -6, 3, 7),
            (-18, -10, 2, 6),
            (-5, -19, 1, 4.8),
            (19, 33, 6, 10),
            (12, -21, -1, 3),
            (-28, 6, 1, 5),
        ]:
            island(*p)
    with layer("High observatory"):
        for p in [
            (-14, 21, 6, 6.76, 3.52),
            (-8.7, 24, 6, 6, 1.94),
            (-18, 18, 6, 3.2, 1.75),
            (22, -5, 3, 3, 1.7),
            (20, 33, 6, 5, 3),
            (16, 33, 6, 7, 1.83),
        ]:
            observatory(*p)
    with layer("Footbridges"):
        for p, q in [
            ((-8, 16, 6.29), (-2, 5, 1.28)),
            ((5, 0, 1.25), (17, -5, 3.25)),
            ((-3, -1, 1.27), (-14, -8, 2.24)),
            ((0, -2, 1.28), (-4, -16, 1.31)),
            ((-15, -12, 2.21), (-8, -17, 1.28)),
            ((-15, 14, 6.26), (-17, -6, 2.24)),
        ]:
            bridge(p, q)
    with layer("Drifter_Flagship", (8, 22, 10)), place((8, 22, 7), -0.16, 1.31):
        zephyr()
    with layer("Drifter_Cutter", (-23, -6, 7)), place((-23, -6, 5), 0.58, 0.59):
        zephyr()
    with layer("Drifter_Gulls", (-3, 0, 8)):
        for i in range(32):
            with place(
                (rand(-14, 14), rand(-18, 11), rand(4, 8)), rand(-0.55, 0.5), rand(0.39, 1.01)
            ):
                for j in [-1, 1]:
                    poly([(0, 0, 0), (0.27, j * 0.44, 0.27), (-0.06, j * 0.51, 0.15)], pearl)
                    poly(
                        [(0.27, j * 0.44, 0.27), (-0.39, j * 1.07, 0.08), (-0.06, j * 0.51, 0.15)],
                        blue,
                    )
