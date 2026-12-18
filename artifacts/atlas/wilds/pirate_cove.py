"""Wrecklight Cove, a lantern-lit anchorage and hidden hoard."""

from math import cos, pi, sin, tau

from sculpt import (
    beam,
    box,
    choice,
    circ,
    cyl,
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
    rock,
    strip,
    terrain,
    tint,
    wheel,
)
from sky_harbor import galleon, oak, oak2, umber

night = "20244b"
slate = "45496c"
bronze = "c77d3c"
sand = "ffcd87"
lagoon = "169caa"
ruby = "e33836"


def skull(o, s):
    with place(o, scale=s):
        rock((0, 0, 0.1), (0.71, 0.37, 0.64), pearl, 10, jitter=0.013)
        box((0, 0, -0.38), (0.85, 0.54, 0.42), pearl)
        for j in [-1, 1]:
            beam((j * 0.29, -0.19, 0.12), (j * 0.29, -0.38, 0.13), 0.188, night, 8)
            beam((j * 0.13, -0.276, -0.4), (j * 0.13, -0.276, -0.59), 0.026, night)
            a = (-0.71, 0.03, -0.63 * j)
            b = (0.71, 0.03, 0.63 * j)
            beam(a, b, 0.079, pearl)
            for p in [a, b]:
                rock(p, (0.14, 0.14, 0.14), pearl, 6, 0)
        poly([(-0.09, -0.36, -0.23), (0.093, -0.36, -0.23), (0, -0.36, -0.024)], night)


def ship():
    galleon()
    for x, h, w in [(-1.62, 10, 4.54), (2.19, 8.06, 3.08)]:
        cyl((x, 0, 1.61), 0.137, h - 1.61, umber, 8, 0.068)
        for i in [-1, 1]:
            line(
                [(x + i * w * 0.56, 0, 2.18), (x, 0, h - 0.52), (x + i * 1.03, 1.37, 1.92)],
                0.037,
                night,
                4,
            )
        for j in range(2):
            top = h - 0.98 - j * 0.306 * h
            r = w * (0.43 if j == 0 else 0.52)
            beam((x - r - 0.17, -0.18, top), (x + r + 0.17, -0.18, top), 0.076, oak)
            prev = None
            for k in range(10):
                t = k / 9
                row = []
                for i in range(13):
                    u = i / 6 - 1
                    c = (
                        (pearl if k in (0, 9) or i in (0, 12) else ruby)
                        if not (j and x < 0)
                        else night
                    )
                    row.append(
                        point(
                            (
                                x + u * r * (1 + 0.14 * t),
                                -0.21 - sin(pi * t) * r * 0.36,
                                top - h * t * 0.288 + 0.18 * u * u,
                            ),
                            c,
                        )
                    )
                if prev:
                    strip(prev, row, False, True)
                prev = row
        if x < 0:
            skull((x, -1.19, h * 0.457), 1.45)
        cyl((x, 0, h - 0.74), 0.37, 0.44, bronze, 8, 0.56)
        cyl((x, 0, h), 0.063, 1.06, gold, 6)
        poly([(x, 0, h + 1), (x, 0, h + 0.3), (x - 2.23, 0.16, h + 0.71)], ruby)
    beam((-3.31, 0, 2.41), (-4.34, 0, 6.5), 0.094, oak)
    poly([(-4.31, 0, 6.3), (-6.31, 0, 3.6), (-3.52, 0, 3.42)], pearl)
    line([(2.19, 0, 8), (7.24, 0, 2.53)], 0.041, umber)
    poly([(2.71, 0, 7.21), (3.91, -0.25, 2.52), (6.72, 0, 2.62)], pearl)
    for i in range(3):
        box((-3.5 + (i - 1) * 0.7, -1.26, 2.21), (0.24, 0.05, 0.27), pearl)


def palm(x, y, z, h):
    with place((x, y, z), rand(-0.56, 0.56), h / 6):
        last = (0, 0, 0)
        for i in range(1, 9):
            p = (1.32 * sin(i * 0.37), 0.79 * sin(i * 0.28), i * 0.63)
            beam(last, p, 0.38 - i * 0.014, umber, 7, 0.27 - i * 0.014, bronze)
            last = p
        for k in range(9):
            a = k * tau / 9
            r = rand(2.82, 4.38)
            c = choice(["58ac6b", "26866d", "52bb75"])

            def pt(t, d):
                m = circ(p, r * t, a, 1.36 * sin(pi * t) + (0.51 if k % 2 else -0.84) * t)
                return circ(m, d * sin(pi * t), a + pi / 2, -0.28 * abs(d))

            for j in [-1, 1]:
                for i in range(5):
                    t = i / 5
                    poly(
                        [pt(t, 0), pt(t + 0.2, 0), pt(t + 0.24, 0.61 * j), pt(t + 0.038, 0.86 * j)],
                        tint(c, rand(0.82, 1.13)),
                    )
        for i in range(3):
            rock(circ(p, 0.49, i * 2, -0.17), (0.36, 0.36, 0.44), oak, 6)


def chest():
    box((0, 0, 1.38), (6.42, 3.47, 2.71), umber)
    for i in range(4):
        box((0, -1.72, 0.42 + i * 0.61), (6.09, 0.16, 0.54), oak)
    for z in [0.19, 2.55]:
        box((0, 0, z), (6.75, 3.76, 0.29), gold)
    for x in (-3, -1.96, 1.96, 3):
        box((x, 0, 1.38), (0.31, 3.78, 2.56), gold)
        for j in [0.53, 1.51, 2.34]:
            beam((x, -1.86, j), (x, -1.98, j), 0.085, bronze)
    box((0, -1.91, 2), (1.33, 0.31, 1.46), gold)
    skull((0, -2.15, 2.05), 0.77)
    with place((0, 1.72, 2.64), pitch=-1.24):
        box((0, -1.71, 0.31), (6.42, 3.41, 0.62), oak)
        box((0, -1.71, -0.036), (6.1, 3.12, 0.13), umber)
        for x in (-3, -1.96, 1.96, 3):
            box((x, -1.71, 0.29), (0.34, 3.57, 0.79), gold)
        for y in [-0.12, -3.31]:
            box((0, y, 0.22), (6.72, 0.39, 0.86), gold)
    with layer("Treasure", glow="dc731d"):
        for i in range(80):
            x = rand(-2.79, 2.79)
            y = rand(-1.55, 1.46)
            z = 2.79 + 1.38 * (1 - (x / 3.06) ** 2) * max(0, 1 - (y / 1.91) ** 2)
            rock((x, y, z), (0.49, 0.41, 0.41), choice([gold, sand, "ffcf47"]), 7, 0)
        for i in range(51):
            with place((rand(-4, 4), rand(-3.38, -1.76), 0.14), rand(0, 2), pitch=rand(-0.5, 0.5)):
                cyl((0, 0, 0), 0.32, 0.084, gold, 10, top=pearl)
    for j in [-1, 1]:
        lathe(
            (j * 1.41, -0.74, 3.75),
            [(-0.64, 0.04, ink), (0.12, 0.49, "0585af"), (0.38, 0.36, "47fad1")],
            7,
        )
        for i in range(23):
            p = (j * 2.35 + 0.56 * cos(i * 0.13), -1.13 - i * 0.084, 3.26 - max(0, i - 10) * 0.23)
            rock(p, (0.171, 0.171, 0.171), pearl, 6, 0)


def lantern(x, y, z):
    cyl((x, y, z), 0.137, 2.23, umber, 6)
    cyl((x, y, z + 2.22), 0.49, 0.26, bronze, 6)
    with layer("Firelight", glow="ffad4d"):
        cyl((x, y, z + 2.45), 0.39, 0.83, pearl, 6, 0.46)
    cyl((x, y, z + 3.26), 0.61, 0.48, night, 6, 0.13)


def beach(y):
    return 0.34 * y + 4.6 * sin(0.19 * y + 1.7) + 0.53 * sin(0.76 * y)


def compose():
    terrain(
        lambda x, y: -0.086 + 0.062 * sin(0.97 * y + 0.72 * x),
        lambda x, y, z: mix("192455", lagoon, min(1, max(0, 1 - abs(x - beach(y)) * 0.038))),
        61,
    )
    with layer("Crescent sands"):
        prev = None
        for i in range(137):
            y = i * 0.67 - 49
            x = beach(y)
            row = [
                point((x + dx, y, z), c)
                for dx, z, c in [
                    (-1.8, -0.26, lagoon),
                    (-0.52, 0.03, "5adadd"),
                    (0, 0.14, pearl),
                    (0.28, 0.18, pearl),
                    (0.57, 0.22, bronze),
                    (2.3, 0.49, sand),
                    (10, 0.58, sand),
                    (18, 0.8, "d9845d"),
                    (43, 1, "70546e"),
                    (85, 0.71, slate),
                ]
            ]
            if prev:
                strip(prev, row, False)
            prev = row
    with layer("Cave"):
        ridges([night, "2b2d56", "493f81"], 46, 56, 21)
        for j in [-1, 1]:
            for i in range(18):
                y = rand(-21, 34)
                x = rand(24, 39) * j
                rock((x, y, 2), (rand(2, 7), rand(3, 6), rand(3, 12)), choice([slate, night]), 7)
        for i in range(16):
            a = pi * i / 15
            p = wheel((15, 26, 0), 14, a)
            rock(
                p, (rand(3.46, 5.64), 4.6, rand(3.51, 4.51)), choice([slate, "514564", "624b68"]), 8
            )
            if i in range(3, 13):
                beam(p, wheel(p, rand(4, 6), a + pi), 0.74, slate, 6, 0.02, "a07282")
    with layer("Drifter_Galleon", (-12, 19.6, 0.05)), place((-12, 19.6, -0.24), -0.12, 1.55):
        ship()
    with layer("Hoard"), place((13, 13, 0.67), -0.24, 1.51):
        chest()
    with layer("Palm trees"):
        for x, y, h in [
            (6, 11, 8),
            (4, 8, 5.22),
            (22, 8, 9),
            (19, 4, 8),
            (12, -2, 6),
            (14, -1, 4.51),
            (4, -12, 5.5),
            (1, -15, 4),
            (15, -16, 8),
            (-2, -20, 4.6),
        ]:
            palm(x, y, 0.39, h)
    with layer("Jetty"), place((5, 0, 0)):
        for i in range(21):
            box(
                (2 - i * 0.84, 2, 0.71),
                (0.79, 3.8, 0.35),
                choice([oak, bronze, oak2]),
                rand(-0.03, 0.03),
            )
        for j in [-1, 1]:
            for i in range(7):
                x = 1 - i * 2.65
                cyl((x, 2 + 1.63 * j, -0.7), 0.24, 2.36, umber, 7)
                if i % 3 == 0:
                    lantern(x, 2 + 1.63 * j, 1.59)
    with layer("Drifter_Dinghy", (-5, -3, 0)), place((-5, -3, -0.13), 0.32):
        lathe(
            (0, 0, 0),
            [
                (0, 2.5, umber),
                (0.72, 3.41, oak),
                (0.84, 3.53, gold),
                (0.94, 3.4, umber),
                (0.94, 3.12, bronze),
                (0.39, 2.91, oak),
            ],
            14,
            aspect=0.45,
        )
        for i in range(-1, 2):
            box((i * 1.21, 0, 0.91), (0.47, 2.61, 0.14), oak2)
        for j in (-1, 1):
            beam((-0.18, 0, 1.13), (-0.78, j * 3.2, 0.71), 0.11, umber)
            box((-0.84, j * 3.24, 0.69), (0.44, 1.13, 0.14), oak2, j * 0.19)
    with layer("Barrels"):
        for x, y, z in [
            (-9, 2, 0.86),
            (5, 1, 0.86),
            (-8, 2.61, 0.86),
            (14, 5, 0.52),
            (15.12, 5, 0.52),
            (15, 3.85, 0.52),
            (14.51, 4.79, 2.02),
        ]:
            lathe(
                (x, y, z),
                [
                    (0, 0.45, oak),
                    (0.21, 0.52, umber),
                    (0.34, 0.56, night),
                    (0.42, 0.56, oak2),
                    (1.12, 0.56, oak2),
                    (1.16, 0.56, night),
                    (1.27, 0.54, night),
                    (1.48, 0.49, oak2),
                ],
                10,
            )
    with layer("Sailors trail"):
        for i in range(22):
            y = 9 - i * 1.28
            x = beach(y) + 6 + 1.63 * sin(y * 0.38) if y > -9 else 3 - (y + 9) * 0.55
            box((x, y, 0.66), (0.41, 0.93, 0.091), oak, -0.22 + 0.56 * cos(0.38 * y))
            if i % 6 == 0:
                lantern(x + 1.3, y, 0.54)
        for j in [-1, 1]:
            box((8, -18, 0.93), (4.39, 0.94, 0.17), ruby, j * 0.74)
    with layer("Beach stones"):
        for i in range(173):
            y = rand(-29, 20)
            x = beach(y) + choice([rand(-29, -14), rand(-0.5, 1.4), rand(12, 24)])
            if (abs(x - 8) < 3 and abs(y + 18) < 3) or (-21 < x < 0 and y > 15):
                continue
            if -13 < x < 9 and -1 < y < 4:
                continue
            r = rand(0.22, 1.76) * (1 if abs(x - beach(y)) > 2 else 0.51)
            rock((x, y, 0.38), (r * 1.16, r * 0.84, r), slate, 6, 0)
            if i % 3 == 1:
                for k in range(6):
                    feather(
                        (x, y, 0.76),
                        circ((x, y, 1), 1.35, k, rand(0.23, 1.18)),
                        0.41,
                        "25845e",
                        "f1af48",
                    )
        for i in range(248):
            y = rand(-31, 26)
            x = beach(y) - rand(1, 33)
            poly(
                [
                    (x, y, 0.035),
                    (x + rand(0.51, 2.06), y + 0.26, 0.046),
                    (x + 0.69, y + 0.3, 0.082),
                ],
                choice(["30b7c7", "68e8db", lagoon]),
            )
    with layer("Drifter_Glints", glow="ffc15d"):
        for i in range(41):
            glint((rand(8.51, 17.63), rand(9.87, 13.87), rand(4, 10)), rand(0.08, 0.47), pearl)
